---
summary: Skill names are unique per registry instead of per repository, so two harnesses can each carry a skill of the same name.
read_when:
  - adding a harness-only skill whose name another harness already uses
  - changing skill name checks, bare-name selection, or copy-mode ownership in bin/install.py
---

# Skill names are unique per registry

Status: accepted, 2026-12-30.

## Change

The installer and the validator rejected two skills with the same bare name
anywhere under `plugins/` and `harnesses/`. They now reject a repeated name
only where one registry could receive both skills:

- two shared skills,
- a shared skill and a skill of any harness,
- two skills of one harness.

Two different harnesses may each carry a skill of the same name. The comparison
still ignores case. A harness-only skill still cannot take the name of a native
agent.

A bare name that two harnesses share no longer selects a skill on the command
line. `install.py` answers `ambiguous name '<name>': use one of …` and lists
the qualified keys. A qualified key still cannot cross into another harness.

## Why

A registry is one flat directory, so it cannot hold two entries of one name.
That is the invariant the old rule protected. A target has at most one
`harness`, and a registry receives the shared skills plus the skills of that
harness. Skills of two different harnesses therefore never reach the same
registry. The repository-wide rule was stricter than its invariant.

The stricter rule had a cost once a second harness needed the same job.
`subagent-dispatch` exists for OpenClaw and for Pi Roam. Their launch and
return steps use different tools, so each harness needs its own text. With
unique names the Pi Roam skill would need a different name, and every text that
refers to the skill would need a condition per harness. With one name, user
instructions and other skills say `subagent-dispatch` and each harness resolves
it to its own skill.

## Rejected alternatives

- **A different name per harness**, such as `subagent-dispatch-roam`. Each
  reference to the skill then depends on the harness.
- **One shared skill with a reference file per harness.** A shared skill lives
  in a plugin, and the marketplace ships a whole plugin. The skill would reach
  harnesses that have their own delegation tools and do not need it.
- **Resolve a shared bare name from the selected target's harness.** This
  removes the "ambiguous name" error at the price of a selection rule that
  depends on the targets of the run. The error already names the keys to use.

## Consequences

- Copy-mode ownership still rests on the entry name and the `name` in its
  metadata. A target that changes its harness can keep the old harness's copy
  of a skill whose name the new harness also uses. `--check` does not report
  that copy, because the name is wanted. `--force` replaces it. Symlink mode
  is not affected: `--check` reports a link to the wrong source as stale.
- Skills that share a name are separate texts. Nothing checks that they agree.
  Keep the policy they share in one place that both read, such as
  `subagent-routing`, and keep only the harness's own steps in each skill.
