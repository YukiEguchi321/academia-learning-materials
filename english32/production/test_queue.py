"""Offline regression cases for isolated holds and bilingual speech."""
import unittest
from unittest.mock import call, patch
import auto
import batch
import record as r


class QueueTests(unittest.TestCase):
    def test_grammar_acronyms(self):
        line = {'lang':'ja', 'voice':'受け手とものならエスブイオーオー、対象と呼び名ならエスブイオーシーです。'}
        self.assertLess(batch.compare_transcript(line, '受け手とものなら対象と呼びながらエです'), .75)
        self.assertGreater(batch.compare_transcript(line, '受けてとものならSVOを対象と呼びならSVOCです。'), .90)

    def test_failed_capture_and_check_do_not_block_later_publications(self):
        self.enterContext(patch.object(auto,'completed',side_effect=[False]*4+[True]*2))
        capture = self.enterContext(patch.object(batch,'capture',
                            side_effect=[r.RecordingError('Unconfirmed request or response'),2,3,4]))
        verify = self.enterContext(patch.object(batch,'verify',
                            side_effect=[r.RecordingError('Speech mismatch'),None,None]))
        render = self.enterContext(patch.object(auto,'run'))
        publish = self.enterContext(patch.object(auto,'store_progress',return_value='head'))
        result = auto.process_queue([5,6,7,8],None,'fake','head')
        self.assertEqual(result,{5:'needs_audio_review',6:'needs_audio_review'})
        self.assertEqual(capture.call_count,4)
        self.assertEqual(verify.call_count,3)
        self.assertEqual(render.call_args_list,[call('queue_run.py','7','--voiced'),call('queue_run.py','8','--voiced')])
        self.assertEqual(publish.call_args_list,[call(i,'head',result.get(i,'done')) for i in range(5,9)])

    def test_review_never_stages_movie(self):
        git=self.enterContext(patch.object(auto,'git',side_effect=['head','','queue/05.json','','new']))
        self.enterContext(patch.object(auto.jobs,'update'))
        self.enterContext(patch.object(auto,'run'))
        publish=self.enterContext(patch.object(auto,'publish'))
        auto.store_progress(5,'head','needs_audio_review')
        self.assertNotIn('movie/05.mp4',repr(git.call_args_list))
        publish.assert_called_once_with('new')
