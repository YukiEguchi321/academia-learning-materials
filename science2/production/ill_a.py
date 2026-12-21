"""Original, scalable science illustrations. 480 x 300, all geometry, no fonts."""
import math

ink, white, clear = '#132D49', '#ffffff', 'none'
red, gold, blue, mint = '#FF7862', '#FFC74E', '#5BA9F4', '#44D2AC'
sky, foam, rose, sea = '#CFEAFD', '#C5F3DC', '#FFD7C9', '#087E78'


def draw(n):
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="480" height="300" viewBox="0 0 480 300">',
           '<g stroke-linejoin="round" stroke-linecap="round">']

    def shape(tag, attrs, fill, stroke, width):
        out.append(f'<{tag} {attrs} fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def p(d, fill=clear, s=ink, w=5):
        shape('path', f'd="{d}"', fill, s, w)

    def e(x,y,rx,ry,c,s=ink,w=5,a=0):
        shape('ellipse', f'cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" transform="rotate({a} {x} {y})"', c,s,w)

    def dot(x,y,r,c,s=ink,w=5):
        e(x,y,r,r,c,s,w)

    def box(x,y,b,h,r,c,s=ink,w=5):
        shape('rect', f'x="{x}" y="{y}" width="{b}" height="{h}" rx="{r}"', c,s,w)

    def arrow(x,y,l=56,c=ink,a=0):
        out.append(f'<g transform="translate({x} {y}) rotate({a})">')
        p(f'M0 0 H{l-10}', clear,c,8)
        p(f'M{l} 0 l-20 -14 v28 Z', c,c,3)
        out.append('</g>')

    def atom(x,y,r,c):
        dot(x,y,r,c)
        dot(x-r*.32,y-r*.36,r*.22,white,clear)

    def molecule(x,y):
        atom(x,y,37,red)
        for dx in [-39,39]:
            atom(x+dx,y+28,25,white)

    def sun(x,y,r):
        for i in range(8):
            a=i*math.pi/4
            dx,dy=math.cos(a),math.sin(a)
            p(f'M{x+dx*(r+12)} {y+dy*(r+12)} l{dx*14} {dy*14}',clear,gold,8)
        dot(x,y,r,gold)
        p(f'M{x-r*.65} {y} q0 {-r*.6} {r*.6} {-r*.65}',clear,white,6)

    def leaf():
        p('M120 224 C110 102 225 77 372 40 C365 145 290 284 120 224Z',mint)
        p('M120 224 Q273 211 372 40 Q335 266 120 224',sea,clear)
        p('M75 254 Q198 188 365 47 M191 183 L211 120 M191 183 L262 185 M263 128 L272 91 M263 128 L315 121')
        p('M120 224 C110 102 225 77 372 40 C365 145 290 284 120 224Z')

    def flask(x,y,bubble=True):
        out.append(f'<g transform="translate({x} {y})">')
        box(-30,0,60,29,6,gold)
        d='M-24 25 V72 L-72 155 Q-82 172 -63 173 H63 Q82 172 72 155 L24 72 V25 Z'
        p(d,white)
        p('M-43 105 Q-23 99 0 105 T43 105 L72 155 Q82 172 63 173 H-63 Q-82 172 -72 155 Z',mint,clear)
        p('M-43 105 Q-23 99 0 105 T43 105',clear,sea,4)
        if bubble:
            for bx,by,r in [(8,62,8),(-12,88,5),(18,126,9),(-18,142,7)]:
                dot(bx,by,r,white,sea,3)
        else:
            for bx in [-24,0,24]:
                box(bx-9,146,18,17,4,white,ink,3)
        p(d)
        box(-35,21,70,14,6,sky)
        p('M-37 125 l-10 18',clear,white,7)
        out.append('</g>')

    def nucleus(x,y):
        dot(x,y,28,'#B79AEF')
        dot(x+6,y-4,9,'#684992',clear)
        dot(x-10,y-11,5,white,clear)

    def bloodcell(x,y,a):
        e(x,y,44,31,red,ink,5,a)
        e(x,y,25,14,'#DE554C','#BB413B',3,a)

    if n in (1,4):
        # Electrolysis and the reverse process. Red oxygen, white hydrogen.
        rev=n==4
        for y in [77,207]:
            molecule(375 if rev else 105,y)
        for y in [80,220]:
            for x in [76,123] if rev else [357,404]:
                atom(x,y,25,white)
        for x in [68,131] if rev else [349,412]:
            atom(x,150,33,red)
        arrow(273 if rev else 207,150,66,ink,180 if rev else 0)
        if n==1:
            p('M244 36 L215 83 H234 L229 111 L263 65 H243 Z',gold,ink,4)

    elif n==2:
        # Iron and sulfur in a mixture and in a compound.
        for i,(x,y) in enumerate([(58,70),(122,53),(164,110),(88,130),(52,195),(122,244),(149,177),(66,253)]):
            atom(x,y,25,gold if i%2 else '#8BA7BF')
        arrow(208,150,55)
        for j in range(4):
            for i in range(2):
                atom(337+56*i,66+j*56,28,gold if (i+j)%2 else '#8BA7BF')
    elif n==3:
        # Bright flame around a strip of metal.
        p('M231 271 C127 264 81 174 143 74 Q145 113 173 132 Q222 80 204 20 Q306 61 299 139 Q343 106 338 80 C406 197 337 285 231 271Z',red)
        p('M233 258 Q138 230 184 151 L203 177 Q246 143 242 95 Q298 153 277 185 L316 153 Q340 239 233 258Z',gold,clear)
        p('M239 249 Q190 221 237 177 Q284 228 239 249Z',white,clear)
        p('M30 252 L224 198 L232 220 L36 276 Z',sky)
        p('M72 59 V117 M43 88 H101 M414 161 V211 M389 186 H439',clear,gold,8)
    elif n==5:
        box(59,103,224,162,23,white)
        box(74,120,194,128,15,'#FFE4B1',gold,4)
        for x in (117,171,225):
            p(f'M{x} 197 c-30 -33 30 -59 0 -92 s23 -41 0 -76',clear,red,10)
        p('M346 190 V55 A20 20 0 0 1 386 55 V190 A42 42 0 1 1 346 190Z',white)
        p('M366 219 V87',clear,red,16)
        dot(366,227,30,red,clear)
        for k in range(6):
            p(f'M401 {56+22*k} h{27 if k%2==0 else 14}',clear,ink,4)
        arrow(303,140,80,red,-90)
    elif n==6:
        for x,b in [(115,False),(365,True)]:
            flask(x,22,b)
            box(x-94,196,188,20,7,white)
            box(x-85,216,170,56,12,blue)
            box(x-42,226,84,36,5,ink)
            for xx in range(3):
                box(x-30+23*xx,238,14,12,2,foam,clear,0)
        p('M217 120 H263 M217 142 H263',clear,ink,8)
    elif n==7:
        for j in range(1,5):
            p(f'M72 {251-50*j} H412 M{72+80*j} 251 V38',clear,'#B5CFE2',3)
        arrow(72,251,222,ink,-90)
        arrow(72,251,364)
        p('M72 251 L392 51',clear,sea,8)
        for i in range(1,5):
            dot(72+80*i,251-50*i,10,gold,ink,4)
    elif n==8:
        # Water decomposition, relative volumes of the gases.
        box(39,53,207,192,22,white)
        p('M41 149 H122 V111 H163 V101 H244 V224 Q244 243 224 243 H61 Q41 243 41 224Z',sky,clear)
        box(122,41,41,143,10,foam)
        p('M43 149 H120 M165 101 H243',clear,blue,5)
        for x in (79,204):
            box(x-9,189,18,58,5,ink)
        for x,y in [(72,170),(91,160),(94,182),(214,153),(195,127)]:
            dot(x,y,7,white,blue,3)
        p('M57 29 H100 M184 29 H225 M204 15 V43')
        for y in [65,132]:
            for x in [333,380]:
                atom(x,y,25,white)
        for x in (325,388):
            atom(x,228,36,red)
    elif n==9:
        box(26,46,208,208,23,mint)
        box(38,58,184,184,17,foam,ink,4)
        box(84,87,112,87,27,sky,blue,4)
        nucleus(88,197)
        for x,y,a in [(60,103,80),(168,207,-25),(58,148,100)]:
            e(x,y,19,10,sea,ink,3,a)
        p('M367 64 C470 59 492 232 367 241 C207 246 280 67 367 64Z',rose)
        nucleus(357,147)
        for x,y,a in [(402,111,36),(322,198,40),(413,181,-40)]:
            e(x,y,18,8,red,ink,3,a)
    elif n==10:
        sun(78,78,36)
        leaf()
        arrow(110,132,39,gold,40)
        arrow(187,46,43,gold,64)
        arrow(405,142,62,blue,-75)
        arrow(383,245,52,sea,-137)
    elif n==11:
        # Paired guard cells around a pore. Vapor flows out through the gap.
        for sign in [1,-1]:
            out.append(f'<g transform="translate(240 186) scale({sign} 1)">')
            p('M-23 -89 C-217 -134 -222 132 -29 92 Q18 80 -14 49 C-77 21 -69 -24 -17 -48 Q18 -70 -23 -89Z',mint)
            for x,y in [(-57,-64),(-114,-41),(-121,9),(-96,58),(-40,67)]:
                e(x,y,14,10,sea,ink,3,15)
            dot(-85,-5,16,gold,ink,4)
            out.append('</g>')
        for x,a in [(225,-117),(240,-90),(255,-63)]:
            arrow(x,71,49,blue,a)
        for x,y in [(218,180),(243,153),(240,127),(258,208),(237,229)]:
            dot(x,y,8,white,blue,4)
    elif n==12:
        # Absorptive surface of a small intestinal villus.
        p('M30 260 Q86 258 98 183 C107 90 132 44 188 44 C246 44 264 92 274 178 Q283 260 342 260 V282 H30Z',rose)
        p('M173 275 V143 Q187 114 201 143 V275',mint,sea,6)
        d='M117 277 Q138 245 137 174 Q145 88 187 88 Q233 88 235 174 Q234 245 257 277'
        p(d,clear,ink,19)
        p(d,clear,red,10)
        for x,y in [(321,62),(364,79),(316,105),(351,131),(413,49),(395,109),(432,155)]:
            dot(x,y,11,gold,ink,4)
        arrow(393,184,136,blue,180)
        arrow(76,175,43,blue)
    elif n==13:
        # Schematic pulmonary and systemic loops.
        p('M223 23 Q137 11 136 85 Q166 103 223 74Z M257 23 Q343 11 344 85 Q314 103 257 74Z',rose)
        p('M240 15 V43 L202 65 M240 43 L278 65')
        box(144,233,192,46,21,foam)
        for x in range(170,321,46):
            dot(x,256,12,mint,ink,3)
        p('M202 142 H85 V57 H138 M144 256 H85 V171 H212',clear,blue,13)
        p('M340 57 H395 V142 H278 M278 171 H395 V256 H336',clear,red,13)
        for x,a,c in [(85,-90,blue),(395,90,red)]:
            for y in [100,205]:
                arrow(x,y,24,c,a)
        for x,y,a,c in [(151,142,180,blue),(123,171,0,blue),(357,142,180,red),(330,171,0,red)]:
            arrow(x,y,24,c,a)
        d='M240 208 C108 124 209 76 240 124 C271 76 372 124 240 208Z'
        p(d,red)
        p('M240 208 C108 124 209 76 240 124 Z',blue)
    elif n==14:
        # Stimulus, sensory organ, outgoing sensory nerve.
        p('M41 181 Q119 66 234 181 Q127 291 41 181Z',white)
        dot(137,180,48,mint)
        dot(137,180,26,ink)
        dot(125,166,10,white,clear)
        p('M48 119 Q122 48 218 109',clear,ink,10)
        p('M137 60 V32 M77 83 L54 49 M195 76 L215 40',clear,gold,8)
        arrow(246,180,53,sea)
        p('M326 191 Q286 167 319 140 Q306 96 353 95 Q378 64 408 104 Q451 105 446 146 Q472 187 422 200 Q384 234 361 195Z',rose)
        p('M313 142 Q351 142 353 115 M407 104 Q374 124 396 143 M364 194 Q351 160 375 156 M422 200 Q389 177 422 163')
    elif n==15:
        # Blood components inside a vessel.
        p('M25 98 Q134 162 241 99 T455 98 V223 Q350 165 241 223 T25 223Z',rose)
        p('M25 83 Q134 147 241 84 T455 83 M25 238 Q134 302 241 238 T455 238',clear,red,11)
        bloodcell(92,184,22)
        bloodcell(265,149,-15)
        bloodcell(388,131,23)
        dot(181,187,39,white)
        for x,y in [(165,197),(178,174),(198,190)]:
            dot(x,y,13,'#9775D6',clear)
        for x,y in [(317,176),(335,162),(292,104),(152,136)]:
            e(x,y,7,5,gold,ink,2)
    elif n==16:
        # Rice plant and its stored starch.
        p('M101 262 Q58 47 171 44 Q223 49 236 121',clear,sea,8)
        p('M98 254 C40 216 26 163 24 98 Q81 130 98 254Z',mint)
        p('M100 263 Q107 172 170 136 Q170 202 100 263Z',mint)
        for x,y,a in [(120,61,38),(150,43,62),(186,38,-42),(208,52,-35),
                      (227,76,-35),(239,108,-29),(204,113,-20),(182,84,-17),
                      (150,85,22)]:
            e(x,y,12,22,gold,ink,4,a)
        arrow(180,186,42,sea)
        p('M262 184 Q249 153 285 147 Q296 116 325 132 Q361 102 380 133 Q421 116 430 157 Q453 157 449 184Z',white)
        for x,y,a in [(299,159,-38),(327,151,35),(366,156,46),(397,150,-31)]:
            e(x,y,5,9,sky,blue,2,a)
        box(313,239,82,32,6,blue)
        p('M246 181 H460 Q444 255 352 255 Q266 255 246 181Z',blue)
        p('M279 199 Q292 224 318 228',clear,white,7)
    else:
        raise ValueError(n)
    return ''.join(out) + '</g></svg>'
