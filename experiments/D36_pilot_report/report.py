"""D36: one-command analysis of the D10 pre-freeze pilot (P-183 D10, P-185 (1); UNSCORED; offline, records only).

Reads a G4 runner output folder (experiments/E9_scored_g4/run.py layout: <results>/MANIFEST.json, STARTS.txt,
LEDGER.txt, <exp>/<tid>.json, <tid>.trace.npz, <tid>.signals.npz, _interrupted/) and the pilot's start logs, or (for
testing on committed records) a folder of seq_tour command-line records (tour_<tag>.json, trace_<tag>.npz). Writes
results/<name>.json and results/<name>.md in THIS folder only (and, for a runner folder, the D31 ledger rerun as
results/<name>_d31_ledger.json). Never writes into the input folder; it is never opened for writing.

Existing code is CALLED, not reimplemented (all imported read-only; bytecode writing is disabled before any import):
  a  experiments/E9_scored_g4/verdict.py verdict() (integrity twice + criteria.aggregate; NOT run_and_keep, which
     writes beside the results folder), criteria.evaluate_record per record, handoff_pose.analyse_file (D8 per-handoff
     pose: JUDGED per P-186 (4) / P-187 N-R3-1 b / P-188 D-2 a / P-191; the pilot ran at e3fa63b, whose criteria.py
     still has JUDGE_HANDOFF_POSE = None, so its UNSCORED smoke verdict leaves D8 out and the D8 gate is read from the
     values)
     cross-checked against criteria.handoff_pose_changes;
  b  run.py read-only helpers (ledger_problems, ledger_hash_problems, foreign_files, orphan_arrays, plan_resume),
     integrity._lines / code_problems (with a read-only git: --no-optional-locks); each STARTS line's
     frozen_porcelain (P-188 D-4 a runners; "absent (older runner)" otherwise);
  c  runner record fields peak_rss_mb, wall_s, free_mem_gb_start, loadavg_start, load_retries (run.py run_job) and the
     P-185 (1) field sim_time_s; the scored min_free_mem_gb by the recorded rule (P-186 (2), P-188 MEM a: candidate
     a of docs/ROADMAP_DECISION_BRIEF_2026-12-10.md tier-1 #2; b and c superseded); min_free_disk_gb 5.0 (P-189);
  d  per-carry phase contact counts (robot_stand etc.) joined to the plan's carry edges as D33 precheck.py
     sim_carry_records does (that function needs the D28 compiler and a MuJoCo scene, so its 15-line join is repeated
     here; D33's static clearances and prior simulation tallies are read from its committed precheck.json); the rank-8
     carry's contacts are DISCLOSURE only (P-188 G-1 c excluded it before any pilot record);
  e  experiments/D32_carry_slip/carry_slip.py analyse_record (per carry), with a path adapter for the runner's file
     names; the static post-carry window vs the 0.10 mm pre-registered RCA trigger (P-187 N-R3-2 A); criteria's own
     carry_report() too when the loaded criteria.py has it (branch g4-prereview-fixes and later);
  f  experiments/D31_rl_qualification/ledger.py main(["--runner", ..., "--out", <this folder>/results/...]);
  g  SAFE_STOP / fault / failure labels and per-turn outcomes vs the cube_logic oracle (criteria.turn_entries,
     observed_cube, all_turns, expected_state, fault_signals).
Every section runs inside its own try/except: a partial folder (pilot still running) gives a report with the error
text of any section that could not run, never a crash. Pilot closure (P-188 O-2): status.run_state COMPLETE is the
closing condition; logs/PILOT_DONE alone is not (status.pilot_closure).

JSON compatibility: existing output keys are never renamed or removed (other tools read them); a key whose name
predates a decision (e.g. a_verdict_criteria.d8_summary_reported_only, e_carry_slip."rca_trigger_mm (D32 PROPOSAL, not
approved)") keeps its name and value, and the decision-labelled data is in the added keys (top-level "decisions").

Usage (WSL, repo root):
  python -B experiments/D36_pilot_report/report.py                      # the D10 pilot (default paths)
  python -B experiments/D36_pilot_report/report.py RESULTS_DIR [--logs DIR] [--trials FILE] [--name NAME]
         [--no-ledger] [--no-carry-slip]
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True                       # never write __pycache__ next to imported E9/D31/D32 code

import argparse  # noqa: E402
import contextlib  # noqa: E402
import importlib  # noqa: E402
import importlib.util  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RESULTS = HERE / "results"
EXP = REPO / "experiments"
D28 = EXP / "D28_g4_planner"
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

PILOT = EXP / "E9_scored_g4" / "pilot_d10"
PILOT_R2 = EXP / "E9_scored_g4" / "pilot_r2"
PILOT_DIRS = (PILOT, PILOT_R2)          # pilot folders: never written into (the source folder is refused as well)
DEFAULT_SOURCE = PILOT / "run" / "results"
D10_REPORT = HERE / "results" / "d10_pilot_final.json"   # D10's committed report (e522e44): its recorded verdict
D33_RESULTS = EXP / "D33_edge_precheck" / "results" / "precheck.json"
D32_RESULTS = EXP / "D32_carry_slip" / "results" / "carry_slip_2026-12-10.json"

# ---- constants with their sources (none is a criterion of this report; all are reported against) -------------------
HIGHLIGHT_EDGE = ("COAX-p97:n-x:y+y", "COAX-p97:n+y:y+z")   # D33 README: greedy rank 8, static arm-stand 1.2 mm
HIGHLIGHT_PLANNED = {"seq_528146": 2, "seq_528147": 1}       # D33 README: uses in the D10 pilot plans
SLIP_RCA_TRIGGER_MM = 0.10        # P-187 N-R3-2 A: pre-registered RCA trigger (D32 README §3 Option C value)
MEM_FLOOR_GB, MEM_FACTOR, MEM_STEP_GB = 2.0, 1.5, 0.5   # P-186 (2): max(2.0, 1.5 P) rounded up to 0.5 GB
MIN_FREE_DISK_GB_SCORED = 5.0     # P-189: the scored min_free_disk_gb (a start-time refusal threshold)

# The recorded decisions this report's labels follow (docs/DECISION_LOG.md). Labels only: none changes a computation.
DECISIONS = {
    "d8_handoff_pose": {
        "label": "JUDGED", "decided_by": "P-186 (4); P-187 N-R3-1 b; P-188 D-2 a; P-191",
        "rule": "per-handoff pose change <= 1 mm / 2 deg, judged in clean tours on every completed handoff; in TF1 on "
                "the non-faulted handoffs and on the faulted handoff after its successful retry (N-R3-1 b); in TF2-TF5 "
                "on the completed handoffs before the fault op (D-2 a, P-191)",
        "consequence": "a D10 NOT_CHECKABLE means a mechanical fix and a pilot rerun; a D10 FAIL goes back to the user "
                       "(P-186 (4))",
        "pilot_code": "the D10 pilot ran at e3fa63b, whose criteria.py has JUDGE_HANDOFF_POSE = None: its smoke verdict "
                      "(UNSCORED) does not include D8, so the D8 gate is read from the judged values here; the pilot "
                      "records are re-judged at the freeze commit (P-187 N-R3-6 a)"},
    "carry_rca_trigger": {
        "label": "pre-registered RCA trigger", "decided_by": "P-187 N-R3-2 A", "trigger_mm": SLIP_RCA_TRIGGER_MM,
        "rule": "post-carry static drift > 0.10 mm, reported per carry; a trip requires a trace RCA reported with the "
                "result before any G4 claim; the verdict is unchanged (carry displacement is reported only)"},
    "rank8_carry": {
        "label": "excluded; pilot contacts are disclosure only", "decided_by": "P-188 G-1 c",
        "rule": "the rank-8 carry (A COAX-p97:n-x:y+y -> n+y:y+z) is excluded from G4 by a 10 mm carry-only, no-hull "
                "stand-clearance gate in Compiler.carry (D35 7528df2), decided before any D10 record exists, whatever "
                "the pilot shows; the pilot's plans predate the gate, and its rank-8 stand contacts are reported and "
                "disclosed, not a decision input"},
    "pilot_closure": {
        "label": "closed only at run state COMPLETE", "decided_by": "P-188 O-2",
        "rule": "the D10 pilot counts as closed only when this report's status.run_state is COMPLETE (6 records, each "
                "with a ledger line); logs/PILOT_DONE alone does not mean 6/6; if INCOMPLETE the user chooses a manual "
                "resume or abandonment"},
    "min_free_mem_gb": {
        "label": "scored value = c_resources.memory_rule_candidates_gb.a", "decided_by": "P-186 (2); P-188 MEM a",
        "rule": "max(2.0, 1.5 P) rounded up to 0.5 GB, P = the pilot's largest per-tour peak RSS in GB "
                "(c_resources.peak_rss_mb_max / 1024), taken mechanically from this report; the value is recorded "
                "after the pilot; candidates b (1.5 P) and c (4.0 GB) of brief tier-1 #2 are superseded"},
    "min_free_disk_gb": {"label": "scored value 5.0 GB", "decided_by": "P-189", "value_gb": MIN_FREE_DISK_GB_SCORED},
}
WALL_MODEL_S = {"turn": 470.0, "other": 375.0}          # brief row 1: D28 wall model per turn / per handoff or reorient
PHASES_CARRY = ("C1_park", "C2_carry", "C3_unpark")

_MODS: dict = {}


def mod(name: str):
    """Read-only imports of the existing code (lazy; each section imports only what it needs)."""
    if name in _MODS:
        return _MODS[name]
    pkg = {"run": "experiments.E9_scored_g4.run", "integrity": "experiments.E9_scored_g4.integrity",
           "criteria": "experiments.E9_scored_g4.criteria", "verdict": "experiments.E9_scored_g4.verdict",
           "handoff_pose": "experiments.E9_scored_g4.handoff_pose"}
    files = {"carry_slip": EXP / "D32_carry_slip" / "carry_slip.py",
             "ledger": EXP / "D31_rl_qualification" / "ledger.py",
             "round2": HERE / "round2.py"}
    if name in pkg:
        m = importlib.import_module(pkg[name])
    else:
        spec = importlib.util.spec_from_file_location(f"d36_{name}", files[name])
        m = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = m
        spec.loader.exec_module(m)
    _MODS[name] = m
    return m


def _jd(o):
    if hasattr(o, "tolist"):
        return o.tolist()
    if isinstance(o, (set, tuple)):
        return list(o)
    if isinstance(o, Path):
        return str(o)
    return str(o)


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _norm(v) -> float | None:
    try:
        return math.sqrt(sum(float(x) ** 2 for x in v))
    except (TypeError, ValueError):
        return None


def _rel(p) -> str:
    try:
        return Path(p).resolve().relative_to(REPO).as_posix()
    except ValueError:
        return str(p)


def _read_json(p: Path):
    return json.loads(Path(p).read_text(encoding="utf-8"))


# =====================================================================================================================
# input discovery
# =====================================================================================================================
def discover(src: Path, logs: Path | None = None, trials: Path | None = None) -> dict:
    """{'kind': 'runner'|'cli', 'out', 'manifest', 'items', 'logs', 'trials_file', 'notes'}. Items: one per manifest
    trial (runner) or per tour_*.json (cli): key, rec_path, trace_path, record (None if absent / unreadable), trial."""
    src = Path(src).resolve()
    ctx: dict = {"source": str(src), "notes": [], "items": []}
    if (src / "results").is_dir() and not (src / "MANIFEST.json").exists() and not list(src.glob("tour_*.json")):
        src = src / "results"
    if not src.is_dir():
        raise FileNotFoundError(f"{src} is not a directory")
    if list(src.glob("tour_*.json")) and not (src / "MANIFEST.json").exists():
        ctx.update(kind="cli", out=src, manifest=None, logs=None, trials_file=None)
        for f in sorted(src.glob("tour_*.json")):
            if "summary" in f.name:
                continue
            tag = f.stem[len("tour_"):]
            it = {"key": ("cli", tag), "id": f"cli/{tag}", "rec_path": f, "trace_path": src / f"trace_{tag}.npz",
                  "trial": None, "ledgered": None}
            _load_item(it)
            ctx["items"].append(it)
        return ctx
    ctx.update(kind="runner", out=src)
    root = src.parent.parent
    ctx["logs"] = Path(logs).resolve() if logs else (root / "logs" if (root / "logs").is_dir() else None)
    ctx["trials_file"] = Path(trials).resolve() if trials else (root / "trials.json" if (root / "trials.json").is_file()
                                                                 else None)
    man = src / "MANIFEST.json"
    ctx["manifest"] = None
    if man.is_file():
        try:
            ctx["manifest"] = _read_json(man)
        except ValueError as e:
            ctx["notes"].append(f"MANIFEST.json does not parse ({e}); trial list taken from the trials file")
    else:
        ctx["notes"].append("no MANIFEST.json yet: the first start has not written it (or this is not a runner folder)")
    trials_list = (ctx["manifest"] or {}).get("trials")
    if trials_list is None and ctx["trials_file"]:
        trials_list = _read_json(ctx["trials_file"]).get("trials", [])
    ledger = {(x.get("exp"), x.get("tid")) for x in _lines(src / "LEDGER.txt")}
    for t in trials_list or []:
        k = (t["exp"], t["tid"])
        it = {"key": k, "id": f"{k[0]}/{k[1]}", "rec_path": src / k[0] / f"{k[1]}.json",
              "trace_path": src / k[0] / f"{k[1]}.trace.npz", "trial": t, "ledgered": k in ledger}
        _load_item(it)
        ctx["items"].append(it)
    return ctx


def _lines(p: Path) -> list[dict]:
    """JSON lines, tolerant of a line being written (integrity._lines semantics without the problem list)."""
    if not p.exists():
        return []
    out = []
    for x in p.read_text(encoding="utf-8").splitlines():
        if x.strip():
            try:
                o = json.loads(x)
                if isinstance(o, dict):
                    out.append(o)
            except ValueError:
                pass
    return out


def _load_item(it: dict) -> None:
    it["record"], it["record_error"] = None, None
    if it["rec_path"].is_file():
        try:
            it["record"] = _read_json(it["rec_path"])
        except (OSError, ValueError) as e:
            it["record_error"] = f"{type(e).__name__}: {e}"
    if it["trial"] is not None:
        it["draw_seed"], it["moves"] = it["trial"].get("draw_seed"), it["trial"].get("sequence")
    else:
        pm = (it["record"] or {}).get("plan_meta") or {}
        it["draw_seed"], it["moves"] = pm.get("seed"), (it["record"] or {}).get("moves")


def records(ctx: dict) -> list[dict]:
    return [it for it in ctx["items"] if isinstance(it.get("record"), dict)]


def _fault_id(rec) -> str | None:
    f = rec.get("fault") if isinstance(rec, dict) else None
    return f.get("id") if isinstance(f, dict) else None


def _trace_rows(p: Path):
    import numpy as np
    try:
        with np.load(p, allow_pickle=False) as z:
            return np.array(z["tr"]) if "tr" in z.files else None
    except (OSError, ValueError, KeyError):
        return None


# =====================================================================================================================
# a. verdict and criteria (per trial), D8 reported only
# =====================================================================================================================
def d8_judged(hp: dict, rec: dict) -> dict:
    """D8 as decided (P-186 (4); P-187 N-R3-1 b; P-188 D-2 a; P-191) from handoff_pose.analyse output: the handoffs its
    selection keeps (clean tours: every handoff; fault tours: the code's own selection, see 'selection_note'), minus
    handoffs not completed in the trace (close or settle phase missing: the tour stopped inside them), which are not
    judged. gate: FAIL if any judged handoff fails; NOT_CHECKABLE if any judged handoff (or the record) is not
    checkable; PASS if every judged handoff passes; NO_HANDOFF if none is judged."""
    hs = hp.get("handoffs") or []
    done = [h for h in hs if not any("handoff incomplete in the trace" in str(r) for r in h.get("reasons") or [])]
    st = [h.get("status") for h in done]
    errs = list(hp.get("errors") or [])
    gate = ("FAIL" if "FAIL" in st else "NOT_CHECKABLE" if ("NOT_CHECKABLE" in st or errs) else
            "PASS" if st else "NO_HANDOFF")
    fault = _fault_id(rec)
    note = ("clean tour: every completed handoff is judged" if fault is None else
            "TF1: the faulted handoff after its successful retry is judged too (P-187 N-R3-1 b); the loaded "
            "handoff_pose selection excludes it unless updated: re-judge at the freeze commit (P-187 N-R3-6 a)"
            if fault == "TF1" else
            f"{fault}: the completed handoffs before the fault op are judged (P-188 D-2 a, P-191)")
    return {"gate": gate, "n_judged": len(done), "n_not_completed": len(hs) - len(done),
            "counts": {s: st.count(s) for s in ("PASS", "FAIL", "NOT_CHECKABLE")},
            "record_errors": errs, "selection_rule_in_code": hp.get("clean_rule"), "selection_note": note,
            "failing": [h.get("k") for h in done if h.get("status") == "FAIL"],
            "not_checkable": [h.get("k") for h in done if h.get("status") == "NOT_CHECKABLE"]}


def _code_commit(ctx: dict) -> str | None:
    return (ctx.get("manifest") or {}).get("commit")


def pilot_info(ctx: dict) -> dict:
    """Label, trial count, seeds and holds from the run's manifest (else its trials file); is_d10 keeps every D10 text
    and key exactly as before (the D10 report is unchanged). A folder of command-line records counts as D10-style."""
    man = ctx.get("manifest") or {}
    trials = man.get("trials")
    src = "manifest"
    if trials is None and ctx.get("trials_file"):
        try:
            trials, src = _read_json(ctx["trials_file"]).get("trials", []), "trials file"
        except (OSError, ValueError):
            trials = None
    trials = trials or []
    labels = sorted({str(t.get("exp")) for t in trials})
    label = labels[0] if len(labels) == 1 else ("mixed: " + ",".join(labels) if labels else None)
    cfg = man.get("config") or {}
    return {"label": label, "labels": labels, "source": src if trials else None, "n_trials": len(trials),
            "seeds": [t.get("seed") for t in trials], "holds": [t.get("hold") for t in trials],
            "mode": man.get("mode"), "run_code_commit": man.get("commit"), "created": man.get("created"),
            "min_free_mem_gb": cfg.get("min_free_mem_gb"), "min_free_disk_gb": cfg.get("min_free_disk_gb"),
            "is_d10": ctx.get("kind") != "runner" or label in (None, "D10")}


def decisions_for(pilot: dict) -> dict:
    """DECISIONS as recorded for D10 (unchanged); for another pilot the D10-specific wording is generalised (labels
    only: the rules and their decision ids are the same)."""
    if pilot.get("is_d10"):
        return DECISIONS
    lab, n, code = pilot.get("label"), pilot.get("n_trials"), pilot.get("run_code_commit")
    dec = json.loads(json.dumps(DECISIONS))
    dec["d8_handoff_pose"]["consequence"] = ("NOT_CHECKABLE means a mechanical fix and a pilot rerun; FAIL goes back "
                                             "to the user (P-186 (4), stated for D10; INFERENCE for the pilot of "
                                             "record, candidate §9.2)")
    dec["d8_handoff_pose"]["pilot_code"] = (f"the {lab} pilot ran at {code}; whether its criteria.py judges D8 is "
                                            "shown in judge_handoff_pose_in_loaded_criteria (the loaded criteria.py)")
    dec["pilot_closure"]["rule"] = (f"the {lab} pilot counts as closed only when this report's status.run_state is "
                                    f"COMPLETE ({n} records, each with a ledger line); logs/PILOT_DONE alone does not "
                                    f"mean {n}/{n}; if INCOMPLETE the user chooses a manual resume or abandonment")
    dec["rank8_carry"]["rule"] = (dec["rank8_carry"]["rule"].replace("the pilot's plans predate the gate",
                                                                     f"the {lab} plans were compiled with the gate"))
    return dec


def section_a(ctx: dict) -> dict:
    C, HP = mod("criteria"), mod("handoff_pose")
    out: dict = {"judge_handoff_pose": C.JUDGE_HANDOFF_POSE, "unresolved_tbd": C.unresolved()}
    jh = C.JUDGE_HANDOFF_POSE
    dec = ctx.get("decisions") or DECISIONS
    out["d8_decision"] = {
        **dec["d8_handoff_pose"], "run_code_commit": _code_commit(ctx),
        "judge_handoff_pose_in_loaded_criteria": jh,
        "verdict_includes_d8": bool(jh),
        "how_to_read": ("the loaded criteria.py has JUDGE_HANDOFF_POSE = None (as at the pilot's commit e3fa63b): "
                        "verdict.verdict() below does not judge D8; the D8 gate is d8_judged_summary (values)"
                        if jh is None else "the loaded criteria.py judges D8 (JUDGE_HANDOFF_POSE = True): the "
                                           "verdict below includes it; d8_judged_summary is the same reading")}
    if ctx["kind"] == "runner" and ctx.get("manifest"):
        V = mod("verdict")
        mode = ctx["manifest"].get("mode", "smoke")
        # read-only git (--no-optional-locks): integrity's own _git runs a plain 'git status', which may rewrite the
        # index while the pilot runs from the same working tree
        res = V.verdict(ctx["out"], mode=mode, trials_file=ctx.get("trials_file"), git=lambda *a: _git_ro(*a))
        out["verdict"] = res
        out["verdict_note"] = ("verdict.verdict() (integrity run twice, then criteria.aggregate); nothing kept under "
                               "verdict_runs/ (run_and_keep not called). Smoke mode: never a G4 verdict.")
        if mode != "scored" and (ctx.get("pilot") or {}).get("is_d10", True):
            out["verdict_note"] += (f" UNSCORED smoke verdict of a run made at {_code_commit(ctx)} (P-183 D10 pilot "
                                    "code; criteria and verdict code may change before the freeze, P-187 N-R3-6 a).")
        elif mode != "scored":
            out["verdict_note"] += (f" UNSCORED smoke verdict of a run made at {_code_commit(ctx)} (pilot "
                                    f"{ctx['pilot'].get('label')}; judged here by the loaded verdict and criteria "
                                    "code; the pilot records are re-judged at the freeze commit, P-187 N-R3-6 a).")
        if not ctx.get("trials_file"):
            out["verdict_note"] += " No trials file found: integrity reports 'no registered trial list given'."
    else:
        out["verdict"] = None
        out["verdict_note"] = ("no runner manifest: the run-level verdict (integrity + aggregate) is not applicable; "
                               "per-record criteria below")
    per = []
    for it in ctx["items"]:
        rec = it.get("record")
        row = {"id": it["id"], "record": _rel(it["rec_path"]), "present": rec is not None,
               "ledgered": it.get("ledgered"), "record_error": it.get("record_error")}
        if rec is None:
            per.append(row)
            continue
        trace = _trace_rows(it["trace_path"]) if _fault_id(rec) == "TF5" else None
        kw = {}
        aim_file = REPO / "experiments" / "E9_scored_g4" / "aim_check.py"      # P-277: angles worked out again from the plan
        if aim_file.is_file() and (it.get("trial") or {}).get("plan"):
            import importlib.util
            spec = importlib.util.spec_from_file_location("g4_aim_check_report", aim_file)
            aim = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(aim)
            kw = {"aim_angles": aim.expected_of_file(REPO / it["trial"]["plan"]), "exp": it["trial"].get("exp")}
        ev = C.evaluate_record(rec, it.get("draw_seed"), it.get("moves"), trace, **kw)
        ids: dict = {}
        for f in ev["failures"]:
            m = re.match(r"^\[([^\]]+)\]", f)
            ids[m.group(1) if m else "?"] = ids.get(m.group(1) if m else "?", 0) + 1
        info = dict(ev["info"])
        row.update(kind=ev["kind"], pass_=ev["pass"], n_failures=len(ev["failures"]), failure_ids=ids,
                   failures=ev["failures"], info=info)
        # D8 (REPORTED ONLY): handoff_pose.py from the trace + pose field, cross-checked with criteria's computation
        try:
            hp = HP.analyse_file(it["rec_path"])
            crit = {h["k"]: h for h in C.handoff_pose_changes(rec)["handoffs"]}
            dt = [abs(h["translation_mm"] - crit[h["k"]]["translation_mm"]) for h in hp["handoffs"]
                  if h["k"] in crit and _num(h["translation_mm"]) and _num(crit[h["k"]]["translation_mm"])]
            dr = [abs(h["rotation_deg"] - crit[h["k"]]["rotation_deg"]) for h in hp["handoffs"]
                  if h["k"] in crit and _num(h["rotation_deg"]) and _num(crit[h["k"]]["rotation_deg"])]
            row["d8_reported_only"] = {
                "record_status": hp.get("record_status"), "counts": hp.get("counts"), "errors": hp.get("errors"),
                "clean_rule": hp.get("clean_rule"),
                "handoffs": [{k: h.get(k) for k in ("k", "receiver", "translation_mm", "rotation_deg", "status",
                                                    "translation_source")} for h in hp["handoffs"]],
                "max_translation_mm": max((h["translation_mm"] for h in hp["handoffs"] if _num(h["translation_mm"])),
                                          default=None),
                "max_rotation_deg": max((h["rotation_deg"] for h in hp["handoffs"] if _num(h["rotation_deg"])),
                                        default=None),
                "segments_max_translation_mm": max((s["translation_mm"] for s in hp.get("segments", [])),
                                                   default=None),
                "agreement_with_criteria": {"n_compared": len(dt), "max_abs_diff_translation_mm": max(dt, default=None),
                                            "max_abs_diff_rotation_deg": max(dr, default=None)},
                "key_name_note": "key name predates P-186 (4): D8 is JUDGED; see d8_judged"}
            row["d8_judged"] = d8_judged(hp, rec)
        except Exception as e:  # noqa: BLE001
            row["d8_reported_only"] = {"error": f"{type(e).__name__}: {e}"}
            row["d8_judged"] = {"gate": "NOT_CHECKABLE", "error": f"{type(e).__name__}: {e}"}
        per.append(row)
    out["per_trial"] = per
    d8 = [h for r in per for h in (r.get("d8_reported_only") or {}).get("handoffs", [])]
    out["d8_summary_reported_only"] = {
        "n_handoffs": len(d8), "statuses": {s: sum(h["status"] == s for h in d8) for s in ("PASS", "FAIL",
                                                                                          "NOT_CHECKABLE")},
        "max_translation_mm": max((h["translation_mm"] for h in d8 if _num(h["translation_mm"])), default=None),
        "max_rotation_deg": max((h["rotation_deg"] for h in d8 if _num(h["rotation_deg"])), default=None),
        "limits": {"translation_mm": C.HANDOFF_POSE_MAX_MM, "rotation_deg": C.HANDOFF_POSE_MAX_DEG},
        "key_name_note": "key name predates P-186 (4): D8 is JUDGED; the gate is d8_judged_summary"}
    js = [(r["id"], r["d8_judged"]) for r in per if isinstance(r.get("d8_judged"), dict)]
    gates = [j["gate"] for _, j in js]
    out["d8_judged_summary"] = {
        "label": "JUDGED (P-186 (4); P-187 N-R3-1 b; P-188 D-2 a; P-191)",
        "gate": ("NO_RECORDS" if not js else "FAIL" if "FAIL" in gates else
                 "NOT_CHECKABLE" if "NOT_CHECKABLE" in gates else
                 "PASS" if all(g in ("PASS", "NO_HANDOFF") for g in gates) and "PASS" in gates else "NO_HANDOFF"),
        "n_records": len(js), "n_handoffs_judged": sum(j.get("n_judged", 0) for _, j in js),
        "n_handoffs_not_completed": sum(j.get("n_not_completed", 0) for _, j in js),
        "per_record_gate": {i: j["gate"] for i, j in js},
        "consequence": dec["d8_handoff_pose"]["consequence"],
        "limits": {"translation_mm": C.HANDOFF_POSE_MAX_MM, "rotation_deg": C.HANDOFF_POSE_MAX_DEG},
        "partial": ctx.get("run_state", {}).get("state") == "INCOMPLETE"}
    return out


# =====================================================================================================================
# b. kill-and-resume behaviour
# =====================================================================================================================
RX_START = re.compile(r"^start (\d+): commit (\S+); (\d+) of (\d+) trials to run; orphans moved (\d+); ledger lines "
                      r"reconciled (\d+); workers stopped (\d+)$")
RX_RECORD = re.compile(r"^RECORD (\S+)/(\S+) void=(\S+) safe_stop=(.*) exception=(\S+)$")
RX_EXIT = re.compile(r"^start(\d+) exit (\d+)$")
# low-memory wait lines of the runner on branch g4-lowmem-wait (run.py wait_for_memory and execute; P-186 (3))
RX_MEMWAIT_POLL = re.compile(r"^MEMWAIT (\S+)/(\S+) poll (\d+): (\S+) free (unreadable|(-?[0-9.]+) GB), "
                             r"min_free_mem_gb (\S+) GB, waited (\d+) s of max (\d+) s -> "
                             r"(continue|interrupt|wait \S+ s)$")
RX_MEMWAIT_DEFER = re.compile(r"^MEMWAIT (\S+)/(\S+) deferred: (\S+) free memory below min_free_mem_gb (\S+) GB with "
                              r"(\d+) tour\(s\) in flight; checked again when one ends$")
NO_WAIT_DATA = "no wait data (runner before g4-lowmem-wait)"


def _float(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def parse_logs(logs: Path | None) -> dict:
    """The pilot's start*.log files (run.py prints + run_pilot.sh's 'startN exit X' line) and PILOT_DONE."""
    if logs is None or not Path(logs).is_dir():
        return {"logs_dir": None if logs is None else str(logs), "files": [], "note": "no logs directory"}
    files = []
    for f in sorted(Path(logs).glob("start*.log"), key=lambda p: int(re.sub(r"\D", "", p.stem) or 0)):
        txt = f.read_text(encoding="utf-8", errors="replace")
        d: dict = {"file": f.name, "start_lines": [], "records": [], "exit": None, "interrupted": [], "refused": [],
                   "complete": [], "tracebacks": txt.count("Traceback (most recent call last)"),
                   "warnings": sum("Warning" in x for x in txt.splitlines()), "n_lines": len(txt.splitlines()),
                   "memwait_polls": [], "memwait_deferred": [], "memwait_unparsed": [], "low_memory_interrupts": []}
        refusing = False
        for x in txt.splitlines():
            x = x.rstrip("\r")
            if x.startswith("MEMWAIT"):
                m, md = RX_MEMWAIT_POLL.match(x.strip()), RX_MEMWAIT_DEFER.match(x.strip())
                if m:
                    d["memwait_polls"].append({"key": f"{m[1]}/{m[2]}", "n": int(m[3]), "time": m[4],
                                               "free_gb": _float(m[6]), "threshold_gb": _float(m[7]),
                                               "waited_s": int(m[8]), "max_s": int(m[9]), "action": m[10]})
                elif md:
                    d["memwait_deferred"].append({"key": f"{md[1]}/{md[2]}", "time": md[3],
                                                  "threshold_gb": _float(md[4]), "in_flight": int(md[5])})
                else:                                       # format drift must be visible, not silently dropped
                    d["memwait_unparsed"].append(x[:300])
            if x.startswith("INTERRUPTED") and "low memory before tour" in x:
                d["low_memory_interrupts"].append(x)
            m = RX_START.match(x)
            if m:
                d["start_lines"].append({"k": int(m[1]), "commit": m[2], "todo": int(m[3]), "of": int(m[4]),
                                         "orphans_moved": int(m[5]), "reconciled": int(m[6]),
                                         "workers_stopped": int(m[7])})
            m = RX_RECORD.match(x)
            if m:
                d["records"].append({"key": f"{m[1]}/{m[2]}", "void": m[3], "safe_stop": m[4], "exception": m[5]})
            m = RX_EXIT.match(x.strip())
            if m:
                d["exit"] = int(m[2])
            if x.startswith("INTERRUPTED"):
                d["interrupted"].append(x)
            if x.startswith("REFUSED"):                     # run.py: 'REFUSED: <reason>' + indented reason lines
                refusing = True
                d["refused"].append(x)
            elif refusing and x.startswith("  "):
                d["refused"].append(x)
            else:
                refusing = False
            if x.startswith("complete:"):
                d["complete"].append(x)
        files.append(d)
    done = Path(logs) / "PILOT_DONE"
    return {"logs_dir": _rel(logs), "files": files, "pilot_done": done.exists(),
            "pilot_done_mtime_utc": (datetime.fromtimestamp(done.stat().st_mtime, timezone.utc).isoformat(
                timespec="seconds") if done.exists() else None)}


def _git_ro(*args: str) -> str:
    """Read-only git: --no-optional-locks so that status never refreshes (writes) the index."""
    cmd = ["git", "--no-optional-locks", "-c", "core.filemode=false", "-c", "safe.directory=*", "-C", str(REPO), *args]
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()


FROZEN_PORCELAIN_ABSENT = "absent (older runner)"


def frozen_porcelain_of(start: dict) -> dict:
    """A STARTS line's `frozen_porcelain` (runner P-188 D-4 a: `git status --porcelain -- FROZEN_PATHS` read at that
    start; [] clean, None not read) as {'frozen_porcelain': raw value or FROZEN_PORCELAIN_ABSENT, 'frozen_dirty_paths':
    list or None, 'frozen_tree': 'clean' | 'dirty' | 'not read (check_git off)' | FROZEN_PORCELAIN_ABSENT}."""
    if "frozen_porcelain" not in start:
        return {"frozen_porcelain": FROZEN_PORCELAIN_ABSENT, "frozen_dirty_paths": None,
                "frozen_tree": FROZEN_PORCELAIN_ABSENT}
    v = start["frozen_porcelain"]
    if v is None:
        return {"frozen_porcelain": None, "frozen_dirty_paths": None, "frozen_tree": "not read (check_git off)"}
    lines = [str(x) for x in (v if isinstance(v, list) else [v]) if str(x).strip()]
    return {"frozen_porcelain": v, "frozen_dirty_paths": lines, "frozen_tree": "dirty" if lines else "clean"}


def section_b(ctx: dict) -> dict:
    if ctx["kind"] != "runner":
        return {"applicable": False, "note": "not a runner folder: no starts, ledger or logs"}
    out_dir, man = ctx["out"], ctx.get("manifest")
    starts, ledger = _lines(out_dir / "STARTS.txt"), _lines(out_dir / "LEDGER.txt")
    logs = parse_logs(ctx.get("logs"))
    res: dict = {"applicable": True, "n_starts": len(starts), "logs": logs}
    res["starts"] = [{"k": s.get("k"), "time": s.get("time"), "head": s.get("head"),
                      "n_present": len(s.get("present") or []), "present": s.get("present"),
                      "orphans": s.get("orphans"), "reconciled": s.get("reconciled"),
                      "stopped_workers": s.get("stopped_workers"), "free_mem_gb": s.get("free_mem_gb"),
                      "loadavg": s.get("loadavg"), **frozen_porcelain_of(s)} for s in starts]
    try:                                       # the same reading by integrity.py, when it has the function (P-188 D-4)
        I = mod("integrity")
        res["starts_tree_notes"] = (I.starts_tree_notes(starts) if hasattr(I, "starts_tree_notes") else
                                    "absent (integrity.py before P-188 D-4 a)")
    except Exception as e:  # noqa: BLE001
        res["starts_tree_notes"] = f"error: {type(e).__name__}: {e}"
    res["ledger"] = [{"start": x.get("start"), "key": f"{x.get('exp')}/{x.get('tid')}", "reconciled": x.get("reconciled"),
                      "sha256": x.get("sha256")} for x in ledger]
    led = {(x.get("exp"), x.get("tid")): x for x in ledger}
    recs = {it["key"]: it for it in ctx["items"]}
    rec_lines = {}
    for f in logs.get("files", []):
        for r in f["records"]:
            rec_lines.setdefault(r["key"], []).append(f["file"])
    # interrupted trials: records reconciled at a later start (linked, killed before the ledger line), and the keys
    # of orphaned temporary / array files
    inter = []
    for s in starts:
        k = s.get("k")
        start_line = next((x for f in logs.get("files", []) for x in f["start_lines"] if x["k"] == k), None)
        for r in s.get("reconciled") or []:
            key = tuple(r.get("key", ()))
            it = recs.get(key)
            rec = (it or {}).get("record") or {}
            orph = [o for o in s.get("orphans") or [] if f"__{key[1]}." in o.get("moved_to", "")
                    or o.get("path", "").startswith(f"{key[0]}/.{key[1]}.")]
            inter.append({
                "key": f"{key[0]}/{key[1]}", "reconciled_at_start": k, "record_start_k": rec.get("start_k"),
                "written_by_earlier_start": isinstance(rec.get("start_k"), int) and rec["start_k"] < k,
                "ledger_line": {kk: (led.get(key) or {}).get(kk) for kk in ("start", "reconciled")},
                "ledger_sha_equals_reconciled_sha": (led.get(key) or {}).get("sha256") == r.get("sha256"),
                "in_present_list_of_resume": [key[0], key[1]] in (s.get("present") or []),
                "RECORD_log_lines": rec_lines.get(f"{key[0]}/{key[1]}", []),
                "re_run_on_resume": (f"{key[0]}/{key[1]}" in [x["key"] for f in logs.get("files", [])
                                                              if f["start_lines"] and f["start_lines"][0]["k"] == k
                                                              for x in f["records"]]),
                "resume_todo_line": start_line,
                "orphans_of_this_key": [{**o, "sha_equals_record": o.get("sha256") == r.get("sha256")} for o in orph]})
    res["interrupted_trials"] = inter
    res["orphans_moved_total"] = sum(len(s.get("orphans") or []) for s in starts)
    res["workers_stopped_total"] = sum(len(s.get("stopped_workers") or []) for s in starts)
    ip = out_dir / "_interrupted"
    res["interrupted_dir"] = sorted(p.name for p in ip.iterdir()) if ip.is_dir() else []
    # records without a ledger line now (in flight / awaiting reconciliation at the next resume)
    res["records_without_ledger_line"] = [it["id"] for it in ctx["items"] if it.get("record") is not None
                                          and not it.get("ledgered")]
    # the runner's own read-only checks, as a resume would run them now
    if man:
        R = mod("run")
        chk: dict = {}
        for name, fn in (("ledger_problems", lambda: R.ledger_problems(out_dir, man)),
                         ("ledger_hash_problems", lambda: R.ledger_hash_problems(out_dir)),
                         ("foreign_files", lambda: R.foreign_files(out_dir, starts, man)),
                         ("orphan_arrays", lambda: [_rel(p) for p in R.orphan_arrays(out_dir, man)]),
                         ("plan_resume_if_resumed_now", lambda: R.plan_resume(out_dir, man, len(starts) + 1))):
            try:
                chk[name] = fn()
            except Exception as e:  # noqa: BLE001
                chk[name] = f"error: {type(e).__name__}: {e}"
        res["runner_checks_now"] = chk
        # frozen-path check: the runner's resume check (resume_problems: git diff of the manifest's frozen paths
        # between the manifest commit and the start's HEAD) passed for every start k > 1 that is logged in
        # STARTS.txt (run.py execute() appends the start line only after every resume check passed)
        base = str(man.get("commit", "")).split("+")[0]
        fp = man.get("frozen_paths") or []
        fz: dict = {"manifest_commit": man.get("commit"), "n_frozen_paths": len(fp),
                    "runner_resume_check": ("passed at starts " + str([s.get("k") for s in starts if s.get("k", 1) > 1])
                                            if len(starts) > 1 else "no resume yet"),
                    "refusals_in_logs": [x for f in logs.get("files", []) for x in f["refused"]]}
        heads = sorted({s.get("head") for s in starts if s.get("head")})
        try:
            heads_now = _git_ro("rev-parse", "HEAD")
            fz["head_now"] = heads_now
            fz["diff_by_head"] = {h: _git_ro("diff", "--name-only", base, h, "--", *fp).splitlines()
                                  for h in sorted(set(heads) | {heads_now})}
            I = mod("integrity")
            fz["integrity_code_problems_now"] = I.code_problems(man, git=lambda *a: _git_ro(*a))
        except Exception as e:  # noqa: BLE001
            fz["git_error"] = f"{type(e).__name__}: {e}"
        res["frozen_paths"] = fz
    return res


# =====================================================================================================================
# c. resources
# =====================================================================================================================
def memory_rule(peak_rss_mb_max: float | None) -> dict:
    """Brief tier-1 #2 candidates; a is the decided rule (P-186 (2), P-188 MEM a): max(2.0, 1.5 P) rounded up to 0.5 GB,
    computed as max(2.0, ceil(1.5 P / 0.5) x 0.5); b) 1.5 P and c) fixed 4.0 GB are superseded. P = max peak_rss_mb /
    1024."""
    if not _num(peak_rss_mb_max):
        return {"P_gb": None, "a": None, "b": None, "c": 4.0}
    P = peak_rss_mb_max / 1024.0
    a = max(MEM_FLOOR_GB, math.ceil(round(MEM_FACTOR * P / MEM_STEP_GB, 9)) * MEM_STEP_GB)
    return {"P_gb": P, "a": a, "b": MEM_FACTOR * P, "c": 4.0,
            "rule_text": "a) max(2.0, 1.5 P) rounded up to 0.5 GB = the scored min_free_mem_gb (P-186 (2), P-188 MEM "
                         "a); b) 1.5 P and c) 4.0 GB: superseded candidates of brief tier-1 #2"}


def scored_memory(mr: dict, run_state: dict | None, n_peaks: int, n_trials: int) -> dict:
    """The scored min_free_mem_gb per the recorded rule (= memory_rule_candidates_gb.a) and the P-189 disk value."""
    complete = (run_state or {}).get("state") == "COMPLETE"
    return {"min_free_mem_gb": {
                "value_gb": mr.get("a"), "source_key": "c_resources.memory_rule_candidates_gb.a",
                "P_gb": mr.get("P_gb"), "P_source_key": "c_resources.peak_rss_mb_max",
                **{k: DECISIONS["min_free_mem_gb"][k] for k in ("label", "decided_by", "rule")},
                "n_records_with_peak_rss": n_peaks, "n_trials": n_trials,
                "status": ("run state COMPLETE: the value the recorded rule gives (recorded in the decision log after "
                           "the pilot, P-188 MEM a)" if complete else
                           f"run state {(run_state or {}).get('state', 'n/a')}: P from {n_peaks} of {n_trials} "
                           "records, not the value to record"),
                "superseded_candidates_gb": {"b": mr.get("b"), "c": mr.get("c")}},
            "min_free_disk_gb": {"value_gb": MIN_FREE_DISK_GB_SCORED,
                                 **{k: DECISIONS["min_free_disk_gb"][k] for k in ("label", "decided_by")},
                                 "note": "shown for reference; a start-time refusal threshold, not a criterion"}}


def _mem_wait_field(rec: dict):
    """'absent' (runner before g4-lowmem-wait), 'none' (new runner, no wait) or the record's mem_wait summary."""
    if "mem_wait" not in rec:
        return "absent"
    mw = rec["mem_wait"]
    if mw is None:
        return "none"
    if not isinstance(mw, dict):
        return {"malformed": repr(mw)[:200]}
    polls = mw.get("polls") if isinstance(mw.get("polls"), list) else []
    free = [p.get("free_gb") for p in polls if isinstance(p, dict) and _num(p.get("free_gb"))]
    return {"threshold_gb": mw.get("threshold_gb"), "waited_s": mw.get("waited_s"), "poll_s": mw.get("poll_s"),
            "max_s": mw.get("max_s"), "n_polls": len(polls), "min_free_gb": min(free, default=None),
            "first_poll": (polls[0] or {}).get("time") if polls and isinstance(polls[0], dict) else None,
            "last_poll": (polls[-1] or {}).get("time") if polls and isinstance(polls[-1], dict) else None}


