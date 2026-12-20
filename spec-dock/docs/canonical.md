# canonical モードの使い方

canonical モードは、`spec-dock/workspace.json` の `schema_version` が 4 のリポジトリの形で、仕様の構造（作成、親子、依存、状態、題名、種類）を GitHub Issue に、中身を `spec-dock/canonical` ブランチに置き、コードのブランチには仕様を入れません。SpecDock 0.5.0 はこの形だけを扱い、`schema_version` が 3 のリポジトリ（仕様もコードと一緒にコミットする従来の形）では、どのコマンドも `CANONICAL_NOT_MIGRATED` で止まります。版3のリポジトリの移し方は[導入・移行・保全](migration.md)の「canonical モードへの移行」にあります（SpecDock 0.4.2 を入れ直し、版のタグ `v0.4.2` の移行の手順書で一度だけ移します）。

SpecDock 0.4.0 から、canonical モードで新しく作る Scope は CUE の Scope（`requirement.cue`、`design.cue`、`plan.cue`、`explanation.html`、`report.md`）です。書き方と検査は [CUE Authoring Guide](authoring/cue.md) にあります。

エージェントが守る規則は、配布するスキル（`.agents/skills/spec-dock/SKILL.md`）の「仕様の扱い」の節にあります。この文書は、利用者が用意と困ったときの扱いを知るためのものです。人のタスク（`spec-dock todo`）の使い方は[人のタスクの使い方](todo.md)にあります。

## モードと置き場

- 仕様は、どのチェックアウトからも `spec-dock/initiatives/` に見えます。これはシンボリックリンクで、先はそのクローンのカタログ（mainのチェックアウトの `spec-dock/.canonical`。`spec-dock/canonical` ブランチのworktree）です。普通のファイルとして読み書きします。
- Scope のディレクトリは、種類と親を問わず `spec-dock/initiatives/<区切り>/<ID>/` に平らに並びます。入れ子にしません。
  - ID は `<種類>-<番号5桁>`（`init-00423`、`epic-00424`、`iss-00454`）。5桁を超えた番号はそのまま（`iss-100454`）。
  - `<区切り>` は番号の千ごとの範囲で、`<下端>-<上端>` を ID の番号と同じ幅で0埋めします（1〜999 は `00000-00999`、1000 は `01000-01999`、100000 は `100000-100999`）。例：`spec-dock/initiatives/00000-00999/iss-00454/`、`spec-dock/initiatives/02000-02999/iss-02114/`。区切りは番号だけで決まり、親や種類を変えても動きません。
  - 保証レベルの指定が必須です。`scope create` と `scope import github` には `--assurance <light|standard|strict|critical>` と `--assurance-reason <理由>` を付けます。新しい Scope は `spec-dock/templates/cue/<種類>/` から、`requirement.cue`、`design.cue`、`plan.cue`、`explanation.html`、`report.md` の一式で作られ、指定は `requirement.cue` の `assurance` だけに書かれます。
  - slug はありません（`scope create` と `scope import github` に `--slug` の引数はありません）。`scope import github` の `--title` は受け付けますが使わず、GitHub の題名で進めます（違えば警告 `CANONICAL_TITLE_IGNORED`）。
  - コマンドの入力は0埋めしなくてよい（`iss-454` は `iss-00454`）。表示と出力は0埋めの形です。
- カタログには Scope のほかに、人のタスクの記録 `todos/<YYYY-MM>/t-xxxx.json` と設定 `todos/settings.json` があります（最初の `spec-dock todo add` が作る）。`todos/` は Scope のディレクトリでも置き場の誤りでもなく、`scope list`、`scope check`、`workspace validate`、`work finish` の検査は Scope のディレクトリだけを読みます。保存と同期は Scope の仕様と同じです。使い方は[人のタスクの使い方](todo.md)です。
- 題名は GitHub の題名が正本です。日本語を含むどの言語でもよく、空でなく、制御文字を含まず、256文字以下です。題名を変えても、ID、ディレクトリ名、ブランチ名は変わりません。
- 親子と依存は GitHub だけにあり、ディレクトリの位置には表れません。場所、親、子、依存は `spec-dock scope show <ID> --json`（`path`、`parent_id` など）で確かめます。
- `spec-dock scope move <ID> --parent <親>` は GitHub の親だけを付け替えます。ディレクトリは動きません。
- `work start` の既定のブランチ名は `<ID>`（例 `iss-00454`）です。移行前に作った `<ID>-<名前>` のブランチも `--branch` で使えます。
- GitHub で種類のラベルを付け替えると、ID が変わるため `SCOPE_KIND_CHANGED` になり、書くコマンドと `work start`、`branch` が止まります（下の「エラーと次の1手」）。

## 用意と状態

```sh
spec-dock canonical link            # このクローンのカタログを探すか作り、このチェックアウトにリンクを置き、定期の同期に登録する
spec-dock canonical status          # カタログ、リンク、読み書き、ツールの設定、同期、未保存と保留を示す（GitHub に問い合わせない）
spec-dock canonical status --structure   # 上に加えて、Scope のディレクトリと GitHub の対応の異常を確かめる
```

- `canonical link` はクローンごとに1回で足ります。何度実行しても同じ結果です。`spec-dock worktree create` と `spec-dock work start` で作ったworktreeには、自動でリンクを置きます。`git worktree add` で作ったworktreeと新しいクローンでは、`canonical link` を1回実行します。
- `canonical link` が書くもの：カタログのworktree（lock 付き）、`.git/info/exclude` の無視の3行、`.git/config` の取得の対象（`git remote set-branches --add origin spec-dock/canonical`）、手元のブランチ `spec-dock/canonical` の付け替え（`update-ref`）、リンク、状態の置き場の登録簿と基準、定期の実行（macOS は launchd、systemd の Linux はユーザーのタイマー、ほかは常駐のプロセス）。
- `canonical link --no-schedule` は、登録簿に載せず、定期の実行も作りません（予行演習で使う）。基準は記録します。登録済みのカタログに `--no-schedule` を付けても登録は外れません。外すのは `canonical remove` です。
- macOS では一時の `HOME` に変えても、同じ利用者の launchd ジョブを操作できます。再現には隔離したクローンと `canonical link --no-schedule` を使い、サービス管理コマンドは記録用の偽物に差し替えてください。pytest の外でも実ジョブの操作は避けてください。
- `LAUNCHD_CONTEXT_MISMATCH`（終了3）が出たら、OS に登録された本人の HOME、通常の `~/Library/LaunchAgents` とその plist、既定の `~/.local/state/spec-dock` に戻してやり直してください。独自の `XDG_STATE_HOME` は、そのジョブの plist に同じ状態の置き場が記録済みの場合だけ使えます。
- `canonical status` の項目：`catalog`、`link`、`exclude`、`access`、`tools`、`sync`、`changes`、`format`、`git`、`snapshot`、`structure`。問題ごとに `next_step` を示します。読むだけなので、問題があっても終了コード0です。
- `structure` の形は `{status: ok / problem / unavailable, next_step, snapshot, anomalies: [{code, severity, message, details}]}` です（最初の版の `misplaced` は `anomalies` に置き換わりました）。`--structure` を付けたときだけ埋まります（`SCOPE_DIRECTORY_MISSING`、`SCOPE_ISSUE_MISSING`、`SCOPE_KIND_CHANGED`、`SCOPE_DIRECTORY_MISPLACED`）。
- 取り外しは `spec-dock canonical remove --yes`（このクローンのリンク、カタログ、除外、登録を外す。未保存か未pushがあれば止まる。ブランチは消さない）。破壊的な操作なので、対象と結果を明示して指示します。

## ツールの設定

作業用のworktreeで動く Claude Code、Codex、Antigravity は、作業ディレクトリの外にあるカタログに書くために、ツールごとに1行の設定が要ります。利用者が1回だけ手で足します。SpecDock は、`installation init` と `installation update` を含めて、ツールの設定のファイルを書き換えません。`<カタログ>` は、そのクローンのカタログの絶対パス（`<mainのチェックアウト>/spec-dock/.canonical`）で、`canonical status` の `tools` が、そのクローンでの正確な1行を示します。

- **Claude Code**：ユーザーの設定 `~/.claude/settings.json`（環境変数 `CLAUDE_CONFIG_DIR` があれば `$CLAUDE_CONFIG_DIR/settings.json`）の `permissions.additionalDirectories` に加えます。

  ```json
  { "permissions": { "additionalDirectories": ["<カタログ>"] } }
  ```

- **Codex**：`~/.codex/config.toml` の `[sandbox_workspace_write]` の `writable_roots` に加えます。

  ```toml
  [sandbox_workspace_write]
  writable_roots = ["<カタログ>"]
  ```

- **Antigravity**（`agy`）：ユーザーの設定 `~/.gemini/antigravity-cli/settings.json` の `permissions.allow` に、カタログの読み書きの2つの規則を加えます。すでに `permissions.allow` があれば、置き換えずに加えます。`permissions.deny` と `permissions.ask` の規則は `allow` より優先するので、カタログ（かその親）を指す `read_file` と `write_file` を、そこに置きません（置いてあると、`canonical status` は判定できないとして `CANONICAL_TOOL_SETTING_UNKNOWN` を示します。`deny`・`ask` に `read_file(*)` のような `*` を含む規則、絶対のパスでない規則、対象が空か括弧のない規則（`read_file()`、`write_file`）があるときも、カタログを覆うかを確かめられないので、同じく判定できないとします）。

  ```json
  { "permissions": { "allow": ["read_file(<カタログ>)", "write_file(<カタログ>)"] } }
  ```

- カタログはクローンごとにあるので、移行したリポジトリが5つなら5つ並べます。どれも配列なので1行に並べられます。

  ```json
  { "permissions": { "additionalDirectories": ["/path/to/spec-dock/spec-dock/.canonical", "/path/to/taikyohiyou_project/spec-dock/.canonical", "/path/to/housing-lifecycle/spec-dock/.canonical", "/path/to/input-devices/spec-dock/.canonical", "/path/to/company-os/spec-dock/.canonical"] } }
  ```

  ```toml
  [sandbox_workspace_write]
  writable_roots = ["/path/to/spec-dock/spec-dock/.canonical", "/path/to/taikyohiyou_project/spec-dock/.canonical", "/path/to/housing-lifecycle/spec-dock/.canonical", "/path/to/input-devices/spec-dock/.canonical", "/path/to/company-os/spec-dock/.canonical"]
  ```

  ```json
  { "permissions": { "allow": ["read_file(/path/to/spec-dock/spec-dock/.canonical)", "write_file(/path/to/spec-dock/spec-dock/.canonical)", "read_file(/path/to/company-os/spec-dock/.canonical)", "write_file(/path/to/company-os/spec-dock/.canonical)"] } }
  ```

