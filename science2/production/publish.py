"""Render, validate and optionally push each science unit from a dedicated checkout."""
import argparse, fcntl, subprocess, time
from catalog import catalog
from jobs import *
from run import run

BRANCH='science2-production'
def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT,text=True,timeout=360).strip()

def push():
    delay=30
    while True:
        try:
            target=git('rev-parse','HEAD')
            remote=git('ls-remote','--exit-code','origin','refs/heads/'+BRANCH).split()[0]
            if target==remote:return
            if subprocess.call(['git','merge-base','--is-ancestor',remote,target],cwd=ROOT)!=0:
                raise RuntimeError('Unexpected remote update')
            git('push','origin',target+':refs/heads/'+BRANCH)
        except (subprocess.TimeoutExpired,subprocess.CalledProcessError):
            print('GitHub retry in',delay,flush=True)
            time.sleep(delay)
            delay=min(900,delay*2)

def ready(n):
    from narration import script
    cache=WORK/'voice'
    return all((cache/(hashlib.sha256(('metan2-1.03-'+s).encode()).hexdigest()+'.wav')).exists()
               for s in script(lesson(n)))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('kind',choices=['print','video'])
    ap.add_argument('--push',action='store_true')
    ap.add_argument('--preparing',type=int,nargs='+',default=[],help='wait for these local narration workers')
    a=ap.parse_args()
    WORK.mkdir(exist_ok=True,parents=True)
    with (WORK/(a.kind+'.lock')).open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if a.push:
            if git('branch','--show-current')!=BRANCH:raise RuntimeError('Use dedicated science checkout')
            push()
        pending=list(range(1,33))
        failures=[]
        while pending:
            n=pending[0]
            if a.kind=='video' and any(Path(f'/proc/{pid}').is_dir() for pid in a.preparing):
                n=next((k for k in pending if ready(k)),None)
                if n is None:
                    time.sleep(5)
                    continue
            pending.remove(n)
            if not run(a.kind,n,False):
                failures.append(n)
                continue
            with (WORK/'publication.lock').open('a') as pub:
                fcntl.flock(pub,fcntl.LOCK_EX)
                catalog()
                if a.push:
                    paths=[read(path(n,a.kind))['output'],f'queue/{a.kind}/{n:02}.json','README.md']
                    git('add','--',*paths)
                    if git('diff','--cached','--name-only','--',*paths):
                        git('commit','-m',f'Publish science {a.kind} {n:02} after validation','--',*paths)
                        push()
                        print('GitHub verified',n,git('rev-parse','--short','HEAD'),flush=True)
        if failures:raise SystemExit('Review units '+str(failures))
        print(a.kind,'32/32 complete',flush=True)

if __name__=='__main__':main()
