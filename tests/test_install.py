#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Behavioral tests for bin/install.py guards and multi-agent targets.

Only the read-only profile matrix test uses the real catalog. Installation tests
drive install.py in a throwaway repo with targets pointing at temp directories.

    uv run tests/test_install.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "bin" / "install.py"
SKILL_MD = "---\nname: sample\ndescription: sample\n---\n"
AGENT_MD = "---\nname: sample-agent\ndescription: sample agent\n---\nBody.\n"
# A harmless default so the registry loads; tests needing real agents override it.
DEFAULT_TARGETS = '[claude]\nskills = "~/.claude/skills"\n'


def make_repo(base: Path, targets_toml: str = DEFAULT_TARGETS) -> Path:
    """Create a minimal repo with one skill at plugins/demo/skills/sample/SKILL.md."""
    repo = base / "repo"
    (repo / "bin").mkdir(parents=True)
    skill_dir = repo / "plugins" / "demo" / "skills" / "sample"
    skill_dir.mkdir(parents=True)
    (repo / "bin" / "install.py").write_bytes(SCRIPT.read_bytes())
    (repo / "bin" / "targets.toml").write_text(targets_toml)
    (skill_dir / "SKILL.md").write_text(SKILL_MD)
    return repo


def make_agent(repo: Path, domain: str = "demo", name: str = "sample-agent") -> Path:
    """Add a subagent file at plugins/<domain>/agents/<name>.md."""
    agents_dir = repo / "plugins" / domain / "agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    agent_md = agents_dir / f"{name}.md"
    agent_md.write_text(AGENT_MD)
    return agent_md


def make_hook(repo: Path, name: str = "sample-hook") -> Path:
    """Add a hooks/<name>/ with a hook.toml descriptor and its command file."""
    hook_dir = repo / "hooks" / name
    hook_dir.mkdir(parents=True)
    (hook_dir / "hook.py").write_text("#!/usr/bin/env python3\n")
    (hook_dir / "hook.toml").write_text(
        'event = "SessionStart"\n'
        'command = "hook.py"\n'
        'statusMessage = "Injecting docs index"\n'
    )
    return hook_dir


def section(text: str, start_marker: str, end_marker: str) -> str:
    """Return the slice of `text` between two markers (exclusive)."""
    body = text.split(start_marker, 1)[1]
    return body.split(end_marker, 1)[0]