- 足さないと：Claude Code は作業ディレクトリの外のファイルの読み書きの許可を求めるか拒みます（「outside the allowed working directories」などの文言）。Codex のサンドボックスでは書き込みが `Operation not permitted` で拒まれます。Antigravity は、ファイルの道具が許可を求めるか拒み（`agy -p` の print のモードでは、問えずに自動で拒みます）、端末からの書き込みも `Operation not permitted` で拒まれます（Antigravity の端末は、既定で作業ディレクトリの外に書けません）。どれも、エージェントは自分で設定を変えず、`canonical status` の1行を利用者に伝えます。
- 要らない場合：mainのチェックアウトの中で動くセッション（カタログが作業ディレクトリの中にある）。
- Antigravity のその回だけの方法：`agy --add-dir <カタログ>` で起動しても読み書きできます。保存されず、SpecDock からは見えないので、`canonical status` は警告を出したままです。`allowNonWorkspaceAccess` は、ほかの設定（`agentMode` や `ask` の規則など）によっては書き込みが許可を求めて止まり、作業ディレクトリの外のすべてに及ぶので使いません。カタログが信頼したフォルダー（`trustedWorkspaces`）の中にあっても、`allowNonWorkspaceAccess` が真でも、linked worktree からの書き込みには、この規則が要ります。
- Antigravity は、`agy` 1.5.12（2026-11-20）で、規則をその回だけの `--settings` で与えて確かめました。保存の場所と規則の形は、Antigravity の公式の設定のスキーマ（`https://antigravity.google/schemas/v1/settings.json`）によります。作業ディレクトリの中の設定のファイルは効きませんでした。設定の場所と規則の書き方は版で変わりうるので、版を上げたら、作業用のworktreeの Antigravity で、カタログのファイルを読み書きできるかを確かめます。
- 書けない場合：Claude Code の隔離セッション（`--worktree`）は、設定を足しても書けません。仕様を読むだけにします。
- 確かめ方：作業用のworktreeで `spec-dock canonical status` を実行し、`tools` の `status` が `ok` で、警告 `CANONICAL_TOOL_SETTING_MISSING` がないこと。Claude Code の設定は、ユーザーの設定、`<チェックアウト>/.claude/settings.json`、`<チェックアウト>/.claude/settings.local.json` を読むだけ読んで判定します（Claude Code の中の判定は SpecDock から見えないので、判定できないときは `CANONICAL_TOOL_SETTING_UNKNOWN`）。Codex は環境変数 `CODEX_SANDBOX` があるときに、書けるかを確かめます。Antigravity は、ユーザーの設定のファイルを読むだけ読んで判定し、環境変数 `ANTIGRAVITY_AGENT`（Antigravity の端末で動くコマンドに渡る）があるときに警告を出します（`ANTIGRAVITY_AGENT` がなければ、`tools.antigravity` に判定を示すだけです）。Claude Code の警告は、Claude Code の中かどうかによらず作業用のworktreeで出るので、Claude Code を使わず Antigravity だけを使うときは、`tools.antigravity.configured` が真で、`details.tool` が `antigravity` の警告がないことで確かめます。

## 保存と同期

- 保存（カタログのコミット）、取り込み、push は、定期の実行が60秒ごとに自動で行います。最後の変更から30秒たったファイルを保存するので、1〜2分のうちに別のクローンから見えます。同じPCのほかのworktreeからは、保存の前にも見えます。
- 仕様を Git で扱いません（`git add`、`commit`、`stash`、`reset`、`checkout`、`clean`）。カタログ（`spec-dock/.canonical`）でも手で Git を使いません。手で行ったコミットは削除の保留の規則を通らず、毎周期の `git reset` は手でステージした内容を捨てます。
- 2台で同じファイルを変えたときは、先に保存された版が元の名前に、もう一方が `<名前>.conflict-<PC名>-<時刻>.<拡張子>` に残ります。中身を元のファイルに統合してから、別名のファイルを消します。
- OS が作る不要なファイル（`.DS_Store`、`._*`、`Icon\r`、`Thumbs.db`、`ehthumbs.db`、`ehthumbs_vista.db`、`desktop.ini`、`.directory`。名前で見分け、大文字と小文字は問わない）は、カタログに置かれても保存しません。未保存にも数えないので、`work finish` の保存の確かめも止めません。前の版が保存してしまったものは `spec-dock canonical status` の `changes.junk_files` に出ます。カタログから消すと、次の周期が削除を保存します（大量の削除の保留には数えません）。保存しないファイルが残ったカタログは、`canonical remove` が `CANONICAL_IGNORED_FILES_PRESENT` で止まるので、消すか移してから実行し直します。
- 保留：秘密情報らしい中身、大きすぎるファイル、大量の削除（20件を超えるなど）は保存せずに止めます。`spec-dock canonical status` の `changes.holds` で確かめ、保存してよければ `spec-dock canonical accept <パス>`（削除は `--deletions`）、戻すなら `spec-dock canonical restore [<パス>]` を実行します。中身を直せば次の周期で保存されます。
- `spec-dock work finish` は、対象と子孫の `<区切り>/<ID>/` の未保存の変更を束にして、定期の実行にすぐの周期を頼み、保存と push が確かめられるまで最大180秒待ってから Issue を閉じます。確かめられなければ閉じずに `CANONICAL_SAVE_UNCONFIRMED` で止まります。保留があれば `CANONICAL_SAVE_HELD` で止まります。
- `work start` が警告 `SCOPE_IN_PROGRESS` を返したら、別のPCで作業中でないかを利用者に確かめます。古い印なら、そのPCで `spec-dock work finish` するか、GitHub で `spec-dock:in-progress` のラベルを外します。

## 同期が止まったとき

`spec-dock canonical status` の `sync.paused` に理由が出ます。GitHub の `spec-dock/canonical` が強制 push で書き換えられたか消されたときは、取り込まずに一時停止します（手元の編集を失わないため）。利用者が扱いを決めてから再開します。

| 理由 | 意味 | 再開 |
|---|---|---|
| `remote_rewritten` | GitHub の履歴が、手元の履歴を含まない形に書き換えられた | GitHub の今の履歴を正とするなら `spec-dock canonical resume --adopt-remote`。手元の中身を、GitHub の履歴の上の1つのコミットに重ね直し、GitHub が消した古い履歴は送りません |
| `merge_failed` | 統合が Git の失敗で止まった | `spec-dock canonical resume --adopt-remote`。重ね直しで保留（秘密情報など）に当たると止まったままになるので、保留を解いてから、もう一度 `resume --adopt-remote` が要ることがあります |
| `remote_deleted` | GitHub の `spec-dock/canonical` が消された | 手元から作り直すなら `spec-dock canonical resume --push-local`。ほかのPCがすでに作り直していれば `--adopt-remote` を案内します |

- `--adopt-remote` の重ね直しの途中（保留の修正を待っている間）に GitHub のブランチが消されたときは、`--push-local` を拒みます（手元の履歴には GitHub が消した履歴が残っているため）。別のPCかカタログで GitHub の状態を確かめ、戻っていれば `--adopt-remote` で再開します。手元から作り直すかは利用者が決めます。
- macOS のプライバシーの保護：外付けのボリュームのリポジトリでは、launchd のジョブが Python と git の読み書きを拒まれることがあります。`canonical status` に `CANONICAL_SYNC_NOT_CONFIRMED` が出たら、システム設定の「プライバシーとセキュリティ」で、示した Python と git にフルディスクアクセス（かリムーバブルボリュームへのアクセス）を許可し、もう一度 `canonical status` で確かめます。
- push の認証の失敗（`CANONICAL_PUSH_AUTH_FAILED`）：HTTPS なら `gh auth setup-git`。SSH は定期の実行にエージェントが渡らないことがあるので、HTTPS と `gh` の認証を使います。
- ログは `<状態の置き場>/canonical-sync.log` です（状態の置き場は `$XDG_STATE_HOME/spec-dock`、なければ `~/.local/state/spec-dock`）。

### 廃止した登録を外す

登録したメインのチェックアウト、宣言（`spec-dock/workspace.json`）、カタログのどれかが消えると、定期同期で `CANONICAL_NOT_LINKED`、タスクの集約で `TODO_REPOSITORY_UNREADABLE` が出ることがあります。まずマウントと権限を確認し、一時切断なら接続を戻します。現役なら `spec-dock canonical status` で確認し、必要に応じて `spec-dock canonical link` で直します。三者がそろう場合は登録だけを外せません。通常の撤去は `spec-dock canonical remove --dry-run` で確認します。

廃止したものだけ、リポジトリの外から登録簿の絶対パス表記に完全に合わせて予行します。`--state-root` は定期同期と同じ状態の置き場を指定し、既定と同じなら省けます。両パスは各1回だけ指定します。

```sh
spec-dock canonical unregister --catalog /old/repo/spec-dock/.canonical --dry-run --json
```

予行は登録簿（`registry_path`）、対象行（`entry`）、欠落箇所（`missing`）、状態フォルダと有無（`state_path`、`state_present`）、注意（`notice`）を示します。予約もバックアップもしません。必要なら同期を静止し、登録簿と対象の状態を自分で退避します。同時に手で変更したり、通常の撤去、単体同期、再リンクを行ったりしないでください。

登録1行とその同期状態の削除を決めたときだけ、同じ対象で `--dry-run` を外して `--yes` を付けます。エージェントが適用できるのは、依頼または承認済み計画に対象の登録パスと両方の削除が明記された場合だけです。`--yes` と `--dry-run` を併用すると予行です。残った仕様の自動同期は止まり、同期の基準、保留、エラーなどが消えます。ほかの登録や状態、定期ジョブ、残ったファイル、リンク、Git、構造のスナップショットは変わりません。

競合時は相手の終了後に予行からやり直します。途中で失敗したら自動で再試行せず、効果の順（登録、状態）と両方のパスを調べます。登録が残れば再予行し、消えていれば再登録の有無と残存状態を確認し、退避した上で個別に対処します。自動で元に戻りません。再利用するにはチェックアウトと宣言を復旧し、履歴と未保存の内容を確認して `spec-dock canonical link` で登録します。以前の基準や保留は戻りません。

## 実験のworktree

実験のworktreeは、共有のカタログや GitHub に影響させずに試すためのチェックアウトです。SpecDock は、そのリンクを張り直さず、そこから共有のカタログを読まず、そこから書きません。

