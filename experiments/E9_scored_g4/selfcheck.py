"""G4 selfcheck: reproducibility re-run of one recorded trial (experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md §7.6,
§4 G4-8, §5.6; freeze-readiness proposal §10 item 3c and N2; DRAFT, NOT IN FORCE). Nothing in run.py is changed.

rerun     re-executes one manifest trial of a results folder the way run.py's worker does (run.run_job in a fresh
          spawned process, max_tasks_per_child=1, the executor run.SeqTourExecutor), writes it into a SEPARATE scratch
          folder with run.py's own file writer (run.write_trial_files: <exp>/<tid>.json, <tid>.trace.npz,
          <tid>.signals.npz, LEDGER.txt; temporary file + os.link, never overwritten), then compares the trace and
          every signal array with the recorded ones. The result is written as
          SELFCHECK_<UTC %Y%m%dT%H%M%S.%fZ>_<exp>_<tid>.json in the scratch folder (exclusive create). verdict.py
          reads these files (--selfcheck): a non-identical one for the run's manifest makes the run INVALID (§5.6).
compare   compares two existing outputs without executing anything. Name adapter: each side is either a runner
          output (DIR + EXP/TID: DIR/EXP/TID.<name>.npz) or a seq_tour command-line output (DIR + TAG:
          DIR/<name>_TAG.npz, cmp_prefix.py's names), so runner records can be checked against committed development
          references (the pre-freeze regression of §7.6's second bullet: 29899 c1 vs turn_dev4, 28129 vs 3c).

Comparison modes (rules read from experiments/D28_g4_planner/cmp_prefix.py; it is not imported):
  prefix  cmp_prefix.py's rules: arrays of the NEW file only; "phases" and non-numeric arrays skipped; an array missing
          from the reference fails; NEW rows must equal the reference's first rows (np.array_equal, so NaN != NaN and
          -0.0 == 0.0), trailing shapes equal.
  full    §7.6 ("bitwise equal"): every array of EITHER file, "phases" included, must be present in both with the same
          dtype, the same shape and the same bytes (NaN payloads and signed zeros count). The default; the only mode
          verdict.py accepts. .npz FILE bytes are not compared: np.savez_compressed stores zip timestamps.
The re-run's record is also compared with the recorded one, minus runner/volatile fields (reported only).

Seed guard (FACT, D28_g4_planner/seq_tour.py:132-133, 1014-1027): seq_tour.run asserts seed in SEEDS_OK (development
ranges) or in SCORED_SEEDS; scored_tour sets SCORED_SEEDS only when given scored_seeds AND the worker environment has
RUNNER_ENV (any non-empty value; its comment: "set by experiments/E9_scored_g4/run.py in its workers only").
  smoke manifests (the D10 pilot, seeds 28145-28150 in SEEDS_OK): scored_seeds=None as run.execute passes for smoke;
          no worker marker is needed or set (any inherited RUNNER_ENV is removed for the worker). Fully possible.
  scored manifests (33xxx, in no development range): needs scored_seeds and the worker marker. run.py offers no re-run
          path (contradiction 9) and selfcheck is not run.py, so by default this REFUSES (exit 2).
          --as-runner-worker sets RUNNER_ENV=<scratch folder> for the one spawned worker and passes scored_seeds=[that
          trial's seed] only (narrower than run.py's full list). It is the PROPOSAL of the selfcheck report and needs
          the user's approval (recorded in docs/DECISION_LOG.md) before use: it relies on the guard's truthiness check,
          against seq_tour's comment that only run.py sets the marker. The marker value is the scratch path, so a
          resume of a run (run.leftover_workers matches RUNNER_ENV=<its own results folder>) never sees this worker.
A scored re-run also requires the frozen paths at HEAD to equal the manifest commit's (integrity.code_problems): §7.6
re-runs "at the frozen commit". For a smoke manifest a difference is recorded, not refused.

Read-only on the results folder. Before re-running, the reference record's array SHA-256s must agree with the files
and with LEDGER.txt (otherwise run verdict.py / integrity.py first).

Usage (WSL, repo root):
  python experiments/E9_scored_g4/selfcheck.py rerun RESULTS_DIR EXP/TID --scratch DIR [--as-runner-worker]
  python experiments/E9_scored_g4/selfcheck.py compare --new DIR (--new-key EXP/TID | --new-tag TAG)
         --ref DIR (--ref-key EXP/TID | --ref-tag TAG) [--mode full|prefix]
Exit codes: 0 identical, 1 differs, 2 refused.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import multiprocessing
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
# package path, so the spawned worker can unpickle run.run_job (as tests/test_scored_g4_runner.py)
R = importlib.import_module("experiments.E9_scored_g4.run")
I = importlib.import_module("experiments.E9_scored_g4.integrity")

KIND = "G4 selfcheck rerun (draft §7.6)"
MODES = ("full", "prefix")
ARRAY_NAMES = R.ARRAY_NAMES                          # ("trace", "signals")
RECORD_VOLATILE = {"wall_s", "loadavg_start", "free_mem_gb_start", "peak_rss_mb", "load_retries", "start_head",
                   "start_k", "array_files"}         # runner fields that differ by run, not by physics


class Refused(Exception):
    pass


# ---- file-name adapter ------------------------------------------------------------------------------------------------
def runner_file(d: Path, key: tuple[str, str], name: str) -> Path:
    """run.py's names: DIR/EXP/TID.<name>.npz."""
    return Path(d) / key[0] / f"{key[1]}.{name}.npz"


