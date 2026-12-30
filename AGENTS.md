# agent-stuff (Lightbridge-KS)

A **public, personal** collection of reusable building blocks for coding agents (Claude
Code, Codex, Pi, Pi Roam, …): **skills**, **subagents**, standalone **scripts**, and **hooks**.
This repo is the **single source of truth** — written once here, shared everywhere via a
Claude Code plugin marketplace or a small `uv` installer.

> This file is the canonical editing guide. `CLAUDE.md` is a symlink to it.

## The one rule

The filesystem is the index — there is no separate registry to keep in sync:

- a folder under `plugins/<domain>/skills/` or `harnesses/<harness>/skills/` is a
  **skill** if it contains `SKILL.md`;
- a file under `plugins/<domain>/agents/` ending in `.md` (Claude) or `.toml` (Codex) is a **subagent**;
- a folder under `scripts/` is a **tool** (carries a `README.md`);
- a folder under `hooks/` is a **hook** (carries a `README.md` + `hook.toml`).

## Layout

```
plugins/<domain>/skills/<name>/SKILL.md   # SHARED SKILLS — one folder per skill
harnesses/<harness>/skills/<name>/SKILL.md  # HARNESS-ONLY SKILLS — installer only
plugins/<domain>/agents/<name>.md|toml    # SUBAGENTS — native Claude or Codex definitions
plugins/<domain>/.claude-plugin/plugin.json
.claude-plugin/marketplace.json           # lists every domain plugin
profiles.toml                             # shared skill selection (per-target globs)
scripts/<tool>/                           # standalone agent CLIs (Python + uv)
hooks/<hook>/                             # Claude Code event hooks
bin/                                      # MACHINERY (not content): installer, validator,
  install.py  targets.toml                #   and the agent-target registry
  validate.py
  island_path.py                          #   island → workspace resolver (skills-island)
tests/                                    # test suites (`just test` runs the hermetic Python ones)
docs/architecture.md                      # how and why this repo is structured
.github/workflows/validate.yml            # CI gate on every PR and push to main
```

Content (`plugins/`, `harnesses/`, `scripts/`, `hooks/`) is what an agent consumes; `bin/` is the
machinery that ships and checks it. See `docs/architecture.md` for the rationale.

## Domain = plugin (skills)

Each domain folder under `plugins/` is **one Claude Code plugin**, listed in
`.claude-plugin/marketplace.json`. This lets the same tree serve three consumers:

- **Plugin marketplace** — Claude Code discovers a plugin's skills at
  `plugins/<domain>/skills/<name>/SKILL.md`.
- **`uv` installer** — `bin/install.py` globs `plugins/*/skills/*/SKILL.md`.
- **Raw browsing** — the tree reads as a clean by-domain catalog on GitHub.

To **add a domain**: create `plugins/<domain>/.claude-plugin/plugin.json` and a matching
entry in `marketplace.json`. To **add a skill**: create
`plugins/<domain>/skills/<name>/SKILL.md`.

**The `experiment` domain is the castle's antechamber** — candidate skills in active use
but not yet reviewed (in-place authored, or being made ours). Same contracts and validation
as every domain, plus a graduation rule: a skill here either passes review and moves to a
proper domain, or gets deleted — it never becomes permanent by inertia. (Contrast the
`~/.agents/skills/` shelf, which stages *third-party* copies with no ownership claim.)

## Harness-only skills

Keep portable decisions in a plugin (for example, `coding/subagent-routing`).
Put instructions that require one runtime's tools under
`harnesses/<harness>/skills/<name>/SKILL.md` (for example, `subagent-dispatch`
for OpenClaw and for Pi Roam). Use kebab-case names and the same skill contract
below. A skill name must be unique within one harness and must not repeat a
shared skill's name. Two harnesses may carry a skill of the same name: give the
same job the same name, so that other text can refer to it without naming a
harness. Harness-only skills must not shadow native agent names. No plugin
manifest, marketplace entry or package.

