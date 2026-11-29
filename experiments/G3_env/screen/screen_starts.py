"""Offline start-seed pre-screening for G3 training (UNSCORED tooling; P-148 start screening, P-151).

For each start seed of a G3 seed block this runs EXACTLY the code the G3 environment's episode child runs
(`g3_env.child_main` -> `residual_arm.run_trial` with `G3Env.episode_spec(seed)`, tail "spec", trace off, the same
seed block, OMP_NUM_THREADS=1, one trial per fresh process) up to the episode's FIRST decision, and applies the
environment's own screening rule there: the start is VOID when `g3_env._checks(arm)["start_reasons"]` is non-empty
(G2's `_contact_reasons("start", ..., cube_stand=False) + _pre_t0_reasons(start)`), exactly as `G3Env.reset` does.
At the first decision the probe policy records the checks and raises `g3_env.EpisodeAbort`, as the environment's
own abort does; arm B never receives an action. See README.md (method, equivalence argument, cost, limitations).

Outcome per seed (one JSON line, appended to --out):
  status "valid"  the environment would start a training episode from this seed;
         "void"   the environment would void it (start screening): `reasons` lists G2's start reasons;
         "error"  the run raised (or ended) before the first decision. The environment would also void it (as a
                  harness fault), so it is never listed as valid; it is retried only with --retry-errors.

Usage (WSL, repo root; one screener per output file):
  ~/.venvs/rubiknetic/bin/python experiments/G3_env/screen/screen_starts.py \
      --block pilot_train --from 200000 --count 1500 --jobs 8 --out experiments/G3_env/screen/pilot_train.jsonl
  ~/.venvs/rubiknetic/bin/python experiments/G3_env/screen/screen_starts.py --summary \
      --out experiments/G3_env/screen/pilot_train.jsonl [--block pilot_train] [--valid-json valid.json]
A trainer reads the ordered valid list with `load_valid_seeds(path, block)` (no simulator import).

The parent process never imports MuJoCo or builds a scene; every seed runs in its own child (`--worker SEED`), because
MuJoCo's passive-force (magnet) callback is process-global (P-130). The only process the screener ever stops is its
own child after --timeout seconds.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter, deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
ENV_DIR = REPO / "experiments" / "G3_env" / "env"
ROBOT_XML = REPO / "third_party_cad" / "robot" / "generated" / "xarm7_g2_1305+.xml"
RESULT_TAG = "SCREEN_RESULT "
SCHEMA = 1
STATUSES = ("valid", "void", "error")
DEFINITIVE = ("valid", "void")
GIT_PATHS = ("experiments/G3_env/env", "experiments/G3_env/residual", "experiments/E8_scored_g2",
             "experiments/D18_two_arm_m7", "src")


# ======================================================================================================================
# Child side: one seed, the environment's own code path up to the first decision
# ======================================================================================================================
class _StartClock:
    """stdout sink for the child: discards two_arm.run's progress prints and notes the wall time of its "start" line
    (printed right after the start sequence, i.e. at t0)."""

    def __init__(self, t0: float):
        self.t0, self.t_start, self._buf = t0, None, ""

    def write(self, s: str) -> int:
        if self.t_start is None:
            self._buf += s
            if self._buf.startswith("start ") or "\nstart " in self._buf:
                self.t_start = time.perf_counter() - self.t0
                self._buf = ""
            else:
                self._buf = self._buf[-64:]
        return len(s)

    def flush(self) -> None:
        pass


def _repo_code_sha256() -> tuple[str, int]:
    """sha256 over every repository source module loaded in this process (relative path + content) and the robot
    model XML: the code and model that produced the start. The screener script itself is excluded."""
    files = set()
    for mod in list(sys.modules.values()):
        f = getattr(mod, "__file__", None)
        if not f:
            continue
        p = Path(f).resolve()
        if p.suffix == ".py" and REPO in p.parents and p != Path(__file__).resolve():
            files.add(p)
    if ROBOT_XML.exists():
        files.add(ROBOT_XML.resolve())
    h = hashlib.sha256()
    for p in sorted(files, key=lambda q: q.relative_to(REPO).as_posix()):
        h.update(p.relative_to(REPO).as_posix().encode() + b"\0")
        h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest(), len(files)


def screen_one(seed: int, block: str) -> dict:
    """Runs the environment's child trial for `seed` up to its first decision (call in a FRESH process only)."""
    sys.path.insert(0, str(ENV_DIR))
    import g3_env as G3            # the environment module itself: same _checks, episode_spec, EpisodeAbort, RA
    import mujoco
    import numpy as np
    RA = G3.RA

    class Probe(RA.ResidualPolicy):
        """Stands in for `g3_env._ChildBridge` at the first decision: records what the environment would receive
        there (the checks) and aborts the trial as the environment's abort does. No action is ever returned."""
        hit = None

        def __call__(self, obs):
            arm = RA._LAST[0]
            Probe.hit = {"checks": G3._checks(arm), "start": arm.start, "sim_time_s": float(arm.d.time),
                         "move": arm._mv["move"]}
            raise G3.EpisodeAbort()

    spec = G3.G3Env.episode_spec(seed)        # G3Env._spec_for(seed) with no extra_overrides (training, eval)
    t0 = time.perf_counter()
    clock, real_stdout = _StartClock(t0), sys.stdout
    outcome, detail = None, None
    sys.stdout = clock
    try:
        rec, _ = RA.run_trial(spec["moves"], spec["seed"], Probe(), spec["overrides"], tail="spec", trace=False,
                              seed_block=block)
        outcome, detail = "ended", f"trial ended before the first decision: pass={rec.get('pass')}"
    except G3.EpisodeAbort:
        outcome = "decision"
    except Exception as e:  # noqa: BLE001  (the environment's T8: a harness fault, void)
        import traceback
        outcome, detail = "exception", f"{type(e).__name__}: {e}\n{traceback.format_exc()[-1500:]}"
    finally:
        sys.stdout = real_stdout
    wall = time.perf_counter() - t0
    code_sha, n_files = _repo_code_sha256()
    out = {"schema": SCHEMA, "seed": int(seed), "block": block, "moves": spec["moves"],
           "mis_bound_deg": spec["mis_bound_deg"], "misalign_deg": spec["overrides"]["misalign_override"],
           "wall_s": wall, "wall_t0_s": clock.t_start, "code_sha256": code_sha, "code_files": n_files,
           "versions": {"python": sys.version.split()[0], "mujoco": mujoco.__version__, "numpy": np.__version__},
           "omp_num_threads": os.environ.get("OMP_NUM_THREADS")}
    if outcome == "decision":
        h = Probe.hit
        st = h["start"]
        reasons = list(h["checks"]["start_reasons"])
        out.update({"status": "void" if reasons else "valid", "valid": not reasons, "reasons": reasons,
                    "t0_offset_mm": st.get("core_offset_from_nominal_mm"),
                    "pen_cubie_mm": st.get("contacts", {}).get("pen_cubie", 0.0),
                    "stand_drop_shift_mm": st.get("stand_drop_shift_mm"),
                    "start_contacts": st.get("contacts", {}), "sim_time_first_decision_s": h["sim_time_s"],
                    "first_move": h["move"]})
    else:
        out.update({"status": "error", "valid": False, "reasons": [f"harness: {outcome}"], "error": detail,
                    "t0_offset_mm": None, "pen_cubie_mm": None})
    return out


