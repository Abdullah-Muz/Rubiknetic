"""D49 C4: G6 runner -- execution path with start / resume bookkeeping (UNSCORED; DRAFT PROPOSAL; NOT IN FORCE).

UNTESTED AGAINST REAL SIMULATION. Every test drives this module with a FAKE executor (``g6_fake_executor.py``) that
replays committed D10 records. The real adapter (``SeqTourG6Executor``) is written but has never been run; the
command line refuses a real start (``REAL_EXECUTION_ENABLED = False``) until C6 / C7 are signed off with G4, S1 (full
solve compile) has run and the user approves a G6 preparation run. A scored G6 start is refused (``G6_FROZEN``).

What a start does (modelled on ``experiments/E9_scored_g4/run.py`` = "the G4 runner", which is G4-frozen and is
loaded READ-ONLY through ``d49_readonly``; its file primitives and resume helpers are CALLED, nothing in it is changed):
  * trials: ``g6_runner.validate_trials`` (C4 dry-run checks: hashes, draw rule, scramble, plan spec re-verified,
    compiled plan "scramble o plan = identity" in both cube models, seeds, budget, memory gate) plus the G6 config
    (seed guard C6, retry budget C7, caps), "every trial compiled" and the skipped-draw rule against the hashed
    compile summaries and plan specs (``g6_draws``, review R4); any problem refuses the start (exit 2);
  * first start (empty folder): MANIFEST.json (gate G6, trial list with plan-spec and plan SHA-256, config,
    environment, the G4 FROZEN_PATHS the executor depends on, artifacts, SHA-256 of the D49 runner code, per-trial
    budget estimates), linked atomically (one first start only);
  * every start: refused (no start used) on dirty G4 frozen paths, low free memory, an exceeded compute cap, or (resume)
    a manifest mismatch (trial list, config, environment, artifacts, frozen paths changed between commits, D49 code
    changed), files the G4 verdict would count as INVALID, ledger problems or a broken STARTS hash chain; at most
    MAX_STARTS starts. A start appends one STARTS line (hash chain: manifest_sha256, prev_starts_sha256), stops
    leftover workers of an earlier start, moves in-flight temporary files and orphan arrays to _interrupted/ and
    reconciles a record without a ledger line (G4 plan_resume / apply_resume);
  * kill-and-resume at TRIAL granularity: a record's presence means the trial is done; an interrupted tour has no
    record and is re-run from t0 at the next start (no in-tour checkpoint: D48 D-6 a, C9_CHECKPOINT_DESIGN.md);
  * per trial (parent): compute cap (used = summed wall_s of the run's records, a lower bound; the next trial's busy-host
    estimate is added; above ``compute_cap_h`` the run STOPS before starting the trial: STOP-AND-REPORT, exit 4 --
    G4 only logs; PROPOSAL), then the memory gate (threshold = max(config min_free_mem_gb, the trial's D48 peak-RSS
    estimate + the in-flight trials' remaining growth + 2.0 GB floor); the G4 wait / MEMWAIT / interrupt rule);
  * per trial (worker, one tour per spawned process): plan SHA-256 and retry budget re-checked before the tour;
    ``executor.run_tour``; load errors (before the first control step) retried LOAD_ATTEMPTS times, then an
    interruption; MemoryError / OSError after it: interruption; any other exception: a failing record
    (failure_reason OTHER); the record = executor record + G4-style runner metadata + a ``g6`` block (scramble in
    both models, draw rule, solution, recolouring, provenance, seed guard, retry budget, estimate) as C5 expects;
  * files: arrays, then the record, then one LEDGER.txt line (record SHA-256 + array SHA-256s; C11) -- G4
    write_trial_files: temporary file, fsync, os.link, never overwritten;
  * BEGUN.txt (G6, review R2): the parent appends one hash-chained line {start, exp, tid, time, prev_begun_sha256}
    (fsync) before it hands a trial to a worker, so a trial that dies without a record stays visible to the verdict
    (counted in k/N, decision G-27; g6_verdict.aggregate).

C6 SEED GUARD (``config.seed_guard``; semantics need G4 sign-off before any real use):
  "dev"           every trial seed lies in seq_tour.SEEDS_OK (29875-29899, 28100-28199); scored_seeds=None; nothing
                  of the scored path is used. G4_RESERVED_SEEDS 28151-28199 are refused in EVERY mode (below).
  "runner_seeds"  the manifest's trial seeds are passed as ``scored_seeds`` to ``seq_tour.scored_tour``, which admits
                  them only when its worker marker ``E9_SCORED_G4_RESULTS`` is set; this runner sets that variable (to
                  the G6 results folder) in its own process tree. No frozen edit, but it reuses the G4 scored-seed
                  path and marker for non-G4 seeds -- a reinterpretation of P-185 that G4 sign-off must accept (or
                  replace by a SEEDS_OK / marker change in seq_tour.py after sign-off). The G4 runner's leftover-worker
                  scan matches its own folder only, so it never stops a G6 worker and vice versa.
  Entry point: ``seq_tour.scored_tour(seed, hold, plan_path, fault=None, fault_op=None, scored_seeds)``, which calls
  the public ``run(seed, hold, plan_path)`` with the default ``stop_after`` (whole plan). ``run``'s ``stop_after`` is
  not reachable through ``scored_tour``: a partial solve (G6 outline S2) needs the command line (dev seed) instead.
C7 RETRY BUDGET: ``seq_tour.RETRY_MAX_TOUR = 3`` (and criteria.py's copy) is frozen; ``config.retry_max_tour`` must
  equal it (3) and the worker checks the executor's value before every tour (a mismatch is a load error, never a
  record). A G6 budget (about 10, G6 brief D-10) needs a frozen-file change after G4 sign-off (outline Q-11).

Usage (WSL, worktree root, PYTHONPATH=src):
  python experiments/D49_g6_offline/g6_exec.py smoke --trials FILE --out DIR --dry-run
  python experiments/D49_g6_offline/g6_exec.py smoke --trials FILE --out DIR     # refused: REAL_EXECUTION_ENABLED
  python experiments/D49_g6_offline/g6_exec.py verdict --out DIR --trials FILE   # C5 over a run folder (read-only)
Exit codes: 0 complete / ok, 2 refused, 3 interrupted (resume with the same command), 4 stopped at the compute cap.
Verdict exit codes: 0 REPORTED, 1 INCOMPLETE, 4 INVALID / RERUN_REQUIRED (g6_integrity).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing
import os
import re
import sys
import time
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor
from concurrent.futures import wait as futures_wait
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import d49_readonly as RO  # noqa: E402
import g6_draws as GD  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_runner as RN, g6_interruptions as IN, g6_camera_run as CR  # noqa: E401,E402

from rubiknetic.g6 import record_order as RORD  # noqa: E402

R4 = RN.R4                                           # G4 runner, read-only
REPO = RO.REPO
Refusal, Interrupted = R4.Refusal, R4.Interrupted

G6_FROZEN = False                                    # no G6 pre-registration exists: scored starts are refused
REAL_EXECUTION_ENABLED = False                       # the CLI refuses a real start (C6 / C7 / S1 / user approval)
G6_RUNNER_ENV = "D49_G6_RESULTS"                     # marks this runner's process tree (informational)
SEED_GUARD_ENV = R4.RUNNER_ENV                       # seq_tour's worker marker for scored seeds (C6 "runner_seeds")
SEED_GUARDS = ("dev", "runner_seeds")
SEEDS_OK_COPY = ((29875, 29899), (28100, 28199))     # seq_tour.SEEDS_OK (a test checks the copy by static parse)
RETRY_MAX_TOUR_IN_FORCE = 3                          # seq_tour.RETRY_MAX_TOUR / criteria.py copy (C7; static-parse test)
G6_CONFIG_REQUIRED = ("compute_cap_h", "per_solve_wall_cap_h", "seed_guard", "retry_max_tour")
MAX_STARTS = R4.MAX_STARTS
LOAD_ATTEMPTS = R4.LOAD_ATTEMPTS
RECORD_BLOCK_SCHEMA = "d49-g6-record-block-v2"      # v2: g6.execution_order (review IR-11); v1 records are rejected
RUNNER_NAME = "experiments/D49_g6_offline/g6_exec.py"
CODE_FILES = GI.CODE_FILES                           # the D49 code pinned in the manifest (one list)
EXIT_OK, EXIT_REFUSED, EXIT_INTERRUPTED, EXIT_CAP = 0, 2, 3, 4
RUN_STOP_REASONS = ("compute_cap", "abandoned", "stage_r_first_10_failed")
UNRESOLVED_R10 = ("R10: the reproducibility re-run (draft §7.6; g6_rerun.py; a mismatch is INVALID, G-24 (iii)) is not "
                  "part of this verdict; g6_combined.combined_verdict(..., rerun_out=DIR) clears this item only on REPRODUCED")
UNRESOLVED = (UNRESOLVED_R10,)
_NAME_EXP = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.+\-]*")
_NAME_TID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_+\-]*")


class CapReached(Exception):
    """The compute cap would be exceeded by the next trial: the run stops before it (exit 4)."""


# ---------------------------------------------------------------------------------------------------- trial list
def _num_pos(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0


def g6_config_problems(cfg: dict, trials: list) -> list[str]:
    probs = R4.config_problems(cfg) + g4_reserved_seed_problems(trials)      # every seed_guard mode (and none)
    probs += [f"config: {k} is required and not set" for k in G6_CONFIG_REQUIRED if cfg.get(k) is None]
    for k in ("compute_cap_h", "per_solve_wall_cap_h"):
        if cfg.get(k) is not None and not _num_pos(cfg[k]):
            probs.append(f"config: {k} must be a number > 0, got {cfg[k]!r}")
    sg = cfg.get("seed_guard")
    if sg is not None and sg not in SEED_GUARDS:
        probs.append(f"config: seed_guard {sg!r} not in {SEED_GUARDS} (C6)")
    if sg == "dev":
        out = [t.get("seed") for t in trials if isinstance(t, dict) and not any(
            isinstance(t.get("seed"), int) and lo <= t["seed"] <= hi for lo, hi in SEEDS_OK_COPY)]
        if out:
            probs.append(f"seed_guard 'dev': seeds {out} are outside seq_tour.SEEDS_OK {SEEDS_OK_COPY} (C6: use an "
                         "unused dev seed, or 'runner_seeds' once G4 sign-off accepts it)")
    rm = cfg.get("retry_max_tour")
    if rm is not None and rm != RETRY_MAX_TOUR_IN_FORCE:
        probs.append(f"config: retry_max_tour {rm!r} != {RETRY_MAX_TOUR_IN_FORCE}, the frozen seq_tour.RETRY_MAX_TOUR "
                     "(C7: a G6 budget needs a frozen-file change after G4 sign-off)")
    return probs


def record_block(spec: dict, t: dict) -> dict:
    """The ``g6`` block of a record (what g6_verdict.g6_tour reads), taken from the hashed plan spec."""
    g = spec["g6"]
    so = g.get("solver") or {}
    return {"schema": RECORD_BLOCK_SCHEMA,
            "label": "UNSCORED DRAFT (D49 runner); recoloured start: success = colour-solved",
            "trial_seed": g["trial_seed"], "r": g.get("r", 0), "draw_rule": g["draw_rule"], "draw_seed": g["draw_seed"],
            "scramble": g["scramble"], "solution": g["solution"], "recolouring": g["recolouring"],
            "solver": {k: so.get(k) for k in ("status", "length", "reproducible", "timed_out", "settings")},
            "plan_spec": t["plan_spec"], "plan_spec_sha256": t["plan_spec_sha256"], "plan": t["plan"],
            "plan_sha256": t["plan_sha256"]}


def load_g6_trials(src, base: Path = REPO, planner=None, replan: bool = False) -> tuple[dict, dict]:
    """Reads and checks a G6 trials file (path or parsed dict). Returns (document, info) with info = {estimates,
    blocks, warnings} keyed by tid. Raises Refusal on any problem."""
    doc = json.loads(Path(src).read_text(encoding="utf-8")) if isinstance(src, (str, Path)) else json.loads(
        json.dumps(src))
    v = RN.validate_trials(doc, base=base, planner=planner, replan=replan)
    probs = list(v["problems"]) + CR.list_problems(doc)
    cfg = doc.get("config") or {}
    trials = doc.get("trials") if isinstance(doc.get("trials"), list) else []
    probs += g6_config_problems(cfg, trials)
    sk_probs, sk_warn = GD.skipped_draw_problems(doc, base)      # review R4: the r + 1 rule against hashed evidence
    probs += sk_probs
    if doc.get("mode") == "scored" and not G6_FROZEN:
        probs.append("scored mode: no G6 pre-registration is frozen (G6_FROZEN = False)")
    est, blocks = {}, {}
    for t, p in zip(trials, v["trials"]):
        if not isinstance(t, dict) or not all(f in t for f in RN.TRIAL_FIELDS):
            continue
        tid = t["tid"]
        if not (isinstance(t["exp"], str) and _NAME_EXP.fullmatch(t["exp"]) and isinstance(tid, str)
                and _NAME_TID.fullmatch(tid)):
            probs.append(f"{tid}: exp / tid must start alphanumeric and use only [A-Za-z0-9_.+-] ([A-Za-z0-9_+-])")
            continue
        if CR.admit(doc, t, p, est, blocks, RECORD_BLOCK_SCHEMA) or t["plan"] is None:
            probs += [] if CR.CS.is_camera(doc) else [f"{tid}: not compiled (plan null): the runner refuses an uncompiled trial"]
            continue
        est[tid] = p.get("estimate")
        sp = base / t["plan_spec"]
        if sp.is_file() and not p.get("problems"):           # D53 F-2: a reported malformed spec is not re-read
            spec = json.loads(sp.read_text(encoding="utf-8"))
            g = spec.get("g6") or {}
            if g.get("trial_seed") != t["seed"] or g.get("r", 0) != t["r"]:
                probs.append(f"{tid}: plan spec trial_seed / r != trial seed / r")
                continue
            blocks[tid] = record_block(spec, t)
        if est[tid] is None:
            probs.append(f"{tid}: no budget estimate (plan spec without steps)")
    if probs:
        raise Refusal("G6 trials file problems:\n  " + "\n  ".join(probs))
    doc["plan_hashes"] = dict(sorted({t["plan"]: t["plan_sha256"] for t in trials if t["plan"] is not None}.items()))
    return doc, {"estimates": est, "blocks": blocks, "warnings": v["warnings"] + sk_warn, "totals": v.get("totals"),
                 "base": str(Path(base).resolve())}


def manifest_trial(t: dict) -> dict:
    return {k: t[k] for k in RN.TRIAL_FIELDS}


def code_hashes(root: Path = REPO) -> dict:
    return GI.code_hashes(root)


def seed_guard_record(cfg: dict) -> dict:
    sg = cfg["seed_guard"]
    return {"mode": sg, "entry": "seq_tour.scored_tour -> seq_tour.run(seed, hold, plan_path) (stop_after default)",
            "scored_seeds": "manifest trial seeds" if sg == "runner_seeds" else None,
            "marker": SEED_GUARD_ENV if sg == "runner_seeds" else None,
            "status": "PROPOSAL (C6): needs G4 sign-off before real use"}


def manifest_body(doc: dict, info: dict, commit: str, env: dict, arts: dict | None, code: dict) -> dict:
    return {"gate": "G6", "status": "UNSCORED DRAFT (D49): not a registered G6 run", "runner": RUNNER_NAME,
            "mode": doc["mode"], **{q: doc[q] for q in ("start_source", "planner_data_sha256", "gaps") if q in doc}, "commit": commit, "environment": env, "environment_compared": list(R4.ENV_COMPARED),
            "frozen_paths": list(R4.FROZEN_PATHS), "artifacts": arts or {}, "config": doc["config"],
            "skipped_draws": doc["skipped_draws"], "compile_summaries": doc["compile_summaries"],
            "trials": [manifest_trial(t) for t in doc["trials"]],
            "g6_code_sha256": code, "seed_guard": seed_guard_record(doc["config"]),
            "estimates": {k: info["estimates"][k] for k in sorted(info["estimates"])}}


def resume_problems(manifest: dict, body: dict, head: str, check_git: bool = True) -> list[str]:
    probs = []
    if manifest.get("gate") != "G6":
        probs.append(f"manifest gate {manifest.get('gate')!r} is not G6 (not a G6 run folder)")
    probs += R4.resume_problems(manifest, body, head, check_git)
    if R4._norm(manifest.get("compile_summaries")) != R4._norm(body["compile_summaries"]):
        probs.append("compile_summaries differ from the manifest")
    if R4._norm(manifest.get("g6_code_sha256")) != R4._norm(body["g6_code_sha256"]):
        a, b = manifest.get("g6_code_sha256") or {}, body["g6_code_sha256"]
        probs.append(f"D49 runner code differs from the manifest: {sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))}")
    return probs


# ------------------------------------------------------------------------------------------------ budget gates
def trial_peak_mib(est: dict) -> float:
    return float(est["peak_rss_mib"]["d48_high"])


def memory_threshold_gb(cfg: dict, est: dict, in_flight: list[dict]) -> float:
    """PROPOSAL: free memory needed to start a trial = its peak RSS estimate + the remaining growth of the trials in
    flight (peak - RN.RSS_BASE_MIB each; their current RSS is already outside MemAvailable) + the 2.0 GB floor
    (D48 §1.3), and never below the config's min_free_mem_gb."""
    need = (trial_peak_mib(est) + sum(max(0.0, trial_peak_mib(e) - RN.RSS_BASE_MIB) for e in in_flight)) / 1024 \
        + RN.MEM_FLOOR_GB
    return round(max(float(cfg["min_free_mem_gb"]), need), 3)


