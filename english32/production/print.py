"""Print two A4 pages per lesson. Run with NN or no arguments for the full set.

Python dependencies: skia-python, PyMuPDF. System fonts: Noto Sans CJK JP, Open Sans.
"""
from pathlib import Path
from functools import lru_cache
import json
import sys

import fitz

import skia

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "pdf"
W, H = 210*72/25.4, 297*72/25.4
LEFT, RIGHT = 36, W-36
INK, TEAL, RUST = 0xFF112F43, 0xFF006B5F, 0xFFB43B24
SLATE, GRAY, LINE = 0xFF39576A, 0xFF6E858C, 0xFFC8D6D8
PAPER, TINT, WHITE = 0xFFFFF1E7, 0xFFE0F5EF, 0xFFFFFFFF
FONT_ROOT = Path("/usr/share/fonts")
FACES = {
    "jp": FONT_ROOT / "opentype/noto/NotoSansCJK-Regular.ttc",
    "bold": FONT_ROOT / "opentype/noto/NotoSansCJK-Bold.ttc",
    "en": FONT_ROOT / "truetype/open-sans/OpenSans-Semibold.ttf",
    "heavy": FONT_ROOT / "truetype/open-sans/OpenSans-Bold.ttf",
}
FACES = {name: skia.Typeface.MakeFromFile(str(path), 0) for name, path in FACES.items()}

# New print-only editing activity. Each line has one correction and a reason.
EDIT = {
    1: ("My two friends is going to cook.", "My two friends are going to cook.", "are", "友達が複数なので、主語を they に置き換えて考えます。"),
    2: ("My brother will arrives soon.", "My brother will arrive soon.", "arrive", "will のあとは動詞の原形です。arrives の s を取ります。"),
    3: ("I gave she a flower.", "I gave her a flower.", "her", "花を渡す相手を表すので、she を目的格の her に直します。"),
    4: ("We call he Joe.", "We call him Joe.", "him", "呼ばれる人は目的語です。he の目的格は him です。"),
    5: ("This soup smells nicely.", "This soup smells nice.", "nice", "スープの様子を表す補語には、形容詞の nice を使います。"),
    6: ("When I were six, I lived in Kobe.", "When I was six, I lived in Kobe.", "was", "過去の事実を述べています。when の中の主語は I なので was です。"),
    7: ("If it will rain tomorrow, we will stay home.", "If it rains tomorrow, we will stay home.", "rains", "未来の条件でも if の中は現在形にします。主語は it です。"),
    8: ("I went to bed because I tired was.", "I went to bed because I was tired.", "I was tired", "because のあとも主語、be動詞、様子を表す語の順です。"),
    9: ("I think that she sing well.", "I think that she sings well.", "sings", "that の中の主語は she です。現在の習慣や特性を表すので s をつけます。"),
    10: ("Could you lends me a pencil?", "Could you lend me a pencil?", "lend", "Could you のあとに、頼みたいことを動詞の原形で続けます。"),
    11: ("I got up early to watched the sunrise.", "I got up early to watch the sunrise.", "to watch", "早起きした目的を表します。過去の話でも to のあとは原形です。"),
    12: ("We were happy to saw you.", "We were happy to see you.", "to see", "うれしかった理由を示す to のあとは、saw を原形の see に戻します。"),
    13: ("Do you have anything to drinking?", "Do you have anything to drink?", "to drink", "「何か飲むもの」は anything のあとに to と動詞の原形を置きます。"),
    14: ("It is fun play chess.", "It is fun to play chess.", "to play", "何が楽しいかを説明する部分は、to と動詞の原形で始めます。"),
    15: ("I have a lot of books to reading.", "I have a lot of books to read.", "to read", "「読む本」と名詞を説明します。to に続けるのは動詞の原形です。"),
    16: ("Does she has to work today?", "Does she have to work today?", "have to", "Does で始めたら、has は原形の have に戻します。"),
    17: ("You must to wait here.", "You must wait here.", "must wait", "must の直後には動詞の原形を置きます。to は不要です。"),
    18: ("He enjoys to dance.", "He enjoys dancing.", "dancing", "enjoy のあとは動名詞です。dance の e を取って ing をつけます。"),
    19: ("May I used your phone?", "May I use your phone?", "use", "許可を求める May I のあとには、動詞の原形を置きます。"),
    20: ("I know how use this camera.", "I know how to use this camera.", "how to use", "「使い方」は how と動詞の原形 use の間に to を入れます。"),
    21: ("Please tell I what to bring.", "Please tell me what to bring.", "tell me", "教えてもらう人は tell の目的語なので、I を me にします。"),
    22: ("I am sure that he like cats.", "I am sure that he likes cats.", "likes", "that 以下では he が主語です。一般動詞 like に s をつけます。"),
    23: ("This tree is tall than that one.", "This tree is taller than that one.", "taller", "２本の高さを比べています。tall に er をつけて比較級にします。"),
    24: ("This flower is more beautiful as that one.", "This flower is more beautiful than that one.", "than", "more beautiful のあとで比較する相手を示すときは than を使います。"),
    25: ("This bike is as faster as yours.", "This bike is as fast as yours.", "as fast as", "同じ程度を表す２つの as の間は、比較級ではなく原級です。"),
    26: ("The train is more faster than the bus.", "The train is faster than the bus.", "faster", "fast は er をつけて比較級にします。さらに more をつける必要はありません。"),
    27: ("These three chairs is used every day.", "These three chairs are used every day.", "are used", "主語が複数なので、現在の受け身には are と過去分詞を使います。"),
    28: ("Was this song sing yesterday?", "Was this song sung yesterday?", "sung", "歌われた曲のことです。sing の過去分詞 sung を使います。"),
    29: ("This story was wrote by my aunt.", "This story was written by my aunt.", "was written", "wrote は過去形です。受け身には過去分詞の written を使います。"),
    30: ("These boats will be use next year.", "These boats will be used next year.", "will be used", "「使われる」という未来の受け身です。will be のあとに use の過去分詞を置きます。"),
    31: ("I'm looking a red hat.", "I'm looking for a red hat.", "looking for", "「探している」と伝えるには、looking と探す品の間に for を入れます。"),
    32: ("What do she do after school?", "What does she do after school?", "does", "主語は she です。疑問文を作る最初の do を does に直します。"),
}

