"""Split a bilingual take on quiet gaps and check each line with offline ASR."""
from difflib import SequenceMatcher
from functools import lru_cache
import io
import json
import os
from pathlib import Path
import re
import wave

import numpy as np
from scipy.signal import resample_poly
import record as r

MODEL = 'sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17'


@lru_cache
def recognizer(lang):
    import sherpa_onnx
    root = Path(os.environ['EN32_WORK']) / MODEL
    return sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=str(root/'model.int8.onnx'), tokens=str(root/'tokens.txt'),
        language=lang, num_threads=2)


@lru_cache
def kana():
    import pykakasi
    return pykakasi.kakasi()


def normalize(text, lang):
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


@lru_cache
def second_recognizer(lang):
    import sherpa_onnx
    root = Path(os.environ['EN32_WHISPER_DIR'])
    return sherpa_onnx.OfflineRecognizer.from_whisper(
        encoder=str(root/'base-encoder.int8.onnx'), decoder=str(root/'base-decoder.int8.onnx'),
        tokens=str(root/'base-tokens.txt'), language=lang, num_threads=1)


def second_score(clip, line):
    lang = line['lang']
    engine = second_recognizer(lang)
    stream = engine.create_stream()
    stream.accept_waveform(16000, resample_poly(clip.astype('float32')/32768, 2, 3))
    engine.decode_stream(stream)
    heard = stream.result.text
    return heard, compare_transcript(line, heard)


def compare_transcript(line, heard):
    # Only expand letters actually transcribed. Do not fill in omitted sounds from the script.
    lang = line['lang']
    if lang == 'ja' and 'エスブイ' in line['voice']:
        heard = heard.upper().translate(str.maketrans({'S':'エス','V':'ブイ','O':'オー','C':'シー'}))
    a,b = (normalize(t,lang) for t in (line['voice'],heard))
    return round(SequenceMatcher(None,a,b).ratio(),4)


def minimum(lang):
    return .9 if lang == 'en' else .75


