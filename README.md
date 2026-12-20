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
