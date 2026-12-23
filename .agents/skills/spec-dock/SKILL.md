---
name: spec-dock
description: Operate and author SpecDock scopes, canonical documents, Artifacts, dependencies, work and native Git worktrees through the installed external CLI. Use for an in-scope SpecDock outcome and verify the command result and actual post-state.
---

# SpecDock

Use the installed external `spec-dock` console. Read current root and leaf help before commands; canonical documents and actual CLI/Git/GitHub evidence are authoritative. The repository shim only delegates through PATH. Do not execute checkout Python, the retired fixed bundle or shared control as a fallback.

Business commands support Linux and macOS with Python 3.10+. Other operating systems return `UNSUPPORTED_PLATFORM` (exit 3) before project admission or effects. Help, version and completion remain context-free utilities.


## Distinguish the four owned layers

- `src/spec_dock/` is provider development source. `src/spec_dock/runtime/` implements the packaged CLI; `src/spec_dock/assets/` is the provider authority for shipped static content.
- The actual command is the non-editably installed external package in the user's tool environment. Editing source or switching a checkout branch does not update that installed package. Updating it is user/tool-environment-wide, not a runtime copy inside each consumer.
- `spec-dock/docs`, `spec-dock/system`, `spec-dock/templates`, the root `.agents/skills` skill projection, workspace declaration and shim are static projections in one explicit consumer worktree. Claude Code reaches the skills through `.claude/skills/<name>` -> `../../.agents/skills/<name>` relative links that the Claude Code side creates, not SpecDock. Installation init/update does not silently update another worktree.
- `spec-dock/.agent/work-target/target-<32-hex-token>.json` is an ignored, worktree-local direct record. The opaque filename token identifies one captured record; it is not a Scope ID, GitHub issue number, UUID or operation journal entry.

Choose package update, static installation/update, or lifecycle operation according to the layer that actually owns the requested outcome. Do not describe parity between layers as proof that another layer was updated.

## 版と凍結

ここは、下の `canonical link`、`work finish`、`installation update` などの案内より先に従う。手順の全体は `spec-dock/docs/migration.md` の「static資産の更新・削除」、診断の読み方とコマンドごとの扱いは `spec-dock/docs/reference_cli.md` の「版の確認と変更の可否」にある。

- 変更の依頼・割当・実行の前に、既存の割当でも、対象の repository（`host/owner/name`）を所管の GM・PM が示す共有カタログ・Scope と照合し、共有済みの最新版で Scope 直下の `discussions/freeze-ledger.json` を確認する。台帳があれば全体の形式と決定の履歴を先に照合する。所管不明・読取不能・根拠不足・未同期・破損・矛盾・競合なら変更を止め、統括（いなければ利用者）に照合を返す。
- 共有先に台帳がないと確認できれば、未凍結として進める。正常な台帳に対象行がなければ、未凍結として進める（空配列や他の repository の `frozen` だけの場合を含む）。どちらも台帳の新設も `released` の追記も別の解除証跡も不要。
- 正常な台帳で対象の最後の行が `released` なら進める。`frozen` なら全 clone・worktree で変更を止める。通常の変更とその `--dry-run`、`installation update` と `uninstall`、直接の編集、PR の反映にも適用する。未凍結でも版・改変・承認の条件を守る。閲覧は続けてよい。CLI は台帳を読まない。台帳を作り、追記するのは所管の GM・PM だけ。
- `SPEC_DOCK_VERSION_MISMATCH` か `SPEC_DOCK_VERSION_UNVERIFIED` で止まったら、同じコマンドを再送せず、`details.next_step` と `spec-dock installation show --target <root> --json` で照合して統括に返す。`next_step` は更新の許可ではない。`spec-dock/system/spec-dock-version` だけを直さない。選択を偽らない。止まったまま `canonical link` や `work finish` を繰り返さない。
- 閲覧の結果に付いた同じ警告は、結果を使ってよいが、書く許可にはならない。
- 終了6（partial）なら、`effects` と現物（HEAD、branch、選択、作成先、登録、保全物）を照らしてから、新しい明示の操作を決める。

## 仕様の扱い

`spec-dock/workspace.json` の `schema_version` が 4 のリポジトリでは、次に従う。