def worker_main(seed: int, block: str) -> None:
    rec = screen_one(seed, block)
    sys.stdout.write(RESULT_TAG + json.dumps(rec, default=_jsonable) + "\n")
    sys.stdout.flush()


def _jsonable(x):
    try:
        import numpy as np
        if isinstance(x, np.generic):
            return x.item()
        if isinstance(x, np.ndarray):
            return x.tolist()
    except ImportError:
        pass
    return str(x)


# ======================================================================================================================
# Records (no simulator imports below this line; the fast tests use these)
# ======================================================================================================================
def load_records(path: Path) -> tuple[dict[int, dict], list[str]]:
    """Latest record per seed, and a list of problems (unparsable / malformed lines, duplicates). A definitive record
    (valid / void) is never replaced by a later error; an error is replaced by any later record (a retry)."""
    recs: dict[int, dict] = {}
    problems: list[str] = []
    path = Path(path)
    if not path.exists():
        return recs, problems
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            problems.append(f"line {i}: unparsable (ignored; an interrupted append?)")
            continue
        if not isinstance(r, dict) or r.get("status") not in STATUSES or not isinstance(r.get("seed"), int):
            problems.append(f"line {i}: malformed record (ignored)")
            continue
        old = recs.get(r["seed"])
        if old is not None:
            if old["status"] in DEFINITIVE and r["status"] == "error":
                problems.append(f"line {i}: seed {r['seed']} error after a definitive record (kept the earlier)")
                continue
            if old["status"] in DEFINITIVE:
                problems.append(f"line {i}: seed {r['seed']} screened twice (kept the later)")
                if old["status"] != r["status"]:
                    problems.append(f"line {i}: seed {r['seed']} DISAGREES with its earlier record "
                                    f"({old['status']} vs {r['status']}): non-determinism?")
        recs[r["seed"]] = r
    return recs, problems


