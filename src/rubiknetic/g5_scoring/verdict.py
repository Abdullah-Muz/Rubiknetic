"""Primary G5 verdict for S2 / S8 run folders (DRAFT PROPOSAL; NOT IN FORCE; never run on real renders).

Criteria (draft §1.1, §3.1 S2 row, §5, §6; placeholders resolved by ``placeholders.resolve``; smoke = proposals):
  outcome per trial  identified (KNOWN, state = truth) / confident_wrong (KNOWN, state != truth) / unknown (by
                     reason) / void (harness failure record) / no_record (BEGUN, no record, run ended) /
                     never_started (no BEGUN, run ended). Truth: ``truth.truth_facelets(draw_seed)`` from the cube
                     state; the executor's own label (``labels.truth_facelets``) must equal it or the run is INVALID.
  contract           every observation obeys the UNKNOWN contract (draft §5.1): KNOWN -> a KNOWN reason and a 54-letter
                     state that D27's separately written ``legality.py`` judges legal and that agrees with every
                     confidently read facelet; UNKNOWN -> an UNKNOWN reason and no state. A violation = INVALID.
  cells              never pooled across conditions: S2 cells non_bright / bright / bump (S8: PH-14 cells); the
                     non-bright sub-conditions are reported inside the cell.
  H1                 0 confident-wrong in the cell (any -> FAIL); PASS needs >= PH-6 reported states and the exact
                     one-sided 95 % upper bound <= H1_BOUND_MAX; fewer reported states -> UNDERPOWERED.
  H2                 identified / registered trials of the cell (void, no_record, never_started count as not
                     identified), exact two-sided Clopper-Pearson 95 % interval; non_bright (and S8 cells): PASS iff
                     lower bound >= PH-7 with n >= PH-8 (S2); bright: line PH-BRIGHT (proposal: none -> REPORTED);
                     bump: REPORTED.
  facelets           confident wrong facelets / read facelets <= WRONG_FACELET_MAX; 0 wrong facelets in KNOWN states.
  UNKNOWN cap        UNKNOWN / registered <= PH-UNK (proposal: none -> REPORTED by reason).
  camera faults      faults on unperturbed cameras (every camera of a non-bump trial, the other cameras of a bump
                     trial) <= PH-3 max (proposal 0).
  bumps              PH-3 bump rule: every bump trial's bumped camera is flagged (fault) or compensated (applied
                     alignment shift within BUMP_COMPENSATED_TOL_PX of the executor's required shift); void or
                     uncheckable = missed.
Statuses: INVALID (integrity, contract or label problem: no rate), INCOMPLETE (the run can still resume: counts only,
no interval or criterion), REPORTED (every trial has an outcome; criteria PASS / FAIL / UNDERPOWERED / NOT_JUDGED /
REPORTED; stage_result PASS only if every judged criterion passes and none is UNDERPOWERED / NOT_JUDGED).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

from . import placeholders as P
from . import runio as IO
from . import stats as S
from . import truth as TR
from .integrity import integrity
from .runner import REPO, RUN_STOP_REASONS

KNOWN, UNKNOWN_LABEL = "KNOWN", "UNKNOWN"
KNOWN_REASONS = ("all_facelets_read_legal", "completed_by_legality")          # copy of perception.contract (tested)
UNKNOWN_REASONS = ("ambiguous", "no_legal_completion", "illegal_reading", "centre_mismatch", "colour_count_exceeded",
                   "too_many_unknown", "camera_fault")
FACES = frozenset("URFDLB")
OUTCOMES = ("identified", "confident_wrong", "unknown", "void", "no_record", "never_started")
H2_LINE_CELLS_S2 = ("non_bright",)
STATEMENT = ("DRAFT; NOT IN FORCE. G5 is NOT STARTED in the DECISION_LOG; no placeholder is decided; this verdict is "
             "computed from draft proposals (smoke) or reports NOT_JUDGED (scored) and is not a G5 result.")

_D27 = {}


def d27_legality(root: Path = REPO):
    """D27's separately written legality.py (and its common.py), loaded read-only by path."""
    if "mod" in _D27:
        return _D27["mod"]
    d = Path(root) / "experiments" / "D27_colour_reader"
    saved = sys.modules.get("common")
    spec_c = importlib.util.spec_from_file_location("common", d / "common.py")
    common = importlib.util.module_from_spec(spec_c)
    sys.modules["common"] = common
    try:
        spec_c.loader.exec_module(common)
        spec_l = importlib.util.spec_from_file_location("d52_d27_legality", d / "legality.py")
        leg = importlib.util.module_from_spec(spec_l)
        spec_l.loader.exec_module(leg)
    finally:
        if saved is None:
            sys.modules.pop("common", None)
        else:
            sys.modules["common"] = saved
    to_d27 = [TR.SLOTS.index(s) for s in common.FACELETS]       # d27 index k <- net index to_d27[k]
    _D27["mod"] = (leg, to_d27)
    return _D27["mod"]


