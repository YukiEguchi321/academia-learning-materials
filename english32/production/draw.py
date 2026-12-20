from pathlib import Path
import math, functools, os
from math import sin,cos,pi,radians
import skia as s
from contextlib import contextmanager
from functools import lru_cache
W,H=1600,900
ink='#112F43';navy='#102B3C';paper='#FFFAEF';white='#FFFFFF';snow='#FFFDF7';aqua='#BBEBDC';sea='#087666';mint='#D7F5E7';blue='#2261AB';pale='#DDEBFB';red='#C43D25';coral='#FF7756';pink='#FFE1D5';gold='#FFCF55';butter='#FFE997';gray='#466376';silver='#CBD9D9';sky='#B8E5EB';turq='#17A793'
jpfile='/usr/share/fonts/opentype/noto/NotoSansCJK-'
faces={a:s.Typeface.MakeFromFile(str(Path(__file__).parent / b),0) for a,b in [('j',jpfile+'Bold.ttc'),('r',jpfile+'Regular.ttc'),('n','N850.ttf'),('b','N950.ttf'),('m','N700.ttf')]}
def clamp(t):return min(1,max(0,t))
def mix(a,b,t):return a+(b-a)*t
def ez(t):
 t=clamp(t);return t*t*(3-2*t)
def out(t):return 1-(1-clamp(t))**3
def pop(t):
 t=clamp(t)-1;return 1+2.25*t**3+1.25*t**2
@lru_cache(None)
def col(c):return int('ff'+c[1:],16) if isinstance(c,str) else c
@lru_cache(1024)
def paint(c,w=0):
 p=s.Paint(AntiAlias=True,Color=col(c))
 if w:
  p.setStyle(s.Paint.kStroke_Style);p.setStrokeWidth(w);p.setStrokeCap(s.Paint.kRound_Cap);p.setStrokeJoin(s.Paint.kRound_Join)
 return p
def begin(cv):
 global C; C=cv; C.clear(col(paper))
@contextmanager
def frame(x=0,y=0,scale=1,rot=0,sy=None):
 C.save();C.translate(x,y)
 if rot:C.rotate(rot)
 if scale!=1 or sy!=None:C.scale(scale,sy if sy!=None else scale)
 yield
 C.restore()
def clip(x,y,w,h,r=0):
 rc=s.Rect.MakeXYWH(x,y,w,h)
 if r:C.clipRRect(s.RRect.MakeRectXY(rc,r,r),doAntiAlias=True)
 else:C.clipRect(rc)
def box(x,y,w,h,c,r=0,line=None,lw=4):
 if w<=0 or h<=0:return
 rect=s.Rect.MakeXYWH(x,y,w,h)
 if c:C.drawRoundRect(rect,r,r,paint(c))
 if line:C.drawRoundRect(rect,r,r,paint(line,lw))
def oval(x,y,rx,ry,c,line=None,lw=4):
 rect=s.Rect.MakeXYWH(x-rx,y-ry,2*rx,2*ry)
 if c:C.drawOval(rect,paint(c))
 if line:C.drawOval(rect,paint(line,lw))
def dot(x,y,r,c,line=None,lw=4):oval(x,y,r,r,c,line,lw)
def ln(x,y,X,Y,c=ink,w=4):C.drawLine(x,y,X,Y,paint(c,w))
def arc(x,y,rx,ry,start,angle,c,w=4):
 C.drawArc(s.Rect.MakeXYWH(x-rx,y-ry,2*rx,2*ry),start,angle,False,paint(c,w))
def shape(pts,c=None,line=None,lw=4,close=True):
 p=s.Path();p.moveTo(*pts[0])
 for pt in pts[1:]:
  if len(pt)==6:p.cubicTo(*pt)
  elif len(pt)==4:p.quadTo(*pt)
  else:p.lineTo(*pt)
 if close:p.close()
 if c:C.drawPath(p,paint(c))
 if line:C.drawPath(p,paint(line,lw))
def path(pts,c=ink,w=5):shape(pts,None,c,w,False)
def arrow(x,y,x2,y2,c=ink,w=5,ss=15):
 a=math.atan2(y2-y,x2-x)
 ln(x,y,x2,y2,c,w)
 for k in [-1,1]:ln(x2,y2,x2-ss*cos(a+k*.65),y2-ss*sin(a+k*.65),c,w)
