"""RCA (UNSCORED): the held-cube state at t0 only (start sequence of B0, no arm B motion), for several pilot seeds.
Reports which cubies arm A's two pads touch (per layer: D = cube z -1, E = 0), the normal force on each, and the
protrusion of each cubie row beyond the face plane. Same construction as residual_arm.run_trial -> trials.run_seq
(trials.configure with the episode's misalignment override, then G3TwoArm), stopped at t0.
Usage (WSL): python t0_probe.py SEED [SEED ...]  -> t0_probe.csv (appended)"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rca_run as RR  # noqa: E402

RA, TA = RR.RA, RR.TA
TR = RA.TR


def probe(seed: int) -> dict:
    spec = RR.episode_spec(seed)
    start = TR.start_draw(seed)
    start["misalign_deg"] = {**start["misalign_deg"], **spec["overrides"]["misalign_override"]}
    TR.configure({}, start)
    cfg = RA.RunConfig(policy=RA.ZeroResidual(), seed=seed, trace=False)
    try:
        arm = RR.RCAArm(TR.L, TR.HC, TR.DEFAULTS["grip"], config=cfg)
    finally:
        TR.MagnetSystem.uninstall()
    d, m = arm.d, arm.m
    Rc = d.xmat[arm.core].reshape(3, 3)
    c = d.xpos[arm.core]
    home = np.array(TA.scored.HOME_POSITIONS)
    out = {"seed": seed, "moves": spec["moves"], "mis_bound": round(spec["mis_bound_deg"], 2)}
    out.update({f"mis_{k}": round(v, 2) for k, v in spec["overrides"]["misalign_override"].items()})
    for pad, side in zip(arm.tipsA, ("p0", "p1")):
        fz = {-1: 0.0, 0: 0.0, 1: 0.0}
        for x in arm.t0_info["padA_contacts_t0"]:
            if x["pad"] == pad:
                fz[x["cubie_home"][2]] += x["fn_N"]
        out[f"{side}_Fn_Dlayer"] = round(fz[-1], 2)
        out[f"{side}_Fn_Elayer"] = round(fz[0], 2)
    # protrusion of the D and E rows on the +-x faces (cube frame): max over the row's cubie vertices of |x| (mm)
    half = 1.5 * arm.p.pitch - arm.p.gap / 2
    for sx, nm in ((1, "+x"), (-1, "-x")):
        for lz, ln in ((-1, "D"), (0, "E")):
            mx = -1e9
            for i, h in enumerate(home):
                if h[0] == sx and h[2] == lz:
                    g = int(arm.cub_g[i])
                    did = m.geom_dataid[g]
                    va, vn = m.mesh_vertadr[did], m.mesh_vertnum[did]
                    V = m.mesh_vert[va:va + vn]
                    W = (d.geom_xmat[g].reshape(3, 3) @ V.T).T + d.geom_xpos[g]
                    mx = max(mx, float((sx * (W - c) @ Rc[:, 0]).max()))
            out[f"protr_{nm}_{ln}_mm"] = round((mx - half) * 1e3, 3)
    zc = Rc[:, 2]
    ad = arm.a_d
    u = zc if zc @ ad > 0 else -zc
    out["coreU_vs_Bnominal_axis_deg"] = round(float(np.degrees(np.arcsin(min(1.0, np.linalg.norm(np.cross(ad, u)))))), 3)
    v = np.cross(ad, u)
    out["axis_err_e1_deg"] = round(float(np.degrees(v @ arm.e1)), 3)
    out["axis_err_e2_deg"] = round(float(np.degrees(v @ arm.e2)), 3)
    zA = d.xmat[arm.baseA].reshape(3, 3)[:, 2]
    out["coreU_vs_Agripper_axis_deg"] = round(float(np.degrees(np.arccos(min(1.0, abs(zc @ zA))))), 3)
    out["settle_rot_deg"] = round(arm.start.get("settle_rot_deg", 0.0), 3)
    out["grasp_rot_deg"] = round(arm.start.get("grasp_rot_deg", 0.0), 3)
    out["core_offset_mm"] = round(arm.start.get("core_offset_from_nominal_mm", 0.0), 3)
    return out


def main():
    rows = [probe(int(s)) for s in sys.argv[1:]]
    f = HERE / "t0_probe.csv"
    new = not f.exists()
    with open(f, "a", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0].keys()))
        if new:
            w.writeheader()
        for r in rows:
            w.writerow(r)
            print(r, flush=True)


if __name__ == "__main__":
    main()
