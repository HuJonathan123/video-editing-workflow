#!/usr/bin/env python3
"""Local Shorts worker. No paid services or unattended publication."""
import argparse
import contextlib
import datetime as dt
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import textwrap
import time

ROOT = Path(__file__).resolve().parent
EXTENSIONS = {'.mp4', '.mov', '.mkv', '.webm', '.m4v'}
# Preserve existing published renders; new renders carry style_version separately.
RENDER_VERSION = 3


class WorkerBusy(RuntimeError):
    pass


def read_json(path, default=None):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def cfg():
    return read_json(ROOT / 'config.json')


def command(args, log=None, cwd=None, timeout=7200):
    p = subprocess.run([str(x) for x in args], cwd=cwd, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    if log:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open('a', encoding='utf-8') as f:
            f.write('\n$ ' + repr([str(x) for x in args]) + '\n' + p.stdout + p.stderr)
    if p.returncode:
        raise RuntimeError(f'{args[0]} exited {p.returncode}: {p.stderr[-1800:]}')
    return p.stdout, p.stderr


def probe(path):
    out, _ = command(['ffprobe', '-v', 'error', '-show_format', '-show_streams',
                      '-of', 'json', path])
    d = json.loads(out)
    videos = [s for s in d['streams'] if s['codec_type'] == 'video']
    if not videos:
        raise ValueError('Source has no video track')
    return {'duration': float(d['format']['duration']), 'video': videos[0],
            'audio': any(s['codec_type'] == 'audio' for s in d['streams'])}


@contextlib.contextmanager
def database():
    db = sqlite3.connect(ROOT / 'queue.sqlite', timeout=30)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, source TEXT, '
               'sha TEXT, state TEXT, attempts INTEGER DEFAULT 0, error TEXT, updated REAL)')
    columns = {r['name'] for r in db.execute('PRAGMA table_info(jobs)')}
    for name, kind in [('source_size', 'INTEGER'), ('source_mtime', 'REAL'), ('meta_sha', 'TEXT')]:
        if name not in columns:
            db.execute(f'ALTER TABLE jobs ADD COLUMN {name} {kind}')
    try:
        with db:
            yield db
    finally:
        db.close()


@contextlib.contextmanager
def locked():
    with (ROOT / 'worker.lock').open('a') as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise WorkerBusy('Another worker is running')
        yield


def source_meta(source):
    return read_json(source.with_suffix('.json'), {})


def register(db, source):
    source = source.resolve()
    if source.suffix.lower() not in EXTENSIONS or not source.is_file():
        raise ValueError('Provide an existing video file')
    sha = digest(source)
    m = source_meta(source)
    identity = json.dumps({k: m.get(k) for k in
                          ('source_start_seconds', 'source_duration_seconds', 'language', 'target_language')}, sort_keys=True)
    jid = hashlib.sha256((sha + identity).encode()).hexdigest()[:16]
    db.execute('INSERT OR IGNORE INTO jobs (id,source,sha,state,updated) VALUES (?,?,?,?,?)',
               (jid, str(source), sha, 'queued', time.time()))
    meta_path = source.with_suffix('.json')
    db.execute('UPDATE jobs SET source_size=?,source_mtime=?,meta_sha=? WHERE id=?',
               (source.stat().st_size, source.stat().st_mtime,
                digest(meta_path) if meta_path.exists() else '', jid))
    db.commit()
    return jid


def parse_srt(text):
    segments = []
    def seconds(value):
        h, m, s = value.replace(',', '.').split(':')
        return int(h) * 3600 + int(m) * 60 + float(s)
    for block in re.split(r'\n\s*\n', text.strip().replace('\r', '')):
        lines = block.splitlines()
        ix = next((i for i, line in enumerate(lines) if '-->' in line), None)
        if ix is None:
            continue
        a, b = lines[ix].split('-->')
        body = re.sub(r'<[^>]+>', '', ' '.join(lines[ix + 1:])).strip()
        start, end = seconds(a.strip()), seconds(b.strip().split()[0])
        if body and end > start:
            segments.append({'start': start, 'end': end, 'text': body})
    return segments


def validate_segments(segments, duration):
    previous = -1
    clean = []
    for s in segments:
        a, b = float(s['start']), float(s['end'])
        text = str(s['text']).strip()
        if not math.isfinite(a + b) or a < 0 or b <= a or b > duration + .5 or a < previous:
            raise ValueError('Invalid or unordered transcript timestamps')
        previous = a
        if text:
            clean.append({'start': a, 'end': min(b, duration), 'text': text})
    if not clean:
        raise ValueError('No usable speech; supply a timed transcript or choose another range')
    return clean