def repair_tail(path: Path) -> bool:
    """If the file does not end with a newline (an interrupted append), end the partial line so the next append
    starts a fresh line (the partial line is then reported as unparsable and ignored). Returns True if repaired."""
    path = Path(path)
    if not path.exists() or path.stat().st_size == 0:
        return False
    with open(path, "rb") as f:
        f.seek(-1, os.SEEK_END)
        if f.read(1) == b"\n":
            return False
    with open(path, "ab") as f:
        f.write(b"\n")
        f.flush()
        os.fsync(f.fileno())
    return True


def append_record(path: Path, rec: dict) -> None:
    """One complete line per record, written with a single O_APPEND write and fsync'd (single writer)."""
    data = (json.dumps(rec, default=_jsonable, sort_keys=True) + "\n").encode("utf-8")
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        n = os.write(fd, data)
        if n != len(data):
            raise OSError(f"short write ({n} of {len(data)} bytes) to {path}")
        os.fsync(fd)
    finally:
        os.close(fd)


def seeds_to_run(seeds, recs: dict[int, dict], retry_errors: bool = False) -> list[int]:
    out = []
    for s in seeds:
        r = recs.get(s)
        if r is None or (retry_errors and r["status"] == "error"):
            out.append(s)
    return out


def void_category(reasons: list[str]) -> str:
    cats = []
    for r in reasons:
        if "penetration" in r:
            cats.append("cubie penetration")
        elif "from nominal at t0" in r:
            cats.append("t0 offset")
        elif "stand drop" in r or "stand-drop" in r:
            cats.append("stand drop")
        elif r.startswith("harness"):
            cats.append("harness")
        else:
            cats.append("contact")
    return " + ".join(sorted(set(cats))) or "none"


def summarize(recs: dict[int, dict], block: str | None = None) -> dict:
    rs = [r for s, r in sorted(recs.items()) if block is None or r.get("block") == block]
    by = Counter(r["status"] for r in rs)
    seeds = [r["seed"] for r in rs]
    gaps = []
    if seeds:
        have = set(seeds)
        lo, hi = seeds[0], seeds[-1]
        missing = [s for s in range(lo, hi + 1) if s not in have]
        gaps = missing[:50]
    walls = [r["wall_s"] for r in rs if isinstance(r.get("wall_s"), (int, float))]
    n_def = by["valid"] + by["void"]
    return {"block": block, "n": len(rs), "valid": by["valid"], "void": by["void"], "error": by["error"],
            "void_rate": (by["void"] / n_def) if n_def else None,
            "void_categories": dict(Counter(void_category(r["reasons"]) for r in rs if r["status"] == "void")),
            "seed_range": [seeds[0], seeds[-1]] if seeds else None, "missing_in_range": gaps,
            "code_sha256": sorted({r.get("code_sha256") for r in rs}, key=str),
            "commits": sorted({r.get("commit") for r in rs}, key=str),
            "wall_s_mean": statistics.fmean(walls) if walls else None,
            "wall_s_median": statistics.median(walls) if walls else None,
            "valid_seeds": [r["seed"] for r in rs if r["status"] == "valid"],
            "error_seeds": [r["seed"] for r in rs if r["status"] == "error"]}


