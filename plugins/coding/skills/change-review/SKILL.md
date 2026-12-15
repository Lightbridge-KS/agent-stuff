---
name: change-review
description: "Review a candidate change — staged work, a branch, or a pull request — with fresh-context reviewer subagents across five lenses (correctness, reproducibility, spec, standards, prose). Findings return to the main agent, which owns every decision. Use before committing durable work (the `pr` skill calls this) or when asked for a change review of a branch, a PR, or 'since X'. Claude Code and Codex."
metadata:
  version: "2026-12-15"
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

The flow: candidate → plan → dispatch → collect → verify → decide → at most one
re-review → report.

## 1. Candidate

Reduce the request to two git objects. Reviewers read those objects, never the
working tree or the index.

| Request | Base | Candidate |
|---|---|---|
| Staged work (a commit about to be made) | `HEAD`; an empty tree for an initial commit; for an amend, the parent of the commit being replaced | `git write-tree` |
| Branch, or "since X" | `git merge-base <X> HEAD` | `HEAD^{tree}` |
| Pull request N | merge-base of the PR base and the fetched PR head | `<head>^{tree}` |

- Run modifying checks (formatters, lint fixes) before the snapshot. A style pass on
  prose (the `unslop` skill) is a modifying check: run it only when the human asks,
  and finish it before the snapshot.
- Staged work: stage only the intended files or hunks, new files included. Keep
  unrelated staged and unstaged work; isolate the candidate without discarding it.
- An empty tree: `git hash-object -w -t tree --stdin` with empty stdin.
- Stop here, before any dispatch, on a ref that does not resolve or an empty diff.
- Record both IDs. The packet and the results stay in the session; no review report
  is committed.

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

**Reviewers.** One reviewer with every assigned lens. Use two — one with
correctness, one with the other lenses — when correctness is assigned and either
`git diff --shortstat <base> <candidate>` shows more than about 1000 changed lines,
or the change is a one-way door (migration, deletion, published contract). Never
split files between reviewers: a reviewer that sees part of a diff misses defects
that cross files.

## 3. Dispatch

Spawn the installed reviewer agent with no conversation history. Two reviewers:
dispatch them together and wait for both. Each harness has its own agent names; the
agent files hold the model and effort pins.

| Harness | Default tier | Documentation-only tier | Fresh context |
|---|---|---|---|
| Claude Code | `change-reviewer`, as its definition pins it | the same agent, with `model: sonnet` and `effort: high` passed at dispatch | Agent tool `subagent_type`; never a fork |
| Codex | role `change-reviewer-codex` | role `change-reviewer-codex-docs` | the selected role with `fork_turns = "none"` |

