"""Split a Japanese take on quiet gaps and check each line with offline ASR."""
from difflib import SequenceMatcher
from functools import lru_cache
import time
import os
from pathlib import Path
import re

import numpy as np
from scipy.signal import resample_poly
import gemini as r
from jobs import WORK, lesson, write, read
from takes import request, FOLDER, script

MODEL = 'sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17'


REVIEWED = {
    '221c807f105d824f700ec9d316e9533a51140e33eb4236348caca12592a4963e': (9787,9824),
    'e6da6d1ec1d116ca535b94e0d5019226981fc5b84453891609a47ffcb4ffc0e9': (11680,11703),
}

@lru_cache
def recognizer(lang):
    import sherpa_onnx
    root = Path(os.getenv('GEO_MODEL_DIR', WORK)) / MODEL
    return sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=str(root/'model.int8.onnx'), tokens=str(root/'tokens.txt'),
        language=lang, num_threads=1)


@lru_cache
def kana():
    import pykakasi
    return pykakasi.kakasi()


def normalize(text, lang):
    text = text.translate(str.maketrans("0123456789","零一二三四五六七八九"))
    if lang == 'ja':
        text = ''.join(item['hira'] for item in kana().convert(text))
    return re.sub(r'[\W_]', '', text.lower())


def score(samples, line):
    lang = line['lang']
    engine = recognizer(lang)
    stream = engine.create_stream()
    stream.accept_waveform(16000, resample_poly(samples.astype('float32')/32768, 2, 3))
    engine.decode_stream(stream)
    heard = stream.result.text
    a, b = (normalize(s, lang) for s in (line['voice'], heard))
    return heard, round(SequenceMatcher(None, a, b).ratio(), 4)


