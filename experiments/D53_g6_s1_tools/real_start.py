"""D53 T-1 / T-2: the real start path of the G6 runner (UNSCORED; DRAFT PROPOSAL; NOT IN FORCE; NEVER RUN FOR REAL).

``g6_exec.py`` (D49) refuses a real start twice: ``REAL_EXECUTION_ENABLED = False``, then "real execution path not
wired in D49". Patch ``patches/0001_g6_exec_wire_real_start.patch`` replaces the second refusal by
``real_start.main_real_start(a, doc, info)`` (and ``0003`` does the same for the R10 re-run, ``rerun_real_start``).
The first refusal stays: setting ``REAL_EXECUTION_ENABLED = True`` is a separate one-line change that needs the
user's approval (``S1_PILOT_PLAN.md`` gate; ``REAL_EXECUTOR_INTEGRATION.md`` §6 step 4).

A real start (first or resume) is refused (``Refusal``, exit 2, nothing written) unless ALL hold, in this order:
  S1 ``g6_exec.REAL_EXECUTION_ENABLED`` is True (checked again here);
  S2 ``--approval P-NNN`` names a row of the COMMITTED ``HEAD:docs/DECISION_LOG.md`` (never the working copy, review
     D53-M1) that mentions G6, says "approved" without a negation ("not approved", "withdrawn", "deferred", ...) and
     quotes the trial list's ``registered_list_sha256`` (``<list>_registration.json`` of T-4; review D53-H1: the
     approval opens runs of exactly that list). For the R10 re-run the row must quote the ORIGINAL list's hash;
  S3 the G4 freeze pin file ``G4_FREEZE_PIN.json`` exists (written by ``g4_freeze_pin.py record`` after G4 sign-off,
     G-33 a), ``rubiknetic.g6.g4_freeze.pin_problems`` is empty (the G4 frozen paths at HEAD are the freeze; P7 reads
     the same committed decision log) and ``import_dir_problems`` is empty for the adapter's import folder (no stray,
     ignored or changed importable file in ``experiments/D28_g4_planner``; review D53-L3); the executor does not
     accept pre-D42 fixture records (review D53-M2);
  S4 resume only: the run's manifest records the same pin, the same approval id, the same approval row SHA-256 (a row
     rewritten or withdrawn since the first start refuses the resume; review D53-L1) and the same list hash; a
     malformed manifest is a refusal (review D53-L2). R10 re-run: the ORIGINAL run's manifest must exist and record
     the same pin and the same list hash (review D53-M3);
  S5 G4's own location / disk checks (no OneDrive folder, rubiknetic from this checkout, free disk);
  S6 the artifact SHA-256s can be computed (G4 ``artifacts`` with the real adapter, in a spawned process);
  S7 the versions of Python, MuJoCo, NumPy and SciPy and the robot files that git does not see are those of the practice round that the G4 freeze
     names (``practice_round.py``; at every start, also a resume and a re-run);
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
import g6_integrity as GI  # noqa: E402
import practice_round as PRACTICE  # noqa: E402

from rubiknetic.g6 import g4_freeze as G4F  # noqa: E402
from rubiknetic.g6 import seq_tour_adapter as STA  # noqa: E402

R4 = GX.R4
Refusal, Interrupted = GX.Refusal, GX.Interrupted
PIN_FILE = C.HERE / "G4_FREEZE_PIN.json"             # absent until G4 sign-off (G-33 a); never written by a test here
ENV_PIN, ENV_APPROVAL = "g4_freeze", "g6_approval"


def pose_log_setting(doc: dict) -> bool:
    """Draft v3.1 (V3-2): the trial list says whether the piece poses are logged. A real start needs the entry; only a
    preparation (smoke) list may switch the log off, for the one run that shows the log changes nothing."""
    v = (doc.get("config") or {}).get("pose_log")
    if v is True or (v is False and doc.get("mode") == "smoke"):
        return v
    raise Refusal(f"refusing a real G6 start: config.pose_log is {v!r}; it must be true (false only in a smoke list)")


def rule_setting_problems(doc: dict) -> list[str]:
    """Draft v3.1 (V3-14): a real start needs the memory and restart rule."""
    v = (doc.get("config") or {}).get("interruption_rule")
    return [] if v == GX.IN.RULE else [f"config.interruption_rule is {v!r}; it must be {GX.IN.RULE!r}"]


def real_executor(repo: Path = C.REPO, pose_log: bool = True) -> STA.SeqTourG6Executor:
    return STA.SeqTourG6Executor(Path(repo) / STA.FROZEN_DIR_REL, runner_env=GX.SEED_GUARD_ENV,
                                 seeds_ok=GX.SEEDS_OK_COPY, pose_log=pose_log)


def _git_default(repo: Path):
    """git for ``repo`` (``d53_common.auto_git``: git.exe fallback for a Windows-created worktree, as
    ``g4_freeze_pin.py check``; review D53 §3 item 4). A tree neither can read gives the plain runner, which fails
    closed."""
    try:
        return C.auto_git(Path(repo))[0]
    except G4F.GitError:
        return G4F.git_runner(repo)


def gate_problems(*, enabled: bool, approval, texts, pin_path: Path, git, list_sha256: str,
                  executor=None) -> tuple[list[str], dict]:
    """S1-S3. ``list_sha256``: the registered-list SHA-256 the approval row must quote. Returns (problems, context
    {row, source, pin})."""
    probs, ctx = [], {}
    if not enabled:
        probs.append("REAL_EXECUTION_ENABLED = False (a real G6 start needs G4 sign-off, G-9 / G-33 decided, the S1 "
                     "compile and the user's approval; S1_PILOT_PLAN.md gate)")
    if not (isinstance(list_sha256, str) and len(list_sha256) == 64):
        probs.append(f"no registered-list SHA-256 for the approval to quote ({list_sha256!r})")
        list_sha256 = None
    p, row, src = C.approval_problems(texts, approval, must_quote=(list_sha256,) if list_sha256 else ())
    if list_sha256 and p and any("does not quote" in x for x in p):
        p = [x if "does not quote" not in x else
             f"{x} (the trial list's registered_list_sha256: the approval names the exact list; review D53-H1)"
             for x in p]
    probs += p
    ctx.update(row=row, source=src)
    if getattr(executor, "pre_d42_fixture", False):
        probs.append("the executor accepts records without the D42 fields (pre_d42_fixture: tests only; D53-M2)")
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
    pp = G4F.pin_problems(git, pin, log_text)
    probs += pp
    if not pp:
        probs += G4F.import_dir_problems(git, pin["commit"], STA.FROZEN_DIR_REL, pin["frozen_paths"])
    return probs, ctx


def _manifest_env(out: Path, *, required: bool, what: str) -> tuple[dict | None, list[str]]:
    """(environment of ``out``'s manifest, problems). Absent: (None, []) unless ``required``. Never raises (D53-L2)."""
    man = Path(out) / R4.MANIFEST
    if not man.exists():
        return None, ([f"{what}: no manifest {man}"] if required else [])
    try:
        body = json.loads(man.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return None, [f"{what}: the manifest does not parse ({type(e).__name__})"]
    if not isinstance(body, dict):
        return None, [f"{what}: the manifest is not a JSON object"]
    env = body.get("environment")
    if not isinstance(env, dict):
        return None, [f"{what}: the manifest's environment is not a JSON object"]
    if not isinstance(env.get(ENV_APPROVAL), dict):
        return None, [f"{what}: the manifest's environment.{ENV_APPROVAL} is not a record ({env.get(ENV_APPROVAL)!r})"]
    return env, []


def resume_gate_problems(out: Path, pin: dict, approval: str, row_sha256: str | None = None,
                         list_sha256: str | None = None) -> list[str]:
    """S4: a resume uses the pin, approval (id and row text) and list its first start recorded."""
    env, probs = _manifest_env(out, required=False, what="resume")
    if env is None:
        return probs
    probs = G4F.resume_problems(env.get(ENV_PIN), pin)
    ap = env[ENV_APPROVAL]
    if ap.get("id") != approval:
        probs.append(f"approval {approval} differs from the first start's {ap.get('id')}")
    elif row_sha256 is not None and ap.get("row_sha256") != row_sha256:
        probs.append(f"approval row {approval} changed since the first start (row SHA-256 {row_sha256[:12]} != "
                     f"recorded {str(ap.get('row_sha256'))[:12]}): rewritten or withdrawn (review D53-L1)")
    if list_sha256 is not None and ap.get("registered_list_sha256") != list_sha256:
        probs.append(f"the first start recorded another registered list ({ap.get('registered_list_sha256')!r})")
    return probs


def original_run_problems(out: Path, pin: dict, list_sha256: str) -> list[str]:
    """R10 re-run (review D53-M3): the original run ``out`` was started through this gate under the same G4 freeze pin
    and for the same registered list."""
    env, probs = _manifest_env(out, required=True, what="the original run")
    if env is None:
        return probs
    if env.get(ENV_PIN) != G4F.manifest_entry(pin):
        probs.append(f"the original run was made under another G4 freeze pin ({env.get(ENV_PIN)!r} != "
                     f"{G4F.manifest_entry(pin)!r}); a re-run must use the run's freeze")
    if env[ENV_APPROVAL].get("registered_list_sha256") != list_sha256:
        probs.append(f"the original run's approval was for another registered list "
                     f"({env[ENV_APPROVAL].get('registered_list_sha256')!r} != {list_sha256})")
    return probs


def prepare(out: Path, doc: dict, approval: str, *, repo: Path = C.REPO, enabled: bool | None = None,
            pin_path: Path | None = None, git=None, texts=None, executor=None, env_fn=None, arts_fn=None,
            disk_free_gb=None, location: bool = True, approved_list_sha256: str | None = None,
            original_run: Path | None = None) -> dict:
    """S1-S7. Returns {commit, head, env, arts, executor}; raises Refusal. ``approved_list_sha256``: the list hash the
    approval must quote (default: ``doc``'s own); ``original_run``: the R10 re-run's original run folder. Every other
    argument after ``approval`` is for tests (defaults: the real ones)."""
    enabled = GX.REAL_EXECUTION_ENABLED if enabled is None else enabled
    pin_path = PIN_FILE if pin_path is None else pin_path
    git = git if git is not None else _git_default(repo)
    texts = texts if texts is not None else C.decision_log_texts(repo, git)
    list_sha = approved_list_sha256 or GI.registered_list_sha256(doc)
    real = executor is None                         # tests hand in a fake; the rule settings are then theirs to test
    if real:
        executor = real_executor(repo, (doc.get("config") or {}).get("pose_log") is not False)
    probs, ctx = gate_problems(enabled=enabled, approval=approval, texts=texts, pin_path=pin_path, git=git,
                               list_sha256=list_sha, executor=executor)
    probs += camera_gate(doc, executor, texts)
    if probs:
        raise Refusal("refusing a real G6 start: " + "; ".join(probs))
    if real:                                        # draft v3.1: S3b, after the approval and freeze gates
        pose_log_setting(doc)
        if rule_setting_problems(doc):
            raise Refusal("refusing a real G6 start: " + "; ".join(rule_setting_problems(doc)))
    pin = ctx["pin"]
    row_sha = C.sha256_bytes(ctx["row"].encode("utf-8"))
    probs = resume_gate_problems(out, pin, approval, row_sha, list_sha)
    if original_run is not None:
        probs += original_run_problems(original_run, pin, list_sha)
    if location:
        probs += R4.location_problems({"repository": repo, "results folder": Path(out).parent})
    if probs:
        raise Refusal("refusing a real G6 start: " + "; ".join(probs))
    head = git("rev-parse", "HEAD").strip()
    commit = head + "+smoke" if doc["mode"] == "smoke" else head
    env = dict((env_fn or R4.environment)())
    env[ENV_PIN] = G4F.manifest_entry(pin)
    env[ENV_APPROVAL] = {"id": approval, "row_sha256": row_sha, "source": ctx["source"],
                         "registered_list_sha256": list_sha}
    free = disk_free_gb() if disk_free_gb else shutil.disk_usage(
        Path(out).parent if Path(out).parent.exists() else repo).free / 1e9
    if free < doc["config"]["min_free_disk_gb"]:
        raise Refusal(f"refusing a real G6 start: {free:.1f} GB disk free < {doc['config']['min_free_disk_gb']} GB")
    try:
        arts = (arts_fn or R4.artifacts)(executor=executor, plan_hashes=doc["plan_hashes"])
    except Exception as e:  # noqa: BLE001  (seq_tour interface missing, a model file unreadable, ...)
        raise Refusal(f"refusing a real G6 start: artifact SHA-256s cannot be computed: {type(e).__name__}: {e}") from e
    if (probs := PRACTICE.problems(git, pin["commit"], env, arts, doc["plan_hashes"])):
        raise Refusal("refusing a real G6 start: " + "; ".join(probs))
    return {"commit": commit, "head": head, "env": env, "arts": arts, "executor": executor}


def camera_gate(doc: dict, executor, texts) -> list[str]:
    """Camera lists only. No stand-in of G5 ever gets through a real start, whatever the mode; registered lists wait for the sign-off of G5."""
    CR = GX.CR
    if not CR.CS.is_camera(doc):
        return []
    fake = getattr(executor, "STAND_IN", False) or getattr(getattr(executor, "camera_side", None), "STAND_IN", False)
    p = CR.start_problems(doc, executor) + (["a stand-in of G5 is for tests only, never for a real start"] if fake else [])
    if doc.get("mode") == "scored" and not C.signed_off(texts, "G5"):
        p.append("G5 is not signed off: no row begins with '**G5 SIGNED OFF: PASS' and ends with the user's own yes")
    return p


def cli_execute_kw(a, execute_kw: dict | None) -> dict:
    """Keywords for ``g6_exec.execute``: the CLI's ``--attempt-registry`` (D49 F-4: the repository's registry whatever
    ``--base`` is; absent from a hand-made namespace = execute's own default) unless ``execute_kw`` names one."""
    kw = {}
    if getattr(a, "attempt_registry", None) is not None:
        kw["attempt_registry"] = Path(a.attempt_registry)
    return {**kw, **(execute_kw or {})}


def registry_gate(kw: dict, real: bool, doc: dict | None) -> dict:
    """Every real G6 start, first or resumed: the one registry of the repository, all its entries committed and pushed, and the list announced
    in it on this code (g6_go.py; comments and freeze switches do not count). ``doc`` None: a reproducibility re-run, whose original was announced."""
    if real:
        import g6_go
        reg = Path(kw.setdefault("attempt_registry", g6_go.registry_of_record()))
        probs = g6_go.not_of_record(reg) or (g6_go.announced_problems(doc, reg) if doc is not None else []) + g6_go.history_problems(
            reg, _git_default(C.REPO))
        if probs:
            raise Refusal("refusing a real G6 start: " + "; ".join(probs) + ". Ways out: experiments/D49_g6_offline/README.md, last table")
    return kw


def stage_s_gate(a, kw: dict, doc: dict, out) -> dict:
    """G-29: the checked verdict file of stage S (``--stage-s-verdict``) goes to ``execute`` for stage R and for its re-runs (review C2)."""
    if "stage_s_verdict" not in kw:
        v = GX.stage_s_from_file(getattr(a, "stage_s_verdict", None), doc, Path(kw.get("attempt_registry") or GI.registry_path(GX.REPO)), Path(out),
                                 kw.get("code"))
        if v is not None:
            kw["stage_s_verdict"] = v
    return kw


def main_real_start(a, doc: dict, info: dict, *, log=None, execute_kw: dict | None = None, **prep_kw) -> int:
    """Called by the patched ``g6_exec.main`` after ``load_g6_trials`` (``a``: its parsed arguments, with
    ``approval``). Raises Refusal (g6_exec.main prints it, exit 2)."""
    log = log or (lambda s: print(s, flush=True))
    ctx = prepare(Path(a.out), doc, getattr(a, "approval", None), **prep_kw)
    ekw = registry_gate(cli_execute_kw(a, execute_kw), prep_kw.get("executor") is None, doc)
    ekw = stage_s_gate(a, ekw, doc, a.out)
    R4.pin_threads()
    t0 = time.perf_counter()
    try:
        n = GX.execute(Path(a.out), doc, info, ctx["commit"], ctx["env"], ctx["head"], executor=ctx["executor"],
                       arts=ctx["arts"], n_workers=getattr(a, "workers", None), stop_after=getattr(a, "stop_after", None),
                       stop_point=getattr(a, "stop_point", None) if getattr(a, "stop_after", None) else None, log=log,
                       **ekw)
    except Interrupted as e:
        log(f"INTERRUPTED after {time.perf_counter() - t0:.0f} s: {e}. Resume with the same command.")
        return GX.EXIT_INTERRUPTED
    except GX.CapReached as e:
        log(str(e) if isinstance(e, GX.StageRStopped) else f"STOPPED at the compute cap: {e}")
        return GX.EXIT_CAP
    log(f"complete: {n} records written this start in {time.perf_counter() - t0:.0f} s")
    return GX.EXIT_OK


def rerun_real_start(a, *, log=None, execute_kw: dict | None = None, **prep_kw) -> int:
    """Called by the patched ``g6_rerun.main`` ``run`` (R10 re-run, step 2.7 of S1_PILOT_PLAN.md): the same gates
    S1-S7 as a start, with the approval quoting the ORIGINAL list's registered SHA-256 and the original run's
    manifest recording the same pin and list (review D53-M3), then ``g6_rerun.run_rerun`` with the real adapter."""
    import g6_rerun as GR
    log = log or (lambda s: print(s, flush=True))
    reg = json.loads(Path(a.trials).read_text(encoding="utf-8"))
    stopped = getattr(a, "original_stopped", None)    # G-24 (iv) b (P-215): the record-aware subset of record
    reg_p = Path(getattr(a, "attempt_registry", None) or GI.registry_path(GX.REPO))   # a recorded stop counts too
    sel = GR.select_for_rerun(reg, Path(a.out), require_ended=True, original_stopped=stopped or (
        GR.recorded_original_stop(reg_p, a.out) or {}).get("reason"))
    sub_doc, _info = GX.load_g6_trials(GR.subset_document(reg, sel), base=a.base)
    ctx = prepare(Path(a.rerun_out), sub_doc, getattr(a, "approval", None),
                  approved_list_sha256=GI.registered_list_sha256(reg), original_run=Path(a.out), **prep_kw)
    ekw = registry_gate(cli_execute_kw(a, execute_kw), prep_kw.get("executor") is None, None)
    ekw = stage_s_gate(a, ekw, sub_doc, a.rerun_out)
    R4.pin_threads()
    try:
        first = getattr(a, "first_rerun_out", None)       # P-204 (4)(b): the one allowed second re-run
        kw = dict(executor=ctx["executor"], base=a.base, env=ctx["env"], head=ctx["head"], arts=ctx["arts"], log=log, original_stopped=stopped, **ekw)
        r = GR.run_rerun(a.out, reg, a.rerun_out, **kw) if first is None else GR.run_reattempt(a.out, reg, first, a.rerun_out, a.cause, **kw)
    except Interrupted as e:
        how = "Resume with the same command." if getattr(a, "first_rerun_out", None) is None else (
            "Continue it with 'g6_rerun.py run' and the same --out, --rerun-out and --trials, not with 'reattempt': that would declare another try.")
        log(f"INTERRUPTED: {e}. {how}")
        return GX.EXIT_INTERRUPTED
    except GX.CapReached as e:
        log(f"STOPPED at the compute cap: {e}")
        return GX.EXIT_CAP
    log(f"R10 re-run complete: {r['written']} records, selection {r['selection']}")
    return GX.EXIT_OK


if __name__ == "__main__":
    sys.exit("real_start.py is called by the patched g6_exec.py / g6_rerun.py, not directly")
