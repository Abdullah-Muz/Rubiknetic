"""D57 development-test evaluation (UNSCORED, PROPOSAL; offline, no MuJoCo). Applies the pass/fail rules of
DECISION_TABLE.md §4 to paired development tours: ON (the candidate) against OFF (the current controller) on the same
D57 development seeds. Audit fields (phase_end_core_pose, phases, turn_logs) are read here, after the run; nothing
here feeds back into a controller.

  python -B dev_eval.py --candidate A2|A4|A1|A3p|A5 --on DIR --on-tag TAG --off DIR --off-tag TAG --seeds 29875,...
      [--plans DIR (A5: the ON plans, checked for excluded edges; A3p: dev_compile_summary.json there)] --out FILE

Verdicts: PASS (every rule passes), FAIL (any rule fails), BETWEEN (no fail, at least one rule in its stated band),
UNDECIDABLE (too little data: a rule had nothing to test), VOID (a harness error or void start in a needed run).

Revision 1 (REVIEW_OPTA_INDEPENDENT.md):
  M6  ON and OFF events are matched by plan identity, not by op / handoff index (plan_identity): a handoff by (kind,
      A grasp, B grasp, occurrence), a turn by (move, side, A grasp, occurrence), a SAFE_STOP by its op's identity.
      The plan is the file named in each record's "plan" field. A1/A2/A4 run ON and OFF on the same plan (identity =
      index; S5 checks the plan files); A5/A3p on different plans (an ON event without an OFF counterpart is new).
      For a plan-changing candidate whose plans cannot be read, S2 and A1-2 are UNDECIDABLE.
  M5  every record carries the seeds' held-out status (dev_seeds.held_out_status): D2 is "candidate only: reused
      development seeds, not held out from the OFF controller".
  m6  displacement of the core across the A1 / A4 push (audit poses, both grippers' frames), recorded, not judged.
  m13 A1-1 also per receive geometry (the hook's "geometry": parallel / orthogonal).
  The ON records' candidate configuration ("cfg") is copied into the result for sweep.py select.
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
SAME_PLAN = ("A1", "A2", "A4")                    # ON runs the base plan, as OFF; A5 / A3p run their own plans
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


# ---- plan identity (review M6) ---------------------------------------------------------------------------------------
def plan_identity(ops: list) -> dict:
    """Identity keys of a compiled plan's ops, with seq_tour's own numbering: handoff k (1-based, every op that is not a
    turn or a carry), turn tag t<k> (+ "+" for further turns after the same handoff), op index."""
    seen, k = {}, 0
    out = {"handoff": {}, "turn": {}, "op": {}}
    for i, o in enumerate(ops):
        kind = o["op"]
        if kind == "turn":
            base = ("turn", o.get("move"), o.get("side"), o.get("A_gid"))
        elif kind == "carry":
            base = ("carry", o.get("A_gid"))
        else:
            base = (kind, o.get("A_gid"), o.get("B_gid"))
        n = seen.get(base, 0)
        seen[base] = n + 1
        key = base + (n,)
        out["op"][i] = key
        if kind == "turn":
            tag = f"t{k}"
            while tag in out["turn"]:
                tag += "+"
            out["turn"][tag] = key
        elif kind != "carry":
            k += 1
            out["handoff"][k] = key
    return out


_PLAN_CACHE: dict = {}


def plan_ops(rec: dict):
    """The ops of the plan a record ran (its "plan" field); None if absent or unreadable."""
    path = rec.get("plan")
    if not path:
        return None
    if path not in _PLAN_CACHE:
        try:
            _PLAN_CACHE[path] = json.loads(Path(path).read_text(encoding="utf-8"))["ops"]
        except (OSError, ValueError, KeyError):
            _PLAN_CACHE[path] = None
    return _PLAN_CACHE[path]


class Matcher:
    """ON / OFF event matching for one seed: by plan identity when both plans are readable; by index when they are not
    and the candidate runs the same plan as OFF (identity = index on one plan); otherwise unmatchable (None keys)."""

    def __init__(self, cand: str, on: dict, off: dict):
        po, pf = plan_ops(on), plan_ops(off)
        if po is not None and pf is not None:
            self.mode, self.on, self.off = "identity", plan_identity(po), plan_identity(pf)
        elif cand in SAME_PLAN:
            self.mode, self.on, self.off = "index", None, None
        else:
            self.mode, self.on, self.off = "none", None, None

    def _key(self, ident, what, x):
        if self.mode == "none":
            return None
        if self.mode == "index":
            return (what, x)
        return ident[what].get(x)

    def op_on(self, i):
        return self._key(self.on, "op", i)

    def op_off(self, i):
        return self._key(self.off, "op", i)

    def handoff_on(self, k):
        return self._key(self.on, "handoff", int(k))

    def handoff_off(self, k):
        return self._key(self.off, "handoff", int(k))

    def turn_on(self, tag):
        return self._key(self.on, "turn", tag)

    def off_handoffs(self) -> dict:
        """identity key -> OFF handoff k (as in the record's handoff_logs keys)."""
        if self.mode == "identity":
            return {v: str(k) for k, v in self.off["handoff"].items()}
        return None

    def off_turns(self) -> dict:
        if self.mode == "identity":
            return {v: t for t, v in self.off["turn"].items()}
        return None


def matched_off_handoff(m: Matcher, k):
    """The OFF handoff_logs key matching ON handoff k, or None (no counterpart / unmatchable)."""
    if m.mode == "index":
        return str(k)
    if m.mode == "identity":
        return m.off_handoffs().get(m.handoff_on(k))
    return None


def matched_off_turn(m: Matcher, tag):
    if m.mode == "index":
        return tag
    if m.mode == "identity":
        return m.off_turns().get(m.turn_on(tag))
    return None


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
    new_stops, mode_bad, phase_bad, state_bad, unmatched = [], [], [], [], []
    for s, on, off in pairs:
        so, sf = on.get("safe_stop"), off.get("safe_stop")
        if so:
            m = Matcher(cand, on, off)
            if m.mode == "none":
                unmatched.append(s)
            else:
                k_on = m.op_on(so.get("op"))
                k_off = m.op_off(sf.get("op")) if sf else None
                if not (sf and sf.get("reason") == so.get("reason") and k_on is not None and k_on == k_off):
                    new_stops.append({"seed": s, "on": so, "off": sf, "match": m.mode,
                                      "on_identity": None if k_on is None else list(k_on)})
        want = None if cand == "A5" else ("A1" if cand == "A3p" else cand)
        got = (on.get("optA") or {}).get("candidate")
        if got != want or off.get("optA") is not None:
            mode_bad.append({"seed": s, "on": got, "off_has_optA": off.get("optA") is not None})
        p_on, p_off = on.get("plan"), off.get("plan")
        if not p_on or not p_off:
            mode_bad.append({"seed": s, "plan": "record without a plan field"})
        elif (cand in SAME_PLAN) != (p_on == p_off):
            mode_bad.append({"seed": s, "plan_on": p_on, "plan_off": p_off,
                             "want": "same plan as OFF" if cand in SAME_PLAN else "a plan other than OFF's"})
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
    out.append(rule("S2 no new SAFE_STOP (matched by plan identity)",
                    "FAIL" if new_stops else ("UNDECIDABLE" if unmatched else "PASS"),
                    {"new": new_stops, "unmatchable_seeds": unmatched}))
    out.append(rule("S3 candidate phases clean (support, contacts, penetration)", "FAIL" if phase_bad else "PASS",
                    phase_bad))
    out.append(rule("S4 final state as expected (oracle)", "FAIL" if state_bad else "PASS", {"seeds": state_bad}))
    out.append(rule("S5 run modes and plan files as labelled", "FAIL" if mode_bad else "PASS", mode_bad))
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


def _disp(pose: dict, before: str, after: str) -> dict | None:
    """Core displacement (mm) between two phase ends, in A's and B's gripper frames (audit poses; m6)."""
    if before not in pose or after not in pose:
        return None
    return {side: round(float(np.linalg.norm(np.subtract(pose[after][side]["p_mm"], pose[before][side]["p_mm"]))), 4)
            for side in ("A", "B") if "p_mm" in pose[before].get(side, {}) and "p_mm" in pose[after].get(side, {})}


def a4_rules(pairs: list) -> list:
    r0_bad, cores, paired, steps, n_sq, n_skip, r0_all, disp, unpaired = [], [], [], [], 0, 0, [], [], []
    for s, on, off in pairs:
        pose = on.get("phase_end_core_pose") or {}
        m = Matcher("A4", on, off)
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
                r0_all.append(float(max(abs(r0[1]), abs(r0[2]))))
                if max(abs(r0[1]), abs(r0[2])) > A4_R0_MAX:
                    r0_bad.append({"seed": s, "tag": tag, "r0_deg": r0.round(3).tolist()})
            if f"Z_{tag}" in pose and f"SQ6_{tag}" in pose:
                steps.append({"seed": s, "tag": tag, "deg": angle_deg(pose[f"Z_{tag}"]["A"]["R"],
                                                                      pose[f"SQ6_{tag}"]["A"]["R"])})
            dd = _disp(pose, f"SQ3_{tag}", f"SQ4_{tag}")
            if dd is not None:
                disp.append({"seed": s, "tag": tag, **dd})
            t_on = turns(on).get(tag, {}).get("move", {})
            if "core_rot_deg" in t_on:
                cores.append(t_on["core_rot_deg"])
                t_off_tag = matched_off_turn(m, tag)          # M6: the same turn by plan identity
                t_off = turns(off).get(t_off_tag, {}).get("move", {}) if t_off_tag is not None else {}
                if "core_rot_deg" in t_off:
                    paired.append((t_on["core_rot_deg"], t_off["core_rot_deg"]))
                else:
                    unpaired.append({"seed": s, "tag": tag})
    if n_sq == 0:
        return [rule("A4-0 squared turns exist", "UNDECIDABLE", {"squared": 0, "skipped": n_skip})]
    out = [rule("A4-1 pre-turn residual about A's y, z <= 0.5 deg", "FAIL" if r0_bad else "PASS",
                {"squared": n_sq, "skipped": n_skip, "bad": r0_bad, "max_r0_deg": max(r0_all) if r0_all else None,
                 "displacement_mm": disp})]
    mx = max(cores) if cores else None
    out.append(rule("A4-2 core rotation on squared turns < 1.3 (fail >= 1.5)",
                    "UNDECIDABLE" if mx is None else ("FAIL" if mx >= A4_FAIL else
                                                      ("PASS" if mx < A4_PASS else "BETWEEN")),
                    {"n": len(cores), "max": mx}))
    if paired:
        m_on, m_off = float(np.mean([a for a, _ in paired])), float(np.mean([b for _, b in paired]))
        out.append(rule("A4-3 paired mean core rotation not worse", "PASS" if m_on <= m_off else "FAIL",
                        {"n": len(paired), "on": m_on, "off": m_off, "unpaired": unpaired}))
    else:
        out.append(rule("A4-3 paired mean core rotation not worse", "UNDECIDABLE", {"n": 0, "unpaired": unpaired}))
    big = [x for x in steps if x["deg"] > A4_SQ_STEP_MAX]
    out.append(rule("A4-4 squaring step's own core rotation <= 2.0 deg",
                    "UNDECIDABLE" if not steps else ("FAIL" if big else "PASS"), {"n": len(steps), "over": big}))
    return out


def _retried(lg: dict) -> bool:
    return len(lg.get("attempts") or []) > 1 or lg.get("A2_ok") is False


def a1_rules(pairs: list, cand: str = "A1") -> list:
    res, worse, geo, disp, unmatched = [], [], {}, [], []
    for s, on, off in pairs:
        pose = on.get("phase_end_core_pose") or {}
        for key, e in (on.get("optA_log") or {}).items():
            if "a1" not in e:
                continue
            k, _, att = key[1:].partition("a")       # B receive "k7a2" (attempt 2), A receive "k7"
            suf = "" if att in ("", "1") else f"#{att}"
            if att:
                ph, side = f"H2_{k}{suf}", "B"
            else:
                ph, side = f"R2_{k}", "A"
            dd = _disp(pose, f"CG2_{k}{suf}", f"CG3_{k}{suf}")
            if dd is not None:
                disp.append({"seed": s, "key": key, **dd})
            if ph in pose:
                r = residual_deg(pose[ph][side]["R"])
                v = float(np.mean([abs(r[0]), abs(r[2])]))
                res.append(v)
                geo.setdefault(e["a1"].get("geometry", "unknown"), []).append(v)
        m = Matcher(cand, on, off)
        hb_on, hb_off = b_receive_logs(on), b_receive_logs(off)
        for k, lg in hb_on.items():
            if not _retried(lg):
                continue
            if m.mode == "none":
                unmatched.append({"seed": s, "k": k})
                continue
            ko = matched_off_handoff(m, k)            # M6: the same handoff by plan identity
            if not (ko is not None and ko in hb_off and _retried(hb_off[ko])):
                worse.append({"seed": s, "k": k, "off_k": ko, "match": m.mode})
    by_geo = {g: {"n": len(v), "mean": float(np.mean(v))} for g, v in sorted(geo.items())}
    if not res:
        return [rule("A1-1 receiver pad-plane residual", "UNDECIDABLE", {"n": 0, "displacement_mm": disp})]
    mres = float(np.mean(res))
    return [rule("A1-1 mean |residual| about the receiver's pad-plane axes <= 0.3 (fail > 0.5)",
                 "PASS" if mres <= A1_PASS else ("FAIL" if mres > A1_FAIL else "BETWEEN"),
                 {"n": len(res), "mean": mres, "by_geometry": by_geo, "displacement_mm": disp}),
            rule("A1-2 no new A2/I1 retry or failure (matched by plan identity)",
                 "FAIL" if worse else ("UNDECIDABLE" if unmatched else "PASS"),
                 {"new": worse, "unmatchable": unmatched})]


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
            rules += a3p_rules(plans) + a1_rules(pairs, "A3p")
        elif cand == "A5":
            rules += a5_rules(pairs, plans, a5_edges or [])
    sys.path.insert(0, str(HERE))
    import dev_seeds as DS                    # noqa: E402  (constants only)
    seeds = [s for s, _, _ in pairs]
    cfgs = [(on.get("optA") or {}).get("cfg") for _, on, _ in pairs]
    return {"candidate": cand, "seeds": seeds, "verdict": combine(rules), "rules": rules,
            "cfg": cfgs[0] if cfgs and all(c == cfgs[0] for c in cfgs) else {"differs_between_seeds": cfgs},
            **DS.held_out_status(seeds),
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
