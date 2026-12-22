"""Build a self-contained student index using the published lesson metadata."""
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Additional common search terms students may use instead of the lesson title.
TAGS = [
    '未来形 予定', '助動詞 未来形', '第4文型 SVOO give', '第5文型 SVOC',
    '第1文型 第2文型 第3文型 第4文型 第5文型', '接続詞 時', '接続詞 条件', '接続詞 理由',
    '接続詞 意見', '依頼 許可', '不定詞 副詞的用法', '不定詞 副詞的用法 理由',
    '不定詞 形容詞的用法', '不定詞 形式主語', '不定詞', '義務 助動詞',
    '義務 禁止 助動詞', '動名詞', '助動詞', '疑問詞 不定詞 how to',
    '疑問詞 不定詞 how to', '接続詞 感情', '比較級 最上級', '比較級 最上級',
    '比較級 最上級 同等比較 原級', '比較級 最上級', '受け身 受動態', '受け身 受動態',
    '受け身 受動態', '受け身 受動態', '受け身 受動態', '復習 文法',
]


def available(path):
    return (ROOT / path).is_file() and (ROOT / path).stat().st_size > 0


def lesson_card(number):
    code = f'{number:02}'
    obj = json.loads((ROOT / 'lessons' / f'{code}.json').read_text(encoding='utf-8'))
    if obj['number'] != number:
        raise ValueError(f'Unexpected lesson number in {code}.json')
    title, unit, pages, goal = [escape(obj[k]) for k in ['title', 'unit', 'pages', 'goal']]
    keywords = escape(' '.join([obj['pattern'], TAGS[number - 1], *(ex['focus'] for ex in obj['examples'])]))
    queue = json.loads((ROOT / 'queue' / f'{code}.json').read_text(encoding='utf-8'))
    movie = f'movie/{code}.mp4'
    preview = f'preview/{code}.mp4'
    sheet = f'pdf/{code}.pdf'
    video = ''
    download = ''
    link = ''
    if queue['Q3'] == 'done' and available(movie):
        source, label = movie, '動画を見る'
    elif available(preview):
        source, label = preview, '字幕版・音声なし'
    else:
        source = None
    if source:
        video = f'<a class="btn play" href="{source}" aria-label="第{number}回　{label}"><svg aria-hidden="true"><use href="#play"/></svg>{label}</a>'
        download = f'<a href="{source}" download>動画を保存（MP4）</a>'
    if available(sheet):
        link = f'<a class="btn pdf" href="{sheet}" target="_blank" rel="noopener" aria-label="第{number}回のプリントを開く（PDF）"><svg aria-hidden="true"><use href="#sheet"/></svg>プリント</a>'
    return f'''<article id="{code}" data-key="{keywords}" aria-labelledby="title{code}">
  <div class="row">
    <span class="num" aria-hidden="true">{code}</span>
    <div class="name">
      <p class="unit">{unit}<span class="pages">本誌 {pages} ページ</span></p>
      <h3 id="title{code}"><a href="#{code}" class="bookmark"><span class="sr">第{number}回　</span>{title}</a></h3>
    </div>
    <div class="actions">
      {video}
      {link}
    </div>
  </div>
  <div class="watch" id="watch{code}" hidden>
    <div class="video"></div>
    <div class="info">
      <p class="prompt">{goal}</p>
      {download}
      <button class="close" type="button">閉じる</button>
    </div>
  </div>
</article>'''