@lru_cache(1500)
def font(f,sz):
 ft=s.Font(faces[f],sz);ft.setSubpixel(True);ft.setEdging(s.Font.Edging.kAntiAlias);ft.setHinting(s.FontHinting.kNone);return ft
@lru_cache(30000)
def width(st,sz,f='j'):return font(f,sz).measureText(st)
def txt(st,x,y,sz,c=ink,f='j',align='c',limit=0):
 sz=round(sz,2);w=width(st,sz,f)
 if limit and w>limit:sz=round(sz*limit/w,2);w=width(st,sz,f)
 x0=x-({'l':0,'c':.5,'r':1}[align])*w
 C.drawString(st,x0,y+sz*(.365 if f in ('j','r') else .335),font(f,sz),paint(c))
 return w
def badge(st,x,y,fs,bg=ink,fg=white,f='j',pad=20,h=0):
 h=h or fs*1.64
 w=width(st,fs,f)+pad*2;box(x-w/2,y-h/2,w,h,bg,h*.5);txt(st,x,y-1,fs,fg,f)
def spark(x,y,r,c=gold,ang=0):
 with frame(x,y,r/20,ang):
  shape([(0,-25),(3,-3,19,0),(3,3,0,25),(-3,3,-19,0),(-3,-3,0,-25)],c)
def tick(x,y,sc=1,c=sea):
 with frame(x,y,sc):path([(-14,-1),(-4,10),(15,-12)],c,7)
def booklogo(x,y,sc=1,co=sea):
 with frame(x,y,sc):
  for k in [-1,1]:
   with frame(0,0,k,0,1):
    shape([(2,-10),(9,-18,25,-17),(25,14),(11,12,2,19)],co)
    ln(8,-4,19,-7,paper,2.7);ln(8,4,19,1,paper,2.7)
def logo(x,y):
 booklogo(x,y,.87);txt('academia',x+34,y-1,34,ink,'b','l')
def header(title,number,tag='',check=False):
 box(0,0,1600,139,snow)
 ln(67,137,1533,137,'#D9E3DB',3)
 badge(number,134,69,35,red if check else ink,white,'b',25,61)
 txt(title,224,66,49,ink,'j','l',945)
 if tag: txt(tag,1525,69,31,gray,'j','r')
 else:logo(1327,69)
def timer(t,dur,x=1440,y=647):
 u=clamp(t/dur)
 dot(x,y,54,white);dot(x,y,49,None,silver,9)
 arc(x,y,49,49,-90,360*(1-u),sea,9)
 txt(str(max(1,math.ceil(dur-t))),x,y-1,46,ink,'b')
def note(st,y=646,color=ink,fs=44):
 txt(st,800,y,fs,color,'j','c',1475)
def smallstar(x,y,t):
 spark(x,y,19+5*sin(t*3),gold,-9);spark(x+31,y+12,10-3*sin(t*3),coral,10)
def cloud(x,y,scale):
 with frame(x,y,scale):
  box(-83,-20,166,40,snow,20);dot(-39,-20,24,snow);dot(6,-30,39,snow);dot(44,-18,24,snow)
def racket(x,y,z=1,rot=0):
 with frame(x,y,z,rot):
  path([(-54,80),(-6,145),(-6,250),(6,250),(6,145),(54,80)],ink,26)
  path([(-54,80),(-6,145),(-6,250),(6,250),(6,145),(54,80)],coral,14)
  box(-21,147,42,112,ink,10)
  for i in range(6):ln(-15,155+i*17,15,164+i*17,'#506375',5)
  box(-24,251,48,16,gold,6,ink,4)
  oval(0,0,93,120,coral,ink,6);oval(0,0,78,104,'#F7FDE9',ink,4)
  for i in range(-4,5):
   xx=i*16; yy=104*(1-(xx/78)**2)**.5;ln(xx,-yy,xx,yy,'#609B98',2.5)
  for i in range(-5,6):
   yy=i*18; xx=78*(1-(yy/104)**2)**.5;ln(-xx,yy,xx,yy,'#609B98',2.5)
  arc(0,0,86,112,-162,81,'#FFBC91',4)
