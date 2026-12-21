from jobs import *

def checked(n,kind):
    d=read(path(n,kind))
    if d['status']!='done':return False
    assert sha(ROOT/d['output'])==d['sha256']
    return True

def catalog():
    rows=[]
    gemini=0
    counts={'print':0,'video':0}
    for n in range(1,33):
        d=lesson(n)
        if n in (1,9,17,24):
            rows.extend(['','## '+domain(n),'','|本誌|ページ|学習テーマ|プリント|動画|','|---|---|---|---|---|'])
        links=[]
        for kind in counts:
            item=read(path(n,kind))
            if checked(n,kind):
                counts[kind]+=1
                title='PDF'
                if kind=='video':
                    m,s=divmod(round(item['seconds']),60)
                    charon=item.get('speaker')=='Charon'
                    gemini+=int(charon)
                    title=f'▶ {m}分{s:02}秒 '+('Charon' if charon else '四国めたん')
                links.append(f'[{title}]({item["output"]})')
            else:links.append({'failed':'要確認','running':'制作中'}.get(item['status'],'順次制作'))
        rows.append(f"|{CODES[n-1]}|{2*n-1}–{2*n}|{d['title']}|"+'|'.join(links)+'|')
    intro=f'''# 中２理科　単元別の学習室

新学社『基礎からのパワーアップシート 理科２年』の学習順に合わせた自主学習用のオリジナル教材です。数字と英字は本誌の単元記号です。

**全32単元**　プリント {counts['print']}/32　・　音声付き動画 {counts['video']}/32　・　Charon 版 {gemini}/32

[解答・解説付き一括版（A4・64ページ）](study.pdf)　／　[問題だけの配布用（A4・32ページ）](practice.pdf)

1. 最初の問いを読み、予想を立てます。
2. 要点を読み、表のどこに手がかりがあるかを考えます。
3. ４問に取り組み、答えと理由を確認します。動画は問４で考える時間を取っています。

音声合成　Gemini 3.8 Flash-Lite TTS（Charon）{ '、VOICEVOX:四国めたん' if gemini<counts['video'] else '' }　／　[プリントのキュー](queue/print)　／　[動画のキュー](queue/video)　／　[制作手順](production/README.md)
'''
    (ROOT/'README.md').write_text(intro+'\n'.join(rows)+'\n')
    print('verified',counts,flush=True)
if __name__=='__main__':catalog()
