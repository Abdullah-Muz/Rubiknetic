"""D57: records-only evidence per option-A candidate, for the plan after PR3 (UNSCORED; offline; NO MuJoCo).

What each candidate (A1 cage receive, A2 roll match, A4 pre-turn squaring, A5 half-turn edge exclusion, A3p orthogonal
receives) would have had to change at each PR2 / D10 failure or near-failure event, computed from committed records
only:
  - D51 tables of all 10 PR2 + 6 D10 tours (`experiments/D51_pr2_rca_t10/tables/`, commit baeb035e; identical blobs
    on g4-pr2-rca);
  - the PR2 / D10 record JSONs (`--records-pr2`, `--records-d10`; read only, never written; only the .json files,
    not the arrays);
  - the 20 committed compiled plans (`experiments/D28_g4_planner/results/compiled/{pilot_r2,pilot_d10,dev}`);
  - timing: the records' wall_s / sim_time_s / stages, the D46 P-194-workload record, compile_pilot_r2_k8x568.json.

  python -B opta_evidence.py [--replan] --out results/opta_evidence_2026-12-22.json

`--replan` (A3p) re-runs the D28 planner (D51 a3_coverage.plan_cost: static D22 graph and cube_logic only) on the 20
plans' move sequences. It refuses to run if MuJoCo is importable through it: `sys.modules["mujoco"]` is set to None
first, so any MuJoCo import raises. Nothing is compiled or simulated.

Every number written is FACT (read or computed from the records) unless its key says `inference` / `assumption`.
Axes: as D51 turn_pose / closure_pose, gripper axes x; y = pad axis (pad normal); z = approach axis (for a turn, the
turned face's axis). Units: degrees, mm, seconds.
"""
from __future__ import annotations

import argparse
import csv
import difflib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
TABLES = REPO / "experiments" / "D51_pr2_rca_t10" / "tables"
COMPILED = REPO / "experiments" / "D28_g4_planner" / "results" / "compiled"
PLAN_DIRS = {"PR2": COMPILED / "pilot_r2", "D10": COMPILED / "pilot_d10", "dev": COMPILED / "dev"}
COMPILE_LOG = REPO / "experiments" / "D28_g4_planner" / "results" / "compile_pilot_r2_k8x568.json"
D46 = {"p194_regress_29899_c1_to_k5": REPO / "experiments" / "D46_c2c_check" / "regress" / "tour_29899_c1.json",
       "s28148_straddle_to_k8": REPO / "experiments" / "D46_c2c_check" / "s28148" / "tour_28148_straddle.json"}
MAIN_E9 = "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4"
REC_PR2 = MAIN_E9 + "/pilot_r2/run/results/PR2"
REC_D10 = MAIN_E9 + "/pilot_d10/run/results/D10"

sys.path.insert(0, str(HERE))
from dev_compile import A5_EDGES  # noqa: E402  (dev_compile imports dev_seeds only at module level; no MuJoCo)

# pre-stated lines used for reading only (DECISION_TABLE.md section 4; unchanged here)
CORE_LIMIT = 2.0          # G2 / criteria CORE_ROT_MOVE_MAX_DEG
NEAR = 1.5                # 75 % of the limit; also A4-2's FAIL line
A4_RESIDUAL_LINE = 0.5    # A4-1
A1_RESIDUAL_PASS = 0.3    # A1-1 PASS line (mean |residual| about the receiver's pad-plane axes)
A2_FIRST_ATTEMPT_LINE = 55.95   # A2-3
A5_BASE = {"y2", "ym2", "x2"}


# ---------------------------------------------------------------------------------------------------------- helpers
def pad_axis(gid: str) -> str:
    """'COAX-p97:n-x:y+y' -> 'y' (D51 option_numbers S2 / a3_coverage.pad_axis)."""
    return gid.split(":")[2][-1]


def is_parallel(edge) -> bool:
    return edge[0] == "handoff" and pad_axis(edge[2]) == pad_axis(edge[4])


