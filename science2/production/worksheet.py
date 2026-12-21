import fitz
from design import *
W,H=210*72/25.4,297*72/25.4

class Page(Sheet):
    def frame(self,side):
        n=self.n
        self.box(32,30,4,48,self.a)
        self.text('中２理科   /   '+self.field+'     本誌 '+self.code+f'    p.{2*n-1}–{2*n}',45,42,10,self.a)
        self.text(self.d['title'],44,73,21,w=370)
        self.text('学習シート' if side==1 else '解答と解説',563,44,12,self.a,align='right')
        if side==1:
            self.text('名前',420,72,9,MUTED)
            self.line(443,77,563,77,MUTED)
        else:
            self.text('正解数　　　　 /  4 問',563,73,11,align='right')
        self.line(32,793,563,793)
        self.text('中２理科    /    '+self.field+'    •    本誌 '+self.code,32,810,9,MUTED)
        self.text(f'{n:02}     /     32         {side}  ·  2',563,810,9,MUTED,align='right')
    def label(self,s,y):
        self.text(s,32,y,13,self.a)
        self.line(42+width(s,13),y-4,563,y-4)
    def front(self):
        self.frame(1)
        self.box(32,95,531,94,self.t,6)
        self.text('考えてみよう',46,117,10,self.a)
        self.para(self.d['hook'],46,142,15,300,2,21)
        self.diagram(421,102,125)
        self.label('01    基本をつかむ',216)
        for i,(k,s,_) in enumerate(self.d['points']):
            y=239+33*i
            self.text(k,33,y,11.25,self.a,w=115)
            self.para(s,157,y,10.75,405,2,14,DARK,False)
        self.label('02    '+self.d['caption'],343)
        self.table(32,356,531,19.5,10.5)
        self.para(self.d['demo'],33,451,10.5,530,2,15,DARK,False)
        self.label('03    力だめし',490)
        for i,(q,_,__) in enumerate(self.d['quiz']):
            y=514+66*i
            self.box(32,y-13,17,17,self.a,3)
            self.text(str(i+1),40.5,y,10,PAPER,align='center')
            self.para(q,57,y,11.5,504,2,15)
            self.line(57,y+41,562,y+41,MUTED)
            if i==3:self.line(57,y+65,562,y+65,MUTED)
    def answers(self):
        self.frame(2)
        self.text('答えを確かめ、理由を自分の言葉で説明しよう。',32,109,12,DARK)
        for i,(q,ans,why) in enumerate(self.d['quiz']):
            y=139+i*128
            self.box(32,y-13,17,17,self.a,3)
            self.text(str(i+1),40.5,y,10,PAPER,align='center')
            self.para(q,57,y,11,505,2,15)
            self.box(57,y+26,506,31,self.t,4)
            self.text('解答',67,y+46,10,self.a)
            self.text(ans,106,y+47,13,w=445)
            self.text('理由',66,y+78,10,self.a)
            self.para(why,106,y+78,11,451,2,16,DARK,False)
            self.line(32,y+103,563,y+103)
        self.label('振り返り',665)
        self.text('最初の問いに、次のキーワードを一つ以上使って答えてみよう。',32,686,11)
        self.text('    /    '.join(row[0] for row in self.d['points']),32,708,11.5,self.a,w=531)
        self.line(32,741,563,741)
        self.line(32,773,563,773)
def render(n,d,path):
    stream=sk.FILEWStream(str(path))
    doc=sk.PDF.MakeDocument(stream)
    for fn in [Page.front,Page.answers]:
        fn(Page(doc.beginPage(W,H),n,d))
        doc.endPage()
    doc.close()
    stream.flush()
    with fitz.open(path,filetype='pdf') as pdf:
        assert len(pdf)==2 and all(len(p.get_text())>210 for p in pdf)
    return dict(pages=2)
