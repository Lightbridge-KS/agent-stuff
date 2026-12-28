---
summary: OpenClaw plan mode and the separation of recoverable drafts from approved plans.
read_when:
  - changing the plan-mode skill, shared worktree drafts or plan-store approval
---

# OpenClaw plan mode

The [skill](../../../harnesses/openclaw/skills/plan-mode/SKILL.md) owns the
conversation and human decision. [Plan-store](../../../scripts/plan-store/README.md)
owns private draft files and the opt-in archive. A saved plan is not permission
to implement it.

- [x] Recover drafts across sessions and linked worktrees without changing
      checkout-local config resolution for existing consumers.
- [x] Guard edits and approval against stale revisions. Keep drafts out of
      history and preserve the existing Claude Code hooks.
- [x] Deliver only to OpenClaw targets. Verify the CLI in temporary projects
      and check the installer matrix separately from live skill discovery.

`uv run tests/test_plan_store.py` covers transitions and cross-worktree
recovery. An isolated install selected both OpenClaw targets and rejected
all other named targets. Live discovery needs a separate check after
[installation](../../../README.md#openclaw-workspaces).
