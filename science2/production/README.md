# 中２理科の制作手順

通し番号 01〜32 は本誌の掲載順。例として通し番号 04 は本誌 A、17 は本誌 12。対応する本誌ページと PDF の通算ページを各タスクに記録する。スキャン画像と手書きの内容は収録しない。

## 準備

Linux、Python 3.12、FFmpeg / ffprobe（libx264、AAC）、libcairo、Noto Sans CJK JP と DejaVu Sans を使用。science2 ディレクトリで実行する。

- Python パッケージは requirements.txt を使用。印刷のみなら voicevox_core は不要。
- 音声合成には別途 VOICEVOX CORE 0.17.1 の Python wheel、対応する CPU 版 ONNX Runtime、Open JTalk 辞書、音声モデル 0.vvm を使用。音声は VOICEVOX:四国めたん（ノーマル）。配布時にもクレジットを残す。
- VOICEVOX_HOME は 0.vvm、lib/pyopenjtalk/dictionary と voicevox_onnxruntime-linux-x64-*/lib/ が置かれた場所。SCI_WORK は音声キャッシュと一時ファイルの保存先。未指定時は .work を使用。
- PDF や音声を外部の生成サービスに送信する処理はない。

## 独立したキュー

```bash
python production/jobs.py
python production/run.py print 01
python production/run.py video 01
```

番号を省くと指定したキュー全体を処理する。各 JSON の status は queued、running、done、failed のいずれか。別のキューや単元の完了を待たず実行できる。検査済み出力と入力のハッシュが一致する場合は再利用する。--force で再出力する。単元の編集は lessons/NN.json と production/ill_a.py または ill_b.py で行う。

```bash
python production/bundle.py
python production/catalog.py
```

全32単元のプリントがそろったら、しおり付き合冊版と配布版を更新する。catalog.py は教材一覧を再生成する。

専用の science2-production ブランチから、次のコマンドを使うと完成した単元ごとに動画・タスク記録・一覧を GitHub に登録する。通信障害時は再試行し、競合時は強制上書きしない。

```bash
python production/publish.py video --push
```

動画は 7 章。導入・要点 3 つ・資料の読み取り・問 4・解説で構成し、問いの後に 6 秒の考える時間を置く。動画の全フレーム復号、音声、章数、解答前の無音区間を自動検査する。機械検査は語句の読み方や表現の妥当性まで保証しない。
