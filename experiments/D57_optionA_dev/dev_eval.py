"""D57 development-test evaluation (UNSCORED, PROPOSAL; offline, no MuJoCo). Applies the pass/fail rules of
DECISION_TABLE.md §4 to paired development tours: ON (the candidate) against OFF (the current controller) on the same
D57 development seeds. Audit fields (phase_end_core_pose, phases, turn_logs) are read here, after the run; nothing
here feeds back into a controller.

  python -B dev_eval.py --candidate A2|A4|A1|A3p|A5 --on DIR --on-tag TAG --off DIR --off-tag TAG --seeds 29875,...
      [--plans DIR (A5: the ON plans, checked for excluded edges; A3p: dev_compile_summary.json there)] --out FILE

Verdicts: PASS (every rule passes), FAIL (any rule fails), BETWEEN (no fail, at least one rule in its stated band),
UNDECIDABLE (too little data: a rule had nothing to test), VOID (a harness error or void start in a needed run).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "D52_receive_squaring"))
import a2_match as AM  # noqa: E402

CAND_PHASE_PREFIX = {"A2": ("A2B_",), "A1": ("CG",), "A3p": ("CG",), "A4": ("SQ",), "A5": ()}
PEN_MAX_MM = 0.5                 # TA.T["penetration_mm"] (G2 per-move limit)
CORE_LIMIT, DRIFT_LIMIT = 2.0, 1.0   # §5.2 limits (two_arm CORE_ROT_MOVE_DEG, T["nontarget_drift_deg"])
A2_MIS_MAX = 0.4                 # OPTION_DESIGNS §1.2 A2 C1
A2_DROP_BAND = (-0.50, -0.15)    # C4: ON - OFF mean first-attempt straddle aperture (mm)
A2_MAX_STRADDLE = 55.95          # C2's line, applied to every ON straddle first attempt
A2_C1_WORSE_MAX = 0.15           # c1 apertures not worse by more than this (mm), new for dev seeds
A4_R0_MAX = 0.5                  # pre-turn residual about A's y and z (deg), as the A3/A4 in-tour line
A4_PASS, A4_FAIL = 1.3, 1.5      # core rotation on squared turns: < 1.3 pass, >= 1.5 fail (OPTION_DESIGNS rev. 1)
A4_SQ_STEP_MAX = 2.0             # the squaring step's own core rotation (honesty condition), deg
A1_PASS, A1_FAIL = 0.3, 0.5      # mean |residual| about the receiver's pad-plane axes at the end of H2 / R2 (deg)
A3P_ORTHO_MIN = 0.80


def residual_deg(R) -> np.ndarray:
    """Core residual in the frame R is expressed in (deg): rotvec of R Q^T, Q the nearest axis-aligned rotation."""
    return np.degrees(AM.nearest_axis_rotation(np.asarray(R, float))[1])


def angle_deg(R0, R1) -> float:
    return float(np.degrees(np.linalg.norm(AM.rotvec(np.asarray(R0, float).T @ np.asarray(R1, float)))))


def load(dirpath: str, seed: int, tag: str) -> dict:
    return json.loads((Path(dirpath) / f"tour_{seed}_{tag}.json").read_text(encoding="utf-8"))


def first_aperture(log: dict):
    att = log.get("attempts") or []
    return None if not att else att[0].get("aperture_end_mm")


def b_receive_logs(rec: dict) -> dict:
    return {k: v for k, v in (rec.get("handoff_logs") or {}).items() if "attempts" in v}


def turns(rec: dict) -> dict:
    return rec.get("turn_logs") or {}


def rule(name, status, detail) -> dict:
    return {"rule": name, "status": status, "detail": detail}


def combine(rules: list) -> str:
    st = [r["status"] for r in rules]
    if "VOID" in st:
        return "VOID"
    if "FAIL" in st:
        return "FAIL"
    if "UNDECIDABLE" in st:
        return "UNDECIDABLE"
    if "BETWEEN" in st:
        return "BETWEEN"
    return "PASS"


# ---- common rules ------------------------------------------------------------------------------------------------------
def common_rules(cand: str, pairs: list) -> list:
    out = []
    bad = [s for s, on, off in pairs if on.get("harness_error") or off.get("harness_error") or on.get("void")
           or off.get("void")]
    out.append(rule("S1 runs valid", "VOID" if bad else "PASS", {"invalid_seeds": bad}))
    if bad:
        return out
    new_stops, mode_bad, phase_bad, state_bad = [], [], [], []
    for s, on, off in pairs:
        so, sf = on.get("safe_stop"), off.get("safe_stop")
        if so and not (sf and sf.get("reason") == so.get("reason") and sf.get("op") == so.get("op")):
            new_stops.append({"seed": s, "on": so, "off": sf})
        want = None if cand == "A5" else ("A1" if cand == "A3p" else cand)
        got = (on.get("optA") or {}).get("candidate")
        if got != want or off.get("optA") is not None:
            mode_bad.append({"seed": s, "on": got, "off_has_optA": off.get("optA") is not None})
        for name, ph in (on.get("phases") or {}).items():
            if CAND_PHASE_PREFIX[cand] and name.startswith(CAND_PHASE_PREFIX[cand]):
                flags = {k: ph.get(k) for k in ("unsupported_steps", "robot_cube_nonpad", "arm_arm", "robot_table")
                         if ph.get(k)}
                if (ph.get("pen_cubie") or 0.0) > PEN_MAX_MM:
                    flags["pen_cubie"] = ph["pen_cubie"]
                if flags:
                    phase_bad.append({"seed": s, "phase": name, "flags": flags})
        if not so and not on.get("state_matches_expected"):
            state_bad.append(s)
    out.append(rule("S2 no new SAFE_STOP", "FAIL" if new_stops else "PASS", new_stops))
    out.append(rule("S3 candidate phases clean (support, contacts, penetration)", "FAIL" if phase_bad else "PASS",
                    phase_bad))
    out.append(rule("S4 final state as expected (oracle)", "FAIL" if state_bad else "PASS", {"seeds": state_bad}))
    out.append(rule("S5 run modes as labelled", "FAIL" if mode_bad else "PASS", mode_bad))
    return out


# ---- candidate rules ---------------------------------------------------------------------------------------------------
def a2_rules(pairs: list) -> list:
    mis, skipped, d_str, d_c1, on_str, retries = [], [], [], [], [], []
    for s, on, off in pairs:
        logs = on.get("optA_log") or {}
        for key, e in logs.items():
            a2 = e.get("a2") or {}
            if "final_mis_BA_deg" in a2:
                mis.append(abs(a2["final_mis_BA_deg"][2]))
            if a2.get("skipped"):
                skipped.append({"seed": s, "k": key})
        hb_on, hb_off = b_receive_logs(on), b_receive_logs(off)
        for k, lg in hb_on.items():
            ap = first_aperture(lg)
            if on.get("hold") == "straddle" and ap is not None:
                on_str.append(ap)
            if on.get("hold") == "straddle" and (len(lg.get("attempts") or []) > 1 or lg.get("A2_ok") is False):
                retries.append({"seed": s, "k": k})
            if k in hb_off and ap is not None and first_aperture(hb_off[k]) is not None:
                (d_str if on.get("hold") == "straddle" else d_c1).append(ap - first_aperture(hb_off[k]))
    r = [rule("A2-1 |mis_BA_z| <= 0.4 deg after the roll, none skipped",
              "UNDECIDABLE" if not mis else ("FAIL" if skipped or max(mis) > A2_MIS_MAX else "PASS"),
              {"n": len(mis), "max": max(mis) if mis else None, "skipped": skipped})]
    if not d_str:
        r.append(rule("A2-2 straddle aperture drop 0.15-0.50 mm (paired)", "UNDECIDABLE", {"n": 0}))
    else:
        m = float(np.mean(d_str))
        r.append(rule("A2-2 straddle aperture drop 0.15-0.50 mm (paired)",
                      "PASS" if A2_DROP_BAND[0] <= m <= A2_DROP_BAND[1] else "FAIL", {"n": len(d_str), "mean_mm": m}))
    r.append(rule("A2-3 straddle first attempts <= 55.95 mm, no straddle retry",
                  "UNDECIDABLE" if not on_str else
                  ("FAIL" if max(on_str) > A2_MAX_STRADDLE or retries else "PASS"),
                  {"n": len(on_str), "max_mm": max(on_str) if on_str else None, "retries": retries}))
    m1 = float(np.mean(d_c1)) if d_c1 else None
    r.append(rule("A2-4 c1 apertures not worse by > 0.15 mm (paired mean)",
                  "UNDECIDABLE" if m1 is None else ("FAIL" if m1 > A2_C1_WORSE_MAX else "PASS"),
                  {"n": len(d_c1), "mean_mm": m1}))
    return r


def a4_rules(pairs: list) -> list:
    r0_bad, cores, paired, steps, n_sq, n_skip = [], [], [], [], 0, 0
    for s, on, off in pairs:
        pose = on.get("phase_end_core_pose") or {}
        for tag, e in (on.get("optA_log") or {}).items():
            a4 = e.get("a4")
            if a4 is None:
                continue
            if a4.get("skipped"):
                n_skip += 1
                continue
            n_sq += 1
            if f"TA_{tag}" in pose:
                r0 = residual_deg(pose[f"TA_{tag}"]["A"]["R"])
                if max(abs(r0[1]), abs(r0[2])) > A4_R0_MAX:
                    r0_bad.append({"seed": s, "tag": tag, "r0_deg": r0.round(3).tolist()})
            if f"Z_{tag}" in pose and f"SQ6_{tag}" in pose:
                steps.append({"seed": s, "tag": tag, "deg": angle_deg(pose[f"Z_{tag}"]["A"]["R"],
                                                                      pose[f"SQ6_{tag}"]["A"]["R"])})
            t_on = turns(on).get(tag, {}).get("move", {})
            if "core_rot_deg" in t_on:
                cores.append(t_on["core_rot_deg"])
                t_off = turns(off).get(tag, {}).get("move", {})
                if "core_rot_deg" in t_off:
                    paired.append((t_on["core_rot_deg"], t_off["core_rot_deg"]))
    if n_sq == 0:
        return [rule("A4-0 squared turns exist", "UNDECIDABLE", {"squared": 0, "skipped": n_skip})]
    out = [rule("A4-1 pre-turn residual about A's y, z <= 0.5 deg", "FAIL" if r0_bad else "PASS",
                {"squared": n_sq, "skipped": n_skip, "bad": r0_bad})]
    mx = max(cores) if cores else None
    out.append(rule("A4-2 core rotation on squared turns < 1.3 (fail >= 1.5)",
                    "UNDECIDABLE" if mx is None else ("FAIL" if mx >= A4_FAIL else
                                                      ("PASS" if mx < A4_PASS else "BETWEEN")),
                    {"n": len(cores), "max": mx}))
    if paired:
        m_on, m_off = float(np.mean([a for a, _ in paired])), float(np.mean([b for _, b in paired]))
        out.append(rule("A4-3 paired mean core rotation not worse", "PASS" if m_on <= m_off else "FAIL",
                        {"n": len(paired), "on": m_on, "off": m_off}))
    else:
        out.append(rule("A4-3 paired mean core rotation not worse", "UNDECIDABLE", {"n": 0}))
    big = [x for x in steps if x["deg"] > A4_SQ_STEP_MAX]
    out.append(rule("A4-4 squaring step's own core rotation <= 2.0 deg",
                    "UNDECIDABLE" if not steps else ("FAIL" if big else "PASS"), {"n": len(steps), "over": big}))
    return out


def a1_rules(pairs: list) -> list:
    res, worse = [], []
    for s, on, off in pairs:
        pose = on.get("phase_end_core_pose") or {}
        for key, e in (on.get("optA_log") or {}).items():
            if "a1" not in e:
                continue
            k, _, att = key[1:].partition("a")       # B receive "k7a2" (attempt 2), A receive "k7"
            if att:
                ph, side = (f"H2_{k}" if att == "1" else f"H2_{k}#{att}"), "B"
            else:
                ph, side = f"R2_{k}", "A"
            if ph in pose:
                r = residual_deg(pose[ph][side]["R"])
                res.append(float(np.mean([abs(r[0]), abs(r[2])])))
        hb_on, hb_off = b_receive_logs(on), b_receive_logs(off)
        for k, lg in hb_on.items():
            if (len(lg.get("attempts") or []) > 1 or lg.get("A2_ok") is False) and not (
                    k in hb_off and (len(hb_off[k].get("attempts") or []) > 1 or hb_off[k].get("A2_ok") is False)):
                worse.append({"seed": s, "k": k})
    if not res:
        return [rule("A1-1 receiver pad-plane residual", "UNDECIDABLE", {"n": 0})]
    m = float(np.mean(res))
    return [rule("A1-1 mean |residual| about the receiver's pad-plane axes <= 0.3 (fail > 0.5)",
                 "PASS" if m <= A1_PASS else ("FAIL" if m > A1_FAIL else "BETWEEN"), {"n": len(res), "mean": m}),
            rule("A1-2 no new A2/I1 retry or failure", "FAIL" if worse else "PASS", worse)]


def a5_rules(pairs: list, plans: str | None, variant_edges: list) -> list:
    out = []
    if plans is None:
        out.append(rule("A5-1 no excluded edge in the ON plans", "UNDECIDABLE", "no --plans"))
    else:
        hit = []
        ex = {tuple(map(str, e)) for e in variant_edges}
        for s, _, _ in pairs:
            p = json.loads((Path(plans) / f"seq_{s + 500000}.json").read_text(encoding="utf-8"))
            hit += [s for st in p.get("steps", []) if tuple(map(str, st.get("edge", []))) in ex]
        out.append(rule("A5-1 no excluded edge in the ON plans", "FAIL" if hit else "PASS", {"seeds": hit}))
    bad, cores = [], []
    for s, on, _ in pairs:
        for tag, t in turns(on).items():
            mv = t.get("move") or {}
            cores.append(mv.get("core_rot_deg", 0.0))
            if not mv.get("ok_all", False):
                bad.append({"seed": s, "tag": tag, "core": mv.get("core_rot_deg"),
                            "drift": mv.get("nontarget_drift_deg")})
    out.append(rule("A5-2 every ON turn passes its per-move checks", "UNDECIDABLE" if not cores else
                    ("FAIL" if bad else "PASS"), {"n": len(cores), "bad": bad, "max_core": max(cores or [0.0])}))
    return out


def a3p_rules(plans: str | None) -> list:
    if plans is None:
        return [rule("A3p-1 orthogonal receives >= 80 % in the dev plans", "UNDECIDABLE", "no --plans")]
    s = json.loads((Path(plans) / "dev_compile_summary.json").read_text(encoding="utf-8"))
    rec = sum(r.get("receives", 0) for r in s["records"])
    par = sum(r.get("parallel", 0) for r in s["records"])
    frac = (rec - par) / rec if rec else 0.0
    return [rule("A3p-1 orthogonal receives >= 80 % in the dev plans", "PASS" if rec and frac >= A3P_ORTHO_MIN
                 else ("UNDECIDABLE" if not rec else "FAIL"), {"receives": rec, "orthogonal_frac": frac}),
            rule("A3p-2 compile failures <= 5 % (P-183 D6)", s.get("p183_d6", "UNDECIDABLE"),
                 {"compiled_ok": s.get("compiled_ok"), "n": len(s["records"])})]


def evaluate(cand: str, pairs: list, plans: str | None = None, a5_edges: list | None = None) -> dict:
    rules = common_rules(cand, pairs)
    if combine(rules) != "VOID":
        if cand == "A2":
            rules += a2_rules(pairs)
        elif cand == "A4":
            rules += a4_rules(pairs)
        elif cand == "A1":
            rules += a1_rules(pairs)
        elif cand == "A3p":
            rules += a3p_rules(plans) + a1_rules(pairs)
        elif cand == "A5":
            rules += a5_rules(pairs, plans, a5_edges or [])
    return {"candidate": cand, "seeds": [s for s, _, _ in pairs], "verdict": combine(rules), "rules": rules,
            "scope": "development seeds only (D57); UNSCORED; not evidence for any pilot"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--candidate", required=True, choices=["A1", "A2", "A3p", "A4", "A5"])
    ap.add_argument("--on", required=True)
    ap.add_argument("--on-tag", required=True)
    ap.add_argument("--off", required=True)
    ap.add_argument("--off-tag", required=True)
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--plans", default=None)
    ap.add_argument("--a5-variant", default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.path.insert(0, str(HERE))
    import dev_seeds as DS                    # noqa: E402
    seeds = [int(x) for x in a.seeds.split(",") if x.strip()]
    for s in seeds:
        DS.check_seed(s)
    pairs = [(s, load(a.on, s, a.on_tag), load(a.off, s, a.off_tag)) for s in seeds]
    edges = None
    if a.candidate == "A5":
        from dev_compile import A5_EDGES       # noqa: E402  (constants only)
        edges = A5_EDGES[a.a5_variant]
    res = evaluate(a.candidate, pairs, a.plans, edges)
    Path(a.out).write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    print("DEV_EVAL", a.candidate, res["verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