SCRIPT = r"""
'use strict';
const lessons = [...document.querySelectorAll('article')];
const search = document.querySelector('#search');
const scope = document.querySelector('#scope');
const count = document.querySelector('#count');
const empty = document.querySelector('#empty');
const norm = s => s.normalize('NFKC').toLowerCase().replace(/[\s・-]+/gu, '');
let current = null;

function hide() {
  if (!current) return;
  const el = current;
  const video = el.querySelector('video');
  if (video) {
    video.pause();
    video.removeAttribute('src');
    video.load();
    video.remove();
  }
  el.querySelector('.watch').hidden = true;
  el.querySelector('.bookmark').setAttribute('aria-expanded', 'false');
  el.classList.remove('selected');
  current = null;
}

function clearHash() {
  if (location.hash) history.replaceState(null, '', location.pathname + location.search);
}

function filter() {
  const value = search.value.normalize('NFKC').trim();
  const page = value.match(/^(?:p\.?\s*|本誌\s*)(\d{1,2})(?:ページ)?$/i);
  const number = value.match(/^(?:第)?(\d{1,2})(?:回)?$/);
  const terms = value.split(/\s+/).map(norm);
  let found = 0;
  for (const el of lessons) {
    const pageRange = el.querySelector('.pages').textContent.match(/\d+/g).map(Number);
    const contains = page ? +page[1] >= pageRange[0] && +page[1] <= pageRange[pageRange.length - 1]
      : number ? +el.id === +number[1]
      : terms.every(x => el.searchWords.includes(x));
    el.hidden = !(contains && (scope.value === '' || scope.value === el.group));
    if (!el.hidden) found++;
  }
  if (current && current.hidden) {hide(); clearHash();}
  count.textContent = found + ' 件';
  empty.hidden = !!found;
}

function reset() {search.value = ''; scope.value = ''; filter();}

function openLesson(el, play, scroll) {
  if (el.hidden) reset();
  if (current !== el) {
    hide();
    current = el;
    el.classList.add('selected');
    el.querySelector('.watch').hidden = false;
    const btn = el.querySelector('.play');
    el.querySelector('.bookmark').setAttribute('aria-expanded', 'true');
    if (btn) {
      const video = document.createElement('video');
      video.controls = true;
      video.playsInline = true;
      video.preload = 'metadata';
      video.setAttribute('aria-label', el.querySelector('h3').textContent + ' ' + btn.textContent);
      video.src = btn.href;
      el.querySelector('.video').append(video);
    }
  }
  const video = el.querySelector('video');
  if (play && video) {
    video.play().catch(() => {});  // Native controls remain usable without autoplay.
    video.focus({preventScroll: true});
  }
  if (scroll) el.scrollIntoView({block: 'start'});
}

function restore() {
  const el = lessons.find(row => '#' + row.id === location.hash);
  if (el) openLesson(el, false, true);
  else hide();
}

for (const el of lessons) {
  const title = el.querySelector('.bookmark');
  const unit = el.querySelector('.unit').firstChild.textContent;
  el.searchWords = norm([el.id, title.textContent, unit, el.dataset.key, el.querySelector('.prompt').textContent].join(' '));
  el.group = (unit.match(/^Unit\s*([1-7])\b/i) || [null, 'other'])[1];
  const btn = el.querySelector('.play');
  title.setAttribute('aria-controls', 'watch' + el.id);
  title.setAttribute('aria-expanded', 'false');
  for (const trigger of [btn, title].filter(Boolean)) {
    trigger.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey || event.button !== 0) return;
      event.preventDefault();
      if (location.hash !== '#' + el.id) history.pushState(null, '', '#' + el.id);
      openLesson(el, trigger === btn, true);
    });
  }
  el.querySelector('.close').addEventListener('click', () => {
    hide(); clearHash(); (btn || title).focus();
  });
}
search.addEventListener('input', filter);
scope.addEventListener('change', filter);
document.querySelector('#reset').addEventListener('click', () => {reset(); search.focus();});
window.addEventListener('hashchange', restore);
document.querySelector('.filters').hidden = false;
filter();
restore();
"""