def compute_line(used_s: float, n: int, cap_h: float, nxt: dict | None = None) -> str:
    used = used_s / 3600.0
    msg = (f"compute used {used:.2f} h of the {cap_h:g} h cap ({n} records' wall_s; lost tours not counted: a lower "
           "bound)")
    if nxt is not None:
        msg += f"; next {nxt['tid']} estimated {nxt['wall_h']:.2f} h (busy host)"
    return msg


# ------------------------------------------------------------------------------------------- worker-side job
def executor_view(j: dict) -> dict:
    """What the executor receives: only what seq_tour needs (plus tid / exp for the fake's lookup)."""
    return {k: j[k] for k in ("exp", "tid", "seed", "hold", "plan", "plan_path", "plan_sha256")}


def preflight_problems(j: dict, executor) -> list[str]:
    """Before every attempt (no simulation started): the plan file is the hashed one (no change since the manifest)
    and the executor's retry budget is the configured one (C7)."""
    probs = []
    try:
        if not j.get("camera") and hashlib.sha256(Path(j["plan_path"]).read_bytes()).hexdigest() != j["plan_sha256"]:
            probs.append("compiled plan SHA-256 differs from the manifest")
    except OSError as e:
        probs.append(f"compiled plan unreadable: {e}")
    rm = executor.retry_max_tour()
    if rm != j["retry_max_tour"]:
        probs.append(f"executor RETRY_MAX_TOUR {rm} != config retry_max_tour {j['retry_max_tour']} (C7)")
    return probs


def metadata(j: dict) -> dict:
    return {"experiment": j["exp"], "trial_id": j["tid"], "spec": manifest_trial(j), "scored": j["scored"],
            "smoke": not j["scored"], "manifest_commit": j["commit"], "start_head": j["head"], "start_k": j["start_k"],
            "draw_seed": j["draw_seed"], "replacement_r": j["r"], "plan_sha256": j["plan_sha256"],
            "runner": RUNNER_NAME}


def run_job(j: dict, executor) -> tuple[tuple, dict, dict]:
    """One G6 tour in this (fresh) worker: (key, record, {array name: npz bytes}). As G4 run_job, plus the preflight
    (plan hash, C7) and the g6 block."""
    load0 = list(os.getloadavg()) if hasattr(os, "getloadavg") else None
    free0 = R4.mem_available_gb()
    retries: list[str] = []
    arrays: dict = {}
    t0 = time.perf_counter()
    view = executor_view(j)
    for attempt in range(1, LOAD_ATTEMPTS + 1):
        executor.reset_phase()
        try:
            t0 = time.perf_counter()
            pre = preflight_problems(j, executor)
            if pre:
                raise RuntimeError("preflight: " + "; ".join(pre))
            rec, arr = CR.run(j, executor, view) if j.get("camera") else executor.run_tour(view, j.get("guard_seeds"))
            if not isinstance(rec, dict) or not isinstance(arr, dict) or set(arr) - set(R4.ARRAY_NAMES):
                raise TypeError(f"executor returned {type(rec).__name__}/{sorted(arr) if isinstance(arr, dict) else arr}")
            rec = json.loads(json.dumps(rec, default=R4._jd))
            arrays = {k: R4.npz_bytes(v) for k, v in sorted(arr.items()) if v is not None}
            rec.setdefault("failure_reason", None)
            break
        except MemoryError:
            raise
        except Exception as e:  # noqa: BLE001
            if not executor.simulation_started() and not CR.looked(j):
                retries.append(f"{type(e).__name__}: {e}")
                if attempt < LOAD_ATTEMPTS:
                    time.sleep(j.get("load_retry_sleep_s", 2.0))
                    continue
                raise OSError(f"model load failed {LOAD_ATTEMPTS} times: {retries}") from e
            if isinstance(e, OSError):
                raise
            rec, arrays = R4.exception_record(j, e), {}
            break
        finally:
            executor.teardown()
    meta = metadata(j)
    clash = sorted((set(meta) | {"g6"}) & set(rec))
    if clash:
        rec = R4.exception_record(j, ValueError(f"tour record carries runner fields {clash}"))
        arrays = {}
    rec.update(meta)
    wall = time.perf_counter() - t0
    rec.update({"loadavg_start": load0, "free_mem_gb_start": free0, "peak_rss_mb": R4.peak_rss_mb(),
                "load_retries": retries, "wall_s": wall, "mem_wait": j.get("mem_wait")})
    rec["g6"] = {**j["g6_block"], **CR.block_now(j), "seed_guard": j["seed_guard"],
                 "retry_budget": {"config": j["retry_max_tour"],
                                  "record": (rec.get("online_rules") or {}).get("retry_max_tour")},
                 "estimate": j["estimate"], "per_solve_wall_cap_h": j["per_solve_wall_cap_h"],
                 "over_per_solve_wall_cap": wall > j["per_solve_wall_cap_h"] * 3600.0}
    # review IR-11: the execution order of phases / phase_end_core_pose / turn_logs / handoff_logs as explicit lists,
    # from the executor's insertion-ordered dicts (the JSON round trip above keeps insertion order; the runner
    # metadata added since touches none of these fields). Readers never use JSON key order (record_order).
    rec["g6"][RORD.ORDER_KEY] = RORD.execution_order(rec)
    return R4.key_of(j), rec, arrays


