---
summary: Add a verify step between collect and decide in change-review, with a four-test finding threshold, a handler for reviewer questions, a sibling search on both the reviewer and the fix side, and a verify count in the report. Notes stay on but the main agent no longer applies them; the prose lens checks claims, not writing patterns.
read_when:
  - changing how the main agent checks, dismisses, or dispositions a change-review finding
  - changing the finding threshold, the calibration examples, or the sibling search
  - asking why change-review does not apply notes, or why the prose lens no longer reads the unslop skill
  - changing the change-review report lines or what the pr and yolo-ship skills pause on
---

# A verify step and a finding threshold

Status: accepted, 2026-12-15. Amends
[notes and a single re-review](0003-notes-and-single-re-review.md): how a note is
handled, the test that separates a finding from a note, and the prose lens.
Amended 2026-12-21 by [bounded corrections](0005-bounded-correction.md) for
focused verification, dispositions, review limits and reporting across rounds.

## Change

Before: the flow went from collect to decide. The main agent checked "each finding
against evidence" in one clause and recorded one of four dispositions. One test
separated a finding from a note: would the author stop the commit to fix this? The
reviewer returned *Questions and limitations*, and no step of the skill said what
the main agent does with them. The main agent applied the notes that were "right and
cheap". The prose lens matched the patterns of the `unslop` skill.

After:

- **Verify, then decide.** A new §5 sits between collect and decide. The main agent
  tries to disprove each finding against the supplied trees and records one
  outcome: confirmed, refuted, non-material, or unresolved. Only a confirmed
  finding gets a disposition (fixed, deferred, human decision needed). An
  unresolved outcome pauses the caller before the commit.
- **A finding threshold.** The reviewer contract states four tests: causality,
  reachability, evidence, consequence. A finding passes all four. A note passes the
  first three and fails consequence. The contract lists what is not reported, and
  [calibration examples](../../../plugins/coding/skills/change-review/references/calibration.md)
  cover borderline cases.
- **Questions have a handler.** The reviewer cannot execute and the main agent can.
  A check that needs execution is run by the main agent, against the reviewed
  candidate. A change of standard goes to the report in its own line. An open
  decision goes to *Unresolved*.
- **Sibling search, twice.** The reviewer checks the other changed paths for the
  failure mechanism of a finding and lists every location under one finding. The
  main agent, before the new snapshot, applies a fix to every instance and reads
  the fix for a defect of its own.
- **The re-review can check a dismissal.** The *Prior findings* lines carry the
  location, the defect, the outcome, the disposition of a confirmed finding, and
  the counterevidence of a refuted one.
  The reviewer returns a refuted or non-material finding again when the recorded
  reason does not hold.
- **The report shows the filter.** A `Verify:` line counts the findings raised,
  confirmed, refuted, non-material, and unresolved. Every finding keeps its line. A
  refuted high finding carries its counterevidence.
- **Notes are reported, not applied.** Notes stay on, at most five per lens. The
  main agent copies them to the report and applies one only when the human asks.
- **The prose lens checks claims.** It reports a claim that is false or misleading
  for the intended reader. It no longer reads the `unslop` skill, and the packet no
  longer carries that file. A style pass is a modifying check before the snapshot,
  run only when the human asks.

Unchanged: the candidate as two git objects, the five lenses (the prose lens now
applies without the `unslop` skill), when the other four apply,
the reviewer count, the model tiers, the agent definitions, the single automatic
re-review, and the rule that a review closes on a tree.

## Why

- **The author judged the findings with no procedure.** The main agent wrote the
  candidate. It has a reason to dismiss a finding, and it has the opposite habit of
  fixing a finding without reading it. One clause did not guard against either. A
  named step with four outcomes makes the check a thing that can be done wrong
  visibly.
- **"Would the author stop the commit?" asks for a judgment, not for evidence.**
  Only the correctness and reproducibility lenses asked for the path or the
  environment that meets the defect. The other lenses could return a true statement
  about a path that no supported user reaches.
- **Questions were lost.** The correctness lens sends a defect that only a run can
  establish to *Questions*. Neither the decide step nor the report template named
  that section, so the least certain and possibly most serious items had no owner.
- **A fix in one place of several causes a second round.** In one review in this
  repository, a wrong description of a test recipe was fixed in one file, found
  again in a second, and the closing tree then differed from the last reviewed
  tree. This is from one session and is not recorded in a tracker.
- **An applied note is an edit that no review reads.**
  [ADR 0003](0003-notes-and-single-re-review.md) lists this under *Consequences*.
  It also makes the review a second implementation pass. Reporting the notes keeps
  their information and removes the unreviewed edit.
- **Pattern matching on prose produced the most notes for the least consequence.**
  The [tracker](../progress/v1.md) records eleven findings on eight lines for the
  prose case. A writing pattern is a style defect, and style belongs before the
  snapshot, with the formatters.

## Rejected alternatives

- **Notes off unless the caller asks.** It gives the shortest report. It also
  removes the property that ADR 0003 kept on purpose: a defect that the reviewer
  grades too low still appears in the return. With notes reported and not applied,
  that property costs at most five lines per lens.
- **Leave refuted and non-material findings out of the report.** The party that
  dismisses is the author. A dismissal that nobody can see is the one place where
  the review can be weakened without a trace. One line per finding stays.
- **A second fresh-context agent that verifies each finding.** It is the
  independent check, and it doubles the dispatch cost of every review with
  findings. The main agent has the intent and can execute, so it verifies; the
  report and the re-review packet expose its dismissals to the human and to the
  next reviewer.
- **Report a change of standard only when it is ambiguous.** A candidate that
  rewrites the rule it would break then passes without notice. The report always
  names a changed standard.
- **Keep the `unslop` patterns as notes in the prose lens.** The reviewer cannot
  rewrite, and the main agent no longer applies notes, so the lines would only
  restate a style pass that the human can request directly.
- **Choose the model tier by risk and verification difficulty.** The tiers here are
  pinned in the agent definitions, and the documentation-only rule is checkable
  from the diff. A two-dimension rating adds a judgment before every dispatch. Not
  in this change.

## Consequences

- Writing patterns in new prose are no longer reported. They are removed only when
  the human asks for a style pass before the review.
- A cheap, correct note (a typo, a wrong number in a comment) now waits for the
  human. Applying it later changes the tree after the last review, and the report
  says so.
- A review with findings costs the main agent more work before the first edit. The
  cost is in the main context, not in a dispatch.
- `pr` and `yolo-ship` pause in one more case: a finding or a check that
  verification leaves unresolved.
- The verify count is the first number this skill records about its own precision.
  It is in the report at the end of a run, which the session does not keep; nothing
  stores or aggregates it yet.
- The new rules have no behavioural evidence. The cases to run are in the tracker
  under *Deferred*.
- The `unslop` skill keeps its own scope definition. The lens assignment no longer
  reads it, so the two definitions of human-facing prose can drift.
