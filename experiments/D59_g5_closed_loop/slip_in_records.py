"""D59 revision 7: how far did the cube really slip in the grippers in G4's 26 pilot tours, and which of it can the cameras' slip check see? (DEVELOPMENT; UNSCORED; 2026-12-24)

  PYTHONPATH=src python -B slip_in_records.py --records DIR [DIR ...]      DIR: ``results/D10``, ``PR2``, ``PR3`` (s*.json). Only read. Prints JSON (saved as results/slip_in_records.json). No MuJoCo

Source: ``phase_end_core_pose`` of the records: the pose of the cube's core in arm A's and arm B's gripper frame at the end of every phase, from the simulator, unrounded. It is what the check would
measure with perfect cameras. Check points, grasps and holders: D54's schedule for the plan of the tour (the same phase names). Core, not outer pieces: a camera sees the pieces, which lie within the
lattice residual (about 1 degree) of the core. Values at the ends of phases: a slip that goes back within a phase is not seen.

s28149 lost the cube during a carry (it fell metres); its rows after that are listed apart.

Slip between two moments of one grasp: movement of the core's centre (mm) and rotation (degrees), as in ``perception/slip.change``.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.modules["mujoco"] = None
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import carry_counts as CC  # noqa: E402
import loop_monitor as L  # noqa: E402
from rubiknetic.cube_logic import GeometricCube  # noqa: E402
from rubiknetic.g5_motion.schedule import build_schedule  # noqa: E402
from rubiknetic.perception import slip as SL  # noqa: E402
from rubiknetic.perception.facelets import from_geometric  # noqa: E402

SOLVED = "".join(from_geometric(GeometricCube()))
KIND = {"C": "carry", "T": "turn"}


def pose(rec: dict, phase: str, holder: str):
    p = rec["phase_end_core_pose"][phase][holder]
    return np.array(p["R"]), np.array(p["p_mm"]) / 1e3


def intervals(rec: dict, plan: dict) -> list[dict]:
    """One row per stretch of a grasp: what happened, whether the check sees it, the slip in it, and the slip since the grasp's reference."""
    s = build_schedule({"ops": plan["ops"], "steps": plan["steps"], "fail": None}, SOLVED)
    where, there, out = L.grasp_numbers(s), rec["phase_end_core_pose"], []
    seq = [p for p in s.phases if p.name in there]
    ops = {c.phase: c for c in s.candidates}
    angles = [CC.angle(x) for x in plan["steps"] if x["kind"] == "reorient"]
    carried, state = -1, None                                      # state: the grasp we are in
    for p in seq:
        fam = p.family
        if fam in L.RELEASED or state is None:                     # the giver has let go: the grasp begins here
            if state is not None:
                state = close(state, out)
            g, holder = where.get(p.name) or next((where[q.name] for q in seq[seq.index(p):] if q.name in where))
            state = {"grasp": g, "holder": holder, "last": pose(rec, p.name, holder), "ref": None, "what": "after the grasp began, before its first check", "turned": 0, "rows": [], "at": p.name}
            if p.name not in ops or ops[p.name].o_point is None:
                continue
        if fam == "C2_carry" or p.name.startswith("C2_carry"):
            carried += 1
            state["turned"] = angles[carried]
            state["what"] = "carry"
        elif p.name.startswith("TURN"):
            state["what"] = "turn"
        now = pose(rec, p.name, state["holder"])
        state["now"], state["now_at"] = now, p.name
        c = ops.get(p.name)
        if c is not None and c.o_point is not None:
            mm, deg = SL.change(state["last"], now)
            row = {"grasp": state["grasp"], "holder": state["holder"], "phase": p.name, "what": state["what"], "mm": mm, "deg": deg, "carry_deg": state["turned"] if state["what"] == "carry" else 0}
            row["since_stand"] = None if state.get("stand") is None or state["what"] == "carry" else SL.change(state["stand"], now)      # revision 7: a carry begins a new reference
            if row["since_stand"] is None:
                state["stand"] = now
            if state["ref"] is None:
                state["ref"] = now
                row["since_reference"] = None
            else:
                row["since_reference"] = SL.change(state["ref"], now)
                state["across"] = state.get("across", 0) + (state["what"] == "carry")
                row["across_a_carry"] = bool(state["across"])
            out.append(row)
            state["last"], state["what"] = now, "standing"
    close(state, out)
    return out


