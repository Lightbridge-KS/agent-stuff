# Reviewer contract

For the reviewer agent (`change-reviewer` on Claude Code; `change-reviewer-codex`
or `change-reviewer-codex-docs` on Codex; the [Pi Roam
reviewer](pi-roam-reviewer.md) on Pi Roam; the [OpenClaw reviewer](openclaw-reviewer.md)
on OpenClaw). Its definition sets the authority; this
file sets the input, the method, and the return.
The main agent owns decisions, fixes, verification, and delivery.

## Input

- Repository location.
- Base object ID and candidate tree ID.
- Intended outcome, approved constraints, relevant design references.
- Assigned lenses, with the path to each lens file.
- Inputs for the assigned lenses only. Reproducibility needs both skill files
  and any applicable relaxation. Spec needs the spec text or path.
- For focused verification only, the disputed claim, locations and question.
- For re-review or a focused check of a regression, the previous candidate ID.
- For re-review only, this batch's fixes and locations, and prior findings
  with their outcomes and dispositions.

Read every assigned lens file first. A missing input, an unreadable path, or an
object that does not resolve makes the review partial: say what is missing and
review what remains.

## Review the candidate

Use `git diff --no-ext-diff --no-textconv <from> <candidate>` and
`git show <candidate>:<path>` on the supplied objects, new files included.
Keep the working tree and index out of the review. The packet sets the scope:

- **Initial review.** Start at the base and read the whole diff. Do not stop at
  the first finding.
- **Focused verification only.** Inspect just the disputed claim and the paths
  needed to settle it. For a batch regression, compare with the previous
  candidate. Otherwise compare with the original base. Return coverage for
  that question and one verdict under the assigned lens: `supported`, `refuted`
  or `unresolved`. Give the evidence or the missing fact and smallest check.
  Omit findings lists and notes. This verdict cannot confirm a fix.
- **Re-review.** Start at the previous candidate. Check every fix listed for
  this batch at every named location, including locations the batch missed.
  Apply all assigned lenses to the delta and trace its effects for regressions.
  Report a regression even if it restores a bug from the original base.
  Revisit a dismissal only when the evidence contradicts its recorded reason.
  Explain why. Return no notes.

For initial review and re-review, within that scope:

- Trace into surrounding code, setup commands, configuration, and documentation in
  the candidate tree to confirm or refute a specific suspicion. Do not explore the
  repository beyond that.
- Report problems the change introduces, worsens, or exposes. This is not an audit of
  unrelated existing issues. Code that the change moves or renames with the same
  behaviour is existing code.
- Apply each assigned lens in turn and keep its findings apart. A finding that fits
  two lenses goes under the one whose evidence is stronger, once.

## Finding threshold

A finding passes all four tests. Each one is a question the evidence must answer.

1. **Causality** — what did the change introduce, worsen, or newly expose?
2. **Reachability** — which supported path, input, environment, or intended reader
   meets the defect? Name it: the caller, the command, the setup step. For a rule,
   show why the rule applies to this file.
3. **Evidence** — which candidate lines and surrounding facts show it?
4. **Consequence** — what goes wrong, and for whom, if the candidate ships
   unchanged? A breach of a rule that the repository states as mandatory counts in
   itself.

Do not invent a caller, a requirement, or a future extension to pass a test. A rare
failure that a supported path reaches still counts.

Grade a finding by its consequence, not by how certain it is or what the fix costs.
A lens can say which kind its own defects are; it cannot add an impact.

- **High** — the change does the wrong thing, loses data, opens a security or
  privacy hole, or breaks a contract that others rely on.
- **Medium** — a user, a maintainer, or an agent that follows the candidate as
  written fails or is misled on a supported path.

**Note** — an item that passes tests 1 to 3 and fails test 4: it is true and worth
one line, but nobody fails if the candidate ships.

**Question** — a credible risk of a finding that rests on a fact you cannot
establish, for example one that only a run can settle. Return it under *Questions
and limitations* with the risk, the evidence so far, the missing fact, and the
smallest check that settles it. Do not assert it as a finding, and do not use a
question for speculation.

Do not report:

- a defect already present at the start of the comparison that the change
  neither worsens nor exposes;
- what the repository's lint, type, or format gates catch;
- style or naming that no documented rule covers;
- a general request for more tests, documentation, or hardening, with no failing
  path named;
- behaviour that the intended outcome or the spec states as intended;
- the same defect a second time under another lens;
- configuration, containers, or platform support that nobody declared.

[Calibration examples](calibration.md) show borderline cases.

**Sibling search.** When a finding stands, check the other changed paths for the
same failure mechanism: the same wrong statement in another file, the same
unguarded call in another function. Group instances that share one cause and one
correction under one finding, and list every location. This is not an audit of
unchanged code.

Each finding has:

- An identifier `<lens>-<n>` and an impact: high or medium.
- Candidate file and line, for every instance.
- The defect, and what the change did to cause it.
- The evidence the lens asks for, with the reachable path or the applicable rule.
- The consequence, and who or what it affects.
- The smallest correction.

Give each field one labelled line. Add a second sentence only when the evidence
needs it.

A note is one line, with no field labels and no second sentence:
`<file>:<line> — <defect> — <correction>`. For example:

```text
src/cli.py:42 — prints `p95.0` where the report script prints `p95` — format the value with `:g`
```

Return at most five notes per lens, the most consequential first. When there are
more, end the list with `+<n> more`.

No findings and no notes is a valid result. Do not add an item to avoid an empty
return.

## Return

The main agent pays for every line of the return with its own context. Return
results, not a record of the work. Use labelled lines and fragments, not paragraphs.

1. **Coverage:** `complete` or `partial`, original base and candidate IDs, previous
   candidate ID when supplied, lenses assigned. Give one `Scope` line naming the
   files inspected and the question for a focused check. Name any gap.
2. **Prior findings**, on a re-review only: one verdict per fix in this batch.
   Keep the supplied ID. Return `<id>: fixed` only if every location is fixed,
   or `<id>: not fixed` with the remaining locations and evidence. If only some
   locations are fixed, identify those too.
3. **One section per assigned lens**, in the order assigned: its findings, ordered
   by impact, then its notes under a `Notes:` label. A lens with neither is one
   line: `<lens>: No findings within the reviewed scope.` or
   `<lens>: Skipped: <reason>`. For focused verification, give just the verdict
   and its basis here.
4. **Questions and limitations:** only what the main agent can act on: a question
   as defined above, an item that a lens sends here (a change of standard, an
   instance accepted by declaration), a decision the candidate leaves open. One or
   two sentences each. Never move a note here. Omit the section when it is empty.

Leave out:

- what was checked and found correct;
- a restatement of the packet, of this contract, or of compliance with it;
- lenses that were not assigned;
- raw diffs and logs.

Complete means the requested scope was inspected. It does not certify the repository
or replace tests.
