from draw import *
import json,bisect
from first import data
ids=[v['id'] for v in data]
times=[v['start'] for v in data]
total=times[-1]+data[-1]['d']
def since(name):return T-times[ids.index(name)]
def after(name):return since(name)>=-1e-6
def moving(name,delay=0,length=.48):return ez((since(name)-delay)/length)
def coords(phrases,size,cx=800,gap=27,maxw=1475,f='n'):
 ws=[width(p,size,f) for p in phrases];tot=sum(ws)+gap*(len(ws)-1)
 if tot>maxw:return coords(phrases,size-1,cx,gap,maxw,f)
 x=cx-tot/2;centers=[]
 for w in ws:
  centers.append(x+w/2);x+=w+gap
 return centers,ws,size
def speak(x,y,w,fs):
 box(x-w*.5-11,y-.61*fs,w+22,1.31*fs,butter,16)
def row(phrases,y,fs,colors={},emphasis=[],sung=None,blank=[],cx=800,gap=30,limits=1460,hidden=[],jitter=0):
 centers,ws,fs=coords(phrases,fs,cx,gap,limits)
 idx=0
 for i,(word,x,w) in enumerate(zip(phrases,centers,ws)):
  n=len(word.split())
  hit=(sung is True and idx<=active<idx+n) or (type(sung)==int and sung==i and active>=0)
  idx+=n
  if i in hidden:continue
  if i in blank:
   ln(x-w/2-4,y+fs*.48,x+w/2+4,y+fs*.48,gray,5);continue
  if i in emphasis and not hit:
   bg={sea:mint,blue:pale,red:pink,ink:butter}.get(colors.get(i,ink),butter)
   box(x-w/2-12,y-.64*fs,w+24,fs*1.4,bg,15)
  if hit:speak(x,y,w,fs)
  txt(word,x,y,fs,colors.get(i,ink),'n')
 return centers,ws,fs
def guide(pos,y,st,c=sea,size=36):
 ln(pos,y-5,pos,y+32,c,4);dot(pos,y-7,6,c)
 txt(st,pos,y+68,size,c)
def trip():
 singapore(since('trip'))
 if k=='trip':
  txt('明日、シンガポールへ。',800,505,64)
  txt('どこが「～するつもりです」を表す？',800,641,43,sea);return
 colors={1:sea} if after('future') else {}
 if after('whatverb'):colors[2]=red
 if after('time'):colors[4]=blue
 x,w,sz=row(['I','am going to','visit','Singapore','tomorrow.'],507,82,colors,[1] if k in ['future','phrase'] else [2] if k in ['whatverb','visit'] else [4] if k=='time' else [],
            True if k!='phrase' else 1,gap=28)
 if after('future'):guide(x[1],586,'～するつもり',sea,37)
 if after('whatverb'):guide(x[2],586,'動詞の原形',red,35)
 if after('time'):guide(x[4],586,'いつ',blue,36)
 if k=='tripEn':txt('基本文',800,654,38,gray)
def who():
 two=after('two');ken=after('ken') and not two
 sub='Yui and I' if two else 'Ken' if ken else 'I'
 be='are' if two else 'is' if ken else 'am'
 a=since('two') if two else since('ken') if ken else since('who')
 with frame():
  court(since('who'),[2,0] if two else [1] if ken else [0])
 badge(sub,800,342,36,ink,white,'b',31,60)
 if k=='who':
  txt('テニスをするのは、だれ？',800,519,63)
  txt('主語に合わせて be動詞を選ぼう',800,638,44,sea);return
 hide=two and not after('are')
 x,w,sz=row([sub,be,'going to','play','tennis.'],501,88,{0:blue,1:sea,3:red if after('plays') else ink},[0] if hide else [3] if k in ['plays','play'] else [1] if k in ['i','ken','are'] else [],True,[1] if hide else [])
 if k in ('plays','play'):
  txt('plays',565,645,64,gray,'n')
  ln(483,656,643,637,red,7);arrow(691,647,782,647,ink,6,21)
  txt('play',908,645,64,red,'n')
  txt('原形',1063,645,37,red)
 elif two:
  if k=='two':note('主語は何人？')
  elif k=='we':note('Yui and I  ＝  ユイと私',color=blue)
  else:note('Yui and I  ＝  we（私たち）',color=blue)
 else:
  note('Ken  ＝  he（彼）' if ken else 'I（私）',color=blue)
