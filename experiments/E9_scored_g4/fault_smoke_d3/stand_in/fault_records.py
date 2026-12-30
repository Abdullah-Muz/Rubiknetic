"""MADE-UP records of the five planned-fault tours, for tests and the dry run only. No simulation, no MuJoCo; never a result.

Each record is a REAL record of today's robot program (a PR4 tour: aiming, way 4, turn log, D42 and P-185 fields) up to the faulted operation, and from there the REAL fault part of an older tour, with names, numbers and times moved to fit:
  TF1  fault pilot 28135 (first attempt of the receive; the rest of the tour is PR4's)      TF2  fault pilot 28137
  TF3  fault pilot 28139                                                                   TF4  fault pilot 28141
  TF5  D45 stage 0, A07 (the watch stops it; a last contact exists) or A11 (the cube still touches a finger at the end, P-295); their fault parts lie here as tf5_drops.json / .npz, cut out by cut_tf5() because the records themselves stay on the laptop
What such a record can show: whether the judges, the fault analysis and the report can READ what today's program writes. It cannot show how today's robot reacts to a fault.
"""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
PILOT = REPO / "experiments/D28_g4_planner/seq_dev/faultpilot"
DONOR = {"TF1": "28135_c1_TF1", "TF2": "28137_c1_TF2", "TF3": "28139_c1_TF3", "TF4": "28141_c1_TF4"}
KIND = {"TF1": "b_receive", "TF2": "b_receive", "TF3": "turn", "TF4": "turn", "TF5": "b_receive"}
TIMES = {"t", "t0", "t1", "t_sep", "win_t0", "t_decision", "t_tip_force_s", "t_layer_motion_rel_core_s"}
STEP = 0.005


def kinds(ops) -> list:
    return [str(o).split(":")[0] for o in ops]


def fault_op(ops, fid: str) -> int:
    ks = kinds(ops)
    return next(i for i in range(ks.index("turn") + 1, len(ks)) if ks[i] == KIND[fid])


def number(ops, i: int) -> int:
    """Number of the receives up to and including operation i."""
    return sum(k in ("a_receive", "b_receive") for k in kinds(ops)[:i + 1])


def tag_of(ops, i: int) -> str:
    seen = []
    for j, k in enumerate(kinds(ops)[:i + 1]):
        if k == "turn":
            t = f"t{number(ops, j)}"
            while t in seen:
                t += "+"
            seen.append(t)
    return seen[-1]


def moved(x, dt: float, old: str = "", new: str = ""):
    """A copy with every time moved by dt and the operation's name changed in phase names (H2_5#2 -> H2_7#2)."""
    if isinstance(x, dict):
        return {k: (v + dt if k in TIMES and isinstance(v, (int, float)) and not isinstance(v, bool) else moved(v, dt, old, new)) for k, v in x.items()}
    if isinstance(x, list):
        return [moved(v, dt, old, new) for v in x]
    return renamed(x, old, new) if isinstance(x, str) else x


def renamed(name: str, old: str, new: str) -> str:
    return re.sub(rf"_{re.escape(old)}(?=$|#)", f"_{new}", name) if old else name