def run_install(repo: Path, *args: str) -> subprocess.CompletedProcess:
    """Run the installer with its catalog rooted at the supplied repository."""
    return subprocess.run(
        [sys.executable, str(repo / "bin" / "install.py"), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class InstallTest(unittest.TestCase):
    def test_force_skips_target_that_is_source(self):
        with tempfile.TemporaryDirectory() as dir_:
            repo = make_repo(Path(dir_))
            source_parent = repo / "plugins" / "demo" / "skills"

            # Target dir IS the skills dir, so the "target" resolves to the source.
            result = run_install(
                repo,
                "--target",
                str(source_parent),
                "--force",
                "sample",
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("target is source, skipping", result.stderr)
            self.assertTrue((source_parent / "sample" / "SKILL.md").exists())

    def test_force_copy_replaces_existing_symlink(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            repo = make_repo(base)
            target = base / "target"
            target.mkdir()
            source = repo / "plugins" / "demo" / "skills" / "sample"
            os.symlink(source, target / "sample")

            result = run_install(
                repo,
                "--target",
                str(target),
                "--force",
                "--mode",
                "copy",
                "sample",
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("copy sample", result.stdout)
            self.assertFalse((target / "sample").is_symlink())
            self.assertTrue((target / "sample" / "SKILL.md").exists())
            self.assertTrue((source / "SKILL.md").exists())

    def test_multiple_agents_in_one_run(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            alpha = base / "alpha" / "skills"
            beta = base / "beta" / "skills"
            toml = f"[alpha]\nskills = {str(alpha)!r}\n[beta]\nskills = {str(beta)!r}\n"
            repo = make_repo(base, targets_toml=toml)

            result = run_install(repo, "--alpha", "--beta", "--mode", "copy")

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((alpha / "sample" / "SKILL.md").exists())
            self.assertTrue((beta / "sample" / "SKILL.md").exists())

    def test_all_installs_only_present_agents(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            present = base / "present" / "skills"
            absent = base / "absent" / "skills"
            # "present" agent: its parent dir exists, so it is detected.
            (base / "present").mkdir(parents=True)
            toml = (
                f"[present]\nskills = {str(present)!r}\n"
                f"[absent]\nskills = {str(absent)!r}\n"
            )
            repo = make_repo(base, targets_toml=toml)

            result = run_install(repo, "--all", "--mode", "copy")

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((present / "sample" / "SKILL.md").exists())
            self.assertFalse(absent.exists())

    def test_explicit_only_workspace_is_never_auto_selected(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            primary = base / "primary" / "skills"
            workspace = base / "workspace" / "skills"
            primary.parent.mkdir()
            workspace.parent.mkdir()
            repo = make_repo(
                base,
                f"[darwin]\nskills = {str(workspace)!r}\nexplicit_only = true\n"
                f"[primary]\nskills = {str(primary)!r}\n",
            )
            make_agent(repo)
            (repo / "profiles.toml").write_text('[darwin]\nlike = "primary"\n')
            for flags in [(), ("--all", "--force", "--prune"), ("--check",)]:
                result = run_install(repo, *flags, "--mode", "copy")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(workspace.exists())
            self.assertTrue((primary / "sample").is_dir())
            self.assertEqual(run_install(repo, "--darwin", "--check").returncode, 1)
            result = run_install(repo, "--darwin", "--mode", "copy")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual([p.name for p in workspace.iterdir()], ["sample"])
            self.assertEqual(run_install(repo, "--darwin", "--check").returncode, 0)
            # A later fleet reconcile must not prune an existing opt-in workspace.
            (repo / "profiles.toml").write_text("[darwin]\ninclude = []\n")
            result = run_install(repo, "--all", "--force", "--prune", "--mode", "copy")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((workspace / "sample" / "SKILL.md").is_file())

    def test_explicit_only_requires_boolean_and_cannot_be_default(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            toml = f"[claude]\nskills = {str(base / 'skills')!r}\n"
            repo = make_repo(base, toml + 'explicit_only = "false"\n')
            self.assertIn("must be a boolean", run_install(repo, "--list").stderr)
            (repo / "bin" / "targets.toml").write_text(toml + "explicit_only = true\n")
            self.assertNotEqual(run_install(repo).returncode, 0)
            self.assertFalse((base / "skills").exists())

    def test_hyphenated_agent_flag_targets_its_own_directory(self):
        # argparse stores `--pi-roam` as `pi_roam` by default; a lookup by target
        # name then misses it and falls back to Claude.
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            claude = base / "claude" / "skills"
            roam = base / "roam" / "skills"
            toml = (
                f"[claude]\nskills = {str(claude)!r}\n"
                f"[pi-roam]\nskills = {str(roam)!r}\n"
            )
            repo = make_repo(base, targets_toml=toml)

            result = run_install(repo, "--pi-roam", "--mode", "copy")

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((roam / "sample" / "SKILL.md").exists())
            self.assertFalse(claude.exists())

    def test_hooks_render_emits_claude_and_codex(self):
        with tempfile.TemporaryDirectory() as dir_:
            repo = make_repo(Path(dir_))
            hook_dir = make_hook(repo)

            result = run_install(repo, "--hooks")

            self.assertEqual(result.returncode, 0, result.stderr)
            out = result.stdout
            # The command path is resolved for this checkout's hook folder. It is
            # embedded in JSON, so compare against the JSON-encoded form — on Windows
            # the separators come back escaped (C:\\Users\\...), on POSIX unchanged.
            encoded = json.dumps(str((hook_dir / "hook.py").resolve()))[1:-1]
            self.assertIn(encoded, out)
            self.assertIn("SessionStart", out)
            # All three destinations are surfaced.
            self.assertIn("~/.claude/settings.json", out)
            self.assertIn("~/.codex/hooks.json", out)
            self.assertIn("~/.codex/config.toml", out)
            # The "pick one Codex form" + trust guidance is present.
            self.assertIn("EXACTLY ONE", out)
            self.assertIn("/hooks", out)

    def test_hooks_render_blocks_are_valid(self):
        with tempfile.TemporaryDirectory() as dir_:
            repo = make_repo(Path(dir_))
            # install.py resolves REPO_ROOT, so compare against the realpath.
            command = str((make_hook(repo) / "hook.py").resolve())

            out = run_install(repo, "--hooks").stdout

            claude = json.loads(
                section(out, "~/.claude/settings.json ---\n", "\n# ---")
            )
            codex = json.loads(section(out, "~/.codex/hooks.json ---\n", "\n# ---"))
            for block in (claude, codex):
                handler = block["hooks"]["SessionStart"][0]["hooks"][0]
                self.assertEqual(handler["type"], "command")
                self.assertEqual(handler["command"], command)
            # Codex shows statusMessage; the Claude block omits it.
            self.assertNotIn(
                "statusMessage", claude["hooks"]["SessionStart"][0]["hooks"][0]
            )
            self.assertIn(
                "statusMessage", codex["hooks"]["SessionStart"][0]["hooks"][0]
            )

    def test_subagents_install_alongside_skills(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            skills = base / "alpha" / "skills"
            agents = base / "alpha" / "agents"
            toml = f"[alpha]\nskills = {str(skills)!r}\nagents = {str(agents)!r}\n"
            repo = make_repo(base, targets_toml=toml)
            make_agent(repo)

            result = run_install(repo, "--alpha", "--mode", "copy")

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((skills / "sample" / "SKILL.md").exists())
            self.assertTrue((agents / "sample-agent.md").is_file())

    def test_subagent_symlinks_as_file(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            skills = base / "alpha" / "skills"
            agents = base / "alpha" / "agents"
            toml = f"[alpha]\nskills = {str(skills)!r}\nagents = {str(agents)!r}\n"
            repo = make_repo(base, targets_toml=toml)
            source = make_agent(repo)

            result = run_install(repo, "--alpha", "--mode", "symlink", "sample-agent")

            self.assertEqual(result.returncode, 0, result.stderr)
            link = agents / "sample-agent.md"
            self.assertTrue(link.is_symlink())
            self.assertEqual(os.path.realpath(link), str(source.resolve()))
            # Bare-name selection installed only the subagent, not the skill.
            self.assertFalse(skills.exists())

    def test_target_without_agents_key_skips_subagents(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            skills = base / "alpha" / "skills"
            toml = f"[alpha]\nskills = {str(skills)!r}\n"
            repo = make_repo(base, targets_toml=toml)
            make_agent(repo)

            result = run_install(repo, "--alpha", "--mode", "copy")

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("skipping subagent: demo/sample-agent", result.stderr)
            self.assertTrue((skills / "sample" / "SKILL.md").exists())
            self.assertFalse((base / "alpha" / "agents").exists())

    def test_target_rejects_agent_combo(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            toml = f"[alpha]\nskills = {str(base / 'a' / 'skills')!r}\n"
            repo = make_repo(base, targets_toml=toml)

            result = run_install(repo, "--target", str(base / "x"), "--alpha")

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("--target cannot be combined", result.stderr)

    def test_root_installs_from_foreign_content_tree(self):
        """The REAL installer serves a second content-only tree via --root."""
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            content = base / "private" / "plugins" / "demo" / "skills" / "sample"
            content.mkdir(parents=True)
            (content / "SKILL.md").write_text(SKILL_MD)
            dest = base / "dest"

            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--root",
                    str(base / "private"),
                    "--target",
                    str(dest),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((dest / "sample" / "SKILL.md").exists())

    def test_root_empty_tree_names_the_root(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            (base / "empty").mkdir()
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--root",
                    str(base / "empty"),
                    "--target",
                    str(base / "dest"),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn(str(base / "empty"), result.stderr)


def two_targets_toml(base: Path) -> tuple[str, Path, Path]:
    """A registry with two present targets: alpha and beta (parents created)."""
    alpha = base / "alpha" / "skills"
    beta = base / "beta" / "skills"
    (base / "alpha").mkdir(parents=True)
    (base / "beta").mkdir(parents=True)
    toml = f"[alpha]\nskills = {str(alpha)!r}\n[beta]\nskills = {str(beta)!r}\n"
    return toml, alpha, beta


def add_skill(repo: Path, domain: str, name: str) -> Path:
    skill_dir = repo / "plugins" / domain / "skills" / name
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(f"---\nname: {name}\ndescription: x\n---\n")
    return skill_dir


class ProfileTest(unittest.TestCase):
    """profiles.toml: per-target selection, ownership-bounded prune, read-only check."""

    def test_no_profile_installs_everything_everywhere(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            toml, alpha, beta = two_targets_toml(base)
            repo = make_repo(base, targets_toml=toml)

            result = run_install(repo, "--all", "--mode", "copy")

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((alpha / "sample" / "SKILL.md").exists())
            self.assertTrue((beta / "sample" / "SKILL.md").exists())

    def test_exclude_and_like(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            toml, alpha, beta = two_targets_toml(base)
            toml += f"[gamma]\nskills = {str(base / 'gamma' / 'skills')!r}\n"
            (base / "gamma").mkdir()
            repo = make_repo(base, targets_toml=toml)
            add_skill(repo, "other", "extra")
            (repo / "profiles.toml").write_text(
                '[beta]\nexclude = ["demo/*"]\n[gamma]\nlike = "beta"\n'
            )

            result = run_install(repo, "--all", "--mode", "copy")

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((alpha / "sample").exists())  # no block → everything
            self.assertTrue((alpha / "extra").exists())
            self.assertFalse((beta / "sample").exists())
            self.assertTrue((beta / "extra").exists())
            gamma = base / "gamma" / "skills"
            self.assertFalse((gamma / "sample").exists())  # copied from beta
            self.assertTrue((gamma / "extra").exists())

    def test_explicit_name_bypasses_profile_with_notice(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            toml, alpha, beta = two_targets_toml(base)
            repo = make_repo(base, targets_toml=toml)
            (repo / "profiles.toml").write_text('[beta]\nexclude = ["demo/sample"]\n')

            result = run_install(repo, "--beta", "--mode", "copy", "sample")

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((beta / "sample").exists())
            self.assertIn("outside the beta profile", result.stderr)

    def test_domain_stays_within_profile(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            toml, alpha, beta = two_targets_toml(base)
            repo = make_repo(base, targets_toml=toml)
            (repo / "profiles.toml").write_text('[beta]\nexclude = ["demo/sample"]\n')

            result = run_install(repo, "--beta", "--mode", "copy", "--domain", "demo")

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((beta / "sample").exists())
            self.assertIn("excluded by the beta profile", result.stderr)

    def test_bad_profile_fails_before_installing(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            toml, alpha, beta = two_targets_toml(base)
            repo = make_repo(base, targets_toml=toml)
            (repo / "profiles.toml").write_text('[nope]\ninclude = ["*"]\n')

            result = run_install(repo, "--all", "--mode", "copy")

            self.assertEqual(result.returncode, 1)
            self.assertIn("unknown target 'nope'", result.stderr)
            self.assertFalse(alpha.exists())

    def test_prune_removes_owned_only(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            toml, alpha, beta = two_targets_toml(base)
            repo = make_repo(base, targets_toml=toml)
            add_skill(repo, "other", "extra")
            alpha.mkdir(parents=True)
            # Owned but unwanted after the profile lands: a link into this tree.
            os.symlink(
                repo / "plugins" / "demo" / "skills" / "sample", alpha / "sample"
            )
            # Owned and dangling: a link into a skill this tree renamed away.
            os.symlink(repo / "plugins" / "demo" / "skills" / "gone", alpha / "gone")
            # Foreign: a link elsewhere, and a real adopted dir.
            elsewhere = base / "elsewhere" / "vendored"
            elsewhere.mkdir(parents=True)
            os.symlink(elsewhere, alpha / "vendored")
            (alpha / "adopted").mkdir()
            (alpha / "adopted" / "SKILL.md").write_text("---\nname: adopted\n---\n")
            (repo / "profiles.toml").write_text('[alpha]\nexclude = ["demo/*"]\n')

            dry = run_install(
                repo, "--alpha", "--mode", "symlink", "--prune", "--dry-run"
            )
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertIn("would prune", dry.stdout)
            self.assertTrue((alpha / "sample").is_symlink())  # dry-run touched nothing

            result = run_install(repo, "--alpha", "--mode", "symlink", "--prune")

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((alpha / "sample").is_symlink())
            self.assertFalse((alpha / "gone").is_symlink())
            self.assertTrue((alpha / "extra").is_symlink())
            self.assertTrue((alpha / "vendored").is_symlink())
            self.assertTrue((alpha / "adopted" / "SKILL.md").is_file())

    def test_prune_copy_mode_matches_catalog_and_frontmatter(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            toml, alpha, beta = two_targets_toml(base)
            repo = make_repo(base, targets_toml=toml)
            add_skill(repo, "other", "extra")
            alpha.mkdir(parents=True)
            # A stale copy of a catalog skill → owned; a same-named dir with a
            # different frontmatter name, and an unknown name → foreign.
            (alpha / "sample").mkdir()
            (alpha / "sample" / "SKILL.md").write_text("---\nname: sample\n---\n")
            (alpha / "extra").mkdir()
            (alpha / "extra" / "SKILL.md").write_text("---\nname: theirs\n---\n")
            (alpha / "unknown").mkdir()
            (alpha / "unknown" / "SKILL.md").write_text("---\nname: unknown\n---\n")
            (repo / "profiles.toml").write_text('[alpha]\nexclude = ["*"]\n')

            result = run_install(repo, "--alpha", "--mode", "copy", "--prune")

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((alpha / "sample").exists())
            self.assertTrue((alpha / "extra" / "SKILL.md").is_file())
            self.assertTrue((alpha / "unknown" / "SKILL.md").is_file())

    def test_check_reports_and_changes_nothing(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            toml, alpha, beta = two_targets_toml(base)
            repo = make_repo(base, targets_toml=toml)
            add_skill(repo, "other", "extra")
            (repo / "profiles.toml").write_text('[beta]\nexclude = ["other/*"]\n')
            alpha.mkdir(parents=True)
            beta.mkdir(parents=True)
            os.symlink(
                repo / "plugins" / "demo" / "skills" / "sample", alpha / "sample"
            )
            os.symlink(repo / "plugins" / "demo" / "skills" / "gone", alpha / "gone")
            (alpha / "extra").mkdir()  # foreign dir squatting on a wanted name
            os.symlink(repo / "plugins" / "other" / "skills" / "extra", beta / "extra")

            result = run_install(repo, "--check")

            self.assertEqual(result.returncode, 1)
            lines = {" ".join(line.split()) for line in result.stdout.splitlines()}
            self.assertIn("alpha stray gone", lines)
            self.assertIn("alpha foreign other/extra", lines)
            self.assertIn("beta missing demo/sample", lines)
            self.assertIn("beta stray extra", lines)
            self.assertNotIn("alpha missing demo/sample", lines)
            self.assertTrue((alpha / "gone").is_symlink())  # read-only
            self.assertTrue((beta / "extra").is_symlink())

            # --force replaces the squatter (as it always did); --prune drops the strays.
            converge = run_install(
                repo, "--all", "--mode", "symlink", "--force", "--prune"
            )
            self.assertEqual(converge.returncode, 0, converge.stderr)
            again = run_install(repo, "--check")
            self.assertEqual(again.returncode, 0, again.stdout + again.stderr)

    def test_check_rejects_write_flags(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            toml, alpha, beta = two_targets_toml(base)
            repo = make_repo(base, targets_toml=toml)

            result = run_install(repo, "--check", "--prune")

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("read-only", result.stderr)

    def test_list_prints_matrix(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            toml, alpha, beta = two_targets_toml(base)
            repo = make_repo(base, targets_toml=toml)
            (repo / "profiles.toml").write_text('[beta]\nexclude = ["demo/*"]\n')

            result = run_install(repo, "--list")

            self.assertEqual(result.returncode, 0, result.stderr)
            matrix = result.stdout.split("Profile matrix", 1)[1]
            row = next(line for line in matrix.splitlines() if "demo/sample" in line)
            self.assertEqual(row.split()[1:], ["x", "."])

    def test_root_reads_its_own_profile(self):
        with tempfile.TemporaryDirectory() as dir_:
            base = Path(dir_)
            toml, alpha, beta = two_targets_toml(base)
            repo = make_repo(base, targets_toml=toml)
            (repo / "profiles.toml").write_text(
                '[alpha]\nexclude = ["*"]\n'
            )  # not used
            private = base / "private"
            skill_dir = private / "plugins" / "secret" / "skills" / "hidden"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\nname: hidden\ndescription: h\n---\n"
            )
            (private / "profiles.toml").write_text('[beta]\nexclude = ["secret/*"]\n')

            result = run_install(
                repo, "--root", str(private), "--all", "--mode", "copy"
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((alpha / "hidden").exists())
            self.assertFalse((beta / "hidden").exists())


class CatalogTest(unittest.TestCase):
    def test_codex_dispatch_stays_with_codex(self):
        result = run_install(REPO_ROOT, "--list")
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = result.stdout.split("Profile matrix")[1].splitlines()
        targets = rows[1].split()[1:]
        selected = {}
        for line in rows[2:]:
            if "/subagent-" in line:
                key, *marks = line.split()
                selected[key] = {
                    name
                    for name, mark in zip(targets, marks, strict=True)
                    if mark == "x"
                }
        self.assertIn("codex", selected["coding/subagent-routing"])
        self.assertEqual(selected.get("harnesses/codex/subagent-dispatch"), {"codex"})
        self.assertIn("pi-roam", selected["harnesses/pi-roam/subagent-dispatch"])
        self.assertIn("toro", selected["harnesses/openclaw/subagent-dispatch"])
        self.assertNotIn("codex", selected["harnesses/pi-roam/subagent-dispatch"])
        self.assertNotIn("codex", selected["harnesses/openclaw/subagent-dispatch"])


class HarnessTest(unittest.TestCase):
    """The target's harness is independent of profile inheritance and path detection."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.codex = self.base / "codex/skills"
        self.toro = self.base / "toro/skills"
        self.darwin = self.base / "darwin/skills"
        self.other = self.base / "other/skills"
        for path in (self.codex, self.toro, self.darwin, self.other):
            path.parent.mkdir()
        self.repo = make_repo(
            self.base,
            f"[codex]\nskills = '{self.codex}'\n"
            f"[toro]\nskills = '{self.toro}'\nharness = 'openclaw'\n"
            f"[darwin]\nskills = '{self.darwin}'\nharness = 'openclaw'\nexplicit_only = true\n"
            f"[other]\nskills = '{self.other}'\nharness = 'another-cli'\n",
        )
        (self.repo / "profiles.toml").write_text(
            '[codex]\nexclude = ["demo/*"]\n[toro]\nlike = "codex"\n'
            '[darwin]\nlike = "codex"\n[other]\nlike = "toro"\n'
        )
        self.routing = add_skill(self.repo, "coding", "routing")
        self.dispatch = self.add_scoped(self.repo, "openclaw", "dispatch")
        self.add_scoped(self.repo, "another-cli", "different")

    def add_scoped(self, root, harness, name):
        folder = root / "harnesses" / harness / "skills" / name
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(SKILL_MD.replace("sample", name))
        return folder

    def test_matrix_and_auto_selection_use_the_target_not_its_parent_profile(self):
        result = run_install(self.repo, "--list")
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = result.stdout.split("Profile matrix")[1].splitlines()
        for key, marks in {
            "coding/routing": "xxxx",
            "demo/sample": "....",
            "harnesses/openclaw/dispatch": ".xx.",
            "harnesses/another-cli/different": "...x",
        }.items():
            row = next(line for line in rows if key in line)
            self.assertEqual(row.split()[1:], list(marks))

        preview = run_install(self.repo, "--all", "--mode", "copy", "--dry-run")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn(
            f"would copy dispatch -> {self.toro / 'dispatch'}", preview.stdout
        )
        self.assertNotIn(str(self.darwin), preview.stderr + preview.stdout)
        self.assertFalse(self.toro.exists())
        result = run_install(self.repo, "--all", "--mode", "copy")
        self.assertEqual(result.returncode, 0, result.stderr)
        for dest, expected in (
            (self.codex, {"routing"}),
            (self.toro, {"routing", "dispatch"}),
            (self.other, {"routing", "different"}),
        ):
            self.assertEqual({p.name for p in dest.iterdir()}, expected)
        self.assertFalse(self.darwin.exists())
        self.assertEqual(run_install(self.repo, "--check").returncode, 0)
        check = run_install(self.repo, "--darwin", "--check")
        self.assertEqual(check.returncode, 1)
        self.assertIn("missing  harnesses/openclaw/dispatch", check.stdout)
        result = run_install(self.repo, "--all", "--darwin", "--mode", "copy")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.darwin / "dispatch/SKILL.md").is_file())
        self.assertEqual(run_install(self.repo, "--darwin", "--check").returncode, 0)

    def test_explicit_names_and_domain_cannot_grant_a_harness(self):
        custom = self.base / "custom"
        for flags in (("--codex",), ("--other",), ("--target", str(custom))):
            for token in ("dispatch", "harnesses/openclaw/dispatch"):
                with self.subTest(flags=flags, token=token):
                    result = run_install(self.repo, *flags, "--prune", token)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("openclaw", result.stderr)
        self.assertFalse(any(p.exists() for p in (self.codex, self.other, custom)))
        add_skill(self.repo, "openclaw", "ordinary")
        for dest, flags in (
            (custom, ("--target", str(custom))),
            (self.toro, ("--toro",)),
        ):
            result = run_install(self.repo, *flags, "--domain", "openclaw")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual({p.name for p in dest.iterdir()}, {"ordinary"})
        result = run_install(self.repo, "--target", str(custom))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            {p.name for p in custom.iterdir()}, {"ordinary", "routing", "sample"}
        )
        result = run_install(self.repo, "--all", "harnesses/openclaw/dispatch")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.toro / "dispatch/SKILL.md").exists())
        self.assertFalse(self.codex.exists())
        self.assertFalse(self.other.exists())
        self.assertFalse(self.darwin.exists())

    def test_root_selects_its_own_harness_with_no_plugins_or_profiles(self):
        root = self.base / "second"
        source = self.add_scoped(root, "openclaw", "local")
        args = ("--root", str(root), "--darwin")
        result = run_install(self.repo, *args, "--mode", "symlink")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual({p.name for p in self.darwin.iterdir()}, {"local"})
        self.assertEqual((self.darwin / "local").resolve(), source.resolve())
        self.assertEqual(run_install(self.repo, *args, "--check").returncode, 0)
        # The other tree does not own that link, even on the same target.
        result = run_install(self.repo, "--darwin", "--prune")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.darwin / "local").is_symlink())
        self.assertEqual(run_install(self.repo, *args, "--check").returncode, 0)

    def test_wrong_and_dangling_links_are_owned_but_foreign_links_survive(self):
        self.toro.mkdir()
        self.codex.mkdir()
        (self.toro / "dispatch").symlink_to(self.routing, target_is_directory=True)
        (self.toro / "routing").symlink_to(
            self.dispatch.parent / "old", target_is_directory=True
        )
        (self.codex / "dispatch").symlink_to(self.dispatch, target_is_directory=True)
        (self.codex / "gone").symlink_to(
            self.dispatch.parent / "gone", target_is_directory=True
        )
        foreign = self.repo / "harnesses-backup/openclaw/skills/vendor"
        (self.codex / "vendor").symlink_to(foreign, target_is_directory=True)
        result = run_install(self.repo, "--codex", "--toro", "--check")
        self.assertEqual(result.returncode, 1)
        findings = {" ".join(line.split()) for line in result.stdout.splitlines()}
        self.assertIn("toro stale harnesses/openclaw/dispatch", findings)
        self.assertIn("toro broken coding/routing", findings)
        self.assertIn("codex stray dispatch", findings)
        self.assertIn("codex stray gone", findings)
        self.assertNotIn("vendor", result.stdout)
        args = ("--codex", "--toro", "--prune", "--force", "--mode", "symlink")
        preview = run_install(self.repo, *args, "--dry-run")
        self.assertIn(f"would prune {self.codex / 'gone'}", preview.stdout)
        self.assertTrue((self.codex / "gone").is_symlink())
        result = run_install(self.repo, *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.codex / "gone").is_symlink())
        self.assertFalse((self.codex / "dispatch").is_symlink())
        self.assertTrue((self.codex / "vendor").is_symlink())
        self.assertEqual((self.toro / "dispatch").resolve(), self.dispatch.resolve())
        self.assertEqual(
            run_install(self.repo, "--codex", "--toro", "--check").returncode, 0
        )

    def test_force_prune_does_not_take_over_a_foreign_harness_link(self):
        foreign = self.add_scoped(self.base / "second", "openclaw", "dispatch")
        self.toro.mkdir()
        link = self.toro / "dispatch"
        link.symlink_to(foreign, target_is_directory=True)
        result = run_install(self.repo, "--toro", "--force", "--prune")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("foreign symlink", result.stderr)
        self.assertEqual(link.resolve(), foreign.resolve())
        checked = run_install(self.repo, "--toro", "--check")
        self.assertEqual(checked.returncode, 1)
        self.assertIn("foreign", checked.stdout)

    def test_prune_refuses_a_source_directory_as_custom_target(self):
        result = run_install(
            self.repo, "--target", str(self.dispatch.parent), "--prune"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("source directory", result.stderr)
        self.assertTrue((self.dispatch / "SKILL.md").is_file())

    def test_named_prune_keeps_both_profile_and_matching_harness(self):
        result = run_install(self.repo, "--toro", "--mode", "copy")
        self.assertEqual(result.returncode, 0, result.stderr)
        for token in ("routing", "dispatch"):
            result = run_install(self.repo, "--toro", "--prune", token)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((self.toro / "dispatch").is_dir())
            self.assertTrue((self.toro / "routing").is_dir())

    def test_copy_from_previous_harness_is_stray(self):
        result = run_install(self.repo, "--toro", "--mode", "copy")
        self.assertEqual(result.returncode, 0, result.stderr)
        registry = self.repo / "bin/targets.toml"
        registry.write_text(registry.read_text().replace("harness = 'openclaw'", ""))
        checked = run_install(self.repo, "--toro", "--check")
        self.assertEqual(checked.returncode, 1)
        self.assertIn("stray", checked.stdout)
        result = run_install(self.repo, "--toro", "--prune")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.toro / "dispatch").exists())
        self.assertTrue((self.toro / "routing").exists())

    def test_invalid_target_harness_fails_before_writing(self):
        registry = self.repo / "bin/targets.toml"
        valid = registry.read_text()
        for value in (
            "false",
            "42",
            "''",
            "'  '",
            "'../escape'",
            "'bad/path'",
            "'OpenClaw'",
        ):
            with self.subTest(value=value):
                registry.write_text(valid.replace("'openclaw'", value))
                result = run_install(self.repo, "--all")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("harness", result.stderr)
                self.assertFalse(self.codex.exists())

    def test_a_harness_skill_cannot_take_a_shared_name(self):
        # Every registry of that harness would receive both skills.
        self.add_scoped(self.repo, "openclaw", "routing")
        result = run_install(self.repo, "--all", "--prune", "coding/routing")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("duplicate skill name 'routing'", result.stderr)
        self.assertFalse(self.codex.exists())

    def test_two_harnesses_may_carry_one_skill_name(self):
        # A registry has at most one harness, so the two never meet.
        twin = self.add_scoped(self.repo, "another-cli", "dispatch")
        result = run_install(self.repo, "--all", "--mode", "symlink")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.toro / "dispatch").resolve(), self.dispatch.resolve())
        self.assertEqual((self.other / "dispatch").resolve(), twin.resolve())
        self.assertFalse((self.codex / "dispatch").exists())
        self.assertEqual(run_install(self.repo, "--check").returncode, 0)

        # The bare name no longer identifies one skill; the error names both keys.
        result = run_install(self.repo, "--other", "dispatch")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ambiguous name 'dispatch'", result.stderr)
        for key in ("harnesses/openclaw/dispatch", "harnesses/another-cli/dispatch"):
            self.assertIn(key, result.stderr)
        # A qualified key still cannot cross into the other harness.
        result = run_install(self.repo, "--other", "harnesses/openclaw/dispatch")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("openclaw", result.stderr)
        result = run_install(
            self.repo, "--other", "--force", "harnesses/another-cli/dispatch"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.other / "dispatch").resolve(), twin.resolve())


class NativeAgentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.alpha = self.base / "alpha"
        self.beta = self.base / "beta"
        targets = (
            f"[alpha]\nskills = '{self.alpha / 'skills'}'\n"
            f"agents = '{self.alpha / 'agents'}'\n"
            f"[beta]\nskills = '{self.beta / 'skills'}'\n"
            f"agents = '{self.beta / 'agents'}'\nagent_format = 'codex'\n"
        )
        self.repo = make_repo(self.base, targets)
        self.claude = make_agent(self.repo)
        self.codex = self.claude.with_name("reviewer.toml")
        self.codex.write_text(
            'name = "reviewer"\ndescription = "Review changes"\n'
            'developer_instructions = "Inspect only."\n'
            'model = "gpt-6.1-sol"\nmodel_reasoning_effort = "high"\n'
        )

    def test_copy_filters_formats_and_check_agrees(self):
        result = run_install(self.repo, "--alpha", "--beta", "--mode", "copy")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            (self.beta / "agents/reviewer.toml").read_bytes(), self.codex.read_bytes()
        )
        self.assertTrue((self.alpha / "agents/sample-agent.md").is_file())
        self.assertFalse((self.alpha / "agents/reviewer.toml").exists())
        self.assertFalse((self.beta / "agents/sample-agent.md").exists())
        checked = run_install(self.repo, "--alpha", "--beta", "--check")
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)

    def test_explicit_codex_symlink_and_wrong_format_skip(self):
        preview = run_install(self.repo, "--beta", "--dry-run", "reviewer")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertFalse(self.beta.exists())
        result = run_install(self.repo, "--beta", "--mode", "symlink", "reviewer")
        self.assertEqual(result.returncode, 0, result.stderr)
        link = self.beta / "agents/reviewer.toml"
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(), self.codex.resolve())
        result = run_install(self.repo, "--alpha", "reviewer")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("skipping subagent", result.stderr)
        self.assertFalse(self.alpha.exists())

    def test_prune_owned_wrong_format_preserves_foreign_toml(self):
        result = run_install(self.repo, "--beta", "--mode", "copy")
        self.assertEqual(result.returncode, 0, result.stderr)
        wrong = self.beta / "agents/sample-agent.md"
        wrong.write_bytes(self.claude.read_bytes())
        foreign = self.beta / "agents/personal.toml"
        foreign.write_text('name = "personal"\n')
        checked = run_install(self.repo, "--beta", "--check")
        self.assertEqual(checked.returncode, 1)
        self.assertIn("stray", checked.stdout)
        result = run_install(self.repo, "--beta", "--mode", "copy", "--prune")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(wrong.exists())
        self.assertTrue(foreign.exists())
        self.assertEqual(run_install(self.repo, "--beta", "--check").returncode, 0)

    def test_invalid_format_rejected_before_writes(self):
        registry = self.repo / "bin/targets.toml"
        registry.write_text(registry.read_text().replace("'codex'", "'unknown'"))
        result = run_install(self.repo, "--beta")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("agent_format", result.stderr)
        self.assertFalse(self.beta.exists())

    def test_duplicate_identity_across_formats_rejected(self):
        self.codex.rename(self.claude.with_suffix(".toml"))
        result = run_install(self.repo, "--beta")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("duplicate subagent", result.stderr)
        self.assertFalse(self.beta.exists())

    def test_agent_copy_default_preserves_skill_mode_and_detects_stale_copy(self):
        registry = self.repo / "bin/targets.toml"
        registry.write_text(registry.read_text() + "agent_mode = 'copy'\n")
        result = run_install(self.repo, "--beta")
        self.assertEqual(result.returncode, 0, result.stderr)
        installed = self.beta / "agents/reviewer.toml"
        self.assertTrue(installed.is_file())
        self.assertFalse(installed.is_symlink())
        if os.name != "nt":
            self.assertTrue((self.beta / "skills/sample").is_symlink())
        self.codex.write_text(
            self.codex.read_text().replace("Inspect only.", "Inspect changed files.")
        )
        checked = run_install(self.repo, "--beta", "--check")
        self.assertEqual(checked.returncode, 1)
        self.assertIn("stale", checked.stdout)
        refreshed = run_install(self.repo, "--beta", "--force")
        self.assertEqual(refreshed.returncode, 0, refreshed.stderr)
        self.assertEqual(installed.read_bytes(), self.codex.read_bytes())
        self.assertEqual(run_install(self.repo, "--beta", "--check").returncode, 0)


if __name__ == "__main__":
    unittest.main()
