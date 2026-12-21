---
summary: Allow up to three independently reviewed correction batches per change. Bound disputed evidence checks separately and let change-review decide when pr and yolo-ship must pause.
read_when:
  - changing correction limits, focused verification, fix verdicts or review handoffs
  - changing how pr or yolo-ship responds to a review
---

# Bounded corrections before commit

Accepted 2026-12-21. Amends the single re-review rule in
[ADR 0003](0003-notes-and-single-re-review.md) and the verification and reporting
steps in [ADR 0004](0004-verify-step-and-finding-threshold.md).

## Why

The first correction can miss a second call site or introduce another defect.
The single re-review rule then required a person to authorize the next attempt,
even when the requirement already settled the fix. Meanwhile, a reviewer could
return complete lens coverage and omit a verdict for one of the fixes.

An attempt is useful while the evidence improves and the correction stays
within the approved task. Repeated failures of the same fix, conflicting
requirements and missing evidence need different responses.

## Decision

- [Change review](../../../plugins/coding/skills/change-review/SKILL.md#7-bounded-correction-and-re-review)
  owns the decision to close or pause. An authorized implementation gets up to
  three batches of corrections. Each gets a fresh reviewer, all assigned lenses
  and a verdict per fix. Keep the original base for the whole change. Check
  regressions against the preceding tree so a restored bug is visible even
  when the line matches the base.
- Standalone review is read-only from the start. Git can refresh cached tree
  data in the index while taking a snapshot. Reading a split index also
  updates a shared file's timestamp. Isolate the index and its backing files
  in a disposable Git directory. The original object store receives the tree
  for the reviewer. Working files, index files and branch tips stay intact.
- The first batch can fix several causes together. A second attempt on one cause
  requires new evidence or a different approach. A third batch can address a
  different cause, such as a regression from the second batch. A cause surviving
  two attempts, oscillation or growing risk stops the loop early.
- Missing coverage or a missing verdict gets one retry on the same objects.
  Each return gets its own ID prefix so retries can reuse local finding
  numbers. A negative verdict is evidence to verify. Only an established remaining
  defect can justify a further correction. Uncertainty, incomplete coverage
  and decisions about scope or design block edits and commit. A deferral needs
  explicit human acceptance, including for a verified defect left after a
  failed fix. A missing verdict still blocks closure. An informational question
  remains report-only.
- For disputed evidence, the main agent traces the path or runs a targeted
  check first. An independent reviewer may then inspect one material claim under
  one lens, once per cause and at most twice per change. The
  [reviewer contract](../../../plugins/coding/skills/change-review/references/reviewer-contract.md)
  limits that verdict to the question. Only a re-review can confirm a fix.
- Keep the attempt history across handoffs. The
  [PR workflow](../../../plugins/coding/skills/pr/SKILL.md) checks the closing
  tree and revalidates affected dry gates. [YOLO Ship](../../../plugins/coding/skills/yolo-ship/SKILL.md)
  follows the same decision during initial delivery and CI fixes. It counts
  CI repair attempts separately.

## Trade-offs

A clean review needs only the initial dispatch. With one initial reviewer,
three batches and two focused checks can require six assignments before any
coverage retries. Tracking attempts by cause costs more than one re-review.
It also prevents a new finding ID or a resumed session from renewing the limit.

An unlimited loop can keep reversing a previous correction. The old
[impact-based modes](0002-review-modes-and-round-cap.md) added several paths
through the review. One ceiling and explicit reasons to stop keep the same
rules for both impact levels. Notes stay visible and never trigger a batch by
themselves. The report shows verification outcomes even for dismissed findings.

See the [tracker](../progress/v1.md) for behavioural checks and remaining gaps.
