"""D73: every judged number of a clean tour against its limit, in the four practice rounds (UNSCORED; committed records only; no MuJoCo).

  python -B margins.py           writes results/margins.json

Limits and monitor settings: experiments/E9_scored_g4/criteria.py and the frozen pre-registration, sections 5.1 to 5.4 and 8. "Share" is how much of the limit is used up, in per cent: value / limit; for a lower limit
limit / value; for a band the distance from its middle against half its width. Only tours that passed are in the table, because a tour that failed has used up more than a limit. Three yes-or-no groups have no number and no
margin: contacts that must not happen, support at every step, the cube's state after every turn.
"""
from __future__ import annotations

import glob
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = HERE.parents[1] / "experiments"
ROUNDS = {"D10": "pilot_d10", "PR2": "pilot_r2", "PR3": "pilot_r3", "PR4": "pilot_r4"}
B_BAND, CARRY_BAND = (54.68, 56.18), (55.01, 56.51)


def judge():
    sys.path.insert(0, str(HERE.parents[1] / "src"))
    spec = importlib.util.spec_from_file_location("g4_criteria", E / "E9_scored_g4/criteria.py")
    m = sys.modules["g4_criteria"] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def band(v: float, lim: tuple) -> float:
    return abs(v - sum(lim) / 2) / ((lim[1] - lim[0]) / 2)


def numbers(rec: dict, C):
    """(name, limit as words, kind, share, value, where) for every judged number and every online rule that can stop a clean tour."""
    for t, v in rec["turn_logs"].items():
        m = v["move"]
        yield "drift of the layers that should stay still", "1.0 deg", "judged", m["nontarget_drift_deg"] / C.NONTARGET_DRIFT_MAX_DEG, m["nontarget_drift_deg"], t
        yield "twist of the cube in arm A's hand", "2.0 deg", "judged", m["core_rot_deg"] / C.CORE_ROT_MOVE_MAX_DEG, m["core_rot_deg"], t
        yield "slip of the cube in a turn", "1.0 mm", "judged", m["core_slip_mm"] / C.CORE_SLIP_MOVE_MAX_MM, m["core_slip_mm"], t
        yield "angle error of a turn", "2.0 deg", "judged", abs(m["turn_error_deg"]) / C.TURN_ERROR_MAX_DEG, abs(m["turn_error_deg"]), t
        yield "turning back while arm B's hand rolls back", "1.0 deg", "judged", m["rollback_rot_deg"] / C.ROLLBACK_ROT_MAX_DEG, m["rollback_rot_deg"], t
        yield "pieces pressed into each other in a turn", "0.5 mm", "judged", m["pen_cubie_mm"] / C.PEN_CUBIE_MAX_MM, m["pen_cubie_mm"], t
        yield "jam guard: torque at arm B's wrist", "1.0 Nm", "online", m["ft_tau_z_max_Nm"] / C.JAM_FT_STOP_NM, m["ft_tau_z_max_Nm"], t
        yield "jam guard: lag of arm B's last joint", "2.0 deg", "online", m["j7_lag_max_deg"] / C.JAM_STALL_LAG_DEG, m["j7_lag_max_deg"], t
        w = (v.get("R2") or {}).get("roll_apB_max_mm")
        if w is not None:
            yield "arm B's hand opening in a turn (above a cube's width, 55.43 mm)", "58.5 mm", "online", max(0.0, w - 55.43) / (C.R2_AP_MM - 55.43), w, t
    for k, p in rec["phases"].items():
        yield "pieces pressed into each other, any step", "0.5 mm", "judged", p["pen_cubie"] / C.PEN_CUBIE_MAX_MM, p["pen_cubie"], k
        c = p.get("carry_rule")
        if c:
            for w in (c["apA_min_mm"], c["apA_max_mm"]):
                yield "carry guard: width of arm A's grip", "55.01 to 56.51 mm", "online", band(w, CARRY_BAND), w, k
            yield "carry guard: force at arm B", "5 N", "online", c["dF_max_N"] / 5.0, c["dF_max_N"], k
            yield "carry guard: arm B off its place", "10 mm", "online", c["track_max_mm"] / 10.0, c["track_max_mm"], k
    for h in C.handoff_pose_changes(rec)["handoffs"]:
        if h.get("translation_mm") is not None:
            yield "shift of the cube in a handoff", "1.0 mm", "judged", h["translation_mm"] / C.HANDOFF_POSE_MAX_MM, h["translation_mm"], f"handoff {h['k']}"
            yield "turn of the cube in a handoff", "2.0 deg", "judged", h["rotation_deg"] / C.HANDOFF_POSE_MAX_DEG, h["rotation_deg"], f"handoff {h['k']}"
    for o in rec["online_decisions"]:
        if o["rule"] == "A2":
            yield "width of arm B's grip", "54.68 to 56.18 mm", "online", band(o["aperture_end_mm"], B_BAND), o["aperture_end_mm"], o["phase"]
        if o["rule"] == "I1":
            yield "sign of touch at arm B's grip", "at least 0.3 N", "online", C.I1_WITNESS_N / o["witness_max_dF_N"], o["witness_max_dF_N"], o["phase"]
    for x in rec["A7d_log"]:
        if x.get("result") == "ok":
            yield "drop check: load at the look that said ok", "at least 0.11 N", "online", C.A7D_MIN_N / x["mean_N"], x["mean_N"], f"handoff {x['k']}"
            yield "drop check: time until the decision", "0.6 s", "online", (x["t_decision"] - x["t_sep"]) / C.A7D_HORIZON_S, x["t_decision"] - x["t_sep"], f"handoff {x['k']}"
    for log in (rec["handoff_logs"], rec.get("carry_logs", {})):
        for k, h in log.items():
            g = h.get("start_guard")
            if g and g.get("start_dev_rad") is not None:
                yield "start guard: jump of a joint", "0.2 rad", "online", abs(g["start_dev_rad"]) / 0.2, abs(g["start_dev_rad"]), f"step {k}"
    yield "second tries in a tour", "3", "judged", rec["retries"] / C.RETRY_MAX_TOUR, rec["retries"], "tour"
    yield "crooked pieces at the end", "4.0 deg", "judged", rec["residual_end_max_deg"] / C.RESIDUAL_END_MAX_DEG, rec["residual_end_max_deg"], "end"
    yield "tilt of the magnets", "5 deg", "judged", rec["magnets"]["max_near_tilt_deg"] / C.MAGNET_TILT_MAX_DEG, rec["magnets"]["max_near_tilt_deg"], "tour"
    s = rec["t0"]["start"]
    yield "shift when the stand lets go, at the start", "1.0 mm", "judged", s["stand_drop_shift_mm"] / C.STAND_DROP_SHIFT_MAX_MM, s["stand_drop_shift_mm"], "start"
    yield "place of the cube at the start", "3.0 mm", "judged", s["core_offset_from_nominal_mm"] / C.T0_OFFSET_MAX_MM, s["core_offset_from_nominal_mm"], "start"
    yield "pieces pressed into each other at the start", "0.5 mm", "judged", rec["t0"]["start_contacts"]["pen_cubie"] / C.PEN_CUBIE_MAX_MM, rec["t0"]["start_contacts"]["pen_cubie"], "start"


