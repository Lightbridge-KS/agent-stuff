---
summary: Superseded by ADR 0003 (notes and a single re-review). Historical record. Caps the automatic re-review rounds of change-review by finding impact, and adds a casual mode that takes no action on low findings and runs one round fewer; strict stays the default.
read_when:
  - changing the re-review step, the round cap, or the modes of the change-review skill
  - changing how the pr or yolo-ship skill selects a review mode
  - asking why the reviewer is not told the mode, or why casual mode keeps every lens
---

# Review modes and a re-review round cap

Status: superseded, 2026-12-10, by
[notes and a single re-review](0003-notes-and-single-re-review.md), which removes
the modes and the round cap. Accepted 2026-12-03. Amended the re-review contract of
the [lens-based reviewer](0001-lens-based-reviewer.md).

## Change

Before: every fix that changed the candidate led to another review, with one
exception: a complete pass of low findings with wording-only fixes closed without a
dispatch. Nothing limited the number of rounds, and the main agent checked every
finding against evidence.

After:

- **Round cap.** The main agent counts rounds per change; the initial review is
  round 0. The cap follows the highest confirmed impact: 1 automatic re-review, 2
  once a medium or high finding is confirmed. A round that verifies a confirmed high
  fix runs even beyond the cap. A fix that needs a round beyond the cap pauses
  before the edit, and the human defers the finding or authorizes one more round.
- **Modes.** Strict is the default and has the caps above. Casual records each low
  finding as `not actioned`, with no check against evidence and no fix, and lowers
  each cap by one: no automatic re-review, 1 once a medium or high finding is
  confirmed. The main agent handles high findings the same way in both modes.
- **Selection.** Only the human selects casual, for one review. The `pr` skill
  passes the request through; `yolo-ship` follows `pr`.
- **Report.** The report states the mode and the rounds used, and lists the findings
  that were not actioned.

Unchanged: the candidate, the lens assignment, the reviewer count, the model tier,
the packet, the reviewer contract, and the agent definitions. The main agent does
not tell the reviewer the mode. A review still covers exactly one base and one tree.

## Why

- Without a cap, the loop ends only when a reviewer returns nothing. Each round
  costs a full reviewer, and later rounds mostly return low findings on the text of
  the previous fix. The first change reviewed with this skill took three passes for
  that reason ([tracker](../progress/v1.md)).
- A cap by impact keeps the rounds where a missed defect costs most. A high fix is
  never left unverified.
- Much durable work is low risk, and the cost of a strict review can exceed the
  cost of a low defect. Casual mode gives the human a cheaper review without
  removing the independent read.

## Rejected alternatives

- **The reviewer drops low findings in casual mode.** The reviewer assigns the
  impact. If it also filters, a finding graded too low disappears before anyone
  sees it. With the filter in the main agent, the finding stays in the report. The
  saving would be small: the cost of a review is in the reading, not in the list of
  findings.
- **Skip lenses in casual mode** (the prose lens, whose findings are low by rule).
  The prose lens reports medium when a pattern changes what the text claims, and a
  mode that changes coverage makes "complete" mean two things.
- **Fewer reviewers or a cheaper model tier in casual mode.** The same objection: the
  mode would change the quality of the read, not only the response to it.
- **Casual as the default, or selected by the agent for small changes.** The author
  tends to under-review its own change; the skill already says so for the reviewer
  count. A cheaper review is a risk decision, and the human owns it.
- **No cap, strict only.** See *Why*.
- **A cap that does not depend on impact.** A fixed cap of 1 leaves a medium fix
  with no room for a second attempt; a fixed cap of 2 spends two rounds on low
  findings.

## Consequences

- In casual mode a real low defect can ship. It is visible in the report, not fixed.
- The main agent could lower an impact to avoid work. The skill forbids it; nothing
  enforces it.
- A flow that calls the review (`pr`, `yolo-ship`) gains one more pause: a fix, or a
  change by a check or a hook, that needs a round beyond the cap.
- A copy of this skill in another repository does not have the modes until the
  owner of that copy ports the Mode section.

Evidence and open items: [tracker](../progress/v1.md).
