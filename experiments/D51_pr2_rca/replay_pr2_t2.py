"""D51 (UNSCORED, diagnostic; PREPARED 2026-12-19, NOT RUN): replay preset Q3 = PR2 s28153 turn t2, for option E
(OPTION_DESIGNS.md §3.3: "A replay of s28153 t2 is needed too (not prepared)"), with its pass/fail stated here before
any run.

DO NOT RUN while the PR2 pilot (or any other MuJoCo job) runs on this machine (one MuJoCo job at a time).

Q3   s28153 straddle, turn t2 (op 3, R', +x side; A COAX-p97:n-x:y+y, B c1:n+x:y+y): window TA_t2 start (61.651 s,
     the record's TP_t2 phase end) to the end of TURN_t2 (68.460 s; phase_end_core_pose times of the record).
     sim 68.5 s; wall about 14-21 min (INFERENCE: 12-18 s wall per simulated second, D51 README section 7)

How: exactly replay_pr2.py's procedure (D41 replay.py loaded from the PR2 run commit's checkout, its module paths
pointed at the PR2 pilot, the same bitwise trace/signal comparison, module blob check, manifest check, AuditedSim
check), with ONE read-only addition to the audit: per-step rows gain the per-layer mean residual rotation of the
cubies in A's gripper frame about A's x and y axes (layers -1, 0, +1 along A's approach axis, the same layer split
and the same lattice_rotvec as D41's `layer_yawA_deg`, which keeps only the z component). Columns
`layer_rotA_x_deg` (3) and `layer_rotA_y_deg` (3). The addition reads d.xmat of A's gripper and of the cubie bodies
(arrays D41's record already reads) after D41's own row is complete; it calls no MuJoCo function, steps nothing and
draws no random number, so the trace/signal bit-identity check still applies unchanged.

Why the extra columns: t2's core rotation was about A's PAD NORMAL (A's y axis; D51 S5: 2.06 deg re-seat), which is
not a face-turn degree of freedom; D41's audit stores per-layer rotation about A's approach axis (z) only, so P1b's
test cannot be applied to t2 without them.

Pre-stated checks (written before any run; analysed by `python -B replay_pr2_t2.py analyse`):
  V1, V2  as analyse_replay.py (bit-identical trace and signals, no module differs, no exception, no AuditedSim
          violation; core residual in A's frame at each phase end within 0.05 deg of the record). A failure voids Q3.
  P3a (what moves, about A's pad normal y), over the move (end of TA_t2 .. end of TURN_t2, as P1b and D51 S5;
          the replayed TA_t2 phase gives the pre-move state): dc = change of the core's residual
          rotation about A's y; dl = change of layer -1's (the A-side layer's) mean rotation about A's y.
            |dl| < 0.3 deg and |dc| >= 1.5 deg      -> "core re-seat relative to A-held layer": E1 would not see
                                                      it (E has a physical basis for t2)
            |dl - dc| < 0.3 deg                       -> "whole cube rotated in A's grip": E1 would see the same
                                                      rotation; E removes nothing for t2 and adopting E to pass it
                                                      would hide a real grip failure
            otherwise                                 -> "mixed" (reported with both numbers; E's case for t2 not made)
          FACT (tables/turn_pose.csv): the core's res_A y went -1.350 -> +0.708 deg over the move (dc_y = +2.06 deg
          expected in the replay if V1 holds); the turn's core rotation was 2.155 deg. Prediction (INFERENCE, D51
          section 1's inherited-offset account): "core re-seat relative to A-held layer". Either outcome is kept.
  P3b (when; reported, not a falsifier): dc split into pre-roll / roll / post by B's J7 command ramps (as P1a).
  P3c (E1 for t2; reported): the A-side layer's full rotation-vector change (x, y, z) and its norm, against E1's
          2.0 deg limit (OPTION_DESIGNS.md §3.1). Also dl_z vs dc_z (P1b's test about the face axis).

Usage (WSL, one at a time, after `free -g` shows >= 5 GB available; the replay checkout of 2276c24 must exist and
contain third_party_cad/ -- see OPTION_TESTS_READY.md):
  cd <checkout of 2276c24> && OMP_NUM_THREADS=1 PYTHONPATH=<checkout>/src \
    /home/fwdev/.venvs/rubiknetic/bin/python -B -u /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/replay_pr2_t2.py \
    run --code <checkout> [--out experiments/D51_pr2_rca/out]
  /home/fwdev/.venvs/rubiknetic/bin/python -B replay_pr2_t2.py analyse [--folder out/Q3]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import replay_pr2 as RP  # noqa: E402  (constants and the preset style; its main() is not changed)

PRESET = {"Q3": {"tid": "s28153", "window_phase": "TA_t2", "stop_phase_end": "TURN_t2"}}
EXTRA_COLS = [("layer_rotA_x_deg", 3), ("layer_rotA_y_deg", 3)]
TURN = "t2"


# ---- pure helpers (unit-tested without MuJoCo: test_replay_pr2_t2.py) -------------------------------------------------
def layer_means_deg(rv: np.ndarray, layer: np.ndarray) -> tuple[list, list]:
    """Per-layer (-1, 0, +1) mean of the cubies' residual rotation vectors (rad, A's frame) about A's x and y, deg."""
    rv, layer = np.asarray(rv, float), np.asarray(layer, int)
    x, y = [np.nan] * 3, [np.nan] * 3
    for li in (-1, 0, 1):
        mk = layer == li
        if mk.any():
            x[li + 1] = float(np.degrees(np.mean(rv[mk, 0])))
            y[li + 1] = float(np.degrees(np.mean(rv[mk, 1])))
    return x, y