def main() -> None:
    C, out, tours = judge(), {}, {}
    for name, d in ROUNDS.items():
        reading = {x["id"].split("/")[-1]: x["pass_"] for x in json.loads((E / f"D36_pilot_report/results/{name.lower()}_pilot_final{'_v8' if name == 'PR3' else ''}.json").read_bytes())["a_verdict_criteria"]["per_trial"]}
        tours[name] = []
        for f in sorted(glob.glob(f"{E}/E9_scored_g4/{d}/run/results/{name}/s*.json")):
            rec = json.loads(Path(f).read_bytes())
            if not reading[Path(f).stem]:
                continue
            tours[name].append(Path(f).stem)
            for what, limit, kind, share, value, where in numbers(rec, C):
                e = out.setdefault(what, {"limit": limit, "kind": kind, "rounds": {}})["rounds"]
                if name not in e or share > e[name]["share"]:
                    e[name] = {"share": float(share), "value": float(value), "where": f"{Path(f).stem} {where}"}
    for e in out.values():
        for v in e["rounds"].values():
            v["share"], v["value"] = round(100 * v["share"], 1), float(f"{v['value']:.4g}")
    order = sorted(out, key=lambda k: -max(out[k]["rounds"].get(n, {"share": 0})["share"] for n in ("PR3", "PR4")))
    with open(HERE / "results/margins.json", "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"what": "D73; share of the limit used up, per cent, largest in the tours that passed; UNSCORED", "tours": tours, "numbers": {k: out[k] for k in order}}, indent=1) + "\n")
    for k in order:
        print(f"{k:62s} {out[k]['limit']:18s} {out[k]['kind']:7s}", {n: (v["share"], v["value"], v["where"]) for n, v in out[k]["rounds"].items() if n in ("PR3", "PR4")})


if __name__ == "__main__":
    main()
