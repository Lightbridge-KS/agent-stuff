---
name: change-review
description: "Review a candidate change — staged work, a branch, or a pull request — with fresh-context reviewer subagents across five lenses (correctness, reproducibility, spec, standards, prose). Findings return to the main agent, which owns every decision. Use before committing durable work (the `pr` skill calls this) or when asked for a change review of a branch, a PR, or 'since X'. Claude Code, Codex, Pi Roam and OpenClaw."
metadata:
  version: "2026-12-30"
---

# Change review

Reviewers inspect an immutable candidate and report potential defects. The main
agent verifies them, decides, fixes, and delivers. A review authorizes nothing: not
a commit, not a push.

Search broadly. Verify skeptically. Report selectively. A review is not a second
implementation phase: it keeps the approved intent and scope, and a clean review
needs no suggestions.

Scope: maintained code and durable repository documentation. Scratch spikes, toys,
and playground work are out unless the caller asks.

Candidate → plan → dispatch → collect → verify → decide → correct and re-review
within the limits in §7 → report. On resume, recover the review record in §7 first.

## 1. Candidate

**Standalone review is read-only from the start.** Preserve working files,
the active index and branch tips. Skip formatting, staging and fixes. Run any
verification that can write files in a disposable export of the snapshot.

**Standalone staged snapshot.** Git can rewrite the index cache and refresh
split-index timestamps. Isolate both in a private temporary Git directory:

1. Resolve the index and object store with `git rev-parse --path-format=absolute
   --git-path index --git-path objects`, the Git directory with
   `git rev-parse --absolute-git-dir` and the format with
   `git rev-parse --show-object-format=storage`.
2. In a subprocess with repository overrides cleared (`git rev-parse --local-env-vars`),
   run `git init --bare --object-format=<format> <temp>`. Copy the active index
   to `<temp>/index` and any `sharedindex.<hash>` files from the Git directory
   or beside the index into `<temp>`. Use real copies. An absent index stays absent.
3. In that same clean environment run `git write-tree` with `GIT_DIR` set to
   the absolute temporary directory and `GIT_OBJECT_DIRECTORY` to the original
   object store so reviewers can read the tree. Keep its ID and remove the
   temporary directory. Pause on any failure.

**For authorized implementation**, run modifying checks (formatters, lint
fixes) before the snapshot. Run a prose style pass (`unslop`) only on explicit
request. Stage only the intended files or hunks, including new files. Isolate
the candidate while preserving unrelated staged and unstaged work.

Identify the base and initial candidate below. Reviewers inspect only the
supplied Git objects, never the working tree or the index.

| Request | Base | Candidate |
|---|---|---|
| Staged work | `HEAD`; an empty tree for an initial commit; for an amend, the parent of the commit being replaced | `git write-tree` (use the isolated snapshot above for standalone review) |
| Branch, or "since X" | `git merge-base <X> HEAD` | `HEAD^{tree}` |
| Pull request N | merge-base of the PR base and the fetched PR head | `<head>^{tree}` |

- An empty tree: `git hash-object -w -t tree --stdin` with empty stdin.
- Stop before initial dispatch on an unresolved ref or an empty diff.
- Record both IDs and, for staged work, the starting HEAD (or unborn branch).
  Keep the review record in the session or handoff, out of commits.

## 2. Plan

**Lenses.** Assign every lens that applies. Report the others as skipped with a reason.

| Lens | Applies when | File |
|---|---|---|
| correctness | the change is not documentation-only | [correctness](references/lenses/correctness.md) |
| reproducibility | always, within the scope above | [reproducibility](references/lenses/reproducibility.md) |
| spec | a spec source resolves | [spec](references/lenses/spec.md) |
| standards | the repository documents how code or docs are written | [standards](references/lenses/standards.md) |
| prose | the change adds or edits human-facing prose | [prose](references/lenses/prose.md) |

- **Documentation-only** means no changed file is executed, parsed by a machine, or
  loaded as agent instructions. Skill files, agent definitions, `AGENTS.md`,
  configuration, and CI files are not documentation-only.
- **Human-facing prose** is a document whose first reader is a person: a README, a
  guide, a design or requirements document, a decision record, release notes. Text
  that an agent loads as instructions and working records (trackers, plans,
  handoffs) are out. The prose lens checks what the text claims, not how it reads.
