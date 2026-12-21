"""Run a single stream or a subset. A failed unit does not block other units."""
import argparse, fcntl, traceback
from jobs import *

def run(kind,n,force):
    p=path(n,kind)
    with p.with_suffix('.lock').open('a') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            print('busy',kind,n,flush=True)
            return False
        job=read(p)
        out=ROOT/job['output']
        code=['design','ill_a' if n<=16 else 'ill_b','jobs']
        code+=['worksheet'] if kind=='print' else ['narration','movie','takes','gemini']
        files=[lesson_path(n)]+[ROOT/f'production/{k}.py' for k in code]
        if kind=='video':
            report=WORK/f'gemini/{n:02}.cuts.json'
            if not report.exists() or read(report)['status']!='verified':
                print('waiting for approved take',n,flush=True)
                return False
            files.append(report)
        identity=hashlib.sha256(''.join(map(sha,files)).encode()).hexdigest()
        if (not force and job['status']=='done' and job.get('input_sha256')==identity
                and out.is_file() and sha(out)==job['sha256']):
            print('cached',job['id'],flush=True)
            return True
        print('start',job['id'],flush=True)
        job.update(status='running',input_sha256=identity)
        write(p,job)
        try:
            if kind=='print':from worksheet import render
            else:from movie import render
            out.parent.mkdir(exist_ok=True)
            tmp=out.with_name('.'+out.name+'.tmp'+out.suffix)
            info=render(n,lesson(n),tmp)
            tmp.replace(out)
            job.update(status='done',sha256=sha(out),**info)
            job.pop('error',None)
            print('done',job['id'],info,flush=True)
        except Exception as exc:
            traceback.print_exc()
            job.update(status='failed',error=type(exc).__name__)
        write(p,job)
        return job['status']=='done'

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('kind',choices=['print','video'])
    ap.add_argument('units',nargs='*',type=int)
    ap.add_argument('--force',action='store_true')
    a=ap.parse_args()
    if any(not 1<=n<=32 for n in a.units):ap.error('use sequence numbers 01..32')
    init()
    results=[run(a.kind,n,a.force) for n in (a.units or range(1,33))]
    print(sum(results),'/',len(results),flush=True)
    if not all(results):raise SystemExit(1)
