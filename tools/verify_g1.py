#!/usr/bin/env python3
"""Read-only re-check of the G1 (M7) verdict from the committed records. Writes nothing.

`experiments/E7_scored_m7/analyze.py` without `--print` rewrites the committed `RESULTS.md`. This tool calls the same
frozen analysis functions (`R.build_m5_jobs`, `R.v3_not_run`, `A.analyse`, `report`) exactly as that script's `main()`
does, but never its `main()`, and compares the report text with the committed `RESULTS.md`.

Read-only guarantees (all in this process):
  * `sys.dont_write_bytecode` is set before any repository module is imported (no `__pycache__` in experiment folders);
  * a Python audit hook refuses every write-mode open, mkdir, rename, remove, link, chmod, utime, truncate and shutil
    copy/move under the repository (`WriteBlocked`); reads are untouched;
  * the gate folder's files (path, size, mtime) are listed before and after; any difference is reported as a failure;
  * git is called only with read commands (`rev-parse`, `diff <commit> HEAD`, `status --porcelain`) and with
    `--no-optional-locks`, so `git status` does not refresh the index file.

Frozen-path check (default on; `--skip-git-check` turns it off and says so):
  `git diff --name-only <manifest commit> HEAD -- <manifest frozen_paths>` and `git status --porcelain -- <same>`.
  The G1 analysis script itself has no code check, so for G1 the result is REPORTED and does not change the exit code.
  G1's frozen paths include the whole of `src`, `pyproject.toml` and `uv.lock`, so any later work there shows up.
  For a strict re-check run this tool in a worktree at the manifest commit (see docs/REPRODUCE.md section 4.2).

Exit codes: 0 report identical to the committed RESULTS.md; 1 different (or a write was attempted / a file in the gate
folder changed); 2 an input is missing (repository, records, manifest, committed RESULTS.md).

Usage (WSL, repository root; about 2.1 GB peak RSS and 1.5 min on the record host):
    ~/.venvs/rubiknetic/bin/python -B tools/verify_g1.py [--repo PATH] [--skip-git-check] [--full] [--max-diff N]
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True        # before any repository import

import argparse  # noqa: E402
import difflib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

TOOLS = Path(__file__).resolve().parent
DEFAULT_REPO = TOOLS.parent
EXIT_SAME, EXIT_DIFF, EXIT_MISSING = 0, 1, 2

G1_DIR = Path("experiments") / "E7_scored_m7"
G1_INPUTS = ("analyze.py", "run.py", "RESULTS.md", "results/MANIFEST.json", "results", "results_nomag")


# ---- shared read-only helpers (also used by verify_g2.py) -----------------------------------------------------------
class WriteBlocked(PermissionError):
    """Raised by the audit hook when anything tries to write under a guarded root."""


_GUARD_ROOTS: list[str] = []
_GUARD_INSTALLED = False
_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
_PATH_EVENTS = {                      # audit event -> indices of the path arguments that would be created or changed
    "os.mkdir": (0,), "os.rename": (0, 1), "os.remove": (0,), "os.rmdir": (0,), "os.link": (1,),
    "os.symlink": (1,), "os.truncate": (0,), "os.chmod": (0,), "os.chown": (0,), "os.utime": (0,),
    "os.chflags": (0,), "os.setxattr": (0,), "os.removexattr": (0,),
    "shutil.copyfile": (1,), "shutil.copymode": (1,), "shutil.copystat": (1,), "shutil.copytree": (1,),
    "shutil.rmtree": (0,), "shutil.move": (0, 1), "shutil.unpack_archive": (1,),
}


def _under_guard(p) -> bool:
    if p is None or isinstance(p, int):
        return False
    try:
        rp = os.path.realpath(os.fsdecode(p))
    except (TypeError, ValueError):
        return False
    return any(rp == r or rp.startswith(r + os.sep) for r in _GUARD_ROOTS)


def _audit(event: str, args: tuple) -> None:
    if not _GUARD_ROOTS:
        return
    if event == "open":
        path, mode, flags = (tuple(args) + (None, None, None))[:3]
        writing = (isinstance(flags, int) and bool(flags & _WRITE_FLAGS)) or \
                  (isinstance(mode, str) and any(c in mode for c in "wax+"))
        paths = [path] if writing else []
    elif event in _PATH_EVENTS:
        paths = [args[i] for i in _PATH_EVENTS[event] if i < len(args)]
    else:
        return
    for p in paths:
        if _under_guard(p):
            raise WriteBlocked(f"read-only re-check: refused {event} on {os.fsdecode(p)}")


def install_write_guard(*roots: Path) -> None:
    """Refuse writes under each root for the rest of this process (audit hooks cannot be removed; clear_write_guard
    only empties the root list, for tests)."""
    global _GUARD_INSTALLED
    for r in roots:
        rp = os.path.realpath(str(r))
        if rp not in _GUARD_ROOTS:
            _GUARD_ROOTS.append(rp)
    if not _GUARD_INSTALLED:
        sys.addaudithook(_audit)
        _GUARD_INSTALLED = True


def clear_write_guard() -> None:
    _GUARD_ROOTS.clear()


def snapshot(root: Path) -> dict[str, tuple[int, int]]:
    """(size, mtime_ns) of every file and directory under root; symlinks are not followed."""
    out: dict[str, tuple[int, int]] = {}
    stack = [str(root)]
    while stack:
        d = stack.pop()
        try:
            it = os.scandir(d)
        except OSError:
            continue
        with it:
            for e in it:
                try:
                    st = e.stat(follow_symlinks=False)
                except OSError:
                    continue
                out[os.path.relpath(e.path, root)] = (st.st_size, st.st_mtime_ns)
                if e.is_dir(follow_symlinks=False):
                    stack.append(e.path)
    return out


def snapshot_changes(before: dict, after: dict) -> list[str]:
    ch = [f"new: {k}" for k in sorted(set(after) - set(before))]
    ch += [f"removed: {k}" for k in sorted(set(before) - set(after))]
    ch += [f"changed: {k}" for k in sorted(set(before) & set(after)) if before[k] != after[k]]
    return ch


def git(repo: Path, *args: str) -> str:
    """Read-only git call (same -c options as the runners' _git, plus --no-optional-locks)."""
    cmd = ["git", "--no-optional-locks", "-c", "core.filemode=false", "-c", "safe.directory=*", "-C", str(repo), *args]
    env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}
    return subprocess.run(cmd, capture_output=True, text=True, check=True, env=env).stdout.strip()


