# 導入・移行・保全（Current）

## 外部CLI

対応OSはLinuxとmacOS、Pythonは3.10以上です。Windowsを含む他のOSでは業務操作を開始せず `UNSUPPORTED_PLATFORM`（exit 3）を返します。help・version・completionはrepositoryなしでも利用できます。直接作業記録はPOSIX identityのみを受け付け、未知の記録を自動変換・削除しません。

package managerでレビュー・通常試験が済んだwheelをworktree外へ導入します。例えば `uv tool install /absolute/path/spec_dock-VERSION-py3-none-any.whl` です。PATH上の `spec-dock` が全コマンドの入口です。packageの更新とcheckoutのstatic資産更新は別操作です。

`spec-dock/scripts/spec-dock` はPATH上の外部consoleへ引数と終了値を渡すshimです。Git共有controlやcheckout内Pythonを探しません。旧branchの古いshimが戻っても外部 `spec-dock` は直接使えます。外部consoleがなければ導入/PATH確認へ戻り、自動installや旧engineへのfallbackはしません。

## canonical モードへの移行

SpecDock 0.5.0 は、`spec-dock/workspace.json` の `schema_version` が 4 のリポジトリ（canonical モード）だけを扱います。版3の宣言のリポジトリでは、`canonical check` のほかのどのコマンドも、何も書かずに `CANONICAL_NOT_MIGRATED`（終了コード3）で止まります（`canonical check` は版3の宣言を問題の1件として返します）。

版3のまま残ったリポジトリは、SpecDock 0.4.2（両方のモードを持つ最後の版）を入れ直し、版のタグ `v0.4.2` の `scripts/migrate-to-canonical/README.md` の手順で、リポジトリごとに一度だけ移します。移行のスクリプトは 0.5.0 のリポジトリから外したので、タグから取り出します（`git show v0.4.2:scripts/migrate-to-canonical/README.md`）。その手順書が「0.3.0」「`v0.3.0`」と書くところ（移行の前に上げる配布資産と、CI の SpecDock の固定の版、撤去の後の戻し方）は、「0.4.2」「`v0.4.2`」と読み替えます。移した後に 0.5.0 へ上げます（「0.5.0 への更新」）。

移行の後の使い方、ツールの設定の1行、同期が止まったときの扱いは[canonical モードの使い方](canonical.md)にあります。`installation init` は版4の宣言を置くので、新規導入のリポジトリは canonical モードで始まり、`spec-dock canonical link` が要ります。

## 0.4.0 への更新

0.4.0 は、canonical モード（宣言の版4）のリポジトリで、新しく作る Scope の要件・設計・計画を CUE で書く版です。版3のリポジトリの動きは変わりません。

- パッケージを 0.4.0 に上げた後、各リポジトリで `spec-dock installation update` を実行して配布資産を上げます。新しい雛形 `spec-dock/templates/cue/<種類>/`、デザインシステム `spec-dock/design-system/`、ガイド `spec-dock/docs/authoring/cue.md` と `explanation.md`、スキルが入ります。上げる前の配布資産のままだと、`scope create` と `scope import github` は GitHub に何も書かずに `SCOPE_TEMPLATES_OUTDATED` で止まります。
- CLI の契約の変更（版4だけ）：
  - `spec-dock scope create` と `spec-dock scope import github` に、`--assurance <light|standard|strict|critical>` と `--assurance-reason <理由>` が必須になりました。ないと何も読まず何も書かずに `ASSURANCE_REQUIRED`（終了コード2）で止まります。これらを呼ぶスクリプトや手順に、2つの引数を足します。版3のリポジトリで付けると `CANONICAL_NOT_MIGRATED` で止まります。
  - 新しい Scope は CUE の Scope（`requirement.cue`、`design.cue`、`plan.cue`、`explanation.html`、`report.md`）です。既存の Markdown の Scope は移さず、そのまま動きます。
  - 公開の葉が2つ増えて55になりました：`spec-dock scope check <ID>`（CUE の Scope を検査する）と `spec-dock scope render <ID>`（要件・設計・計画を HTML に描く）。
  - `spec-dock scope show --json` は、`data.result.assurance`（`level`、`reason`、`source`）を返します。
  - CUE の Scope の `spec-dock work finish` は、閉じる前に `scope check` と同じ検査を行い、誤りが残れば何も書かずに `SCOPE_CHECK_FAILED` で止まります。
- 道具：CUE の Scope の検査には `cue` v0.17.1 以上が PATH に要ります（例 `go install cuelang.org/go/cmd/cue@v0.17.1`）。ないと `CUE_NOT_FOUND` で止まります。Markdown の Scope と版3のリポジトリには要りません。
- 書き方は [CUE Authoring Guide](authoring/cue.md) と [Explanation Guide](authoring/explanation.md)、エラーと次の1手は [canonical モードの使い方](canonical.md) にあります。

## 0.4.1 への更新

0.4.1 は、0.4.0 の後に入れた CUE の書き方と検査の改善を届ける版です。動きの変更は小さく、版3のリポジトリには影響しません。

- パッケージを 0.4.1 に上げた後、各リポジトリで `spec-dock installation update` を実行して配布資産を上げます。0.4.0 の配布資産のままでも動きますが、ガイド（`authoring/cue.md`、`issue-plan.md`、`scope-layering.md`）、`canonical.md`、`reference_cli.md`、Issue の `plan.cue` の雛形が新しくなります。
- 主な改善：
  - 個別のコマンドの `--help` に、共通の引数が出ます。
  - 既定値のある列挙（手順の `status` など）に許されない値を書いたときの `CUE_INVALID` が1件にまとまり、`hint` が日本語になりました。
  - Issue の `plan.cue` の雛形は、1手順を1行にし、`status` を `title` と `realizes` のすぐ後に置きます。
- CLI の契約の変更（版4だけ）：
  - `spec-dock scope check`：`CUE_INVALID` に、既定値との衝突の行を残す `details.cue_related` が付きます。保証レベルが light でテストが1つもない Issue には、警告 `SPEC_NO_TESTS` が付きます（誤りではありません）。
  - `spec-dock scope render` に `--design-system <file|inline>` が付きました（既定は `file`）。`inline` は `ds.css`、`ds.js`、`marked` を HTML に埋め込み、デザインシステムがなければ `DESIGN_SYSTEM_MISSING`（終了コード3）で止まります。Python の入口 `render_scope_html` には `embed_design_system` が付きました。

## 0.4.2 への更新

0.4.2 は、0.4.1 の後に入れた canonical の同期と CI の見本の改善を届ける版です。動きの変更は小さく、版3のリポジトリには影響しません。

- パッケージを 0.4.2 に上げた後、各リポジトリで `spec-dock installation update` を実行して配布資産を上げます。0.4.1 の配布資産のままでも動きますが、`canonical.md`（「CI の費用と、見本の合わせ方」の節と、不要ファイルの説明）と CI の見本 `ci/spec-dock-check.yml`（費用と合わせ方の注記）が新しくなります。
- 主な改善：
  - OS が作る不要なファイル（`.DS_Store`、`._*` など）を、canonical の同期で保存しません。不要ファイルの削除は、大量削除の保留に数えません。
  - CI の見本に、費用と合わせ方の注記が付きました。
- CLI の契約の変更（版4だけ）：
  - `spec-dock canonical status` の `changes` に `junk_files` が付きます。前の版が保存してしまった不要ファイルの一覧で、カタログから消すと次の周期が削除を保存します。
  - `spec-dock canonical remove` は、保存しないファイルがカタログに残っていると、何も消さずに `CANONICAL_IGNORED_FILES_PRESENT`（終了コード3）で止まります。示されたファイルを消すか移してから、もう一度実行します。

## 0.5.0 への更新

0.5.0 は、従来モード（宣言の版3、`.meta.json`）を撤去し、canonical モードだけを持つ版です。すべてのリポジトリが版4に移った後に入れます。

- 上げる手順：使っているすべてのリポジトリ（とそのクローン）の `spec-dock/workspace.json` が `"schema_version": 4` であることを確かめてから、パッケージを 0.5.0 に上げ、各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行して配布資産を上げ、通常の PR でコミットします。CI の見本は `spec-dock/system/spec-dock-version` の版（0.5.0）の SpecDock を入れて動きます。
- 撤去したもの：
  - 版3の宣言を読むと、`canonical check` のほかのどのコマンドも、何も読み書きせずに `CANONICAL_NOT_MIGRATED`（終了コード3）で止まり、`recovery` に「SpecDock 0.4.2 を入れ直し、版のタグ v0.4.2 の scripts/migrate-to-canonical/README.md に従って移す」を示します（「canonical モードへの移行」）。`installation` のコマンドと `workspace doctor --raw` も止まります。版5以上と壊れた宣言は、今までどおり `PRECONDITION_FAILED` です。
  - コマンド `spec-dock workspace migrate` と `spec-dock workbench copy` がなくなりました（引数の誤り、終了コード2）。公開の葉は 53 になりました。Scope の `.workbench/` はカタログの中にあり、どの worktree からも見えるので、写す必要はありません。
  - 引数 `workspace validate --ci`（CI では `spec-dock canonical check`）、`workspace sync --source local` と `dependency check --source local`（`--source` は `github` だけ。省くとスナップショットを読みます）、`scope create` と `scope import github` の `--slug` がなくなりました（引数の誤り）。`artifact create --slug` は残ります。
  - エラーのコード `CANONICAL_NOT_APPLICABLE` と `CANONICAL_WORKBENCH_SHARED` は、もう返りません。
  - `.md` の Scope の雛形 `spec-dock/templates/{initiative,epic,issue}/`（各 `requirement.md`、`design.md`、`plan.md`、`report.md`、`.workbench/README.md`）と、入れ子の置き場の `epics/rules.md`・`issues/rules.md` の先だった `spec-dock/docs/rules/initiative/epics.md`・`spec-dock/docs/rules/epic/issues.md` を外しました。`installation update` は、変えていなければ退避してから消します。変えていれば手で合わせるよう止まります（`legacy static resource is modified or unknown; merge manually`）。
  - CUE の雛形の `report.md`（`spec-dock/templates/cue/<種類>/report.md`）の前付けから `タイトル:` と `親:` の行を外し、作るときにその2行を除く処理と「詳細:」のリンクを書き換える処理をやめました。作られる `report.md` は 0.4.2 と同じです。0.4.2 の配布資産のまま 0.5.0 で作ると、その2行が残ります（正本ではありません）。`installation update` の後は残りません。
  - 移行のスクリプト `scripts/migrate-to-canonical/` を、spec-dock のリポジトリから外しました（版のタグ `v0.4.2` に残ります）。
- 0.4.2 の後に入った改善：
  - `installation update`（`--dry-run` と、途中で止まった場合を含む）が `.claude/skills/spec-dock*` の古い写しを外すとき、リンクがない枠ごとに、外枠の `warnings[]` に `CLAUDE_SKILL_LINK_MISSING`（`details`：`slot`、`link_target`、`command`）が出ます。終了コード、`status`、`effects`、`data.result` は変わりません。示された `command` でリンクを置きます（SpecDock はリンクを作りません）。
  - 配布する `spec-dock/.gitignore` に `!**/.workbench/` を足しました。ルートの `.gitignore` が `.workbench/` を無視していても、`spec-dock/` の下の `.workbench/README.md`（雛形の README を含む）がコミットの対象になります。ほかの中身は無視のままです。すでに使っているリポジトリは、更新の後に `git add spec-dock/templates` で、それまで無視されていた雛形の README を足してコミットします。
- 戻し方：0.5.0 に問題があれば、パッケージを 0.4.2 に戻します。0.4.2 は canonical モードと CUE の Scope を持つので、配布資産を 0.5.0 に上げる前のリポジトリはそのまま動きます。配布資産を 0.5.0 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を 0.4.2 のバイトに戻します。版のファイルだけを戻すと、0.4.2 の `canonical check` が 0.5.0 の資産を知らない変更として CI を止め、0.4.2 の `scope create` が外した `docs/rules/initiative/epics.md`・`docs/rules/epic/issues.md` を求めて止まります（0.4.2 の `installation update` も 0.5.0 のバイトを知らないので、戻す手段になりません）。

## 0.5.1 への更新

0.5.1 は、0.5.0 の後に入れた、確認と実行の間の変化・部分失敗の返し方・宣言の検査の直しを届ける版です。canonical モード（宣言の版4）だけの版で、コマンドと JSON の形は増えません。

- パッケージを 0.5.1 に上げた後、各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行して配布資産を上げ、通常の PR でコミットします。0.5.0 の配布資産のままでも動きますが、`reference_cli.md`、`cli-redesign-guide.html`、スキル `SKILL.md`、`finalize-artifact.py`、この `migration.md` が新しくなります。CI の見本は `spec-dock/system/spec-dock-version` の版（0.5.1）の SpecDock を入れて動きます。
- 契約の変更：
  - `scope close --reason completed` と `work finish` は、子孫がすべて完了（completed）か不採用（not-planned）で閉じていれば親を閉じます。0.5.0 では不採用の子孫があると終了コード3で止まっていました。開いている子孫と状態が分からない子孫があれば、今までどおり `DESCENDANT_NOT_COMPLETED`（終了コード3）で止まります。
  - `canonical check` は、重複したキーを持つ宣言を `WORKSPACE_DECLARATION_INVALID`（`details.reason=duplicate-member`）の失敗1件にします。ほかのコマンドは、重複したキーを持つ宣言を版4として受け付けず、`PRECONDITION_FAILED`（終了コード3）で止まります。観測の間に消えた版3の worktree は、`workspace sync` と `work start` で unavailable の行になります。
- 確認と実行の間の変化（何も書かずに止まる）：
  - `scope close` と `scope reopen` は、端末での確認の後に直接の選択が変わっていれば、何も書かずに `PRECONDITION_FAILED`（終了コード3）で止まります。
  - `scope create` は、確認の後に `origin` が変わっていれば止まります。何も書いていなければ `PRECONDITION_FAILED`（終了コード3）、種類のラベルを作った後なら `CANONICAL_WRITE_INCOMPLETE`（`partial`、終了コード6）、Issue を作った後なら `SCOPE_PUBLICATION_INCOMPLETE`（`partial`、終了コード6）です。
  - `worktree remove` は、無視されたものが `spec-dock/initiatives` のリンクだけかを、削除の直前（`--unlock` なら unlock の後）まで繰り返し確かめます。確かめの後に無視されたファイルができていれば、`--discard-ignored` なしでは何も消さずに止まります。止まる時点で終了コードが違います：最初の判定では `PRECONDITION_FAILED`（終了コード3）、unlock の前の確かめでは `WORKTREE_REMOVE_FAILED`（`failed`、終了コード3）、unlock の後では `WORKTREE_REMOVE_FAILED`（`partial`、終了コード6）です。
- 部分失敗の返し方：
  - `artifact create` と `artifact import file` は、`artifacts/` を作った後の失敗を `ARTIFACT_PUBLICATION_INCOMPLETE`（`partial`、終了コード6）で返します。`effects` に `artifact.directory` が付き、作ったディレクトリは残ります。
  - `scope delete` は、途中で失敗したときの `effects` を起きたとおりに返します（例：`selection.clear` が succeeded、`scope.delete` が unknown）。
- スキル `spec-dock-grill-with-docs` の `finalize-artifact.py` は、`spec-dock/initiatives` のカタログへのリンク越しの Artifact のパスを受け付けます。契約の変更はありません。
- 戻し方：0.5.1 に問題があれば、パッケージを 0.5.0 に戻します。配布資産を 0.5.1 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を 0.5.0 のバイトに戻します。版のファイルだけを戻すと、0.5.0 の `canonical check` が 0.5.1 の資産を知らない変更として CI を止めます（0.5.0 の `installation update` も 0.5.1 のバイトを知らないので、戻す手段になりません）。

## 0.6.0 への更新

0.6.0 は、HTML のダッシュボードを届ける版です。canonical モード（宣言の版4）だけの版で、今までの Markdown・PlantUML のダッシュボードは撤去されました。