- 仕様は `spec-dock/initiatives/` にある。普通のファイルとして読み書きする。
- 仕様は Git で扱わない（`git add`、`commit`、`stash`、`reset`、`checkout`、`clean` を仕様に使わない）。保存と共有は、1〜2分のうちに自動で行われる。
- 仕様が見えない、またはリンクの異常を示されたときは、`spec-dock canonical link` を実行する。サンドボックスの中で拒否されたら、利用者に、普通の端末での実行を頼む。
  - `CANONICAL_EXPERIMENT_CHECKOUT`、`CANONICAL_EXPERIMENT_PROTECTED` はリンクの異常ではない（実験のworktree。印は `spec-dock/.agent/experiment.json` で、あれば中身によらず実験とみなす。最小の中身は文字列の `experiment_id`・`base`・`sidecar` で、エラーと `canonical status` に表示するだけ）。リンクを直さず、SpecDock の書込を試さず、`help` の一般の復旧の手順にも従わず、実験の統括に返す。
- 読み書きを拒否されたときは、`spec-dock canonical status` が示す1行の設定を、利用者に伝える。自分でツールの設定を変えない。
- 検索では、パスを明示する（`rg 語 spec-dock/initiatives/`、コードと一緒なら `rg 語 . spec-dock/initiatives/`）。
- Scope のディレクトリは `spec-dock/initiatives/<区切り>/<ID>/`（区切りは番号の千ごとの範囲。例 `spec-dock/initiatives/00000-00999/iss-00454/`）に平らに並ぶ。場所は `spec-dock scope show <ID> --json` の `path` で確かめる。親、子、依存は、ディレクトリの位置ではなく `spec-dock scope show <ID> --json` で確かめる。
- ID は `<種類>-<番号5桁>` で、コマンドの入力は0埋めしなくてよい（`iss-454` は `iss-00454`）。slug はなく、`scope create` と `scope import github` に `--slug` を付けない。題名は GitHub の題名が正本で、どの言語でもよい。既定のブランチ名は `<ID>`。
- 構造（作成、親子、依存、状態、題名、種類）は、SpecDock のコマンドだけで変える。Scope のディレクトリの名前を変えたり、別のディレクトリの下へ動かしたりしない。親の付け替えは `spec-dock scope move <ID> --parent <親>`（GitHub の親だけが変わり、ディレクトリは動かない）。
- `SCOPE_KIND_CHANGED` で止まったら、種類のラベルを戻すか作り直すかを利用者に確かめ、`recovery` の手順に従う。`work start` が警告 `SCOPE_IN_PROGRESS` を返したら、別のPCで作業中でないかを利用者に確かめる。
- `*.conflict-*` のファイルがあれば、中身を元のファイルに統合してから、そのファイルを消す。
- Claude Code の隔離セッション（`--worktree`）では、仕様を読むだけにする。
- 作業を終えるときは `spec-dock work finish` を使う。保存が確かめられるまで（最大180秒）待つ。確かめられずに止まったら、`spec-dock canonical status` を見る。
- リンクを消すときは `rm spec-dock/initiatives` と書く。末尾に `/` を付けない。mainのチェックアウトで `git clean -ff` を使わない。

利用者向けの用意、ツールの設定の1行、同期が止まったときの扱いは `spec-dock/docs/canonical.md` にある。

## 作業の休止と再開

`active clear` はこの作業ツリーの選択だけを解除し、GitHub に作業中の印を残します。途中で休むときは、開始・終了処理が終わり、他の PC で作業していないことを確かめてから `spec-dock work pause iss-3 --yes` を実行します。選択が空でも使えます。別の Scope を選択中か、同じ clone の他の worktree で対象を選択中なら停止します。再開には `spec-dock work start iss-3 --branch iss-00003` のように既存のブランチを指定します。完了するときは `work finish` で仕様の保存を確認して閉じます。休止に失敗したら自動で再送せず、GitHub、`spec-dock scope show iss-3 --json`、各 worktree の `spec-dock active show --json` を照合します。

## CUE の Scope と説明資料

SpecDock 0.4.0 から、新しい Scope は CUE の Scope である。SpecDock 0.5.0 は `schema_version` が 4 のリポジトリだけを扱い、3 のリポジトリでは、どのコマンドも `CANONICAL_NOT_MIGRATED` で止まる（移し方は `spec-dock/docs/migration.md`）。