@lru_cache(maxsize=256)
def brush(color, weight=0):
    p = skia.Paint(Color=color, AntiAlias=True)
    if weight:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(weight)
    return p

@lru_cache(maxsize=256)
def font(name, size):
    face = skia.Font(FACES[name], size)
    face.setHinting(skia.FontHinting.kNone)
    face.setSubpixel(True)
    return face

class Sheet:
    def __init__(self, pdf, lesson, back=False):
        self.c = pdf.beginPage(W,H)
        self.lesson = lesson
        self.n = lesson["number"]
        self.head(back)
        if back:
            self.key()
        else:
            self.questions()
        self.foot(back)
        pdf.endPage()

    def line(self, x, y, right, color=LINE, weight=.6):
        self.c.drawLine(x,y,right,y,brush(color,weight))

    def box(self,x,y,w,h,color,r=0):
        self.c.drawRoundRect(skia.Rect.MakeXYWH(x,y,w,h),r,r,brush(color))

    def text(self, x, y, s, size=11, style="jp", color=INK, *, limit=None, align="left", mark=None):
        # y is the baseline in points. Keep short strings at their natural size.
        limit = limit or RIGHT-x
        face = font(style,size)
        if 0 in face.textToGlyphs(s):
            raise ValueError(f"Missing glyph in {s!r}")
        width = face.measureText(s)
        if width > limit:
            size = int(size * (limit - 1) / width * 10) / 10
            face = font(style,size)
            width = face.measureText(s)
        if size < 8.6 or width > limit+.1:
            raise ValueError(f"Too wide {self.n} {size} {limit} {s}")
        if align == 'right':
            x -= width
        if align == 'center':
            x -= width/2
        assert x >= LEFT-1 and x+width <= RIGHT+1, (self.n,x,width,s)
        if not mark:
            self.c.drawString(s,x,y,face,brush(color))
            return
        i = s.index(mark)
        start = x + face.measureText(s[:i])
        end = start + face.measureText(mark)
        self.line(start,y+3.5,end,TEAL,1)
        for left,part,fill in [(x,s[:i],color),(start,mark,TEAL),(end,s[i+len(mark):],color)]:
            if part:
                self.c.drawString(part,left,y,face,brush(fill))

    def head(self, back):
        d = self.lesson
        for sign in (1, -1):
            x=LEFT+7
            leaf = skia.Path()
            leaf.moveTo(x+sign,29)
            leaf.quadTo(x+4*sign,27,x+7*sign,27)
            leaf.lineTo(x+7*sign,38)
            leaf.quadTo(x+4*sign,38,x+sign,40)
            leaf.close()
            self.c.drawPath(leaf,brush(TEAL))
            for y in (31,34):
                self.c.drawLine(x+2.5*sign,y,x+5.6*sign,y-1,brush(WHITE,.7))
        self.text(56,39,"academia",13,"heavy",INK)
        self.text(134,39,"中２英語",10,"bold",TEAL)
        self.text(193,39,d['unit'],10,"bold",SLATE,limit=206)
        if not back:
            self.text(421,39,"氏名",10,"jp",SLATE)
            self.line(449,43,RIGHT,GRAY)
        else:
            self.text(RIGHT,39,"解答・解説",11,"bold",RUST,align="right",limit=150)
        self.line(LEFT,51,RIGHT)
        self.box(LEFT,65,47,47,INK,10)
        self.text(59.5,96,f"{self.n:02}",20,"heavy",WHITE,align="center")
        self.text(97,85,d["title"],20,"bold")
        self.text(97,108,d["goal"] if not back else "英訳や応用では、意味と文法が合う別の言い方も正解です。",11,"jp",SLATE)

    def foot(self, back):
        self.line(LEFT,792,RIGHT,TEAL,1)
        self.text(LEFT,812,f"浜島書店『基本文マスター32』中２  NEW HORIZON 対応版　 本誌 {self.lesson['pages']} ページ",9,"jp",SLATE)
        self.text(RIGHT,812, "解答　2 / 2" if back else "学習　1 / 2",10,"bold",TEAL,align="right",limit=122)

    def num(self,n,y,back=False):
        fill = RUST if n==4 else TEAL
        self.box(LEFT,y-14,21,21,fill,5)
        self.text(46.5,y+1,str(n),11,"heavy",WHITE,align="center")
        if back:
            self.line(LEFT,y+35,RIGHT)

    def questions(self):
        d=self.lesson
        self.box(LEFT,128,RIGHT-LEFT,34,TINT,6)
        self.text(48,150,"文の形",11,"bold",TEAL)
        self.text(110,150,d["pattern"],13,"bold",INK,limit=436)
        for j,ex in enumerate(d["examples"]):
            y=183+j*57
            self.text(LEFT,y,f"{'ABC'[j]}",12,"heavy",TEAL)
            self.text(61,y,ex["en"],14,"heavy",mark=ex["focus"])
            self.text(61,y+17.5,ex["ja"],10.5,"jp",SLATE)
            self.text(61,y+33,ex["why"],10.2,"bold",INK)
        self.line(LEFT,342,RIGHT)
        self.text(LEFT,366,"確認問題",14,"bold")
        self.text(127,366,"英文を最後まで書き、文頭の大文字と文末の符号を確かめよう。",10,"jp",SLATE)
        tasks=[("選ぶ",389),("並べかえる",472),("英訳する",555)]
        for j,(title,y) in enumerate(tasks):
            q=d["quiz"][j]
            self.num(j+1,y)
            self.text(68,y,title,10.5,"bold",TEAL)
            self.text(144,y,q["prompt"],11.5,"bold")
            if q["cue"]:
                self.text(68,y+20,q["cue"],12.5,"en" if q["cue"].isascii() else "bold",SLATE)
            self.line(68,y+(57 if j<2 else 40),RIGHT,GRAY)
        y=620
        self.num(4,y)
        self.text(68,y,"直す",10.5,"bold",RUST)
        self.text(144,y,"１か所直して、正しい英文を書こう。",11.5,"bold")
        self.text(68,y+20,EDIT[self.n][0],12.5,"en",SLATE)
        self.line(68,y+57,RIGHT,GRAY)
        self.num(5,705)
        self.text(68,705,"応用する",10.5,"bold",TEAL)
        self.text(144,705,d["task"],11.5,"bold")
        self.line(68,737,RIGHT,GRAY)
        self.line(68,771,RIGHT,GRAY)

    def key(self):
        d=self.lesson
        self.box(LEFT,128,RIGHT-LEFT,34,PAPER,6)
        self.text(48,149,"注意",10.5,"bold",RUST)
        self.text(92,149,d["pitfall"],11,"bold",INK,limit=450)
        _,answer,focus,why=EDIT[self.n]
        answers=d["quiz"]+[dict(answer=answer,focus=focus,why=why),dict(answer=d["model"],focus=None,why=d["modelJa"])]
        for j,q in enumerate(answers):
            y=190+j*59
            self.num(j+1,y,True)
            if j==4:
                self.text(69,y,"例",10.5,"bold",TEAL)
            self.text(90 if j==4 else 69,y,q["answer"],14,"heavy",mark=q["focus"])
            self.text(69,y+20,q["why"],11,"jp")
        self.text(LEFT,499,"思い出す",13,"bold",TEAL)
        self.text(114,499,d["recall"],11.5,"bold")
        self.text(114,520,d["recallAnswer"],11.5,"bold",TEAL)
        self.text(LEFT,555,"書き直す",13,"bold")
        self.text(114,555,"間違えた問題を１つ選び、答えを隠してもう一度書こう。",10.5,"jp",SLATE)
        self.line(LEFT,591,RIGHT,GRAY)
        self.line(LEFT,626,RIGHT,GRAY)
        self.box(LEFT,651,RIGHT-LEFT,126,TINT,7)
        self.text(51,675,f"本誌 {d['pages']} ページで確かめよう",12.5,"bold",TEAL)
        for j,part in enumerate(d["map"]):
            y=701+21*j
            self.box(52,y-9,10,10,TEAL,1)
            self.box(53,y-8,8,8,WHITE)
            self.text(72,y,part,10.8,"jp")
        self.text(72,764,"終わったら丸つけをして、できなかった問題を解き直そう。",10,"bold",TEAL)


