"""Fresh-seed check of B1c = pre1 (UNSCORED; P-162; settings and decision rule frozen in FROZEN.md before any fresh seed).
Copied from ../fresh_check/fresh_run.py (P-159); the only changes are the arm table, the import of ../offset_fix/of_run.py
and this docstring.

One job per process. Arms: "base" = B0 (B0's own start, unchanged); "cage" = the P-159 cage start (QCAGE 0.30 rad,
SHIFT +0.006 m); "b1c" = pre1: the cage start, then arm A's gripper base moved by -(0.69, 0.44, -0.44) mm before the
stand drop (../offset_fix/of_run.py Cage2Arm._post_close, RECENTRE_PRE). sq_run.py and of_run.py are imported, not
edited. Importing of_run.py replaces sq_run.SquareArm by its subclass Cage2Arm, which behaves exactly as SquareArm
unless SQ has "recentre_pre", "recentre" or "pushback" set; the candidate is selected only through SQ.
Modes:
  start  the start sequence only (to t0); records delta0, pad split, offsets and the void status
  full   the P-148 episode (the seed's 3 moves and misalignment draw, zero residual through residual_arm.run_trial, as
         B0 in b0_rate); a start that is void under the G3 screening is stopped at t0 and recorded as void (as G3Env
         eval mode does: VoidStart before arm B acts)
Void rule (G3, g3_env._checks / reset): start_reasons = trials._contact_reasons("start", start["contacts"],
cube_stand=False) + trials._pre_t0_reasons(start) non-empty -> void; a harness exception -> void (T8).
Output: runs/<mode>_<arm>_<seed>.json (skipped if it exists).
Usage (WSL): python fresh_run.py --mode start|full --arm base|cage|b1c --seed S
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "offset_fix"))
import sq_run as SQR  # noqa: E402
import of_run  # noqa: E402,F401  (sets SQR.SquareArm = of_run.Cage2Arm)

assert SQR.SquareArm is of_run.Cage2Arm
RA, TA, TR = SQR.RA, SQR.TA, SQR.TR
FROZEN_ARMS = {"base": {"cand": "base"}, "cage": {"cand": "cage", "qcage": 0.30, "shift": 0.006},
               "b1c": {"cand": "cage", "qcage": 0.30, "shift": 0.006, "recentre_pre": (0.69, 0.44, -0.44)}}


class VoidAtT0(Exception):
    pass


def void_reasons(start: dict) -> list[str]:
    return TR._contact_reasons("start", start.get("contacts", {}), cube_stand=False) + TR._pre_t0_reasons(start)


def t0_record(arm) -> dict:
    d = arm.d
    sp = {}
    for x in arm.t0_info["padA_contacts_t0"]:
        key = f"pad{x['pad']}_{'DEU'[x['cubie_home'][2] + 1]}"
        sp[key] = round(sp.get(key, 0.0) + x["fn_N"], 3)
    pads = {}
    for k, v in sp.items():
        p, row = k.split("_")
        pads.setdefault(p, {})[row] = v
    split = float(np.mean([max(r.values()) / max(sum(r.values()), 1e-9) for r in pads.values()])) if pads else None
    off = (d.xpos[arm.core] - np.array(arm.info["cube_centre"])) * 1e3       # world: x = cube axis (U), y lateral, z up
    start = {k: v for k, v in arm.start.items()}
    return {"delta0_t0_deg": arm.sq_delta0_t0, "pad_split_N": sp, "split_frac": split,
            "t0_offset_world_mm": off.round(4).tolist(), "t0_offset_axial_mm": float(off[0]),
            "t0_offset_norm_mm": float(np.linalg.norm(off)),
            "start": {k: v for k, v in start.items() if not isinstance(v, dict)}, "start_contacts": start.get("contacts"),
            "void_reasons": void_reasons(start), "events": arm.sq_events}


class FreshArm(SQR.SquareArm):
    ABORT_IF_VOID = True
    T0 = None

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        FreshArm.T0 = t0_record(self)
        if FreshArm.ABORT_IF_VOID and FreshArm.T0["void_reasons"]:
            raise VoidAtT0(str(FreshArm.T0["void_reasons"]))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("start", "full"), required=True)
    ap.add_argument("--arm", choices=tuple(FROZEN_ARMS), required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--nmoves", type=int, default=3, help=argparse.SUPPRESS)   # validation on old seeds only
    ap.add_argument("--out", default=str(HERE / "runs"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(exist_ok=True)
    f = out / f"{a.mode}_{a.arm}_{a.seed}.json"
    if f.exists():
        print("SKIP_EXISTS", f.name)
        return
    SQR.SQ.clear()
    SQR.SQ.update(FROZEN_ARMS[a.arm])
    spec = SQR.RR.episode_spec(a.seed)
    rec, err = None, None
    t = time.perf_counter()
    FreshArm.T0 = None
    try:
        if a.mode == "start":
            start = TR.start_draw(a.seed)
            start["misalign_deg"] = {**start["misalign_deg"], **spec["overrides"]["misalign_override"]}
            TR.configure({}, start)
            cfg = RA.RunConfig(policy=RA.ZeroResidual(), seed=a.seed, trace=False)
            FreshArm.ABORT_IF_VOID = False
            try:
                FreshArm(TR.L, TR.HC, TR.DEFAULTS["grip"], config=cfg)
            finally:
                TR.MagnetSystem.uninstall()
        else:
            FreshArm.ABORT_IF_VOID = True
            RA.G3TwoArm = FreshArm
            moves = " ".join(spec["moves"].split()[:a.nmoves])
            rec, _ = RA.run_trial(moves, a.seed, RA.ZeroResidual(), overrides=spec["overrides"], trace=False,
                                  seed_block="pilot")
    except VoidAtT0:
        pass
    except Exception as e:  # noqa: BLE001  (harness exception: void, recorded)
        err = f"{type(e).__name__}: {e}\n{traceback.format_exc()[-1500:]}"
    t0 = FreshArm.T0
    void = bool(err) or t0 is None or bool(t0["void_reasons"])
    res = {"seed": a.seed, "arm": a.arm, "mode": a.mode, "arm_params": FROZEN_ARMS[a.arm], "spec": spec,
           "void": void, "harness_error": err, "t0": t0, "wall_s": time.perf_counter() - t}
    if rec is not None:
        res.update({"g2_pass": rec.get("pass"), "fail_reasons": rec.get("fail_reasons"),
                    "per_move": [{k: v for k, v in pm.items() if not isinstance(v, (dict, list))}
                                 for pm in rec["per_move"]],
                    "guard_stops": [pm.get("jam_stop") for pm in rec["per_move"] if pm.get("jam_stop") is not None],
                    "trial": {k: v for k, v in rec.get("trial", {}).items()
                              if k in ("core_rot_total_deg", "core_slip_total_mm", "residual_end_deg")},
                    "aborted": rec.get("aborted"), "audit_violations": rec.get("audit_violations"),
                    "numerical_failures": rec.get("numerical_failures")})
    f.write_text(json.dumps(res, indent=1, default=float))
    print("FRESH_DONE", f.name, json.dumps({"void": void, "err": bool(err),
                                            "d0": None if t0 is None else round(t0["delta0_t0_deg"], 3),
                                            "pass": res.get("g2_pass"),
                                            "rot": [round(p["core_rot_deg"], 2) for p in res.get("per_move", [])]}))


if __name__ == "__main__":
    main()
