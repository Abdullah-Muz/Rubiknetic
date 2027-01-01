"""G4 selfcheck: reproducibility re-run of one recorded trial (experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md §7.6,
§4 G4-8, §5.6; freeze-readiness proposal §10 item 3c and N2; DRAFT, NOT IN FORCE). Nothing in run.py is changed.

rerun     re-executes one manifest trial of a results folder the way run.py's worker does (run.run_job in a fresh
          spawned process, max_tasks_per_child=1, the executor run.SeqTourExecutor) and compares the trace and every
          signal array, bitwise, with the recorded ones.
          REGISTERED FOLDER (§7.6, addendum R3-60, review 1 NB3; the default, and the only choice for a scored
          manifest): every attempt is written into the fixed folder RESULTS_DIR/../selfcheck_runs
          (verdict.selfcheck_dir), which the operator cannot choose:
            1. before the tour, a "start" line is appended to selfcheck_runs/SELFCHECK_RUNS.txt (append-only JSON
               lines; each line carries its sequence number n and the SHA-256 of the whole file before it, a hash
               chain) with the attempt number (1, 2, ... over the folder), the key and the manifest SHA-256, and the
               attempt folder selfcheck_runs/attempt_<NNNN>/ is created (exclusive);
            2. the comparison is made in memory, and the result is kept as selfcheck_runs/SELFCHECK_<NNNN>_<exp>_<tid>
               .json (exclusive create) and logged by a "result" line (file SHA-256, identical) BEFORE any re-run file
               is written, so no re-run array can be inspected before its result is kept;
            3. then the re-run's files go into attempt_<NNNN>/ with run.py's own writer (run.write_trial_files).
          verdict.py reads EVERY attempt there for the run's manifest: a non-identical result, or a folder that does
          not reconcile with its log (hash chain, deleted / added / edited files), makes the run INVALID; a started
          attempt without a result (a re-run that crashed or was stopped) is reported. A further attempt for a key that
          already has a result for the manifest is refused (exit 2), and so is any attempt while the folder does not
          reconcile. One selfcheck at a time per folder (the log has no lock; a broken chain is detected).
          A POWER CUT in between (P-300, rule 6: always resumed) is mended before the next attempt (repair_log): a torn last line of the log
          goes to RESULTS/../set_aside/, a whole one gets its line end; an attempt folder without a start line (empty: no tour had
          begun) is removed; a whole result file without its line gets the line, so a result is neither lost nor drawn again; a torn result
          file is set aside, its attempt counts as broken off. Anything else that does not reconcile is refused. An attempt that ends with a
          Python error leaves an "end" line with that error; verdict.py judges it (rule 6).
          FREE SCRATCH (--scratch DIR; smoke manifests only, e.g. the freeze-time real re-run of a D10 pilot record):
          the old behaviour, never read by verdict.py: the re-run's files and SELFCHECK_<UTC %Y%m%dT%H%M%S.%fZ>_<exp>_
          <tid>.json go into DIR (exclusive create).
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
          path (contradiction 9) and selfcheck is not run.py, so without --as-runner-worker this REFUSES (exit 2).
          --as-runner-worker sets RUNNER_ENV=<attempt folder> for the one spawned worker and passes scored_seeds=[that
          trial's seed] only (narrower than run.py's full list). Approved by P-187 N-R3-3 a (the §7.6 scored re-run
          path, disclosed): it relies on the guard's truthiness check, against seq_tour's comment that only run.py sets
          the marker. The marker value is the attempt folder, so a resume of a run (run.leftover_workers matches
          RUNNER_ENV=<its own results folder>) never sees this worker.
A scored re-run also requires the frozen paths at HEAD to equal the manifest commit's (integrity.code_problems): §7.6
re-runs "at the frozen commit". For a smoke manifest a difference is recorded, not refused.

Read-only on the results folder. Before re-running, the reference record's array SHA-256s must agree with the files
and with LEDGER.txt (otherwise run verdict.py / integrity.py first).

Usage (WSL, repo root):
  python experiments/E9_scored_g4/selfcheck.py rerun RESULTS_DIR EXP/TID [--as-runner-worker]   (registered folder)
  python experiments/E9_scored_g4/selfcheck.py rerun RESULTS_DIR EXP/TID --scratch DIR          (smoke manifests only)
  python experiments/E9_scored_g4/selfcheck.py compare --new DIR (--new-key EXP/TID | --new-tag TAG)
         --ref DIR (--ref-key EXP/TID | --ref-tag TAG) [--mode full|prefix]
Exit codes: 0 identical, 1 differs, 2 refused.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import io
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
V = importlib.import_module("experiments.E9_scored_g4.verdict")   # the registered folder's names and its reader

KIND = "G4 selfcheck rerun (draft §7.6)"
MODES = ("full", "prefix")
ARRAY_NAMES = R.ARRAY_NAMES                          # ("trace", "signals")
RECORD_VOLATILE = {"wall_s", "loadavg_start", "free_mem_gb_start", "peak_rss_mb", "load_retries", "start_head",
                   "start_k", "array_files"}         # runner fields that differ by run, not by physics


class Refused(Exception):
    pass


# ---- after a power cut ------------------------------------------------------------------------------------------------
def _aside(d: Path, name: str, data: bytes) -> dict:
    """Keeps ``data`` in RESULTS/../set_aside/ and returns what the log says of it."""
    keep = Path(d).parent / "set_aside"
    keep.mkdir(exist_ok=True)
    sha = hashlib.sha256(data).hexdigest()
    p = keep / f"{sha[:12]}__{name}"
    if not (p.exists() and p.read_bytes() == data):
        with open(p, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
    return {"file": name, "bytes": len(data), "sha256": sha, "kept": f"set_aside/{p.name}"}


def repair_log(d: Path) -> list[dict]:
    """Mends what V.broken_off() finds (module docstring); returns what the next start line has to say of it."""
    left, said, p = V.broken_off(d), [], Path(d) / V.SELFCHECK_LOG
    if "log" in left:
        b = p.read_bytes()
        head, tail = V.whole_lines(b)
        said.append(_aside(d, V.SELFCHECK_LOG, tail) if tail else {"file": V.SELFCHECK_LOG, "line_end_added": True})
        with open(p, "r+b") as f:
            f.truncate(min(len(head), len(b)))
            f.seek(0, 2)
            f.write(head[len(b):])
            f.flush()
            os.fsync(f.fileno())
    if "dir" in left:
        left["dir"].rmdir()
        said.append({"removed_empty": left["dir"].name})
    if "result" in left:
        n, start, f = left["result"]
        data = f.read_bytes()
        try:
            s = json.loads(data)
        except ValueError:
            s = None
        if isinstance(s, dict) and s.get("kind") == KIND and (s.get("attempt"), s.get("key"), s.get("manifest_sha256")) == (n, start["key"], start["manifest_sha256"]) and isinstance(s.get("identical"), bool):
            append_log(d, {"event": "result", "attempt": n, "key": s["key"], "manifest_sha256": s["manifest_sha256"], "file": f.name, "file_sha256": hashlib.sha256(data).hexdigest(),
                           "identical": s["identical"], "time": _utc(), "reconciled": True, "set_aside": said})
            return []
        said.append(_aside(d, f.name, data))
        f.unlink()
    return said


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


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
            "(freeze-readiness contradiction 9 / N2). Give --as-runner-worker (the §7.6 scored re-run path, "
            "P-187 N-R3-3 a).")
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
    R.pin_threads()                                  # as run.py: before the worker is spawned (§7.3, R3-64)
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
    """Free-scratch mode (smoke only): SELFCHECK_<UTC>_<exp>_<tid>.json in the scratch folder (never read by
    verdict.py)."""
    ts = (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%S.%fZ")
    p = Path(scratch) / f"SELFCHECK_{ts}_{key[0]}_{key[1]}.json"
    with open(p, "x", encoding="utf-8") as f:       # exclusive create: never overwritten
        f.write(json.dumps(res, indent=1, default=list))
    return p


# ---- the registered folder (§7.6, addendum R3-60, review 1 NB3) --------------------------------------------------------
def append_log(d: Path, entry: dict) -> dict:
    """Appends one line to d/SELFCHECK_RUNS.txt with its sequence number n and the SHA-256 of the file before it (the
    hash chain verdict.read_selfcheck_log checks). Refuses while the existing log does not verify."""
    p = Path(d) / V.SELFCHECK_LOG
    before = p.read_bytes() if p.is_file() else b""
    lines, probs = V.read_selfcheck_log(d)
    if probs:
        raise Refused("the registered selfcheck log does not verify: " + "; ".join(probs))
    line = {**entry, "n": len(lines) + 1, "prev_sha256": hashlib.sha256(before).hexdigest()}
    with open(p, "ab") as f:
        f.write((json.dumps(line, sort_keys=True) + "\n").encode())
        f.flush()
        os.fsync(f.fileno())
    return line


def _manifest_mode(results: Path) -> str | None:
    try:
        m = json.loads((Path(results) / I.MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None                                  # plan_rerun refuses with the reason
    return m.get("mode") if isinstance(m, dict) else None


def _compare_in_memory(arrays: dict, results: Path, key: tuple[str, str], new_dir: Path) -> list[dict]:
    """§7.6 full comparison of the re-run's npz bytes (as run.run_job returned them, before anything is written) with
    the recorded files. Same rules and result shape as compare_files."""
    out = []
    for n in ARRAY_NAMES:
        ref = I.arr_path(results, key, n)
        base = {"array": n, "new": str(R.array_path(new_dir, key, n)), "ref": str(ref), "mode": "full"}
        if n not in arrays:
            out.append({**base, "equal": False, "error": "new file missing"})
            continue
        if not ref.is_file():
            out.append({**base, "equal": False, "error": "ref file missing"})
            continue
        try:
            with np.load(io.BytesIO(arrays[n]), allow_pickle=False) as z:
                a = {k: np.array(z[k]) for k in z.files}
            b = load_npz(ref)
        except (OSError, ValueError) as e:
            out.append({**base, "equal": False, "error": f"unreadable: {type(e).__name__}: {e}"})
            continue
        out.append({**base, **compare_arrays(a, b, "full")})
    return out


def rerun(results: Path, key: tuple[str, str], scratch: Path | None = None, *, as_runner_worker: bool = False,
          executor=None, in_process: bool = False, head: str | None = None, git=I._git,
          mem_available=R.mem_available_gb, now: datetime | None = None) -> dict:
    """scratch None: the registered folder (module docstring; the only choice for a scored manifest). A scratch folder:
    free-scratch mode, smoke manifests only."""
    results = Path(results)
    reg = scratch is None
    kstr = f"{key[0]}/{key[1]}"
    if reg:
        d, said = V.selfcheck_dir(results), []
        if V.broken_off(d):                           # first whether this attempt may start at all: a refusal changes nothing
            plan_rerun(results, key, d / "next", as_runner_worker, head, git, mem_available)
            said = repair_log(d)
            print(f"{V.SELFCHECK_LOG}: mended after a power cut (§7.3)", flush=True)
        bad = V.selfcheck_runs_findings(results, None)["folder_problems"]
        if bad:
            raise Refused(f"the registered selfcheck folder {d} does not reconcile (nothing written): " + "; ".join(bad))
        lines, _ = V.read_selfcheck_log(d)
        n = sum(x.get("event") == "start" for x in lines) + 1
        scratch = d / V.selfcheck_attempt_dir_name(n)
    else:
        scratch = Path(scratch)
        if _manifest_mode(results) == "scored":
            raise Refused(f"a scored re-run is written only into the registered folder {V.selfcheck_dir(results)} "
                          "(§7.6, addendum R3-60): --scratch is refused for a scored manifest")
    plan = plan_rerun(results, key, scratch, as_runner_worker, head, git, mem_available)
    if reg:
        found = V.selfcheck_runs_findings(results, plan["manifest_sha256"])
        if found["folder_problems"]:
            raise Refused(f"the registered selfcheck folder {d} does not reconcile (nothing written): "
                          + "; ".join(found["folder_problems"]))
        done = [a for a in found["attempts"] if a["key"] == kstr]
        if done:
            raise Refused(f"{kstr} already has a result for this manifest in {d} (attempt {done[0]['attempt']}); "
                          "verdict.py reads every attempt, and a further attempt is refused")
        d.mkdir(parents=True, exist_ok=True)
        try:
            scratch.mkdir()                          # exclusive: reserves attempt n
        except FileExistsError as e:
            raise Refused(f"attempt folder {scratch} already exists (unlogged): the folder does not reconcile") from e
        append_log(d, {"event": "start", "attempt": n, "key": kstr, "manifest_sha256": plan["manifest_sha256"],
                       "attempt_dir": scratch.name, "head": head, **({"set_aside": said} if said else {}),
                       "time": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    try:
        k, rec, arrays = execute_job(plan["job"], plan["marker"], executor, in_process)
        comps = _compare_in_memory(arrays, results, key, scratch)
        old_rec = json.loads(I.rec_path(results, key).read_bytes())
        rdiff = record_diff(_strip(old_rec), _strip(rec))
    except BaseException as e:
        if reg:
            append_log(d, {"event": "end", "attempt": n, "key": kstr, "manifest_sha256": plan["manifest_sha256"], "error": f"{type(e).__name__}: {e}"[:2000], "time": _utc()})
        raise
    res = {"kind": KIND, "results": str(results), "manifest_sha256": plan["manifest_sha256"],
           "manifest_mode": plan["manifest"].get("mode"), "manifest_commit": plan["manifest"].get("commit"),
           "head": head, "code_problems": plan["code_problems"], "key": kstr,
           "scratch": str(scratch), "registered_folder": str(d) if reg else None, "attempt": n if reg else None,
           "worker_marker_set": plan["marker"] is not None, "threads": R.thread_env(),
           "scored_seeds_passed": plan["job"]["scored_seeds"], "comparison_mode": "full",
           "harness_exception": bool(rec.get("harness_exception")), "comparisons": comps,
           "record_differences (reported)": rdiff[:50], "n_record_differences": len(rdiff),
           "identical": all(c["equal"] for c in comps) and not rec.get("harness_exception"),
           "time": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    if reg:                                          # the result is kept and logged before any re-run file is written
        p = d / V.selfcheck_result_name(n, kstr)
        data = json.dumps(res, indent=1, default=list).encode()
        with open(p, "xb") as f:                     # exclusive create: never overwritten
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        append_log(d, {"event": "result", "attempt": n, "key": kstr, "manifest_sha256": plan["manifest_sha256"],
                       "file": p.name, "file_sha256": hashlib.sha256(data).hexdigest(), "identical": res["identical"],
                       "time": datetime.now(timezone.utc).isoformat(timespec="seconds")})
        res["file"] = str(p)
        try:
            R.write_trial_files(scratch, key, rec, arrays, start_k=0)
        except OSError as e:                         # the result is already kept and logged
            res["trial_files_error"] = f"{type(e).__name__}: {e}"
        return res
    scratch.mkdir(parents=True, exist_ok=True)
    R.write_trial_files(scratch, key, rec, arrays, start_k=0)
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
    r.add_argument("--scratch", type=Path, default=None,
                   help="smoke manifests only: a free scratch folder, never read by verdict.py (default: the "
                        "registered folder RESULTS_DIR/../selfcheck_runs; a scored manifest always uses it)")
    r.add_argument("--as-runner-worker", action="store_true",
                   help="scored manifests: the §7.6 scored re-run path (P-187 N-R3-3 a)")
    c = sub.add_parser("compare")
    c.add_argument("--new", type=Path, required=True)
    c.add_argument("--new-key")
    c.add_argument("--new-tag")
    c.add_argument("--ref", type=Path, required=True)
    c.add_argument("--ref-key")
    c.add_argument("--ref-tag")
    c.add_argument("--mode", choices=MODES, default="full")
    a = ap.parse_args(argv)
    if (bad := R.optimize_problems()):               # as run.py (§7.3, R3-74): python -O strips seq_tour's guards
        print("REFUSED: " + "; ".join(bad), file=sys.stderr)
        return 2
    R.pin_threads()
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
    print(f"kept: {res['file']}" + (f"  (attempt {res['attempt']}, logged in {res['registered_folder']})"
                                     if res.get("attempt") else "  (free scratch: never read by verdict.py)"))
    if res.get("trial_files_error"):
        print(f"  the re-run's files were not written ({res['trial_files_error']}); the result is kept and logged")
    return 0 if res["identical"] else 1


if __name__ == "__main__":
    sys.exit(main())
