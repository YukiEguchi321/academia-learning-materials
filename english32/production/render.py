"""Render the reading edition or use verified audio for the narrated edition, one queue record per process."""
from pathlib import Path
import json,math,os,sys,bisect,subprocess,wave,tempfile
from fractions import Fraction
import numpy as np
import av
import skia as sk
from plan import script,lesson,ROOT
from jobs import get,update,sha
from draw import begin
FPS=24
SR=24000
BASE=Path(os.environ.get('EN32_WORK',ROOT/'.work')).resolve()
CHAPTERS={'intro':'導入','example0':'基本文','pitfall':'ここに注意','recall':'覚えたかな','prepare0':'１　選ぶ','prepare1':'２　並べかえ','prepare2':'３　英作文','task':'自分のことを伝える','end':'学校ワークへ'}
CH1={'start':'土曜日の予定','trip':'基本文の形','who':'主語とbe動詞','remember':'思い出そう','quiz1':'確認１','ask':'疑問文','checkhe':'確認２','detail':'What と Where','negative':'否定文','quiz3':'確認３','jump':'自分の予定','wrap':'まとめ'}
def load_voiced(c):
    from record import ready
    if not ready(c, BASE/'gemini'):
        raise RuntimeError('Missing or unverified Gemini audio '+c['audio'])
    with wave.open(str(BASE/'gemini'/(c['audio']+'.wav')),'rb') as w:
        assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(SR,1,2)
        x=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)/32768.
    import pyloudnorm
    if len(x)<SR*.4 or max(abs(x))<.008:raise ValueError(c['scene']+' silent/short')
    gain=pyloudnorm.Meter(SR).integrated_loudness(x)
    if not np.isfinite(gain):raise ValueError('non-finite gain')
    x=.92*np.tanh(x*10**((-18-gain)/20)/.92)
    x[:180]*=np.linspace(0,1,180);x[-180:]*=np.linspace(1,0,180)
    return x
