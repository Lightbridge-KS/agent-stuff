#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Behavioral tests for bin/validate.py — first coverage, focused on `--root`.

The load-bearing claims, each pinned by a test:

  - self-validation of this real repo stays green (full mode, marketplace-driven);
  - a marketplace-less foreign root is validated in CONTENT MODE: the two
    marketplace hard-fail checks are replaced by a direct walk of
    `plugins/*/.claude-plugin/plugin.json` (present, valid JSON, name == domain);
  - the skill contract is still enforced under --root;
  - workflow-map links and skill keys resolve within the selected content tree;
  - foreign-root display paths never crash (`relative_to` raises ValueError on
    paths outside the validator's own repo — the trap that forced the Repo object);
  - exit codes: 0 green, 1 problems, and stderr never shows a traceback.

    uv run tests/test_validate.py
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "bin" / "validate.py"

SKILL_MD = (
    "---\nname: {name}\ndescription: test skill\n"
    'metadata:\n  version: "2026-07-26"\n---\n\n# {name}\n'
)


def script_argv(*args: str) -> list[str]:
    """Launch validate.py the way its consumer does (needs pyyaml → via the shebang/uv)."""
    if os.name != "nt":
        return [str(SCRIPT), *args]
    return ["uv", "run", str(SCRIPT), *args]


def run_validate(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        script_argv(*args), capture_output=True, text=True, encoding="utf-8"
    )


def make_tree(base: Path, domain: str = "demo", skill: str = "sample") -> Path:
    """A content-only tree: plugins/<domain>/{.claude-plugin/plugin.json, skills/<skill>/}."""
    root = base / "content"
    plugin_dir = root / "plugins" / domain
    (plugin_dir / ".claude-plugin").mkdir(parents=True)
    (plugin_dir / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": domain}), encoding="utf-8"
    )
    skill_dir = plugin_dir / "skills" / skill
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(SKILL_MD.format(name=skill), encoding="utf-8")
    return root


class ValidateCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def assert_no_traceback(self, proc: subprocess.CompletedProcess) -> None:
        self.assertNotIn("Traceback", proc.stderr, proc.stderr)

    # ── full mode: this repo validates itself ───────────────────────────────

    def test_self_validation_green(self) -> None:
        proc = run_validate()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("plugin manifests", proc.stdout)
        self.assertNotIn("content mode", proc.stdout)

    # ── content mode on a foreign root ──────────────────────────────────────

    def test_content_mode_green(self) -> None:
        root = make_tree(self.base)
        proc = run_validate("--root", str(root))
        self.assert_no_traceback(proc)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("content mode", proc.stdout)

    def test_content_mode_missing_plugin_json(self) -> None:
        root = make_tree(self.base)
        (root / "plugins" / "demo" / ".claude-plugin" / "plugin.json").unlink()
        proc = run_validate("--root", str(root))
        self.assert_no_traceback(proc)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("missing .claude-plugin/plugin.json", proc.stderr)

    def test_content_mode_bad_json(self) -> None:
        root = make_tree(self.base)
        (root / "plugins" / "demo" / ".claude-plugin" / "plugin.json").write_text(
            "{nope"
        )
        proc = run_validate("--root", str(root))
        self.assert_no_traceback(proc)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("invalid JSON", proc.stderr)

    def test_content_mode_name_domain_mismatch(self) -> None:
        root = make_tree(self.base)
        (root / "plugins" / "demo" / ".claude-plugin" / "plugin.json").write_text(
            json.dumps({"name": "other"})
        )
        proc = run_validate("--root", str(root))
        self.assert_no_traceback(proc)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("must match domain 'demo'", proc.stderr)

    # ── the skill contract still bites under --root ─────────────────────────

    def test_skill_contract_enforced_on_foreign_root(self) -> None:
        root = make_tree(self.base)
        bad = root / "plugins" / "demo" / "skills" / "renamed"
        (root / "plugins" / "demo" / "skills" / "sample").rename(bad)
        # frontmatter still says `name: sample` — must fail name==folder
        proc = run_validate("--root", str(root))
        self.assert_no_traceback(proc)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("must match folder name 'renamed'", proc.stderr)

    def test_harness_only_tree_checks_skill_content_without_a_manifest(self) -> None:
        root = self.base / "standalone"
        skill = root / "harnesses/openclaw/skills/local/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text(SKILL_MD.format(name="local"), encoding="utf-8")
        proc = run_validate("--root", str(root))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        skill.write_text("---\nname: other\n---\n", encoding="utf-8")
        (skill.parent / "guide.md").write_text("</invoke>", encoding="utf-8")
        proc = run_validate("--root", str(root))
        self.assert_no_traceback(proc)
        self.assertEqual(proc.returncode, 1)
        self.assertIn(str(skill.relative_to(root)), proc.stderr)
        self.assertIn("must match folder name 'local'", proc.stderr)
        self.assertIn("missing description", proc.stderr)
        self.assertIn("guide.md: contains tool-call artifact", proc.stderr)

    def test_harness_names_and_ambiguities_report_both_sources(self) -> None:
        root = make_tree(self.base)
        agents = root / "plugins/demo/agents"
        agents.mkdir()
        (agents / "worker-role.md").write_text(SKILL_MD.format(name="worker-role"))
        for harness, name in (
            ("openclaw", "sample"),
            ("openclaw", "worker-role"),
            ("Bad_Name", "Bad_Skill"),
        ):
            path = root / "harnesses" / harness / "skills" / name
            path.mkdir(parents=True)
            (path / "SKILL.md").write_text(SKILL_MD.format(name=name))
        proc = run_validate("--root", str(root))
        self.assert_no_traceback(proc)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("duplicate skill name 'sample'", proc.stderr)
        self.assertIn(str(Path("plugins/demo/skills/sample")), proc.stderr)
        self.assertIn(str(Path("harnesses/openclaw/skills/sample")), proc.stderr)
        self.assertIn("'worker-role' collides with harness skill", proc.stderr)
        self.assertIn("invalid harness name 'Bad_Name'", proc.stderr)
        self.assertIn("invalid skill name 'Bad_Skill'", proc.stderr)

    def test_two_harnesses_may_share_a_skill_name(self) -> None:
        root = make_tree(self.base)
        for harness in ("openclaw", "pi-roam"):
            path = root / "harnesses" / harness / "skills" / "dispatch"
            path.mkdir(parents=True)
            (path / "SKILL.md").write_text(SKILL_MD.format(name="dispatch"))
        proc = run_validate("--root", str(root))
        self.assert_no_traceback(proc)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_harness_only_matches_do_not_keep_shared_patterns_alive(self) -> None:
        root = make_tree(self.base)
        folder = root / "harnesses/openclaw/skills/dispatch"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(SKILL_MD.format(name="dispatch"))
        (root / "profiles.toml").write_text('[darwin]\ninclude = ["*/dispatch"]\n')
        proc = run_validate("--root", str(root))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("pattern '*/dispatch' matches no skill", proc.stderr)

    # ── workflow-map in a relocated content tree ────────────────────────────

    def workflow_tree(self) -> tuple[Path, Path]:
        root = make_tree(self.base)
        make_tree(self.base, "experiment", "workflow-map")
        folder = root / "plugins/experiment/skills/workflow-map"
        with (folder / "SKILL.md").open("a", encoding="utf-8") as index:
            index.write("[Choose](references/choose.md)\n")
        guide = folder / "references/choose.md"
        guide.parent.mkdir()
        guide.write_text("Try `demo/sample`.\n", encoding="utf-8")
        return root, guide

    def test_workflow_map_rules_do_not_apply_to_another_domain(self) -> None:
        root = make_tree(self.base, "custom", "workflow-map")
        proc = run_validate("--root", str(root))
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_invalid_workflow_markdown_reports_the_file_and_continues(self) -> None:
        root, guide = self.workflow_tree()
        other = make_tree(self.base, "zebra", "later") / "plugins/zebra/skills/later"
        (other / "SKILL.md").write_text("# No frontmatter\n", encoding="utf-8")
        for path in (guide.parent.parent / "SKILL.md", guide):
            with self.subTest(path=path.name):
                text = path.read_text(encoding="utf-8")
                path.write_text(text, encoding="utf-16")
                proc = run_validate("--root", str(root))
                path.write_text(text, encoding="utf-8")
                self.assert_no_traceback(proc)
                self.assertEqual(proc.returncode, 1)
                self.assertIn(str(path.relative_to(root)), proc.stderr)
                self.assertIn("missing YAML frontmatter", proc.stderr)

    def test_workflow_routes_use_the_selected_tree_and_domain(self) -> None:
        root, guide = self.workflow_tree()
        proc = run_validate("--root", str(root))
        self.assertEqual(proc.returncode, 0, proc.stderr)

        # The first target exists in this repo only. The second has the right
        # bare name in the fixture, but in a different domain.
        guide.write_text(
            "# Choices\nTry `coding/pr` or `other/sample`.\n", encoding="utf-8"
        )
        proc = run_validate("--root", str(root))
        self.assert_no_traceback(proc)
        self.assertEqual(proc.returncode, 1)
        for key in ("coding/pr", "other/sample"):
            self.assertIn(f"choose.md:2: unknown skill route: {key}", proc.stderr)

    def test_workflow_guide_rename_requires_updating_the_link(self) -> None:
        root, guide = self.workflow_tree()
        guide.rename(guide.with_name("renamed.md"))
        with (guide.parent.parent / "SKILL.md").open("a", encoding="utf-8") as index:
            index.write("[Missing](references/missing/sub.md#topic)\n")
        proc = run_validate("--root", str(root))
        self.assert_no_traceback(proc)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("choose.md: missing", proc.stderr)
        self.assertIn("renamed.md: not linked", proc.stderr)
        self.assertIn("sub.md: missing", proc.stderr)

    def test_workflow_links_match_the_case_in_the_archive(self) -> None:
        root, guide = self.workflow_tree()
        index = guide.parent.parent / "SKILL.md"
        original = index.read_text(encoding="utf-8")
        index.write_text(
            original + "[Wrong case](references/Choose.md)\n", encoding="utf-8"
        )
        guide.write_text(
            "[Wrong case](Choose.md)\n[Extension](choose.MD)\n", encoding="utf-8"
        )
        proc = run_validate("--root", str(root))
        self.assert_no_traceback(proc)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("Choose.md: missing workflow guide", proc.stderr)
        self.assertIn("choose.md:1: missing workflow guide: Choose.md", proc.stderr)
        self.assertIn("choose.md:2: missing workflow guide: choose.MD", proc.stderr)

        # A case-insensitive host still needs the exact directory name in the ZIP.
        index.write_text(original, encoding="utf-8")
        guide.write_text("Try `demo/sample`.\n", encoding="utf-8")
        temporary = guide.parent.rename(index.parent / "holding")
        temporary.rename(index.parent / "References")
        proc = run_validate("--root", str(root))
        self.assert_no_traceback(proc)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("choose.md: missing workflow guide", proc.stderr)

    def test_workflow_switch_to_a_missing_guide(self) -> None:
        root, guide = self.workflow_tree()
        guide.write_text(
            "Try `demo/sample`, then [review](review.md).\n"
            "[Wrong level](references/choose.md)\n"
            "[Another guide](./gone.md#topic)\n"
            "[External](https://example.org/reference.md)\n",
            encoding="utf-8",
        )
        proc = run_validate("--root", str(root))
        self.assert_no_traceback(proc)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("choose.md:1: missing workflow guide: review.md", proc.stderr)
        self.assertIn(
            "choose.md:2: missing workflow guide: references/choose.md", proc.stderr
        )
        self.assertIn("choose.md:3: missing workflow guide: ./gone.md", proc.stderr)
        self.assertNotIn("example.org", proc.stderr)

    def test_workflow_routes_require_complete_qualified_keys(self) -> None:
        root, guide = self.workflow_tree()
        guide.write_text("Use `sample`.\nOr `demo/sample.\n", encoding="utf-8")
        proc = run_validate("--root", str(root))
        self.assert_no_traceback(proc)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("choose.md:1: unknown skill route: sample", proc.stderr)
        self.assertIn("choose.md:2: unclosed skill route", proc.stderr)

    def test_workflow_map_requires_a_guide_even_if_none_exist(self) -> None:
        root = make_tree(self.base, "experiment", "workflow-map")
        proc = run_validate("--root", str(root))
        self.assert_no_traceback(proc)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("SKILL.md: no workflow guides linked", proc.stderr)

    # ── profiles.toml at the content root ───────────────────────────────────

    def profile_case(self, text: str) -> subprocess.CompletedProcess:
        root = make_tree(self.base)
        (root / "profiles.toml").write_text(text, encoding="utf-8")
        proc = run_validate("--root", str(root))
        self.assert_no_traceback(proc)
        return proc

    def test_profile_green(self) -> None:
        proc = self.profile_case(
            '[claude]\n[codex]\nlike = "claude"\n[agents]\nexclude = ["demo/*"]\n'
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("profiles.toml", proc.stdout)

    def test_profile_unknown_target(self) -> None:
        proc = self.profile_case('[cursor]\ninclude = ["*"]\n')
        self.assertEqual(proc.returncode, 1)
        self.assertIn("unknown target 'cursor'", proc.stderr)

    def test_profile_dead_pattern(self) -> None:
        proc = self.profile_case('[claude]\nexclude = ["coding/*"]\n')
        self.assertEqual(proc.returncode, 1)
        self.assertIn("pattern 'coding/*' matches no skill", proc.stderr)

    def test_profile_like_mixed(self) -> None:
        proc = self.profile_case('[codex]\nlike = "claude"\ninclude = ["*"]\n')
        self.assertEqual(proc.returncode, 1)
        self.assertIn("cannot be combined", proc.stderr)

    def test_profile_like_cycle(self) -> None:
        proc = self.profile_case('[claude]\nlike = "codex"\n[codex]\nlike = "claude"\n')
        self.assertEqual(proc.returncode, 1)
        self.assertIn("'like' cycle", proc.stderr)

    def test_empty_root_names_the_root(self) -> None:
        empty = self.base / "empty"
        empty.mkdir()
        proc = run_validate("--root", str(empty))
        self.assert_no_traceback(proc)
        self.assertEqual(proc.returncode, 1)
        self.assertIn(str(empty), proc.stderr)


class CodexAgentValidationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def test_native_agent_contract(self):
        root = make_tree(self.base)
        agents = root / "plugins/demo/agents"
        agents.mkdir()
        agent = agents / "reviewer.toml"
        valid = (
            'name = "reviewer"\ndescription = "Review changes"\n'
            'developer_instructions = "Inspect only."\n'
            'model = "gpt-6.1-sol"\nmodel_reasoning_effort = "high"\n'
            "[features]\nmemories = false\n"
        )
        agent.write_text(valid)
        proc = run_validate("--root", str(root))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("1 subagents", proc.stdout)
        for content, expected in (
            ("not valid TOML", "invalid TOML"),
            (
                valid.replace('developer_instructions = "Inspect only."', ""),
                "developer_instructions",
            ),
            (valid.replace('name = "reviewer"', 'name = "other"'), "filename stem"),
            (
                valid.replace(
                    'model_reasoning_effort = "high"', 'model_reasoning_effort = "huge"'
                ),
                "model_reasoning_effort",
            ),
            ('sandbox_mode = "read-only"\n' + valid, "sandbox_mode"),
        ):
            with self.subTest(expected=expected):
                agent.write_text(content)
                proc = run_validate("--root", str(root))
                self.assertNotIn("Traceback", proc.stderr)
                self.assertEqual(proc.returncode, 1)
                self.assertIn(expected, proc.stderr)

    def test_cross_format_name_collision(self):
        root = make_tree(self.base)
        agents = root / "plugins/demo/agents"
        agents.mkdir()
        (agents / "reviewer.toml").write_text(
            'name = "reviewer"\ndescription = "Review"\ndeveloper_instructions = "Inspect."\n'
        )
        (agents / "reviewer.md").write_text(
            "---\nname: reviewer\ndescription: Review\n---\nInspect.\n"
        )
        proc = run_validate("--root", str(root))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("defined more than once", proc.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
