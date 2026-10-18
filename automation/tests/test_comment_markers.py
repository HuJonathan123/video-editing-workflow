import importlib.util
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).parents[1]))
import comment_markers as c


class CommentMarkerTests(unittest.TestCase):
    def test_timestamps_are_valid_unique_and_within_video(self):
        self.assertEqual(c.seconds_in('1:33:37 93:37 1:99:00 99:99 5:00:00', 14710), [5617])

    def test_owner_replies_duplicates_and_unknown_identity_excluded(self):
        def comment(identity, author, text='1:00', parent='root'):
            return {'id': identity, 'author_id': author, 'text': text,
                    'parent': parent, 'like_count': 4}
        raw = {'id': 'video', 'channel_id': 'owner', 'duration': 1000,
               'comments': [comment('a', 'owner'), comment('b', 'viewer'), comment('b', 'viewer'),
                            comment('c', None), comment('d', 'viewer2', parent='reply-id')]}
        report = c.extract(raw)
        self.assertEqual(report['retained_timestamp_comments'], 1)
        self.assertNotIn('author_id', report['comments'][0])
        self.assertNotIn('text', report['comments'][0])
        self.assertEqual(report['clusters'][0]['independent_viewer_count'], 1)

    def test_multi_timestamp_likes_not_duplicated_in_allocated_totals(self):
        rows = [{'evidence_id': 'e1', 'times': [60, 300], 'likes': 10},
                {'evidence_id': 'e2', 'times': [62], 'likes': None}]
        clusters = c.cluster(rows)
        self.assertEqual(sum(x['allocated_comment_likes'] for x in clusters), 10)
        self.assertEqual(sum(x['unknown_like_comments'] for x in clusters), 1)

    def test_shared_author_is_one_viewer_per_cluster(self):
        rows = [{'evidence_id': 'e1', 'times': [60], 'likes': 2},
                {'evidence_id': 'e2', 'times': [62], 'likes': 3}]
        cluster = c.cluster(rows, {'e1': 'same', 'e2': 'same'})[0]
        self.assertEqual(cluster['comment_count'], 2)
        self.assertEqual(cluster['independent_viewer_count'], 1)


if __name__ == '__main__':
    unittest.main()
