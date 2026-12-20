# resource-monitor

macOS のホスト資源、エージェントの稼働、トークン消費、本人待ちの作業を一枚の画面と小さな JSON にまとめるローカル計測ツールです。開発中です。

[設計と集計の前提](docs/design.md) · [開発手順](AGENTS.md) · [MIT License](LICENSE)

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
clang -dynamiclib -framework IOKit smc.c -o smc.dylib
.venv/bin/python monitor.py
```

既定は http://127.0.0.1:8792/ 。追加の信頼できるインターフェースを MONITOR_ADDRESS、ポートを MONITOR_PORT で指定します。認証のない読み取り用 HTTP です。一般公開しないでください。MONITOR_STATE の既定は `~/.local/state/resource-monitor`。summary.json、SQLite と WAL はこの中にあります。GPU、SMC 温度（読めたキーの最高値）、システム電力は10秒ごとに試行し、未対応時は欠測です。

`.venv/bin/python launch.py` は起動中の Python と設定から LaunchAgent の plist を標準出力に生成します。運用担当がログインユーザーの LaunchAgents に保存し、launchctl bootstrap で読み込みます。更新時は bootout 後に入れ直します。既存の監視は停止しません。

`/data` の trial は直近24時間の観測秒、標本数、終了した子を含むCPU時間比（1コア基準%）、1秒標本のプロセスRSS最大MiB、HTTP書き出しまでのp95ミリ秒と件数です。短命な子のRSS・ブラウザ描画時間は含みません。移行判断には別途実機での表示同等性と描画時間の確認が必要です。

### 利用量

Codex、Claude、Antigravity CLI の既定のローカルログから直近7日を集計し、Orca の週次残量とは分けて表示します。未対応のモデルや単価は換算しません。標準単価は usage.py の RATES（USD / 100万、2026-12-20 時点の参考値）を取り込み時に適用します。過去の単価変更、個別割引、特別なサービス階層は未補正です。

Git 管理外の `~/.config/resource-monitor/subscriptions.json`（[ひな型](subscriptions.example.json)） は任意です。契約IDごとに provider、ログの root、Orca の account、月額 monthly、同額契約の開始または確認済みの更新日時 renewal（タイムゾーン付き ISO 8601）、入力の完全性を確認した場合の complete を指定します。既定では換算倍率を仮定しません。別契約には重ならないログルートと別の契約IDを使います。設定した提供元は指定したルートのみを読みます。初回取り込み前に対応を確認してください。

```json
{"codex":{"provider":"codex","account":"default","monthly":null,"renewal":null,"complete":false}}
```

直前の完結週に価格不明がある場合や契約期間・週境界の根拠がない場合は $E が欠測です。明細の保存は90日です。