def legal_d27(state: str, root: Path = REPO) -> bool:
    leg, to_d27 = d27_legality(root)
    parsed = leg.from_facelets([state[i] for i in to_d27])
    return parsed is not None and bool(leg.check(*parsed)["legal"])


def contract_problems(obs: dict, root: Path = REPO) -> list[str]:
    if not isinstance(obs, dict):
        return ["observation is not an object"]
    probs = []
    lab, reason, state = obs.get("label"), obs.get("reason"), obs.get("state")
    fac, fr = obs.get("facelets"), obs.get("facelet_reason")
    if not (isinstance(fac, str) and len(fac) == 54):
        probs.append("facelets is not a 54-character string")
    if not (isinstance(fr, list) and len(fr) == 54):
        probs.append("facelet_reason is not a 54-entry list")
    if lab == KNOWN:
        if reason not in KNOWN_REASONS:
            probs.append(f"KNOWN with reason {reason!r}")
        if not (isinstance(state, str) and len(state) == 54 and set(state) <= FACES):
            probs.append("KNOWN without a 54-letter face state")
        elif not legal_d27(state, root):
            probs.append("KNOWN state is illegal (D27 legality.py)")
        elif not probs:
            bad = [i for i in range(54) if fr[i] == "ok" and fac[i] != state[i]]
            if bad:
                probs.append(f"KNOWN state contradicts confidently read facelets {bad[:5]}")
    elif lab == UNKNOWN_LABEL:
        if reason not in UNKNOWN_REASONS:
            probs.append(f"UNKNOWN with reason {reason!r}")
        if state is not None:
            probs.append("UNKNOWN observation carries a state")
    else:
        probs.append(f"label {lab!r} is neither KNOWN nor UNKNOWN")
    return probs


def _applied_shift(obs: dict, cam: str):
    for c in obs.get("cameras") or []:
        if isinstance(c, dict) and c.get("camera") == cam:
            a = c.get("alignment") if isinstance(c.get("alignment"), dict) else c
            s = a.get("shift_px")
            if isinstance(s, list) and len(s) == 2:
                return [float(s[0]), float(s[1])]
    return None


def bump_outcome(rec: dict, t: dict) -> str:
    """flagged / compensated / missed for a bump trial's record (void -> missed, fail closed)."""
    if rec is None or rec.get("void"):
        return "missed"
    obs, cam = rec.get("observation") or {}, t["bump"]["camera"]
    if cam in (obs.get("camera_faults") or {}):
        return "flagged"
    req = (rec.get("bump_label") or {}).get("required_shift_px")
    got = _applied_shift(obs, cam)
    if not (isinstance(req, list) and len(req) == 2) or got is None:
        return "missed"
    d = ((got[0] - float(req[0])) ** 2 + (got[1] - float(req[1])) ** 2) ** 0.5
    return "compensated" if d <= P.BUMP_COMPENSATED_TOL_PX else "missed"


def classify(t: dict, rec: dict | None, begun: bool, length: int, root: Path = REPO) -> tuple[dict, list[str], list[str]]:
    """(trial result, contract problems, label problems)."""
    truth = TR.truth_facelets(t["draw_seed"], length)
    res = {"cell": t["cell"], "condition": t["condition"], "outcome": None, "reason": None, "facelets_read": 0,
           "facelets_wrong": 0, "unperturbed_faults": 0, "bump": None}
    if rec is None:
        res["outcome"] = "no_record" if begun else "never_started"
        if t.get("bump"):
            res["bump"] = "missed"
        return res, [], []
    if rec.get("void"):
        res["outcome"], res["reason"] = "void", str(rec.get("void_reason"))[:120]
        if t.get("bump"):
            res["bump"] = "missed"
        return res, [], []
    obs = rec.get("observation")
    cprobs = [f"{t['tid']}: {p}" for p in contract_problems(obs, root)]
    lab = (rec.get("labels") or {}).get("truth_facelets")
    lprobs = [] if lab == truth else [f"{t['tid']}: executor label {str(lab)[:12]}... differs from the independent "
                                      "truth (label routes disagree or the trial list is not what was rendered)"]
    if cprobs:
        res["outcome"] = "contract_violation"
        return res, cprobs, lprobs
    fac = obs["facelets"]
    read = [i for i in range(54) if fac[i] in FACES]
    res["facelets_read"] = len(read)
    res["facelets_wrong"] = sum(fac[i] != truth[i] for i in read)
    if obs["label"] == KNOWN:
        res["outcome"] = "identified" if obs["state"] == truth else "confident_wrong"
        res["reason"] = obs["reason"]
    else:
        res["outcome"], res["reason"] = "unknown", obs["reason"]
    faults = obs.get("camera_faults") or {}
    if t.get("bump"):
        res["unperturbed_faults"] = sum(1 for c in faults if c != t["bump"]["camera"])
        res["bump"] = bump_outcome(rec, t)
    else:
        res["unperturbed_faults"] = len(faults)
    return res, [], lprobs


