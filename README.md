# resource-monitor

macOS のホスト資源、エージェントの稼働、トークン消費、本人待ちの作業を一枚の画面と小さな JSON にまとめるローカル計測ツールです。開発中です。

[設計と集計の前提](docs/design.md) · [開発手順](AGENTS.md) · [MIT License](LICENSE)

## 開発

Python 3.12 以上を使います。テストに実際のセッション履歴やブラウザは不要です。

```sh
python3 -m unittest discover -v
git diff --check
```