def gid_axes(gid: str) -> dict:
    """World axis letter of the gripper's approach (z), pad (y) and remaining (x) axis from a grasp id:
    'COAX-c1:n+x:y+z' -> {'z': 'x', 'y': 'z', 'x': 'y'} (approach after 'n+-', pad = last letter; signs dropped)."""
    tok = gid.split(":")
    z, y = tok[1][-1], tok[2][-1]
    (x,) = {"x", "y", "z"} - {z, y}
    return {"x": x, "y": y, "z": z}


def giver_axis_for(receiver_gid: str, giver_gid: str, receiver_axis: str) -> str:
    """Which axis of the giver lies along the receiver's `receiver_axis` at a receive (world letters; magnitudes
    only: sign conventions are not resolved, INFERENCE)."""
    w = gid_axes(receiver_gid)[receiver_axis]
    return next(k for k, v in gid_axes(giver_gid).items() if v == w)


def turn_class(side: str, q: int) -> str:
    return f"{side} " + {1: "quarter", 2: "half", 3: "prime"}[int(q)]


def plan_turns(steps: list) -> list:
    """Every turn of a plan with its tag t<N> (N = handoffs before it, as the records' turn tags), the turn edge,
    and the last two receives before it (receive N and N-1) with their parallel flags."""
    out, hand = [], []
    for st in steps:
        if st["kind"] == "handoff":
            hand.append(tuple(st["edge"]))
        elif st["kind"] == "turn":
            e = st["edge"]
            out.append({"tag": f"t{len(hand)}", "move": st["move"], "q": int(e[3]), "side": st.get("face_dir"),
                        "edge": (e[0], e[1], e[2], int(e[3])),
                        "recv_N": hand[-1] if hand else None, "recv_Nm1": hand[-2] if len(hand) > 1 else None,
                        "recv_N_parallel": is_parallel(hand[-1]) if hand else None,
                        "recv_Nm1_parallel": is_parallel(hand[-2]) if len(hand) > 1 else None})
    return out


def a5_variants_for(edge: tuple) -> list:
    """Named A5 variants that exclude this turn edge (q included)."""
    return sorted(v for v, es in A5_EDGES.items() if edge in [tuple(x) for x in es])


def a4_need(y0: float, z0: float, line: float = A4_RESIDUAL_LINE) -> dict:
    """Rotation A4 must remove so that A4-1 holds (pre-turn residual about A's y and z <= line)."""
    return {"y": round(max(0.0, abs(y0) - line), 4), "z": round(max(0.0, abs(z0) - line), 4)}


def along_across(core_rot: float, axis: list, r0: list) -> dict:
    """X3 reading (D51 x_checks): the part of the turn's core rotation along "back to square" (-r0) and the part
    across it. Perfect pre-turn squaring can at best remove the along part (INFERENCE, X3); the across part is a floor
    under cause 1 alone."""
    n0 = math.sqrt(sum(v * v for v in r0))
    na = math.sqrt(sum(v * v for v in axis))
    if n0 == 0 or na == 0:
        return {"cos": 0.0, "along": 0.0, "across": round(core_rot, 4)}
    c = -sum(a * b for a, b in zip(axis, r0)) / (n0 * na)
    c = max(-1.0, min(1.0, c))
    return {"cos": round(c, 4), "along": round(core_rot * c, 4), "across": round(core_rot * math.sqrt(1 - c * c), 4)}


def ols(x: list, y: list) -> dict:
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    return {"n": n, "slope": sxy / sxx, "intercept": my - sxy / sxx * mx, "corr": sxy / math.sqrt(sxx * syy)}


def width_after(a2: float, z_now: float, z_after: float, slope: float) -> float:
    """B closure width if the misalignment about B's approach axis went from |z_now| to |z_after| along the straddle
    fit (INFERENCE: additive / linear model; D51 review F5 found the decomposition weak)."""
    return a2 - slope * (abs(z_now) - abs(z_after))


def sim_at_handoff(stages: list, k: int) -> float | None:
    """Simulated time of the stage entry of handoff k (records' `stages`, integer k)."""
    for s in stages:
        if s.get("k") == k:
            return float(s["t"])
    return None


