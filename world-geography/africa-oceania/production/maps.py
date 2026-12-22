"""Small physical maps for both worksheets and videos. See MAPS.md for data credits."""
import json
from functools import lru_cache
from pathlib import Path

import skia as sk

from design import INK, PAPER, paint, width


@lru_cache
def _data():
    return json.loads(Path(__file__).with_name('coasts.json').read_text())


def draw(s, x, y, w, quiz=False, focus=0):
    """Draw a 7:5 map on Sheet s. Focus 1 or 2 marks the first or second location."""
    c = s.c
    c.save()
    c.translate(x, y)
    c.scale(w / 700, w / 700)
    frame = sk.Rect.MakeWH(700, 500)
    c.clipRRect(sk.RRect.MakeRectXY(frame, 12, 12), doAntiAlias=True)
    oceania = s.n == 2
    lon0, lat0, sx, sy = (148, -20, 8, 8.5) if oceania else (17, 1, 6.25, 6.25)
    water, coast, ocean_text = 'E6F5FA', '45818C', '216285'

    def xy(lon, lat):
        return 350 + (lon - lon0) * sx, 250 + (lat0 - lat) * sy

    def layer(code, fill=None, stroke=None, size=1):
        p = sk.Path()
        for part in _data()[code]:
            p.moveTo(*xy(*part[0]))
            for pt in part[1:]:
                p.lineTo(*xy(*pt))
            if code != 'nile':
                p.close()
        if fill:
            c.drawPath(p, paint(fill))
        if stroke:
            pen = paint(stroke)
            pen.setStyle(sk.Paint.kStroke_Style)
            pen.setStrokeWidth(size)
            pen.setStrokeJoin(sk.Paint.kRound_Join)
            pen.setStrokeCap(sk.Paint.kRound_Cap)
            c.drawPath(p, pen)

    def label(name, x, y, size=24, col=INK, mark=0):
        if mark and quiz:
            name = 'ＡＢ'[mark - 1]
        if mark and (quiz or mark == focus):
            half = width(name, size) / 2 + 10
            s.box(x - half, y - size * .5 - 6, half * 2, size + 12,
                  INK if quiz else s.a, 6)
            col = PAPER
        s.text(name, x, y + size * .36, size, col, align='center')

    def pin(lon, lat, x, y, end, col=INK):
        a, b = xy(lon, lat)
        for color, pen in [(PAPER, 4.6), (col, 2.2)]:
            s.line(a, b, x, y, color, pen)
            s.line(x, y, end, y, color, pen)
        c.drawCircle(a, b, 6, paint(PAPER))
        c.drawCircle(a, b, 4, paint(col))

    s.box(0, 0, 700, 500, water)
    for v in range(-60, 211, 15):
        lx, ly = xy(v, v)
        s.line(lx, 0, lx, 500, 'CDE6EE', .9)
        s.line(0, ly, 700, ly, 'CDE6EE', .9)
    if oceania:
        layer('isles', 'C3DECB', coast, 1.4)
        layer('ausnz', 'F6E6B6', coast, 1.9)
        layer('GREAT ARTESIAN BASIN', 'A1D6AC', '559D77', 1.4)
        layer('reef', 'E96950', 'B3432A', 1.1)
    else:
        layer('other', 'E0E5E5', 'A2B4B8', 1.3)
        layer('africa', 'F7EBCF')
        layer('SAHARA', 'F8D482')
        layer('SAHEL', 'EEA16F')
        layer('CONGO BASIN', '76C4A3')
        layer('africa', None, coast, 1.8)
        layer('lakes', '86C8E3')
        layer('nile', None, '1277AE', 3.3)
    eq = xy(0, 0)[1]
    for a in range(0, 700, 17):
        s.line(a, eq, a + 10, eq, 'AB4046', 2)
    label('赤道', 410 if oceania else 48, eq - 22, 22, '962B38')
    # The maps use standard parallels, with true north always pointing up.
    arrow = sk.Path()
    arrow.moveTo(654, 38)
    arrow.lineTo(666, 70)
    arrow.lineTo(654, 62)
    arrow.lineTo(642, 70)
    arrow.close()
    c.drawPath(arrow, paint(INK))
    label('N', 654, 20, 20)
    if oceania:
        label('オーストラリア', 224, 250, 22, mark=1)
        label('ニュージーランド', 540, 344, 24, mark=2)
        pin(174.6, -40.8, 537, 372, 514)
        pin(179.2, -8.5, 624, 127, 675, 'B14728')
        label('ツバル', 646, 107, 22, mark=3 if focus==3 and not quiz else 0)
        pin(147.7, -17.7, 414, 312, 655, '9C361E')
        label('グレートバリアリーフ', 534, 291, 22, '933421')
        pin(142.5, -25.7, 202, 396, 23, '205F45')
        label('グレートアーテジアン盆地', 141, 420, 21, '205F45')
        label('太平洋', 514, 138, 24, ocean_text)
        label('インド洋', 112, 470, 22, ocean_text)
    else:
        label('サハラ砂漠', 275, 102, 26, mark=1)
        label('サヘル', 287, 151, 22, mark=3 if focus==3 and not quiz else 0)
        if quiz:
            label('コンゴ盆地', 374, 280, 23, mark=2)
        else:
            pin(21, -2.9, 275, 365, 126, '146145')
            label('コンゴ盆地', 200, 339, 24, '14533F', mark=2)
        pin(32.5, 24.5, 496, 74, 600, '16679C')
        label('ナイル川', 548, 53, 22, '135579')
        pin(2, 2, 183, 294, 85, ocean_text)
        label('ギニア湾', 134, 275, 22, ocean_text)
        label('大西洋', 130, 423, 25, ocean_text)
        label('インド洋', 617, 364, 23, ocean_text)
    c.restore()