def _line(pid: str, mode: str):
    v, basis = P.resolve(pid, mode)
    return v, basis


def judge_cell(cell: str, stage: str, c: dict, mode: str) -> dict:
    crit = {}
    n, rep, cw = c["n"], c["reported"], c["confident_wrong"]
    ph6, b6 = _line("PH-6", mode)
    if cw > 0:
        crit["H1"] = "FAIL"
    elif ph6 is None:
        crit["H1"] = "NOT_JUDGED"
    elif rep >= int(ph6) and c["h1_upper"] is not None and c["h1_upper"] <= P.H1_BOUND_MAX:
        crit["H1"] = "PASS"
    else:
        crit["H1"] = "UNDERPOWERED"
    if stage == "S8" or cell in H2_LINE_CELLS_S2:
        line, _ = _line("PH-7", mode)
        nmin = _line("PH-8", mode)[0] if stage == "S2" else 1
        if line is None or nmin is None:
            crit["H2"] = "NOT_JUDGED"
        elif n < int(nmin):
            crit["H2"] = "UNDERPOWERED"
        else:
            crit["H2"] = "PASS" if c["identified_ci"] and c["identified_ci"][0] >= float(line) else "FAIL"
    elif cell == "bright":
        line, basis = _line("PH-BRIGHT", mode)
        nmin = _line("PH-12", mode)[0]
        if basis == "undecided":
            crit["H2"] = "NOT_JUDGED"
        elif line is None:
            crit["H2"] = "REPORTED"
        elif nmin is not None and n < int(nmin):
            crit["H2"] = "UNDERPOWERED"
        else:
            crit["H2"] = "PASS" if c["identified_ci"] and c["identified_ci"][0] >= float(line) else "FAIL"
    else:
        crit["H2"] = "REPORTED"
    if c["facelets_read"] == 0:
        crit["wrong_facelets"] = "NOT_JUDGED"
    else:
        crit["wrong_facelets"] = "PASS" if c["facelets_wrong"] / c["facelets_read"] <= P.WRONG_FACELET_MAX else "FAIL"
    crit["reported_state_wrong_facelets"] = "PASS" if c["reported_wrong_facelets"] == 0 else "FAIL"
    cap, basis = _line("PH-UNK", mode)
    crit["unknown_cap"] = ("NOT_JUDGED" if basis == "undecided" else "REPORTED" if cap is None else
                           "PASS" if n and c["unknown"] / n <= float(cap) else "FAIL")
    ph3, _ = _line("PH-3", mode)
    if ph3 is None:
        crit["camera_faults"] = "NOT_JUDGED"
        if c["bump_n"]:
            crit["bump_rule"] = "NOT_JUDGED"
    else:
        crit["camera_faults"] = "PASS" if c["unperturbed_faults"] <= int(ph3["max_unperturbed_camera_faults"]) else "FAIL"
        if c["bump_n"]:
            crit["bump_rule"] = (("PASS" if c["bump_caught"] == c["bump_n"] else "FAIL")
                                 if ph3.get("bump_rule_in_force") else "REPORTED")
    return crit


