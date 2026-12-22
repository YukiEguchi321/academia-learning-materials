import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

import numpy as np
import batch
import record as r


class Batch(unittest.TestCase):
    def test_third_lesson(self):
        with tempfile.TemporaryDirectory() as path:
            folder = Path(path)
            lines = [c for c in r.script(r.lesson(3)) if 'audio' in c]
            pulse = np.tile(np.array([-700, 700], dtype='<i2'), 9000).tobytes()

            def save(c, dest, raw):
                wav = batch.wav_bytes(raw)
                (dest/(c['audio']+'.wav')).write_bytes(wav)
                r._update(dest/(c['audio']+'.json'), dict(
                    r._identity(c), endpoint='developer', status='ready',
                    sha256=r._sha(wav), frames=len(raw)//2))

            existing = {c['audio'] for c in r.script(r.lesson(2)) if 'audio' in c}
            for c in lines:
                if c in lines[:4] or c['audio'] in existing:
                    save(c, folder, pulse)

            def collect(take, dest, key):
                self.assertEqual(len(take['voice'].split('\n\n')), 17)
                save(take, dest, b''.join(pulse + bytes(12000+i*800) for i in range(17)))

            sender = Mock(side_effect=collect)
            with patch.object(batch, 'score', return_value=('mock', 1)), patch.object(batch, 'recognizer'):
                batch.produce(3, folder, 'fake', Mock(), sender)
            sender.assert_called_once()
            self.assertTrue(all(r.ready(c, folder) for c in lines))

    def test_mismatch(self):
        with self.assertRaises(r.RecordingError):
            batch.check([dict(lang='ja', similarity=1)]*26+[dict(lang='en', similarity=.65)])
        with self.assertRaises(r.RecordingError):
            batch.split(bytes(96000), [{}, {}])

    def test_only_matching_retake_passing_both_checks_is_substituted(self):
        c = next(c for c in r.script(r.lesson(27)) if c.get('lang') == 'en')
        rejected = dict(lang='en', audio=c['audio'], similarity=.85, start=100, end=20000)
        with tempfile.TemporaryDirectory() as temp, patch.dict(batch.os.environ, EN32_WHISPER_DIR='test'):
            folder = Path(temp)
            data = batch.wav_bytes(b'\x01\x00' * r.RATE)
            base = folder / c['audio']
            base.with_suffix('.wav').write_bytes(data)
            receipt = dict(r._identity(c), endpoint='developer', status='ready',
                           sha256=r._sha(data), frames=r.RATE)
            r._update(base.with_suffix('.json'), receipt)
            report = [rejected.copy()]
            with patch.object(batch, 'score', return_value=('match', .98)), \
                    patch.object(batch, 'second_score', return_value=('wrong', .7)):
                self.assertFalse(batch.check_retakes([c], report, folder))
                self.assertEqual(report, [rejected])
            with patch.object(batch, 'score', return_value=('match', .98)), \
                    patch.object(batch, 'second_score', return_value=('match', 1.)):
                replacements = batch.check_retakes([c], report, folder)
                self.assertEqual(replacements[c['audio']][0], data)
                self.assertEqual(report[0]['original'], rejected)
                self.assertEqual((report[0]['start'],report[0]['end']), (0, r.RATE))
                batch.check(report)
            base.with_suffix('.wav').write_bytes(data[:-20])
            self.assertFalse(batch.check_retakes([c], [rejected], folder))
