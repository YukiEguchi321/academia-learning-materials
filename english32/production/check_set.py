"""Check all queue artifacts and build a self-contained classroom download."""
from jobs import ROOT,get,sha,lesson
from pathlib import Path
from zipfile import ZipFile,ZIP_STORED,ZIP_DEFLATED
import argparse,json,subprocess,hashlib
import fitz
def run(archive=None):
    html=(ROOT/'index.html').read_text()
    files=['pdf/all.pdf']
    duration=0.
    voiced=0
    with fitz.open(ROOT/'pdf/all.pdf') as book:
        assert len(book)==64 and len(book.get_toc())==32
        for n in range(1,33):
            d=get(n)
            assert d['number']==n and d['Q2']==d['Q1']=='done'
            assert d['Q3'] in ['done','waiting_for_gemini','needs_audio_review','needs_video_review']
            video='movie' if d['Q3']=='done' else 'preview'
            voiced+=int(video=='movie')
            L=lesson(n)
            assert d['title']==L['title'] and d['pages']==L['pages']
            for field in ['pdf',video]:
                fn=d[field]
                assert sha(ROOT/fn)==d[field+'_sha256'],fn
                assert 'href="'+fn+'"' in html,fn
                files.append(fn)
            with fitz.open(ROOT/d['pdf']) as pdf:
                assert len(pdf)==2
                for j in range(2):
                    mat=fitz.Matrix(.55,.55)
                    a=pdf[j].get_pixmap(matrix=mat)
                    b=book[2*n-2+j].get_pixmap(matrix=mat)
                    assert a.samples==b.samples
            info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_chapters','-show_format','-of','json',str(ROOT/d[video])]))
            v=info['streams'][0]
            assert (v['width'],v['height'],v['codec_name'])==(1920,1080,'h264')
            assert int(v['nb_frames'])>=100
            assert len([a for a in info['streams'] if a['codec_type']=='audio'])==(video=='movie')
            assert len(info['chapters'])==len(d[video+'_chapters'])
            seconds=float(info['format']['duration'])
            assert abs(seconds-d[video+'_seconds'])<.06
            duration+=seconds
            print(n,d[video],seconds,flush=True)
    print('Pages 64, lessons 32, narrated',voiced,'seconds',round(duration,2))
    if archive:
        html=html.replace('href="../"', 'href="#top"').replace('<body>', '<body id="top">').replace('公開教材一覧に戻る','先頭に戻る').replace('公開教材一覧','先頭へ')
        with ZipFile(archive,'x') as out:
            out.writestr('english32/index.html',html,compress_type=ZIP_DEFLATED)
            for f in files:out.write(ROOT/f,'english32/'+f,compress_type=ZIP_STORED)
        with ZipFile(archive) as z:
            assert z.testzip() is None and len(z.namelist())==66
            for f in files:assert hashlib.sha256(z.read('english32/'+f)).hexdigest()==sha(ROOT/f)
        print('Archive verified:',archive)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--archive',type=Path)
    run(parser.parse_args().archive)
