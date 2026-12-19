"""G5 scored runner: executes a registered trial list through an injectable render + estimate executor
(DRAFT PROPOSAL; NOT IN FORCE; UNTESTED AGAINST REAL RENDERS).

Every test drives this module with a FAKE executor (``experiments/D52_g5_scored/fake_executor.py``). The real adapter
(``real_executor.py``) refuses to run; a scored start is refused while ``placeholders.G5_FROZEN`` is False.

What a start does (``FACT`` for the code; the procedure is a ``PROPOSAL`` modelled on the G4 runner and the G6 runner):
  * refusals before any start is used (exit 2, no STARTS line): the trial list fails ``trials.verify_list`` (edited,
    not the deterministic rebuild, placeholder snapshot stale, scored list not pinned); a given ``--pin`` differs; a
    scored list (G5 not frozen); a dirty tree (``tree_status``: tracked changes anywhere, untracked files under the
    code paths); low free memory; no declaration of this attempt (registered list SHA-256, folder) in the attempt
    registry, or a declaration made more than once;
  * first start (empty folder): MANIFEST.json (gate, stage, mode, commit, environment, code SHA-256s, config, trial
    list, registered list SHA-256, placeholder snapshot, executor identity) linked atomically;
  * resume: refused when MAX_STARTS starts are used, the manifest differs from the list / code / environment, files
    the verdict would count as INVALID are present, the ledger, STARTS, BEGUN or LEDGER chain is broken, or the
    attempt registry no longer matches the anchor in STARTS line 1; otherwise in-flight temporaries and orphan
    arrays move to _interrupted/ (logged in the STARTS line) and a record without a ledger line is reconciled;
  * every start appends one chained STARTS line (k, time, head, present trials, orphans, reconciled, free memory,
    manifest SHA-256; line 1 also the attempt id and the registry anchor);
  * per trial, in list order, ONE PROCESS (the executor runs in this process): compute cap (summed record wall time
    >= compute_cap_h -> stop before the trial, exit 4); memory gate (wait while MemAvailable < min_free_mem_gb,
    re-read every poll_s, at most max_s, then interrupt, exit 3); one chained BEGUN line; ``executor.run_trial``;
    MemoryError / OSError -> interruption (no record; the trial is re-run from scratch at the next start, rendering
    is deterministic); any other exception or a body without an observation -> a VOID record (a failure, never
    dropped); arrays, record, LEDGER line (``runio.write_record_files``).
"""
from __future__ import annotations

import importlib.metadata
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

from . import attempts as A
from . import placeholders as P
from . import runio as IO
from . import trials as T

REPO = Path(__file__).resolve().parents[3]
RECORD_SCHEMA = "d52-g5-record-v1"
MANIFEST_SCHEMA = "d52-g5-manifest-v1"
RUNNER_NAME = "src/rubiknetic/g5_scoring/runner.py"
MEM_POLL_S = 60.0
MEM_WAIT_MAX_S = 6 * 3600.0
ENV_COMPARED = ("python", "numpy", "scipy", "mujoco", "threads")
THREAD_VARS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "LP_NUM_THREADS")
CODE_GLOBS = ("src/rubiknetic/g5_scoring/*.py", "src/rubiknetic/perception/*.py", "experiments/D52_g5_scored/*.py",
              "experiments/D27_colour_reader/legality.py", "experiments/D27_colour_reader/common.py",
              "experiments/D47_g5_perception/calibration.json", "experiments/D47_g5_perception/evaluate_step4.py",
              "experiments/D47_g5_perception/evaluate_step6.py", "experiments/D47_g5_perception/evaluate_step7.py",
              "experiments/D47_g5_perception/evaluate_step8.py", "experiments/D47_g5_perception/evaluate_step9.py",
              "experiments/D47_g5_perception/alias_margin.py", "experiments/D47_g5_perception/render_probe.py",
              "experiments/D47_g5_perception/robot_fk.py", "experiments/D47_g5_perception/sensor_noise.py")
CODE_EXCLUDE_PREFIXES = ("test_", "conftest")
# untracked files here make the tree dirty (a run's own results folder is excluded)
CODE_PATHS = ("src", "experiments/D52_g5_scored", "experiments/D47_g5_perception", "experiments/D27_colour_reader")
RESULTS_PREFIX = "experiments/D52_g5_scored/results/"
RUN_STOP_REASONS = ("compute_cap", "abandoned")


class Refusal(Exception):
    """No start used."""


class Interrupted(Exception):
    """Resume with the same command."""


class CapReached(Exception):
    """Compute cap reached: STOP-AND-REPORT."""