# --------------------------------------------------------------------------------------------- parent: execute
def execute(out: Path, doc: dict, info: dict, commit: str, env: dict, head: str, *, executor,
            n_workers: int | None = None, arts: dict | None = None, code: dict | None = None, check_git: bool = True,
            log=print, stop_after: int | None = None, stop_point: str | None = None, kill=None,
            in_process: bool = False, mem_available=R4.mem_available_gb, find_workers=R4.leftover_workers,
            mem_poll_s: float = R4.MEM_POLL_S, mem_wait_max_s: float = R4.MEM_WAIT_MAX_S, sleep=None, clock=None,
            tree_status=None, job=None, load_retry_sleep_s: float = 2.0, attempt_registry: Path | None = None,
            stage_s_verdict: dict | None = None, reattempt: dict | None = None, r10_log: bool | dict = False, before_declare=None) -> int:  # noqa: E501
    """Runs (or resumes) the trial list (from load_g6_trials) into `out`; returns the records written by this start.
    `in_process`, `job`, `kill`, `sleep`, `clock`, `mem_available`, `tree_status` are for tests (as in the G4 runner).
    Review IR-2: a first start declares the attempt in the attempt registry (``attempt_registry``; default
    ``g6_integrity.registry_path(base)``) before the manifest is written and logs its id in STARTS line 1; a scored first
    start over a list that already has a declared attempt is refused (G-30).
    Decision G-29 (P-202): a scored stage-R list starts (and resumes) only with ``stage_s_verdict``, the combined
    verdict of its stage S showing at least one pass (``futility_problems``); otherwise the start is refused.
    P-204 (4)(b): ``reattempt`` = the R10 re-attempt line already declared by ``g6_rerun.run_reattempt``; the first start
    then uses its attempt id instead of declaring a new attempt (refused unless it is in the registry, for this folder
    and list, as attempt 2 of 2).
    Review F2: STARTS line 1 carries the declaration's registry anchor (``g6_integrity.registry_anchor``).
    Review F1: ``r10_log`` (set by g6_rerun) marks the attempt ``r10_log: true``: R10_BEGUN (before BEGUN.txt), R10_RECORD
    and, when a start ends (a hard kill leaves none), R10_SEAL lines. REVIEW2 C1: any other attempt logs RUN_RECORD lines
    (``log_unlogged_records`` at a resume). C3: ``before_declare`` runs after every refusal check, before the declaration.
    Raises Refusal (no start used), Interrupted (resume with the same command) or CapReached."""
    out = Path(out)
    job = job or run_job
    cfg = doc["config"]
    workers = max(1, n_workers or cfg.get("workers", 1))
    code = code if code is not None else code_hashes()
    probs = g6_config_problems(cfg, doc["trials"]) + R4.memory_problems(cfg, mem_available()) + rule_config_problems(doc, workers) + CR.start_problems(doc, executor) + GD.planner_data_problems(doc) + go_start_problems(doc, attempt_registry, info, arts) + ([] if r10_log or reattempt is not None else registered_list_problems(doc) + freeze_start_problems(doc))
    if doc["mode"] == "scored" and not G6_FROZEN:
        probs.append("scored G6 start refused: no G6 pre-registration is frozen (G6_FROZEN = False)")
    probs += futility_problems(doc, stage_s_verdict)                 # G-29 (P-202): stage R needs a stage-S pass
    status_fn = tree_status if tree_status is not None else (R4.frozen_status if check_git else None)
    porcelain = None
    if status_fn is not None:
        try:
            porcelain = [str(x) for x in status_fn()]
        except Exception as e:  # noqa: BLE001
            raise Refusal(f"refusing start: the git status of the frozen paths cannot be read: {e}") from e
        if porcelain:
            probs.append("uncommitted changes in G4 frozen paths (the executor): " + "; ".join(porcelain))
    if probs:
        raise Refusal("refusing start: " + "; ".join(probs))
    body = manifest_body(doc, info, commit, env, arts, code)
    adm = futility_admission(doc, stage_s_verdict)                 # review F3: what admitted stage R, re-checked later
    if adm is not None:
        body["g29_admission"] = adm
    reg_path = Path(attempt_registry) if attempt_registry is not None else GI.registry_path(base_of(info))
    man = out / R4.MANIFEST
    stopped: list[dict] = []
    first = not man.exists()
    if first:
        if out.exists() and any(out.iterdir()):
            raise Refusal(f"refusing first start: {out} is not empty and has no manifest")
        manifest, start_k, plan = body, 1, {"orphans": [], "reconciled": [], "problems": []}
    else:
        manifest = json.loads(man.read_text())
        starts = R4.read_lines(out / R4.STARTS)
        if len(starts) >= MAX_STARTS:
            raise Refusal(f"refusing resume: {len(starts)} starts used (the first and {MAX_STARTS - 1} resumes)")
        probs = resume_problems(manifest, body, head, check_git) + resume_rule_problems(out, doc, reg_path, starts) + cut_line_problems(out)
        probs += [f"file that would make the run INVALID: {f}" for f in R4.foreign_files(out, starts, manifest)
                  if not R4.is_inflight_tmp(f, manifest) and f != GI.BEGUN]
        probs += R4.ledger_problems(out, manifest) + R4.ledger_hash_problems(out) + stop_problems(out, reg_path)
        sp = out / R4.STARTS
        probs += R4.starts_chain_problems(sp.read_bytes() if sp.exists() else b"", man.read_bytes(), "scored")[0]
        if probs:
            raise Refusal("refusing resume:\n  " + "\n  ".join(probs))
        commit = manifest["commit"]
        start_k = len(starts) + 1
    est = info["estimates"]
    cap_h = float(cfg["compute_cap_h"])
    comp = without_pauses(list(R4.records_wall_s(out, manifest)), out, doc, reg_path) if not first else [0.0, 0]
    todo_keys = startable([t for t in doc["trials"] if not R4.record_path(out, R4.key_of(t)).exists()], out, doc, reg_path)
    if todo_keys:                                     # refused before a start is used (no STARTS line)
        nt = todo_keys[0]
        if comp[0] / 3600.0 + est[nt["tid"]]["wall_h"]["busy"] > cap_h:
            raise Refusal("refusing start: " + compute_line(comp[0], comp[1], cap_h, {
                "tid": nt["tid"], "wall_h": est[nt["tid"]]["wall_h"]["busy"]}) + " -> above the cap (STOP-AND-REPORT)")
    attempt_id, anchor, log_events = None, None, False
    if first:
        reg_sha = GI.registered_list_sha256(doc)
        rprobs: list[str] = []
        lines = GI.read_registry(reg_path, rprobs)
        if reattempt is not None:                     # P-204 (4)(b): declared before this start, never here
            reattempt, lines = declared_now(reattempt, reg_path, lines, rprobs); rprobs += GI.reattempt_start_problems(lines, reattempt, reg_sha, out)
        else:
            rprobs += GI.attempt_start_problems(lines, reg_sha, doc["mode"])
        if rprobs: raise Refusal("refusing first start (attempt registry, IR-2): " + "; ".join(rprobs))  # noqa: E701
        if reattempt is None and before_declare is not None: before_declare()  # noqa: E701  REVIEW2 C3: last, then declare
        att = reattempt if reattempt is not None else GI.declare_attempt(
            reg_path, reg_sha, doc["mode"], out, R4._now(), extra=r10_declaration_extra(r10_log))
        attempt_id = att["attempt_id"]
        anchor = GI.registry_anchor(reg_path, attempt_id)            # review F2
        log_events = bool(att.get("r10_log"))                        # review F1
        others = [x for x in lines if x.get("registered_list_sha256") == reg_sha and x is not att and x != att]
        log(f"ATTEMPT {att['seq']} declared in {reg_path}: id {attempt_id}, registered list {reg_sha[:12]}"
            + (f"; R10 re-attempt (P-204 (4)(b)) of {att.get('reattempt_of')}, cause(s) {att.get('causes')}; both "
               "attempts are reported" if reattempt is not None else
               f"; WARNING: {len(others)} earlier attempt(s) over the same list {[x.get('folder') for x in others]}:"
               " this repeat is INVALID as a result and is reported beside them (G-30)" if others else ""))
        R4.write_manifest(out, body)
        manifest = json.loads(man.read_text())
    else:
        stopped = R4.stop_workers(find_workers(out))
        plan = R4.plan_resume(out, manifest, start_k)
        if plan["problems"]:
            raise Refusal("refusing resume:\n  " + "\n  ".join(plan["problems"]))
        s1 = starts[0] if starts and isinstance(starts[0], dict) else {}
        attempt_id = s1.get("attempt_id")
        decl = [x for x in GI.read_registry(reg_path) if attempt_id is not None and x.get("attempt_id") == attempt_id]
        log_events = bool(decl and decl[0].get("r10_log"))           # review F1: the declaration decides, not the caller
    present = sorted([t["exp"], t["tid"]] for t in manifest["trials"] if R4.record_path(out, R4.key_of(t)).exists())
    sp = out / R4.STARTS
    R4._append_line(sp, {"k": start_k, "time": R4._now(), "head": head, "present": present, "runner": RUNNER_NAME,
                         "orphans": plan["orphans"], "reconciled": plan["reconciled"], "stopped_workers": stopped,
                         "free_mem_gb": mem_available(),
                         "loadavg": list(os.getloadavg()) if hasattr(os, "getloadavg") else None,
                         "frozen_porcelain": porcelain, "threads": R4.thread_env(),
                         "manifest_sha256": R4._sha(man.read_bytes()),
                         "prev_starts_sha256": R4._sha(sp.read_bytes() if sp.exists() else b""),
                         **({"attempt_id": attempt_id, "registry_anchor": anchor} if start_k == 1 else {})})
    if start_k > 1:
        R4.apply_resume(out, plan, start_k); log_unlogged_records(out, reg_path, attempt_id, log_events, start_k)  # noqa: E702,E501
    guard_seeds = sorted(t["seed"] for t in doc["trials"]) if cfg["seed_guard"] == "runner_seeds" else None
    jobs = [{**t, "commit": commit, "head": head, "start_k": start_k, "guard_seeds": guard_seeds,
             "failure_reason_map": cfg["failure_reason_map"], "g6_block": info["blocks"][t["tid"]],
             "estimate": est[t["tid"]], "seed_guard": cfg["seed_guard"], "retry_max_tour": cfg["retry_max_tour"],
             "per_solve_wall_cap_h": cfg["per_solve_wall_cap_h"], "plan_path": t["plan"] and str((base_of(info) / t["plan"])),
             "load_retry_sleep_s": load_retry_sleep_s} for t in doc["trials"]]
    todo = startable([j for j in jobs if not R4.record_path(out, R4.key_of(j)).exists()], out, doc, reg_path)
    log(f"start {start_k}: commit {commit}; {len(todo)} of {len(jobs)} trials to run; orphans moved "
        f"{len(plan['orphans'])}; ledger lines reconciled {len(plan['reconciled'])}; workers stopped {len(stopped)}; "
        f"seed guard {cfg['seed_guard']}")
    log("COMPUTE " + compute_line(comp[0], comp[1], cap_h))
    written = 0
    void_policy = R4.VOID_POLICIES[cfg["void_policy"]]; rule = RunRule(out, doc, reg_path, attempt_id, est, mem_available, clock, sleep, log)  # noqa: E702,E501

    def _write(key, rec, arrays):
        nonlocal written
        if R4.is_void(rec):
            rec = void_policy(rec, cfg)
        spt = stop_point if (stop_after is not None and written + 1 == stop_after) else None
        led = R4.write_trial_files(out, key, rec, arrays, start_k, spt, kill)
        if attempt_id is not None:                    # review F1 / REVIEW2 C1: every run's record SHA-256s, outside
            GI.log_record(reg_path, GI.R10_RECORD if log_events else GI.RUN_RECORD, attempt_id, out, R4._now(),
                          exp=key[0], tid=key[1], start=start_k, record_sha256=led["sha256"], arrays=led["arrays"])
        written += 1; pause = rule.recorded(key, start_k)  # noqa: E702
        log(f"RECORD {key[0]}/{key[1]} void={bool(rec.get('void'))} safe_stop={rec.get('safe_stop')} "
            f"exception={bool(rec.get('harness_exception'))}")
        w = rec.get("wall_s")
        if isinstance(w, (int, float)) and not isinstance(w, bool):
            comp[0], comp[1] = comp[0] + float(w) - pause, comp[1] + 1       # review C4: logged pauses are not machine time used
        log("COMPUTE " + compute_line(comp[0], comp[1], cap_h))
        if (rec.get("g6") or {}).get("over_per_solve_wall_cap"):
            log(f"PER-SOLVE CAP {key[0]}/{key[1]}: wall {w:.0f} s > per_solve_wall_cap_h {cfg['per_solve_wall_cap_h']} h "
                "(flagged in the record; not enforced inside the tour: PROPOSAL watchdog)")
        if stop_after is not None and written >= stop_after:
            raise Interrupted(f"stopped after {written} records (--stop-after)")

    def _begin(j):
        """BEGUN.txt line before the tour is handed over (review R2): the verdict's started set. Hash-chained."""
        bp = out / GI.BEGUN; machine = rule.begin(j, start_k); CR.begin(j, doc, out, start_k, rule.camera_line if in_process else None)      # noqa: E702  (draft v3.1: machine facts, registry line first)
        if log_events:                                # review F1: begun evidence outside the folder, logged first
            GI.append_event(reg_path, GI.R10_BEGUN, attempt_id, out, R4._now(), exp=j["exp"], tid=j["tid"],
                            start=start_k)
        R4._append_line(bp, {"start": start_k, "exp": j["exp"], "tid": j["tid"], "time": R4._now(),
                             "prev_begun_sha256": R4._sha(bp.read_bytes() if bp.exists() else b""), **machine})

    def _cap_ok(j, in_flight):
        stage_r_stop_now(out, doc, reg_path, attempt_id, in_flight, log, base_of(info)); proj = comp[0] / 3600.0 + sum(e["wall_h"]["busy"] for e in in_flight) + j["estimate"]["wall_h"]["busy"]
        if proj > cap_h:
            msg = compute_line(comp[0], comp[1], cap_h, {"tid": j["tid"], "wall_h": j["estimate"]["wall_h"]["busy"]})
            log(f"STOP-AND-REPORT {msg}; in flight {len(in_flight)}: projected {proj:.2f} h > cap. No further trial "
                "is started; report to the user before any further start")
            return False
        return True

    def _mem_ready(j, in_flight):
        cj = {**cfg, "min_free_mem_gb": memory_threshold_gb(cfg, j["estimate"], in_flight)}
        mw = rule.wait(cj, f"{j['exp']}/{j['tid']}", mem_available=mem_available, log=log, poll_s=mem_poll_s,
                                max_s=mem_wait_max_s, sleep=sleep, clock=clock)
        return {**j, "mem_wait": mw, "mem_threshold_gb": cj["min_free_mem_gb"]}

    old = {v: os.environ.get(v) for v in (SEED_GUARD_ENV, G6_RUNNER_ENV)}
    old_threads = R4.thread_env()
    os.environ[SEED_GUARD_ENV] = str(out.resolve())   # C6 marker (inherited by spawned workers); also leftover scan
    os.environ[G6_RUNNER_ENV] = str(out.resolve())
    try:
        if in_process:
            for j in todo:
                if not _cap_ok(j, []):
                    raise CapReached(f"compute cap {cap_h} h reached before {j['tid']}")
                j = _mem_ready(j, [])
                _begin(j)
                try:
                    key, rec, arrays = job(j, executor)
                except Exception as e:  # noqa: BLE001  (MemoryError, OSError incl. persistent load errors)
                    raise Interrupted(rule.interrupted(e)) from e
                _write(key, rec, arrays)
            return written
        R4.pin_threads()
        ex = ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn"),
                                 max_tasks_per_child=1, initializer=end_with_runner)      # P-229: no worker outlives its runner
        try:
            queue, pending = list(todo), {}
            while queue or pending:
                while queue and len(pending) < workers:
                    infl = list(pending.values())
                    if not _cap_ok(queue[0], infl):
                        if not pending:
                            raise CapReached(f"compute cap {cap_h} h reached before {queue[0]['tid']}")
                        queue.clear()                  # let the running tours end; start nothing new
                        break
                    if not pending:
                        j = _mem_ready(queue.pop(0), [])
                    else:
                        th = memory_threshold_gb(cfg, queue[0]["estimate"], infl)
                        if R4.memory_problems({**cfg, "min_free_mem_gb": th}, mem_available()):
                            log(f"MEMWAIT {queue[0]['exp']}/{queue[0]['tid']} deferred: {R4._now()} free memory below "
                                f"{th} GB with {len(pending)} tour(s) in flight; checked again when one ends")
                            break
                        j = {**queue.pop(0), "mem_wait": None, "mem_threshold_gb": th}
                    _begin(j)
                    pending[ex.submit(job, j, executor)] = j["estimate"]
                done = rule.wait_for(set(pending))
                for fut in done:
                    pending.pop(fut)
                    try:
                        key, rec, arrays = fut.result()
                    except BaseException as e:  # noqa: BLE001
                        if isinstance(e, (KeyboardInterrupt, SystemExit)):
                            raise
                        raise Interrupted(rule.interrupted(e)) from e
                    _write(key, rec, arrays)
        finally:
            rule.watch.release(); ex.shutdown(wait=True, cancel_futures=True)  # noqa: E702
        remaining = [j for j in todo if not R4.record_path(out, R4.key_of(j)).exists()]
        if remaining:
            raise CapReached(f"compute cap {cap_h} h reached; {len(remaining)} trial(s) not started")
        return written
    finally:
        for v, x in {**old, **old_threads}.items():
            if x is None:
                os.environ.pop(v, None)
            else:
                os.environ[v] = x
        if log_events:                                # review F1: the folder's state when this start ended
            GI.append_event(reg_path, GI.R10_SEAL, attempt_id, out, R4._now(), start=start_k,
                            files=GI.folder_files(out))


