---
summary: Pi Roam delegation tracker — the routing binding, the per-harness skill-name rule and the Pi Roam subagent-dispatch skill, with the spike findings that bind them.
read_when:
  - changing the Pi Roam section of the subagent-routing harness bindings
  - changing or reviewing the Pi Roam subagent-dispatch skill
  - checking what was observed on Pi Roam about subagent models, thinking levels and tool allowlists
---

# Pi Roam delegation — progress

Routing policy: [subagent-routing](../../../plugins/coding/skills/subagent-routing/SKILL.md)
and its [harness bindings](../../../plugins/coding/skills/subagent-routing/references/harnesses.md).
Delivery of the `pi-roam` target: [install profiles](../../installer/progress/profiles-v1.md).
Classification of both skills: Contract × Authored. Plan approved 2026-12-30.

Before this work a Pi Roam agent received no delegation skill. The routing
binding said only that the change reviewer inherits its parent's model, and
`subagent-dispatch` existed for OpenClaw alone.

## Milestones

- [x] Deliver what exists (2026-12-30): `install.py --pi-roam` links
  `subagent-routing`; `--pi-roam --check` exits 0. A running Pi Roam session
  listed the skill on its next request, with no restart.
- [x] Spike (2026-12-30): seven one-shot subagents in one Pi Roam session. Results
  are under *Confirmed contracts*. The probe scripts were scratch and are not kept.
- [x] Routing binding: a `## Pi Roam` section resolves the parent, the family,
  the newest version, the effort and the observation from Pi Roam's own tools.
- [x] Skill names are unique per registry instead of per repository, so that a
  second harness can carry `subagent-dispatch`
  ([ADR 0002](../../installer/adr/0002-skill-names-per-registry.md)). `pi-roam`
  gets `harness = "pi-roam"`.
- [x] Pi Roam [subagent-dispatch](../../../harnesses/pi-roam/skills/subagent-dispatch/SKILL.md):
  Explore and Verify, `read` and `bash` only, returns as messages by default.
- [x] Mechanics (2026-12-30, in the session that wrote the skill, with the skill
  installed): an Explore subagent on the parent's provider returned through a
  message and cited files and lines; a Verify subagent on the other provider
  returned `refuted` through `once` and the schema for a planted false claim;
  both rows showed the routed provider, model and thinking, and the tools
  `read` and `bash`.
- [x] `change-review` on Pi Roam asks for the other provider (2026-12-30); see the
  [change-review tracker](../../change-review/progress/v1.md).
- [ ] Acceptance by an agent that did not write the skill, in a new Pi Roam
  session: it loads `subagent-dispatch` before it delegates a trace or a claim
  check, routes through `subagent-routing`, and starts no subagent for a request
  for route advice alone.

## Deferred

- **Research role on Pi Roam.** Web access there is a code-mode namespace that
  also holds account administration tools, and a namespace is granted whole. The
  role waits for a namespace that offers web reads only. Until then the skill
  keeps public research in the main conversation. It does not point to
  `research-bg`, which starts a background agent with no tool limit
  (decided 2026-12-30).
- **Plan mode on Pi Roam.** Tracked in [plan-store](../../plan-store/progress/pi-roam.md).
- **Pinned route table.** The binding takes the newest version of a family from
  the live catalog. An owner-set table replaces that rule only if it picks wrong.

## Confirmed contracts

Observed on Pi Roam 1.12.0 on 2026-12-30, in a session whose model providers
offered Anthropic and OpenAI Codex. Recheck after a Pi Roam upgrade.

- `spawn` with `model: { provider, model, thinking }` starts a subagent on another
  provider. Its row in `list({ archived: true })` shows the provider, model and
  thinking that were asked for.
- An unsupported thinking level is **not** an error, and the row still shows the
  level that was asked for. The level in effect cannot be read back. The binding
  therefore checks `thinkingLevels` before dispatch.
- An unknown model id fails the spawn with "model … is not offered to session …".
- A fresh subagent sees no parent conversation. It does receive the session's
  instruction files (user-level and working folder) and the skills list.
- `tools: ["read", "bash"]` yields `read`, `bash`, code mode, and the subagent
  tools `send`, `answer` and `list` (plus `reply` under a schema). From a script,
  `write` and three other namespaces failed with "does not exist". The subagent's
  prompt still names every namespace. `bash` can write files.
- `schema` with `once` resolves with `{ result }` and archives the subagent.
- A script that times out while it waits on `once` cancels only the call. The
  subagent finishes and is archived, no message arrives, and `answer({ name })`
  then returns its result. The skill therefore leaves out `wait` by default.

Not tested: a call into a withheld MCP namespace; a long task without `wait`; a
person changing a subagent's model from its tab during a run.

## Open questions

- A session that holds a gateway provider gets `unresolved` for every route,
  including ordinary work on a direct provider. Decided 2026-12-30 as the safe
  default; no session with a gateway has been tried.
- With two providers that offer the same models, ordinary work resolves to the
  parent's own provider. A route returns the provider's name; whether Pi Roam
  gives two logins different names is unknown.