- パッケージを 0.6.0 に上げた後、各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行して配布資産を上げ、通常の PR でコミットします。0.5.1 の配布資産のままでも動きますが、`reference_cli.md`、`canonical.md`、`cli-redesign-guide.html`、`docs/README.md`、`.gitignore`、この `migration.md` が新しくなります。CI の見本は `spec-dock/system/spec-dock-version` の版（0.6.0）の SpecDock を入れて動きます。
- 最初の1手：`spec-dock dashboard serve` を実行してブラウザーで開きます（既定は `http://127.0.0.1:47800`）。iPhone など別の端末からは `spec-dock dashboard serve --tailscale` で、Tailscale の住所にも待ち受けます。
- 新しいコマンド（公開のコマンドは 53 から 61 になります）：
  - `dashboard summary`（#528）：リポジトリの概況を JSON `specdock.dashboard-summary/v1` で返します。
  - `dashboard serve`・`dashboard hide`・`dashboard show`・`dashboard list`（#529）：利用者ごとに1つのサーバーを `127.0.0.1:47800` で前面で動かし、登録した全リポジトリを見るだけで配ります。`hide` と `show` はリポジトリの表示を切り替え、`list` は登録を示します。
  - `dashboard service install`・`dashboard service status`・`dashboard service uninstall`（#530）：ログインのときに起動する常駐を、明示して入れたときだけ入れます（macOS は launchd、Linux は systemd のユーザーの単位。定期の同期の常駐とは別のラベル）。`installation update` や `canonical link` は入れません。
  - 版の更新の後、常駐は起動し直します（サーバーが終了コード75で終わり、launchd と systemd が新しい版で起動し直す）。前面の `dashboard serve` は、利用者が起動し直します。
- 新しい契約：
  - 画面の道 `/r/<host>/<owner>/<name>/scopes/<ID>`、`?embed=1`、API、埋め込みの契約 `specdock.embed/v1`、`frame-ancestors`。CORS を許すのは `/ds/` と `/vendor/` だけです。詳しくは `reference_cli.md` の「ダッシュボードのサーバーの契約」。
  - 主な新しいエラーのコード（各コマンドのほかのコードは `reference_cli.md` のコマンド表にあります）：`DASHBOARD_SERVICE_UNSUPPORTED`・`DASHBOARD_SERVICE_FAILED`（終了コード3）、`DASHBOARD_STATE_ROOT_INVALID`（終了コード2）。
- 利用者の状態の置き場（`~/.local/state/spec-dock/`）に増えるもの：`dashboard/server.json`（`specdock.dashboard-server/v1`）、`dashboard/repositories.json`（`specdock.dashboard-repositories/v1`）、`dashboard/seen.json`（`specdock.dashboard-seen/v1`）、`dashboard/server.lock`。常駐を入れたときだけ、launchd の plist か systemd の単位が増えます。`dashboard/service.log` が増えるのは launchd のときだけで、systemd では出力が journal（`journalctl --user -u spec-dock-dashboard`）に出ます。
- 構造のスナップショットは版2になります（#537。PR の状態を持つ）。新しい版は版1も読みます。前の版に戻すと、一度取り直します。定期の同期は PR の状態を取るため、成功か rate limit の後はリポジトリごとに約2分に1回、ほかの失敗が続く間は60秒に1回、GitHub の GraphQL に問い合わせます（1回あたり約3ポイント）。
- Markdown・PlantUML のダッシュボードの撤去（#533）：
  - `canonical status` の JSON から `dashboard` の項目と、`CANONICAL_DASHBOARD_OCCUPIED`・`CANONICAL_DASHBOARD_FAILED` の警告が消えます。
  - `canonical sync` の `dashboards_written` は常に0です（後の版で消す予定）。
  - `canonical remove` は、5つのファイルを消しません。`state.json` に dashboard を書きません（前の版に戻しても読めます）。
  - 配布の `spec-dock/.gitignore` から、`dashboard.md`・`tree.puml`・`tree-all.puml`・`deps-issues.puml`・`deps-raw.puml` の5つの名前が外れます。`installation update` の後、残っているこれらのファイルが `git status` に出ます。使わないので、消してかまいません（Git で管理していなければ、ただ消します）。
- 戻し方：0.6.0 に問題があれば、常駐を入れていれば先に `spec-dock dashboard service uninstall` を実行し、パッケージを 0.5.1 に戻します。配布資産を 0.6.0 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を 0.5.1 のバイトに戻します。版のファイルだけを戻すと、0.5.1 の `canonical check` が 0.6.0 の資産を知らない変更として CI を止めます（0.5.1 の `installation update` も 0.6.0 のバイトを知らないので、戻す手段になりません）。

## 0.7.0 への更新

0.7.0 は、人のタスク（`spec-dock todo`）を届ける版です。canonical モード（宣言の版4）の版で、カタログの形式（format 1）、`workspace.json` の版（4）、構造のスナップショットは変わりません。

- パッケージを 0.7.0 に上げた後、各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行して配布資産を上げ、通常の PR でコミットします。`todo` のコマンドはパッケージだけで使えますが、配布のスキルの「人のタスク」の規則は静的な資産なので、`installation update` で入れ替わります。0.6.0 の配布資産のままでも動きますが、スキル（`.agents/skills/spec-dock/SKILL.md`）、`docs/todo.md`（新しい）、`docs/README.md`、`docs/guide.md`、`canonical.md`、`reference_cli.md`、`cli-redesign-guide.html`、この `migration.md` が新しくなります。CI の見本は `spec-dock/system/spec-dock-version` の版（0.7.0）の SpecDock を入れて動きます。
- 最初の1手：`spec-dock todo list` を実行します。`todos/` は最初の `todo add` が作るので、それまでは空の一覧が返り、`todo check` は「記録がない」で成功します。使い方は `spec-dock/docs/todo.md` にあります。
- 新しいコマンド（公開のコマンドは 61 から 71 になります。#549・#550）：`todo add`・`todo list`・`todo show`・`todo update`・`todo done`・`todo snooze`・`todo cancel`・`todo reopen`・`todo check`・`todo settings`。
  - 人にしかできない判断・確認・操作を、そのリポジトリのカタログの `todos/<YYYY-MM>/t-xxxx.json` に1件1つの記録（`specdock.todo/v1`）として登録して追います。GitHub には何も送りません。
  - `todo list --all-repositories`・`--repository R`：この PC の登録簿にある全リポジトリの人のタスクを集めます（`specdock.todo-list/v1`、`mode: repository` か `all_repositories`）。`todo show <REF>`（`owner/name/t-xxxx`）は、チェックアウトの外から1件を返します。
  - `dashboard summary`（と API の `/api/v1/r/<repo>/summary`）に `todos`（`open`・`blocking`・`overdue`）の数が足されます。読めないときは `status: unavailable` で、要約は成功します。
  - 設定は3段です。初めの値 < 利用者の設定（`$XDG_CONFIG_HOME/spec-dock/config.json`、`specdock.config/v1`）< リポジトリの設定（`todos/settings.json`、`specdock.todo-settings/v1`）。SpecDock は設定のファイルを作りません。なくても初めの値で動きます。
  - `todo check` は、Python の検査に加えて、`cue`（v0.17.1 以上）があれば CUE の型でも確かめます。なければ警告 `TODO_CUE_SKIPPED` を出して Python の検査で決めます。
  - 主な新しいエラーのコード（全部は `reference_cli.md`）：`TODO_*`（`TODO_INVALID`、`TODO_NOT_FOUND`、`TODO_SUBTASKS_OPEN`、`TODO_CHECK_FAILED`、`TODO_REPOSITORY_UNREADABLE`、`TODO_REGISTRY_UNREADABLE` など）。`canonical.md` に次の1手があります。
- 配布するスキルと文書（#551）：スキルに「人のタスク」の規則（登録する場面としない場面、`todo add --by agent --role --kind`、束、`todo done --record` での閉じ方）が足されます。`docs/todo.md` が新しく配られ、`canonical.md`、`docs/README.md`、`docs/guide.md` が変わります。
- 構造の図（ホーム。#556・#560）：既定で、親が開いていれば終わった Scope も出し、図に出ている箱どうしの終わった依存も薄い線で出します。同じ段は活動順に並べます。配置は #560 で改まり、依存の矢印でつながったものは同じ行に左から右へ並び、つながっていないまとまりは画面の見える幅でまとまりの境目ごとに折り返して、ウィンドウの幅が変わると並べ直されます（#556 の「折り返さず右へ」を改めたものです。API と保存の形は変わりません）。ブラウザーの保存のキーが `specdock.graph.v1` から `specdock.graph.v2` になり、表し方・凡例などは引き継がれますが、「終わったものも」と依存の線の選択は一度だけ新しい既定に戻ります。構造の API の各 Scope に `active_at` が足されます。
- ダッシュボードに出すリポジトリの設定（#552）：利用者の設定 `config.json`（`specdock.config/v1`）の `dashboard` の節（`visible` と `repositories.<鍵>.visible`）と、カタログの根の `dashboard.json`（`specdock.dashboard-settings/v1`、`visible`）で決めます。優先は、初めの値（表示）< 利用者の `visible` < 利用者の `repositories` < リポジトリの `dashboard.json`。`dashboard hide` の印は常に隠します。壊れた設定は隠す側に倒れます（利用者の設定のファイルが壊れていると全リポジトリが隠れます）。
  - `dashboard list` の各行に `mark`・`config {visible, source}`・`hidden_by` が、data に `config_problems` が足されます。`dashboard hide`・`dashboard show` の data にも `mark`・`config`・`hidden_by` が足され、`show` は設定が隠すとき警告 `DASHBOARD_HIDDEN_BY_CONFIG` を出します。`dashboard summary` と `todo list` の `hidden` は設定を含む最終の値です。
  - 常駐の定義に、install のときの絶対の `XDG_CONFIG_HOME` が入ります。0.6.0 で常駐を入れ、`XDG_CONFIG_HOME` を使っている場合は、更新の後に `spec-dock dashboard service install` をやり直します。
- 前の版との同居：前の版の SpecDock が別の PC で同じカタログを同期しても、`todos/` はふつうのファイルとして保存と push がされ、検査に引っかかりません（前の版では `todo` のコマンドがないだけです）。
- 戻し方：0.7.0 に問題があれば、パッケージを 0.6.0 に戻します。配布資産を 0.7.0 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を 0.6.0 のバイトに戻します。版のファイルだけを戻すと、0.6.0 の `canonical check` が 0.7.0 の資産を知らない変更として CI を止めます（0.6.0 の `installation update` も 0.7.0 のバイトを知らないので、戻す手段になりません）。カタログの `todos/` のファイルは残してかまいません（前の版のほかのコマンドに影響せず、版を上げ直せばそのまま読めます）。

## 0.8.0 への更新

0.8.0 は、ダッシュボードの文書の描画（#535）と人のタスクの画面（#554）を届ける版です。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）は変わりません。足すものだけで、0.7.0 のコマンドと API は変わりません。

- パッケージを 0.8.0 に上げた後、各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行して配布資産を上げ、通常の PR でコミットします。変わる配布資産は `docs/reference_cli.md`、`docs/authoring/cue.md`、Issue の計画の雛形 `templates/cue/issue/plan.cue`、この `docs/migration.md`、版のファイル `spec-dock/system/spec-dock-version`（0.8.0）の5つです。0.7.0 の配布資産のままでも動きます。CI の見本は版のファイルの版（0.8.0）の SpecDock を入れて動きます。
- 文書の描画（#535）：Scope の詳しい画面の「文書」のタブで、仕様をその場で描いて読めます。
  - 画面の道が足されます：`/r/<host>/<owner>/<name>/scopes/<ID>/doc`（`render_scope` の HTML）と `…/scopes/<ID>/doc/<道>`（`requirement.md`・`design.md`・`plan.md`・`report.md` と、`artifacts/`・`discussions/` の直下の名前に `adr-` を含む `.md`）。`sandbox="allow-scripts allow-popups"` の枠で示し、インターネットは使いません。
  - API の `/api/v1/r/<repo>/scopes/<ID>` の `details` に、`spec`・`check`（検査の結果）・`progress`（計画の進み具合）・`adrs` と、文書ごとの `view` が足されます（画面のための JSON で、契約にはしません）。`cue` がないなどで検査できないときは `check.status: failed` と次の1手を示します。
  - 前面の `serve` が古い版で動いていると、画面の上に起動し直しを促す帯（`SERVER_RESTART_REQUIRED`）が出ます。
- 人のタスクの画面（#554）：見るだけで、書く口や完了のボタンはありません。
  - API が足されます：`GET /api/v1/todos` と `GET /api/v1/r/<repo>/todos`（中身は `specdock.todo-list/v1`。`?status=open|snoozed|done|cancelled|all`、既定は `open`。ほかの値は 400 `DASHBOARD_TODO_FILTER_INVALID`）、`GET /api/v1/r/<repo>/todos/<ID>`（`todo show` と同じ1件の形。404 `TODO_NOT_FOUND`／`TODO_INVALID`、記録の誤りなどは 409 `TODO_RECORD_INVALID` など、503 はカタログが読めないとき）。`/api/v1/todos/revision` と、`structure`・`scopes/<ID>` の `todos` の項目は画面のためのもので、契約にしません。
  - 画面の道が足されます：`/todos`、`/r/<repo>/todos`、`/r/<repo>/todos/<ID>`。上の帯に「人のタスク」のタブが出ます。
  - 構造の図の箱、ボードのカード、詳しい画面の見出しに「人 n」の印（Epic と Initiative は配下も数えます）、詳しい画面に「人のタスク」のタブ、横断の概況の札に「人のタスク n」「期限切れ m」が出ます。`dashboard hide` やダッシュボードの設定で隠したリポジトリは、人のタスクの一覧と1件からも外れます。
- 配布の文書の例の直し（#567）：`docs/authoring/cue.md` の CUE の書き方と、Issue の計画の雛形 `templates/cue/issue/plan.cue` の `execution` の例が、仕様化（`spec`）と実装（`impl`）の2つのセッションに分けた例になります。型・CLI・検査は変わりません（例だけの変更です）。
- 古さの表示の直し（#568）：`dashboard summary` の `fetched_at`・`stale` と、API の `snapshot.fetched_at`・`age_seconds`・`stale` の意味が「最後に構造を確かめた時刻」（スナップショットの取得と、変更の確認（probe）のうち新しいほう）になります。構造に変化がない間に誤って「古い」と警告することがなくなります。欄の名前と型は変わりません。
- 常駐のダッシュボードは、パッケージの版の更新の後に、自動で起動し直します（60秒ごとの版の確認。`dashboard service install` のやり直しは要りません）。前面の `serve` は自分で起動し直します。
- 戻し方：0.8.0 に問題があれば、パッケージを 0.7.0 に戻します。配布資産を 0.8.0 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を 0.7.0 のバイトに戻します。版のファイルだけを戻すと、0.7.0 の `canonical check` が 0.8.0 の資産を知らない変更として CI を止めます。

## 0.9.0 への更新

0.9.0 は、ダッシュボードの状態の色と形（#574）、構造の図の並べ方の改善（#575・#578）、細かい直し（#572）を届ける版です。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）は変わりません。コマンドの引数と配布の文書の内容も変わらず、変わる配布資産は、この `docs/migration.md` と版のファイル `spec-dock/system/spec-dock-version`（0.9.0）の2つです。

- パッケージを 0.9.0 に上げた後、各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行して配布資産を上げ、通常の PR でコミットします。0.8.0 の配布資産のままでも動きます。CI の見本は版のファイルの版（0.9.0）の SpecDock を入れて動きます。
- 状態の色と形（#574）：ダッシュボードの状態の印が変わります。
  - 着手できる＝深い青の再生の丸、作業中＝鮮やかな緑の区切りの輪、止められている＝黄色の一時停止の丸（赤から変更）、不明＝紫の「?」の丸（黄から変更）です。人のタスクが Scope を止めている印も黄色になります。
  - 作業中の輪は、Issue では `plan.cue` の手順（dropped を除く）の進み（終わった手順が太い緑）、Epic と Initiative では配下の Issue の終わった割合です。最後に動いてから30分以内なら次の区切りが点滅し、超えると「N分動きなし」と出ます。サーバーは `cue` で `plan.cue` を読み、更新の時刻と大きさで覚えます。
  - API：構造の API と詳しい画面の API の各 Scope に `progress`（作業中の Issue だけ。画面のための項目で、契約にはしません）が足されます。`revision` は、作業中の Issue の `plan.cue` の書き換えでも変わります。
