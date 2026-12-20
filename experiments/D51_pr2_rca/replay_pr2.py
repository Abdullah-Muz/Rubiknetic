"""D51 (UNSCORED, diagnostic): audit-only replays of PR2 tours, through the D41 replay machinery, AFTER the pilot.

DO NOT RUN while the PR2 pilot (or any other MuJoCo job) runs on this machine (one MuJoCo job at a time).

This wrapper loads experiments/D41_rca_replay/replay.py from a checkout of the PR2 run commit (2276c24, the records'
`start_head`), points its module-level paths at the PR2 pilot (records, manifest, trials) and at the PR2 commit's
blob table (py_blobs_2276c24.tsv, written here from `git ls-tree -r 2276c24` with the same filter that reproduces
D41's py_blobs_e3fa63b.tsv byte for byte), and calls its main(). Nothing in D41's replay is changed: the same two
read-only hooks, the same bitwise trace/signal comparison against the pilot's own .trace.npz / .signals.npz, the
same per-module blob check, manifest artifact check and AuditedSim integrity check. Output goes to this folder's
out/<preset>/ (summary.json, audit.npz); the pilot's files are only read.

Why a checkout of 2276c24 and not the main tree: after PR2 the approved branches are merged (P-201 (3)); some touch
controller paths, so the main tree may no longer hold the code PR2 ran. (FACT at bbd8be4: `git diff 2276c24 bbd8be4`
on src/ and every controller path is empty.)

Presets (windows chosen from the records' phase_end_core_pose times):
  Q2   s28153 straddle, A2 failures at handoff 7: window H1_7 start (200.598 s) to the end of H2_7#2 (211.32 s);
       both closures and the retreat between them.                                  sim 211.3 s
  Q2c  s28155 straddle, contrast: widest passing closure in PR2 (H2_7, 56.056 mm): H1_7 to the end of H2_7.
                                                                                     sim 232.3 s
  Q1   s28151 straddle, turn t18 (D2, op 27): window TA_t18 start (530.81 s) to the end of TURN_t18 (539.12 s).
                                                                                     sim 539.1 s
  Q1c  s28156 c1, contrast on the same edge (A n-y:y+z, B c1:n+y:y+x, half turn) and A posture, core rotation
       0.570 deg: TA_t14 to the end of TURN_t14.                                     sim 453.2 s
  Q4   s28157 straddle, turn t8 (L2, op 15, +x side, half turn; the same A and B grasps as s28153 t2), core rotation
       2.263 deg: window TA_t8 start (255.729 s, the record's TP_t8 phase end) to the end of TURN_t8 (263.538 s).
       Added 2026-12-20 after PR2 ended (PREPARED, NOT RUN); pre-stated checks V1, V2, P4a, P4b in
       analyse_replay.py. Named Q4 because Q3 is the s28153 t2 replay of replay_pr2_t2.py (out/Q3). sim 263.5 s

Usage (WSL, one at a time, after `free -g` shows >= 3 GB available):
  (the checkout, corrected 2026-12-20: WSL git cannot read the main repository's objects, so it is made with WINDOWS
   git, and third_party_cad/ is git-ignored, so the robot model is linked in from WSL; AFTER_PILOT_FAIL_PATH.md step 5)
  PowerShell:  git -c core.autocrlf=false -C C:\\dev\\Rubiknetic worktree add --detach C:\\dev\\Rubiknetic_wt_pr2_code 2276c247782d8b2cc96298f9b75b7ba79af4352c
  WSL:         ln -s /mnt/c/dev/Rubiknetic/third_party_cad /mnt/c/dev/Rubiknetic_wt_pr2_code/third_party_cad
               cp -a /mnt/c/dev/Rubiknetic/experiments/D8_alignment/results/tables \
                 /mnt/c/dev/Rubiknetic_wt_pr2_code/experiments/D8_alignment/results/   (the git-ignored magnet table)
  cd /mnt/c/dev/Rubiknetic_wt_pr2_code
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=/mnt/c/dev/Rubiknetic_wt_pr2_code/src \
    /usr/bin/time -v /home/fwdev/.venvs/rubiknetic/bin/python -B -u \
    /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/replay_pr2.py --code /mnt/c/dev/Rubiknetic_wt_pr2_code \
    --preset Q2 2>&1 | tee /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/out/Q2.log
  (then Q1, Q2c, Q1c the same way; then: python -B analyse_replay.py Q2 Q2c Q1 Q1c)
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAIN = Path("/mnt/c/dev/Rubiknetic")
PR2_RESULTS = MAIN / "experiments/E9_scored_g4/pilot_r2/run/results"
PR2_COMMIT = "2276c247782d8b2cc96298f9b75b7ba79af4352c"
# a PR2 manifest artifact that is git-ignored (.gitignore line 76 at 2276c24), so a fresh checkout lacks it; copied in
# by AFTER_PILOT_FAIL_PATH.md step 5 (added 2026-12-20)
TABLE_REL = "experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz"

PRESETS = {
    "Q2": {"tid": "s28153", "window_phase": "H1_7", "stop_phase_end": "H2_7#2"},
    "Q2c": {"tid": "s28155", "window_phase": "H1_7", "stop_phase_end": "H2_7"},
    "Q1": {"tid": "s28151", "window_phase": "TA_t18", "stop_phase_end": "TURN_t18"},
    "Q1c": {"tid": "s28156", "window_phase": "TA_t14", "stop_phase_end": "TURN_t14"},
    "Q4": {"tid": "s28157", "window_phase": "TA_t8", "stop_phase_end": "TURN_t8"},
}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--code", required=True, help="checkout of the PR2 run commit 2276c24 (detached worktree)")
    ap.add_argument("--records", default=str(PR2_RESULTS / "PR2"), help="PR2 record folder (read only)")
    ap.add_argument("--manifest", default=str(PR2_RESULTS / "MANIFEST.json"), help="PR2 manifest (read only)")
    ap.add_argument("--preset", required=True, choices=sorted(PRESETS))
    ap.add_argument("--out", default=str(HERE / "out"))
    ap.add_argument("--min-free-gb", default="3.0")
    a = ap.parse_args()
    code = Path(a.code).resolve()
    head = (code / ".git").read_text().strip() if (code / ".git").is_file() else ""
    print(f"code tree {code} ({head[:60]})")
    replay_py = code / "experiments" / "D41_rca_replay" / "replay.py"
    spec = importlib.util.spec_from_file_location("d41_replay", replay_py)
    R = importlib.util.module_from_spec(spec)
    sys.modules["d41_replay"] = R
    spec.loader.exec_module(R)
    # point D41's module-level paths at PR2 (they are read as globals at call time)
    R.REPO = code
    R.PILOT = code / "experiments" / "E9_scored_g4" / "pilot_r2"
    R.TRIALS = R.PILOT / "trials.json"                 # committed before launch (P-196)
    R.REC_DIR = Path(a.records)
    R.MANIFEST = Path(a.manifest)
    R.BLOBS = HERE / "py_blobs_2276c24.tsv"
    R.PILOT_COMMIT = PR2_COMMIT[:7]
    R.PRESETS = dict(PRESETS)
    for p in (R.TRIALS, R.REC_DIR, R.MANIFEST, R.BLOBS,
              code / "third_party_cad" / "robot" / "generated" / "xarm7_g2_1305+.xml",    # git-ignored robot model
              code / TABLE_REL):                                                        # git-ignored magnet table
        if not p.exists():
            print(f"REFUSED: {p} not found")
            return 2
    Path(a.out).mkdir(parents=True, exist_ok=True)
    sys.argv = [str(replay_py), "--preset", a.preset, "--out", a.out, "--min-free-gb", a.min_free_gb]
    return R.main()


if __name__ == "__main__":
    sys.exit(main() or 0)