- 印：チェックアウトのルートの下の `spec-dock/.agent/experiment.json` があれば（リンクでも、中身が壊れていても）、そのチェックアウトを実験とみなします。最小の中身は `{"experiment_id": "<名前>", "base": "<40桁のコミット>", "sidecar": "<絶対パス>"}` で、文字列の `experiment_id`、`base`、`sidecar` だけをエラーと `canonical status` に写します。ほかのキーは読みません。`spec-dock/.agent/work-target/` には置きません。
- 印は `spec-dock experiment create` が、実験のworktreeと sidecar の両方に書きます。手で置いた印にも下の保護は効きますが、記録がないので `experiment list`・`experiment show` には現れません。
- 実験の中で動くのは、`canonical status`、`workspace doctor`、`worktree list`、`worktree show` の4つだけです。どれも警告 `CANONICAL_EXPERIMENT_CHECKOUT` を足し、`spec-dock canonical link` を案内しません。`--project` で印のないチェックアウトを指したときは、この4つも拒みます。
- ほかのコマンドは（`--dry-run` でも）、何も変えずに `CANONICAL_EXPERIMENT_CHECKOUT`（終了コード3）で止まります。これはリンクの異常ではありません。受けたら、リンクを直さず、SpecDock の書込を試さず、実験の統括に返す（統括は普通のチェックアウトから扱います）。
- `help` が示す一般の復旧の手順（`spec-dock canonical link` を含むもの）は、実験の中では従いません。`help` は実験かどうかを見ずに同じ説明を返します。
- 普通のチェックアウトから、印のあるworktreeを `worktree remove` や `worktree bootstrap` の対象にすると、`--yes`、`--discard-ignored`、`--unlock`、`--dry-run` を付けても、何も変えずに `CANONICAL_EXPERIMENT_PROTECTED`（終了コード3）で止まります。実験のworktreeは `worktree remove` では消さず、統括が実験の手順で片付けます。
- 別のチェックアウトで実行した `canonical link`、`worktree create`、`work start` は、今までどおり実験のリンクに触れません。

### 5つのコマンド

統括が、同じcloneの普通のチェックアウトから使います。実験の中では、どれも `CANONICAL_EXPERIMENT_CHECKOUT` で止まります。どれも GitHub に接続しません（`--offline` の有無で変わりません）。正本、製品の既存のブランチ、同期の登録簿、選択の記録を変えません。

- `spec-dock experiment create ID ISSUE --path W --base BASE [--yes]`：ID は `exp-` で始まる英小文字・数字・ハイフン、W は新しく作る絶対パス、BASE は今の `spec-dock/canonical` の HEAD と同じ完全なコミットです。保存済みの構造から Issue の祖先を引き、BASE の木から対象と祖先の通常ファイルを、W の中の remote のない独立した Git（sidecar、`W/spec-dock/.agent/experiment-spec`）に写して初期コミットし、`W/spec-dock/initiatives` をそこへのリンクにします。正本の未コミットの変更は入らず、symlink は写しません。製品は W に detached で展開します。
- `spec-dock experiment list`、`spec-dock experiment show ID`：記録から一覧と1件を示します。状態（`ready`、`missing`、`invalid`、`creating`、`removing`）と、編集の状態（`committed`、`staged`、`unstaged`、`untracked`、`ignored`）を分けて返します。`ready` のほかは編集してはいけません。
- `spec-dock experiment diff ID`：初期コミットから今のファイルまでの版1のパッチ（JSON の操作の列）を返します。初期の木の複製に当てると今の内容になります。
- `spec-dock experiment remove ID --path W [--save | --discard] [--yes]`：照合できた1つの実験の W と sidecar だけを消します。編集がある（コミットだけの変更を含む）なら `--save` か `--discard` が要ります。製品に変更があれば `--discard` でも止まります。`--save` の計画と実行は、保全先を `saved_ref`（`base` が `git_common_dir`、`relative` が `spec-dock-experiments/v1/saved/<ID>`、`experiment_id` が ID）と `disposition`（`save`）で示します。表示すると秘匿で形の変わる場所では、`saved`・`identity`・効果の対象が `null` です。`null` を cwd や「保全なし」と読みません。

`--yes` がないとき、または `--dry-run` では、確かめて計画を示すだけです。`--yes` でも保護は外れません。何も変えずに止まれば、知らない ID は `EXPERIMENT_NOT_FOUND`（終了コード4）、不正・重複・不整合・保全が要る・競合は `EXPERIMENT_BLOCKED`（3）、I/O と Git の障害は `EXPERIMENT_IO_FAILED`（5）です。一部を変えてから止まれば、同じコードのまま `partial`（6）で、変えたものと残った場所を返します。

### 始める前

今は提案で止めます。iss-00718、iss-00715、iss-00719、iss-00716、iss-00717 の成果と、使う環境での実効の隔離を確かめた後に、実験の経路の有効化を別に決めます。それまでは、本稼働、使い捨ての環境、統括の手の作業のどれでも実験を始めません。下の手順は、有効化の後に、個々の実験の決定・委任と隔離の確認が別にそろったときだけの手順です。権限が分からないときは止めます。

1. 統括が、目的、仮説、変える範囲、保つ条件、評価の方法、予算、止める条件を依頼書に固定します（下の「提案と判断の記録」の `experiment request`）。七つがそろっても、実験の許可にはなりません。
2. 普通のチェックアウトで Base（`spec-dock/canonical` の HEAD）と保存済みの構造を確かめ、`experiment create` を `--yes` なしで計画してから `--yes` で作ります。`experiment show` で実パス、リンク、両方の印を照合します。実験の仕様を独立にレビューさせるときは、sidecar の中の実パスと sha256 を示します。
3. 本稼働で編集させてよいのは、実験のworktreeを cwd とする Codex の workspace-write だけです。実際の profile、書ける範囲、承認の経路、ネットワークと資格情報を調べ、同じ形の使い捨ての環境で、sidecar の編集とコミットができ、正本と別の実験を直接変えられず、GitHub を更新できないことを確かめます。自動の承認を含めて権限を上げられる、または実効の権限が分からないときは、本稼働の担当を起動せず、使い捨ての環境か統括の手の作業に限ります。昇格の要求が出なかったことは、強制の証明になりません。Claude Code と、実測していない Antigravity は本稼働に使いません。

### 実験の担当がしないこと

- 権限の昇格、正本への書込、`gh`・push・remote の追加、印やリンクの変更、SpecDock の書込、一般の復旧の手順（`spec-dock canonical link` など）、強制の掃除はしません。止まったら統括に返します。
- 権限の限界：SpecDock は担当を起動せず、その権限も強制しません。5つのコマンドは印と記録を照合するだけで、ホストの生の Git や OS の操作、悪意のある差し替えは止められません。隔離は、上の実行環境の確認が支えます。

### 終わったら

1. 統括が、正本の HEAD・状態・remote、登録簿、リンク、印、製品、ほかの実験、選択、GitHub の状態・ラベル・担当者・依存、sidecar に remote がないことを、始める前の値と照合します。予期しない差があれば、比較と削除を止めて調べます（この照合は統括が別に行います。5つのコマンドは通信しません）。
2. `experiment diff` を確かめます。採るかどうかと正本への取り込みは、下の「正本と比べて採る」（iss-00717）で決めます（自動では正本に入りません）。
3. 製品の変更は別に回収します。
4. `spec-dock experiment remove ID --path W --save` を `--yes` なしで計画し、消える範囲（W と sidecar）、処置（`disposition` が `save`）、保全先（`saved_ref`）を確かめます。編集があるのに `--save` も `--discard` も付けない計画は、何も変えずに `EXPERIMENT_BLOCKED`（3）で止まります。確かめたら、同じ指定に `--yes` を加えた `--save --yes`（`spec-dock experiment remove ID --path W --save --yes`）で保全して消します。
5. 保全先は、同じ clone の普通のチェックアウトで `git rev-parse --path-format=absolute --git-common-dir` が返す Git の管理ディレクトリ（C）の下の、`saved_ref` の `relative`（`C/spec-dock-experiments/v1/saved/<ID>/`）です。中身は記録の写し（`record.json`）、版1のパッチ（`patch.json`）、sidecar の一覧（`manifest.json`）、sidecar 全体の独立したコピー（`sidecar/`）です。案は `sidecar/` の Git から、または初期の木の複製に `patch.json` を当てて回収します。無視されたファイルも含むので公開しません。SpecDock は保全先を自動では消さず、push もしません。

### 正本と比べて採る

実験の案を正本に入れるかどうかは、統括が、同じcloneの普通のチェックアウトから2つのコマンドで決めます。実験の中では、どちらも `CANONICAL_EXPERIMENT_CHECKOUT`（終了コード3）で止まります。

- `spec-dock experiment compare ID [--offline]`：開始時の正本（Base）、今のローカルの正本の HEAD（Current）、実験の今の中身（`experiment diff` と同じ最終状態）を、対象 Issue と祖先の範囲でパスごとに比べます。各行は `unchanged`、`current_only`（正本だけが変えた）、`experiment_only`（実験だけが変えた）、`same_change`（両側で同じ変更）、`conflict`（両側で別の変更。追加同士や編集と削除も含む）のどれかと、採れるか（`eligible`）と理由です。採れるのは、実験だけが変えた対象 Issue 直下の `requirement.cue`、`design.cue`、`plan.cue` だけです。比べた結果を固定する `comparison_sha256` を返します。読むだけで、本文を出さず、通信も同期の依頼もしません。競合も比べた結果で、終了コードは0です。
- `spec-dock experiment adopt ID --decision D [--review R] [--yes]`：採否の記録 D で選んだ文書だけを Current に重ねた候補を、3文書まとめて `scope check` 相当で検査します。`--yes` がないとき、または `--dry-run` では計画だけを返します。計画には、選んだ文書（`selected`）、候補の3文書のパスと sha256（`candidate`）、Current から変わる受け入れ条件の要件 ID（`acceptance_changes`）、審査の鍵（`review_key`）、審査の状態（`review_state`）、実行できるか（`can_apply`）が入ります。`--offline` は計画だけで使えます。置き換えるのは、`review_key` に合う独立者の審査の記録 R を付けて `--yes` で実行したときだけです。

adopt を実行すると、排他の中で実験、正本、記録、候補、同期の前提をすべて照合し直し、選んだ文書だけを1つずつ置き換えて1つの変更の束（`changeset`）にし、排他を解いて通常の同期を待ちます（最大180秒）。束が保存され、push された正本の HEAD（`saved_head`）の中身が候補と同じで、検査がもう一度通ったときだけ成功です。選ばなかった文書、祖先、実験、sidecar、記録、製品、選択、GitHub の Issue は変えません。通常の同期なので、同じカタログのほかの未保存の編集も一緒に保存・共有されることがあります。

#### 前提

- 実験の編集を止め、対象の Issue の通常の編集も（ほかの PC を含めて）止めてもらいます。
- 統括は、信頼できる普通のチェックアウトから実行します。実験の担当には、正本、採否と審査の記録への書込の権限を渡しません。「始める前」で確かめた実効の権限の前提は、ここでも変わりません。
- D と R は、実験、正本、Git の管理の外に置いた、所有者だけが読み書きできる（`chmod 600`）、リンクでない1つのファイルで、絶対パスで渡します。SpecDock はこれらを読むだけで、正本にも記録にも写しません。統括が非公開に保管します。

#### 手順

