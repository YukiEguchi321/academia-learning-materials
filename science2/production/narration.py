"""Assemble seven segments from a validated take. Rendering is offline."""
import numpy as np
from jobs import read
from takes import request, FOLDER, script
import gemini as g

SR=g.RATE
CREDIT='Gemini 3.8 Flash-Lite TTS  /  Charon'

def segments(n,d):
    c=request(d)
    if not g.ready(c,FOLDER):
        raise g.RecordingError('No verified take')
    result=read(FOLDER/f'{n:02}.cuts.json')
    wav=(FOLDER/(c['audio']+'.wav')).read_bytes()
    if (result.get('status')!='verified' or result['take']!=c['audio']
            or result['sha256']!=g._sha(wav)):
        raise g.RecordingError('Check the take and alignment')
    samples=np.frombuffer(g._pcm(wav),dtype='<i2')
    clips=[]
    last=0
    for t,line in zip(script(d),result['report'],strict=True):
        a,b=line['start'],line['end']
        if not last<=a<b<=len(samples) or line['audio']!=g.key('ja',t):
            raise g.RecordingError('Invalid segment boundaries or order')
        x=samples[a:b].copy()
        assert SR*.4<len(x)<SR*25 and max(abs(x.astype(float)))>400
        x[:120]=(x[:120]*np.linspace(0,1,120)).astype('<i2')
        x[-120:]=(x[-120:]*np.linspace(1,0,120)).astype('<i2')
        clips.append(x)
        last=b
    return clips,dict(model=g.MODEL,speaker=g.VOICE,take_sha256=result['sha256'],
                      request_sha256=g._identity(c)['request_sha256'],
                      similarities=[row['similarity'] for row in result['report']])
