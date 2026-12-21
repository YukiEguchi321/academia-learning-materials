# 制作キューの再開

`english32/` を作業ディレクトリとする。各回の `queue/NN.json` が１件のジョブ。別の回の録音や編集が終わるのを待たずに、各番号を単独で処理できる。これは Git 管理のファイルとコマンドで動くキューであり、常駐サービスや外部の自動課金スケジュールはない。

## 実行環境

Python 3.12、FFmpeg と ffprobe、Noto Sans CJK JP、Open Sans がある Linux を使用。Python の依存は `production/requirements.txt` に記載。Nunito Sans は同梱のライセンスを参照する。

```bash
export EN32_WORK=/workspace/course
python production/test_record.py -v
python production/record.py all
```

既存の作業領域を引き継ぐ場合は同じ EN32_WORK を使う。最後のコマンドは未収録なら終了コード１、要調査なら２を返す。通信しない。過去の音声や受領記録、試作・完成映像はクラウドに残し、別マシンで再実行する前に受領記録と音声を一緒に引き継ぐ。

## 原稿とプリント

`lessons/NN.json` を確認する。第１回の録音原稿は `production/first/script.py`、第２〜32回の録音原稿の組み立ては `production/plan.py`。第１回の参考タイミングは旧版の実測値で、再収録時には新しい音声の長さに合わせる。全回を反映する場合は次の順に進める。

```bash
python production/print.py
python production/jobs.py --pdf
python production/queue_run.py all --workers 2
python production/catalog.py
```

１回だけ字幕版を作り直す例は `python production/queue_run.py 02 --force`。重い映像処理は子プロセスに分けて行う。字幕版の所要時間は読書用の設定。解説のあとに想起と解答の時間を別々に取る。

## 音声の収録と検査

Gemini 3.8 Flash-Lite TTS、Charon のみを使う。Google の[公式サンプル](https://github.com/GoogleCloudPlatform/generative-ai/blob/main/audio/speech/getting-started/gemini_3_8_flash_tts.ipynb)を参照。契約先の API が指定モデルに対応しているか確認する。鍵は環境のシークレット GEMINI_API_KEY に設定し、Git や台本に書かない。Developer API は generativelanguage.googleapis.com、Vertex AI Express の場合は aiplatform.googleapis.com を使用。

`--record` は課金が発生し得る。対象番号・モデル・課金許可の範囲を確認した上で実行する。下は第２回だけを扱う例。Vertex AI Express を指定する場合は録音時のみ `--vertex-express` を加える。モデルや送信先の自動切り替えは行わない。

```bash
python production/record.py 02 --record
python production/queue_run.py 02 --voiced
python production/catalog.py
```

全回には番号の代わりに `all` を指定する。音声処理は台本の発話と読み方のみを送信する。発話ごとに WAV と受領記録を EN32_WORK/gemini に保存し、重複を省く。送信中に失敗した場合は、課金・受領の有無を照合してから再開する。未確定のままの再送を防ぐため、保留記録を残す。録音の検証が完了するまで音声付き版は出力しない。

完成ファイルは `movie/NN.mp4`。出力時に映像・音声の復号、思考時間の無音と発話区間、尺、章数を検査する。英語の単語強調は発話内の推定位置なので、音声付き版を配布する前に実際の発音、同期、スマホでの可読性と解答の出現時刻を確認する。キューの done は生成・機械検査の完了を示す。

## 全32回の自動収録とGitHub登録（Linux）

作業用の専用チェックアウトで、既存の `english32-production` ブランチと同期し、上記の実行環境と Git の認証を用意する。全回の課金・登録を許可した場合に限り、english32 ディレクトリで次を実行する。

```bash
python -u production/auto.py --record-and-push
```

Developer API から HTTP 429 が返った場合は、再試行指定時間と待機回数を考慮して同じ発話から再開する。日次制限で時刻の指定がない場合や旧形式の拒否記録では米国太平洋時間の翌日午前0時1分まで待つ。受信済み音声を照合し、結果が不明な通信障害では再送を止める。各回を検査して動画・キュー・一覧をコミットし、GitHub のブランチ先端を確認する。一時的な通信障害では Git の送信を再試行する。強制プッシュは行わない。

待機には稼働中のプロセスが必要。環境停止後は同じ作業領域・EN32_WORK で上のコマンドを再実行すると、保存済みの進捗から再開する。送信中に停止した場合は保留記録の照合が必要。

### 第3回以降の一括収録

自動処理は各回の未収録の台詞を空行でつないで1回で送る。先に requirements.txt を導入し、[SenseVoice 2024-07-17 int8](https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17.tar.bz2) を EN32_WORK 直下にディレクトリごと展開する。音声認識はローカルで行う。音声と検査記録は Git に送らない。

EN32_WORK/gemini/takes に対象の発話ID一覧、収録原音、受領記録、切り出し位置と認識結果を保存する。発話の間は1秒あけるよう指定し、静かな区間で分割する。正規化した文字列の類似度が英語90%、日本語75%、全体平均90%のどれかを下回る場合や、分割できない場合は動画生成前に停止する。類似度は発音の正しさを保証しない。再開時は同じ原音を再利用する。第3回の音声照合・動画検査・GitHub登録を完了した後に第4回へ進む。手動の record.py --record は個別収録用なので併用しない。
