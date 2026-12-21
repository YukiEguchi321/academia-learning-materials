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
