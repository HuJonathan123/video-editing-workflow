#!/usr/bin/env python3
"""Import a submitted YouTube source into short local source windows."""
import argparse
import json
from pathlib import Path
import re
import sys
import pipeline as p


def parse_json3(raw):
    rows = []
    for e in raw.get('events', []):
        text = ''.join(s.get('utf8', '') for s in e.get('segs', [])).strip()
        if not text or re.fullmatch(r'\[[^]]+\]', text):
            continue
        rows.append({'start': e['tStartMs'] / 1000,
                     'end': (e['tStartMs'] + e.get('dDurationMs', 2000)) / 1000,
                     'text': text.replace('>> ', '')})
    for i, s in enumerate(rows[:-1]):
        s['end'] = min(s['end'], rows[i + 1]['start'])
    return [s for s in rows if s['end'] > s['start']]


def fetch(manifest):
    data = p.read_json(manifest)
    url = data['url']
    if not re.match(r'^https://(www\.)?(youtube\.com|youtu\.be)/', url):
        raise ValueError('This importer supports HTTPS YouTube URLs')
    downloader = p.ROOT / '.venv/bin/yt-dlp'
    if not downloader.exists():
        raise RuntimeError('Install yt-dlp[default] in the project venv')
    log = p.ROOT / 'logs/ingest.log'
    base = [downloader, '--js-runtimes', 'node', '--no-playlist', '--no-progress']
    out, _ = p.command(base + ['--skip-download', '--dump-single-json', url], log, timeout=120)
    info = json.loads(out)
    if info.get('is_live') or info.get('live_status') == 'is_upcoming':
        raise ValueError('Wait for the source stream to finish')
    vid = info['id']
    if not re.fullmatch(r'[A-Za-z0-9_-]+', vid):
        raise ValueError('Invalid source ID')
    research = p.ROOT / 'outputs' / f'source-{vid}'
    research.mkdir(parents=True, exist_ok=True)
    p.write_json(research / 'metadata.json', {k: info.get(k) for k in
                 ('id', 'title', 'channel', 'channel_id', 'duration', 'language', 'webpage_url')})
    transcript_path = research / 'transcript.en.json'
    if not transcript_path.exists():
        language = 'en-orig' if 'en-orig' in info.get('automatic_captions', {}) else 'en'
        p.command(base + ['--skip-download', '--write-subs', '--write-auto-subs',
                         '--sub-langs', language, '--sub-format', 'json3',
                         '-o', research / 'captions', url], log, timeout=180)
        subtitles = research / f'captions.{language}.json3'
        if subtitles.exists():
            p.write_json(transcript_path, parse_json3(p.read_json(subtitles)))
    segments = p.read_json(transcript_path, [])
    ranges = data.get('ranges')
    if not ranges:
        if not segments:
            raise ValueError('No English captions; provide ranges in source manifest for local Whisper processing')
        if p.cfg().get('selection_strategy') == 'comment_timestamps':
            import comment_markers
            evidence_path = research / 'comment-timestamps.json'
            report = p.read_json(evidence_path)
            if not report:
                report = comment_markers.collect(url, evidence_path, p.cfg().get('comment_sample_cap', 500))
            ranges = comment_markers.candidate_ranges(report, info['duration'])
            if not ranges:
                raise ValueError('No usable comment timestamps; request editorial source ranges, do not label a keyword window as audience-selected')
        else:
            ranges = p.candidates(segments, p.cfg())
        if not ranges:
            raise ValueError('No candidates found; provide source ranges')
    if len(ranges) > 3:
        raise ValueError('Pilot imports at most three ranges per source')
    outputs = []
    for i, chosen in enumerate(ranges, 1):
        start, end = float(chosen['start']), float(chosen['end'])
        if start < 0 or end <= start or end - start > 60 or end > info['duration']:
            raise ValueError('Source ranges must be 5–60 seconds within source')
        # Context handles support editorial review, not just the final cut.
        low, high = max(0, start - 10), min(info['duration'], end + 10)
        stem = f'{vid}-{int(start * 1000)}-{int(end * 1000)}'
        target = p.ROOT / 'inbox' / f'{stem}.mp4'
        if not target.exists():
            p.command(base + ['--download-sections', f'*{low}-{high}', '--force-keyframes-at-cuts',
                             '-f', 'bv[height<=720][protocol=https][vcodec^=avc1]+ba[protocol=https][ext=m4a]/bv[height<=720][protocol=https]+ba[protocol=https]',
                             '--merge-output-format', 'mp4', '--remux-video', 'mp4',
                             '-o', p.ROOT / 'inbox' / f'{stem}.%(ext)s', url], log)
        # Never let an audio-only or truncated download enter the editing queue.
        media = p.probe(target)
        if abs(media['duration'] - (high - low)) > 1:
            raise ValueError('Downloaded source window has an incorrect duration')
        plan = {**chosen, 'start': start - low, 'end': end - low}
        p.write_json(target.with_suffix('.json'), {
            'source_url': url, 'source_title': info['title'], 'source_video_id': vid,
            'original_start_seconds': low, 'language': info.get('language') or 'auto',
            'target_language': 'en', 'rights': data.get('rights', {'status': 'unknown'}),
            'made_for_kids': data.get('made_for_kids'), 'edit_plans': [plan],
            'packaging': chosen.get('packaging', {})})
        if segments:
            cues = p.clip_subtitles(segments, low, high)
            srt = '\n\n'.join(f"{j}\n{p.stamp(c['start'])} --> {p.stamp(c['end'])}\n{c['text']}"
                               for j, c in enumerate(cues, 1))
            target.with_suffix('.en.srt').write_text(srt + '\n', encoding='utf-8')
        outputs.append(str(target))
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    args = parser.parse_args()
    print(json.dumps(fetch(args.manifest), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('ERROR: ' + str(e), file=sys.stderr)
        sys.exit(1)
