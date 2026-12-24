"""D59 revision 8: is the slide in a carry regular enough to be part of the slip reference? (DEVELOPMENT; UNSCORED; 2026-12-24). No MuJoCo, no picture.

  PYTHONPATH=src python -B carry_slide_study.py --records D10 PR2 PR3 [--write]      folders with s*.json, only read. Prints JSON; --write also saves results/expected_slide.json (from all tours)

  1. table of the slides from one part of the tours, tested on the other part, both ways
  2. false flags per tour on the recorded poses of the cube in the gripper, with the camera's own error added: noise of one pose as in D47 step 18 (measured on rendered pictures; also twice that),
     and a constant error ``E`` of the calibration in the room, at the cube (0.35 mm and 0.41 degrees: the plan's limit; 0.10 mm and 0.12 degrees: the line proposed for S1), in random directions
  3. a further slip of a given size in a carry, along each axis of the gripper: how often it is flagged at the first look after the carry

Every tour is judged with a table from which it is left out. s28149 is judged up to the carry in which it lost the cube.
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import json
import sys
from pathlib import Path

sys.modules["mujoco"] = None
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import expected_slide as X  # noqa: E402
import loop_monitor as L  # noqa: E402
import slip_in_records as S  # noqa: E402
from rubiknetic.g5_motion.schedule import build_schedule  # noqa: E402
from rubiknetic.perception import slip as SL  # noqa: E402

START_R = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float)
FLAG = (1.5, 3.0)
DRAWS = 60


def looks(rec: dict, plan: dict) -> list[list[dict]]:
    """For every grasp of arm A its check points: pose of the cube in the gripper (true) and direction of the gripper."""
    s = build_schedule({"ops": plan["ops"], "steps": plan["steps"], "fail": None}, S.SOLVED)
    where, there = L.grasp_numbers(s), rec["phase_end_core_pose"]
    points = {c.phase for c in s.candidates if c.o_point is not None}
    carries, R, out = [x for x in plan["steps"] if x["kind"] == "reorient"], START_R, {}
    for p in s.phases:
        if p.name not in there:
            continue
        carried = p.name.split("#")[0] == "C2_carry"
        if carried:
            R = np.array(carries.pop(0)["R_after"], float)
        if p.name in points and where[p.name][1] == "A":
            q = S.pose(rec, p.name, "A")
            lost = bool(np.linalg.norm(q[1]) > 0.5)                               # the cube is no longer in the gripper
            Rg = R @ q[0].T                                                       # the cube's direction is known from the plan (a turn moves a layer, not the core)
            out.setdefault(where[p.name][0], []).append({"phase": p.name, "carried": carried, "cube": q, "gripper": (Rg, np.array([0.5, 0, 0.3]) - Rg @ np.array([0, 0, q[1][2]])), "lost": lost})
            if lost:
                break
    return list(out.values())


def slides(tours: dict) -> list[dict]:
    out = []
    for tid, grasps in tours.items():
        for g in grasps:
            for a, b in zip(g[:-1], g[1:]):
                if b["carried"]:
                    d = b["cube"][0] @ a["cube"][0].T
                    v = np.array([d[2, 1] - d[1, 2], d[0, 2] - d[2, 0], d[1, 0] - d[0, 1]])
                    out.append({"lost": b.get("lost", False), "tour": tid, "phase": b["phase"], "kind": X.Table.kind(a["gripper"], b["gripper"]), "mm": 1e3 * (b["cube"][1] - a["cube"][1]),
                                "deg": v / max(np.linalg.norm(v), 1e-12) * X.angle_deg(d)})
    return out


def table(rows: list[dict]) -> dict:
    out = {}
    for k in sorted({r["kind"] for r in rows}):
        a = [r for r in rows if r["kind"] == k]
        mm, deg = np.array([r["mm"] for r in a]), np.array([r["deg"] for r in a])
        out[k] = {"carries": len(a), "tours": len({r["tour"] for r in a}), "slide_mm": mm.mean(0).round(3).tolist(), "turn_deg": deg.mean(0).round(3).tolist(), "sd_mm": mm.std(0).round(3).tolist(),
                  "sd_deg": deg.std(0).round(3).tolist(), "farthest_from_mean_mm_deg": [round(float(np.linalg.norm(x - x.mean(0), axis=1).max()), 2) for x in (mm, deg)],
                  "smallest_and_largest_mm": [round(float(f(np.linalg.norm(mm, axis=1))), 2) for f in (np.min, np.max)]}
    return out


def tested(fit_on: list, on: list) -> dict:
    t = X.Table(table(fit_on))
    known = [r for r in on if r["kind"] in t.rows]
    off = np.array([[np.linalg.norm(r["mm"] - t.rows[r["kind"]][0]), np.linalg.norm(r["deg"] - t.rows[r["kind"]][1])] for r in known])
    axes = np.abs([r["mm"] - t.rows[r["kind"]][0] for r in known]).max(0)
    return {"carries": len(on), "of_a_kind_not_in_the_table": len(on) - len(known), "beside_the_expected_mm_median_95_most": np.percentile(off[:, 0], [50, 95, 100]).round(2).tolist(),
            "deg_median_95_most": np.percentile(off[:, 1], [50, 95, 100]).round(2).tolist(), "most_along_x_y_z_mm": axes.round(2).tolist()}


# ---- the camera's own error -------------------------------------------------------------------------------------------------------------------------------
@functools.cache
def noise() -> dict:
    return json.loads((Path(__file__).resolve().parents[1] / "D47_g5_perception/results_step18_slip.json").read_text())["noise"]


def seen(look: dict, e_mm, e_deg, sd_mm, sd_deg, rng, extra=(np.zeros(3), np.zeros(3))):
    """The pose of the cube in the gripper that the cameras would give: truth, a further slip (gripper frame), noise and a constant error (room)."""
    Rg, _ = look["gripper"]
    R, t = X.rotation(extra[1]) @ look["cube"][0], look["cube"][1] + extra[0] * 1e-3
    return X.rotation(Rg.T @ (e_deg + rng.normal(size=3) * sd_deg)) @ R, t + Rg.T @ (e_mm + rng.normal(size=3) * sd_mm) * 1e-3


def unit(rng):
    v = rng.normal(size=3)
    return v / np.linalg.norm(v)


def flags(grasps, tab, method: str, e: tuple, twice: float, rng, slip=None) -> tuple[int, int, bool | None]:
    """(false flags, checks without an answer, was the slip found at the first look after its carry). ``slip``: (number of the carry, mm, deg), stays until the grasp ends."""
    n = noise()
    sm, sd = twice * np.array(n["sd_mm"]), twice * np.array(n["sd_deg"])
    em, ed = unit(rng) * e[0], unit(rng) * e[1]
    count = blank = 0
    found, carry = None, -1
    for g in grasps:
        ref, way, extra = None, [], (np.zeros(3), np.zeros(3))
        for x in g:
            carry += x["carried"]
            hit = slip is not None and x["carried"] and carry == slip[0]
            if hit:
                extra = (np.array(slip[1], float), np.array(slip[2], float))
            q = seen(x, em, ed, sm, sd, rng, extra)
            if ref is None or (method == "new reference" and x["carried"]):
                ref, way = q, [x["gripper"]]
                if hit:
                    return count, blank, False
                continue
            way.append(x["gripper"])
            want = ref if method == "old" else tab.moved_reference(ref, way)
            if want is None:
                blank += 1
                if hit:
                    return count, blank, None
                continue
            mm, deg = SL.change(want, q)
            over = mm > FLAG[0] or deg > FLAG[1]
            if hit:
                return count, blank, over
            count += over
    return count, blank, found


def h8(rows: list[dict]) -> dict:
    """What the old check would have done to H8. In a G5 tour the cameras see only the second part: G4's plan that undoes three hidden turns (100 made-up ones). How the gripper is rolled is the
    compiler's choice; it is drawn as often as the records show it for that step, and in the first grasp it is known. Only stops for slip count here, nothing else."""
    from math import comb

    from planner_adapter import FrozenPlanner
    from rubiknetic.cube_logic import invert, random_scramble
    planner, rng = FrozenPlanner(), np.random.default_rng([59, 8, 3])
    by_step = {}
    for r in rows:
        a, b = r["kind"].split(">")
        by_step.setdefault((a[:2], b[:2]), []).append(r)
    approach = {"n-x": "+x", "n+x": "-x", "n-y": "+y", "n+y": "-y", "n+z": "-z", "n-z": "+z"}
    plans = [planner.plan(invert(random_scramble(3, 886000 + i)), list(planner.starts)[0])["steps"] for i in range(100)]
    n, out = noise(), {}
    for name, e in (("perfect cameras", None), ("E 0.35 mm (the plan's limit)", (0.35, 0.41))):
        bad = total = 0
        for steps in plans:
            for _ in range(20):
                em, flag, g, sum_mm, first = np.zeros(3) if e is None else unit(rng) * e[0], False, None, np.zeros(3), True
                for s in steps:
                    if s["kind"] == "handoff":
                        sum_mm, first, g = np.zeros(3), False, None
                    elif s["kind"] == "reorient":
                        a, b = (approach[x.split(":")[1]] for x in s["edge"][2:])
                        some = [r for r in by_step[a, b] if not first or g is not None or r["kind"].startswith("+x+y")]
                        r = some[rng.integers(len(some))]
                        sum_mm, g = sum_mm + r["mm"], r["kind"]
                        turned = np.eye(3) if e is None else _towards(r["kind"])
                        err = turned @ em - em if e else np.zeros(3)
                        jitter = np.zeros(3) if e is None else np.sqrt(2) * rng.normal(size=3) * n["sd_mm"]
                        flag |= bool(np.linalg.norm(sum_mm + err + jitter) > FLAG[0])
                bad, total = bad + flag, total + 1
        q = 1 - bad / total
        out[name] = {"tours_stopped_for_the_usual_slide_of_100": round(100 * bad / total, 1), "chance_of_10_of_12_of_100": round(100 * sum(comb(12, k) * q ** k * (1 - q) ** (12 - k) for k in (10, 11, 12)), 1)}
    return {"carries_per_second_plan": round(float(np.mean([sum(s["kind"] == "reorient" for s in p) for p in plans])), 2), **out}


