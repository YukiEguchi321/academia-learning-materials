"""Record only the seven approved paragraphs per science unit. Run with --record."""
import argparse
import fcntl
import os
from jobs import WORK,lesson
import gemini as g

FOLDER=WORK/'gemini'
def script(d):
    parts=[d['hook'],*(p[2] for p in d['points']),d['say'],d['ask'],d['solve']]
    pronunciation={
        '葉が光合成で酸素を八つくり、':'葉が光合成でつくった酸素の量を八とします。',
        '端から三割':'ゼロから最大値までの三割',
        '三行目では逆転しますね。':'三行目は千八百ジュールで、一行目よりも多くなります。',
        '磁石を止めたままでは':'コイルも磁石も動かさなければ',
        '葉の表':'葉のおもて','海風':'うみかぜ','陸風':'りくかぜ','ワット時':'ワットじ',
        '寒気':'かんき','同じ15分なのに、900や0.25をかけるのはなぜ？':
        '同じ十五分なのに、九百をかけたり、れいてんにごをかけたりするのはなぜ？',
    }
    for word,reading in pronunciation.items():
        parts=[t.replace(word,reading) for t in parts]
    return parts

def request(d):
    parts=script(d)
    assert len(parts)==7 and all(0<len(p.strip())<150 and '\n' not in p for p in parts)
    text='\n\n'.join(parts)
    return dict(lang='ja',voice=text,audio=g.key('ja',text))

def record(n):
    c=request(lesson(n))
    print(g._now(),'science',n,c['audio'],flush=True)
    if g.ready(c,FOLDER):
        print('cached',n,flush=True)
        return
    g.collect(c,FOLDER,os.environ['GEMINI_API_KEY'])

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--record',required=True,action='store_true')
    ap.add_argument('numbers',nargs='+',type=int,choices=range(1,33))
    args=ap.parse_args()
    if not os.environ.get('GEMINI_API_KEY'):raise SystemExit('Missing key')
    FOLDER.mkdir(exist_ok=True,parents=True)
    with (FOLDER/'record.lock').open('a') as fp:
        fcntl.flock(fp,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for n in args.numbers:record(n)