- Initiative の横並び（#575）：構造の図の最上位を、全体を画面に収めたときの倍率が最大になる行の幅で並べます。ウィンドウの大きさが変わり終わったときだけ並べ直します。
- 構造の図の隙間の直し（#578）：左右・上下の広すぎる隙間を直します。配線の寄せと広げを通り道ごとに見積もり、線の多い入口の辺は 8px おきに置き、線が枠の外へ遠回りしません（図の検査に `frameExits` が足されます）。
- 細かい直し（#572）：`GET /favicon.ico` と `/assets/favicon.svg` が足されます（ファビコンの 404 がなくなります）。Scope が 0 件のリポジトリの札に「Scope はまだありません」と出ます。390px の幅で、帯の下の図の領域の線を直します。
- 0.8.0 の節の訂正：0.8.0 の節の冒頭は「足すものだけで、0.7.0 のコマンドと API は変わりません」と書いていますが、同じ節の古さの表示の直し（#568）は、既存の欄の意味を変えています。正しくは次のとおりです。`dashboard summary` の `fetched_at`・`stale` と、API の `snapshot.fetched_at`・`age_seconds`・`stale` は、構造の古さを `max(スナップショットの fetched_at, 確かめた checked_at)`（最後に構造を確かめた時刻）で表します。ただし、変更の確認（probe）が失敗中のとき、記録がないか壊れているとき、時刻が未来のときは、`fetched_at` だけで判定します。欄の名前と型は変わりません。0.8.0 の節の本文は、配布済みのバイトのまま残しています。
- 常駐のダッシュボードは、パッケージの版の更新の後に、自動で起動し直します（60秒ごとの版の確認。`dashboard service install` のやり直しは要りません）。前面の `serve` は自分で起動し直します。
- 戻し方：0.9.0 に問題があれば、パッケージを 0.8.0 に戻します。配布資産を 0.9.0 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を 0.8.0 のバイトに戻します。版のファイルだけを戻すと、0.8.0 の `canonical check` が 0.9.0 の資産を知らない変更として CI を止めます。

## 0.9.1 への更新

0.9.1 は、構造の図の並べ方の直し（#584）を届ける版です。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）は変わりません。コマンドの引数、API と JSON の契約も変わらず、変わる配布資産は、この `docs/migration.md` と版のファイル `spec-dock/system/spec-dock-version`（0.9.1）の2つです。

- パッケージを 0.9.1 に上げた後、各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行して配布資産を上げ、通常の PR でコミットします。0.9.0 の配布資産のままでも動きます。構造の図の直しはパッケージが配る画面にあるので、パッケージを上げるだけで届きます。CI の見本は版のファイルの版の SpecDock を入れて動きます。
- 構造の図の並べ方（#584）：
  - 同じ段の中で、依存でつながったまとまり（塊）を先に（左に）置き、つながりのない Scope を、塊の右や下の空きに詰めます。塊どうし、つながりのない Scope どうしの活動順は保ちます。塊のない段は今までと同じに並びます。
  - 最上位の Initiative も、ほかの段と同じく、100% の表示で見える幅で折り返します。0.9.0 の節の「全体を画面に収めたときの倍率が最大になる行の幅で並べます」を改めます。1つで見える幅より広い Initiative の行だけは、見える幅を超えます。ウィンドウの大きさが変わり終わったときだけ並べ直すのは同じです。
- 常駐のダッシュボードは、パッケージの版の更新の後に、自動で起動し直します（60秒ごとの版の確認。`dashboard service install` のやり直しは要りません）。前面の `serve` は自分で起動し直します。
- 戻し方：0.9.1 に問題があれば、パッケージを 0.9.0 に戻します。配布資産を 0.9.1 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を 0.9.0 のバイトに戻します。版のファイルだけを戻すと、0.9.0 の `canonical check` が 0.9.1 の資産を知らない変更として CI を止めます。

## 0.9.2 への更新

0.9.2 は、Scope の欄の作り直し（#588）と、文書のタブの詰め直し（#590）を届ける版です。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）は変わりません。コマンドの引数と、CLI の JSON の契約も変わりません。ダッシュボードの Scope の JSON では、文書の説明資料の項目に `skeleton`（雛形のままか。判定できないときは `null`）が足されるだけです。変わる配布資産は、この `docs/migration.md` と版のファイル `spec-dock/system/spec-dock-version`（0.9.2）の2つです。

- パッケージを 0.9.2 に上げた後、各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行して配布資産を上げ、通常の PR でコミットします。0.9.1 と 0.9.0 の配布資産のままでも動き、どちらからでも上がります。画面の変更はパッケージが配るので、パッケージを上げるだけで届きます。CI の見本は版のファイルの版の SpecDock を入れて動きます。
- Scope の欄（#588）：
  - ボードの札と構造の図の箱で、同じ欄が開きます。ボードの札を普通に押すと、ページを移らずに欄が開きます。Ctrl・Cmd・Shift を押しながらのクリックや中クリックでは、今までどおり詳しい画面を新しいタブで開きます。
  - 欄のタブは、説明資料、概要、依存、配下、文書、Artifact、人のタスクの順で、詳しい画面と同じ中身です。説明資料が書かれていれば説明資料のタブが、雛形のままなら概要のタブが最初に選ばれます。詳しい画面にも、説明資料のタブが最初に出ます。
  - 欄は広くなり（見える幅の 44%、380〜720px）、欄から詳しい画面へ、同じタブでも新しいタブでも移れます。
  - スマホでは、下からの欄を、取っ手と見出しの帯のスワイプで、最小・通常・全体の3段に動かせます。最小からさらに下げて離すと閉じます。
- 文書のタブ（#590）：選べる文書は、仕様（要件・設計・計画）と報告の2つです（Markdown の Scope では要件・設計・計画・報告。説明資料は専用のタブで読みます）。大きな札をやめて1行の切り替えにし、右端に新しいタブで開くリンクを置きます。検査の帯は誤りがあるときだけ1行で出し、計画の進み具合は概要のタブだけに出します。埋め込んだ文書の枠は、残りの高さをすべて使います。説明資料のタブの上の帯も、同じ形の1行の細い帯にします。
- 常駐のダッシュボードは、パッケージの版の更新の後に、自動で起動し直します（60秒ごとの版の確認。`dashboard service install` のやり直しは要りません）。前面の `serve` は自分で起動し直します。
- 戻し方：0.9.2 に問題があれば、パッケージを 0.9.1 に戻します。配布資産を 0.9.2 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を前のバイトに戻します。版のファイルだけを戻すと、0.9.1 の `canonical check` が 0.9.2 の資産を知らない変更として CI を止めます。

## 0.9.3 への更新

0.9.3 は、ダッシュボードと同じPCの orca-web との連携を届ける版です（#596 の orca-web の場所と Scope と worktree の対応、#597 の稼働の印と「Orca で開く」、#598 のエージェントのタブとチャットの埋め込み）。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）は変わりません。コマンドの引数と、CLI の JSON の契約も変わりません。ダッシュボードの JSON に項目が足されるだけです（`/api/v1/repositories` の `server.orca_web`、構造の JSON の Scope ごとの `worktrees` と、全体の `worktrees`）。変わる配布資産は、この `docs/migration.md`、版のファイル `spec-dock/system/spec-dock-version`（0.9.3）、`docs/reference_cli.md`（「orca-web との連携」の節と、設定の3段の `orca_web`）の3つです。

- パッケージを 0.9.3 に上げた後、各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行して配布資産を上げ、通常の PR でコミットします。0.9.2 以前（0.9.0 から）の配布資産のままでも動き、そこから上がります。画面の変更はパッケージが配るので、パッケージを上げるだけで届きます。CI の見本は版のファイルの版の SpecDock を入れて動きます。
- orca-web との連携（#596〜#598）：
  - 画面が同じPCの orca-web を直接読み、構造の図の箱と枠、ボードの札、横の欄の見出しに、その Scope に対応する worktree にいるエージェントの稼働の印を出します。横の欄の見出しには「Orca で開く」のボタンを置きます。サーバーは orca-web を読まず、Orca の CLI も呼びません。
  - 横の欄と詳しい画面のタブの2番目（説明資料の次）に「エージェント」のタブが足され、対応した worktree のエージェントを選んで、orca-web の詳細とチャットをその場で使えます。
  - Scope と worktree の対応は SpecDock が決めます（worktree のパスの一致、なければ同じリポジトリのブランチ名の一致）。
- 設定：利用者の設定 `config.json`（`$XDG_CONFIG_HOME/spec-dock/config.json`、なければ `~/.config/spec-dock/config.json`）に、最上位の節 `orca_web` が足されます：`{"schema": "specdock.config/v1", "orca_web": {"enabled": true, "port": 8791}}`。どちらも省け、既定は `enabled: true`、`port: 8791`（1〜65535 の整数）です。節がなければ既定で連携します。壊れた節は連携しない側に倒れ、理由は `spec-dock dashboard list` の `config_problems` と画面に出ます。ほかの節（`dashboard`、`todo`）には影響しません。変えると、起動し直さずに次の要求から効きます。
- 前提：orca-web の `ORCA_WEB_READ_ORIGINS` に、SpecDock のオリジン（`http://127.0.0.1:47800` と、Tailscale の IP の同じ番号）が入っていること（orca-web の既定）。ほかのオリジンからの読みは orca-web が断ります。`localhost` や MagicDNS の名前で画面を開くと読めません。
- orca-web がないとき、届かないとき、Orca に届いていないときは、稼働の印も「Orca で開く」も出ず、構造の図とボードは今までどおり動きます。エージェントのタブは、SpecDock の worktree の記録がある Scope でだけ出て、中に理由の知らせ（例「orca-web（<オリジン>）に届かない」）だけを示します。届くようになれば、次の読み（10秒ごと）で印が出ます。連携を止めるときは `config.json` に `"orca_web": {"enabled": false}` を書きます（画面は orca-web に何も要求しません）。
- 送信：チャットの送信は、エージェントのタブの枠の中の orca-web の画面だけが行います。送れるかは orca-web の設定の `sendEnabled`（既定は止まっている）で決まり、SpecDock は上書きも隠しもしません。送信だけを止めるときは、orca-web の `sendEnabled` を false にします。
- 常駐のダッシュボードは、パッケージの版の更新の後に、自動で起動し直します（60秒ごとの版の確認。`dashboard service install` のやり直しは要りません）。前面の `serve` は自分で起動し直します。
- 戻し方：0.9.3 に問題があれば、パッケージを 0.9.2 に戻します。配布資産を 0.9.3 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を前のバイトに戻します。版のファイルだけを戻すと、0.9.2 の `canonical check` が 0.9.3 の資産を知らない変更として CI を止めます。

## 0.9.4 への更新

0.9.4 は、ダッシュボードの画面の直しを届ける版です（#604・#605 のエージェントのタブの直し、#606 の構造の図の見せる範囲の切り替え、#608 の依存の線の切り替えの廃止）。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）は変わりません。コマンドの引数、CLI の JSON の契約、ダッシュボードの JSON の契約も変わりません。変わる配布資産は、この `docs/migration.md`、版のファイル `spec-dock/system/spec-dock-version`（0.9.4）、`docs/reference_cli.md`（「orca-web との連携」のエージェントのタブの選びと、`orca-shape` の知らせの説明）の3つです。

- パッケージを 0.9.4 に上げた後、各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行して配布資産を上げ、通常の PR でコミットします。0.9.3 以前（0.9.0 から）の配布資産のままでも動き、そこから上がります。画面の変更はパッケージが配るので、パッケージを上げるだけで届きます。CI の見本は版のファイルの版の SpecDock を入れて動きます。
- 構造の図の道具の帯（#606・#608）：「終わったものも」「片付けの候補を畳む」の2つのボタンと、依存の線の切り替え「待っている線｜すべての線｜線なし」がなくなります。代わりに、見せる範囲の1つの切り替え「全体｜いま｜これから」が入ります。入れ子と木のどちらでも効きます。
  - 全体：終わったものも片付けの候補もすべて出します（0.9.3 で「終わったものも」を入れ、候補を畳まない状態と同じ）。片付けの候補の Issue の箱にも、枠と同じ候補の印が付きます。
  - いま（既定）：0.9.3 の既定と同じ見え方です。開いている親の中の終わったものは灰色で出し、中がすべて終わった親は出さず、入れ子では片付けの候補を1つに畳みます。
  - これから：終わったものと片付けの候補を出しません。その下にまだ終わっていない Scope があるときだけ、その枠として出します。終わったものとの依存の線も出しません。
  - 依存の線は、いつも 0.9.3 の「すべての線」の描き方で出ます（終わった依存は薄く、待っている依存は目立つ）。図に出ていない相手との線は今までどおり描きません。
  - 画面に収めるボタンの見える文字が「全体」から「収める」になります（title は「画面に収める」。動きは同じ）。
- ブラウザーの保存：構造の図の選びの保存のキーが `specdock.graph.v2` から `specdock.graph.v3` になり、`{mode, range, legend}` を書きます。初めて開いたとき、版2の保存から一度だけ移し替えます：表し方（入れ子・木）と凡例は引き継ぎ、「終わったものも」（`showDone`）が真なら見せる範囲は「全体」、それ以外は「いま」になります。「片付けの候補を畳む」と依存の線の選びは捨て、線はすべての線になります。版1だけがあるときは、表し方と凡例だけを引き継ぎます。古いキーは消しません。
- エージェントのタブの直し（#604・#605）：
  - 問い合わせに `agent` がなく、その Scope で最後に開いた相手を開いたときも、その相手を問い合わせ（横の欄では欄の中）に書きます。帯の今の相手を押しても枠が読み込み直されず、書きかけの本文が消えません。
  - 横の欄の足の「詳しい画面」と「新しいタブで開く」は、欄の今の選びを、なければ同じ Scope で最後に開いた相手を、欄がどのタブを見ていても `agent` として持ちます。その相手がいなくなったと画面が知っていれば `gone:<id>` として持つので、新しいタブで別のエージェントが自動で開きません。
  - 帯のエージェントを修飾キー（Ctrl・Cmd・Shift・Alt）つきで押して新しいタブに開いても、元の画面の覚えは変わりません。
  - スマホの幅（640px 以下）の構造の図で、選んだ箱の稼働の印をもう一度押すと、詳しい画面に移らず、横の欄のエージェントのタブを開きます。印の外の2回目の押しは、今までどおり詳しい画面に移ります。
  - orca-web の要約で worktree の `agents` が並びでないときは、選んだ相手をいなくなったとは決めず、形の違う項目（`orca-shape`）として知らせ、選びを変えません。要約が直れば、その相手の枠に戻ります。
- 常駐のダッシュボードは、パッケージの版の更新の後に、自動で起動し直します（60秒ごとの版の確認。`dashboard service install` のやり直しは要りません）。前面の `serve` は自分で起動し直します。
- 戻し方：0.9.4 に問題があれば、パッケージを 0.9.3 に戻します。0.9.3 の画面は版2の保存を読むので、0.9.4 で選んだ見せる範囲は引き継がれません。配布資産を 0.9.4 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を前のバイトに戻します。版のファイルだけを戻すと、0.9.3 の `canonical check` が 0.9.4 の資産を知らない変更として CI を止めます。

## 0.9.5 への更新

0.9.5 は、ダッシュボードの直しを届ける版です（#618 の『これから』の親の絞り込み、#619 のリポジトリの一覧の入れ子と段の札、#622 の構造の図のエージェントの行）。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）は変わりません。コマンドの引数と CLI の JSON の契約も変わりません。ダッシュボードの JSON の契約は、`GET /api/v1/repositories` の各リポジトリに項目が2つ増えるだけで、今の項目は変わりません。変わる配布資産は、この `docs/migration.md`、版のファイル `spec-dock/system/spec-dock-version`（0.9.5）、`docs/reference_cli.md`（「orca-web との連携」の API の `parent`・`tier` の説明）の3つです。

