from first.lesson import *
from first import lesson as L
def show(cv,sec):
 i=bisect.bisect_right(times,sec+.000001)-1
 c=data[i]
 k=L.k=c['id'];t=L.t=sec-c['start'];d=L.d=c['d'];L.T=sec
 tx=t-c['lead']; L.active=bisect.bisect_right(c['times'],tx+.052)-1 if tx<c['dur'] else -1
 begin(cv)
 with frame():
  clip(0,0,W,761)
  if not after('trip'):intro(sec)
  elif not after('who'):trip()
  elif not after('remember'):who()
  elif not after('quiz1'):remember()
  elif not after('ask'):check1()
  elif not after('response'):ask()
  elif not after('checkhe'):responses()
  elif not after('detail'):L.check2()
  elif not after('negative'):L.detail()
  elif not after('quiz3'):L.negative()
  elif not after('jump'):L.order()
  elif not after('wrap'):L.jump()
  elif not after('book'):L.wrap()
  else:closeup(since('book'))
 box(0,760,1600,140,navy)
 box(0,760,1600,6,'#335568');box(0,760,1600*sec/total,6,gold)
 if c['sub'] and tx>=-.09 and tx<c['dur']+.42:
  txt(c['sub'],800,826,46,white,'j','c',1498)