def cli_file(d: Path, tag: str, name: str) -> Path:
    """seq_tour command-line (and cmp_prefix.py) names: DIR/<name>_TAG.npz."""
    return Path(d) / f"{name}_{tag}.npz"


def parse_key(s: str) -> tuple[str, str]:
    exp, sep, tid = str(s).partition("/")
    if not sep or not exp or not tid or "/" in tid:
        raise ValueError(f"key {s!r} is not EXP/TID")
    return exp, tid


# ---- comparison ---------------------------------------------------------------------------------------------------------
def _first_diff_row(x: np.ndarray, y: np.ndarray, bitwise: bool) -> int | None:
    if x.ndim == 0 or y.ndim == 0 or x.shape[1:] != y.shape[1:] or (bitwise and x.dtype != y.dtype):
        return None
    m = min(len(x), len(y))
    if not m:
        return None
    if bitwise:
        a = np.ascontiguousarray(x[:m]).reshape(m, -1).view(np.uint8)
        b = np.ascontiguousarray(y[:m]).reshape(m, -1).view(np.uint8)
    else:
        a, b = x[:m].reshape(m, -1), y[:m].reshape(m, -1)
    d = np.flatnonzero(np.any(a != b, axis=1))
    return int(d[0]) if d.size else None


def _bitwise_equal(x: np.ndarray, y: np.ndarray) -> bool:
    return x.dtype == y.dtype and x.shape == y.shape and \
        np.ascontiguousarray(x).tobytes() == np.ascontiguousarray(y).tobytes()


def compare_arrays(new: dict, ref: dict, mode: str = "full") -> dict:
    """new / ref: {array name: ndarray}. Returns {"equal", "arrays_compared", "diffs": {name: detail}}."""
    if mode not in MODES:
        raise ValueError(f"mode {mode!r} not in {MODES}")
    diffs: dict = {}
    if mode == "prefix":                             # cmp_prefix.py cmp(), rule for rule
        names = [k for k in new if k != "phases"]
        compared = len(names)
        for k in names:
            x = new[k]
            if x.dtype.kind not in "fiub":
                continue
            if k not in ref:
                diffs[k] = "missing in reference"
                continue
            y = ref[k]
            if x.ndim == 0 or y.ndim == 0:
                same = np.array_equal(x, y)
            else:
                n = len(x)
                same = x.shape[1:] == y.shape[1:] and n <= len(y) and np.array_equal(x, y[:n])
            if not same:
                diffs[k] = {"new": list(x.shape), "ref": list(y.shape), "first_diff_row": _first_diff_row(x, y, False)}
    else:
        names = sorted(set(new) | set(ref))
        compared = len(names)
        for k in names:
            if k not in ref:
                diffs[k] = "missing in reference"
            elif k not in new:
                diffs[k] = "missing in the re-run"
            elif not _bitwise_equal(new[k], ref[k]):
                x, y = new[k], ref[k]
                diffs[k] = {"new": list(x.shape), "ref": list(y.shape), "new_dtype": str(x.dtype),
                            "ref_dtype": str(y.dtype), "first_diff_row": _first_diff_row(x, y, True)}
    return {"equal": not diffs, "arrays_compared": compared, "diffs": diffs}