# ---------------------------------------------------------------------------------------------- environment, code
def code_hashes(root: Path = REPO) -> dict:
    root = Path(root)
    out = {}
    for g in CODE_GLOBS:
        for p in sorted(root.glob(g)):
            if p.is_file() and not p.name.startswith(CODE_EXCLUDE_PREFIXES):
                out[p.relative_to(root).as_posix()] = IO.sha(p.read_bytes())
    return out


def _version(pkg: str) -> str | None:
    try:
        return importlib.metadata.version(pkg)          # never imports the package (mujoco stays unloaded)
    except importlib.metadata.PackageNotFoundError:
        return None


def environment() -> dict:
    return {"python": platform.python_version(), "numpy": _version("numpy"), "scipy": _version("scipy"),
            "mujoco": _version("mujoco"), "platform": platform.platform(), "cpu": platform.processor() or None,
            "threads": {v: os.environ.get(v) for v in THREAD_VARS}}


def _git(root: Path, *args: str) -> str:
    cmd = ["git", "--no-optional-locks", "-c", "core.filemode=false", "-c", "safe.directory=*", "-C", str(root), *args]
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.rstrip("\n")


def git_head(root: Path = REPO) -> str:
    return _git(root, "rev-parse", "HEAD")


def tree_status(root: Path = REPO) -> list[str]:
    """Dirty-tree entries: every tracked change anywhere; untracked files under CODE_PATHS (the results folder and
    anything outside the code paths, e.g. an untracked ``third_party_cad`` link, are ignored)."""
    lines = [x for x in _git(root, "status", "--porcelain", "--untracked-files=all").splitlines() if x.strip()]
    bad = []
    for x in lines:
        path = x[3:].strip().strip('"')
        if x.startswith("??"):
            if path.startswith(RESULTS_PREFIX) or not any(path == c or path.startswith(c + "/") for c in CODE_PATHS):
                continue
        bad.append(x)
    return bad


def mem_available_gb() -> float | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 1024 ** 2
    except OSError:
        return None
    return None


def memory_problems(need: float, free: float | None) -> list[str]:
    if free is None:
        return ["free memory cannot be read (/proc/meminfo MemAvailable)"]
    if free < need:
        return [f"{free:.2f} GB available < min_free_mem_gb {need} GB (other WSL jobs share the machine)"]
    return []


def wait_for_memory(need: float, label: str, *, mem_available, log, poll_s: float, max_s: float, sleep,
                    clock) -> dict | None:
    free = mem_available()
    if not memory_problems(need, free):
        return None
    t0, polls = clock(), []
    while True:
        waited = clock() - t0
        ok = not memory_problems(need, free)
        polls.append({"time": IO.now(), "free_gb": free, "waited_s": round(waited, 3)})
        log(f"MEMWAIT {label} poll {len(polls)}: free {free} GB, need {need} GB, waited {waited:.0f} s of {max_s:.0f}")
        if ok:
            return {"threshold_gb": need, "waited_s": round(waited, 3), "polls": polls}
        if waited >= max_s:
            raise Interrupted(f"low memory before {label}: free {free} GB < {need} GB after {waited:.0f} s")
        sleep(min(poll_s, max_s - waited))
        free = mem_available()


# --------------------------------------------------------------------------------------------------- manifest
def manifest_body(doc: dict, commit: str, env: dict, code: dict, executor_info: dict) -> dict:
    return {"schema": MANIFEST_SCHEMA, "gate": "G5", "stage": doc["stage"], "mode": doc["mode"], "commit": commit,
            "environment": env, "environment_compared": list(ENV_COMPARED), "code": code, "runner": RUNNER_NAME,
            "executor": executor_info, "config": doc["config"], "cells": doc["cells"],
            "registered_list_sha256": doc["registered_list_sha256"],
            "placeholders": doc["placeholders"], "trials": doc["trials"], "skipped_draws": doc["skipped_draws"],
            "status": "DRAFT; NOT IN FORCE" + ("; SMOKE" if doc["mode"] == "smoke" else "")}


def resume_problems(manifest: dict, body: dict) -> list[str]:
    probs = []
    for f in ("schema", "stage", "mode", "registered_list_sha256", "config", "cells", "placeholders", "trials",
              "skipped_draws"):
        if manifest.get(f) != body.get(f):
            probs.append(f"{f} differs from the manifest")
    mc, bc = manifest.get("code") or {}, body.get("code") or {}
    if mc != bc:
        changed = sorted(k for k in set(mc) | set(bc) if mc.get(k) != bc.get(k))
        probs.append(f"code SHA-256s differ from the manifest: {changed[:8]}")
    if (manifest.get("executor") or {}).get("name") != (body.get("executor") or {}).get("name") or \
            (manifest.get("executor") or {}).get("artifacts") != (body.get("executor") or {}).get("artifacts"):
        probs.append("executor identity or artifact SHA-256s differ from the manifest")
    for k in ENV_COMPARED:
        if (manifest.get("environment") or {}).get(k) != (body.get("environment") or {}).get(k):
            probs.append(f"environment field {k} differs from the manifest")
    return probs


