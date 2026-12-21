# 中２理科の制作手順

通し番号 01〜32 は本誌の掲載順。例として通し番号 04 は本誌 A、17 は本誌 12。対応する本誌ページと PDF の通算ページを各タスクに記録する。スキャン画像と手書きの内容は収録しない。

## 準備

Linux、Python 3.12、FFmpeg / ffprobe（libx264、AAC）、libcairo、Noto Sans CJK JP と DejaVu Sans を使用。science2 ディレクトリで実行する。

- Python パッケージは production/requirements.txt を使用。
- 環境変数 SCI_WORK は録音・照合結果・一時ファイルの保存先。未指定時は .work を使用。収録済みの作業場所を引き継ぐ。
- オフライン音声認識用に [SenseVoice 2024-07-17 int8](https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17.tar.bz2) を SCI_MODEL_DIR 直下にディレクトリごと展開する。未指定時は SCI_WORK を参照。

## 単元ごとの収録

音声は Gemini 3.8 Flash-Lite TTS（Charon）。有料送信を許可された場合に限り環境変数 GEMINI_API_KEY を設定し、次のコマンドで録音する。例は第1単元。各コマンドには複数番号を指定できる。資料の原本、表、解答欄や手書きの情報は渡さず、独自原稿の７つの読み上げ段落だけを合成する。

```bash
python production/takes.py --record 01
python production/align.py 01
python production/run.py video 01
```

1単元につき1回の一括収録。音声と受領記録は SCI_WORK/gemini に置き、同一リクエストの検証済み原音を再利用する。HTTP 429 のときは指定された待ち時間を考慮して自動再開する。課金の有無が不明な通信障害は再送を止める。キーはファイルに書き込まない。

段落の長さと静かな区間から切り出し位置を求め、各章を音声認識する。正規化した文字列の類似度が最低75％・平均88％に届かない場合は要確認とし、原音を残す。再照合時は align.py から行う。出力動画は 7 章。導入・要点 3 つ・資料の読み取り・問 4・解説で構成し、問いの後に 6 秒の考える時間を置く。全フレームの復号、音声、章数、解答前の無音区間を自動検査する。機械検査は語句の読み方や表現の妥当性まで保証しない。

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

専用の science2-production ブランチから、次のコマンドを使うと完成した単元ごとに動画・タスク記録・一覧を GitHub に登録する。通信障害時は再試行し、競合時は強制上書きしない。収録 API には接続しない。

```bash
python production/publish.py video --push
```

### 数値の照合と納品前の検査

「万」を含む段落で照合率が低い場合は、認識用の複製だけを 0.78 倍速にして再確認する。認識した数字を漢数字にそろえ、元の台本にある万単位の数値が確認できた場合にのみ再照合結果を採用する。動画内の音声速度は変えない。

`python production/audit.py` で32単元の動画を元の録音・章時刻・キューの記録と突き合わせる。各章で AAC 復号音声と切り出し元の波形の相関を検査し、考える時間に声が入っていないことも確認する。収録ファイルを保管した SCI_WORK が必要。