def mem_wait_summary(items: list[dict], logs: dict) -> dict:
    """Low-memory waits before tours (runner branch g4-lowmem-wait, P-186 (3)) from both sources: the MEMWAIT log
    lines (one per reading; 'poll 1' opens a wait) and the record field mem_wait. Neither present: NO_WAIT_DATA."""
    files = logs.get("files", []) if isinstance(logs, dict) else []
    k_of_file = {f["file"]: (f["start_lines"][0]["k"] if f.get("start_lines") else None) for f in files}
    waits = []
    for f in files:
        cur: dict = {}
        for p in f.get("memwait_polls", []):
            if p["n"] == 1 or p["key"] not in cur:
                cur[p["key"]] = {"key": p["key"], "log": f["file"], "start_k": k_of_file.get(f["file"]), "polls": []}
                waits.append(cur[p["key"]])
            cur[p["key"]]["polls"].append(p)
    for w in waits:
        ps, last = w["polls"], w["polls"][-1]
        free = [p["free_gb"] for p in ps if _num(p["free_gb"])]
        w.update(n_polls=len(ps), first_time=ps[0]["time"], last_time=last["time"], waited_s=last["waited_s"],
                 max_s=last["max_s"], threshold_gb=last["threshold_gb"], min_free_gb=min(free, default=None),
                 n_unreadable=sum(p["free_gb"] is None for p in ps),
                 polls_numbered_1_to_n=[p["n"] for p in ps] == list(range(1, len(ps) + 1)),
                 outcome={"continue": "recovered", "interrupt": "interrupted (cap reached)"}.get(
                     last["action"], f"no outcome logged yet (last: {last['action']}): waiting now, or the start "
                                     "ended during the wait"))
    deferred = [{**x, "log": f["file"]} for f in files for x in f.get("memwait_deferred", [])]
    unparsed = [{"log": f["file"], "line": x} for f in files for x in f.get("memwait_unparsed", [])]
    lm_int = [{"log": f["file"], "line": x} for f in files for x in f.get("low_memory_interrupts", [])]
    recs = []
    for it in items:
        rec = it.get("record")
        if not isinstance(rec, dict):
            continue
        fld = _mem_wait_field(rec)
        row = {"id": it["id"], "start_k": rec.get("start_k"), "mem_wait": fld}
        if isinstance(fld, dict) and "waited_s" in fld:      # cross-check with the log's recovered wait
            cands = [w for w in waits if w["key"] == it["id"] and w["outcome"] == "recovered"]
            same = [w for w in cands if w["start_k"] is not None and w["start_k"] == rec.get("start_k")]
            w = (same or cands or [None])[-1]
            row["log_wait"] = None if w is None else {"log": w["log"], "n_polls": w["n_polls"],
                                                      "waited_s": w["waited_s"]}
            row["agrees_with_log"] = None if w is None else (
                w["n_polls"] == fld["n_polls"] and _num(fld["waited_s"]) and abs(w["waited_s"] - fld["waited_s"]) <= 1
                and w["threshold_gb"] == _float(fld["threshold_gb"]))
        recs.append(row)
    n_field = sum(r["mem_wait"] != "absent" for r in recs)
    has_logs = bool(waits or deferred or unparsed or lm_int)
    if not n_field and not has_logs:
        return {"available": False, "note": NO_WAIT_DATA + ("" if recs else "; no record yet either"),
                "n_records": len(recs)}
    rw = [r["mem_wait"] for r in recs if isinstance(r["mem_wait"], dict) and _num(r["mem_wait"].get("waited_s"))]
    probs = []
    for r in recs:
        if r["mem_wait"] in ("absent", "none") and any(
                w["key"] == r["id"] and w["start_k"] == r["start_k"] and w["outcome"] == "recovered" for w in waits):
            probs.append(f"{r['id']}: the log of start {r['start_k']} shows a recovered wait but the record's mem_wait "
                         f"is {r['mem_wait']}")
        if r.get("agrees_with_log") is False:
            probs.append(f"{r['id']}: record mem_wait {r['mem_wait']} differs from the log {r['log_wait']}")
        if r.get("agrees_with_log") is None and isinstance(r["mem_wait"], dict) and "waited_s" in r["mem_wait"]:
            probs.append(f"{r['id']}: record carries a wait but no recovered MEMWAIT wait for it is logged")
    if n_field and n_field < len(recs):
        probs.append(f"only {n_field} of {len(recs)} records carry the mem_wait field (runner versions mixed?)")
    probs += [f"MEMWAIT line not in the expected format ({u['log']}): {u['line']}" for u in unparsed]
    probs += [f"{w['key']} ({w['log']}): MEMWAIT poll numbers not 1..n" for w in waits
              if not w["polls_numbered_1_to_n"]]
    return {"available": True,
            "sources": {"records_with_field": n_field, "n_records": len(recs), "memwait_poll_lines":
                        sum(len(w["polls"]) for w in waits), "memwait_deferred_lines": len(deferred)},
            "totals": {"tours_waited_records": len(rw), "wait_s_total_records": sum(x["waited_s"] for x in rw),
                       "wait_s_max_records": max((x["waited_s"] for x in rw), default=None),
                       "waits_in_logs": len(waits),
                       "recovered": sum(w["outcome"] == "recovered" for w in waits),
                       "interrupted": sum(w["outcome"].startswith("interrupted") for w in waits),
                       "no_outcome_yet": sum(w["outcome"].startswith("no outcome") for w in waits),
                       "wait_s_total_logs": sum(w["waited_s"] for w in waits),
                       "min_free_gb_logged": min((w["min_free_gb"] for w in waits if _num(w["min_free_gb"])),
                                                 default=None),
                       "deferred_submissions": len(deferred), "low_memory_interrupt_lines": len(lm_int)},
            "waits_from_logs": [{k: v for k, v in w.items() if k != "polls"} for w in waits],
            "deferred": deferred, "low_memory_interrupts": lm_int, "per_record": recs, "problems": probs}