1. 案を見る：`spec-dock experiment show ID` と `spec-dock experiment diff ID` で、記録と案を確かめます。
2. 正本を確かめる：`spec-dock canonical status` で同期が止まっていない・保留がないことを、`spec-dock scope show ISSUE --json` で保存済みの構造と場所を確かめます。必要なら GitHub の構造も確かめます。
3. 比べる：`spec-dock experiment compare ID --json` の行と `comparison_sha256` を記録します。`conflict` が1行でもあれば adopt は止まります。両方の変更を保ったまま、通常の仕様の変更として別に判断します（自動では統合しません）。
4. 採否を記録する：Base と実験で違う全てのパスについて、1回ずつ、採る（`adopt`）、採らない（`reject`）、保留（`defer`）と理由を書きます。`author` は案の作成者、`decider` は統括です（英小文字・数字・ハイフン、1〜64字）。時刻は UTC です。採るものがなければ記録だけを残して終わり、adopt は呼びません。

   ```json
   {
     "version": 1,
     "experiment_id": "exp-a",
     "issue": "iss-00123",
     "comparison_sha256": "<compare の値>",
     "author": "experimenter-1",
     "decider": "coordinator",
     "decided_at": "2026-12-15T00:00:00Z",
     "items": [
       {"path": "<compare の行の path>", "choice": "adopt", "reason": "<理由>"}
     ]
   }
   ```

5. 計画する：`spec-dock experiment adopt ID --decision D` で、`selected`、`candidate`、`acceptance_changes`、`review_key` を確かめます（`review_state` は `required`、`can_apply` は false）。
6. 独立に審査してもらう：統括は、候補の3文書の実物と `candidate` の sha256 を照合して、案の作成者でも統括でもない独立者に渡します。受け入れ条件が変わるときは、元の条件、実験のときの試験の結果、変えた理由も渡します。独立者は、`acceptance_changes` の全ての要件 ID について、変える必要と、元の狙いと同等以上の検証を保てる根拠を審査し、合格のときだけ記録 R を返します。条件が変わらなくても、`"conditions": []` と合格が要ります。

   ```json
   {
     "version": 1,
     "review_key": "<計画の値>",
     "reviewer": "reviewer-1",
     "reviewed_at": "2026-12-15T01:00:00Z",
     "verdict": "pass",
     "evidence": "<審査の原記録の参照>",
     "conditions": [
       {"id": "R-01", "reason": "<変える必要>", "original_result": "<元の試験の結果か、未実施の理由>", "assessment": "<同等以上と言える根拠>"}
     ]
   }
   ```

   SpecDock が確かめるのは、書式、`review_key`、3者の ID が別であること、判定、要件 ID の過不足までです。本人であること、理由の妥当さ、過去の失敗を隠していないことは、統括が依頼と戻りの経路と原記録で確かめます。
7. 審査を付けて計画し直す：`spec-dock experiment adopt ID --decision D --review R` で `review_state` が `passed`、`can_apply` が true になることを確かめます。
8. 実行する：`spec-dock experiment adopt ID --decision D --review R --yes --json`。成功すると `changeset` と `saved_head` が入ります。
9. 確かめる：`spec-dock scope check ISSUE` が通り、`saved_head` の正本の3文書が `candidate` の sha256 と同じことを確かめます。

確かめている間や審査の間に正本が進んだら（別の Scope の保存でも）、`comparison_sha256` が変わるので、手順3の比較からやり直します。審査の後で記録や候補を変えたときも、審査からやり直します。

#### 残す記録

統括は、D、R、検査の結果、各手順の終了時の JSON を対応づけて非公開に残します。採らないもの、保留にしたもの、比べるしかできないもの（説明資料、報告、祖先、Markdown など）も、理由と次の判断者を残します。

#### 止まったとき

- 何も変えずに止まれば、知らない ID は `EXPERIMENT_NOT_FOUND`（4）、古い比較値・`conflict`・未保存の変更・記録や審査や候補の検査の不合格・秘匿で値が変わるときは `EXPERIMENT_BLOCKED`（3）、I/O と Git の障害は `EXPERIMENT_IO_FAILED`（5）です。原因を直し、比較からやり直します。
- 秘匿で止まったときは、`experiment diff` や手の写しで迂回して取り込みません。
- 置き換えた後で止まれば `partial`（6）です。保存を確かめられなければ `CANONICAL_SAVE_UNCONFIRMED`、保留があれば `CANONICAL_SAVE_HELD`、保存版が候補と違えば `EXPERIMENT_BLOCKED` で、置き換えた文書、変更の束の名前、確かめた版を返します。同期が一部を既に共有していることがあります。機械的に再実行せず、正本を Git で巻き戻しません。`spec-dock canonical status`、変更の束、保存済みの値、競合のコピー（`*.conflict-*`）、実験を先に確かめてから、次の操作を決めます。

#### 片付け

採否を決めた後、または回収が要るときは、対象と実パスを非公開で確かめ、`spec-dock experiment remove ID --path W --save` を `--yes` なしで計画してから、別に `--yes` で実行します。これは実験の worktree と sidecar を消す操作です。adopt はどれも消さず、保全したものを入力にも成功の条件にもしません。保全したものの置き場と表示の案内は「終わったら」と `experiment remove` の説明に従います（iss-00747 で直します）。

### 提案と判断の記録

統括が、通常の依頼に添える実験の条件を提案の時に一つの版に固定し、試行ごとの判断を1行ずつ追記し、後から一つの参照で両方を読み返すための3つのコマンドです。同じcloneの普通のチェックアウトから使い、実験の中（実験のworktree と sidecar）では、どれも `CANONICAL_EXPERIMENT_CHECKOUT`（終了コード3）で止まります。

- `spec-dock experiment request ID --stdin [--yes]`：依頼の一版を固定します。実験をまだ作っていなくても固定でき、実験の予約も作成もしません。
- `spec-dock experiment record ID --stdin [--yes]`：最新の依頼の版に対する判断を一件、追記します。測定の判断（`"mode": "measurement"`）と停止の判断（`"mode": "stop"`）があります。
- `spec-dock experiment history ID`：その ID の全履歴を保存の順に返します。`spec-dock experiment history ID --ref H` は、行の sha256 が H の一件と、判断ならその依頼の行を先に返します。読むだけで、`--yes` は使えません。

入力は標準入力の EOF までの UTF-8 の JSON の object 一つです。端末からは受けず、質問もしません。`--yes` がないとき、または `--dry-run` では、同じ検査をして保存する予定の1行を示すだけです（`planned`）。どのコマンドも GitHub に接続せず、正本、製品、Git の ref と index、実験の記録と印、選択、同期の登録簿を変えません。履歴は製品の Git の管理ディレクトリの中の、この clone だけの非公開の記録で、clone を消すと失われます。

#### 許可にはならない

結果には必ず `"execution_authorized": false` が入ります。依頼を固定しても、判断を記録しても、`--yes` を付けても、許可の根拠（`authority_ref`）を書いても、実験は始まらず、許可を示す結果も返しません。今は提案で止めます（上の「始める前」）。iss-00718、iss-00715、iss-00719、iss-00716、iss-00717 の成果と、使う環境での実効の隔離を確かめた後に、実験の経路の有効化を別に決めます。有効化の後も、個々の実験には決定・委任と隔離の確認が別に要ります。権限が分からないときは止めます。実験の担当には、この履歴への書込の権限を渡しません。新しい3つのコマンドは、仕様の Git の操作、製品への取り込み、GitHub の操作、権限の拡張をしません。

#### 依頼の版を固定する

架空の通常の依頼（`brief` の `ref` と、その原ファイルの生のバイトの sha256）に添える例です。`code`（製品）と `base`（正本）は、`git:` に続く40桁か64桁の完全なコミット ID、または `sha256:` に続く、そのコミットの生の本文（`git cat-file commit` の出力の全バイト）の sha256 です。`worktree` は専用の worktree の正規の絶対パスです。

```json
{
  "version": 1,
  "experiment_id": "exp-bore-a",
  "revision": 1,
  "brief": {"ref": "briefs/2026-12-15-bore.md", "sha256": "29a8825bd242f14386ee528d76e0e8f1e38f3c8c4047d7b2d6df7493368a17d0"},
  "assignee": "experimenter-1",
  "issue": "iss-00123",
  "code": "git:1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b",
  "base": "git:0f1e2d3c4b5a69788796a5b4c3d2e1f00f1e2d3c",
  "worktree": "/srv/experiments/exp-bore-a",
  "authority_ref": "decisions/2026-12-15-bore.md#1",
  "terms": {
    "purpose": "次の版の穴の内径を決める",
    "hypothesis": {"prediction": "内径を0.2 mm広げると締め代が基準から20%以上減る", "refuted_if": "必須条件に合格した案の締め代が8.0 mmを超える"},
    "change": ["穴の内径"],
    "keep": ["外形寸法", "取付穴の位置"],
    "evaluation": {
      "metric": "締め代",
      "method": "同じ治具で3回測った中央値",
      "criterion": {"operator": "le", "value": "8.0", "unit": "mm"},
      "mandatory_checks": "外形寸法と取付穴の位置の検査に合格"
    },
    "budget": {"trials": 3, "seconds": 7200, "cost": 0, "cost_unit": "円"},
    "stop": ["必須条件の検査に一つでも落ちた", "予算のどれかに達した", "測定資料を保全できない"]
  },
  "check": {"by": "coordinator", "settled": true, "observable": true, "consistent": true}
}
```

`terms` の七つの欄です。

- **B1** `purpose`：結果によって決めること。
- **B2** `hypothesis`：予想（`prediction`）と、外れたと分かる観測（`refuted_if`）。反証の条件のない仮説は着手できません。
- **B3** `change`：変えてよい対象。
- **B4** `keep`：保つ対象と条件。`change` と同じもの（表記の揺れを含む）を両方に書けません。
- **B5** `evaluation`：測る対象、測り方、合否の線（`criterion`。`lt`・`le`・`eq`・`ge`・`gt`、十進の値、単位）、必須条件の検査。閾値だけで必須条件の検査を省きません。
- **B6** `budget`：試行の回数、秒、費用（最小単位の整数）と単位。追加の費用がゼロでも書きます。
- **B7** `stop`：止める条件。最初に一つでも成り立ったら止めます。

次の三つの不足が一つでもあれば、着手できません。

- 未確定：頭の項目や七欄の一つでも欠ける・空白だけ、または「未定」「未確定」「適宜」「TBD」「十分に小さい」のような値。
- 観測できない：反証できない仮説、実際に測れない線や測り方。
- 矛盾：同じ対象を変えると保つの両方に書く、予算と止める条件が食い違う、別名や包含で衝突する。

形の検査で拒むのは、欠け・空白・決まった語・重複などだけです。文の意味は統括が通常の依頼と七欄を通読して確かめ、全ての項目が確定し、観測でき、矛盾しないときだけ `check` の `settled`、`observable`、`consistent` を true にします。未解決なら true にせず固定しません。`--yes` でも検査は外れません。後で不足が分かったら、その版では着手も続行もしません。

条件を変えるときは、その版での判断を記録し切ってから止め、新しい版（`revision` を1つ増やす）を固定し直します。予算だけの変更も別の版にし、統括がもう一度確かめます。同じ版は上書きできず、以前の判断は以前の版に結び付いたまま残ります。次の版の予算には、従前の消費を引いた残りか、別に決めた新しい枠だけを書きます（予算は自動で延長しません）。実験を作る前に固定した提案と、後で `experiment create` した実験の条件が違えば、作った後の場所と基点で新しい版を固定します。登録済みの場所や基点を変えて試し直すときは、新しい ID にします。