def cut_tf5(runs: Path) -> None:
    """Once, on the laptop: the fault parts of D45's A07 and A11 (runs: experiments/D45_drop_injection/runs)."""
    out, arrays = {}, {}
    for t in ("A07", "A11"):
        d = runs / t
        r = json.loads(next(d.glob("tour_*.json")).read_bytes())
        z = np.load(next(d.glob("trace_*.npz")))
        k = str(r["safe_stop"]["k"])
        first = list(r["phases"]).index(f"Z_{k}")
        names = list(r["phases"])[first:]
        t0 = r["phase_end_core_pose"][list(r["phases"])[first - 1]]["t"]
        out[t] = {"k": k, "t_from": t0, "phases": {n: r["phases"][n] for n in names}, "poses": {n: r["phase_end_core_pose"][n] for n in names}, "safe_stop": r["safe_stop"], "handoff_log": r["handoff_logs"][k],
                  "A7d": [a for a in r["A7d_log"] if str(a["k"]) == k], "stages": [s for s in r["stages"] if s["t"] > t0], **{x: r[x] for x in ("first_unsupported_t", "unsupported_steps_total", "residual_end_max_deg", "state_matches_expected", "state_valid_after", "final_observed_state")}}
        tr = z["tr"][z["tr"][:, 0] > t0]
        ph = [str(z["phases"][int(i)]) for i in tr[:, 1]]
        tr[:, 1] = [names.index(p) for p in ph]
        arrays[t] = tr[:, :7].astype(np.float64)
    (HERE / "tf5_drops.json").write_text(json.dumps(out) + "\n", encoding="utf-8")
    np.savez_compressed(HERE / "tf5_drops.npz", **arrays)


def donor(fid: str, how: str) -> dict:
    """The fault part of an older record in one form."""
    if fid == "TF5":
        d = json.loads((HERE / "tf5_drops.json").read_bytes())[how]
        with np.load(HERE / "tf5_drops.npz") as z:
            d["trace"] = z[how]
        for a in d["A7d"] + d["handoff_log"]["A7d"]:                     # D45 flew with way 4 off; today's program notes at the first deciding look what the old rule says
            if a.get("mode") != "watch":
                a["present_rule"] = {"result": a["windows"][-1]["decision"], "t": a["windows"][-1]["t1"]}
        return d
    r = json.loads((PILOT / f"tour_{DONOR[fid]}.json").read_bytes())
    i = r["fault"]["op"]
    s = tag_of(r["ops"], i) if KIND[fid] == "turn" else str(number(r["ops"], i))
    own = [n for n in r["phases"] if n == "SAFE_STOP" or re.search(rf"_{re.escape(s)}(#\d+)?$", n)]
    before = list(r["phases"])[:list(r["phases"]).index(own[0])]
    t0 = sum(r["phases"][n]["sim_s"] for n in before) + (r["t0"].get("t") or 0.0)
    ts = [o["t"] for o in r["online_decisions"] if o["phase"] in own]
    return {"k": s, "t_from": min([t0, *ts]), "phases": {n: r["phases"][n] for n in own}, "safe_stop": r["safe_stop"], "decisions": [o for o in r["online_decisions"] if o["phase"] in own], "retries": r["retries"], "stages": [],
            "handoff_log": r["handoff_logs"].get(s), "turn_log": r["turn_logs"].get(s), **{x: r[x] for x in ("first_unsupported_t", "unsupported_steps_total", "residual_end_max_deg", "state_matches_expected", "state_valid_after")}}


