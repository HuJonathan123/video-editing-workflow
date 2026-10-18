import datetime as dt
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('pipeline', Path(__file__).parents[1] / 'pipeline.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class PipelineTests(unittest.TestCase):
    def test_music_aligns_same_beat_with_seek_or_delay_and_rejects_short_asset(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(p, 'command', return_value=('60', '')):
            folder = Path(tmp)
            (folder / 'music.wav').write_bytes(b'audio-fixture')
            music = {'file': 'music.wav', 'usage_basis': 'test fixture',
                     'beat_seconds': 24, 'hit_seconds': 18}
            result = p.music_settings(folder, {'music': music}, 30)
            self.assertEqual((result['seek'], result['delay']), (6, 0))
            result = p.music_settings(folder, {'music': {**music, 'beat_seconds': 4}}, 30)
            self.assertEqual((result['seek'], result['delay']), (0, 14))
            with patch.object(p, 'command', return_value=('25', '')):
                with self.assertRaisesRegex(ValueError, 'too short'):
                    p.music_settings(folder, {'music': music}, 30)
            with self.assertRaises(ValueError):
                p.music_settings(folder, {'music': {**music, 'hit_seconds': float('nan')}}, 30)
            old = p.music_sha(folder, {'music': music})
            (folder / 'music.wav').write_bytes(b'changed-audio')
            self.assertNotEqual(old, p.music_sha(folder, {'music': music}))

    def test_visual_accents_reject_crop_and_time_errors(self):
        for punch in [{'start': 1, 'end': 7, 'scale': 1.1},
                      {'start': 1, 'end': 2, 'scale': 1.5},
                      {'start': float('nan'), 'end': 2, 'scale': 1.1}]:
            with self.assertRaises(ValueError):
                p.visual_accents({'punch_ins': [punch]}, 6, 1080, 1920)

    def test_chinese_captions_require_current_timing_and_no_overlap(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'clip-01'; folder.mkdir()
            p.write_json(folder.parent / 'transcript.en.json', [])
            plan = {'start': 0, 'end': 10, 'subtitle_languages': ['en', 'zh-Hant']}
            data = {'language': 'zh-Hant', 'translation_basis_sha': p.translation_basis_sha(folder, plan),
                    'cues': [{'start': 0, 'end': 2, 'text': '來了。'},
                             {'start': 2, 'end': 4, 'text': '我的天啊。'}]}
            p.write_json(folder / 'captions.zh-Hant.json', data)
            self.assertEqual(len(p.localized_captions(folder, plan, 10)), 2)
            with self.assertRaisesRegex(ValueError, 'stale'):
                p.localized_captions(folder, {**plan, 'end': 9}, 9)
            data['cues'][1]['start'] = 1
            p.write_json(folder / 'captions.zh-Hant.json', data)
            with self.assertRaisesRegex(ValueError, 'overlap'):
                p.localized_captions(folder, plan, 10)

    def test_montage_keeps_chronology_and_bounds_total_duration(self):
        sections, total = p.edit_sections({'timeline': [{'start': 1, 'end': 5}, {'start': 10, 'end': 15}]}, 20)
        self.assertEqual(total, 9)
        self.assertEqual(sections, [(1,5),(10,15)])
        with self.assertRaises(ValueError):
            p.edit_sections({'timeline': [{'start': 10, 'end': 15}, {'start': 1, 'end': 5}]}, 20)
        with self.assertRaises(ValueError):
            p.edit_sections({'timeline': [{'start': 0, 'end': 70}]}, 100)

    def test_candidate_ranges_are_bounded_and_do_not_overlap(self):
        s = [{'start': i * 3, 'end': i * 3 + 3, 'text': 'Wait, why is this rule wrong?'} for i in range(70)]
        c = p.candidates(s, {'min_clip_seconds': 30, 'max_clip_seconds': 60, 'clips_per_source': 3})
        self.assertEqual(len(c), 3)
        for item in c:
            self.assertTrue(30 <= item['end'] - item['start'] <= 60)
        for a, b in zip(sorted(c, key=lambda x: x['start']), sorted(c, key=lambda x: x['start'])[1:]):
            self.assertLessEqual(a['end'], b['start'])

    def test_subtitles_shift_to_clip_time_and_stay_in_range(self):
        cues = p.clip_subtitles([{'start': 10, 'end': 16, 'text': 'This caption crosses both clip boundaries.'}], 12, 15)
        self.assertEqual(cues[0]['start'], 0)
        self.assertAlmostEqual(cues[-1]['end'], 3)
        self.assertTrue(all(0 <= c['start'] < c['end'] <= 3 for c in cues))

    def test_unordered_and_nonfinite_transcripts_fail(self):
        for s in [[{'start': float('nan'), 'end': 4, 'text': 'x'}],
                  [{'start': 2, 'end': 3, 'text': 'x'}, {'start': 1, 'end': 2, 'text': 'y'}]]:
            with self.assertRaises(ValueError):
                p.validate_segments(s, 10)

    def test_boundary_slivers_do_not_create_unreadable_subtitles(self):
        s = [{'start': 0, 'end': 3, 'text': 'A complete sentence.'},
             {'start': 3, 'end': 5, 'text': 'A new sentence.'}]
        cues = p.clip_subtitles(s, 0, 3.001)
        self.assertEqual(len(cues), 1)
        self.assertEqual(cues[0]['text'], 'A complete sentence.')

    def test_register_is_idempotent_but_source_range_changes_identity(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(p, 'ROOT', Path(tmp)):
            source = Path(tmp) / 'video.mp4'; source.write_bytes(b'fixture')
            with p.database() as db:
                first = p.register(db, source)
                self.assertEqual(first, p.register(db, source))
                p.write_json(source.with_suffix('.json'), {'source_start_seconds': 10})
                self.assertNotEqual(first, p.register(db, source))
                self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0], 2)

    def test_unreviewed_and_stale_content_cannot_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            p.write_json(folder / 'review.json', {'approved': False})
            with self.assertRaisesRegex(ValueError, 'review'):
                p.export(folder)
            p.write_json(folder / 'review.json', {'approved': True, 'artifact_sha': 'old'})
            with patch.object(p, 'artifact_sha', return_value='new'):
                with self.assertRaisesRegex(ValueError, 'review'):
                    p.export(folder)

    def test_unknown_rights_cannot_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'clip-01'; folder.mkdir()
            p.write_json(folder / 'review.json', {'approved': True, 'artifact_sha': 'ok'})
            p.write_json(folder.parent / 'source.json', {'file': str(Path(tmp) / 'video.mp4')})
            with patch.object(p, 'artifact_sha', return_value='ok'):
                with self.assertRaisesRegex(ValueError, 'usage basis'):
                    p.export(folder)


if __name__ == '__main__':
    unittest.main()