def transcript(source, work, meta, info):
    saved = work / 'transcript.en.json'
    if saved.exists():
        return validate_segments(read_json(saved), info['duration'])
    # A supplied English SRT avoids ASR; no language is silently substituted.
    supplied = source.with_suffix('.en.srt')
    if supplied.exists():
        segments = parse_srt(supplied.read_text(encoding='utf-8-sig'))
        provenance = 'supplied English SRT; not independently verified'
    else:
        model = ROOT / cfg()['model']
        if not model.is_file() or not shutil.which('whisper-cli'):
            raise RuntimeError('whisper-cli or GGML model missing; run doctor')
        if not info['audio']:
            raise ValueError('No audio track; supply an English SRT')
        wav = work / 'audio.wav'
        start = float(meta.get('source_start_seconds', 0))
        duration = min(float(meta.get('source_duration_seconds', cfg()['max_source_minutes'] * 60)),
                       cfg()['max_source_minutes'] * 60, info['duration'] - start)
        if start < 0 or duration <= 0:
            raise ValueError('Invalid source processing range')
        command(['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-ss', start, '-i', source,
                 '-t', duration, '-vn', '-ar', '16000', '-ac', '1', '-c:a', 'pcm_s16le', wav], work / 'process.log')
        lang = meta.get('language', 'auto')
        args = ['whisper-cli', '-m', model, '-f', wav, '-l', lang, '-oj', '-osrt',
                '-of', work / 'asr.en', '-ml', '70', '-sow', '-t', '4']
        if lang != 'en':
            args.append('-tr')
        command(args, work / 'process.log')
        raw = read_json(work / 'asr.en.json')
        segments = [{'start': s['offsets']['from'] / 1000 + start,
                     'end': s['offsets']['to'] / 1000 + start, 'text': s['text'].strip()}
                    for s in raw['transcription']]
        provenance = 'whisper.cpp small; automatic English transcription/translation; requires review'
        wav.unlink(missing_ok=True)
    segments = validate_segments(segments, info['duration'])
    write_json(saved, segments)
    write_json(work / 'transcript-provenance.json', {'method': provenance, 'language': 'en'})
    return segments


def candidates(segments, config):
    """A transparent ranking heuristic, never a humor or performance prediction."""
    proposals = []
    minimum, maximum = config['min_clip_seconds'], config['max_clip_seconds']
    hooks = re.compile(r'\b(wait|why|what|how|no way|but|actually|rule|first|never|win|lost|wrong)\b', re.I)
    for i, first in enumerate(segments):
        if i and first['start'] - segments[i - 1]['start'] < 3:
            continue
        end_index = i
        for j in range(i, len(segments)):
            if segments[j]['end'] - first['start'] > maximum:
                break
            end_index = j
            if segments[j]['end'] - first['start'] >= 42 and re.search(r'[.!?]$', segments[j]['text']):
                break
        chosen = segments[i:end_index + 1]
        duration = chosen[-1]['end'] - first['start']
        if not minimum <= duration <= maximum:
            continue
        text = ' '.join(s['text'] for s in chosen)
        words = len(text.split())
        density = words / duration
        if words < 30 or density > 4.2:
            continue
        score = min(len(hooks.findall(text)), 10) + (2 if re.search('[?!]', text) else 0)
        score += 3 if .8 <= density <= 2.8 else 0
        score -= max(0, density - 2.8) * 3
        proposals.append({'start': round(first['start'], 3), 'end': round(chosen[-1]['end'], 3),
                          'score': round(score, 2), 'excerpt': text,
                          'reason': 'speech density, question/reversal terms, sentence boundary; needs context review'})
    selected = []
    for item in sorted(proposals, key=lambda c: (-c['score'], c['start'])):
        if any(min(item['end'], c['end']) - max(item['start'], c['start']) > 0 for c in selected):
            continue
        selected.append(item)
        if len(selected) == config['clips_per_source']:
            break
    return selected


def stamp(seconds, ass=False):
    scale = 100 if ass else 1000
    total = max(0, round(seconds * scale))
    hrs, rem = divmod(total, 3600 * scale)
    mins, rem = divmod(rem, 60 * scale)
    secs, part = divmod(rem, scale)
    return f'{hrs}:{mins:02}:{secs:02}.{part:02}' if ass else f'{hrs:02}:{mins:02}:{secs:02},{part:03}'


def clip_subtitles(segments, start, end):
    cues = []
    for s in segments:
        a, b = max(start, s['start']), min(end, s['end'])
        if b - a < .08:
            continue
        lines = textwrap.wrap(s['text'], width=32, break_long_words=False)
        groups = ['\n'.join(lines[i:i + 2]) for i in range(0, len(lines), 2)]
        # Sentence timing is approximate, not fabricated word alignment.
        weights = [max(1, len(g)) for g in groups]
        cursor = a - start
        for g, weight in zip(groups, weights):
            stop = cursor + (b - a) * weight / sum(weights)
            cues.append({'start': cursor, 'end': stop, 'text': g})
            cursor = stop
    # Merge short, adjacent captions when the combined text still fits two lines.
    merged = []
    for cue in cues:
        if merged:
            prev = merged[-1]
            combined = prev['text'].replace('\n', ' ') + ' ' + cue['text'].replace('\n', ' ')
            prev_cps = len(prev['text'].replace('\n', '')) / (prev['end'] - prev['start'])
            cue_cps = len(cue['text'].replace('\n', '')) / (cue['end'] - cue['start'])
            if (cue['start'] - prev['end'] < .15 and len(combined) <= 64
                    and (prev_cps > 22 or cue_cps > 22)):
                prev['text'] = '\n'.join(textwrap.wrap(combined, 32, break_long_words=False))
                prev['end'] = cue['end']
                continue
        merged.append(cue)
    return merged


