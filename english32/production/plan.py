from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
def lesson(n):
    return json.loads((ROOT/'lessons'/f'{n:02}.json').read_text())
def key(lang,text):
    return hashlib.sha256((lang+text).encode()).hexdigest()[:24]
def script(L):
    rows=[]
    def talk(scene,caption,read=None,gap=.36,english=False):
        voice=read or caption
        lang='en' if english else 'ja'
        rows.append(dict(scene=scene,sub=caption,voice=voice,lang=lang,gap=gap,audio=key(lang,voice)))
    def wait(scene,sec):
        rows.append(dict(scene=scene,sub='',gap=sec))
    if L["number"] == 1:
        from first.script import lines
        for scene,sub,read,gap,lead in lines:
            if not read:
                wait(scene,gap)
            else:
                talk(scene,sub,read.lstrip("@"),gap,read.startswith("@"))
                rows[-1]['lead']=lead
        return rows
    talk('intro',L['hook'])
    talk('goal',L['goal'],gap=.66)
    for i,r in enumerate(L['examples']):
        talk(f'example{i}',r['ja'],r['en'],.69,True)
        talk(f'note{i}',r['why'],r['read'],.98)
    talk('pitfall',L['pitfall'],L['pitfallRead'],1.34)
    talk('recall',L['recall'])
    wait('memory',5)
    talk('remind','答えは画面の通りです。文の形も確認しましょう。',gap=1.24)
    talk('practice','ここからは３問。答えを頭の中で考えましょう。','ここからは、さんもん。答えを頭の中で考えましょう。')
    for i,r in enumerate(L['quiz']):
        a=['空欄に合う語を選びましょう。','語を並べて英文にしましょう。','自分で英文を作ってみましょう。'][i]
        if i==0 and '/' not in r['cue']:a='空欄を補いましょう。'
        if i==1 and '(' in r['cue'] and '/' not in r['cue']:a='空欄を補いましょう。'
        talk(f'prepare{i}',a)
        talk(f'quiz{i}',r['prompt'])
        wait(f'pause{i}',[5,8,9][i])
        talk(f'answer{i}',r['prompt'],r['answer'],.69,True)
        talk(f'why{i}',r['why'],r['read'],1.28)
    talk('task',L['task'])
    wait('think',8)
    talk('model',L['modelJa'],L['model'],1.38,True)
    talk('end','本誌を解いたら、丸つけと直しまで進めましょう。',gap=2.35)
    return rows