def make(base: dict, arrays: dict, fid: str, how: str = "A07") -> tuple[dict, dict]:
    """(record, arrays): the PR4 tour ``base`` with fault ``fid`` at the operation the trial list would choose."""
    rec, D = copy.deepcopy(base), donor(fid, how)
    ops, i = rec["ops"], fault_op(rec["ops"], fid)
    turn = KIND[fid] == "turn"
    new, k = (tag_of(ops, i) if turn else str(number(ops, i))), number(ops, i)
    rec["fault"] = {"id": fid, "op": i, "op_kind": KIND[fid]}
    names, old_names, tr = list(rec["phases"]), [str(x) for x in arrays["trace"]["phases"]], arrays["trace"]["tr"]
    if fid == "TF1":
        first, fail = D["phases"], next(o for o in D["decisions"] if o["ok"] is False)
        P, E = {}, {}
        for n in names:
            if n == f"H1_{new}":
                for a, b in ((f"H1_{new}", f"H1_{D['k']}"), (f"H2_{new}", f"H2_{D['k']}"), (f"BACK_{new}", f"BACK_{D['k']}")):
                    P[a], E[a] = first[b], rec["phase_end_core_pose"][names[names.index(n) - 1]]
            m = f"{n}#2" if n in (f"H1_{new}", f"H2_{new}") else n
            P[m], E[m] = rec["phases"][n], rec["phase_end_core_pose"][n]
        rec["phases"], rec["phase_end_core_pose"], rec["retries"] = P, E, 1
        log = rec["handoff_logs"][new]
        log["attempts"] = [D["handoff_log"]["attempts"][0], {**log["attempts"][0], "attempt": 2}]
        od = []
        for o in rec["online_decisions"]:
            if o["phase"] == f"H2_{new}":
                if o["rule"] == "A2":
                    od.append({**fail, "phase": f"H2_{new}", "t": o["t"] - 4.0})
                o = {**o, "phase": f"H2_{new}#2"}
            od.append(o)
        rec["online_decisions"] = od
        return rec, {**arrays, "trace": {"tr": tr, "phases": np.array([f"{n}#2" if n in (f"H1_{new}", f"H2_{new}") else n for n in old_names])}}
    cut = names.index(f"Z_{new}")
    keep = names[:cut]
    t_cut = rec["phase_end_core_pose"][keep[-1]]["t"]
    dt = t_cut - D["t_from"]
    D = {**moved({x: v for x, v in D.items() if x not in ("trace", "k")}, dt, D["k"], new), "k": D["k"], "trace": D.get("trace")}
    P = {n: rec["phases"][n] for n in keep}
    P.update({renamed(n, D["k"], new): v for n, v in D["phases"].items()})
    last = rec["phase_end_core_pose"][keep[-1]]
    E = {n: rec["phase_end_core_pose"][n] for n in keep}
    E.update({renamed(n, D["k"], new): v for n, v in D.get("poses", dict.fromkeys(D["phases"], last)).items()})
    tags = list(rec["turn_logs"])
    before = {tag_of(ops, j) for j, x in enumerate(kinds(ops)) if x == "turn" and j < i}
    done = number(ops, i) - (0 if turn else 1)
    state = next((rec["turn_logs"][t]["move"]["observed_state"] for t in reversed(tags) if t in before), rec["t0_observed_state"])
    rec.update(phases=P, phase_end_core_pose=E, ops_completed=i, handoffs_completed=done, retries=D.get("retries", 0), safe_stop={**D["safe_stop"], "k": k, "op": i}, state_label=D["safe_stop"]["state"], turn_logs={t: v for t, v in rec["turn_logs"].items() if t in before},
               turn_places={n: v for n, v in rec["turn_places"].items() if n[len("TURN_"):] in before}, handoff_logs={x: v for x, v in rec["handoff_logs"].items() if int(x) <= done}, carry_logs={x: v for x, v in rec["carry_logs"].items() if int(x) < i},
               A7d_log=[a for a in rec["A7d_log"] if int(a["k"]) <= done], online_decisions=[o for o in rec["online_decisions"] if o["phase"] in keep] + D.get("decisions", []), stages=[s for s in rec["stages"] if s["t"] <= t_cut] + D["stages"], final_observed_state=state,
               **{x: D[x] for x in ("unsupported_steps_total", "residual_end_max_deg", "state_matches_expected", "state_valid_after")}, first_unsupported_t=None if D["first_unsupported_t"] is None else D["first_unsupported_t"] + dt)
    if turn:
        log = D["turn_log"]
        face = ops[i].split(":")[1]
        log.update(face=face, fault=fid)
        log["move"].update(move=face, observed_state=state if D["state_valid_after"] else None)
        rec["turn_logs"][new] = log
        rec["turn_places"][f"TURN_{new}"] = {n: v for n, v in list(base["turn_places"][f"TURN_{new}"].items())[:3]}        # before the grip, gripped, first moment of the roll
        rec["final_observed_state"] = log["move"]["observed_state"]
    else:
        log = D["handoff_log"]
        if "A7d" in log:
            for a in log["A7d"] + D["A7d"]:
                a["k"] = k
            rec["A7d_log"] += D["A7d"]
        rec["handoff_logs"][new] = log
    rows = tr[tr[:, 0] <= t_cut + 1e-9]
    if D["trace"] is not None:
        more = np.zeros((len(D["trace"]), tr.shape[1]))
        more[:, :7] = D["trace"]
        more[:, 0] += dt
        more[:, 1] += len(old_names)
        rows, old_names = np.vstack([rows, more]), old_names + [renamed(n, D["k"], new) for n in D["phases"]]
    return rec, {"trace": {"tr": rows, "phases": np.array(old_names)}, "signals": {n: v for n, v in arrays["signals"].items() if n.split("|")[0] in P}}