def render(path, entries):
    stream=skia.DynamicMemoryWStream()
    doc=skia.PDF.MakeDocument(stream)
    for entry in entries:
        Sheet(doc,entry)
        Sheet(doc,entry,True)
    doc.close()
    raw=bytes(stream.detachAsData())
    with fitz.open(stream=raw,filetype='pdf') as pdf:
        assert len(pdf)==2*len(entries)
        pdf.set_metadata({"title":"中２英語　基本文マスター32 対応プリント", "author":"academia"})
        pdf.set_toc([[1,f"{d['number']:02}　{d['title']}",2*i+1] for i,d in enumerate(entries)])
        for page in pdf:
            text=page.get_text()
            if '\ufffd' in text or len(text)<280:
                raise ValueError(f"Unexpected PDF text on {page.number} in {path}")
            for line in page.get_text('blocks'):
                if line[0]<29 or line[1]<15 or line[2]>W-29 or line[3]>H-17:
                    raise ValueError(f"Overflow on {page.number} in {path}: {line}")
        path.write_bytes(pdf.tobytes(garbage=4,deflate=True))
    print(f"Verified {path.name}: {2*len(entries)} pages")


def main():
    OUT.mkdir(exist_ok=True)
    numbers=list(map(int,sys.argv[1:])) or list(range(1,33))
    data=[]
    for n in numbers:
        d=json.loads((ROOT/'lessons'/f"{n:02}.json").read_text(encoding="utf-8"))
        assert d['number']==n and len(d['examples'])==len(d['quiz'])==len(d['map'])==3
        render(OUT/f"{n:02}.pdf",[d])
        data.append(d)
    if not sys.argv[1:]:
        render(OUT/'all.pdf',data)


if __name__=='__main__':
    main()