TEMPLATE = '''<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#fffaef">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-@HASH@'; media-src 'self'; base-uri 'none'; form-action 'none'">
<title>中２英語｜基本文マスター32 対応教材｜academia</title>
<style>
:root{--ink:#102f43;--muted:#466376;--line:#dbe4e3;--sea:#067565;--mint:#d7f5e7;--cream:#fffaef;--coral:#ff7756;--gold:#ffcf55}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);background:#fff;font:16px/1.65 system-ui,-apple-system,"Hiragino Kaku Gothic ProN","Yu Gothic",sans-serif;font-feature-settings:"palt" 0}
h1,h2,h3,p{margin:0}
a{color:inherit;text-underline-offset:.2em}
button,input,select{color:inherit;font:inherit;background:white}
button,select{cursor:pointer}
a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible,video:focus-visible{outline:3px solid #1465ae;outline-offset:4px}
[hidden]{display:none!important}
.sr{position:absolute;height:1px;width:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.wrap{width:min(100% - 80px,1020px);margin:auto}
header{background:var(--cream);border-bottom:1px solid #ece4d4}
nav,.brand,.btn,.tools,.filters,.name,.actions,.unit,.info{display:flex;align-items:center}
nav{padding-top:24px;justify-content:space-between}
.brand{font-size:23px;line-height:1;letter-spacing:-.9px;text-decoration:none;font-weight:900;gap:9px}
.brand svg{width:31px}
.home{font-size:14px;color:var(--muted);text-decoration:none;font-weight:600}
.home:hover,.bookmark:hover{text-decoration:underline}
.hero{display:grid;grid-template-columns:1.57fr 1fr;align-items:center;padding:30px 0 34px;position:relative}
.kicker{display:flex;align-items:center;gap:13px;color:var(--sea);font-size:15px;letter-spacing:.04em;font-weight:750}
.kicker b{padding:3px 11px;border-radius:6px;color:#fff;background:var(--ink);font-size:14px}
h1{padding:.28em 0 .43em;line-height:1.24;font-size:clamp(38px,5.6vw,61px);font-weight:850;letter-spacing:-.04em}
h1 span{display:inline-block;position:relative;font-size:1.15em;line-height:1;color:var(--sea);padding-left:.045em}
h1 svg{width:106%;position:absolute;left:0;bottom:-.17em;overflow:visible}
.intro{font-size:17px;line-height:1.85;color:#2a4a57;max-width:33em}
.btn{gap:7px;min-height:46px;padding:10px 15px;border-radius:10px;justify-content:center;text-decoration:none;font-weight:700;font-size:15px;white-space:nowrap;line-height:1.25;border:1px solid transparent}
.btn svg,.search svg{width:19px;height:19px;flex-shrink:0}
.bundle{display:inline-flex;margin-top:22px;min-height:49px;padding:11px 20px;color:white;background:var(--ink)}
.bundle:hover{background:#245066}
.illustration{width:100%;max-width:405px;justify-self:end}
.tools{margin:36px 0 19px;justify-content:space-between;gap:16px;flex-wrap:wrap}
h2{display:inline-flex;align-items:center;line-height:1.2;font-size:26px;gap:14px}
#count{font-weight:650;letter-spacing:.03em;font-size:14px;color:var(--sea);background:var(--mint);padding:5px 12px;border-radius:18px;white-space:nowrap}
.filters{gap:10px}
.search{position:relative;flex:1}
.search svg{position:absolute;left:14px;top:50%;transform:translateY(-50%);pointer-events:none;color:var(--muted)}
input,select{min-height:46px;padding:9px 13px;border:1px solid #b7cac9;border-radius:10px;font-size:16px}
input{width:100%;max-width:300px;padding-left:44px}
input::placeholder{color:#5d747f;opacity:1}
select{width:165px}
.list{border-top:2px solid var(--ink)}
article{border-bottom:1px solid var(--line);scroll-margin-top:10px}
article.selected{box-shadow:inset 0 3px 0 var(--sea)}
.row{display:grid;align-items:center;grid-template-columns:56px 1fr auto;gap:23px;padding:24px 8px}
.num{display:grid;place-items:center;width:53px;height:53px;background:var(--mint);color:#006455;border-radius:50%;font-size:22px;font-weight:800;font-variant-numeric:tabular-nums}
.name{align-items:flex-start;flex-direction:column;gap:3px;overflow-wrap:anywhere}
.unit{flex-wrap:wrap;column-gap:12px;font-size:14px;color:var(--sea);font-weight:700;letter-spacing:.01em}
.pages{font-size:13px;line-height:1.1;border-left:1px solid #b3c5c4;padding-left:12px;color:var(--muted);font-weight:500}
h3{font-size:21px;line-height:1.5;letter-spacing:.005em}
.bookmark{text-decoration:none}
.actions{gap:12px}
.play{background:var(--sea);color:white}
.play:hover,.selected .play{background:#00594e}
.pdf{background:white;color:var(--ink);border-color:#a8bdbf}
.pdf:hover{border-color:var(--sea);background:#f0faf6}
.watch{margin:0 8px 24px}
.video{background:#102b3c;overflow:hidden;border-radius:14px}
video{display:block;width:100%;max-height:68vh;aspect-ratio:16/9;background:#102b3c;margin:auto}
.info{padding:15px 0 0;gap:12px 20px;flex-wrap:wrap}
.info a{font-size:14px;color:var(--sea);font-weight:700}
.prompt{flex:1 1 260px;font-weight:600}
.close,#reset{border:1px solid #a8bdbf;padding:9px 13px;border-radius:9px;font-size:14px;font-weight:650}
.close:hover,#reset:hover{background:var(--mint)}
#empty{text-align:center;padding:48px 5px}
#reset{margin-top:18px}
footer{margin-top:40px;padding:32px 0 50px;background:#f4f8f7;font-size:14px;line-height:1.9;color:var(--muted)}
footer a{display:inline-block;color:var(--sea);margin-top:14px;font-weight:650}
@media(max-width:820px){
.wrap{width:calc(100% - 48px)}
.hero{grid-template-columns:1.65fr 1fr}
.intro{font-size:16px}
.row{gap:14px;padding:19px 0;grid-template-columns:47px 1fr auto}
.num{width:46px;height:46px;font-size:20px}
.actions{gap:8px}
h3{font-size:19px}
.watch{margin-inline:0}
input{max-width:270px}
select{width:150px}
}
@media(max-width:650px){
.wrap{width:calc(100% - 36px)}
nav{padding-top:17px}
.brand{font-size:20px;gap:7px}
.brand svg{width:26px}
.home{font-size:13px}
.hero{display:block;padding:25px 0 24px}
.kicker{gap:8px;font-size:12px}
.kicker b{font-size:12px;padding:2px 7px}
h1{font-size:clamp(23px,6.55vw,41px);letter-spacing:-.055em;padding:.49em 0 .68em}
.illustration{position:absolute;width:29%;right:-4px;top:14px;pointer-events:none}
.intro{font-size:14px;line-height:1.65}
.bundle{margin-top:14px;font-size:14px;padding:9px 14px;min-height:43px}
.tools{display:block;margin:23px 0 15px}
h2{font-size:22px;gap:11px}
#count{font-size:13px;padding:4px 11px}
.filters{gap:7px;margin-top:12px}
.search{min-width:0}
.search svg{left:10px;width:17px}
input,select{min-height:44px;padding:7px}
input{max-width:none;padding-left:34px}
input::placeholder{font-size:14px}
select{width:124px}
.row{grid-template-columns:40px 1fr;align-items:start;gap:12px;padding:19px 0}
.num{width:39px;height:39px;font-size:17px}
.name{gap:4px}
h3{font-size:18px;line-height:1.42}
.unit{column-gap:8px;font-size:12px;line-height:1.35;row-gap:3px}
.pages{font-size:12px;padding-left:8px}
.actions{grid-column:2;display:grid;grid-template-columns:1.35fr 1fr;gap:8px}
.actions .btn:only-child{grid-column:1/-1}
.actions a{font-size:14px;gap:4px;padding:9px 6px;min-height:44px}
.video{border-radius:9px}
.info{gap:12px;padding-top:10px}
.prompt{flex-basis:100%;font-size:15px}
.watch{margin-bottom:18px}
.close{margin-left:auto}
footer{font-size:13px}
}
@media(max-width:420px){
.wrap{width:calc(100% - 28px)}
.illustration{top:21px;width:26%}
.kicker{font-size:11px}
.actions{grid-column:1/-1}
.play{white-space:normal}
input::placeholder{font-size:12px}
select{width:114px}
}
</style></head>
<body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  <symbol id="play" viewBox="0 0 24 24"><path d="M6 3 Q4.5 2.5 4.5 5V19Q4.5 21.5 6.5 21L20 13.5Q22 12 20 10.5Z" fill="currentColor"/></symbol>
  <symbol id="sheet" viewBox="0 0 24 24"><path d="M14 2H5v20h14V7L14 2v6h5M9 12h6m-6 4h5" fill="none" stroke="currentColor" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.9"/></symbol>
</svg>
<header>
  <div class="wrap">
    <nav aria-label="教材一覧">
      <a class="brand" href="../" lang="en">
        <svg viewBox="0 0 52 41" fill="#067565" aria-hidden="true">
          <path d="M24 9Q16 1 1 2V33Q15 32 24 39ZM28 9Q36 1 51 2V33Q37 32 28 39Z"/>
          <path d="M7 11l11 3M7 19l11 3M45 11l-11 3m11 5-11 3" fill="none" stroke="#fffaef" stroke-width="3" stroke-linecap="round"/>
        </svg>academia
      </a>
      <a class="home" href="../">← 公開教材一覧</a>
    </nav>
    <div class="hero">
      <div>
        <p class="kicker"><b>中２英語</b>NEW HORIZON 対応</p>
        <h1>基本文マスター<span>32<svg viewBox="0 0 100 14" aria-hidden="true"><path d="M3 11Q42 1 97 6" stroke="#ff7756" fill="none" stroke-width="7" stroke-linecap="round"/></svg></span></h1>
        <p class="intro">@INTRO@</p>
        @BUNDLE@
      </div>
      <svg class="illustration" viewBox="0 0 425 299" aria-hidden="true" fill="none" stroke="#102f43" stroke-width="4" stroke-linejoin="round" stroke-linecap="round">
        <ellipse cx="215" cy="154" rx="173" ry="126" fill="#c9f2e1" stroke="none" transform="rotate(-14 215 154)"/>
        <g fill="#067565" stroke="none">
          <circle cx="342" cy="31" r="2.6"/><circle cx="360" cy="31" r="2.6"/><circle cx="378" cy="31" r="2.6"/>
          <circle cx="342" cy="49" r="2.6"/><circle cx="360" cy="49" r="2.6"/><circle cx="378" cy="49" r="2.6"/>
          <circle cx="342" cy="67" r="2.6"/><circle cx="360" cy="67" r="2.6"/><circle cx="378" cy="67" r="2.6"/>
        </g>
        <path d="M29 195C-10 133 58 129 47 174C37 212 85 236 120 161" stroke-width="3" stroke-dasharray="6 9" stroke="#087666"/>
        <g transform="rotate(-8 192 178)">
          <path d="M152 228h83l22 31h-125Z" fill="#ffcf55"/>
          <rect x="63" y="57" width="269" height="180" rx="19" fill="#102f43"/>
          <rect x="58" y="50" width="269" height="180" rx="19" fill="#fffdf7"/>
          <path d="M58 84h269"/>
          <circle cx="81" cy="67" r="5" fill="#ff7756" stroke="none"/><circle cx="99" cy="67" r="5" fill="#ffcf55" stroke="none"/><circle cx="117" cy="67" r="5" fill="#10a793" stroke="none"/>
          <rect x="75" y="96" width="235" height="117" rx="10" fill="#aee8f0" stroke="none"/>
          <path d="M218 185h54a9 9 0 0 0-8-13a17 17 0 0 0-32 0q-12-3-14 13M83 131h56q4-11-11-12q-18-29-33 0q-12 0-12 12" stroke="none" fill="white"/>
          <circle cx="187" cy="153" r="46" fill="#ff7756"/>
          <path d="M176 131v44l35-22Z" fill="white"/>
          <path d="M97 259h179" stroke-width="11"/>
        </g>
        <g transform="translate(317 177) rotate(18)">
          <path d="M-65 23H65v73H-65z" fill="#087666"/>
          <path d="M-59 15q38-5 59 14q21-19 59-14v72q-37-6-59 9q-22-15-59-9Z" fill="#fffdf7"/>
          <path d="M0 29v66"/>
          <path d="M-46 33q21 0 33 7M-46 47q21 0 33 7M-46 61q21 0 33 7m27-28q20-8 32-7M14 54q20-8 32-7M14 68q20-8 32-7" stroke="#629693" stroke-width="3"/>
          <path d="M25 16V54l8-8 8 5V14Z" fill="#ffcf55" stroke-width="3"/>
        </g>
        <g transform="translate(294 63) rotate(-13)">
          <path d="M-44 67q-3 11-11 17l26-2q13 9 39 8c88-4 86-91-6-91Q-58-1-60 42q-2 15 16 25Z" fill="#ffcf55"/>
          <text x="7" y="61" font-weight="900" font-size="48" text-anchor="middle" fill="#102f43" stroke="none">Hi!</text>
        </g>
        <path d="M64 24q2 21 19 24q-17 4-19 24q-3-20-18-24q15-3 18-24Z" fill="#ffcf55" stroke="none"/>
        <path d="M32 62q1 12 12 14q-11 2-12 14q-2-12-12-14q10-2 12-14M388 134q1 16 14 18q-13 2-14 18q-2-16-14-18q12-2 14-18" fill="#ff7756" stroke="none"/>
      </svg>
    </div>
  </div>
</header>
<main class="wrap">
  <div class="tools">
    <h2>授業一覧<span id="count" aria-live="polite">32 件</span></h2>
    <div class="filters" hidden>
      <label class="search"><span class="sr">タイトル、文法、本誌ページで検索</span>
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="M15 15l6 6"/></svg>
        <input id="search" type="search" placeholder="will、受け身、p.5">
      </label>
      <select id="scope" aria-label="単元で絞り込む">
        <option value="">全単元</option>
        <option value="1">Unit 1</option><option value="2">Unit 2</option>
        <option value="3">Unit 3</option><option value="4">Unit 4</option>
        <option value="5">Unit 5</option><option value="6">Unit 6</option>
        <option value="7">Unit 7</option><option value="other">まとめ・実践</option>
      </select>
    </div>
  </div>
  <p id="empty" hidden>あてはまる授業が見つかりませんでした。<br><button id="reset" type="button">全32回を表示</button></p>
  <div class="list">
@CARDS@
  </div>
</main>
<footer>
  <div class="wrap">
    <p>浜島書店『基本文マスター32』中２英語 NEW HORIZON 対応版に沿って、academia が作成した自主学習用教材です。</p>
    <p>ページ番号はワーク本誌のものです。</p>
    <a href="../">公開教材一覧に戻る</a>
  </div>
</footer>
<script>@APP@</script>
</body>
</html>
'''