def load_npz(p: Path) -> dict:
    with np.load(p, allow_pickle=False) as z:
        return {k: np.array(z[k]) for k in z.files}


def compare_files(new: Path, ref: Path, mode: str = "full") -> dict:
    out = {"new": str(new), "ref": str(ref), "mode": mode}
    for label, p in (("new", new), ("ref", ref)):
        if not Path(p).is_file():
            return {**out, "equal": False, "error": f"{label} file missing"}
    try:
        a, b = load_npz(new), load_npz(ref)
    except (OSError, ValueError) as e:
        return {**out, "equal": False, "error": f"unreadable: {type(e).__name__}: {e}"}
    return {**out, **compare_arrays(a, b, mode)}


def record_diff(a, b, path: str = "") -> list[str]:
    if type(a) is not type(b):
        return [f"{path}: type {type(a).__name__} != {type(b).__name__}"]
    if isinstance(a, dict):
        out = [f"{path}/{k}: missing on one side" for k in sorted(set(a) ^ set(b), key=str)]
        for k in sorted(set(a) & set(b), key=str):
            out += record_diff(a[k], b[k], f"{path}/{k}")
        return out
    if isinstance(a, list):
        if len(a) != len(b):
            return [f"{path}: length {len(a)} != {len(b)}"]
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in record_diff(x, y, f"{path}[{i}]")]
    return [] if a == b else [f"{path}: {a!r} != {b!r}"[:300]]


def _strip(rec: dict) -> dict:
    return {k: v for k, v in rec.items() if k not in RECORD_VOLATILE}


# ---- re-run -----------------------------------------------------------------------------------------------------------
def _sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def reference_problems(results: Path, key: tuple[str, str]) -> list[str]:
    """The recorded record and arrays must agree with each other and with LEDGER.txt (read-only)."""
    rp = I.rec_path(results, key)
    if not rp.is_file():
        return [f"no record {key[0]}/{key[1]} in {results}"]
    try:
        rec = json.loads(rp.read_bytes())
    except ValueError:
        return [f"record {key} does not parse"]
    lines = [x for x in I._lines(results / I.LEDGER, "LEDGER.txt", []) if (x.get("exp"), x.get("tid")) == key]
    if len(lines) != 1:
        return [f"record {key} has {len(lines)} ledger lines"]
    probs = []
    if lines[0].get("sha256") != _sha(rp):
        probs.append(f"record {key}: ledger SHA-256 differs")
    files = rec.get("array_files") or {}
    for n in ARRAY_NAMES:
        ap = I.arr_path(results, key, n)
        if n not in files or not ap.is_file():
            probs.append(f"record {key}: array {n} missing")
            continue
        h = _sha(ap)
        if h != files[n].get("sha256") or h != (lines[0].get("arrays") or {}).get(n):
            probs.append(f"record {key}: array {n} SHA-256 differs from the record or the ledger")
    return probs


def _inside(p: Path, q: Path) -> bool:
    p, q = Path(p).resolve(), Path(q).resolve()
    return p == q or p.is_relative_to(q) or q.is_relative_to(p)


