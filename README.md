# resource-monitor

macOS のホスト資源、エージェントの稼働、トークン消費、本人待ちの作業を一枚の画面と小さな JSON にまとめるローカル計測ツールです。ブラウザで週次の残量と速度、ホストの推移、ロール・リポジトリ別の利用、直近のマージを確認できます。

[設計と集計の前提](docs/design.md) · [開発手順](AGENTS.md) · [MIT License](LICENSE)

## 画面の読み方

- 各社の週次グラフはリセットまでの7日間に合わせています。長い観測空白や残量の逆行では線を切ります。1.0x は7日で100ポイント消費する速度です。
- ホストの数値を選ぶと1時間から30日までの履歴を開けます。円グラフは期間（1週間・24時間・6時間・1時間）と、トークン・換算額を切り替え、各区分から時系列と Issue へ移れます。
- 「重い処理」は mac-reserve の予約です。回転の印が実行中、砂時計と番号が順番待ち、D が Docker を使う処理です。押すと全件と、各処理のコマンド（秘密の値は `***`）、終わった処理の予約と実測を見られます。コマンドの全文はホバー、フォーカス、タップで出ます。mac-reserve がなければ「取得できません」と出ます。
- 本人待ちは全リポジトリの SpecDock 一覧にリンクします。PR の利用額はリポジトリと Issue が対応した直近7日の小計です。対応がない場合は金額を推測しません。
- ブラウザを開かなくても `/summary.json` から直近7日の要約を読めます。missing_share は7日分の予定観測回数に対する欠落率で、開始直後は高くなります。

## 開発

Python 3.12 以上を使います。テストに実際のセッション履歴やブラウザは不要です。

```sh
python3 -m unittest discover -v
git diff --check
```

## ローカル計測

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
# Apple Silicon の温度・電力を使う場合
clang -dynamiclib -framework IOKit -framework CoreFoundation smc.c -o smc.dylib
.venv/bin/python monitor.py
```

既定は http://127.0.0.1:8792/ 。追加の信頼できるインターフェースを MONITOR_ADDRESS、ポートを MONITOR_PORT で指定します。認証のない読み取り用 HTTP です。一般公開しないでください。MONITOR_STATE の既定は `~/.local/state/resource-monitor`。summary.json、SQLite と WAL はこの中にあります。GPU、SMC 温度（読めたキーの最高値）、システム電力は10秒ごとに試行し、未対応時は欠測です。

`.venv/bin/python launch.py` は起動中の Python と設定から LaunchAgent の plist を標準出力に生成します。運用担当がログインユーザーの LaunchAgents に保存し、launchctl bootstrap で読み込みます。更新時は bootout 後に入れ直します。既存の監視は停止しません。

`/data` の trial は直近24時間の観測秒、標本数、終了した子を含むCPU時間比（1コア基準%）、1秒標本のプロセスRSS最大MiB、HTTP書き出しまでのp95ミリ秒と件数です。短命な子のRSS・ブラウザ描画時間は含みません。移行判断には別途実機での表示同等性と描画時間の確認が必要です。

### 利用量

Codex、Claude、Antigravity CLI の既定のローカルログから直近7日を集計し、Orca の週次残量とは分けて表示します。未対応のモデルや単価は換算しません。標準単価は usage.py の RATES（USD / 100万、2026-12-20 時点の参考値）を取り込み時に適用します。過去の単価変更、個別割引、特別なサービス階層は未補正です。

Codex の使用量記録、Claude の auth status、Antigravity の usage から確認できるプラン名を1時間ごとに読みます。MONITOR_PROJECT 配下の model-intel 料金台帳で価格が一意に決まる場合は公示月額を使い、未取得または複数候補の場合は Git 管理外の `~/.config/resource-monitor/subscriptions.json`（[ひな型](subscriptions.example.json)）の monthly を使います。plan は相違表示用です。各契約を別キーにする場合は provider、ログ root、Orca の account を追加し、ログルートが重ならないようにします。

直前の週（reset がなければ直近7日の前の7日）の計測済み API 換算額と週換算した月額から倍率を求めます。対象外モデルがある場合は partial、設定と相違する場合は mismatch を付けます。契約の更新日は不要です。明細の保存は90日です。

### 測定値の読み方

- CPU は全観測区間の平均を詳細に残し、負荷の印には定常平均を使います。 `steady_cpu` は各起動後に B・C・D が一度ずつ成功した次の区間から集計します。旧版で区分のない標本は全体だけに含めます。
- `temp` は読み取った SMC センサーの最高点です。Mac16,10 では E/P コア群の有効なセンサー値の算術平均を `cpu_temp` にも出します。ほかの機種では平均を欠測とし、過去の最高点を平均に流用しません。
- ロールには実際の Skill 呼び出しと SKILL.md の読み取りを使います。記録がなければセッション種別（Bot、サブエージェント、CLI 単発）を明示し、判別できなければ不明にします。Bot の作業場所は MONITOR_PROJECT 配下の content/knowledge/core-members.md の登録先に対応付けます。旧ログは先頭と Claude の末尾を各256 KiBまで一度読み、未帰属の明細だけを補います。


### 収集負荷と応答時間

- 24時間分の標本を起動時に一度読み込み、以降は期限を過ぎた標本を引きます。画面の応答 p95 は1ミリ秒単位の切り上げです。SQLite の `views(t,ms,address,route)` に丸め前のミリ秒、待受アドレス、定義済みの経路を保存します。旧記録のアドレスと経路は NULL です。
- `job_cpu(t,job,own,child)` は完了時刻、本体スレッドと回収した子のCPU秒を7日間記録します。外部コマンドを直列にして子のCPU時間を分離します。時刻は Unix 秒です。起動、待受などの共通処理も含む全体の負荷には `samples` を使います。
- B はファイルの識別子・更新時刻・サイズで変更を検出します。C は完結した時間帯を保存し、遅着や訂正があった時間帯を再集計します。D は15分周期です。
- GPU は IOKit の Device Utilization、電力は SMC の PSTR です。mactop v2.1.6 の GPU は IOReport のアクティブ時間率です。電力の比較には機器全体の total_power を使います。system_power は部品の消費分を引いた残りです。