def p3a_verdict(dl: float, dc: float) -> str:
    if abs(dl) < 0.3 and abs(dc) >= 1.5:
        return "core re-seat relative to A-held layer"
    if abs(dl - dc) < 0.3:
        return "whole cube rotated in A's grip"
    return "mixed"


def extend_audit(R) -> None:
    """Adds EXTRA_COLS to D41's Audit (module R): setup appends the column names after D41's; record appends the
    values to the row D41 has just completed. Read-only (d.xmat of A's gripper and the cubie bodies)."""
    orig_setup, orig_record = R.Audit.setup, R.Audit.record

    def setup(self, arm):
        orig_setup(self, arm)
        self.cols = list(self.cols) + EXTRA_COLS

    def record(self, arm):
        orig_record(self, arm)
        d = arm.d
        RA = np.array(d.xmat[arm.baseA]).reshape(3, 3)
        Rcub = np.array(d.xmat[self.cub_bodies]).reshape(-1, 3, 3)
        rv = R.lattice_rotvec(np.einsum("ji,njk->nik", RA, Rcub))
        x, y = layer_means_deg(rv, self.layers[-1])
        self.rows[-1] = np.concatenate([self.rows[-1], np.array(x + y, dtype=np.float64)])

    R.Audit.setup, R.Audit.record = setup, record


# ---- run ----------------------------------------------------------------------------------------------------------------
def run(a) -> int:
    code = Path(a.code).resolve()
    head = (code / ".git").read_text().strip() if (code / ".git").is_file() else ""
    print(f"code tree {code} ({head[:60]})")
    replay_py = code / "experiments" / "D41_rca_replay" / "replay.py"
    spec = importlib.util.spec_from_file_location("d41_replay", replay_py)
    R = importlib.util.module_from_spec(spec)
    sys.modules["d41_replay"] = R
    spec.loader.exec_module(R)
    R.REPO = code                                       # as replay_pr2.main
    R.PILOT = code / "experiments" / "E9_scored_g4" / "pilot_r2"
    R.TRIALS = R.PILOT / "trials.json"
    R.REC_DIR = Path(a.records)
    R.MANIFEST = Path(a.manifest)
    R.BLOBS = HERE / "py_blobs_2276c24.tsv"
    R.PILOT_COMMIT = RP.PR2_COMMIT[:7]
    R.PRESETS = {**RP.PRESETS, **PRESET}
    for p in (R.TRIALS, R.REC_DIR, R.MANIFEST, R.BLOBS, code / "third_party_cad", code / RP.TABLE_REL):
        if not p.exists():
            print(f"REFUSED: {p} not found")
            return 2
    extend_audit(R)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    sys.argv = [str(replay_py), "--preset", "Q3", "--out", a.out, "--min-free-gb", a.min_free_gb]
    return R.main()