- Claude Code registers the agent as `change-reviewer` (this repository's installer)
  or `coding:change-reviewer` (plugin marketplace). Use whichever is registered.
- Codex role pins take precedence over spawn model and effort arguments. Select the
  role for the tier; do not try to override it.

Send this packet and nothing else. Resolve the paths from this skill's installed
directory. Leave out a line that does not apply.

```text
Change review packet
Repository: <absolute path>
Base: <object ID>
Candidate: <tree ID>
Intended outcome: <what the change is for; constraints the human approved; design references>
Reviewer contract: <absolute path to references/reviewer-contract.md>
Lenses:
- <lens>: <absolute path to its lens file>
Lens inputs:
- reproducibility: <absolute paths to the reproducible-codebase and write-for-the-clone skill files>
- reproducibility relaxation: <the declaration, quoted, and its source>
- spec: <the spec text, or its path>
Re-review only:
- Previous candidate: <tree ID>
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
- **Only the documentation-only tier is unavailable:** use the default tier and say so.
- **The harness has no fresh-context subagent:** no review. Report `not reviewed`.

## 4. Collect

A return is complete only when its coverage says complete, its IDs match the packet,
and it has one section for each assigned lens. Otherwise re-dispatch the missing lens
once on the same candidate. If it is still missing, the review is partial: handle
what returned and report the gap. A re-review (§7) does not complete a partial review.

Keep the coverage of each lens apart — a change can pass one and fail another.

## 5. Verify

Verify before any edit. The main agent wrote the candidate, so it does two things
badly by default: it defends the candidate, or it fixes a finding without reading
it. Do neither. Try to disprove each finding against the supplied trees, with the
[finding threshold](references/reviewer-contract.md#finding-threshold) of the
reviewer contract:

- Trace the path the finding names: the caller, the guards before the changed code,
  the handling after it.
- Compare with the base: did the candidate introduce, worsen, or expose the defect?
- Check the approved scope, the supported environments, and the rule the finding
  cites.
- A passing test suite alone refutes nothing.

Record one outcome for each finding:

- **confirmed** — it passes the threshold. Go to §6.
- **refuted** — the evidence contradicts it. Record the counterevidence.
- **non-material** — it is true, but it fails a test of the threshold. Record which
  test.
- **unresolved** — a credible risk rests on a fact that no available check settles.
  Record the missing fact and the check that would settle it. Pause before the
  commit. Do not edit on speculation.

Never record a confirmed defect as refuted or non-material to avoid the re-review.
The report shows every outcome, so the human can check the call.

Group findings that share one cause and one correction into one finding, across
lenses and reviewers. Keep every location and every ID.

**Questions.** The reviewer cannot execute; the main agent can. Handle each item of
*Questions and limitations*:

- **A check that needs execution:** run the smallest check that settles it, against
  an export of the reviewed candidate when the working tree differs from it. A
  defect that the check shows is a confirmed finding with the next ID of its lens.
  A check that cannot run here leaves the item unresolved.
- **A change of standard:** copy it to the *Standards changed* line of the report,
  where the human reads it.
- **An instance accepted by declaration:** it needs no action.
- **An open decision:** it goes to *Unresolved* in the report.

Of these, only a check that stays unresolved pauses the caller.

## 6. Decide

Record one disposition for each confirmed finding:

- **fixed** — the smallest correction, inside the approved scope;
- **deferred** — with the reason and where it is tracked;
- **human decision needed** — the choice needs judgment the human owns. A fix that
  changes the approved scope, a requirement, or the design is one.

A finding is input, not an order. Routine fixes need no approval. Add no unrelated
cleanup.

**Fix every instance.** Before the new snapshot, search the candidate for the same
failure mechanism — the same wrong statement in another file, the same unguarded
call in another path — and apply the correction to each instance. Then read the
correction itself for a defect of its own. A fix in one place of three produces the
same finding in the next review.

**Notes** are one line each: true, but nobody fails if the candidate ships. Copy
them to the report. Do not apply a note unless the human asks: a note fix is an
edit that no review reads.

- A note that passes the finding threshold is a finding: verify it as one.
- A note fix that the human asks for after the review is a change after the last
  review (§7).

On a standalone review, report the findings with their outcomes and proposed
dispositions, and the notes, and change nothing unless asked.

## 7. Re-review

One rule: a fixed finding gets one automatic re-review. Nothing else leads to one.

**No finding was fixed.** Close on the reviewed candidate. An unresolved outcome or
a human decision still pauses the caller.

**A finding was fixed.** Make every fix first. Run the modifying checks, capture the
new candidate as in §1, and dispatch once:

- one reviewer with every assigned lens, on the same model tier as the first review;
- the same packet with the new candidate ID and the *Re-review only* lines. List
  every prior finding, the refuted and non-material ones included.

The reviewer confirms each fix at every location, applies every lens to the
difference between the two candidates, and returns no notes. It returns a refuted or
non-material finding again only when the recorded reason does not hold in the
candidate. Verify each new or returned finding as in §5; one that is refuted or
non-material does not stand. Then:

- **Every fix is confirmed, no new finding stands, and no outcome is unresolved:**
  close on the re-reviewed candidate.
- **Otherwise:** stop. Do not fix it: no review would cover that fix. Report the
  re-reviewed candidate and each remaining finding. The human defers the finding or
  authorizes one more fix-and-review round, which follows this same step.

The automatic re-review runs once per change, whatever it returns. A §4 retry of a
missing lens on the same candidate is not a second re-review.

A review closes on a tree, and callers commit that tree. Anything that changes the
tree after the last review — a note fix, a formatter, a commit hook — is not
reviewed again; the report says what changed.

## Report

```text
Change review: <complete | partial: what is missing | not reviewed: reason>
Trees: base <ID>; reviewed <ID>; closing <same | ID, and what changed after the review>
Plan: <1 | 2> reviewers, <reason>; lenses <run>; skipped <lens: reason>; re-review <no | yes>
Relaxation: <the declaration passed in the packet, with its source>
Standards changed: <file — the rule the candidate adds, removes, or rewrites>
Verify: <n> raised; <n> confirmed, <n> refuted, <n> non-material, <n> unresolved
Findings: <id — impact — outcome or disposition>, one line each, or `none`
Notes: <the note line>, one line each, or `none`
Unresolved: <what the human must decide, or the fact that is missing>, or `none`
```

- Lead with what the human must act on: put the *Unresolved* line first when it is
  not `none`. The line can hold an open decision from a reviewer question; that
  item is for the human to read and does not pause the caller. An unresolved
  outcome (of a finding, or of a check from a question) and a finding that needs a
  human decision do.
- *Raised* counts findings after grouping: the findings the reviewers returned,
  plus each note or question that verification handled as a finding. The four
  outcomes add up to it.
- A finding line names the outcome when it is refuted, non-material, or unresolved,
  and the disposition when it is confirmed. A refuted **high** finding carries its
  counterevidence in the line. A non-material finding names the test it failed.
- Leave out the *Relaxation* and *Standards changed* lines when there is nothing to
  put in them.
- Keep tests and review apart. Complete describes coverage, not the absence of
  defects.
