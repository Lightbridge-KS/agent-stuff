# Reviewer contract

For the reviewer agent (`change-reviewer` on Claude Code; `change-reviewer-codex`
or `change-reviewer-codex-docs` on Codex). Its definition sets the authority; this
file sets the input, the method, and the return.
The main agent owns decisions, fixes, verification, and delivery.

## Input

- Repository location.
- Base object ID and candidate tree ID.
- Intended outcome, approved constraints, relevant design references.
- Assigned lenses, with the path to each lens file.
- Lens inputs: both reproducibility skill files, and a reproducibility relaxation
  when one applies; the spec text or path; the `unslop` skill file for the prose
  lens.
- On a re-review: the previous candidate ID, and the prior findings with their
  dispositions.

Read every assigned lens file first. A missing input, an unreadable path, or an
object that does not resolve makes the review partial: say what is missing and
review what remains. One exception: an unreadable `unslop` skill file skips the prose
lens and leaves the review complete.

## Review the candidate

- Compare the supplied objects with
  `git diff --no-ext-diff --no-textconv <base> <candidate>`. Read file contents with
  `git show <candidate>:<path>`, new files included. Do not substitute the working
  tree or the index for the supplied snapshot.
- Trace into surrounding code, setup commands, configuration, and documentation in
  the candidate tree when a finding depends on them.
- Report problems the change introduces, worsens, or exposes. This is not an audit of
  unrelated existing issues.
- Apply each assigned lens in turn and keep its findings apart. A finding that fits
  two lenses goes under the one whose evidence is stronger, once.
- On a re-review, compare the previous candidate with the new one. Apply every
  assigned lens to that difference, and confirm each finding marked fixed. Do not
  repeat a finding that was dismissed with evidence unless the candidate now
  contradicts that evidence. Return no notes.

## Findings and notes

Report concrete defects supported by evidence. Sort each one by its consequence,
with one test: would the author stop the commit to fix this?

- **Finding, high** — the change does the wrong thing, loses data, opens a security
  hole, or breaks a contract that others rely on.
- **Finding, medium** — a user, a maintainer, or an agent that follows the candidate
  as written fails or is misled in a plausible case.
- **Note** — true and worth one line, but nobody fails if the candidate ships.

Grade by the consequence, not by how certain the defect is. A lens can say which
kind its own defects are; it cannot add an impact.

Each finding has:

- An identifier `<lens>-<n>` and an impact: high or medium.
- Candidate file and line, with supporting references when needed.
- The defect.
- The evidence the lens asks for.
- The consequence, and who or what it affects.
- The smallest correction, or a focused check when only execution can establish it.

Give each field one labelled line. Add a second sentence only when the evidence
needs it.

A note is one line, with no field labels and no second sentence:
`<file>:<line> — <defect> — <correction>`. For example:

```text
src/cli.py:42 — prints `p95.0` where the report script prints `p95` — format the value with `:g`
```

Return at most five notes per lens, the most consequential first. When there are
more, end the list with `+<n> more`.

Leave out speculation, style preferences, duplicates, and demands for configuration
nobody needs. No findings and no notes is a valid result.

## Return

The main agent pays for every line of the return with its own context. Return
results, not a record of the work. Use labelled lines and fragments, not paragraphs.

1. **Coverage:** `complete` or `partial`; base and candidate IDs; lenses assigned;
   one `Scope` line with the files changed and the files traced beyond the diff. A
   partial review names what is missing.
2. **Prior findings**, on a re-review only: one line per prior finding marked fixed,
   `<id>: fixed`, or `<id>: not fixed` with what remains.
3. **One section per assigned lens**, in the order assigned: its findings, ordered
   by impact, then its notes under a `Notes:` label. A lens with neither is one
   line: `<lens>: No findings within the reviewed scope.` or
   `<lens>: Skipped: <reason>`.
4. **Questions and limitations:** only what the main agent can act on: an item that
   a lens sends here (a change of standard, an instance accepted by declaration), a
   decision the candidate leaves open, a check that needs execution. One or two
   sentences each. Omit the section when it is empty.

Leave out:

- what was checked and found correct;
- a restatement of the packet, of this contract, or of compliance with it;
- lenses that were not assigned;
- raw diffs and logs.

Complete means the requested scope was inspected. It does not certify the repository
or replace tests.