- `scope create` と `scope import github` には、`--assurance <light|standard|strict|critical>` と、空白だけでない `--assurance-reason <理由>` を必ず付ける（ないと `ASSURANCE_REQUIRED`）。レベルは失敗したときの影響と回復の難しさで選び、親の計画の切り分けで決めた値を使う。
- 正本は `requirement.cue`、`design.cue`、`plan.cue`（`requirement.cue` があれば CUE の Scope）。保証レベルは `requirement.cue` の `assurance` だけに書き、途中で書き換えてよい。人向けの説明は `explanation.html` の Markdown に書き、雛形の印の行を消す。
- 書いたら `spec-dock scope check <ID>` で、誤りと指摘がなくなるまで直す（`cue` v0.17.1 以上が要る）。`spec-dock scope render <ID>` で HTML に描ける。
- 作業しながら `plan.cue` の手順の `status`（`todo`、`doing`、`done`、`dropped`）を直接書き換え、`scope check` で確かめる。専用のコマンドはない。
- `work finish` は CUE の Scope を検査し、誤りが残れば何も書かずに `SCOPE_CHECK_FAILED` で止まる。直してから、もう一度 `work finish` を実行する。
- 詳しくは `spec-dock/docs/authoring/cue.md`（型、番号、規則、保証レベル、コード）と `spec-dock/docs/authoring/explanation.md`（説明資料）を読む。0.4.0 より前に作った Markdown の Scope を直すときは `spec-dock/docs/authoring/overview.md` から書く。

## Resolve the context and target

1. Bind one repository/worktree, using its exact absolute root with `--project` when needed.
2. Prefer the explicit Initiative, Epic, Issue or path supplied by the request or approved plan. Resolve it to one canonical path under `spec-dock/initiatives/`.
3. If a Scope is needed without an explicit selector, inspect `spec-dock active show --json` and use the deepest unambiguous Scope in its valid chain. Empty, stale, corrupt or ambiguous observations do not supply a mutation target.
4. Read the target metadata, parent chain and relevant Requirement, Design, Plan and Report. Preserve their distinct authority; Artifact and external model output remain evidence until explicitly adopted.

## Execute the requested outcome

Read help, inspect the necessary preconditions, execute the in-scope command and verify its effects and post-state. A request or approved plan authorizes ordinary documented local, Git and GitHub effects; routine operations do not need command-by-command permission. Keep lifecycle admission, implementation, review, delivery and merge evidence separate.

- New Scope creation always uses `--backend github`; GitHub issues the number. Preserve existing IDs/ref/path and do not create offline/local Scopes or add UUID Scope identities.
- Start accepts Initiative, Epic and Issue. A new branch needs `--base REF`; existing branch reuse needs explicit `--branch NAME` and no base. Start checks live readiness outside the short exclusion, then rechecks same-clone reservations, checks out and publishes one direct target while excluded.
- One worktree has at most one direct target. Only Start acquires it. `active set TARGET` keeps only the same valid direct target and at most repairs its navigation links; an empty or different target requires Start. `active clear` releases the captured direct record without closing GitHub or changing branch.
- Start, Clear and a clearing Finish align the ignored relative links `spec-dock/active/{initiative,epic,issue}` with the direct target chain or `system/active-none/<role>`. They are human navigation only: never read them as the selection, and treat `active.link` effects and `ACTIVE_LINK_NOT_UPDATED` warnings as derived-view results that do not change the selection outcome.
- Finish completes the fixed GitHub Scope and confirms closed(completed) before clearing only the captured selection. It stays on the branch. Parent completion requires every descendant to be completed or closed as not planned; an open or unknown descendant stops it with `DESCENDANT_NOT_COMPLETED`. Finish is not handover or proof of delivery, test, review or merge completion.
- Branch leaves change/observe native Git refs without a branch registry. `branch switch` checks out under the same clone Start lock as Start and link writes (`--lock-timeout`); `START_LOCK_BUSY` means another Start or switch is running, so retry later instead of using raw Git. Dependency mutations use metadata through the CLI.
- Sync observes current same-clone main/linked worktrees and their direct targets; it writes no cache, generation or projection and does not infer running agent processes. Use `--source github` for explicit live lifecycle observations.
- Installation changes only known static resources in one worktree. Its skill files live only in the fixed SpecDock slots under `.agents/skills`; it never manages other skills, `.claude/skills` links or host configuration such as `.claude/settings.json`. Update/uninstall remove only known earlier `.claude/skills/spec-dock*` copies and skip a slot reached through a link. Init refuses existing destinations. Update/uninstall require verified external preservation for changes; unknown modified files require manual merge. Package updates are separate from static updates.

## 人のタスク

人にしかできない判断・確認・操作を、そのリポジトリのカタログの `todos/` に登録して追う（`spec-dock todo`。使い方、記録の形、設定、集約は `spec-dock/docs/todo.md`、引数と契約は `spec-dock/docs/reference_cli.md`）。GitHub には何も送らない。

`todo add`・`update`・`done`・`snooze`・`cancel`・`reopen` の `--by` は操作した者を示します。依頼先が本人でも、エージェントは端末や子・一括操作でも毎回 `--by agent` を付けます。人が省略できるのは標準入力が端末で、`--json`、`--non-interactive`、`--yes`（`-y`）をどれも使わないときだけです。`--dry-run` でも同じです。省略できない場合は `TODO_INVALID`（終了2）で保存せずに止まります。

