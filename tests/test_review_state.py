# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Content checks around a reviewer batch, in an unborn test checkout."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "plugins/coding/skills/change-review/scripts/review_state.py"
)


class ReviewStateTest(unittest.TestCase):
    def test_index_dirty_and_untracked_contents(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)

            def git(*args):
                subprocess.run(["git", *args], cwd=root, check=True)

            def snapshot():
                return subprocess.check_output([sys.executable, SCRIPT, root], cwd=root)

            git("init", "-q")
            file = root / "tracked file"
            file.write_text("base")
            git("add", "--", file.name)
            index = root / ".git/index"
            before = index.read_bytes()
            base = snapshot()
            self.assertEqual(base, snapshot())
            self.assertEqual(index.read_bytes(), before)
            file.write_text("one")
            dirty = snapshot()
            self.assertNotEqual(base, dirty)
            file.write_text("two")
            self.assertNotEqual(dirty, snapshot())
            git("add", "--", file.name)
            self.assertNotEqual(base, snapshot())
            other = root / "untracked"
            other.write_text("aaa")
            previous = snapshot()
            other.write_text("bbb")
            self.assertNotEqual(previous, snapshot())

    def test_missing_repository_fails_closed(self):
        with (
            tempfile.TemporaryDirectory() as d,
            self.assertRaises(subprocess.CalledProcessError),
        ):
            subprocess.check_output(
                [sys.executable, SCRIPT, Path(d) / "absent"], stderr=subprocess.PIPE
            )


if __name__ == "__main__":
    unittest.main()