if __name__ == '__main__':
    cards = '\n'.join(lesson_card(i) for i in range(1, 33))
    digest = b64encode(sha256(SCRIPT.encode()).digest()).decode()
    intro = '動画で文のしくみをつかんで、プリントで練習しよう。' if 'class="btn play"' in cards else 'プリントで文のしくみをつかんで、ワークを解いてみよう。'
    bundle = ''
    if available('pdf/all.pdf'):
        bundle = '<a class="btn bundle" href="pdf/all.pdf" target="_blank" rel="noopener"><svg aria-hidden="true"><use href="#sheet"/></svg>全32回のプリントを開く（PDF）</a>'
    html = TEMPLATE.replace('@HASH@', digest).replace('@INTRO@', intro).replace('@BUNDLE@', bundle).replace('@CARDS@', cards)
    html = '\n'.join(line for line in html.splitlines() if line.strip()) + '\n'
    (ROOT / 'index.html').write_text(html.replace('@APP@', SCRIPT), encoding='utf-8', newline='\n')
    # Keep direct download links usable from the repository browser.
    book = ROOT / 'README.md'
    header = '## 回別ファイル'
    rows = [book.read_text().split(header)[0].rstrip(), '', header, '',
            '回と制作記録 | 本誌 | テーマ | プリント | 映像 | 音声',
            ':---: | :---: | :--- | :---: | :---: | :---:']
    for n in range(1, 33):
        code = f'{n:02}'
        q = json.loads((ROOT/f'queue/{code}.json').read_text())
        media = 'movie' if q['Q3']=='done' else 'preview'
        label = '音声付き' if media=='movie' else '字幕版'
        state = {'done':'収録済み','needs_audio_review':'音声を確認中',
                 'needs_video_review':'映像を確認中'}.get(q['Q3'],'収録待ち')
        video = '準備中'
        if media in q and available(q[media]):
            mins, secs = divmod(int(q[media+'_seconds']+.5), 60)
            video = f"[{label} {mins}:{secs:02}]({q[media]})"
        pdf = f"[PDF](pdf/{code}.pdf)" if available(f'pdf/{code}.pdf') else '準備中'
        rows.append(f"[{code}](queue/{code}.json) | {q['pages']} | {q['title']} | {pdf} | {video} | {state}")
    book.write_text('\n'.join(rows)+'\n')
