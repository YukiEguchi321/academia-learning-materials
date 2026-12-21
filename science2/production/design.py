"""Shared, scalable typesetting for the study sheets and chaptered videos."""
from functools import lru_cache
from pathlib import Path
import re
import skia as sk
from jobs import CODES, domain, group

INK='132D49'
DARK='233E54'
MUTED='52697B'
HAIR='BDCCD4'
PAPER='FFFFFF'
FOG='F3F6F8'
YELLOW='FFD65B'
ACCENTS=['006BB0','007760','3F59AC','9B460E']
TINTS=['E5F5FF','E3F6EE','EBF0FF','FFF3D8']

@lru_cache
def font(sz,b,alt=False):
    style='Bold' if b else 'Regular'
    path=(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{"-Bold" if b else ""}.ttf'
          if alt else f'/usr/share/fonts/opentype/noto/NotoSansCJK-{style}.ttc')
    f=sk.Font(sk.Typeface.MakeFromFile(path,0),sz)
    f.setSubpixel(True)
    f.setLinearMetrics(True)
    f.setHinting(sk.FontHinting.kNone)
    return f

@lru_cache(16384)
def chunks(s,z,b):
    if not s:return []
    f=font(z,b)
    if 0 not in f.textToGlyphs(s):
        return [(f,s,f.measureText(s))]
    runs=[]
    for ch in s:
        ff=font(z,b,not f.unicharToGlyph(ord(ch)))
        if not ff.unicharToGlyph(ord(ch)):raise ValueError('Missing glyph '+ch)
        if runs and runs[-1][0] is ff:runs[-1][1]+=ch
        else:runs.append([ff,ch])
    return [(ff,t,ff.measureText(t)) for ff,t in runs]

def width(s,z,b=True):
    return sum(w for _,_,w in chunks(s,z,b))

def wrap(s,z,w,b=True):
    lines=[]
    while s:
        if width(s,z,b)<=w:
            lines.append(s)
            break
        i=1
        while i<len(s) and width(s[:i+1],z,b)<=w:i+=1
        while i>1 and (s[i] in '、。）」』！？・，：％℃ーっゃゅょがをはにの' or s[i-1] in '（「『' or
                re.match(r'[0-9０-９a-zA-Z.₁₂₃₄₅₆]{2}',s[i-1:i+1])):i-=1
        lines.append(s[:i].rstrip())
        s=s[i:].lstrip()
    return lines


def paint(color):
    return sk.Paint(AntiAlias=True,Color=int('ff'+color,16))

@lru_cache(32)
def illustration(n):
    import cairosvg
    if n<=16:from ill_a import draw
    else:from ill_b import draw
    data=cairosvg.svg2png(bytestring=draw(n).encode(),output_width=1200,output_height=750)
    return sk.Image.MakeFromEncoded(sk.Data.MakeWithCopy(data)).makeRasterImage()

class Sheet:
    def __init__(self,c,n,d):
        self.c,self.n,self.d=c,n,d
        self.a,self.t=ACCENTS[group(n)],TINTS[group(n)]
        self.code=CODES[n-1]
        self.field=domain(n)
        c.clear(sk.ColorWHITE)
    def box(self,x,y,w,h,col,r=0):
        self.c.drawRoundRect(sk.Rect.MakeXYWH(x,y,w,h),r,r,paint(col))
    def line(self,x,y,u,v,color=HAIR,weight=.75):
        p=paint(color)
        p.setStrokeWidth(weight)
        self.c.drawLine(x,y,u,v,p)
    def text(self,s,x,y,z,col=INK,b=True,w=None,align='left'):
        if w:
            while width(s,z,b)>w:z-=.25
        if align=='center':x-=width(s,z,b)/2
        if align=='right':x-=width(s,z,b)
        for ff,t,delta in chunks(s,z,b):
            self.c.drawString(t,x,y,ff,paint(col))
            x+=delta
    def para(self,s,x,y,z,w,nlines,step,col=INK,b=True,center=False):
        while True:
            ls=wrap(s,z,w,b)
            if len(ls)<=nlines:break
            z-=.5
            if z<7:raise ValueError(s)
        for i,t in enumerate(ls):
            self.text(t,x,y+i*step,z,col,b,align='center' if center else 'left')
        return len(ls)
    def diagram(self,x,y,w):
        self.c.drawImageRect(illustration(self.n),sk.Rect.MakeXYWH(x,y,w,w*5/8),
                             sk.SamplingOptions(sk.FilterMode.kLinear))
    def table(self,x,y,w,h,z):
        for i,row in enumerate(self.d['table']):
            self.box(x,y+i*h,w,h,[self.a,FOG,PAPER,FOG][i])
            for j,s in enumerate(row):
                if j:self.line(x+j*w/3,y+i*h+3,x+j*w/3,y+(i+1)*h-3,'FFFFFF' if i==0 else HAIR)
                self.text(s,x+(j+.5)*w/3,y+(i+.5)*h+z*.34,z,PAPER if not i else INK,
                          b=(i==0 or j==0),w=w/3-z*.8,align='center')
        self.line(x,y+4*h,x+w,y+4*h,self.a)
