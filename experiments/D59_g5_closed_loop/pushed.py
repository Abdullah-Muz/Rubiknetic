"""D59 revision 5: the witness on a remote branch (review finding N2; DEVELOPMENT; UNSCORED; 2026-12-24).

``Remote(spec, store)``: ``spec`` = {url, branch, file} from the pinned form of the registered run; ``store`` = a bare git folder of its own, beside the attempt registry.
The working tree and the branches of the project are never touched.

  read()       asks the REMOTE for its head (``git ls-remote``), fetches it, and returns the file as it stands there, with every earlier version and
               the time of its commit. A branch that was rewritten since the last look is refused (the fetch is not forced)
  publish(b)   one commit with the new file, pushed without force; then ``read()`` again: only what the remote shows counts
  order(...)   from the versions: did every version only append; was a tour's beginning on the remote before its record was written; are the times possible

What this does not protect against stands in DESIGN_REVISION_5.md. In short: the owner of the remote can rewrite a branch and choose the dates of commits.
"""
from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime
from pathlib import Path

SKEW_S = 5.0                          # allowed difference between the time in a line and the time of its commit; same machine, whole seconds


class RemoteError(RuntimeError):
    """The remote cannot be reached, or does not show what it should."""


class Remote:
    def __init__(self, spec: dict, store: Path):
        self.url, self.branch, self.file, self.store = spec["url"], spec["branch"], spec["file"], Path(store)

    def git(self, *a, data: bytes | None = None) -> bytes:
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_AUTHOR_NAME": "run", "GIT_AUTHOR_EMAIL": "run@localhost", "GIT_COMMITTER_NAME": "run",
               "GIT_COMMITTER_EMAIL": "run@localhost"}
        try:
            r = subprocess.run(["git", "--git-dir", str(self.store), *a], input=data, capture_output=True, env=env, timeout=120)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise RemoteError(f"git {a[0]}: {type(e).__name__}") from e
        if r.returncode:
            raise RemoteError(f"git {a[0]}: {r.stderr.decode(errors='replace').strip()[-200:]}")
        return r.stdout

    def head(self) -> str | None:
        if not (self.store / "HEAD").exists():
            self.store.mkdir(parents=True, exist_ok=True)
            self.git("init", "--quiet", "--bare")
        got = self.git("ls-remote", self.url, f"refs/heads/{self.branch}").split()
        return got[0].decode() if got else None

    def read(self) -> dict | None:
        """{"commit", "bytes", "versions": [(commit, time, bytes)], oldest first}; None if the branch does not exist."""
        head = self.head()
        if head is None:
            return None
        self.git("fetch", "--quiet", "--no-tags", self.url, f"refs/heads/{self.branch}:refs/seen/{self.branch}")
        if self.git("rev-parse", f"refs/seen/{self.branch}").decode().strip() != head:
            raise RemoteError("the branch moved while it was read")
        versions = []
        for line in self.git("log", "--reverse", "--first-parent", "--format=%H %ct", head).decode().splitlines():
            c, t = line.split()
            versions.append((c, float(t), self.git("cat-file", "blob", f"{c}:{self.file}")))
        return {"commit": head, "bytes": versions[-1][2], "versions": versions}

    def publish(self, content: bytes) -> str:
        """Puts ``content`` on the branch and makes sure that the remote shows it. Returns the commit."""
        now = self.read()
        if now is not None and now["bytes"] == content:
            return now["commit"]
        if now is not None and not content.startswith(now["bytes"]):
            raise RemoteError("the witness on the remote holds lines that the local file does not have")
        blob = self.git("hash-object", "-w", "--stdin", data=content).decode().strip()
        tree = self.git("mktree", data=f"100644 blob {blob}\t{self.file}\n".encode()).decode().strip()
        commit = self.git("commit-tree", tree, *(["-p", now["commit"]] if now else []), "-m", "witness").decode().strip()
        self.git("push", "--quiet", self.url, f"{commit}:refs/heads/{self.branch}")
        seen = self.read()
        if seen is None or seen["commit"] != commit or seen["bytes"] != content:
            raise RemoteError("the remote does not show what was pushed")
        return commit


def store_of(registry: Path) -> Path:
    return Path(registry).with_name(Path(registry).stem + "_witness.git")


def seconds(text: str) -> float:
    return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


def order(versions: list[tuple], attempt_id: str) -> list[str]:
    """Problems with the way in which the file grew on the remote."""
    out, before, last, begin, kill = [], b"", 0.0, {}, set()
    for c, t, b in versions:
        if not b.startswith(before):
            return [f"witness commit {c[:10]} does not only append"]
        if t < last:
            out.append(f"witness commit {c[:10]} is older than the one before it")
        for x in map(json.loads, b[len(before):].splitlines()):
            if x["attempt_id"] != attempt_id:
                continue
            if seconds(x["time"]) > t + SKEW_S:
                out.append(f"witness commit {c[:10]} is older than a line in it")
            if x["kind"] == "begin":
                begin[x["tid"], x["start"]] = (c, t)
            elif x["kind"] == "record" and not x["late"]:
                was = begin.get((x["tid"], x["start"]))
                if was is None or was[0] == c or was[1] > seconds(x["time"]) + SKEW_S:
                    kill.add(x["tid"])
        before, last = b, t
    return out + [f"{tid}: its beginning was not on the remote before its record was written" for tid in sorted(kill)]
