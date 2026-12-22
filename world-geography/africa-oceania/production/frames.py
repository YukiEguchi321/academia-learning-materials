"""Vector scenes with sequential highlights, original illustrations and open captions."""
import skia as sk
from design import Sheet, width, wrap, paint, INK, PAPER, MUTED, HAIR
from paper import chart
import art, maps

W,H=1280,720
MINT='ACEEE0'
GOLD='FFD097'
BG='FAFAF6'

class Frame(Sheet):
    def art(self,kind,x,y,w):
        self.c.save()
        self.c.clipRRect(sk.RRect.MakeRectXY(sk.Rect.MakeXYWH(x,y,w,w*.625),18,18),doAntiAlias=True)
        art.draw(self,x,y,w,kind)
        self.c.restore()
    def lines(self,s,x,y,w,size,maxlines,lh,col=INK,center=False):
        if '|' in s:
            lines=s.split('|')
        elif width(s,size)<=w*1.14:
            lines=[s]
        else:
            pairs=[(s[:i],s[i:]) for i in range(1,len(s)) if s[i] not in '、。がはをにで、」んーゃゅょす' and max(width(s[:i],size),width(s[i:],size))<=w]
            def score(pair):
                a,b=pair
                return abs(len(a)-len(b))*.4-(9 if a.endswith('、') else 4 if a[-1] in 'のにをはへで' else 0)
            lines=min(pairs,key=score) if pairs else wrap(s,size,w)
        assert len(lines)<=maxlines,(s,lines)
        while max(width(t,size) for t in lines)>w:size-=.5
        for j,t in enumerate(lines):
            self.text(t,x,y+size*.345+(j-(len(lines)-1)/2)*lh,size,col,align='center' if center else 'left')
    def header(self,i):
        self.box(0,0,W,H,BG)
        self.box(0,0,W,72,INK)
        self.text('世界地理',45,46,23,self.lt)
        self.line(164,21,164,52,'7491A0',2)
        self.text(self.d['region'],189,48,29,PAPER)
        self.text(self.q['title'],613,46,25,PAPER,align='center',w=403)
        self.text(f'{i+1:02}   /   12',1228,46,23,PAPER,align='right')
        for j in range(12):
            self.box(877+20*j,33,15,7,self.lt if j<=i else '62768A',2)
    def caption(self,s):
        self.box(0,578,W,142,INK)
        self.box(51,614,6,70,self.lt,3)
        self.lines(s,658,647,1125,33.5,2,49,PAPER,True)
    def bullets(self,x,w,mid):
        for k,t in enumerate(self.q['points']):
            y=mid+76*k
            self.c.drawCircle(x+9,y,6.5,paint(self.a))
            self.lines(t,x+35,y,w-36,31,2,35)
    def photo(self,i,kind):
        self.art(kind,46,128,630)
        x=722
        self.text('今日の問い' if not i else self.q['title'],x,165,26,self.a)
        self.lines(self.q['main'],x,259,515,50,2,64)
        self.box(x,339,78,6,self.a,2)
        self.bullets(x,510,403)
        if not i:
            self.text('AI 音声   /   Gemini 3.8 Flash-Lite TTS  ·  Charon',48,552,18,MUTED,False)
    def map(self,i,focus):
        maps.draw(self,37,91,658,focus=focus)
        self.text('地図を読む',741,176,27,self.a)
        self.lines(self.q['main'],739,251,503,47,2,58)
        self.box(741,317,82,6,self.a,2)
        self.bullets(741,492,383)
        self.text('地図   Natural Earth から作図',741,539,18,MUTED,False)
    def bars(self,kind,progress):
        d=self.d['migration' if kind=='migration' else 'data']
        self.text(d['title'],56,153,29,INK,w=737)
        chart(self,56,200,719,d,progress)
        self.text(d['source'],58,524,21,MUTED,False,w=734)
        self.box(825,116,409,421,self.t,16)
        self.text('読み取りの鍵',855,177,25,self.a)
        self.lines(self.q['main'],854,259,350,38,2,51)
        self.line(856,331,1204,331,self.a,2)
        for j,t in enumerate(self.q['points']):
            self.text(t,855,401+65*j,27,INK,w=349)
    def chain(self,i,active):
        self.text(self.q['main'],56,161,45,self.a,w=1165)
        kind={1:{3:'cocoa',5:'mine',9:'radio',11:'cocoa'},2:{4:'ship',6:'radio',9:'ship'}}[self.n][i]
        if self.n==1 and i==9:
            kind=['field','cocoa','radio'][active]
        self.art(kind,52,210,511)
        for j,t in enumerate(self.q['points']):
            y=245+121*j
            if j<2:self.line(660,y,660,y+120,HAIR,4)
            self.box(610,y-45,624,93,self.t if j==active else PAPER,14)
            self.c.drawCircle(660,y,25,paint(self.a if j==active else 'DFE9ED'))
            self.text(str(j+1),660,y+9,25,PAPER if j==active else MUTED,align='center')
            self.lines(t,708,y,502,31,2,38,self.a if j==active else INK)
    def question(self,count):
        self.box(0,72,W,506,self.t)
        self.text('計算に挑戦    /    架空の国の例' if self.n==1 else '季節を比べよう',57,145,26,self.a)
        self.text(self.q['main'],55,232,55)
        for j,t in enumerate(self.q['points']):
            y=307+j*68
            self.text(str(j+1).zfill(2),60,y,27,self.a)
            self.text(t,123,y,33,INK,w=710)
        if self.n==1:
            self.text('ほかの条件は変わらないものとします。',58,531,23,MUTED,False)
        else:
            self.text('日本の出荷量が少ない時期に注目しよう。',58,531,23,MUTED,False)
        self.c.drawCircle(1033,320,145,paint(PAPER))
        self.text(str(count) if count else '？',1033,351 if count else 364,112,self.a,align='center')
        if count:
            self.text('秒',1033,407,29,INK,align='center')
            pen=paint(self.a)
            pen.setStyle(sk.Paint.kStroke_Style)
            pen.setStrokeWidth(10)
            self.c.drawArc(sk.Rect.MakeXYWH(888,175,290,290),-90,360*count/8,False,pen)
    def calculation(self,j):
        self.text('銅の価格が半分に下がると',53,154,42)
        self.text('架空の国の例     /     単位は億円',1227,151,23,MUTED,align='right')
        for k,(v,u,txt) in enumerate([(80,20,'値下がり前'),(40,20,'値下がり後')]):
            y=222+k*116
            self.text(txt,54,y+49,28,self.a)
            self.box(237,y,800,76,'E4E9EB',5)
            self.box(237,y,v*8,76,self.a)
            self.box(237+v*8,y,160,76,'215578')
            self.text(f'銅    {v}',237+v*4,y+49,30,PAPER,align='center')
            self.text('ほか 20',237+v*8+80,y+48,27,PAPER,align='center')
            self.text(str(v+u)+' 億円',1224,y+49,31,align='right')
        self.text(['80 ÷ 2 ＝ 40','40 ＋ 20 ＝ 60','100 億円から 60 億円へ    →    ４割減少'][j],640,520,41,self.a,align='center')
    def draw(self,i,j,step=0,count=0,progress=1):
        self.q=q=self.d['scenes'][i]
        self.lt=GOLD if self.n==1 else MINT
        self.header(i)
        v=q['visual']
        if self.n==2 and v=='map2' and j>0:self.photo(i,'pasture')
        elif v.startswith('map'):
            focus=int(v[-1])
            if self.n==1 and v=='map1' and j>0:focus=3
            if self.n==2 and v=='map0' and j==2:focus=3
            self.map(i,focus)
        elif v in ('bars','migration'):self.bars(v,progress)
        elif v=='chain':self.chain(i,step)
        elif v=='ask':self.question(count)
        elif v=='calc':self.calculation(j)
        else:self.photo(i,v)
        caption=q['subs'][j]
        if count:caption='式を書いてみよう。時間が必要なら一時停止しよう。' if self.n==1 else '理由を言葉にしてみよう。時間が必要なら一時停止しよう。'
        self.caption(caption)

def picture(n,d,i,j=0,step=0,count=0,progress=1):
    surface=sk.Surface(W,H)
    Frame(surface.getCanvas(),n,d).draw(i,j,step,count,progress)
    return surface.makeImageSnapshot()

if __name__=='__main__':
    from jobs import WORK,lesson
    WORK.mkdir(exist_ok=True,parents=True)
    for n in (1,2):
        d=lesson(n)
        for i,q in enumerate(d['scenes']):
            j=max(range(len(q['subs'])),key=lambda k:len(q['subs'][k]))
            picture(n,d,i,j,j).save(str(WORK/f'{n}-{i}.png'),sk.kPNG,80)
