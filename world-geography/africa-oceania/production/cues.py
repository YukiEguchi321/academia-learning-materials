"""Align Japanese sentence captions within a verified chapter, entirely offline."""
import re

from align import split
from narration import SR


def _lines(scene):
    captions = scene['subs']
    readings = (re.findall(r'[^。！？]+[。！？]?', scene['speech'])
                if 'speech' in scene else captions)
    if not captions or len(readings) != len(captions):
        raise ValueError('Need one reading per caption')
    return [dict(lang='ja', voice=text, audio=None) for text in readings]


def starts(clip, scene):
    """Seconds within this clip. Show sentence one throughout the lead-in."""
    rows = split(clip.tobytes(), _lines(scene), transcribe=False)
    # split puts each boundary in a quiet gap, at most 140 ms before speech.
    return [0.0] + [row['start']/SR for row in rows[1:]]


def check(n):
    """Independently recognize each displayed caption's exact time interval."""
    from align import score
    from jobs import lesson
    from narration import segments
    data = lesson(n)
    clips, _ = segments(n, data)
    scores = []
    for i, (clip, scene) in enumerate(zip(clips, data['scenes'], strict=True), 1):
        times = starts(clip, scene)
        cuts = [round(t*SR) for t in times] + [len(clip)]
        for t, a, b, line in zip(times, cuts[:-1], cuts[1:], _lines(scene), strict=True):
            heard, similarity = score(clip[a:b], line)
            print(f'{n}.{i:02} {t:5.2f}s {similarity:.3f} {heard}', flush=True)
            scores.append(similarity)
    print(f'{n} captions={len(scores)} mean={sum(scores)/len(scores):.3f} min={min(scores):.3f}')
    return min(scores) >= .75 and sum(scores)/len(scores) >= .88


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('numbers', nargs='+', type=int, choices=(1, 2))
    failed = [n for n in parser.parse_args().numbers if not check(n)]
    if failed:
        raise SystemExit(f'Review caption intervals for {failed}')
