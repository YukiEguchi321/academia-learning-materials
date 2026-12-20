"""Paper-and-ink grammar animations. Layout coordinates use a 1600×900 canvas."""
import bisect
from draw import *

def illustration(n,x,y,t):
    # One unit gets a familiar scene, another a graphic model of the sentence.
    with frame(x,y):
        bg=[aqua,pink,pale,butter][n%4]
        dot(0,0,252,bg)
        for i in range(3):
            for j in range(4-i):dot(149+34*j,-231+35*i,4,sea)
        smallstar(-216,-139,t);smallstar(184,197,t+1)
        if n in (2,6,7,16):
            with frame(0,12,1,-8):
                box(-171,-172,367,352,ink,24)
                box(-181,-181,367,352,white,24,ink,6)
                box(-181,-181,367,86,coral,21,ink,6)
                for k in [-100,100]:box(k-8,-209,16,56,gold,12,ink,4)
                for i in range(5):
                    for j in range(3):box(-150+i*65,-63+j*66,46,46,mint if (i,j)!=(3,1) else gold,8)
                tick(67,25,1.3)
            if n in (6,7):
                cloud(133,78,1.08)
                for i in range(4):ln(78+38*i,115,60+38*i,150,blue,7)
            else:
                dot(139,100,94,snow,ink,7);dot(139,100,82,None,turq,3)
                path([(139,43),(139,100),(181,121)],ink,9);dot(139,100,9,coral,ink,3)
        elif n in (3,9,22,29,31):
            with frame(0,8,1,-10):
                box(-163,-118,351,274,ink,19)
                box(-176,-128,351,274,white,19,ink,6)
                shape([(-174,-112),(1,25),(174,-112)],mint,ink,5)
                path([(-170,133),(-43,-7)],ink,5);path([(170,133),(43,-7)],ink,5)
                dot(0,29,42,coral,ink,6)
                tick(0,29,1.58,white)
            plane(138,-137,.85,-17)
        elif n in (11,13,14,20,26):
            with frame():
                clip(-227,-212,454,426,142)
                dot(68,-75,75,gold)
                cloud(-101,-87,.72)
                for a,b,r,c in [(83,-69,158,sea),(-75,-28,155,turq)]:
                    shape([(a-r,150),(a,b),(a+r,150)],c,ink,5)
                    shape([(a-r*.35,b+(150-b)*.35),(a,b),(a+r*.35,b+(150-b)*.35),(a+12,b+49),(a-8,b+78)],snow,ink,4)
                ln(-215,151,215,151,ink,6)
            if n in (20,26):
                with frame(153,52,.80):
                    shape([(0,110),(-25,78,-82,17,-82,-13),(-82,-126,82,-126,82,-13),(82,17,25,78,0,110)],coral,ink,6)
                    dot(0,-17,34,snow,ink,5)
            else:plane(28,-146,.88,-9)
        elif n in (23,24,25):
            for j,h in enumerate([130,220,340]):
                x0=-181+j*128
                box(x0,149-h,102,h,[snow,coral,sea][j],16,ink,6)
                txt(str(j+1),x0+51,150-h+51,55,white if j==2 else ink,'b')
            ln(-207,151,210,151,ink,9)
            arrow(-182,-54,26,-184,ink,7,26)
        elif n in (5,15,17,27,30,32):openbook(-6,12,1.20,-8)
        else:
            with frame():
                clip(-186,-212,375,417,146)
                avatar(-1,-12,1.59,1.15+t*.1,n%4)
            dot(136,-109,81,snow,ink,5)
            txt('?' if n in (8,10,19,21,28) else '!',136,-114,100,red,'b')
def top(n,topic,num):
    box(0,0,W,140,snow);ln(62,141,1538,141,'#D5E1DF',3)
    badge(f'{n:02}',123,69,41,ink,snow,'b',25,68)
    txt(topic,210,64,48,ink,'j','l',970)
    txt(num,1525,67,35,sea,'j','r',337)
def sentence(st,y,focus='',active=-1,reveal=1,fs=83,accent=red):
    # Wrap once if needed. Keep short grammatical phrases together.
    words=st.split()
    focusStart=st.find(focus) if focus else -1
    pos=0;fset=set()
    for i,w in enumerate(words):
        p=st.find(w,pos);pos=p+len(w)
        if focusStart>=0 and p<focusStart+len(focus) and pos>focusStart:fset.add(i)
    def unit(a,b):return width(' '.join(words[a:b]),1e2,'n')/100
    length=len(words);rows=[(0,length)]
    if unit(0,length)*59>1428 and length>1:
        def cost(b):
            return max(unit(0,b),unit(b,length))+(3.5 if b in fset and b-1 in fset else 0)+(3 if words[b-1] in ('a','the','to','an','my') or words[b] in ('.','?',',','/') else 0)
        split=min(range(1,length),key=cost)
        rows=[(0,split),(split,length)]
    maxw=1430
    fs=min(fs,73 if len(rows)==2 else 88)
    while max(width(' '.join(words[a:b]),fs,'n') for a,b in rows)>maxw:fs-=1
    for j,(a,b) in enumerate(rows):
        cy=y+(j-(len(rows)-1)/2)*104
        left=(1600-width(' '.join(words[a:b]),fs,'n'))/2
        for i in range(a,b):
            w=width(words[i],fs,'n')
            if i==active:box(left-7,cy-fs*.60,w+14,fs*1.31,butter,13)
            if i in fset:
                ln(left,cy+fs*.63,left+w*max(.01,reveal),cy+fs*.63,coral,6)
            txt(words[i],left,cy,fs,accent if i in fset else ink,'n','l')
            left+=w+width(' ',fs,'n')
