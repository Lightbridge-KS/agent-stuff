---
summary: Reader ergonomics for explorable-document 0.5.0, covering the viewer, interactive starters, chart inspection and first-screen checks.
read_when:
  - changing the Neutral Canvas viewer or the three interactive starters
  - checking the scope and acceptance evidence for runtime 0.5.0
---

# Reader ergonomics

Parent: [v1](v1.md). Design: [viewer and document kit](../design/overview.md).

## Milestones

- [x] Compact the viewer and keep review actions and unsent comments available through refresh.
- [x] Share Simulator, Inspector and Walkthrough patterns. Apply them to the three starters and chart inspection.
- [x] Verify the first screen, keyboard boundaries, responsive layout, review lifecycle and package.
- [x] Update authoring and verification guidance and record acceptance evidence.

## Scope

Keep Neutral Canvas, the centered document identity, explicit snapshot review,
native controls, local dependencies and the existing frame boundary. Keep each
document in charge of its data and calculations. Reopened artifacts retain their
original viewer. No migration or new remote service is required.

## Acceptance

The viewer keeps a centered title, theme control and check warnings. Details
holds the longer summary and metadata. Refresh in the same review retains
the comment. A new review starts blank. A retry uses the frozen submission.

The MDX starter keeps both 40 px slider targets, rate units, mean jobs, offered
load, named capacity state and Reset together. The TSX starter fits four steps
on one row or uses a compact native picker. Reaching either navigation boundary
keeps keyboard focus on the current step. The dataset starter keeps sorting in
the Count header, marks selection independently of focus and handles no matches.
XY charts put the readout next to the plot and omit duplicate single-series keys.

## Local evidence

Follow the [verification guide](../../../plugins/experiment/skills/explorable-document/references/verification.md)
with the pinned runtime. Browser results here use Chromium.

- All three starters passed 11 declared scenarios in total from an extracted
  package. The initial states passed `first_screen` at 390 × 844 and 1280 × 800
  in both themes. Existing sources may omit this optional check.
- `pnpm test:reader` passed 24 starter, viewport and theme combinations. It
  checks reflow down to 320 px, boundary focus, keyboard and tap interaction,
  and rejects missing, ambiguous, off-screen, clipped and transparent targets.
- The live lifecycle suite passed with real local submissions, an injected save
  failure, idempotent retry, portable download, reopen and export. The dialog
  actions remained visible at 320 × 568, 390 × 844, 720 × 360 and 1280 × 800.
- Chart, diagram and form/code suites passed 32, 50 and 32 checks respectively.
  See the [gallery study](../tests/component-gallery.md) for the separate example
  picker and the limits of the prototype.
- The Python contract tests, pinned Python checks and runtime lint, type check
  and Node tests passed. The zip and skill archives matched byte for byte.

Native Safari, manual screen-reader use and human visual acceptance remain
separate from this evidence.