def remember():
 header('主語と be動詞','01','STEP 1  ／  本誌 p.1')
 txt('主語',578,208,37,gray)
 txt('be動詞',1144,208,37,gray)
 for j,(st,v,ppl) in enumerate([('I','am',[0]),('Ken  /  he  /  she','is',[1]),('you  /  we  /  they','are',[2,3])]):
  y=313+151*j
  box(213,y-64,1136,132,white,22,silver,3)
  with frame():
   clip(225,y-62,225,128,16)
   for m,p in enumerate(ppl):avatar(325+((m-.5)*86 if len(ppl)==2 else 0),y+10,.42 if len(ppl)==2 else .53,j+1,p)
  txt(st,667,y,57,blue,'n','c',509)
  arrow(949,y,1006,y,gray,5,16)
  hidden=k=='recall' or (k=='restore' and t<[.6,1.23,1.88][j])
  if hidden:
   ln(1070,y+33,1216,y+33,ink,5)
  else:
   box(1037,y-50,212,102,mint,19)
   txt(v,1144,y,66,sea,'b')
  if k=='remember2' and j==2:
   ln(432,y+38,526,y+38,coral,7)
 if k=='recall':timer(t,d,1469,614)
def choices(items,y,gap,fs=62):
 for i,a in enumerate(items):
  x=800+gap*(i-(len(items)-1)/2)
  box(x-gap*.427,y-62,gap*.854,124,white,20,silver,4)
  txt(a,x,y-4,fs,ink,'n')
def check1():
 header('空欄に入る語は？','Q1','STEP 1  ／  本誌 p.1',True)
 note('ソラと私は、泳ぐつもりです。',247,ink,48)
 done=after('answer1'); reasoning=after('reason1')
 xs,_,_=row(['Sora and I','are','going to','swim.'],406,88,{0:blue,1:sea} if reasoning else {},[0] if k=='reason1' else [1] if done else [],True,[] if done else [1],gap=40)
 if not reasoning:
  choices(['am','is','are'],614,304)
  if k=='wait1':timer(t,d)
 else:
  with frame(413,603):
   dot(0,0,92,mint)
   with frame():
    clip(-125,-98,250,178,56);avatar(-43,0,.54,1,3);avatar(44,0,.54,1,0)
  txt('Sora and I  =  we',845,605,65,blue,'n')
  if done:
   arrow(1140,607,1199,607,ink,6,18);txt('are',1294,605,70,sea,'b')
def ask():
 header('相手の予定をたずねる','02','STEP 2  ／  本誌 p.1')
 pool(since('ask'))
 if k=='ask':
  note('「泳ぐつもりですか？」',484,ink,63)
  note('どの語を動かす？',620,sea,47);return
 f=94
 p=moving('move',1.43,1.23)
 q=after('mark') and (k!='mark' or t>1.24)
 y=494
 x,w,sz=coords(['You','are','going to','swim','?'],f,800,38)
 a=mix(x[1],x[0],p);b=mix(x[0],x[1],p)
 if p>0 and p<1:
  b+=0;ay=y-108*sin(pi*p);by=y+79*sin(pi*p)
 else:ay=by=y
 for l,(word,xx,yy,c) in enumerate([('Are' if p>=.5 else 'are',a,ay,sea),('you' if p>=.5 else 'You',b,by,blue),('going to',x[2],y,ink),('swim',x[3],y,ink)]):
  h=[int(p<.5),int(p>=.5),2,4][l]
  if active==h or (l==2 and active==3):speak(xx,yy,width(word,sz,'n'),sz)
  elif l==0:box(xx-100,yy-62,200,135,mint,22)
  txt(word,xx,yy,sz,c,'n')
 txt('?' if q else '.',x[3]+w[3]/2+(30 if q else 16),y,sz,red if q else ink,'b')
 if k=='move':note('be動詞を主語の前へ',675,sea,41)
 elif k=='mark':note('文末は「？」',665,red,44)
 else:note('疑問文' if q else '肯定文',657,gray,42)