def of_pr4(tid: str) -> tuple[dict, dict]:
    """A PR4 record as the robot program returned it: without what the runner adds, with its arrays."""
    d = REPO / "experiments/E9_scored_g4/pilot_r4/run/results/PR4"
    rec, arrays = json.loads((d / f"{tid}.json").read_bytes()), {}
    for x in ("experiment", "trial_id", "spec", "scored", "smoke", "manifest_commit", "start_head", "start_k", "draw_seed", "replacement_r", "plan_sha256", "runner", "failure_reason", "loadavg_start", "free_mem_gb_start", "peak_rss_mb", "load_retries", "wall_s", "mem_wait", "array_files"):
        rec.pop(x, None)
    for n in ("trace", "signals"):
        with np.load(d / f"{tid}.{n}.npz") as z:
            arrays[n] = {k: z[k] for k in z.files}
    return rec, arrays


def twist(rec: dict, deg: float = 2.1) -> dict:
    """The first turn twisted by ``deg``, as seq_tour.py writes a turn above the limit: the turn's own ok_ words, and an entry in missed_detections (as in PR2's s28151, s28153, s28157)."""
    tag, log = next(iter(rec["turn_logs"].items()))
    log["move"].update(core_rot_deg=deg, ok_core_rot=False, ok_all=False)
    i = kinds(rec["ops"]).index("turn")
    rec["missed_detections"].insert(0, {"k": number(rec["ops"], i), "op": i, "turn": tag, "ok_oracle": True, "failed": ["ok_core_rot", "ok_all"]})
    return rec


def relabel(rec: dict, plan: dict) -> dict:
    """The record as if it had flown ``plan``: the same operations with other turns (a made-up plan is a PR4 plan with the moves of the draw)."""
    import sys
    sys.path[:0] = [str(REPO / "src"), str(REPO / "experiments/D28_g4_planner")]
    import aim
    from rubiknetic.cube_logic import SOLVED, parse
    ops = [f"turn:{o['move']}" if o["op"] == "turn" else o["op"] for o in plan["ops"]]
    if kinds(ops) != kinds(rec["ops"]):
        raise ValueError("the plan has other operations")
    cube, i = SOLVED, 0
    for log, mv in zip(rec["turn_logs"].values(), [o.split(":")[1] for o in ops if o.startswith("turn:")], strict=True):
        cube, i = cube.apply_all(parse(mv)), i + 1
        log["face"] = mv
        log["move"].update(move=mv, observed_move=mv, observed_state={k: [int(x) for x in getattr(cube, k)] for k in ("cp", "co", "ep", "eo")})
    rec.update(ops=ops, moves=plan["meta"]["moves"], plan_meta=plan["meta"], final_observed_state=log["move"]["observed_state"], aim=aim.angles(plan["ops"])[1])
    return rec


def made_up_plan(tid: str, draw: int, moves: str, note: str) -> dict:
    """PR4's plan of this tour with the moves of ``draw``: fit for lists and judges, not for a robot."""
    p = json.loads((REPO / f"experiments/D28_g4_planner/results/compiled/pilot_r4/seq_{int(tid[1:]) + 500000}.json").read_bytes())
    for o, m in zip([o for o in p["ops"] if o["op"] == "turn"], moves.split(), strict=True):
        o["move"] = m
    p["meta"].update(seed=draw, moves=moves, note=note)
    return p
