"""Offline end-to-end checks of a delivered chaptered science video against its original speech."""
import argparse
import json
import subprocess

import numpy as np

from jobs import ROOT, lesson, path, read, sha
from narration import CREDIT, SR, segments


def audit(n):
    job = read(path(n, 'video'))
    movie = ROOT / job['output']
    assert job['status'] == 'done' and sha(movie) == job['sha256']
    clips, receipt = segments(n, lesson(n))
    assert all(job[k] == v for k, v in receipt.items())
    info = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_chapters', '-show_streams', '-show_format',
        '-of', 'json', str(movie)]))
    assert info['format']['tags']['artist'] == job['voice'] == CREDIT
    v, a = info['streams'][:2]
    assert (v['codec_name'], v['width'], v['height']) == ('h264', 1280, 720)
    assert a['codec_name'] == 'aac' and int(a['sample_rate']) == SR and a['channels'] == 1
    assert all(abs(float(s['duration']) - job['seconds']) < .15 for s in (v, a))
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-xerror', '-i', str(movie),
                                   '-map', '0:a', '-f', 's16le', '-'])
    audio = np.frombuffer(raw, dtype='<i2').astype('float32')
    assert len(info['chapters']) == len(clips) == len(job['chapters']) == 7
    correlations = []
    for i, (chapter, start, clip) in enumerate(zip(info['chapters'], job['chapters'], clips)):
        assert abs(float(chapter['start_time']) - start) < .01
        # The spoken track starts two frames into each chapter, five for the answer.
        at = round((start + (1 if i == 6 else .4)) * SR)
        assert at + len(clip) <= round(float(chapter['end_time']) * SR)
        x = clip.astype('float32')
        y = audio[at:at+len(x)]
        similarity = np.dot(x, y) / np.sqrt(np.dot(x, x) * np.dot(y, y))
        assert similarity > .97, (n, i, similarity)
        correlations.append(float(similarity))
    end = round(job['chapters'][-1]*SR)
    assert np.max(abs(audio[end-6*SR:end])) < 100
    print(f"{n:02}  {job['seconds']:5.1f}s  min audio correlation {min(correlations):.5f}", flush=True)
    return job


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('numbers', nargs='*', type=int)
    jobs = [audit(n) for n in (parser.parse_args().numbers or range(1, 33))]
    assert len(set(j['request_sha256'] for j in jobs)) == len(jobs)
    scores = [v for j in jobs for v in j['similarities']]
    print(len(jobs), 'videos', len(scores), 'chapters', round(sum(j['seconds'] for j in jobs),1),
          'seconds, ASR similarity mean', round(np.mean(scores),4), 'min', min(scores))
