# agent-stuff

[![61% Vibe_Coded](https://img.shields.io/badge/61%25-Vibe_Coded-ff69b4?style=for-the-badge&logo=claude&logoColor=white)](https://github.com/ai-ecoverse/vibe-coded-badge-action)

Reusable building blocks for AI coding agents — **skills**, standalone **scripts**, and
**hooks** — written once and shared everywhere.

Works with [Claude Code](https://docs.claude.com/en/docs/claude-code),
[Codex](https://developers.openai.com/codex/), [Pi](https://github.com/), Pi Roam, DeepSeek Harness, and any
agent that reads skills from a directory. A skill is a plain `SKILL.md`; the installer projects
the same source files into whichever agents you use.

```
plugins/   shared skills, grouped by domain (each domain = a Claude Code plugin)
harnesses/ runtime-specific skills for matching installer targets only
scripts/   standalone CLIs an agent runs inside the repo it's working in
hooks/     Claude Code event hooks
bin/       machinery: installer, validator, tests, and the agent-target registry
```

## Choose a workflow

Ask [workflow-map](plugins/experiment/skills/workflow-map/SKILL.md) when two
skills seem to fit or the next step is unclear.

> Which workflow fits a staged change I want reviewed but left uncommitted?
> What changes if I want a draft PR later?

The map checks which skills are available, explains when to switch and
suggests a prompt. It leaves execution to the person asking. Installing
the map alone adds only the map and its guides.

## Install skills

Requires [`uv`](https://docs.astral.sh/uv/):

```sh
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

```sh
git clone https://github.com/Lightbridge-KS/agent-stuff.git
cd agent-stuff

uv run bin/install.py --list            # skills, detected agents, and who gets what
uv run bin/install.py --all --dry-run   # preview, no writes
uv run bin/install.py --all             # install auto-detected targets only
uv run bin/install.py --check           # read-only audit; exit 1 when a registry diverges
```

Target specific agents (combine freely), or any directory:

```sh
uv run bin/install.py --claude                 # ~/.claude/skills      (Claude Code)
uv run bin/install.py --codex                  # ~/.codex/skills       (Codex)
uv run bin/install.py --pi                      # ~/.pi/agent/skills    (Pi)
uv run bin/install.py --pi-roam                 # ~/.config/pi/skills  (Pi Roam)
uv run bin/install.py --dsh                     # ~/.dsh/skills         (DeepSeek Harness)
uv run bin/install.py --agents                  # ~/.agents/skills      (shared convention)
uv run bin/install.py --toro                    # Toro's OpenClaw workspace skills
uv run bin/install.py --darwin --dry-run        # preview the opt-in default OpenClaw workspace
uv run bin/install.py --darwin                  # Darwin only, never inferred from its path
uv run bin/install.py --darwin --check          # audit this opt-in target
uv run bin/install.py --claude --codex --pi    # several at once
uv run bin/install.py --target ~/some/dir      # a custom directory

uv run bin/install.py --claude coding/c4-architect   # one skill
uv run bin/install.py --codex experiment/workflow-map
uv run bin/install.py --claude --domain radiology    # a whole domain
```

**Shared skills** follow [profiles.toml](profiles.toml): one block per target with
`include` / `exclude` globs over `<domain>/<name>`, or `like = "<target>"`.
No block means all shared skills. Explicit names can bypass that profile.

**Harness-only skills** are added when a target declares a matching `harness`
in [bin/targets.toml](bin/targets.toml). Neither profile inheritance nor an
explicit name grants a harness. `--domain` selects plugin content only;
`--target DIR` never receives harness-only skills. These skills are not
marketplace plugins or standalone upload packages. Two harnesses can each carry a
skill of the same name, such as `subagent-dispatch`. Name such a skill on the
command line by its key, for example `harnesses/pi-roam/subagent-dispatch`.

Preview reconciliation with `--all --force --prune --dry-run`. Pruning removes
unwanted links into this checkout's `plugins/` and `harnesses/`, including broken
links, and copies identified by catalog name and matching metadata.

`--mode` defaults to `auto`: **symlink** on macOS/Linux (edits in this checkout are live),
**copy** on Windows. Override with `--mode symlink|copy`. `--force` refreshes an
installed skill but skips links outside this checkout's two source trees.

**Agents are configured in [`bin/targets.toml`](bin/targets.toml)** — one block per agent.
Add a new agent there and its `--<name>` flag appears automatically; no code change.

Codex receives [subagent-routing](plugins/coding/skills/subagent-routing/SKILL.md)
and its own [subagent-dispatch](harnesses/codex/skills/subagent-dispatch/SKILL.md).
Explore traces one repository question. Verify challenges one claim and allows
the same provider by default. Both request fresh context and inherit the parent's
permissions. Use [change-review](plugins/coding/skills/change-review/SKILL.md)
for formal reviews.

For a first install of just the pair, run this command from the repository root.

```sh
uv run bin/install.py --codex coding/subagent-routing harnesses/codex/subagent-dispatch
```

When upgrading copies from this repository, add `--mode copy --force` to
that command to replace both skill directories. A plain install skips existing
copies and `--check` cannot detect outdated skill contents. Symlinks to this
checkout pick up changes directly. Check [runtime support](docs/subagent-delegation/progress/codex.md)
in a new session.

DSH inherits the Codex shared profile. Its target supplies skills only; native
subagents and hook registration require separate harness support. The instruction
repository renders its prompt independently as `dist/dsh.md`. Installation and
`--check` verify filesystem delivery; confirm prompt and skill loading in a fresh
DSH session before claiming runtime acceptance.

Pi Roam is a separate target from the Pi CLI: `--pi-roam` writes to
`~/.config/pi/skills` and inherits the Codex shared profile. Pi Roam also reads
`~/.agents/skills`; when both hold a skill with the same name, it uses the
`~/.config/pi/skills` one. The target supplies skills only. It declares
`harness = "pi-roam"`, so it also receives
[subagent-dispatch](harnesses/pi-roam/skills/subagent-dispatch/SKILL.md) for Pi Roam:
read-only Explore and Verify subagents, routed by
[subagent-routing](plugins/coding/skills/subagent-routing/SKILL.md). It also receives
[plan-mode](harnesses/pi-roam/skills/plan-mode/SKILL.md) for Pi Roam, which shows
the plan as a document and asks for the decision on a question card. The hooks below have no
Pi Roam registration. Its user instructions come from `~/.config/pi/AGENTS.md`,
which this installer does not write.

### OpenClaw workspaces

Darwin and Toro inherit Codex's shared profile, including
[subagent-routing](plugins/coding/skills/subagent-routing/SKILL.md).
Both also declare `harness = "openclaw"`, so they receive
[subagent-dispatch](harnesses/openclaw/skills/subagent-dispatch/SKILL.md) and
[plan-mode](harnesses/openclaw/skills/plan-mode/SKILL.md).
Codex does not receive either OpenClaw skill. The shared `agents` target excludes
`coding/*` and has no harness.

Darwin uses the default OpenClaw workspace (`~/.openclaw/workspace/skills`), a
path that can belong to a different agent on other machines. Only select `--darwin`
in the intended personal account. `explicit_only = true` excludes it from `--all`,
implicit `--check`, and default installs, even when the workspace exists. Re-run
`--darwin` for new skills; edits to existing symlinked skills are live. No native
subagent files are installed.

OpenClaw must trust the real destinations of workspace symlinks. In
`skills.load.allowSymlinkTargets`, allow only the needed absolute source paths
(for example, the checkout's `plugins/` and `harnesses/openclaw/skills/`, or
individual skill directories). Do not trust the entire checkout or add a
global search directory. The installer does not change OpenClaw configuration.
Agent skill allowlists can still limit visibility. For Darwin, verify
`openclaw skills check --agent main` and check discovery in a fresh session;
`--check` confirms filesystem delivery only. See
[the target architecture](docs/architecture.md#multi-agent-targets-the-registry).

For a plan before implementation, ask OpenClaw or Pi Roam to **plan first and
wait for approval**. [Plan-store](scripts/plan-store/README.md#harness-drafts) saves private
drafts across sessions and linked worktrees. The skill needs the source checkout
and permission to run the helper and write draft state; it does not change session
permissions. Claude Code and Codex keep their native planning workflows.

### Native subagents

Claude agents use `plugins/<domain>/agents/<name>.md`; Codex agents use native
`.toml` files in the same directory. `bin/targets.toml` selects the format per
target. Definitions are installed unchanged, and targets without an `agents`
directory receive no subagents.

```sh
uv run bin/install.py --claude --codex coding/change-review \
  coding/change-reviewer coding/change-reviewer-codex coding/change-reviewer-codex-docs \
  coding/reproducible-codebase coding/write-for-the-clone
```

Codex agent definitions are copied because its role loader rejects symlinks.
Skills retain their normal mode. Reinstall agent definitions with `--force` after
changes; `--check` reports stale native copies.

The reviewer (`change-reviewer`, or `change-reviewer-codex` on Codex) inspects a
candidate change with fresh context and reports findings to the main agent, which
owns fixes and delivery. The
[`change-review`](plugins/coding/skills/change-review/SKILL.md) skill holds the
protocol; the `pr` skill runs it before each commit of durable work. Codex uses
`change-reviewer-codex-docs` for documentation-only changes because native role
model and effort pins take precedence over spawn overrides. Pi Roam has no agent
definitions; there the skill starts a fresh subagent from its own
[reviewer file](plugins/coding/skills/change-review/references/pi-roam-reviewer.md).
On Pi Roam and OpenClaw the skill asks for a reviewer on another model provider
that may receive the material. When none can serve a reviewer, OpenClaw pauses,
and Pi Roam runs that reviewer on the parent's model and reports which reviewers
ran without a second provider. Each harness's reviewer file holds the exact rules.

### Claude Code plugin marketplace (Claude Code only)

```text
/plugin marketplace add Lightbridge-KS/agent-stuff
/plugin install coding@lightbridge-skills
/plugin install radiology@lightbridge-skills
/plugin install lightbridge@lightbridge-skills
/plugin install productivity@lightbridge-skills
/plugin install research@lightbridge-skills
```

`/plugin marketplace update lightbridge-skills` refreshes the catalog later.

## Scripts

Standalone CLIs an agent runs inside the project it's working in. Each is a self-contained
`uv run --script` with its own README.

- **[`scripts/docs-index`](scripts/docs-index)** — print a compact, read-before-coding
  index of a repo's `docs/` from each file's frontmatter (`summary` / `read_when`). A
  Python+`uv` port of Peter Steinberger's `docs-list.ts`.
- **[`scripts/lightbridge`](scripts/lightbridge)** — the canonical resolver and CLI for
  user-level `.lightbridge` project config (`~/.lightbridge/projects/<key>/config.toml`).
  Every other script and hook here reads its opt-in state through this one. Also home to
  `lb graph` (cross-repo graph), `lb key` (personal LLM API keys) and `lb fleet`
  (hub-and-spoke sync of the agent repos to node devices).
- **[`scripts/handoff`](scripts/handoff)** — handoff storage for a repo: a pulled journal
  and a pushed inbox, so one session (or a sibling repo) can leave the next one a note.
- **[`scripts/plan-store`](scripts/plan-store)** — recoverable OpenClaw and Pi Roam drafts,
  and opt-in history for approved plans. Each plan records the harness that wrote it.
- **[`scripts/repo-links`](scripts/repo-links)** — resolve a repo's declared cross-repo
  links to verified local paths, so personal paths never get committed.
- **[`scripts/skill-vendor`](scripts/skill-vendor)** — keep vendored agent skills in
  sync with their installed binaries: pin worktrees to release tags (or attested refs),
  serve them into `~/.claude/skills/` and `~/.codex/skills/` as symlinks, and report skew.

## Hooks

Event hooks for **Claude Code and Codex** — `SessionStart` for the context injectors,
`PreToolUse`/`PostToolUse(ExitPlanMode)` for the plan pair. Each is described by an
agent-neutral [`hook.toml`](hooks/docs-index-inject/hook.toml); the installer renders it into
every agent's registration form (Claude `settings.json`, Codex `hooks.json` / `config.toml`)
with paths resolved. It only prints — it never edits settings:

```sh
uv run bin/install.py --hooks
```

- **[`hooks/docs-index-inject`](hooks/docs-index-inject)** — a `SessionStart` hook that
  injects the project's docs index into context automatically, pairing with `docs-index`.
  **Registered once** (user settings) but **opt-in per project**: it only fires where a
  `[docs-index]` section is declared in the project's user-level lightbridge config
  (`~/.lightbridge/projects/<key>/config.toml`), so repos with no docs —
  or a website `docs/` — are untouched. (Codex additionally requires trusting the hook via
  `/hooks`.)
- **[`hooks/repo-links-inject`](hooks/repo-links-inject)** — a `SessionStart` hook that
  injects the repo's resolved cross-repo links, pairing with `repo-links`. Dead links
  surface as warnings; no registry on the machine means silence.
- **[`hooks/handoff-inject`](hooks/handoff-inject)** — a `SessionStart` hook that announces
  the handoffs pushed at this repo, pairing with `handoff`, so an agent learns a sibling
  repo changed something it depends on *before* touching code.
- **[`hooks/plan-capture`](hooks/plan-capture)** — `PostToolUse(ExitPlanMode)`; files the
  **approved** plan into the project's plan store instead of Claude Code's flat
  `~/.claude/plans/`. Pairs with `plan-store`.
- **[`hooks/plan-gate`](hooks/plan-gate)** — `PreToolUse(ExitPlanMode)`; **opt-in**
  auto-approve for the plan dialog. Silent unless `[plans].auto_approve = true`.
- **[`hooks/fleet-inject`](hooks/fleet-inject)** — a `SessionStart` hook that names the
  fleet nodes lagging this repo's `origin/main` (receipts vs local refs — no network), so
  the agent can offer `lb fleet sync`. Hub only; opt-in per repo via `[fleet]`.

All six are registered once in user settings and fail open and quiet when they have
nothing to contribute. Four gate on a lightbridge config section (`[docs-index]`,
`[plans]`, `[fleet]`); `repo-links-inject` gates on the presence of `~/.lightbridge/graph.toml`
and `handoff-inject` needs no section — it stays silent until a handoff is actually pushed
at the repo.

## Develop

```sh
uv run bin/validate.py        # SKILL.md + manifests + scripts/hooks contracts
just test                     # every hermetic Python suite in tests/
```

Editing guide and contracts: [`CLAUDE.md`](CLAUDE.md) (a.k.a. `AGENTS.md`). Design
rationale: [`docs/architecture.md`](docs/architecture.md). CI runs the validator and tests
on every PR.

## License

[MIT](LICENSE) © Kittipos S. ([Lightbridge-KS](https://github.com/Lightbridge-KS))
