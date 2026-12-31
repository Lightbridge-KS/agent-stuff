---
summary: Why agent-stuff is structured the way it is — content (skills/subagents/scripts/hooks) vs machinery, the distribution model, and the contracts each content type follows.
read_when:
  - adding or changing a skill, subagent, script, or hook
  - modifying the installer, validator, packager, or the targets.toml agent registry
  - understanding the repo layout or distribution model
  - packaging a skill as a .zip/.skill for upload to claude.ai
---

# Architecture: agent-stuff

This repo solves one problem: agent workflows — skills (CLI usage, references, review
checklists), standalone scripts, and hooks — get hand-copied between projects and drift.
The fix is a single canonical repository plus cheap distribution into each agent.

It is a superset of the earlier `agent-skills` repo. The skills half is adapted from the
OpenClaw `agent-skills` layout, with three changes for a **public, personal** collection,
then extended with two more kinds of content (scripts, hooks):

1. **Dual distribution** — a Claude Code **plugin marketplace** *and* a `uv` installer,
   both reading the same files (see "Distribution model").
2. **Categorized by domain**, where **each domain is its own plugin** (see "Domain =
   plugin").
3. **Public hygiene** — MIT licensed; no secrets, PHI, or internal hostnames.

## Three ideas

1. **Single source of truth.** Every skill has one canonical home: a shared
   domain plugin or a harness-specific skill directory, never both.
2. **Cheap distribution.** Skills install into a target the agent reads from — via the
   plugin system, or a small installer that symlinks (dev) or copies (portable).
3. **Thin contract + enforcement gate.** Every skill follows a minimal frontmatter
   contract, checked by a validator that runs in CI on every change.

## Two namespaces

```
content (the product)                     machinery (ships + checks content)
─────────────────────                     ─────────────────────────────────
plugins/  →  skills + subagents, each      bin/    →  installer, validator,
             domain a plugin                          + targets.toml (agent registry)
harnesses/ → runtime-specific skills
scripts/  →  standalone agent CLIs         tests/  →  installer + hook + packager
hooks/    →  SessionStart hooks (Claude               test suites
             Code + Codex)
```

The split is the same idea the old repo had (`plugins/` vs `scripts/`), widened: there
are now **four content types** the agent consumes, and the machinery moved to `bin/` so
the word `scripts/` can mean "things the agent runs" — matching how steipete's
`agent-scripts` is organized.

A folder under `plugins/<domain>/skills/` or `harnesses/<harness>/skills/` is a
skill **iff it contains `SKILL.md`**. The installer and validator glob
`*/skills/*/SKILL.md` in both trees under the selected root. No separate skill
registry, no manifest to keep in sync (beyond the marketplace listing of domains).
The same "filesystem is the index" rule holds for the other types: a **file** under
`plugins/<domain>/agents/` ending in `.md` or `.toml` is a subagent; a folder under `scripts/` is
a tool; a folder under `hooks/` is a hook; each carries its contract (`README.md`,
`hook.toml`, frontmatter), enforced by the validator.

## Scripts and hooks

- **`scripts/<tool>/`** — a standalone CLI an agent runs *inside whatever repo it is
  working in* (not this one). The seed is `docs-index`, a Python+`uv` port of steipete's
  `docs-list.ts`: it reads a project's `docs/` frontmatter and prints a compact
  "read-before-coding" map. Each tool is self-contained (PEP 723 `uv run --script`) with a
  `README.md`.
- **`hooks/<hook>/`** — a `SessionStart` event hook (Claude Code **and** Codex, which share
  the same wire format) described by an agent-neutral `hook.toml`. `docs-index-inject` runs
  the `docs-index` logic and injects the map as `additionalContext` — the deterministic tool
  stays the core, the hook is thin wiring that reuses its paired script. It is **registered
  once** (user-level settings) but **opt-in per project**: it only fires where a
  `[docs-index]` section is declared in the project's user-level lightbridge config —
  `~/.lightbridge/projects/<key>/config.toml`, resolved by `scripts/lightbridge`; nothing
  lives inside the repo — so a single global registration is safe across repos with no docs
  or a website `docs/`. `uv run bin/install.py --hooks` *renders* `hook.toml` into each agent's
  registration block (Claude `settings.json`; Codex `hooks.json` / inline `config.toml`, which
  also needs a one-time `/hooks` trust) with paths resolved — it only prints, never edits.

## Subagents (`plugins/<domain>/agents/<name>.md|toml`)

A Markdown subagent is a Claude Code custom-agent definition: YAML frontmatter (`name`,
`description`, optional `model`, `color`, …) over a Markdown body that becomes the
agent's system prompt. Unlike a skill it is a **single file, not a folder** — mirroring
Claude Code's own convention (`~/.claude/agents/*.md`, plugin `agents/*.md`).

Three decisions shape the type:

1. **Native formats, selected by data.** Codex agents use TOML with `name`,
   `description`, and `developer_instructions`, plus optional model and reasoning
   settings. Files are authored natively and installed unchanged. Targets declare
   an `agents` directory and `agent_format` (`claude` by default, or `codex`).
   No directory means no subagents; a format mismatch is skipped. See
   [the native-agent decision](installer/adr/0001-native-agent-formats.md).
2. **Two channels, one asymmetry.** The plugin marketplace discovers `agents/*.md`
   automatically but namespaces the identity (`productivity:mech`, invoked as
   `@agent-productivity:mech`) and **silently ignores** `hooks`, `mcpServers`, and
   `permissionMode` (the validator warns when a subagent uses them). The `uv` installer
   symlinks the file into `~/.claude/agents/`, keeping the bare name (`@agent-mech`).
   Don't consume the same subagent through both channels on one machine — you'd
   register it twice under two names.
3. **Not packageable.** claude.ai takes skill uploads only; subagents have no upload
   channel, so `bin/package.py` deliberately ignores them.

The contract (enforced by `bin/validate.py`): `name` == filename stem; non-empty
`description` (it is Claude Code's auto-delegation router — an opt-in-only agent must
say so *in the description*); `model`, if pinned, is a known alias (`opus`, `sonnet`,
`haiku`, `fable`, `inherit`) or a `claude-*` id; no name collision with Claude Code
built-ins (`Explore`, `Plan`, `general-purpose`, …) or across domains (the installer
flattens all subagents into one directory); no `<domain>/<name>` clash with a skill
(skills and subagents share the installer's address space).

A subagent must earn its keep through what a skill cannot do — context isolation, tool
restriction, model/effort override, parallelism — never through persona text. The body
is written like a contract: input expectations, execution rules, output format.

Codex names share the same uniqueness and skill-collision rules. The validator
checks native required fields and reasoning levels, and rejects parent-owned
settings that cannot take effect in custom agents: sandbox, approval policy,
provider, and MCP servers. Model availability is verified at runtime. Review-only
behavior is an instruction; the parent still owns permissions. Fresh history is
selected at dispatch. Native definitions use a version comment.

Codex's role loader rejects symlinked definitions, verified with CLI 0.163.0.
Its target therefore sets `agent_mode = "copy"`, overriding auto mode for agents
only. Skills retain normal auto mode. Explicit `--mode` still wins. Native copies
need `--force` to refresh; `--check` detects content drift as `stale`.

## Domain = plugin

This is the key decision that lets one tree serve three consumers without duplication.

Claude Code discovers a plugin's skills under `<plugin-root>/skills/<name>/SKILL.md`. By
rooting each domain plugin at `plugins/<domain>/`, the skill path becomes
`plugins/<domain>/skills/<name>/SKILL.md` — which is *also* a clean, browse-able
"categorized by domain" tree, and *also* what the `uv` installer globs.

```
plugins/coding/
  .claude-plugin/plugin.json        ← makes "coding" an installable plugin
  skills/example-skill/SKILL.md
```

Adding a domain = a new `plugins/<domain>/.claude-plugin/plugin.json` + an entry in
`.claude-plugin/marketplace.json`. Adding a skill = a new `SKILL.md` under that domain.

## The contract

`SKILL.md` opens with YAML frontmatter:

| Field         | Required | Purpose                                                |
| ------------- | -------- | ------------------------------------------------------ |
| `name`        | yes      | Stable identifier; **must equal the folder name** (kebab-case). |
| `description` | yes      | Router trigger — when should the agent load this skill? |
| `metadata`    | no       | Free-form map; `version: "YYYY-MM-DD"` recommended.    |

Claude Code itself only requires `description`. [The validator](../bin/validate.py)
also enforces `name == folder` so the marketplace and installer agree on identity.
[The editing guide](../AGENTS.md) covers the rules that require judgment.

### Workflow recommendations

[Workflow map](../plugins/experiment/skills/workflow-map/SKILL.md) records
decisions between workflows. When a change affects a choice, update the
relevant guide. Keep procedures in their owning skills. The map checks the
current installation at lookup time because profiles, plugins and project
skills vary.

Link each guide from the entry point as `[Label](references/name.md)` and
from another guide as `[Label](name.md)`. In the guides, reserve single-line
backtick spans for skill keys in this content tree, such as `coding/pr`.
Describe native actions and optional providers in plain prose.

From the repo root, `uv run bin/validate.py` checks for missing or unlinked
guides and resolves each key against the installer's catalog for the selected
root. The [behavioral review cases](workflow-map/progress/v1.md) cover
choices that a name check cannot judge.

## Distribution model

```
CANONICAL (this repo)                          CONSUMERS
─────────────────────                          ─────────
plugins/coding/skills/example-skill/
        │
        ├─ plugin marketplace ───────────────► /plugin install coding@lightbridge-skills
        ├─ symlink (uv installer, macOS/Linux) ─► <agent>/skills/example-skill  (live edits)
        └─ copy    (uv installer, Windows)      ─► <agent>/skills/example-skill  (static snapshot)
```

- **Plugin marketplace** — `.claude-plugin/marketplace.json` lists each domain plugin.
  Users add the marketplace once, then install/disable per domain (Claude Code only).
- **Symlink** — live: editing the canonical skill is instantly visible. Default on
  macOS/Linux. Zero drift.
- **Copy** — static snapshot. Default on Windows (symlinks need admin/Developer Mode) and
  good for portable/locked-down setups. Re-run the installer to refresh.

`bin/install.py` resolves `--mode auto` to symlink/copy by OS, and guards `--force`
with a real-path check so it can never delete the canonical source.

### Multi-agent targets (the registry)

Which agents the installer can target is **data, not code**: `bin/targets.toml` maps an
agent name to the directory it reads skills from. Each entry becomes a `--<name>` flag;
several can be combined in one run. `--all` and unqualified `--check` detect agents
by the presence of the skills directory's parent. `explicit_only = true` disables
that detection and the default fallback: the matching flag is required even when
the directory exists. Adding an agent is one TOML block, no Python change.

```toml
[claude]  skills = "~/.claude/skills"   agents = "~/.claude/agents"
[codex]   skills = "~/.codex/skills"    agents = "~/.codex/agents"  harness = "codex"  agent_format = "codex"  agent_mode = "copy"
[pi]      skills = "~/.pi/agent/skills"
[pi-roam] skills = "~/.config/pi/skills"  harness = "pi-roam"
[dsh]     skills = "~/.dsh/skills"
[toro]    skills = "~/.openclaw/workspace-toro/skills"  harness = "openclaw"
[darwin]  skills = "~/.openclaw/workspace/skills"  harness = "openclaw"  explicit_only = true
[agents]  skills = "~/.agents/skills"   # shared cross-agent convention
```

The optional `harness` is a kebab-case runtime identifier, not a target alias
or a profile. Several targets can share one runtime. The installer's
`SkillCatalog` keeps shared and harness keys distinct:

- Shared skills use `<domain>/<name>`, e.g. `coding/subagent-routing`. They
  are selected by the target's shared profile.
- Runtime-specific skills use `harnesses/<harness>/<name>`, e.g.
  `harnesses/openclaw/subagent-dispatch`. Add **all and only** those matching
  the target's own `harness` after resolving its profile. Neither a default
  profile nor `like` confers a harness. A root with no matching folder adds
  nothing. Harnesses need no plugin manifest or marketplace entry.
- Both use the same YAML and Markdown checks. A bare skill name must be unique
  in every registry that can receive it (also on case-insensitive filesystems):
  among the shared skills, within one harness, and between a harness and the
  shared skills. Two harnesses may each carry a skill of the same name, because
  a target has at most one harness
  ([ADR 0002](installer/adr/0002-skill-names-per-registry.md)). Such a name
  needs its qualified key on the command line. Harness-only names cannot shadow
  native agents. The installer rejects collisions before writes.
- Explicit bare or qualified names can narrow the set but cannot bypass scope.
  A harness skill with no compatible selected target is an error; in a mixed
  run, only compatible targets receive it. `--domain` names a plugin, never
  a harness. An anonymous `--target` has no harness, regardless of its path.

The optional `agents` key opts a target into native agent files. `agent_format`
selects `.md` for `claude` or `.toml` for `codex`; omitting it preserves existing
Claude delivery. Targets without `agents` skip subagents with a notice. A custom
`--target` directory exports shared plugin content flat, including either native
format; this does not imply runtime discovery.

DSH receives the Codex skill selection through `like = "codex"`. It has no
`agents` key: native subagent formats and hooks need their own supported adapter.
Its user prompt is separately rendered by `agent-instruction` to `dist/dsh.md`
and installed as `~/.dsh/AGENTS.md`. A fresh DSH session must verify linked prompt
and skill discovery; the installer checks delivery only.

Pi Roam (`pi-roam`) and the Pi CLI (`pi`) are separate harnesses with separate
directories. Pi Roam looks for user skills in `~/.config/pi/skills`, then in
`~/.agents/skills`, and keeps the first skill of a given name. Its target therefore
carries the full Codex selection and does not rely on the shared `agents` target,
which excludes `coding/*`. It declares `harness = "pi-roam"` and so receives the
skills under `harnesses/pi-roam/`. It has no `agents` key: Pi Roam starts subagents from a
task and reads no definition files. Hooks need a Pi Roam plugin; none exists here.
For an island (`bin/island_path.py`), use the `agents` harness: in a project Pi Roam
reads `.agents/skills` and `.pi/skills`, not `.config/pi/skills`. These loading rules
were read from the Pi Roam prompt plugin on 2026-12-25.

The `agents` entry is the emerging `~/.agents/skills` convention several tools read — one
install there can serve more than one agent. A skill is a plain `SKILL.md`, so placement is
format-agnostic: as each agent's skill support matures, the files are already where it looks.

The `toro` target is an agent-specific OpenClaw workspace, not a global OpenClaw
library. Its profile inherits `codex`, while the shared `agents` target keeps its
non-coding selection. It has no `agents` key: Claude custom-agent definitions are
not OpenClaw agent definitions.

Darwin also inherits `codex` for skills only. Its default OpenClaw path is not
agent-specific, so automated fleet installs must not infer ownership. Use
`--darwin` for installation and `--darwin --check` for audit. The workspace reads
its engineering instructions from a separate render; this installer never writes
the workspace entrypoint or changes OpenClaw configuration.

OpenClaw installation and runtime discovery are separate checks. Workspace links
outside the skill root require narrow absolute paths in
`skills.load.allowSymlinkTargets`: trust only the selected source directories
under `<root>/plugins/` and `<root>/harnesses/openclaw/skills/`. Adding a harness
does not justify trusting `<root>/`, all harnesses, or a home directory.
Do not use global `extraDirs` to bypass a
target's selection. An OpenClaw agent allowlist can still hide installed skills.
Removing that allowlist inherits the configured default (unrestricted when absent),
including other eligible shared and bundled skills. Audit both installed links and
runtime discovery after setup.

### Profiles and reconcile (`profiles.toml`)

*Which shared skills* each target receives is data too: an optional `profiles.toml` at the
**content-tree root** (beside `plugins/`, so a `--root` tree carries its own and private
skill names never land in the public repo). One block per target name from
`targets.toml`; patterns are `<domain>/<name>` globs.

```toml
[claude]                      # no block, or no file → everything (the old behavior)
[codex]   like = "claude"     # copies a block; cannot mix with include/exclude
[agents]  exclude = ["coding/*", "lightbridge/*"]   # exclude beats include (default ["*"])
```

The installer and the validator share one loader (`load_profiles` in `install.py`):
unknown targets, mixed `like`, cycles, and **dead patterns** (matching no shared skill) are
errors in both, so the file cannot rot. Explicit skill names on the command line bypass
the profile with a notice; `--domain` stays within it. Subagents are not profiled.

With a profile the installer becomes a **reconciler**, bounded by *ownership*: an entry
is this tree's iff it is a symlink whose real path is under `<root>/plugins/`
or `<root>/harnesses/` (including skills from a previous harness; dangling
links included — a renamed skill still resolves lexically), or, in copy mode, a real
entry named in this tree's catalog whose YAML or TOML `name` matches (the one spot that
rests on the no-collision convention rather than a path; a copied skill from a
previous harness that shares its name with the new harness's skill is therefore not
reported, and `--force` replaces it). Everything else — vendored
links, other trees, adopted copies, harness dirs like `.system` — is foreign and
ignored by pruning. Audit reports a foreign entry only if it occupies a wanted name.
Even `--force` skips a foreign symlink on a wanted name. A named or domain install
narrows installation, not the set protected from pruning: the rest of the profile,
matching harness skills and compatible native agents remain wanted.

| verb | does | writes |
|---|---|---|
| `--all` / `--<agent>` | link `wanted − present` (`--force` relinks) | yes |
| `--prune` | remove `owned − wanted` | yes, explicit only |
| `--check` | per target: `missing` · `stray` (owned, unwanted) · `broken` (owned, dangling) · `foreign` (wanted name taken by a non-owned entry) · `stale` (wrong link destination or changed Codex agent copy); exit 0 clean / 1 diverged | no |
| `--list` | catalog plus a skill × target matrix | no |

Symlink ownership is relative to the selected `--root`, not the checkout holding
the installer. Fleet nodes run `install.py --all --force --prune` and verify with
`--check`. Both skip explicit-only targets unless their flags are supplied.

### Packaging for upload (`bin/package.py`)

The claude.ai web app is a fourth consumer, but it takes a skill as an **uploaded file**,
not an installed folder — and one skill at a time. `bin/package.py` discovers only
`plugins/*/skills/*/SKILL.md` (no harnesses) and zips one archive per shared skill
into `dist/` (gitignored build output), keyed by the skill's bare name:

```
dist/dcmtk.zip
└── dcmtk/                # single top-level folder == skill name
    ├── SKILL.md
    └── references/...
```

- Archives are **byte-reproducible** — entries are sorted and stamped with a fixed 1980 ZIP
  epoch, so re-running yields identical bytes (clean diffs, cacheable CI).
- A **`.skill`** file is byte-identical to the `.zip` (`--skill`); `--versioned` names
  archives by frontmatter `version`. `--domain <domain>` packages one plugin domain.
- All-in-one bundling is intentionally omitted — the upload dialog takes a single skill.

`just package` validates before packaging, so a broken frontmatter contract fails fast
rather than shipping.

## Why Python / uv

The tools are small (glob + symlink/copy, frontmatter parsing, a docs walk), and `uv` gives
one cross-platform install with PEP 723 inline dependencies (`# /// script`) — `uv run`
fetches PyYAML / reads `tomllib` (stdlib ≥3.11) on demand, no virtualenv to manage.
Identical behavior on macOS, Windows, and Linux. Standalone `scripts/` and `hooks/` use the
same `uv run --script` convention, so everything in the repo runs the same way.

## CI gate

`.github/workflows/validate.yml` runs on every PR and push to `main`:

1. `uv run bin/validate.py` — skill frontmatter + manifests + scripts/hooks contracts.
2. `uv run tests/test_install.py` — installer guard + multi-agent tests.
3. `uv run tests/test_hooks.py` — hook opt-in gating tests.
4. `py_compile` — syntax check of all Python under `bin/`, `scripts/`, `hooks/`, `tests/`.

## Future enhancements

- Auto-generate the README "Skills" table from frontmatter.
- Cut git tags once skills stabilize; populate `metadata.version` consistently.
- Per-skill plugins (finer-grained install) if any single skill outgrows its domain.