def responses():
 header('聞かれた人が答える','02','STEP 2  ／  本誌 p.1')
 box(210,206,1178,134,pale,39)
 row(['Are','you','going to swim?'],267,71,{0:sea,1:blue})
 dot(323,541,145,aqua)
 with frame():
  clip(201,395,250,278,61);avatar(323,526,1.05,1.35,0)
 if k=='response':
  note('you  →  I',529,blue,74)
  txt('私が答える',815,639,38,gray)
 else:
  for i in range(1 if k=='yes' else 2):
   y=464+i*166;box(571,y-69,819,140,white,32,silver,3)
   shape([(575,y-15),(534,y),(575,y+15)],white)
   row(['Yes,','I','am.'] if not i else ['No,','I','am','not.'],y-4,69,{1:blue,2:sea,3:red},[],(k=='yes')==(i==0),cx=980)
def check2():
 header('「いいえ」と答えよう','Q2','STEP 2  ／  本誌 p.1',True)
 done=after('answer2')
 if k=='checkhe':
  dot(800,371,176,aqua)
  with frame():
   clip(630,193,340,349,135)
   avatar(800,363,1.29,1.2,1)
  note('彼は泳ぐつもりですか？',636,ink,51);return
 row(['Is','he','going to','swim?'],263,81,{0:sea} if done else {},[0] if done else [],k=='heQ')
 if k=='heQ':return
 if done:
  box(230,387,1140,168,white,27,silver,3)
  row(['No,','he','is','not.'],465,86,{2:sea},[2],True,gap=32)
  note('質問と同じ be動詞で答える',651,sea,44)
 else:
  row(['No,','he','does','not.'],444,79,blank=[2])
  choices(['is','does'],625,300)
  if k=='wait2':timer(t,d)
def detail():
 header('何を？　どこで？','03','STEP 2・3  ／  本誌 pp.1–2')
 where=after('where')
 if where:tokens=['Where','are','you','going to','play tennis?']
 else:tokens=['What','are','you','going to','do','tomorrow?']
 dot(410,286,85,pink if not where else mint)
 if where:
  with frame(410,276,.78):
   shape([(0,92),(-26,57,-70,18,-70,-15),(-70,-110,70,-110,70,-15),(70,18,26,57,0,92)],coral,ink,5)
   dot(0,-20,28,snow,ink,4)
  txt('どこでテニスをする予定？',551,283,52,ink,'j','l')
 else:
  txt('?',410,278,116,red,'b')
  txt('明日、何をする予定？',551,283,55,ink,'j','l')
 h1=k=='detail' or (k=='what' and t<.63)
 h2=k in ['detail','what'] or (k=='do' and t<1.15)
 if where:h1=t<.94 and k=='where'
 xs,_,sz=row(tokens,482,82,{0:blue,4:red},[0] if k in ('what','where') else [4] if k=='do' else [],True,[i for i,a in [(0,h1),(4,h2)] if a])
 if not h1:guide(xs[0],569,'どこで' if where else '何を',blue,41)
 if not h2:guide(xs[4],569,'テニスをする' if where else 'する',red,41)
def negative():
 header('「～するつもりはない」と伝える','04','STEP 2・3  ／  本誌 pp.1–2')
 pool(since('negative'))
 if k=='negative':
  row(['I','am','going to','swim.'],479,92,{1:sea})
  note('「泳ぐつもりはない」に変えるには？',641,ink,43);return
 y=484
 p=moving('addnot',.72,.70)
 q=1 if since('short')>=1.54 else 0
 before=['I','am','going to','swim.']
 after1=['I','am','not','going to','swim.']
 after2=['I’m','not','going to','swim.']
 x0,_,_=coords(before,92,800,31)
 x1,ww,_=coords(after1,92,800,31)
 x2,_,_=coords(after2,92,800,31)
 z=pop((since('addnot')-1.35)/.43)
 for i,(word,xx) in enumerate(zip(after1,x1)):
  if i==2 and z<=0:continue
  xp=mix(x0[i if i<2 else i-1],xx,p) if i!=2 else xx
  xp=mix(xp,x2[max(0,i-1)],q)
  if i==0 and q>=.7:continue
  if i==1 and q>=.7:word='I’m'
  colr=sea if i==1 else red if i==2 else ink
  if i==2:
   with frame(xp,y,z):
    box(-ww[i]*.5-13,-57,ww[i]+26,129,butter if active==i else pink,14);txt(word,0,0,92,colr,'n')
  else:
   if (i==3 and active in (3,4)) or (i==4 and active==5) or (i<2 and active==i):speak(xp,y,ww[i],92)
   txt(word,xp,y,92,colr,'n')
 if k=='short':note('I am  →  I’m',647,sea,49)
 else:note('be動詞のすぐあとに not',647,red,44)