def ass_text(text):
    return text.replace('\\', '').replace('{', '').replace('}', '').replace('\n', r'\N')


def translation_basis_sha(folder, plan):
    basis = {k: plan.get(k) for k in ('start', 'end', 'timeline')}
    basis['transcript_sha'] = digest(folder.parent / 'transcript.en.json')
    return hashlib.sha256(json.dumps(basis, sort_keys=True).encode()).hexdigest()


def localized_captions(folder, plan, duration):
    if 'zh-Hant' not in plan.get('subtitle_languages', []):
        return []
    path = folder / 'captions.zh-Hant.json'
    data = read_json(path)
    if not isinstance(data, dict) or data.get('language') != 'zh-Hant':
        raise ValueError('Traditional Chinese captions need a language-tagged timed file')
    if data.get('translation_basis_sha') != translation_basis_sha(folder, plan):
        raise ValueError('Chinese translation is stale after a transcript or timeline change')
    cues = data.get('cues')
    if not isinstance(cues, list) or not cues:
        raise ValueError('Traditional Chinese captions are missing')
    if any(float(c['end']) > duration + .001 for c in cues):
        raise ValueError('Translated captions exceed the edited clip')
    cleaned = validate_segments(cues, duration)
    if len(cleaned) != len(cues):
        raise ValueError('Translated captions contain empty text')
    previous = 0
    for cue in cleaned:
        if cue['start'] < previous - .001 or cue['end'] > duration + .001:
            raise ValueError('Translated captions overlap or exceed the edited clip')
        if any(len(line) > 18 for line in cue['text'].splitlines()) or len(cue['text'].splitlines()) > 2:
            raise ValueError('Chinese subtitles must fit at most two lines of 18 characters')
        previous = cue['end']
    return cleaned


def localization_sha(folder, plan):
    if 'zh-Hant' not in plan.get('subtitle_languages', []):
        return None
    path = folder / 'captions.zh-Hant.json'
    return digest(path) if path.exists() else 'missing'


def edit_sections(plan, source_duration, maximum=60):
    sections = plan.get('timeline') or [{'start': plan['start'], 'end': plan['end']}]
    previous = -1
    total = 0
    cleaned = []
    for section in sections:
        a, b = float(section['start']), float(section['end'])
        if not math.isfinite(a+b) or a < 0 or b <= a or b > source_duration+.1 or a < previous:
            raise ValueError('Timeline must be valid chronological source ranges')
        cleaned.append((a, b)); previous = b; total += b-a
    if not 5 <= total <= maximum:
        raise ValueError('Edited output must be 5–60 seconds')
    return cleaned, total


def music_settings(folder, plan, duration):
    music = plan.get('music')
    if not music:
        return None
    path = (folder / music['file']).resolve()
    if not path.is_file():
        raise ValueError('Music file is missing')
    if not music.get('usage_basis'):
        raise ValueError('Record music usage basis before rendering')
    gain = float(music.get('gain_db', -22))
    beat = float(music.get('beat_seconds', 0))
    hit = float(music.get('hit_seconds', 0))
    if not all(math.isfinite(x) for x in (gain, beat, hit)) or not -50 <= gain <= -6 or beat < 0 or not 0 <= hit < duration:
        raise ValueError('Invalid music gain or beat alignment')
    out, _ = command(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                      '-of', 'default=noprint_wrappers=1:nokey=1', path])
    length = float(out.strip())
    seek, delay = max(0, beat-hit), max(0, hit-beat)
    if beat >= length or length-seek < duration-delay-.05:
        raise ValueError('Music is too short for the selected beat and clip; supply a longer arrangement')
    return {**music, 'path': path, 'gain_db': gain, 'seek': seek, 'delay': delay,
            'sha256': digest(path)}


def music_sha(folder, plan):
    if not plan.get('music'):
        return None
    path = (folder / plan['music']['file']).resolve()
    return digest(path) if path.is_file() else 'missing'


def visual_accents(plan, duration, w, h):
    chain = ''
    current = 'base'
    for i, punch in enumerate(plan.get('punch_ins', [])):
        a, b, scale = (float(punch[k]) for k in ('start', 'end', 'scale'))
        if not all(math.isfinite(x) for x in (a, b, scale)) or not 0 <= a < b <= duration or not 1 < scale <= 1.2:
            raise ValueError('Punch-in must be within the clip and use a scale up to 1.2')
        cw, ch = int(w/scale)//2*2, int(h/scale)//2*2
        chain += (f'[{current}]split=2[normal{i}][close{i}];'
                  f'[close{i}]crop={cw}:{ch},scale={w}:{h}[zoom{i}];'
                  f"[normal{i}][zoom{i}]overlay=enable='between(t,{a},{b})'[accent{i}];")
        current = f'accent{i}'
    ending = plan.get('ending', 'cut')
    if ending not in ('cut', 'fade'):
        raise ValueError('Ending must be cut or fade')
    ending_filter = f'fade=t=out:st={duration-.25}:d=0.25,' if ending == 'fade' else ''
    return chain + f'[{current}]' + ending_filter + 'setsar=1,ass=captions.ass[v]'