def frozen_path_check(repo: Path, manifest: dict) -> dict:
    """The verdicts' frozen-code check, read-only: committed changes between the manifest commit and HEAD, and
    uncommitted or untracked files, over the manifest's frozen paths."""
    base = str(manifest.get("commit", "")).split("+")[0]
    paths = list(manifest.get("frozen_paths") or [])
    res = {"base": base, "head": None, "paths": len(paths), "committed": [], "uncommitted": [], "error": None}
    if not base or not paths:
        res["error"] = "manifest has no commit or no frozen_paths"
        return res
    try:
        res["head"] = git(repo, "rev-parse", "HEAD")
        diff = git(repo, "diff", "--name-only", base, "HEAD", "--", *paths)
        dirty = git(repo, "status", "--porcelain", "--", *paths)
    except FileNotFoundError:
        res["error"] = "git not found"
    except subprocess.CalledProcessError as e:
        res["error"] = f"git failed ({e.returncode}): {(e.stderr or '').strip()[:300]}"
    else:
        res["committed"] = [x for x in diff.splitlines() if x]
        res["uncommitted"] = [x for x in dirty.splitlines() if x]
    return res


def print_frozen(res: dict, limit: int = 40) -> None:
    print(f"frozen-path check: manifest commit {res['base'][:12]} vs HEAD {(res['head'] or '?')[:12]}, "
          f"{res['paths']} pathspecs")
    if res["error"]:
        print(f"  cannot verify the frozen code: {res['error']}")
        return
    for label, xs in (("changed between manifest commit and HEAD", res["committed"]),
                      ("uncommitted or untracked", res["uncommitted"])):
        print(f"  {label}: {len(xs)}")
        for x in xs[:limit]:
            print(f"    {x}")
        if len(xs) > limit:
            print(f"    ... {len(xs) - limit} more")


def missing_inputs(base: Path, names) -> list[str]:
    return [str(base / n) for n in names if not (base / n).exists()]


def peak_rss_mb() -> float | None:
    try:
        import resource
    except ImportError:
        return None
    kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return kb / 1024 if sys.platform != "darwin" else kb / 2**20