- パッケージを 0.9.5 に上げた後、各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行して配布資産を上げ、通常の PR でコミットします。0.9.4 以前（0.9.0 から）の配布資産のままでも動き、そこから上がります。画面と API の変更はパッケージが配るので、パッケージを上げるだけで届きます。CI の見本は版のファイルの版の SpecDock を入れて動きます。
- 構造の図の『これから』（#618）：子を持つ Scope（Initiative・Epic、子を持つ Issue）は、これからで見える子孫があるときだけ出ます。中が終わったものと片付けの候補だけの開いた親は、中のない枠として残らず、出なくなります。開いた子があっても、その子自身が子を持ち、中に見えるものがなければ、親も子も出ません。子のない開いた Scope、子のない開いた子孫を持つ親、選んでいる（focus の）Scope は今までどおり出ます。「全体」と「いま」の見え方は変わりません。
- リポジトリの一覧の API（#619）：`GET /api/v1/repositories` の各リポジトリに、`repository` から `problem` までの項目の後ろに、チェックアウトの入れ子の親 `parent`（同じ応答の `repositories` にある、いちばん近い出す祖先のリポジトリの鍵か `null`）と段の札 `tier`（途中のディレクトリの名前の配列。`businesses` は「事業」、`products` は「プロダクト」、`services` は「サービス」になり、ほかの名前はそのまま）が付きます。チェックアウトとカタログの道は返しません。隠したリポジトリ、クローンが2つのものの扱いは `docs/reference_cli.md` にあります。画面はまだこの2項目を使いません。
- 構造の図の稼働の印（#622）：箱と枠の AI エージェントの印（orca-web の稼働の印）は、専用の行（エージェントの行）に左寄せで出ます。箱では、ほかの印（保証レベル・PR・worktree・人のタスク・後に続く）の下に、入れ子の枠では、見出しの行の下、要約の行の上に置きます。前の上限（箱は2つ、枠は3つ）と「+N」はなくなり、対応した worktree のエージェントをすべて出して、箱の幅で折り返します。行1つにつき、箱（入れ子の枠では見出し）が縦に伸びます。エージェントのいない箱は前の高さのままです。「後に続く」の数は今までどおり出ます。ボードと横の欄の印（上限4）は変わりません。
- 常駐のダッシュボードは、パッケージの版の更新の後に、自動で起動し直します（60秒ごとの版の確認。`dashboard service install` のやり直しは要りません）。前面の `serve` は自分で起動し直します。
- 戻し方：0.9.5 に問題があれば、パッケージを 0.9.4 に戻します。`GET /api/v1/repositories` の `parent`・`tier` はなくなり、構造の図は前の印（上限と「+N」）に戻ります。ブラウザーの保存のキー（`specdock.graph.v3`）は変わらないので、選びはそのまま残ります。配布資産を 0.9.5 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を前のバイトに戻します。版のファイルだけを戻すと、0.9.4 の `canonical check` が 0.9.5 の資産を知らない変更として CI を止めます。

## 0.9.6 への更新

0.9.6 は、ダッシュボードの画面と構造の図の直しを届ける版です（#628 の『横断の構造』、#630 の枠の見出しの行の高さと線の通り道、#631 の横断の構造の並びと最初の表示、#636 の段の札の除去、#637 の稼働の印と worktree の印。#626 はテストの揺れの直しで、製品は変わりません）。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）は変わりません。コマンドの引数と CLI の JSON の契約も変わりません。ダッシュボードの JSON は、`GET /api/v1/repositories` の各リポジトリから段の札 `tier` がなくなるだけです（#636。0.9.5 だけで配った項目で、使う者がないため、`specdock.dashboard/v1` のまま消す版の規則の例外です）。入れ子の親 `parent` とほかの項目は変わりません。変わる配布資産は、この `docs/migration.md`、版のファイル `spec-dock/system/spec-dock-version`（0.9.6）、`docs/reference_cli.md`（「ダッシュボードのサーバーの契約」の画面の道に `/graph` と `/todos` を足し、API の説明から `tier` を消した）の3つです。

- パッケージを 0.9.6 に上げた後、各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行して配布資産を上げ、通常の PR でコミットします。0.9.5 以前（0.9.0 から）の配布資産のままでも動き、そこから上がります。画面の変更はパッケージが配るので、パッケージを上げるだけで届きます。CI の見本は版のファイルの版の SpecDock を入れて動きます。
- 『横断の構造』（#628、#631）：横断の画面（リポジトリを選んでいないとき）の上の帯のタブが『横断の概況』『横断の構造』『人のタスク』の3つになり、『横断の構造』（`/graph`）は、表示しているすべてのリポジトリの構造の図を1枚に描きます。リポジトリは、一覧の API の `parent` に従い、チェックアウトの入れ子のまま、見出しに名前を持つ枠に入ります。枠の見出しに段の札（事業・プロダクトなど）は出しません（#636。ディレクトリの名前に意味を持たせません）。親の図の右に子の枠が入るときは同じ行に、入らないときは次の行に並べます。道具の帯の『全体・いま・これから』はすべての枠に当たり、既定は『これから』です（見えるものがないリポジトリは出さず、見える子を持つ親は入れ物として出ます）。選びはブラウザーの `specdock.allgraph.v1` に残り、構造の図の `specdock.graph.v3` には触れません。最初の表示は、PC の幅では図の幅に合わせ、左上から縦に読み進めます。スマホの幅では 74% で左に寄せ、横の移動で読みます。『収める』で全体を1枚に収め、拡大・縮小・移動は構造の図と同じ操作です。箱を押すと、そのリポジトリの横の欄が開き、稼働の印はエージェントの行に出ます。
- 構造の図の枠と線（#630）：各リポジトリの構造の図（`/r/<host>/<owner>/<name>/`）と『横断の構造』で、枠の見出しの行の高さが少し詰まります（題名の行 22px、要約の行 18px。Epic の上の余白 8px）。配置の見込みと画面の実寸がそろうので、依存の線が箱や枠の見出しに重ならなくなり、線どうしも車線の間隔（8px）より近づかなくなります（木の表示では、線どうしの近づきが一部に残ります）。題名が2行に折り返す、子のない縮めた枠は、描いた後に測って配置をやり直し、中身が下にはみ出しません。
- 稼働の印と worktree の印（#637）：作業中で worktree のある Epic・Initiative の枠に、Issue の箱と同じ worktree の印（title「worktree：<ブランチ>」）が、入れ子の枠では見出しの題名のすぐ後に、木の表示では枠の箱の印の行に出ます（『横断の構造』も同じ）。構造の図の箱と枠の見出し、『横断の構造』、ボードの札、横の欄の見出しの稼働の印を押すと、その Scope を選び、横の欄のエージェントのタブを、押した印のエージェントのチャットを選んだ状態で開きます（スマホでは下からのシート。『+N』を押したときは選びを変えません）。印の並びは orca-web の部品の並びのままです。ボードの札の稼働の印は、ほかの印（PR・配下の数・人のタスク・後に続く）の行の下の専用の行（エージェントの行）に移り、印のない札ではこの行は見えず、高さを取りません。上限4と「+N」は変わりません。
- 常駐のダッシュボードは、パッケージの版の更新の後に、自動で起動し直します（60秒ごとの版の確認。`dashboard service install` のやり直しは要りません）。前面の `serve` は自分で起動し直します。
- 戻し方：0.9.6 に問題があれば、パッケージを 0.9.5 に戻します。『横断の構造』のタブと `/graph` はなくなり、`GET /api/v1/repositories` に `tier` が戻り、構造の図の見出しと線は前の高さと通り道に、枠の worktree の印とボードの札のエージェントの行はなくなり、稼働の印を押したときはエージェントのタブを開くだけの前の動きに戻ります。ブラウザーの保存のキー（`specdock.graph.v3`）は変わらないので、構造の図の選びはそのまま残ります（`specdock.allgraph.v1` は使われずに残るだけです）。配布資産を 0.9.6 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を前のバイトに戻します。版のファイルだけを戻すと、0.9.5 の `canonical check` が 0.9.6 の資産を知らない変更として CI を止めます。

## 0.9.7 への更新

0.9.7 は、ダッシュボードの構造の図と『横断の構造』に Orca の指揮の関係を描き、表示を直す版です（#642 の各リポジトリの構造の図の指揮の線と『指揮の帯』、#644 の『横断の構造』の指揮の線と枠ごとの帯と見出しの文字、#639 の横断の構造の知らせのまとめ、#643 の横断の構造の帯の並び、#641 の木の表示の線の通り道）。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）は変わりません。コマンドの引数、CLI の JSON の契約、ダッシュボードの JSON（`specdock.dashboard/v1`）、画面の道も変わりません。変わる配布資産は、この `docs/migration.md` と、版のファイル `spec-dock/system/spec-dock-version`（0.9.7）の2つです。

- パッケージを 0.9.7 に上げた後、各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行して配布資産を上げ、通常の PR でコミットします。0.9.6 以前（0.9.0 から）の配布資産のままでも動き、そこから上がります。画面の変更はパッケージが配るので、パッケージを上げるだけで届きます。CI の見本は版のファイルの版の SpecDock を入れて動きます。
- 指揮の線（#642、#644）：各リポジトリの構造の図（`/r/<host>/<owner>/<name>/`）と『横断の構造』（`/graph`）に、Orca の指揮の関係（親のエージェント → 子のエージェント）を、親のエージェントの稼働の印から子の印への黄色の線で描きます。子が working なら黄色の点が親から子へ流れ、waiting などの待ちなら止まった点線、done なら薄い線です。親の端には波紋が出ます。同じ箱（枠の見出し・帯の同じ項目も同じ）の親子は、外へふくらむ弧で結びます。ブラウザーやOSの動きを減らす設定（`prefers-reduced-motion`）では、点の流れも波紋も止まります。印を押すと、そのエージェントの線だけが目立ちます。凡例に「指揮（親 → 子）」の行が出ます。『横断の構造』では、線がリポジトリの枠をまたいで印から印へ引かれます。
- 『指揮の帯』（#642、#644）：箱を持たない親と子（main のチェックアウトの統括、Scope の箱に当たらない worktree、ほかのリポジトリのエージェント）は『指揮の帯』に並びます。構造の図ではすべての Initiative の上に1行の帯が出て、項目の札は「main のチェックアウト」、このリポジトリのほかの worktree はブランチ名、ほかのリポジトリは「<名前> · <ブランチ>」です。『横断の構造』では、各リポジトリの枠の見出しのすぐ下にそのリポジトリの帯が、全体のいちばん上にダッシュボードに出ていないリポジトリなどの帯『ほかの場所』が出ます（『これから』で見える Scope のないリポジトリも、帯に親がいれば見出しと帯だけの枠で出ます）。帯のエージェントを押すと、横の欄（スマホでは下からのシート）にそのエージェントのチャットが開きます。
- 線と帯を描くには、orca-web の要約がエージェントの親（`agents[].parent`）を返す必要があります（orca-web の iss-00043 以降）。親を返さない orca-web、Orca に届かないとき、組がないときは、線も帯も出ません（指揮の線と帯のほかの変更は、そのまま届きます）。
- 箱の中のエージェントの行（稼働の印の行）は、箱の底に寄ります。エージェントの行のある箱は少し高くなり、題名が2行でも切れません。
- 枠の見出しの文字（#644）：両方の画面で、指揮の線は枠の見出しの文字の下を通り、見出しの文字が線の上に読めるように出ます。
- 横断の構造の知らせのまとめ（#639）：『横断の構造』で、文の決まった種類の知らせ（構造が古い、スナップショットの異常、構造の異常、PR の状態が分からない）を、状態のチップの下に種類ごとに1行でまとめ、当てはまるリポジトリの名前を並べます。リポジトリの枠には、そのリポジトリにだけある知らせだけが残ります。最初の表示と『収める』は、まとめの行の下から始まります。
- 横断の構造の帯の並び（#643）：PC の幅で、上の帯が、状態の札 → 道具（『全体・いま・これから』など）→ 知らせのまとめの行の順に並びます。幅 1000 前後でも、道具の列がまとめの行の下に落ちません。スマホの並びは変わりません。
- 木の表示の線の通り道（#641）：構造の図の木の表示で、依存の線の詰めが範囲からあふれる束を詰め直し、線が箱や線に重ならないようにしました。入れ子の表示は変わりません。
- 常駐のダッシュボードは、パッケージの版の更新の後に、自動で起動し直します（60秒ごとの版の確認。`dashboard service install` のやり直しは要りません）。前面の `serve` は自分で起動し直します。
- 戻し方：0.9.7 に問題があれば、パッケージを 0.9.6 に戻します。指揮の線と『指揮の帯』はなくなり、箱のエージェントの行と枠の見出し、横断の構造の知らせと帯の並び、木の表示の線は 0.9.6 の形に戻ります。ブラウザーの保存のキーは変わりません。配布資産を 0.9.7 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を前のバイトに戻します。版のファイルだけを戻すと、0.9.6 の `canonical check` が 0.9.7 の資産を知らない変更として CI を止めます。

## 0.9.8 への更新

0.9.8 は、ダッシュボードの構造の図と『横断の構造』の指揮の線を軽く読みやすくし、図の操作と欄を使いやすくする版です（#649 の指揮の線の動きを軽く、#658 の上の縁から出て上の縁へ入るホップの弧、#660 の間 24px の点の組、#659 の帯の印から開くチャットの欄、#661 の矢印キーとマウスのホイール、#662 の Scope の欄の見出し）。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）は変わりません。コマンドの引数、CLI の JSON の契約、ダッシュボードの JSON（`specdock.dashboard/v1`）、画面の道、ブラウザーの保存のキーも変わりません。変わる配布資産は、この `docs/migration.md` と、版のファイル `spec-dock/system/spec-dock-version`（0.9.8）の2つです。

- パッケージを 0.9.8 に上げた後、各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行して配布資産を上げ、通常の PR でコミットします。0.9.7 以前（0.9.0 から）の配布資産のままでも動き、そこから上がります。画面の変更はパッケージが配るので、パッケージを上げるだけで届きます。CI の見本は版のファイルの版の SpecDock を入れて動きます。
- 指揮の線の動きを軽く（#649）：点の流れと波紋を、線ごとの小さな絵に分け、ブラウザーの主スレッドで毎コマ描き直さない形にしました。図を動かしている間（止めてから0.3秒まで）、画面の外の線と波紋、ページが裏にあるときは、点の流れと波紋が止まります。構造の図と『横断の構造』の動きが重くなりません。動きを減らす設定（`prefers-reduced-motion`）では、今までどおり止まります。
- ホップの弧（#658）：指揮の線は、親の側（印のある箱・枠の見出し・帯の項目）の上の縁から上へ出て、子の側の上の縁へ上から入る、上にふくらむ弧になります。今までの、下から出て下から入る回り込みはなくなり、箱の中の短い線も引きません。子の端には下向きの小さな矢じりが出て、受けた子の印の縁が指揮の色になります。同じ箱の親子も、上の縁の小さな弧で結びます。線の色、状態（working・waiting・done）、波紋、『指揮の帯』は変わりません。
- 点の組（#660）：working の子への線の点は、間 24px の大小2つの点の組（大きな頭と、6px 後ろの小さく薄い尾）になり、ゆっくり（20px/秒）親から子へ流れます。組の形で進む向きが分かり、点滅には見えません。波紋も少しゆっくりになります。動きを減らす設定では止まった組を1つの絵で見せ、組の形で向きを示します。
- 帯の印から開くチャット（#659）：『指揮の帯』のエージェントの印を押して開くチャットが、Scope の欄のエージェントのタブと同じく、欄の高さいっぱいに広がります。スマホの下からの欄では、見出しかつまみを指で引いて、全面・半分・閉じるを選べます（Scope の欄と同じ動き）。片付けの候補の欄も同じく指で動かせます。
- 図の操作（#661）：構造の図と『横断の構造』で、矢印キーで図をその向きに見るように動かせます（1回 80px、Shift を押しながらで 4倍）。`+`（`=`）で拡大、`-` で縮小、`0` で全体を収めます（フォーカスが入力欄・ボタン・リンク・チャットの枠や、欄・道具の棒など図の外にあるとき、Ctrl・Cmd・Alt を押しているときは働きません）。マウスのホイールを回すと、カーソルの位置を中心に拡大・縮小します（Shift を押しながらのホイールは横に動かします）。トラックパッドは今のままで、2本指でなぞると動き、ピンチで拡大・縮小します。マウスのホイールと見分けられないときは、動かすほうに倒します。
- Scope の欄の見出し（#662）：欄の見出しは、1行目の祖先のパンくず・今の Scope の ID と番号・種類・状態の札（とエージェントの印・Orca で開く・閉じる）と、2行目の題名（長ければ2行で切る）の2行にまとまります。状態の名前を繰り返すだけの帯は出さず、理由が足す情報を持つとき（待っているもの、配下の作業中、PR の状態など）や『N分動きなし』があるときだけ、1行の帯が出ます。マージの札は帯の理由にまとめました。説明資料のタブの上の、タブの名前を繰り返す帯はなくなり、枠を新しいタブで開く印がタブの行の右端（詳しい画面ではタブの並びのすぐ右）に移りました。見出しが低くなり、タブの中身が広がります。スマホで片付けの候補の欄を全面にしたとき、描き直しで段が半分に戻らなくなりました。欄の下の行（詳しい画面・新しいタブで開く・GitHub）は変わりません。
- 常駐のダッシュボードは、パッケージの版の更新の後に、自動で起動し直します（60秒ごとの版の確認。`dashboard service install` のやり直しは要りません）。前面の `serve` は自分で起動し直します。
- 戻し方：0.9.8 に問題があれば、パッケージを 0.9.7 に戻します。指揮の線、帯の印から開くチャット、図の操作、Scope の欄の見出しは 0.9.7 の形に戻ります。ブラウザーの保存のキーは変わりません。配布資産を 0.9.8 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を前のバイトに戻します。版のファイルだけを戻すと、0.9.7 の `canonical check` が 0.9.8 の資産を知らない変更として CI を止めます。

