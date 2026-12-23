# 人のタスクの使い方

人にしかできない判断・確認・操作を、そのリポジトリのカタログ（`spec-dock/initiatives/todos/`）に登録して追うための文書です。コマンドの引数と契約は[CLI参照](reference_cli.md)の C62〜C71、C86 と「人のタスクの契約」の節にあります。エージェントが登録する場面と閉じ方の規則は、配布するスキル（`.agents/skills/spec-dock/SKILL.md`）の「人のタスク」の節にあります。カタログの用意と保存は[canonical モードの使い方](canonical.md)を読みます。

`todo` のコマンドは GitHub に要求を送らず、Scope の状態、依存、`work start` の判定を変えません。登録は、カタログへのリンクがあるチェックアウト（`spec-dock canonical link` の後）から行います。

## まとめと作業の手順

個別に回答・完了するタスクを、リポジトリをまたいで順番に並べる。まとめ自体には回答や期限を記録しない。

### 保存と互換性

カタログ直下の `summaries/s-xxxx.json` に保存する。ID はファイル名で、内容は次の形とする。

```json
{"title":"公開の準備","purpose":"公開前の確認を順に進める。","entries":[{"number":1,"repo":"github.com/example/project","id":"t-2345"}]}
```

既存の `todos/` から分離し、0.9.23・0.9.24 のタスク走査と保存に影響させない。既存の checklist と子は引き続き操作できる。新規の手順は本文の `:::steps` に書く。

### CLI

- `todo summary create --title TITLE --purpose TEXT --entry 1=t-2345 --by agent --role worker --json`
- `todo summary edit ID` は題名・目的の変更、`--add 2=github.com/example/project#t-3456`、`--remove t-2345`、`--move 1=t-3456` に対応する。書き込みの本人・役割指定は作成と共通。
- `todo summary show ID` と `todo summary list` は読み取り専用で `--json` に対応する。
- 同番号は並行可能。所属先は最大一つ、まとめの入れ子は一段まで。登録済みの読めるカタログを追加時と `todo check` で検査する。

### Dashboard 向けの読み取り契約

まとめは保存項目と `repo`、`id`、`next`（未完の最小番号の参照配列）、`remaining`、`total`（直接の項目数）、`due`（未完の最短期限、なければ null）、`closed` を返す。各項目の `status` は open、done、cancelled、unknown。読めない参照は remaining に含めて closed を妨げ、unknown 配列に分ける。next は読める未完項目だけから選び、子のまとめはそのまま示す。子の次のタスクは子で見る。canonical 保存は summaries/ もコミット・push し、復元・競合コピーの対象にする。空のまとめは閉じない。

タスクの derived 内の `display_group` は「決める」「確認」「作業」。旧形式は `legacy_checklist` で区別する。`list_group` は「今日まで・仕事が止まっている」「今週」「急がない」の順。日本時間で今日までの期限か開いた Scope を止めるものを先頭にし、今日から6日後までを次に置く。

## 使い方

`todo add`・`update`・`done`・`snooze`・`cancel`・`reopen` の `--by` は操作した者を示します。依頼先が本人でも、エージェントは端末や子・一括操作でも毎回 `--by agent` を付けます。人が省略できるのは標準入力が端末で、`--json`、`--non-interactive`、`--yes`（`-y`）をどれも使わないときだけです。`--dry-run` でも同じです。省略できない場合は `TODO_INVALID`（終了2）で保存せずに止まります。

- 人が端末で入力する例は `spec-dock todo add --title "請求先の確認"` です。
- 人の自動処理では `spec-dock todo add --title "請求先の確認" --by human --json` とします。
- エージェントが本文を直す例は `spec-dock todo update ID --by agent --body-file request.md --json` です。
- `todo list`・`todo show` と、agent として回収する `todo collect` に `--by` は付けません。Dashboard の回答と訂正は human として記録されます。