def show_diff(a: str, b: str, name_a: str, name_b: str, limit: int) -> None:
    lines = list(difflib.unified_diff(a.splitlines(), b.splitlines(), name_a, name_b, lineterm="", n=1))
    for x in lines[:limit]:
        print("  " + x)
    if len(lines) > limit:
        print(f"  ... {len(lines) - limit} more diff lines")


def _load(name: str, path: Path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# ---- G1 ------------------------------------------------------------------------------------------------------------
def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Read-only re-check of the G1 (M7) verdict; writes nothing.")
    ap.add_argument("--repo", type=Path, default=DEFAULT_REPO, help="repository root (default: this tool's parent)")
    ap.add_argument("--skip-git-check", action="store_true",
                    help="do not run the read-only frozen-path git check (the output says it was skipped)")
    ap.add_argument("--full", action="store_true", help="print the whole regenerated report")
    ap.add_argument("--max-diff", type=int, default=60, help="diff lines shown when the report differs")
    return ap.parse_args(argv)


def g1_report(repo: Path) -> tuple[str, dict, dict]:
    """The text analyze.py's main() would write, computed without writing it."""
    e7 = repo / G1_DIR
    m = _load("verify_g1_e7_analyze", e7 / "analyze.py")
    R = m.R
    env = R.environment()
    registered = R.build_m5_jobs("analyze", env, R.M4.nominal_validated_tilt())
    derived = R.v3_not_run(registered)
    st, vd = m.A.analyse({"magnets": R.OUT, "no_magnets": R.OUT_NOMAG}, registered, derived_not_run=derived)
    return m.report(st, vd), st, vd


def main(argv=None) -> int:
    a = parse_args(argv)
    t0 = time.time()
    repo = a.repo.resolve()
    e7 = repo / G1_DIR
    miss = missing_inputs(e7, G1_INPUTS)
    if miss:
        print("G1 re-check: INPUTS MISSING (exit 2):", *miss, sep="\n  ")
        return EXIT_MISSING
    manifest = json.loads((e7 / "results" / "MANIFEST.json").read_text())
    committed = (e7 / "RESULTS.md").read_text(encoding="utf-8")

    before = snapshot(e7)
    install_write_guard(repo)
    if str(repo / "src") not in sys.path:
        sys.path.insert(0, str(repo / "src"))     # the analysed checkout's package, not another one
    try:
        text, st, vd = g1_report(repo)
    except WriteBlocked as e:
        print(f"G1 re-check: FAILED, the analysis tried to write: {e}")
        return EXIT_DIFF
    after = snapshot(e7)
    changes = snapshot_changes(before, after)

    import rubiknetic
    pkg = Path(rubiknetic.__file__).resolve()
    print(f"repository: {repo}")
    print(f"rubiknetic imported from: {pkg.parent}" + ("" if pkg.is_relative_to(repo) else "  (WARNING: not this repo)"))
    if st.get("manifest") is None:
        print("G1 re-check: no manifest was loaded (NO RUN) (exit 2)")
        return EXIT_MISSING
    print(f"G1 verdict (Option A, quantitative/categorical): {vd['verdict']}")
    print(f"records: {len(st['records'])}; manifest trials: {len(manifest['trials'])}; registered not run: "
          f"{len(manifest['not_run'])}; violations: {len(st['violations'])}; missing: {len(st['missing'])}")
    if a.full:
        print("---- regenerated report ----")
        print(text)
        print("---- end of report ----")

    same = text == committed
    print(f"regenerated report equal to committed {G1_DIR.as_posix()}/RESULTS.md: {same}")
    if not same:
        show_diff(committed, text, "RESULTS.md (committed)", "regenerated", a.max_diff)

    if a.skip_git_check:
        print("frozen-path check: SKIPPED (--skip-git-check)")
    else:
        fz = frozen_path_check(repo, manifest)
        print_frozen(fz)
        print("  note: G1's analyze.py has no frozen-code check; this result is reported only and does not change "
              "the exit code. For a strict re-check use a worktree at the manifest commit.")

    print(f"no-write check of {G1_DIR.as_posix()}: " + ("OK, nothing changed" if not changes else
                                                       f"FAILED, {len(changes)} change(s)"))
    for c in changes[:20]:
        print("  " + c)
    rss = peak_rss_mb()
    print(f"wall {time.time() - t0:.1f} s" + (f"; peak RSS {rss:.0f} MB" if rss is not None else ""))
    code = EXIT_SAME if same and not changes else EXIT_DIFF
    print(f"exit {code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