## 0.9.9 への更新

0.9.9 は、ダッシュボードの構造の図と『横断の構造』の『指揮の帯』を `Unscoped` の行に変え、主のチェックアウトと、どの Scope にも紐づかない worktree を並べる版です（#669）。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）は変わりません。コマンドの引数、CLI の JSON の契約、ダッシュボードの JSON の版（`specdock.dashboard/v1`）、画面の道、ブラウザーの保存のキーも変わりません。変わる配布資産は、この `docs/migration.md` と、版のファイル `spec-dock/system/spec-dock-version`（0.9.9）の2つです。

- パッケージを 0.9.9 に上げた後、各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行して配布資産を上げ、通常の PR でコミットします。0.9.8 以前（0.9.0 から）の配布資産のままでも動き、そこから上がります。画面の変更はパッケージが配るので、パッケージを上げるだけで届きます。CI の見本は版のファイルの版の SpecDock を入れて動きます。
- `Unscoped` の行（#669）：構造の図と『横断の構造』の帯が `Unscoped` の行になりました。行の先頭に、いつも主のチェックアウト（印 `Primary`）が出ます。Orca を使わなくても、誰も指揮していなくても出ます。
- `Unlinked` の worktree（#669）：`git worktree list` に出る worktree のうち、どの Scope にも紐づかないものが `Unlinked` で並びます。`spec-dock work start` をせずに作業している worktree に、すぐ気づけます。エージェントのいない worktree は薄く出て、2つ以上あれば `+N` に畳まれます（押すと一覧）。仕様の置き場の worktree、bare、prunable の worktree は出ません。
- 1つの worktree は1つの項目で、そこにいるエージェントの印をすべて並べます（1行4つ、それより多いと項目の中で折り返します）。項目を押すと、ブランチ・パス・エージェントの詳細の欄が出ます（orca-web につながるときは『Orca で開く』も出ます。もう一度押すか Esc で閉じます）。エージェントの印を押すと、今までどおりそのエージェントのチャットが開きます。
- 『これから』（#669）：『これから』では、指揮の線を引かなくなりました。代わりに、主のチェックアウトと、指揮している `Unlinked` の worktree に、子の数が付きます（title に内訳）。『これから』の行には、主のチェックアウトと指揮している `Unlinked` の worktree だけが出て、指揮していない worktree とエージェントのいない worktree は出ません（全体・いまで出ます）。全体・いまの線は今までどおりです。
- 0.9.10 の注：0.9.10（#679）から、『これから』でも指揮の線と `Unscoped` の行（並ぶ worktree を含む）が『いま』と同じ規則で出て、上の項目の子の数は出なくなりました（「0.9.10 への更新」）。
- 今までの札「main のチェックアウト」は、ブランチ名と `Primary` の印に変わりました。
- 構造の API（`/api/v1/r/<host>/<owner>/<name>/structure`）の `worktrees` に `items`（各 worktree の `path`・`branch`・`head`・`main`・`detached`・`locked`）が加わりました。`status` と `paths` は変わりません。画面の中の JSON なので契約ではありません。
- エージェントの印と指揮の線を描くには、今までどおり orca-web の要約が要ります。orca-web に届かないときも、`Unscoped` の行と worktree の項目は出ます。
- 常駐のダッシュボードは、パッケージの版の更新の後に、自動で起動し直します（60秒ごとの版の確認。`dashboard service install` のやり直しは要りません）。前面の `serve` は自分で起動し直します。
- 戻し方：0.9.9 に問題があれば、パッケージを 0.9.8 に戻します。帯は 0.9.8 の『指揮の帯』の形に戻り、`Unlinked` の worktree と『これから』の数は出なくなります。ブラウザーの保存のキーは変わりません。配布資産を 0.9.9 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を前のバイトに戻します。版のファイルだけを戻すと、0.9.8 の `canonical check` が 0.9.9 の資産を知らない変更として CI を止めます。

## 0.9.10 への更新

0.9.10 は、作業用のworktreeの Antigravity（`agy`）がカタログに読み書きするための設定を確かめて案内し（#677）、ダッシュボードがエージェントの種類を名前で出し（#678）、『これから』でも指揮の線を出す（#679）版です。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）は変わりません。コマンドの引数、ダッシュボードの JSON の版（`specdock.dashboard/v1`）、画面の道、ブラウザーの保存のキーも変わりません。CLI の JSON の契約は、`canonical status` の `data.tools` に `antigravity` の項目が増えるだけです（項目の追加）。変わる配布資産は、`docs/canonical.md`（Antigravity の項）、`docs/reference_cli.md`（C45）、この `docs/migration.md`、版のファイル `spec-dock/system/spec-dock-version`（0.9.10）の4つです。

- パッケージを 0.9.10 に上げた後、各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行して配布資産を上げ、通常の PR でコミットします。0.9.9 以前（0.9.0 から）の配布資産のままでも動き、そこから上がります。画面の変更はパッケージが配るので、パッケージを上げるだけで届きます。CI の見本は版のファイルの版の SpecDock を入れて動きます。
- Antigravity の設定（#677）：作業用のworktreeで動く Antigravity は、作業ディレクトリの外にあるカタログに書くために、ユーザーの設定 `~/.gemini/antigravity-cli/settings.json` の `permissions.allow` に、`read_file(<カタログ>)` と `write_file(<カタログ>)` の2つの規則を1回だけ足します。足す1行は、作業用のworktreeで `spec-dock canonical status` が示します（`docs/canonical.md` の『ツールの設定』）。mainのチェックアウトの中で動くときは要りません。SpecDock はツールの設定のファイルを書き換えません。
- `canonical status --json` の `data.tools` に `antigravity` の項目（`session`、`needed`、`configured`、`sources`、`file`、`line`）が増えました。Antigravity の中（環境変数 `ANTIGRAVITY_AGENT`）の作業用のworktreeで規則がないと、警告 `CANONICAL_TOOL_SETTING_MISSING`（`details.tool` は `antigravity`）と足す1行を示します。`permissions.deny`・`permissions.ask` がカタログを覆うかを確かめられないときは `CANONICAL_TOOL_SETTING_UNKNOWN` を示します。Antigravity の外では、警告と `tools.status`・`tools.next_step` は前と同じです。配るスキルと `AGENTS.md` の『仕様の扱い』は変わりません。
- エージェントの種類の名前（#678）：ダッシュボードは、エージェントの種類を orca-web の部品の名前（Claude、Codex、Antigravity、Gemini など）で出すようになりました。orca-web の部品が知らない種類は、今までどおり種類の文字列で出ます。Antigravity と Gemini の名前を出すには、orca-web の main `4ad7471` 以降が要ります。利用者がすることはありません。
- 『これから』の指揮の線（#679）：リポジトリの構造の図と『横断の構造』のどちらでも、『これから』で、指揮の黄色い点線、同じ箱の親子の弧、動き、波紋、`Unscoped` の行が『いま』と同じ規則で出ます。『これから』で隠れた Scope の worktree のエージェントの線は、いちばん近い見える祖先の枠に落ちます。0.9.9 で『これから』だけにあった子の数の札はなくなり、『いま』と同じ見え方になります。既定が『これから』の『横断の構造』を開いたときにも、線が出ます。
- 常駐のダッシュボードは、パッケージの版の更新の後に、自動で起動し直します（60秒ごとの版の確認。`dashboard service install` のやり直しは要りません）。前面の `serve` は自分で起動し直します。
- 戻し方：0.9.10 に問題があれば、パッケージを 0.9.9 に戻します。`canonical status` の `tools.antigravity` と Antigravity の警告はなくなり、エージェントの種類は種類の文字列に、『これから』は線のない子の数の形に戻ります。ユーザーの設定に足した Antigravity の規則は、残しても害はありません。ブラウザーの保存のキーは変わりません。配布資産を 0.9.10 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を前のバイトに戻します。版のファイルだけを戻すと、0.9.9 の `canonical check` が 0.9.10 の資産を知らない変更として CI を止めます。

## 0.9.11 への更新

0.9.11 は、構造の図と『横断の構造』に「整えて収める」を加え（#684、#686）、道具の帯のボタンをアイコンだけにしてスマホでは『表示』メニューにまとめる（#687）版です。どれもパッケージが配るダッシュボードの画面だけの変更です。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）、コマンドの引数、CLI の JSON、ダッシュボードの JSON の版（`specdock.dashboard/v1`）、画面の道、ブラウザーの保存のキー（`specdock.graph.v3`、`specdock.allgraph.v1`）とその形は変わりません（契約の変更はありません）。変わる配布資産は、この `docs/migration.md` と版のファイル `spec-dock/system/spec-dock-version`（0.9.11）の2つです。

- 各リポジトリの `installation update` は必須ではありません。画面の変更はパッケージが配るので、パッケージを 0.9.11 に上げるだけで届きます。0.9.10 以前（0.9.0 から）の配布資産のままでも動き、`canonical check` も通ります。版のファイルをそろえたいときだけ、パッケージを上げた後に各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行し、通常の PR でコミットします。
- 整えて収める（#684、#686）：リポジトリの構造の図と『横断の構造』の道具の帯の常設のボタン（sparkle のアイコン）は「整えて収める」になりました。構造の図では画面の縦横比に合う折り返しの幅を選び直し、『横断の構造』では各リポジトリの図の幅を選んで兄弟のリポジトリを横に並べ、全体を1画面に大きく収めます。並べ直しは 0.2 秒ほどかけて動き、見ていた Scope とのつながりを保ちます（動きを減らす設定では、すぐに切り替わります）。配置が今より悪くなるときは、今の配置のままにします。木（tree）の形では、配置を変えずに収めます。
- 今までの「収める」は「配置を変えずに収める」として残り、`0` キーはこちらです。拡大・縮小・100%・配置を変えずに収めるは配置を変えません。選んだ配置はデータの更新で保たれ、表示の領域の大きさが変わったときと押し直したときに選び直します。範囲・形・絞り込みを変えたときや、ページを読み込み直したときは、既定の配置に戻ります（選んだ配置は保存しません）。範囲『全体』でリポジトリや Scope が多いと、押した後に数秒、画面が止まることがあります（既定の範囲では止まりません）。
- 道具の帯のアイコン（#687）：「整えて収める」、形（入れ子・木）、範囲（全体・いま・これから）のボタンは文字のないアイコンだけになり、名前はカーソルを重ねたときのホバー（title）と aria-label で示します。PC の形は、1つの切り替えのボタンから、範囲と同じ入れ子・木の2つの選択になり、選んでいる方が分かります。『これから』は新しいアイコン（線へ進む矢印）になり、sparkle は「整えて収める」だけに使います。スマホ（画面の幅 640px 以下）では、形と範囲が1つの『表示』ボタンにまとまり、押すとアイコンと名前のメニューが開きます（選んでいるものに印。キーボードの矢印と Esc でも操作できます）。押したときの振る舞いと保存されるものは変わりません。
- 常駐のダッシュボードは、パッケージの版の更新の後に、自動で起動し直します（60秒ごとの版の確認。`dashboard service install` のやり直しは要りません）。前面の `serve` は自分で起動し直します。開いているページは読み込み直すと新しい画面になります。
- 戻し方：0.9.11 に問題があれば、パッケージを 0.9.10 に戻します。道具の帯は文字のある形に、「収める」は1つに戻ります。ブラウザーの保存のキーは変わらないので、範囲と形の選択は残ります。配布資産を 0.9.11 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を前のバイトに戻します。版のファイルだけを戻すと、0.9.10 の `canonical check` が 0.9.11 の資産を知らない変更として CI を止めます。

## 0.9.12 への更新

0.9.12 は、常駐のダッシュボードが版の更新の後に起動し直さないことがある不具合の直し（#694）、スマホで構造の図と『横断の構造』が落ちることへの直し（#695）、今の画面の幅と倍率に合わせて並べ直すボタン（#697）、『横断の構造』の「整えて収める」の速さと空きの改善（#698）、『横断の構造』の範囲『全体』をスマホで軽くすること（#699）を届ける版です。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）、コマンドの引数、CLI の JSON、ダッシュボードの JSON の版（`specdock.dashboard/v1`）、画面の道、ブラウザーの保存のキー（`specdock.graph.v3`、`specdock.allgraph.v1`）とその形は変わりません（契約の変更はありません）。前面の `serve` で、確かめてもパッケージが見つからないときだけ、`/api/v1/repositories` の `server.installed_version` が `null` になります。変わる配布資産は、この `docs/migration.md`、版のファイル `spec-dock/system/spec-dock-version`（0.9.12）、`docs/reference_cli.md`（「版の更新」の項）の3つです。

- 各リポジトリの `installation update` は必須ではありません。直しと画面の変更はパッケージが配るので、パッケージを 0.9.12 に上げるだけで届きます。0.9.11 以前（0.9.0 から）の配布資産のままでも動き、`canonical check` も通ります。版のファイルと文書をそろえたいときだけ、パッケージを上げた後に各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行し、通常の PR でコミットします。
- 常駐の起動し直し（#694）：常駐のサーバー（`dashboard serve --service`）は、入っているパッケージの版を15秒ごと（今までは60秒ごと）に読み直します。版が変わったときに加えて、起動したときに読めた版が読めなくなったとき（uv がツールの venv を別の Python で作り直したときなど）も、5秒後に読み直して、なお読めなければ終了コード75で終わり、launchd と systemd が新しい版で起動し直します。版の変化からはおよそ15秒、パッケージが見つからなくなってからはおよそ20秒です。前面の `serve` は動き続け、標準エラーに1回知らせます。
- この直しは、0.9.12 を動かしているサーバーから効きます。0.9.11 以前のサーバーは、パッケージが見つからなくなったことを版の変化と見なさないので、0.9.11 から 0.9.12 への更新そのもので uv がツールの venv を別の Python で作り直すと、古いサーバーは終わらず、ページがエラー（500）を返し続けることがあります。更新から2分ほどたって `spec-dock dashboard service status --json` の `server.version` が `0.9.12` でなければ、一度だけ自分で起動し直します（macOS は `launchctl kickstart -k gui/$(id -u)/io.github.chemitaro.spec-dock.dashboard`、Linux は `systemctl --user restart spec-dock-dashboard`）。`dashboard service install` のやり直しは要りません。0.9.12 の後の更新では自動で起動し直します。
- スマホの直し（#695）：構造の図と『横断の構造』で、並べ直しの動きの終わりに、たくさんの CSS の transition が一斉に起きないようにしました。並べ直した配置があるとき、幅が同じで高さだけが小さく（25% 以下）変わったとき（スマホのアドレスバーの出入りなど）は、配置を選び直さずに、収め方だけを合わせ直します。PC でウィンドウの高さだけを少し変えたときも同じです。
- 幅に合わせて並べ直す（#697）：構造の図と『横断の構造』の道具の帯の収めるの組の、「整えて収める」と「配置を変えずに収める」の間に、新しいボタン（左右の縦の線の間に両向きの矢印のアイコン。名前はホバー（title）と aria-label の「今の幅と倍率に合わせて並べ直す」）が入りました。押すと、今の倍率のまま、見える幅 ÷ 倍率で折り返して並べ直し（『横断の構造』では図の領域の幅にし、兄弟のリポジトリは横に並んだまま）、横は見える幅に収め、縦は見ていた Scope の位置を保ちます。「整えて収める」で小さく収めた後でも、選んだ倍率で見える幅いっぱいの配置に戻せます。並べ直しは「整えて収める」と同じ 0.2 秒ほどの動きで、選んだ幅はズーム・パン・データの更新で保たれ、範囲・形・焦点（構造の図）やリポジトリの並び（『横断の構造』）を変えたときや読み込み直したときは既定の配置に戻ります（保存しません）。キーの割り当てはありません。スマホでも同じ組に入り、『表示』メニューは変わりません。
- 『横断の構造』の「整えて収める」（#698）：兄弟のリポジトリの枠の大きさの組み合わせを広く選ぶようにし、全体の中の空き（右下など）が減って、収める倍率が上がります。線の通り道の計算（routing）の結果を使い回し、使えるときは Web Worker で計算するので、待つ間も画面は止まりません（ボタンは待ちの表示になります）。画面が落ち着いているときに、押したときの計算を先回りで準備するので、準備の後は範囲『全体』でもすぐに描きます。準備の前に押すと、範囲『全体』では描き終わるまで数秒かかります。押した操作は、範囲などを変えて取り消さない限り、待つ間にデータや表示の大きさが変わっても捨てずに描きます。待つ間に変化が続いたときだけ、まれに範囲『全体』で数秒、画面が止まることがあります。
- 『横断の構造』の範囲『全体』を軽く（#699）：触れて操作する端末（スマホ、タブレット）では、詳しく見える倍率のときは見えている範囲とその近くの部品だけを描き、小さく見える倍率のときは部品を中身のない形にして線をまとめて描きます。配置と見た目の位置は変わりません。線の通り道の計算の Worker は1つにし、使わない間は止め、先回りの準備はしません。そのため、スマホの範囲『全体』で Worker が止まった後の最初の「整えて収める」は、描き終わるまでおよそ6秒かかります（その間も画面は止まりません）。PC の描き方と振る舞いは変わりません。
- 戻し方：0.9.12 に問題があれば、パッケージを 0.9.11 に戻します。0.9.12 の常駐のサーバーは版の変化を見て自動で起動し直します。道具の帯の幅に合わせて並べ直すボタンはなくなり、ブラウザーの保存のキーは変わらないので、範囲と形の選択は残ります。配布資産を 0.9.12 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を前のバイトに戻します。版のファイルだけを戻すと、0.9.11 の `canonical check` が 0.9.12 の資産を知らない変更として CI を止めます。

