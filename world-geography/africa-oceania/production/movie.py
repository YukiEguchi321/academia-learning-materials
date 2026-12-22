"""Render two independent captioned MP4 lessons and verify their decoded tracks."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import tempfile
from bisect import bisect_right

import numpy as np
from scipy.io import wavfile
import skia as sk

from cues import starts
from frames import picture, W, H
from jobs import WORK, lesson, dest, write
from narration import SR, CREDIT, segments

FPS = 25
SAMPLES = SR // FPS
LEAD = 8
THINK = 8
assert SR % FPS == 0

def run(*args, cwd=None):
    return subprocess.check_output(list(map(str,args)), cwd=cwd)

def stamp(tick):
    ms = round(tick * 1000/FPS)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}.{ms%1000:03}'

def emphasis(n, i, offsets, length):
    # Move the highlight at the relevant clause, not on each caption change.
    part = offsets[1]
    return {
        (1,3): [round(part*.45), part],
        (1,5): [part, round(part+.43*(length-part))],
        (1,9): [round(part+.28*(length-part)), round(part+.5*(length-part))],
        (1,11): offsets[1:],
        (2,4): [round(part*.40), part],
        (2,6): [round(part*.58), part],
        (2,9): [round(part*.57), part],
    }[(n,i)]

def check(path, audio, spans, chapter_rows, pause):
    metadata=json.loads(run('ffprobe','-v','error','-show_chapters','-show_streams','-of','json',path))
    v,a=metadata['streams'][:2]
    assert (v['width'],v['height'],v['codec_name'],a['codec_name'],int(a['sample_rate']))==(W,H,'h264','aac',SR)
    ticks=len(audio)//SAMPLES
    assert abs(float(v['duration'])-ticks/FPS)<.05
    assert abs(float(a['duration'])-ticks/FPS)<.05
    assert len(metadata['chapters'])==len(chapter_rows)==12
    for actual,row in zip(metadata['chapters'],chapter_rows):
        assert abs(float(actual['start_time'])-row['time'])<.005 and actual['tags']['title']==row['title']
    run('ffmpeg','-nostdin','-v','error','-xerror','-i',path,'-map','0:v','-map','0:a','-f','null','-')
    decoded=np.frombuffer(run('ffmpeg','-nostdin','-v','error','-i',path,'-map','0:a','-f','s16le','-'),dtype='<i2')
    scores=[]
    for u,v in spans:
        ref=audio[u:v].astype('float64')
        got=decoded[u:v].astype('float64')
        assert len(ref)==len(got) and np.max(abs(got))>400
        scores.append(float(np.corrcoef(ref,got)[0,1]))
    assert min(scores)>.97, scores
    assert np.max(np.abs(decoded[pause*SAMPLES+SR:(pause+THINK*FPS)*SAMPLES-SR].astype(float)))<60
    return round(min(scores),5)

def render(n):
    d=lesson(n)
    clips,receipt=segments(n,d)
    WORK.mkdir(parents=True,exist_ok=True)
    output=dest(n)
    with tempfile.TemporaryDirectory(dir=WORK) as folder:
        root=Path(folder)
        concat=['ffconcat version 1.0']
        bookmarks=[';FFMETADATA1']
        vtt=['WEBVTT','']
        audio,spans,chapter_rows=[],[],[]
        tick=0
        pause=None
        for i,(clip,q) in enumerate(zip(clips,d['scenes'],strict=True)):
            kind=q['visual']
            speech=LEAD+math.ceil(len(clip)/SAMPLES)
            duration=speech+(64 if i==len(clips)-1 else 18)
            times=starts(clip,q)
            offsets=[0]+[LEAD+round(v*FPS) for v in times[1:]]
            highlights=emphasis(n,i,offsets,speech) if kind=='chain' else []
            if kind=='ask':
                pause=tick+duration
                duration+=THINK*FPS
            end=tick+duration
            bookmarks.extend(['[CHAPTER]',f'TIMEBASE=1/{FPS}',f'START={tick}',f'END={end}','title='+q['title']])
            chapter_rows.append(dict(time=tick/FPS,title=q['title']))
            block=np.zeros(duration*SAMPLES,dtype='<i2')
            block[LEAD*SAMPLES:LEAD*SAMPLES+len(clip)]=clip
            audio.append(block)
            spans.append(((tick+LEAD)*SAMPLES,(tick+LEAD)*SAMPLES+len(clip)))
            text_end=duration-THINK*FPS if kind=='ask' else duration
            for start,stop,caption in zip(offsets,offsets[1:]+[text_end],q['subs'],strict=True):
                vtt.extend([f'{stamp(tick+start)} --> {stamp(tick+stop)}',caption,''])
            events=set(offsets+highlights+[duration])
            if kind in ('migration','bars'):
                events.update(range(1,21))
            if kind=='ask':
                events.update(range(text_end,duration,FPS))
            ordered=sorted(events)
            for t,stop in zip(ordered,ordered[1:]):
                j=bisect_right(offsets,t)-1
                step=bisect_right(highlights,t)
                count=(duration-t)//FPS if kind=='ask' and t>=text_end else 0
                progress=1-(1-min(1,(t+1)/21))**3
                name=f'{i:02}-{t}.png'
                picture(n,d,i,j,step,count,progress).save(str(root/name),sk.kPNG,90)
                concat.extend(['file '+name,f'duration {(stop-t)/FPS:.2f}'])
            tick=end
        concat.append('file '+name)
        (root/'stills.txt').write_text('\n'.join(concat)+'\n')
        (root/'chapters.txt').write_text('\n'.join(bookmarks)+'\n')
        soundtrack=np.concatenate(audio)
        wavfile.write(root/'audio.wav',SR,soundtrack)
        print(d['region'], tick/FPS, 's', len(concat)//2, 'frames to encode',flush=True)
        path=root/'lesson.mp4'
        run('ffmpeg','-nostdin','-loglevel','error','-y','-filter_threads','1','-threads','1',
            '-f','concat','-i','stills.txt','-i','audio.wav','-i','chapters.txt',
            '-map','0:v','-map','1:a','-map_chapters','2','-vf',f'fps={FPS},format=yuv420p',
            '-c:v','libx264','-threads','2','-preset','veryfast','-tune','stillimage',
            '-crf','18','-g',str(4*FPS),'-c:a','aac','-b:a','112k',
            '-metadata','title=世界地理　'+d['region'],'-metadata','artist='+CREDIT,
            '-movflags','+faststart','-t',tick/FPS,path,cwd=root)
        quality=check(path,soundtrack,spans,chapter_rows,pause)
        (output/'lesson.mp4').write_bytes(path.read_bytes())
        (output/'lesson.vtt').write_text('\n'.join(vtt),encoding='utf-8')
        write(WORK/f'{n:02}.qa.json',dict(**receipt,seconds=tick/FPS,correlation_min=quality,chapters=chapter_rows,
                                     pause=pause/FPS,think_seconds=THINK))
        print(d['region'], 'verified',quality,flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('numbers',nargs='+',type=int,choices=(1,2))
    errors=[]
    for n in ap.parse_args().numbers:
        try:render(n)
        except Exception:
            import traceback
            traceback.print_exc()
            errors.append(n)
    if errors:raise SystemExit(f'Review {errors}')