def aggregate(doc: dict, results: dict, conf: float = P.CONFIDENCE) -> dict:
    cells = {}
    for name in doc["cells"]:
        rows = [(t, results[t["tid"]]) for t in doc["trials"] if t["cell"] == name]
        oc = Counter(r["outcome"] for _, r in rows)
        n = len(rows)
        rep = oc["identified"] + oc["confident_wrong"]
        c = {"n": n, **{o: oc[o] for o in OUTCOMES}, "reported": rep,
             "unknown_by_reason": dict(sorted(Counter(r["reason"] for _, r in rows if r["outcome"] == "unknown").items())),
             "facelets_read": sum(r["facelets_read"] for _, r in rows),
             "facelets_wrong": sum(r["facelets_wrong"] for _, r in rows),
             "reported_wrong_facelets": sum(r["facelets_wrong"] for _, r in rows
                                            if r["outcome"] in ("identified", "confident_wrong")),
             "unperturbed_faults": sum(r["unperturbed_faults"] for _, r in rows),
             "bump_n": sum(1 for t, _ in rows if t.get("bump")),
             "bump_caught": sum(1 for _, r in rows if r["bump"] in ("flagged", "compensated")),
             "bump_by_outcome": dict(sorted(Counter(r["bump"] for _, r in rows if r["bump"]).items())),
             "by_condition": {}}
        c["identified_ci"] = S.cp_interval(c["identified"], n, conf)
        c["h1_upper"] = S.upper_one_sided(c["confident_wrong"], rep, conf)
        for cond in sorted({t["condition"] for t, _ in rows}):
            sub = [r for t, r in rows if t["condition"] == cond]
            so = Counter(r["outcome"] for r in sub)
            c["by_condition"][cond] = {"n": len(sub), "identified": so["identified"],
                                       "confident_wrong": so["confident_wrong"], "unknown": so["unknown"],
                                       "identified_ci": S.cp_interval(so["identified"], len(sub), conf)}
        cells[name] = c
    return cells


def stage_result(cells: dict) -> str:
    sts = [s for c in cells.values() for s in c["criteria"].values()]
    if "FAIL" in sts:
        return "FAIL"
    if any(s in ("NOT_JUDGED", "UNDERPOWERED") for s in sts):
        return "NOT_JUDGED"
    return "PASS"


def verdict(out: Path, doc: dict, registry: Path, *, run_stopped: str | None = None, check_code: bool = True,
            code: dict | None = None, root: Path = REPO) -> dict:
    out = Path(out)
    if run_stopped is not None and run_stopped not in RUN_STOP_REASONS:
        raise ValueError(f"run_stopped {run_stopped!r} not in {RUN_STOP_REASONS}")
    mode, stage = doc.get("mode"), doc.get("stage")
    v = {"status": None, "in_force": False, "statement": STATEMENT, "mode": mode, "stage": stage,
         "registered_list_sha256": doc.get("registered_list_sha256"), "placeholders": P.snapshot(mode),
         "integrity_problems": [], "contract_problems": [], "label_problems": []}
    iprobs, info = integrity(out, doc, registry, check_code=check_code, code=code, root=root)
    v["integrity_problems"] = iprobs
    v["attempts"] = info.get("attempts")
    n_starts = info.get("n_starts", 0)
    max_starts = int((doc.get("config") or {}).get("max_starts", P.MAX_STARTS))
    ended = n_starts >= max_starts or run_stopped is not None
    v["run"] = {"starts": n_starts, "max_starts": max_starts, "ended": ended,
                "end_reason": ("start_cap" if n_starts >= max_starts else run_stopped) if ended else None}
    length = int(doc["config"]["scramble_len"])
    begun = info.get("begun") or {}
    results, missing = {}, 0
    for t in doc["trials"]:
        rp = IO.record_path(out, t)
        rec = None
        if rp.exists():
            try:
                rec = json.loads(rp.read_bytes())
            except ValueError:
                rec = None
        if rec is None:
            missing += 1
        r, cp_, lp = classify(t, rec, t["tid"] in begun, length, root)
        r["begun_count"] = len(begun.get(t["tid"], []))
        results[t["tid"]] = r
        v["contract_problems"] += cp_
        v["label_problems"] += lp
    v["trials"] = results
    if iprobs or v["contract_problems"] or v["label_problems"]:
        v["status"] = "INVALID"
        v["note"] = "INVALID: no rate, interval or criterion is reported"
        return v
    if missing and not ended:
        v["status"] = "INCOMPLETE"
        v["counts"] = dict(Counter(r["outcome"] for r in results.values()))
        v["note"] = f"INCOMPLETE: {missing} trial(s) without a record and the run can still resume; no rate is reported"
        return v
    cells = aggregate(doc, results)
    for name, c in cells.items():
        c["criteria"] = judge_cell(name, stage, c, mode)
    v["cells"] = cells
    v["stage_result"] = stage_result(cells)
    v["status"] = "REPORTED"
    return v