def base_of(info: dict) -> Path:
    return Path(info.get("base") or REPO)


# --------------------------------------------------------------------------------------------- verdict (read-only)
def run_verdict(out: Path, trials=None, plan_root: Path = REPO, *, code: dict | None = None, git=None,
                check_code: bool = True, check_artifacts: bool = True, run_stopped: str | None = None,
                keep: bool = False, attempt_registry: Path | None = None, pinned_sha256=None) -> dict:
    """C5 over a run folder: the run-integrity step (``g6_integrity.check_reproduced``: INVALID / RERUN_REQUIRED /
    INCOMPLETE / None, review R1, R3, R8), then g6_verdict.evaluate_solve per present record (with its manifest trial)
    and the solve-level aggregate. ``trials``: the registered trials document (path or dict); without it the run is
    INVALID. ``plan_root``: root of the trial list's relative paths. An INVALID run reports no rate.
    Review R2 / decision G-27: a trial with a BEGUN line and no record is NO_RECORD (a failed solve in k/N under
    g6_verdict.NO_RECORD_RULE); a trial never begun is NOT_STARTED (counted once the run has ended under
    g6_verdict.NEVER_STARTED_AT_END_RULE). The run has ended when MAX_STARTS starts are used or ``run_stopped``
    (RUN_STOP_REASONS: the operator states a compute-cap stop or an abandonment) is given."""
    import g6_pose_rescore as PR, g6_reasons as RSN  # noqa: E401
    import g6_verdict as V
    from rubiknetic.g6 import recolour as RCL
    out = Path(out); verdict_rule = verdict_refusal(out, trials, attempt_registry, plan_root)  # noqa: E702  (draft v3.1)
    reg = json.loads(Path(trials).read_text(encoding="utf-8")) if isinstance(trials, (str, Path)) else trials
    res = GI.check_reproduced(out, registered=reg, plan_root=plan_root, code=code, git=git, check_code=check_code,
                              check_artifacts=check_artifacts, attempt_registry=attempt_registry,
                              pinned_sha256=pinned_sha256)
    if run_stopped is not None and run_stopped not in RUN_STOP_REASONS:
        raise ValueError(f"run_stopped {run_stopped!r} not in {RUN_STOP_REASONS}")
    g29 = g29_recheck(reg, res["manifest"] or {}, pinned_sha256) if res["manifest"] else []
    g29r = g29; r_stop = stage_r_stop_report(out, reg, attempt_registry, plan_root, res["status"], run_stopped); g29 = g29 + r_stop["problems"]  # noqa: E702,E501
    if g29:                                           # review F3: G-29 re-checked by the verdict; a failure voids the run
        res = {**res, "status": "INVALID",
               "problems": [p for p in (res["problems"] if res["status"] != "INCOMPLETE" else []) if p] + g29}
    manifest, recs = res["manifest"] or {}, res["records"]
    n_starts = len(GI.book_lines(out / R4.STARTS, "STARTS.txt", []))
    att = GI.attempts(GI.begun_lines(out))
    results, per, no_record, never = [], {}, [], []; pose = PR.run_failures(out, reg)  # noqa: E702  (N2)
    for t in manifest.get("trials") or []:
        k = (t.get("exp"), t.get("tid"))
        if k not in recs:
            if att.get(k):
                no_record.append(t.get("tid"))
                per[t.get("tid")] = {"status": "NO_RECORD", "attempts": att[k], "stage": V.stage_of(t)}
            else:
                never.append(t.get("tid"))
                per[t.get("tid")] = {"status": "NOT_STARTED", "stage": V.stage_of(t)}
            continue
        t = readable(V.with_angles(out, manifest, t, recs[k], plan_root)); r = {**PR.with_pose(V.evaluate_solve(recs[k], t), pose.get(k)), "attempts": att.get(k, 0)}  # noqa: E702,E501
        results.append(r)
        g6r = RSN.g6_reason(recs[k], r)
        per[t["tid"]] = {"pass": r["pass"], "stage": V.stage_of(t), "first_failed_op": r["first_failed_op"],
                         "reason_first_failed_op": r["reason_first_failed_op"], "reason_g4_table": r["reason_g4_table"],
                         "n_failures": len(r["failures"]), "attempts": att.get(k, 0), "aim_steps_not_in_table": list(t.unknown_steps),
                         # for the independent re-scorer's field-by-field comparison (g6_rescore.compare, G-22)
                         "failure_ids": sorted({f.split("]", 1)[0].lstrip("[") for f in r["failures"]}),
                         "colour_solved": bool((r.get("colour") or {}).get("colour_solved")),
                         # G6 primary reason (g6_reasons rule table; brief G-6 open); reason_g4_table = secondary
                         "reason_g6": {x: g6r[x] for x in ("rule", "reason", "sub_label", "op", "also")}}
    run_stopped, stop_rec = effective_stop(out, run_stopped, attempt_registry, plan_root); run_ended = n_starts >= MAX_STARTS or run_stopped is not None or verdict_rule.ended(recs)  # noqa: E702,E501
    agg = V.aggregate(results, n_registered=len(manifest.get("trials") or []), skipped=manifest.get("skipped_draws"),
                      integrity_status=res["status"], no_record=no_record, never_started=never, run_ended=run_ended,
                      run_end_reason=("start_cap" if n_starts >= MAX_STARTS else run_stopped or "interruption") if run_ended else None,
                      stages={t.get("tid"): V.stage_of(t) for t in manifest.get("trials") or []})   # IR-3
    unresolved = list(UNRESOLVED) + missing_rule_items(reg) + CR.never_final(recs)
    if not G6_FROZEN: unresolved.append("G6_FROZEN = False: no G6 pre-registration is frozen; this is not a registered G6 verdict")
    v = {"crashes": crash_report(verdict_rule.report(recs), recs, len(manifest.get("trials") or [])), "label": "UNSCORED D49 verdict over a G6 runner folder", "final": not unresolved, "unresolved": unresolved,
         "block": (reg or {}).get("block") if isinstance(reg, dict) else None,   # review F3 (G-29 tie)
         "g29_recheck": g29r, "stage_r_stop": r_stop,
         "run_attempts": res.get("run_attempts"),          # review IR-2: every declared attempt over the list, stated
         "state_discontinuities": GI.discontinuity_report(recs),   # IR-4; G-28 (c), P-202: solve FAIL + review flag
         "g6_gate_statement": RCL.REPORT_WORDING["gate_status"],   # G-31, P-202: does not meet G6 as written
         "aim_steps_not_in_table": V.unknown_steps_report(per), "camera_starts": CR.report(reg, recs, out), "h1": h1_report(per), "interruptions": verdict_rule.report(recs),                            # review IR-12: each passing solve with its attempts
         "integrity_status": res["status"],
         "integrity_problems": res["problems"] if res["status"] != "INCOMPLETE" else [],
         "integrity_reproduced": res["reproduced"], "starts_tree_notes": res["starts_tree_notes"],
         "starts": n_starts, "run_stop_recorded": stop_rec,    # review F1 part 4 (G-24 (iv) b review)
         "trials": per, "aggregate": agg,
         "reasons_g6": dict(sorted(Counter(
             [f"{p['reason_g6']['reason']} / {p['reason_g6']['sub_label']}" for p in per.values()
              if (p.get("reason_g6") or {}).get("reason")]
             + [f"{V.NO_RECORD_REASON} / no_record" for _ in agg.get("counted_without_record", [])
                if _ in no_record]
             + [f"{V.NO_RECORD_REASON} / not_started" for _ in agg.get("counted_without_record", [])
                if _ not in no_record]).items()))}
    if keep:                                          # review R9: every kept verdict run, exclusive create (G4 §7.4)
        text = (v["crashes"]["statement"] + f"\n\n# G6 verdict (UNSCORED D49): **{agg['status']}** (integrity {res['status'] or 'OK'})\n\n"
                + f"Run attempts: {(res.get('run_attempts') or {}).get('statement')}\n\n"
                + f"Cube-state discontinuities: {v['state_discontinuities']['statement'] or 'none'}\n\n"
                + f"G6 gate: {v['g6_gate_statement']}\n\nAiming, steps not in the table: {v['aim_steps_not_in_table']['statement'] or 'none'}\n\n"
                + "\n".join(f"- {p}" for p in res["problems"] if isinstance(p, str)))
        v["kept"] = [str(p) for p in GI.I.keep_verdict_run(out, text, v)]
    return v


def h1_report(per: dict) -> dict:
    """Review IR-12 (``PROPOSAL``; the definition is decision G-5's wording): H1 "uninterrupted" = the passing record's
    tour ran from t0 to its end in one worker process (always so for a record: there is no in-tour checkpoint, D48 D-6
    a); earlier attempts of the same trial that were interrupted without a record are listed beside it. {stage: [{tid,
    attempts, earlier_interrupted_attempts}]} for every PASS."""
    out: dict = {}
    for tid, p in per.items():
        if p.get("pass") is True:
            a = p.get("attempts") or 0
            out.setdefault(p.get("stage"), []).append({"tid": tid, "attempts": a,
                                                       "earlier_interrupted_attempts": max(0, a - 1)})
    return out


