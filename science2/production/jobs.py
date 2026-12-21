"""Two independent file queues. Each file is the contract and receipt for one unit."""
import hashlib, json, os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
WORK=Path(os.getenv('SCI_WORK',ROOT/'.work')).resolve()
CODES="1 2 3 A 4 5 B C 6 7 8 9 10 11 D E 12 13 F 14 15 16 G 17 H 18 I 19 J 20 21 K".split()
TITLES="""物質のなり立ち
物質どうしの化学変化
酸素がかかわる化学変化
要点　化学式・化学反応式
化学変化とその利用
化学変化と物質の質量
計算・作図　化学変化と物質の質量
しあげ　1～5
生物と細胞
植物のからだと光合成・呼吸
植物のからだと蒸散
動物のからだと消化・吸収
動物のからだと呼吸・血液の循環
動物のからだと刺激・反応
用語　6～11
しあげ　6～11
気象の観測、大気圧と圧力
気圧と風、空気中の水蒸気
計算　飽和水蒸気量と湿度
気団と前線
大気の動きと日本の天気（1）
大気の動きと日本の天気（2）
しあげ　12～16
回路と電流・電圧
作図・計算　回路図、回路と電流・電圧
オームの法則
計算　オームの法則
電気エネルギー
計算　電気エネルギー
静電気と電流
電流と磁界
しあげ　17～21""".splitlines()
def group(n):
    return (n>8)+(n>16)+(n>23)
def domain(n):
    return ['化学変化','生物のからだ','気象と天気','電流と磁界'][group(n)]
def lesson_path(n):
    return ROOT/f'lessons/{n:02}.json'
def path(n,kind):
    return ROOT/f'queue/{kind}/{n:02}.json'
def read(p):
    return json.loads(p.read_text())
def write(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    tmp.replace(p)
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def lesson(n):
    x=read(lesson_path(n))
    for k in 'title hook caption demo say ask solve'.split():
        assert isinstance(x[k],str) and x[k].strip(), (n,k)
    for name,rows in [('points',3),('table',4),('quiz',4)]:
        assert len(x[name])==rows and all(len(r)==3 and all(isinstance(v,str) and v.strip() for v in r) for r in x[name]), (n,name)
    return x
def init():
    assert len(CODES)==len(TITLES)==32
    for n,code in enumerate(CODES,1):
        for kind,ext in [('print','pdf'),('video','mp4')]:
            p=path(n,kind)
            if not p.exists():
                write(p,dict(id=f'SCI2-{kind.upper()}-{n:02}',sequence=n,unit=code,subject=domain(n),
                             topic=TITLES[n-1],book_pages=[2*n-1,2*n],pdf_pages=[2*n,2*n+1],
                             lesson=f'lessons/{n:02}.json',output=f'{kind}/{n:02}.{ext}',status='queued'))
if __name__=='__main__':
    init()
