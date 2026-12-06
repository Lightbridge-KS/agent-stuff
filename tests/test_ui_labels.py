#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Behavioral tests for the ui-labels skill's checker template (`assets/ui-labels.mjs`).

Each test copies the checker into a throwaway git repository, as an adopting repository
would, sets its `AREAS`, and runs it through the real `node` process: the lister, `--check`,
`--absent-from`, and the exit-code contract (0 pass, 1 failed check or no match, 2 usage or
unreadable sources). The overlay template has its own suite in `tests/ui-labels/` (vitest).

Needs `node` (20.1 or later) and `git` on PATH. Without them the suite is skipped, except
under CI (`CI` set), where it fails.

    uv run tests/test_ui_labels.py
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS = REPO_ROOT / "plugins" / "experiment" / "skills" / "ui-labels" / "assets"
CHECKER = ASSETS / "ui-labels.mjs"
OVERLAY = ASSETS / "ui-labels.ts"

MISSING = [tool for tool in ("node", "git") if shutil.which(tool) is None]
if MISSING and os.environ.get("CI"):
    raise SystemExit(f"test_ui_labels: {', '.join(MISSING)} not on PATH; CI must provide it")

BOARD = """\
export const Board = () => (
\t<main data-ui="board.lanes">
\t\t<article data-ui="board.card" data-ui-key={item.key}>
\t\t\t<div data-ui='board.card.facts' />
\t\t\t<Panel data-ui="board.side-panel" />
\t\t</article>
\t</main>
);
const card = document.querySelector('[data-ui="board.card"]');
"""
PANEL = """\
export function Panel(props: { "data-ui"?: string }) {
\treturn <aside data-ui={props["data-ui"]} />;
}
"""


