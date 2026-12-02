"""CMA-ES authority oracle on dist57 (UNSCORED; P-164 (2); FROZEN.md §4): ONE evaluation run.

B1c at dist57 (../stress_b1c/stress_run.py, imported and not edited: DistArm, spec_for, pulse_plan, reachable) plus the
oracle's residual on arm B: per move k, theta_k = (c_k, p_k) in R^12; at every window decision the action is
clip(c_k + p_k * [decision is a pulse decision], -1, 1), the pulse decisions being floor(onset/100) ..
floor((onset + n)/100) + 1 with onset and n computed exactly as DistArm.impedance (the arm's own P5 bounds and
pulse_plan(seed, k)). The oracle is PRIVILEGED (pulse timing; per-seed tuning): a probe of arm B's authority, never an
evaluated policy. The residual goes through residual_arm's bounded setpoint path (D2 bounds); G2 judges the run.

Usage (WSL): python oracle_eval.py --seed S --upto K --theta JSON --out FILE
  --upto K: run moves 0..K of the seed's P-148 sequence (K = 2: the full episode)
  --theta: JSON list of K+1 (or fewer: missing moves are 0) 12-vectors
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
sys.path.insert(0, str(HERE.parent / "stress_b1c"))
import stress_run as SR  # noqa: E402  (frozen at ecd6d88; imports fresh_run, sq_run, of_run, residual_arm)

FR, RA, TR = SR.FR, SR.RA, SR.TR
TA = RA.TA
CELL, PEAK_N = "dist57", 57.0
CONT = re.compile(r"^move \d+ \S+: (ok_core_rot|core slip [\d.]+ mm)(, (ok_core_rot|core slip [\d.]+ mm))*$")
TOT = re.compile(r"^total core (rotation|slip) ")


class OraclePolicy(RA.ResidualPolicy):
    def __init__(self, theta, seed: int):
        self.theta = [np.asarray(t, float).reshape(12) for t in theta]
        self.seed = int(seed)
        self.log: list[dict] = []

    def reset(self, move: str) -> None:
        arm = RA._LAST[0]                                   # privileged (oracle only): the arm's own schedule
        k = len(arm.moves_log)
        lo, hi = arm._mv["bounds"]["P5"]
        n = arm.secs(SR.PULSE_S)
        _, frac = SR.pulse_plan(self.seed, k)
        onset = lo + int(round(frac * max(0, hi - lo - n)))  # exactly DistArm.impedance
        th = self.theta[k] if k < len(self.theta) else np.zeros(12)
        self._c, self._p, self._i = th[:6], th[6:], 0
        self._pulse = set(range(onset // RA.POLICY_EVERY, (onset + n) // RA.POLICY_EVERY + 2))
        self.log.append({"move_index": k, "move": move, "onset_w": onset, "n": n, "P5": [lo, hi],
                         "pulse_decisions": sorted(self._pulse), "theta": th.tolist(), "actions": []})

    def __call__(self, obs):
        a = self._c + (self._p if self._i in self._pulse else 0.0)
        a = np.clip(a, -1.0, 1.0)
        self.log[-1]["actions"].append(a.round(9).tolist())
        self._i += 1
        return a


def fitness(res: dict) -> float:
    """FROZEN.md §4 (5): f = 10 H + M (lower is better); 1000 for a void run or a harness error."""
    if res["void"] or res.get("harness_error") or not res.get("per_move"):
        return 1000.0
    H = sum(not (CONT.match(r) or TOT.match(r)) for r in (res.get("fail_reasons") or []))
    pm, t = res["per_move"], res.get("trial") or {}
    M = max([p["core_rot_deg"] / TA.CORE_ROT_MOVE_DEG for p in pm] + [p["core_slip_mm"] / TR.MOVE_SLIP_MM for p in pm]
            + [t.get("core_rot_total_deg", 0.0) / TR.TOTAL_ROT_DEG, t.get("core_slip_total_mm", 0.0) / TR.TOTAL_SLIP_MM])
    return float(10 * H + M)


def evaluate(seed: int, upto: int, theta) -> dict:
    SR.SQR.SQ.clear()
    SR.SQR.SQ.update(FR.FROZEN_ARMS["b1c"])
    spec = SR.spec_for(CELL, seed)
    moves = " ".join(spec["moves"].split()[: upto + 1])
    SR.DistArm.PEAK_N, SR.DistArm.SEED = PEAK_N, seed
    FR.FreshArm.ABORT_IF_VOID, FR.FreshArm.T0 = True, None
    RA.G3TwoArm = SR.DistArm
    pol = OraclePolicy(theta, seed)
    rec, err, arm = None, None, None
    t = time.perf_counter()
    try:
        rec, arm = RA.run_trial(moves, seed, pol, overrides=spec["overrides"], trace=False, seed_block="pilot")
    except FR.VoidAtT0:
        pass
    except Exception as e:  # noqa: BLE001  (harness exception: recorded, fitness 1000)
        err = f"{type(e).__name__}: {e}\n{traceback.format_exc()[-1500:]}"
    t0 = FR.FreshArm.T0
    void = bool(err) or t0 is None or bool(t0["void_reasons"])
    res = {"seed": seed, "arm": "b1c+oracle", "cell": CELL, "upto": upto, "moves_run": moves,
           "theta": [np.asarray(x, float).tolist() for x in theta], "arm_params": FR.FROZEN_ARMS["b1c"], "spec": spec,
           "void": void, "harness_error": err, "t0": t0, "wall_s": None}
    if rec is not None:
        res.update({"g2_pass": rec.get("pass"), "fail_reasons": rec.get("fail_reasons"),
                    "per_move": [{k: v for k, v in pm.items() if not isinstance(v, (dict, list))}
                                 for pm in rec["per_move"]],
                    "guard_stops": [pm.get("jam_stop") for pm in rec["per_move"] if pm.get("jam_stop") is not None],
                    "trial": {k: v for k, v in rec.get("trial", {}).items()
                              if k in ("core_rot_total_deg", "core_slip_total_mm", "residual_end_deg")},
                    "aborted": rec.get("aborted"), "audit_violations": rec.get("audit_violations"),
                    "numerical_failures": rec.get("numerical_failures"),
                    "g3_bounds": (rec.get("g3") or {}).get("bounds"), "g3_policy": (rec.get("g3") or {}).get("policy")})
        res["reachable_failure"] = SR.reachable(res)
    res["oracle_log"] = pol.log
    res["dist_ok"] = None
    if arm is not None and hasattr(arm, "dist_summary"):
        res["disturbance"] = dist = arm.dist_summary()
        if not void:
            res["dist_ok"] = bool(dist["body_names"] == [SR.DIST_BODY] and len(dist["pulses"]) == len(res["per_move"])
                                  and dist["last_wrench_zero"] and dist["max_torque_Nm"] == 0.0)
    res["fitness"] = fitness(res)
    res["passes"] = bool(res.get("g2_pass")) and not void                       # §4 (4): G2's pass of this record
    res["fixed_conditions"] = res["passes"] and not res.get("audit_violations") and bool(res["dist_ok"])   # §4 (6)
    res["wall_s"] = time.perf_counter() - t
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--upto", type=int, choices=(0, 1, 2), required=True)
    ap.add_argument("--theta", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    f = Path(a.out)
    if f.exists():
        print("SKIP_EXISTS", f)
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    res = evaluate(a.seed, a.upto, json.loads(a.theta))
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(res, indent=1, default=float))
    tmp.replace(f)
    print("ORACLE_EVAL", f.name, json.dumps({"pass": res["passes"], "fitness": round(res["fitness"], 4),
                                             "rot": [round(p["core_rot_deg"], 2) for p in res.get("per_move") or []],
                                             "slip": [round(p["core_slip_mm"], 2) for p in res.get("per_move") or []]}))


if __name__ == "__main__":
    main()