def load_valid_seeds(path, block: str, allow_mixed_code: bool = False) -> list[int]:
    """The ordered (ascending) list of screened-valid seeds of `block` in the screening file `path`. Refuses a file
    whose records came from more than one code/model hash unless allow_mixed_code (the starts would not be the same
    code's). Usage in a trainer (environment i of n):  G3Env(mode="train", seed_block=block, seeds=valid[i::n])."""
    recs, _ = load_records(Path(path))
    s = summarize(recs, block)
    if s["n"] == 0:
        raise ValueError(f"no screening records for block {block!r} in {path}")
    if len(s["code_sha256"]) > 1 and not allow_mixed_code:
        raise ValueError(f"{path}: records from {len(s['code_sha256'])} different code hashes; rescreen or pass "
                         f"allow_mixed_code=True")
    return s["valid_seeds"]


# ======================================================================================================================
# Parent side: scheduling the per-seed children
# ======================================================================================================================
def git_commit() -> dict:
    def run(*args, timeout=60):
        return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, timeout=timeout)
    out = {"commit": "unknown", "dirty": None}
    try:
        r = run("rev-parse", "HEAD")
        if r.returncode == 0:
            out["commit"] = r.stdout.strip()
        r = run("diff", "--quiet", "HEAD", "--", *GIT_PATHS, timeout=300)
        out["dirty"] = {0: False, 1: True}.get(r.returncode)
    except (OSError, subprocess.TimeoutExpired):
        pass
    return out


def _seed_blocks() -> dict:
    sys.path.insert(0, str(ENV_DIR.parent / "residual"))
    import residual_arm as RA      # imports MuJoCo but builds no scene
    return RA.SEED_BLOCKS


class _Child:
    def __init__(self, seed: int, block: str):
        self.seed, self.t0 = seed, time.perf_counter()
        self.err = tempfile.TemporaryFile()
        self.proc = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--worker", str(seed),
                                      "--block", block], stdout=subprocess.PIPE, stderr=self.err,
                                     env={**os.environ, "OMP_NUM_THREADS": "1"}, cwd=str(REPO))

    def result(self, block: str, killed: bool = False) -> dict:
        out = self.proc.stdout.read().decode("utf-8", "replace") if self.proc.stdout else ""
        self.err.seek(0)
        err_tail = self.err.read()[-1500:].decode("utf-8", "replace")
        self.err.close()
        for line in reversed(out.splitlines()):
            if line.startswith(RESULT_TAG):
                return json.loads(line[len(RESULT_TAG):])
        why = "timeout (child killed by the screener)" if killed else f"child exit code {self.proc.returncode}"
        return {"schema": SCHEMA, "seed": self.seed, "block": block, "status": "error", "valid": False,
                "reasons": [f"harness: {why}"], "error": err_tail, "wall_s": time.perf_counter() - self.t0,
                "t0_offset_mm": None, "pen_cubie_mm": None}