# ------------------------------------------------------------------------------------------------------- CLI
def dry_run_report(doc: dict, info: dict, out: Path | None) -> dict:
    cfg = doc["config"]
    rows = []
    for t in doc["trials"]:
        e = info["estimates"][t["tid"]]
        rows.append({"tid": t["tid"], "seed": t["seed"], "hold": t["hold"], "ops": e["ops"], "sim_s": e["sim_s"],
                     "wall_h": e["wall_h"], "peak_rss_mib": e["peak_rss_mib"],
                     "mem_threshold_gb_alone": memory_threshold_gb(cfg, e, [])})
    rep = {"label": "DRY RUN (nothing executed)", "mode": doc["mode"], "n_trials": len(rows), "trials": rows,
           "totals": info["totals"], "warnings": info["warnings"], "seed_guard": seed_guard_record(cfg),
           "retry_max_tour": cfg["retry_max_tour"], "compute_cap_h": cfg["compute_cap_h"],
           "real_execution_enabled": REAL_EXECUTION_ENABLED}
    if out is not None and (Path(out) / R4.MANIFEST).exists():
        o = Path(out)
        manifest = json.loads((o / R4.MANIFEST).read_text())
        present = [t["tid"] for t in manifest["trials"] if R4.record_path(o, R4.key_of(t)).exists()]
        rep["resume_preview"] = {"starts_used": len(R4.read_lines(o / R4.STARTS)), "present": present,
                                 "to_run": [t["tid"] for t in doc["trials"] if t["tid"] not in present],
                                 "compute_used_h": round(R4.records_wall_s(o, manifest)[0] / 3600.0, 3)}
    return rep


class SeqTourG6Executor:  # pragma: no cover  (needs MuJoCo; never run by D49)
    """Adapter to the frozen ``experiments/D28_g4_planner/seq_tour.py`` (imported only in the worker). UNTESTED."""

    @staticmethod
    def _mod():
        p = str(REPO / "experiments" / "D28_g4_planner")
        if p not in sys.path:
            sys.path.insert(0, p)
        import seq_tour
        missing = [f for f in ("reset_phase", "simulation_started", "scored_tour", "RUNNER_ENV", "RETRY_MAX_TOUR")
                   if not hasattr(seq_tour, f)]
        if missing:
            raise RuntimeError(f"seq_tour lacks {missing}")
        if seq_tour.RUNNER_ENV != SEED_GUARD_ENV:
            raise RuntimeError(f"seq_tour.RUNNER_ENV {seq_tour.RUNNER_ENV!r} != {SEED_GUARD_ENV!r}")
        return seq_tour

    @staticmethod
    def reset_phase() -> None:
        try:
            SeqTourG6Executor._mod().reset_phase()
        except Exception:  # noqa: BLE001
            pass

    @staticmethod
    def simulation_started() -> bool:
        try:
            return bool(SeqTourG6Executor._mod().simulation_started())
        except Exception:  # noqa: BLE001
            return False

    @staticmethod
    def retry_max_tour() -> int:
        return int(SeqTourG6Executor._mod().RETRY_MAX_TOUR)

    @staticmethod
    def run_tour(view: dict, guard_seeds) -> tuple[dict, dict]:
        st = SeqTourG6Executor._mod()
        return st.scored_tour(seed=view["seed"], hold=view["hold"], plan_path=view["plan_path"], fault=None,
                              fault_op=None, scored_seeds=guard_seeds)

    @staticmethod
    def teardown() -> None:
        try:
            SeqTourG6Executor._mod().TR.MagnetSystem.uninstall()
        except Exception:  # noqa: BLE001
            pass

    @staticmethod
    def artifact_paths() -> list[str]:
        st = SeqTourG6Executor._mod()
        return [str(st.TA.H.M4.table_path(st.TA.H.R.magnet_params_for({})))]


# ------------------------------------------------------------------- C6: seeds G6 never uses, whatever the guard mode
# G4 round-3 proposal rev 2 (g4-pr2-rca d028661, docs/G4_ROUND3_PROPOSAL_DRAFT.md §(c), P-NEW-S) on P-208 (main,
# 2026-12-20): the whole block 28151-28199 stays G4's -- PR2 28151-28162, round 3 28163-28172, G4 reserve
# 28173-28199. G6 uses none of it. seq_tour.SEEDS_OK still admits it (frozen), so the "dev" guard alone would not
# refuse it: g6_config_problems refuses it at load and again at execute, under "dev", "runner_seeds" or any other value.
G4_RESERVED_SEEDS = (28151, 28199)


def g4_reserved_seed_problems(trials: list) -> list[str]:
    lo, hi = G4_RESERVED_SEEDS
    bad = [t.get("seed") for t in trials if isinstance(t, dict) and isinstance(t.get("seed"), int)
           and not isinstance(t.get("seed"), bool) and lo <= t["seed"] <= hi]
    if not bad:
        return []
    return [f"seeds {bad} lie in G4_RESERVED_SEEDS {lo}-{hi} (G4 PR2 / round 3 / G4 reserve; G6 uses none of them: "
            "G4 round-3 proposal rev 2 on P-208); refused under every seed_guard mode (C6)"]


# ------------------------------------------------------------------------------- decision G-29: futility rule (stage R)
# DECIDED (P-202, 2026-12-19; brief G-29 option b, m = 1): stage R runs only if stage S has at least one PASS; otherwise
# stage R is a stated abandonment whose registered trials count as never-started failures (G-27), so the rule cannot
# raise any rate. Stage = draw-rule kind (g6_verdict.STAGE_KEY). Scope DECIDED (P-204 (4)(a), 2026-12-19): the rule
# governs scored lists only (FUTILITY_MODES); preparation (smoke) lists may measure stage R without a stage-S pass.
STAGE_S, STAGE_R = "random_moves", "uniform_state"
FUTILITY_RULE = "stage_r_needs_stage_s_pass"
FUTILITY_MIN_STAGE_S_PASSES = 1
FUTILITY_MODES = ("scored",)


def _stage_s_k(v: dict) -> tuple[dict, object]:
    st = ((((v or {}).get("primary") or {}).get("aggregate") or {}).get("per_stage") or {})
    return st, (st.get(STAGE_S) or {}).get("k_success")


def futility_applies(doc: dict) -> bool:
    import g6_verdict as V
    return isinstance(doc, dict) and doc.get("mode") in FUTILITY_MODES and STAGE_R in {
        V.stage_of(t) for t in doc.get("trials") or [] if isinstance(t, dict)}


def futility_problems(doc: dict, stage_s_verdict: dict | None, pinned_sha256=None) -> list[str]:
    """G-29: reasons to refuse a start of ``doc`` (empty = allowed). Applies to lists in FUTILITY_MODES that contain
    stage-R trials. ``stage_s_verdict``: the combined verdict (g6_combined.combined_verdict) of the stage-S run of the
    same block; it must be REPORTED (complete, both scorers agree, not INVALID) and FINAL (``final`` true, nothing
    unresolved, its R10 re-run REPRODUCED: review F3, so it can no longer become INVALID under G-24 (iii)), contain
    stage S only, be the result of record (attempt 1) over a pinned registered list (scored:
    g6_integrity.REGISTERED_LIST_SHA256 unless ``pinned_sha256`` is given), belong to the same block (review F3: the
    stage-R list names ``block`` and ``stage_s_registered_list_sha256``, both in its registered-list SHA-256; the
    verdict's ``primary.block`` and registered-list SHA-256 must equal them), and show at least
    FUTILITY_MIN_STAGE_S_PASSES passes in stage S."""
    import g6_verdict as V
    kinds = {V.stage_of(t) for t in doc.get("trials") or []}
    mode = doc.get("mode")
    if not futility_applies(doc):
        return []
    pre = f"G-29 futility rule ({FUTILITY_RULE}, P-202): "
    if kinds != {STAGE_R}:
        return [pre + f"a list with stage-R trials must be stage R only (its own list, run after stage S); kinds "
                      f"{sorted(kinds)}"]
    v = stage_s_verdict
    if not isinstance(v, dict):
        return [pre + "stage R start refused: no stage-S combined verdict given (stage R runs only if stage S has at "
                      f"least {FUTILITY_MIN_STAGE_S_PASSES} pass)"]
    probs = []
    st, k = _stage_s_k(v)
    status = v.get("combined_status")
    if status != "REPORTED":
        probs.append(pre + f"the stage-S combined verdict is {status}, not REPORTED (stage S must be complete, scored "
                           "and agreed by both scorers)")
    if set(st) != {STAGE_S}:
        probs.append(pre + f"the stage-S verdict must contain only stage S ({STAGE_S}); its stages: {sorted(st)}")
    elif not isinstance(k, int) or k < FUTILITY_MIN_STAGE_S_PASSES:
        probs.append(pre + f"stage S has {k} pass(es) < {FUTILITY_MIN_STAGE_S_PASSES}: stage R is abandoned (its "
                           "trials count as never-started failures, futility_abandonment)")
    if v.get("final") is not True or v.get("unresolved"):
        probs.append(pre + f"the stage-S combined verdict is not final (final {v.get('final')!r}, unresolved "
                           f"{v.get('unresolved')!r}): it can still change, e.g. become INVALID under G-24 (iii) (review "
                           "F3)")
    if v.get("rerun_status") != "REPRODUCED":
        probs.append(pre + f"the stage-S R10 re-run is {v.get('rerun_status')!r}, not REPRODUCED (review F3)")
    ra = ((v.get("primary") or {}).get("run_attempts") or {})
    if ra.get("ordinal") != 1:
        probs.append(pre + f"the stage-S verdict is not attempt 1 over its list (ordinal {ra.get('ordinal')!r}; G-30)")
    probs += [pre + p for p in GI.pin_problems(str(ra.get("registered_list_sha256")), mode, pinned_sha256)]
    block, want = doc.get("block"), doc.get("stage_s_registered_list_sha256")
    if not block or not want:
        probs.append(pre + "the stage-R list names no block and stage-S registered list (fields block, "
                           "stage_s_registered_list_sha256; review F3)")
    else:
        if ra.get("registered_list_sha256") != want:
            probs.append(pre + f"the stage-S verdict is over registered list {str(ra.get('registered_list_sha256'))[:12]}"
                               f", not the stage-S list {want[:12]} named by the stage-R list (review F3)")
        if (v.get("primary") or {}).get("block") != block:
            probs.append(pre + f"the stage-S verdict is of block {(v.get('primary') or {}).get('block')!r}, not "
                               f"{block!r} (review F3)")
    return probs


def futility_admission(doc: dict, stage_s_verdict: dict | None) -> dict | None:
    """Review F3: what admitted a stage-R start under G-29, written into its manifest (``g29_admission``) so the verdict
    re-checks it (``g29_recheck``). None when the rule does not apply."""
    if not futility_applies(doc) or not isinstance(stage_s_verdict, dict):
        return None
    v = stage_s_verdict
    st, _k = _stage_s_k(v)
    p = v.get("primary") or {}
    return {"rule": FUTILITY_RULE, "block": p.get("block"), "combined_status": v.get("combined_status"),
            "final": v.get("final"), "unresolved": list(v.get("unresolved") or []),
            "rerun_status": v.get("rerun_status"), "per_stage": st,
            "run_attempts": {k: (p.get("run_attempts") or {}).get(k) for k in ("registered_list_sha256", "ordinal")},
            "stage_s_file": v.get("file"),              # name and SHA-256 of the verdict file handed on (stage_s_from_file)
            "stage_s_verdict_sha256": hashlib.sha256(json.dumps(v, sort_keys=True, default=str).encode()).hexdigest()}


def g29_recheck(reg: dict | None, manifest: dict, pinned_sha256=None) -> list[str]:
    """Review F3: the verdict re-checks G-29 for a stage-R run from the admission its manifest recorded (no admission =
    the start was not admitted under G-29). Problems make the run INVALID."""
    doc = reg if isinstance(reg, dict) else manifest
    if not futility_applies(doc):
        return []
    adm = manifest.get("g29_admission")
    if not isinstance(adm, dict):
        return ["G-29 (review F3): this stage-R run's manifest records no G-29 admission (no stage-S verdict admitted "
                "its start)"]
    v = {"combined_status": adm.get("combined_status"), "final": adm.get("final"), "unresolved": adm.get("unresolved"),
         "rerun_status": adm.get("rerun_status"),
         "primary": {"block": adm.get("block"), "aggregate": {"per_stage": adm.get("per_stage") or {}},
                     "run_attempts": adm.get("run_attempts") or {}}}
    return [f"{p} (re-checked at verdict time from the manifest's g29_admission)"
            for p in futility_problems(doc, v, pinned_sha256)]