@unittest.skipIf(MISSING, f"needs {', '.join(MISSING)} on PATH")
class CheckerTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve() / "repo"
        self.repo.mkdir()
        # A repository above the temporary folder must not answer for this one.
        self.env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(self.repo.parent)}
        subprocess.run(["git", "init", "-q", "."], cwd=self.repo, check=True, env=self.env)
        self.install(areas=["board"])
        self.write("src/board/board.tsx", BOARD)
        self.write("src/ui/panel.tsx", PANEL)

    def install(self, areas: list[str], into: Path | None = None) -> None:
        """Copy the checker as an adopting repository does, with its areas set."""
        empty = "const AREAS = [];"
        text = CHECKER.read_text(encoding="utf-8")
        self.assertIn(empty, text, "the template must ship with an empty AREAS list")
        listed = ", ".join(f'"{area}"' for area in areas)
        target = (into or self.repo) / "scripts" / "ui-labels.mjs"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text.replace(empty, f"const AREAS = [{listed}];"), encoding="utf-8")

    def write(self, path: str, text: str) -> None:
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def run_checker(self, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["node", "scripts/ui-labels.mjs", *args],
            cwd=cwd or self.repo,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=60,
        )

    # ---- the lister ----

    def test_lists_each_name_with_its_file_and_line(self):
        r = self.run_checker()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            r.stdout.splitlines(),
            [
                "board.card\tsrc/board/board.tsx:3",
                "board.card.facts\tsrc/board/board.tsx:4",
                "board.lanes\tsrc/board/board.tsx:2",
                "board.side-panel\tsrc/board/board.tsx:5",
            ],
        )

    def test_filters_by_text(self):
        r = self.run_checker("card.facts")
        self.assertEqual((r.returncode, r.stdout), (0, "board.card.facts\tsrc/board/board.tsx:4\n"))

    def test_no_match_is_exit_1_and_says_what_to_run(self):
        r = self.run_checker("zzz")
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertIn('no name contains "zzz"', r.stderr)
        self.assertIn("Run it with no text", r.stderr)

    def test_skips_tests_and_ignored_files_and_sees_new_files(self):
        self.write("src/board/board.test.tsx", '<i data-ui="board.in-a-test" />\n')
        self.write(".gitignore", "src/generated/\n")
        self.write("src/generated/gen.tsx", '<i data-ui="board.ignored" />\n')
        self.write("src/board/new.tsx", '<i data-ui="board.untracked" />\n')
        names = [line.split("\t")[0] for line in self.run_checker().stdout.splitlines()]
        self.assertIn("board.untracked", names)
        self.assertNotIn("board.in-a-test", names)
        self.assertNotIn("board.ignored", names)

    def test_lists_a_file_whose_path_is_not_ascii(self):
        # Without `-z`, git prints this path quoted and the checker would drop the file.
        self.write("src/board/กระดาน.tsx", '<i data-ui="board.thai-path" />\n')
        r = self.run_checker("thai-path")
        self.assertEqual((r.returncode, r.stdout), (0, "board.thai-path\tsrc/board/กระดาน.tsx:1\n"))

    # ---- --check ----

    def test_check_passes_and_counts_the_names(self):
        r = self.run_checker("--check")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("4 names", r.stdout)

    def test_check_fails_while_areas_is_empty(self):
        self.install(areas=[])
        r = self.run_checker("--check")
        self.assertEqual(r.returncode, 1)
        self.assertIn("AREAS is empty", r.stderr)

    def test_check_reports_each_kind_of_problem(self):
        self.write(
            "src/board/bad.tsx",
            '<div data-ui="board.card" />\n'
            '<div data-ui="Board.Card" />\n'
            '<div data-ui="list.row" />\n'
            "<div data-ui={name} />\n",
        )
        r = self.run_checker("--check")
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertIn('"board.card" is in 2 places', r.stderr)
        self.assertIn('src/board/bad.tsx:2: "Board.Card" is not a name', r.stderr)
        self.assertIn('src/board/bad.tsx:3: "list.row" starts with an unknown area', r.stderr)
        self.assertIn("src/board/bad.tsx:4: data-ui must be a quoted name", r.stderr)

    def test_check_rejects_a_fourth_part_and_a_single_word(self):
        self.write("src/board/deep.tsx", '<i data-ui="board.card.facts.count" />\n<i data-ui="board" />\n')
        r = self.run_checker("--check")
        self.assertEqual(r.returncode, 1)
        self.assertIn('"board.card.facts.count" is not a name', r.stderr)
        self.assertIn('"board" is not a name', r.stderr)

    def test_a_component_that_passes_its_name_on_may_compute_it(self):
        # panel.tsx computes data-ui and declares the prop; setUp's tree already passes.
        self.write("src/ui/sneaky.tsx", "<aside data-ui={anything} />\n")
        r = self.run_checker("--check")
        self.assertEqual(r.returncode, 1)
        self.assertIn("src/ui/sneaky.tsx:1", r.stderr)
        self.assertNotIn("panel.tsx", r.stderr)

    def test_a_required_data_ui_prop_also_passes_its_name_on(self):
        self.write(
            "src/ui/frame.tsx",
            'export function Frame(props: { "data-ui": string }) {\n'
            '\treturn <section data-ui={props["data-ui"]} />;\n'
            "}\n",
        )
        r = self.run_checker("--check")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_a_vue_binding_is_a_computed_name_and_not_a_literal(self):
        self.write("src/board/bound.tsx", '<div :data-ui="item.name" />\n')
        r = self.run_checker("--check")
        self.assertEqual(r.returncode, 1)
        self.assertIn("src/board/bound.tsx:1: data-ui must be a quoted name", r.stderr)
        self.assertNotIn("item.name", r.stderr)
        self.assertNotIn("item.name", self.run_checker().stdout)

    # ---- --absent-from ----

    def test_absent_from_passes_a_build_without_the_overlay(self):
        self.write("dist/assets/app.js", "console.log('app');\n")
        r = self.run_checker("--absent-from", "dist")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_absent_from_fails_a_build_with_the_overlay(self):
        mark = re.search(r'const OVERLAY_MARK = "([^"]+)"', OVERLAY.read_text(encoding="utf-8"))
        assert mark
        self.write("dist/assets/app.js", f'el.setAttribute("data-ui-overlay","{mark.group(1)}");\n')
        r = self.run_checker("--absent-from", "dist")
        self.assertEqual(r.returncode, 1)
        self.assertIn("app.js", r.stderr)

    def test_absent_from_a_missing_folder_is_exit_2(self):
        r = self.run_checker("--absent-from", "no-such-build")
        self.assertEqual(r.returncode, 2)
        self.assertIn("Build first", r.stderr)

    # ---- usage and environment ----

    def test_wrong_usage_is_exit_2(self):
        for args in (("--wat",), ("--absent-from",)):
            r = self.run_checker(*args)
            self.assertEqual(r.returncode, 2, args)
            self.assertIn("usage:", r.stderr)

    def test_no_source_file_is_exit_2_for_the_lister_and_the_check(self):
        # A wrong ROOT must not let `--check` pass on nothing.
        shutil.rmtree(self.repo / "src")
        for args in ((), ("--check",)):
            r = self.run_checker(*args)
            self.assertEqual((r.returncode, r.stdout), (2, ""), args)
            self.assertIn("no source file under src", r.stderr)
            self.assertIn("Set ROOT and EXTENSIONS", r.stderr)

    def test_outside_a_git_repository_is_exit_2(self):
        bare = self.repo.parent / "not-a-repo"
        self.install(areas=["board"], into=bare)
        self.env["GIT_CEILING_DIRECTORIES"] = str(bare.parent)
        r = self.run_checker(cwd=bare)
        self.assertEqual(r.returncode, 2)
        self.assertIn("root of a git repository", r.stderr)


class TemplatePairTest(unittest.TestCase):
    def test_checker_and_overlay_agree_on_the_overlay_mark(self):
        pattern = re.compile(r'const OVERLAY_MARK = "([^"]+)"')
        marks = [pattern.search(path.read_text(encoding="utf-8")) for path in (CHECKER, OVERLAY)]
        self.assertTrue(all(marks), "both templates must declare OVERLAY_MARK")
        self.assertEqual(marks[0].group(1), marks[1].group(1))  # type: ignore[union-attr]


if __name__ == "__main__":
    unittest.main(verbosity=2)