def run_screen(block: str, first: int, count: int, jobs: int, out: Path, timeout: float, retry_errors: bool) -> int:
    blocks = _seed_blocks()
    if block not in blocks:
        raise SystemExit(f"unknown block {block!r}; known: {sorted(blocks)}")
    lo, hi = blocks[block]
    seeds = list(range(first, first + count))
    if not seeds or seeds[0] < lo or seeds[-1] > hi:
        raise SystemExit(f"seeds {first}..{first + count - 1} are not inside block {block} {lo}..{hi}")
    out.parent.mkdir(parents=True, exist_ok=True)
    if repair_tail(out):
        print(f"note: {out} ended with a partial line; it was terminated and will be ignored", flush=True)
    recs, problems = load_records(out)
    for p in problems:
        print("note:", p, flush=True)
    other = {r.get("block") for s, r in recs.items() if s in set(seeds) and r.get("block") != block}
    if other:
        raise SystemExit(f"{out} holds records of these seeds under another block {other}")
    todo = seeds_to_run(seeds, recs, retry_errors)
    print(f"block {block}: {len(seeds)} seeds requested, {len(seeds) - len(todo)} already in {out}, "
          f"{len(todo)} to screen on {jobs} process(es)", flush=True)
    if not todo:
        return 0
    import threading                                # git on /mnt/c can take minutes: overlap it with the children
    prov: dict = {}
    th = threading.Thread(target=lambda: prov.update(git_commit()), daemon=True)
    th.start()
    queue, running, done, n_valid = deque(todo), [], 0, 0
    t_start = time.perf_counter()
    while queue or running:
        while queue and len(running) < jobs:
            running.append(_Child(queue.popleft(), block))
        time.sleep(2.0)
        for ch in list(running):
            killed = False
            if ch.proc.poll() is None:
                if time.perf_counter() - ch.t0 <= timeout:
                    continue
                ch.proc.kill()                     # only the screener's own child, after --timeout
                ch.proc.wait()
                killed = True
            running.remove(ch)
            rec = ch.result(block, killed)
            if th.is_alive() or done == 0:
                th.join()
                if done == 0:
                    print(f"code: commit {prov['commit']} (screen-relevant paths dirty: {prov['dirty']})",
                          flush=True)
            rec.update({"commit": prov["commit"], "commit_dirty": prov["dirty"],
                        "screened_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
            append_record(out, rec)
            done += 1
            n_valid += rec["status"] == "valid"
            el = time.perf_counter() - t_start
            eta = el / done * (len(todo) - done)
            print(f"[{done}/{len(todo)}] seed {rec['seed']}: {rec['status']}"
                  f"{'' if rec['status'] == 'valid' else ' ' + '; '.join(rec['reasons'])[:160]}"
                  f"  ({rec.get('wall_s', 0):.0f} s; valid so far {n_valid}/{done}; ETA {eta / 3600:.1f} h)",
                  flush=True)
    return 0


def print_summary(out: Path, block: str | None, valid_json: Path | None) -> None:
    recs, problems = load_records(out)
    for p in problems:
        print("note:", p)
    s = summarize(recs, block)
    show = {k: v for k, v in s.items() if k not in ("valid_seeds",)}
    print(json.dumps(show, indent=1))
    if len(s["code_sha256"]) > 1:
        print("WARNING: records from more than one code/model hash: these starts are not all the same code's")
    print(f"valid seeds ({len(s['valid_seeds'])}, ascending):")
    print(" ".join(map(str, s["valid_seeds"])))
    if valid_json is not None:
        valid_json.write_text(json.dumps({"source": str(out), "block": block, "valid_seeds": s["valid_seeds"],
                                          "code_sha256": s["code_sha256"], "commits": s["commits"]}, indent=1))
        print(f"wrote {valid_json}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--worker", type=int, help=argparse.SUPPRESS)
    ap.add_argument("--block", help="seed block (residual_arm.SEED_BLOCKS), e.g. pilot_train")
    ap.add_argument("--from", dest="first", type=int, help="first seed (default: the block's first)")
    ap.add_argument("--count", type=int, help="number of consecutive seeds")
    ap.add_argument("--jobs", type=int, default=1, help="concurrent child processes (default 1)")
    ap.add_argument("--out", type=Path, help="JSONL screening file (appended; resumable); required")
    ap.add_argument("--timeout", type=float, default=1800.0, help="seconds before a child is treated as hung")
    ap.add_argument("--retry-errors", action="store_true", help="re-screen seeds whose record is an error")
    ap.add_argument("--summary", action="store_true", help="print counts and the ordered valid list; run nothing")
    ap.add_argument("--valid-json", type=Path, help="with --summary: also write the valid list to this JSON file")
    a = ap.parse_args()
    if a.worker is not None:
        worker_main(a.worker, a.block or "dev")
        return
    if a.out is None:
        ap.error("--out is required")
    if a.summary:
        print_summary(a.out, a.block, a.valid_json)
        return
    if a.block is None or a.count is None:
        ap.error("--block and --count are required (or --summary)")
    first = a.first if a.first is not None else _seed_blocks()[a.block][0]
    sys.exit(run_screen(a.block, first, a.count, max(1, a.jobs), a.out, a.timeout, a.retry_errors))


if __name__ == "__main__":
    main()