#### 測る前の再照合

測るたびに、その前に次を照合します。違いがあれば測らずに止め、停止の判断を残すか、新しい版を固定し直します。

1. `spec-dock experiment history ID --json` の全件から、最新の依頼の版とその行の sha256 を特定します。
2. `spec-dock experiment show ID` と現物（worktree、sidecar、製品と正本の基点）に対して、固定した版の ID、Issue、worktree、`code`、`base`、担当、七欄、前提を全て照らします。
3. 測定の判断は、登録済みで `ready` の実験にだけ記録できます。登録と依頼が一致しない、`creating`・`removing`・`removed`、実体の不一致では拒まれます。

#### 測る順

一つの試行は、反証の条件を確かめ、同じ条件で基準値を測り、変えてよい範囲で最小の変更をし、同じ条件で実測し、合否の線と必須条件で判定する、の順に進めます。測定資料と成果は非公開で保全し、その所在と sha256 を記録に書きます。SpecDock は参照を開かないので、統括が別に保全・照合します。比べるのは必須条件に合格した案どうしを同じ条件で測ったものだけです。全ての案が失格、または同点なら勝者を作りません。

#### 判断を記録する

試行のたびに、判断を一件ずつ記録します。同じ試行に別の判断を追記できますが、同じ `decision_id` は二度記録できません（同じ内容の再送も拒みます）。訂正は、元の行の参照を `reason` に書いた新しい判断です。`revision` と `request_sha256` は最新の依頼の版とその行の sha256 に合わせます（例の値は、`experiment request --yes` の結果か `history` の行の `sha256` に置き換えます）。`spent` と `remaining` は、その版での累計と残りです。累計は前の判断より減らせず、上限を超えても実際の累計を残し、残りは0にします。

基準10 mm、20%以上減（8.0 mm以下）、必須条件に合格、の三つの結果の例です。支持（7 mm）：

```json
{
  "version": 1,
  "mode": "measurement",
  "experiment_id": "exp-bore-a",
  "revision": 1,
  "request_sha256": "6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b",
  "trial_id": "t1",
  "decision_id": "d-t1-1",
  "at": "2026-12-16T10:00:00+09:00",
  "decider": "coordinator",
  "stage": "判定",
  "decision": "仮説を支持する結果として記録",
  "reason": "必須条件に合格し、基準10 mmに対して7 mmで30%減",
  "evidence": {
    "artifact_ref": "exp-bore-a の案1",
    "artifact_version": "git:2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c",
    "measurement_ref": "measurements/bore-t1.csv",
    "measurement_sha256": "d4735e3a265e16eee03f59718b9b5d03019c07d8b6c51f90da3a666eec13ab35",
    "baseline_at": "2行目の締め代",
    "actual_at": "3行目の締め代"
  },
  "baseline": "10 mm",
  "actual": "7 mm",
  "validity": "valid",
  "result": "支持",
  "spent": {"trials": 1, "seconds": 1800, "cost": 0},
  "remaining": {"trials": 2, "seconds": 5400, "cost": 0},
  "next": "t2 を同じ治具で測る"
}
```

反証（9 mm）：

```json
{
  "version": 1,
  "mode": "measurement",
  "experiment_id": "exp-bore-a",
  "revision": 1,
  "request_sha256": "6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b",
  "trial_id": "t2",
  "decision_id": "d-t2-1",
  "at": "2026-12-16T11:00:00+09:00",
  "decider": "coordinator",
  "stage": "判定",
  "decision": "仮説を反証する結果として記録",
  "reason": "必須条件に合格し、基準10 mmに対して9 mmで10%減。8.0 mmを超える",
  "evidence": {
    "artifact_ref": "exp-bore-a の案2",
    "artifact_version": "git:3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d",
    "measurement_ref": "measurements/bore-t2.csv",
    "measurement_sha256": "4e07408562bedb8b60ce05c1decfe3ad16b72230967de01f640b7e4729b49fce",
    "baseline_at": "2行目の締め代",
    "actual_at": "3行目の締め代"
  },
  "baseline": "10 mm",
  "actual": "9 mm",
  "validity": "valid",
  "result": "反証",
  "spent": {"trials": 2, "seconds": 3600, "cost": 0},
  "remaining": {"trials": 1, "seconds": 3600, "cost": 0},
  "next": "t3 を同じ治具で測る"
}
```

判定不能（実測が欠けた）：

```json
{
  "version": 1,
  "mode": "measurement",
  "experiment_id": "exp-bore-a",
  "revision": 1,
  "request_sha256": "6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b",
  "trial_id": "t3",
  "decision_id": "d-t3-1",
  "at": "2026-12-16T12:00:00+09:00",
  "decider": "coordinator",
  "stage": "判定",
  "decision": "判定できない結果として記録",
  "reason": "治具の故障で実測が欠けた。欠測をゼロで埋めない",
  "evidence": {
    "artifact_ref": "exp-bore-a の案3",
    "artifact_version": "git:4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e",
    "measurement_ref": "measurements/bore-t3.csv",
    "measurement_sha256": "4b227777d4dd1fc61c6f884f48641d02b4d121d3fd328cb08b5531fcacdabf8a",
    "baseline_at": "2行目の締め代",
    "actual_at": "3行目の締め代（欠測）"
  },
  "baseline": "10 mm",
  "actual": null,
  "validity": "missing",
  "result": "判定不能",
  "spent": {"trials": 3, "seconds": 5400, "cost": 0},
  "remaining": {"trials": 0, "seconds": 1800, "cost": 0},
  "next": "回数の上限に達したので止め、統括が次の版を決める"
}
```

`validity` は、基準値と実測の両方があれば `valid` か `invalid`、どちらかが欠ければ `missing`（欠けた値は `null`）です。`missing` と `invalid`（分母がゼロなど無効な観測）は判定不能だけにでき、成功にしません。差が決まらなければ `valid` でも判定不能にできます。意味、必須条件、証拠の位置が実在することは、判断者が確かめて `reason` に根拠を残します。

#### 測れないまま止める

依頼を固定した後、着手の前に不足が分かった、成果が出る前に時間が切れた、隔離や実体の異常で照合できない、というときは停止の判断を残します。停止は、実験の登録がなくても、作成・削除の途中や削除の後でも、履歴にある依頼に結び付けられます。台帳や実験の実体は照合しないので、停止の行は未照合です。測定の結果や、実験との対応の証明に使いません。

```json
{
  "version": 1,
  "mode": "stop",
  "experiment_id": "exp-bore-a",
  "revision": 1,
  "request_sha256": "6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b",
  "trial_id": "before-trial",
  "decision_id": "d-stop-1",
  "at": "2026-12-16T09:00:00Z",
  "decider": "coordinator",
  "stage": "着手前",
  "decision": "停止",
  "reason": "治具の校正記録がなく、測り方が観測できないと分かった。成果と測定資料はない",
  "evidence": {
    "artifact_ref": null,
    "artifact_version": null,
    "measurement_ref": null,
    "measurement_sha256": null,
    "baseline_at": null,
    "actual_at": null,
    "stop_ref": {"ref": "notes/exp-bore-a-stop.md", "sha256": "ef2d127de37b942baad06145e54b0c619a1f22327b2ebbcfbec78f5564afe39d", "location": "1行目"}
  },
  "baseline": null,
  "actual": null,
  "validity": "unverified",
  "result": "判定不能",
  "spent": {"trials": 0, "seconds": 0, "cost": 0},
  "remaining": {"trials": 3, "seconds": 7200, "cost": 0},
  "next": "依頼を見直し、新しい版で固定し直すかを統括が決める"
}
```

- `decision` は「停止」、`result` は「判定不能」、`validity` は `unverified` だけです。
- `stop_ref` は必須です。中断の根拠の非公開の資料（時間切れの時計の記録、依頼の不足箇所、印の照合の失敗の診断など）の所在、原バイトの sha256、箇所を書きます。資料がないときも、統括が観測した事実だけのメモを保全して参照します。
- 試行の ID を予定していればそれを使い、まだなければ予約語の `before-trial` を使います（停止だけに使え、試行をしたことを表しません）。
- 成果の組（`artifact_ref`・`artifact_version`）と測定資料の組（残りの4つ）は、ないものを `null` にします。測定資料がなければ `baseline` と `actual` も `null` です。欠けた事情は `reason` に書きます。
- 消費が分からない軸（例：隔離の異常で秒が分からない）は、その軸の `spent` と `remaining` を対で `null` にし、理由を書きます。その後は直近の既知の値を累計の下限とし、消費を確かめるまで測定を再開せず、残りを予算に使いません。
- 測定の判断が拒まれたとき、自動で停止の判断に変えません。履歴そのものが信用できないときは停止も書けません。止めて資料を保全し、履歴を確かめてから記録します。

#### 日誌には参照だけ

正本はこの履歴の一か所です。統括の日誌には判断の内容を写さず、clone の識別（統括が決めたその clone を特定する名前や絶対パス）と、`spec-dock experiment history ID --ref H` の参照だけを書きます。H は `--yes` で保存した後の行の sha256 です（計画の値は保存前なので使いません）。同じ clone の別の普通のチェックアウトからも、同じ参照で、その一行と当時の依頼の版を読み返せます。判断を使う前に、その版と前提、証拠を照らします。実験の担当は証拠だけを統括に返し、記録は統括が書きます。実験の外の方法（どの手順を選ぶかなど）の判断は、通常の依頼書と仕様に残します。採否と独立の審査は上の「正本と比べて採る」（iss-00717）の別の手続きで、試行の判断の行から自動では採用しません。

#### 止まったときと削除の後

- 何も変えずに止まれば `failed` で、`effects` は空です。引数の誤りは2、知らない ID（登録のない測定、履歴のない判断、履歴のない `history`、ない `--ref`）は `EXPERIMENT_NOT_FOUND`（4）、入力の不備、版・登録の不一致、未完了・`removed`、危険な置き方、破損、秘匿で値が変わる、排他の競合は `EXPERIMENT_BLOCKED`（3）、I/O と Git の障害は `EXPERIMENT_IO_FAILED`（5）です。エラーは入力の本文を出さず、項目の名前と理由、照合の手順を示します。
- 公開の後で止まれば、同じコードのまま `partial`（6）で、確かめられた変更は `succeeded`、確かめられないものは `unknown` です。応答がなかったときも含め、自動で再送しません。`spec-dock experiment history ID` で直前の版、判断の ID、行の sha256 を突き合わせてから次を決めます。残った一時ファイルを採用せず、履歴を手で直さず、空の履歴で作り直しません。
- `experiment remove` で実験を消しても、履歴は消えず、同じ参照で読めます。`history` は過去に入力された値として返し、今の実験と一致するとは言いません。削除の後は測定の判断を記録できず、停止の判断だけを残せます。行の改変や欠落で照合できなければ、正しい履歴として返しません。以前の参照があれば、末尾が失われたことも分かります。ファイル全体の消失や末尾ごとの切り詰めは履歴だけでは分からないので、日誌の参照と照らします。参照が失われても初版を入れ直さず、保全して調べます。

