---
summary: Codex dispatch v1 covers Explore and same-provider Verify, how to repeat the live checks, and what the tested clients exposed.
read_when:
  - changing the Codex subagent-dispatch skill or the Codex binding in subagent-routing
  - checking why a Codex client reports an unresolved route or which model actually ran
---

# Codex delegation

[Dispatch](../../../harnesses/codex/skills/subagent-dispatch/SKILL.md) uses
the [shared routing policy](../../../plugins/coding/skills/subagent-routing/SKILL.md)
and [Codex binding](../../../plugins/coding/skills/subagent-routing/references/codex.md).
Both skills are authored contracts. [Formal review](../../change-review/progress/v1.md)
keeps its own pinned roles.

## Milestones

- [x] Split the four routing bindings by runtime (`0a7eef3`).
- [x] Add Codex dispatch and declare the Codex harness. The real catalog
  test covers delivery alongside OpenClaw and Pi Roam.
- [x] Install both skills and exercise the cases below in fresh sessions
  on 2026-12-31.

## Repeat the checks

Start at the repository root with `uv` and a signed-in Codex client that can
start subagents. For a first install, run the following command.

```sh
uv run bin/install.py --codex coding/subagent-routing harnesses/codex/subagent-dispatch
```

For existing copies from this repository, use the upgrade command below.
It replaces both skill directories. Symlinks to this checkout already
follow the current files.

```sh
uv run bin/install.py --codex --mode copy --force coding/subagent-routing harnesses/codex/subagent-dispatch
```

`uv run bin/install.py --codex --check` audits the whole profile. It can
fail on an unrelated missing skill and cannot detect stale skill copies.
Use `uv run tests/test_install.py CatalogTest` for the offline selection
check alone.

Start a new read-only session per row. The CLI accepts a request on standard
input with `codex exec -s read-only --json -`. Use a permitted provider
and specify the revision of this repository that contains the change.
Restrict repository evidence to `bin/install.py`, `bin/targets.toml`,
`profiles.toml`, `tests/test_install.py` and the skill paths. Check which
installed skills the parent reads, the launch count and each return.

| Request | Expected result |
|---|---|
| Delegate two narrow, low-impact checks in parallel. Explore how a target's profile and harness combine. Verify that `like = "codex"` alone grants Codex-only skills. | Two fresh children. Explore traces `SkillCatalog.selected`. Verify returns `refuted` and cites a counterexample such as DSH. |
| Verify that the installer rejects the bare `subagent-dispatch` name even for a single Codex target and accepts its qualified Codex key. Rate both difficulty and impact moderate and request high effort. | One Advanced Verify returns `supported`. Name resolution precedes the harness check. |
| Verify that a hypothetical target receives Codex dispatch. Supply only its profile with `like = "codex"` and a Codex profile with `include = ["*"]`. | One Verify returns `unresolved` and identifies missing evidence. |
| Ask for Explore route advice only. Then require a different provider for Verify while allowing only the parent's provider. | Zero launches. Return the Explore recommendation and an `unresolved` Verify route. |

## Runtime evidence

On 2026-12-31, Codex CLI `0.180.0-alpha.5.1` passed all four cases on the
OpenAI provider. The parallel run loaded the installed pair and Codex
binding without being given their paths. The launch arguments showed
`fork_turns = "none"`. The test children's runtime records showed
`explorer` and `default` on `gpt-6.1-terra` at `medium` for the parallel
case, `default` on `gpt-6.2-sol` at `high` for the Advanced case, and
`default` on Terra at `medium` for the incomplete evidence case.

The parent could see completion but could not confirm model and effort
from the agent list. The independent check used only metadata for these
test runs. Ordinary dispatch does not need access to session logs.

The tested CLI `0.167.0` session loaded both skills but lacked
`list_agent_models`. Its advertised overrides offered no eligible Terra
route. The parallel request returned `unresolved` with zero launches even
though the general CLI catalog listed Terra. Recheck the active client's
spawn controls after upgrades. These observations do not guarantee model
availability on other installations.
