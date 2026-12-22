"""Two A4 student pages and separately printable marking guide."""
from design import *
from jobs import ROOT, WORK, read, lesson, dest
import maps, fitz
W,H=595.276,841.89
def chart(s,x,y,w,d,progress=1):
    """Common base, each row represents 100 percent of that row's total."""
    c=s.c
    c.save()
    c.translate(x,y)
    c.scale(w/300,w/300)
    for i,(name,year,product,value) in enumerate(d['rows']):
        v=34*i
        s.text(name,0,v+10,10.75,INK)
        if product:
            s.text(year,94 if s.n==1 else 52,v+10,9,MUTED,False)
            s.text(product,157 if s.n==1 else 100,v+10,10.75,s.a)
        s.text(f"{value:g}％",300,v+10,11,INK,align='right')
        s.box(0,v+15,300,9,'DCE5E9',1)
        s.box(0,v+15,3*value*progress,9,s.a,1)
        for j in range(1,4):
            s.line(75*j,v+15,75*j,v+24,PAPER,1)
    for j in range(5):
        s.text(f'{j*25}%',75*j,104,8.25,MUTED,False,align=('left' if j==0 else 'right' if j==4 else 'center'))
    c.restore()

class Page(Sheet):
    def frame(self,pg):
        self.p=read(ROOT/'production'/('africa','oceania')[self.n-1]/'paper.json')
        d=self.d
        self.box(31,24,17,4,self.a)
        self.text('世界地理    /    第２章    世界の諸地域    /    第'+str(int(d["unit"]))+'節',57,30,9.7,self.a)
        self.text('教科書    pp. '+d['pages'],564,30,9.5,MUTED,align='right')
        self.text(d['region'],30,70,27)
        x=31+width(d['region'],27)+16
        self.line(x,48,x,72,self.a,1.7)
        self.text(['解説','確認テスト','解答・採点の目安'][pg],x+14,68,17,self.a)
        if pg==1:
            self.box(457,43,107,35,self.t,4)
            self.text('/ 20 点',550,66,12,self.a,align='right')
        self.line(31,803,564,803,HAIR)
        self.text('地図    Natural Earth をもとに作成  ・  地形の範囲は概略' if pg!=2 else '記述は解答例と同じ意味なら正解とする。',31,819,8.5,MUTED,False)
        self.text(['01   /   02','02   /   02','解答用別紙'][pg],564,819,9.5,self.a,align='right')

    def section(self,i,y):
        self.text(str(i+1).zfill(2),31,y,13.7,self.a)
        self.text(self.p['heads'][i],56,y,13.5)
        x=65+width(self.p['heads'][i],13.5)
        self.line(x,y-5,564,y-5,HAIR)
    def cols(self,key,y):
        for j,(k,t) in enumerate(self.p[key]):
            x=31+277*j
            self.text(k,x,y,11.5,self.a,w=256)
            self.para(t,x,y+18,10.75,256,4,15.25,DARK,False)
        self.line(297,y-8,297,y+65,HAIR)
    def front(self):
        self.frame(0)
        self.box(31,86,533,36,self.t,5)
        self.text('問い',43,109,11.25,self.a)
        self.text(self.d['theme'],84,109.5,12.5,INK,w=470)
        self.section(0,149)
        maps.draw(self,31,161,264)
        for j,(k,t) in enumerate(self.p['atlas']):
            y=172+j*65
            self.text(k,312,y,11.5,self.a)
            self.para(t,312,y+16.5,10.5,252,3,14.1,DARK,False)
        self.section(1,379)
        self.cols('history',403)
        self.section(2,502)
        self.text(self.d['data']['title'],31,525,10.25,INK,w=281)
        chart(self,31,535,277,self.d['data'])
        self.text(self.d['data']['source'],31,649,8.2,MUTED,False,w=276)
        k,t,u=self.p['reading']
        self.box(325,515,239,141,FOG,5)
        self.text(k,336,536,11.5,self.a,w=215)
        self.para(t,336,556,10.5,217,4,14.5,DARK,False)
        self.para(u,336,616,10.5,217,3,14.5)
        self.section(3,683)
        self.cols('conclusion',708)
    def q(self,num,x,y,w,nlines=2):
        self.box(x,y-13,18,18,self.a,3)
        self.text(str(num),x+9,y+.1,10.5,PAPER,align='center')
        self.para(self.p['quiz'][num-1][0],x+25,y,11.25,w-25,nlines,16.3)
    def test(self):
        self.frame(1)
        self.text('目安 12 分     /     問１～６ 各２点    ・    問７、８ 各４点',31,104,9.6,MUTED)
        self.text('名前',329,104,10.5)
        self.line(360,108,564,108,MUTED)
        maps.draw(self,31,126,233,quiz=True)
        self.q(1,280,140,284)
        for i,k in enumerate('ＡＢ'):
            y=182+i*26
            self.text(k,304,y,11.5,self.a)
            self.line(324,y+3,564,y+3,MUTED)
        self.q(2,280,236,284)
        self.line(304,276,564,276,MUTED)
        self.line(304,298,564,298,MUTED)
        for j in range(2):
            y=327+j*56
            self.q(j+3,31,y,533,1)
            if self.n==2 and j==1:
                for k in range(2):
                    self.text('ＡＢ'[k],56+263*k,y+24,11.5,self.a)
                    self.line(75+263*k,y+27,301+263*k,y+27,MUTED)
            else:
                self.line(56,y+27,564,y+27,MUTED)
        self.box(31,430,246,148,FOG,4)
        self.text(self.p['tableTitle'],42,449,10.25,INK,w=224)
        t=self.p['table']
        xs=[48,111,182,260] if self.n==1 else [45,146,264]
        for i,row in enumerate(t):
            y=459+i*20.5
            self.box(41,y,226,20.5,self.a if i==0 else 'E5ECF0' if i%2==0 else PAPER)
            for j,data in enumerate(row):
                self.text(data,(xs[j]+xs[j+1])/2,y+14,9.75,PAPER if i==0 else INK,b=i==0,w=xs[j+1]-xs[j]-1,align='center')
        self.text(self.p['note'],42,556,8.8,MUTED,False,w=223)
        self.text(('教科書 p.84 図3' if self.n==1 else '教科書 p.122 図4')+' をもとに作成',42,569,8.6,MUTED,False)
        for j in range(2):
            y=447+j*72
            self.q(j+5,292,y,272)
            self.line(317,y+49,564,y+49,MUTED)
        for j in range(2):
            y=609+j*101
            self.q(j+7,31,y,533)
            self.line(56,y+48,564,y+48,MUTED)
            self.line(56,y+76,564,y+76,MUTED)
    def guide(self):
        self.frame(2)
        self.text('全８問    /    20 点満点     ・     記述は内容ごとに部分点をつける。',31,99,10.7,MUTED)
        for j,(q,a,note) in enumerate(self.p['quiz']):
            y=132+j*68+max(0,j-6)*28
            self.box(31,y-14,20,20,self.a,4)
            self.text(str(j+1),41,y+.5,11,PAPER,align='center')
            self.text('２点' if j<6 else '４点',564,y,10.5,self.a,align='right')
            self.para(a,62,y,12.25,459,1 if j<6 else 2,19)
            self.para(note,62,y+(23 if j<6 else 46),10.5,501,2,14.5,DARK,False)
            self.line(31,y+(45 if j<6 else 75),564,y+(45 if j<6 else 75))
        self.box(31,722,533,65,self.t,5)
        self.text('発展の問い',43,742,11,self.a)
        self.para(self.p['check'],43,761,10.75,507,2,15.25,INK,False)
def generate(path,pages):
    stream=sk.FILEWStream(str(path))
    doc=sk.PDF.MakeDocument(stream)
    for n,fn in pages:
        fn(Page(doc.beginPage(W,H),n,lesson(n)))
        doc.endPage()
    doc.close()
    stream.flush()
    with fitz.open(path) as pdf:
        assert len(pdf)==len(pages)
        for p in pdf:
            assert len(p.get_text())>220
            assert all(20<x[0]<x[2]<W-19 and 10<x[1]<x[3]<H-10 for x in p.get_text("words"))
            WORK.mkdir(exist_ok=True,parents=True)
            p.get_pixmap(matrix=fitz.Matrix(1.5,1.5)).save(WORK/f"{path.parent.name}-{path.stem}-{p.number}.png")
if __name__=='__main__':
    for n in (1,2):
        generate(dest(n)/'worksheet.pdf',[(n,Page.front),(n,Page.test)])
    generate(ROOT/'answers.pdf',[(1,Page.guide),(2,Page.guide)])
