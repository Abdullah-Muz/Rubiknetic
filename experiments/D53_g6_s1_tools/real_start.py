"""D53 T-1 / T-2: the real start path of the G6 runner (UNSCORED; DRAFT PROPOSAL; NOT IN FORCE; NEVER RUN FOR REAL).

``g6_exec.py`` (D49) refuses a real start twice: ``REAL_EXECUTION_ENABLED = False``, then "real execution path not
wired in D49". Patch ``patches/0001_g6_exec_wire_real_start.patch`` replaces the second refusal by
``real_start.main_real_start(a, doc, info)`` (and ``0003`` does the same for the R10 re-run, ``rerun_real_start``).
The first refusal stays: setting ``REAL_EXECUTION_ENABLED = True`` is a separate one-line change that needs the
user's approval (``S1_PILOT_PLAN.md`` gate; ``REAL_EXECUTOR_INTEGRATION.md`` §6 step 4).

A real start (first or resume) is refused (``Refusal``, exit 2, nothing written) unless ALL hold, in this order:
  S1 ``g6_exec.REAL_EXECUTION_ENABLED`` is True (checked again here);
  S2 ``--approval P-NNN`` names a row of docs/DECISION_LOG.md (checkout, else main) that mentions G6;
  S3 the G4 freeze pin file ``G4_FREEZE_PIN.json`` exists (written by ``g4_freeze_pin.py record`` after G4 sign-off,
     G-33 a) and ``rubiknetic.g6.g4_freeze.pin_problems`` is empty (the G4 frozen paths at HEAD are the freeze);
  S4 resume only: the run's manifest records the same pin and approval (``environment.g4_freeze``,
     ``environment.g6_approval``);
  S5 G4's own location / disk checks (no OneDrive folder, rubiknetic from this checkout, free disk);
  S6 the artifact SHA-256s can be computed (G4 ``artifacts`` with the real adapter, in a spawned process);
then ``g6_exec.execute`` runs with the real adapter ``rubiknetic.g6.seq_tour_adapter.SeqTourG6Executor`` (G4 frozen
``experiments/D28_g4_planner``), commit = HEAD (+ "+smoke" for smoke lists, as G4), and every check of ``execute``
itself (dirty frozen tree, memory, compute cap, attempt registry, ...). Exit: 0 complete, 2 refused, 3 interrupted
(resume with the same command), 4 stopped at the compute cap.

Why the pin and approval sit in ``environment`` (``FACT``): ``execute`` writes ``manifest_body(...)`` unchanged; the
environment dict is the only manifest field the caller supplies freely without a change of ``execute`` (and of its
cited line numbers). ``resume_problems`` of the G4 runner compares only ``ENV_COMPARED`` keys, so S4 is done here.
"""
from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

import d53_common as C  # noqa: E402  (puts D49 on sys.path)
import g6_exec as GX  # noqa: E402

from rubiknetic.g6 import g4_freeze as G4F  # noqa: E402
from rubiknetic.g6 import seq_tour_adapter as STA  # noqa: E402

R4 = GX.R4
Refusal, Interrupted = GX.Refusal, GX.Interrupted
PIN_FILE = C.HERE / "G4_FREEZE_PIN.json"             # absent until G4 sign-off (G-33 a); never written by a test here
ENV_PIN, ENV_APPROVAL = "g4_freeze", "g6_approval"


def real_executor(repo: Path = C.REPO) -> STA.SeqTourG6Executor:
    return STA.SeqTourG6Executor(Path(repo) / STA.FROZEN_DIR_REL, runner_env=GX.SEED_GUARD_ENV,
                                 seeds_ok=GX.SEEDS_OK_COPY)


def _git_default(repo: Path):
    return G4F.git_runner(repo)


def gate_problems(*, enabled: bool, approval, texts, pin_path: Path, git) -> tuple[list[str], dict]:
    """S1-S3. Returns (problems, context {row, source, pin})."""
    probs, ctx = [], {}
    if not enabled:
        probs.append("REAL_EXECUTION_ENABLED = False (a real G6 start needs G4 sign-off, G-9 / G-33 decided, the S1 "
                     "compile and the user's approval; S1_PILOT_PLAN.md gate)")
    p, row, src = C.approval_problems(texts, approval)
    probs += p
    ctx.update(row=row, source=src)
    pin_path = Path(pin_path)
    if not pin_path.is_file():
        probs.append(f"no G4 freeze pin {pin_path.name} (G-33 a: written by g4_freeze_pin.py record after G4 sign-off)")
        return probs, ctx
    try:
        pin = G4F.load_pin(pin_path)
    except (OSError, ValueError) as e:
        return probs + [f"G4 freeze pin unreadable: {e}"], ctx
    ctx["pin"] = pin
    log_text = "\n".join(t for _, t in texts)
    probs += G4F.pin_problems(git, pin, log_text)
    return probs, ctx


def resume_gate_problems(out: Path, pin: dict, approval: str) -> list[str]:
    """S4: a resume uses the pin and approval its first start recorded."""
    man = Path(out) / R4.MANIFEST
    if not man.exists():
        return []
    try:
        env = json.loads(man.read_text(encoding="utf-8")).get("environment") or {}
    except ValueError:
        return ["the run's manifest does not parse"]
    probs = G4F.resume_problems(env.get(ENV_PIN), pin)
    if (env.get(ENV_APPROVAL) or {}).get("id") != approval:
        probs.append(f"approval {approval} differs from the first start's {(env.get(ENV_APPROVAL) or {}).get('id')}")
    return probs