# ---- analyse ------------------------------------------------------------------------------------------------------------
def analyse(a) -> int:
    import analyse_replay as AR                         # D51's pre-stated replay checks (read only, not changed)
    folder = Path(a.folder)
    S, Z, rows, c = AR.load(folder)
    rec = None
    p = AR.PR2 / f"{S['trial']['tid']}.json"
    if p.exists():
        rec = json.loads(p.read_text(encoding="utf-8"))
    res = {"tag": "Q3", "tid": S["trial"]["tid"], "rows": int(len(rows)), **AR.validity(S, c, rec)}
    last = AR.phase_last_rows(S, c)
    ta, tu = f"TA_{TURN}", f"TURN_{TURN}"
    if ta not in last or tu not in last:
        res["error"] = "phases not in window"
    else:
        i0, i1 = last[ta], last[tu]                     # the move: end of TA_t2 .. end of TURN_t2 (as P1b, S5)
        core = np.array([AR.core_res_A(c, i) for i in range(i0, i1 + 1)])
        lx, ly, lz = c("layer_rotA_x_deg")[i0:i1 + 1], c("layer_rotA_y_deg")[i0:i1 + 1], c("layer_yawA_deg")[i0:i1 + 1]
        dc = float(core[-1, 1] - core[0, 1])
        dl = float(ly[-1, 0] - ly[0, 0])
        dl_vec = [float(lx[-1, 0] - lx[0, 0]), dl, float(lz[-1, 0] - lz[0, 0])]
        out = {"window_rows": [i0, i1], "core_resA_start_deg": core[0].round(4).tolist(),
               "core_resA_end_deg": core[-1].round(4).tolist(), "P3a_dc_y_deg": dc, "P3a_dl_y_deg": dl,
               "P3a": p3a_verdict(dl, dc),
               "P3c_layer_minus1_drot_xyz_deg": dl_vec, "P3c_E1_norm_deg": float(np.linalg.norm(dl_vec)),
               "P3c_E1_within_2deg": bool(np.linalg.norm(dl_vec) <= 2.0),
               "P3c_dc_z_deg": float(core[-1, 2] - core[0, 2]), "P3c_dl_z_deg": dl_vec[2]}
        segs = AR.roll_bounds(c, i0, i1)
        out["J7_command_ramps_rows"] = segs
        if segs:
            rs, re_ = segs[0][0] - i0, segs[0][1] - i0
            out["P3b_dc_y_pre_roll"] = float(core[rs, 1] - core[0, 1])
            out["P3b_dc_y_roll"] = float(core[re_, 1] - core[rs, 1])
            out["P3b_dc_y_post"] = float(core[-1, 1] - core[re_, 1])
        res["turn"] = out
    (folder / "d51_checks.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, indent=1, default=float)[:6000])
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--code", required=True, help="checkout of the PR2 run commit 2276c24")
    r.add_argument("--records", default=str(RP.PR2_RESULTS / "PR2"))
    r.add_argument("--manifest", default=str(RP.PR2_RESULTS / "MANIFEST.json"))
    r.add_argument("--out", default=str(HERE / "out"))
    r.add_argument("--min-free-gb", default="5.0")
    n = sub.add_parser("analyse")
    n.add_argument("--folder", default=str(HERE / "out" / "Q3"))
    a = ap.parse_args()
    return run(a) if a.cmd == "run" else analyse(a)


if __name__ == "__main__":
    sys.exit(main() or 0)