def order():
 header('語を並べかえて、英文を作ろう','Q3','STEP 3  ／  本誌 p.2',True)
 note('私たちは走るつもりはありません。',238,ink,50)
 words=['We','are','not','going','to','run']
 scrambled=[5,2,1,4,0,3]
 fs=70
 sx,sw,_=coords([words[i].lower() for i in scrambled],fs,800,72)
 dx,dw,_=coords(words,fs,788,46)
 ln(dx[0]-dw[0]/2-8,617,dx[-1]+dw[-1]/2+42,617,silver,5)
 txt('.',dx[-1]+dw[-1]/2+22,560,fs,ink,'n')
 progress=[moving('order1',1.37,.68),moving('order1',2.18,.68),moving('order2',.64,.74),moving('order3',.03,.72),moving('order3',.71,.70),moving('order3',1.78,.80)]
 for i in sorted(range(6),key=lambda j:progress[j]*(1-progress[j])):
  n=scrambled.index(i);p=progress[i];x=mix(sx[n],dx[i],ez((p-.27)/.46));y=mix(336,448,ez(p/.28))+112*ez((p-.72)/.28)
  w=mix(sw[n],dw[i],p)
  co=([blue,sea,red,ink,ink,ink][i] if p>.45 else ink)
  if p<.98:
   box(x-w/2-23,y-47,w+46,101,white,18,silver,4)
  elif active==i:speak(x,y,w,fs)
  elif i==2:box(x-w/2-15,y-46,w+30,102,pink,16)
  txt(words[i] if p>.5 else words[i].lower(),x,y,fs,co,'n')
 if k=='wait3':timer(t,d,1450,650)
 if after('order1'):
  note({'order1':'主語と be動詞','order2':'are のあとに not','order3':'going to ＋ 動詞の原形','read3':'否定文の完成！'}[k],674,sea,39)
def jump():
 header('自分の予定を伝えよう','05','Jump!  ／  本誌 p.2')
 ans=after('jumpEx');book=after('jumpSwap')
 if not ans:
  if k=='jump':
   dot(800,389,205,aqua)
   calendar(800,381,.73,-6)
   smallstar(1035,320,t);smallstar(553,447,t)
   note('今度の土曜日',670,ink,50);return
  row(['What','are','you','going to','do','this Saturday?'],318,78,sung=True,gap=24)
  note('今度の土曜日、何をする予定ですか？',457,ink,46)
  if k=='wait4':timer(t,d,800,624)
  else:badge('あなたなら、どう答える？',800,620,40,ink,white)
  return
 val='read a book' if book else 'play tennis'
 dot(801,315,149,aqua if book else butter)
 if book:openbook(800,308,.79,-7+3*sin(t))
 else:
  racket(812,268,.71,29);ball(942,377-59*abs(sin(2*t)),45,t*54)
 smallstar(588,304,t);smallstar(1029,329,t+1.1)
 if k=='jumpEx':
  note('たとえば、テニスをするなら？',597,ink,53)
 else:
  x,_,_=row(['I','am going to',val,'this Saturday.'],546,79,{1:sea,2:red},[2] if book else [],True,gap=27)
  guide(x[2],617,'本を読む' if book else 'テニスをする',red,36)
def wrap():
 header('予定を伝える文の作り方','06')
 row(['I','am','going to','play','tennis.'],254,84,{0:blue,1:sea,3:red},[0,1] if k=='wrap' else [3])
 row(['Ken','is','going to','play','tennis.'],391,84,{0:blue,1:sea,3:red},[0,1] if k=='wrap' else [3])
 row(['We','are','going to','play','tennis.'],528,84,{0:blue,1:sea,3:red},[0,1] if k=='wrap' else [3])
 badge('主語で be動詞を選ぶ' if k=='wrap' else 'going to ＋ 動詞の原形',800,669,43,ink,snow,'j',37,83)
