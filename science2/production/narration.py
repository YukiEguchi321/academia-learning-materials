"""Local, cached narration. Text never leaves this machine."""
from jobs import *
import io
import numpy as np
from scipy.io import wavfile
from functools import lru_cache

CREDIT='VOICEVOX:四国めたん'
SR=24000

def script(d):
    return [d['hook'],*(p[2] for p in d['points']),d['say'],d['ask'],d['solve']]

@lru_cache
def engine():
    from voicevox_core.blocking import Onnxruntime, Synthesizer, OpenJtalk, VoiceModelFile
    root=Path(os.environ['VOICEVOX_HOME'])
    rt=Onnxruntime.load_once(filename=str(next(root.glob('voicevox*/lib/libvoicevox_onnxruntime.so.1*'))))
    dic=OpenJtalk(str(root/'lib/pyopenjtalk/dictionary'))
    syn=Synthesizer(rt,dic,acceleration_mode='CPU',cpu_num_threads=2)
    with VoiceModelFile.open(str(root/'0.vvm')) as m:syn.load_voice_model(m)
    assert any(c.name=='四国めたん' and any(v.id==2 for v in c.styles) for c in syn.metas())
    return syn

def voice(text):
    cache=WORK/'voice'
    cache.mkdir(parents=True,exist_ok=True)
    target=cache/(hashlib.sha256(('metan2-1.03-'+text).encode()).hexdigest()+'.wav')
    if not target.exists():
        syn=engine()
        q=syn.create_audio_query(text,2)
        q.speed_scale=1.03
        q.intonation_scale=1.03
        q.pre_phoneme_length=.12
        q.post_phoneme_length=.18
        data=syn.synthesis(q,2)
        tmp=target.with_suffix(f'.{os.getpid()}.tmp')
        tmp.write_bytes(data)
        tmp.replace(target)
    sr,x=wavfile.read(target)
    assert sr==SR and x.ndim==1 and len(x)>SR and np.max(np.abs(x))>400
    return x

if __name__=='__main__':
    import sys
    for i in (map(int,sys.argv[1:]) if sys.argv[1:] else range(1,33)):
        print(i,sum(len(voice(t)) for t in script(lesson(i)))/SR,flush=True)