### 消える条件

- `git clean -ffdx`、`git worktree remove --force`、worktree のディレクトリを消すことは、印と、sidecar の仕様・履歴・無視されたメモを消します（`git clean -nffdx` で候補に入ることを確かめられます）。保全しないで掃除しません。
- `--discard` は、sidecar の案・履歴・無視されたファイルを捨てる明示の指定です。
- 保全先も、clone ごと消せば失われます。

### 止まったときの回収

作成や削除の途中で止まったとき（`partial`、`creating`・`removing` のまま、`missing`・`invalid`）、SpecDock は自動で消したり続けたりしません。

1. 実験の編集を止めます。
2. 統括が、`experiment show` の記録、`git worktree list`、両方の印、保全先を突き合わせます。
3. 残った W と sidecar を別の媒体にコピーし、保全を確かめます。途中の保全先は上書きせず退避します。
4. 記録を手で `ready` にしません。リンクを直さず、`git clean` や `worktree remove` で消しません。
5. 作り直すときは、別のIDと新しい場所で作ります。孤立した Git の管理情報の修復は、個別に判断します。

途中で止まった `experiment` のエラーは、ID と段階（`stage`）、分かれば `saved_ref` を詳細に示します。`--save` の途中で止まった実験は、保全に失敗すれば `ready`、`removing` を書いた後なら `removing` のままで、どちらも W は消しません。削除を始めた後で止まったときは、W が残ったとは限りません。`--yes` で続けず、上の手順で統括が突き合わせます。

#### 旧表示からの回収

`saved_ref` を示さない古い版の出力しかないとき（旧版で削除済みの ID を含む）は、表示された絶対パスをそのまま使いません。

1. 実行した製品の clone の普通のチェックアウトで `git rev-parse --path-format=absolute --git-common-dir` を実行し、C を確かめます（C は公開しません）。
2. ID について、C の下の `spec-dock-experiments/v1/records/<ID>.json` の `saved` の原値が `C/spec-dock-experiments/v1/saved/<ID>` と一致することを確かめます。
3. その保全先の `record.json` の ID・Base・`initial`、`manifest.json`、`patch.json`、`sidecar/` のコピーを照合してから、案を回収します。
4. 別の clone、リンク、不一致、不明、途中のときは、自動で当てたり消し直したりせず、統括が退避して調べます。記録の原値や無視されたファイルは共有しません。

## Linux とコンテナ

- `canonical link` と定期の同期には Git 2.38 以上が要ります（`merge-tree --write-tree`）。Ubuntu 22.04 の標準の Git（2.34）では足りず、`CANONICAL_GIT_TOO_OLD` で止まります。新しい Git を入れてから、もう一度 `spec-dock canonical link` を実行します（登録簿の git を入れ替えるため）。
- systemd の動く Linux では、ユーザーのタイマー（`~/.config/systemd/user/`）で同期します。ログアウトの後も動かすには linger が要ります。`canonical status` に `CANONICAL_LINGER_DISABLED` が出たら `loginctl enable-linger <ユーザー>` を実行します（管理者の権限が要ることがあります）。
- systemd のない Linux（Docker などのコンテナ）では、SpecDock の常駐のプロセス（`spec-dock canonical sync --registered --loop`）が同期します。`canonical link` が起動します。コンテナを起動し直すと止まるので、`canonical link` が示す起動し直しの1行を、devcontainer の `postStartCommand` か起動のスクリプトに足します（足さなくても、次の `spec-dock canonical link` で動き直します）。
- コンテナでは、リポジトリをコンテナの中でクローンして `canonical link` します。ホストのチェックアウトをマウントしたコンテナでは、Git の記録がホストのパスを指すので、`canonical link` は `repair` も `prune` もせずに `CANONICAL_FOREIGN_CHECKOUT` で止まります（ホストの記録を壊さないため）。保存と同期はホストで行われ、コンテナでは仕様のファイルを読み書きするだけにします。

## 構造のスナップショット

- SpecDock は、GitHub の構造（Scope の Issue の番号、種類、題名、状態、ラベル、担当者、親子、依存）を、リポジトリごとに一括で読んで `<状態の置き場>/github/<host>/<owner>/<repo>/snapshot.json` に持ち、表示に使い回します（書けない環境ではメモリーの上だけ）。変わったかの確かめは条件付きの要求（304）なので、GitHub の主のレート制限を消費しません。
- 新しさ：題名や状態などの変化は、定期の同期の確かめで1〜2分のうちに表示に出ます。親子と依存だけの変更は、Issue の更新の時刻が変わらないことがあるので、最大30分（全体の取り直しの間隔）かかります。SpecDock のコマンドで書いた変更は、次の表示にすぐ出ます。書くコマンドは、書く前に GitHub で確かめ直します。
- 急ぐとき：`spec-dock workspace sync --source github` か `spec-dock dependency check <ID> --source github` で、確かめを待たずに全体を取り直します。
- `dependency check` と `workspace sync` の `--source`：引数なしはスナップショットで判定し、`--source github` は全体を取り直してから判定します（`--source` が受け付けるのは `github` だけです）。
- `--offline` を付けた読むコマンドは、GitHub に何も送らず、保存したスナップショットを古いもの（警告 `GITHUB_SNAPSHOT_STALE`）として示します。`--source github --offline` は止まります。`canonical sync` と `canonical resume` は `--offline` を受け付けません。
- GitHub につながらないとき、読むコマンドは古いスナップショットで示し、`GITHUB_SNAPSHOT_STALE` を警告に入れます。書くコマンドは書く前に止まります。