def _towards(kind: str) -> np.ndarray:
    """The turn of the gripper of this kind of carry, seen from the gripper."""
    axis = lambda s: np.eye(3)["xyz".index(s[1])] * (1 if s[0] == "+" else -1)  # noqa: E731
    R = [np.column_stack([np.cross(axis(x[2:]), axis(x[:2])), axis(x[2:]), axis(x[:2])]) for x in kind.split(">")]
    return R[1].T @ R[0]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", type=Path, nargs="+", required=True)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--repo", type=Path, default=X.REPO, help="checkout with the robot model, for the settings that the table names")
    a = ap.parse_args()
    tours, part, hold = {}, {}, {}
    for d in a.records:
        for f in sorted(d.glob("s*.json")):
            rec = json.loads(f.read_bytes())
            tours[rec["trial_id"]], part[rec["trial_id"]], hold[rec["trial_id"]] = looks(rec, json.loads(Path(rec["plan"]).read_bytes())), d.name, rec["hold"]
    rows = [r for r in slides(tours) if not r["lost"]]                             # a carry that lost the cube is no usual slide
    tours = {t: [[x for x in y if not x["lost"]] for y in g] for t, g in tours.items()}
    of = lambda *p: [r for r in rows if part[r["tour"]] in p]  # noqa: E731
    out = {"tours": len(tours), "carries": len(rows), "smallest_slide_mm": round(min(float(np.linalg.norm(r["mm"])) for r in rows), 2), "largest_slide_mm": round(max(float(np.linalg.norm(r["mm"])) for r in rows), 2),
           "outward_along_the_approach_axis": int(sum(r["mm"][2] > 0 for r in rows)), "table_from_D10_and_PR2_tested_on_PR3": tested(of("D10", "PR2"), of("PR3")),
           "table_from_PR3_tested_on_D10_and_PR2": tested(of("PR3"), of("D10", "PR2"))}
    tabs = {t: X.Table(table([r for r in rows if r["tour"] != t])) for t in tours}
    errors = {"no error": ((0, 0), 0), "E 0.10 mm": ((0.10, 0.12), 1), "E 0.35 mm (the plan's limit)": ((0.35, 0.41), 1), "E 0.35 mm, noise twice": ((0.35, 0.41), 2)}
    out["tours_with_a_false_flag_of_100"] = {}
    for method in ("old", "expected slide", "new reference"):
        for name, (e, twice) in errors.items():
            rng, got, blanks = np.random.default_rng([59, 8, 1]), {}, 0
            for t, g in tours.items():
                r = [flags(g, tabs[t], method, e, twice, rng) for _ in range(DRAWS if twice else 1)]
                got[t], blanks = np.mean([x[0] > 0 for x in r]), blanks + r[0][1]
            c1 = [v for t, v in got.items() if hold[t] == "c1"]
            out["tours_with_a_false_flag_of_100"][f"{method}; {name}"] = {"all": round(100 * float(np.mean(list(got.values()))), 1), "c1": round(100 * float(np.mean(c1)), 1), "checks_without_an_answer": blanks}
    out["found_of_100"] = {}
    jobs = [(t, [y], k) for t, g in tours.items() for y in g for k in range(sum(x["carried"] for x in y))]          # only the grasp in which the slip happens
    for name in ("E 0.10 mm", "E 0.35 mm (the plan's limit)"):
        (e, twice), res = errors[name], {}
        for axis in range(6):
            for sign in (1, -1):
                row = {}
                for size in ((1.5, 2.0, 2.25, 2.5, 3.0) if axis < 3 else (3.0, 4.0, 4.5, 5.0)):
                    rng, v = np.random.default_rng([59, 8, 2, axis, sign > 0]), sign * size * np.eye(3)[axis % 3]
                    got = [flags(y, tabs[t], "expected slide", e, twice, rng, (k, v if axis < 3 else 0 * v, v if axis >= 3 else 0 * v))[2] for t, y, k in jobs for _ in range(3)]
                    got = [x for x in got if x is not None]
                    row[str(size)] = round(100 * float(np.mean(got)), 1)
                res[("+" if sign > 0 else "-") + "xyz"[axis % 3] + (" mm" if axis < 3 else " deg")] = row
        out["found_of_100"][name] = res
    out["H8_with_the_old_check"] = h8(rows)
    if a.write:
        old = json.loads(X.TABLE.read_text()) if X.TABLE.exists() else {}
        X.TABLE.write_text(json.dumps({**{k: v if not k.endswith("_blobs") else old.get(k, [v]) for k, v in X.settings_now(a.repo).items()}, "records_sha256": {f.stem: hashlib.sha256(f.read_bytes()).hexdigest()
                                       for d in a.records for f in sorted(d.glob("s*.json"))}, "note": "usual slide of the cube in arm A's gripper in a carry, gripper frame; from the records of " + ", ".join(sorted(set(part.values()))) + "; DEVELOPMENT",
                                       "tours": sorted(tours), "kinds": table(rows)}, indent=1) + "\n", newline="\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