def plan_rerun(results: Path, key: tuple[str, str], scratch: Path, as_runner_worker: bool = False,
               head: str | None = None, git=I._git, mem_available=None) -> dict:
    """Checks everything and returns {"job", "marker", "manifest", "manifest_sha256", "code_problems"}; raises
    Refused. No file is written."""
    results, scratch = Path(results), Path(scratch)
    man_p = results / I.MANIFEST
    if not man_p.is_file():
        raise Refused(f"no manifest in {results}")
    manifest = json.loads(man_p.read_text(encoding="utf-8"))
    trial = next((t for t in manifest.get("trials", []) if (t.get("exp"), t.get("tid")) == key), None)
    if trial is None:
        raise Refused(f"{key[0]}/{key[1]} is not a manifest trial")
    if _inside(scratch, results) or _inside(scratch, R.OUT):
        raise Refused(f"scratch folder {scratch} overlaps the results folder or run.py's scored folder")
    if R.record_path(scratch, key).exists() or any(R.array_path(scratch, key, n).exists() for n in ARRAY_NAMES):
        raise Refused(f"scratch folder {scratch} already holds {key[0]}/{key[1]} (never overwritten)")
    probs = reference_problems(results, key)
    if probs:
        raise Refused("reference record not intact (run verdict.py / integrity.py): " + "; ".join(probs))
    scored = manifest.get("mode") == "scored"
    if scored and not as_runner_worker:
        raise Refused(
            "scored seeds can be re-run only inside a runner worker: seq_tour.scored_tour admits SCORED_SEEDS only "
            "with RUNNER_ENV set, which run.py sets for its own workers only, and run.py has no re-run mode "
            "(freeze-readiness contradiction 9 / N2). --as-runner-worker implements the selfcheck PROPOSAL and needs "
            "the user's approval first.")
    code = I.code_problems(manifest, git)
    if scored and code:
        raise Refused("§7.6 re-runs at the frozen commit: " + "; ".join(code))
    if mem_available is not None:
        mp = R.memory_problems(manifest.get("config") or {}, mem_available())
        if mp:
            raise Refused("; ".join(mp))
    job = {**R.manifest_trial(trial), "commit": manifest.get("commit"), "head": head, "start_k": 0,
           "scored_seeds": [int(trial["seed"])] if scored else None,
           "failure_reason_map": (manifest.get("config") or {}).get("failure_reason_map")}
    return {"job": job, "marker": str(scratch.resolve()) if scored else None, "manifest": manifest,
            "manifest_sha256": _sha(man_p), "code_problems": code}


def execute_job(job: dict, marker: str | None, executor=None, in_process: bool = False) -> tuple:
    """run.run_job in one fresh spawned worker; the worker's RUNNER_ENV is `marker` (or absent)."""
    executor = executor or R.SeqTourExecutor
    if in_process:                                   # unit tests only
        return R.run_job(job, executor)
    old = os.environ.get(R.RUNNER_ENV)
    if marker is None:
        os.environ.pop(R.RUNNER_ENV, None)
    else:
        os.environ[R.RUNNER_ENV] = marker
    try:
        with ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn"), max_tasks_per_child=1) as ex:
            return ex.submit(R.run_job, job, executor).result()
    finally:
        if old is None:
            os.environ.pop(R.RUNNER_ENV, None)
        else:
            os.environ[R.RUNNER_ENV] = old