構造の図の「依存が循環しています」は、リポジトリ全体のエラーです。`spec-dock workspace sync --source github --json` の `data.findings` を見ます。`details.edges` で `kind` が `dependency` の辺の `declared_by`（宣言元）と `to`（前提）を確かめ、不要な宣言だけを `spec-dock dependency remove` で外します。取り直して `spec-dock workspace validate` で確かめます。[依存の循環を調べて解消する](reference_cli.md#依存の循環を調べて解消する)に例があります。

## 制約

- mainのチェックアウトが sparse-checkout だと、カタログがその設定を引き継ぎ、仕様が見えないことがあります。カタログでは sparse-checkout を使わないでください。
- カタログに対する Git の呼び出しは、フックと署名を外し、`GIT_ASKPASS` を通しません。askpass で HTTPS の認証をしている端末（VS Code の中など）では、push と fetch が失敗しえます。`gh auth setup-git` の認証を使います。
- 予行演習や試しでは、環境変数 `XDG_STATE_HOME` を必ず一時ディレクトリにします。`--no-schedule` でも基準を状態の置き場に書くためです。`canonical sync` を直接呼ぶときは `--state-root` も一時ディレクトリで渡します。
- `spec-dock worktree remove` は、SpecDock が置いたリンク `spec-dock/initiatives` だけが無視されたファイルなら、`--discard-ignored` なしで消します（リンクを消すだけで、カタログの中身は消えません）。カタログのworktreeを対象にすると `CANONICAL_CATALOG_PROTECTED` で止まります。
- リンクを手で消すときは `rm spec-dock/initiatives`（末尾に `/` を付けない）。mainのチェックアウトで `git clean -ff` を使いません（カタログのworktreeを消すため）。
- Scope の `.workbench` は、どのworktreeからも同じカタログのものが見えるので、worktree の間で写す必要はありません（0.5.0 で `workbench copy` を外しました）。
- CI では `canonical check` を使います（0.5.0 で `workspace validate --ci` を外しました）。

## 既定のブランチの検査

- `spec-dock canonical check [--commit REV]` は、コードのツリーのコミットに仕様のパス、`.canonical` の下のパス、`.meta.json` がなく、版4の宣言、配布資産、無視の3行、版のファイルがそろうかを確かめます。ネットワークと GitHub のトークンなしで動き、問題はパスと次の1手付きで終了コード7です。
- ワークフローの見本は `spec-dock/docs/ci/spec-dock-check.yml` です。`spec-dock/system/spec-dock-version` の版のタグ（`v0.5.0` など）の SpecDock を入れて `canonical check` を実行します。版のタグは 0.3.0 から作るので、見本は 0.3.0 以降の配布資産で使います（0.2.4 の版のファイルのままでは入れる段階で失敗します）。
- 版のずれは、検査するコミットの版印が既知の旧版だけなら `SPEC_DOCK_VERSION_MISMATCH` の警告で終了コード0、配布資産の違反（`STATIC_ASSET_INVALID` など）は `CANONICAL_CHECK_FAILED` で終了コード7です。見るのはコミットだけで、未コミットの差は結果を変えません。見本は版印のタグの本体で検査するので、共有の最新版との差は検査しません。タグがなければ検査の前の導入の失敗（未検査）、タグの内容が版と対応しなければ保留とし、どちらも切替の合格にはしません（[導入・移行・保全](migration.md#static資産の更新削除)）。
- 検査は PR をきっかけに動き、結果を PR に表示します。人は通過を確かめてからマージします。

## CI の費用と、見本の合わせ方

- 見本は、PR と既定のブランチへの push のたびに、ホストの runner（`ubuntu-latest`）で動きます。ホストの runner は動いた時間に費用がかかるので、頻繁に push するリポジトリでは費用が増えます。
- 見本は出発点です。リポジトリの決まりに合わせて、起動の条件（`on`）と `runs-on` を変えてかまいません。たとえば、手動の起動だけ（`on` を `workflow_dispatch` だけ）にする、自前の runner のラベルに `runs-on` を替える、CI を置かない、のどれでもかまいません。`canonical check` の動きと結果は、起動のしかたに関わりません。
- CI を手動の起動だけにする、または置かないときは、push の前の hook で同じ検査を回すと、既定のブランチへ入る前に気づけます。たとえば `.githooks/pre-push` に `spec-dock canonical check --json` を書き、`git config core.hooksPath .githooks` で有効にします。終了コードが 0 でなければ push は止まります。

## エラーと次の1手

どのエラーも、JSON の `recovery`（警告は `details.next_step`）に次の1手を入れます。終了コードの「警告」は、結果の状態を変えずに `warnings` に出るものです。

| コード | 終了コード | 次の1手 |
|---|---|---|
| `CANONICAL_NOT_MIGRATED` | 3 | 宣言が版3のリポジトリです（`canonical link` では、GitHub に canonical がなく既定のブランチに仕様があるときも）。SpecDock 0.4.2 を入れ直し、版のタグ `v0.4.2` の `scripts/migrate-to-canonical/README.md` に従って移す（手順書の 0.3.0 は 0.4.2 と読み替える。[導入・移行・保全](migration.md)） |
| `CANONICAL_CHECKOUT_NOT_MIGRATED`、`CANONICAL_MAIN_NOT_MIGRATED` | 3／警告 | そのチェックアウト（mainのチェックアウト）で移行後のコミットをチェックアウトしてから `spec-dock canonical link` |
| `CANONICAL_UNSUPPORTED_LAYOUT` | 3 | mainのチェックアウトのある構成（bare でないクローン）で使う |
| `CANONICAL_GIT_TOO_OLD` | 3 | Git 2.38 以上を入れ、`spec-dock canonical link` をもう一度実行する |
| `CANONICAL_FOREIGN_CHECKOUT` | 3 | 保存と同期はホストで行う。コンテナでは仕様のファイルを読み書きするだけにするか、コンテナの中でクローンして `spec-dock canonical link` |
| `CANONICAL_NOT_LINKED` | 3 | `spec-dock canonical link` |
| `CANONICAL_PATH_OCCUPIED`、`CANONICAL_LINK_OCCUPIED` | 3 | 示したパスの中身を確かめて退避してから `spec-dock canonical link`（SpecDock は消さない）。worktree の登録だけが残っているときは、確かめてから `git worktree remove` か `git worktree prune` を自分で実行する |
| `CANONICAL_INSIDE_CATALOG` | 3 | チェックアウトのルートで実行するか、`--project <チェックアウト>` を付ける |
| `CANONICAL_SANDBOX_DENIED` | 3 | サンドボックスの外（普通の端末）で同じコマンドを実行する |
| `CANONICAL_EXPERIMENT_CHECKOUT` | 3／警告（`canonical status`、`workspace doctor`、`worktree list`、`worktree show`） | 実験のworktreeの中です（リンクの異常ではない）。リンクを直さず、SpecDock の書込を試さず、実験の統括に返す（上の「実験のworktree」） |
| `CANONICAL_EXPERIMENT_PROTECTED` | 3（`worktree remove`、`worktree bootstrap`） | 対象は実験のworktreeです。消さずに、実験の統括に返す（統括が実験の手順で片付ける） |
| `CANONICAL_LOCK_BUSY` | 3 | しばらく待って同じコマンドを実行する |
| `START_LOCK_BUSY` | 3 | 同じクローンで別の `work start` か `branch switch` が動いている。しばらく待って同じコマンドを実行する（Git を直接使わない） |
| `OS_ACCESS_DENIED` | 警告（`canonical link`、`status`）／`last_error` | 定期の実行がカタログを読めない。macOS はプライバシーの保護の許可（上の「同期が止まったとき」）、ほかは示したパスの権限を確かめる |
| `CANONICAL_FORMAT_UNSUPPORTED` | 3 | SpecDock を更新する |
| `CANONICAL_UNSAVED_CHANGES` | 3 | `spec-dock canonical status` で確かめ、保存を待つ |
| `CANONICAL_IGNORED_FILES_PRESENT` | 3 | 示したファイルを退避してから同じコマンドを実行する |
| `CANONICAL_SAVE_HELD` | 3（`work finish`）／警告（`status`） | 保留の種類ごとに、`spec-dock canonical accept <パス>`（削除は `--deletions`）、`spec-dock canonical restore`、中身の修正 |
| `CANONICAL_SAVE_UNCONFIRMED` | 3（束を書く前）／6（partial。束を書いた後） | `spec-dock canonical status` で同期を確かめてから、もう一度 `spec-dock work finish` |
| `CANONICAL_PAUSED` | 3（`resume`）／警告（`status`） | `spec-dock canonical status` で理由を見て、上の「同期が止まったとき」に従う |
| `CANONICAL_BASE_HAS_SPECS` | 3 | 移行の後のコミット（仕様のないもの）を基点にする |
| `CANONICAL_CATALOG_PROTECTED` | 3 | 取り外すなら `spec-dock canonical remove` |
| `CANONICAL_CHECK_FAILED` | 7 | 失敗ごとに示したパスを、既定のブランチから外す（下の `canonical check` の失敗の種類） |
| `SPEC_PATH_TRACKED`、`CATALOG_PATH_TRACKED`、`SCOPE_METADATA_TRACKED` | 7（`canonical check` の失敗） | 示したパスを、コードのブランチから外すPRを作る |
| `WORKSPACE_NOT_MIGRATED`、`WORKSPACE_DECLARATION_INVALID` | 7（同上） | 宣言を版4の正しい形にする（移行の `cut` のブランチを使う） |
| `STATIC_ASSET_INVALID` | 7（同上） | 共有先に台帳がないと確認できた場合と、正常な台帳に対象行がない場合は未凍結として進める。凍結・破損・矛盾・競合・確認不能なら変更を止める。確認できないときは統括（いなければ利用者）に照合を返す。許可された対象だけ、`spec-dock installation update` で配布資産を上げる。知らない中身は手でマージする |
| `SPEC_DOCK_VERSION_MISMATCH` | 警告（`canonical check` で既知の旧版だけなら終了コード0。閲覧と `installation show`）／3（通常の変更の入口。`effects` は空）／6（partial。操作を始めた後に止まった） | 本体と版印の版がずれている。`details.next_step` と `installation show` で照合し、凍結の台帳と切替の手順（[導入・移行・保全](migration.md#static資産の更新削除)）に従う。案内は更新の許可ではない。版印だけを直さない |
| `SPEC_DOCK_VERSION_UNVERIFIED` | 警告（閲覧と `installation show`）／3（通常の変更の入口）／6（partial） | 版を判定できない（`reason`）。示した実体と権限、本体を確かめ、`spec-dock installation show --target <root> --json` で照合する。欠損の補充は対象と許可を確かめてから |
| `IGNORE_RULES_MISSING` | 7（同上） | `spec-dock installation update`（`.gitignore` が配布物のとき）か、無視の3行を手で足す |
| `CANONICAL_IGNORE_RULES_MISSING` | 警告 | 無視の3行（`/.canonical/`、`/initiatives`、`!/initiatives/`）を足す（`spec-dock installation update` か `spec-dock canonical link`） |
| `CANONICAL_TOOL_SETTING_MISSING`、`CANONICAL_TOOL_SETTING_UNKNOWN` | 警告 | 上の「ツールの設定」の1行を足す。判定できないときは設定を自分で確かめる |
| `CANONICAL_MAIN_MOVED` | 警告 | 各作業用のworktreeで `spec-dock canonical link`（worktree も動かしたなら、先に mainで `git worktree repair <パス>`） |
| `CANONICAL_REMOTE_MISSING` | 警告 | GitHub の `spec-dock/canonical` が消されていないか確かめ、`spec-dock canonical status` の案内に従う |
| `CANONICAL_SYNC_NOT_SCHEDULED` | 警告 | `spec-dock canonical link`（`--no-schedule` なしで） |
| `CANONICAL_SYNC_NOT_CONFIRMED` | 警告 | macOS はプライバシーの保護の許可（上）、Linux はログを確かめる |
| `CANONICAL_PUSH_AUTH_FAILED` | 警告 | `gh auth setup-git`（SSH なら HTTPS と `gh` の認証にする） |
| `CANONICAL_LINGER_DISABLED` | 警告 | `loginctl enable-linger <ユーザー>` |
| `CANONICAL_RUNNER_RESTART` | 警告 | 起動し直しの1行を、devcontainer の `postStartCommand` か起動のスクリプトに足す |
| `CANONICAL_RUNNER_STOPPED` | 警告 | 起動し直しの1行を実行する（か `spec-dock canonical link`） |
| `CANONICAL_UNPUSHED_STALE` | 警告 | `gh auth status` と接続を確かめ、`spec-dock canonical status` の `sync` を見る |
| `CANONICAL_SYNC_BLOCKED` | 警告 | 示したファイルの編集を終える（遅くとも5分で保存されて統合される） |
| `CANONICAL_SYNC_FAILED`、`SYNC_FAILED`、`GIT_FAILED` | 警告（`last_error`） | `spec-dock canonical status` とログ（`<状態の置き場>/canonical-sync.log`）を確かめる |
| `CANONICAL_STATE_UNREADABLE`、`CANONICAL_REGISTRY_UNREADABLE` | 3／警告 | 示したファイルを確かめ、退避してから `spec-dock canonical link` |
| `CANONICAL_GIT_IN_PROGRESS` | 警告（`last_error`） | カタログで途中の Git の操作を終える（`git -C <カタログ> merge --abort` など） |
| `CANONICAL_STATE_ROOT_MISMATCH` | 3（`link`）／警告（`status`） | そのジョブの状態の置き場（リンクしたときの `XDG_STATE_HOME`）で実行するか、そこに登録したカタログを先に `spec-dock canonical remove` |
| `CANONICAL_SCHEDULER_FAILED` | 6（partial） | 示した出力を確かめて `spec-dock canonical link` |
| `CANONICAL_WRITE_INCOMPLETE` | 6（partial）／失敗 | 書くコマンドが途中で止まった。`effects` の `succeeded`、`unknown`、`not_attempted` を確かめ、GitHub とカタログの今の状態を見てから、`recovery` の手順に従う（同じコマンドの再実行で続きから進むものが多い） |
| `CANONICAL_NOT_REGISTERED` | 3 | 登録パスと状態の置き場を確かめます |
| `CANONICAL_REGISTRATION_ACTIVE` | 3 | `spec-dock canonical status` と通常の `canonical remove --dry-run` で確認します |
| `CANONICAL_UNREGISTER_UNSAFE` | 3 | 重複、リンク、所有者、権限、競合を調べ、不明なファイルは退避します |
| `CANONICAL_UNREGISTER_FAILED` | 5 または 6（partial） | 登録と残存状態の両方を調べ、[復旧手順](#廃止した登録を外す)に従います |
| `CANONICAL_REMOVE_FAILED` | 6（partial） | `spec-dock canonical status` で確かめてから `spec-dock canonical remove --yes` |
| `CANONICAL_NOT_HELD` | 3 | `spec-dock canonical status` の `changes.holds` のパスを指定する |
| `CANONICAL_NOT_RESTORABLE` | 3 | ファイルを自分で直すか消す。保存してよければ `spec-dock canonical accept <パス>` |
| `CANONICAL_PATH_NOT_FOUND` | 3 | カタログの中の、今あるファイルのパスを指定する |
| `CANONICAL_CONFLICT_COPY` | 警告（`workspace validate`） | 別名ファイルの中身を元のファイルに統合し、別名ファイルを消す |
| `ASSURANCE_REQUIRED` | 2（`scope create`、`scope import github`。何も読まず、何も書かない） | `--assurance <値>`（`light`、`standard`、`strict`、`critical` のどれか）と、空白だけでない `--assurance-reason <理由>` を付けて同じコマンドを実行する |
| `SCOPE_TEMPLATES_OUTDATED` | 3（同上。GitHub に何も書かない） | `spec-dock installation update` で配布資産を上げ、`spec-dock/templates/cue/<種類>/` を入れてから同じコマンドを実行する |
| `ASSURANCE_NOT_WRITTEN` | 警告（`scope import github`） | 既にある Scope の文書は書き換えない。CUE の Scope で変えるなら `requirement.cue` の `assurance` を直す（Markdown の Scope は保証レベルを持たない） |
| `CANONICAL_TITLE_IGNORED` | 警告（`scope import github`） | 題名を変えるなら `spec-dock scope edit <ID> --title <題名>` |
| `SCOPE_IN_PROGRESS` | 警告（`work start`） | 別のPCで作業中でないか利用者に確かめる。古い印なら `spec-dock work finish` か GitHub でラベルを外す |
| `SCOPE_CHECK_FAILED` | 7（`scope check`）／3（`work finish`。何も書かない）／6（partial。保存を待つ間に別のPCで開き直された CUE の Scope の `work finish`。保存の束は書いたが、Issue は閉じない）／警告（既に完了の Scope の `work finish`） | 誤りごとに示したファイルと `hint` のとおりに直し、`spec-dock scope check <ID>` で確かめてから、もう一度 `spec-dock work finish <ID> --yes` |
| `SCOPE_FORMAT_CONFLICT` | 7（`scope check`、`workspace validate`） | `requirement.md` と `requirement.cue` の片方を外し、Scope の形式を1つにする |
| `CUE_NOT_FOUND`、`CUE_VERSION_UNSUPPORTED` | 3（`scope check`、CUE の Scope の `work finish`） | `cue` v0.17.1 以上を PATH に入れる（例 `go install cuelang.org/go/cmd/cue@v0.17.1`）。Markdown の Scope には要らない |
| `CUE_TIMEOUT`、`CUE_FAILED` | 5（同上） | `--timeout` を延ばして同じコマンドを実行する。`cue version` が動くか確かめ、動かなければ入れ直す |
| `CUE_SCHEMA_UNSUPPORTED` | 3（同上） | `requirement.cue` の `schema` の版を持つ SpecDock に上げる（持っている版を示す） |
| `SCOPE_NOT_CUE` | 7（`scope render`） | Markdown の Scope は描けない。`requirement.md`、`design.md`、`plan.md` を直接読む |
| `SCOPE_RENDER_INCOMPLETE` | 警告（`scope render`） | 評価が通らないので、検査の結果だけを描いた。`spec-dock scope check <ID>` の誤りを直してから、もう一度描く |
| `TODO_INVALID`、`TODO_NESTING_TOO_DEEP` | 2（`todo add`、`todo update`など） | `details.problems` と `details.missing` のとおりに引数を直す（エージェントの登録は役割、種類、本文、答える場所、所要時間が要る。`decide` は選択肢2つ以上と推奨。サブタスクは1段だけ） |
| `TODO_NOT_FOUND`、`TODO_ID_AMBIGUOUS` | 3 | `spec-dock todo list --status all` で ID を確かめ、完全な ID で実行する |
| `TODO_STATE_INVALID`、`TODO_PARENT_CLOSED` | 3 | 今の状態（`todo show`）を確かめる。閉じたタスクの変更は `spec-dock todo reopen` で開き直してから |
| `TODO_SUBTASKS_OPEN` | 3（`todo done`、`todo cancel`） | 開いたサブタスクを先に閉じるか、`--include-subtasks` を付ける |
| `TODO_RECORD_INVALID`、`TODO_SCHEMA_UNSUPPORTED` | 3／警告（`todo list`） | 示した記録を `spec-dock todo check` で確かめ、手で壊れた欄を直す。知らない版なら SpecDock を更新する |
| `TODO_ID_EXHAUSTED`、`TODO_WRITE_INCOMPLETE` | 3／6（partial） | `effects` と `todos/` の今の状態を確かめてから、同じコマンドを実行し直す |
| `TODO_REGISTRY_UNREADABLE`、`TODO_REPOSITORY_UNKNOWN`、`TODO_REPOSITORY_UNREADABLE` | 3（`todo show REF`、`--all-repositories`）／警告（集約の行） | 登録簿に載っているか `spec-dock dashboard list` で確かめ、読めないリポジトリは、そのmainのチェックアウトで `spec-dock canonical link` |
| `TODO_REPOSITORY_INVALID` | 2 | `--repository` と `REF` を `owner/name`、`github.com/owner/name`、`owner/name/t-xxxx` の形にする |
| `TODO_CHECK_FAILED` | 7（`todo check`） | 示したファイルと欄を直し、もう一度 `spec-dock todo check` |
| `TODO_LIMIT_EXCEEDED` | 警告（`todo add`） | 登録はされている。古い開いたタスクを閉じるか取り消す。目安は `todos/settings.json` か利用者の設定で変える |
| `TODO_SCOPE_UNKNOWN` | 警告（`todo add`、`todo update`） | 保存した構造のスナップショットにない Scope の ID（スナップショットがないだけのこともある）。`spec-dock scope show <ID>` で確かめる。記録は与えたとおりに書かれている |
| `TODO_SETTINGS_INVALID` | 警告 | 示した段（`todos/settings.json` か利用者の設定）を直す。壊れた段は丸ごと飛ばされ、下の段の値が効く |
| `TODO_FILE_UNKNOWN` | 警告（`todo check`） | 記録でないファイルは読まれない。要らなければ `todos/` の外へ移す |
| `TODO_REPOSITORY_DUPLICATE` | 警告（`todo list --all-repositories`） | 同じリポジトリの2つ目のクローン。最初の行だけが読まれる。登録簿は `spec-dock dashboard list` で確かめる |
| `TODO_CUE_SKIPPED` | 警告（`todo check`） | `cue` v0.17.1 以上を PATH に入れる（なくても Python の検査で決まる） |
| `TODO_CUE_FAILED` | 警告（`todo check`） | `cue version` が動くか確かめ、動かなければ入れ直す（`CUE_FAILED`、`CUE_TIMEOUT` と同じ。Python の検査の結果は有効） |
| `TODO_CONFLICT_COPY` | 警告（`todo list`） | 別名ファイル（`*.conflict-*`）の中身を元の記録に統合し、別名ファイルを消す |
| `DESIGN_SYSTEM_MISSING` | 警告（`scope render`）。`--design-system inline` では誤り（終了コード3、HTML を出さない） | このチェックアウトに `spec-dock/design-system/` がない。`spec-dock installation update` で入れる |
| `CANONICAL_PROGRESS_MARK_FAILED` | 警告（`work start`、`work finish`） | GitHub で `spec-dock:in-progress` のラベルと担当者を確かめ、付け外す |
| `READINESS_NOT_SATISFIED` | 3（`work start`） | `spec-dock dependency check <ID>` で止めているものを確かめ、前提を完了させる |
| `READINESS_UNKNOWN`、`DEPENDENCY_NOT_IN_SNAPSHOT` | 警告（読むコマンド、`dependency check`） | `spec-dock workspace sync --source github` で取り直す。続くなら示した依存先を GitHub で確かめる |
| `DEPENDENCY_NOT_SCOPE` | 警告 | Scope でない Issue への依存です。意図どおりならそのまま、違えば `spec-dock dependency remove` |
| `DEPENDENCY_CYCLE` | 3（`dependency add`、`scope move` の拒否理由）／7（両同期で循環だけのとき） | `canonical sync` の保存と push は `data.catalogs` と `effects` で、循環は `data.repositories[].findings` で確かめる。保存の失敗や一時停止は終了3または6が優先する |
| `DEPENDENCY_INVALID` | 3（`dependency add`、`scope move` の拒否理由）／警告（構造の異常） | 自分自身・祖先・子孫への宣言を確かめる |
| `DEPENDENCY_FOREIGN_REPOSITORY` | 3（`dependency add`）／警告（構造の異常） | 別のリポジトリへの依存を GitHub で確かめる |
| `PARENT_MISSING`、`PARENT_INVALID`、`PARENT_FOREIGN_REPOSITORY`、`SUB_ISSUE_FOREIGN_REPOSITORY`、`KIND_LABEL_MULTIPLE` | 3（書くコマンド）／警告（構造の異常、`workspace validate`） | 示した Issue のラベルと親子を GitHub で直す（`spec-dock scope move <ID> --parent <親>` など） |
| `DESCENDANT_STATUS_UNKNOWN` | 3（`scope close` など） | 子の Issue（別のリポジトリの sub-issue や、ID を決められない子）を GitHub で確かめて直す |
| `SCOPE_KIND_CHANGED` | 3（書くコマンド、`work start`、`branch`）／警告（読むコマンド、`workspace validate`） | GitHub の種類のラベルを元に戻す。種類を変えるのが意図なら、`spec-dock scope create <新しい種類> --assurance <値> --assurance-reason <理由>` で作り直す（新しい Scope は CUE の Scope）。古い `requirement.md`、`design.md`、`plan.md` の中身は、新しい `requirement.cue`、`design.cue`、`plan.cue` に書き写す（`.md` をそのまま移すと `SCOPE_FORMAT_CONFLICT`）。`artifacts/`、`discussions/` などほかのファイルは新しい `<区切り>/<ID>/` に移し、`report.md` は新しいものに統合する。最後に古い Scope を今の ID で `spec-dock scope delete <今の ID>` |
| `SCOPE_DIRECTORY_MISSING` | 警告（`workspace validate`） | その Scope の `<区切り>/<ID>/` を作る（`spec-dock scope import github <種類> <番号>`）か、別のクローンの保存を待つ |
| `SCOPE_ISSUE_MISSING` | 警告（同上） | 示した `<ID>/` の Issue を GitHub で確かめる。要らなければ中身を確かめてからディレクトリを消す |
| `SCOPE_DIRECTORY_MISPLACED` | 警告（同上） | 中身を `<区切り>/<ID>/`（`details.expected`）に移し、空になったディレクトリを消す |
| `SCOPE_DOCUMENT_MISSING` | 警告（同上） | 示した文書を足す（Markdown の Scope は `requirement.md`、`design.md`、`plan.md`、`report.md`、CUE の Scope は `requirement.cue`、`design.cue`、`plan.cue`、`report.md`） |
| `SCOPE_METADATA_PRESENT` | 警告（同上） | カタログの `.meta.json` を消す（canonical モードでは使わない） |
| `GITHUB_SNAPSHOT_STALE` | 警告 | 表示は取得の時刻の時点のもの。つながったら、次の表示か定期の同期で新しくなる |
| `GITHUB_RATE_LIMITED` | 5 | 示した時刻の後に同じコマンドを実行する |
| `GITHUB_UNAVAILABLE` | 5 | 接続と `gh auth status` を確かめる |
| `GITHUB_ACCESS_DENIED`、`GITHUB_REQUEST_REJECTED`、`GITHUB_RESPONSE_INVALID` | 5 | 権限と `gh auth status`、示した GitHub の応答を確かめる |
| `GITHUB_EFFECT_UNKNOWN`、`GITHUB_CREATE_IDENTITY_UNKNOWN` | 6（partial） | GitHub の今の状態を確かめてから、`recovery` の手順に従う（作成なら `spec-dock scope import github <種類> <番号>`） |