def compute(L,voice=False):
    n=L['number'];cues=[];segments=[];F=0
    refs=json.loads((ROOT/'production/first/reference.json').read_text()) if n==1 else []
    for j,c in enumerate(script(L)):
        sc=c['scene'];spoken=c.get('voice','');en=c.get('lang')=='en'
        ref=refs[j] if refs else None
        if ref:assert ref['id']==sc
        lead=c.get('lead',.24 if en or sc=='intro' else .13) if spoken else 0
        if not spoken:dur=0
        elif voice:
            x=load_voiced(c);dur=len(x)/SR
            segments.append((int(F*SR//FPS+round(lead*SR)),x))
        elif ref:dur=ref['dur']
        elif en:dur=max(2.65,len(spoken.split())*.46+.54)
        else:dur=max(2.7,len(c['sub'])/6.9+.49)
        # Keep the illustration and the full question visible even if narration is short.
        span=math.ceil((lead+dur+c['gap'])*FPS) if not ref or voice else round(ref['d']*FPS)
        if sc in ('move','mark','order1','order2','order3','short','addnot') and ref:span=max(span,round(ref['d']*FPS))
        if en:
            if ref:starts=[z*dur/ref['dur'] for z in ref['times']]
            else:
                weights=[len(w)**.62 for w in spoken.split()]
                starts=list(np.cumsum([0.]+weights[:-1])/sum(weights)*dur)
        else:starts=[]
        cues.append(dict(id=sc,sub=c['sub'],eng=spoken if en else '',start=F/FPS,frame=F,d=span/FPS,frames=span,lead=lead,dur=dur,times=starts))
        F+=span
    audio=None
    if voice:
        audio=np.zeros(F*(SR//FPS))
        for ix,x in segments:audio[ix:ix+len(x)]=x
    return cues,audio,F
def schedule(c,n):
    # Sparse frame timestamps hold still illustrations exactly. Animations use up to 24 fps.
    steps={0}
    k=c['id']
    if n==1:
        steps.update(range(0,c['frames'],6))
        if k in ('move','mark','addnot','short','order1','order2','order3','restore'):steps.update(range(c['frames']))
        if c['dur']:steps.add(round((c['lead']+c['dur']+.43)*FPS))
    elif k in ('intro','end','task','practice','remind','pitfall') or k.startswith('note') or k.startswith('why'):
        steps.update(range(0,14,2))
    if c['times']:
        for z in c['times']:steps.add(round((c['lead']+z)*FPS))
        steps.add(round((c['lead']+c['dur'])*FPS))
    if c['dur']==0:steps.update(range(0,c['frames'],FPS))
    return sorted(x for x in steps if 0<=x<c['frames'])
def video(L,voice,cues,F,outfile):
    n=L['number']
    if n==1:
        import first
        first.data[:]=cues
        from first.engine import show
    else:
        from scenes import paint_scene
    pixels=np.zeros((1080,1920,4),dtype=np.uint8)
    surf=sk.Surface(pixels,colorType=sk.ColorType.kBGRA_8888_ColorType)
    cv=surf.getCanvas();cv.scale(1.2,1.2)
    with av.open(str(outfile),'w') as out:
        v=out.add_stream('libx264',rate=FPS)
        ctx=v.cctx;ctx.width=1920;ctx.height=1080;ctx.pix_fmt='yuv420p'
        ctx.time_base=Fraction(1,FPS);ctx.thread_count=3
        ctx.options={'preset':'veryfast','crf':'17','g':'48','bf':'0','tune':'animation'}
        for j,c in enumerate(cues):
            for pos in sorted(set(schedule(c,n))|({c['frames']-1} if j==len(cues)-1 else set())):
                f=c['frame']+pos
                if n==1:show(cv,f/FPS)
                else:
                    begin(cv)
                    paint_scene(L,c,pos/FPS,voice)
                fr=av.VideoFrame.from_ndarray(pixels,format='bgra').reformat(format='yuv420p')
                fr.pts=f;fr.time_base=ctx.time_base
                for pkt in v.encode(fr):out.mux(pkt)
        for pkt in v.encode(None):out.mux(pkt)
def export(n,voice=False):
    L=lesson(n);kind='movie' if voice else 'preview'
    cues,audio,F=compute(L,voice)
    name=f'{n:02}'
    dest=ROOT/kind;dest.mkdir(exist_ok=True)
    folder=BASE/'work'/kind/name
    folder.mkdir(parents=True,exist_ok=True)
    (folder/'timings.json').write_text(json.dumps(cues,ensure_ascii=False,indent=2))
    chapters=CH1 if n==1 else CHAPTERS
    chap=[(c['frame'],chapters[c['id']]) for c in cues if c['id'] in chapters]+[(F,'')]
    meta=folder/'chapters.txt'
    with meta.open('w') as m:
        m.write(';FFMETADATA1\ntitle=中２英語 '+name+'　'+L['title']+('' if voice else '（字幕版）')+'\n')
        for (start,title),(end,_) in zip(chap,chap[1:]):
            m.write(f'[CHAPTER]\nTIMEBASE=1/{FPS}\nSTART={start}\nEND={end}\ntitle={title}\n')
    video(L,voice,cues,F,folder/'visual.mp4')
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-y','-i','visual.mp4','-f','ffmetadata','-i','chapters.txt']
    if voice:
        with wave.open(str(folder/'audio.wav'),'wb') as wf:
            wf.setparams((1,2,SR,0,'NONE','NONE'))
            wf.writeframes((audio*32767).astype('<i2').tobytes())
        cmd+=['-i','audio.wav','-map','0:v','-map','2:a','-ar','48000','-c:a','aac','-b:a','128k']
    else:cmd+=['-map','0:v']
    cmd+=['-map_metadata','1','-map_chapters','1','-c:v','copy','-movflags','+faststart','out.mp4']
    subprocess.run(cmd,check=True,cwd=folder)
    out=folder/'out.mp4'
    info=json.loads(subprocess.check_output(['ffprobe','-loglevel','error','-show_streams','-show_chapters','-show_format','-of','json',str(out)]))
    assert abs(float(info['format']['duration'])-F/FPS)<.07,(info['format']['duration'],F/FPS)
    assert len(info['chapters'])==len(chap)-1
    assert len([k for k in info['streams'] if k['codec_type']=='audio'])==int(voice)
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-threads','3','-i',str(out),'-f','null','-'],check=True)
    if voice:
        pcm=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(out),'-f','f32le','-ar','24000','-']),dtype=np.float32)
        for c in cues:
            xx=pcm[int((c['start']+.04)*SR):int((c['start']+c['d']-.04)*SR)]
            assert (np.max(abs(xx))<.001)==(c['dur']==0)
    import shutil
    target=dest/(name+'.mp4')
    if target.exists() and sha(target)!=sha(out):
        shutil.copy2(target,folder/(sha(target)[:12]+'.mp4'))
    shutil.copy2(out,target)
    update(n,**{kind:str(target.relative_to(ROOT)),kind+'_seconds':round(F/FPS,3),kind+'_sha256':sha(target),
                kind+'_chapters':{str(round(a/FPS,3)):b for a,b in chap[:-1]},'Q3':'done' if voice else 'waiting_for_gemini'})
    print(name,kind,round(F/FPS,2),target.stat().st_size,flush=True)
if __name__=='__main__':
    export(int(sys.argv[1]),'--voiced' in sys.argv)
