#!/usr/bin/env python3
"""Durable source/event deduplication and per-platform publication receipts."""
import argparse
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import sys
import pipeline as p


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def identity(folder, event=None):
    source = p.read_json(folder.parent / 'source.json')['metadata']
    plan = p.read_json(folder / 'plan.json')
    offset = float(source.get('original_start_seconds', 0))
    sections = plan.get('timeline') or [plan]
    ranges = [[offset + float(s['start']), offset + float(s['end'])] for s in sections]
    if not ranges or any(not math.isfinite(a) or not math.isfinite(b) or a < 0 or b <= a for a, b in ranges):
        raise ValueError('Invalid original source ranges')
    source_id = source.get('source_video_id')
    if not source_id:
        raise ValueError('Original source_video_id required')
    return {'clip_folder': str(folder.resolve()), 'source_video_id': source_id,
            'ranges': ranges, 'event': event,
            'video_sha256': p.digest(folder / 'preview.mp4')}


def conflicts(candidate, records):
    found = []
    for key, old in records.items():
        if old.get('state') == 'released':
            continue
        same_source = candidate['source_video_id'] == old['source_video_id']
        same_event = same_source and candidate.get('event') and candidate['event'] == old.get('event')
        overlap = same_source and any(max(a, c) < min(b, d)
                                     for a, b in candidate['ranges'] for c, d in old['ranges'])
        same_file = candidate.get('video_sha256') == old.get('video_sha256')
        same_folder = candidate.get('clip_folder') and candidate['clip_folder'] == old.get('clip_folder')
        if same_file or same_event or overlap or same_folder:
            found.append({'key': key, 'record': old})
    return found


def sync(records):
    """Import earlier agent receipts without assuming a scheduled video is public."""
    for path, old in p.read_json(p.ROOT / 'ai-state.json', {}).get('clips', {}).items():
        folder = Path(path)
        receipt = p.read_json(folder / 'upload-state.json', {})
        vid = receipt.get('youtube_video_id') or old.get('youtube_video_id')
        if not vid or not (folder / 'preview.mp4').exists():
            continue
        key = hashlib.sha256(str(folder.resolve()).encode()).hexdigest()[:20]
        if key not in records:
            status = receipt.get('state', old.get('publishing', 'unknown'))
            if status == 'scheduled_public_on_youtube':
                status = 'scheduled'
            records[key] = {**identity(folder), 'state': 'committed', 'created_at': now(),
                            'platforms': {'youtube': {'status': status,
                                                     'id': vid, 'url': receipt.get('youtube_url', old.get('youtube_url')),
                                                     'publish_at': receipt.get('public_publish_at', old.get('public_publish_at'))}}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('sync'); sub.add_parser('history')
    for name in ('check', 'reserve'):
        item = sub.add_parser(name)
        item.add_argument('folder', type=Path)
        item.add_argument('--event', required=True, help='Stable event label, reused for edits of the same event')
    item = sub.add_parser('record')
    item.add_argument('key'); item.add_argument('platform', choices=['youtube', 'tiktok', 'bilibili'])
    item.add_argument('--status', required=True, choices=['submitting', 'unknown', 'failed', 'scheduled', 'published'])
    item.add_argument('--id'); item.add_argument('--url'); item.add_argument('--publish-at')
    item = sub.add_parser('release'); item.add_argument('key')
    args = parser.parse_args()
    path = p.ROOT / 'publication-history.json'
    with p.locked():
        records = p.read_json(path, {})
        sync(records)
        result = records
        code = 0
        if args.action in ('check', 'reserve'):
            candidate = identity(args.folder.resolve(), args.event)
            matches = conflicts(candidate, records)
            result = {'allowed': not matches, 'conflicts': matches, 'candidate': candidate}
            if matches:
                code = 2
            elif args.action == 'reserve':
                key = hashlib.sha256(str(args.folder.resolve()).encode()).hexdigest()[:20]
                records[key] = {**candidate, 'state': 'reserved', 'created_at': now(), 'platforms': {}}
                result['key'] = key
        elif args.action == 'record':
            entry = records[args.key]
            if entry['state'] == 'released':
                raise ValueError('Released reservation cannot publish')
            if args.status in ('scheduled', 'published') and not args.id:
                raise ValueError('Platform receipt ID is required')
            previous = entry['platforms'].get(args.platform, {})
            if previous.get('status') in ('scheduled', 'published') and args.status not in ('scheduled', 'published'):
                raise ValueError('A successful platform receipt cannot be overwritten by a retry')
            if previous.get('status') in ('scheduled', 'published') and args.id != previous.get('id'):
                raise ValueError('Do not replace an existing successful platform video ID')
            if previous.get('status') == 'published' and args.status == 'scheduled':
                raise ValueError('A published receipt cannot revert to scheduled')
            entry['platforms'][args.platform] = {**previous, 'status': args.status, 'updated_at': now()}
            for field, value in [('id', args.id), ('url', args.url), ('publish_at', args.publish_at)]:
                if value is not None:
                    entry['platforms'][args.platform][field] = value
            entry['state'] = 'committed'
            result = entry
        elif args.action == 'release':
            entry = records[args.key]
            if any(v.get('status') != 'failed' for v in entry['platforms'].values()):
                raise ValueError('Do not release successful, pending or uncertain platform submissions')
            entry['state'] = 'released'
            result = entry
        p.write_json(path, records)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == '__main__':
    sys.exit(main())