```sh
# 人が種類を省いて登録する（題名だけでよい。期限を付けなければ、登録の4時間後）
spec-dock todo add --title "請求先の確認"

# エージェントが登録する（役割、種類、背景と問い、答える場所、所要時間が要る）
spec-dock todo add --by agent --role worker --kind decide \
  --title "保存形式はどちらにするか" --body "既存記録はJSON。YAMLは変換が必要なためJSONを推奨。今日中に決定後、担当が保存処理を実装。調査は続行。" \
  --option a=JSON --option b=YAML --recommend a --reason "既存の記録と同じ" \
  --reply-to "この会話か iss-00551 の PR" --effort 10m --blocks iss-00551

# 本人が別々に動く場合はタスクを分け、まとめに並べる
spec-dock todo summary create --by agent --role coordinator --title "公開準備" --purpose "公開前に確認する。" --entry 1=t-2345

spec-dock todo list                 # 開いたタスク（今日まで・仕事が止まっている、今週、急がないの順）
spec-dock todo show t-7k3m          # 1件と、サブタスクの残り
spec-dock todo done t-7k3m --by agent --choice a --record docs/decisions/x.md   # 画面の回答歴がない親を、会話などで受けた答えで閉じる
spec-dock todo done t-7k3m.1 --by agent --record https://example.com/thread/1   # サブタスクを閉じる
spec-dock todo snooze t-7k3m --by agent --until 1d   # 1日後まで一覧から隠す
spec-dock todo cancel t-7k3m --by agent --reason "不要になった"
spec-dock todo reopen t-7k3m --by agent
```

- 種類（`--kind`）は `decide`（選ぶ）、`check`（確かめる）、`operate`（操作する）、`act`（期限のある行為）、`todo`（そのほか。人が登録するものだけで、`--by agent --kind todo` は `TODO_INVALID`）です。エージェントが選ぶのは `decide`、`check`、`operate`、`act` です。
- 人もエージェントも `decide` には空白でない本文（`--body` または `--body-file`）、異なるキーの `--option KEY=TEXT` 2件以上、その中の `--recommend KEY` と空白でない理由 `--reason TEXT` が必要です。本文には決めること、背景と根拠、各案の影響、分析と推奨理由、止まる仕事と続ける仕事、期限と回答後の担当・行動を書きます。
- `todo update` で親の種類・本文・選択肢・推奨を指定すると、同じ値でも更新後が `decide` なら判断材料をすべて検査します。未指定欄は保持し、選択肢の指定は全置換です。推奨キーと理由は一緒に指定します。題名や期限だけの変更は対象外です。
- 親の種類だけを変えると選択肢と推奨は残ります。判断を確認に変えて両方を外す例は `spec-dock todo update ID --kind check --clear-options --by agent` です。`--clear-recommendation` は選択肢を残し、推奨キーと理由だけを外します。更新後が `decide` の場合や、解決時の選択を失う場合は解除できません。回答が未回収の間は更新できず、回収後は選択肢と推奨の値を変えられません。
- `todo check` は有効な親（`open` と `snoozed`）の本文不足と、`decide` の選択肢不足・推奨なしを親ごとに1件の `TODO_CONTENT_MISSING` で知らせます。警告だけなら終了0です。
- ID は `t-` と4文字、サブタスクは `t-xxxx.1` です。大文字で入力しても受けます。
- 期限（`--due`）は `30m`、`4h`、`2d`、`YYYY-MM-DD`、時間帯つきの ISO 8601 で書きます。過去の時刻は `TODO_INVALID` です。
- 開いたサブタスクがある親は、`todo done` が `TODO_SUBTASKS_OPEN` で止まります。全部閉じてから、か `--include-subtasks` を付けます。
- 秘密の値（鍵、トークン、パスワード）は書きません。操作のコマンドは書いてかまいません。
- 閉じるときは `--record` に、答えの原文（会話の記録のファイルか URL）を渡して、あとから辿れるようにします。Dashboard で答えた親は、下の「担当の回収と完了」の順で閉じます。
- 登録しない場面：会話の中で答えが返るもの、PR のマージ待ち（ダッシュボードの表示を使う）。

## 本人に答えてもらう

本人は Dashboard の親の詳細で根拠を読んで答え、担当はどの版を受け取って反映したかを回収 ID で確かめて閉じます。

### 本文で使える部品