def records_wall_s(out: Path, trials: list[dict]) -> float:
    s = 0.0
    for t in trials:
        p = IO.record_path(out, t)
        if p.exists():
            try:
                w = json.loads(p.read_bytes()).get("wall_s")
            except ValueError:
                continue
            if isinstance(w, (int, float)) and not isinstance(w, bool):
                s += float(w)
    return s


# --------------------------------------------------------------------------------------------------- execute
def execute(out: Path, doc: dict, *, executor, registry: Path, commit: str | None = None, head: str | None = None,
            env: dict | None = None, code: dict | None = None, tree_status_fn=None, pin_sha256: str | None = None,
            mem_available=mem_available_gb, sleep=time.sleep, clock=time.monotonic, log=print,
            mem_poll_s: float = MEM_POLL_S, mem_wait_max_s: float = MEM_WAIT_MAX_S, stop_after: int | None = None,
            stop_point: str | None = None, kill=None, root: Path = REPO) -> int:
    """Runs (or resumes) ``doc`` into ``out``; returns the records written by this start. Raises Refusal,
    Interrupted or CapReached. ``tree_status_fn``, ``mem_available``, ``sleep``, ``clock``, ``kill``,
    ``stop_after`` / ``stop_point`` are injectable for tests."""
    out = Path(out)
    cfg = doc.get("config") or {}
    probs = T.verify_list(doc)
    if probs:
        raise Refusal("refusing start: the trial list fails verification: " + "; ".join(probs))
    sha = doc["registered_list_sha256"]
    if pin_sha256 is not None and pin_sha256 != sha:
        probs.append(f"trial list SHA-256 {sha[:12]} != the given pin {pin_sha256[:12]}")
    if doc["mode"] == "scored" and not P.G5_FROZEN:
        probs.append("scored G5 start refused: no G5 pre-registration is frozen (G5_FROZEN = False)")
    status_fn = tree_status_fn if tree_status_fn is not None else (lambda: tree_status(root))
    try:
        dirty = [str(x) for x in status_fn()]
    except Exception as e:  # noqa: BLE001
        raise Refusal(f"refusing start: the git status cannot be read: {e}") from e
    if dirty:
        probs.append("dirty tree (commit or remove before a run): " + "; ".join(dirty[:10]))
    need = float(cfg.get("min_free_mem_gb", P.MIN_FREE_MEM_GB))
    probs += memory_problems(need, mem_available())
    reg_probs: list[str] = []
    lines = A.read_registry(registry, reg_probs)
    probs += [f"attempt registry: {p}" for p in reg_probs + A.heads_problems(registry)]
    decl = A.declaration_for(lines, sha, out)
    if len(decl) != 1:
        probs.append(f"undeclared attempt: {len(decl)} declaration(s) of (list {sha[:12]}, folder {out.resolve()}) in "
                     f"{registry}; declare it first (run_g5_scored.py declare), exactly once")
    if probs:
        raise Refusal("refusing start: " + "; ".join(probs))
    commit = commit if commit is not None else git_head(root)
    head = head if head is not None else commit
    body = manifest_body(doc, commit, env if env is not None else environment(),
                         code if code is not None else code_hashes(root), executor.describe())
    man = out / IO.MANIFEST
    first = not man.exists()
    attempt_id = decl[0]["attempt_id"]
    if first:
        if out.exists() and any(out.iterdir()):
            raise Refusal(f"refusing first start: {out} is not empty and has no manifest")
        start_k, plan = 1, {"orphans": [], "reconciled": [], "problems": []}
    else:
        manifest = json.loads(man.read_bytes())
        starts = IO.read_lines(out / IO.STARTS)
        max_starts = int(cfg.get("max_starts", P.MAX_STARTS))
        if len(starts) >= max_starts:
            raise Refusal(f"refusing resume: {len(starts)} starts used (the first and {max_starts - 1} resumes)")
        probs = resume_problems(manifest, body)
        probs += [f"file that would make the run INVALID: {f}" for f in IO.foreign_files(out, doc["trials"], starts)
                  if not IO.is_inflight_tmp(f, doc["trials"])]
        probs += IO.ledger_problems(out, doc["trials"])
        for name in (IO.STARTS, IO.BEGUN, IO.LEDGER):
            probs += IO.chain_problems(out / name, man.read_bytes())
        probs += IO.cross_link_problems(out)
        ap, _info = A.attempt_problems(registry, sha, out, starts)
        probs += [p for p in ap if not p.startswith("repeat attempt")]
        if (starts[0] if starts else {}).get("attempt_id") != attempt_id:
            probs.append("STARTS line 1 names another attempt than the folder's declaration")
        plan = IO.plan_resume(out, doc["trials"], len(starts) + 1)
        probs += plan["problems"]
        if probs:
            raise Refusal("refusing resume:\n  " + "\n  ".join(probs))
        start_k = len(starts) + 1
        commit = manifest["commit"]
    cap_h = cfg.get("compute_cap_h")
    used = records_wall_s(out, doc["trials"]) if not first else 0.0
    if cap_h is not None and used / 3600.0 >= float(cap_h):
        raise Refusal(f"refusing start: compute cap reached ({used / 3600.0:.2f} h >= {cap_h} h): STOP-AND-REPORT")
    if first:
        IO.write_manifest(out, body)
    anchor = A.registry_anchor(registry, attempt_id) if start_k == 1 else None
    present = sorted(t["tid"] for t in doc["trials"] if IO.record_path(out, t).exists())
    IO.append_chained(out / IO.STARTS, {
        "k": start_k, "time": IO.now(), "head": head, "present": present, "runner": RUNNER_NAME,
        "orphans": plan["orphans"], "reconciled": plan["reconciled"], "free_mem_gb": mem_available(),
        "loadavg": list(os.getloadavg()) if hasattr(os, "getloadavg") else None, "pid": os.getpid(),
        "manifest_sha256": IO.sha(man.read_bytes()),
        **({"attempt_id": attempt_id, "registry_anchor": anchor} if start_k == 1 else {})})
    if start_k > 1:
        IO.apply_resume(out, plan, start_k)
    todo = [t for t in doc["trials"] if not IO.record_path(out, t).exists()]
    log(f"start {start_k}: attempt {attempt_id}; list {sha[:12]} ({doc['stage']}, {doc['mode']}); {len(todo)} of "
        f"{len(doc['trials'])} trials to run; orphans moved {len(plan['orphans'])}; reconciled "
        f"{len(plan['reconciled'])}")
    written = 0
    for t in todo:
        if cap_h is not None and used / 3600.0 >= float(cap_h):
            log(f"STOP-AND-REPORT: compute cap {cap_h} h reached ({used / 3600.0:.2f} h) before {t['tid']}")
            raise CapReached(f"compute cap {cap_h} h reached before {t['tid']}")
        mw = wait_for_memory(need, t["tid"], mem_available=mem_available, log=log, poll_s=mem_poll_s,
                             max_s=mem_wait_max_s, sleep=sleep, clock=clock)
        IO.append_chained(out / IO.BEGUN, {"start": start_k, "tid": t["tid"], "time": IO.now(),
                                           "starts_sha256": IO.sha((out / IO.STARTS).read_bytes())})
        t0, began = time.perf_counter(), IO.now()
        void_reason, body_r, arrays = None, {}, {}
        try:
            body_r, arrays = executor.run_trial(dict(t), dict(cfg))
        except (MemoryError, OSError) as e:
            raise Interrupted(f"{t['tid']}: {type(e).__name__}: {e} (no record; re-run at the next start)") from e
        except Exception as e:  # noqa: BLE001
            void_reason = f"harness_exception: {type(e).__name__}: {e}"[:500]
        if void_reason is None and not isinstance((body_r or {}).get("observation"), dict):
            void_reason = "executor returned no observation"
        rec = {"schema": RECORD_SCHEMA, **{f: t[f] for f in T.TRIAL_FIELDS}, "start": start_k, "commit": commit,
               "time_begun": began, "time_written": IO.now(), "wall_s": round(time.perf_counter() - t0, 4),
               "executor": body["executor"].get("name"), "mem_wait": mw, "void": void_reason is not None,
               "void_reason": void_reason}
        if void_reason is None:
            rec.update({k: v for k, v in body_r.items() if k not in rec})
            arrays = {k: bytes(v) for k, v in (arrays or {}).items()}
        else:
            arrays = {}
        spt = stop_point if (stop_after is not None and written + 1 == stop_after) else None
        IO.write_record_files(out, t, rec, arrays, start_k, spt, kill)
        used += rec["wall_s"]
        written += 1
        obs = rec.get("observation") or {}
        log(f"RECORD {t['tid']} {t['cell']}/{t['condition']} void={rec['void']} label={obs.get('label')} "
            f"reason={obs.get('reason')}")
        if stop_after is not None and written >= stop_after:
            raise Interrupted(f"stopped after {written} records (--stop-after)")
    return written