def ball(x,y,r,rot):
 with frame(x,y,r/44,rot):
  dot(0,0,44,'#D8EC59',ink,4.8)
  path([(-35,-22),(-8,-20,-3,16,-34,24)],snow,4.6)
  path([(35,22),(8,20,3,-16,34,-24)],snow,4.6)
  oval(-9,-28,10,4,'#F8FFBA')
def calendar(x,y,z=1,rot=0,book=False):
 with frame(x,y,z,rot):
  box(-203,-199,419,433,ink,34)
  box(-210,-210,420,426,snow,36,ink,7)
  with frame():
   clip(-210,-210,420,426,36);box(-210,-210,420,99,coral)
  ln(-208,-111,208,-111,ink,6)
  for a in [-143,143]:
   dot(a,-167,19,ink);box(a-10,-244,20,78,gold,11,ink,5)
  txt('SAT',0,-160,54,ink,'b')
  if book:
   openbook(0,45,.88)
  else:
   box(-178,-78,356,260,mint,18)
   with frame():
    clip(-178,-78,356,260,18);ln(-180,119,180,119,white,6);ln(20,-78,20,181,white,6);ln(-178,-35,180,-35,white,6)
   racket(26,-2,.68,39)
def openbook(x,y,z=1,rot=0):
 with frame(x,y,z,rot):
  shape([(-175,-89),(0,-57),(175,-89),(175,102),(19,119),(9,132,-9,132,-19,119),(-175,102)],turq,ink,6)
  for k in [-1,1]:
   with frame(0,0,k,0,1):
    shape([(0,-67),(55,-100,155,-99),(155,85),(71,78,0,108)],snow,ink,5)
    for j in range(5):path([(23,-48+j*28),(71,-65+j*28,132,-64+j*28)],'#9FB8B7',5)
  shape([(68,-103),(102,-108),(102,-16),(85,-31),(68,-12)],coral,ink,4)
def intro(t):
 dot(1226,390,330,aqua)
 for j in range(6):
  for i in range(5):
   if i+j<7:dot(1390+i*35,80+j*31,4.4,sea)
 logo(118,98)
 badge('中２英語',188,232,34,ink,white,'j',24,61)
 txt('UNIT 1    /    PART 1',321,232,39,sea,'b','l')
 with frame(87,380+26*(1-out(t/.55))):
  txt('be going to',0,0,143,ink,'b','l',805)
  p=out((t-.22)/.8)
  if p>0:
   with frame():
    clip(0,80,813*p,59);path([(3,111),(380,81,790,99)],coral,14)
 txt('これからの予定を伝えよう',93,598,59,ink,'j','l',790)
 calendar(1214,402+7*sin(t*1.9),1.09,-7+1.7*sin(t*1.8))
 ball(1405+20*sin(t*2),491-100*abs(sin(t*2.3)),64,24+t*64)
 smallstar(958,179,t);smallstar(1513,601,t+1)
 path([(915,589),(901,663,998,665,996,610),(996,572,921,610,944,667),(961,705,1019,711,1083,701)],sea,5)
 path([(1059,690),(1083,701),(1066,719)],sea,5)
def plane(x,y,z=1,a=-10):
 with frame(x,y,z,a):
  shape([(-104,-7),(-126,-58),(-99,-58),(-52,-14),(73,-14),(103,-14,122,7,113,14),(67,26,-84,22,-112,9)],snow,ink,4)
  shape([(-20,-14),(-71,-77),(-42,-77),(35,-14)],coral,ink,4)
  shape([(41,9),(-46,77),(-76,77),(-22,9)],coral,ink,4)
  for u in [-62,-37,-12,13,38,63]:dot(u,1,5,ink)
  ln(84,-8,94,2,ink,6)
