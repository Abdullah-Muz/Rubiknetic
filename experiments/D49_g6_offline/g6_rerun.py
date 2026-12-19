"""D49 review R10 / decision G-24: the G6 reproducibility re-run (draft §7.6). UNSCORED; DRAFT PROPOSAL; NOT IN FORCE.

UNTESTED AGAINST REAL SIMULATION. Every test drives this module with the FAKE executor (``g6_fake_executor.py``,
replaying committed D10 records) and a deliberately non-deterministic fake; the command line refuses a real re-run
(``g6_exec.REAL_EXECUTION_ENABLED = False``).

What it does, given a finished G6 run folder ``OUT`` and its registered trials document:
  1. SELECT (``select_subset``): the re-run subset is a pure function of the registered trial list and constants fixed
     before the run (``RERUN_SUBSET_RULE``, ``RERUN_SEED``, ``RERUN_K_PER_STAGE``). Trials are grouped by stage (their
     draw-rule kind, ``STAGE_KEY``); inside each group every trial is ranked by SHA-256("seed|exp|tid") and the first k
     are taken. No record, outcome or run file is read, so the choice cannot depend on results. G-24 (i), (ii) open: these
     constants are the placeholder (strictest simple option: seeded, outcome-blind, one per stage as G-24 option a's
     count, but chosen by a fixed rule instead of by hand). ``g6_rerun.py`` is in ``g6_integrity.CODE_FILES``, so the
     constants are pinned by SHA-256 in every G6 manifest.
  2. RE-RUN (``run_rerun``): the selected trials, with the registered config, compile summaries and their own skipped
     draws, go through the same runner (``g6_exec.load_g6_trials`` + ``g6_exec.execute``) into a SEPARATE folder
     (refused if it is inside OUT, contains OUT, or is OUT), at the original manifest commit.
  3. COMPARE (``compare_runs``), every check strict (``TOLERANCES`` is empty):
       * the re-run folder passes ``g6_integrity.check_reproduced`` against the subset document (INVALID /
         RERUN_REQUIRED there -> NOT_REPRODUCED; INCOMPLETE -> INCOMPLETE);
       * manifests: gate, mode, runner, commit, compared environment keys, frozen paths, artifacts, config, compile
         summaries, D49 code SHA-256s and seed guard equal; re-run trial list = the selected subset of the original
         manifest's list (same entries, same order); skipped draws and estimates = the original's restricted to it;
       * per selected trial, the two records field by field after removing only ``HOST_FIELDS`` (host load, memory,
         wall time and start bookkeeping, which differ by construction and do not enter any criterion): every other
         leaf must be equal in its canonical JSON text (floats round-trip exactly, so this is bitwise on doubles; NaN
         and -0.0 are distinguished); JSON key order is compared too (``KEY_ORDER_COMPARED``, strict), and a record
         without a usable ``g6.execution_order`` (old format, review IR-11) is a mismatch with the format reason;
       * per array file (trace, signals): file SHA-256 equal AND decoded content equal (names, dtype, shape, raw
         bytes). Both are required: content equality explains a byte difference, it does not excuse it;
       * a selected trial without an original record (a NO_RECORD / never-started trial), or without a re-run record
         once the re-run has ended, cannot be reproduced: NOT_REPRODUCED, listed in ``no_record_cases`` apart from the
         genuine mismatches (``MISSING_ORIGINAL_RULE``; review IR-10: ``NO_RECORD_RERUN_RULE`` makes such a case
         RERUN_REQUIRED in the combined verdict, never INVALID, and says so).
     Status: NOT_REPRODUCED if any mismatch; otherwise INCOMPLETE if the re-run folder lacks a record; otherwise
     REPRODUCED. ``g6_combined.combined_verdict(..., rerun_out=DIR)`` turns a genuine mismatch into INVALID (G-24 (iii),
     P-202), a no-record case into RERUN_REQUIRED, and clears the R10 item from ``unresolved`` only on REPRODUCED.

Why no tolerance list (``FACT``, read-only sources, nothing re-run here): the G4 executor's clean-path regressions were
bit-identical every time they were checked with ``experiments/D28_g4_planner/cmp_prefix.py`` (trace and every signal
array equal): D46 ``experiments/D46_c2c_check/README.md:8`` (trace 1 array, signals 407 arrays, 0 diffs against two
references); D28 ``experiments/D28_g4_planner/README.md:83`` (409 signal arrays), ``:186`` (407), ``:314-331`` (TF2 120
arrays, TF5 reruns, 193,262 steps with identical per-step ctrl hashes); D42 ``experiments/D42_carry_fixes/README.md:44-62``
(the acceptance procedure). Also ``FACT`` (checked 2026-12-19 in WSL, numpy 2.5.4): ``np.savez_compressed`` writes the
fixed zip time 1980-01-01, so equal arrays give equal ``.npz`` bytes under one environment. ``ASSUMPTION``: the
evidence covers prefixes to handoff 5 and fault tours of about 9-22 ops on one machine, never a 50-100-op G6 solve; a
full-length tour may still diverge (thread scheduling is pinned to 1 thread by the runner). A tolerance may only be
added before the G6 freeze with evidence; a mismatch in a registered re-run makes the run INVALID (G-24 (iii), P-202)
and starts an RCA, never a tolerance chosen afterwards.

Known limit (``INFERENCE``, open under G-24): the subset document keeps only its own trials' skipped draws, so in
scored mode ``g6_draws``' skip-fraction stop rule (PH-13) is evaluated on the subset; a scored re-run with any skipped
draw may be refused by it. Scored re-runs are refused anyway until ``G6_FROZEN``.

Usage (WSL, worktree root, PYTHONPATH=src):
  python experiments/D49_g6_offline/g6_rerun.py select --trials FILE
  python experiments/D49_g6_offline/g6_rerun.py run --out OUT --rerun-out DIR --trials FILE   # refused (real start)
  python experiments/D49_g6_offline/g6_rerun.py compare --out OUT --rerun-out DIR --trials FILE [--base DIR]
Exit codes (compare): 0 REPRODUCED, 1 INCOMPLETE, 4 NOT_REPRODUCED; (run) 2 refused.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_exec as X  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_verdict as V  # noqa: E402

from rubiknetic.g6 import record_order as RORD  # noqa: E402

R4 = X.R4                                            # G4 runner, read-only (file layout helpers)
Refusal = X.Refusal

# ---- G-24 (i), (ii), (iv) placeholders, (iii) decided P-202 (fixed before the run, pinned by the code SHA-256) -----
RERUN_SUBSET_RULE = "sha256_rank_per_stage"
RERUN_SEED = "g6-r10-subset-v1"     # a selection key, not a simulation seed (hashed with exp / tid only)
RERUN_K_PER_STAGE = 1               # G-24 option a: 2 trials for a two-stage block, one per stage
STAGE_KEY = V.STAGE_KEY             # stage = the trial's draw-rule kind; ONE key with the verdict's k/N (review IR-3)
MISSING_ORIGINAL_RULE = "not_reproduced"   # a selected trial without an original record cannot be reproduced
# what a genuine NOT_REPRODUCED mismatch does to the combined verdict: G-24 (iii) DECIDED (P-202, 2026-12-19) =
# "invalid_run", as the G4 precedent P-188 X-2 b (DECISION_LOG line 267, "a non-identical result is INVALID")
RERUN_MISMATCH_RULES = ("rerun_required", "invalid_run")
RERUN_MISMATCH_RULE = "invalid_run"
TOLERANCES: dict = {}               # none: every compared field and array bitwise (see the module docstring)
# Review IR-11: execution order is carried by g6.execution_order (lists, compared position by position like every other
# leaf); a record without a usable order block (old format) is a mismatch with the format reason. JSON key order no
# longer carries meaning, but stays compared (strict default; a re-run of the same executor writes the same order).
KEY_ORDER_COMPARED = True
# Review IR-10: a selected trial that leaves no record (none in the original run: a NO_RECORD / never-started trial,
# i.e. a failed solve; or none in a re-run that has ended) cannot be compared. Strict option, stated in the verdict:
# such a case is "not reproduced (no record)" and makes the combined verdict RERUN_REQUIRED -- never INVALID, not even
# under RERUN_MISMATCH_RULE = "invalid_run" (decided, P-202) -- so the run's status never swings between INVALID and
# REPORTED on whether a selected trial happened to fail without a record. (G-24 (iv) open; the brief recommends the
# next trial in the stage's SHA-256 ranking, option b, not implemented; this is the code default a until decided.)
NO_RECORD_RERUN_RULES = ("rerun_required",)
NO_RECORD_RERUN_RULE = "rerun_required"
# a harness-exception record's traceback carries file paths and line numbers of the host checkout; it is compared on
# its last line (exception type and message); every other field stays bitwise (review IR-10, G-24 (iv))
HARNESS_EXCEPTION_COMPARED = "last_line"
# record fields that differ between two executions by construction and enter no criterion (G4 criteria / g6_verdict
# read none of them): host load and memory at the start, peak RSS, wall time, memory wait, load-error retries (before
# the first control step), and the start bookkeeping (start number, HEAD at that start). manifest_commit is compared.
HOST_FIELDS = ("wall_s", "loadavg_start", "free_mem_gb_start", "peak_rss_mb", "mem_wait", "load_retries", "start_k",
               "start_head")
HOST_FIELDS_G6 = ("over_per_solve_wall_cap",)        # rec["g6"]: derived from wall_s
MANIFEST_EQUAL = ("gate", "mode", "runner", "status", "commit", "frozen_paths", "artifacts", "config",
                  "compile_summaries", "g6_code_sha256", "seed_guard")
STATUSES = ("REPRODUCED", "INCOMPLETE", "NOT_REPRODUCED")
EXIT = {"REPRODUCED": 0, "INCOMPLETE": 1, "NOT_REPRODUCED": 4}


def _canon(x) -> str:
    return json.dumps(x, sort_keys=True, separators=(",", ":"))


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _load_doc(trials) -> dict:
    return json.loads(Path(trials).read_text(encoding="utf-8")) if isinstance(trials, (str, Path)) else trials


# --------------------------------------------------------------------------------------------------------- 1 select
def rank_key(seed: str, t: dict) -> str:
    return _sha(f"{seed}|{t['exp']}|{t['tid']}".encode())


def stage_of(t: dict) -> str:
    return V.stage_of(t)                # the verdict's stage function (review IR-3: R10 groups as k/N does)


def select_subset(doc: dict, seed: str = RERUN_SEED, k: int = RERUN_K_PER_STAGE) -> dict:
    """The re-run subset of a registered trials document: per stage (draw-rule kind, in order of first appearance),
    the k trials with the smallest SHA-256(seed|exp|tid). Reads only the trial list. Returns {rule, seed, k, stages:
    {stage: [tid ...]}, tids: [tid ...] in registered order, ranking: {tid: key}}. ``seed`` / ``k`` overrides are for
    tests; a registered re-run uses the constants."""
    if not isinstance(k, int) or isinstance(k, bool) or k < 1:
        raise ValueError(f"k must be an int >= 1, got {k!r}")
    trials = [t for t in doc.get("trials") or [] if isinstance(t, dict)]
    groups: dict[str, list[dict]] = {}
    for t in trials:
        groups.setdefault(stage_of(t), []).append(t)
    chosen, stages, ranking = set(), {}, {}
    for st, ts in groups.items():
        ranked = sorted(ts, key=lambda t: (rank_key(seed, t), t["exp"], t["tid"]))
        stages[st] = [t["tid"] for t in ranked[:k]]
        for t in ranked[:k]:
            chosen.add((t["exp"], t["tid"]))
            ranking[t["tid"]] = rank_key(seed, t)
    return {"rule": RERUN_SUBSET_RULE, "seed": seed, "k_per_stage": k, "stage_key": ".".join(STAGE_KEY),
            "stages": stages, "tids": [t["tid"] for t in trials if (t["exp"], t["tid"]) in chosen],
            "keys": sorted(chosen, key=lambda e: [t["tid"] for t in trials].index(e[1])), "ranking": ranking}


def subset_document(doc: dict, sel: dict) -> dict:
    """The registered document restricted to the selected trials (same mode, config, compile summaries; skipped
    draws of the selected trials' seeds only)."""
    keys = {tuple(x) for x in sel["keys"]}
    d = copy.deepcopy(doc)
    d["trials"] = [t for t in d.get("trials") or [] if isinstance(t, dict) and (t["exp"], t["tid"]) in keys]
    seeds = {t["seed"] for t in d["trials"]}
    d["skipped_draws"] = [s for s in d.get("skipped_draws") or [] if isinstance(s, dict) and s.get("seed") in seeds]
    return d


# --------------------------------------------------------------------------------------------------------- 2 re-run
def folder_problems(out: Path, rerun_out: Path) -> list[str]:
    a, b = Path(out).resolve(), Path(rerun_out).resolve()
    probs = []
    if a == b:
        probs.append("the re-run folder is the original run folder")
    elif a in b.parents:
        probs.append("the re-run folder is inside the original run folder (its files would make that run INVALID)")
    elif b in a.parents:
        probs.append("the original run folder is inside the re-run folder")
    return probs


def run_rerun(out, trials, rerun_out, *, executor, base: Path = X.REPO, env: dict, head: str,
              seed: str = RERUN_SEED, k: int = RERUN_K_PER_STAGE, **execute_kw) -> dict:
    """Re-executes the selected trials of the finished run ``out`` into ``rerun_out`` through ``g6_exec.execute``
    (in tests: the fake executor). Commit = the original manifest's commit. Raises Refusal / Interrupted / CapReached
    as ``execute``. Returns {selection, written}."""
    out, rerun_out = Path(out), Path(rerun_out)
    probs = folder_problems(out, rerun_out)
    man_p = out / R4.MANIFEST
    if not man_p.exists():
        probs.append(f"no manifest in {out} (not a G6 run folder)")
    if probs:
        raise Refusal("refusing re-run: " + "; ".join(probs))
    manifest = json.loads(man_p.read_text(encoding="utf-8"))
    if manifest.get("gate") != "G6":
        raise Refusal(f"refusing re-run: manifest gate {manifest.get('gate')!r} is not G6")
    reg = _load_doc(trials)
    sel = select_subset(reg, seed, k)
    doc, info = X.load_g6_trials(subset_document(reg, sel), base=base)
    n = X.execute(rerun_out, doc, info, manifest["commit"], env, head, executor=executor, **execute_kw)
    return {"selection": sel, "written": n}


# -------------------------------------------------------------------------------------------------------- 3 compare
def leaf_diffs(a, b, path: str = "", out: list | None = None, limit: int = 50) -> list[str]:
    """Paths where the canonical JSON of two values differs (dict keys, list positions, leaves)."""
    out = [] if out is None else out
    if len(out) >= limit:
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        if KEY_ORDER_COMPARED and set(a) == set(b) and list(a) != list(b):   # review IR-11 (strict; see constant)
            out.append(f"{path or '<record>'}: key order differs (original {list(a)[:5]} vs re-run {list(b)[:5]})")
        for key in sorted(set(a) | set(b), key=str):
            p = f"{path}.{key}" if path else str(key)
            if key not in a or key not in b:
                out.append(f"{p}: only in {'re-run' if key not in a else 'original'}")
            else:
                leaf_diffs(a[key], b[key], p, out, limit)
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            leaf_diffs(x, y, f"{path}[{i}]", out, limit)
        return out
    if _canon(a) != _canon(b):
        out.append(f"{path}: original {_canon(a)[:60]} != re-run {_canon(b)[:60]}")
    return out


def comparable(rec: dict) -> dict:
    r = {k: v for k, v in rec.items() if k not in HOST_FIELDS}
    if HARNESS_EXCEPTION_COMPARED == "last_line" and isinstance(r.get("harness_exception"), str):
        lines = [x for x in r["harness_exception"].splitlines() if x.strip()]
        r["harness_exception"] = {"last_line": lines[-1] if lines else ""}
    if isinstance(r.get("g6"), dict):
        r["g6"] = {k: v for k, v in r["g6"].items() if k not in HOST_FIELDS_G6}
    return r


def npz_content(data: bytes) -> tuple[dict | None, str | None]:
    import numpy as np
    try:
        with np.load(io.BytesIO(data), allow_pickle=False) as z:
            return {n: (z[n].dtype.str, list(z[n].shape), _sha(z[n].tobytes())) for n in z.files}, None
    except (ValueError, OSError) as e:                 # object arrays need pickle: not decoded (bytes still compared)
        return None, f"{type(e).__name__}: {e}"


def array_diffs(a: bytes, b: bytes, tag: str) -> list[str]:
    """File bytes (SHA-256) and decoded content (names, dtype, shape, raw bytes) must both be equal."""
    d = []
    if _sha(a) != _sha(b):
        d.append(f"{tag}: file SHA-256 differs")
    ca, ea = npz_content(a)
    cb, eb = npz_content(b)
    if ca is None or cb is None:
        if _sha(a) != _sha(b):
            d.append(f"{tag}: content not decodable without pickle ({ea or eb}); bytes differ")
        return d
    for n in sorted(set(ca) | set(cb)):
        if n not in ca or n not in cb:
            d.append(f"{tag}: array {n} only in {'re-run' if n not in ca else 'original'}")
        elif ca[n] != cb[n]:
            what = [w for w, x, y in zip(("dtype", "shape", "bytes"), ca[n], cb[n]) if x != y]
            d.append(f"{tag}: array {n} differs ({', '.join(what)})")
    return d


def manifest_diffs(mo: dict, mr: dict, sel: dict) -> list[str]:
    d = []
    for f in MANIFEST_EQUAL:
        if _canon(mo.get(f)) != _canon(mr.get(f)):
            d.append(f"manifest {f} differs")
    eo, er = mo.get("environment") or {}, mr.get("environment") or {}
    for key in R4.ENV_COMPARED:
        if _canon(eo.get(key)) != _canon(er.get(key)):
            d.append(f"manifest environment.{key} differs: {eo.get(key)!r} != {er.get(key)!r}")
    keys = {tuple(x) for x in sel["keys"]}
    want = [t for t in mo.get("trials") or [] if (t.get("exp"), t.get("tid")) in keys]
    if len(want) != len(keys):
        d.append(f"selected trials missing from the original manifest: "
                 f"{sorted(k[1] for k in keys - {(t.get('exp'), t.get('tid')) for t in want})}")
    if _canon(mr.get("trials")) != _canon(want):
        d.append("re-run trial list != the selected subset of the original manifest's trial list")
    seeds = {t.get("seed") for t in want}
    if _canon(mr.get("skipped_draws")) != _canon([s for s in mo.get("skipped_draws") or []
                                                   if isinstance(s, dict) and s.get("seed") in seeds]):
        d.append("re-run skipped draws != the original's restricted to the subset")
    tids = {t.get("tid") for t in want}
    if _canon(mr.get("estimates")) != _canon({t: e for t, e in (mo.get("estimates") or {}).items() if t in tids}):
        d.append("re-run estimates != the original's restricted to the subset")
    return d


def compare_runs(out, rerun_out, trials, plan_root: Path = X.REPO, *, seed: str = RERUN_SEED,
                 k: int = RERUN_K_PER_STAGE, rerun_stopped: str | None = None, **integrity_kw) -> dict:
    """R10 comparison of a re-run folder with the original run folder (read-only). ``integrity_kw``: passed to
    ``g6_integrity.check_reproduced`` for the re-run folder (code, git, check_code, check_artifacts,
    attempt_registry). ``rerun_stopped``: the operator states the re-run has ended (as g6_exec.RUN_STOP_REASONS); it
    has also ended once MAX_STARTS starts are used. A selected trial without a record in the original, or in an ended
    re-run, is a ``no_record_cases`` entry (IR-10), kept apart from genuine ``mismatches``."""
    out, rerun_out = Path(out), Path(rerun_out)
    reg = _load_doc(trials)
    sel = select_subset(reg, seed, k)
    sub = subset_document(reg, sel)
    if rerun_stopped is not None and rerun_stopped not in X.RUN_STOP_REASONS:
        raise ValueError(f"rerun_stopped {rerun_stopped!r} not in {X.RUN_STOP_REASONS}")
    mism, notes, per, no_rec = list(folder_problems(out, rerun_out)), [], {}, []
    rerun_ended = rerun_stopped is not None or len(R4.read_lines(Path(rerun_out) / R4.STARTS)) >= X.MAX_STARTS
    rr = GI.check_reproduced(rerun_out, registered=sub, plan_root=plan_root, **integrity_kw)
    incomplete = False
    if rr["status"] in ("INVALID", "RERUN_REQUIRED"):
        mism += [f"re-run folder integrity {rr['status']}: {p}" for p in rr["problems"][:10] if isinstance(p, str)]
        if rr["status"] == "RERUN_REQUIRED":
            mism.append("re-run folder integrity RERUN_REQUIRED (checks did not reproduce)")
    elif rr["status"] == "INCOMPLETE":
        incomplete = True
        notes += [str(p) for p in rr["problems"]]
    try:
        mo = json.loads((out / R4.MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        mo = {}
        mism.append(f"original manifest unreadable: {type(e).__name__}")
    mr = rr["manifest"] or {}
    if mo and mr:
        mism += manifest_diffs(mo, mr, sel)
    for key in [tuple(x) for x in sel["keys"]]:
        tid = key[1]
        po, pr = R4.record_path(out, key), R4.record_path(rerun_out, key)
        row = {"original": po.exists(), "rerun": pr.exists(), "fields_compared": 0, "arrays_compared": 0,
               "diffs": []}
        per[tid] = row
        if not po.exists():
            if MISSING_ORIGINAL_RULE == "not_reproduced":
                row["diffs"].append("no original record (NO_RECORD / never started, a failed solve): cannot be "
                                    "reproduced")
                no_rec.append(f"{tid}: {row['diffs'][-1]}")
            continue
        if not pr.exists():
            if rerun_ended:
                row["diffs"].append("the re-run has ended and left no record: not reproduced")
                no_rec.append(f"{tid}: {row['diffs'][-1]}")
            else:
                incomplete = True
            continue
        ro, rn = json.loads(po.read_bytes()), json.loads(pr.read_bytes())
        for side, r in (("original", ro), ("re-run", rn)):     # review IR-11: order only from g6.execution_order
            row["diffs"] += [f"{side} record: {x}" for x in RORD.order_problems(r)]
        co, cn = comparable(ro), comparable(rn)
        row["fields_compared"] = len(set(co) | set(cn))
        row["diffs"] += [f"record {x}" for x in leaf_diffs(co, cn)]
        names = sorted(set((ro.get("array_files") or {})) | set((rn.get("array_files") or {})))
        for n in names:
            ao, an = R4.array_path(out, key, n), R4.array_path(rerun_out, key, n)
            if not (ao.exists() and an.exists()):
                row["diffs"].append(f"array {n}: file missing in {'original' if not ao.exists() else 're-run'}")
                continue
            row["arrays_compared"] += 1
            row["diffs"] += array_diffs(ao.read_bytes(), an.read_bytes(), f"array {n}")
        mism += [f"{tid}: {x}" for x in row["diffs"]]
    status = "NOT_REPRODUCED" if (mism or no_rec) else "INCOMPLETE" if incomplete else "REPRODUCED"
    return {"label": "UNSCORED D49 R10 reproducibility re-run comparison (G-24 placeholder rule)", "status": status,
            "selection": sel, "rerun_integrity": rr["status"], "mismatches": mism, "no_record_cases": no_rec,
            "no_record_rule": NO_RECORD_RERUN_RULE, "rerun_ended": rerun_ended, "notes": notes, "trials": per,
            "tolerances": dict(TOLERANCES), "host_fields_excluded": list(HOST_FIELDS) + [
                f"g6.{x}" for x in HOST_FIELDS_G6], "missing_original_rule": MISSING_ORIGINAL_RULE}


# ------------------------------------------------------------------------------------------------------------- CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D49 G6 reproducibility re-run (R10; UNSCORED DRAFT)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("select")
    s.add_argument("--trials", type=Path, required=True)
    for name in ("run", "compare"):
        p = sub.add_parser(name)
        p.add_argument("--out", type=Path, required=True)
        p.add_argument("--rerun-out", type=Path, required=True)
        p.add_argument("--trials", type=Path, required=True)
        p.add_argument("--base", type=Path, default=X.REPO)
    a = ap.parse_args(argv)
    if a.cmd == "select":
        print(json.dumps(select_subset(_load_doc(a.trials)), indent=1, default=list))
        return 0
    if a.cmd == "run":
        probs = folder_problems(a.out, a.rerun_out)
        if not X.REAL_EXECUTION_ENABLED:
            probs.append("REAL_EXECUTION_ENABLED = False (a real re-run needs the same approvals as a G6 start)")
        print("REFUSED: " + "; ".join(probs) if probs else "REFUSED: real execution path not wired in D49",
              file=sys.stderr)
        return X.EXIT_REFUSED
    r = compare_runs(a.out, a.rerun_out, a.trials, a.base)
    print(json.dumps({k: r[k] for k in ("label", "status", "selection", "rerun_integrity", "mismatches", "trials")},
                     indent=1, default=list))
    return EXIT[r["status"]]


if __name__ == "__main__":
    sys.exit(main())
