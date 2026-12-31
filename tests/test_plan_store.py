#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Behavioral tests for scripts/plan-store and the two plan hooks.

The load-bearing claims, each pinned by a test:

  - capture is opt-in — no `[plans]` section means no file, ever;
  - the approved text comes from the file at `planFilePath`, NOT `tool_input.plan`
    (the user can edit a plan in the approval dialog; the draft field goes stale);
  - `approval: auto|human` is derived from `auto_approve`, with no cross-hook state;
  - plan-gate stays SILENT unless `auto_approve = true` — silence is what leaves the
    native dialog intact, so a chatty gate would be a real bug;
  - both hooks fail open on every malformed input a session could hand them.

Payload shapes below are the REAL ones, captured from a live Claude Code 2.1.207 rig —
not transcribed from the docs, which were wrong about this tool in both directions.

    uv run tests/test_plan_store.py
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
STORE = REPO_ROOT / "scripts" / "plan-store" / "plan_store.py"


def script_argv(script: Path, *args: str) -> list[str]:
    """argv launching a PEP 723 script the way its real consumer does.

    POSIX execs the file directly, keeping the executable bit and the `uv run`
    shebang under test. Windows CreateProcess cannot launch a shebang script at all
    (WinError 193), so go through `uv run` — the very interpreter the shebang names.

    Deliberately NOT bare `bash`: on Windows that name is ambiguous, and
    CreateProcess resolves it to WSL's System32\bash.exe at least as often as to
    Git Bash, which then fails with a UTF-16 diagnostic and exit 1 regardless of
    what shutil.which() reported.
    """
    if os.name != "nt":
        return [str(script), *args]
    return ["uv", "run", str(script), *args]
CAPTURE_HOOK = REPO_ROOT / "hooks" / "plan-capture" / "hook.py"
GATE_HOOK = REPO_ROOT / "hooks" / "plan-gate" / "hook.py"

_spec = importlib.util.spec_from_file_location("plan_store", STORE)
ps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ps)

PLAN_BODY = "# Add subtract to calc.py\n\n## Change\n\nAppend `subtract(a, b)`.\n"


class PlanStoreCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.state = self.base / "state"
        self.project = self.base / "proj"
        self.project.mkdir()
        # The harness's own plan file — capture must read THIS, not tool_input.plan.
        self.plan_file = self.base / "claude-plans" / "robust-shore.md"
        self.plan_file.parent.mkdir()
        self.plan_file.write_text(PLAN_BODY, encoding="utf-8")
        self.addCleanup(self.tmp.cleanup)

    def config(self, body: str) -> None:
        key = ps.project_key(ps.repo_root(self.project))
        target = self.state / key / "config.toml"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            f"root = {ps._lb.toml_str(str(self.project))}\n\n{body}", encoding="utf-8"
        )

    def payload(self, **over) -> dict:
        base = {
            "cwd": str(self.project),
            "hook_event_name": "PostToolUse",
            "tool_name": "ExitPlanMode",
            "session_id": "ade31e11-50f5-47eb-98ce-bb7d1ae1cbc4",
            "permission_mode": "plan",
            "tool_input": {
                "plan": "STALE PRE-EDIT DRAFT",
                "planFilePath": str(self.plan_file),
            },
        }
        base.update(over)
        return base

    def filed(self) -> list[Path]:
        return sorted(self.state.glob("*/plans/*.md"))

    # ── opt-in ──────────────────────────────────────────────────────────────

    def test_no_config_files_nothing(self) -> None:
        """No lightbridge config at all → the store is not this project's business."""
        self.assertIsNone(ps.capture(self.payload(), self.state))
        self.assertEqual(self.filed(), [])

    def test_no_plans_section_files_nothing(self) -> None:
        """Opt-in is by SECTION presence — a config without [plans] must stay untouched."""
        self.config("[docs-index]\nenabled = true\n")
        self.assertIsNone(ps.capture(self.payload(), self.state))
        self.assertEqual(self.filed(), [])

    def test_enabled_false_files_nothing(self) -> None:
        self.config("[plans]\nenabled = false\n")
        self.assertIsNone(ps.capture(self.payload(), self.state))
        self.assertEqual(self.filed(), [])

    # ── the artifact ────────────────────────────────────────────────────────

    def test_capture_writes_the_approved_plan(self) -> None:
        self.config("[plans]\nenabled = true\n")
        target = ps.capture(self.payload(), self.state)
        self.assertIsNotNone(target)
        meta, body = ps.parse_frontmatter(target.read_text(encoding="utf-8"))

        # Body is the APPROVED file, never the stale draft field.
        self.assertIn("Append `subtract(a, b)`.", body)
        self.assertNotIn("STALE PRE-EDIT DRAFT", body)

        self.assertEqual(meta["status"], "approved")
        self.assertEqual(meta["harness"], "claude-code")
        self.assertEqual(meta["project"], str(ps.repo_root(self.project)))
        self.assertEqual(meta["source"], str(self.plan_file))
        self.assertEqual(meta["session"], "ade31e11-50f5-47eb-98ce-bb7d1ae1cbc4")

    def test_slug_comes_from_the_plan_title(self) -> None:
        self.config("[plans]\nenabled = true\n")
        target = ps.capture(self.payload(), self.state)
        self.assertTrue(target.stem.endswith("add-subtract-to-calc-py"), target.stem)

    def test_draft_is_the_fallback_when_plan_file_is_gone(self) -> None:
        """planFilePath unreadable → fall back to tool_input.plan rather than lose the plan."""
        self.config("[plans]\nenabled = true\n")
        payload = self.payload()
        payload["tool_input"]["planFilePath"] = str(self.base / "vanished.md")
        target = ps.capture(payload, self.state)
        self.assertIsNotNone(target)
        _meta, body = ps.parse_frontmatter(target.read_text(encoding="utf-8"))
        self.assertIn("STALE PRE-EDIT DRAFT", body)

    def test_empty_plan_files_nothing(self) -> None:
        self.config("[plans]\nenabled = true\n")
        payload = self.payload(tool_input={"plan": "", "planFilePath": ""})
        self.assertIsNone(ps.capture(payload, self.state))

    def test_two_plans_same_minute_do_not_clobber(self) -> None:
        self.config("[plans]\nenabled = true\n")
        first = ps.capture(self.payload(), self.state)
        second = ps.capture(self.payload(), self.state)
        self.assertNotEqual(first, second)
        self.assertEqual(len(self.filed()), 2)

    # ── approval provenance (derived, not passed between hooks) ─────────────

    def test_approval_human_when_auto_approve_off(self) -> None:
        self.config("[plans]\nauto_approve = false\n")
        target = ps.capture(self.payload(), self.state)
        meta, _ = ps.parse_frontmatter(target.read_text(encoding="utf-8"))
        self.assertEqual(meta["approval"], "human")

    def test_approval_auto_when_auto_approve_on(self) -> None:
        """auto_approve on ⇒ the gate always bypassed ⇒ the approval WAS automatic.

        Derived from config, so there is no marker file to leak or garbage-collect.
        """
        self.config("[plans]\nauto_approve = true\n")
        target = ps.capture(self.payload(), self.state)
        meta, _ = ps.parse_frontmatter(target.read_text(encoding="utf-8"))
        self.assertEqual(meta["approval"], "auto")

    # ── lifecycle ───────────────────────────────────────────────────────────

    def test_status_transition_preserves_body(self) -> None:
        self.config("[plans]\nenabled = true\n")
        ps.capture(self.payload(), self.state)
        env = {**os.environ, ps.STATE_DIR_ENV: str(self.state)}
        proc = subprocess.run(
            script_argv(STORE, "status", "latest", "landed"),
            cwd=self.project, capture_output=True, text=True, encoding="utf-8", env=env, timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("approved → landed", proc.stdout)
        meta, body = ps.parse_frontmatter(self.filed()[0].read_text(encoding="utf-8"))
        self.assertEqual(meta["status"], "landed")
        self.assertIn("Append `subtract(a, b)`.", body)

    def test_unknown_state_is_refused(self) -> None:
        self.config("[plans]\nenabled = true\n")
        ps.capture(self.payload(), self.state)
        env = {**os.environ, ps.STATE_DIR_ENV: str(self.state)}
        proc = subprocess.run(
            script_argv(STORE, "status", "latest", "shipped"),
            cwd=self.project, capture_output=True, text=True, encoding="utf-8", env=env, timeout=60,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn("unknown state", proc.stderr)

    def test_list_json_reports_the_plan(self) -> None:
        self.config("[plans]\nenabled = true\n")
        ps.capture(self.payload(), self.state)
        env = {**os.environ, ps.STATE_DIR_ENV: str(self.state)}
        proc = subprocess.run(
            script_argv(STORE, "list", "--json"),
            cwd=self.project, capture_output=True, text=True, encoding="utf-8", env=env, timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        rows = json.loads(proc.stdout)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "approved")
        self.assertEqual(rows[0]["title"], "Add subtract to calc.py")


class PlanGateCase(unittest.TestCase):
    """The gate must be silent by default — silence is what preserves the native dialog."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.state = self.base / "state"
        self.project = self.base / "proj"
        self.project.mkdir()
        self.addCleanup(self.tmp.cleanup)

    def config(self, body: str) -> None:
        key = ps.project_key(ps.repo_root(self.project))
        target = self.state / key / "config.toml"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            f"root = {ps._lb.toml_str(str(self.project))}\n\n{body}", encoding="utf-8"
        )

    def run_gate(self, payload: str) -> subprocess.CompletedProcess:
        env = {**os.environ, ps.STATE_DIR_ENV: str(self.state)}
        return subprocess.run(
            script_argv(GATE_HOOK), input=payload, cwd=self.project,
            capture_output=True, text=True, encoding="utf-8", env=env, timeout=60,
        )

    def payload(self) -> str:
        return json.dumps({
            "cwd": str(self.project),
            "hook_event_name": "PreToolUse",
            "tool_name": "ExitPlanMode",
            "tool_input": {"plan": "# Plan", "planFilePath": "/tmp/p.md"},
        })

    def test_silent_without_config(self) -> None:
        proc = self.run_gate(self.payload())
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), "")

    def test_silent_when_auto_approve_absent(self) -> None:
        """The DEFAULT. A [plans] section alone must never bypass the gate."""
        self.config("[plans]\nenabled = true\n")
        proc = self.run_gate(self.payload())
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), "")

    def test_silent_when_auto_approve_false(self) -> None:
        self.config("[plans]\nauto_approve = false\n")
        proc = self.run_gate(self.payload())
        self.assertEqual(proc.stdout.strip(), "")

    def test_allows_when_auto_approve_true(self) -> None:
        self.config("[plans]\nauto_approve = true\n")
        proc = self.run_gate(self.payload())
        self.assertEqual(proc.returncode, 0)
        out = json.loads(proc.stdout)["hookSpecificOutput"]
        self.assertEqual(out["hookEventName"], "PreToolUse")
        self.assertEqual(out["permissionDecision"], "allow")
        # `updatedInput` is required alongside `allow` for interaction-gated tools.
        self.assertEqual(out["updatedInput"]["planFilePath"], "/tmp/p.md")

    def test_enabled_false_beats_auto_approve(self) -> None:
        self.config("[plans]\nenabled = false\nauto_approve = true\n")
        proc = self.run_gate(self.payload())
        self.assertEqual(proc.stdout.strip(), "")


class BackfillCase(unittest.TestCase):
    """Recovering approved plans from Claude Code's transcripts.

    The transcript's `cwd` field is what makes this tractable: the two project-key
    encodings DIFFER (Claude Code collapses `_`→`-`, lightbridge preserves `_`), so
    decoding a transcript's directory name back to a path is lossy. Reading `cwd` out
    of the record sidesteps that entirely — and `test_cwd_beats_the_lossy_dir_name`
    pins it, because a future refactor to dir-name parsing would silently mis-file.
    """

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.state = self.base / "state"
        self.projects = self.base / "cc-projects"
        # An underscore in the path is the whole point — it is what the two encodings
        # disagree about.
        self.project = self.base / "my_proj"
        self.project.mkdir()
        self.plan_file = self.base / "claude-plans" / "silly-fox.md"
        self.plan_file.parent.mkdir()
        self.plan_file.write_text(PLAN_BODY, encoding="utf-8")
        self.addCleanup(self.tmp.cleanup)

    def config(self, body: str = "[plans]\nenabled = true\n") -> None:
        key = ps.project_key(ps.repo_root(self.project))
        target = self.state / key / "config.toml"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            f"root = {ps._lb.toml_str(str(self.project))}\n\n{body}", encoding="utf-8"
        )

    def transcript(self, *, approved: bool, source: Path | None = None) -> None:
        """A minimal two-record transcript: the ExitPlanMode call, then its result."""
        source = source or self.plan_file
        # Claude Code's OWN key encoding — underscores collapsed to dashes. Deliberately
        # NOT lightbridge's encoding, so a dir-name-decoding implementation would fail.
        # The drive colon and native separator go too, or the "key" would be a nested
        # path rather than one flat directory name on Windows.
        cc_key = str(self.project)
        if len(cc_key) > 1 and cc_key[1] == ":":  # Windows drive letter
            cc_key = cc_key[0] + cc_key[2:]
        cc_key = cc_key.replace(os.sep, "-").replace("/", "-").replace("_", "-")
        d = self.projects / cc_key
        d.mkdir(parents=True, exist_ok=True)
        result = (
            "User has approved your plan. You can now start coding."
            if approved
            else "The user doesn't want to proceed with this tool use."
        )
        records = [
            {
                "type": "assistant",
                "cwd": str(self.project),
                "sessionId": "sess-1",
                "timestamp": "2026-07-01T03:30:00.000Z",
                "message": {
                    "content": [
                        {
                            "type": "tool_use",
                            "id": "toolu_1",
                            "name": "ExitPlanMode",
                            "input": {"plan": "DRAFT", "planFilePath": str(source)},
                        }
                    ]
                },
            },
            {
                "type": "user",
                "message": {
                    "content": [
                        {"type": "tool_result", "tool_use_id": "toolu_1", "content": result}
                    ]
                },
            },
        ]
        (d / "sess-1.jsonl").write_text(
            "\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8"
        )

    def run_backfill(self, dry_run: bool = False) -> dict:
        return ps.backfill(self.state, dry_run=dry_run, projects_dir=self.projects)

    def test_approved_plan_is_recovered(self) -> None:
        self.config()
        self.transcript(approved=True)
        result = self.run_backfill()
        self.assertEqual(len(result["filed"]), 1)
        meta, body = ps.parse_frontmatter(result["filed"][0].read_text(encoding="utf-8"))
        self.assertIn("Append `subtract(a, b)`.", body)
        self.assertEqual(meta["status"], "approved")
        self.assertEqual(meta["backfilled"], "true")
        self.assertEqual(meta["approval"], "human")
        # The sha at approval time is NOT recoverable — must not claim today's.
        self.assertEqual(meta["git"], "unknown (backfilled)")
        # Filed under the ORIGINAL approval time (UTC in transcript → local here).
        self.assertTrue(meta["created"].startswith("2026-07-01"), meta["created"])

    def test_cwd_beats_the_lossy_dir_name(self) -> None:
        """The filed plan must land under the project's REAL path, underscore intact."""
        self.config()
        self.transcript(approved=True)
        result = self.run_backfill()
        meta, _ = ps.parse_frontmatter(result["filed"][0].read_text(encoding="utf-8"))
        # repo_root() resolves symlinks (macOS /var → /private/var), so compare resolved.
        self.assertEqual(meta["project"], str(ps.repo_root(self.project)))
        self.assertIn("my_proj", str(result["filed"][0]))  # not "my-proj" — the real claim

    def test_rejected_plan_is_not_recovered(self) -> None:
        """Same approval contract as the live hook: only what the human said yes to."""
        self.config()
        self.transcript(approved=False)
        result = self.run_backfill()
        self.assertEqual(result["filed"], [])
        self.assertEqual(result["approved_total"], 0)

    def test_opt_in_is_honored(self) -> None:
        """No [plans] section → reported as skipped, never silently created."""
        self.transcript(approved=True)
        result = self.run_backfill()
        self.assertEqual(result["filed"], [])
        self.assertEqual(result["skipped"], {str(ps.repo_root(self.project)): 1})

    def test_backfill_is_idempotent(self) -> None:
        self.config()
        self.transcript(approved=True)
        self.assertEqual(len(self.run_backfill()["filed"]), 1)
        second = self.run_backfill()
        self.assertEqual(second["filed"], [])
        self.assertEqual(second["already"], 1)

    def test_dry_run_writes_nothing(self) -> None:
        self.config()
        self.transcript(approved=True)
        result = self.run_backfill(dry_run=True)
        self.assertEqual(len(result["filed"]), 1)
        self.assertEqual(list(self.state.glob("*/plans/*.md")), [])

    def test_missing_project_is_named_not_counted_as_lost(self) -> None:
        """A moved/deleted repo is a fixable cause — it must be named, not lumped in."""
        self.config()
        self.transcript(approved=True)
        gone = self.base / "vanished"
        raw = (self.projects).glob("*/sess-1.jsonl")
        # The transcript is JSON, so paths sit there escaped — on Windows that means
        # doubled separators. Swap the encoded forms, not the raw ones.
        old, new = json.dumps(str(self.project))[1:-1], json.dumps(str(gone))[1:-1]
        for f in raw:
            f.write_text(
                f.read_text(encoding="utf-8").replace(old, new),
                encoding="utf-8",
            )
        result = self.run_backfill()
        self.assertEqual(result["filed"], [])
        self.assertEqual(result["gone_project"], [str(gone)])
        self.assertEqual(result["gone_content"], 0)

    def test_draft_rescues_a_deleted_plan_file(self) -> None:
        """Plan file gone from ~/.claude/plans, but the transcript kept a copy."""
        self.config()
        self.transcript(approved=True, source=self.base / "deleted.md")
        result = self.run_backfill()
        self.assertEqual(len(result["filed"]), 1)
        _meta, body = ps.parse_frontmatter(result["filed"][0].read_text(encoding="utf-8"))
        self.assertIn("DRAFT", body)

    def test_torn_transcript_line_does_not_sink_the_scan(self) -> None:
        self.config()
        self.transcript(approved=True)
        f = next(self.projects.glob("*/sess-1.jsonl"))
        f.write_text("{not json\n" + f.read_text(encoding="utf-8"), encoding="utf-8")
        self.assertEqual(len(self.run_backfill()["filed"]), 1)


class MessagingCase(unittest.TestCase):
    """`list` / `show` must NAME the project they looked in.

    "No plans for this project" cannot be told apart from "you are standing in the wrong
    directory" — and the wrong directory is the likelier cause. A real agent misread this
    and nearly filed a false negative against working code.
    """

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.elsewhere = Path(self.tmp.name) / "elsewhere"
        self.elsewhere.mkdir()
        self.addCleanup(self.tmp.cleanup)

    def run_store(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            script_argv(STORE, *args), cwd=self.elsewhere,
            capture_output=True, text=True, encoding="utf-8", timeout=60,
        )

    def test_list_names_the_project(self) -> None:
        proc = self.run_store("list")
        self.assertEqual(proc.returncode, 0)
        self.assertIn(str(self.elsewhere), proc.stdout)

    def test_show_names_the_project(self) -> None:
        proc = self.run_store("show")
        self.assertEqual(proc.returncode, 1)
        self.assertIn(str(self.elsewhere), proc.stderr)


class FailOpenCase(unittest.TestCase):
    """Neither hook may ever break a session, whatever it is handed."""

    def run_hook(self, hook: Path, payload: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            script_argv(hook), input=payload, capture_output=True, text=True, encoding="utf-8", timeout=60
        )

    def test_hooks_survive_garbage(self) -> None:
        for hook in (CAPTURE_HOOK, GATE_HOOK):
            for payload in ("", "not json", "[]", "{}", '{"cwd": null}'):
                with self.subTest(hook=hook.parent.name, payload=payload):
                    proc = self.run_hook(hook, payload)
                    self.assertEqual(proc.returncode, 0, proc.stderr)


class DraftCase(unittest.TestCase):
    """Each call starts a new CLI process, with no real user state."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.project = self.root / "project with spaces"
        self.project.mkdir()
        self.state = self.root / "state"
        self.plans = self.state / ps.project_key(self.project) / "plans"

    def cli(self, *args, project=None, body="", code=0) -> Any:
        """Return the command’s JSON value on success, or the expected diagnostic."""
        result = subprocess.run(
            script_argv(
                STORE,
                "--state-dir",
                str(self.state),
                "draft",
                "--project",
                str(project or self.project),
                *args,
            ),
            input=body,
            check=False,
            text=True,
            encoding="utf-8",
            cwd=self.root,
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, code, result.stderr or result.stdout)
        if code:
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        return json.loads(result.stdout)

    def new(self, harness="openclaw", **kwargs):
        return self.cli(
            "new", "--harness", harness, "--session", "session-1", body=PLAN_BODY, **kwargs
        )

    def act(self, action, draft, **kwargs):
        return self.cli(action, draft["id"], "--expect", draft["token"], **kwargs)

    def configure(self, text):
        self.plans.parent.mkdir(parents=True, exist_ok=True)
        (self.plans.parent / "config.toml").write_text(text, encoding="utf-8")

    def test_drafts_are_private_by_default_and_not_history(self):
        first = self.new()
        second = self.new()
        self.assertNotEqual(first["id"], second["id"])
        path = self.plans / "drafts" / (first["id"] + ".md")
        self.assertEqual(Path(first["path"]), path)
        self.assertFalse((self.plans.parent / "config.toml").exists())
        self.assertEqual(ps.plan_files(self.project, self.state), [])
        self.assertEqual(len(self.cli("list")), 2)
        self.assertEqual(self.cli("show", first["id"])["body"], PLAN_BODY)
        self.assertEqual(first["revision"], 1)
        if os.name != "nt":
            self.assertEqual(path.stat().st_mode & 0o077, 0)

    def test_review_must_match_the_last_presented_text(self):
        original = self.new()
        current = self.act("revise", original, body="# Revised\n\nCheck again.\n")
        self.assertEqual(current["id"], original["id"])
        self.assertEqual(current["revision"], 2)
        self.assertEqual(current["path"], original["path"])
        for action in ("approve", "revise", "pause", "discard"):
            with self.subTest(action=action):
                self.assertIn("stale", self.act(action, original, body=PLAN_BODY, code=1))
        paused = self.act("pause", current)
        self.assertEqual(self.cli("list")[0]["status"], "paused")
        self.assertIn("paused", self.act("approve", paused, code=1))
        resumed = self.act("resume", paused)
        self.assertEqual(resumed["status"], "draft")
        self.assertNotEqual(resumed["token"], current["token"])
        path = Path(resumed["path"])
        path.write_text(path.read_text(encoding="utf-8") + "Manual edit\n", encoding="utf-8")
        self.assertIn("stale", self.act("approve", resumed, code=1))
        self.assertIn("Manual edit", self.cli("show", original["id"])["body"])

    def test_no_archive_and_discard(self):
        for config in ("", "[plans]\nenabled = false\n"):
            with self.subTest(config=config):
                self.configure(config)
                draft = self.new()
                self.assertFalse(draft["archive_enabled"])
                self.assertIsNone(self.act("approve", draft)["archive"])
                self.act("discard", self.new())
                self.assertEqual(self.cli("list"), [])
                self.assertEqual(ps.plan_files(self.project, self.state), [])

    def test_utf8_stdin_and_invalid_config_do_not_depend_on_console_encoding(self):
        from unittest.mock import patch

        body = "# รายการ 💡\n\nตรวจสอบ\n"
        with patch.dict(os.environ, {"PYTHONIOENCODING": "cp1252"}):
            saved = self.cli("new", "--harness", "openclaw", body=body)
        self.assertEqual(saved["body"], body)
        self.configure("[plans]\n")
        (self.plans.parent / "config.toml").write_bytes(b"[plans]\n#\xff")
        second = self.new()
        self.assertIsNone(second["archive_enabled"])
        self.assertIn("invalid project config", self.act("approve", second, code=1))
        self.assertTrue(Path(second["path"]).is_file())

    def test_rejected_input_cannot_overwrite_a_draft(self):
        draft = self.new()
        for ident in ("latest", "../outside", draft["id"][:10]):
            self.cli("show", ident, code=1)
        self.act("revise", draft, body=" \n", code=1)
        self.configure("[plans\n")
        self.act("approve", draft, code=1)
        self.assertTrue(Path(draft["path"]).is_file())
        self.assertEqual(ps.plan_files(self.project, self.state), [])

    def test_competing_revisions_cannot_both_win(self):
        from concurrent.futures import ThreadPoolExecutor

        draft = self.new()

        def revise(title):
            return subprocess.run(
                script_argv(
                    STORE,
                    "--state-dir",
                    str(self.state),
                    "draft",
                    "revise",
                    draft["id"],
                    "--expect",
                    draft["token"],
                ),
                input=f"# {title}\n",
                text=True,
                encoding="utf-8",
                cwd=self.project,
                timeout=60,
                capture_output=True,
                check=False,
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = sorted(pool.map(revise, ("A", "B")), key=lambda r: r.returncode)
        self.assertEqual([r.returncode for r in results], [0, 1], results)
        self.assertIn("stale", results[1].stderr)
        saved = self.cli("show", draft["id"])
        self.assertEqual(saved["revision"], 2)
        self.assertEqual(saved["body"], json.loads(results[0].stdout)["body"])

    def test_archive_failure_does_not_consume_the_draft(self):
        from unittest.mock import patch

        self.configure("[plans]\n")
        draft = self.new()
        path = Path(draft["path"])
        original = path.read_bytes()
        args = ps.parse_args(
            [
                "--state-dir",
                str(self.state),
                "draft",
                "--project",
                str(self.project),
                "approve",
                draft["id"],
                "--expect",
                draft["token"],
            ]
        )
        with patch("os.link", side_effect=OSError("no space")), self.assertRaises(OSError):
            ps.run_draft(args)
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(ps.plan_files(self.project, self.state), [])
        self.configure("[plans]\nenabled = false\n")
        self.assertIn("stale", self.act("approve", draft, code=1))
        self.assertEqual(path.read_bytes(), original)
        self.configure("[plans]\n")
        self.assertTrue(Path(self.act("approve", draft)["archive"]).is_file())

    def test_interrupted_retirement_does_not_duplicate_approval(self):
        draft = self.new()
        self.configure("[plans]\n")
        current = self.cli("show", draft["id"])
        original = Path(current["path"]).read_bytes()
        archive = Path(self.act("approve", current)["archive"])
        # Reproduce interruption between publishing history and removing its source.
        Path(draft["path"]).write_bytes(original)
        later = archive.with_name("2000-01-01_1200_" + archive.name.split("_", 2)[2])
        archive.rename(later)
        self.assertIn("already archived", self.act("approve", current, code=1))
        self.assertIn("already archived", self.act("revise", current, body=PLAN_BODY, code=1))
        self.act("discard", current)
        self.assertEqual(ps.plan_files(self.project, self.state), [later])

    def test_a_draft_must_name_a_known_harness(self):
        # No default: a draft that does not say who wrote it would be mislabelled.
        for args in (("new",), ("new", "--harness", "claude-code")):
            with self.subTest(args=args):
                self.assertIn("--harness", self.cli(*args, body=PLAN_BODY, code=2))
        self.assertEqual(self.cli("list"), [])

    def test_the_writing_harness_stays_with_the_plan(self):
        self.configure("[plans]\nenabled = true\n")
        ours = self.new(harness="pi-roam")
        theirs = self.new()
        self.assertEqual(ours["harness"], "pi-roam")
        self.assertEqual(
            {row["id"]: row["harness"] for row in self.cli("list")},
            {ours["id"]: "pi-roam", theirs["id"]: "openclaw"},
        )
        revised = self.act("revise", ours, body="# Revised\n\nCheck again.\n")
        self.assertEqual(revised["harness"], "pi-roam")
        archive = Path(self.act("approve", revised)["archive"])
        meta, _ = ps.parse_frontmatter(archive.read_text(encoding="utf-8"))
        self.assertEqual((meta["harness"], meta["approval"]), ("pi-roam", "human"))
        env = {**os.environ, ps.STATE_DIR_ENV: str(self.state)}
        for flags, shown in ((("--json",), '"harness": "pi-roam"'), ((), "  pi-roam  ")):
            listed = subprocess.run(
                script_argv(STORE, "list", *flags),
                cwd=self.project, capture_output=True, text=True, encoding="utf-8", env=env, timeout=60,
            )
            self.assertEqual(listed.returncode, 0, listed.stderr)
            self.assertIn(shown, listed.stdout)

    def test_origin_and_harness_metadata_cannot_be_injected(self):
        self.cli(
            "new", "--harness", "openclaw", "--session", "one\n---\nstatus: approved",
            body=PLAN_BODY, code=1,
        )
        self.assertEqual(self.cli("list"), [])
        draft = self.new()
        path = Path(draft["path"])
        path.write_text(
            path.read_text(encoding="utf-8").replace("harness: openclaw", "harness: other"),
            encoding="utf-8",
        )
        self.cli("show", draft["id"], code=1)
        self.act("discard", draft, code=1)
        self.assertTrue(path.is_file())

    def test_lb_move_keeps_origin_but_needs_a_new_decision(self):
        import sys
        from importlib import import_module
        from unittest.mock import patch

        tools = REPO_ROOT / "scripts" / "lightbridge"
        with patch.object(sys, "path", [str(tools), *sys.path]):
            mv = import_module("lb_mv")

        self.configure(f"root = {json.dumps(str(self.project))}\n[plans]\n")
        saved = self.new()
        moved = self.root / "relocated"
        registry = self.root / "repos.toml"
        with patch.dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root)):
            plan = mv.plan_mv(str(self.project), str(moved), self.state, registry)
            self.assertEqual(plan["errors"], [])
            mv.apply_mv(plan, self.state, registry)

        self.assertEqual(self.cli("list", project=moved)[0]["id"], saved["id"])
        self.assertIn("stale", self.act("approve", saved, project=moved, code=1))
        fresh = self.cli("show", saved["id"], project=moved)
        self.assertEqual(fresh["checkout"], str(self.project))
        self.assertEqual(fresh["project"], str(moved))
        self.assertEqual(fresh["body"], saved["body"])
        approved = self.act("approve", fresh, project=moved)
        meta, _ = ps.parse_frontmatter(Path(approved["archive"]).read_text(encoding="utf-8"))
        self.assertEqual(meta["project"], str(moved))
        self.assertEqual(meta["checkout"], str(self.project))

    def test_key_collision_and_bad_siblings_do_not_hide_valid_drafts(self):
        one, two = self.root / "a-b", self.root / "a" / "b"
        one.mkdir()
        two.mkdir(parents=True)
        self.assertEqual(ps.project_key(one), ps.project_key(two))
        key = self.state / ps.project_key(one)
        key.mkdir(parents=True)
        (key / "config.toml").write_text(
            f"root = {json.dumps(str(one))}\n[plans]\n", encoding="utf-8"
        )
        first, second = self.new(project=one), self.new(project=two)
        self.assertTrue(first["archive_enabled"])
        self.assertIsNone(second["archive_enabled"])
        (Path(first["path"]).parent / "damaged.md").write_text("broken", encoding="utf-8")
        for project, own, foreign in ((one, first, second), (two, second, first)):
            with self.subTest(project=project):
                self.assertEqual([r["id"] for r in self.cli("list", project=project)], [own["id"]])
                self.cli("show", foreign["id"], project=project, code=1)
                self.act("discard", foreign, project=project, code=1)
                self.assertEqual(self.cli("show", own["id"], project=project)["body"], PLAN_BODY)

    def test_missing_neighbour_does_not_transfer_ownership(self):
        one, two = self.root / "a-b", self.root / "a" / "b"
        one.mkdir()
        two.mkdir(parents=True)
        other = self.new(project=two)
        two.rename(self.root / "unrelated")
        key = self.state / ps.project_key(one)
        (key / "config.toml").write_text(
            f"root = {json.dumps(str(one))}\n[plans]\n", encoding="utf-8"
        )
        self.assertEqual(self.cli("list", project=one), [])
        self.cli("show", other["id"], project=one, code=1)
        self.assertTrue(Path(other["path"]).is_file())

    def test_move_repair_merges_drafts_created_before_and_after_rename(self):
        import sys
        from importlib import import_module
        from unittest.mock import patch

        tools = REPO_ROOT / "scripts" / "lightbridge"
        with patch.object(sys, "path", [str(tools), *sys.path]):
            mv = import_module("lb_mv")
        self.configure(f"root = {json.dumps(str(self.project))}\n[plans]\n")
        before = self.new()
        moved = self.project.rename(self.root / "moved")
        after = self.new(project=moved)
        registry = self.root / "repos.toml"
        with patch.dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root)):
            plan = mv.plan_mv(str(self.project), str(moved), self.state, registry)
            self.assertEqual(plan["errors"], [])
            mv.apply_mv(plan, self.state, registry)
        self.assertEqual(
            {r["id"] for r in self.cli("list", project=moved)}, {before["id"], after["id"]}
        )

    def test_repair_back_to_a_previous_key_preserves_both_drafts(self):
        import sys
        from importlib import import_module
        from unittest.mock import patch

        tools = REPO_ROOT / "scripts" / "lightbridge"
        with patch.object(sys, "path", [str(tools), *sys.path]):
            mv = import_module("lb_mv")

        def move(old, new):
            registry = self.root / "repos.toml"
            with patch.dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root)):
                plan = mv.plan_mv(str(old), str(new), self.state, registry)
                self.assertEqual(plan["errors"], [])
                mv.apply_mv(plan, self.state, registry)

        self.configure(f"root = {json.dumps(str(self.project))}\n[plans]\n")
        original = self.new()
        interim = self.root / "interim"
        move(self.project, interim)
        interim.rename(self.project)
        recent = self.new()
        move(interim, self.project)
        self.assertEqual({r["id"] for r in self.cli("list")}, {original["id"], recent["id"]})

    def test_equivalent_root_spelling_keeps_archive_enabled(self):
        from unittest.mock import patch

        self.configure(f'root = "~/{self.project.name}"\n[plans]\n')
        with patch.dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root)):
            draft = self.new()
            self.assertTrue(draft["archive_enabled"])

    def test_linked_worktrees_share_drafts_not_the_rest_of_lightbridge(self):
        def git(*args):
            return subprocess.check_output(
                ["git", "-C", str(self.project), *args], text=True, encoding="utf-8"
            ).strip()

        git("init", "-q", "-b", "main")
        git(
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "-c",
            "commit.gpgSign=false",
            "commit",
            "-qm",
            "base",
            "--allow-empty",
        )
        linked = self.root / "other checkout"
        git("worktree", "add", "-qb", "topic", str(linked))
        nested = linked / "subdir"
        nested.mkdir()
        self.configure("[plans]\nauto_approve = true\n")
        from_main = self.new()
        self.assertEqual(self.cli("show", from_main["id"], project=nested)["body"], PLAN_BODY)
        draft = self.new(project=nested)
        revised = self.act("revise", draft, body="# New title\n\nVerify: ✓\n")
        self.assertEqual(revised["checkout"], str(linked))
        self.assertEqual(revised["branch"], "topic")
        self.assertEqual(revised["base"], git("rev-parse", "HEAD"))
        self.assertEqual(revised["project"], str(self.project))
        self.assertEqual(ps.repo_root(nested), linked)
        self.assertIsNone(ps.opted_in(nested, self.state))
        self.assertTrue(revised["archive_enabled"])
        receipt = self.act("approve", revised, project=linked)
        archive = Path(receipt["archive"])
        self.assertEqual(archive.parent, self.plans)
        meta, body = ps.parse_frontmatter(archive.read_text(encoding="utf-8"))
        self.assertEqual(body, "# New title\n\nVerify: ✓\n")
        self.assertEqual(meta["status"], "approved")
        self.assertEqual(meta["harness"], "openclaw")
        self.assertEqual(meta["approval"], "human")
        self.assertEqual(meta["session"], "session-1")
        self.assertEqual(meta["revision"], "2")
        self.assertEqual(meta["id"], draft["id"])
        self.assertEqual(ps.resolve(self.project, "latest", self.state), archive)
        self.assertEqual(ps.plan_files(linked, self.state), [])
        self.assertEqual([d["id"] for d in self.cli("list")], [from_main["id"]])
        self.act("approve", revised, code=1)
        self.assertEqual(len(ps.plan_files(self.project, self.state)), 1)
        self.assertEqual(git("status", "--porcelain"), "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
