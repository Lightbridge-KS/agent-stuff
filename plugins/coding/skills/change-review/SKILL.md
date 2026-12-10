---
name: change-review
description: "Review a candidate change — staged work, a branch, or a pull request — with fresh-context reviewer subagents across five lenses (correctness, reproducibility, spec, standards, prose). Findings return to the main agent, which owns every decision. Use before committing durable work (the `pr` skill calls this) or when asked for a change review of a branch, a PR, or 'since X'. Claude Code and Codex."
metadata:
  version: "2026-12-10"
---

# Change review

An independent read of an immutable candidate. Reviewers inspect and report. The main
agent decides, fixes, verifies, and delivers. A review authorizes nothing: not a
commit, not a push.

Scope: maintained code and durable repository documentation. Scratch spikes, toys,
and playground work are out unless the caller asks.

The flow: candidate → plan → dispatch → collect → decide → at most one re-review →
report.

## 1. Candidate

Reduce the request to two git objects. Reviewers read those objects, never the
working tree or the index.

| Request | Base | Candidate |
|---|---|---|
| Staged work (a commit about to be made) | `HEAD`; an empty tree for an initial commit; for an amend, the parent of the commit being replaced | `git write-tree` |
| Branch, or "since X" | `git merge-base <X> HEAD` | `HEAD^{tree}` |
| Pull request N | merge-base of the PR base and the fetched PR head | `<head>^{tree}` |

- Run modifying checks (formatters, lint fixes) before the snapshot.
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
| prose | the change adds or edits human-facing prose, and the `unslop` skill is installed | [prose](references/lenses/prose.md) |

- **Documentation-only** means no changed file is executed, parsed by a machine, or
  loaded as agent instructions. Skill files, agent definitions, `AGENTS.md`,
  configuration, and CI files are not documentation-only.
- **Human-facing prose** is what the *Scope* section of the `unslop` skill says it
  is: documents whose first reader is a person. `unslop` ships in another plugin;
  when it is not installed, skip the lens as `unslop skill not available`.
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
- prose: <absolute path to the unslop skill file>
- spec: <the spec text, or its path>
Re-review only:
- Previous candidate: <tree ID>
- Prior findings: <id — disposition>, one line each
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
what returned and report the gap. A re-review (§6) does not complete a partial review.

Keep results under their lens. Do not merge or rerank across lenses — a change can
pass one and fail another.

## 5. Decide

The reviewer returns two kinds of item. Its contract defines them.

**Findings** have an impact of high or medium: someone fails or is misled if the
candidate ships. Check each finding against evidence, then record one disposition:

- **fixed**;
- **dismissed** — with the evidence that refutes it;
- **deferred** — with the reason and where it is tracked;
- **human decision needed** — the choice needs judgment the human owns.

A finding is input, not an order. Routine fixes need no approval.

**Notes** are one line each: true, but nobody fails if the candidate ships. Apply
the ones that are right and cheap, and leave the rest. A note needs no evidence
check and no disposition.

- Keep a note fix to the correction that the note names.
- A note that would make someone fail is a finding: handle it as one.
- Never turn a finding into a note to avoid the re-review.

On a standalone review, report the findings with proposed dispositions and the
notes, and change nothing unless asked.

## 6. Re-review

One rule: a fixed finding gets one automatic re-review. Nothing else leads to one.

**No finding was fixed.** Close. The closing tree is the reviewed candidate, plus
any note fixes.

**A finding was fixed.** Make every fix first, note fixes included. Run the
modifying checks, capture the new candidate as in §1, and dispatch once:

- one reviewer with every assigned lens, on the same model tier as the first review;
- the same packet with the new candidate ID and the *Re-review only* lines.

The reviewer confirms each fix, applies every lens to the difference between the two
candidates, and returns no notes. Check each new finding against evidence as in §5;
one that is dismissed with evidence does not stand. Then:

- **Every fix is confirmed and no new finding stands:** close on the re-reviewed
  candidate.
- **A fix is not confirmed, or a new finding stands:** stop. Do not fix it: no
  review would cover that fix. Report the re-reviewed candidate and each remaining
  finding. The human defers the finding or authorizes one more fix-and-review
  round, which follows this same step.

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
Findings: <id — impact — disposition>, one line each, or `none`
Notes: <n> applied; left: <the note line>, one line each, or `none`
Unresolved: <what the human must decide>, or `none`
```

Leave out the *Relaxation* line when the packet had none. Keep tests and review
apart. Complete describes coverage, not the absence of defects.