def _plan_for(it: dict) -> Path | None:
    rec, t = it.get("record") or {}, it.get("trial") or {}
    cands = []
    for p in (t.get("plan"), (rec.get("spec") or {}).get("plan")):
        if p:
            cands.append(REPO / p)
    p = rec.get("plan")
    if p:
        cands += [Path(p), D28 / p, REPO / p]
    return next((c for c in cands if c.is_file()), None)


def section_c(ctx: dict) -> dict:
    rows = []
    for it in ctx["items"]:
        rec = it.get("record")
        plan_p = _plan_for(it) if rec is not None or it.get("trial") else None
        model = None
        if plan_p:
            try:
                ops = [o.get("op") for o in _read_json(plan_p).get("ops", [])]
                model = sum(WALL_MODEL_S["turn"] if o == "turn" else WALL_MODEL_S["other"] for o in ops)
            except (OSError, ValueError):
                pass
        row = {"id": it["id"], "present": rec is not None, "wall_model_s (brief, all planned ops)": model}
        if rec is not None:
            w, s = rec.get("wall_s"), rec.get("sim_time_s")
            row.update(peak_rss_mb=rec.get("peak_rss_mb"), wall_s=w, sim_time_s=s,
                       rtf=(s / w) if _num(s) and _num(w) and w > 0 else None,
                       free_mem_gb_start=rec.get("free_mem_gb_start"), loadavg_start=rec.get("loadavg_start"),
                       load_retries=rec.get("load_retries"), start_k=rec.get("start_k"),
                       ops_completed=rec.get("ops_completed"), n_ops=len(rec.get("ops") or []),
                       mem_wait=_mem_wait_field(rec))
        rows.append(row)
    pk = [r["peak_rss_mb"] for r in rows if _num(r.get("peak_rss_mb"))]
    wl = [r["wall_s"] for r in rows if _num(r.get("wall_s"))]
    res = {"per_trial": rows, "peak_rss_mb_max": max(pk, default=None), "peak_rss_mb_all": pk,
           "wall_s_total": sum(wl) if wl else None, "wall_h_total": sum(wl) / 3600 if wl else None,
           "sim_time_s_total": sum(r["sim_time_s"] for r in rows if _num(r.get("sim_time_s"))) or None,
           "memory_rule_candidates_gb": memory_rule(max(pk, default=None)),
           "provisional_min_free_mem_gb": ((ctx.get("manifest") or {}).get("config") or {}).get("min_free_mem_gb"),
           "run_config_min_free_disk_gb": ((ctx.get("manifest") or {}).get("config") or {}).get("min_free_disk_gb"),
           "notes": ["peak_rss_mb is the worker's ru_maxrss (run.py run_job, one tour per spawned worker); the parent "
                     "runner's RSS is not recorded",
                     "wall_s is the runner's measurement around the tour call (run_job); sim_time_s is P-185 (1)'s "
                     "field",
                     "mem_wait: the parent's low-memory wait before the tour (runner branch g4-lowmem-wait); "
                     "'absent' = the record has no such field (older runner), 'none' = field present, no wait"]}
    res["scored_thresholds"] = scored_memory(res["memory_rule_candidates_gb"], ctx.get("run_state"), len(pk),
                                             len(ctx["items"]))
    if not (ctx.get("pilot") or {}).get("is_d10", True):
        res["scored_thresholds"]["min_free_mem_gb"].update({
            "recorded_value_gb (P-193)": 2.0,
            "round2_note": "P-193 recorded 2.0 GB from the D10 peak (six-move tours); whether this pilot's peak "
                           "re-derives it is open (candidate §9.2): value_gb is the P-186 (2) rule applied to this "
                           "pilot's records, not a decision"})
    try:
        res["mem_waits"] = mem_wait_summary(ctx["items"], parse_logs(ctx.get("logs")) if ctx["kind"] == "runner"
                                            else {})
    except Exception as e:  # noqa: BLE001
        res["mem_waits"] = {"error": f"{type(e).__name__}: {e}"}
    missing = [r for r in rows if not r["present"]]
    if missing and wl:
        mean_ratio = [r["wall_s"] / r["wall_model_s (brief, all planned ops)"] for r in rows
                      if _num(r.get("wall_s")) and _num(r.get("wall_model_s (brief, all planned ops)"))
                      and r.get("ops_completed") == r.get("n_ops")]
        rem_model = sum(r["wall_model_s (brief, all planned ops)"] or 0 for r in missing)
        res["remaining"] = {"trials_without_record": [r["id"] for r in missing],
                            "model_s": rem_model,
                            "model_scaled_by_observed_ratio_s": (rem_model * sum(mean_ratio) / len(mean_ratio)
                                                                 if mean_ratio else None),
                            "note": "INFERENCE: brief's D28 wall model, optionally scaled by actual/model of complete "
                                    "tours so far"}
    return res


