"""Each JSON is one queue entry. Keep the three stages independent and idempotent."""
import json,hashlib
from plan import ROOT,script,lesson
def path(n):
    return ROOT/f'queue/{n:02}.json'
def get(n):
    return json.loads(path(n).read_text())
def update(n,**kv):
    p=path(n)
    doc=get(n)
    doc.update(kv)
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(doc,indent=2,ensure_ascii=False)+'\n')
    tmp.replace(p)
def check(n):
    d=lesson(n)
    assert d['number']==n and d['pages']==f'{2*n-1}–{2*n}'
    for a,field in [('examples','en'),('quiz','answer')]:
        assert len(d[a])==3
        for r in d[a]:
            assert r['focus'] in r[field] and r['read'] and r['why']
    assert len(d['map'])==3 and len(script(d))>20
    update(n,Q1='done',unit=d['unit'],title=d['title'],pages=d['pages'],
           lesson=f'lessons/{n:02}.json',voice='Charon',model='gemini-3.8-flash-lite-tts')
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def printable(n):
    import fitz
    name=f'pdf/{n:02}.pdf'
    with fitz.open(ROOT/name) as doc:
        assert len(doc)==2 and all(len(p.get_text().strip())>150 for p in doc)
    update(n,Q2='done',pdf=name,pdf_sha256=sha(ROOT/name))
if __name__=='__main__':
    import sys
    for n in range(1,33):
        check(n)
        if '--pdf' in sys.argv:printable(n)
