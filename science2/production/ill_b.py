"""Weather and electricity. All artwork uses the same 480 by 300 canvas."""
from math import sin,cos,pi,hypot

N='#132D49'
T='#18BCAD'
Y='#FFCB45'
R='#FC745B'
B='#4385EF'
P='#CDEAFF'
G='#88DFC7'
W='#FFFFFF'
O='none'


def draw(n):
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="480" height="300" viewBox="0 0 480 300">']
    def add(tag,args,c,s,w):
        parts.append(f'<{tag} {args} fill="{c}" stroke="{s}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>')
    def path(d,c=O,s=N,w=5):
        add('path', f'd="{d}"', c,s,w)
    def rect(x,y,width,height,c=W,r=0,s=N,w=5):
        add('rect',f'x="{x}" y="{y}" width="{width}" height="{height}" rx="{r}" ry="{r}"',c,s,w)
    def circ(x,y,r,c=W,s=N,w=5):
        add('circle',f'cx="{x}" cy="{y}" r="{r}"',c,s,w)
    def line(x,y,u,v,c=N,w=5):
        path(f'M{x} {y} L{u} {v}',O,c,w)
    def arrow(x,y,u,v,c=N,w=7,a=18):
        dx,dy=u-x,v-y
        l=hypot(dx,dy)
        i,j=dx*a/l,dy*a/l
        line(x,y,u-i*.5,v-j*.5,c,w)
        path(f'M{u} {v} l{-i+j*.55} {-j-i*.55} l{-j*1.1} {i*1.1}Z',c,c,2)
    def sun(x,y,r):
        circ(x,y,r,Y)
        for j in range(8):
            t=pi*j/4
            line(x+(r+10)*cos(t),y+(r+10)*sin(t),x+(r+21)*cos(t),y+(r+21)*sin(t),N,5)
    def cloud(x,y,k=1,c=W):
        parts.append(f'<g transform="translate({x} {y}) scale({k})">')
        path('M-54 30 C-100 25 -90 -30 -50 -24 C-31 -76 39 -67 44 -16 C88 -29 102 27 64 30 Z',c,N,5/k)
        parts.append('</g>')
    def water():
        path('M24 225 Q42 213 60 225 T96 225 T132 225 T168 225 T204 225 T240 225 T276 225 T312 225 T348 225 T384 225 T420 225 T456 225 V265 H24Z',B)
        for x in [51,113,174,236,298,360,422]:
            line(x-12,246,x+12,246,W,4)
    def drop(x,y,k):
        parts.append(f'<g transform="translate({x} {y}) scale({k})">')
        path('M0 -34 C-8 -19 -25 -3 -25 10 C-25 43 25 43 25 10 C25 -3 8 -19 0 -34Z',B,N,4/k)
        path('M-14 6 Q-15 15 -8 19',O,W,5/k)
        parts.append('</g>')
    def gauge(x,y,r,needle):
        circ(x,y,r,T)
        circ(x,y,r-12,W,N,4)
        for j in range(9):
            t=pi*(1+j/8)
            line(x+(r-24)*cos(t),y+(r-24)*sin(t),x+(r-36)*cos(t),y+(r-36)*sin(t),N,4)
        line(x,y,x+(r-28)*cos(needle),y+(r-28)*sin(needle),R,8)
        circ(x,y,9,N)
        rect(x-19,y+23,38,10,Y,4,N,3)
    def battery(x,y):
        path(f'M{x-11} {y-35}v70 M{x+12} {y-18}v36',O,N,7)
        path(f'M{x-47} {y-22}h18 M{x-38} {y-31}v18 M{x+25} {y-22}h18',O,R,5)
    def bulb(x,y,r=27):
        circ(x,y,r,Y)
        d=r*.68
        path(f'M{x-d} {y-d}l{2*d} {2*d} M{x+d} {y-d}l{-2*d} {2*d}',O,N,5)
        for s in [-1,1]:
            for i in [-1,1]:
                line(x+s*(r+1),y+i*(r+1),x+s*(r+9),y+i*(r+9),R,5)
    def charge(x,y,positive):
        circ(x,y,22,R if positive else B)
        line(x-10,y,x+10,y,W,5)
        if positive: line(x,y-10,x,y+10,W,5)
    if n==17:
        sun(337,77,37)
        cloud(260,104,.86)
        gauge(312,190,87,5.37)
        path('M90 191 V52 C90 20 138 20 138 52 V191 C175 219 155 272 114 272 C73 272 53 219 90 191 Z',W)
        circ(114,227,31,R,O)
        rect(105,108,18,120,R,9,O)
        for j in range(7):
            line(151,58+20*j,167+(j%2==0)*13,58+20*j)
    if n==18:
        water()
        sun(85,70,30)
        for x in [92,151,210]:
            arrow(x,193,x,140 if x<200 else 127,T,8)
        cloud(308,87,1.14)
        for x in [268,321,374]:
            drop(x,166,.72)
        line(147,76,175,76,B,6)
        arrow(138,96,192,96,B,6,13)
    if n==19:
        path('M53 242 L53 231 Q222 209 311 38 L311 242Z',P,O)
        for y in range(74,241,42):
            line(53,y,315,y,'#A7CEDE',3)
        for x in range(94,311,42):
            line(x,241,x,45,'#A7CEDE',3)
        arrow(53,242,339,242,N,5,14)
        arrow(53,242,53,21,N,5,14)
        path('M53 231 Q222 209 311 38',O,B,8)
        # At t=.60 the saturation curve is at (227,151).
        arrow(303,151,235,151,R,7,15)
        circ(227,151,8,Y,N,4)
        circ(303,151,8,Y,N,4)
        path('M227 164v10 m0 12v10 m0 12v10 m0 12v10',O,N,4)
        drop(390,140,1.75)
    if n==20:
        path('M30 120H450V255H30Z','#FFD9C2',O)
        path('M30 120 H148 Q237 145 267 255 H30Z',P,O)
        path('M122 113Q237 128 267 255 M25 255H455')
        arrow(65,203,187,203,B,10,25)
        arrow(373,211,289,130,R,10,25)
        cloud(204,96,1.29,W)
        cloud(258,97,.95,P)
        for x in [162,183,204,225]:
            line(x,145,x-9,164,B,5)
        path('M30 265H450V275H30Z',G,O)
    if n==21:
        water()
        path('M24 196 H167 L261 265 H24Z',G)
        rect(61,149,72,47,W)
        path('M47 149 L96 107 L147 149 Z',R)
        rect(90,166,16,29,Y,0,N,4)
        sun(89,60,25)
        arrow(371,179,196,179,B,10,24)
        arrow(174,137,174,63,R,9,20)
        arrow(203,48,368,48,T,9,20)
        arrow(401,64,401,144,B,9,20)
    if n==22:
        water()
        path('M122 266 L274 98 L420 266Z',G)
        path('M212 167 L274 98 L336 170 L294 157 L274 180 L254 154 Z',W)
        sun(400,79,31)
        arrow(35,143,103,96,B,7,17)
        arrow(33,180,89,143,B,7,17)
        cloud(161,77,1.08)
        for x,y in [(118,143),(180,141),(150,176)]:
            for i in range(3):
                u=11*cos(i*pi/3)
                v=11*sin(i*pi/3)
                line(x-u,y-v,x+u,y+v,B,4)
        arrow(363,169,418,218,R,7,17)
    if n==23:
        path("M81 102H286L268 255Q188 278 103 255Z",P)
        path("M111 123H131L145 240H126Z",W,O)
        path("M81 102 C81 71 286 71 286 102 C286 133 81 133 81 102Z",T)
        path("M177 103L215 30Q225 16 239 36L204 110",W)
        line(204,80,190,107,R,7)
        for x,y,k in [(283,170,.71),(260,222,.43),(306,233,.41)]:drop(x,y,k)
        for i in range(3):
            t=pi*i/3
            x,y=43*cos(t),43*sin(t)
            line(380-x,131-y,380+x,131+y,B,7)
            for z in [-1,1]:
                u,v=380+z*x,131+z*y
                for a in [-1,1]:
                    line(u-z*x*.21+a*y*.18,v-z*y*.21-a*x*.18,u,v,B,6)
    if n==25:
        battery(240,57)
        path("M229 57H60V160H416V57H252 M158 160V241H371V160",O,N,6)
        circ(60,110,29,Y)
        path("M47 124L60 95L73 124 M53 114H67")
        circ(263,241,29,P)
        path("M250 228L263 255L276 228")
        for x in [158,371]:circ(x,160,8,N)
        rect(212,140,102,40,T)
    if n in [24,27]:
        path('M229 57 H76 V233 H404 V57 H252',O,N,7)
        battery(240,57)
        if n==24:
            bulb(240,233,38)
            arrow(148,57,96,57,T,9,22)
            arrow(76,117,76,186,T,9,22)
            arrow(404,186,404,117,T,9,22)
            arrow(299,233,367,233,T,9,22)
        else:
            line(76,144,404,144,N,7)
            for x in [76,404]:
                circ(x,144,8,N)
            for x,y in [(160,144),(320,144),(240,233)]:
                rect(x-44,y-18,88,36,T,2)
                line(x-30,y-7,x+30,y-7,G,4)
    if n==26:
        for i in range(1,6):
            line(69,253-i*40,422,253-i*40,'#9BC3DD',3)
            line(69+i*64,44,69+i*64,253,'#9BC3DD',3)
        arrow(69,253,438,253,N,6,18)
        arrow(69,253,69,22,N,6,18)
        line(69,253,389,53,B,7)
        line(69,253,389,153,T,7)
        for i in range(1,6):
            circ(69+i*64,253-i*40,8,Y,N,4)
            circ(69+i*64,253-i*20,8,W,N,4)
    if n==28:
        path('M72 77 L89 103 V248 Q89 266 107 266 H313 Q331 266 331 248 V103 L347 77 Z',W)
        path('M92 127 H328V245Q328 263 310 263H110Q92 263 92 245Z',P,O)
        path('M157 60 V221 H281 V60',O,N,7)
        for i in range(5):
            rect(167+i*22,196,12,50,R,5,N,4)
        for x in [184,218,252]: path(f'M{x} 180q10 -9 0 -18t0 -18',O,R,5)
        for x in [104,354]: line(x,60,x+53 if x<200 else x-73,60)
        circ(104,60,8,Y)
        circ(354,60,8,Y)
        for j in range(4):line(96,144+j*25,117+j%2*10,144+j*25,N,4)
    if n==29:
        rect(307,44,105,207,W,24)
        rect(320,58,79,178,P,13,O)
        path('M324 149H394V224Q394 233 385 233H333Q324 233 324 224Z',T,O)
        rect(340,30,39,14,N,3)
        path('M365 88L331 153H353L341 202L389 131H367Z',Y,N,4)
        rect(141,31,52,27,T,6)
        rect(154,57,26,23,N)
        gauge(167,170,100,3.85)
    if n==30:
        for x in [93,387]:
            line(x,46,x,85)
            line(x-47,45,x+47,45)
            circ(x,150,67,W)
        for x,y in [(74,127),(121,143),(82,177)]:
            charge(x,y,False)
            charge(480-x,y,False)
        arrow(235,150,176,150,T,9,20)
        arrow(245,150,304,150,T,9,20)
        line(48,247,138,247,B,6)
        line(342,247,432,247,B,6)
    if n==31:
        for y,x in [(35,42),(77,90)]:
            path(f'M142 150 C{x} 150 {x} {y} 170 {y} H310 C{480-x} {y} {480-x} 150 338 150',O,N,4)
            path(f'M142 150 C{x} 150 {x} {300-y} 170 {300-y} H310 C{480-x} {300-y} {480-x} 150 338 150',O,N,4)
            for v in [y,300-y]:arrow(214,v,255,v,N,4,17)
        rect(139,115,202,70,R)
        rect(240,115,101,70,B)
        line(147,125,232,125,'#FFA98A',5)
        line(248,125,332,125,P,5)
    if n==32:
        path('M229 53H53V237H118V104H141V164 M252 53H427V237H357V104H335V164',O,N,6)
        battery(240,53)
        # Coil, with its rear loops behind the iron core.
        for i in range(6):
            x=155+i*30
            path(f'M{x} 164 C{x} 85 {x+16} 85 {x+16} 164',O,N,14)
            path(f'M{x} 164 C{x} 85 {x+16} 85 {x+16} 164',O,R,6)
        rect(101,135,271,47,P,9)
        rect(92,124,19,69,T,4)
        for i in range(7):
            x=141+i*30
            path(f'M{x} 154 C{x} 221 {x+14} 221 {x+14} 154',O,N,14)
            path(f'M{x} 154 C{x} 221 {x+14} 221 {x+14} 154',O,R,6)
        arrow(184,53,114,53,T,8,19)
        arrow(318,53,276,53,T,8,19)
    return ''.join(parts)+'</svg>'