# =====================================================================================================================
# d. stand contact per carry
# =====================================================================================================================
def plan_carries(plan: dict) -> list[dict]:
    """The plan's carry ops in order (as D33 sim_carry_records: zip(plan['steps'], plan['ops']), op == 'carry')."""
    out, k = [], 0
    for i, (st, op) in enumerate(zip(plan.get("steps") or [], plan.get("ops") or [])):
        if op.get("op") == "carry":
            k += 1
            e = [str(x) for x in (st.get("edge") or [])]
            out.append({"k": k, "op_index": i, "arm": e[1] if len(e) > 1 else None,
                        "from": e[2] if len(e) > 2 else None, "to": e[3] if len(e) > 3 else None,
                        "angle_deg": ((op.get("plan") or {}).get("chosen") or {}).get("angle_deg")})
    return out


def phase_name(base: str, k: int) -> str:
    return base if k == 1 else f"{base}#{k}"


def d33_reference() -> dict:
    """D33's static clearances per carry edge and its tally of earlier simulated carries (precheck.json)."""
    try:
        d = _read_json(D33_RESULTS)
    except (OSError, ValueError) as e:
        return {"error": f"{type(e).__name__}: {e}"}
    stat = {}
    for k, v in (d.get("compiled_carry_stand_by_edge") or {}).items():
        stat[k] = {"robot_stand_A_no_hull_min_mm": v["robot_stand_A_no_hull_min_m"] * 1e3,
                   "robot_stand_A_hull_min_mm": v["robot_stand_A_min_m"] * 1e3,
                   "cube_stand_min_mm": v["cube_stand_min_m"] * 1e3, "distinct_paths": v.get("distinct_paths")}
    sim: dict = {}
    for r in d.get("sim_carries") or []:
        e = r.get("edge") or []
        key = f"{e[1]} {e[2]} {e[3]}" if len(e) > 3 else str(e)
        s = sim.setdefault(key, {"n": 0, "n_robot_stand_contact": 0})
        s["n"] += 1
        s["n_robot_stand_contact"] += int(bool(r.get("robot_stand")))
    return {"source": _rel(D33_RESULTS), "static_by_edge": stat, "prior_sim_carries_by_edge": sim}