def centerline(st,y,fs=48,co=ink):
    txt(st,800,y,fs,co,'j','c',1430)
def strip(st,y=633):
    box(105,y-61,1390,123,mint,23)
    txt(st,800,y-4,46,sea,'j','c',1320)
def paint_scene(L,c,t,voice):
    sc=c['id'];n=L['number'];u=out(t/.54)
    idx=int(sc[-1]) if sc[-1].isdigit() else 0
    active=bisect.bisect_right(c['times'],t-c['lead']+.02)-1 if t<c['dur']+c['lead'] else -1
    if sc in ('intro','goal'):
        logo(102,86)
        badge(f'{n:02}',129,236,44,ink,snow,'b',27,71)
        txt(L['unit'],218,234,43,sea,'j','l',720)
        txt(L['title'],79,371,85,ink,'j','l',878)
        ln(90,468,90+827*(u if sc=='intro' else 1),468,coral,12)
        txt(L['pattern'],83,556,47,sea,'j','l',901)
        txt('中学２年　英語　／　基本文マスター32',85,663,32,gray,'j','l')
        illustration(n,1253,378+47*(1-u if sc=='intro' else 0),u)
    elif sc.startswith(('example','note')):
        r=L['examples'][idx]
        top(n,L['title'],f'例文   {idx+1} / 3')
        with frame():
            clip(689,170,222,151,68);dot(800,255,81,[aqua,butter,pink][idx])
            avatar(800,251,.64,1.4+idx*.19,(n+idx)%4)
        sentence(r['en'],457,r['focus'] if sc.startswith('note') else '',active,u)
        if sc.startswith('note'):strip(r['ja'],658)
        else:
            for j in range(3):dot(759+j*41,659,10,sea if j==idx else silver)
    elif sc in ('pitfall','recall','memory','remind'):
        if sc=='pitfall':
            top(n,'ここに注意','まとめ')
            dot(800,288,86,pink);txt('!',800,280,127,red,'b')
            centerline(L['pattern'],467,69,ink)
            ln(800-478*u,560,800+478*u,560,coral,8)
            centerline('文の形を覚えてから、次に進もう。',656,39,gray)
        else:
            done=sc=='remind'
            top(n,'思い出してみよう' if not done else '覚えていたかな？','振り返り')
            centerline(L['recall'],303,56)
            if done:
                centerline(L['recallAnswer'],457-24*(1-u),63,red)
                strip(L['pattern'])
            else:
                ln(519,480,1081,480,gray,5)
                if sc=='memory':timer(t,c['d'],800,619)
                else:txt('?',800,421,86,gray,'b')
    elif sc=='practice':
        top(n,'３問にチャレンジ','確認問題')
        for i,label in enumerate(['選ぶ','並べかえる','英文を作る']):
            xx=350+450*i; yy=375+52*(1-out((t-i*.09)/.36))
            dot(xx,yy,114,[aqua,butter,pink][i])
            txt(f'Q{i+1}',xx,yy-5,88,ink,'b')
            txt(label,xx,565,50)
    elif sc.startswith(('prepare','quiz','pause','answer','why')):
        r=L['quiz'][idx]
        done=sc.startswith(('answer','why'))
        head=['語を選ぶ','並べかえる','英語で表す'][idx]
        top(n,('答えの例' if idx==2 else '答えと理由') if done else head,f'確認問題　{idx+1} / 3')
        if done:
            if sc.startswith('why'):
                centerline(r['prompt'],273,49)
            else:badge('英文で確認',800,258,35,sea,snow)
            sentence(r['answer'],454,r['focus'] if sc.startswith('why') else '',active,u)
            if sc.startswith('why'):
                tick(800,649,1.68,sea)
            else:centerline('答えの根拠も考えよう',651,37,gray)
        else:
            centerline(r['prompt'],246 if r['cue'] else 310,57)
            if r['cue']:sentence(r['cue'],436,fs=67)
            else:ln(241,501,1359,501,silver,5)
            if sc.startswith('pause'):timer(t,c['d'],800,644)
            else:txt('?',800,636,75,gray,'b')
    elif sc in ('task','think','model'):
        top(n,'自分の言葉で伝えよう','応用')
        if sc=='model':
            badge('例',800,255,41,sea,snow)
            sentence(L['model'],433,active=active)
            centerline('あなたの答えと比べてみよう',650,43,gray)
        else:
            dot(800,289,98,aqua);openbook(800,290,.49,-6)
            centerline(L['task'],482,58)
            if sc=='think':timer(t,c['d'],800,637)
            else:ln(800-392*u,624,800+392*u,624,sea,6)
    elif sc=='end':
        top(n,'学校ワークへ','本誌  '+L['pages']+' ページ')
        dot(312,433,198,aqua)
        picbook(318,447,.79)
        txt('基本文マスター32',616,244,56,ink,'j','l')
        for i,line in enumerate(L['map']):
            y=362+99*i
            tick(638,y,1.3,sea)
            txt(line,688,y,42,ink,'j','l',832)
        txt('浜島書店　中２  NEW HORIZON 対応',800,669,29,gray)
        txt('Gemini 3.8 Flash-Lite TTS  /  Charon' if voice else '字幕版　／　音声なし',800,715,27,gray)
    else:raise ValueError(sc)
    box(0,760,1600,140,navy)
    box(0,760,1600,6,turq)
    if c['sub']:txt(c['sub'],800,826,47,white,'j','c',1494)
