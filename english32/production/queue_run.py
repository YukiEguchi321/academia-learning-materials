"""Process individual numbered Git jobs. Rendering never contacts the speech API."""
import argparse,subprocess,sys,json,hashlib
from concurrent.futures import ThreadPoolExecutor
from jobs import ROOT,get,sha,check,printable,update
def work(n):
    state=get(n)
    if state['Q1']!='done':check(n)
    if state['Q2']!='done':
        subprocess.run([sys.executable,'production/print.py',str(n)],cwd=ROOT,check=True)
        printable(n)
    state=get(n)
    target='movie' if args.voiced else 'preview'
    dest=ROOT/state.get(target,'missing')
    if not args.force and dest.is_file() and sha(dest)==state.get(target+'_sha256'):
        print(n,target,'present',flush=True)
        return True
    if args.voiced:
        verify=subprocess.run([sys.executable,'production/record.py',str(n)],cwd=ROOT)
        if verify.returncode:
            print(n,'unverified recordings',flush=True)
            return False
    elif state['Q3']=='done':
        raise RuntimeError('Refusing to replace a voiced job with a draft.')
    call=[sys.executable,'production/render.py',str(n)]
    if args.voiced:call+=['--voiced']
    return subprocess.run(call,cwd=ROOT).returncode==0
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('numbers',nargs='+')
    ap.add_argument('--voiced',action='store_true')
    ap.add_argument('--force',action='store_true')
    ap.add_argument('--workers',type=int,choices=[1,2,3,4],default=1)
    args=ap.parse_args()
    numbers=list(range(1,33)) if args.numbers==['all'] else sorted(set(map(int,args.numbers)))
    if not all(1<=n<=32 for n in numbers):ap.error('Choose 1–32.')
    with ThreadPoolExecutor(args.workers) as threads:
        done=list(threads.map(work,numbers))
    print(sum(done),'of',len(numbers),'jobs ready for the selected edition')
    if not all(done):sys.exit(1)
