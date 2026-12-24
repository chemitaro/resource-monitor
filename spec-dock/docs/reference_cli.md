# CLI参照（Current）

通常packageの外部 `spec-dock` が公開91 leafの入口です。正確な文法は `spec-dock help COMMAND` または `spec-dock COMMAND --help` で確認します。通常Scope TARGETとGitHub取込用REFは別の文法です。曖昧な対象は副作用前に拒否します。

| 用途 | 入力 | 境界 |
|---|---|---|
| 通常Scope TARGET | 完全Scope ID、`gh:OWNER/REPO#NUMBER`、各leafで許可された`@current`／`@initiative`／`@epic`／`@issue` | 裸番号・Issue URL・任意filesystem pathは使えません。対象の存在と選択状態は別途検査します。 |
| `scope import github KIND REF` | 完全gh ref、完全GitHub Issue URL、または裸番号＋`--github-repo OWNER/REPO` | repositoryを暗黙推定しません。矛盾するhintや別repositoryは拒否します。 |
| Artifact所有者 | Scope selectorに加えて許可されたArtifact操作の`@root` | `@root`をScope作成やStartの対象にはできません。 |

新規ScopeはGitHub番号が正本です。Requirement・Design・Planが一次仕様、Artifactは証拠、Workbenchは一時作業です。Syncはその時点の観測で、派生状態を保存しません。

SpecDock 0.5.0 は宣言の版4（canonical モード）だけを扱います（版3の宣言では、`canonical check` と登録簿を直接扱う `canonical unregister` を除き、宣言を必要とするコマンドは `CANONICAL_NOT_MIGRATED` で止まります。移し方は[導入・移行・保全](migration.md)）。Scope のディレクトリは `spec-dock/initiatives/<区切り>/<ID>/`（区切りは番号の千ごとの範囲。例 `00000-00999/iss-00454/`）に平らに並びます。ID は `<種類>-<番号5桁>` で、入力は0埋めしなくてよく（`iss-454`）、slug はありません（`scope create` と `scope import github` に `--slug` の引数はありません。`scope import github` の `--title` は使わずに GitHub の題名で進め `CANONICAL_TITLE_IGNORED` を警告します）。題名は GitHub の題名が正本、親子と依存は GitHub だけにあり、場所と親子は `scope show <ID> --json` で確かめます。`work start` の既定のbranch名は `<ID>` です。canonical モードの用意、ツールの設定、エラーのコードと次の1手の一覧は[canonical モードの使い方](canonical.md)にあります。

業務コマンドの対応OSはLinuxとmacOS、Pythonは3.10以上です。その他のOSではproject解決やGit/GitHub・file操作より前に `UNSUPPORTED_PLATFORM` / exit3 / effects=[]を返します。help・version・completionはこの業務判定やOS固有の依存を読み込まず利用できます。

## 全コマンド

共通optionの--project ABSは正確なworktree root、--jsonはv2 envelopeです。--dry-runは計画のみ、--yesはCLI確認の省略です。必要なguardを迂回しません。applyで保全を要求するleafは外部の新しい--backup-dir ABSを使います。

