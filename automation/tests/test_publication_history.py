import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parents[1]))
import publication_history as h


class PublicationHistoryTests(unittest.TestCase):
    def test_same_stream_can_supply_new_event_but_overlap_and_recut_are_blocked(self):
        old = {'source_video_id': 'stream', 'ranges': [[100, 120]], 'event': 'choir',
               'video_sha256': 'old', 'state': 'committed'}
        new = {**old, 'video_sha256': 'new', 'event': 'donation', 'ranges': [[130, 150]]}
        self.assertEqual(h.conflicts(new, {'one': old}), [])
        self.assertTrue(h.conflicts({**new, 'ranges': [[119, 140]]}, {'one': old}))
        self.assertTrue(h.conflicts({**new, 'event': 'choir'}, {'one': old}))
        self.assertTrue(h.conflicts({**new, 'source_video_id': 'other', 'video_sha256': 'old'}, {'one': old}))
        self.assertTrue(h.conflicts({**new, 'clip_folder': '/same'}, {'one': {**old, 'clip_folder': '/same'}}))

    def test_montage_uses_original_times_instead_of_download_window_times(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); folder = root / 'clip-01'; folder.mkdir()
            h.p.write_json(root / 'source.json', {'metadata': {'source_video_id': 's', 'original_start_seconds': 3000}})
            h.p.write_json(folder / 'plan.json', {'timeline': [{'start': 10, 'end': 20}, {'start': 30, 'end': 40}]})
            (folder / 'preview.mp4').write_bytes(b'video')
            self.assertEqual(h.identity(folder)['ranges'], [[3010, 3020], [3030, 3040]])

    def test_uncertain_or_partially_successful_upload_cannot_release(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(h.p, 'ROOT', Path(tmp)):
            for platforms in [{'youtube': {'status': 'unknown'}},
                              {'youtube': {'status': 'published'}, 'tiktok': {'status': 'failed'}}]:
                h.p.write_json(Path(tmp) / 'publication-history.json', {'key': {'state': 'committed', 'platforms': platforms}})
                with patch.object(sys, 'argv', ['publication_history.py', 'release', 'key']):
                    with self.assertRaisesRegex(ValueError, 'uncertain'):
                        h.main()

    def test_bilibili_receipt_preserves_other_platforms_and_blocks_duplicate_retry(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as tmp, patch.object(h.p, 'ROOT', Path(tmp)):
            path = Path(tmp) / 'publication-history.json'
            existing = {'youtube': {'status': 'published', 'id': 'yt-1'},
                        'tiktok': {'status': 'published', 'id': 'tt-1'}}
            h.p.write_json(path, {'key': {'state': 'committed', 'platforms': existing}})
            with contextlib.redirect_stdout(io.StringIO()):
                for status in ['submitting', 'published']:
                    argv = ['publication_history.py', 'record', 'key', 'bilibili', '--status', status]
                    if status == 'published':
                        argv += ['--id', 'BV-test', '--url', 'https://www.bilibili.com/video/BV-test']
                    with patch.object(sys, 'argv', argv):
                        self.assertEqual(h.main(), 0)
            platforms = h.p.read_json(path)['key']['platforms']
            self.assertEqual(platforms['youtube'], existing['youtube'])
            self.assertEqual(platforms['tiktok'], existing['tiktok'])
            self.assertEqual(platforms['bilibili']['id'], 'BV-test')
            with patch.object(sys, 'argv', ['publication_history.py', 'record', 'key', 'bilibili', '--status', 'submitting']):
                with self.assertRaisesRegex(ValueError, 'retry'):
                    h.main()
            self.assertEqual(h.p.read_json(path)['key']['platforms'], platforms)
