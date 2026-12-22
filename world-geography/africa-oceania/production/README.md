# 制作・検査

単元番号は `1` がアフリカ州、`2` がオセアニア州。各フォルダーの `paper.json` にプリントの本文・設問・採点基準を、`lesson.json` に統計・画面の要点・読み上げ台本を保存しています。プリントと動画で、地図とグラフの描画処理を共用しています。

## 実行環境

Python 3.12、FFmpeg・ffprobe、Noto Sans CJK JP（Regular と Bold の TTC）、DejaVu Sans を使用します。このディレクトリで仮想環境を有効にし、次のコマンドを実行します。

```sh
python -m pip install -r requirements.txt
python paper.py
```

これで両州のプリントと解答を生成します。音声の接続や課金はありません。`GEO_WORK` は録音や検査結果を置く作業ディレクトリで、指定しなければ教材フォルダー内の `.work/` です。録音ファイル、受領記録、認証情報、入力の教科書は Git に含めません。

## 収録と編集

完成した MP4 を視聴する場合は、以下の作業は不要です。再収録には課金が発生します。`GEMINI_API_KEY` を環境変数に設定し、利用が許可された単元だけを指定します。例ではアフリカ州だけを指定しています。

```sh
python takes.py --record 1
```

`speech` がある場面は発音を調整した読み、ほかは `subs` を連結し、州ごとに一括で Gemini 3.8 Flash-Lite TTS（Charon）へ送ります。モデル設定・発話スタイル以外に送信する内容は新規の読み上げ文のみです。同じ録音を検証できれば再利用します。HTTP 429 の場合は待って再開し、成否不明の送信は自動で繰り返しません。

## ローカルでの検査・出力

音声認識には [SenseVoice の int8 モデル](https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17.tar.bz2) を使用します。`GEO_MODEL_DIR` には展開された `sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17` フォルダーの親を設定します。録音と受領記録が作業ディレクトリにある状態で実行します。

```sh
python align.py 1
python cues.py 1
python movie.py 1
```

- `align.py` が音量と無音区間をもとに12場面に分け、認識した文章を台本と照合します。初回の２録音では、第９・10場面の境界を原音に合わせて補正しました。同一の音声に限って適用します。
- `cues.py` は各文の開始位置を求め、文単位でも検査します。再収録した場合は、固有名詞・数字・場面の境界を確認します。
- `movie.py` は検証済みの音声で動画と日本語字幕を生成します。全編のデコード、各章の時刻、音声と原音の相関、８秒間の考える時間を検査した後、各州のフォルダーへ保存します。検査結果は `GEO_WORK` 内の `01.qa.json` または `02.qa.json` に残ります。

両州のファイルがそろったら、`python pack.py` で教員向けの一括配布用 ZIP を再作成できます。