def futility_abandonment(doc_r: dict, stage_s_verdict: dict | None, pinned_sha256=None) -> dict:
    """G-29: the report of an abandoned stage R (stage S without a pass): every registered stage-R trial is a
    never-started failure in k/N (G-27, NEVER_STARTED_AT_END_RULE), run ended with the stated reason. Raises
    ValueError if the rule admits stage R (nothing is abandoned) or the list is not stage R."""
    import g6_verdict as V
    probs = futility_problems({**doc_r, "mode": FUTILITY_MODES[0]}, stage_s_verdict, pinned_sha256)
    _st, k = _stage_s_k(stage_s_verdict or {})
    if (stage_s_verdict or {}).get("combined_status") != "REPORTED" or not any("pass(es) <" in p for p in probs):
        raise ValueError("stage R is not abandoned under G-29 (stage S has a pass, or the stage-S verdict is not "
                         f"final and REPORTED): {probs}")
    tids = [t.get("tid") for t in doc_r["trials"]]
    reason = f"abandoned (G-29 futility rule, P-202: stage S has {k} pass(es))"
    agg = V.aggregate([], n_registered=len(tids), never_started=tids, run_ended=True, run_end_reason=reason,
                      stages={t.get("tid"): V.stage_of(t) for t in doc_r["trials"]})
    from rubiknetic.g6 import recolour as RCL
    return {"rule": FUTILITY_RULE, "aggregate": agg, "statement": f"Stage R not run: {reason}; its {len(tids)} "
            "registered trials count as never-started failures (G-27), so the rule cannot raise any rate.",
            "g6_gate_statement": RCL.REPORT_WORDING["gate_status"]}                # G-31, review D3


# D53 F-4: the attempt registry of a CLI run is the REPOSITORY's (never under --base, which only roots the trial file's
# relative paths); a test or fake run points it elsewhere with --attempt-registry. (The library functions keep their
# documented default for in-process tests: the registry under the plan root they are given.)
REGISTRY_HELP = ("attempt registry (IR-2) of this run; default: the repository's "
                 f"{GI.ATTEMPT_REGISTRY}, whatever --base is")

STAGE_S_HELP = "stage R only: the combined verdict of stage S, as written by g6_combined.py --write (G-29)"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D49 G6 runner (UNSCORED DRAFT; real starts refused)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("smoke", "scored"):
        s = sub.add_parser(name)
        s.add_argument("--trials", type=Path, required=True)
        s.add_argument("--out", type=Path, required=True)
        s.add_argument("--dry-run", action="store_true")
        s.add_argument("--replan", action="store_true")
        s.add_argument("--base", type=Path, default=REPO, help="root of the trial file's relative paths (tests)")
        s.add_argument("--workers", type=int)
        s.add_argument("--stop-after", type=int)
        s.add_argument("--stop-point", choices=R4.STOP_POINTS, default="after_ledger")
        s.add_argument("--attempt-registry", type=Path, default=GI.registry_path(REPO), help=REGISTRY_HELP)
        s.add_argument("--approval", help="P-NNN: the DECISION_LOG row approving a real start (D53 T-1)")
        s.add_argument("--stage-s-verdict", type=Path, help=STAGE_S_HELP)
    v = sub.add_parser("verdict")
    v.add_argument("--out", type=Path, required=True)
    v.add_argument("--trials", type=Path, help="the registered trials file (without it the run is INVALID)")
    v.add_argument("--base", type=Path, default=REPO, help="root of the trial file's relative paths (tests)")
    v.add_argument("--run-stopped", choices=RUN_STOP_REASONS, help="the run has stopped (compute cap / abandoned)")
    v.add_argument("--keep", action="store_true", help="keep this run under verdict_runs/ (exclusive create; R9)")
    v.add_argument("--attempt-registry", type=Path, default=GI.registry_path(REPO), help=REGISTRY_HELP)
    a = parse_with_interruption(ap, sub, argv)
    if a.cmd == "interruption": return interruption_cli(a)  # noqa: E701
    if a.cmd == "verdict":
        try: r = run_verdict(a.out, a.trials, a.base, run_stopped=a.run_stopped, keep=a.keep, attempt_registry=a.attempt_registry)  # noqa: E701,E501
        except Refusal as e: print(f"REFUSED: {e}", file=sys.stderr, flush=True); return EXIT_REFUSED  # noqa: E701,E702
        print(json.dumps(r, indent=1, default=str))
        st = r["aggregate"]["status"]
        return 4 if st in ("INVALID", "RERUN_REQUIRED") else 1 if st == "INCOMPLETE" else 0
    try:
        if R4.optimize_problems():
            raise Refusal("refusing: " + "; ".join(R4.optimize_problems()))
        if a.cmd == "scored" and not G6_FROZEN:
            raise Refusal("refusing scored G6 start: no G6 pre-registration is frozen (G6_FROZEN = False)")
        doc, info = load_g6_trials(a.trials, base=a.base, replan=a.replan)
        if doc["mode"] != a.cmd:
            raise Refusal(f"the trials file is a {doc['mode']} list, not {a.cmd}")
        if a.dry_run:
            print(json.dumps(dry_run_report(doc, info, a.out), indent=1, default=str))
            return EXIT_OK
        if not REAL_EXECUTION_ENABLED:
            raise Refusal("refusing a real start: REAL_EXECUTION_ENABLED = False (C6 seed guard and C7 retry budget "
                          "need G4 sign-off, S1 full-solve compile has not run, and a G6 preparation run needs the "
                          "user's approval; README §11)")
        # D53 T-1 / T-2 (patch 0001): approval row, G4 freeze pin (G-33 a), real adapter, then execute
        sys.path.insert(0, str(REPO / "experiments" / "D53_g6_s1_tools"))
        import real_start as D53RS  # noqa: E402
        return D53RS.main_real_start(a, doc, info)  # pragma: no cover  (tested with a fake seq_tour only)
    except Refusal as e:
        print(f"REFUSED: {e}", file=sys.stderr, flush=True)
        return EXIT_REFUSED


# ----------------------------------------------- review of G-24 (iv) b, finding F1 part 4: durable stop of a run
def stop_problems(out: Path, reg_path: Path) -> list[str]:
    """A resume is refused once the run's stop is recorded in the attempt registry (``g6_integrity.declare_stop``),
    and (REVIEW2 R2-6) whenever the registry's hash chain or its heads file does not hold, as the verdict checks them,
    so a blanked or edited stop line is refused before any compute is spent; and (REVIEW2 C1) whenever a record
    logged for this run in the registry is missing or differs (a resume would otherwise write it again)."""
    starts = R4.read_lines(Path(out) / R4.STARTS)
    aid = starts[0].get("attempt_id") if starts and isinstance(starts[0], dict) else None
    lines = GI.read_registry(Path(reg_path))
    probs = [f"attempt registry (REVIEW2 R2-6): {p}" for p in GI.registry_problems(Path(reg_path))]
    probs += GI.logged_record_problems(out, lines, aid)
    return [f"refusing resume: {p}" for p in probs + GI.stop_resume_problems(lines, aid)]


def cut_line_problems(out: Path) -> list[str]:
    """Since its freeze G4's ``read_lines`` passes over a torn last line, and G4's runner cuts it off before it writes on (``set_aside``; P-300, rule 6).
    G6 has not taken that rule over (D69, G6_AFTER_ROUND4.md, section 6, no. 3: a question to the user). Without this check a resume would read on and
    write its next line behind the torn one: one finished line that nobody can read, and the run INVALID for good. Refused: nothing is written."""
    return [f"{n} does not end with a whole line (a crash while it was written?): nothing is written behind it"
            for n in (R4.STARTS, R4.LEDGER, GI.BEGUN) if (f := Path(out) / n).exists() and (b := f.read_bytes()) and not b.endswith(b"\n")]


def log_unlogged_records(out: Path, reg_path: Path, attempt_id, log_events: bool, start_k: int) -> list[dict]:
    """REVIEW2 C1: at a resume, after the LEDGER is reconciled, every record of this run that has a LEDGER line and no
    record line in the attempt registry (a crash between the LEDGER line and the registry line, or a record reconciled
    at this start) is logged, marked ``late`` with the start that logged it. Returns the lines written."""
    if attempt_id is None:
        return []
    ledger = R4.read_lines(Path(out) / R4.LEDGER)
    todo = GI.unlogged_records(out, ledger, GI.read_registry(Path(reg_path)), attempt_id)
    kind = GI.R10_RECORD if log_events else GI.RUN_RECORD
    return [GI.log_record(reg_path, kind, attempt_id, out, R4._now(), exp=x["exp"], tid=x["tid"], start=x.get("start"),
                          record_sha256=x.get("sha256"), arrays=x.get("arrays") or {}, late=True,
                          logged_at_start=start_k) for x in todo]


def r10_declaration_extra(r10_log) -> dict | None:
    """Extra fields of an R10 re-run's declaration: ``r10_log`` True (review F1, 2026-12-19) or a dict of further
    fields (G-24 (iv) b review F1 parts 1-2: the original run named, the selection recorded)."""
    if not r10_log:
        return None
    return {**(r10_log if isinstance(r10_log, dict) else {}), "r10_log": True}


def effective_stop(out: Path, run_stopped: str | None, attempt_registry=None, plan_root: Path = REPO):
    """(stop, recorded line): a stop recorded in the attempt registry for this run decides (review F1 part 4); the
    ``run_stopped`` argument is used only when none is recorded, and one that contradicts the record is refused."""
    try:
        starts = R4.read_lines(Path(out) / R4.STARTS)
    except (OSError, ValueError, Refusal):           # Refusal: G4's reader since its freeze, for a finished line that does not parse; the integrity step says INVALID
        return run_stopped, None
    aid = starts[0].get("attempt_id") if starts and isinstance(starts[0], dict) else None
    reg = Path(attempt_registry) if attempt_registry is not None else GI.registry_path(plan_root)
    rec = GI.recorded_stop(GI.read_registry(reg), aid)
    if rec is None:
        return run_stopped, None
    if run_stopped is not None and run_stopped != rec.get("reason"):
        raise ValueError(f"run_stopped {run_stopped!r} contradicts the stop recorded in {reg} ({rec.get('reason')!r})")
    return rec.get("reason"), rec


# ----------------------------------------------- draft v3.1: memory and restart rule (g6_interruptions.py)
def missing_rule_items(reg) -> list[str]:
    """A scored list without the rules of draft v3.1 never gives a final verdict."""
    cfg = (reg.get("config") or {}) if isinstance(reg, dict) and reg.get("mode") == "scored" else None
    return [] if cfg is None else [f"the registered list does not set {k}: {v!r} (draft v3.1): this verdict can never be final"
                                   for k, v in (("pose_log", True), ("interruption_rule", IN.RULE)) if cfg.get(k) != v] + (
        registered_list_problems(reg)) + (
        [] if cfg.get("go_result_sha256") else ["the registered list does not name the go rule's result (go_result_sha256): never final"])


def go_start_problems(doc: dict, attempt_registry, info: dict, arts: dict | None = None) -> list[str]:
    """A scored list needs the hash-bound result of the go rule (g6_go.py). That the registry is announced, committed and pushed is asked by
    the real start path (real_start.registry_gate)."""
    import g6_go
    reg = Path(attempt_registry) if attempt_registry is not None else GI.registry_path(base_of(info))
    return g6_go.start_problems(doc if arts is None else {**doc, "artifacts": arts}, reg)


def crash_report(interruptions: dict | None, recs: dict, n: int) -> dict:
    """The first entry of every report: crashes of our own program, from outside, and unproven, before any count of passes. A program
    exception that still left a (failed) record is a crash of our own."""
    causes = Counter(x["cause"] for x in (interruptions or {}).get("attempts") or [])
    rec = sum(1 for r in recs.values() if isinstance(r, dict) and r.get("harness_exception"))
    own = causes["internal"] + rec
    return {"of_our_own": own, "outside": causes["external"], "unproven": causes["unproven"], "with_a_record": rec,
            "flag_for_review": own + causes["unproven"] >= 2,          # closure review: two or more start a root-cause analysis
            "statement": f"Crashes: {own} of our own, {causes['external']} from outside, {causes['unproven']} unproven, in {n} registered "
                         "solves. " + (IN.INFERENCE_NOTE if interruptions is not None else
                                       "This list has no interruption rule: crashes without a record are not recorded by cause.")}