| ID | Command / leaf | 引数・固有option | 対象と効果 | 主な副作用 |
|---|---|---|---|---|
| C01 | `scope create initiative` | `--backend github --title TITLE --assurance LEVEL --assurance-reason TEXT` | GitHubで番号を発行してInitiativeを作り、`templates/cue/initiative/`からカタログに置きます。 | GitHub作成、カタログのScope |
| C02 | `scope create epic` | `--backend github --parent TARGET --title TITLE --assurance LEVEL --assurance-reason TEXT` | 明示したInitiativeの下にEpicを作ります。 | GitHub作成、カタログのScope |
| C03 | `scope create issue` | `--backend github --parent TARGET --title TITLE --assurance LEVEL --assurance-reason TEXT` | 明示したEpicの下にIssueを作ります。 | GitHub作成、カタログのScope |
| C04 | `scope import github initiative` | `GITHUB_REF --title TITLE [--github-repo OWNER/REPO] --assurance LEVEL --assurance-reason TEXT`（`--title`は使わずGitHubの題名で進めます） | 既存Issueを確認してInitiativeへ取り込みます（足りない種類のラベル、親子、カタログのディレクトリだけを足します）。 | GitHubのラベル・親子、カタログのScope |
| C05 | `scope import github epic` | `GITHUB_REF --parent TARGET --title TITLE [--github-repo OWNER/REPO] --assurance LEVEL --assurance-reason TEXT`（同上） | 既存IssueをEpicへ取り込みます。 | GitHubのラベル・親子、カタログのScope |
| C06 | `scope import github issue` | `GITHUB_REF --parent TARGET --title TITLE [--github-repo OWNER/REPO] --assurance LEVEL --assurance-reason TEXT`（同上） | 既存IssueをIssue Scopeへ取り込みます。 | GitHubのラベル・親子、カタログのScope |
| C07 | `scope list` | `[--kind {initiative,epic,issue}] [--parent TARGET] [--state {open,completed,not-planned,unknown}]` | 構造のスナップショットのScopeを、カタログの場所とともに表示します。 | 読取りのみ |
| C08 | `scope show` | `TARGET` | GitHubの題名、親子、状態、カタログの場所、保証レベルを表示します。 | 読取りのみ |
| C09 | `scope edit` | `TARGET --title TITLE` | GitHub Issueの題名だけを変更し、ID、ディレクトリ、branchを保ちます。 | GitHubの題名 |
| C10 | `scope close` | `TARGET [--reason {completed,not-planned}]` | 対象のGitHub Issueを閉じます。reason既定はcompletedです。completedで閉じるときは、子孫がすべてcompletedかnot-plannedなら閉じられ、openまたは状態が分からない子孫が1つでもあれば`DESCENDANT_NOT_COMPLETED`で止まります。 | GitHub状態 |
| C11 | `scope reopen` | `TARGET` | 対象だけをopenへ戻します。 | GitHub状態 |
| C12 | `scope delete` | `TARGET [--recursive] [--clear-active] [--detach-dependencies] [--backup-dir ABS]` | 種類のラベルと親子（と、明示すれば依存）を外し、保全してからカタログのディレクトリを削除します。Issueとbranchは消しません。 | GitHubのラベル・親子、backup、カタログ |
| C13 | `active show` | 共通optionのみ | 一つの直接記録と現在の祖先を表示します。 | 読取りのみ |
| C14 | `active set` | `TARGET` | 現在の妥当な直接対象と同じなら選択はunchangedで、ずれた閲覧用active linkだけを揃えます。空/別対象はWORK_START_REQUIREDで停止します。 | active linkのみ |
| C15 | `active clear` | `--from TARGET` または `--all` | 捕捉した直接記録だけを解除し、未選択ならactive linkをfallbackへ揃えます。 | selection、active link |
| C16 | `work start` | `TARGET [--branch NAME] [--base REF] [--switch-active] [--source github]` | live readiness後、短い排他内で重複再確認・branch作成/checkout・直接対象公開を行い、排他の後でactive linkを揃えます。schema4の既定branch名は`<ID>`で、作業中の印を付け、別のPCの印があれば警告`SCOPE_IN_PROGRESS`を返します。 | Git、worktree局所selection、active link |
| C17 | `work finish` | `TARGET` | 完了確認後に捕捉selectionだけ解除し、branchに留まります。解除したらactive linkをfallbackへ揃えます。閉じる前に仕様の保存とpushを最大180秒待ち、確かめられなければ`CANONICAL_SAVE_UNCONFIRMED`で閉じずに止まります。 | GitHub完了、selection、active link |
| C18 | `branch show` | `TARGET [--name NAME]` | 現在のref/占有を観測します。対応台帳は保存しません。 | 読取りのみ |
| C19 | `branch create` | `TARGET [--name NAME] --base REF` | 固定baseからbranchを作り、checkoutしません。既存refをresetしません。 | Git ref |
| C20 | `branch switch` | `TARGET [--name NAME]` | 同cloneのStart lock内でbranchへcheckoutし、selection取得/解除は行いません。lockを--lock-timeout内に取れなければSTART_LOCK_BUSYで止まります。 | Gitのみ |
| C21 | `dependency list` | `TARGET [--view {declared,effective}]` | 宣言/継承依存を表示します。 | 読取りのみ |
| C22 | `dependency check` | `TARGET [--source github]` | readinessと根拠を観測します。既定は構造のスナップショット、`--source github`は取り直してから判定します。 | 読取りのみ |
| C23 | `dependency add` | `--from TARGET --to TARGET` | fromがtoを前提とするblocked-byをGitHubに足します。登録済みなら実行は unchanged です。予行（`--dry-run`）は planned で、新規なら `data.result.would_change=true`、登録済みなら `false`（登録済み・変更なし、`effects=[]`）です。循環に関わる新規の宣言は終了3で止めます。 | GitHubの依存 |
| C24 | `dependency remove` | `--from TARGET --to TARGET [--missing-ok]` | 指定のblocked-byをGitHubから外します。予行（`--dry-run`）は登録済みなら planned で `data.result.would_change=true`、未登録なら `--missing-ok` 指定時のみ planned で `false`（未登録・変更なし、`effects=[]`）です。 | GitHubの依存 |
| C25 | `artifact create` | `--scope ARTIFACT_SCOPE --type {blank,research,interview,disc,decision-candidate,adr} --title TITLE [--slug SLUG]` | templateから一件のMarkdownをno-replace公開します。 | Artifact |
| C26 | `artifact import file` | `PATH --scope ARTIFACT_SCOPE` | 一件のregular fileをopaque evidenceとして保存します。 | Artifact |
| C27 | `artifact list` | `--scope ARTIFACT_SCOPE` | 識別情報だけを一覧表示します。 | 読取りのみ |
| C28 | `artifact show` | `ARTIFACT_ID --scope ARTIFACT_SCOPE` | path/type等を表示し、本文を出力しません。 | 読取りのみ |
| C29 | `worktree create` | `NAME --base REF [--root ABS]` | native root/NAMEとworktree/NAME branchを作ります。bootstrapは別です。 | native Git |
| C30 | `worktree list` | 共通optionのみ | 同じphysical cloneのnative inventoryを表示します。 | 読取りのみ |
| C31 | `worktree show` | `ABS` | 一つのnative worktreeを表示します。 | 読取りのみ |
| C32 | `worktree remove` | `ABS [--unlock] [--discard-ignored]` | 明示作業場を除去し、branchを残します。 | native Git、対象directory |
| C33 | `worktree bootstrap` | `ABS` | project-owned make initを一回実行します。 | 任意project処理 |
| C34 | `workspace sync` | `[--source github] [--allow-invalid]` | 複数WTの予約・論理active・祖先とlifecycleを都度観測します。循環があれば終了7です。 | 読取りのみ（構造のスナップショットは更新することがあります） |
| C35 | `workspace validate` | `[--require-nodes]` | 構造のスナップショットとカタログのディレクトリ・文書を照らして検証します。CIでは`canonical check`を使います。 | 読取りのみ |
| C36 | `workspace doctor` | `[--raw] [--legacy] [--github-repo OWNER/REPO --github-pr NUMBER --github-head-sha SHA] [--github-extended]` | 明示した現在/旧状態・capabilityをread-only診断します。 | 読取り、明示時GitHub照会 |
| C37 | `installation show` | `[--target ABS]` | package版と一つのWTのstatic資産分類、版印の値と比較（`version_file`、`relation`、`reason`）を表示します。版がずれれば警告します（[版の確認と変更の可否](#版の確認と変更の可否)）。 | 読取りのみ |
| C38 | `installation init` | `ABS` | 未導入WTへ静的資産と新writer宣言を置きます。版は比べません。 | static資産、workspace |
| C39 | `installation update` | `[--target ABS] [--backup-dir ABS]` | 既知static資産だけを保全して更新・個別退役します。本体の方が古いか本体の版が不明なら、dry-runでも止まります。版印は最後に公開します。 | 外部backup、static資産 |
| C40 | `installation uninstall` | `[--target ABS] [--backup-dir ABS]` | 既知static資産だけを保全・削除し、workspace/ignore/ユーザー成果を残します。版がずれていれば通常の変更と同じに止まります。 | 外部backup、static資産 |
| C41 | `help` | `[COMMAND PATH]` | 現在helpを表示します。repository不要です。 | 出力のみ |
| C42 | `completion` | `{bash,zsh,fish}` | 補完をstdoutへ返し、shell設定を変更しません。 | 出力のみ |
| C43 | `canonical check` | `[--commit REV]` | 指定commit（既定HEAD）のtreeに仕様のpath・`.meta.json`がなく、版4の宣言・static資産・ignore規則が揃うかをCI向けに検査します。問題はpathと次の1手付きでexit7です。既知旧版の版印だけなら警告でexit0です。workflow見本は `docs/ci/spec-dock-check.yml` です。 | 読取りのみ |
| C44 | `canonical link` | `[--no-schedule]` | このcloneのカタログ（mainの`spec-dock/.canonical`）を探すか作ってlockし、除外の3行を足し、mainとこのチェックアウトの`spec-dock/initiatives`をカタログへのリンクにし、定期の同期に登録します（登録簿、定期の実行、基準）。`--no-schedule` は登録せず基準だけを記録します。何度実行しても同じ結果です。 | カタログのworktree、`info/exclude`、リンク、状態の置き場、定期の実行 |
| C45 | `canonical status` | 共通optionのみ | カタログ、リンク、除外、読み書きの可否、ツールの設定の1行（Codex、Claude Code、Antigravity）、定期の同期、未保存と保留、形式、git、構造のスナップショットを示し、問題ごとに次の1手を示します。GitHubに問い合わせません。 | 読取りのみ |
| C46 | `canonical sync` | `[--registered] [--state-root PATH] [--loop [--detach]]` | カタログの保存、取り込み、pushを1回行います（強制pushしません）。`--registered` は登録簿のすべてのカタログを処理し、`--loop` はsystemdのない環境の常駐のプロセスとして60秒ごとに動きます。日常は定期の実行が動かします。循環だけなら単発の実行は保存処理の後に終了7を返します。 | カタログのcommit、push、状態の置き場 |
| C47 | `canonical accept` | `[PATH...] [--deletions]` | 保留した変更（秘密情報らしいもの、大きすぎるファイル、大量の削除）を、次の同期で保存してよいと記録します。中身が変われば効きません。 | `.runtime/accepted.json` |
| C48 | `canonical restore` | `[PATH...]` | 保留中のパス（パスなしは保留中の削除）を、カタログのHEADの内容に戻します。commitしません。 | カタログの作業ツリー |
| C49 | `canonical resume` | `--adopt-remote` \| `--push-local` | 一時停止したカタログの同期を、利用者が決めた扱いで再開します。 | 状態の置き場、`--push-local` はpush |
| C50 | `canonical remove` | `[--yes]` | 未保存と未pushがないことを確かめてから、このcloneのリンク、カタログ、除外、定期の同期の登録を外します。ブランチは消しません。 | リンク、カタログ、`info/exclude`、状態の置き場、定期の実行 |
| C51 | `scope move` | `TARGET --parent TARGET` | ScopeのGitHubの親だけを付け替えます（sub-issueの`replace_parent`）。新しい循環や禁止される依存を生む付け替えは終了3で止めます。カタログの平らなディレクトリは動きません。このチェックアウトが対象かその子孫を選んでいれば`spec-dock/active`のリンクを整えます。schema3では`CANONICAL_NOT_MIGRATED`で止まります。 | GitHubの親子、active link |
| C52 | `scope check` | `TARGET` | 1つのScopeの仕様をインターネットなしで検査します。CUEのScope（`requirement.cue`）は、型・リポジトリの型（`spec-dock/cue/*.cue`）と一緒に`cue`（v0.17.1以上）で評価し、形の誤り（`CUE_INVALID`）、つながりの指摘（`SPEC_FINDINGS`）、保証レベルの置き場、説明資料の形を、ファイルと直し方つきで示します。誤りがあれば終了コード7（`SCOPE_CHECK_FAILED`）。MarkdownのScopeは`checked=false`で成功します。`work finish`も閉じる前に同じ検査をします。schema3では`CANONICAL_NOT_MIGRATED`で止まります。 | 読取りのみ |
| C53 | `scope render` | `TARGET [--design-system MODE]` | 1つのCUEのScopeの要件・設計・計画を、インターネットなしでHTMLに描き、標準出力に出します（`--json`では`data.result.html`）。`scope check`と同じ評価を使い、検査の結果（つながりの指摘、形の誤り）をページの初めに、続けて要件、失敗・境界条件、設計、計画（手順の状態と数、実行の割り当て）を、番号のリンクで結んで示します。デザインシステムはそのチェックアウトの`spec-dock/design-system/`を`file:`のURLで、図の部品はCDNから読みます。`--design-system inline`（既定は`file`）では、`ds.css`、`ds.js`、`marked`をHTMLに埋め込み、別のPCでも崩れないページにします（デザインシステムがなければ`DESIGN_SYSTEM_MISSING`、終了コード3）。評価が通らなければ検査の結果だけのページで成功し`SCOPE_RENDER_INCOMPLETE`を警告します。MarkdownのScopeは終了コード7（`SCOPE_NOT_CUE`）。ダッシュボードなどは、Pythonの入口`spec_dock.runtime.application.scope_render.render_scope_html(ScopeRenderSource, *, design_system_base, vendor_base)`で、読み込み先のURLを渡して描けます（`timeout`秒、既定30。`embed_design_system`にデザインシステムのディレクトリを渡すと埋め込みます。返り値はHTMLの`str`。MarkdownのScopeは`CanonicalCommandError`の`SCOPE_NOT_CUE`、`cue`と型の版の問題は`scope check`と同じコードで止まります）。schema3では`CANONICAL_NOT_MIGRATED`で止まります。 | 読取りのみ |
| C54 | `dashboard summary` | `[REPOSITORY]` | 1つのリポジトリのダッシュボードの要約（契約 `specdock.dashboard-summary/v1`）を返します。チェックアウトの中ではREPOSITORYを省けます（`origin`から決めます）。外では`owner/name`か`github.com/owner/name`で指します。利用者ごとの状態の置き場の構造のスナップショット（版1と版2）を自分で読み、GitHubにもダッシュボードのサーバーにも要求を送りません（在りかの記録の`pid`が生きているかだけを見ます）。サーバーが動いていなくても、隠したリポジトリでも動きます。`todos`には、そのリポジトリの人のタスクの数を、カタログの`todos/`から数えて出します（チェックアウトの中でリンクが正しければそのカタログ、ほかは登録簿のカタログ。読めなければ`todos.status`が`unavailable`で、要約は成功します）。`--json`では`data.result`が要約です。スナップショットがなければ`DASHBOARD_SNAPSHOT_MISSING`、壊れていれば`DASHBOARD_SNAPSHOT_UNREADABLE`、知らない版なら`DASHBOARD_SNAPSHOT_UNSUPPORTED`（どれも終了コード3）、REPOSITORYの形が違えば`DASHBOARD_REPOSITORY_INVALID`（終了コード2）。 | 読取りのみ |
| C55 | `dashboard serve` | `[--port N] [--tailscale] [--state-root ROOT]` | 利用者ごとに1つのダッシュボードのサーバーを前面で動かし、Ctrl-CかSIGTERMで止まります。登録簿の、`repository`が分かり隠していない全リポジトリ（出すリポジトリの決まり）を`/r/<host>/<owner>/<name>/`で配ります（登録の追加、隠す印と設定の変更は、起動し直さずに現れます）。書くのは、「見た」の記録と、人のタスクの親の単独の詳細画面から送った回答（下の「受け付けるもの」と「回答と回収」）だけです。埋め込みの画面は見るだけです。既定は`127.0.0.1`の番号47800だけに待ち受け（`--port`で変え、0は空いた番号）、`--tailscale`では`tailscale ip -4`の住所にも待ち受けます（`0.0.0.0`には待ち受けず、Tailscaleの設定を変えません）。起動のときに、標準エラーにURLと見せるリポジトリの一覧を書きます。すでに動いていれば、そのURLを示して終了コード0で終わります（`already_running`）。番号が使われていれば`DASHBOARD_PORT_IN_USE`、Tailscaleの住所がなければ`DASHBOARD_TAILSCALE_UNAVAILABLE`（どちらも終了コード3）。`--state-root ROOT`は状態の置き場を絶対の道で指します（相対の道は`DASHBOARD_STATE_ROOT_INVALID`、終了コード2）。GitHubにもほかのネットワークにも要求を送りません。 | 状態の置き場の`dashboard/server.json`・`server.lock`・`seen.json`、回答を送った親のカタログの`todos/` |
| C56 | `dashboard hide` | `[REPOSITORY]` | そのリポジトリに隠す印を付け、ダッシュボードの表示から外します（一覧、横断の概況、Tailscaleで見せる範囲）。印は設定にかかわらず隠します。直接のURLには、戻す手順の案内だけを返します。結果の`hidden`、`mark`、`config`、`hidden_by`は書いた後の最終の値です。定期の同期は止まりません（同期も止めるのは`canonical remove`）。チェックアウトの中ではREPOSITORYを省けます。印の置き場が読めなければ`DASHBOARD_STATE_UNREADABLE`（終了コード3）で止まり、上書きしません。 | 状態の置き場の`dashboard/repositories.json` |
| C57 | `dashboard show` | `[REPOSITORY]` | `dashboard hide`の印を消します。設定が隠していれば表示に戻らず、結果の`hidden`が`true`のまま、`hidden_by`に設定の出どころを示し、警告`DASHBOARD_HIDDEN_BY_CONFIG`を出します（直すのは設定のファイルです）。 | 状態の置き場の`dashboard/repositories.json` |
| C58 | `dashboard list` | | 登録簿の各行の、リポジトリ（分からなければ`null`）、表示中か隠しているか（`hidden`）、配れるか、隠す印（`mark`）、設定の値と出どころ（`config {visible, source}`）、隠した理由（`hidden_by`）、サーバーのURL（動いていれば）と、読めない設定（`config_problems`）を示します。文字の出力は`<鍵> hidden by=mark,user config=user …`です。 | 読取りのみ |
| C59 | `dashboard service install` | `[--port N] [--tailscale]` | ログインのときにダッシュボードのサーバーを起動し、落ちても起動し直す常駐を入れます（macOSはlaunchdの`~/Library/LaunchAgents/io.github.chemitaro.spec-dock.dashboard.plist`、Linuxはsystemdのユーザーの単位`spec-dock-dashboard.service`）。定期の同期の常駐とは別のもので、同期の常駐には触りません。`canonical link`や`installation update`はこの常駐を入れません。実行ファイルは同期の常駐が記録したもの（なければ今の`spec-dock`）。同じ設定ならなにもせず（`unchanged`）、`--port`か`--tailscale`を変えて実行し直すと書き直して起動し直します（`updated`）。番号は1〜65535（既定47800。外れれば`DASHBOARD_PORT_INVALID`、終了コード2）。launchdもsystemdのユーザーの管理もなければ何も書かずに`DASHBOARD_SERVICE_UNSUPPORTED`（終了コード3、`dashboard serve`を案内）、`launchctl`か`systemctl`が失敗すれば`DASHBOARD_SERVICE_FAILED`（終了コード3）。`--dry-run`はありません。 | 常駐の設定のファイルと登録、状態の置き場の`dashboard/` |
| C60 | `dashboard service status` | | 常駐が入っているか（`installed`）、管理の側に読み込まれているか（`loaded`）、サーバーが動いているか（`running`、在りかの記録の`pid`）、URL、設定の番号とTailscaleと状態の置き場、動いているサーバーの版と入っているパッケージの版（違えば`restart_pending`）を示します。常駐を入れられないPCでは`supported: false`です。 | 読取りのみ |
| C61 | `dashboard service uninstall` | | 常駐を止め（`launchctl bootout`か`systemctl --user disable --now`）、設定のファイルと`dashboard/service.log`を消します。入っていなければ`removed: false`で成功します。同期の常駐、隠す印、「見た」の記録には触りません。`--dry-run`はありません。 | 常駐の設定のファイルと登録、`dashboard/service.log` |
| C62 | `todo add` | `--title TITLE [--kind KIND] [--by agent\|human] [--role ROLE] [--body TEXT\|--body-file FILE] [--option KEY=TEXT]... [--recommend KEY --reason TEXT] [--reply-to TEXT] [--effort 10m] [--due WHEN] [--scope ID]... [--blocks ID]... [--link URL]... [--tag TAG]... [--parent ID] [--item TITLE]...` | 人のタスクを、そのリポジトリのカタログの`todos/<YYYY-MM>/t-xxxx.json`に1件1つのファイルで登録します。人（`--by human`）は種類を省けば題名だけで登録でき、エージェント（`--by agent`）は役割、種類、本文、答える場所、所要時間が要ります。人もエージェントも`decide`には空白でない本文、異なるキーの選択肢2つ以上、その中の推奨キーと空白でない理由が必要です（欠ければ`TODO_INVALID`、終了コード2、`details.missing`）。`--due`がなければ既定の期限（初めは4時間後）。`--parent`はサブタスク（1段だけ）、`checklist`の新規作成・変更は拒否します。別々の作業は`todo summary create`でまとめます。目安の件数を超えると`TODO_LIMIT_EXCEEDED`を警告して登録します。GitHubには要求を送りません。 | カタログの`todos/` |
| C63 | `todo list` | `[--status open\|answered\|snoozed\|done\|cancelled\|all] [--scope ID] [--kind KIND] [--tag TAG] [--blocking] [--overdue] [--all-repositories] [--repository REPOSITORY]...` | このリポジトリの人のタスクを、今日まで・仕事が止まっている、今週、急がないの順に返します（契約`specdock.todo-list/v1`）。既定は有効な open のみです。answered は回収待ちのみ、all は回収待ちを期限順で先頭に置きます。回収済みで未完了の親は open に戻り、`derived.answer_state`が`collected`です。`--all-repositories`は、このPCの登録簿にある全リポジトリのカタログを読んで1つに並べ（`mode: all_repositories`）、チェックアウトがなくても動きます。`--repository`（くり返せる）はそのリポジトリだけに絞り、`--all-repositories`を含みます。 | 読取りのみ |
| C64 | `todo show` | `ID\|REF` | 1件（サブタスクのIDならその親）を、サブタスク、残りの数、親を閉じてよいか（`parent_closable`）とともに示します。`REF`（`<owner>/<name>/t-xxxx`か`github.com/<owner>/<name>/t-xxxx`）なら、チェックアウトがなくても、登録簿のそのリポジトリのカタログから読みます。 | 読取りのみ |
| C65 | `todo update` | `ID [--title] [--body\|--body-file] [--kind] [--due] [--reply-to] [--effort] [--option]... [--recommend --reason] [--clear-options] [--clear-recommendation] [--add-scope\|--remove-scope ID]... [--add-blocks\|--remove-blocks ID]... [--add-tag\|--remove-tag]... [--add-link\|--remove-link]... [--note] [--by] [--role]` | 欄を直し、経緯（`history`）に変えた欄の名前を残します。親もサブタスクも `--note` だけで履歴に1件追記します。`--note` が未指定で欄に変更がなければ `unchanged` です。`--dry-run` は更新予定を表示し、保存しません。親の種類・本文・選択肢・推奨を同値でも指定し、更新後が`decide`なら、全状態でC62の判断材料を検査します。未指定欄は保持し、選択肢は指定すると全置換します。推奨キーと理由は必ず同時に指定します。題名や期限だけの変更は対象外です。サブタスクのIDは`--title`と`--note`だけです。親の種類だけを変えると選択肢と推奨は残ります。判断を確認に変えて両方を外す例は `spec-dock todo update ID --kind check --clear-options --by agent` です。`--clear-recommendation` は選択肢を残し、推奨キーと理由だけを外します。更新後が `decide` の場合や、解決時の選択を失う場合は解除できません。回答が未回収の間は更新できず、回収後は選択肢と推奨の値を変えられません。 | カタログの`todos/` |
| C66 | `todo done` | `ID [--choice KEY] [--note TEXT] [--record PATH\|URL] [--include-subtasks] [--expect-collection UUID] [--by] [--role]` | 完了にし、答え（`resolution`）と経緯を書きます。開いたサブタスクがあれば`TODO_SUBTASKS_OPEN`で止まります。ファイルは動かしません。 | カタログの`todos/` |
| C67 | `todo snooze` | `ID --until WHEN [--due WHEN] [--note] [--by] [--role]` | 指定の時刻まで既定の一覧から隠します（サブタスクは延期しません）。 | カタログの`todos/` |
| C68 | `todo cancel` | `ID --reason TEXT [--include-subtasks] [--expect-collection UUID] [--by] [--role]` | 理由つきで取り消します。 | カタログの`todos/` |
| C69 | `todo reopen` | `ID [--due WHEN] [--note] [--by] [--role]` | 閉じたタスクかサブタスクを開き直します。前の答えは経緯に残ります。 | カタログの`todos/` |
| C70 | `todo check` | 共通optionのみ | `todos/`の全部のファイルを、Pythonの検査と、`cue`（v0.17.1以上）があれば`cue vet`で確かめます。有効な親（`open`、`snoozed`）に本文がないか、`decide`で選択肢が2つ未満か推奨がないと、親ごとに`TODO_CONTENT_MISSING`を1件返します。警告だけなら終了0です。誤りはファイル、欄、出どころつきで、終了コード7（`TODO_CHECK_FAILED`）です。`cue`がなければ`TODO_CUE_SKIPPED`を警告してPythonの検査で決めます。 | 読取りのみ |
| C71 | `todo settings` | 共通optionのみ | 件数の目安と既定の期限の、効いている値と出どころ（初めの値、利用者の設定、リポジトリの設定）を示します。チェックアウトの外でも動きます。 | 読取りのみ |
| C72 | `pr link` | `--branch NAME [--no-close]` | 通常は一意な Issue の Closes 行、途中や対象外なら Refs 行または空行と spec-dock:no-close を提案します。 | 読取りのみ |
| C73 | `pr gate` | `--repo OWNER/REPO --pr N` | 開いた PR の関連付け、競合、依存、通常完了の仕様を再取得します。合格は終了値 0、規則違反は 3、観測不能は 5 です。マージ前に最終文面も照合します。 | 読取りのみ |
| C74 | `canonical unregister` | `--catalog PATH [--state-root ROOT] [--dry-run] [--yes] [--json]` | 廃止した登録の絶対パスを指定します。リポジトリ外で実行でき、`--project`、`--expect-current`、`--expect-backend` は使えません。 | 既定は予行。予行なしの `--yes` で登録1行と同期状態だけを削除。自動退避なし。[事前確認と復旧](canonical.md#廃止した登録を外す) |
| C75 | `experiment create` | `ID ISSUE --path ABS --base SHA [--yes]` | 同じcloneの普通のチェックアウトから、統括が実験を1つ作ります。保存済みの構造で引いたIssueと祖先の通常ファイルを、`spec-dock/canonical`のHEADと同じ`--base`の木から、新しいdetachedのworktreeの中のremoteのない独立したGit（sidecar、`spec-dock/.agent/experiment-spec`）に写して初期コミットし、印と`spec-dock/initiatives`のリンクを置きます。`--yes`なしと`--dry-run`は計画だけです。GitHubに接続しません。本稼働の編集はcwdを実験のworktreeとするCodexのworkspace-writeで、実効の権限を確かめてからだけです（[canonical モードの使い方](canonical.md)の「実験のworktree」）。 | 新しいworktreeとその管理情報、sidecar、clone内の`spec-dock-experiments/v1/records/` |
| C76 | `experiment list` | 共通optionのみ | このcloneの実験の記録をIDの順に、状態（`ready`、`missing`、`invalid`、`creating`、`removing`）と編集の状態つきで返します。記録がなければ空の一覧です。 | 読取りのみ |
| C77 | `experiment show` | `ID` | 1つの実験のID、Scope、worktree、sidecarの実パス、Base、初期コミット、状態、編集の状態（`committed`、`staged`、`unstaged`、`untracked`、`ignored`）を示します。 | 読取りのみ |
| C78 | `experiment diff` | `ID` | `ready`の実験の、初期コミットから今のファイルまでの版1のパッチ（削除と置き換えのJSONの操作の列）を返します。Gitのindex、object、ファイルを変えません。 | 読取りのみ |
| C79 | `experiment remove` | `ID --path ABS [--save\|--discard] [--yes]` | 照合できた1つの実験のworktreeとsidecarだけを消します。編集があれば`--save`（cloneの中の`spec-dock-experiments/v1/saved/ID/`に記録の写し、パッチ、sidecar全体を保全）か`--discard`が要り、製品の変更があればどちらでも止まります。`--save`の計画と結果は保全先を`saved_ref`（`base`は`git_common_dir`、`relative`は`spec-dock-experiments/v1/saved/ID`、`experiment_id`）と`disposition`で示し、秘匿で形の変わる場所では`saved`・`identity`・効果の対象を`null`にします（cwdや保全なしの意味ではありません）。確かめてから同じ指定に`--yes`を加えます。古い出力から回収する手順は[canonical モードの使い方](canonical.md)の「旧表示からの回収」です。`git clean -ffdx`や`git worktree remove --force`では印と仕様が保全なしに消えます。 | 保全先、worktreeとsidecarの削除、記録 |
| C80 | `experiment compare` | `ID` | 同じcloneの普通のチェックアウトから、`ready`の1つの実験について、開始時の正本（Base）、今のローカルの正本のHEAD（Current）、実験の今の中身（`experiment diff`と同じ最終状態）を、対象Issueと祖先の範囲でパスごとに比べます。各行は`unchanged`、`current_only`、`experiment_only`、`same_change`、`conflict`のどれかと、採れるか（`eligible`）とその理由です。採れるのは、実験だけが変えた対象Issue直下の`requirement.cue`、`design.cue`、`plan.cue`だけです。比べた結果を固定する`comparison_sha256`を返します。競合も比べた結果で、終了コードは0です。本文は出しません。通信せず、同期を頼みません。`--yes`は使えません。 | 読取りのみ |
| C81 | `experiment adopt` | `ID --decision ABS [--review ABS] [--yes]` | 統括の採否の記録（`--decision`）で選んだ文書だけを今の正本に重ねた候補を、3文書まとめて`scope check`相当で検査し、変わる受け入れ条件（`acceptance_changes`）と審査の鍵（`review_key`）を返します。`--yes`なしと`--dry-run`は計画だけです（`--offline`は計画だけで使えます）。実行には、`review_key`に合う独立者の審査の記録（`--review`）と`--yes`が要ります。実行は排他の中ですべてを照合し直してから、選んだ文書を1つずつ置き換え、1つの変更の束にして、通常の同期で保存とpushを確かめ（最大180秒）、保存版と候補が同じことを確かめてから成功を返します。両側の別の変更（`conflict`）が1つでもあれば計画から止まります。2つの記録は、実験、正本、Gitの管理の外にある、所有者だけが読める絶対パスのファイルです。 | 選んだIssueの文書、カタログの変更の束、通常の同期 |
| C82 | `experiment request` | `ID --stdin [--yes]` | 同じcloneの普通のチェックアウトから、統括が通常の依頼に添える実験の条件（頭の項目、七欄、統括の確認）の一版を、標準入力のJSONで固定します。実験の作成の前でも固定でき、予約も作成もしません。版は1から1つずつ増やし、同じ版を上書きしません。七欄がそろっても許可にはならず、結果は常に`execution_authorized: false`で、今は提案で止めます。 | このcloneの非公開の履歴に1行 |
| C83 | `experiment record` | `ID --stdin [--yes]` | 最新の依頼の版に対する判断を1件、標準入力のJSONで追記します。測定の判断（`measurement`）は登録済みで`ready`の実験と一致する依頼だけ、停止の判断（`stop`）は履歴にある依頼に未照合のまま結び付けます。判断は許可にならず、実験を始めません。 | このcloneの非公開の履歴に1行 |
| C84 | `experiment history` | `ID [--ref H]` | その実験IDの履歴を保存の順に、または行のsha256がHの1件（判断ならその依頼を先に）を返します。実験を消した後も読めます。過去に入力された値で、今の実験との一致や許可を示しません。 | 読取りのみ |
| C85 | `work pause` | `ID (--yes または --dry-run)` | open の Initiative・Epic・Issue の作業中ラベルだけを外し、一致する選択を解除します。担当者・ブランチ・仕様を保ち、保存や同期を要求しません。dry-run は予定だけを示します。 | GitHub の spec-dock:in-progress、選択、active link |
| C86 | `todo collect` | `ID [--expect-revision HEX]` | このチェックアウトの親の最新回答を agent として回収し、open に戻します。REF・子・横断指定・主体指定はできません。成功した`data.result`の`todo.history[derived.answer_index].note`と`derived.collection_id`を組で保持し、反映後に`todo done ID --by agent --expect-collection UUID --record PATH`で閉じます（下の「回答と回収」）。 | カタログの`todos/` |
| C87 | `dashboard sender` | `--set HANDLE \| --clear` | Dashboardで答えた親の担当にOrcaで知らせるときの、専用の送信元を全登録先に共通で設定（`--set`）か解除（`--clear`）します。どちらか1つだけを指定します。HANDLEは`orca_session_id:`と8-4-4-4-12桁の16進のUUID、または`term_`と英数字・`_`・`-`の1〜128文字だけです（前後の空白も不可）。本人が送信を許した専用の送信元を指定し、所有と稼働は設定する人が確かめます。書く先は状態の置き場の`dashboard/orca-sender.json`だけです（`$XDG_STATE_HOME/spec-dock`、なければ`~/.local/state/spec-dock`。`--state-root`はありません）。サーバーは保存のたびに自分の状態の置き場の同じ道を読み直すので、同じ利用者で実行し、`dashboard serve --state-root ROOT`で動かすサーバーには、`ROOT`が`<親>/spec-dock`なら`XDG_STATE_HOME=<親>`を付けて実行します。設定は次の保存から効き、起動し直しは要りません。`--clear`はそのファイルだけを消し、なくても成功します。成功は終了コード0で、`configured`（`true`か`false`）と絶対の道を示します（`--json`では`data.result`の`configured`と`path`）。設定した値は出力しません。`--dry-run`は予定だけを示して書きません。引数の誤り（両方、どちらもない、形の違うHANDLE）は終了コード2で、元の値を残します。書けなければ`DASHBOARD_STATE_UNREADABLE`（終了コード3）です。設定の操作はOrcaに知らせません。未設定なら回答は保存し、Orcaを起動せずに`sender_not_configured`を記録して、画面に「未送信（送信元未設定）」と示します（下の「回答の通知」）。 | 状態の置き場の`dashboard/orca-sender.json` |
| C88 | `todo summary create` | `--title TITLE --purpose TEXT [--entry NUMBER=REF]... [--by WHO] [--role ROLE]` | まとめを作ります。 | カタログの`summaries/` |
| C89 | `todo summary edit` | `ID [--title TITLE] [--purpose TEXT] [--add NUMBER=REF]... [--remove REF]... [--move NUMBER=REF]... [--by WHO] [--role ROLE]` | 項目を追加・削除・移動します。 | カタログの`summaries/` |
| C90 | `todo summary list` | `なし` | まとめを一覧にします。 | カタログの`summaries/` |
| C91 | `todo summary show` | `ID` | 残りと次の項目を示します。 | カタログの`summaries/` |

`active clear` はこの作業ツリーの選択だけを解除し、GitHub に作業中の印を残します。途中で休むときは、開始・終了処理が終わり、他の PC で作業していないことを確かめてから `spec-dock work pause iss-3 --yes` を実行します。選択が空でも使えます。別の Scope を選択中か、同じ clone の他の worktree で対象を選択中なら停止します。再開には `spec-dock work start iss-3 --branch iss-00003` のように既存のブランチを指定します。完了するときは `work finish` で仕様の保存を確認して閉じます。休止に失敗したら自動で再送せず、GitHub、`spec-dock scope show iss-3 --json`、各 worktree の `spec-dock active show --json` を照合します。

実験（C75〜C79）のエラー：知らないIDは`EXPERIMENT_NOT_FOUND`（4）、不正・重複・不整合・保全が要る・競合は`EXPERIMENT_BLOCKED`（3）、I/OとGitの障害は`EXPERIMENT_IO_FAILED`（5）。一部を変えてから止まれば同じコードで`partial`（6）。実験の中では5つとも`CANONICAL_EXPERIMENT_CHECKOUT`（3）です。

実験（C80とC81）のエラー：知らないIDは`EXPERIMENT_NOT_FOUND`（4）。古い比較値、両側の別の変更、未保存の変更、記録・審査・候補の検査に通らない、秘匿で値が変わるときは`EXPERIMENT_BLOCKED`（3）、I/OとGitの障害は`EXPERIMENT_IO_FAILED`（5）で、どれも何も変えません。保存を確かめられなければ`CANONICAL_SAVE_UNCONFIRMED`、保留があれば`CANONICAL_SAVE_HELD`です。置き換えてから止まれば`partial`（6）で、置き換えた文書、変更の束の名前、確かめた版を返します。実験の中では2つとも`CANONICAL_EXPERIMENT_CHECKOUT`（3）です。手順は[canonical モードの使い方](canonical.md)の「正本と比べて採る」にあります。

実験（C82〜C84）のエラー：引数の誤りは2。登録のない測定の判断、履歴のない判断、履歴のない`history`、ない`--ref`は`EXPERIMENT_NOT_FOUND`（4）。入力の不備、版・登録の不一致、登録を要する操作での未完了・`removed`、危険な置き方、破損、秘匿で値が変わる、排他の競合は`EXPERIMENT_BLOCKED`（3）、I/OとGitの障害は`EXPERIMENT_IO_FAILED`（5）で、どれも何も変えません。公開の後で止まれば同じコードで`partial`（6）です。自動で再送せず、`experiment history`で直前の版と行を突き合わせます。実験の中では3つとも`CANONICAL_EXPERIMENT_CHECKOUT`（3）です。手順は[canonical モードの使い方](canonical.md)の「提案と判断の記録」にあります。

ARTIFACT_SCOPEの@rootはArtifact所有者だけで、Scope作成/Startの対象ではありません。通常操作はworkspaceの版4の新writer宣言を検証します。help/version/completion、raw doctor、installation、canonical check、canonical unregisterは各leafの限定的なcontextを使います。

## macOS の常駐ジョブの保護

`canonical link`（予行を含む）、最後のジョブを消す `canonical remove`、`dashboard service install` と `uninstall` は、本人の HOME と正規の `~/Library/LaunchAgents`、既定の状態の置き場か同じジョブに記録済みの置き場を確認します。plist 自体のリンクや新しい独自の置き場は使えません。`LAUNCHD_CONTEXT_MISMATCH`（終了3）なら本人の HOME と従来の設定に戻して再実行します。`work start` などの後続リンクでは警告になり、本体の成功と選択は残ります。

一時 HOME では launchd を隔離できません。再現には隔離したクローンと `canonical link --no-schedule` を使います。pytest では実サービス管理コマンドを照会も含めて遮断します。子プロセスにも試験環境を継承し、手動再現では管理コマンドを記録用の偽物に差し替えてください。

## 依存の循環を調べて解消する

構造の図の上部に「依存が循環しています」と出たら、そのリポジトリで次の順に確かめます。図で隠れている行、完了・取りやめの Scope も対象です。

1. `spec-dock workspace sync --source github --json` で構造を取り直します。循環があると終了7でも結果が返ります。`data.findings` から `DEPENDENCY_CYCLE` を探し、`details.members`（一周する番号のまとまり）と `details.edges`（その中の関係）を読みます。
2. 各辺は `from` が `to` を待つ向きです。`kind=child` は親が子の完了を待つ関係で、`declared_by` は `null` です。`kind=dependency` では `declared_by` が実際に前提を宣言した番号です。継承した場合は `members` の外の祖先のこともあります。
3. たとえば宣言元が Issue #7、前提が Issue #8 なら、`spec-dock dependency list iss-7 --view declared` で確認し、不要な場合だけ `spec-dock dependency remove --from iss-7 --to iss-8` で外します。別の循環が残っていても外せます。
4. `spec-dock workspace sync --source github` で再取得し、`spec-dock workspace validate` で全体を確認します。解消を観測すると診断と図の通知が消えます。取得に失敗したときは接続を直して取り直してください。観測できないときに指摘がなくても、解消したとは限りません。

### 同期の結果の読み方

どちらの同期も保存済みの構造を使うときがあります。`details.fetched_at` と `details.stale` で観測時点と古さを確認します。循環だけなら単発の結果は `partial`、終了7、`error.code=DEPENDENCY_CYCLE` です。

- `workspace sync` は既定で表示用の構造を使い、`--offline` では保存済みの構造だけを使います。循環があっても他の Scope や worktree、集計は残り、`data.complete` は `false` です。`--dry-run` や `--allow-invalid` でも終了7です。worktree の指摘もあれば `SYNC_INCOMPLETE` が優先します。
- `canonical sync`（`--registered` を含む）は保存、取り込み、push を続けます。`data.repositories[].findings` でリポジトリごとの循環を、`data.catalogs` と `effects` で保存と push の成否を確認します。カタログの一時停止や失敗があればその復旧案内と終了値（効果なしは3、ありは6）が優先します。循環だけでカタログは一時停止しません。`--loop` はその回のエラーを記録して次の回を実行します。

### 追加と移動を止める条件

`dependency add` と `scope move` は `--dry-run` でも GitHub の構造全体を取り直します。観測の記録は更新されることがあります。自分自身・祖先・子孫への禁止された依存が新たに生じる場合（`DEPENDENCY_INVALID`）や、新しい循環経路ができる場合（`DEPENDENCY_CYCLE`）は GitHub を変更する前に `failed`、終了3、`PRECONDITION_FAILED` で止まります。理由は `error.message` に出ます。

- 追加では、宣言元・前提・継承する子孫のどれかが既存の循環の中にある場合も、待つ向きをたどって循環に届くか循環から届く場合も止めます。すでに継承している前提の直接宣言も対象です。同じ直接宣言の再指定は変更なしです。
- 移動では、移動する部分木全体の継承と、新旧の親が子の完了を待つ関係を付け替えた後の状態で調べます。同じ親の再指定や循環を解くだけの移動は、この検査で止めません。

## Start・Finishと排他

新規branchのStartには--base REF、既存branchの再利用には明示--branch NAMEとbase省略が必要です。GitHub照会は短いStart排他の外です。排他内で同cloneの予約を再観測し、checkoutから直接記録公開まで保持します。`branch switch`もcheckoutから確認までStart lockを保持し、active linkの書込みと排他します（--lock-timeout、既定5秒）。同じbranchの重複checkoutはGitが、同じIssue・ノードの重複選択はStart排他内の再観測（SCOPE_ALREADY_SELECTED、branch名ではなくScope IDとGitHub番号で比較）が防ぎます。Start lockはGit共通dirへのOS flockだけで、Gitへファイルや設定を書きません。SpecDockを経由しないGit操作と別cloneは排他の対象外です。通常編集、Artifact、Sync、Finish、migration、installationは共通Start lockを取りません。

同一direct target/branchのStartはunchangedです。別branchへ移った予約、破損/複数記録も重複検査から捨てません。active setは同じ妥当な直接対象の確認と閲覧用active linkの修復だけで、新規取得や親への切替は行いません。active linkは選択の正本ではなく、失敗してもwarningだけで選択の結果を変えません。clearはselectionだけ、FinishはGitHub完了を確認してから解除します。後から始まった別対象は消さず、元branchへ戻りません。

## ダッシュボードの要約の契約（`specdock.dashboard-summary/v1`）

`dashboard summary`とダッシュボードのサーバー（`/api/v1/r/<host>/<owner>/<name>/summary`）が返す要約の形です。項目を足すのは版を変えずに行い、消すか意味を変えるときは版を上げます。

| 項目 | 意味 |
|---|---|
| `schema` | `specdock.dashboard-summary/v1` |
| `repository` | `github.com/<owner>/<name>` |
| `fetched_at`、`stale` | 最後に GitHub の構造を確かめた時刻（UTC）と、30分を超えて古いか。時刻は、スナップショットの取得と、定期の同期の確かめ（probe。エラーが記録されていないとき）の新しいほう。構造に変化がなく取り直されない間も新しくなる（意味だけが変わり、欄の名前と型は同じ） |
| `counts` | `total`、状態ごとの数 `by_state`（`done`、`doing`、`blocked`、`ready`、`unknown`）、種類ごとの数 `by_kind`（`initiative`、`epic`、`issue` の各 `total` と状態ごとの数） |
| `completion_ratio` | 終わった数／全体の数（Scopeがなければ`null`） |
| `awaiting_merge`、`in_progress`、`ready`、`blocked` | ボードの列の一覧（推奨順）。各要素は`id`、`number`、`kind`、`title`、`state`、`reason`。`awaiting_merge`は`merge`（`mergeable`か`needs_fix`）を足します。`in_progress`はマージ待ちを除きます |
| `cleanup` | 片付けの候補（推奨順）。`reason`は候補の理由、`cleanup`は種類（`all_descendants_closed`、`closed_with_open_descendants`、`open_under_closed_parent`） |
| `anomaly_count` | スナップショットに記録された構造の異常の数 |
| `pull_requests` | PRの状態の確かさ：`status`（`fresh`、`stale`は直近の取得の失敗で前回の値、`unknown`は版1・未取得・30分超で使わない）、`fetched_at`、`error` |
| `paths` | 各Scopeの詳しい画面の道 `/r/<host>/<owner>/<name>/scopes/<ID>` |
| `hidden`、`server` | 表示から隠しているか（出すリポジトリの決まりの最終の値）、動いているサーバーの手元のURL（なければ`null`） |
| `todos` | 人のタスクの数：`status`（`ok`か`unavailable`）、`open`（閉じていない親のタスク。延期中を含む）、`blocking`（Scopeを止めている）、`overdue`（期限切れ）、`problem`（`unavailable`のとき`{code, message, next_step}`。`code`は`TODO_REPOSITORY_UNREADABLE`、`TODO_REPOSITORY_UNKNOWN`、`TODO_REGISTRY_UNREADABLE`）。サブタスクは数えません。読めないときの数は`null`です |

状態は`dependency check`と同じ着手の判定から決め、EpicとInitiativeだけ、開いた子孫に作業中の印があれば作業中にします。

## ダッシュボードのサーバーの契約

`dashboard serve`のサーバーが守る約束です。項目を足すのは版を変えずに行い、消すか意味を変えるときは版を上げます。画面の中のJSON（`/api/v1/r/…/structure`と`scopes/<ID>`）と、表示の切り替えの問い合わせは契約にしません。

- **画面の道**：`/`（トップ）、`/graph`（構造）、`/gantt`（工程表）、`/board`（ボード）、`/timeline`（時間の軸）、`/todos`（人のタスク）、`/settings`（全体の設定。埋め込まず、`?embed`付きは404、`frame-ancestors 'none'`）、`/r/<host>/<owner>/<name>/scopes/<ID>`、`…/todos/<ID>`。以前の1つのリポジトリの道は、そのリポジトリを選択に足して共通の画面を開きます。`/r/<host>/<owner>/<name>/`と`…/graph`は`/graph`の、`…/gantt`は`/gantt`のその場所を、`…/board`・`…/timeline`・`…/todos`は`/board`・`/timeline`・`/todos`を開きます。`/r/<host>/<owner>/<name>/scopes/<ID>`と`?embed=1`は変えません。
- **見るリポジトリ**　左上の「表示中 N / M リポジトリ」で選びます。選択と並び順は開いているページ（タブ）ごとに持ち、そのページの中では画面を切り替えても同じものを使います。「すべて選ぶ」「すべて外す」は全件に効き、「これだけ表示」は1つだけを選び、「一つ前の選択に戻す」で戻ります。トップの札は、選んでいないものも全部出します。4つ以上選んだときの構造と工程表は畳んで始まり、開いたものだけを読みます。範囲は構造と工程表で同じです。「全体」は保存せず、画面を離れるか読み直すと「いま」に戻ります。
- **リポジトリの並び順**　同じ一覧で、つまみをドラッグして同じ親の中を移動します。子孫も一緒に動き、外したものも並べられます。手動順では新しく登録したものが同じ親の末尾に加わります。「名前順に戻す」でも選択は残ります。人のタスクは「急ぎ順」と「リポジトリごと」を切り替えられ、「リポジトリごと」の並びはこの順です。
- **全体の設定**　単独のタブの上の帯の右端の歯車から開きます。登録した全リポジトリ（隠したものを含む）の「表示しない」を切り替えると、`dashboard hide`と`show`と同じ印を書き、このPCのダッシュボードを開くすべてのブラウザーで、次の取得からリポジトリの選択と全部の画面から消えます。登録と同期は続きます。設定のファイルで隠れた行、設定が読めないか食い違う行、クローンが2つある行、リポジトリを判別できない行は鍵を付けて変えられません。隠したものがあれば、リポジトリの選択の末尾に「表示しない N件（全体の設定）」が出ます。埋め込みでは歯車もこの行も出しません。
- 選択と並び順はページのURLの`repos`（外したもの）と`repos_order`（並び順）に入るので、読み直し、複製、ブックマークでも同じ表示になります。URLにないときはそのタブの前の選択、それもなければこのブラウザーで最後に変えた選択から始まります。ほかのページで変えても、開いているページは変わりません。新しいリポジトリは表示されます。外してもトップの札と直接のURLから開けるので、公開範囲を制限する場合は `dashboard hide` を使ってください。
- **文書**：`/r/<host>/<owner>/<name>/scopes/<ID>/doc`は、CUEのScopeの要件・設計・計画を、`scope render`と同じ描画でその場でHTMLにして返します（デザインシステムは`/ds/`、図の部品は`/vendor/`から読み、インターネットは要りません）。評価が通らなければ検査の結果だけのページ、`cue`がないか時間切れなら理由と次の1手のページを503で返します。`…/scopes/<ID>/doc/<道>`は、`requirement.md`、`design.md`、`plan.md`、`report.md`と、`artifacts/`と`discussions/`の直下の、名前に`adr-`を含む`.md`（ADR）を、デザインシステムの薄いページに包んで返します。ほかの道、リンク、ないファイルは404です。どちらも下の資料と同じ見出しで切り離します。結果は、描画が読むファイルの時刻と大きさが変わるまでサーバーのメモリに覚え、何も書きません。
- **API**：`GET /api/v1/repositories`、`GET /api/v1/r/<host>/<owner>/<name>/{summary|structure|scopes/<ID>|revision}`（`schema: "specdock.dashboard/v1"`）。`summary`は上の`specdock.dashboard-summary/v1`で、`dashboard summary`と同じ内容です（データがなければ同じコードで503）。APIにはCORSの見出しを付けません。`GET /api/v1/repositories`の各リポジトリには、`repository`から`problem`までの項目の後ろに、入れ子の親`parent`（同じ応答の`repositories`にある親のリポジトリの鍵か`null`）があります。親は、登録された main のチェックアウトの道が子のチェックアウトを中に持つ（道の部分で比べ、名前の頭が同じだけのものと同じ道は含まない）、いちばん近い出すリポジトリです。隠したリポジトリは親にならず、その中のリポジトリは外の出す祖先の子（なければ最上位）になります。クローンが2つのものと、`main_checkout`が絶対の道でない行のリポジトリは、最上位になり、親にもなりません。チェックアウトとカタログの道は返しません。0.9.5 だけで配った`tier`は、使う者がなく、0.9.6 で消しました（版の規則の例外）。
- **受け付けるもの**：`GET`、`HEAD`と、「見た」の口、回答の口、全体の設定の口の`POST`だけ（ほかは405）。回答の口`POST /api/v1/r/<host>/<owner>/<name>/todos/<親ID>/answer`は、「見た」の口と同じ`Origin`・`X-SpecDock-Dashboard: 1`・`Content-Type: application/json`の要求で、中身が`{text, revision}`だけのものを受け、読んだ版と一致するときだけ人の回答として保存します（版の違いは409 `TODO_ANSWER_STALE`）。`Host`が`127.0.0.1`、`localhost`、TailscaleのIP、MagicDNSの名前と待ち受けの番号の組でなければ421。全体の設定の口`POST /api/v1/settings/repositories`は、回答の口と同じ入口の検査（問い合わせや別表記の道は断る、見出しは1つずつ、`Content-Length`は1つの10進、64KiB超は413）を通った、中身が`{repository, hidden, revision}`だけの要求を受けます。印の排他の中で登録・設定・印を読み直し、行の`revision`が一致するときだけ印を付けるか消します（未知404、鍵の行と版の違いは409、読めないか排他を取れなければ503）。成功は200で、読み直した行を返します。`GET /api/v1/settings/repositories`は`X-SpecDock-Dashboard: 1`が要り、`Origin`があれば自分の起点だけを受けます。各行は`repository`（判別できない行は`null`）、`hidden`、`mark`、`locked`、`reason`（`config_hidden`、`config_invalid`、`ambiguous`、`repository_unknown`か`null`）、`revision`だけで、道は返しません。名前順で、設定で隠れた行は末尾です。`GET /api/v1/repositories`の`hidden_count`は、同じ読み取りで隠した（印か設定）既知のリポジトリの数です（印が読めなければ`null`）。
- **資料**：カタログのScopeのディレクトリの通常のファイルを`/r/<host>/<owner>/<name>/files/<ID>/<道>`から配り、すべての応答に`Content-Security-Policy: sandbox allow-scripts allow-popups; frame-ancestors <埋め込みの許可>`と`X-Content-Type-Options: nosniff`を付けます（リンク、`..`、ディレクトリは断ります）。`/ds/`（デザインシステム）と`/vendor/`（図の部品）だけに`Access-Control-Allow-Origin: *`を付けます。
- **枠の決まり**：通常の画面は`frame-ancestors 'self'`、`?embed=1`の画面と資料は`frame-ancestors 'self' http://127.0.0.1:* http://localhost:*`（Tailscaleで待ち受けるときは`http://<TailscaleのIP>:*`も）。`X-Frame-Options`は付けません。
- **在りかの記録（`specdock.dashboard-server/v1`）**：`<state_root>/dashboard/server.json`に`schema`、`urls.local`、`urls.tailscale`（なければ`null`）、`pid`、`version`、`started_at`。待ち受けを始めた後に書き、止まるときに消します。`pid`が生きていなければ古い記録です。二重起動は`dashboard/server.lock`で防ぎます。
- **隠す印（`specdock.dashboard-repositories/v1`）**：`<state_root>/dashboard/repositories.json`の`repositories: {<host/owner/name>: {hidden_at}}`。書くのは`dashboard hide`と`show`と、全体の設定の口だけです。
- **出すリポジトリの決まり**：出すのは「設定の値が出す」かつ「隠す印がない」リポジトリだけです。設定の値は、設定の3段の規則のとおり後の段が勝ちます：初めの値`true` < 利用者の設定の`dashboard.visible`（全体の既定）< 利用者の設定の`dashboard.repositories.<鍵>.visible`（鍵は`owner/name`か`github.com/owner/name`、大文字も受けます）< リポジトリの設定（カタログの根の`dashboard.json`、`{"schema": "specdock.dashboard-settings/v1", "visible": true|false}`）。リポジトリの設定が最も強く、`visible: true`は利用者の`visible: false`も上書きします。隠す印は、設定にかかわらず常に隠します。壊れた設定は飛ばさずに隠す側に倒します：利用者の設定のファイルが読めない、JSONでない、`schema`が違う、`dashboard`の節の形や値が違えば全リポジトリを、カタログの`dashboard.json`が壊れているか、同じリポジトリの2つのクローンの値（`visible`か、なし）が食い違えばそのリポジトリを隠します（`config.source`は`invalid`、理由は`dashboard list`の`config_problems [{layer, path, reason}]`）。`dashboard summary`と`todo list`の`hidden`も同じ値で、動いていない状態のサーバーが最初に読むのと同じに読みます（印が読めなければ隠します）。隠したリポジトリの直接のURLの次の1手は、印なら`spec-dock dashboard show <owner/name>`、設定なら`spec-dock dashboard list`と、直す設定のファイル（`edit <道>`）です。SpecDockは設定のファイルを作らず、書きません。
- **「見た」の記録（`specdock.dashboard-seen/v1`）**：`<state_root>/dashboard/seen.json`に、リポジトリごとに直近の5件（`seen_id`、`seen_at`、各Scopeの`{state, pr}`）。`POST /api/v1/r/<host>/<owner>/<name>/seen`は、`Origin`がサーバー自身の起点と完全に一致し、`X-SpecDock-Dashboard: 1`と`Content-Type: application/json`がある要求だけを受けます（ほかは403）。中身は読まず、サーバーがそのときのモデルから記録します。`structure?baseline=<seen_id>`はその記録と比べた変化を返します。
- **埋め込みの約束（`specdock.embed/v1`）**：知らせは`{source: "specdock"|"host", v: 1, type, …}`。親は枠の`load`のたびに`hello`を送ります。SpecDockは、`event.source`が親の窓で、起点が埋め込みの許可に合う`hello`を受けたら、その起点を覚えて`ready {repository, path, title, capabilities}`を返し、続けて今の画面の`navigated {path, title, scope}`を1回送ります。その後は画面を移るたびに`navigated`です。親は`navigate {path}`と`theme {scheme: "light"|"dark"|"auto"}`を送れます。SpecDockは`hello`の前は何も送らず、覚えた起点だけを`targetOrigin`にします。高さは親が決めます。

## ダッシュボードの常駐の契約

`dashboard service install`が入れる常駐の約束です（言い直した約束3：常駐は利用者が明示して入れたときだけ入り、`status`で見え、`uninstall`で何も残さず消えます）。

- **動かすもの**：`<spec-dock> dashboard serve --service --port <N> [--tailscale] --state-root <状態の置き場>`。`--service`は常駐のための内部の引数で、ヘルプには出しません。`--state-root`は前面の`serve`でも使えます（絶対の道）。
- **launchd**：ラベル`io.github.chemitaro.spec-dock.dashboard`、`RunAtLoad`、`KeepAlive`、`ThrottleInterval` 10、標準出力と標準エラーは`<状態の置き場>/dashboard/service.log`、`PATH`はgitとtailscaleの場所と`/usr/bin:/bin:/usr/sbin:/sbin`。`install`のときに`XDG_CONFIG_HOME`が絶対の道なら、それも常駐の環境に入れます（サーバーがCLIと同じ利用者の設定のファイルを読むため。systemdも同じ）。
- **systemd**：`${XDG_CONFIG_HOME:-~/.config}/systemd/user/spec-dock-dashboard.service`、`Type=simple`、`Restart=always`、`RestartSec=10`、`WantedBy=default.target`。出力はjournal（`journalctl --user -u spec-dock-dashboard`）。systemdのユーザーの管理が一時的に応えないときも、単位があれば`status`に見え、`uninstall`で外せます。
- **前面の`serve`との共存**：`--service`のサーバーは、ほかのサーバーが`dashboard/server.lock`を持っていれば終わらずに30秒ごとに取り直して待ち、そのサーバーが止まれば引き継ぎます。待っている間のSIGTERMでは終了コード0です。前面の`serve`は、常駐が動いていればそのURLを示して終わります。
- **Tailscale**：`--service --tailscale`で住所が得られなければ`127.0.0.1`だけで起動し、30秒ごとに住所を取り直して、得られたら待ち受けと`Host`の検査と埋め込みの許可と在りかの記録の`urls.tailscale`に足します。
- **版の更新**：サーバーは15秒ごとに入っているパッケージの版を読み直します。起動時に版を読めた`--service`のサーバーは、版が変わったとき、または版が読めず5秒後の読み直しでも読めなかったとき（別のPythonでの作り直しなど）に、在りかの記録を消して終了コード75で終わります（CLIのJSONは書きません）。版の変化からはおよそ15秒、パッケージが見つからなくなってからはおよそ20秒で終わり、launchdとsystemdが新しい版で起動し直します。前面の`serve`は動き続け、標準エラーに1回知らせ、`/api/v1/repositories`の`server`に`installed_version`と`restart_required: true`を出します。確かめてもパッケージが見つからないときの`installed_version`は`null`です。画面は60秒ごとにこれを読み、上の知らせの帯で起動し直しを促します。

## orca-web との連携

ダッシュボードの契約のうち、同じPCの orca-web との連携の約束です（稼働の印と「Orca で開く」、エージェントのタブ）。

- **orca-web との連携**：同じPCで動く orca-web（Orca のエージェントの稼働を読めるサービス）があれば、画面が orca-web を直接読み、構造の図の箱と枠、ボードの札、横の欄の見出しに、その Scope に対応する worktree にいるエージェントの稼働の印（orca-web の部品が描く種類のアイコン、状態の色、経過の `now`・`5m`・`3h`・`2d`）を出し、横の欄の見出しに「Orca で開く」のボタンを置きます。サーバーは orca-web を読まず、Orca の CLI も呼びません。
  - 場所：`http://<画面を開いたHostの名前>:<port>`（`127.0.0.1`で開けば`http://127.0.0.1:8791`、TailscaleのIP（例 `192.0.2.10`）で開けばその名前の8791）。利用者の設定`config.json`の最上位の節`orca_web`で変えられます：`{"schema": "specdock.config/v1", "orca_web": {"enabled": true, "port": 8791}}`（どちらも省けます。既定は`enabled: true`、`port: 8791`。`port`は1〜65535の整数）。変えると、起動し直さずに次の要求から効きます。
  - 連携が有効なとき、画面の`Content-Security-Policy`の`script-src`、`style-src`、`connect-src`、`frame-src`に、そのオリジンだけが足されます。`enabled: false`なら今のままで、orca-web に何も要求しません。`GET /api/v1/repositories`の`server.orca_web`（`{enabled, origin, port, problem}`）が画面に場所を伝えます。
  - 壊れた節（形や値の誤り）は連携しない側に倒れ、ほかの節（`dashboard`、`todo`）には影響しません。理由は`server.orca_web.problem`と`dashboard list`の`config_problems`に出ます。`port`がダッシュボード自身の番号と同じときも連携しない側に倒れ、理由は`server.orca_web.problem`だけに出ます。
  - 前提：orca-web の`ORCA_WEB_READ_ORIGINS`に、SpecDockのオリジン（`http://127.0.0.1:47800`と、TailscaleのIPの同じ番号）が入っていること（orca-web の既定）。ほかのオリジンからの読みと部品の読み込みは orca-web が断ります。`localhost`やMagicDNSの名前で画面を開くと、orca-web がその名前を受けないため読めません。
  - 対応：Scope と worktree の対応は SpecDock が決めます（worktree のパスの一致、なければ同じリポジトリのブランチ名の一致）。親の Scope は自分のブランチの worktree があるときだけ印を持ち、配下を合算しません。
  - 見え方：印は対応した worktree にエージェントがいる Scope だけに出て、ほかは場所も空けません。印を押すと、その Scope の横の欄が開きます。「Orca で開く」は横の欄の見出しだけで、幅390px以下と`?embed=1`の画面には出ません。orca-web に届かない、Orca に届いていない、連携を切っているときは、印もボタンも出ず、図とボードは今までどおり動きます（届くようになれば、次の読み（10秒ごと）で出ます）。
  - 画面が読むもの：画面から orca-web への要求は、要約の読み（`GET /api/worktrees/summary`）と、`/embed/`の下の部品（`.js`と`.css`）の読み込みだけです。チャットは、エージェントのタブの枠の中の orca-web の画面が読み書きします（下）。

### エージェントのタブ

横の欄と詳しい画面の共有のタブの2番目（説明資料の次）に「エージェント」のタブ（キー`agents`）があり、その Scope に対応した worktree のエージェントを選んで、orca-web の詳細とチャットをその場で使えます。

- **出す条件**（上から順）：(1) 連携を切っていて（`enabled`が false）、設定の問題がない → 出さない。(2) その Scope に SpecDock の worktree の記録がない → 出さない（要約の Issue の番号や名前で推し量らない）。(3) 設定の`orca_web`の節が壊れているか、orca-web を読んでいる・届かない・Orca に届いていない・Orca を読み始めたところ → 出して、中に理由の知らせを示す。(4) 要約を読めた：対応した worktree のエージェントが1人以上いる → 出す。0人でも、その Scope の選びか、いなくなった覚えがあれば、知らせのために出す。ほかは出さない。数の札は、理由の知らせがないときの、対応した worktree のエージェントの数です。タブが出なくなったら、既定のタブを示します。
- **選び**：タブの上の1行の帯に、エージェントを稼働の印・種類・ブランチで並べます（入りきらなければ横に動き、折り返しません）。1人なら押さずにその人を選んで開き、その選びを覚えます。2人以上なら切り替えから選びます。選びは、横の欄では欄の中（ページの URL を変えない）、詳しい画面では問い合わせの`agent`に持ちます。自動の選びは履歴を増やさずに問い合わせを書き換え、人が選ぶと普通の移動になります。問い合わせに`agent`がなく、その Scope で最後に開いた相手を開いたときも、その相手を問い合わせ（横の欄では欄の中）に書くので、帯の今の相手を押しても枠は読み込み直されません。横の欄の足の「詳しい画面」と「新しいタブで開く」は、欄の今の選びを、なければ同じ Scope の覚え（最後に開いた相手）を、欄がどのタブを見ていても`agent`として持ちます。どちらも、その相手がいなくなったと画面が知っていれば`gone:<id>`として持つので、その相手が戻った後に新しいタブで開いても開きません。エージェントのタブを描くときだけ覚え、ほかのタブを見ている間は書き換えません。覚えた選びは、人が選び直すまで、ほかのエージェントに自動で移りません。
- **いなくなったとき**：選んだエージェントがその Scope の対応した worktree にいなくなったら、枠を外して「選んでいたエージェントはいなくなった」と示し、切り替えに戻します（残りが1人でも自動で開きません）。いなくなったことは、別の Scope を示すまで画面の中で覚え、同じ id が戻っても、戻る操作、欄から詳しい画面への移り、欄の閉じと開き直しでも開きません。人がその Scope で選ぶと覚えを捨てます（修飾キー（Ctrl・Cmd・Shift・Alt）つきの押しで新しいタブに開くときは、元の画面の覚えを変えません）。ページを読み込み直したときは、問い合わせの`agent=gone:<id>`だけが残ります。Scope を変えると、前の Scope の枠を外します。
- **送信**：送信は orca-web の枠（`/embed/agent?id=…&theme=light|dark`）の中だけで行われます。SpecDock の画面は orca-web の書き込みの口（`/api/token`、`/api/send/`、`/api/open`、`/api/settings`）を呼ばず、枠に本文・トークン・宛先を渡さず（`postMessage`を使わない）、送れるかを上書きも隠しもしません。送信は orca-web の設定の`sendEnabled`（既定は止まっている）で止められ、止まっているときの理由は orca-web の画面が入力欄の下に示します。
- **枠**：枠の`sandbox`は`allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox`で、`allow-forms`と`allow-top-navigation`系は付けません。`allow-same-origin`は orca-web の送信の守りと会話の口が同じオリジンを前提にするためで、枠の文書は SpecDock と別のオリジンです。枠の`title`に種類とブランチを書き、送る前に相手の worktree を確かめられます。同じ Scope・同じエージェント（id、種類、ブランチ）・同じ明暗の間は、描き直しでも枠を読み込み直さず、書きかけの本文は消えません。明暗を変えたときと、選んだエージェントの種類かブランチが変わったときは置き直します。
- **枠の中の移り**：orca-web の iss-00037 で、埋め込みの中の同じ iframe への移りはなくなった（埋め込みのエージェントの画面のリンクは新しいタブで開く）。二重の守りとして、枠が2回目に読み込まれたら（中のリンクで別の相手の画面に移ったとき）、枠を外して知らせ、「選んだエージェントに戻す」を示します。

知らせの言葉と`data-code`：

| `data-code` | 言葉 | 意味と次の1手 |
| --- | --- | --- |
| `orca-loading` | orca-web を読んでいる | 画面が orca-web の部品と要約を読み始めたところ。待つ |
| `orca-unreachable` | orca-web（<オリジン>）に届かない | orca-web の部品か要約を読めない、または要約の形が違う。orca-web が動いているか、orca-web の`ORCA_WEB_READ_ORIGINS`がこの画面のオリジンを許しているかを確かめる。直れば次の読み直し（10 秒）で前の選びに戻る |
| `orca-shape` | orca-web の要約のエージェントの項目の形が違う（N件） | 対応した worktree のエージェントの項目がどれも、または選んだ相手の項目が、`detail`がその`id`の`/embed/agent?id=`を指さないなどで使えない（worktree の`agents`が並びでないときも、形の違う1件に数える）。いなくなったとは決めず、選びを変えない。orca-web の版を確かめる。一部だけなら使える項目を出し、帯に「形の違う N件は出していない」と示す |
| `orca-orca-unreachable` | orca-web は動いているが、Orca に届いていない | orca-web の要約の`connection.state`が`unreachable`。Orca を確かめる |
| `orca-orca-starting` | orca-web が Orca を読み始めたところ | `connection.state`が`starting`。待つ |
| `orca-config` | 設定の orca_web の節を読めない：<理由> | 利用者の設定`config.json`の`orca_web`の節が壊れている。`spec-dock dashboard list`の`config_problems`に道が出る。直すと、サーバーを起動し直さずに次に開いた画面から効く |
| `orca-embed` | 埋め込みの画面ではチャットを開けない | `?embed=1`の画面では枠を置かない（orca-web の`frame-ancestors`が埋め込み先を許さない）。リンクで SpecDock を新しいタブで開く |
| `orca-agent-gone` | 選んでいたエージェントはいなくなった | 選んだエージェントが要約の対応した worktree にいない。帯から選び直す（書きかけの本文は失われる） |
| `orca-agent-choose` | エージェントを選ぶ | 2人以上いて、まだ選んでいない。帯から選ぶ |
| `orca-agent-drift` | 選んだのと別のエージェントに移ったので閉じた | 枠の中のリンクで別の相手の画面に移った。「選んだエージェントに戻す」で戻す。移った先の相手と話すときは、Orca で開くか、その相手の Scope のタブで選ぶ |

連携を止めるときは`config.json`に`"orca_web": {"enabled": false}`を書きます（タブも印も消え、画面は orca-web に何も要求しません）。送信だけを止めるときは、orca-web の設定の`sendEnabled`を false にします。

## VS Code で開く

Scope の横の欄の「Open（VS Code で開く）」を押すと、使える最初の worktree が、押した端末の VS Code で開きます。このボタンは orca-web の設定にかかわらず使えます。

- **設定**：利用者の `config.json` の最上位に `"vscode": {"enabled": true, "ssh_host": null}` を書けます。節と各項目は省けます。既定は有効で、SSH の接続先は自動で決まります。設定の変更は次の要求から効きます。節の形や値に誤りがあるとボタンは消え、理由は `dashboard list` の `config_problems` と API の `server.vscode.problem` に出ます。
- **開き方**：サーバーは接続元の TCP アドレスを見て、ループバックまたはホスト自身の Tailscale アドレスならホストの VS Code で、それ以外なら Remote-SSH で開くリンクを返します。リモートの接続先は `ssh_host` → ダッシュボードを開いた `Host` の名前 → MagicDNS → Tailscale の IPv4 の順で選びます。`Host` の名前はポート番号を除き、ホストの Tailscale の IPv4 か MagicDNS と一致する場合に使います。たとえば `192.0.2.10` で開くとその IP を、`host.example.ts.net` で開くとその名前を使います。`ssh_host` にはホスト名、SSH の設定の別名、IPv4 を指定でき、必要なら `user@` を付けます。
- **表示されない場合**：`enabled: false`、使える worktree がない、worktree の記録を読めない、幅 390px 以下、埋め込み画面（`?embed=1`）、リモートで接続先が決まらない場合は、ボタンが出ません。接続先が決まらない場合もホストではローカルの worktree を開けます。
- **端末の準備**：押す端末に VS Code を入れます。別の端末から開くには Remote-SSH 拡張を入れ、Tailscale 経由でホストへ SSH 接続できるようにしておきます。初回の接続でプラットフォームを聞かれたらホストの OS を選びます。作業中のウィンドウを保ちたいときは `window.openFoldersInNewWindow` を有効にすることを勧めます。ブラウザーや VS Code の確認が出たら、接続先を確かめてから開きます。

## 人のタスクの契約（`specdock.todo/v1`、`specdock.todo-list/v1`）

`todo`のコマンドが書くのは、そのチェックアウトのリポジトリのカタログ（`spec-dock/initiatives/todos/`）だけです。読むのも同じカタログですが、`todo list --all-repositories`／`--repository`と`todo show <REF>`は、このPCの登録簿にある全カタログの`todos/`を読みます。どれもGitHubに要求を送らず、構造のスナップショットも取り直しません。Scopeの状態、`dependency check`、`work start`の判定は、人のタスクで変わりません（止めている印を示すだけです）。項目を足すのは版を変えずに行い、消すか意味を変えるときは版を上げます。

- **記録（`specdock.todo/v1`）**：`todos/<作った年月（UTC）>/t-xxxx.json`に1件1つ。閉じても動かさず、消しません。IDは`t-`と4文字（`0-9`と`i`、`l`、`o`、`u`を除く小文字。大文字の入力も受けます）、サブタスクは`t-xxxx.1`。欄は`schema`、`id`、`title`（1行、200文字まで）、`kind`（`decide`、`check`、`operate`、`act`、`todo`、`checklist`）、`status`（`open`、`answered`、`snoozed`、`done`、`cancelled`）、`created_at`、`updated_at`、`origin {by, role}`、`body`、`options [{key, text}]`、`recommendation {key, reason}`、`reply_to`、`effort`、`due`、`snooze_until`、`scopes {related, blocks}`、`links`、`tags`、`subtasks [{id, title, status, created_at, updated_at, resolution}]`、`resolution {at, by, role, choice, note, record}`、`history [{at, by, role, action, target, note, fields}]`。時刻はUTCの`YYYY-MM-DDTHH:MM:SSZ`。知らない欄は誤りにせず、書き換えるときに残します。型の定義はパッケージの`cue/todo/v1/todo.cue`（`#Todo`）です。
- **1件の結果**（`add`、`show`、`update`、`done`、`snooze`、`cancel`、`reopen`、`collect`の`data.result`）：`{todo, derived, ref, repository, path, warnings_detail, revision}`。`derived`は`effective_status`（延期の時刻を過ぎれば`open`）、`overdue`、`due_soon`（24時間以内）、`blocking`、`parent_closable`、`open_subtasks`、`subtask_counts`。`ref`は`<owner>/<name>/t-xxxx`。
- **一覧（`specdock.todo-list/v1`）**：`schema`、`generated_at`、`mode`、`filters`、`repositories [{repository, catalog, main_checkout, hidden, status, problem, counts {open, blocking, overdue, snoozed, answered, agent_parents {count, limit, source}}, invalid_files, conflict_copies}]`、`items [{ref, repository, path, derived, todo}]`。`filters`は受け取った絞り込みで、`repositories`は`--repository`の鍵の配列です。`mode`は、チェックアウトの中の`repository`（そのカタログの1行）か、集約の`all_repositories`（登録簿の全行。リポジトリ、`main_checkout`、カタログの順）です。`status`は`ok`（形の正しくない記録と衝突の写しは`invalid_files`と`conflict_copies`に並べ、ほかの記録は`items`に返します）、`unreadable`（カタログか`todos/`が読めない。`problem {code, message, next_step}`で、次の1手は`main_checkout`での`canonical link`）、`duplicate`（同じリポジトリの2つ目のクローン。`main_checkout`の道の順で最初の行だけを読みます）。`unreadable`と`duplicate`の行の`counts`は`null`です。`hidden`はダッシュボードに出さないか（出すリポジトリの決まりの最終の値）で、隠したリポジトリも集約に入ります。`repository`の分からない行は`repository`と`ref`が`null`です。集まるのはこのPCの登録簿に載ったカタログだけで、`canonical link --no-schedule`でリンクしたカタログは、そのチェックアウトの中の`todo list`で読みます。
`todo add`・`update`・`done`・`snooze`・`cancel`・`reopen` の `--by` は操作した者を示します。依頼先が本人でも、エージェントは端末や子・一括操作でも毎回 `--by agent` を付けます。人が省略できるのは標準入力が端末で、`--json`、`--non-interactive`、`--yes`（`-y`）をどれも使わないときだけです。`--dry-run` でも同じです。省略できない場合は `TODO_INVALID`（終了2）で保存せずに止まります。

- 人が端末で入力する例は `spec-dock todo add --title "請求先の確認"` です。
- 人の自動処理では `spec-dock todo add --title "請求先の確認" --by human --json` とします。
- エージェントが本文を直す例は `spec-dock todo update ID --by agent --body-file request.md --json` です。
- `todo list`・`todo show` と、agent として回収する `todo collect` に `--by` は付けません。Dashboard の回答と訂正は human として記録されます。

- **回答と回収**　親の履歴に `answered`（初回・追記）、`answer_edited`（訂正）、`answer_collected`（回収）を保存順に残します。前二者は human の `note` が原文で、回収は agent が直前の最新版を受け取った区切りです。回収の行だけに小文字 UUIDv4 の `collection_id` を付けます。旧 CLI は回答歴のある記録を読めないため、初回答前に全台の CLI と Dashboard を更新し再起動してください。訂正前の文も同期履歴に残り得ます。秘密は書かず、表示でマスクされた値は原文と照合します。
- **回答の通知**　`dashboard sender --set HANDLE`で専用の送信元を設定した利用者のサーバーは、Dashboardから親への回答・訂正・回収後の追記を保存し終えた後に1回だけ、保存した親の`reply_to`（`orca_session_id:`とUUID、または`bot:`と英数字で始まる64文字までの名前）へ、`orca orchestration send --environment local --from <送信元> --to <reply_to> --type handoff`で、リポジトリ、親ID、詳細のURLと定型文だけを送ります。答え、題名、自由記述は送りません。`--from`を省いて送る経路はなく、送信元の拒否でも省いて送り直しません。送れなくても回答は保存済みで、回答の口は200を返し、`notification {status, recorded}`を添えます。`status`は`accepted`（Orcaが受け付けた。回収ではありません）、`sender_not_configured`（送信元が未設定）、`sender_invalid`（設定のファイルが壊れている、リンク、権限の違いなど）、`no_target`（`reply_to`がない）、`unsupported`（対象外の`reply_to`）、`missing`（`orca`がない）、`launch_error`（起動できない）、`rejected`（`orca`が終了コード0以外）、`timeout`（2秒で打ち切り。届いたかは不明）、`unknown`（それ以外）です。結果は版ごとに状態の置き場の`answer-notifications/<revision>.json`に残し、同じ版の詳細の`GET`も`notification`を返します。記録がない・読めない版は`{status: "unknown", recorded: false}`です。保存の直後に記録できなければ、`recorded: false`で、画面は「記録できませんでした」を添えます。画面は回収待ちの親にだけ通知の欄を出し、受け付けられていなければ「担当は回収待ち一覧から確認できます」と添えます。`todo show`、`todo list`、`todo collect`の結果は`notification`を含みません。版も履歴も変えず、保存も送信も自動で再送しません。届いたかに関わらず、担当は回収待ち（`todo list --status answered`）を巡回して回収します。止めるときは`dashboard sender --clear`です。
- **探し方**　`todo list --status answered --all-repositories` で `repository` と `ref` を照合します。各行の `derived.answer_state` は none、pending、collected のいずれかです。最新版は `todo.history[derived.answer_index].note` で、位置は履歴全体の0始まりです。直近の回収 ID は `derived.collection_id` です。どちらも未発生なら null です。追記後も前の ID が残るため状態を先に確認してください。`counts.answered` は絞り込み前の回収待ち件数です。未完了数には含め、期限切れ・期限間近からは除きます。
- **版の照合**　対象のチェックアウトで `todo show ID` の履歴と `revision`（小文字16進64桁）を読み、`todo collect ID --expect-revision HEX` で一致する版だけを回収します。版を省くと排他中の最新版を受け取ります。`--dry-run` の予定の版と ID は未保存です。回収待ちの親と子は訂正・回収以外の変更ができません。初回答後は延期や問いの差し替えもできません。
- **反映後の完了**　回収後は追記できます。受け取った内容と実際の反映先を別途照合し、`todo done ID --by agent --expect-collection UUID --record PATH` で閉じます。`--record` は原文の参照先です。反映先や反映の事実は自動記録されません。取消は `todo cancel ID --reason TEXT --expect-collection UUID --by agent` です。未完の子は先に閉じるか `--include-subtasks` を使います。子の直接操作と未回答の親に回収 ID は指定できません。
- **復旧**　状態違反 `TODO_ANSWER_STATE`、版や回収 ID の不一致 `TODO_ANSWER_STALE`、配置不一致 `TODO_RECORD_MISPLACED`、対象の衝突 `TODO_CONFLICT_COPY` は終了3です。写しだけに回答がある場合は完了操作が通る可能性があります。写しと元を保全して統合し、検査が通るまで反映・完了を止めてください。`TODO_WRITE_INCOMPLETE`（partial、終了6）は置換確認済みなら効果が succeeded、不明なら unknown です。応答消失時も再送せず `todo show`、`todo check`、`canonical status` で履歴・衝突・同期状態を確認します。回収待ちと回収済みの両方を反映先と再照合してください。
- **設定の3段**：初めの値（`parent_limit` 20、`subtask_limit` 30、`default_due` `4h`）< 利用者の設定`$XDG_CONFIG_HOME/spec-dock/config.json`（なければ`~/.config/spec-dock/config.json`。`{"schema": "specdock.config/v1", "todo": {...}, "dashboard": {...}, "orca_web": {...}, "vscode": {...}}`）< リポジトリの設定`todos/settings.json`（`{"schema": "specdock.todo-settings/v1", ...}`）。鍵ごとに後の段が勝ちます。壊れた段は丸ごと飛ばし、`TODO_SETTINGS_INVALID`を警告します。同じファイルの`dashboard`の節は、ダッシュボードの契約の「出すリポジトリの決まり」に従い、壊れていれば飛ばさずに隠す側に倒します（`todo`の節の誤りはダッシュボードに影響しません）。`orca_web`と`vscode`の節は、それぞれ「orca-web との連携」と「VS Code で開く」の節に従い、壊れていれば対応する連携を無効にします。SpecDockは設定のファイルを作りません。
- **件数の目安**：開いている、エージェントが登録した、`checklist`でない親のタスクの数（`parent_limit`）と、1つの親の開いたサブタスクの数（`subtask_limit`）。超えても登録し、`TODO_LIMIT_EXCEEDED`を警告します。
- **エラーと警告**：`TODO_INVALID`（2、入力の誤り。`details.problems`、`details.missing`）、`TODO_NESTING_TOO_DEEP`（2）、`TODO_NOT_FOUND`、`TODO_ID_AMBIGUOUS`、`TODO_STATE_INVALID`、`TODO_SUBTASKS_OPEN`、`TODO_PARENT_CLOSED`、`TODO_RECORD_INVALID`、`TODO_SCHEMA_UNSUPPORTED`、`TODO_ID_EXHAUSTED`、`TODO_REGISTRY_UNREADABLE`（登録簿が読めない）、`TODO_REPOSITORY_UNKNOWN`、`TODO_REPOSITORY_UNREADABLE`（どちらも`show <REF>`）（いずれも3）、`TODO_REPOSITORY_INVALID`（2、`--repository`か`REF`の形の誤り）、`TODO_WRITE_INCOMPLETE`（6）、`TODO_CHECK_FAILED`（7）。警告は`TODO_LIMIT_EXCEEDED`、`TODO_SCOPE_UNKNOWN`、`TODO_SETTINGS_INVALID`、`TODO_CONFLICT_COPY`（中身を元のファイルに統合してから写しを消す）、`TODO_RECORD_INVALID`（一覧で読めない記録）、`TODO_FILE_UNKNOWN`、`TODO_CONTENT_MISSING`（`details`の`path`、`id`、`missing`、`next_step`で補い方を確認）、`TODO_CUE_SKIPPED`、`TODO_CUE_FAILED`、集約の`TODO_REPOSITORY_UNREADABLE`、`TODO_REPOSITORY_DUPLICATE`、`TODO_REPOSITORY_UNKNOWN`（登録簿にない`--repository`）。リンクがなければ、ほかのコマンドと同じく`CANONICAL_NOT_LINKED`（次の1手`spec-dock canonical link`）で何も書かずに止まります。

## 版の確認と変更の可否

本体（起動した `spec-dock` の版。`spec-dock --version`）と、対象 root の `spec-dock/system/spec-dock-version`（版印）をローカルで比べます。PATH の別の本体、最新のタグ、別 clone の版は見ません。版印は ASCII の数字3つ（`0` 以外は先頭ゼロなし）と末尾の LF 1つで、64バイト以内です。版の一致は変更の許可ではありません。凍結の台帳と切替の手順は[導入・移行・保全の「static資産の更新・削除」](migration.md#static資産の更新削除)に従います。

- 対象：`--project` は Git が示す正確な root、無指定なら cwd の属する root です。`installation` は `--target`（`init` は PATH）を使い、`--project` と食い違えば拒否します。cwd の旧版で別の正しい対象を止めません。実験の隔離、宣言の誤り・schema 3、対象の解決の拒否が先に出て、版の判定はそれを上書きしません。
- `installation show --project "$ROOT" --json`：`data.result` の `target`、`package_version`（本体）、`version_file`（検証した版印。読めなければ null）、`relation`（`match`／`checkout_older`／`package_older`／`undetermined`）、`reason`（通常 null。判定不能なら `package_invalid`／`missing`／`invalid`／`unsafe`／`unreadable`／`changed`）、`workspace`、`assets[].path` と `assets[].classification`（`current`／`known-old`／`missing`／`unknown`／`unsafe`）を読みます。版印の生の値や推し量った版からコマンドを組み立てません。
- 診断：版のずれは `SPEC_DOCK_VERSION_MISMATCH`、判定不能は `SPEC_DOCK_VERSION_UNVERIFIED` です。`details` は `location`（変更の停止のとき）、`commit`（固定したコミットのとき）、`target`、`path`、`expected`（本体）、`actual`（版印）、`relation`、`reason`、`next_step` です。text では stderr に `error [コード] location=… target=… package=… checkout=… 関係や理由。次の1手` の1行（閲覧は `warning [コード] …`）、`--json` では `specdock.cli/v2` の1つの外枠だけを stdout に出し、stderr は空です。
- 結果：閲覧と `installation show` は `warnings` に1回加え、元の成否、出力、ほかの警告を保ちます。変更の入口の停止は `failed`、終了3、`effects` が空で、`recovery.instructions` に同じ次の1手が1件です（再開・自動の巻き戻しなし）。操作を始めた後で止まったときは終了6（partial）で、実行済みの `effects` を残します。再送せず、`effects` と現物の HEAD、branch、選択、作成先、登録、保全物を照らします。
- `--yes`、`--offline`、CI の環境変数、`--dry-run` は停止を外しません。`next_step` は手順の案内で、更新の許可ではありません。共有先に台帳がないと確認できた場合と、正常な台帳に対象行がない場合は未凍結として進める。凍結・破損・矛盾・競合・確認不能なら変更を止める。確認できないときは統括（いなければ利用者）に照合を返す。改変がある場合も、案内された `installation update` も実行しません。

| 区分 | 対象 | ずれ・判定不能のとき |
|---|---|---|
| `utility` | `help`、`completion`（ほかに `-V`、`--version`、`-h`、`--help`） | project を求めず、そのまま動きます。 |
| `installation` | `installation init`、`installation show`、`installation update`、`installation uninstall` | init は比較しません（未導入の前提を確かめる）。show は比較値を返して警告します。update は本体が古い（`package_older`）か本体の版が不明（`package_invalid`）なら `--dry-run` でも資産の検査より前に止まり、旧版・欠損・同版は既存の検査へ進みます。uninstall は通常の変更と同じに止まります。 |
| `diagnosis` | `workspace doctor --raw` | 宣言を解釈できないときは元の診断を返します。宣言が読めれば下の `read` です。 |
| `commit` | `canonical check` | 検査するコミットの版印だけを見ます。既知の旧版だけなら警告で終了0、資産の違反は `CANONICAL_CHECK_FAILED`（終了7）です。 |
| `independent` | `canonical sync --registered`（`--loop` を含む）、`canonical unregister`、`pr link`、`pr gate`、`todo list --all-repositories`、`todo list --repository`、`todo show`（完全な参照）、`dashboard list`、`dashboard sender`、`dashboard serve`、`dashboard service install`、`dashboard service status`、`dashboard service uninstall`、`dashboard summary`、`dashboard hide`、`dashboard show`（名前を指定） | 作業ツリーの版を読まず、既存の個別の保護だけが効きます。登録先の版の差でサービスを止めず、配布物だけでは再起動しません。 |
| `settings` | `todo settings` | 対象を解決できたときだけ警告します。対象のない利用者の設定は続きます。 |
| `read` | `todo summary list`、`todo summary show`、`scope list`、`scope show`、`scope check`、`scope render`、`active show`、`branch show`、`canonical status`、`dependency list`、`dependency check`、`artifact list`、`artifact show`、`experiment list`、`experiment show`、`experiment compare`、`experiment diff`、`experiment history`、`worktree list`、`worktree show`、`workspace sync`、`workspace validate`、`workspace doctor`、`dashboard summary`、`dashboard hide`、`dashboard show`（名前を省略）、`todo list`、`todo show`（この checkout の記録）、`todo check` | 警告を1回加えて続けます。 |
| `change` | `todo summary create`、`todo summary edit`、`scope create initiative`、`scope create epic`、`scope create issue`、`scope import github initiative`、`scope import github epic`、`scope import github issue`、`scope edit`、`scope move`、`scope close`、`scope reopen`、`scope delete`、`active set`、`active clear`、`work start`、`work pause`、`work finish`、`branch create`、`branch switch`、`dependency add`、`dependency remove`、`artifact create`、`artifact import file`、`experiment create`、`experiment adopt`、`experiment remove`、`experiment request`、`experiment record`、`worktree create`、`worktree bootstrap`、`worktree remove`、`canonical link`、`canonical sync`（単独）、`canonical accept`、`canonical restore`、`canonical resume`、`canonical remove`、`todo add`、`todo update`、`todo collect`、`todo done`、`todo snooze`、`todo cancel`、`todo reopen` | 入口（`source`）では実行の前に止まり、GitHub への要求、Git の変更、選択・正本・同期の状態の書込み、hook はありません。二つ目の対象は下の位置で止まります。 |

例外として、checkout が古く、作業先の全記録が物理識別子だけの不一致で、Git の追跡外かつ無視対象の場合は、静的更新なしに解除できます。作業者の停止と各 ROOT を確認し、`spec-dock active clear --project ROOT --all --dry-run --json` で予定と版の警告を確認後、`--dry-run` を `--yes` に替えます。Scope の最新構造を GitHub から読み、ローカル記録だけを解除します。リンクと GitHub の作業中表示は変更しません。旧版での作業開始には引き続き版を揃える必要があります。

止まる位置（`details.location`）：

- `source`：選んだ root の入口です。`branch create` は切り替えないので、ここだけです。
- `commit`：`work start`、`branch switch`、`worktree create` が使う固定したコミット（`details.commit`）の版印です。既存の読み取りや readiness の照会の後、`--dry-run` の成功や最初の Git の変更より前に止まり、元の root は更新しません。
- `after_checkout`：`work start`、`branch switch` が切り替えた後の再確認で、実体が変わっていたときです。以後の公開を止め、実行済みの効果は終了6の `effects` に残ります。
- `bootstrap`：`worktree bootstrap` の確定した実行先で、`--dry-run` の成功や hook より前です。
- `remove`：`worktree remove` の削除先です。元の受付に加えて検査し、版の合わない対象を別の root から変更しません。

## JSONと途中失敗

v2はschema_version、command、status、exit_code、data、effects、warnings、error、recoveryです。operation IDや固定engine digestを通常authorityにしません。exit6のeffectsはsucceeded/unknown/not_attemptedを区別します。Gitのargv/stdout/stderr/returncodeを隠蔽せず、unknownなremote結果を成功や未実施と断定しません。

Artifact create/importは `data.result.artifact.path` を使います。Syncは `data.complete`、`data.worktrees`、`data.scopes`、`data.counts` 等を返し、process_state=not_observedです。正確な各data形状は現在helpと実JSONを確認してください。

## 導入・移行

詳細は[移行ガイド](migration.md)です。版を切り替える前の台帳の確認、切替表、更新とPR、切り戻しは[「static資産の更新・削除」](migration.md#static資産の更新削除)に従います。package更新は外部環境だけ、static更新は明示WTだけに作用します。未知改変fileはmanual merge、旧writer停止や復元確認の不足は適用停止です。廃止されたcache/stale、engine pin/maintenance/finalize、registry alias、resume/rollbackの操作を再導入しません。

Finishの成功と実装・検証・PR・mergeの完了は別の証拠です。
