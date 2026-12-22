"""Send just one original narration per region. Paid, opt-in step."""
import argparse, os
from jobs import WORK, lesson
import gemini as g

FOLDER=WORK/'takes'

def script(d):
    return [s.get('speech',''.join(s['subs'])) for s in d['scenes']]

def request(d):
    text='\n\n'.join(script(d))
    return dict(lang='ja',voice=text,audio=g.key('ja',text))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--record',action='store_true',required=True)
    ap.add_argument('numbers',nargs='+',type=int,choices=(1,2))
    args=ap.parse_args()
    FOLDER.mkdir(parents=True,exist_ok=True)
    for n in args.numbers:
        g.collect(request(lesson(n)),FOLDER,os.environ['GEMINI_API_KEY'])