def split(pcm, lines):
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
                if span > 1950:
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
    report = []
    for line, (prev, start), (end, nxt) in zip(lines, chosen, chosen[1:]):
        left = max((prev+start)//2, start-14)*hop
        right = min((end+nxt)//2, end+18)*hop
        clip = samples[left:right]
        if len(clip) < .4*r.RATE or len(clip) > 20*r.RATE:
            raise r.RecordingError('Unexpected clip length')
        heard, similarity = score(clip, line)
        row = dict(lang=line['lang'], audio=line['audio'], start=left, end=right,
                   heard=heard, similarity=similarity)
        if similarity < minimum(line['lang']) and os.environ.get('EN32_WHISPER_DIR'):
            alt, value = second_score(clip, line)
            row.update(primary_heard=heard, primary_similarity=similarity,
                       whisper_heard=alt, whisper_similarity=value)
            if value > similarity:
                row.update(heard=alt, similarity=value)
        report.append(row)
    return report


def check_retakes(lines, report, folder):
    """Recheck only rejected lines with separately recorded, matching WAVs. No API calls."""
    replacements = {}
    for c, row in zip(lines, report, strict=True):
        if row['similarity'] >= minimum(c['lang']) or not r.ready(c, folder):
            continue
        stem = folder / c['audio']
        data = stem.with_suffix('.wav').read_bytes()
        receipt = json.loads(stem.with_suffix('.json').read_bytes())
        if r._sha(data) != receipt['sha256']:
            raise r.RecordingError('Retake changed during verification')
        samples = np.frombuffer(r._pcm(data), dtype='<i2')
        if not .4 * r.RATE <= len(samples) <= 20 * r.RATE:
            raise r.RecordingError('Unexpected retake length')
        heard, value = score(samples, c)
        if value < minimum(c['lang']):
            continue
        result = dict(heard=heard, similarity=value, start=0, end=len(samples),
                      retake_sha256=receipt['sha256'], original=row.copy())
        if os.environ.get('EN32_WHISPER_DIR'):
            alt, other = second_score(samples, c)
            if other < minimum(c['lang']):
                continue
            result.update(whisper_heard=alt, whisper_similarity=other)
        row.clear()
        row.update(lang=c['lang'], audio=c['audio'], **result)
        replacements[c['audio']] = (data, receipt)
    return replacements


def check(report):
    scores = [row['similarity'] for row in report]
    if (not scores or np.mean(scores) < .90 or any(row["similarity"] < minimum(row["lang"])
                                     for row in report)):
        raise r.RecordingError('Speech mismatch. Inspect batch report before rendering.')


def wav_bytes(raw):
    out = io.BytesIO()
    with wave.open(out, 'wb') as w:
        w.setparams((1, 2, r.RATE, 0, 'NONE', 'not compressed'))
        w.writeframes(raw)
    return out.getvalue()


def request(lines):
    voice = '\n\n'.join(c['voice'] for c in lines)
    return dict(lang='batch', voice=voice, audio=r.key('batch', voice))


def capture(n, folder, api_key, wait, collect):
    takes = folder/'takes'
    takes.mkdir(exist_ok=True)
    manifest = takes/f'{n:02}.plan.json'
    cues = {c['audio']: c for c in r.script(r.lesson(n)) if 'audio' in c}
    if all(r.ready(c, folder) for c in cues.values()):
        return
    if not manifest.exists():
        missing = [k for k, c in cues.items() if not r.ready(c, folder)]
        if not missing:
            return
        r._update(manifest, dict(script=list(cues), missing=missing))
    plan = json.loads(manifest.read_bytes())
    if plan['script'] != list(cues):
        raise r.RecordingError('Batch script changed')
    lines = [cues[k] for k in plan['missing']]
    take = request(lines)
    print(f'EN32-{n:02} batch {len(lines)} lines, {len(cues)-len(lines)} cached', flush=True)
    for c in lines:
        if not r.ready(c, folder):
            wait(c, folder)
            if (folder/(c['audio']+'.wav')).exists():
                raise r.RecordingError('Orphan audio requires inspection')
    collect(take, takes, api_key)
    return take, lines, cues


def verify(n, folder, captured):
    if captured is None:
        return
    take, lines, cues = captured
    takes = folder/'takes'
    if not r.ready(take, takes):
        raise r.RecordingError('Unverified take')
    source = json.loads((takes/(take['audio']+'.json')).read_bytes())
    pcm = r._pcm((takes/(take['audio']+'.wav')).read_bytes())
    report = split(pcm, lines)
    replacements = check_retakes(lines, report, takes/'retakes')
    r._update(takes/f'{n:02}.cuts.json', dict(source=take['audio'], report=report))
    check(report)
    for c, row in zip(lines, report, strict=True):
        if r.ready(c, folder):
            continue
        marker = folder/(c['audio']+'.json')
        if c['audio'] in replacements:
            data, receipt = replacements[c['audio']]
            receipt.update(cut=row, replaces_take=take['audio'])
        else:
            raw = pcm[2*row['start']:2*row['end']]
            data = wav_bytes(raw)
            receipt = dict(r._identity(c), endpoint='developer', status='ready',
                           received=r._now(), frames=len(raw)//2, sha256=r._sha(data),
                           source=take['audio'], source_sha256=source['sha256'],
                           source_request_sha256=source['request_sha256'], cut=row)
        with marker.with_suffix('.wav').open('xb') as out:
            r._store(out, data)
        r._update(marker, receipt)
    if not all(r.ready(c, folder) for c in cues.values()):
        raise r.RecordingError('Unverified lesson')
    print('Batch verified', n, 'minimum similarity', min(x['similarity'] for x in report), flush=True)


def produce(n, folder, api_key, wait, collect):
    verify(n, folder, capture(n, folder, api_key, wait, collect))