## 0.9.13 への更新

0.9.13 は、リポジトリの構造の図（#703）と『横断の構造』（#705）で、Scope に紐づかない worktree の行（Unscoped）と「ほかの場所」の行を折り返す版です。どれもパッケージが配るダッシュボードの画面だけの変更です。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）、コマンドの引数、CLI の JSON、ダッシュボードの JSON の版（`specdock.dashboard/v1`）、画面の道、ブラウザーの保存のキー（`specdock.graph.v3`、`specdock.allgraph.v1`）とその形は変わりません（契約の変更はありません）。変わる配布資産は、この `docs/migration.md` と版のファイル `spec-dock/system/spec-dock-version`（0.9.13）の2つです。

- 各リポジトリの `installation update` は必須ではありません。画面の変更はパッケージが配るので、パッケージを 0.9.13 に上げるだけで届きます。0.9.12 以前（0.9.0 から）の配布資産のままでも動き、`canonical check` も通ります。版のファイルをそろえたいときだけ、パッケージを上げた後に各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行し、通常の PR でコミットします。
- 構造の図の Unscoped の行（#703）：Scope に紐づかない worktree が多いリポジトリで、図の上の Unscoped の行が横一列に伸びて図の幅を越え、「全体を収める」や「整えて収める」の倍率がその行の右端で決まって図全体が小さくなっていました。行は図のレイアウトの幅で折り返し、行の下の端は今の位置のまま、段が増えると上に伸びます（段の間は 8px）。「整えて収める」も、選ぶ幅の候補ごとに、その幅で折り返した行の大きさで測ります。項目の順、+N の畳み、押したときの動き（パネル、チャット、線の強調）は変わりません。
- 『横断の構造』の行（#705）：リポジトリの枠の中の Unscoped の行は、その枠の中身の幅で折り返し、行の1段の幅が枠の最小の幅にならなくなりました。すべての枠の上の「ほかの場所」の行は、外側の棚の幅で折り返します。行の段の分だけ枠の中身と枠は下がります。「整えて収める」の探索も同じ幅で枠を測ります。1つの項目が幅より広いときだけ、その項目の幅まで枠が広がります（隠しません）。
- 常駐のダッシュボードは、パッケージの版の更新の後に、自動で起動し直します（0.9.12 のサーバーは版を15秒ごとに読み直します。`dashboard service install` のやり直しは要りません）。前面の `serve` は自分で起動し直します。開いているページは読み込み直すと新しい画面になります。
- 戻し方：0.9.13 に問題があれば、パッケージを 0.9.12 に戻します。行は1段の並びに戻ります。ブラウザーの保存のキーは変わらないので、範囲と形の選択は残ります。配布資産を 0.9.13 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を前のバイトに戻します。版のファイルだけを戻すと、0.9.12 の `canonical check` が 0.9.13 の資産を知らない変更として CI を止めます。

## 0.9.14 への更新

0.9.14 は、ダッシュボードの Scope の横の欄に「VS Code で開く」（VS Code のロゴと `Open`）を足す版です（#710）。押した端末の VS Code で、その Scope の worktree を開きます。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）、コマンドの引数、CLI の JSON、ダッシュボードの JSON の版（`specdock.dashboard/v1`）、画面の道、ブラウザーの保存のキーとその形は変わりません。ダッシュボードの `GET /api/v1/repositories` の `server` に `server.vscode`（`{enabled, client, authority, problem}`）が増えるだけで、ほかの鍵は変わりません（ほかの契約の変更はありません）。変わる配布資産は、`docs/reference_cli.md`（「VS Code で開く」の節）、この `docs/migration.md`、版のファイル `spec-dock/system/spec-dock-version`（0.9.14）の3つです。

- 各リポジトリの `installation update` は必須ではありません。ボタンと判定はパッケージが配るので、パッケージを 0.9.14 に上げるだけで届きます。0.9.13 以前（0.9.0 から）の配布資産のままでも動き、`canonical check` も通ります。参照文書と版のファイルをそろえたいときだけ、パッケージを上げた後に各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行し、通常の PR でコミットします。
- VS Code で開く（#710）：横の欄の見出しの「Orca で開く」の隣に出ます（orca-web の有無によりません）。使える worktree のない Scope、`?embed=1` の画面、幅 390px 以下の画面には出ません。ホストの画面（接続元が loopback かホスト自身の Tailscale のアドレス）では `vscode://file/<worktree のパス>/` でホストの VS Code が開き、ほかの端末では `vscode://vscode-remote/ssh-remote+<接続先>/<worktree のパス>/` で Remote-SSH がホストの worktree を開きます。接続先は、設定の `ssh_host`、画面を開いた `Host` の名前（ホストの Tailscale の IPv4 か MagicDNS の名前のとき）、MagicDNS の名前、Tailscale の IPv4 の順です。
- 設定：利用者の `config.json` の最上位の節 `vscode`（`{"vscode": {"enabled": true, "ssh_host": null}}`、どちらも省けます）。既定は有効です。壊れた節はボタンを出さない側に倒し、理由は `dashboard list` の `config_problems` に出ます。ほかの節には影響しません。
- 端末の側の前提：押す端末に VS Code、別の端末から開くには Remote-SSH 拡張と、Tailscale 経由のホストへの SSH の接続が要ります。ブラウザーと VS Code が開く前に確認を出します。作業中の窓を置き換えたくないときは、VS Code の `window.openFoldersInNewWindow` を `on` にします。
- 常駐のダッシュボードは、パッケージの版の更新の後に、自動で起動し直します（`dashboard service install` のやり直しは要りません）。前面の `serve` は自分で起動し直します。開いているページは読み込み直すと新しい画面になります。
- 戻し方：0.9.14 に問題があれば、パッケージを 0.9.13 に戻します。ボタンは消え、設定の節 `vscode` は読まれなくなります（消さなくてかまいません）。配布資産を 0.9.14 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を前のバイトに戻します。版のファイルだけを戻すと、0.9.13 の `canonical check` が 0.9.14 の資産を知らない変更として CI を止めます。

## 0.9.15 への更新

0.9.15 は、ダッシュボードの構造の図と横断の構造で、Orca の指揮の線（黄色い線）を、PC の負荷が高いときにも見えるようにし、画面を軽くする版です（#722、#725）。コマンドの数（71）、カタログの形式（format 1）、`workspace.json` の版（4）、コマンドの引数、CLI の JSON、ダッシュボードの JSON の版（`specdock.dashboard/v1`）とその鍵、設定、画面の道、ブラウザーの保存のキーとその形は変わりません（公開の契約の変更はありません）。変わる配布資産は、この `docs/migration.md` と、版のファイル `spec-dock/system/spec-dock-version`（0.9.15）の2つです。

- 各リポジトリの `installation update` は必須ではありません。画面の直しはパッケージが配るので、パッケージを 0.9.15 に上げるだけで届きます。0.9.14 以前（0.9.0 から）の配布資産のままでも動き、`canonical check` も通ります。この文書と版のファイルをそろえたいときだけ、パッケージを上げた後に各リポジトリで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行し、通常の PR でコミットします。
- 流れる線の実線（#722）：流れる指揮の線の下に、細く薄い実線を描きます。点はその上を流れます。点のアニメーションが描けないほど重いときも、線は実線として見えます。待つ線と終わった線は今までどおりです。
- Orca を読めない間の保持（#722）：Orca の要約を一時的に読めない間も、最後に読めた要約で、最大5分は指揮の線と帯を描き続けます。5分を過ぎても読めなければ、今までどおり線と帯を外します。Orca の印と「Orca で開く」は今までどおりで、読めない間は出ません（線の端は箱の上辺につきます）。
- 作り直しを減らす（#725）：取得の時刻だけが違う要約では、指揮の線と帯を作り直しません。
- 重い間は点を止める（#725）：ページの長いタスクが続く間（重い間）は、流れる点を止めて線ごとに1枚にします。静かになれば、また流れます。
- 常駐のダッシュボードは、パッケージの版の更新の後に、自動で起動し直します（`dashboard service install` のやり直しは要りません）。前面の `serve` は自分で起動し直します。開いているページは読み込み直すと新しい画面になります。
- 戻し方：0.9.15 に問題があれば、パッケージを 0.9.14 に戻します。線は 0.9.14 の描き方に戻ります。配布資産を 0.9.15 に上げた後なら、その更新の PR（版のファイル `spec-dock/system/spec-dock-version` を含む）を `git revert` して、配布資産を前のバイトに戻します。版のファイルだけを戻すと、0.9.14 の `canonical check` が 0.9.15 の資産を知らない変更として CI を止めます。

## 0.9.16 への更新

0.9.16 は、実験の worktree から共有の仕様や GitHub を誤って変更するのを防ぎます。保護を有効にするには、実験を始める前に外部 CLI を更新し、`spec-dock --version` で 0.9.16 を確認してください。

- 実験の検出（#728）。`spec-dock/.agent/experiment.json` があれば、印が壊れていても実験として扱います。実験の中では `canonical status`、`workspace doctor`、`worktree list`、`worktree show` に警告が付き、`canonical link` や `work start` などは `CANONICAL_EXPERIMENT_CHECKOUT`（終了コード3）で止まります。リンクを張り直さず、実験の統括に知らせてください。
- 実験の保護と復旧案内（#730）。通常のチェックアウトから実験を対象に `worktree remove` や `worktree bootstrap` を実行すると、`CANONICAL_EXPERIMENT_PROTECTED`（終了コード3）で止まります。印に含まれる `spec-dock canonical link` の案内も実験用の案内に置き換わります。実験の後片付けは統括に任せてください。
- 保護のために各リポジトリの `installation update` は必須ではありません。0.9.15 から変わる配布資産は `spec-dock/docs/canonical.md`、`.agents/skills/spec-dock/SKILL.md`、`spec-dock/docs/migration.md`、`spec-dock/system/spec-dock-version` の4つです。手引きとスキルもそろえるには、CLI の更新後に通常のチェックアウトで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行し、差分を PR にまとめます。
- 0.9.15 に戻すと実験の保護がなくなります。先に実験を止め、配布資産を更新した場合は更新の PR を取り消して4つとも元の内容に戻し、0.9.15 の wheel を入れ直してください。版のファイルだけを戻すと、旧版の `canonical check` が残りの変更を認識できません。

## 0.9.17 への更新

実験の操作を含め、全84コマンドになりました。外部 CLI を更新し、通常のチェックアウトで `spec-dock --version` が 0.9.17 を返すことを確認してください。

- 実験の作業場所（#716）。`spec-dock experiment create` で実験用の worktree を作り、`experiment list` と `experiment show` で状態を、`experiment diff` で差分を確認できます。終了時は `experiment remove ID --path W --save` で保全と削除を計画し、対象を確かめてから `--yes` を付けて実行します。
- 比較と採用（#717）。`experiment compare`（C80）で開始時の正本、今の正本、実験の案を比べます。競合があれば採用は止まります。`experiment adopt`（C81）で選べるのは実験だけが変更した対象 Issue の仕様3文書です。実行には採否の記録、候補に合う独立審査の記録、`--yes` が必要です。
- 保全先の確認（#747）。削除時の `saved_ref` の `experiment_id` と対象 ID を照合し、同じ clone の Git 共通ディレクトリを基点に `relative` が示す `spec-dock-experiments/v1/saved/<ID>/` を確認します。表示上の絶対パスが伏せられていても、保全なしとは限りません。回収前に `record.json` の ID・基点、`manifest.json`、`patch.json` と `sidecar/` の写しを照合してください。
- 提案と判断（#748）。`experiment request`（C82）で提案の版を固定し、`experiment record`（C83）で判断を追記します。`experiment history`（C84）で削除後も履歴を参照できます。記録だけで実行や採用が許可されることはありません。
- 実験の操作に各リポジトリの `installation update` は必須ではありません。0.9.16 から変わる配布資産は `.agents/skills/spec-dock/SKILL.md`、`spec-dock/docs/README.md`、`spec-dock/docs/canonical.md`、`spec-dock/docs/cli-redesign-guide.html`、`spec-dock/docs/reference_cli.md`、`spec-dock/docs/todo.md`、`spec-dock/docs/migration.md`、`spec-dock/system/spec-dock-version` の8件です。そろえるには CLI 更新後に通常のチェックアウトで `spec-dock installation update --target <チェックアウト> --backup-dir <新しい外のディレクトリ> --yes` を実行し、差分を PR にまとめます。
- 0.9.16 に戻すと、実験の操作や履歴の参照が使えなくなります。先に実験を止め、案と判断の記録を保全してください。配布資産を更新した場合は更新の PR を取り消すか退避先から8件すべてを復元し、0.9.16 の wheel を入れ直します。

## 0.9.18 への更新

作業を休止するコマンドが加わり、全85コマンドになりました。本体と作業ツリーの版が違うと、閲覧時に警告が出て、`work start` や `work finish` などの変更操作は止まります（#764・#765・#766）。共有の本体を替える前に、下の「版を切り替える前に」（#767）に沿って作業を区切ってください。所管の共有先で台帳なし、または正常な台帳で対象行なしと確認できた先は未凍結として扱います。凍結・破損・矛盾・競合・確認不能の先は更新対象から外してください。

- 工程表（#757・#758・#759・#774・#776・#779）。Dashboard で全 Initiative の作業順と依存を見渡せます。親の枠線は親自身の状態を色で示し、最後のバーの列で終わります。完了の◇とそのための余分な段をなくし、直下の達成率と閉じ待ちを左の固定列に移しました。
- 判断の依頼（#786）。`decide` の作成時と判断材料や種類の更新時には、本文、2つ以上の選択肢、推奨する選択肢と理由が必要です。`todo check` は題だけの未完了の親 todo などに `TODO_CONTENT_MISSING` を警告します。警告だけなら終了値は0です。
- メモ（#793）。`todo update --note` だけでも親やサブタスクの履歴にメモが1件残ります。
- 休止（#795）。他の PC で作業していないことを確認し、`spec-dock work pause <ID> --yes` で直接選択と GitHub の `spec-dock:in-progress` ラベルを外します。Scope は開いたままで、ブランチも残ります。`active clear` 後でも休止でき、再開時は `work start <ID> --branch <既存名>` を使います。
- 依存（#761・#796）。親子関係を含む新たな循環を拒否し、既存の循環は同期時や構造の図で知らせます。登録済みの `dependency add --dry-run` と未登録の `dependency remove --missing-ok --dry-run` は成功し、変更なしと表示します。予行の status は `planned`、JSON の `data.result.would_change` は変更なしなら false、変更予定なら true です。実行して変更がなければ `unchanged` です。
- 常駐処理（#791）。macOS では自動保存と Dashboard の launchd 登録を保護するため、本人の HOME、plist の場所、既定または登録済みの状態ルートを確認します。確認できない環境では `LAUNCHD_CONTEXT_MISMATCH` で登録操作を止めます。pytest では実サービスの管理コマンドを遮断します。一時 HOME だけでは手動実行を隔離できません。

0.9.17 から変わる配布資産は `.agents/skills/spec-dock/SKILL.md`、`.agents/skills/spec-dock-grill-with-docs/SKILL.md`、`spec-dock/docs/README.md`、`spec-dock/docs/canonical.md`、`spec-dock/docs/cli-redesign-guide.html`、`spec-dock/docs/reference_cli.md`、`spec-dock/docs/todo.md`、`spec-dock/docs/migration.md`、`spec-dock/system/spec-dock-version` の9件です。

