---
summary: Remove review modes and the impact-based cap. ADR 0004 revises notes and ADR 0005 replaces the single re-review with bounded correction cycles.
read_when:
  - changing how the change-review skill handles minor items, impact levels, or the re-review step
  - asking why change-review has no strict or casual mode, or no low impact
  - changing the reviewer count, the note limit, or the report format of change-review
  - changing how the pr or yolo-ship skill reacts to a review result
---

# Notes and a single re-review

Status: accepted, 2026-12-10. Supersedes
[review modes and a re-review round cap](0002-review-modes-and-round-cap.md). Amends
the reviewer scaling and the finding schema of the
[lens-based reviewer](0001-lens-based-reviewer.md).
Amended 2026-12-15 by
[a verify step and a finding threshold](0004-verify-step-and-finding-threshold.md):
notes are reported and not applied, four tests replace the one test, and the prose
lens checks claims.
Amended 2026-12-21 by [bounded corrections](0005-bounded-correction.md),
which replaces the single re-review limit and the callers' stop rules.

## Change

Before: a finding had an impact of high, medium, or low, and the reviewer contract
did not define the three. Strict mode, the default, gave every low finding an
evidence check and a disposition. Casual mode, which only the human could select for
one review, recorded low findings as `not actioned`. A cap on automatic re-reviews
depended on the mode and on the highest confirmed impact (strict 1, then 2; casual
0, then 1), with an extra round to verify a high fix and a shortcut for wording-only
fixes. The main agent chose one, two, or up to four reviewers.

After:

- **Findings and notes.** The reviewer sorts each defect by its consequence. A
  finding is high or medium: someone fails or is misled if the candidate ships. A
  note is true, but nobody fails. The reviewer contract defines the three and gives
  one test: would the author stop the commit to fix this?
- **Notes cost one line.** A note is `<file>:<line> — <defect> — <correction>`. A
  lens returns at most five, then a count of the rest. The main agent applies a
  note or leaves it, with no evidence check and no disposition. A re-review returns
  no notes.
- **No modes.** This record removes strict and casual. No caller passes a mode.
- **One re-review.** A fixed finding gets one re-review of the difference between
  the two candidates, by one reviewer with every assigned lens. Nothing else leads
  to a re-review. A fix that it does not confirm, or a new finding that the main
  agent confirms against evidence, stops the flow before any further edit; the
  human defers the finding or authorizes one more fix-and-review round.
- **Changes after the last review.** A note fix, a formatter, or a commit hook can
  change the tree after the last review. That change is not reviewed again, and the
  report says what changed.
- **Partial reviews.** A partial review stays partial. The rule that the next
  review after a partial one is a full review against the base is removed.
- **Reviewers.** One by default. Two (correctness, and the other lenses) when the
  correctness lens is assigned and the change has more than about 1000 changed
  lines or is a one-way door.
- **Lenses.** The prose lens returns one note per file, and a medium finding only
  when a pattern changes what the text claims. The standards lens reports a breach
  of a mandatory rule as a finding and a breach of a preference as a note.
- **Packet and report.** Each is a template that the main agent fills.

Unchanged: the candidate as two git objects, the five lenses and when each applies,
the fresh-context dispatch, the model tiers, the agent definitions, and the four
dispositions of a finding. The main agent still owns every decision.

## Why

- **Nothing set a lower limit on a low finding.** With no definition of the
  impacts, every accurate remark was a low finding. The
  [tracker](../progress/v1.md) records three cases: a fixture corrected to be clean
  still returned two low findings; the prose case returned eleven findings on eight
  lines; the second and third passes on the first real change returned low findings
  on the text of the previous fix.
- **The default path handled each of them in full.** Casual mode removed that cost,
  but it ran only on request, so every other review took the strict path.
- **The round cap was a state machine in prose.** The main agent had to hold the
  mode, the rounds used, the highest confirmed impact, whether the cap was raised,
  whether the last pass was partial, and whether every fix was wording-only. The
  re-review step was 56 of the 241 lines of the skill.
- **A re-review only verifies the fix of a finding.** One rule states that.

## Rejected alternatives

- **Keep strict as an opt-in mode for one-way-door changes.** It keeps the mode
  vocabulary and both code paths for a rare case. A one-way-door change already
  gets a second reviewer, and the human can ask for another review at any time.
- **No limit on notes, one line each.** The prose lens alone can return a note for
  every file. A limit with a count of the rest keeps the return short and still
  shows how many were left out.
- **The reviewer drops minor items.** [ADR 0002](0002-review-modes-and-round-cap.md)
  rejected this because a defect graded too low would disappear. Notes keep that
  property: the item is still in the return and in the report, at the cost of one
  line. The limit of five can hide a note; it cannot hide a finding.
- **Keep one reviewer per lens for very large changes.** Up to four reviewers at
  the default tier is the most expensive path of the skill, and it needed a rule
  for which lens shares a reviewer. Two reviewers keep the split that matters:
  correctness apart from the rest.
- **Keep the extra round that verifies a high fix.** Under the single re-review, a
  high finding fixed in the first pass is verified. One that appears in the
  re-review stops the flow, which is the correct result for a change that produced
  a high finding twice.
- **Re-review a tree that a hook or a note fix changed.** These changes are small
  and mechanical, and the caller's dry gates still run on them. The report states
  them, so the human can ask for a review.

## Consequences

- A real defect that the reviewer grades as a note can ship. It is in the report
  only if it is among the five notes of its lens. The main agent handles a note that
  would make someone fail as a finding.
- A note fix is reviewed only when a finding was fixed in the same pass. Otherwise
  it reaches the closing tree without a second read.
- ADR 0002 rejected a cheaper default because the human owns that risk decision.
  This record is that decision, made once by the maintainer of the skill for every
  review. No per-review choice remains.
- A flow that calls the review (`pr`, `yolo-ship`) pauses in fewer cases: a partial
  review, a dispatch failure, a finding that remains after the re-review, or a
  finding that needs a human decision.
- The previous rules had no behavioural evidence, and the new rules have none yet.
  The cases to run are in the tracker under *Deferred*.
- A copy of this skill in another repository keeps the modes until the owner of
  that copy ports this change.
