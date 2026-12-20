"""Unit tests run offline. Both HTTP opener and sockets are blocked by default."""
import base64
from contextlib import redirect_stdout, redirect_stderr
import io, json, os, sys, tempfile, unittest, wave
from pathlib import Path
from unittest.mock import patch,Mock
from urllib.error import HTTPError
import record as r


def data(pcm=b'\1\0'*8000,mime='audio/L16;codec=pcm;rate=24000',model=r.MODEL):
    return dict(modelVersion=model,candidates=[dict(finishReason='STOP',content=dict(parts=[dict(
        inlineData=dict(mimeType=mime,data=base64.b64encode(pcm).decode('ascii')))]))])


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder=Path(self.temp.name)/'gemini'
        self.fake='test-private-key'
        self.enterContext(patch.dict(os.environ,{'EN32_WORK':self.temp.name,'GEMINI_API_KEY':self.fake},clear=True))
        self.enterContext(patch('socket.socket',side_effect=AssertionError('no network')))
        self.opener=self.enterContext(patch.object(r,'build_opener'))
        self.one=r.script(r.lesson(2))[0]
        self.name=self.one['audio']
        self.out=io.StringIO()
        self.enterContext(redirect_stdout(self.out))
        self.enterContext(redirect_stderr(self.out))

    def call(self,*s):return r.main(list(s))

    def tearDown(self):
        self.assertNotIn(self.fake,self.out.getvalue())
        for f in self.folder.glob('*.json'):
            self.assertNotIn(self.fake,f.read_text())

    def test_preflight(self):
        self.assertEqual(self.call('all'),1)
        self.assertFalse(self.folder.exists())
        self.assertFalse(self.opener.called)
        for n in ('-5','0','33','abc'):
            with self.subTest(n=n):
                self.assertEqual(self.call(n,'--record'),2)
        os.environ.pop('GEMINI_API_KEY')
        self.assertEqual(self.call('2','--record'),2)
        self.assertFalse(self.folder.exists())
        self.assertFalse(self.opener.called)

    def test_utterances(self):
        for n in range(1,33):
            for c in r.script(r.lesson(n)):
                if not c.get('voice'):continue
                d=json.loads(r._body(c))
                self.assertEqual(len(d['contents']),1)
                part,=d['contents'][0]['parts']
                self.assertEqual(part['text'],c['voice'])
                self.assertEqual(d['generationConfig']['speechConfig']['voiceConfig'],{'voice':'Charon'})
                self.assertEqual(d['generationConfig']['responseModalities'],['AUDIO'])
                self.assertEqual(part['speechMetadata']['style'],r.STYLE[c['lang']])

    def test_record_reuse(self):
        with patch.object(r,'_post',return_value=data()) as post:
            self.assertEqual(self.call('2','3','2','--record'),0)
            self.assertEqual(post.call_count,len({c['audio'] for n in (2,3) for c in r.script(r.lesson(n)) if 'audio' in c}))
            post.reset_mock()
            self.assertEqual(self.call('2','--record','--vertex-express'),0)
            self.assertEqual(self.call('2','3'),0)
            post.assert_not_called()
            self.assertTrue(r.ready(self.one))
            self.assertTrue(r.ready(self.one,self.folder))
            self.assertFalse(r.ready({**self.one,'voice':'changed'}))
            f=self.folder/(self.name+'.wav')
            with wave.open(str(f)) as wav:
                self.assertEqual((wav.getnchannels(),wav.getsampwidth(),wav.getframerate()),(1,2,24000))
            f.write_bytes(b'invalid')
            self.assertFalse(r.ready(self.one))
            self.assertEqual(self.call('2','--record'),2)
            post.assert_not_called()

    def test_missing_meta(self):
        d=data()
        del d['modelVersion']
        with patch.object(r,'_post',return_value=d) as post,patch.object(r,'script',return_value=[self.one]):
            self.assertEqual(self.call('2','--record','--vertex-express'),0)
            self.assertEqual(post.call_args.args[1],'vertex-express')
            self.assertTrue(r.ready(self.one))
            meta=json.loads((self.folder/(self.name+'.json')).read_text())
            self.assertIsNone(meta['modelVersion'])

    def test_bad_responses(self):
        for d in [data(model='gemini-3.8-flash-tts'),data(model='gemini-3.8-flash-lite-tts-preview'),{**data(),'voiceName':'Kore'},data(mime='audio/L16;rate=16000'),data(mime='audio/L16;rate=24000;channels=2'),data(mime='video/mp4'),data(pcm=b'\0'*1200),data(pcm=b'abc')]:
            with self.assertRaises(r.RecordingError):r._decode(d)
        encoded=r._decode(data())
        self.assertEqual(r._decode(data(encoded,'audio/wav')),encoded)

    def test_no_resubmit(self):
        with patch.object(r,'_post',side_effect=TimeoutError(self.fake)) as post:
            self.assertEqual(self.call('2','--record'),2)
            self.assertFalse(r.ready(self.one))
            self.assertEqual(self.call('2','--record'),2)
            self.assertEqual(post.call_count,1)
            self.assertEqual(json.loads((self.folder/(self.name+'.json')).read_text())['status'],'unresolved')

    def test_interrupted(self):
        with patch.object(r,'_post',side_effect=KeyboardInterrupt()) as post:
            with self.assertRaises(KeyboardInterrupt):self.call('2','--record')
            self.assertEqual(self.call('2','--record'),2)
            self.assertEqual(post.call_count,1)
            self.assertEqual(json.loads((self.folder/(self.name+'.json')).read_text())['status'],'pending')

    def test_no_redirect_or_extra_request(self):
        for endpoint in r.ENDPOINTS:
            self.opener.reset_mock()
            self.opener.return_value.open.side_effect=HTTPError(r.ENDPOINTS[endpoint],302,self.fake,{},None)
            with self.assertRaisesRegex(r.RecordingError,'HTTP 302'):
                r._post(r._body(self.one),endpoint,self.fake)
            opened=self.opener.return_value.open
            self.assertEqual(opened.call_count,1)
            request=opened.call_args.args[0]
            self.assertEqual(request.full_url,r.ENDPOINTS[endpoint])
            self.assertEqual(request.headers['X-goog-api-key'],self.fake)
            self.assertIsInstance(self.opener.call_args.args[0],r.NoRedirect)

if __name__=='__main__':unittest.main()
