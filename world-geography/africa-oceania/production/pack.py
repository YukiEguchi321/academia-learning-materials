"""Prepare a teacher's download with separate student and teacher folders."""
from zipfile import ZipFile, ZIP_DEFLATED
from jobs import lesson, dest, ROOT

def pack():
    path=ROOT/'africa-oceania.zip'
    with ZipFile(path,'w',ZIP_DEFLATED,compresslevel=5) as z:
        for n in (1,2):
            name=lesson(n)['region']
            for source,label in [('worksheet.pdf','学習プリント.pdf'),('lesson.mp4','解説動画.mp4'),('lesson.vtt','字幕.vtt')]:
                z.write(dest(n)/source,f'配布用/{name}/{name}_{label}')
        z.write(ROOT/'answers.pdf','教員用/２州の解答と採点基準.pdf')
    with ZipFile(path) as z:
        assert len(z.namelist())==7 and z.testzip() is None
        print(path.name,path.stat().st_size,z.namelist())
if __name__=='__main__':
    pack()