def singapore(t):
 with frame():
  clip(0,0,1600,389)
  box(0,0,1600,390,'#B9EBEF')
  dot(1098,119,77,'#FFDA6F')
  cloud(372+t*1.8,110,.72);cloud(1441-t*1.4,83,.9);cloud(813-t*1.2,66,.53)
  for i in range(35):
   h=60+(i*47%92); x=i*51-23
   box(x,331-h,50,h,'#81C8CE',4)
   for j in range(3):box(x+6+j*14,344-h,5,h-32,'#A9DDE0')
  for i in range(12):
   h=94+(i*63%123);x=i*65-14
   if i==7:h+=61
   co=['#327487','#448D99','#1C657B'][i%3]
   box(x,332-h,62,h,co,3)
   if i%3==1:box(x+7,322-h,48,14,co,3)
   for j in range(0,h-22,21):
    for ii in range(3):
     box(x+9+ii*17,348-h+j,9,9,('#FFDC81' if (ii+i*j)%5==0 else '#A3DBD5'),1)
  for x in (884,1006,1128):
   shape([(x,128),(x+68,128),(x+100,324),(x-26,324)],snow,ink,4)
   shape([(x+6,130),(x+47,130),(x+61,324),(x-4,324)],'#308495',ink,2)
   for i in range(13):ln(x+5-i*.63,139+i*14,x+48+i*.83,139+i*14,'#9AE0DD',4)
  shape([(784,102),(1251,91),(1247,113,1219,131,1163,132),(867,139),(814,136,784,102)],snow,ink,5)
  for i in range(19):dot(844+i*20,99-i*.42,9 if i%3 else 14,sea)
  path([(823,105),(1216,97)],ink,6)
  fx,fy=1396,199
  dot(fx,fy,110,None,ink,5);dot(fx,fy,99,None,snow,3)
  for i in range(20):
   a=i*pi/10+t*.04;X=fx+110*cos(a);Y=fy+110*sin(a)
   ln(fx,fy,X,Y,'#347B85',2);box(X-10,Y-6,20,12,coral,6,ink,2)
  path([(1339,322),(fx,fy),(1453,322)],ink,8);dot(fx,fy,9,snow,ink,4)
  for i in range(63):dot(i*26,325,13+i%5*3,sea if i%3 else turq)
  box(0,326,1600,70,'#34AFAE')
  for j in range(4):
   for i in range(11):
    x=(i*153+j*64+t*(7-j*3))%1710-90;ln(x,339+j*15,x+50-(i%3)*13,339+j*15,'#B9F6E5',4)
  a=78+31*t
  for i in range(7):ln(a-100-36*i,146+8*i,a-116-36*i,150+8*i,snow,5)
  plane(a,127+6*sin(t),.69,-11)
  badge('SINGAPORE',1396,337,30,ink,white,'b',26,54)
def avatar(x,y,z,t,who=0):
 skin=['#FFDBB4','#F0AF81','#FFE0C1','#FFCD9D'][who]
 hair=[ink,'#583F39','#5D3D39',ink][who]
 shirt=[coral,gold,'#79CCBD','#93B4EA'][who]
 with frame(x,y,z):
  if who==2:
   oval(-80,-66,41,52,hair,ink,5)
   shape([(-81,-52),(-59,-40,-57,36,-115,70),(-101,-1,-146,9,-111,-51)],hair,ink,5)
  shape([(-96,149),(-94,88,-70,67,-25,57),(25,57),(73,69,92,80,96,149)],shirt,ink,5)
  ln(-51,119,-53,148,ink,4);ln(51,119,53,148,ink,4)
  path([(-29,62),(0,125,29,62)],snow,12)
  box(-17,23,34,57,skin,17,ink,5)
  dot(41,109,11,snow,ink,3);ln(35,108,46,109,ink,2)
  with frame(0,1.8*sin(2.3*t+who),1,2.7*sin(t*1.2+who)):
   oval(0,-20,78,86,hair,ink,5)
   for k in [-1,1]:
    dot(k*69,10,18,skin,ink,5)
   shape([(-66,-30),(-54,-65,49,-76,66,-32),(67,27,52,62,0,64),(-51,63,-72,28,-66,-30)],skin,ink,5)
   if who in (0,2):
    shape([(-69,7),(-83,-58,-62,-99,6,-100),(54,-98,86,-54,67,-1),(51,-15,40,-35,37,-56),(16,-27,-9,-21,-27,-20),(-20,-34,-18,-45),(-37,-21,-54,-15,-69,7)],hair,ink,4)
    for y0 in [-48,-38]:ln(-60,y0,-46,y0-8,gold,4)
   else:
    shape([(-70,5),(-84,-36,-71,-73,-52,-83),(-65,-102),(-27,-95),(14,-124),(19,-107),(72,-100,89,-61,69,1),(52,-21,46,-38),(37,-21),(7,-43),(-6,-24),(-40,-42)],hair,ink,5)
   for k in [-1,1]:
    px=k*28
    if (t+who*.68)%3.8<.14:arc(px,6,8,5,190,160,ink,4)
    else:oval(px,6,4.9,8.6,ink)
    path([(px-9,-13),(px,-18,px+8,-14)],ink,3)
    oval(k*44,25,10,5,'#F59075')
   arc(0,24,14,12,17,146,ink,4)
   if who==3:
    for k in [-1,1]:dot(28*k,7,20,None,ink,3)
    ln(-8,6,8,6,ink,4)
