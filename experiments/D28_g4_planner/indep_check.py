"""P-181 R1: control-flow independence check for seq_tour.py (UNSCORED; development, used reserve seed).

Question: does any controller decision or command in seq_tour.py (and the code it calls: D26 handoff, G2 two_arm.move)
depend on the cube's state other than through robot signals? Method: run the same tour prefix twice,
  clean   unmodified, and
  poison  every audit-only reader returns corrupted values: CubeReadout.poses (the root of the oracle's observe() and
          of layer_members()), the per-cubie lattice residual, Handoff.tip_forces (support audit) and Handoff.rel
          (cube pose in a gripper frame, audit), each from its own RNG (not the simulation's),
and record a hash of d.ctrl (every actuator command; the controllers write nothing else) at every physics step, plus
the online decisions. Equal command streams and decisions mean the audit channel feeds nothing back into control.
Limits: corrupted readers prove the readers are not consumed; a direct read of cube joint/body arrays inside control
code would not be caught by this test (seq_tour reads arm.core only in mark_stage, an audit stage record).

Usage (WSL): python indep_check.py --mode clean|poison --seed 29899 --hold c1 --plan results/compiled/d22_tour.json
                                   --stop-after 2 --out seq_dev/indep
             python indep_check.py --compare seq_dev/indep/indep_clean.npz seq_dev/indep/indep_poison.npz
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np


def compare(a_path: str, b_path: str) -> dict:
    a, b = np.load(a_path, allow_pickle=True), np.load(b_path, allow_pickle=True)
    ha, hb = a["ctrl_hash"], b["ctrl_hash"]
    n = min(len(ha), len(hb))
    diff = np.flatnonzero(ha[:n] != hb[:n])
    da, db = json.loads(str(a["decisions"])), json.loads(str(b["decisions"]))
    out = {"steps_clean": int(len(ha)), "steps_poison": int(len(hb)), "first_diff_step": int(diff[0]) if diff.size else None,
           "decisions_equal": da == db, "n_decisions": len(da),
           "pass": bool(len(ha) == len(hb) and not diff.size and da == db)}
    print("INDEP_COMPARE", json.dumps(out))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["clean", "poison"])
    ap.add_argument("--seed", type=int, default=29899)
    ap.add_argument("--hold", default="c1")
    ap.add_argument("--plan", default="results/compiled/d22_tour.json")
    ap.add_argument("--stop-after", type=int, default=2)
    ap.add_argument("--out", default="seq_dev/indep")
    ap.add_argument("--compare", nargs=2, default=None)
    a = ap.parse_args()
    if a.compare:
        compare(*a.compare)
        return
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import seq_tour as ST
    from rubiknetic.cube_physics import readout as RO
    from rubiknetic.cube_physics import rig

    hashes: list[int] = []

    def wrap_step(cls):
        orig = cls.__dict__["step"]

        def step(self, n: int = 1):
            for _ in range(n):
                hashes.append(int.from_bytes(hashlib.sha1(self.d.ctrl.tobytes()).digest()[:8], "little", signed=True))
                orig(self, 1)
        cls.step = step

    # AuditedSim is the base (two_arm uses it directly; SwitchAuditedSim.step calls super().step): one record per step
    wrap_step(rig.AuditedSim)

    if a.mode == "poison":
        from scipy.spatial.transform import Rotation
        rng = np.random.default_rng(424242)
        poses0 = RO.CubeReadout.poses

        def poses(self, d):
            pos, rots = poses0(self, d)
            R = Rotation.from_rotvec(rng.normal(0, 0.3, (len(rots), 3))).as_matrix()
            return pos + rng.normal(0, 0.003, pos.shape), np.einsum("nij,njk->nik", np.asarray(rots), R)
        RO.CubeReadout.poses = poses
        res0 = ST.TA.lattice_residual_deg
        ST.TA.lattice_residual_deg = lambda r: rng.uniform(-10, 10, np.shape(res0(r)))
        tf0, rel0 = ST.HO.Handoff.tip_forces, ST.HO.Handoff.rel
        ST.HO.Handoff.tip_forces = lambda self: rng.uniform(0, 5, np.shape(tf0(self)))
        ST.HO.Handoff.rel = lambda self, body: (lambda pR: (pR[0] + rng.normal(0, 0.003, 3), pR[1]))(rel0(self, body))

    t = time.perf_counter()
    err = None
    try:
        rec = ST.run(a.seed, a.hold, a.plan, a.stop_after)
    except Exception as e:  # noqa: BLE001
        import traceback
        rec, err = {}, f"{type(e).__name__}: {e}\n{traceback.format_exc()[-2000:]}"
    finally:
        ST.TR.MagnetSystem.uninstall()
    rec.pop("_trace", None)
    rec.pop("_signals", None)
    decisions = {"online": rec.get("online_decisions"), "safe_stop": rec.get("safe_stop"),
                 "handoffs_completed": rec.get("handoffs_completed"), "ops_completed": rec.get("ops_completed"),
                 "jam": [v["move"].get("jam_stop") for v in rec.get("turn_logs", {}).values()],
                 "R2": [v.get("R2") for v in rec.get("turn_logs", {}).values()],
                 "A7d": [{k: x.get(k) for k in ("k", "t_sep", "mean_N", "result")} for x in rec.get("A7d_log", [])]}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / f"indep_{a.mode}.npz", ctrl_hash=np.array(hashes, dtype=np.int64),
                        decisions=json.dumps(decisions, default=float))
    summ = {"mode": a.mode, "steps": len(hashes), "harness_error": err, "wall_s": time.perf_counter() - t,
            "safe_stop": rec.get("safe_stop"), "handoffs_completed": rec.get("handoffs_completed"),
            "state_matches_expected": rec.get("state_matches_expected"),
            "missed_detections": rec.get("missed_detections")}
    (out / f"indep_{a.mode}.json").write_text(json.dumps(summ, indent=1, default=float))
    print("INDEP_DONE", json.dumps(summ, default=float)[:3000])


if __name__ == "__main__":
    main()