def close(state: dict, out: list) -> None:
    """From the last check of a grasp to the end of the phase before the giver lets go: re-centring, the receiver's coming and closing."""
    if "now" in state and state["now_at"] != "HOLD_end":
        mm, deg = SL.change(state["last"], state["now"])
        out.append({"grasp": state["grasp"], "holder": state["holder"], "phase": state["now_at"], "what": "after the last check, until the giver lets go", "mm": mm, "deg": deg, "carry_deg": 0,
                    "since_reference": None if state["ref"] is None else SL.change(state["ref"], state["now"]), "unseen": True})


def stats(rows: list) -> dict:
    a = np.array([[r["mm"], r["deg"]] for r in rows]) if rows else np.zeros((0, 2))
    if not len(a):
        return {"n": 0}
    return {"n": len(a), "mm_smallest": round(float(a[:, 0].min()), 2), "mm_median_p95_max": [round(float(x), 2) for x in (np.median(a[:, 0]), np.percentile(a[:, 0], 95), a[:, 0].max())],
            "deg_median_p95_max": [round(float(x), 2) for x in (np.median(a[:, 1]), np.percentile(a[:, 1], 95), a[:, 1].max())],
            "over_allowed_1mm_2deg": int(((a[:, 0] > 1) | (a[:, 1] > 2)).sum()), "over_flag_1.5mm_3deg": int(((a[:, 0] > 1.5) | (a[:, 1] > 3)).sum()),
            "harmful_2mm_4deg": int(((a[:, 0] >= 2) | (a[:, 1] >= 4)).sum())}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", type=Path, nargs="+", required=True)
    rows, tours = [], []
    for d in ap.parse_args().records:
        for f in sorted(d.glob("s*.json")):
            rec = json.loads(f.read_bytes())
            got = intervals(rec, json.loads(Path(rec["plan"]).read_bytes()))
            for r in got:
                r.update(tour=rec["trial_id"], hold=rec["hold"], stop=(rec["safe_stop"] or {}).get("reason"))
            rows += got
            tours.append(rec["trial_id"])
    lost = [r for r in rows if max(r["mm"], *(r.get("since_reference") or (0,))) > 1000]
    rows = [r for r in rows if r not in lost]
    out = {"tours": len(tours), "the cube was lost": sorted({(r["tour"], r["phase"]) for r in lost})}
    for h in ("A", "B"):
        out[f"arm {h}"] = {w: stats([r for r in rows if r["holder"] == h and r["what"] == w]) for w in dict.fromkeys(r["what"] for r in rows if r["holder"] == h)}
        seen = [r for r in rows if r["holder"] == h and r["since_reference"] and not r.get("unseen")]
        for name, some in (("since the reference, all checks", seen), ("since the reference, across a carry", [r for r in seen if r.get("across_a_carry")]), ("since the reference, no carry between", [r for r in seen if not r.get("across_a_carry")])):
            out[f"arm {h}"][name] = stats([dict(r, mm=r["since_reference"][0], deg=r["since_reference"][1]) for r in some])
    held = sorted({(r["tour"], r["hold"]) for r in rows if r["tour"] not in {x["tour"] for x in lost}})
    for name, key in (("reference: first check of the grasp, usual slide not taken off (until revision 6)", "since_reference"), ("reference: also after every carry (fallback of revision 7, off)", "since_stand")):
        some = [r for r in rows if r["holder"] == "A" and r.get(key) and not r.get("unseen")]
        flagged = [r for r in some if r[key][0] > 1.5 or r[key][1] > 3]
        out[f"perfect cameras, {name}"] = {
            "comparisons": len(some), "per_tour": round(len(some) / len(tours), 1), "flags": len(flagged), "tours_without_a_lost_cube": len(held),
            "tours_stopped_for_nothing": sorted({r["tour"] for r in flagged}), "of_them_c1": f"{len({r['tour'] for r in flagged if r['hold'] == 'c1'})} of {sum(h == 'c1' for _, h in held)}",
            "harmful_by_the_plan": len([r for r in some if r[key][0] >= 2 or r[key][1] >= 4]), "largest_mm_deg": [round(max(r[key][i] for r in some), 2) for i in (0, 1)]}
    big = sorted((r for r in rows if r["mm"] > 1 or r["deg"] > 2), key=lambda r: -max(r["mm"] / 2, r["deg"] / 4))
    out["largest_single_stretches"] = [{k: (round(v, 2) if isinstance(v, float) else [round(x, 2) for x in v] if isinstance(v, tuple) else v) for k, v in r.items()} for r in big[:8]]
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
