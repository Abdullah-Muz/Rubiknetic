"""D66: "how close the others came", written a second time and apart from margins.py (UNSCORED; records only; no MuJoCo).

Uses nothing of margins.py, tables.py or the judge criteria.py. Worked out from raw signals, traces and stored poses where they allow it ("raw"), otherwise read from the record ("read"). One-layer tours only. The lost cube of s28149 (from its third carry on) is left out and said so.
Writes results/margins_second.json.
"""
import glob
import json
import os
import re

import numpy as np

ROOT = os.environ.get("RUBIKNETIC_ROOT", "/mnt/c/dev/Rubiknetic")
AIM = os.environ.get("RUBIKNETIC_AIM", "/mnt/c/dev/Rubiknetic_wt_d62_design") + "/experiments/D62_g4_repairs/out/aim3"
FILES = [f[:-5] for g in ("pilot_d10/run/results/D10", "pilot_r2/run/results/PR2", "pilot_r3/run/results/PR3") for f in sorted(glob.glob(f"{ROOT}/experiments/E9_scored_g4/{g}/s?????.json"))] + [f[:-5] for f in sorted(glob.glob(f"{AIM}/d??????/SEALED_tour.json"))]


def turned(R0, R1) -> float:
    """Angle between two attitudes, by the quaternion of the difference."""
    D = np.array(R1, float) @ np.array(R0, float).T
    return float(np.degrees(2 * np.arcsin(min(1.0, np.sqrt(max(0.0, (3 - np.trace(D)) / 4))))))


def tour(path: str) -> list:
    rec = json.load(open(path + ".json", encoding="utf-8"))
    if rec["hold"] != "c1":
        return []
    name = rec.get("tid") or os.path.basename(path)
    S, tr = np.load(path + ".signals.npz"), np.load(path + ".trace.npz")["tr"]
    pose, order, out = rec["phase_end_core_pose"], list(rec["phases"]), []
    end = order.index("C2_carry#3") if name == "s28149" else len(order)
    put = lambda what, value, limit, where, how: out.append((what, abs(float(value)) / limit, float(value), name, where, how))  # noqa: E731
    worst = 0.0
    for n, ph in enumerate(order[:end]):
        kind, _, tag = ph.partition("_")
        if "pen_cubie" in rec["phases"][ph]:
            worst = max(worst, rec["phases"][ph]["pen_cubie"])
        if kind == "TURN" and ph in pose:
            before = [p for p in order[:n] if p == f"TA_{tag}"][-1]
            put("twist of the cube, 2.0 deg", turned(pose[before]["A"]["R"], pose[ph]["A"]["R"]), 2, tag, "raw")
            put("slip in a turn, 1.0 mm", np.linalg.norm(np.subtract(pose[ph]["A"]["p_mm"], pose[before]["A"]["p_mm"])), 1, tag, "raw")
            m = rec["turn_logs"][tag]["move"]
            put("drift of the other layers, 1.0 deg", m["nontarget_drift_deg"], 1, tag, "read")
            put("angle error of a turn, 2.0 deg", m["turn_error_deg"], 2, tag, "read")
            put("jam stop, wrist torque with noise, 1.0 Nm", m["ft_tau_z_max_Nm"], 1, tag, "read")
            put("pieces into each other in a turn, 0.5 mm", m["pen_cubie_mm"], .5, tag, "read")
        if re.fullmatch(r"H2_\d+(#\d+)?", ph):
            w = float(S[ph + "|apB"][-1])
            out.append(("width of arm B's grip, 54.68 to 56.18 mm", abs(w - 55.43) / .75, w, name, ph, "raw"))
        if re.fullmatch(r"[HR]6_\d+", ph):
            who, k = ("B", "H2_") if ph[0] == "H" else ("A", "R2_")
            shut = [p for p in order[:n] if p.split("#")[0] == k + tag]
            if shut:
                a, b = pose[shut[-1]][who], pose[ph][who]
                put("turn in a handoff, 2.0 deg", turned(a["R"], b["R"]), 2, ph, "raw")
                put("shift in a handoff, 1.0 mm", np.linalg.norm(np.subtract(a["p_mm"], b["p_mm"])), 1, ph, "raw")
        if re.fullmatch(r"H4_\d+", ph):
            t, load = S[ph + "|t"], S[ph + "|f"][:, 2] - S["tare"][2]
            wide = 58.5 if S[ph + "|padA_z"][0] > .7 else 57.0
            i = int(np.argmax(S[ph + "|apA"] > wide))
            start, i0, looks = t[i], i, 0
            while True:                                                                    # the robot's rule once more: look by look until it says ok
                j = i0
                while j < len(t) and t[j] < start + .15 - 1e-9:
                    j += 1
                if j >= len(t):
                    break
                looks += 1
                mean, slope = float(load[i0:j].mean()), float(np.polyfit(t[i0:j] - t[i0], load[i0:j], 1)[0])
                if mean >= .11:
                    true = tr[np.searchsorted(tr[:, 0], t[i0:j] - 1e-6), 16].mean() - tr[np.searchsorted(tr[:, 0], S["H0|t"][-60:] - 1e-6), 16].mean()
                    out.append(("load at the release check, at least 0.11 N", .11 / mean, mean, name, f"{ph} look {looks}, {true:.3f} N without noise", "raw"))
                    break
                if not (mean < -.11 or slope > 2.5) or looks == 4:
                    break
                start, i0 = t[j], j + 1                                             # the sample that closes a look belongs to none
    put("pieces into each other, any phase, 0.5 mm", worst, .5, "largest of the tour", "read")
    put("tilt of the magnets, 5 deg", rec["magnets"]["max_near_tilt_deg"], 5, "largest of the tour", "read")
    return out


def main() -> None:
    A = [x for f in FILES for x in tour(f)]
    table = {}
    for what in dict.fromkeys(x[0] for x in A):
        v = sorted((x for x in A if x[0] == what), key=lambda x: -x[1])
        ok = [x for x in v if x[1] <= 1]
        table[what] = {"how": v[0][5], "operations": len(v), "over the limit": len(v) - len(ok), "largest passing share": round(ok[0][1], 3), "three nearest": [[round(x[1], 3), round(x[2], 3), x[3], x[4]] for x in ok[:3]]}
    table = dict(sorted(table.items(), key=lambda x: -x[1]["largest passing share"]))
    for k, v in table.items():
        print(f"{k:46s} {v['how']:4s} n {v['operations']:4d} over {v['over the limit']} largest passing {v['largest passing share']:.3f}", v["three nearest"][:1])
    R = [x for x in A if x[0].startswith("load at the release")]
    table["release check: accepted only at the second or a later look"] = {"releases": len(R), "of them": sum(" look 1," not in x[4] for x in R)}
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results/margins_second.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(table, indent=1) + "\n")
    print(table["release check: accepted only at the second or a later look"])


if __name__ == "__main__":
    main()
