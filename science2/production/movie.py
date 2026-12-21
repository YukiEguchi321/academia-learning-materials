"""Chaptered 720p short lessons with a pause before the worked answer."""
import math, subprocess, tempfile
from design import *
from narration import SR, CREDIT, segments
import numpy as np
from scipy.io import wavfile
from jobs import WORK

FPS=5
W,H=1280,720
CHAPTERS=['考えてみよう','要点 1','要点 2','要点 3','資料を読む','力だめし','解答と解説']

class Frame(Sheet):
    def render(self,i,count=None):
        d=self.d
        self.box(0,0,W,H,'FAFAF5')
        self.box(0,0,W,86,INK)
        self.text('中２理科',52,56,30,PAPER)
        self.text('／   '+self.field,196,55,26,'AEE2EE')
        self.text('本誌 '+self.code+f'     p.{2*self.n-1}–{2*self.n}',1226,54,26,PAPER,align='right')
        for j in range(7):
            self.box(0+j*183,86,181,8,self.a if j<=i else HAIR)
        self.box(0,640,W,80,INK)
        self.text(d['title'],56,691,29,PAPER,w=641)
        self.text(CHAPTERS[i],1218,691,28,YELLOW,align='right')
        if i==0:
            self.box(766,142,462,423,self.t,24)
            self.diagram(772,208,450)
            self.text('今日の問い',58,204,34,self.a)
            self.para(d['hook'],56,294,51,668,3,78)
            self.text(CREDIT,58,567,22,MUTED)
        elif i<=3:
            for j,(k,_,__) in enumerate(d['points']):
                y=148+j*73
                current=j==i-1
                if current:self.box(46,y-3,404,66,self.a,12)
                self.text(str(j+1).zfill(2),62,y+40,25,PAPER if current else MUTED)
                self.text(k,120,y+41,29,PAPER if current else MUTED,w=311)
            self.diagram(88,363,300)
            self.line(486,153,486,574,HAIR,2)
            k,s,_=d['points'][i-1]
            self.text(k,542,239,53,self.a,w=680)
            self.box(544,269,89,8,YELLOW)
            self.para(s,544,350,40,665,4,60)
        elif i==4:
            self.text(d['caption'],65,165,39,self.a,w=1150)
            self.table(64,197,1152,65,29)
            self.para(d['demo'],68,526,34,1146,3,42)
        elif i==5:
            self.box(0,94,W,546,self.t)
            self.text('力だめし    /    プリント  4',70,192,31,self.a)
            self.para(d['quiz'][-1][0],70,283,49,1134,3,74)
            if count:
                self.text('あと '+str(count)+' 秒',68,563,35,self.a)
                for j in range(6):self.box(282+j*150,537,138,24,self.a if j<count else HAIR,7)
            else:
                self.text('頭の中で答えを組み立てよう。',70,563,31,MUTED)
        else:
            _,ans,why=d['quiz'][-1]
            self.text('答え合わせ',62,176,33,self.a)
            self.box(62,208,1156,142,self.t,18)
            self.para(ans,92,274,45,1090,2,55)
            self.para(why,69,427,38,1137,3,55)
            self.text('プリントの解答と照らし合わせて、理由まで確認しよう。',68,598,25,MUTED)

def slide(n,d,i,p,count=None):
    surface=sk.Surface(W,H)
    Frame(surface.getCanvas(),n,d).render(i,count)
    surface.makeImageSnapshot().save(str(p),sk.kPNG,60)

def execute(*args,cwd=None):
    return subprocess.check_output(list(map(str,args)),cwd=cwd)

def render(n,d,path):
    WORK.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=WORK) as folder:
        root=Path(folder)
        clips,receipt=segments(n,d)
        timeline=['ffconcat version 1.0']
        chapters=[';FFMETADATA1']
        audio=[]
        ticks=0
        offsets=[]
        def append(i,length,count=None):
            nonlocal ticks
            image=f's{i}_{count or 0}.png'
            slide(n,d,i,root/image,count)
            timeline.extend(['file '+image,f'duration {length/FPS:.2f}'])
            ticks+=length
        for i,x in enumerate(clips):
            start=ticks
            offsets.append(ticks/FPS)
            margin=2 if i!=6 else 5
            extra=7 if i!=6 else 21
            length=math.ceil(len(x)*FPS/SR)+margin+extra
            append(i,length)
            if i==5:
                for count in range(6,0,-1):append(i,FPS,count)
            chapters.extend(['[CHAPTER]',f'TIMEBASE=1/{FPS}',f'START={start}',f'END={ticks}','title='+CHAPTERS[i]])
            data=np.zeros((ticks-start)*(SR//FPS),np.int16)
            at=margin*(SR//FPS)
            data[at:at+len(x)]=x
            audio.append(data)
        timeline.append('file s6_0.png')
        (root/'stills.txt').write_text('\n'.join(timeline)+'\n')
        (root/'chapters.txt').write_text('\n'.join(chapters)+'\n')
        wavfile.write(root/'audio.wav',SR,np.concatenate(audio))
        execute('ffmpeg','-nostdin','-loglevel','error','-y','-filter_threads','1','-threads','1',
                '-f','concat','-i','stills.txt','-i','audio.wav','-i','chapters.txt',
                '-map','0:v','-map','1:a','-map_chapters','2','-vf',f'fps={FPS},format=yuv420p',
                '-c:v','libx264','-threads','2','-preset','veryfast','-tune','stillimage',
                '-crf','18','-g',str(3*FPS),'-c:a','aac','-b:a','112k',
                '-metadata','title='+d['title'],'-metadata','artist='+CREDIT,
                '-movflags','+faststart','-t',ticks/FPS,path,cwd=root)
        import json
        meta=json.loads(execute('ffprobe','-v','error','-show_chapters','-show_streams','-of','json',path))
        v,a=meta['streams'][:2]
        assert (v['width'],v['height'],v['codec_name'],a['codec_name'])==(W,H,'h264','aac')
        assert len(meta['chapters'])==7 and abs(float(v['duration'])-ticks/FPS)<.15
        execute('ffmpeg','-v','error','-xerror','-threads','1','-i',path,'-map','0:v','-f','null','-')
        decoded=np.frombuffer(execute('ffmpeg','-v','error','-i',path,'-map','0:a','-f','s16le','-'),dtype='<i2')
        for j,t in enumerate(offsets):
            u=int(t*SR)
            assert np.max(abs(decoded[u:u+len(clips[j])]))>400
        end=int(offsets[6]*SR)
        assert np.max(abs(decoded[end-5*SR:end-SR]))<100
        return dict(seconds=ticks/FPS,chapters=offsets,voice=CREDIT,**receipt)