def section_d(ctx: dict) -> dict:
    C = mod("criteria")
    keys = C.CONTACT_KEYS
    ref = d33_reference()
    hl_key = f"A {HIGHLIGHT_EDGE[0]} {HIGHLIGHT_EDGE[1]}"
    rows, other = [], []
    for it in records(ctx):
        rec = it["record"]
        pp = _plan_for(it)
        if pp is None:
            rows.append({"id": it["id"], "error": "plan file not found"})
            continue
        P = rec.get("phases") or {}
        for c in plan_carries(_read_json(pp)):
            ek = f"{c['arm']} {c['from']} {c['to']}"
            row = {"id": it["id"], "plan": _rel(pp), **c, "edge_key": ek,
                   "highlight": (c["from"], c["to"]) == HIGHLIGHT_EDGE,
                   "executed": phase_name("C2_carry", c["k"]) in P, "phases": {}}
            for base in PHASES_CARRY:
                n = phase_name(base, c["k"])
                if n in P and isinstance(P[n], dict):
                    row["phases"][n] = {k: P[n].get(k) for k in keys}
            row["robot_stand_total"] = sum(v.get("robot_stand") or 0 for v in row["phases"].values())
            row["any_contact_total"] = sum(sum(x or 0 for x in v.values()) for v in row["phases"].values())
            st = (ref.get("static_by_edge") or {}).get(ek)
            row["d33_static"] = st
            rows.append(row)
        for n, p in P.items():                                     # any stand contact anywhere in the tour
            if isinstance(p, dict) and (p.get("robot_stand") or p.get("cube_stand")) \
                    and n.split("#")[0] not in PHASES_CARRY:
                other.append({"id": it["id"], "phase": n, "robot_stand": p.get("robot_stand"),
                              "cube_stand": p.get("cube_stand")})
    by_edge: dict = {}
    for r in rows:
        if "edge_key" not in r or not r["executed"]:
            continue
        b = by_edge.setdefault(r["edge_key"], {"n_executed": 0, "n_robot_stand_contact": 0, "n_any_contact": 0})
        b["n_executed"] += 1
        b["n_robot_stand_contact"] += int(r["robot_stand_total"] > 0)
        b["n_any_contact"] += int(r["any_contact_total"] > 0)
    hl = [r for r in rows if r.get("highlight")]
    pil = ctx.get("pilot") or {}
    if not pil.get("is_d10", True):
        res = {"carries": rows, "by_edge": by_edge, "stand_contact_outside_carries": other}
        planned = {}
        for it in ctx["items"]:
            pp = _plan_for(it)
            if pp:
                n = sum((c["from"], c["to"]) == HIGHLIGHT_EDGE and c["arm"] == "A" for c in plan_carries(_read_json(pp)))
                if n:
                    planned[pp.stem] = n
        res["highlight"] = {
            "edge": hl_key, "why": f"rank-8 carry, excluded from G4 by P-188 G-1 c (10 mm carry-only stand gate); the "
                                   f"{pil.get('label')} plans were compiled with the gate, so none is expected; any "
                                   "occurrence and its contacts are DISCLOSURE ONLY, not a decision input",
            "role": "disclosure only (P-188 G-1 c); not a decision input", "decision": ctx["decisions"]["rank8_carry"],
            "planned_uses_D33": planned,
            "planned_uses_note": f"counted from the {pil.get('label')} trial plans (key name kept for the fill helper)",
            "occurrences": [{k: r.get(k) for k in ("id", "k", "op_index", "executed", "robot_stand_total",
                                                   "any_contact_total", "phases")} for r in hl],
            "n_executed": sum(r["executed"] for r in hl),
            "n_robot_stand_contact": sum(r["executed"] and r["robot_stand_total"] > 0 for r in hl),
            "n_records_joined": len({r["id"] for r in rows if "edge_key" in r}),
            "d33_static": (ref.get("static_by_edge") or {}).get(hl_key),
            "d33_prior_sim": (ref.get("prior_sim_carries_by_edge") or {}).get(hl_key)}
        res["d33_reference"] = ref
        return res
    return {"carries": rows, "by_edge": by_edge, "stand_contact_outside_carries": other,
            "highlight": {"edge": hl_key, "why": "D33: static arm-stand clearance 1.2 mm (no hull), same as excluded "
                                                 "edge 6; 0/11 contacts in earlier runs; planned in seq_528146 x2 and "
                                                 "seq_528147 x1. Rank-8 carry: excluded from G4 by P-188 G-1 c (10 mm "
                                                 "carry-only stand gate, decided before any D10 record); the pilot's "
                                                 "contacts on it are DISCLOSURE ONLY, not a decision input",
                          "role": "disclosure only (P-188 G-1 c); not a decision input",
                          "decision": DECISIONS["rank8_carry"],
                          "planned_uses_D33": HIGHLIGHT_PLANNED,
                          "occurrences": [{k: r.get(k) for k in ("id", "k", "op_index", "executed", "robot_stand_total",
                                                                 "any_contact_total", "phases")} for r in hl],
                          "n_executed": sum(r["executed"] for r in hl),
                          "n_robot_stand_contact": sum(r["executed"] and r["robot_stand_total"] > 0 for r in hl),
                          "d33_static": (ref.get("static_by_edge") or {}).get(hl_key),
                          "d33_prior_sim": (ref.get("prior_sim_carries_by_edge") or {}).get(hl_key)},
            "d33_reference": ref}


# =====================================================================================================================
# e. carry slip (D32 carry_slip.analyse_record)
# =====================================================================================================================
class _TraceFolder:
    """carry_slip.analyse_record looks for folder / 'trace_<tag>.npz' (command-line naming) and folder / <plan>. For a
    runner record the trace is <tid>.trace.npz: this maps the trace name to it and passes every other name through."""

    def __init__(self, real: Path, trace: Path):
        self.real, self.trace = Path(real), Path(trace)

    def __truediv__(self, name):
        name = str(name)
        return self.trace if name.startswith("trace_") and name.endswith(".npz") else self.real / name


CARRY_REPORT_ABSENT = "absent (criteria.py before P-187 N-R3-2 A carry_report)"


def criteria_carry_report(items: list[dict], C, d32_rows: list[dict] | None = None) -> dict | str:
    """criteria.carry_report() per record (branch g4-prereview-fixes and later; reported only, P-187 N-R3-2 A), with
    its post-carry static drift beside D32's (section e rows) for the same carry. CARRY_REPORT_ABSENT if the loaded
    criteria.py has no carry_report (the D10 pilot's code)."""
    if not hasattr(C, "carry_report"):
        return CARRY_REPORT_ABSENT
    import numpy as np
    d32 = {(r["id"], r["carry"]): r.get("static_after_carry_mm") for r in d32_rows or []}
    rows, diffs = [], []
    for it in items:
        tr = names = None
        if it["trace_path"].is_file():
            with np.load(it["trace_path"], allow_pickle=False) as z:
                tr = np.array(z["tr"]) if "tr" in z.files else None
                names = [str(x) for x in z["phases"]] if "phases" in z.files else None
        cr = C.carry_report(it["record"], tr, names)
        del tr
        for c in cr.get("carries", []):
            v, w = c.get("post_carry_static_drift_mm"), d32.get((it["id"], c.get("carry")))
            if _num(v) and _num(w):
                diffs.append(abs(v - w))
            rows.append({"id": it["id"], "carry": c.get("carry"), "post_carry_static_drift_mm": v,
                         "window_s": c.get("post_window_s"), "window_ended_by": c.get("post_window_ended_by"),
                         "rca_required": c.get("rca_required"), "d31_mm": c.get("d31_mm"),
                         "d32_static_after_carry_mm": w})
        if cr.get("status") != "OK":
            rows.append({"id": it["id"], "status": cr.get("status"), "problems": cr.get("problems")})
    return {"rca_trigger_mm": getattr(C, "CARRY_RCA_TRIGGER_MM", None), "carries": rows,
            "n_rca_required": sum(r.get("rca_required") is True for r in rows),
            "max_abs_diff_vs_d32_static_mm": max(diffs, default=None), "n_compared_with_d32": len(diffs)}


def section_e(ctx: dict, enabled: bool = True) -> dict:
    if not enabled:
        return {"skipped": "--no-carry-slip"}
    CS = mod("carry_slip")
    xml = Path(CS.ROBOT_XML)
    if not xml.is_file():
        raise FileNotFoundError(f"{_rel(xml)} is absent: carry_slip.load_chain reads arm A's kinematic chain from this "
                                "robot MJCF (text only, no MuJoCo); third_party_cad/ is git-ignored, so it exists in "
                                "the main working tree only, not in a fresh worktree or clone (or use --no-carry-slip)")
    chain = CS.load_chain(xml)
    edges = {}
    for it in records(ctx):
        pp = _plan_for(it)
        if pp:
            edges[it["id"]] = {c["k"]: c for c in plan_carries(_read_json(pp))}
    rows, errors, segs = [], [], []
    for it in records(ctx):
        if not it["trace_path"].is_file():
            errors.append({"id": it["id"], "error": "no trace file"})
            continue
        folder = (_TraceFolder(it["rec_path"].parent, it["trace_path"]) if ctx["kind"] == "runner"
                  else it["rec_path"].parent)
        try:
            cr = CS.analyse_record(chain, folder, "D36", ctx["kind"], it["rec_path"])
        except Exception as e:  # noqa: BLE001
            errors.append({"id": it["id"], "error": f"{type(e).__name__}: {e}", "tb": traceback.format_exc()[-1500:]})
            continue
        seen = set()
        for r in cr:
            for s in r.pop("_segments", []):
                if (s["file"], s["start_t"]) not in seen:
                    seen.add((s["file"], s["start_t"]))
                    segs.append({"id": it["id"], **{k: s[k] for k in ("start_t", "end_t", "carries", "net_mm",
                                                                       "max_mm")}})
            r.pop("_series", None)
            e = edges.get(it["id"], {}).get(r["carry"], {})
            aft = r.get("after") or {}
            static = _norm(aft.get("before_B_touch_or_next_carry_vec_mm")) \
                if "before_B_touch_or_next_carry_vec_mm" in aft else None
            rows.append({"id": it["id"], "carry": r["carry"], "edge": f"{e.get('from')} -> {e.get('to')}",
                         "highlight": (e.get("from"), e.get("to")) == HIGHLIGHT_EDGE, "complete": r.get("complete"),
                         "pre_fault": r.get("pre_fault"), "d31_mm": r.get("d31_mm"), "end_mm": r.get("end_mm"),
                         "end_vec_mm": r.get("end_vec_mm"), "c1_drift_mm": r.get("c1_drift_mm"),
                         "static_after_carry_mm": static, "static_window_s": aft.get("window_s"),
                         "static_ended_by": aft.get("ended_by"),
                         "static_over_rca_trigger": (static > SLIP_RCA_TRIGGER_MM) if static is not None else None,
                         "rca_required": (static > SLIP_RCA_TRIGGER_MM) if static is not None else None,
                         "until_A_release_mm": _norm(aft["before_A_release_vec_mm"])
                         if "before_A_release_vec_mm" in aft else None,
                         "p185_rot_deg": (r.get("p185") or {}).get("rot_deg"),
                         "p185_trans_mm": (r.get("p185") or {}).get("trans_mm"),
                         "fk_lag_s": (r.get("fk_check") or {}).get("lag_s"),
                         "fk_pos_err_max_mm": (r.get("fk_check") or {}).get("pos_err_max_mm"),
                         "gravity_work_total_mm": (r.get("gravity_work_mm") or {}).get("total"),
                         "plan_source": r.get("plan_source")})
    ref = {}
    try:
        d = _read_json(D32_RESULTS)
        ref = {"source": _rel(D32_RESULTS), "limit_inputs": d.get("limit_inputs"),
               "static_after_carry_nonfault_mm": d["decomposition"]["all_complete_prefault"].get(
                   "after_carry_until_B_touch_mm_nonfault")}
    except (OSError, ValueError, KeyError) as e:
        ref = {"error": f"{type(e).__name__}: {e}"}
    st = [r["static_after_carry_mm"] for r in rows if _num(r["static_after_carry_mm"])]
    try:
        crit = criteria_carry_report(records(ctx), mod("criteria"), rows)
    except Exception as e:  # noqa: BLE001
        crit = {"error": f"{type(e).__name__}: {e}"}
    return {"carries": rows, "errors": errors, "holding_segments_with_carries": segs,
            "rca_trigger_mm (D32 PROPOSAL, not approved)": SLIP_RCA_TRIGGER_MM,
            "rca_trigger": {**DECISIONS["carry_rca_trigger"],
                            "key_name_note": "the key 'rca_trigger_mm (D32 PROPOSAL, not approved)' keeps its "
                                             "pre-P-187 name for compatibility; its value is this trigger"},
            "summary": {"n_carries": len(rows),                # None values (e.g. a carry cut by a fault) skipped
                        "d31_max_mm": max((r["d31_mm"] for r in rows if _num(r["d31_mm"])), default=None),
                        "end_max_mm": max((r["end_mm"] for r in rows if _num(r["end_mm"])), default=None),
                        "static_after_carry_max_mm": max(st, default=None),
                        "n_static_over_trigger": sum(x > SLIP_RCA_TRIGGER_MM for x in st),
                        "n_rca_required": sum(x > SLIP_RCA_TRIGGER_MM for x in st),
                        "rca_required_carries": [{"id": r["id"], "carry": r["carry"],
                                                  "static_after_carry_mm": r["static_after_carry_mm"]}
                                                 for r in rows if r["rca_required"]],
                        "n_static_not_computed": sum(r["static_after_carry_mm"] is None for r in rows),
                        "segment_max_mm": max((s["max_mm"] for s in segs if _num(s["max_mm"])), default=None)},
            "criteria_carry_report": crit,
            "d32_reference": ref,
            "note": "static_after_carry = |p_A| change from the end of the carry to the sample before B's fingertip "
                    "first exceeds 0.5 N or the next carry starts (D32 'after.before_B_touch_or_next_carry'); TF5 "
                    "records' carry before the fault is not comparable (D32 excludes fault records)"}