def prepare(out: Path, doc: dict, approval: str, *, repo: Path = C.REPO, enabled: bool | None = None,
            pin_path: Path | None = None, git=None, texts=None, executor=None, env_fn=None, arts_fn=None,
            disk_free_gb=None, location: bool = True) -> dict:
    """S1-S6. Returns {commit, head, env, arts, executor}; raises Refusal. Every argument after ``approval`` is for
    tests (defaults: the real ones)."""
    enabled = GX.REAL_EXECUTION_ENABLED if enabled is None else enabled
    pin_path = PIN_FILE if pin_path is None else pin_path
    git = git if git is not None else _git_default(repo)
    texts = texts if texts is not None else C.decision_log_texts(repo)
    probs, ctx = gate_problems(enabled=enabled, approval=approval, texts=texts, pin_path=pin_path, git=git)
    if probs:
        raise Refusal("refusing a real G6 start: " + "; ".join(probs))
    pin = ctx["pin"]
    probs = resume_gate_problems(out, pin, approval)
    if location:
        probs += R4.location_problems({"repository": repo, "results folder": Path(out).parent})
    if probs:
        raise Refusal("refusing a real G6 start: " + "; ".join(probs))
    head = git("rev-parse", "HEAD").strip()
    commit = head + "+smoke" if doc["mode"] == "smoke" else head
    env = dict((env_fn or R4.environment)())
    env[ENV_PIN] = G4F.manifest_entry(pin)
    env[ENV_APPROVAL] = {"id": approval, "row_sha256": C.sha256_bytes(ctx["row"].encode("utf-8")),
                         "source": ctx["source"]}
    free = disk_free_gb() if disk_free_gb else shutil.disk_usage(
        Path(out).parent if Path(out).parent.exists() else repo).free / 1e9
    if free < doc["config"]["min_free_disk_gb"]:
        raise Refusal(f"refusing a real G6 start: {free:.1f} GB disk free < {doc['config']['min_free_disk_gb']} GB")
    executor = executor if executor is not None else real_executor(repo)
    try:
        arts = (arts_fn or R4.artifacts)(executor=executor, plan_hashes=doc["plan_hashes"])
    except Exception as e:  # noqa: BLE001  (seq_tour interface missing, a model file unreadable, ...)
        raise Refusal(f"refusing a real G6 start: artifact SHA-256s cannot be computed: {type(e).__name__}: {e}") from e
    return {"commit": commit, "head": head, "env": env, "arts": arts, "executor": executor}


def main_real_start(a, doc: dict, info: dict, *, log=None, execute_kw: dict | None = None, **prep_kw) -> int:
    """Called by the patched ``g6_exec.main`` after ``load_g6_trials`` (``a``: its parsed arguments, with
    ``approval``). Raises Refusal (g6_exec.main prints it, exit 2)."""
    log = log or (lambda s: print(s, flush=True))
    ctx = prepare(Path(a.out), doc, getattr(a, "approval", None), **prep_kw)
    R4.pin_threads()
    t0 = time.perf_counter()
    try:
        n = GX.execute(Path(a.out), doc, info, ctx["commit"], ctx["env"], ctx["head"], executor=ctx["executor"],
                       arts=ctx["arts"], n_workers=getattr(a, "workers", None), stop_after=getattr(a, "stop_after", None),
                       stop_point=getattr(a, "stop_point", None) if getattr(a, "stop_after", None) else None, log=log,
                       **(execute_kw or {}))
    except Interrupted as e:
        log(f"INTERRUPTED after {time.perf_counter() - t0:.0f} s: {e}. Resume with the same command.")
        return GX.EXIT_INTERRUPTED
    except GX.CapReached as e:
        log(f"STOPPED at the compute cap: {e}")
        return GX.EXIT_CAP
    log(f"complete: {n} records written this start in {time.perf_counter() - t0:.0f} s")
    return GX.EXIT_OK


def rerun_real_start(a, *, log=None, execute_kw: dict | None = None, **prep_kw) -> int:
    """Called by the patched ``g6_rerun.main`` ``run`` (R10 re-run, step 2.7 of S1_PILOT_PLAN.md): the same gates
    S1-S6 as a start, then ``g6_rerun.run_rerun`` with the real adapter."""
    import g6_rerun as GR
    log = log or (lambda s: print(s, flush=True))
    reg = json.loads(Path(a.trials).read_text(encoding="utf-8"))
    sub_doc, _info = GX.load_g6_trials(GR.subset_document(reg, GR.select_subset(reg)), base=a.base)
    ctx = prepare(Path(a.rerun_out), sub_doc, getattr(a, "approval", None), **prep_kw)
    R4.pin_threads()
    try:
        r = GR.run_rerun(a.out, reg, a.rerun_out, executor=ctx["executor"], base=a.base, env=ctx["env"],
                         head=ctx["head"], arts=ctx["arts"], log=log, **(execute_kw or {}))
    except Interrupted as e:
        log(f"INTERRUPTED: {e}. Resume with the same command.")
        return GX.EXIT_INTERRUPTED
    except GX.CapReached as e:
        log(f"STOPPED at the compute cap: {e}")
        return GX.EXIT_CAP
    log(f"R10 re-run complete: {r['written']} records, selection {r['selection']}")
    return GX.EXIT_OK


if __name__ == "__main__":
    sys.exit("real_start.py is called by the patched g6_exec.py / g6_rerun.py, not directly")