def render(source, folder, segments, plan, config):
    start, end = float(plan['start']), float(plan['end'])
    info = probe(source)
    if not math.isfinite(start + end) or start < 0 or end > info['duration'] + .1 or end <= start:
        raise ValueError('Clip range is outside source')
    sections, duration = edit_sections(plan, info['duration'], config['max_clip_seconds'])
    music = music_settings(folder, plan, duration)
    chinese = localized_captions(folder, plan, duration)
    cues = []
    cursor = 0
    for a, b in sections:
        for cue in clip_subtitles(segments, a, b):
            cues.append({**cue, 'start': cue['start']+cursor, 'end': cue['end']+cursor})
        cursor += b-a
    prefix = ''
    video_input, audio_input = '[0:v]', '[0:a]'
    if len(sections) > 1:
        n = len(sections)
        prefix = f'[0:v]split={n}' + ''.join(f'[vi{i}]' for i in range(n)) + ';'
        if info['audio']:
            prefix += f'[0:a]asplit={n}' + ''.join(f'[ai{i}]' for i in range(n)) + ';'
        for i, (a, b) in enumerate(sections):
            prefix += f'[vi{i}]trim=start={a}:end={b},setpts=PTS-STARTPTS[v{i}];'
            if info['audio']:
                prefix += f'[ai{i}]atrim=start={a}:end={b},asetpts=PTS-STARTPTS[a{i}];'
        prefix += ''.join(f'[v{i}]' + (f'[a{i}]' if info['audio'] else '') for i in range(n))
        prefix += f'concat=n={n}:v=1:a={int(info["audio"])}[editedv]' + ('[editeda]' if info['audio'] else '') + ';'
        video_input, audio_input = '[editedv]', '[editeda]'
    srt = '\n\n'.join(f"{i}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}" for i, c in enumerate(cues, 1))
    (folder / 'captions.en.srt').write_text(srt + '\n', encoding='utf-8')
    if chinese:
        translated_srt = '\n\n'.join(f"{i}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}" for i, c in enumerate(chinese, 1))
        (folder / 'captions.zh-Hant.srt').write_text(translated_srt + '\n', encoding='utf-8')
    w, h = config['width'], config['height']
    ass = ('[Script Info]\nScriptType: v4.00+\n'
           f'PlayResX: {w}\nPlayResY: {h}\nWrapStyle: 0\n'
           '[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n'
           'Style: Caption,Arial,58,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,1,0,0,0,100,100,0,0,1,3,1,2,90,90,290,1\n'
           'Style: Hook,Arial,62,&H0000EFFF,&H00FFFFFF,&H00000000,&H90000000,1,0,0,0,100,100,0,0,1,3,1,8,95,95,160,1\n'
           '[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n')
    if chinese:
        ass = ass.replace('90,90,290,1', '90,90,330,1').replace('95,95,160,1', '95,95,70,1')
        styles = ('Style: Chinese,Heiti TC,52,&H0000EFFF,&H00FFFFFF,&H00000000,&H90000000,1,0,0,0,100,100,0,0,1,3,1,2,90,90,205,1\n'
                  'Style: HookChinese,Heiti TC,46,&H0000EFFF,&H00FFFFFF,&H00000000,&H90000000,1,0,0,0,100,100,0,0,1,3,1,8,95,95,155,1\n')
        ass = ass.replace('[Events]\n', styles + '[Events]\n')
    for c in cues:
        ass += f"Dialogue: 0,{stamp(c['start'], True)},{stamp(c['end'], True)},Caption,,0,0,0,,{ass_text(c['text'])}\n"
    for c in chinese:
        ass += f"Dialogue: 0,{stamp(c['start'], True)},{stamp(c['end'], True)},Chinese,,0,0,0,,{ass_text(c['text'])}\n"
    hook = str(plan.get('hook', '')).strip()
    if hook:
        hook = '\n'.join(textwrap.wrap(hook, 30))
        ass += f'Dialogue: 1,0:00:00.00,{stamp(min(duration, 4), True)},Hook,,0,0,0,,{ass_text(hook)}\n'
    if chinese and plan.get('hook_zh_Hant'):
        ass += f"Dialogue: 1,0:00:00.00,{stamp(min(duration, 4), True)},HookChinese,,0,0,0,,{ass_text(plan['hook_zh_Hant'])}\n"
    watermark = config.get('watermark', {'text': 'hujohnclip_', 'x': .5, 'y': .5, 'opacity': .35})
    position = plan.get('watermark_position', {})
    wx, wy = float(position.get('x', watermark['x'])), float(position.get('y', watermark['y']))
    if not .15 <= wx <= .75 or not .15 <= wy <= .7:
        raise ValueError('Keep watermark within the mobile safe area')
    opacity = float(watermark.get('opacity', .35))
    if not math.isfinite(opacity) or not 0 < opacity <= 1:
        raise ValueError('Watermark opacity must be greater than zero and at most one')
    alpha = round((1-opacity)*255)
    style = (f'Style: Watermark,Arial,44,&H{alpha:02X}FFFFFF,&H00FFFFFF,&H{alpha:02X}000000,&H{alpha:02X}000000,'
             '1,0,0,0,100,100,1,0,1,2,1,5,0,0,0,1\n')
    ass = ass.replace('[Events]\n', style + '[Events]\n')
    position_tag = r'{\an5\pos(%d,%d)}' % (round(w*wx), round(h*wy))
    ass += f"Dialogue: 3,0:00:00.00,{stamp(duration, True)},Watermark,,0,0,0,,{position_tag}{ass_text(watermark['text'])}\n"
    (folder / 'captions.ass').write_text(ass, encoding='utf-8')
    # Fit the complete source frame over a blurred background, retaining group context.
    layout = plan.get('layout', 'fit')
    if layout == 'fit':
        visual = (f'[0:v]split=2[bg][fg];[bg]scale={w}:{h}:force_original_aspect_ratio=increase,'
                  f'crop={w}:{h},boxblur=20:2[back];[fg]scale={w}:{h}:force_original_aspect_ratio=decrease[front];'
                  '[back][front]overlay=(W-w)/2:(H-h)/2[base];')
    elif layout == 'center_crop':
        visual = f'[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}[base];'
    elif layout == 'reaction_split':
        crop = plan.get('reaction_crop', {})
        cw, ch, cx, cy = (int(crop.get(k, 0)) for k in ('width', 'height', 'x', 'y'))
        if min(cw, ch) <= 0 or min(cx, cy) < 0 or cx+cw > info['video']['width'] or cy+ch > info['video']['height']:
            raise ValueError('Reaction crop is outside the source frame')
        visual = (f'[0:v]split=3[bg][game][reaction];[bg]scale={w}:{h}:force_original_aspect_ratio=increase,'
                  f'crop={w}:{h},boxblur=20:2[back];[game]scale={w}:640:force_original_aspect_ratio=decrease[gamefit];'
                  '[back][gamefit]overlay=(W-w)/2:240[upper];'
                  f'[reaction]crop={cw}:{ch}:{cx}:{cy},scale=960:860:force_original_aspect_ratio=decrease[zoom];'
                  '[upper][zoom]overlay=(W-w)/2:920[base];')
    else:
        raise ValueError('layout must be fit, center_crop or reaction_split')
    visual += visual_accents(plan, duration, w, h)
    visual = prefix + visual.replace('[0:v]', video_input)
    args = ['ffmpeg', '-hide_banner', '-y']
    if len(sections) == 1:
        args += ['-ss', sections[0][0]]
    args += ['-i', source]
    commentary = str(plan.get('commentary', '')).strip()
    audio = ''
    if commentary:
        (folder / 'commentary.txt').write_text(commentary, encoding='utf-8')
        engine = plan.get('voice_engine', config.get('voice_engine', 'kokoro'))
        if engine == 'kokoro':
            command([ROOT / '.venv/bin/python', ROOT / 'voice.py', '--text-file', 'commentary.txt',
                     '--output', 'commentary.wav', '--voice', plan.get('voice', config.get('voice', 'af_heart')),
                     '--speed', str(plan.get('voice_speed', config.get('voice_speed', 1.02)))],
                    folder / 'process.log', folder)
            voice_file = 'commentary.wav'
        elif engine == 'say':
            command(['say', '-v', plan.get('voice', 'Samantha'), '-f', 'commentary.txt', '-o', 'commentary.aiff'],
                    folder / 'process.log', folder)
            voice_file = 'commentary.aiff'
        else:
            raise ValueError('Voice engine is not configured')
        spoken, _ = command(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                             '-of', 'default=noprint_wrappers=1:nokey=1', voice_file], cwd=folder)
        spoken = float(spoken.strip())
        if spoken > duration:
            raise ValueError('Commentary exceeds clip length; shorten text')
        args += ['-i', voice_file]
        if info['audio']:
            audio = (f";[0:a]volume=0.25:enable='between(t,0,{spoken})'[original];"
                     '[1:a]apad[voice];[original][voice]amix=inputs=2:duration=first:normalize=0,'
                     'loudnorm=I=-16:TP=-1.5:LRA=11[a]')
        else:
            audio = ';[1:a]apad,loudnorm=I=-16:TP=-1.5:LRA=11[a]'
    elif info['audio']:
        audio = ';[0:a]loudnorm=I=-16:TP=-1.5:LRA=11[a]'
    # Explicitly documented muted intervals can cover a chant without losing the reaction.
    # These ranges are clip-relative and must be recorded in the edit plan.
    if audio and plan.get('mute_ranges'):
        audio = audio[:-3] + '[pre_mute]'  # Replace final output label [a].
        chain = []
        for interval in plan['mute_ranges']:
            a, b = map(float, interval)
            if not 0 <= a < b <= duration:
                raise ValueError('Mute range is outside the clip')
            chain.append(f"volume=0:enable='between(t,{a},{b})'")
        audio += ';[pre_mute]' + ','.join(chain) + '[a]'
    audio = audio.replace('[0:a]', audio_input)
    if music:
        music_index = 2 if commentary else 1
        args += ['-ss', music['seek'], '-i', music['path']]
        delay_ms = round(music['delay'] * 1000)
        audio += (f';[{music_index}:a]asetpts=PTS-STARTPTS,volume={music["gain_db"]}dB,'
                  f'adelay={delay_ms}:all=1,apad,atrim=duration={duration},'
                  f'afade=t=in:d=0.12,afade=t=out:st={max(0, duration-.4)}:d=0.4[musicbed]')
        if info['audio'] or commentary:
            # Duck against the finished dialogue/voice, then limit the mixed peaks.
            audio += (';[a]asplit=2[dialogue][sidechain];'
                      '[musicbed][sidechain]sidechaincompress=threshold=0.025:ratio=8:attack=15:release=250[ducked];'
                      '[dialogue][ducked]amix=inputs=2:duration=first:normalize=0,'
                      'alimiter=limit=0.89:level=0:latency=1[mixed]')
        else:
            audio += ';[musicbed]alimiter=limit=0.89:level=0:latency=1[mixed]'
        audio += ';[mixed]anull[finalaudio]'
    elif audio:
        audio += ';[a]anull[finalaudio]'
    if audio and plan.get('ending') == 'fade':
        audio += f';[finalaudio]afade=t=out:st={duration-.25}:d=0.25[endedaudio]'
    args += ['-filter_complex', visual + audio, '-map', '[v]']
    if audio:
        args += ['-map', '[endedaudio]' if plan.get('ending') == 'fade' else '[finalaudio]', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000']
    args += ['-t', duration, '-r', config['fps'], '-c:v', 'libx264', '-preset', 'fast',
             '-crf', '21', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', 'preview.tmp.mp4']
    command(args, folder / 'process.log', folder)
    (folder / 'preview.tmp.mp4').replace(folder / 'preview.mp4')
    command(['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-ss', min(2, duration/2),
             '-i', 'preview.mp4', '-frames:v', '1', 'poster.jpg'], folder / 'process.log', folder)
    actual = probe(folder / 'preview.mp4')
    technical = actual['video']['width'] == w and actual['video']['height'] == h and abs(actual['duration'] - duration) < .3
    cps = [len(c['text'].replace('\n', '')) / max(.01, c['end'] - c['start']) for c in cues]
    write_json(folder / 'quality.json', {
        'watermark': watermark['text'], 'edit_section_count': len(sections),
        'music_file': str(music['path']) if music else None,
        'music_beat_output_seconds': (plan.get('music') or {}).get('hit_seconds'),
        'punch_in_count': len(plan.get('punch_ins', [])), 'ending': plan.get('ending', 'cut'),
        'technical_pass': technical, 'duration_seconds': actual['duration'],
        'resolution': [w, h], 'has_audio': actual['audio'], 'subtitle_cues': len(cues),
        'fast_cues_over_22_chars_per_second': sum(c > 22 for c in cps),
        'subtitle_languages': ['en', 'zh-Hant'] if chinese else ['en'],
        'chinese_subtitle_cues': len(chinese),
        'chinese_fast_cues_over_12_chars_per_second': sum(len(c['text'].replace('\n', '')) / (c['end']-c['start']) > 12 for c in chinese),
        'visual_and_audio_review_required': True,
        'note': 'No automatic verification of names, humor, claims, rights or ASR accuracy.'})
    write_json(folder / 'render-state.json', {'plan_sha': digest(folder / 'plan.json'),
                                             'transcript_sha': digest(folder.parent / 'transcript.en.json'),
                                             'localization_sha': localization_sha(folder, plan),
                                             'renderer_version': RENDER_VERSION,
                                             'style_version': 1,
                                             'watermark': config.get('watermark'),
                                             'music_sha': music_sha(folder, plan)})
    write_json(folder / 'review.json', {'approved': False, 'reviewer': '', 'artifact_sha': ''})


def render_is_current(folder):
    required = ['plan.json', 'preview.mp4', 'captions.en.srt', 'captions.ass', 'quality.json', 'poster.jpg']
    if not all((folder / name).exists() for name in required) or not (folder.parent / 'transcript.en.json').exists():
        return False
    state = read_json(folder / 'render-state.json', {})
    plan = read_json(folder / 'plan.json')
    if 'zh-Hant' in plan.get('subtitle_languages', []) and not (folder / 'captions.zh-Hant.srt').exists():
        return False
    if state.get('style_version') == 1 and (state.get('watermark') != cfg().get('watermark') or
                                          state.get('music_sha') != music_sha(folder, plan)):
        return False
    return (state.get('renderer_version') == RENDER_VERSION and
            state.get('localization_sha') == localization_sha(folder, plan) and
            state.get('plan_sha') == digest(folder / 'plan.json') and
            state.get('transcript_sha') == digest(folder.parent / 'transcript.en.json'))


def process_job(db, row):
    source = Path(row['source'])
    if digest(source) != row['sha']:
        raise ValueError('Source changed; register the new version')
    work = ROOT / 'outputs' / row['id']
    work.mkdir(parents=True, exist_ok=True)
    info, meta = probe(source), source_meta(source)
    if meta.get('target_language', 'en') != 'en':
        raise ValueError('This first version supports English output; no silent language substitution')
    write_json(work / 'source.json', {'file': str(source), 'sha256': row['sha'], 'metadata': meta,
                                     'duration_seconds': info['duration']})
    db.execute('UPDATE jobs SET state=?,updated=? WHERE id=?', ('transcribing', time.time(), row['id']))
    db.commit()
    segments = transcript(source, work, meta, info)
    plans = list(work.glob('clip-*/plan.json'))
    if not plans:
        chosen = meta.get('edit_plans') or candidates(segments, cfg())
        if not chosen:
            raise ValueError('No 30–60 second candidates; choose a range in an edit plan')
        write_json(work / 'candidates.json', chosen)
        for i, c in enumerate(chosen, 1):
            folder = work / f'clip-{i:02}'
            folder.mkdir(exist_ok=True)
            write_json(folder / 'plan.json', {'layout': 'fit', 'hook': '', 'commentary': '', **c})
            write_json(folder / 'metadata.json', {
                'title': '', 'title_candidates': [], 'description': '', 'tags': ['Shorts'],
                'language': 'en', 'made_for_kids': meta.get('made_for_kids'),
                'experiment': 'pilot-english-shorts', 'publish_at': None,
                **meta.get('packaging', {})})
        plans = sorted(work.glob('clip-*/plan.json'))
    for path in plans:
        if render_is_current(path.parent):
            continue
        db.execute('UPDATE jobs SET state=?,updated=? WHERE id=?', ('rendering', time.time(), row['id']))
        db.commit()
        render(source, path.parent, segments, read_json(path), cfg())
    (work / 'editor-brief.md').write_text(
        '# 製作覆核交接\n\n候選由文字規則排序，不代表模型已看過原片。\n'
        'A：先看候選前後文與成片，校正 transcript.en.json、plan.json 的切點／開場／原創英文解說，再 run 重渲染。\n'
        'B：按實際內容填 metadata.json，提供三個准确英文標題、描述、實驗標籤及兒童取向。\n'
        'C：完成實際成片覆核及來源記錄後 approve，export 產出發布交接；Metricool 發布另由已連接工具執行。\n'
        '任何字幕、剪輯、metadata 或來源記錄變更都令舊覆核失效。\n', encoding='utf-8')
    db.execute('UPDATE jobs SET state=?,error=NULL,updated=? WHERE id=?', ('rendered', time.time(), row['id']))
    db.commit()
    print(f'{row["id"]}: rendered {len(plans)} preview(s)', flush=True)


def run_worker(force_scan=False):
    with locked(), database() as db:
        for source in sorted((ROOT / 'inbox').iterdir()):
            if source.suffix.lower() not in EXTENSIONS:
                continue
            if not force_scan and time.time() - source.stat().st_mtime < cfg()['settle_seconds']:
                continue
            # Existing immutable files do not need hashing again on every timer tick.
            row = db.execute('SELECT source_size,source_mtime,meta_sha FROM jobs WHERE source=? ORDER BY updated DESC',
                             (str(source.resolve()),)).fetchone()
            meta_path = source.with_suffix('.json')
            meta_sha = digest(meta_path) if meta_path.exists() else ''
            if (not row or row['source_size'] != source.stat().st_size or
                    row['source_mtime'] != source.stat().st_mtime or row['meta_sha'] != meta_sha):
                register(db, source)
        rows = db.execute("SELECT * FROM jobs WHERE state IN ('queued','transcribing','rendering','rendered') ORDER BY updated").fetchall()
        for row in rows:
            work = ROOT / 'outputs' / row['id']
            if row['state'] == 'rendered':
                plans = list(work.glob('clip-*/plan.json'))
                changed = not plans or any(not render_is_current(p.parent) for p in plans)
                if not changed:
                    continue
            try:
                process_job(db, row)
            except Exception as e:
                db.execute('UPDATE jobs SET state=?,attempts=attempts+1,error=?,updated=? WHERE id=?',
                           ('failed', str(e), time.time(), row['id']))
                db.commit()
                print(f'{row["id"]}: FAILED: {e}', file=sys.stderr, flush=True)


def artifact_sha(folder):
    source = read_json(folder.parent / 'source.json')
    metadata_path = Path(source['file']).with_suffix('.json')
    components = [digest(folder / name) for name in
                  ('preview.mp4', 'plan.json', 'captions.en.srt', 'metadata.json', 'quality.json')]
    components += [digest(folder.parent / 'transcript.en.json'), digest(Path(source['file']))]
    selected_music_sha = music_sha(folder, read_json(folder / 'plan.json'))
    if selected_music_sha is not None:
        components += [selected_music_sha]
    components += [digest(metadata_path) if metadata_path.exists() else 'no-source-record']
    if 'zh-Hant' in read_json(folder / 'plan.json').get('subtitle_languages', []):
        components += [digest(folder / name) for name in ('captions.zh-Hant.json', 'captions.zh-Hant.srt')]
    return hashlib.sha256('|'.join(components).encode()).hexdigest()


def export(folder):
    folder = folder.resolve()
    review = read_json(folder / 'review.json', {})
    if not review.get('approved') or review.get('artifact_sha') != artifact_sha(folder):
        raise ValueError('Finished artifacts need current human review')
    source = read_json(folder.parent / 'source.json')
    record = source_meta(Path(source['file']))
    rights = record.get('rights', {})
    if rights.get('status') not in ('owned', 'licensed', 'public_domain', 'reviewed_use') or not rights.get('evidence'):
        raise ValueError('Source usage basis and evidence missing')
    if not rights.get('commercial') or not rights.get('derivatives'):
        raise ValueError('Source record does not cover commercial edits')
    m = read_json(folder / 'metadata.json')
    if not str(m.get('title', '')).strip() or type(m.get('made_for_kids')) is not bool:
        raise ValueError('Final title and explicit made_for_kids needed')
    publish = dt.datetime.fromisoformat(str(m.get('publish_at', '')))
    if publish.tzinfo is None or publish <= dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=10):
        raise ValueError('Use a future ISO datetime with timezone, at least 10 minutes ahead')
    quality = read_json(folder / 'quality.json')
    if not quality.get('technical_pass'):
        raise ValueError('Technical checks failed')
    payload = {'state': 'reviewed_ready_for_metricool', 'brand_id': cfg()['metricool_brand_id'],
               'channel_id': cfg()['youtube_channel_id'], 'timezone': cfg()['timezone'],
               'video_file': str(folder / 'preview.mp4'), 'video_sha256': digest(folder / 'preview.mp4'),
               'metadata': m, 'rights': rights, 'review': review,
               'instructions': 'Upload media using the connected service, verify current Metricool YouTube payload structure, check existing scheduled posts for duplicates, then create one post. Store returned platform identifiers. This manifest itself does not publish anything.'}
    write_json(folder / 'publish-handoff.json', payload)
    print(folder / 'publish-handoff.json')


def doctor():
    config = cfg()
    checks = {x: shutil.which(x) for x in ('ffmpeg', 'ffprobe', 'whisper-cli', 'say')}
    checks['model'] = str(ROOT / config['model']) if (ROOT / config['model']).exists() else None
    checks['paid_calls_enabled'] = config['paid_calls_enabled']
    checks['publication'] = 'Connected agent handoff; local worker does not call MCP services'
    print(json.dumps(checks, ensure_ascii=False, indent=2))
    return all(checks.get(x) for x in ('ffmpeg', 'ffprobe', 'whisper-cli', 'model'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='action', required=True)
    sub.add_parser('doctor')
    sub.add_parser('status')
    run = sub.add_parser('run'); run.add_argument('--now', action='store_true')
    add = sub.add_parser('add'); add.add_argument('video', type=Path)
    retry = sub.add_parser('retry'); retry.add_argument('job')
    approve = sub.add_parser('approve'); approve.add_argument('clip', type=Path)
    approve.add_argument('--reviewer', required=True)
    out = sub.add_parser('export'); out.add_argument('clip', type=Path)
    args = p.parse_args()
    for name in ('inbox', 'outputs', 'logs'):
        (ROOT / name).mkdir(exist_ok=True)
    if args.action == 'doctor':
        return 0 if doctor() else 1
    if args.action == 'run':
        run_worker(args.now)
    elif args.action == 'add':
        with locked(), database() as db:
            print(register(db, args.video))
    elif args.action == 'status':
        with database() as db:
            print(json.dumps([dict(r) for r in db.execute('SELECT * FROM jobs ORDER BY updated')], ensure_ascii=False, indent=2))
    elif args.action == 'retry':
        with locked(), database() as db:
            if not db.execute('SELECT 1 FROM jobs WHERE id=?', (args.job,)).fetchone():
                raise ValueError('Unknown job')
            db.execute('UPDATE jobs SET state=?,error=NULL WHERE id=?', ('queued', args.job))
            db.commit()
    elif args.action == 'approve':
        with locked():
            folder = args.clip.resolve()
            if not render_is_current(folder):
                raise ValueError('Render edited plan/transcript before approving')
            write_json(folder / 'review.json', {'approved': True, 'reviewer': args.reviewer,
                                               'artifact_sha': artifact_sha(folder),
                                               'at': dt.datetime.now(dt.timezone.utc).isoformat()})
    elif args.action == 'export':
        with locked():
            export(args.clip)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print(f'ERROR: {error}', file=sys.stderr)
        sys.exit(1)
