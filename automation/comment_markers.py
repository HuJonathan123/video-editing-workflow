#!/usr/bin/env python3
"""Deidentified timestamp evidence from a bounded YouTube comment sample."""
import argparse
import collections
import datetime as dt
import html
import json
import math
from pathlib import Path
import re
import statistics
from zoneinfo import ZoneInfo
import pipeline as p

TIMESTAMP = re.compile(r'(?<![\d:])(?:(\d{1,2}):)?(\d{1,3}):([0-5]\d)(?![\d:])')


def seconds_in(text, duration):
    text = html.unescape(re.sub(r'<[^>]+>', ' ', text))
    values = set()
    for match in TIMESTAMP.finditer(text):
        hrs, mins, secs = match.groups()
        if hrs is not None and int(mins) >= 60:
            continue
        value = int(hrs or 0) * 3600 + int(mins) * 60 + int(secs)
        if 0 <= value < duration:
            values.add(value)
    return sorted(values)


def extract(raw, cap=500):
    owner = raw.get('channel_id')
    duration = raw['duration']
    usable, seen = [], set()
    authors = {}
    excluded = collections.Counter()
    comments = raw.get('comments', [])[:cap]
    for c in comments:
        if c.get('parent') != 'root':
            excluded['reply'] += 1; continue
        author = c.get('author_id')
        if c.get('author_is_uploader') or (owner and author == owner):
            excluded['owner'] += 1; continue
        if not owner or not author:
            excluded['unverified_owner_identity'] += 1; continue
        identifier = c.get('id') or c.get('text', '')
        if identifier in seen:
            excluded['duplicate'] += 1; continue
        seen.add(identifier)
        times = seconds_in(c.get('text', ''), duration)
        if not times:
            excluded['no_valid_timestamp'] += 1; continue
        eid = f'e{len(usable)+1:03}'
        usable.append({'evidence_id': eid, 'times': times,
                       'likes': c.get('like_count'), 'published_at': c.get('timestamp')})
        authors[eid] = author  # Transient only; never written to evidence.
    report = {'source_id': raw['id'], 'source_title': raw.get('title'), 'duration_seconds': duration,
              'sample_cap': cap, 'order': 'top', 'returned': len(comments),
              'retained_timestamp_comments': len(usable), 'full_comment_total': None,
              'excluded': dict(excluded),
              'captured_at_hong_kong': dt.datetime.now(ZoneInfo('Asia/Hong_Kong')).isoformat(),
              'comments': usable,
              'limitations': ['Top-comment bounded sample, not representative of all viewers.',
                              'Likes belong to whole comments; they are not video-segment likes or retention.',
                              'Multi-timestamp comment likes are shared across their referenced clusters.',
                              'Missing likes remain unknown; no commenter identity or complete text is retained.']}
    report['clusters'] = cluster(usable, authors)
    return report


def cluster(comments, authors=None, gap=20, max_span=60):
    points = sorted({t for c in comments for t in c['times']})
    groups = []
    for t in points:
        if not groups or t - groups[-1][-1] > gap or t - groups[-1][0] > max_span:
            groups.append([t])
        else:
            groups[-1].append(t)
    result = []
    memberships = {c['evidence_id']: sum(any(t in g for t in c['times']) for g in groups) for c in comments}
    for g in groups:
        support = [c for c in comments if any(t in g for t in c['times'])]
        known = [c for c in support if c.get('likes') is not None]
        whole_likes = sum(c['likes'] for c in known) if known else None
        allocated = sum(c['likes'] / memberships[c['evidence_id']] for c in known) if known else None
        viewers = len({authors[c['evidence_id']] for c in support}) if authors else None
        score = 3 * math.log1p(viewers if viewers is not None else len(support)) + math.log1p(allocated or 0)
        result.append({'marker_start': g[0], 'marker_end': g[-1],
                       'focus_seconds': statistics.median(g), 'comment_count': len(support),
                       'independent_viewer_count': viewers, 'supporting_comment_likes': whole_likes,
                       'allocated_comment_likes': round(allocated, 2) if allocated is not None else None,
                       'unknown_like_comments': len(support)-len(known),
                       'evidence_ids': [c['evidence_id'] for c in support],
                       'rank_score': round(score, 3), 'rank_note': 'Editorial triage heuristic, not a performance probability.'})
    return sorted(result, key=lambda x: (-x['rank_score'], -x['comment_count'], x['focus_seconds']))


def collect(url, output, cap=500):
    downloader = p.ROOT / '.venv/bin/yt-dlp'
    out, _ = p.command([downloader, '--js-runtimes', 'node', '--no-playlist', '--skip-download',
                        '--write-comments', '--extractor-args',
                        f'youtube:comment_sort=top;max_comments={cap},{cap},0,0',
                        '--dump-single-json', url], timeout=600)
    # Never log or retain the raw payload, including viewer identities.
    log = p.ROOT / 'logs/comment-collection.log'
    log.write_text('Bounded public top-level comment extraction completed; raw identities not retained.\n', encoding='utf-8')
    report = extract(json.loads(out), cap)
    p.write_json(output, report)
    return report


def candidate_ranges(report, duration, maximum=3):
    chosen = []
    for c in report['clusters']:
        if any(abs(c['focus_seconds'] - x['audience_evidence']['focus_seconds']) < 70 for x in chosen):
            continue
        start = max(0, float(c['focus_seconds']) - 18)
        end = min(duration, start + 55)
        if end - start < 10:
            continue
        chosen.append({'start': start, 'end': end, 'layout': 'fit', 'hook': '', 'commentary': '',
                       'audience_evidence': c,
                       'reason': 'Comment timestamp evidence; inspect context, reaction and ending before accepting.',
                       'editorial_review': 'pending'})
        if len(chosen) >= maximum:
            break
    return chosen


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url'); parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--cap', type=int, default=500)
    args = parser.parse_args()
    if not 1 <= args.cap <= 1000:
        raise ValueError('Use a bounded sample of 1–1000 comments')
    report = collect(args.url, args.output, args.cap)
    print(f"Read {report['returned']} comments; {report['retained_timestamp_comments']} have valid timestamps.")