- 人が端末で入力する例は `spec-dock todo add --title "請求先の確認"` です。
- 人の自動処理では `spec-dock todo add --title "請求先の確認" --by human --json` とします。
- エージェントが本文を直す例は `spec-dock todo update ID --by agent --body-file request.md --json` です。
- `todo list`・`todo show` と、agent として回収する `todo collect` に `--by` は付けません。Dashboard の回答と訂正は human として記録されます。

- 登録しない：会話の中で答えが返るもの（Claude Code や Codex の複数の質問も同じ）。PR のマージ待ち（ダッシュボードの表示を使う。意図して登録するのは妨げない）。作業者から統括への問いは Orca で行う。統括が答えられず人に上げるときだけ、統括が `decide` で登録する。
- 登録する：答えを待ったままターンを終えるとき、人しかできない操作をすぐにしてもらえないとき、数日かかる確かめ、期限のある行為。`spec-dock todo add --by agent --role <役割> --kind <種類>`（`decide`、`check`、`operate`、`act` から選ぶ。`todo` は人だけ）で、`--body`（背景と問い）、`--reply-to`（答える場所）、`--effort`（所要時間）を書く。`decide` は選択肢と推奨を付ける。止める Scope があれば `--blocks <ID>` を付ける。登録してから、止まらない作業を続ける。
- 人もエージェントも `decide` には空白でない本文（`--body` または `--body-file`）、異なるキーの `--option KEY=TEXT` 2件以上、その中の `--recommend KEY` と空白でない理由 `--reason TEXT` が必要です。本文には決めること、背景と根拠、各案の影響、分析と推奨理由、止まる仕事と続ける仕事、期限と回答後の担当・行動を書きます。
- `todo update` は親もサブタスクも `--note` だけで履歴に1件追記します。`--note` が未指定で欄に変更がなければ `unchanged` です。`--dry-run` は更新予定を表示し、保存しません。親の種類・本文・選択肢・推奨を指定すると、同じ値でも更新後が `decide` なら判断材料をすべて検査します。未指定欄は保持し、選択肢の指定は全置換です。推奨キーと理由は一緒に指定します。題名や期限だけの変更は対象外です。
- 親の種類だけを変えると選択肢と推奨は残ります。判断を確認に変えて両方を外す例は `spec-dock todo update ID --kind check --clear-options --by agent` です。`--clear-recommendation` は選択肢を残し、推奨キーと理由だけを外します。更新後が `decide` の場合や、解決時の選択を失う場合は解除できません。回答が未回収の間は更新できず、回収後は選択肢と推奨の値を変えられません。
- `todo check` は有効な親（`open` と `snoozed`）の本文不足と、`decide` の選択肢不足・推奨なしを親ごとに1件の `TODO_CONTENT_MISSING` で知らせます。警告だけなら終了0です。
- まとめ：1つの作業の手順は本文の `:::steps` に書く。本人が別々に動く場合はタスクを分け、`spec-dock todo summary create --by agent --role worker --title TITLE --purpose TEXT --entry 1=ID` で並べる。同じ番号は並行できる。旧形式のサブタスクは `spec-dock todo show <親>` で残りを確認する。
- 閉じる：答えを受けた担当が `spec-dock todo done <ID> --by agent --record <原文の記録>` で閉じ、原文の記録（ファイルか URL）へのリンクを残す。統括は、始めるときに `spec-dock todo list` を読み、答えが出たのに閉じていないものを閉じる。
- 上の閉じ方は、画面の回答歴がない親（会話など画面の外で答えを受けたもの）に使う。Dashboard で答えた親は、下の「担当の回収と完了」の順で回収してから閉じる。
- 守ること：秘密の値を書かない（操作のコマンドは書いてよい）。Claude Code の隔離セッション（`--worktree`）では、仕様と同じく読むだけにし、登録は統括に頼む。

本人は Dashboard の親の詳細で根拠を読んで答え、担当はどの版を受け取って反映したかを回収 ID で確かめて閉じる。手順の全体は `spec-dock/docs/todo.md` の「本人に答えてもらう」と同じ。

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

ここが、回答歴のある親の閉じ方です。画面の回答歴がない親（会話など画面の外で答えを受けたもの）は、上の「閉じる」の `todo done ID --by agent --record` で閉じ、回収 ID を付けません。