# =====================================================================================================================
# f. D31 ledger rerun
# =====================================================================================================================
def section_f(ctx: dict, name: str, enabled: bool = True, source: str | None = None) -> dict:
    if not enabled:
        return {"skipped": "--no-ledger"}
    if ctx["kind"] != "runner":
        return {"applicable": False, "note": "ledger.py --runner reads the runner layout only"}
    if source is None:                         # D10: "D10_pilot" as before; another pilot: "<label>_pilot"
        pil = ctx.get("pilot") or {}
        source = "D10_pilot" if pil.get("is_d10", True) else f"{pil.get('label')}_pilot"
    L = mod("ledger")
    outp = Path(ctx.get("out_dir") or RESULTS) / f"{name}_d31_ledger.json"
    _guard_output(outp, ctx["out"])
    buf = io.StringIO()
    t0 = time.perf_counter()
    with contextlib.redirect_stdout(buf):
        L.main(["--runner", str(ctx["out"]), "--runner-source", source, "--out", str(outp)])
    d = _read_json(outp)
    rows = [{k: r.get(k) for k in ("skill", "sub", "source", "scope", "n", "k", "k_inside", "k_undetermined",
                                   "rate", "wilson95", "r3_flag", "failures")} for r in d.get("rows", [])
            if source in str(r.get("source"))]
    seq = [r for r in d.get("sequence_rows", []) if source in str(r.get("source"))]
    warn = []
    unledgered = [it["id"] for it in ctx["items"] if it.get("record") is not None and not it.get("ledgered")]
    if unledgered and not (ctx["out"] / "LEDGER.txt").exists():
        warn.append(f"LEDGER.txt does not exist, so ledger.py read_runner reads every record (it filters by ledger "
                    f"line only when LEDGER.txt exists): unledgered records counted: {unledgered}")
    return {"output": _rel(outp), "runtime_s": time.perf_counter() - t0, "runners": d["meta"].get("runners"),
            "warnings": warn,
            "rows_with_source": rows, "sequence_rows_with_source": seq,
            "n_rows_all_sources": len(d.get("rows", [])), "stdout_tail": buf.getvalue()[-3000:]}


# =====================================================================================================================
# g. SAFE_STOP, fault labels, turn outcomes vs the cube_logic oracle
# =====================================================================================================================
def section_g(ctx: dict) -> dict:
    C = mod("criteria")
    out = []
    for it in records(ctx):
        rec = it["record"]
        clean = rec.get("fault") is None
        row = {"id": it["id"], "fault": rec.get("fault"), "safe_stop": rec.get("safe_stop"),
               "failure_reason": rec.get("failure_reason"), "void": rec.get("void"), "void_start": rec.get("void_start"),
               "harness_exception": (str(rec.get("harness_exception"))[:400] if rec.get("harness_exception") else None),
               "harness_error": (str(rec.get("harness_error"))[:400] if rec.get("harness_error") else None),
               "missed_detections": rec.get("missed_detections"), "state_label": rec.get("state_label"),
               "state_unchanged": rec.get("state_unchanged"), "state_valid_after": rec.get("state_valid_after"),
               "state_matches_expected": rec.get("state_matches_expected"), "retries": rec.get("retries"),
               "ops_completed": rec.get("ops_completed"), "n_ops": len(rec.get("ops") or []),
               "handoffs_completed": rec.get("handoffs_completed"), "stop_after": rec.get("stop_after"),
               "first_unsupported_t": rec.get("first_unsupported_t"),
               "unsupported_steps_total": rec.get("unsupported_steps_total")}
        fails = C.all_turns(rec, clean=clean)
        expected, chain_ok, turns = C.SOLVED, True, []
        for i, mv, tag, tl in C.turn_entries(rec):
            pm = tl.get("move") if isinstance(tl.get("move"), dict) else {}
            cm = C._norm_move(mv) if mv is not None else None
            if chain_ok and cm is not None:
                expected = expected.apply_all(C.parse(cm))
            else:
                chain_ok = False
            got, why = C.observed_cube(pm, "observed_state")
            r2 = tl.get("R2") if isinstance(tl.get("R2"), dict) else {}
            turns.append({"tag": tag, "op": i, "commanded": mv, "executed": pm.get("move"),
                          "observed_move": pm.get("observed_move"), "turn_error_deg": pm.get("turn_error_deg"),
                          "core_rot_deg": pm.get("core_rot_deg"), "core_slip_mm": pm.get("core_slip_mm"),
                          "jam_stop": pm.get("jam_stop"), "R2_fired": r2.get("fired"), "fault": tl.get("fault"),
                          "observed_state_eq_solved_plus_commanded_so_far":
                              (got == expected) if (got is not None and chain_ok) else None,
                          "observed_state_problem": why,
                          "criteria_5.2_failures": [f for f in fails if re.match(rf"^\[5\.2 [^\]]+\] {re.escape(tag)} ",
                                                                             f)]})
        row["turns"] = turns
        row["n_turns"], row["n_turns_state_match"] = len(turns), sum(
            t["observed_state_eq_solved_plus_commanded_so_far"] is True for t in turns)
        fin, why = C.observed_cube(rec, "final_observed_state")
        try:
            exp_full = C.expected_state(str(rec.get("moves")))
        except Exception:  # noqa: BLE001
            exp_full = None
        row["final_state"] = {"eq_full_sequence": (fin == exp_full) if fin is not None and exp_full is not None
                              else None,
                              "eq_executed_turns": (fin == expected) if fin is not None and chain_ok else None,
                              "problem": why}
        if not clean:
            try:
                sigs, notes = C.fault_signals(rec)
                row["fault_signals"] = [{"name": s.get("name") or s.get("id"), "status": s.get("status"),
                                         "checks": s.get("checks")} for s in sigs]
                row["fault_signal_notes"] = notes
            except Exception as e:  # noqa: BLE001
                row["fault_signals"] = f"error: {type(e).__name__}: {e}"
        out.append(row)
    return {"per_trial": out,
            "summary": {"n_records": len(out), "n_safe_stop": sum(bool(r["safe_stop"]) for r in out),
                        "n_fault_records": sum(r["fault"] is not None for r in out),
                        "n_harness_exception": sum(bool(r["harness_exception"] or r["harness_error"]) for r in out),
                        "n_void": sum(bool(r["void"]) for r in out),
                        "turns": sum(r["n_turns"] for r in out),
                        "turns_state_match": sum(r["n_turns_state_match"] for r in out)}}


# =====================================================================================================================
# h. round-2 tour summaries (a pilot other than D10; round2.py)
# =====================================================================================================================
def d10_reference(src: Path | None = None) -> dict:
    """D10's figures from its committed records (same functions as section h) and its recorded verdict and per-tour
    pass (results/d10_pilot_final.json, e522e44; not re-judged, P-193 (a))."""
    R2 = mod("round2")
    src = Path(src) if src else DEFAULT_SOURCE
    try:
        rep10 = _read_json(D10_REPORT)
    except (OSError, ValueError) as e:
        return {"error": f"D10 report {_rel(D10_REPORT)}: {type(e).__name__}: {e}"}
    if not (src / "MANIFEST.json").is_file():
        return {"error": f"no D10 manifest at {_rel(src)}"}
    c10 = discover(src)
    a10 = {r["id"]: r for r in (rep10.get("a_verdict_criteria") or {}).get("per_trial", [])}
    thr = ((c10.get("manifest") or {}).get("config") or {}).get("min_free_mem_gb")
    rows = [R2.tour_summary(it, R2.load_plan(_plan_for(it)), a10.get(it["id"]), thr) for it in records(c10)]
    v = (rep10.get("a_verdict_criteria") or {}).get("verdict") or {}
    return {"source": _rel(src), "report": _rel(D10_REPORT), "verdict": v.get("status"),
            "figures": R2.figures(rows), "tours": [r["id"] for r in rows]}


def section_h(ctx: dict, rep: dict, d10_src: Path | None = None) -> dict:
    """Per-tour summaries with the P-195/P-198 record fields, the P-199 counting rule, the kill-and-resume check and a
    side-by-side comparison with D10. Reads records, plans and sections a and b only."""
    R2 = mod("round2")
    pil = ctx["pilot"]
    a_rows = {r["id"]: r for r in (rep.get("a_verdict_criteria") or {}).get("per_trial", []) if isinstance(r, dict)}
    thr = pil.get("min_free_mem_gb")
    rows = [R2.tour_summary(it, R2.load_plan(_plan_for(it)), a_rows.get(it["id"]), thr) for it in records(ctx)]
    seeds = [s for s in pil.get("seeds") or [] if isinstance(s, int)]
    cnt = R2.counting(pil.get("label"), rows, seeds)
    ez_planned = {it["id"]: len(R2.plan_index(R2.load_plan(_plan_for(it)))["ez_ops"]) for it in ctx["items"]}
    man_lines = (rep.get("b_kill_resume") or {}).get("logs") or {}
    launch_log = Path(ctx["logs"]) / "HEAD_at_launch.txt" if ctx.get("logs") else None
    kr_expected = None                               # run_pilot.sh logs "kill_resume 1|0" at launch
    if launch_log is not None and launch_log.is_file():
        for x in launch_log.read_text(encoding="utf-8", errors="replace").splitlines():
            if x.startswith("kill_resume "):
                kr_expected = x.split()[1] == "1"
    try:
        d10 = d10_reference(d10_src)
    except Exception as e:  # noqa: BLE001
        d10 = {"error": f"{type(e).__name__}: {e}"}
    return {"label": "UNSCORED; per-tour facts from the records; per-op attribution and bounds are report definitions "
                     "(INFERENCE)",
            "partial": (ctx.get("run_state") or {}).get("state") != "COMPLETE",
            "pilot": pil, "counting": cnt,
            "e_z_planned_all_trials": {"total": sum(ez_planned.values()), "per_trial": ez_planned,
                                       "note": "static plan count (check_plans.py rule: b_receive whose A grasp is n+z)"},
            "tours": rows,
            "kill_resume_check": R2.kill_resume_check(rep.get("b_kill_resume"), ctx["items"], kr_expected),
            "kill_resume_launch_log": {"file": _rel(launch_log) if launch_log else None, "kill_resume": kr_expected,
                                       "logs_seen": [f.get("file") for f in man_lines.get("files", [])]},
            "comparison_d10": R2.comparison_with_d10(d10, cnt["all"], pil.get("label") or "pilot"),
            "fill_c2c_d42_fires": R2.c2c_d42_fill_text(rows)}


# =====================================================================================================================
# driver
# =====================================================================================================================
def _guard_output(path: Path, source: Path) -> None:
    """Outputs go under results/ (default) or another folder inside this D36 folder (--out-dir), never into the input
    folder or a pilot folder (pilot_d10/, pilot_r2/)."""
    p, s = Path(path).resolve(), Path(source).resolve()
    if not p.is_relative_to(RESULTS.resolve()) and not (p.is_relative_to(HERE.resolve()) and p.parent != HERE.resolve()):
        raise PermissionError(f"refusing to write {p}: outputs go under {RESULTS} (or a sub-folder of {HERE}) only")
    for forbidden in (s, *(d.resolve() for d in PILOT_DIRS)):
        if p.is_relative_to(forbidden):
            raise PermissionError(f"refusing to write {p}: inside the input folder {forbidden}")