def split(pcm, lines, *, transcribe=True):
    """Find a monotone assignment of pauses with plausible line durations."""
    samples = np.frombuffer(pcm, dtype='<i2')
    hop = r.RATE // 100
    rms = np.sqrt(np.mean(samples[:samples.size//hop*hop].astype(float).reshape(-1, hop)**2, axis=1))
    active = np.flatnonzero(rms > max(45, np.percentile(rms, 95)*.022))
    gaps = [(int(a)+1, int(b)) for a, b in zip(active, active[1:]) if b-a > 12]
    if len(gaps) < len(lines)-1 or not len(active):
        raise r.RecordingError('Insufficient pauses for batch split')
    edges = [(0, int(active[0])), *gaps, (int(active[-1])+1, len(rms))]
    durations = []
    for line in lines:
        text = line['voice']
        length = len(normalize(text, line['lang']))
        if line['lang'] == 'ja':
            durations.append(10*length+13*sum(text.count(c) for c in '、。')+12)
        else:
            durations.append(5.5*length+40)
    # Estimate overall speech rate after removing the longest inter-line gaps.
    pauses = sorted((b-a for a, b in gaps), reverse=True)
    scale = (int(active[-1])-int(active[0])+1-sum(pauses[:len(lines)-1])) / sum(durations)
    states = {0: (0.0, [0])}
    for i, duration in enumerate(durations):
        remaining = len(lines)-1-i
        paths = {}
        for j, (cost, path) in states.items():
            for k in range(j+1, len(edges)-remaining):
                if not remaining and k != len(edges)-1:
                    continue
                span = edges[k][0]-edges[j][1]
                if span > 2400:
                    break
                if span < 22:
                    continue
                pause = min(edges[k][1]-edges[k][0], 95)
                weight = (np.log(span/(duration*scale))/.25)**2 - pause*.06
                if k not in paths or paths[k][0] > cost + weight:
                    paths[k] = (cost + weight, path+[k])
        states = paths
    if not states:
        raise r.RecordingError('Cannot align take to script')
    chosen = [edges[k] for k in states[len(edges)-1][1]]
    # The TTS sometimes pauses longer at a comma than at the paragraph break.
    # These two reviewed overrides are exact to the original PCM only.
    fix = REVIEWED.get(r._sha(pcm))
    if fix and len(lines)==12:
        assert fix in gaps
        chosen[9] = fix
    report = []
    for line, (prev, start), (end, nxt) in zip(lines, chosen, chosen[1:]):
        left = max((prev+start)//2, start-14)*hop
        right = min((end+nxt)//2, end+18)*hop
        clip = samples[left:right]
        if len(clip) < .4*r.RATE or len(clip) > 25*r.RATE:
            raise r.RecordingError('Unexpected clip length')
        heard, similarity = score(clip, line) if transcribe else ("",None)
        report.append(dict(lang=line['lang'], audio=line['audio'], start=left, end=right,
                           heard=heard, similarity=similarity))
    return report


def kanji_integer(match):
    """Expand recognizer digits for integer comparison with the reading script."""
    n = int(match[0])
    if n >= 100000 or match[0].startswith('0'):
        return match[0]
    result = ''
    for i, unit in enumerate(('万', '千', '百', '十', '')):
        v, n = divmod(n, 10**(4-i))
        if v:
            if v != 1 or unit in ('万', ''):
                result += '〇一二三四五六七八九'[v]
            result += unit
    return result


def check_large_number(pcm, row, line):
    """Use a slower offline ASR pass for ambiguous large integers, never modify the recording."""
    import subprocess
    raw = pcm[2*row['start']:2*row['end']]
    slowed = subprocess.check_output(['ffmpeg','-v','error','-f','s16le','-ar',str(r.RATE),
        '-ac','1','-i','pipe:0','-af','atempo=0.78','-f','s16le','pipe:1'],input=raw)
    heard, _ = score(np.frombuffer(slowed,dtype='<i2'),line)
    expanded = re.sub(r'[0-9]+',kanji_integer,heard)
    large = re.findall(r'[一二三四五六七八九]万[一二三四五六七八九千百十]*',line['voice'])
    if not large or not all(n in expanded for n in large):
        return
    a,b = (normalize(t,'ja') for t in (line['voice'],expanded))
    similarity = round(SequenceMatcher(None,a,b).ratio(),4)
    if similarity > row['similarity']:
        row.update(original_heard=row['heard'],original_similarity=row['similarity'],
                   heard=heard,similarity=similarity,recognition_tempo=0.78)


def process(n):
    d=lesson(n)
    c=request(d)
    if not r.ready(c,FOLDER):
        raise r.RecordingError('No verified recording')
    wav=(FOLDER/(c['audio']+'.wav')).read_bytes()
    lines=[dict(voice=t,lang='ja',audio=r.key('ja',t)) for t in script(d)]
    pcm=r._pcm(wav)
    report=split(pcm,lines)
    for row, line in zip(report,lines,strict=True):
        if row['similarity'] < .75 and '万' in line['voice']:
            check_large_number(pcm,row,line)
    scores=[s['similarity'] for s in report]
    status='verified' if len(report)==len(lines) and min(scores)>=.75 and np.mean(scores)>=.88 else 'review'
    write(FOLDER/f'{n:02}.cuts.json',dict(take=c['audio'],sha256=r._sha(wav),status=status,report=report))
    print(n,status,'avg',round(np.mean(scores),3),'min',min(scores),flush=True)
    for t,rec in zip(lines,report):
        if rec['similarity']<.85:print(t['voice'],rec['heard'],flush=True)

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--follow',type=int,help="PID of takes.py")
    ap.add_argument('numbers',nargs='+',type=int,choices=(1,2))
    args=ap.parse_args()
    failures=[]
    for n in args.numbers:
        try:
            while args.follow and Path(f'/proc/{args.follow}').exists() and not r.ready(request(lesson(n)),FOLDER):
                time.sleep(2)
            process(n)
        except Exception as e:
            print(n,'failed',type(e).__name__,flush=True)
            failures.append(n)
    if failures:raise SystemExit(f'Review {failures}')