def changed_receives(base: list, new: list) -> int:
    """Receives of `new` not matched, in order, by `base` (difflib alignment of the receive edge sequences)."""
    sm = difflib.SequenceMatcher(a=[tuple(map(str, e)) for e in base], b=[tuple(map(str, e)) for e in new],
                                 autojunk=False)
    return len(new) - sum(b.size for b in sm.get_matching_blocks())


def _edges(steps: list) -> list:
    return [tuple(map(str, s["edge"])) for s in steps]


def _recv(steps: list) -> list:
    return [tuple(s["edge"]) for s in steps if s["kind"] == "handoff"]


def fnum(r: dict, k: str) -> float:
    return float(r[k])


def read_csv(name: str, tables: Path) -> list:
    with open(tables / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------------------------------------------------- loading
def load_plans() -> dict:
    """tour id -> (set, plan dict). PR2 s28151-s28162, D10 s28145-s28150, dev d178000 / d178046."""
    out = {}
    for tset, d in PLAN_DIRS.items():
        for f in sorted(d.glob("seq_*.json")):
            p = json.loads(f.read_text(encoding="utf-8"))
            seed = int(p["meta"]["seed"])
            tid = f"d{seed}" if tset == "dev" else f"s{seed - 500000}"
            out[tid] = (tset, p, f.relative_to(REPO).as_posix())
    return out


def load_records(d_pr2: Path, d_d10: Path) -> dict:
    out = {}
    for tset, d in (("PR2", d_pr2), ("D10", d_d10)):
        for f in sorted(Path(d).glob("s*.json")):
            r = json.loads(f.read_text(encoding="utf-8"))
            out[f.stem] = {"set": tset, "hold": r["hold"], "safe_stop": r["safe_stop"], "stages": r["stages"],
                           "wall_s": r["wall_s"], "sim_time_s": r["sim_time_s"], "peak_rss_mb": r["peak_rss_mb"],
                           "ops_completed": r["ops_completed"], "n_ops": len(r["ops"]),
                           "handoffs_completed": r["handoffs_completed"], "plan": r["plan"]}
    return out


# ---------------------------------------------------------------------------------------------------------- analyses
def turn_events(tables: Path, plans: dict) -> list:
    turns = read_csv("turns.csv", tables)
    pose = {(r["trial"], r["tag"]): r for r in read_csv("turn_pose.csv", tables)}
    bpose = {(r["trial"], r["phase"]): r for r in read_csv("b_closure_pose.csv", tables)}
    dec = {(r["trial"], r["phase"]): r for r in read_csv("receive_pose_decomp.csv", tables)}
    ev = []
    for t in turns:
        core = fnum(t, "core_rot_deg")
        failing = t["ok_all"] != "True"
        if not failing and core < NEAR:
            continue
        tr, tag = t["trial"], t["tag"]
        p = pose[(tr, tag)]
        r0 = [fnum(p, "resA_TA_x"), fnum(p, "resA_TA_y"), fnum(p, "resA_TA_z")]
        axis = json.loads(t["axisA_TA_TURN"])
        N = int(tag[1:])
        ctx = next(c for c in plan_turns(plans[tr][1]["steps"]) if c["tag"] == tag)
        assert ctx["edge"] == ("turn", t["A_gid"], t["B_grasp"], int(t["q"])), (tr, tag)
        bp, dc = bpose.get((tr, f"H2_{N - 1}")), dec.get((tr, f"H2_{N - 1}"))
        e = {"set": t["set"], "trial": tr, "hold": t["hold"], "tag": tag, "move": t["face"], "q": int(t["q"]),
             "class": turn_class(t["side"], t["q"]), "edge": [t["A_gid"], t["B_grasp"], int(t["q"])],
             "core_rot_deg": core, "drift_deg": fnum(t, "drift_deg"), "tier": "FAIL" if failing else "near (>=1.5)",
             "pre_turn_resA": {"x": r0[0], "y_pad_normal": r0[1], "z_face_axis": r0[2],
                               "norm": round(math.sqrt(sum(v * v for v in r0)), 4)},
             "along_across_X3": along_across(core, axis, r0),
             "recv_N": {"k": N, "edge": list(ctx["recv_N"]), "parallel": ctx["recv_N_parallel"]},
             "recv_Nm1": {"k": N - 1, "edge": list(ctx["recv_Nm1"]) if ctx["recv_Nm1"] else None,
                          "parallel": ctx["recv_Nm1_parallel"]}}
        if bp is not None:
            e["recv_Nm1"].update({"resB_H2": {"x": fnum(bp, "resB_H2_x"), "y_pad_normal": fnum(bp, "resB_H2_y"),
                                              "z_approach": fnum(bp, "resB_H2_z"),
                                              "xz_pad_plane": fnum(bp, "resB_H2_xz_deg")},
                                  "a2_mm": fnum(bp, "a2_mm")})
        if dc is not None:
            e["recv_Nm1"]["misBA_H1_z"] = fnum(dc, "misBA_H1_z")
        a_grasp_x = t["A_gid"].split(":")[1] in ("n-x", "n+x")
        pad_plane = round(math.hypot(r0[0], r0[2]), 4)
        chain = None
        if bp is not None:
            # INFERENCE (magnitudes only): the giver B's axis that lay along A's y / z at receive N, and B's
            # |residual| about it at the end of its own close at receive N-1 (what B handed over about that axis)
            rA, gB = ctx["recv_N"][4], ctx["recv_N"][2]
            resB = {"x": fnum(bp, "resB_H2_x"), "y": fnum(bp, "resB_H2_y"), "z": fnum(bp, "resB_H2_z")}
            chain = {}
            for ax, name in (("y", "A_pad_normal_y"), ("z", "A_face_axis_z")):
                bax = giver_axis_for(rA, gB, ax)
                chain[name] = {"world_axis_at_recv_N": gid_axes(rA)[ax], "B_axis": bax,
                               "B_abs_residual_at_Nm1": round(abs(resB[bax]), 4),
                               "A_abs_pre_turn": round(abs(r0[1] if ax == "y" else r0[2]), 4),
                               "B_cage_could_square": bax in ("x", "z")}
        e["handover_chain_inference"] = chain
        e["candidates"] = {
            "A1_sides_A": {"must_remove_pad_plane_deg": pad_plane, "left_about_pad_normal_deg": round(abs(r0[1]), 4),
                           "note": "A's cage at receive N squares A's x, z (pad plane), never A's y"},
            "A1_sides_B": ({"B_pad_plane_xz_at_Nm1": e["recv_Nm1"]["resB_H2"]["xz_pad_plane"],
                            "A_pad_normal_from_B": chain["A_pad_normal_y"],
                            "note": "B's cage at receive N-1 squares B's x, z; it helps A's pad normal only where "
                                    "that world axis was one of B's x, z and B carried the offset (chain)"}
                           if bp is not None else None),
            "A4": {"in_scope_x_only": bool(a_grasp_x), "in_scope_all": True,
                   "must_remove_to_A4_1": a4_need(r0[1], r0[2]),
                   "across_floor_inference": e["along_across_X3"]["across"],
                   "a4_2_pass_possible_inference": e["along_across_X3"]["across"] < 1.3},
            "A2": {"misBA_H1_z_at_Nm1": e["recv_Nm1"].get("misBA_H1_z"),
                   "note": "A2 acts at B's receive (roll about B's approach axis); not a pre-turn lever"},
            "A5": {"excluded_by": a5_variants_for(ctx["edge"]),
                   "note": "q = 1/3 turns are never excluded" if int(t["q"]) != 2 else ""},
            "A3p": {"receive_N_parallel": ctx["recv_N_parallel"], "receive_Nm1_parallel": ctx["recv_Nm1_parallel"],
                    "note": "A3p changes receive geometry only; it squares nothing without A1 (D51 S3)"},
        }
        ev.append(e)
    ev.sort(key=lambda e: (e["tier"] != "FAIL", -e["core_rot_deg"]))
    return ev


def stop_events(tables: Path, recs: dict) -> dict:
    """K7 and every straddle first B closure: widths now and after A2 / A1 on the straddle fit; D10 stops."""
    bp = read_csv("b_closure_pose.csv", tables)
    dec = {(r["trial"], r["phase"]): r for r in read_csv("receive_pose_decomp.csv", tables)}
    hd = [r for r in read_csv("handoff_decisions.csv", tables) if r["rule"] == "A2"]
    band = {(r["trial"], r["phase"]): (fnum(r, "band_lo"), fnum(r, "band_hi")) for r in hd}
    out = {}
    for hold in ("straddle", "c1"):
        rows = [r for r in bp if r["hold"] == hold]
        fit = ols([abs(fnum(r, "resB_H1_z")) for r in rows], [fnum(r, "a2_mm") for r in rows])
        first = [r for r in rows if "#" not in r["phase"]]
        lst = []
        for r in first:
            a2, z = fnum(r, "a2_mm"), fnum(r, "resB_H1_z")
            m = fnum(dec[(r["trial"], r["phase"])], "misBA_H1_z")
            hi = band[(r["trial"], r["phase"])][1]
            lst.append({"trial": r["trial"], "phase": r["phase"], "a2_mm": a2, "band_hi": hi, "resB_H1_z": z,
                        "misBA_H1_z": m, "a2_after_A2_inference": round(width_after(a2, z, z - m, fit["slope"]), 4),
                        "a2_after_A1_inference": round(width_after(a2, z, A1_RESIDUAL_PASS, fit["slope"]), 4)})
        hi = lst[0]["band_hi"] if lst else None
        out[hold] = {"fit_a2_on_abs_resB_H1_z": {k: round(v, 4) if isinstance(v, float) else v for k, v in fit.items()},
                     "n_first_closures": len(lst), "band_hi": hi,
                     "over_band": [f"{x['trial']} {x['phase']}" for x in lst if x["a2_mm"] > x["band_hi"]],
                     "min_margin_mm": round(min(x["band_hi"] - x["a2_mm"] for x in lst), 4),
                     "min_margin_after_A2_inference": round(min(x["band_hi"] - x["a2_after_A2_inference"] for x in lst), 4),
                     "min_margin_after_A1_inference": round(min(x["band_hi"] - x["a2_after_A1_inference"] for x in lst), 4),
                     "over_A2_3_line_after_A2_inference": [f"{x['trial']} {x['phase']}" for x in lst
                                                           if x["a2_after_A2_inference"] > A2_FIRST_ATTEMPT_LINE],
                     "top5": sorted(lst, key=lambda x: -x["a2_mm"])[:5]}
    k7 = next(x for x in out["straddle"]["top5"] if x["trial"] == "s28153" and x["phase"] == "H2_7")
    d = dec[("s28153", "H2_7")]
    k7 = dict(k7, resA_H1_z_cube_in_A=fnum(d, "resA_H1_z"),
              reading=("A2 removes misBA_z only; A1 sides=B squares B's z (cube-in-A part included); both land under "
                       "the band on the straddle fit (INFERENCE; review F5: additive model weak, r = -0.38)"))
    stops = []
    for tid, r in sorted(recs.items()):
        if r["safe_stop"]:
            s = r["safe_stop"]
            stops.append({"trial": tid, "set": r["set"], "hold": r["hold"], "k": s["k"], "op": s["op"],
                          "reason": s["reason"], "state": s["state"]})
    return {"closures": out, "K7": k7, "safe_stops": stops,
            "d10_stop_causes_FACT_P193": {
                "A7d: drop suspected": "false positives in the E_z release (D40 RCA); fixed by C2c (P-198); D46 "
                                       "re-ran s28148 to k8 with no stop",
                "A2/I1 failed": "s28149: cube lost in carry 3 (2*pi joint-3 wrap, compiler defect); fixed by "
                                "P1/P2/P4 (P-195)"}}


def a5_cost(plans: dict, tables: Path, run_tours: list) -> dict:
    turns = read_csv("turns.csv", tables)
    out = {"run_tours": run_tours, "variants": {}}
    for v in sorted(A5_EDGES):
        ex = [tuple(e) for e in A5_EDGES[v]]
        per_plan = {}
        for tid, (tset, p, _) in plans.items():
            per_plan[tid] = sum(1 for c in plan_turns(p["steps"]) if c["edge"] in ex)
        hit = [t for t in turns if (("turn", t["A_gid"], t["B_grasp"], int(t["q"])) in ex)]
        out["variants"][v] = {
            "edges": [list(e) for e in ex],
            "excluded_turns_run_tours": sum(per_plan[t] for t in run_tours),
            "run_tours_with_excluded_turn": sum(1 for t in run_tours if per_plan[t] > 0),
            "excluded_turns_all_20_plans": sum(per_plan.values()),
            "plans_with_excluded_turn_of_20": sum(1 for n in per_plan.values() if n > 0),
            "per_plan": per_plan,
            "executed_turns_removed": len(hit),
            "executed_removed_failing": sorted(f"{t['set']} {t['trial']} {t['tag']} {t['face']} {t['core_rot_deg']}"
                                               for t in hit if t["ok_all"] != "True"),
            "executed_removed_ge_1p5": sum(1 for t in hit if float(t["core_rot_deg"]) >= NEAR),
            "executed_removed_lt_1p5": sum(1 for t in hit if float(t["core_rot_deg"]) < NEAR),
            "core_rot_removed_turns": sorted((round(float(t["core_rot_deg"]), 3) for t in hit), reverse=True)}
    allt = [t for t in turns]
    out["executed_turns_total"] = len(allt)
    out["executed_ge_1p5_total"] = sum(1 for t in allt if float(t["core_rot_deg"]) >= NEAR)
    out["note"] = ("planning cost here = turns that would have to be routed through another edge; added handoffs are "
                   "decided by dev_compile.py coverage (offline planner), not computed here")
    return out


def a3p_replan(plans: dict, variants=("tie", "tienew", "max")) -> dict:
    sys.modules["mujoco"] = None                       # any MuJoCo import now raises ImportError
    sys.path.insert(0, str(REPO / "experiments" / "D28_g4_planner"))
    sys.path.insert(0, str(REPO / "experiments" / "D51_pr2_rca"))
    import a3_coverage as A3                          # noqa: E402  (planner + D22 graph + cube_logic only)
    from rubiknetic.cube_logic.notation import parse  # noqa: E402
    B, G, start = A3.PL.load("coax")
    pilot = A3.PL.run_edges() | A3.greedy_ranks(A3.SETS_RANKS["pilot"])
    rows, tot = {}, {"compiled_receives": 0, "compiled_parallel": 0}
    for tid, (tset, p, path) in sorted(plans.items()):
        mv = parse(p["meta"]["moves"])
        comp = [tuple(s["edge"]) for s in p["steps"] if s["kind"] == "handoff"]
        base = A3.plan_cost(B, G, start, mv, *A3.VARIANTS["base"][:2], pilot)
        r = {"set": tset, "plan": path, "allowed_meta": p["meta"]["allowed"], "compiled_receives": len(comp),
             "compiled_parallel": sum(map(is_parallel, comp)),
             "pilot_base_steps_equal_compiled": bool(base) and _edges(base["steps"]) == _edges(p["steps"]),
             "pilot_base_changed_receives_vs_compiled": changed_receives(comp, _recv(base["steps"])) if base else None}
        tot["compiled_receives"] += len(comp)
        tot["compiled_parallel"] += r["compiled_parallel"]
        for v in variants:
            H, P, N = A3.VARIANTS[v]
            q = A3.plan_cost(B, G, start, mv, H, P, pilot, N, pilot)
            if q is None:
                r[v] = None
                tot.setdefault(v, {}).setdefault("unplannable", 0)
                tot[v]["unplannable"] += 1
                continue
            new = _recv(q["steps"])
            r[v] = {"receives": len(new), "parallel": sum(map(is_parallel, new)),
                    "changed_receives_vs_compiled": changed_receives(comp, new),
                    "changed_receives_vs_pilot_base": changed_receives(_recv(base["steps"]), new) if base else None,
                    "parallel_removed_vs_compiled": r["compiled_parallel"] - sum(map(is_parallel, new)),
                    "added_handoffs_vs_compiled": len(new) - len(comp)}
            t = tot.setdefault(v, {"receives": 0, "parallel": 0, "changed_receives_vs_compiled": 0,
                                   "changed_receives_vs_pilot_base": 0, "plans_changed": 0,
                                   "plans_changed_vs_pilot_base": 0, "added_handoffs": 0, "unplannable": 0})
            t["receives"] += len(new)
            t["parallel"] += r[v]["parallel"]
            t["changed_receives_vs_compiled"] += r[v]["changed_receives_vs_compiled"]
            t["plans_changed"] += int(r[v]["changed_receives_vs_compiled"] > 0)
            t["changed_receives_vs_pilot_base"] += r[v]["changed_receives_vs_pilot_base"] or 0
            t["plans_changed_vs_pilot_base"] += int((r[v]["changed_receives_vs_pilot_base"] or 0) > 0)
            t["added_handoffs"] += r[v]["added_handoffs_vs_compiled"]
        rows[tid] = r
    for v in variants:
        if v in tot:
            tot[v]["orthogonal_share"] = round(1 - tot[v]["parallel"] / tot[v]["receives"], 4)
    tot["compiled_orthogonal_share"] = round(1 - tot["compiled_parallel"] / tot["compiled_receives"], 4)
    return {"per_plan": rows, "totals": tot, "mujoco_blocked": sys.modules.get("mujoco", "x") is None,
            "note": "planner only (D51 a3_coverage.plan_cost on the pilot edge set); A3p-1 line is >= 80 % orthogonal"}


def timing(recs: dict, plans: dict) -> dict:
    per = {}
    for tid, r in sorted(recs.items()):
        p = plans[tid][1]
        tl = plan_turns(p["steps"])
        first_x = next((int(c["tag"][1:]) for c in tl if c["edge"][1].split(":")[1] in ("n-x", "n+x")), None)
        first_any = int(tl[0]["tag"][1:]) if tl else None
        per[tid] = {"set": r["set"], "hold": r["hold"], "complete": not r["safe_stop"], "wall_s": round(r["wall_s"], 1),
                    "sim_s": round(r["sim_time_s"], 2), "wall_per_sim": round(r["wall_s"] / r["sim_time_s"], 2),
                    "peak_rss_mb": r["peak_rss_mb"], "handoffs": r["handoffs_completed"],
                    "sim_at_k2": sim_at_handoff(r["stages"], 2), "sim_at_k3": sim_at_handoff(r["stages"], 3),
                    "a4_stop_K_x_only": first_x, "a4_stop_K_all": first_any,
                    "sim_at_K_plus_1_x_only": sim_at_handoff(r["stages"], first_x + 1) if first_x is not None else None,
                    "sim_at_K_plus_1_all": sim_at_handoff(r["stages"], first_any + 1) if first_any is not None else None}
    comp = [p for p in per.values() if p["complete"] and p["set"] == "PR2"]
    ratios = [p["wall_per_sim"] for p in per.values()]
    d46 = {}
    for k, f in D46.items():
        t = json.loads(f.read_text(encoding="utf-8"))
        d46[k] = {"wall_s": round(t["wall_s"], 1), "sim_s": round(t["sim_time_s"], 2),
                  "wall_per_sim": round(t["wall_s"] / t["sim_time_s"], 2), "handoffs": t["handoffs_completed"]}
    cl = json.loads(COMPILE_LOG.read_text(encoding="utf-8"))
    cs = [x["s"] for x in cl["records"]]
    return {"per_tour": per,
            "pr2_complete_tour_wall_h": {"n": len(comp), "min": round(min(p["wall_s"] for p in comp) / 3600, 2),
                                         "mean": round(sum(p["wall_s"] for p in comp) / len(comp) / 3600, 2),
                                         "max": round(max(p["wall_s"] for p in comp) / 3600, 2)},
            "wall_per_sim_all16": {"min": min(ratios), "max": max(ratios), "mean": round(sum(ratios) / len(ratios), 2)},
            "peak_rss_mb_max": max(p["peak_rss_mb"] for p in per.values()),
            "d46": d46,
            "compile_pr2_per_plan_s": {"n": len(cs), "min": min(cs), "mean": round(sum(cs) / len(cs), 1), "max": max(cs),
                                       "workers": cl["meta"]["workers"], "runtime_s": cl["meta"]["runtime_s"]},
            "sim_at_k3_range": [min(p["sim_at_k3"] for p in per.values() if p["sim_at_k3"]),
                                max(p["sim_at_k3"] for p in per.values() if p["sim_at_k3"])]}


def decide_scenarios() -> list:
    """decide.py on the outcome combinations the records make most plausible (D51's stated predictions where it made
    one: C5b 'cause 1 + half-turn push' R8, Q4 'drag' R11, Q2 'rigid' S1; Q3 R13 from 'cause 1 is the better-supported
    explanation for t2'), crossed with every X4 row (R1/R2/R3) and every C5 row (R4/R5/R6), which D51 did not
    predict."""
    import decide as DD
    out = []
    for x4 in ("R1", "R2", "R3"):
        for c5 in ("R4", "R5", "R6"):
            fired = [x4, c5, "R8", "R11", "R13", "S1"]
            res = DD.decide(fired)
            out.append({"fired": fired, "order": [f"{o['family']} {o['variant']} ({o['as']}: {','.join(o['events'])})"
                                                  for o in res["order"]],
                        "events_without_candidate": res["events_without_candidate"]})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--records-pr2", default=REC_PR2)
    ap.add_argument("--records-d10", default=REC_D10)
    ap.add_argument("--tables", default=str(TABLES))
    ap.add_argument("--replan", action="store_true", help="A3p: planner only, MuJoCo import blocked")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out_p = Path(a.out).resolve()
    if any(x in out_p.parts for x in ("pilot_r2", "pilot_r3", "pilot_d10", "E9_scored_g4")):
        raise SystemExit(f"REFUSED: --out {out_p} is under a pilot / E9 folder")
    tables = Path(a.tables)
    plans = load_plans()
    recs = load_records(Path(a.records_pr2), Path(a.records_d10))
    run_tours = sorted(recs)
    res = {"label": "UNSCORED; records only; FACT unless a key says inference/assumption; no MuJoCo",
           "inputs": {"tables": str(tables), "records": [a.records_pr2, a.records_d10],
                      "plans": {k: v[2] for k, v in sorted(plans.items())}},
           "turn_events": turn_events(tables, plans), "stops": stop_events(tables, recs),
           "A5": a5_cost(plans, tables, run_tours), "timing": timing(recs, plans),
           "decide_scenarios": decide_scenarios()}
    if a.replan:
        res["A3p"] = a3p_replan(plans)
    out_p.write_text(json.dumps(res, indent=1, default=float) + "\n", encoding="utf-8")
    for e in res["turn_events"]:
        c = e["candidates"]
        print(f"{e['tier']:13s} {e['set']} {e['trial']} {e['tag']:4s} {e['move']:3s} {e['class']:10s} "
              f"core {e['core_rot_deg']:.3f} r0 {e['pre_turn_resA']['norm']:.2f} "
              f"(y {e['pre_turn_resA']['y_pad_normal']:+.2f} z {e['pre_turn_resA']['z_face_axis']:+.2f}) "
              f"across {e['along_across_X3']['across']:.2f} "
              f"Bcarried_y {(e['handover_chain_inference'] or {}).get('A_pad_normal_y', {}).get('B_abs_residual_at_Nm1')} "
              f"Bcage_y {(e['handover_chain_inference'] or {}).get('A_pad_normal_y', {}).get('B_cage_could_square')} "
              f"A5 {c['A5']['excluded_by']} A4x {c['A4']['in_scope_x_only']}")
    print("wrote", out_p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
