---
name: subagent-routing
description: >-
  Recommend the model, provider and thinking effort for a particular subagent
  assignment, including independent checks. Use when choosing or explaining a
  route, not to launch a worker or override a prescribed role.
metadata:
  version: "2026-12-31"
---

# Subagent routing

Return advice only. The caller owns delegation, scope, permissions and verification.
Do not spawn a worker, change configuration, or test a provider by sending it data.

1. **Check the constraints.** Identify the harness, the running parent's provider,
   the task, and which providers may receive the inputs. Honor fixed roles,
   user constraints and workflow requirements first. If they conflict, report
   the conflict. A model choice never widens data access.
2. **Pick a tier.** Rate the *assignment*, not the overall project or diff size.
   For review, rate the work of detecting and proving a defect.

   | Dimension | Low | Moderate | High |
   |---|---|---|---|
   | Difficulty | Direct lookup | Trace interactions | Prove subtle invariants or races |
   | Impact if wrong | Local inconvenience | Incorrect output or broken workflow | Data loss, privacy breach or critical contract failure |

   Choose **Advanced** for either high rating, two moderate ratings, or material
   uncertainty. Otherwise choose **Standard**.
3. **Select a provider.** Prefer the parent's provider for ordinary work. Prefer
   the other provider for independent challenges where available. Codex
   Verify allows the parent's provider by default. Formal `change-review` asks
   for the other provider on OpenClaw and Pi Roam; its harness adapter says what
   happens when none can serve. A different provider is not
   a substitute for a fresh transcript. When parent identity is uncertain,
   follow the calling workflow's explicit fallback or return `unresolved`.
4. **Choose effort independently.** Use `medium` for narrow checks; `high` for
   nontrivial reasoning or consequential checks and when uncertain. Reserve
   `xhigh` for difficult reasoning with severe consequences. Respect supported
   levels; flag an unsupported requirement instead of silently downgrading.
5. **Resolve the route.** Read only the binding for the runtime that will
   dispatch the worker. The same model can run in several harnesses.

   - [Claude Code](references/claude-code.md)
   - [Codex](references/codex.md)
   - [OpenClaw](references/openclaw.md)
   - [Pi Roam](references/pi-roam.md)

   Native requirements take precedence over a second provider. For other
   harnesses, follow documented native controls. If the harness has no
   selectable route, report that limit instead of guessing flags.

Return one route per assignment. Include the purpose, parent provider, tier,
role or alias, exact target if resolved, effort, rationale and any missing
evidence. Distinguish recommendation, configuration and observed execution.
If unresolved, say why. The caller decides whether to keep optional work
local or pause.