本文は Markdown です。Dashboard の親の詳細は、次の部品を図表として描きます。部品は行頭の `:::名前` の行で始め、同じ数の `:` だけの行で閉じます。部品の中に部品を入れるときは、外側の `:` を増やします（`::::details` で始めて `::::` で閉じる）。名前の後ろの語は題と設定です。図は部品ではなく、`plantuml` のコードフェンスに `@startuml` から `@enduml` までを書きます。一覧にない名前（`:::callout` など）と閉じていない部品は、描かずに原文のまま表示します。部品の中にも秘密の値は書きません。

| 名前 | 用途 | 書く中身 |
|---|---|---|
| `note`、`tip`、`warning`、`danger`、`success` | 注意書き。名前で色と記号が決まる | 名前の後ろに題（省くと既定の題）、中に Markdown |
| `details` | 開いて読む補足 | 名前の後ろに要約の文（`open` を付けると初めから開く）、中に Markdown |
| `summary` | 要点 | 名前の後ろに題、中にリスト1個 |
| `decision` | 決めたことの記録。回答欄は作らない | 名前の後ろに題と `状態=`、`日付=`。中に導入と、同じ深さの見出しごとの項目 |
| `cards` | 並べて見比べる短い説明 | `cols=2`、`3`、`4` のどれか。同じ深さの見出しごとに1枚。見出しの末尾の `{badge=札 tone=warning}` で札を付ける |
| `proscons` | 良い点と悪い点 | 同じ深さの見出しをちょうど2つ（良い点、悪い点の順） |
| `compare` | 案の比較表 | 中に表1個。`推奨="列の見出し"` でその列を推奨として示す |
| `steps` | 手順 | 中に番号付きのリスト1個。項目は `**題** — 説明`。`horizontal` で横に並べる |
| `flow` | 流れ | 中にリスト1個。項目は `**題** — 説明` |
| `sources` | 出典 | 中にリスト1個 |

人に実行してもらうコマンドは、1つずつ、それだけの `sh` のコードフェンスに書きます。文や表の中には書きません。Dashboard はコードの枠ごとにコピーのボタンを付け、押すとその枠の中身だけを写します。

次の最小例を写して、題と中身を自分の値に置き換えます。

````markdown
:::note 補足
前提を書く。
:::

:::tip ヒント
読む順を書く。
:::

:::warning 期限
金曜までに答えが要る。
:::

:::danger 戻せない
消したデータは戻らない。
:::

:::success 確認済み
試験は通った。
:::

:::details 調べた経緯
長い経緯は畳んでおく。
:::

:::summary 要点
- 推奨は a。
- 費用は同じ。
:::

:::decision 通知先 状態=採用 日付=2026-12-01
チャットにした。
## 理由
見落としが減る。
:::

:::cards cols=2
## 案 a {badge=推奨 tone=success}
チャットに送る。
## 案 b
メールのまま。
:::

:::proscons
## 良い点
早く気づく。
## 悪い点
ミュートで見落とす。
:::

:::compare 推奨="a チャット"
| 観点 | a チャット | b メール |
|---|---|---|
| 費用 | 月0円 | 月0円 |
:::

:::steps
1. **準備** — 設定を書く。
2. **切替** — 通知先を変える。
:::

:::flow
- **監視** — 障害を見つける。
- **当番** — 対応する。
:::