1. 独立した環境に検証済みの 0.9.18 の wheel を導入し、その CLI で `spec-dock installation show --project "$ROOT" --json` を確認します。許可された対象だけで `spec-dock installation update --target "$ROOT" --dry-run --json` を実行し、変更予定を照合します。
2. 外部の新しい退避先を指定し、`spec-dock installation update --target "$ROOT" --backup-dir "$BACKUP" --yes` で更新します。差分を PR にまとめ、検査後に本体を切り替えます。各作業ツリーで `spec-dock --version` が 0.9.18、`installation show` の relation が `match`、再予行で変更なしと確かめてから再開します。
3. 0.9.17 に戻すときは展開を止め、対象ごとに編集を保全し、退避先の `static/` と照合して更新の PR 全体を取り消します。9件すべての復元と検証済みの 0.9.17 の wheel を組み合わせて再検査します。旧 CLI の `installation update` で逆向きに更新しないでください。

## 0.9.19 への更新

### Dashboard で本人が答える（#782・#783・#784・#785・#789）

0.9.18 以前は会話で受けていた答えを、本人が「人のタスク」の親の単独の詳細画面から保存できます。期限や止まる仕事を一覧で確認し、本文の図、選択肢、推奨と理由を読み比べて答えます。担当が回収する前は訂正でき、回収した後は追記できます。訂正前の内容も同期先に残り得ます。

`dashboard serve` のヘルプも回答の保存を案内します。本人認証はありません。回答を受ける前に、待ち受けを `127.0.0.1` に限るか、Tailscale の ACL などで本人の端末だけが接続できることを確認してください。

