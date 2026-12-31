# plan-store

Private plan drafts for harnesses without a native plan mode, and a project-keyed
archive of approved plans. Every plan records the harness that wrote it.

## Why

Claude Code already persists every plan it drafts to `~/.claude/plans/<codename>.md`. That
store is a **drafting scratchpad**: flat across every repo, randomly named
(`immutable-herding-noodle.md`), no frontmatter, no project key, no outcome. It cannot
answer *"what did I approve in this repo, and did it land?"* — so in practice the plans are
invisible, and users experience them as ephemeral even though they are on disk.

The archive keeps only approved plans. OpenClaw and Pi Roam have no native plan
mode, so they also need a place to recover unfinished work without letting it
appear in approved history.

**This is not `docs/progress/`.** A tracker is shared, committed, zoomed-out checkbox state
that collaborators audit — it belongs in the repo. A plan is private, zoomed-in, one-off
execution detail, which is why Claude Code itself writes it to a *user-level* path. This is
the ephemeral layer given a filing system; it links *up* to the tracker, never replaces it.

## Harness drafts

The plan-mode skill of [OpenClaw](../../harnesses/openclaw/skills/plan-mode/SKILL.md)
and of [Pi Roam](../../harnesses/pi-roam/skills/plan-mode/SKILL.md) saves one private
Markdown file per plan, even without a config. The draft is the recovery copy,
not a record of consent.

`draft new` requires `--harness openclaw` or `--harness pi-roam`. The value is
written to the draft's `harness` field, stays through every revision, and is
copied to the archive on approval. The list is closed and has no default, so a
draft cannot be filed under the wrong harness by omission. A draft keeps the
harness that created it when another harness resumes it. Both `list` commands
show the field.

```text
~/.lightbridge/projects/<key>/plans/
├── drafts/<YYYY-MM-DD_HHMM>_<slug>-<suffix>.md    draft or paused
└── <YYYY-MM-DD_HHMM>_<slug>.md                    approved history
```

Only the `draft` commands share a project key across Git worktrees. They use
Lightbridge's [main_checkout](../lightbridge/lb_resolve.py) to find the primary
checkout (or bare owner), then its existing project key and `[plans]` setting.
Outside Git, pass the same folder each time. The original checkout, branch,
base commit, session and ID stay with the draft. Branch and base can be
`none` (detached, unborn or outside Git). The ID suffix distinguishes plans
with the same title and time. Keep private state local; omit credentials,
personal details and patient data.

The helper serializes writes with per-key advisory locks in
`~/.lightbridge/projects/.plan-store-locks/`, outside the directories that
`lb mv` merges. For a configured project moved with `lb mv`, show the plan
again from the new location. The original checkout stays in the draft, but
the old token no longer works. A conflicting config root blocks approval.
Paths are compared after home expansion and symlink resolution. A legacy
config without `root` still uses `[plans]` for its key, but cannot establish
ownership after a move. If the old directory still exists or both paths
encode to the same key, the store refuses to adopt the other path’s draft.
`list` warns on stderr and omits unreadable or foreign drafts instead of
hiding the other plans.

**Run from the agent-stuff root** with uv, Python 3.11+, Git supporting
`worktree list --porcelain -z` and a local state filesystem supporting hard
links and file locking. Supply the project directory explicitly when running
elsewhere. This POSIX shell example needs an existing directory for the project:

```sh
project=/absolute/path/to/project
draft() { uv run --script scripts/plan-store/plan_store.py draft --project "$project" "$@"; }
draft new --harness openclaw <<'PLAN'
# Preview an import

Validate inputs without opening a write transaction.
Check: an invalid preview leaves the sample catalog unchanged.
PLAN
draft list
```

Successful commands print JSON. Use the exact `id` and `token` from the
presented revision, not a prefix or `latest`. `show` reads one draft including
its body, path and current token. `list` only reports metadata. Pick one action
at a time; these are alternatives, not a sequence:

```sh
draft show "$id"
draft revise "$id" --expect "$token" < replacement.md
draft pause "$id" --expect "$token"
draft resume "$id" --expect "$token"
draft approve "$id" --expect "$token"
draft discard "$id" --expect "$token"
```

- New and replacement bodies are UTF-8 Markdown starting with an H1, without
  frontmatter. Revision starts at 1. A revision replaces the file atomically,
  increments the number and keeps its ID. Pause and resume change state,
  not the revision number. A paused draft must be resumed before approval.
- The token detects changes to the draft, project path or archive policy. It is **not**
  proof of consent. After a conflict or a new session, show the saved text,
  check the target checkout and present it again for a fresh human decision.
  Do not automatically retry a stale action.
- **Approval ends the draft.** If `archive_enabled` is true, the primary
  checkout's archive receives the presented text with the draft's `harness` and
  `approval: human` before the draft is removed. `auto_approve` applies only
  to Claude Code. If false, approval removes the draft **without an archive**.
  If null, fix the config before approval. Explicit discard removes the draft
  without archiving; pause instead to keep it.
- On a storage error, stop and inspect the reported paths. A failed archive
  write leaves the draft intact. If the archive exists but cleanup failed,
  verify the archive and discard the leftover draft explicitly. Never treat
  a failed command as consent.

The existing history commands, `lb status` and Claude Code hooks stay
checkout-local. To see a shared draft's approved record run `list` or `show`
from the primary checkout. They do not scan `drafts/`.

## Approved artifact contract

```
~/.lightbridge/projects/<project-key>/plans/<YYYY-MM-DD_HHMM>_<slug>.md
```

