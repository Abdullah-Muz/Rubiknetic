"""D59 revision 7: the witness on a remote branch (review findings N2, S1 to S3, T1; DEVELOPMENT; UNSCORED; 2026-12-24).

``Remote(spec, store)``: ``spec`` = {url, branch, file} from the pinned form of the registered run; ``store`` = a bare git folder of its own, beside the attempt registry.
The working tree and the branches of the project are never touched.

  read()       asks the REMOTE for its head (``git ls-remote``), fetches it, and returns the file as it stands there, with every earlier version and
               the time of its commit. A branch that was rewritten since the last look is refused (the fetch is not forced)
  publish(b)   one commit with the new file, pushed without force; then ``read()`` again: only what the remote shows counts
  order(...)   from the versions: did every version only append; was a tour's beginning on the remote before its record was written, and every plan that came out of a pause; are the times possible

Git's own settings cannot send the pinned address elsewhere (S1): git gets a fixed environment of its own, without the settings of the user and of the system; the settings of the
bare folder are written anew before every command; and before each look or push git is asked which settings it uses and which address it would really call. Credentials come
only from the helper named in the variable D59_CREDENTIAL_HELPER: it can give a password, not an address.

What git hands over is not believed (T1): the walk starts at the head that the REMOTE names, and every commit, folder and file on it must have the SHA-1 that names it. So neither replaced
objects (``refs/replace``), nor grafts, nor a shortened history, nor a changed object file in the bare folder can show other lines than the remote holds.

A failure of the network is bridged by the runner: TRIES tries, WAIT_S seconds apart, each failure is a line in the witness (S2).

What this does not protect against stands in DESIGN_REVISION_5.md. In short: the owner of the remote can rewrite a branch and choose the dates of commits.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import time
from datetime import datetime
from pathlib import Path

SKEW_S = 5.0                          # allowed difference between the time in a line and the time of its commit, and allowed step back of the clock between two commits
TRIES, WAIT_S = 6, 60.0               # PROPOSAL: about five minutes. A stop after the last try costs one of the six starts, as every stop does
OWN_SETTINGS = "[core]\n\trepositoryformatversion = 0\n\tfilemode = true\n\tbare = true\n"
sleep = time.sleep


class RemoteError(RuntimeError):
    """The remote cannot be reached, or does not show what it should."""


class Conflict(RemoteError):
    """The remote was reached and contradicts the local file: trying again does not help."""


class Remote:
    def __init__(self, spec: dict, store: Path):
        self.url, self.branch, self.file, self.store = spec["url"], spec["branch"], spec["file"], Path(store)
        self._checked: dict[str, bytes] = {}          # objects whose bytes were compared with their name

    def git(self, *a, data: bytes | None = None) -> bytes:
        env = {"PATH": "/usr/bin:/bin", "HOME": str(self.store), "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_TERMINAL_PROMPT": "0",
               "GIT_ALLOW_PROTOCOL": "https:ssh:file", "GIT_SSH_COMMAND": "ssh -F /dev/null -o BatchMode=yes -o StrictHostKeyChecking=yes",
               "GIT_AUTHOR_NAME": "run", "GIT_AUTHOR_EMAIL": "run@localhost", "GIT_COMMITTER_NAME": "run", "GIT_COMMITTER_EMAIL": "run@localhost"}
        helper = os.environ.get("D59_CREDENTIAL_HELPER")
        more = ["-c", "http.followRedirects=false", *(["-c", f"credential.helper={helper}"] if helper else [])]
        try:
            if (self.store / "HEAD").exists():
                (self.store / "config").write_text(OWN_SETTINGS)
            r = subprocess.run(["git", "--no-replace-objects", "--git-dir", str(self.store), *more, *a], cwd=self.store, input=data, capture_output=True, env=env, timeout=120)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise RemoteError(f"git {a[0]}: {type(e).__name__}") from e
        if r.returncode:
            raise RemoteError(f"git {a[0]}: {r.stderr.decode(errors='replace').strip()[-200:]}")
        return r.stdout

    def head(self) -> str | None:
        if not (self.store / "HEAD").exists():
            self.store.mkdir(parents=True, exist_ok=True)
            self.git("init", "--quiet", "--bare")
        self.check_address()
        got = self.git("ls-remote", self.url, f"refs/heads/{self.branch}").split()
        return got[0].decode() if got else None

    def check_address(self) -> None:
        """Git must use no settings but ours, and must call the pinned address itself."""
        parts = self.git("config", "--list", "--show-origin", "-z").decode().split("\0")
        for origin, entry in zip(parts[::2], parts[1::2]):
            if origin != "command line:" and Path(self.store, origin.removeprefix("file:")).resolve() != (self.store / "config").resolve() or entry.lower().startswith(("url.", "include", "remote.")):
                raise Conflict(f"git uses a setting that is not ours: {origin} {entry.splitlines()[0]}")
        asked = self.git("ls-remote", "--get-url", self.url).decode().removesuffix("\n")
        if asked != self.url:
            raise Conflict(f"git would ask {asked}, not the pinned address {self.url}")

    def object(self, kind: str, sha: str) -> bytes:
        """An object of git, compared with its own name."""
        if sha not in self._checked:
            b = self.git("cat-file", kind, sha)
            if hashlib.sha1(f"{kind} {len(b)}\0".encode() + b).hexdigest() != sha:
                raise Conflict(f"the {kind} {sha[:10]} in the bare folder is not what its name says")
            self._checked[sha] = b
        return self._checked[sha]

    def version(self, commit: str) -> tuple[str | None, float, bytes]:
        """(the commit before, time, the file) of one commit, from checked objects only."""
        head = self.object("commit", commit).split(b"\n\n", 1)[0].decode(errors="replace").splitlines()
        before = [x.split()[1] for x in head if x.startswith("parent ")]
        time = float(next(x for x in head if x.startswith("committer ")).split()[-2])
        folder, files = self.object("tree", head[0].split()[1]), {}
        while folder:
            name, rest = folder.split(b"\0", 1)
            files[name.split(b" ", 1)[1].decode()], folder = rest[:20].hex(), rest[20:]
        if self.file not in files:
            raise Conflict(f"witness commit {commit[:10]} does not hold {self.file}")
        return before[0] if before else None, time, self.object("blob", files[self.file])

    def read(self) -> dict | None:
        """{"commit", "bytes", "versions": [(commit, time, bytes)], oldest first}; None if the branch does not exist."""
        head = self.head()
        if head is None:
            return None
        self.git("fetch", "--quiet", "--no-tags", self.url, f"refs/heads/{self.branch}:refs/seen/{self.branch}")
        if self.git("rev-parse", f"refs/seen/{self.branch}").decode().strip() != head:
            raise RemoteError("the branch moved while it was read")
        versions = []
        c = head
        while c is not None:
            before, t, content = self.version(c)
            versions.append((c, t, content))
            c = before
        versions.reverse()
        return {"commit": head, "bytes": versions[-1][2], "versions": versions}

    def publish(self, content: bytes) -> str:
        """Puts ``content`` on the branch and makes sure that the remote shows it. Returns the commit."""
        now = self.read()
        if now is not None and now["bytes"] == content:
            return now["commit"]
        if now is not None and not content.startswith(now["bytes"]):
            raise Conflict("the witness on the remote holds lines that the local file does not have")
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
    out, before, last, begin, kill, pauses, silent = [], b"", 0.0, {}, set(), {}, set()
    for c, t, b in versions:
        if not b.startswith(before):
            return [f"witness commit {c[:10]} does not only append"]
        if t < last - SKEW_S:
            out.append(f"witness commit {c[:10]} is older than the one before it")
        for x in map(json.loads, b[len(before):].splitlines()):
            if x["attempt_id"] != attempt_id:
                continue
            if seconds(x["time"]) > t + SKEW_S:
                out.append(f"witness commit {c[:10]} is older than a line in it")
            if x["kind"] == "begin":
                begin[x["tid"], x["start"]] = (c, t)
            elif x["kind"] == "pause":
                pauses[x["tid"], x["start"]] = c
            elif x["kind"] == "record" and not x["late"]:
                if pauses.get((x["tid"], x["start"])) == c:
                    silent.add(x["tid"])
                was = begin.get((x["tid"], x["start"]))
                if was is None or was[0] == c or was[1] > seconds(x["time"]) + SKEW_S:
                    kill.add(x["tid"])
        before, last = b, max(last, t)
    return out + [f"{tid}: its beginning was not on the remote before its record was written" for tid in sorted(kill)] + [
        f"{tid}: a plan that came out of a pause was not on the remote before its record was written" for tid in sorted(silent)]