RESUME_ENABLED = False               # every resume is refused until the rule's code is tested AND independently reviewed
RESUME_WITHOUT_RULE = False          # tests of the older bookkeeping only (conftest.py): a list without the rule may resume


def rule_config_problems(doc: dict, workers: int) -> list[str]:
    v = (doc.get("config") or {}).get("interruption_rule")
    if v is None:
        return []
    if v != IN.RULE:
        return [f"config: interruption_rule {v!r} is not {IN.RULE!r}"]
    return [f"config: the interruption rule needs one worker, not {workers}"] if workers != 1 else []


def _begun_and_records(out: Path, doc: dict) -> tuple[list[dict], set]:
    keys = [R4.key_of(t) for t in doc.get("trials") or []]
    return GI.begun_lines(out), {k for k in keys if R4.record_path(Path(out), k).exists()}


def _run_attempt_id(out: Path):
    try:
        starts = R4.read_lines(Path(out) / R4.STARTS)
    except Refusal as e:                              # G4's reader since its freeze; a ValueError, as before, so that the verdict says INVALID and does not end
        raise ValueError(str(e)) from None
    return (starts[0].get("attempt_id") if starts and isinstance(starts[0], dict) else None), len(starts)


def resume_rule_problems(out: Path, doc: dict, reg_path: Path, starts: list[dict]) -> list[str]:
    """Reasons to refuse a resume (called after the first start only)."""
    if not IN.required(doc):
        return [] if RESUME_WITHOUT_RULE else [
            "this trial list has no interruption rule (config.interruption_rule: \"v3.1\"): a G6 run without it is never resumed "
            "(draft v3.1 §5.4)"]
    probs = [] if RESUME_ENABLED else ["G6 runs are not resumed yet: RESUME_ENABLED = False until the memory and restart rule is "
                                       "tested and independently reviewed (draft v3.1 §10)"]
    begun, records = _begun_and_records(out, doc)
    aid = starts[0].get("attempt_id") if starts and isinstance(starts[0], dict) else None
    lines = GI.read_registry(Path(reg_path))
    return probs + IN.problems(out, begun, records, lines, aid, len(starts))


def startable(trials: list[dict], out: Path, doc: dict, reg_path: Path) -> list[dict]:
    """Without the solves that have failed for good (interrupted twice): they are never begun again."""
    if not IN.required(doc) or not (Path(out) / R4.STARTS).exists():
        return trials
    gone = IN.failed_for_good(GI.read_registry(Path(reg_path)), _run_attempt_id(out)[0])
    return [t for t in trials if R4.key_of(t) not in gone]


class _NoWatch:
    def release(self) -> None:
        pass


class RunRule:
    """What ``execute`` asks of the rule. For a list without the rule every method does what the runner did before."""

    def __init__(self, out, doc, reg_path, attempt_id, est, mem_available, clock, sleep, log):
        self.on, self.out, self.doc, self.reg, self.aid = IN.required(doc), Path(out), doc, Path(reg_path), attempt_id
        self.planned = {tid: trial_peak_mib(e) / 1024 for tid, e in est.items()}
        self.workers: dict = {}                       # {pid: process} of this solve, kept to read how the worker ended
        self.begun = {}
        self.watch = IN.MemoryWatch(out, mem_available=mem_available, clock=clock, log=log, pids=self._pids,
                                    alive=lambda: self._append(IN.RUN_ALIVE, **self.begun)) if self.on else _NoWatch()

    def _pids(self) -> list[int]:
        self.workers.update({p.pid: p for p in multiprocessing.active_children()})
        return [pid for pid, p in self.workers.items() if p.is_alive()]

    def _append(self, kind: str, **fields) -> dict:
        return GI.log_interruption(self.reg, kind, self.aid, self.out, R4._now(), **fields)

    def begin(self, j: dict, start_k: int) -> dict:
        if not self.on:
            return {}
        k = R4.key_of(j)
        n = 1 + sum(1 for x in GI.begun_lines(self.out) if (x.get("exp"), x.get("tid")) == k)
        machine = {"machine": IN.snapshot()}          # unreadable: the start fails here, before the solve is begun
        self.begun, self.workers = {"exp": k[0], "tid": k[1], "attempt": n, "start": start_k}, {}
        self._append(IN.RUN_BEGUN, **self.begun)
        self.watch.begin(k[0], k[1], n)
        return machine

    def camera_line(self, kind: str, **fields) -> dict:
        return GI.log_camera(self.reg, kind, self.aid, self.out, R4._now(), **fields)

    def recorded(self, key: tuple, start_k: int) -> float:
        """After a solve's record is written: the memory file is closed for it and its last hash logged. Returns the pause (s)."""
        if not self.on or (self.begun.get("exp"), self.begun.get("tid")) != key:
            return 0.0
        self.watch.end("record")
        a = self.watch.anchor()
        self._append(IN.RUN_MEMORY, **self.begun, **a)
        return a["paused_s"]

    def wait(self, cj: dict, label: str, *, mem_available, log, poll_s, max_s, sleep, clock):
        if not self.on:
            return R4.wait_for_memory(cj, label, mem_available=mem_available, log=log, poll_s=poll_s, max_s=max_s, sleep=sleep,
                                      clock=clock)
        got, why = IN.wait_stable(max(IN.START_FREE_GB, cj["min_free_mem_gb"]), mem_available=mem_available, sleep=sleep, clock=clock,
                                  log=log)
        if why:
            raise Interrupted(f"before {label}: {why}; the solve was not begun")
        return got

    def wait_for(self, futures: set) -> set:
        if not self.on:
            return futures_wait(futures, return_when=FIRST_COMPLETED)[0]
        self._pids()                                  # the worker is known from its first moment
        if CR.CS.is_camera(getattr(self, "doc", None)):
            return self._wait_and_answer(futures)
        while True:                                   # one memory reading per interval (30 s, 5 s when memory is short)
            done = futures_wait(futures, return_when=FIRST_COMPLETED, timeout=self.watch.interval())[0]
            if done:
                return done
            self.watch.tick()

    def _wait_and_answer(self, futures: set) -> set:
        """The same for a camera list: between two memory readings the runner looks every ``CR.POLL_S`` seconds for a solve that waits until its reading
        is logged (its simulation stands still)."""
        due = time.monotonic() + self.watch.interval()
        while True:
            done = futures_wait(futures, return_when=FIRST_COMPLETED, timeout=max(0.0, min(due - time.monotonic(), CR.POLL_S)))[0]
            CR.serve(CR.attempt_folder(self.out, (self.begun["exp"], self.begun["tid"]), self.begun["attempt"]), self.camera_line)
            if done:
                return done
            if time.monotonic() >= due:
                self.watch.tick()
                due = time.monotonic() + self.watch.interval()

    def worker_exit(self) -> tuple[int | None, int | None]:
        """(signal, exit code) of the worker that ended abnormally; the runner is its parent and can read it."""
        for p in self.workers.values():
            p.join(timeout=5)
            c = p.exitcode
            if c:                                     # negative: ended by that signal; positive: left with an exit code
                return (-c, None) if c < 0 else (None, c)
        return None, None

    def interrupted(self, e: BaseException) -> str:
        """Settles the attempt that ``e`` ended. What the runner saw goes into the registry FIRST (review A3), then the evidence file is
        written. Returns the message of ``Interrupted``."""
        text = f"{type(e).__name__}: {e}"
        if not self.on:
            return text
        from concurrent.futures.process import BrokenProcessPool
        killed = isinstance(e, BrokenProcessPool)
        sig, code = self.worker_exit() if killed else (None, None)
        error = f"the worker left with exit code {code}" if code else None if killed else text
        begun, records = _begun_and_records(self.out, self.doc)
        k = (self.begun.get("exp"), self.begun.get("tid"))
        if k not in records:
            facts = {**self.watch.facts(), "killed": killed, "exit_signal": sig, "python_error": error,
                     "planned_peak_gb": self.planned.get(k[1]),
                     "verdict_was_run": IN.was_opened(self.out, GI.read_registry(self.reg), self.aid)}
            try:
                self.watch.end(error or "worker gone", sig)
            except OSError:
                pass                                  # disk full: the registry line below still says what happened
            self._append(IN.RUN_ENDED, **self.begun, facts=facts, now=IN.snapshot(), **self.watch.anchor())
        ev = IN.settle(self.out, begun, records, GI.read_registry(self.reg), self.aid, self._append, planned_gb=self.planned)
        return "; ".join([text] + [x["statement"] for x in ev])


def without_pauses(comp: list, out: Path, doc: dict, reg_path: Path) -> list:
    """Compute used so far [s, records] without the logged pauses (review C4)."""
    if not IN.required(doc):
        return comp
    return [max(0.0, comp[0] - IN.paused_s(GI.read_registry(Path(reg_path)), _run_attempt_id(out)[0])), *comp[1:]]


class _NoRule:
    def ended(self, recs) -> bool:
        return False

    def report(self, recs):
        return None


class VerdictRule:
    def __init__(self, out, reg_path):
        self.out, self.lines, self.aid = Path(out), GI.read_registry(Path(reg_path)), _run_attempt_id(out)[0]
        self.begun = GI.begun_lines(out)

    def ended(self, recs) -> bool:
        keys = {(x.get("exp"), x.get("tid")) for x in self.begun} | set(self._trials())
        return IN.ended(self.lines, self.aid, keys - set(recs))

    def _trials(self) -> list:
        return [R4.key_of(t) for t in json.loads((self.out / R4.MANIFEST).read_text(encoding="utf-8"))["trials"]]

    def report(self, recs) -> dict:
        return IN.report(self.out, self.begun, set(recs), self.lines, self.aid)


def verdict_refusal(out: Path, trials, attempt_registry=None, plan_root: Path = REPO):
    """Before a verdict opens any record: a run with an interrupted attempt and no evidence file is refused, records unopened.
    The rule counts as on if the registered list OR the run's manifest asks for it. On an unfinished run the opening is logged."""
    out = Path(out)
    try:
        man = json.loads((out / R4.MANIFEST).read_text(encoding="utf-8"))
        reg = json.loads(Path(trials).read_text(encoding="utf-8")) if isinstance(trials, (str, Path)) else trials
        if not (IN.required(man) or IN.required(reg)):
            return _NoRule()
        registry = Path(attempt_registry) if attempt_registry is not None else GI.registry_path(plan_root)
        begun, records = _begun_and_records(out, man)
        aid = _run_attempt_id(out)[0]
        lines = GI.read_registry(registry)
        open_ = IN.unsettled(begun, records, lines, aid)
        rule = VerdictRule(out, registry)
        rest = set(rule._trials()) - records
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return _NoRule()                              # unreadable run: the integrity check makes it INVALID
    if open_:
        raise Refusal("no verdict, records not opened: " + "; ".join(
            f"{k[1]} attempt {n} was interrupted and has no evidence file" for k, n, _x in open_)
            + ". Write it first: g6_exec.py interruption --out DIR --trials FILE")
    if rest and not IN.ended(lines, aid, rest) and aid is not None:
        IN.mark_opened(out, lambda kind, **f: GI.log_interruption(registry, kind, aid, out, R4._now(), **f))
        rule = VerdictRule(out, registry)
    return rule


def write_evidence(out: Path, doc: dict, reg_path: Path, find_workers=R4.leftover_workers) -> list[dict]:
    """The evidence for a run whose runner is gone (crash of the runner, restart of the machine). What the runner had logged before it
    went is used; without that the cause is unproven and the solve is failed."""
    if not IN.required(doc):
        raise Refusal("this trial list has no interruption rule")
    left = [w.get("pid") for w in find_workers(Path(out))]
    if left:
        raise Refusal(f"a worker of this run is still alive (process {left}), perhaps halted by a memory pause: it can never finish, "
                      f"because its runner is gone. End it with: kill -KILL {' '.join(str(p) for p in left)} ; then repeat this "
                      "command. The solve is failed either way")
    begun, records = _begun_and_records(out, doc)
    aid, reg = _run_attempt_id(out)[0], Path(reg_path)
    if aid is None:
        raise Refusal("the run has no attempt id")
    probs = GI.registry_problems(reg)
    if probs:
        raise Refusal("attempt registry: " + "; ".join(probs))
    lines = GI.read_registry(reg)

    def append(kind, **f):
        return GI.log_interruption(reg, kind, aid, Path(out), R4._now(), **f)
    IN.void_begins(Path(out), begun, records, lines, aid, append)
    return IN.settle(Path(out), begun, records, lines, aid, append)