```yaml
---
project: /Users/kittipos/my_config/agent-stuff
created: 2026-07-13T00:40
harness: claude-code
git: main @ 2826723
status: approved          # approved | executing | landed | abandoned | superseded
approval: auto            # auto (gate bypassed by config) | human (dialog)
source: /Users/kittipos/.claude/plans/add-a-subtract-a-b-robust-shore.md
session: ade31e11-50f5-47eb-98ce-bb7d1ae1cbc4
---

<the approved plan, verbatim>
```

Timestamp-prefixed, so lexicographic order is chronological and `latest` is the last file.
Claude Code uses the plan's H1, falling back to the harness codename. A harness
draft keeps its original slug and suffix even after a title change. Its archive
filename uses approval time, not draft creation time. Use the archive filename
stem for history commands; the frontmatter `id` identifies the original draft.

## Archive usage

```bash
plan_store.py list                    # this project's plans, newest last
plan_store.py list --status executing # filter
plan_store.py list --json             # machine-readable
plan_store.py show                    # the latest plan, in full
plan_store.py show 2026-07-13_0040    # stem, or any unique prefix
plan_store.py status latest landed    # move it through the lifecycle
plan_store.py capture < payload.json  # file a plan from a hook payload (hooks call this)
plan_store.py backfill --dry-run      # recover past plans from Claude Code's transcripts
```

`<id>` is a filename stem, any unique prefix of one, or `latest`.

Exit codes: `0` ok · `1` refused (no such plan, ambiguous id, bad state) · `2` usage.

`list` / `show` always **name the project** they looked in. "No plans for this project" is
indistinguishable from "you are standing in the wrong directory" — and since the store is
keyed on the git root of cwd, the wrong directory is the likelier cause.

## `backfill` — recovering the plans you already had

Every plan Claude Code ever drafted is still in `~/.claude/plans/`, but flat and
project-blind, so the history is unusable. The transcripts under
`~/.claude/projects/*/*.jsonl` can put it back together: each `ExitPlanMode` tool_use record
carries `cwd`, `sessionId`, `timestamp`, and `planFilePath`, and the matching tool_result
says whether the human approved it (`"User has approved your plan"`).

```bash
plan_store.py backfill --dry-run   # always look first
plan_store.py backfill             # idempotent — safe to re-run
```

**The `cwd` field is what makes this tractable, and it is the trap to avoid.** The two
project-key encodings **differ**:

```
Claude Code   -Users-kittipos-my-config-agent-stuff     ← underscores collapse to dashes
lightbridge   -Users-kittipos-my_config-agent-stuff     ← underscores preserved
```

So decoding a transcript's *directory name* back to a path is lossy and will mis-file.
Reading `cwd` out of the record sidesteps the problem entirely — it is the real absolute
path. `test_cwd_beats_the_lossy_dir_name` pins this, because a future "simplification" to
dir-name parsing would fail silently.

Backfill holds the same contracts as live capture:

- **Only approved plans.** A rejected plan is not history worth keeping.
- **Opt-in is honored.** A project without `[plans]` is *reported*, never silently created —
  the output names each skipped project and its plan count, so nothing is capped in silence.
- **Idempotent**, keyed on `source:`. Re-running never duplicates.
- **Never lies about the past.** The git sha at approval time is unrecoverable, so backfilled
  plans carry `git: unknown (backfilled)` and `backfilled: true` rather than today's sha.
- Filed under the **original** approval time (transcript UTC → local).

A plan whose project directory no longer exists is named, not silently dropped — a moved repo
is fixable, and re-running backfill after restoring it will pick the plan up.

## Opt-in

A project archives approved plans only when its Lightbridge config has an enabled
`[plans]` section. Harness drafts are independent of that setting:

```bash
lb add plans
```

```toml
[plans]
enabled = true         # optional; default true
auto_approve = false   # default false — see hooks/plan-gate before turning this on
```

No section → `capture` is a silent no-op. (Spec: the `lightbridge-config` skill.)

## How Claude Code capture knows a plan was approved

`hooks/plan-capture` runs on **`PostToolUse(ExitPlanMode)`**, which fires *iff* the tool
actually executed — and `ExitPlanMode` only executes when the plan is approved. Rejecting a
plan ("keep planning with feedback") never runs the tool, so nothing is filed. That is the
whole approval signal, and it is the one fact `~/.claude/plans/` cannot tell you.

`PreToolUse` would be the wrong hook: it fires *before* the decision, so it would file plans
that were never approved.

**The approved text comes from the file at `planFilePath`, not from `tool_input.plan`.** The
user can edit the plan inside the approval dialog; the edited version is what lands on disk,
while `tool_input.plan` still holds the pre-edit draft. The draft is only a fallback.

## Design notes

- **No cross-hook state.** `approval: auto|human` is *derived*: when `auto_approve` is on,
  the gate hook always bypasses the dialog, so an approval under that config is by
  definition automatic. No marker files to leak or garbage-collect.
- **Fails open.** Missing config, missing section, malformed payload, unreadable plan file →
  do nothing, exit 0. A hook must never break a session.
- **One resolver.** Root/key/config resolution comes from `scripts/lightbridge` via
  `importlib` — never reimplemented, and no third-party imports (several dep-free readers
  exec this module into their own interpreter).

## Readers

- `hooks/plan-capture` — `PostToolUse(ExitPlanMode)`; files the approved plan.
- `hooks/plan-gate` — `PreToolUse(ExitPlanMode)`; opt-in auto-approve.
- OpenClaw and Pi Roam `plan-mode` — explicit draft operations, not a hook payload.