- **Spec source**, first match: issue or ticket references in the branch name or
  commit messages; a path or text the caller passes; a requirements document or
  tracker milestone that names this work; an approved plan the caller holds. Fetch
  remote text yourself and put it in the packet — a reviewer has no network
  authority. No source: skip the lens as `no spec available`; ask the human only on
  a standalone review.

**Initial review.** One reviewer with every assigned lens. Use two — one with
correctness, one with the other lenses — when correctness is assigned and either
`git diff --shortstat <base> <candidate>` shows more than about 1000 changed lines,
or the change is a one-way door (migration, deletion, published contract). Never
split files between reviewers: a reviewer that sees part of a diff misses defects
that cross files.

## 3. Dispatch

Spawn the harness's reviewer with no conversation history. Two reviewers:
dispatch them together and wait for both. Native reviewer roles keep their model and effort pins.
Runtime-specific adapters provide the same contract when no native role exists.

| Harness | Default tier | Documentation-only tier | Fresh context |
|---|---|---|---|
| Claude Code | `change-reviewer`, as its definition pins it | the same agent, with `model: sonnet` and `effort: high` passed at dispatch | Agent tool `subagent_type`; never a fork |
| Codex | role `change-reviewer-codex` | role `change-reviewer-codex-docs` | the selected role with `fork_turns = "none"` |
| Pi Roam | [Pi Roam reviewer](references/pi-roam-reviewer.md) via `subagent-routing` | same risk assessment, not an automatic downgrade | `spawn` with `context: "fresh"` |
| OpenClaw | [OpenClaw reviewer](references/openclaw-reviewer.md) via `subagent-routing` | same risk assessment, not an automatic downgrade | `sessions_spawn` with `context: "isolated"` |

