"""D47 step 20 (DEVELOPMENT; UNSCORED): which code made a result? The commit, and every loaded file of this repository that differs from it."""
from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _git(*a: str) -> str:
    """git for this worktree, also in WSL, where the path in its .git file is a Windows path."""
    d = (REPO / ".git").read_text(encoding="utf-8").split(":", 1)[1].strip() if (REPO / ".git").is_file() else str(REPO / ".git")
    if d[1:3] == ":/" and not sys.platform.startswith("win"):
        d = f"/mnt/{d[0].lower()}{d[2:]}"
        d = d.replace("/mnt/c/Dev/", "/mnt/c/dev/")
    return subprocess.run(["git", f"--git-dir={d}", f"--work-tree={REPO}", *a], capture_output=True, text=True, check=True).stdout


def blob(data: bytes) -> str:
    """git's name of a text file; line ends as git stores them."""
    data = data.replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def code_state() -> dict:
    """{"commit", "clean", "differs"} for the Python files of this repository that are loaded now."""
    files = {Path(m.__file__).resolve() for m in list(sys.modules.values()) if getattr(m, "__file__", None)}
    files = sorted(f.relative_to(REPO).as_posix() for f in files if REPO in f.parents and f.suffix == ".py")
    commit = _git("rev-parse", "HEAD").strip()
    tree = {}
    for line in _git("ls-tree", "HEAD", "--", *files).splitlines():
        meta, name = line.split("\t", 1)
        tree[name] = meta.split()[2]
    differs = [f for f in files if tree.get(f) != blob((REPO / f).read_bytes())]
    return {"commit": commit, "clean": not differs, "differs": differs, "files": len(files)}