1. 着手と再開のとき：`spec-dock todo list --status answered --all-repositories --json`（回収待ち。`derived.answer_state` が `pending`）と、`spec-dock todo list --status open --all-repositories --json`（`derived.answer_state` が `collected` の回収済みで未完了）の2つを読みます。既定の絞り込みは `open` です。`counts.answered` は絞り込み前の数です。`repositories` の `status`（`unreadable`、`duplicate`）と警告を見て、空の一覧だけで判断しません。登録簿にない作業先（`canonical link --no-schedule`）は、そのチェックアウトで `spec-dock todo list --status answered --json` と `spec-dock todo list --status open --json` を読み、同じ条件で回収待ちと回収済みの未完了を探します。
2. 対象の照合：登録済みの作業先では `items` の `repository` と `ref` を確かめ、`spec-dock todo show REF --json` と、対象のチェックアウトの `spec-dock todo show ID --json` を突き合わせます。登録簿にない作業先では `REF` を使わず、対象のリポジトリとチェックアウトを確認し、個別一覧の親 ID・題名・回答履歴を同じ場所の `spec-dock todo show ID --json` と照合します。
3. 回収：回収待ちなら、`show` の `data.result.revision` で `spec-dock todo collect ID --expect-revision HEX --json` を実行します。回収は親 ID だけで、`REF` とサブタスクでは回収できません。成功した `data.result` の `todo.history[derived.answer_index].note`（受け取った原文）と `derived.collection_id`（回収 ID）を組で保持します。版を省くと処理したときの最新版を受け取ります。`--dry-run` の予定や一覧の値を回収 ID に使いません。回収すると親は `open` に戻ります。
4. 再開：回収済みなら、`show` の全部の回収の区切りと、実際の反映先から続けます。追記があれば、前の回収 ID が残っていても回収待ちを先にします。別の担当が回収し直していたら、回収 ID だけを差し替えず、反映していない分を照らします。
5. 完了：反映した後、サブタスクを処理してから `spec-dock todo done ID --by agent --expect-collection UUID --record PATH --json` で閉じます。`--record` には答えの原文の参照を必ず渡します。反映の事実は別に確かめ、自由文から `--choice` を推し量りません。回収待ちの間は親もサブタスクも閉じません。回収後の取り消しも `spec-dock todo cancel ID --reason TEXT --expect-collection UUID --by agent` です。初めの答えの後は、延期と問いの差し替えはできません。
6. 止まったとき：`TODO_ANSWER_STALE`（古い版か回収 ID）、`TODO_ANSWER_STATE`（状態の違い）、終了6（partial）、応答が分からないときは再送しません。`todo show`、`todo check`、`canonical status`、ファイルの実体と `effects` を確かめます。`TODO_CONFLICT_COPY` では、写しにしか答えがなくても完了が通る場合があります。両方の原文を保全して統合し、検査が通るまで反映と完了を止めます。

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

## Documents and Artifacts

Load only sources needed for the task: canonical metadata/docs, named direct-child Artifacts and rules, dependencies and applicable references under `spec-dock/docs/`. Use `workspace validate`, `workspace sync`, `active show` and relevant queries when verifying that changed surface.

Author canonical Requirement, Design, Plan, Report and accepted ADR when requested or assigned by the approved plan. Use `artifact create --scope TARGET --type TYPE --title TITLE --json` for a supported Markdown type, then populate the returned `data.result.artifact.path`. Use `artifact import file PATH --scope TARGET --json` for one complete opaque evidence file. Prepare other formats in an ignored Workbench and import the completed file; do not invent an Artifact ID or filename. Artifact creation and content authoring are one requested outcome.

## Destructive boundary

Require an exact target and destructive result in the request or approved plan for `scope delete`, `installation uninstall`, `worktree remove`, `canonical remove`, and `canonical unregister`. For unregister, the request or approved plan must explicitly name the exact registered catalog path and authorize deleting its registration and sync state. A diagnostic or `--yes` alone grants no permission. Understand project-owned `make init` effects before executing bootstrap. Once authorized, execute and verify rather than returning the command for manual entry. Reconfirm only if the actual scope materially exceeds the authorization. Keep any repository human PR merge gate.

## Failure and protected data

Use commands for metadata, lifecycle, dependencies, selection and native worktrees. Do not manufacture state by hand after a failed command. Ordinary file editing has no shared SpecDock lock or permission enforcement.

Preserve raw Git error details and the CLI's confirmed/unknown/not-attempted effects. Keep backups, uncertain records and candidates. Inspect actual local/remote state before a new explicit operation; do not automatically replay an unknown GitHub mutation, revert Git effects or resume a retired journal. Broken or multiple direct records are diagnostics, not an empty worktree.

## Report

Return the resolved target/path, material command effects, verification and remaining gates. A successful query, readiness result or document review does not by itself finish the Issue.