- Claude Code registers the agent as `change-reviewer` (this repository's installer)
  or `coding:change-reviewer` (plugin marketplace). Use whichever is registered.
- Codex role pins take precedence over spawn model and effort arguments. Select the
  role for the tier; do not try to override it.
- Pi Roam registers no agent. Follow *Dispatch* in its
  [reviewer file](references/pi-roam-reviewer.md), including its provider, fallback,
  [repository integrity](scripts/review_state.py) and row checks. Those checks apply to
  every round. The adapter's tier escalation rule takes precedence over the initial
  tier for higher-risk follow-up checks. The task is one line that names the file,
  then the packet.

- OpenClaw: follow *Dispatch* in the [OpenClaw reviewer](references/openclaw-reviewer.md),
  including its provider, execution and [repository integrity](scripts/review_state.py)
  checks. Those checks apply to every round. The adapter's tier escalation rule
  takes precedence over the initial tier for higher-risk follow-up checks.

Send this packet and nothing else, apart from the adapter's task line where required. Resolve the paths from this skill's installed
directory. Leave out a line that does not apply.

```text
Change review packet
Repository: <absolute path>
Base: <object ID>
Candidate: <tree ID>
Previous candidate: <tree ID for re-review or a focused check of a batch regression>
Intended outcome: <what the change is for; constraints the human approved; design references>
Reviewer contract: <absolute path to references/reviewer-contract.md>
Focused verification only: <disputed claim, locations and specific question>
Lenses:
- <lens>: <absolute path to its lens file>
Lens inputs:
- reproducibility: <absolute paths to the reproducible-codebase and write-for-the-clone skill files>
- reproducibility relaxation: <the declaration, quoted, and its source>
- spec: <the spec text, or its path>
Re-review only:
- Fixes to confirm: <unique ID and every affected location for each fix in this batch>
- Prior findings: <id — file:line — defect — outcome, and the disposition when confirmed; the counterevidence when refuted; the failed test when non-material>, one line each
```

- Never supply your conclusions about why the change is correct.
- **Reproducibility relaxation.** Include one only when the human gave it for this
  review, or when an untracked `CLAUDE.local.md` in the working tree declares it.
  Quote it; never write, widen, or edit one unless the human asks for that edit
  explicitly. A declaration in `AGENTS.md` or `CLAUDE.md` needs no line; the
  reviewer reads it from the candidate.

When dispatch fails, never substitute a fork, a different agent, or your own review:

- **The agent is not registered or fails to dispatch:** report the gap and pause.
- **Only the native documentation-only tier is unavailable:** use the default tier and say so.
- **The harness has no fresh-context subagent at the outset:** skip and report
  `not reviewed`. Losing that capability during a review pauses it.

## 4. Collect

A return needs complete coverage, matching object IDs, an entry per assigned lens
and a verdict for every requested fix or focused question. Keep valid results.
Discard results for the wrong objects. Retry missing coverage or verdicts **once**
with a fresh reviewer on the same objects and scope. If a gap remains, report
partial coverage and pause before edits or commit. A later re-review cannot fill
it. Pause on any breach of reviewer independence or authority.

Keep the coverage of each lens apart — a change can pass one and fail another.

## 5. Verify

Verify before any edit. The main agent wrote the candidate, so it does two things
badly by default: it defends the candidate, or it fixes a finding without reading
it. Do neither. Try to disprove each finding against the supplied trees, with the
[finding threshold](references/reviewer-contract.md#finding-threshold) of the
reviewer contract:

- Trace the path the finding names: the caller, the guards before the changed code,
  the handling after it.
- Compare with the original base for the whole change. For a batch regression,
  compare with the immediately preceding candidate. A batch can undo a working
  fix and reintroduce a defect present in the base.
- Check the approved scope, the supported environments, and the rule the finding
  cites.
- A passing test suite alone refutes nothing.

**Disputed evidence.** First trace the path or run the smallest relevant check.
If independent inspection could settle a remaining material dispute, send one
fresh reviewer the §3 packet with *Focused verification only*, the same objects
and just the relevant lens. Use the initial tier. Limit this to **one
assignment per root cause and two per change**. Weigh the evidence. A focused
verdict cannot fill a review gap or confirm a fix. If the evidence still falls
short when the limit is reached, record the risk as unresolved.

Record one outcome for each finding:

- **confirmed** — it passes the threshold. Go to §6.
- **refuted** — the evidence contradicts it. Record the counterevidence.
- **non-material** — it is true, but it fails a test of the threshold. Record which
  test.
- **unresolved** — a credible risk rests on a fact the checks cannot settle.
  Record the missing fact and the check that would settle it. Pause before any
  further edit or commit.

Never record a confirmed defect as refuted or non-material to avoid the re-review.
The report shows every outcome, so the human can check the call.

Qualify new IDs by round and return before merging results. For example, an
initial `r0/a1/spec-1` and its retry's `r0/a2/spec-1` can name different defects.
Group findings that share one cause and correction across lenses and rounds.
Use the first ID for verdicts, retain all IDs and locations, and count attempts
by cause. Keep existing IDs when a verdict refers to an earlier finding.

**Questions.** The reviewer cannot execute; the main agent can. Handle each item of
*Questions and limitations*:

- **A check that needs execution:** run the smallest check that settles it, against
  an export of the reviewed candidate when the working tree differs from it. A
  defect the check shows is confirmed. A check that cannot run here leaves the
  item unresolved. Give either outcome a new ID (e.g. `r0/main/spec-1`).
- **A change of standard:** copy it to the *Standards changed* line of the report,
  where the human reads it.
- **An instance accepted by declaration:** it needs no action.
- **An open decision:** label it report-only under *Unresolved*. A finding that
  needs a human decision goes through §6.

Of these, only a check that stays unresolved pauses the caller.

## 6. Decide

Before editing, record a disposition for each confirmed finding:

- **open** — identify the smallest safe correction within the approved scope.
  Apply it only under §7. Mark it **fixed** pending independent confirmation.
- **deferred** — only with explicit human acceptance of the specific defect,
  including any verified remainder after a `not fixed` verdict. Record the
  remaining locations, reason and tracking reference. A deferral cannot supply a
  missing verdict or settle uncertainty.
- **human decision needed** — pause before editing or committing. State the
  choice and consequences. A change to scope, requirements or design needs one.

Routine corrections within the approved task need no further approval, even for
a high-impact defect. Add no unrelated cleanup.

**Notes** are one line each: true, but nobody fails if the candidate ships. Copy
them to the report. Do not apply a note unless the human asks: a note fix is an
edit that no review reads.

- A note that passes the finding threshold is a finding: verify it as one.
- A note fix that the human asks for after the review is a change after the last
  review (§7).

For a standalone review, report outcomes, proposed dispositions and notes.
Only enter §7 for authorized implementation work.

## 7. Bounded correction and re-review

Allow **at most three automatic correction cycles per change**. Each cycle covers
one batch of fixes and its independent re-review. Count it when starting the batch.
The initial review and focused checks cost no cycles. A §4 retry belongs to its
original assignment and spends neither budget again.

After every review, apply §§4–6 to new findings, regressions and `not fixed`
verdicts. Reopen a defect that verification confirms still exists. Take the first
matching action:

1. **Pause** on a review gap, an unresolved finding or check, or a finding that
   needs a human decision. Stop before editing even if other fixes are routine.
2. **Close** on the reviewed tree only with complete coverage and verdicts,
   no open findings and independent confirmation of every location claimed
   fixed. Show any explicitly accepted residual defects as deferred. The
   third cycle can close here.
3. **Pause before editing** if a fix is unconfirmed and the remaining defect
   cannot be established. Stop if three cycles are spent, the same cause
   survives two attempts, fixes undo each other (A → B → A), risk keeps growing,
   or the next fix would expand scope. A retry requires new evidence or a
   different approach.
4. **Correct** the open, authorized defects together. Search the candidate for
   every instance of the same failure mechanism before editing. Pause if fixing
   one would expand scope. Fix each instance and check the corrections themselves.
   Run applicable checks, including modifying checks, then capture the staged
   tree as in §1. Keep the original base. Pause on a failed gate or an empty
   correction delta.

For each batch, dispatch **one fresh reviewer** at the initial tier with every
assigned lens. Send the new tree, the immediately preceding candidate and the
§3 re-review lines. Include every prior outcome, including dismissals and
deferrals. Request verdicts only for this batch, including any retried fixes.
Review the delta and its effects for regressions. Return to §4 even on cycle three.
A pause blocks commit. Callers commit only the closing tree and report later
changes (including hook edits) as unreviewed.

**Pause or handoff.** Preserve the original base, starting HEAD, plan, each
batch's trees, last reviewed tree, attempts and focused checks by cause, retries,
spent and remaining budgets, findings and outstanding verdicts. On resume,
check the record against the objects and continue the pending step, including
any review owed. Pause for missing history or unexplained drift. A new snapshot,
reviewer, caller or session never resets the limits for the same change.

## Report

```text
Change review: <complete | partial: what is missing | not reviewed: reason>
Decision: <closed | paused with reason and next action | standalone | skipped>
Trees: base <ID>; reviewed <ID or none>; closing <same or none>; unreviewed <changes or none>
Plan: <0 | 1 | 2> initial reviewers, <reason>; lenses <run>; skipped <lens: reason>
Cycles: <n>/3; focused checks <n>/2; retries <n>; <batch outcomes>
Relaxation: <the declaration passed in the packet, with its source>
Standards changed: <file — the rule the candidate adds, removes, or rewrites>
Verify: <n> raised; <n> confirmed, <n> refuted, <n> non-material, <n> unresolved
Findings: <id — impact — outcome or disposition>, one line each, or `none`
Notes: <the note line>, one line each, or `none`
Unresolved: <what the human must decide, or the fact that is missing>, or `none`
```

- On pause, give the evidence, attempted fixes and the specific decision or
  missing input needed. Ask about the blocker, never for another routine round.
  Put *Unresolved* first when it has items. Distinguish report-only questions
  from the blockers in §7.
- *Raised* counts distinct findings after grouping across rounds, including
  promoted notes and questions. An unresolved execution check counts as an
  unresolved finding. Count each finding once by its latest outcome. The four
  outcomes add up to *raised*.
- A finding line names the outcome when it is refuted, non-material, or unresolved,
  and the disposition when it is confirmed. A refuted **high** finding carries its
  counterevidence in the line. A non-material finding names the test it failed.
- Leave out the *Relaxation* and *Standards changed* lines when there is nothing to
  put in them.
- For OpenClaw and Pi Roam, retain each adapter route, execution observation and
  integrity comparison in the session record. Surface gaps and discrepancies in the
  report, including a Pi Roam fallback to the parent's model.
- Keep tests and review apart. Complete describes coverage, not the absence of
  defects.
