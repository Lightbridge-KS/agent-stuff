#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Fingerprint a checkout around a batch of inspect-only reviews, without refreshing its index."""

import argparse
import hashlib
import os
import stat
import subprocess
import sys
from pathlib import Path


def fingerprint(root: Path) -> str:
    def git(*args: str) -> bytes:
        return subprocess.check_output(
            ["git", "--no-optional-locks", "-C", root, *args],
            env={**os.environ, "GIT_LITERAL_PATHSPECS": "1"},
        )

    if git("rev-parse", "--show-prefix") != b"\n":
        raise ValueError("pass the repository root")
    state = hashlib.sha256()

    def add(data: bytes) -> None:
        state.update(len(data).to_bytes(8, "big"))
        state.update(data)

    # Porcelain v2 records the branch and HEAD, including an unborn branch.
    add(git("status", "--porcelain=v2", "--branch", "--untracked-files=all", "-z"))
    add(git("ls-files", "--stage", "-z"))
    dirty = git("ls-files", "--modified", "--others", "--exclude-standard", "-z")
    for raw in sorted(set(dirty.split(b"\0")) - {b""}):
        add(raw)
        path = root / os.fsdecode(raw)
        # Do not follow a symlink that replaced a tracked parent directory.
        if any(p.is_symlink() for p in path.parents if p.is_relative_to(root)):
            add(b"replaced parent")
            continue
        try:
            mode = path.lstat().st_mode
        except (FileNotFoundError, NotADirectoryError):
            add(b"absent")
            continue
        add(str(mode).encode())
        if stat.S_ISREG(mode):
            with path.open("rb") as stream:
                add(hashlib.file_digest(stream, "sha256").digest())
        elif stat.S_ISLNK(mode):
            add(os.fsencode(os.readlink(path)))
        elif not stat.S_ISDIR(mode):
            raise ValueError("unsupported special file in review scope")
    return state.hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    try:
        print(fingerprint(parser.parse_args().repository.resolve(strict=True)))
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        sys.exit(f"cannot verify review state: {exc}")
