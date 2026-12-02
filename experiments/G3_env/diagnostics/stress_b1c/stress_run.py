"""B1c stress map (UNSCORED; P-164; cells, seeds and selection rule frozen in FROZEN.md before any map seed).

Imports ../squaring/fresh_check_b1c/fresh_run.py (P-162, frozen there; not edited) for its arms, its FreshArm (start
sequence, t0 record, void screening) and its void rule. Two stress axes:

  dist<F>  external disturbance on ARM A (a robot body, never a cube body): in every move, one half-sine force pulse of
           peak F newtons and 0.2 s duration on arm A's gripper base (`xarm_gripper_base_link`, at its centre of mass,
           no torque), during arm B's roll (phase P5). Direction (uniform on the sphere) and onset (uniform within P5,
           the pulse fully inside it) come from the stream [7, seed, move index] only, so a seed sees the same pulses at
           every level and in both arms; only the peak changes. The force goes through the audited, logged channel
           AuditedSim.set_test_wrench (allow_test_wrench set after t0); every write is in sim.wrench_log and summarised in
           the record. The cube's start and moves are the P-148 draw (episode_spec(seed)).
  mis<m>   misalignment slice: the P-148 draw with the bound m fixed (each face U(-m, m) from the same stream [5, seed]:
           the first draw, P-148's m, is consumed and discarded, so the face values are the P-148 ones scaled to m).

Usage (WSL): python stress_run.py --cell dist10|...|mis8|ref --arm base|b1c --seed S [--out DIR]
Output: runs/<cell>_<arm>_<seed>.json (skipped if it exists).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import traceback
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "squaring" / "fresh_check_b1c"))
import fresh_run as FR  # noqa: E402  (imports sq_run and of_run; SQR.SquareArm is of_run.Cage2Arm)

SQR, RA, TR = FR.SQR, FR.RA, FR.TR
PULSE_S = 0.2
DIST_BODY = "xarm_gripper_base_link"          # arm A (arm B's bodies carry the "B_" prefix)
CELLS = {**{f"dist{F}": ("dist", float(F)) for F in (10, 20, 40, 80, 160)},
         **{f"mis{m}": ("mis", float(m)) for m in (7, 8)},
         # bisection cells (FROZEN.md §4 rule 3 only): geometric means of adjacent force levels, midpoints of the
         # misalignment levels; run only if rule 3 allows them
         **{f"dist{F}": ("dist", float(F)) for F in (14, 28, 57, 113)},
         **{f"mis{m}": ("mis", float(m)) for m in ("6.5", "7.5")},
         "ref": ("ref", 0.0)}                  # validation only (P-148 draw, no disturbance); not a map cell


def spec_for(cell: str, seed: int) -> dict:
    spec = SQR.RR.episode_spec(seed)
    kind, x = CELLS[cell]
    if kind == "mis":
        rng = np.random.default_rng([5, int(seed)])
        rng.uniform(3.0, 6.0)                                  # P-148's m: consumed, not used
        spec["overrides"]["misalign_override"] = {f: float(rng.uniform(-x, x)) for f in ("U", "D", "F", "B", "L", "R")}
        spec["mis_bound_deg"] = x
    spec["cell"] = cell
    return spec


def pulse_plan(seed: int, mi: int) -> tuple[np.ndarray, float]:
    rng = np.random.default_rng([7, int(seed), int(mi)])
    u = rng.normal(size=3)
    return u / np.linalg.norm(u), float(rng.uniform())


class DistArm(FR.FreshArm):
    PEAK_N = 0.0
    SEED = None

    def __init__(self, *a, **k):
        self._dist_ready = False
        super().__init__(*a, **k)                 # start sequence to t0; raises VoidAtT0 for a void start
        self.dist_body = self.m.body(DIST_BODY).id
        assert self.dist_body == self.baseA, "the disturbance body must be arm A's gripper base"
        self.dist_log: list[dict] = []
        self._dist_cur = np.zeros(6)
        if DistArm.PEAK_N > 0:
            self.sim.allow_test_wrench = True     # after t0: the start sequence ran with the audit exception off
            self._dist_ready = True

    def impedance(self) -> None:
        super().impedance()                       # G3TwoArm: phase update (_advance), then arm B's controller
        if not self._dist_ready:
            return
        w6 = np.zeros(6)
        mv = self._mv
        if mv is not None and self._phase in RA.WINDOW and "bounds" in mv and mv.get("w") is not None:
            mi = len(self.moves_log)                # moves finished so far = index of this move
            lo, hi = mv["bounds"]["P5"]
            n = self.secs(PULSE_S)
            u, frac = pulse_plan(DistArm.SEED, mi)
            onset = lo + int(round(frac * max(0, hi - lo - n)))
            j = (mv["w"] - 1) - onset              # window step of the coming simulation step
            if 0 <= j < n:
                w6[:3] = DistArm.PEAK_N * np.sin(np.pi * (j + 0.5) / n) * u
                if j == 0:
                    self.dist_log.append({"move_index": mi, "onset_w": onset, "P5": [lo, hi], "n": n,
                                          "dir": u.round(6).tolist(), "t_s": float(self.d.time)})
        if not np.array_equal(w6, self._dist_cur):
            self.sim.set_test_wrench(self.dist_body, w6)
            self._dist_cur = w6

    def dist_summary(self) -> dict:
        wl = self.sim.wrench_log
        bodies = sorted({e["body"] for e in wl})
        peak = max((float(np.linalg.norm(e["wrench"][:3])) for e in wl), default=0.0)
        tmax = max((float(np.linalg.norm(e["wrench"][3:])) for e in wl), default=0.0)
        return {"pulses": self.dist_log, "n_wrench_writes": len(wl), "bodies": bodies,
                "body_names": [self.m.body(b).name for b in bodies], "peak_force_N": peak, "max_torque_Nm": tmax,
                "last_wrench_zero": (not wl) or not any(wl[-1]["wrench"])}


def reachable(rec: dict) -> bool | None:
    """P-164 / FROZEN.md §4: a failure counts as one arm B can reach when it is a turn failure only: every reason is a
    per-move check, a per-move core slip, the final state or a trial total; no guard stop, integrity, magnet-validity,
    start or approach reason. None for a pass."""
    if rec.get("g2_pass"):
        return None
    turn = re.compile(r"^(move \d+ \S+: |final state does not match|total core |a cubie is misaligned)")
    rs = rec.get("fail_reasons") or ["no reasons"]
    return all(turn.match(r) for r in rs) and not any("guard stop" in r for r in rs)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cell", choices=tuple(CELLS), required=True)
    ap.add_argument("--arm", choices=("base", "b1c"), required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", default=str(HERE / "runs"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(exist_ok=True)
    f = out / f"{a.cell}_{a.arm}_{a.seed}.json"
    if f.exists():
        print("SKIP_EXISTS", f.name)
        return
    SQR.SQ.clear()
    SQR.SQ.update(FR.FROZEN_ARMS[a.arm])
    spec = spec_for(a.cell, a.seed)
    kind, x = CELLS[a.cell]
    DistArm.PEAK_N, DistArm.SEED = (x if kind == "dist" else 0.0), a.seed
    FR.FreshArm.ABORT_IF_VOID, FR.FreshArm.T0 = True, None
    RA.G3TwoArm = DistArm
    rec, err, arm = None, None, None
    t = time.perf_counter()
    try:
        rec, arm = RA.run_trial(spec["moves"], a.seed, RA.ZeroResidual(), overrides=spec["overrides"], trace=False,
                                seed_block="pilot")
    except FR.VoidAtT0:
        pass
    except Exception as e:  # noqa: BLE001  (harness exception: void, recorded)
        err = f"{type(e).__name__}: {e}\n{traceback.format_exc()[-1500:]}"
    t0 = FR.FreshArm.T0
    void = bool(err) or t0 is None or bool(t0["void_reasons"])
    res = {"seed": a.seed, "arm": a.arm, "cell": a.cell, "arm_params": FR.FROZEN_ARMS[a.arm], "spec": spec,
           "void": void, "harness_error": err, "t0": t0, "wall_s": None}
    if rec is not None:
        res.update({"g2_pass": rec.get("pass"), "fail_reasons": rec.get("fail_reasons"),
                    "per_move": [{k: v for k, v in pm.items() if not isinstance(v, (dict, list))}
                                 for pm in rec["per_move"]],
                    "guard_stops": [pm.get("jam_stop") for pm in rec["per_move"] if pm.get("jam_stop") is not None],
                    "trial": {k: v for k, v in rec.get("trial", {}).items()
                              if k in ("core_rot_total_deg", "core_slip_total_mm", "residual_end_deg")},
                    "aborted": rec.get("aborted"), "audit_violations": rec.get("audit_violations"),
                    "numerical_failures": rec.get("numerical_failures")})
        res["reachable_failure"] = reachable(res)
    if arm is not None and hasattr(arm, "dist_summary"):
        res["disturbance"] = dist = arm.dist_summary()
        if kind == "dist" and not void:
            assert dist["body_names"] == [DIST_BODY], dist["body_names"]
            assert len(dist["pulses"]) == len(res["per_move"]), (dist["pulses"], len(res["per_move"]))
            assert dist["last_wrench_zero"] and dist["max_torque_Nm"] == 0.0
        if kind in ("mis", "ref"):
            assert dist["n_wrench_writes"] == 0
    res["wall_s"] = time.perf_counter() - t
    f.write_text(json.dumps(res, indent=1, default=float))
    print("STRESS_DONE", f.name, json.dumps({"void": void, "err": bool(err), "pass": res.get("g2_pass"),
                                             "reach": res.get("reachable_failure"),
                                             "rot": [round(p["core_rot_deg"], 2) for p in res.get("per_move", [])],
                                             "peakF": (res.get("disturbance") or {}).get("peak_force_N")}))


if __name__ == "__main__":
    main()