def keep_result(scratch: Path, key: tuple[str, str], res: dict, now: datetime | None = None) -> Path:
    ts = (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%S.%fZ")
    p = Path(scratch) / f"SELFCHECK_{ts}_{key[0]}_{key[1]}.json"
    with open(p, "x", encoding="utf-8") as f:       # exclusive create: never overwritten
        f.write(json.dumps(res, indent=1, default=list))
    return p


def rerun(results: Path, key: tuple[str, str], scratch: Path, *, as_runner_worker: bool = False, executor=None,
          in_process: bool = False, head: str | None = None, git=I._git, mem_available=R.mem_available_gb,
          now: datetime | None = None) -> dict:
    results, scratch = Path(results), Path(scratch)
    plan = plan_rerun(results, key, scratch, as_runner_worker, head, git, mem_available)
    k, rec, arrays = execute_job(plan["job"], plan["marker"], executor, in_process)
    scratch.mkdir(parents=True, exist_ok=True)
    R.write_trial_files(scratch, key, rec, arrays, start_k=0)
    comps = [{"array": n, **compare_files(R.array_path(scratch, key, n), I.arr_path(results, key, n), "full")}
             for n in ARRAY_NAMES]
    new_rec = json.loads(R.record_path(scratch, key).read_bytes())
    old_rec = json.loads(I.rec_path(results, key).read_bytes())
    rdiff = record_diff(_strip(old_rec), _strip(new_rec))
    res = {"kind": KIND, "results": str(results), "manifest_sha256": plan["manifest_sha256"],
           "manifest_mode": plan["manifest"].get("mode"), "manifest_commit": plan["manifest"].get("commit"),
           "head": head, "code_problems": plan["code_problems"], "key": f"{key[0]}/{key[1]}",
           "scratch": str(scratch), "worker_marker_set": plan["marker"] is not None,
           "scored_seeds_passed": plan["job"]["scored_seeds"], "comparison_mode": "full",
           "harness_exception": bool(rec.get("harness_exception")), "comparisons": comps,
           "record_differences (reported)": rdiff[:50], "n_record_differences": len(rdiff),
           "identical": all(c["equal"] for c in comps) and not rec.get("harness_exception"),
           "time": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    res["file"] = str(keep_result(scratch, key, res, now))
    return res


# ---- command line -------------------------------------------------------------------------------------------------------
def _side(d: Path, key: str | None, tag: str | None, name: str) -> Path:
    if (key is None) == (tag is None):
        raise ValueError("give exactly one of a key (runner names) or a tag (command-line names)")
    return runner_file(d, parse_key(key), name) if key is not None else cli_file(d, tag, name)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rerun")
    r.add_argument("results", type=Path)
    r.add_argument("key", help="EXP/TID of a manifest trial")
    r.add_argument("--scratch", type=Path, required=True)
    r.add_argument("--as-runner-worker", action="store_true",
                   help="scored manifests only; the selfcheck PROPOSAL, use only after the user's approval")
    c = sub.add_parser("compare")
    c.add_argument("--new", type=Path, required=True)
    c.add_argument("--new-key")
    c.add_argument("--new-tag")
    c.add_argument("--ref", type=Path, required=True)
    c.add_argument("--ref-key")
    c.add_argument("--ref-tag")
    c.add_argument("--mode", choices=MODES, default="full")
    a = ap.parse_args(argv)
    if a.cmd == "compare":
        try:
            out = [{"array": n, **compare_files(_side(a.new, a.new_key, a.new_tag, n),
                                                _side(a.ref, a.ref_key, a.ref_tag, n), a.mode)}
                   for n in ARRAY_NAMES]
        except ValueError as e:
            print(f"REFUSED: {e}", file=sys.stderr)
            return 2
        ok = all(x["equal"] for x in out)
        print("SELFCHECK_COMPARE", json.dumps({"mode": a.mode, "results": out, "pass": ok}))
        return 0 if ok else 1
    try:
        key = parse_key(a.key)
        head = R._git("rev-parse", "HEAD")
        res = rerun(a.results, key, a.scratch, as_runner_worker=a.as_runner_worker, head=head)
    except (Refused, ValueError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    except OSError as e:                             # run_job: model load failed LOAD_ATTEMPTS times (e.g. seed guard)
        print(f"REFUSED: the re-run could not start: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    print(f"{'IDENTICAL' if res['identical'] else 'DIFFERS'} {res['key']}  record differences (reported) "
          f"{res['n_record_differences']}  code problems {res['code_problems']}")
    for cmp in res["comparisons"]:
        print(f"  {cmp['array']}: {'equal' if cmp['equal'] else cmp.get('error') or list(cmp['diffs'])[:10]}")
    print(f"kept: {res['file']}")
    return 0 if res["identical"] else 1


if __name__ == "__main__":
    sys.exit(main())
