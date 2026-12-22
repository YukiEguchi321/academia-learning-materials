"""Two standalone units, separate offline and paid steps."""
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
WORK=Path(os.getenv('GEO_WORK',ROOT/'.work')).resolve()

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def lesson(n):
    if n not in (1,2):raise ValueError(n)
    return read(ROOT/'production'/('africa','oceania')[n-1]/'lesson.json')

def dest(n):
    path=ROOT/('africa','oceania')[n-1]
    path.mkdir(exist_ok=True)
    return path