def end_with_runner(runner=None, leave=os._exit) -> None:
    """First thing in every worker (P-229): when the runner is gone, the worker ends itself within a second, wherever it is. Nobody could take its result any more, the solve has failed by the rule
    (unproven), and nobody watches the memory. Without this it goes on with the tour for hours and then hangs for good: Python gives a worker BOTH ends of the result pipe, so writing a result
    that is larger than the pipe never fails, it waits for ever. A worker halted by a memory pause cannot do this; ``write_evidence`` names it.
    ``runner``: the parent process as multiprocessing knows it; its ``join`` waits on a pipe, without polling. The thread touches nothing of the tour."""
    import threading
    runner = runner if runner is not None else multiprocessing.parent_process()
    if runner is None:
        return                                        # not a worker process

    def watch():
        runner.join()
        while os.getppid() == runner.pid:             # the pipe is closed but the runner is still there: not its end
            time.sleep(0.2)
        leave(EXIT_RUNNER_GONE)
    threading.Thread(target=watch, name="ends with the runner", daemon=True).start()


EXIT_RUNNER_GONE = 9


def parse_with_interruption(ap, sub, argv):
    s = sub.add_parser("interruption", help="write the evidence file of an interrupted solve (before any verdict)")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--trials", type=Path, required=True)
    s.add_argument("--attempt-registry", type=Path, default=GI.registry_path(REPO), help=REGISTRY_HELP)
    return ap.parse_args(argv)


def interruption_cli(a) -> int:
    try:
        ev = write_evidence(a.out, json.loads(a.trials.read_text(encoding="utf-8")), a.attempt_registry)
    except Refusal as e:
        print(f"REFUSED: {e}", file=sys.stderr, flush=True)
        return EXIT_REFUSED
    print(json.dumps([{k: x[k] for k in ("exp", "tid", "attempt", "cause", "reason", "decision", "statement")} for x in ev], indent=1))
    return EXIT_OK


def declared_now(reattempt, reg_path: Path, lines: list, rprobs: list):
    """(the re-attempt's declaration, registry lines). A callable declares it here, after every check that can refuse a start and before the manifest,
    so a refused start does not use up the one allowed second re-run (review C1)."""
    if not callable(reattempt) or rprobs:
        return reattempt, lines
    line = reattempt()
    return line, GI.read_registry(reg_path)


# ----------------------------------------------- the verdict of stage S, handed on to stage R (review C2)
COMBINED_KIND, COMBINED_SCHEMA = "g6_combined_verdict", 1


def stage_s_from_file(path, doc: dict, reg_path: Path, out: Path, code: dict | None = None) -> dict | None:
    """The combined verdict of stage S from the file that ``g6_combined.py --write`` made. Refusal unless it is the last
    verdict of that list in the attempt registry, unchanged, made on this code with these settings, and good enough for stage R
    (``futility_problems``). This shows that and when it was written, not that it is true: whoever can write the registry could log a hand-made file.
    That stays visible, and anybody can compute stage S again from its folder (review L5). None without a file; ``execute`` then refuses stage R by itself."""
    if path is None:
        return None
    if not futility_applies(doc):
        raise Refusal("--stage-s-verdict is only for a registered list of stage R")
    pre = f"stage S verdict {path}: "
    try:
        data = Path(path).read_bytes()
        d = json.loads(data)
        if d.get("kind") != COMBINED_KIND or d.get("schema") != COMBINED_SCHEMA:
            raise ValueError("not a combined verdict written by g6_combined.py --write")
        v, run, lst = d["verdict"], d["run"], d["registered_list_sha256"]
        code_then, cfg_then = run["g6_code_sha256"], run["config"]
        inside = v["primary"]["run_attempts"]["registered_list_sha256"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        raise Refusal(pre + f"cannot be used ({type(e).__name__}: {e})") from e
    import g6_go
    sha, probs = hashlib.sha256(data).hexdigest(), []
    logged = [x.get("file_sha256") for x in GI.read_registry(Path(reg_path)) if x.get("kind") == COMBINED_KIND and x.get("list_sha256") == lst]
    man = Path(out) / R4.MANIFEST                     # a resume keeps the file of the first start, even if the verdict was written again since
    if sha not in (logged if man.exists() else logged[-1:]) or inside != lst:
        probs.append("it is not the last verdict of its list in the attempt registry: edited, from another registry, or replaced by a later one")
    now = code if code is not None else code_hashes()
    diff = sorted(k for k in {*now, *code_then} if now.get(k) != code_then.get(k))
    if diff:
        probs.append(f"stage S ran on other code: {diff}")
    other = sorted(q for q in g6_go.SETTINGS if cfg_then.get(q) != (doc.get("config") or {}).get(q))
    if other:
        probs.append(f"stage S ran with other settings: {other}")
    if man.exists():
        first = ((json.loads(man.read_text(encoding="utf-8")).get("g29_admission") or {}).get("stage_s_file") or {}).get("sha256")
        if first != sha:
            probs.append("the first start of this run used another file")
    probs += futility_problems(doc, v)
    if probs:
        raise Refusal(pre + "; ".join(probs))
    return {**v, "file": {"name": Path(path).name, "sha256": sha}}


# ----------------------------------------------- draft v3.1 §5.3: stage R stops after ten failures at its beginning
STAGE_R_STOP, STAGE_R_STOP_AFTER = RUN_STOP_REASONS[2], 10
STATED_STOP_REASONS = tuple(r for r in RUN_STOP_REASONS if r != STAGE_R_STOP)      # what a person may state; only the runner records the third
STAGE_R_SOLVES = 30                                   # V3-9 (open): the registered number of long solves


class StageRStopped(CapReached):
    """The first ten solves of stage R all failed: no further solve is begun."""


class PlanUnreadable(Refusal):
    """A plan file is there but cannot be read now, so the angles of its solve cannot be checked. Nothing is decided; ask again."""


def readable(j):
    """The solve ``j`` (``g6_verdict.with_angles``), or a refusal if its plan file could not be read just now."""
    if j.unreadable:
        raise PlanUnreadable(f"{j.get('tid')}: its plan file cannot be read now ({j.unreadable}); nothing is decided, ask again")
    return j


def registered_list_problems(doc) -> list[str]:
    """Asked at the freeze, i.e. of every scored list at its start and again by the verdict: one stage, and all 30 long solves in one list. Smaller
    lists of stage R would never stop, and in a mixed list the first ten could be short solves (review F6)."""
    import g6_verdict as V
    if not isinstance(doc, dict) or doc.get("mode") != "scored" or "trials" not in doc:
        return []
    stages = [V.stage_of(t) for t in doc.get("trials") or []]
    p = [] if len(set(stages)) == 1 else [f"registered list: exactly one stage is allowed, found {sorted(set(stages))} (draft v3.1 §5.3)"]
    if STAGE_R in stages and len(stages) != STAGE_R_SOLVES:
        p.append(f"registered list: stage R needs {STAGE_R_SOLVES} solves in one list, found {len(stages)} (draft v3.1 §5.3)")
    return p


def freeze_start_problems(doc) -> list[str]:
    """What a complete freeze must hold, asked before a registered list is used up (review L1); a re-run follows its pinned list."""
    if doc.get("mode") != "scored":
        return []
    return GI.pin_problems(GI.registered_list_sha256(doc), "scored", None) + ([] if RESUME_ENABLED else [
        "RESUME_ENABLED = False: the first interruption would end this registered run for good"])


def stage_r_stop_applies(doc) -> bool:
    """Scored stage-R lists under the interruption rule that hold more than ten solves (a re-run list holds one)."""
    return isinstance(doc, dict) and futility_applies(doc) and IN.required(doc) and len(doc["trials"]) > STAGE_R_STOP_AFTER


def first_ten_failed(out: Path, doc: dict, reg_path: Path, plan_root: Path = REPO) -> list[str] | None:
    """The first ten registered solves if every one of them has failed, else None. Judged as the verdict judges them: the record with its pose
    log; a solve without a record has failed only if it can never be begun again."""
    import g6_pose_rescore as PR
    import g6_verdict as V
    first = doc["trials"][:STAGE_R_STOP_AFTER]
    recs = {R4.key_of(t): R4.record_path(Path(out), R4.key_of(t)) for t in first}
    open_ = {R4.key_of(t) for t in startable(first, out, doc, reg_path)}
    if any(not p.exists() and k in open_ for k, p in recs.items()):
        return None                                   # one of the ten is not over yet
    pose = PR.run_failures(out, doc)
    for t in first:
        k = R4.key_of(t)
        if recs[k].exists():
            rec = json.loads(recs[k].read_text(encoding="utf-8"))
            j = V.with_angles(out, doc, t, rec, plan_root)
            e = PR.with_pose(V.evaluate_solve(rec, j), pose.get(k))
            if e["pass"]:
                return None
            if j.unreadable and V.only_angles_missing(e):     # it may have passed: nothing is decided now (second reading, finding 3)
                readable(j)
    return [str(t["tid"]) for t in first]


def stage_r_stop_now(out: Path, doc: dict, reg_path: Path, attempt_id, in_flight: list, log, plan_root: Path = REPO) -> None:
    """Called before a solve is begun, so between two solves and never inside one. The stop goes into the attempt registry first."""
    if in_flight or not stage_r_stop_applies(doc):
        return
    try:
        tids = first_ten_failed(out, doc, reg_path, plan_root)
    except PlanUnreadable as e:                       # the stop would be for good: nothing is written, no solve is begun, the next start asks again
        log(f"STAGE R: not decided whether its first solves all failed: {e}")
        raise Interrupted(f"stage R stop not decided: {e}") from e
    if tids is None:
        return
    GI.declare_stop(reg_path, out, attempt_id, STAGE_R_STOP, R4._now())
    msg = (f"STAGE R STOPPED: its first {STAGE_R_STOP_AFTER} solves all failed ({tids}). The other {len(doc['trials']) - STAGE_R_STOP_AFTER} are not run "
           "and count as failures; gate item 5 stays open (draft v3.1 §5.3)")
    log(msg)
    raise StageRStopped(msg)


def stage_r_stop_report(out: Path, reg, attempt_registry, plan_root: Path, integrity_status, run_stopped=None) -> dict:
    """Shown in every verdict. ``problems`` make the run INVALID: a stop for this reason that the records do not bear out, or solves begun after
    the ten failures."""
    r = {"rule": f"stage R stops when its first {STAGE_R_STOP_AFTER} solves all failed", "applies": stage_r_stop_applies(reg), "stopped": False,
         "first_ten_failed": None, "statement": None, "problems": []}
    if integrity_status not in (None, "INCOMPLETE"):
        return r                                      # nothing is judged in a run that is already INVALID
    reg_path = Path(attempt_registry) if attempt_registry is not None else GI.registry_path(plan_root)
    stopped = (GI.recorded_stop(GI.read_registry(reg_path), _run_attempt_id(out)[0]) or {}).get("reason") == STAGE_R_STOP
    if run_stopped == STAGE_R_STOP and not stopped:
        return {**r, "problems": ["stage R stop: stated, but not recorded in the attempt registry; only the runner records it"]}
    if not r["applies"]:
        return {**r, "problems": ["stage R stop: recorded for a list it does not apply to"] if stopped else []}
    tids = first_ten_failed(out, reg, reg_path, plan_root)
    late = {R4.key_of(t) for t in reg["trials"][STAGE_R_STOP_AFTER:]} & {(x.get("exp"), x.get("tid")) for x in GI.begun_lines(out)}
    if stopped and tids is None:
        r["problems"].append("stage R stop: recorded, but the first ten solves did not all fail")
    if late and tids is not None:
        r["problems"].append(f"stage R stop: {len(late)} solve(s) were begun although the first ten had all failed")
    r.update(stopped=stopped, first_ten_failed=tids)
    if stopped:
        r["statement"] = (f"Stage R was stopped by the rule: {STAGE_R_STOP_AFTER} run, all failed, {len(reg['trials']) - STAGE_R_STOP_AFTER} not run. The solves not run "
                          "count as failures. Gate item 5 stays open")
    return r


if __name__ == "__main__":
    sys.exit(main())