:::sources
- [通知先の比較資料](https://example.com/notify/comparison)
:::

```plantuml
@startuml
監視 -> 当番 : 知らせる
@enduml
```
````

### 判断の依頼の例（decide）

本文は次の6つの見出しをこの順に書いたファイルにします。第1節に要点（`summary`）、第3節に案の比較表（`compare`）、図（PlantUML のシーケンス図と構成図）、長い資料へのリンクを入れ、資料を開かなくても判断できるようにします。部品の書き方は `spec-dock/docs/todo.md` の「本文で使える部品」にあります。選択肢と推奨は本文の部品ではなく、コマンドの `--option`、`--recommend`、`--reason` で渡します。例の通知先、数字、Scope、URL は架空です。

~~~markdown
## 1. 決めること

障害の通知先を、チャットの専用チャンネルにするか、今のメールのままにするか。

:::summary 要点
- 推奨は a（チャットの専用チャンネル）。費用は同じで、気づくまでの時間を縮められる。
- 合わなければ設定1行で b（今のメール）に戻せる。
- 答えが出るまで iss-00042 の通知の実装を止める。
:::

## 2. 背景・事実・出典

- 先月の夜間の障害2件は、気づくまで平均40分かかった（運用の記録）。
- 今の通知はメールだけで、当番の受信箱でほかのメールに埋もれる。
- 比べた結果の全文：[通知先の比較資料](https://example.com/notify/comparison)

```plantuml
@startuml
participant 監視 as M
participant 通知先 as N
actor 当番 as O
M -> N : 障害を知らせる
N -> O : 通知
O -> M : 確かめて対応する
@enduml
```

## 3. 各案の費用・危険・戻しやすさ・仕事への影響

:::compare
| 案 | 費用 | 危険 | 戻しやすさ | 仕事への影響 |
|---|---|---|---|---|
| a チャット | 月0円 | ミュートで見落とす | 設定1行で戻せる | 当番の手順に1つ足す |
| b メール | 月0円 | 今と同じく埋もれる | 変更なし | 変わらない |
:::

```plantuml
@startuml
component 監視
component チャット
component メール
監視 --> チャット : a
監視 --> メール : b
@enduml
```

## 4. 分析と推奨の理由

a を勧める。費用は同じで、気づくまでの時間を縮められ、合わなければ設定1行で b に戻せる。

## 5. 止まる仕事・続ける仕事

- 止まる：iss-00042 の通知の実装。
- 続ける：監視の設定の見直しと、当番の手順書の下書き。

## 6. 期限と回答後の担当・行動

- 期限：登録から2日。
- 回答後：統括が回収し、iss-00042 の担当に通知先の実装を割り当てる。
~~~

登録は、本文のファイル、期限、止める Scope の3つだけを自分の値に置き換えて実行します。`SCOPE` はこのリポジトリに実在する Scope にします。期限に過去の時刻を書くと `TODO_INVALID` です。

```sh
BODY_FILE=/absolute/path/notify-decision.md   # 上の本文を保存したファイル
DUE=2d                                        # 30m、4h、2d、YYYY-MM-DD、時間帯つきの ISO 8601
SCOPE=iss-00042                               # 答えが出るまで止める Scope
spec-dock todo add --by agent --role coordinator --kind decide \
  --title "障害の通知先を決める" --body-file "$BODY_FILE" \
  --option a=チャットの専用チャンネル --option b=今のメールのまま \
  --recommend a --reason "費用は同じで見落としが減り、設定1行で戻せる" \
  --due "$DUE" --effort 10m --blocks "$SCOPE" \
  --reply-to "Dashboard の、このリポジトリの人のタスクの、この親の詳細画面" --json
```

登録後は、返された `data.result.todo.id`（親 ID）を使います。本人には、このリポジトリの Dashboard の親の詳細 `/r/<host>/<owner>/<name>/todos/<親 ID>` を伝え、親 ID で回収と完了をします。

### 答えてもらう前に

- 届く範囲：Dashboard の回答は、届いた経路で人（`human`）の答えとして保存します。本人の認証はありません。待ち受けが `127.0.0.1` だけか、`--tailscale` なら ACL などで本人の端末だけが届くことを先に確かめます。
- 版：回答歴のある記録は旧版の CLI では読めません。初めて答えてもらう前に、全部の端末の CLI と Dashboard を対応する版にそろえ、常駐を起動し直します。各作業先の静的文書（`spec-dock/docs/`、`.agents/skills/`）は `spec-dock installation show` で別に照らします。
- 保存と公開：保存の成功は、このPCのカタログに書けたという意味です。GitHub には直接投稿しません。既存の canonical の同期で、訂正前の文も同じリポジトリの公開範囲に残り得ます。
- 秘密：本文にも回答にも秘密の値を書きません。画面で伏せた値は、原文と照らします。

### 本人の答え方

- 答えるのは Dashboard の親の単独の詳細画面（`/r/<host>/<owner>/<name>/todos/<親 ID>`）だけです。種類（`decide` 以外も）と登録者（人もエージェントも）を問いません。旧形式の束（`checklist`）は親で答え、サブタスクの画面からは親の詳細へ案内します。
- 自由文で答えます。選択肢の札は入力の補助です。Enter は改行で、送るのはボタンを押したときだけです。
- 担当が回収する前は、最新の答えを訂正できます。回収の後は追記になり、前の答えは履歴に残ります。
- 埋め込み（`?embed=1` や枠の中）の画面は見るだけで、親の詳細を別のタブで開いて答えます。
- 送った応答が見えないときは再送せず、画面を読み直して履歴を確かめます。

### 担当の回収と完了

ここが、回答歴のある親の閉じ方です。画面の回答歴がない親（会話など画面の外で答えを受けたもの）は、上の使い方の `todo done ID --by agent --record` で閉じ、回収 ID を付けません。

1. 着手と再開のとき：`spec-dock todo list --status answered --all-repositories --json`（回収待ち。`derived.answer_state` が `pending`）と、`spec-dock todo list --status open --all-repositories --json`（`derived.answer_state` が `collected` の回収済みで未完了）の2つを読みます。既定の絞り込みは `open` です。`counts.answered` は絞り込み前の数です。`repositories` の `status`（`unreadable`、`duplicate`）と警告を見て、空の一覧だけで判断しません。登録簿にない作業先（`canonical link --no-schedule`）は、そのチェックアウトで `spec-dock todo list --status answered --json` と `spec-dock todo list --status open --json` を読み、同じ条件で回収待ちと回収済みの未完了を探します。
2. 対象の照合：登録済みの作業先では `items` の `repository` と `ref` を確かめ、`spec-dock todo show REF --json` と、対象のチェックアウトの `spec-dock todo show ID --json` を突き合わせます。登録簿にない作業先では `REF` を使わず、対象のリポジトリとチェックアウトを確認し、個別一覧の親 ID・題名・回答履歴を同じ場所の `spec-dock todo show ID --json` と照合します。
3. 回収：回収待ちなら、`show` の `data.result.revision` で `spec-dock todo collect ID --expect-revision HEX --json` を実行します。回収は親 ID だけで、`REF` とサブタスクでは回収できません。成功した `data.result` の `todo.history[derived.answer_index].note`（受け取った原文）と `derived.collection_id`（回収 ID）を組で保持します。版を省くと処理したときの最新版を受け取ります。`--dry-run` の予定や一覧の値を回収 ID に使いません。回収すると親は `open` に戻ります。
4. 再開：回収済みなら、`show` の全部の回収の区切りと、実際の反映先から続けます。追記があれば、前の回収 ID が残っていても回収待ちを先にします。別の担当が回収し直していたら、回収 ID だけを差し替えず、反映していない分を照らします。
5. 完了：反映した後、サブタスクを処理してから `spec-dock todo done ID --by agent --expect-collection UUID --record PATH --json` で閉じます。`--record` には答えの原文の参照を必ず渡します。反映の事実は別に確かめ、自由文から `--choice` を推し量りません。回収待ちの間は親もサブタスクも閉じません。回収後の取り消しも `spec-dock todo cancel ID --reason TEXT --expect-collection UUID --by agent` です。初めの答えの後は、延期と問いの差し替えはできません。
6. 止まったとき：`TODO_ANSWER_STALE`（古い版か回収 ID）、`TODO_ANSWER_STATE`（状態の違い）、終了6（partial）、応答が分からないときは再送しません。`todo show`、`todo check`、`canonical status`、ファイルの実体と `effects` を確かめます。`TODO_CONFLICT_COPY` では、写しにしか答えがなくても完了が通る場合があります。両方の原文を保全して統合し、検査が通るまで反映と完了を止めます。

## 記録の形

- 場所：カタログの `todos/<作った年月（UTC）>/t-xxxx.json` に1件1つ（例 `todos/2026-11/t-7k3m.json`）。閉じても動かさず、消しません。サブタスクは親の記録の中に入ります。
- 契約：`specdock.todo/v1`。主な欄は `id`、`title`、`kind`、`status`（`open`、`snoozed`、`done`、`cancelled`）、`created_at`、`updated_at`、`origin {by, role}`、`body`、`options`、`recommendation`、`reply_to`、`effort`、`due`、`snooze_until`、`scopes {related, blocks}`、`links`、`tags`、`subtasks`、`resolution`、`history` です。全部の欄と型は[CLI参照](reference_cli.md)の「人のタスクの契約」にあります。
- 時刻は UTC の `YYYY-MM-DDTHH:MM:SSZ` です。知らない欄は誤りにせず、書き換えるときに残します。
- 手で編集しません。`spec-dock todo check` が、全部のファイルを Python の検査と（`cue` v0.17.1 以上があれば）`cue vet` で確かめます。2台で同じ記録を変えたときは `*.conflict-*` の写しが残るので、中身を元のファイルに統合してから写しを消します（`TODO_CONFLICT_COPY`）。

## 設定の3段

件数の目安と既定の期限は、後の段が勝つ3段です。`spec-dock todo settings` が、効いている値と出どころを示します。

| 段 | 置き場 | 例 |
|---|---|---|
| 初めの値 | SpecDock の中 | `parent_limit` 20、`subtask_limit` 30、`default_due` `4h` |
| 利用者の設定 | `$XDG_CONFIG_HOME/spec-dock/config.json`（なければ `~/.config/spec-dock/config.json`） | 下の見本 |
| リポジトリの設定 | カタログの `todos/settings.json` | 下の見本 |

```json
{ "schema": "specdock.config/v1", "todo": { "default_due": "8h", "parent_limit": 30 } }
```

```json
{ "schema": "specdock.todo-settings/v1", "default_due": "2h", "subtask_limit": 50 }
```

SpecDock は設定のファイルを作りません。壊れた段は丸ごと飛ばし、`TODO_SETTINGS_INVALID` を警告します。目安を超えても登録でき、`TODO_LIMIT_EXCEEDED` が警告されます。

## 集約

このPCの登録簿にある全リポジトリのタスクを、チェックアウトの外から1つに並べて読めます。

```sh
spec-dock todo list --all-repositories
spec-dock todo list --repository owner/name
spec-dock todo show owner/name/t-7k3m
```

- 並びは、今日まで・仕事が止まっている、今週、急がないの順で、リポジトリをまたいで1つです。
- 行ごとの `status` は `ok`、`unreadable`（カタログか `todos/` が読めない。次の1手は、そのリポジトリのmainのチェックアウトでの `spec-dock canonical link`）、`duplicate`（同じリポジトリの2つ目のクローン）です。読めない行があっても、ほかのリポジトリの分は返ります。
- 集まるのはこのPCの登録簿に載ったカタログだけです。`canonical link --no-schedule` でリンクしたカタログは入りません。
- `spec-dock dashboard summary` の `todos` に、そのリポジトリの開いている数、止めている数、期限切れの数が出ます。

`TODO_REPOSITORY_UNREADABLE` が出たら、一時切断や権限の問題を先に確認します。廃止済みで登録だけ残る場合は、一覧の該当行や `show` の案内にある `spec-dock canonical unregister --catalog PATH --state-root ROOT --dry-run` で対象と失う同期情報を確認します。[登録を外す前の注意](canonical.md#廃止した登録を外す)を読み、現役の登録は外さないでください。

## 外部の道具から読む

ダッシュボードやほかの道具は、`todos/` の JSON を読んで使えます。

- `specdock.todo/v1` の `schema` を確かめ、知らない版は読み飛ばします。知らない欄は無視し、書き戻す場合は残します。
- 派生の状態は読む側が決めます。延期中でも `snooze_until` を過ぎていれば開いたものとして扱い、`due` が今より前の開いたタスクは期限切れです。ファイルは書き換えません。
- 書くときは `spec-dock todo` のコマンドを使います。JSON を直接書くと、検査（`todo check`）と経緯（`history`）が崩れます。
- 衝突の写し（`*.conflict-*`）と、形の正しくない記録は、読み飛ばして警告にとどめます。