def court(t,players):
 with frame():
  clip(0,0,1600,365);box(0,0,1600,365,sky)
  cloud(388+t*2,123,1.02);cloud(1204-t*2,99,.84);dot(1390,79,45,gold)
  for i in range(38):
   dot(i*48,226,48+i*31%60,'#77C49A' if i%3 else '#8DCCA1')
  for i in range(21):dot(i*83,249,56+i*17%48,sea)
  box(0,271,1600,98,'#4CB9A5')
  for i in range(0,1600,59):ln(i,220,i,289,'#ACDECB',2)
  for i in range(219,288,15):ln(0,i,1600,i,'#ACDECB',2)
  ln(0,215,1600,215,snow,8)
  for k in [-1,1]:ln(800+450*k,275,800+620*k,370,snow,7)
  ln(0,309,1600,309,snow,5)
  for j,a in enumerate(players):avatar(800+(j-(len(players)-1)/2)*267,196,1.18,t,a)
  racket(1107,135,.72,21+sin(t*1.8)*3)
  ball(1227,236-74*abs(sin(1.9*t)),36,t*40)
def goggles(x,y,z=1,a=0):
 with frame(x,y,z,a):
  oval(0,-18,134,50,None,ink,23);oval(0,-18,134,50,None,coral,14)
  path([(-43,5),(0,-26,43,5)],ink,18);path([(-43,5),(0,-26,43,5)],gold,10)
  for k in [-1,1]:
   with frame(67*k,0,1,-9*k):
    box(-50,-30,100,76,coral,34,ink,6)
    box(-39,-19,78,54,'#72CDE4',23,ink,4)
    ln(-14,2,-1,-9,snow,6);ln(0,15,21,-4,snow,6)
def pool(t):
 with frame():
  clip(0,138,1600,175)
  box(0,138,1600,175,'#BBEAF2')
  for j in range(3):
   for i in range(19):
    x=i*107+22*sin(t+j*2)-40; y=167+57*j
    path([(x,y),(x+27,y+22,x+54,y),(x+80,y-22,x+107,y)],'#7CCCDD' if j==1 else '#F1FDF6',5)
  goggles(800,234+5*sin(2*t),1.1,6*sin(t))
def picbook(x,y,z=1):
 with frame(x,y,z):
  box(-144,-167,300,360,snow,15,ink,6)
  ln(-141,171,153,171,ink,4)
  box(-154,-193,311,358,coral,16,ink,6)
  box(-154,-193,36,358,ink,14);ln(-105,-191,-105,161,ink,4)
  box(-82,-155,208,256,snow,10)
  txt('基本文',20,-103,39);txt('マスター',20,-54,37);txt('32',20,19,89,red,'b')
  ln(-51,124,91,124,ink,6)
def closeup(t):
 box(0,0,1600,760,paper)
 dot(316,378,243,aqua)
 with frame(319,385,1,-8+2*sin(t)):
  picbook(0,0,1.04)
 smallstar(133,172,t);smallstar(520,547,t+1)
 badge('学校ワークへ',812,163,41,ink,white,'j',30)
 txt('基本文マスター32',648,289,77,ink,'j','l')
 txt('本誌 １〜２ページ',648,404,70,sea,'j','l')
 txt('UNIT 1    /    PART 1',1003,164,37,gray,'b','l')
 for j,label in enumerate(['解く','丸つけ','直す']):
  x=698+311*j
  tick(x,544,1.3);txt(label,x+33,544,41,ink,'j','l')
  if j<2:arrow(x+197,544,x+245,544,gray)
 txt('浜島書店『基本文マスター32』中２  NEW HORIZON 対応',800,660,28,gray)
 txt('英語ドリル ＆ ワーク　｜　中２英語',800,711,25,gray)