def build_report(source: Path, *, logs: Path | None = None, trials: Path | None = None, name: str = "report",
                 ledger: bool = True, carry_slip: bool = True, out_dir: Path | None = None,
                 d10_reference: Path | None = None) -> dict:
    t0 = time.perf_counter()
    ctx = discover(source, logs, trials)
    ctx["out_dir"] = Path(out_dir) if out_dir else RESULTS
    ctx["pilot"] = pilot_info(ctx)
    ctx["decisions"] = decisions_for(ctx["pilot"])
    rep: dict = {"meta": {"tool": "experiments/D36_pilot_report/report.py", "unscored": True,
                          "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                          "source": _rel(ctx["out"]), "kind": ctx["kind"], "logs": _rel(ctx["logs"]) if ctx.get("logs")
                          else None, "trials_file": _rel(ctx["trials_file"]) if ctx.get("trials_file") else None,
                          "notes": ctx["notes"]}}
    rep["status"] = {"n_trials": len(ctx["items"]), "n_records": len(records(ctx)),
                     "n_ledgered": sum(bool(it.get("ledgered")) for it in ctx["items"]),
                     "trials_without_record": [it["id"] for it in ctx["items"] if it.get("record") is None]}
    rep["status"]["run_state"] = run_state(ctx, rep["status"])
    rep["status"]["pilot_closure"] = pilot_closure(rep["status"]["run_state"], ctx["decisions"])
    rep["meta"]["run_code_commit"] = _code_commit(ctx)
    rep["decisions"] = ctx["decisions"]
    if not ctx["pilot"]["is_d10"]:                  # a pilot other than D10: label and size from its manifest
        rep["pilot"] = ctx["pilot"]
    ctx["run_state"] = rep["status"]["run_state"]
    secs =(("a_verdict_criteria", lambda: section_a(ctx)), ("b_kill_resume", lambda: section_b(ctx)),
            ("c_resources", lambda: section_c(ctx)), ("d_stand_contact", lambda: section_d(ctx)),
            ("e_carry_slip", lambda: section_e(ctx, carry_slip)), ("f_d31_ledger", lambda: section_f(ctx, name, ledger)),
            ("g_labels_turns_oracle", lambda: section_g(ctx)))
    for key, fn in secs:
        ts = time.perf_counter()
        try:
            rep[key] = fn()
        except Exception as e:  # noqa: BLE001  (a partial folder must not crash the report)
            rep[key] = {"error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-3000:]}
        rep[key + "_runtime_s"] = round(time.perf_counter() - ts, 2)
    if not ctx["pilot"]["is_d10"]:                  # section h: round-2 tour summaries (not in the D10 report)
        ts = time.perf_counter()
        try:
            rep["h_round2"] = section_h(ctx, rep, d10_reference)
        except Exception as e:  # noqa: BLE001
            rep["h_round2"] = {"error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-3000:]}
        rep["h_round2_runtime_s"] = round(time.perf_counter() - ts, 2)
    rep["meta"]["runtime_s"] = round(time.perf_counter() - t0, 2)
    rep["meta"]["peak_rss_mb"] = _peak_rss_mb()
    return rep


def run_state(ctx: dict, st: dict) -> dict:
    """COMPLETE only when every manifest trial has a record and a ledger line; otherwise INCOMPLETE, with the reason
    (pilot still running, or ended / interrupted with trials missing). A records folder: not applicable."""
    if ctx["kind"] != "runner":
        return {"state": "n/a", "why": "a folder of command-line records, not a runner run"}
    if not ctx.get("manifest"):
        return {"state": "INCOMPLETE", "why": "no MANIFEST.json yet (or it does not parse)"}
    n, nr, nl = st["n_trials"], st["n_records"], st["n_ledgered"]
    logs = ctx.get("logs")
    done = bool(logs) and (Path(logs) / "PILOT_DONE").exists()
    if n and nr == n and nl == n:
        return {"state": "COMPLETE", "why": f"{nr} of {n} records, all ledgered; PILOT_DONE "
                                            f"{'present' if done else 'absent'}"}
    why = f"{nr} of {n} records, {nl} ledgered; PILOT_DONE {'present' if done else 'absent'}"
    why += ("; the run ended with trials or ledger lines missing (see b)" if done
            else "; the pilot may still be running: numbers below are partial")
    return {"state": "INCOMPLETE", "why": why, "pilot_done": done}


def pilot_closure(rs: dict, decisions: dict | None = None) -> dict:
    """P-188 O-2: the pilot is closed only when run_state is COMPLETE; PILOT_DONE alone does not close it."""
    st = rs.get("state")
    if st == "n/a":
        return {"closed": None, "why": "not a runner run", "decided_by": "P-188 O-2"}
    closed = st == "COMPLETE"
    why = ("run state COMPLETE (every trial has a record and a ledger line)" if closed else
           "run state INCOMPLETE" + ("; logs/PILOT_DONE is present, but PILOT_DONE alone does not close the pilot: the "
                                     "user chooses a manual resume or abandonment" if rs.get("pilot_done") else
                                     "; the pilot may still be running"))
    return {"closed": closed, "why": why, "decided_by": "P-188 O-2",
            "rule": (decisions or DECISIONS)["pilot_closure"]["rule"]}


def _peak_rss_mb():
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    except (ImportError, OSError):
        return None


# ---- markdown -------------------------------------------------------------------------------------------------------
def _f(x, nd=3):
    if x is None:
        return "-"
    if isinstance(x, bool):
        return str(x)
    if isinstance(x, float):
        return f"{x:.{nd}f}"
    return str(x)


def _err(sec) -> list[str]:
    return [f"**Section error:** `{sec['error']}`", ""] if isinstance(sec, dict) and "error" in sec else []


def _md_a(rep: dict) -> list[str]:
    L: list[str] = []
    a = rep.get("a_verdict_criteria", {})
    L += ["", "## a. Verdict and per-trial criteria (verdict.py / criteria.py)", ""] + _err(a)
    v = a.get("verdict")
    if v:
        L += [f"- verdict.verdict(): **{v.get('status')}** ({'UNSCORED smoke verdict' if v.get('mode') != 'scored' else 'scored'}"
              f", run code {str(rep['meta'].get('run_code_commit'))[:12]}; final {v.get('final')}; "
              f"{v.get('final_note', '')}); integrity: {v['integrity']['status'] or 'holds'}; starts {v.get('n_starts')}"]
        L += [f"  - integrity problem: {p}" for p in v["integrity"].get("problems", [])[:15] if isinstance(p, str)]
        L += [f"  - problem: {p}" for p in v.get("problems", [])[:10] if isinstance(p, str)]
        if "per_turn_max (G4-1)" in v:
            L += [f"- per-turn maxima (clean records): `{json.dumps(v['per_turn_max (G4-1)'], default=str)}`",
                  f"- throughput: `{json.dumps({k: x for k, x in v.get('throughput (G4-7, reported)', {}).items() if k != 'wall_s'}, default=str)}`"]
    dd = a.get("d8_decision") or {}
    code_txt = str(dd.get("pilot_code") if dd.get("judge_handoff_pose_in_loaded_criteria") is None
                   else dd.get("how_to_read"))
    L += [f"- {a.get('verdict_note', '')}", f"- TBD in criteria.py: {len(a.get('unresolved_tbd', []))} "
          f"(JUDGE_HANDOFF_POSE = {a.get('judge_handoff_pose')} in the loaded criteria code)",
          f"- D8 per-handoff pose: **JUDGED** ({dd.get('decided_by')}): {dd.get('rule')}. {code_txt[:1].upper()}"
          f"{code_txt[1:]}.", "",
          "| trial | present | ledgered | kind | pass (verdict code) | failures | failure ids | D8 max mm / deg | "
          "D8 statuses | D8 judged gate |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in a.get("per_trial", []):
        d8 = r.get("d8_reported_only") or {}
        dj = r.get("d8_judged") or {}
        L.append(f"| {r['id']} | {r['present']} | {r.get('ledgered')} | {r.get('kind', '-')} | {r.get('pass_', '-')} | "
                 f"{r.get('n_failures', '-')} | {json.dumps(r.get('failure_ids', {}))} | "
                 f"{_f(d8.get('max_translation_mm'))} / {_f(d8.get('max_rotation_deg'))} | {d8.get('counts', '-')} | "
                 f"{dj.get('gate', '-')} |")
    for r in a.get("per_trial", []):
        if r.get("failures"):
            L += ["", f"Failures {r['id']} (first 12 of {r['n_failures']}):"]
            L += [f"- {x[:300]}" for x in r["failures"][:12]]
    for r in a.get("per_trial", []):
        dj = r.get("d8_judged") or {}
        if dj.get("n_not_completed") or dj.get("record_errors") or dj.get("failing") or dj.get("not_checkable") \
                or (dj.get("selection_note") and not str(dj["selection_note"]).startswith("clean tour")):
            L.append(f"- D8 {r['id']}: {json.dumps({k: dj.get(k) for k in ('gate', 'n_judged', 'n_not_completed', 'failing', 'not_checkable', 'record_errors', 'selection_note')}, default=str)}")
    ds = a.get("d8_summary_reported_only")
    js = a.get("d8_judged_summary")
    if ds and js:
        L += ["", f"- **D8 gate (JUDGED, P-186 (4)): {js['gate']}** over {js['n_handoffs_judged']} judged handoffs in "
                  f"{js['n_records']} records (not completed, not judged: {js['n_handoffs_not_completed']}); max "
                  f"{_f(ds['max_translation_mm'])} mm / {_f(ds['max_rotation_deg'])} deg (limits {ds['limits']}); "
                  f"statuses {ds['statuses']}" + ("; PARTIAL (run INCOMPLETE)" if js.get("partial") else ""),
              f"- D8 consequence: {js['consequence']}"]
    return L


def _md_b(rep: dict) -> list[str]:
    L: list[str] = []
    b = rep.get("b_kill_resume", {})
    L += ["", "## b. Kill and resume", ""] + _err(b)
    if b.get("applicable"):
        L += [f"- starts: {b['n_starts']}; orphans moved {b['orphans_moved_total']}; workers stopped "
              f"{b['workers_stopped_total']}; _interrupted/: {b['interrupted_dir']}",
              "", "| k | time | head | present | orphans | reconciled | stopped workers | free GB | frozen paths at "
                  "start (P-188 D-4 a) |", "|---|---|---|---|---|---|---|---|---|"]
        for st in b["starts"]:
            fz_ = st.get("frozen_tree", "-")
            if fz_ == "dirty":
                fz_ = "dirty: " + "; ".join(st.get("frozen_dirty_paths") or [])
            L.append(f"| {st['k']} | {st['time']} | {str(st['head'])[:10]} | {st['n_present']} | "
                     f"{len(st['orphans'] or [])} | {[r.get('key') for r in st['reconciled'] or []]} | "
                     f"{len(st['stopped_workers'] or [])} | {_f(st['free_mem_gb'], 2)} | {fz_} |")
        tn = b.get("starts_tree_notes")
        L.append(f"- integrity.starts_tree_notes (report only, P-188 D-4 a): "
                 f"{tn if isinstance(tn, str) else ('; '.join(tn) if tn else 'none (every logged start clean)')}")
        for x in b["interrupted_trials"]:
            L += [f"- interrupted trial **{x['key']}**: record written at start {x['record_start_k']}, ledger line "
                  f"reconciled at start {x['reconciled_at_start']} ({x['ledger_line']}); SHA equal "
                  f"{x['ledger_sha_equals_reconciled_sha']}; in resume's present list {x['in_present_list_of_resume']}; "
                  f"re-run on resume **{x['re_run_on_resume']}** (RECORD log lines: {x['RECORD_log_lines']}); resume "
                  f"line {x['resume_todo_line']}; orphans {[(o.get('moved_to'), o.get('sha_equals_record')) for o in x['orphans_of_this_key']]}"]
        if not b["interrupted_trials"]:
            L.append("- no reconciled (interrupted) trial logged yet")
        L.append(f"- records without a ledger line now: {b['records_without_ledger_line'] or 'none'}")
        rc = b.get("runner_checks_now", {})
        for k, v in rc.items():
            L.append(f"- run.py {k}: `{json.dumps(v, default=str)[:400]}`")
        fz = b.get("frozen_paths", {})
        L += [f"- frozen paths: runner resume check {fz.get('runner_resume_check')}; refusals in logs "
              f"{fz.get('refusals_in_logs') or 'none'}; git diff manifest commit -> start heads / HEAD now: "
              f"{ {h[:10]: v for h, v in (fz.get('diff_by_head') or {}).items()} }; integrity.code_problems now: "
              f"{fz.get('integrity_code_problems_now')}" + (f"; git error {fz['git_error']}" if fz.get("git_error") else "")]
        lg = b.get("logs", {})
        for f in lg.get("files", []):
            L.append(f"- log {f['file']}: start lines {f['start_lines']}; RECORD {len(f['records'])}; exit {f['exit']}; "
                     f"INTERRUPTED {len(f['interrupted'])}; REFUSED {len(f['refused'])}; tracebacks {f['tracebacks']}; "
                     f"complete {f['complete']}")
        L.append(f"- PILOT_DONE: {lg.get('pilot_done')} ({lg.get('pilot_done_mtime_utc')}); PILOT_DONE alone does "
                 f"not close the pilot (P-188 O-2): see the run state at the top")
    else:
        L.append(f"- {b.get('note', '')}")
    return L


def _md_c(rep: dict) -> list[str]:
    L: list[str] = []
    c = rep.get("c_resources", {})
    L += ["", "## c. Resources", ""] + _err(c)
    if "per_trial" in c:
        L += ["| trial | peak RSS MB | wall s | sim s | RTF | wall model s | free GB at start | load start | start k | "
              "mem wait s |", "|---|---|---|---|---|---|---|---|---|---|"]
        for r in c["per_trial"]:
            la = r.get("loadavg_start")
            mw = r.get("mem_wait")
            mws = _f(mw.get("waited_s"), 0) if isinstance(mw, dict) else (mw or "-")
            L.append(f"| {r['id']} | {_f(r.get('peak_rss_mb'), 0)} | {_f(r.get('wall_s'), 0)} | "
                     f"{_f(r.get('sim_time_s'), 1)} | {_f(r.get('rtf'), 4)} | {_f(r.get('wall_model_s (brief, all planned ops)'), 0)} | "
                     f"{_f(r.get('free_mem_gb_start'), 2)} | {_f(la[0], 2) if isinstance(la, (list, tuple)) and la else '-'} | "
                     f"{r.get('start_k', '-')} | {mws} |")
        mr = c["memory_rule_candidates_gb"]
        sm = (c.get("scored_thresholds") or {}).get("min_free_mem_gb") or {}
        sd = (c.get("scored_thresholds") or {}).get("min_free_disk_gb") or {}
        L += ["", f"- max peak RSS {_f(c['peak_rss_mb_max'], 0)} MB (P = {_f(mr['P_gb'], 3)} GB); total wall "
                  f"{_f(c['wall_h_total'], 2)} h; this run's min_free_mem_gb {c['provisional_min_free_mem_gb']} "
                  f"(provisional), min_free_disk_gb {c.get('run_config_min_free_disk_gb')}",
              f"- **scored min_free_mem_gb (P-186 (2), P-188 MEM a): {_f(mr['a'], 1)} GB** = "
              f"`c_resources.memory_rule_candidates_gb.a`, max(2.0, 1.5 P) rounded up to 0.5 GB; {sm.get('status')}",
              f"- superseded candidates (brief tier-1 #2): b) 1.5 P = {_f(mr['b'], 2)} GB; c) {mr['c']} GB",
              f"- scored min_free_disk_gb (P-189): {sd.get('value_gb')} GB (reference)"]
        if c.get("remaining"):
            L.append(f"- remaining (INFERENCE): {json.dumps(c['remaining'], default=str)}")
    L += _md_mem_waits(c.get("mem_waits"))
    return L


def _md_mem_waits(w) -> list[str]:
    if not isinstance(w, dict):
        return []
    if "error" in w:
        return ["", f"- memory waits: error `{w['error']}`"]
    if not w.get("available"):
        return ["", f"- memory waits: {w.get('note')}"]
    t, src = w["totals"], w["sources"]
    L = ["", f"- memory waits (runner g4-lowmem-wait; sources: mem_wait field in {src['records_with_field']} of "
             f"{src['n_records']} records, {src['memwait_poll_lines']} MEMWAIT poll lines, "
             f"{src['memwait_deferred_lines']} deferred lines): records: {t['tours_waited_records']} tours waited, total "
             f"{_f(t['wait_s_total_records'], 0)} s, max {_f(t['wait_s_max_records'], 0)} s; logs: {t['waits_in_logs']} "
             f"waits (recovered {t['recovered']}, interrupted {t['interrupted']}, no outcome yet {t['no_outcome_yet']}), "
             f"total {t['wait_s_total_logs']} s, lowest free {_f(t['min_free_gb_logged'], 2)} GB; deferred submissions "
             f"{t['deferred_submissions']}; low-memory INTERRUPTED lines {t['low_memory_interrupt_lines']}"]
    if w["waits_from_logs"]:
        L += ["", "| trial | log | start k | polls | first | last | waited s | lowest free GB | threshold GB | outcome |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for x in w["waits_from_logs"]:
            L.append(f"| {x['key']} | {x['log']} | {x['start_k']} | {x['n_polls']} | {x['first_time']} | {x['last_time']} "
                     f"| {x['waited_s']} | {_f(x['min_free_gb'], 2)} | {x['threshold_gb']} | {x['outcome']} |")
    for r in w["per_record"]:
        if isinstance(r["mem_wait"], dict):
            L.append(f"- record {r['id']} mem_wait: {json.dumps(r['mem_wait'], default=str)}; agrees with log "
                     f"{r.get('agrees_with_log')}")
    L += [f"- deferred: {x['key']} at {x['time']} ({x['in_flight']} in flight; {x['log']})" for x in w["deferred"]]
    L += [f"- low-memory interrupt: {x['line'][:300]} ({x['log']})" for x in w["low_memory_interrupts"]]
    L += [f"- memory-wait PROBLEM: {p}" for p in w["problems"]]
    return L


def _md_d(rep: dict) -> list[str]:
    L: list[str] = []
    d = rep.get("d_stand_contact", {})
    L += ["", "## d. Stand contact per carry", ""] + _err(d)
    if "carries" in d:
        hl = d["highlight"]
        L += [f"- **rank-8 carry {hl['edge']} (DISCLOSURE ONLY, not a decision input: excluded from G4 by P-188 G-1 c, "
              f"a 10 mm carry-only stand gate decided before any D10 record)**: executed {hl['n_executed']}, with "
              f"robot_stand contact {hl['n_robot_stand_contact']}; D33 static {hl['d33_static']}; D33 prior sim "
              f"{hl['d33_prior_sim']}; planned uses (D33) {hl['planned_uses_D33']}"]
        for o in hl["occurrences"]:
            L.append(f"  - {o['id']} carry {o['k']} (op {o['op_index']}): executed {o['executed']}, robot_stand "
                     f"{o['robot_stand_total']}, any contact {o['any_contact_total']}")
        L += ["", "| trial | k | op | edge | executed | robot_stand | any contact | D33 static arm-stand (no hull) mm |",
              "|---|---|---|---|---|---|---|---|"]
        for r in d["carries"]:
            if "error" in r:
                L.append(f"| {r['id']} | error: {r['error']} |||||||")
                continue
            L.append(f"| {r['id']} | {r['k']} | {r['op_index']} | {r['from']} -> {r['to']}{' **(HL)**' if r['highlight'] else ''}"
                     f" | {r['executed']} | {r['robot_stand_total']} | {r['any_contact_total']} | "
                     f"{_f((r.get('d33_static') or {}).get('robot_stand_A_no_hull_min_mm'), 1)} |")
        L += ["", f"- by edge: `{json.dumps(d['by_edge'])}`",
              f"- stand contact outside carry phases: {d['stand_contact_outside_carries'] or 'none'}"]
    return L


def _md_e(rep: dict) -> list[str]:
    L: list[str] = []
    e = rep.get("e_carry_slip", {})
    L += ["", "## e. Carry slip (D32 carry_slip.analyse_record)", ""] + _err(e)
    if "carries" in e:
        sm = e["summary"]
        L += [f"- post-carry static drift: pre-registered RCA trigger > {SLIP_RCA_TRIGGER_MM} mm (P-187 N-R3-2 A; "
              f"reported per carry; a trip requires a trace RCA reported with the result before any G4 claim; the "
              f"verdict is unchanged): **RCA required for {sm.get('n_rca_required')} of {sm['n_carries']} carries**"
              + "".join(f"; **RCA REQUIRED** {x['id']} carry {x['carry']} ({_f(x['static_after_carry_mm'], 4)} mm)"
                        for x in sm.get("rca_required_carries", []))
              + (f"; static drift not computed for {sm['n_static_not_computed']}" if sm.get("n_static_not_computed")
                 else ""),
              f"- summary: `{json.dumps(sm)}`",
              f"- D32 reference: `{json.dumps(e.get('d32_reference'), default=str)[:400]}`", "",
              "| trial | carry | edge | complete | D31 metric mm | end mm | static after carry mm | RCA required "
              "(> 0.10 mm) | P-185 rot deg |", "|---|---|---|---|---|---|---|---|---|"]
        for r in e["carries"]:
            L.append(f"| {r['id']} | {r['carry']} | {r['edge']}{' **(rank 8, disclosure)**' if r['highlight'] else ''} | "
                     f"{r['complete']} | {_f(r['d31_mm'])} | {_f(r['end_mm'])} | {_f(r['static_after_carry_mm'], 4)} | "
                     f"{r['static_over_rca_trigger']} | {_f(r['p185_rot_deg'])} |")
        cc = e.get("criteria_carry_report")
        if isinstance(cc, dict) and "carries" in cc:
            L.append(f"- criteria.carry_report(): RCA required {cc['n_rca_required']}; trigger {cc['rca_trigger_mm']} "
                     f"mm; max |drift - D32 static| {_f(cc['max_abs_diff_vs_d32_static_mm'], 6)} mm over "
                     f"{cc['n_compared_with_d32']} carries")
        else:
            L.append(f"- criteria.carry_report(): {cc}")
        if e.get("errors"):
            L.append(f"- errors: {e['errors']}")
    elif "skipped" in e:
        L.append(f"- skipped ({e['skipped']})")
    return L


def _md_f(rep: dict) -> list[str]:
    L: list[str] = []
    f_ = rep.get("f_d31_ledger", {})
    L += ["", "## f. D31 RL ledger rerun", ""] + _err(f_)
    if "rows_with_source" in f_:
        L += [f"- output `{f_['output']}` ({f_['runtime_s']:.1f} s); runners {json.dumps(f_['runners'], default=str)[:300]}",
              "", "| skill | sub | source | scope | n | k | rate | Wilson 95 % | R-3 flag |", "|---|---|---|---|---|---|---|---|---|"]
        for r in f_["rows_with_source"]:
            w = r.get("wilson95") or [None, None]
            L.append(f"| {r['skill']} | {r['sub']} | {r['source']} | {r['scope']} | {r['n']} | {r['k']} | "
                     f"{_f(r['rate'])} | [{_f(w[0])}, {_f(w[1])}] | {r['r3_flag']} |")
        L.append(f"- sequence rows: {f_['sequence_rows_with_source']}")
        L += [f"- WARNING: {w}" for w in f_.get("warnings", [])]
    else:
        L.append(f"- {f_.get('note') or f_.get('skipped') or ''}")
    return L


def _md_g(rep: dict) -> list[str]:
    L: list[str] = []
    g = rep.get("g_labels_turns_oracle", {})
    L += ["", "## g. SAFE_STOP / fault labels and turn outcomes vs the cube_logic oracle", ""] + _err(g)
    if "per_trial" in g:
        L += [f"- summary: `{json.dumps(g['summary'])}`", "",
              "| trial | fault | safe_stop | failure_reason | void | exception | ops | turns state match | final = "
              "full seq / executed | state_matches_expected |", "|---|---|---|---|---|---|---|---|---|---|"]
        for r in g["per_trial"]:
            fs = r["final_state"]
            L.append(f"| {r['id']} | {r['fault']} | {r['safe_stop']} | {r['failure_reason']} | {r['void']} | "
                     f"{bool(r['harness_exception'] or r['harness_error'])} | {r['ops_completed']}/{r['n_ops']} | "
                     f"{r['n_turns_state_match']}/{r['n_turns']} | {fs['eq_full_sequence']} / {fs['eq_executed_turns']} | "
                     f"{r['state_matches_expected']} |")
        for r in g["per_trial"]:
            bad = [t for t in r["turns"] if t["criteria_5.2_failures"] or t["observed_state_eq_solved_plus_commanded_so_far"]
                   is not True]
            for t in bad:
                L.append(f"- {r['id']} turn {t['tag']} {t['commanded']}: state match "
                         f"{t['observed_state_eq_solved_plus_commanded_so_far']}; {t['criteria_5.2_failures'][:3]}")
            if isinstance(r.get("fault_signals"), list):
                L.append(f"- {r['id']} fault signals: {[(x['name'], x['status']) for x in r['fault_signals']]}")
    return L


def _md_h(rep: dict) -> list[str]:
    if "h_round2" not in rep:                       # the D10 report has no section h
        return []
    return mod("round2").render_md(rep["h_round2"], (rep.get("pilot") or {}).get("label") or "pilot")


_MD_SECTIONS = (("a. Verdict and per-trial criteria", _md_a), ("b. Kill and resume", _md_b), ("c. Resources", _md_c),
                ("d. Stand contact per carry", _md_d), ("e. Carry slip", _md_e), ("f. D31 RL ledger rerun", _md_f),
                ("g. SAFE_STOP / fault labels and turn outcomes vs the cube_logic oracle", _md_g),
                ("h. Round-2 tour summaries", _md_h))


def render_md(rep: dict) -> str:
    m, s = rep["meta"], rep["status"]
    L = [f"# D36 pilot report ({m['kind']}; UNSCORED)", "",
         f"- source: `{m['source']}`; logs: `{m['logs']}`; trials: `{m['trials_file']}`",
         f"- generated {m['generated_utc']}; runtime {m.get('runtime_s')} s; peak RSS {_f(m.get('peak_rss_mb'), 0)} MB",
         f"- trials {s['n_trials']}, records {s['n_records']}, ledgered {s['n_ledgered']}; without record: "
         f"{s['trials_without_record'] or 'none'}"]
    if s.get("run_state"):
        L.insert(2, f"**Run state: {s['run_state']['state']}** ({s['run_state']['why']})")
        L.insert(3, "")
        pc = s.get("pilot_closure") or {}
        if pc.get("closed") is not None:
            L.insert(3, f"**Pilot closure (P-188 O-2): {'CLOSED' if pc['closed'] else 'NOT CLOSED'}** ({pc['why']}; "
                        "closing condition: run state COMPLETE; PILOT_DONE alone is not)")
            L.insert(3, "")
    L += [f"- run code commit (manifest): {m.get('run_code_commit')}"] if m.get("run_code_commit") else []
    if rep.get("pilot"):
        p = rep["pilot"]
        L += [f"- pilot (from the {p.get('source')}): label **{p.get('label')}**, {p.get('n_trials')} trials, seeds "
              f"{p.get('seeds')}; fixed D10 wording is replaced by this label (section h holds the round-2 summaries)"]
        if s.get("run_state", {}).get("state") != "COMPLETE":
            L += ["- **PARTIAL report (run state not COMPLETE): every number below is in-flight data, not a pilot "
                  "result, and is not judged.**"]
    L += [f"- note: {n}" for n in m.get("notes", [])]
    dec = rep.get("decisions") or {}
    if dec:
        L += ["", "Labels follow the recorded decisions (docs/DECISION_LOG.md): "
              + "; ".join(f"{k} = {v.get('label')} ({v.get('decided_by')})" for k, v in dec.items())]
    for title, fn in _MD_SECTIONS:
        try:
            L += fn(rep)
        except Exception as e:  # noqa: BLE001  (an unexpected shape in one section must not lose the report)
            L += ["", f"## {title}", "", f"**Render error:** `{type(e).__name__}: {e}` (the JSON output has the data)"]
    L += ["", "Section runtimes (s): " + ", ".join(f"{k[:-10]} {v}" for k, v in rep.items() if k.endswith("_runtime_s"))]
    return "\n".join(L) + "\n"


def write_report(rep: dict, name: str, source: Path, out_dir: Path | None = None) -> tuple[Path, Path]:
    od = Path(out_dir) if out_dir else RESULTS
    js, md = od / f"{name}.json", od / f"{name}.md"
    for p in (js, md):
        _guard_output(p, source)
    od.mkdir(parents=True, exist_ok=True)
    with open(js, "x", encoding="utf-8") as f:                 # exclusive create: never overwrites
        f.write(json.dumps(rep, indent=1, default=_jd))
    with open(md, "x", encoding="utf-8") as f:
        f.write(render_md(rep))
    return js, md


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", nargs="?", type=Path, default=DEFAULT_SOURCE,
                    help="runner results folder (default: the D10 pilot) or a folder of tour_*.json records")
    ap.add_argument("--logs", type=Path)
    ap.add_argument("--trials", type=Path)
    ap.add_argument("--name", default=None, help="output name (default pilot_report_<UTC>)")
    ap.add_argument("--no-ledger", action="store_true")
    ap.add_argument("--no-carry-slip", action="store_true")
    ap.add_argument("--out-dir", type=Path, default=None,
                    help="output folder inside experiments/D36_pilot_report/ (default results/)")
    ap.add_argument("--robot-xml", type=Path, default=None,
                    help="robot MJCF for section e (read as text) when the git-ignored default is absent, e.g. the "
                         "main working tree's third_party_cad/robot/generated/xarm7_g2_1305+.xml")
    ap.add_argument("--d10-reference", type=Path, default=None,
                    help="D10 results folder for section h's comparison (default the committed pilot_d10 records)")
    a = ap.parse_args(argv)
    name = a.name or f"pilot_report_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    if not re.fullmatch(r"[A-Za-z0-9_.+\-]+", name):
        ap.error("--name: use [A-Za-z0-9_.+-] only")
    src = a.source if a.source.is_absolute() else (Path.cwd() / a.source)
    od = (a.out_dir if a.out_dir.is_absolute() else Path.cwd() / a.out_dir) if a.out_dir else RESULTS
    if a.robot_xml:
        mod("carry_slip").ROBOT_XML = a.robot_xml.resolve()
    for p in (od / f"{name}.json", od / f"{name}.md", od / f"{name}_d31_ledger.json"):
        _guard_output(p, src)
        if p.exists():                       # checked before any work (ledger.py itself would overwrite its --out)
            ap.error(f"{_rel(p)} exists: outputs are never overwritten; choose another --name")
    rep = build_report(src, logs=a.logs, trials=a.trials, name=name, ledger=not a.no_ledger,
                       carry_slip=not a.no_carry_slip, out_dir=od, d10_reference=a.d10_reference)
    js, md = write_report(rep, name, src, od)
    print(render_md(rep))
    print(f"wrote {_rel(js)}\n      {_rel(md)}")
    errs = [k for k, v in rep.items() if isinstance(v, dict) and "error" in v]
    if errs:
        print(f"sections with errors: {errs}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