Set `harness = "<harness>"` on each matching target in `bin/targets.toml`.
Profile globs and `like` govern shared skills only. Never use a profile, workspace
path, or target name to infer a harness. Anonymous `--target` exports are unscoped.
Keep Darwin explicit-only; see [OpenClaw installation](README.md#openclaw-workspaces)
for narrow symlink trust and separate runtime verification.

## SKILL.md contract

```yaml
---
name: <kebab-case-name>          # MUST equal the folder name
description: <short trigger phrase: when should the agent load this skill>
metadata:
  version: "YYYY-MM-DD"          # recommended; validator warns if absent
---

# <Skill Title>

<Operational, terse body. Steps the agent runs. Prefer calling helper scripts
under scripts/ for repeatable logic.>
```

- `name` and `description` are **required and non-empty**. Claude Code itself only requires
  `description`; we also enforce `name == folder` so the marketplace and the installer
  agree on identity.
- `description` is a **router trigger** — short and specific, not full documentation.
- Skill bodies stay operational and terse, not essay-like.

## Subagent contract (`plugins/<domain>/agents/<name>.md`)

A Claude Code custom-agent definition — YAML frontmatter over a Markdown body that
becomes the agent's system prompt. Targets opt in via an `agents` key in
`bin/targets.toml`; `agent_format` selects `claude` (default) or `codex`.

```yaml
---
name: <kebab-case-name>          # MUST equal the filename stem
description: <delegation trigger; if opt-in-only, say so HERE — this is the router>
model: opus                      # optional: opus|sonnet|haiku|fable|inherit|claude-*
metadata:
  version: "YYYY-MM-DD"          # recommended; validator warns if absent
---

<Body = system prompt. Write it as a contract (input expectations, execution
rules, output format), never persona text.>
```

- A subagent earns its keep through what a skill cannot do: **context isolation, tool
  restriction, model/effort override, parallelism**. A persona around knowledge the
  model already has gets deleted.
- No name collisions: with Claude Code built-ins (`Explore`, `Plan`, `general-purpose`,
  …), with other subagents in any domain, or with a same-domain skill.
- `hooks`, `mcpServers`, `permissionMode` are silently ignored by the plugin
  marketplace channel — the validator warns if used.
- Not packageable (claude.ai has no subagent upload); `bin/package.py` ignores them.

### Native Codex agents (`plugins/<domain>/agents/<name>.toml`)

- Required non-empty strings: `name` (equals filename stem), `description`, and
  `developer_instructions`. Pin `model` and `model_reasoning_effort` when required.
- `agent_format = "codex"` selects TOML; Claude receives Markdown only. Targets
  without `agents` receive neither. Files are not converted between formats.
- Codex uses `agent_mode = "copy"` because its role loader rejects symlinked files.
  Skills retain normal auto mode. Refresh agent copies with `--force`; `--check`
  reports stale native copies. Explicit `--mode` still overrides the default.
- Names remain unique across formats and domains, and cannot shadow Codex built-ins
  (`default`, `worker`, `explorer`) or a same-domain skill.
- Permissions are inherited. Native agents cannot override `sandbox_mode`,
  `approval_policy`, `model_provider`, or `mcp_servers`; validation rejects them.
  Review-only instructions do not establish a separate sandbox. Fresh context
  is selected at dispatch, not by an invented agent-file field.
- Version native definitions with a comment; keep YAML `metadata.version` for
  Markdown agents. Do not add unsupported fields to the native schema.

## Scripts contract (`scripts/<tool>/`)

- A self-contained CLI an agent runs **inside whatever repo it is working in** — not this
  one. Python, executed as a `uv run --script` (PEP 723 inline deps), per the global
  Python conventions.
- Every tool folder has a `README.md`: what it does, usage, exit codes, and how to wire it
  into a project.
- Design for the agent as a user: token-economical output, `--json` when a hook or tool
  will consume it, stable exit codes, errors that name the next move.

## Hooks contract (`hooks/<hook>/`)

- A `SessionStart`-style event hook (Claude Code + Codex) plus an agent-neutral `hook.toml`
  descriptor. Every hook folder has a `README.md` **and** a `hook.toml` (`event`, `command`,
  optional `matcher`/`statusMessage`).
- `bin/install.py --hooks` **renders** `hook.toml` into each agent's registration block
  (Claude `settings.json`, Codex `hooks.json` / `config.toml`) and only prints them — nothing
  silently edits user settings.
- Keep the hook thin: reuse the paired `scripts/` tool as the source of truth rather than
  duplicating logic. Fail open and quiet when there is nothing to contribute.

## Editing rules

- **This repo is PUBLIC.** No secrets, tokens, credentials, API keys — and no PHI / patient
  data — ever. No internal hostnames or private URLs. Anonymized fixtures only.
- Edit the canonical source here first. Never hand-edit a copy installed elsewhere — update
  here, then re-install / re-sync.
- Keep content generally reusable; repo-specific product skills belong in the repo they
  describe.
- **Validate after every edit:** `uv run bin/validate.py`

## Tooling

Python, executed via [`uv`](https://docs.astral.sh/uv/) (self-contained scripts with PEP
723 inline deps — no virtualenv). Identical on macOS, Windows, Linux. Min Python 3.11
(`tomllib` for the target registry).

- `uv run bin/validate.py` — enforce the SKILL.md + manifest + scripts/hooks contracts.
- `--root DIR` (on `validate.py`, `install.py`, `package.py`) — serve a **second
  content-only tree** with its own `plugins/` and optional `harnesses/` (the private castle,
  `../agent-stuff-private`): validate it (content mode when it has no marketplace.json),
  install from it, package from it. Machinery lives here only; content repos stay thin.
- `uv run bin/island_path.py list|path|targets|root` — resolve an **island** (a workspace
  folder holding many repos but not itself a repo, so its `.claude/skills/` can never be
  committed) to where it sits on this machine, per `~/.lightbridge/islands.toml`. Supplies
  the `--target` dirs that `install.py --root ../skills-island --domain <island>` installs
  into; `harnesses` there index `bin/targets.toml`, so a new `~/`-rooted target works with
  no code change. Resolution only — it never writes.
- `uv run bin/install.py --list` — list skills, detected agents, and the profile matrix.
- `uv run bin/install.py --all` — install auto-detected targets' shared profiles plus
  matching harness skills. `--all --force --prune` reconciles: relink + remove unwanted
  entries this tree owns. Pruning recognizes links into this root's `plugins/` and
  `harnesses/`, even dangling links, and copies by catalog and frontmatter name.
- `uv run bin/install.py --check` — read-only audit of auto-detected targets. Exit 1
  names each `missing` / `stray` / `broken` / `foreign` entry, plus `stale` links or
  native Codex copies. Use `--darwin --check` for the opt-in OpenClaw workspace.
- `uv run bin/install.py --claude --codex --pi --pi-roam --dsh` — install into specific agents.
- `uv run bin/package.py --list` — list packageable skills.
- `uv run bin/package.py` — package shared skills into `dist/` (one archive per skill).
- `uv run bin/package.py <skill>` / `--domain <domain>` — package one skill or one domain.
- `just test` — every hermetic Python suite in `tests/`. The live and browser suites have their own recipes (`just --list`), and so does the one Node suite, `tests/ui-labels/`: `just test-ui-labels-overlay` (needs `pnpm`). Individually:
  - `uv run tests/test_install.py` — installer guard + multi-agent tests.
  - `uv run tests/test_hooks.py` — hook opt-in gating tests.
  - `uv run tests/test_package.py` — packager layout + reproducibility tests.
  - `uv run tests/test_lightbridge.py` — the canonical config resolver.
  - `uv run tests/test_lb_fleet.py` — `lb fleet`: inventory/receipt readers, the node program against real git worlds, the verbs through an `ssh` shim.
  - `uv run tests/test_fleet_hook.py` — the `fleet-inject` hook (network-free lag nudge).
  - `uv run tests/test_plan_store.py` — `plan-store` plus both plan hooks.
  - `uv run tests/test_repo_links.py` — the `repo-links` resolver CLI and its hook.
  - `uv run tests/test_island_path.py` — the island registry resolver.
  - `uv run tests/test_handoff_hook.py` — the handoff split (pulled journal, pushed inbox).
  - `uv run tests/test_research_kit.py` — the research skill's `research_kit.py`.
  - `uv run tests/test_deidentify.py` — the deidentify skill's `deid.py` (offline; `DEID_LIVE=1` for E2E).
  - `uv run tests/test_ask_form.py` — the ask-form skill's `ask_form.py` (validator, server contract, exit codes; offline).
  - `uv run tests/test_dicom_standard.py` — the dicom-standard skill's `dicom_std.py` (ref grammar, DocBook index + renderer, table grid, verbs, resumable pull; offline, `DICOM_STD_LIVE=1` for a real pull).
  - `uv run tests/test_ui_labels.py` — the ui-labels skill's checker template (lister, `--check`, `--absent-from`, exit codes; offline, needs `node` and `git`). Its overlay template: `just test-ui-labels-overlay` (vitest in `tests/ui-labels/`, needs `pnpm`).

Agent install targets live in `bin/targets.toml` — add an agent there (one block), no code
change. A top-level `justfile` wraps the common recipes (`just validate`, `just package`,
`just install`, `just test`, `just clean`).

**Packaging for claude.ai.** The web app takes one skill at a time as a `.zip` (or `.skill`).
`bin/package.py` emits one self-contained, byte-reproducible archive per shared skill into `dist/`
(gitignored) — a single top-level folder named after the skill. Add `--skill` for a
byte-identical `.skill`, `--versioned` to name by frontmatter `version`, `--dry-run` to
preview. `just package` validates first.