1. 担当は `todo list --status answered` で回収待ちを、`todo list --status open` で回収済みの未完了を確認します。新しい `todo collect` で CLI は全86コマンドになりました。
2. 親の `todo show` で版を確認し、`todo collect ID --expect-revision HEX --json` で回収します。成功時の回答原文と回収 ID を対で保持します。
3. 反映後、サブタスクを処理し、`todo done ID --by agent --expect-collection UUID --record PATH` に回収 ID と原文の参照を渡します。追記が届いたら再度回収して反映します。[人のタスクの手順](todo.md#本人に答えてもらう)と配布スキル、[CLI 参照](reference_cli.md)も更新しました。

### 編集と画面の変更

- 判断を確認に変えるときは `todo update ID --kind check --clear-options` で選択肢と推奨を外せます。`--clear-recommendation` は推奨と理由だけを外します。回答後の選択肢と推奨は変更できません（#794）。
- todo 本文の PlantUML では通常の矢印ラベルを命令と取り違えにくくしました。危険な命令は引き続き拒否します。複雑な表記では誤拒否が残る場合があります（#792）。
- 上部タブの余分なスクロールバーをなくし、依存グラフは必要なときに詳細を開けます（#810・#811）。工程表では選択した仕事の依存線をたどれます。親の進捗は帯と左の固定列の円で確認できます（#812・#814）。
- 工程表の点、左列、詳細でエージェントの配置を、統括との線、配色と凡例で指揮関係を確認できます。名前は Orca が返した場合だけ表示し、なければ「名前不明」と種類、ID を表示します（#813）。
- リポジトリ切替メニューは階層表示になり、タスク一覧でも長い名前や末尾のリポジトリを選びやすくなりました（#818）。

### 更新と復旧

下の「版を切り替える前に」に従い、作業を区切ります。所管の最新の共有先で台帳がない、または正常な台帳に対象行がないと確認できれば未凍結です。凍結・破損・矛盾・競合・確認不能の先は更新から外します（#808）。

0.9.18 から変わる配布資産は `.agents/skills/spec-dock/SKILL.md`、`.agents/skills/spec-dock-grill-with-docs/SKILL.md`、`spec-dock/docs/README.md`、`spec-dock/docs/canonical.md`、`spec-dock/docs/cli-redesign-guide.html`、`spec-dock/docs/reference_cli.md`、`spec-dock/docs/todo.md`、`spec-dock/docs/migration.md`、`spec-dock/system/spec-dock-version` の9件です。

1. 独立した環境に検証済みの 0.9.19 の wheel を導入します。その CLI で `spec-dock installation show --project "$ROOT" --json` を確認し、許可された対象だけで `spec-dock installation update --target "$ROOT" --dry-run --json` の変更予定を照合します。
2. `spec-dock installation update --target "$ROOT" --backup-dir "$BACKUP" --yes` で更新します。退避先は既存の親の下の未使用の絶対パスです。途中のリンクを解決した実体がすべての作業ツリー、Git 管理領域、導入したパッケージとその環境の外にあることを確認します（#807）。
3. 差分を PR にまとめ、検査後に本体を切り替え、常駐の Dashboard を再起動します。各作業ツリーで `spec-dock --version` が 0.9.19、`installation show` の relation が `match`、再予行で変更なしと確かめて再開します。
4. 0.9.18 に戻すときは展開と回答の受付を止め、回答履歴と作業中の編集を保全します。退避先の `static/` と照合し、更新の PR 全体を取り消して9件を復元します。検証済みの 0.9.18 の wheel に戻し、常駐の Dashboard を再起動して版を再確認します。旧 CLI の `installation update` で逆向きに更新せず、未反映の回答は会話で確認してください。

## 0.9.20 への更新

- #819 Dashboard の横断画面で表示するリポジトリと並び順を選べます。選択はブラウザーに保存され、個別画面は引き続き使えます。
- #839 正本の同期で古い `index.lock` が残った場合は `spec-dock canonical status` の案内に従います。Git のタイムアウトを記録し、処理結果が不明な場合は同期を止めます。状態を確認してから再開してください。
- #842 広い画面では todo 本文の表や図が横幅を使えるようになりました。注意書きなどの記法と例は [本文で使える部品](todo.md#本文で使える部品) にあります。
- #832 `spec-dock dashboard sender --set HANDLE` で共通の送信元を設定すると、Dashboard は親への回答・訂正・追記を保存後、担当へ Orca で一度だけ通知します。保存と通知の結果は別々に表示されます。通知が届かなくても回答を再送せず、担当は `todo list --status answered` で回収待ちを確認します。解除は `spec-dock dashboard sender --clear` です。
- #847 外付けボリュームの再マウントでデバイス番号が変わっても、v2 の作業先記録はボリューム UUID と inode で照合し、同じ作業先での `work start` が止まる問題を修正しました。

旧版の checkout に物理識別子だけが一致しない記録が残った場合、全記録がこの条件を満たし、Git の追跡外かつ無視対象なら静的更新前に解除できます。作業者が停止したことと対象の ROOT を確認し、`spec-dock active clear --project ROOT --all --dry-run --json` で予定と版の警告を確認します。意図どおりなら `spec-dock active clear --project ROOT --all --yes --json` でローカル記録だけを解除します。リンクと GitHub の作業中表示は変わりません。作業開始前に版をそろえてください。

「版を切り替える前に」に従い、凍結中または状態を確認できない先を除きます。0.9.19 から変わる静的資産は `.agents/skills/spec-dock/SKILL.md`、`spec-dock/docs/README.md`、`spec-dock/docs/cli-redesign-guide.html`、`spec-dock/docs/reference_cli.md`、`spec-dock/docs/todo.md`、`spec-dock/docs/migration.md`、`spec-dock/system/spec-dock-version` の7件です。

1. 独立した環境に検証済みの 0.9.20 の wheel を導入します。その CLI で `spec-dock installation show --project "$ROOT" --json` を確認し、許可された対象だけで `spec-dock installation update --target "$ROOT" --dry-run --json` の変更予定を照合します。
2. `spec-dock installation update --target "$ROOT" --backup-dir "$BACKUP" --yes` で更新します。退避先は既存の親の下の未使用の絶対パスです。途中のリンクを解決した実体がすべての作業ツリー、Git 管理領域、導入したパッケージとその環境の外にあることを確認します（#807）。
3. 差分を PR にまとめ、検査後に本体を切り替え、常駐の Dashboard を再起動します。各作業ツリーで `spec-dock --version` が 0.9.20、`installation show` の relation が `match`、再予行で変更なしと確かめて再開します。
4. 0.9.19 に戻すときは展開と回答の受付を止め、回答履歴と作業中の編集を保全します。退避先の `static/` と照合し、更新の PR 全体を取り消して7件を復元します。検証済みの 0.9.19 の wheel に戻し、常駐の Dashboard を再起動して版を再確認します。旧 CLI の `installation update` で逆向きに更新せず、未反映の回答は会話で確認してください。

## 0.9.21 への更新

- #844 更新前に、エージェントが呼ぶ `todo add`、`update`、`done`、`snooze`、`cancel`、`reopen` に毎回 `--by agent` を付けてください。`--json`、`--yes`（`-y`）、`--non-interactive` のいずれかを使う場合や標準入力が端末でない場合は、予行でも `--by agent` または `--by human` が必須です。人が対話端末でこれらの指定を使わずに操作すると、従来どおり human として扱います。
- #854 `work start` は同じ clone の移行前の worktree（schema 3）を照合から外します。古い記録が残っていても開始できます。識別の不一致で止まった場合は `error.details.record_path` と `error.details.worktree_path` で原因の記録と作業ツリーを確認できます。
- #860 同じ clone の別の worktree で物理識別が一致しない記録は、移行済みかどうかを問わず `work start` が読み飛ばします。記録ごとに警告 `SIBLING_SELECTION_IGNORED` が出て、`record_path` と `worktree_path` を確認できます。
- #853 回答通知の件名と本文で、本人の回答を Dashboard が中継したことを明示します。
- #820 Dashboard の全リポジトリ表示では「↑↓」から同じ親の中でドラッグまたは上下ボタンで並べ替えられます。子孫も一緒に移動し、順序はこのブラウザーに保存されます。「名前順に戻す」でも絞り込みは残ります。人のタスクでは候補だけが並び替わり、行と「次の未回答」は急ぐ順のままです。

「版を切り替える前に」に従い、凍結中または状態を確認できない先を除きます。0.9.20 から変わる静的資産は `.agents/skills/spec-dock/SKILL.md`、`spec-dock/docs/reference_cli.md`、`spec-dock/docs/todo.md`、`spec-dock/docs/migration.md`、`spec-dock/system/spec-dock-version` の5件です。

1. 独立した環境に検証済みの 0.9.21 の wheel を導入します。その CLI で `spec-dock installation show --project "$ROOT" --json` を確認し、許可された対象だけで `spec-dock installation update --target "$ROOT" --dry-run --json` の変更予定を照合します。
2. `spec-dock installation update --target "$ROOT" --backup-dir "$BACKUP" --yes` で更新します。退避先は既存の親の下の未使用の絶対パスです。途中のリンクを解決した実体がすべての作業ツリー、Git 管理領域、導入したパッケージとその環境の外にあることを確認します（#807）。
3. 差分を PR にまとめ、検査後に本体を切り替え、常駐の Dashboard を再起動します。各作業ツリーで `spec-dock --version` が 0.9.21、`installation show` の relation が `match`、再予行で変更なしと確かめて再開します。
4. 0.9.20 に戻すときは展開と回答の受付を止め、回答履歴と作業中の編集を保全します。退避先の `static/` と照合し、更新の PR 全体を取り消して5件を復元します。検証済みの 0.9.20 の wheel に戻し、常駐の Dashboard を再起動して版を再確認します。旧 CLI の `installation update` で逆向きに更新せず、未反映の回答は会話で確認してください。

## 0.9.22 への更新

Dashboard の単独タブで、右上の歯車から「全体の設定」を開けます（#821）。作業を終えた repository の「表示しない」をオンにすると、この PC の Dashboard を見るすべてのブラウザーで、次の取得から選択・絞り込み・並べ替えと横断の全画面（概況、構造、人のタスク）から消えます。登録と同期は続きます。CLI の `dashboard hide`、`dashboard show` と同じ印を使います。

再表示するには、切り替えメニュー末尾の「表示しない N件（全体の設定）」から開き、該当行の「表示しない」をオフにします。設定ファイルで隠した行や登録先を一意に判別できない行など、鍵の付いた行は変更できません。埋め込みでは歯車もリンクも表示されません。

「版を切り替える前に」に従い、凍結中または状態を確認できない先を除きます。0.9.21 から変わる静的資産は `spec-dock/docs/reference_cli.md`、`spec-dock/docs/migration.md`、`spec-dock/system/spec-dock-version` の3件です。

1. 独立した環境に検証済みの 0.9.22 の wheel を導入します。その CLI で `spec-dock installation show --project "$ROOT" --json` を確認し、許可された対象だけで `spec-dock installation update --target "$ROOT" --dry-run --json` の変更予定を照合します。
2. `spec-dock installation update --target "$ROOT" --backup-dir "$BACKUP" --yes` で更新します。退避先は既存の親の下の未使用の絶対パスです。途中のリンクを解決した実体がすべての作業ツリー、Git 管理領域、導入したパッケージとその環境の外にあることを確認します（#807）。
3. 差分を PR にまとめ、検査後に本体を切り替え、常駐の Dashboard を再起動します。各作業ツリーで `spec-dock --version` が 0.9.22、`installation show` の relation が `match`、再予行で変更なしと確かめて再開します。
4. 0.9.21 に戻すときは展開と回答の受付を止め、回答履歴と作業中の編集を保全します。退避先の `static/` と照合し、更新の PR 全体を取り消して3件を復元します。検証済みの 0.9.21 の wheel に戻し、常駐の Dashboard を再起動して版を再確認します。旧 CLI の `installation update` で逆向きに更新せず、非表示の印は旧版でも CLI で確認してください。

## 0.9.23 への更新

iPhone などの WebKit のブラウザー（Safari、iPhone の Chrome）から、人のタスクの回答を保存できるようになります（#864）。これまでは Dashboard が全応答に `Referrer-Policy: no-referrer` を付けていたため、WebKit が回答の送信に `Origin: null` を付け、受付が 403 で断っていました。画面には「下書きをコピーして、単独の詳細を開き直してください。」が出たままになり、回答は保存されていませんでした。0.9.23 は `same-origin` を返します。別のサイトへ参照元を送らないことは変わらず、別のオリジンからの送信は引き続き 403 で断ります。人のタスクの本文を画面の幅いっぱいに表示し、回答欄を本文の下に置く変更（#863）も含みます。

「版を切り替える前に」に従い、凍結中または状態を確認できない先を除きます。0.9.22 から変わる静的資産は `spec-dock/docs/migration.md`、`spec-dock/system/spec-dock-version` の2件です。

1. 独立した環境に検証済みの 0.9.23 の wheel を導入します。その CLI で `spec-dock installation show --project "$ROOT" --json` を確認し、許可された対象だけで `spec-dock installation update --target "$ROOT" --dry-run --json` の変更予定を照合します。
2. `spec-dock installation update --target "$ROOT" --backup-dir "$BACKUP" --yes` で更新します。退避先は既存の親の下の未使用の絶対パスです。途中のリンクを解決した実体がすべての作業ツリー、Git 管理領域、導入したパッケージとその環境の外にあることを確認します（#807）。
3. 差分を PR にまとめ、検査後に本体を切り替え、常駐の Dashboard を再起動します。各作業ツリーで `spec-dock --version` が 0.9.23、`installation show` の relation が `match`、再予行で変更なしと確かめて再開します。iPhone で開いていた詳細は、再起動の後に読み込み直してから送ってください。古いタブに残った下書きは、先に写してください。
4. 0.9.22 に戻すときは展開と回答の受付を止め、回答履歴と作業中の編集を保全します。退避先の `static/` と照合し、更新の PR 全体を取り消して2件を復元します。検証済みの 0.9.22 の wheel に戻し、常駐の Dashboard を再起動して版を再確認します。旧 CLI の `installation update` で逆向きに更新しないでください。0.9.22 では WebKit からの回答が再び 403 になるので、回答は Chromium 系のブラウザーから送ってください。

## 0.9.24 への更新

別の作業ツリーに古いデバイス ID の選択記録が残っていても、別の Issue の作業を開始・休止できるようになります（#866、#867）。`work start` と `work pause` は、別の作業ツリーで Scope ID と GitHub 参照の両方が対象と異なる場合に限り、物理識別の不一致を読み飛ばします。現在の作業ツリー、同じ対象、読み取れない記録の保護は維持します。古い記録は書き換えません。

「版を切り替える前に」に従い、凍結中または状態を確認できない先を除きます。0.9.23 から変わる静的資産は `spec-dock/docs/migration.md`、`spec-dock/system/spec-dock-version` の2件です。

1. 独立した環境に検証済みの 0.9.24 の wheel を導入します。その CLI で `spec-dock installation show --project "$ROOT" --json` を確認し、許可された対象だけで `spec-dock installation update --target "$ROOT" --dry-run --json` の変更予定を照合します。
2. `spec-dock installation update --target "$ROOT" --backup-dir "$BACKUP" --yes` で更新します。退避先は既存の親の下の未使用の絶対パスです。途中のリンクを解決した実体がすべての作業ツリー、Git 管理領域、導入したパッケージとその環境の外にあることを確認します（#807）。
3. 差分を PR にまとめ、検査後に本体を切り替え、常駐の Dashboard を再起動します。各作業ツリーで `spec-dock --version` が 0.9.24、`installation show` の relation が `match`、再予行で変更なしと確かめて再開します。
4. 0.9.23 に戻すときは展開を止め、作業中の編集と選択記録を保全します。退避先の `static/` と照合し、更新の PR 全体を取り消して2件を復元します。検証済みの 0.9.23 の wheel に戻し、常駐の Dashboard を再起動して版を再確認します。旧 CLI の `installation update` で逆向きに更新しないでください。別の Issue の古い記録で休止が再び止まる場合があります。

## 0.9.25 への更新

0.9.23 と 0.9.24 のどちらからも直接更新できます。

- 人のタスクをリポジトリ横断の「まとめ」に並べられます。回答と完了は各タスクに記録します。表示は「決める」「確認」「作業」の3種類で、一覧は「今日まで・仕事が止まっている」「今週」「急がない」の順です。
- Dashboard は複数リポジトリを扱う画面に統一しました。単独リポジトリ用の画面は廃止し、旧リンクは新しい画面へ転送します。構造グラフの計算中も画面を操作できます。説明資料のコードブロックにはコピー用のボタンが付きます。
- 0.9.24 の修正（#867）も含みます。別の作業ツリーに残る古いデバイス ID の記録は、Scope ID と GitHub 参照が両方異なる場合に限り、work start と work pause を妨げません。

「版を切り替える前に」に従い、凍結中または状態不明の対象を除きます。独立した環境の 0.9.25 で、対象ごとに次を実行します。

1. `spec-dock installation show --project "$ROOT" --json` と `spec-dock installation update --target "$ROOT" --dry-run --json` で対象と差分を確認します。スキル、文書、デザインシステム、版番号が変わり、code-block.js が加わります。管理ファイルに未知の編集があると更新は止まります。編集を別に退避して旧版を復元し、再予行してください。
2. すべての作業ツリー、Git 管理領域、パッケージ環境の外にある既存の親の下で未使用の絶対パスを選び、`spec-dock installation update --target "$ROOT" --backup-dir "$BACKUP" --yes` を実行します。退避した static/ と照合し、必要なローカル編集を反映して PR にします。
3. 検査と統合後に本体を切り替え、常駐 Dashboard を再起動します。各作業ツリーで版が 0.9.25、installation show の relation が match、再予行で差分なしと確認します。
4. 戻すときは編集と選択記録を保全し、更新 PR 全体を取り消して追加ファイルも戻します。元の版の wheel に戻して Dashboard を再起動し、版を照合します。旧 CLI で逆向きに更新しません。

## 0.9.26 への更新

- 配布ファイルの更新に失敗したとき、エラーの種類や対象を確認しやすくなりました。更新先の作業ツリーで途中にコミットが変わった場合は、差分を確認してから予行をやり直してください（#874）。
- 同じリポジトリの別の作業ツリーでコミットしても、手元の `work start` は続きます。手元の作業ツリーで変更を検出した場合は引き続き停止します（#875）。
- Dashboard では、Orca が返すエージェント名と会話名で作業を見分けられます（#876）。
- Dashboard で表示するリポジトリと並び順をタブごとに選べます。別のタブで変更しても今の表示は変わりません。選択と並び順は URL に入るので、ブックマークから同じ表示を開けます（#877）。

## 新規導入

```sh
spec-dock installation init /absolute/project --dry-run --json
spec-dock installation init /absolute/project --yes --json
spec-dock installation show --target /absolute/project --json
spec-dock --project /absolute/project workspace validate --json
```

対象は正確なGit worktree root一つです。initは新writerのworkspace宣言と静的資産だけを置き、既存の配布先fileがあれば書込み前に停止します。main/linkedを一括導入せず、runtime、直接作業記録、Git内の独自領域を作りません。

## static資産の更新・削除

### 版を切り替える前に

上の「0.x.y への更新」の各記事は、その版を出した時点の過去の記録です。現在の一律の更新に使わず、この節の順に対象ごとに判断します。たとえば 0.6.0 の #529 と 0.8.0 の #554 にある「見るだけ」は当時の説明で、今の Dashboard は、人のタスクの親の単独の詳細画面から回答・訂正・追記を保存します（[人のタスクの使い方](todo.md#本人に答えてもらう)）。版の一致は変更の許可ではなく、版のずれは閲覧を止めません。診断の読み方とコマンドごとの扱いは[CLI参照の「版の確認と変更の可否」](reference_cli.md#版の確認と変更の可否)にあります。

#### 1. 凍結の台帳を確かめる

- 置き場：本人の決定（2026-12-15）で、所管の GM・PM の担当 Scope の直下の `discussions/freeze-ledger.json`（共有カタログ）と決めています。統括は所管から、repository（`host/owner/name`）に対応するカタログと担当 Scope の正確な参照を受け、切替表に書きます。製品のチェックアウトや PC の設定に写しを置きません。
- Scope の `discussions/rules.md` は日常の作業で新しいファイルを作らないよう案内しますが、この台帳は本人の決定で置き場を決めた運用の記録で、その案内の対象外です。通常の議論や `artifact create` の経路では作りません。作成と追記は所管の GM・PM が本人の決定の時点で行い、共有を確かめます。ほかの担当は読むだけです。
- 形式は時系列の配列です（例の repository は架空です）。各行は repository、`state`（`frozen` か `released`）、維持する版、決定の日時、本人の決定の記録への参照、担当、解除の条件を持ちます。

```json
[
  {"repository": "github.com/example/frozen-app", "state": "frozen", "version": "0.9.17", "decided_at": "2026-12-15T10:00:00+09:00", "decision": "<本人の決定の記録への参照>", "owner": "<所管の GM・PM>", "release_condition": "本人が解除を決めるまで"},
  {"repository": "github.com/example/paused-tool", "state": "frozen", "version": "0.9.17", "decided_at": "2026-12-15T10:05:00+09:00", "decision": "<本人の決定の記録への参照>", "owner": "<所管の GM・PM>", "release_condition": "移行の検証が終わったら"},
  {"repository": "github.com/example/paused-tool", "state": "released", "version": "0.9.17", "decided_at": "2026-12-18T09:00:00+09:00", "decision": "<本人の解除の決定の記録への参照>", "owner": "<所管の GM・PM>", "release_condition": "解除済み"}
]
```

- 日常の作業でも、依頼や割当の記録にある `host/owner/name` と所管から受けた共有カタログ・Scope の参照を照合し、所管の共有済みの最新版と一致することを確かめます。手元の写しだけでは不在を判断できません。
- 所管不明・読取不能・根拠不足・未同期・破損・矛盾・競合なら変更を止め、統括（いなければ利用者）に照合を返します。台帳があれば、行を絞る前に配列全体の形式、履歴と決定の整合を確かめます。
- 共有先に台帳がないと確認できれば、未凍結として進めます。正常な台帳に対象行がなければ、未凍結として進めます（空配列や他の repository の `frozen` だけの場合も同じです）。いずれも台帳の新設も `released` の追記も別の解除証跡も不要です。
- 正常な台帳を `host/owner/name` で絞り、対象の最後の行が `released` なら進めます。`frozen` なら全 clone・worktree で変更を止めます。未凍結でも版・改変・承認の条件を守ります。
- 停止時は依頼も割当もせず、既にある割当も止めます。`installation update`（`--dry-run` を含む）、`installation uninstall`、通常の変更とその計画、直接の編集、PR の反映を発行しません。閲覧、台帳の管理、既存の自動保存、表示の既読は続けます。Dashboard の非表示や版の一致では解除になりません。CLI は台帳を読まないので、担当が運用で守ります。
- 確かめる時点：統括は切替表を作るときと割り当てる前、実行の担当は各変更の直前です。
- 解除の順：本人の決定 → 所管の担当が履歴に追記 → 共有済みの最新の状態と根拠を照合 → 対象を調べ直す → 許可された版合わせ → 再検査 → 開発の再開。

#### 2. 切替表を作り、作業を区切る

- 環境担当が、配布元の SHA、候補と復旧用の wheel の出所とハッシュ、同梱の版印・inventory・タグとの対応と入手できるかを照合します。
- 共有の本体を替える前に、独立した環境の候補 CLI を絶対パス（例 `"$CANDIDATE"`）で使います。`"$CANDIDATE" dashboard list --json` の `data.result.repositories[]` の各 `main_checkout`、担当が `git worktree list --porcelain` などで確かめた利用中の root、登録のない申告先のそれぞれに、`"$CANDIDATE" installation show --project "$ROOT" --json` を1回ずつ実行します。列挙と集計では GitHub に問い合わせません。
- 非表示、repository 不明、同じ repository の別 clone も行を残します。`registry_error` があれば母数は不明です。読めない行や対応の分からない行は保留にします。
- 数え方：登録の件数、識別できた repository の数、対象 root の数を別々に数え、同じ root を二重に数えません。旧版、凍結、要対応、未確認を独立に数え、重なり（例 旧版かつ凍結）を書きます。要対応は、許可済みで版や資産の対処が要る行で、変更できるとは限りません。

記入例（架空。`/w/...` は root、`/backups/...` は保全先）

| 時点 | repository・登録名 | clone・root・branch・HEAD | 担当 | worker・保存・選択 | 本体（候補／現行） | 両版・relation・reason | current／known-old／missing／unknown／unsafe | 台帳の参照・確認者・状態 | 保留の理由 | 対処・保全先・復旧用の本体 | PR・検査した SHA | 再開 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 12-20 10:00 | github.com/example/app・app | main・/w/app・main・1a2b3c4 | PM-A | なし・保存済み・なし | 0.9.18／0.9.17 | 0.9.18 と 0.9.17・`checkout_older`・null | 90／8／0／0／0 | ledger#3・GM-B・`released` を確認 | なし | update・/backups/app-1・0.9.17 の wheel | #12・9f8e7d6 | 再検査の後に可 |
| 12-20 10:05 | github.com/example/frozen-app・frozen-app | main・/w/frozen・main・5d6e7f8 | PM-C | なし・保存済み・なし | 0.9.18／0.9.17 | 0.9.18 と 0.9.17・`checkout_older`・null | 90／8／0／0／0 | ledger#1・GM-B・`frozen` | 凍結（変更を発行しない） | なし | なし | 不可（閲覧だけ） |
| 12-20 10:10 | github.com/example/lib・lib | 別 clone・/w/lib-2・iss-00042・0a1b2c3 | PM-D | 稼働中・未保存・iss-00042 | 0.9.18／0.9.17 | 0.9.18 と不明・`undetermined`・`missing` | 90／7／1／0／0 | 未確認 | 共有先が未同期で照合できず、worker が区切れていない | 延期・なし・0.9.17 の wheel | なし | 保留 |

集計の例：登録 3、repository 3、root 3。旧版 2（凍結との重なり 1）、凍結 1、要対応 1、未確認 1。

- 作業の区切り：統括と担当が日時を合わせ、新しい作業を始めず、処理の終了、保存、直接選択を確かめます。`work finish` まで進めない worker には、検証済みの同版の本体を独立した環境に残し、その選び方を確かめます。稼働先の保全や継続が決まらない、一覧の母数が分からないときは延期します。強制終了はしません。本体を替えると次の起動から判定が変わり、旧版のチェックアウトでは `work finish` や `work start` も止まり得ることを先に知らせます。

#### 3. 許可した root を更新し、PR で届ける

- 事前に用意した更新用のチェックアウトを1つ選びます。版が先行する間は、対応する独立の CLI を使います。旧版で `work start` が止まっても選択を偽らず、installation の経路を使います。
- 上の手順で未凍結（台帳なし・対象行なしを含む）を確認し、`installation show` を確かめた後、既知の旧版、同版の既知の差分、許可された欠損の補充だけを `"$CANDIDATE" installation update --target "$ROOT" --dry-run --json` で計画します。未導入は `installation init` の前提を確かめます。本体の方が古い（`package_older`）か本体の版が不明（`package_invalid`）なら update は止まるので、本体を選び直します。改変（`unknown`）や危険な実体（`unsafe`）は退避して手で照合します。版印だけを直すことはしません。
- 適用は、許可・対象・差分を確かめ直し、`--dry-run` を `--backup-dir "$BACKUP" --yes` に替えます。`BACKUP` は全 worktree、Git の管理領域、パッケージの外で、既存の物理の親の下の未使用の絶対パスです。保全と復元の確認、変更と退役、最後の版印の公開を、計画と実績で照らします。更新の差分全体を PR に載せ、保全物や選択は入れません。
- PR の検査：提供側の `.github/scripts/specdock-ci-check.sh` は指定した SHA のソースから wheel を作り、利用側の見本 `docs/ci/spec-dock-check.yml` は版印の `v` タグで入れます。検査の対象は `canonical check` の HEAD か `--commit` のコミットで、未コミットの差は見ません。既知の旧版の版印だけなら `SPEC_DOCK_VERSION_MISMATCH` の警告で終了0、`STATIC_ASSET_INVALID` などは `CANONICAL_CHECK_FAILED`（終了7）です。タグがなければ、検査の前に導入で失敗します（未検査）。見本は共有の最新版との差を検査せず、既存の workflow は自動では更新されません。指定したタグがない、または内容が違うときは切替可にしません。対応する公開物のない開発版を、同じ名前の公開タグで代用しません。
- 切替：PR の検査の合格を確かめ、予定の時刻に環境担当が検証済みの本体を選びます。PATH と shim の `spec-dock --version`、Dashboard の稼働版、登録の同期の状態を別々に確かめます。登録先の版の差ではサービスを再起動しません（本体の交換や消失ではサービスが終了75で再起動し、前面の実行は通知して続きます）。
- 再開：各担当が検査済みの更新を利用中の branch に反映し、各 root で `installation show`、更新の再計画、閲覧、通常の変更の計画（例 `branch create --dry-run`）を照らします。`relation` が `match`、`init_only` 以外がすべて `current`、退役の残りなし、再計画で変更なし、ほかの拒否なし、未凍結を確認済み（台帳なし・対象行なしを含む）、の先から再開します。凍結先は、内容が変わっていないことと閲覧だけを確かめます。

#### 4. 途中で止まったとき、切り戻すとき

- 展開を止め、操作済みの先を一覧にします。終了値、`effects` の成功・不明・未実施、HEAD と branch、選択、登録、保全物、残った資産を照らします。操作の再送や自動の復元はしません。許可を確かめ直し、`installation show` と計画で残差を調べてから、新しい明示の操作を決めます。版印だけで完了とはしません。
- 切り戻すときは、対象ごとに保全した差分と編集を確かめ、更新の PR 全体を取り消します（`git revert`）。対応する検証済みの本体と組にし、取り消しの PR の検査と、各 root の再検査（3. の再開の条件）をくり返します。旧 CLI の `installation update` で逆向きに更新しません。復旧に関わる未確認の行があれば展開の停止を続け、ほかの対象は対応する本体を分けます。共有の本体を一律に戻しません。

### 操作のコマンド

```sh
spec-dock installation update --target /absolute/project --dry-run --json
spec-dock installation update --target /absolute/project --backup-dir /absolute/new-static-backup --yes --json
# 正確な対象のtool資産削除が許可されている場合だけ
spec-dock installation uninstall --target /absolute/project --backup-dir /absolute/new-uninstall-backup --yes --json
```

版4（新writer）のworkspaceで既知path/hashのstatic filesだけを変更します。更新は欠けたfileを補い、既知旧bytesを置換し、既知旧runtime filesと外した雛形を個別退役させます。削除も所有権検証を行い、workspace宣言・ignore規則・仕様・Artifact・Workbench・直接記録・directoryを残します。未知改変は人間によるmergeへ戻し、directoryごとの削除はしません。

旧static bytes/modeを `backup/static/<relative>` へ保存し、別の一時場所へ実際に復元して比較します。backup先は全clone worktree、Git metadata、installed packageの外で、既存の通常parent下の新しい絶対pathです。既存backupを再利用しません。

## 途中で停止した場合

dry-runは書込み・backup・GitHub更新・Start lockを行いません。適用途中のexit6は確認済み・unknown・未実施effectsを区別します。残った候補、backup、実体pathを保全し、観測してから新しい明示操作を判断します。自動巻戻しやjournal replayはありません。コードrevertはGitHubへの完了・作成効果を元へ戻しません。
