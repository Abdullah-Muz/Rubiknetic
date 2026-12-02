"""FROZEN.md §7: checks V1-V3 (and V5 if present) on the dev-seed validation records; prints one line per check and
writes validation_checks.json. Exit code 1 if any check fails."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

V = Path(__file__).resolve().parent / "validation"


def j(name):
    return json.loads((V / name).read_text())


def main() -> None:
    st, z, z0, z1, a3 = (j(n) for n in ("dist57_b1c_50323.json", "v1_zero_full.json", "v2_zero_upto0.json",
                                         "v2_zero_upto1.json", "v3_actions_upto0.json"))
    checks = {}
    # V1: oracle at theta = 0 == B1c at dist57 through the frozen stress harness (every per-move field, verdict, trial,
    # start, disturbance)
    checks["V1_identity_theta0_vs_stress_run"] = (
        st["g2_pass"] == z["g2_pass"] and st["fail_reasons"] == z["fail_reasons"] and st["per_move"] == z["per_move"]
        and st["trial"] == z["trial"] and st["t0"] == z["t0"] and st["disturbance"] == z["disturbance"]
        and st["reachable_failure"] == z["reachable_failure"])
    # V2: truncation does not change the moves that are run
    checks["V2_truncation_upto0"] = z0["per_move"] == z["per_move"][:1] and z0["t0"] == z["t0"] and len(z0["per_move"]) == 1
    checks["V2_truncation_upto1"] = z1["per_move"] == z["per_move"][:2] and z1["t0"] == z["t0"] and len(z1["per_move"]) == 2
    # V3: action law: clip(c + p * pulse) at exactly the §4 pulse decisions; onset == DistArm's logged onset
    lg = a3["oracle_log"][0]
    th = np.array(lg["theta"])
    c, p = th[:6], th[6:]
    on, n = lg["onset_w"], lg["n"]
    pulse = set(range(on // 100, (on + n) // 100 + 2))
    acts = np.array(lg["actions"])
    want = np.array([np.clip(c + (p if i in pulse else 0.0), -1, 1) for i in range(len(acts))])
    dist_on = a3["disturbance"]["pulses"][0]["onset_w"]
    checks["V3_action_law"] = bool(np.allclose(acts, want, atol=1e-9)) and set(lg["pulse_decisions"]) == pulse
    checks["V3_onset_matches_DistArm"] = on == dist_on
    checks["V3_pulse_decisions_cover_pulse"] = min(pulse) * 100 <= dist_on and (max(pulse)) * 100 >= dist_on + n
    checks["V3_residual_changes_run"] = a3["per_move"][0] != z["per_move"][0]
    checks["V3_zero_run_actions_all_zero"] = all(np.all(np.array(m["actions"]) == 0.0) for m in z["oracle_log"])
    info = {"n_decisions_move0": len(acts), "pulse_decisions": sorted(pulse), "onset_w": on,
            "v1_pass": z["g2_pass"], "v1_rot": [round(p["core_rot_deg"], 4) for p in z["per_move"]],
            "v3_rot0": a3["per_move"][0]["core_rot_deg"], "v3_slip0": a3["per_move"][0]["core_slip_mm"],
            "v1_fitness": z["fitness"], "v3_fitness": a3["fitness"]}
    sm = V / "smoke" / "50323"
    if sm.exists():
        recs = [json.loads(f.read_text()) for f in sorted(sm.glob("k0_g0_i*.json"))]
        checks["V5_smoke_generation_complete"] = len(recs) == 10 and all(r["per_move"] for r in recs)
        info["v5_fitness"] = [round(r["fitness"], 4) for r in recs]
        info["v5_pass"] = [r["passes"] for r in recs]
    for k, v in checks.items():
        print(("OK  " if v else "FAIL"), k)
    print(json.dumps(info))
    (V.parent / "validation_checks.json").write_text(json.dumps({"checks": checks, "info": info}, indent=1))
    sys.exit(0 if all(checks.values()) else 1)


if __name__ == "__main__":
    main()
