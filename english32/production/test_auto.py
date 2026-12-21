"""Offline quota recovery tests."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import auto
import record as r
from test_record import data


class Recovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.c = next(c for c in r.script(r.lesson(3)) if 'audio' in c)
        self.opener = self.enterContext(patch.object(r, 'build_opener')).return_value
        self.clock = 1000000000.
        self.enterContext(patch.object(r, "_now", side_effect=lambda: auto.datetime.fromtimestamp(self.clock, auto.JAPAN).isoformat()))
        self.enterContext(patch('time.time', side_effect=lambda: self.clock))
        self.enterContext(patch('time.sleep', side_effect=self.advance))

    def advance(self, seconds):
        self.clock += seconds

    def test_legacy(self):
        resume = auto.deadline({'started': '2026-12-21T14:41:40+00:00'}, 0)
        self.assertEqual(str(auto.datetime.fromtimestamp(resume, auto.JAPAN)),
                         '2026-12-22 17:01:00+09:00')

    def test_repeated(self):
        body = json.dumps({'error': {'details': [
            {'violations': [{'quotaId': 'RequestsPerDay'}]}, {'retryDelay': '62293.1s'}
        ]}}).encode()
        ok = self.opener.open.return_value.__enter__.return_value
        ok.status = 200
        ok.geturl.return_value = r.ENDPOINTS['developer']
        ok.read.return_value = json.dumps(data()).encode()
        self.opener.open.side_effect = [
            HTTPError('test', 429, '', {}, io.BytesIO(body)),
            HTTPError('test', 429, '', {'Retry-After': '200'}, io.BytesIO(b'')),
            self.opener.open.return_value]
        auto.collect(self.c, self.folder, 'fake')
        self.assertEqual(self.clock, 1000000000 + 62294 + 60 + 202 + 8)
        auto.collect(self.c, self.folder, 'fake')
        self.assertEqual(self.opener.open.call_count, 3)
        self.assertEqual(len(list((self.folder / 'rejections').glob('*.json'))), 2)

    def test_uncertain(self):
        self.opener.open.side_effect = TimeoutError()
        for _ in range(2):
            with self.assertRaises(r.RecordingError):
                auto.collect(self.c, self.folder, 'fake')
        self.assertEqual(self.opener.open.call_count, 1)


if __name__ == '__main__':
    unittest.main()
