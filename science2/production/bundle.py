"""Combine the checked sheets into a bookmarked PDF, with optional student-only copies."""
import fitz
from jobs import *
def bundle():
    for student in [False,True]:
        doc=fitz.open()
        toc=[]
        for n in range(1,33):
            job=read(path(n,'print'))
            f=ROOT/job['output']
            assert job['status']=='done' and sha(f)==job['sha256']
            with fitz.open(f) as src:
                if n in (1,9,17,24):toc.append([1,domain(n),len(doc)+1])
                toc.append([2,job['unit']+'　'+lesson(n)['title'],len(doc)+1])
                doc.insert_pdf(src,to_page=0 if student else 1)
        doc.set_toc(toc)
        name='practice' if student else 'study'
        doc.set_metadata({'title':'中２理科　全32単元　'+('問題編' if student else '解答・解説付き')})
        out=ROOT/f'{name}.pdf'
        doc.save(out,garbage=1,deflate=True,use_objstms=1)
        doc.close()
        with fitz.open(out) as check:
            assert len(check)==(32 if student else 64) and len(check.get_toc())==36
            for page in check:
                assert len(page.get_text())>210
                if student:assert '解答と解説' not in page.get_text()
                else:assert ('解答と解説' in page.get_text())==(page.number%2==1)
        print(out.name,out.stat().st_size)
if __name__=='__main__':bundle()
