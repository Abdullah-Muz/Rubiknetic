"""Independent re-scorer of a G5 run folder (DRAFT PROPOSAL; NOT IN FORCE).

Shares NO code with the primary verdict: it imports nothing from ``rubiknetic.g5_scoring`` (a static test checks the
imports, with a positive control) and only the cube oracle from the project (``cube_logic.CubieCube`` and
``random_scramble``, the generator that defines the registered states). Written separately from the draft text:

  truth       the CUBIE route: scramble applied to a solved ``CubieCube`` (Kociemba permutation / orientation tables),
              converted to facelets with this module's own corner / edge facelet tables (Kociemba's facelet
              numbering; the verdict uses the geometric route ``GeometricCube`` + its own net layout);
  legality    own facelet -> cubie parser, round-trip check and ``CubieCube.invariant_violations`` (the verdict uses
              D27's ``legality.py``);
  statistics  exact binomial bounds by bisection on the binomial CDF in log space (the verdict uses scipy's beta);
  files       its own reading of MANIFEST.json, STARTS.txt, BEGUN.txt and the record files; the trial list and the
              placeholder values come from the manifest only.

Out of scope (verdict / integrity only, listed in every combined verdict): hash chains, ledger, code hashes, foreign
files, the attempt registry, the trial-list rebuild and skipped-draw rule. Same author team and same draft: the
agreement is code-independent, not author-independent.
"""
from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path

from rubiknetic.cube_logic import CubieCube, random_scramble

CONF = 0.95
H1_MAX_UPPER = 0.01
FACELET_WRONG_MAX = 0.005
COMP_TOL = 2.0
LETTERS = "URFDLB"

# Kociemba facelet numbering: U1..U9 = 0..8, R 9..17, F 18..26, D 27..35, L 36..44, B 45..53
CORNER_FACELETS = ((8, 9, 20), (6, 18, 38), (0, 36, 47), (2, 45, 11), (29, 26, 15), (27, 44, 24), (33, 53, 42),
                   (35, 17, 51))
CORNER_COLOURS = ("URF", "UFL", "ULB", "UBR", "DFR", "DLF", "DBL", "DRB")
EDGE_FACELETS = ((5, 10), (7, 19), (3, 37), (1, 46), (32, 16), (28, 25), (30, 43), (34, 52), (23, 12), (21, 41),
                 (50, 39), (48, 14))
EDGE_COLOURS = ("UR", "UF", "UL", "UB", "DR", "DF", "DL", "DB", "FR", "FL", "BL", "BR")
CENTRES = {4: "U", 13: "R", 22: "F", 31: "D", 40: "L", 49: "B"}


def to_facelets(c: CubieCube) -> str:
    f = [""] * 54
    for i, ch in CENTRES.items():
        f[i] = ch
    for i in range(8):
        for n in range(3):
            f[CORNER_FACELETS[i][(n + c.co[i]) % 3]] = CORNER_COLOURS[c.cp[i]][n]
    for i in range(12):
        for n in range(2):
            f[EDGE_FACELETS[i][(n + c.eo[i]) % 2]] = EDGE_COLOURS[c.ep[i]][n]
    return "".join(f)


def state_of_seed(seed: int, length: int) -> str:
    return to_facelets(CubieCube().apply_all(random_scramble(length, int(seed))))


def parse(f: str) -> CubieCube | None:
    if not isinstance(f, str) or len(f) != 54 or any(ch not in LETTERS for ch in f):
        return None
    if any(f[i] != ch for i, ch in CENTRES.items()):
        return None
    cp, co, ep, eo = [], [], [], []
    for i in range(8):
        ori = next((o for o in range(3) if f[CORNER_FACELETS[i][o]] in "UD"), None)
        if ori is None:
            return None
        c1, c2 = f[CORNER_FACELETS[i][(ori + 1) % 3]], f[CORNER_FACELETS[i][(ori + 2) % 3]]
        j = next((j for j in range(8) if CORNER_COLOURS[j][1] == c1 and CORNER_COLOURS[j][2] == c2), None)
        if j is None:
            return None
        cp.append(j)
        co.append(ori % 3)
    for i in range(12):
        a, b = f[EDGE_FACELETS[i][0]], f[EDGE_FACELETS[i][1]]
        hit = None
        for j in range(12):
            if (a, b) == tuple(EDGE_COLOURS[j]):
                hit = (j, 0)
            elif (b, a) == tuple(EDGE_COLOURS[j]):
                hit = (j, 1)
        if hit is None:
            return None
        ep.append(hit[0])
        eo.append(hit[1])
    c = CubieCube(tuple(cp), tuple(co), tuple(ep), tuple(eo))
    if c.invariant_violations() or to_facelets(c) != f:
        return None
    return c


def is_legal(f: str) -> bool:
    return parse(f) is not None


# ------------------------------------------------------------------------------- exact binomial by bisection
def _log_pmf(i: int, n: int, p: float) -> float:
    return math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(p) + (n - i) * math.log1p(-p)


def binom_cdf(k: int, n: int, p: float) -> float:
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    return min(1.0, sum(math.exp(_log_pmf(i, n, p)) for i in range(k + 1)))


def _bisect(fn, target: float, increasing: bool) -> float:
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if mid in (lo, hi):
            break
        v = fn(min(max(mid, 1e-300), 1 - 1e-16))
        if (v < target) == increasing:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def clopper_pearson(k: int, n: int, conf: float = CONF):
    if n <= 0:
        return None
    a = (1 - conf) / 2
    lo = 0.0 if k == 0 else _bisect(lambda p: 1 - binom_cdf(k - 1, n, p), a, True)
    hi = 1.0 if k == n else _bisect(lambda p: binom_cdf(k, n, p), a, False)
    return [round(lo, 6), round(hi, 6)]


def upper_bound(k: int, n: int, conf: float = CONF):
    if n <= 0:
        return None
    if k >= n:
        return 1.0
    return round(_bisect(lambda p: binom_cdf(k, n, p), 1 - conf, False), 6)


# ------------------------------------------------------------------------------------------------ folder
def _lines(p: Path) -> list:
    if not p.exists():
        return []
    out = []
    for x in p.read_text(encoding="utf-8").splitlines():
        if x.strip():
            try:
                out.append(json.loads(x))
            except ValueError:
                out.append({})
    return out


def _ph(man: dict, pid: str):
    e = (man.get("placeholders") or {}).get(pid) or {}
    return e.get("value"), e.get("basis", "undecided")


def _shift_for(obs: dict, cam: str):
    for c in obs.get("cameras") or []:
        if not isinstance(c, dict) or c.get("camera") != cam:
            continue
        al = c.get("alignment")
        src = al if isinstance(al, dict) else c
        s = src.get("shift_px")
        if isinstance(s, list) and len(s) == 2:
            return float(s[0]), float(s[1])
    return None


def _obs_ok(obs) -> bool:
    if not isinstance(obs, dict):
        return False
    fac, fr, st, lab, rs = (obs.get("facelets"), obs.get("facelet_reason"), obs.get("state"), obs.get("label"),
                            obs.get("reason"))
    if not (isinstance(fac, str) and len(fac) == 54 and isinstance(fr, list) and len(fr) == 54):
        return False
    if lab == "UNKNOWN":
        return st is None and rs in ("ambiguous", "no_legal_completion", "illegal_reading", "centre_mismatch",
                                     "colour_count_exceeded", "too_many_unknown", "camera_fault")
    if lab == "KNOWN":
        if rs not in ("all_facelets_read_legal", "completed_by_legality") or not is_legal(st):
            return False
        return all(fac[i] == st[i] for i in range(54) if fr[i] == "ok")
    return False


def rescore(out, run_stopped: str | None = None) -> dict:
    out = Path(out)
    man = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8"))
    mode, stage = man.get("mode"), man.get("stage")
    cfg = man.get("config") or {}
    length = int(cfg["scramble_len"])
    n_starts = len(_lines(out / "STARTS.txt"))
    max_starts = int(cfg.get("max_starts", 6))
    ended = n_starts >= max_starts or run_stopped in ("compute_cap", "abandoned")
    begun = Counter(b.get("tid") for b in _lines(out / "BEGUN.txt"))
    trials = man.get("trials") or []
    res, bad, missing = {}, [], 0
    for t in trials:
        p = out / t["cell"] / (t["tid"] + ".json")
        rec = None
        if p.exists():
            try:
                rec = json.loads(p.read_text(encoding="utf-8"))
            except ValueError:
                bad.append(f"{t['tid']}: record unreadable")
        truth = state_of_seed(t["draw_seed"], length)
        r = {"cell": t["cell"], "condition": t["condition"], "outcome": None, "reason": None, "facelets_read": 0,
             "facelets_wrong": 0, "unperturbed_faults": 0, "bump": "missed" if t.get("bump") else None}
        if rec is None:
            missing += 1
            r["outcome"] = "no_record" if begun[t["tid"]] else "never_started"
        elif any(rec.get(k) != t.get(k) for k in ("tid", "cell", "condition", "draw_seed", "bump")):
            bad.append(f"{t['tid']}: record fields differ from the manifest trial")
            r["outcome"] = "bad_record"
        elif rec.get("void"):
            r["outcome"], r["reason"] = "void", str(rec.get("void_reason"))[:120]
        else:
            obs = rec.get("observation")
            if (rec.get("labels") or {}).get("truth_facelets") != truth:
                bad.append(f"{t['tid']}: executor label differs from the cubie-route truth")
            if not _obs_ok(obs):
                bad.append(f"{t['tid']}: observation breaks the UNKNOWN contract")
                r["outcome"] = "bad_record"
            else:
                fac = obs["facelets"]
                rd = [i for i in range(54) if fac[i] in LETTERS]
                r["facelets_read"] = len(rd)
                r["facelets_wrong"] = len([i for i in rd if fac[i] != truth[i]])
                if obs["label"] == "KNOWN":
                    r["outcome"] = "identified" if obs["state"] == truth else "confident_wrong"
                else:
                    r["outcome"] = "unknown"
                r["reason"] = obs["reason"]
                faults = obs.get("camera_faults") or {}
                bcam = (t.get("bump") or {}).get("camera")
                r["unperturbed_faults"] = len([c for c in faults if c != bcam])
                if bcam is not None:
                    if bcam in faults:
                        r["bump"] = "flagged"
                    else:
                        want = (rec.get("bump_label") or {}).get("required_shift_px")
                        got = _shift_for(obs, bcam)
                        if isinstance(want, list) and len(want) == 2 and got is not None and \
                                math.hypot(got[0] - float(want[0]), got[1] - float(want[1])) <= COMP_TOL:
                            r["bump"] = "compensated"
        res[t["tid"]] = r
    v = {"rescore": True, "mode": mode, "stage": stage, "trials": res, "problems": bad,
         "run": {"starts": n_starts, "ended": ended}}
    if bad:
        v["status"] = "INVALID"
        return v
    if missing and not ended:
        v["status"] = "INCOMPLETE"
        return v
    v["cells"] = {}
    for cell in man.get("cells") or {}:
        rows = [(t, res[t["tid"]]) for t in trials if t["cell"] == cell]
        n = len(rows)
        cnt = Counter(r["outcome"] for _, r in rows)
        k, cw, unk = cnt["identified"], cnt["confident_wrong"], cnt["unknown"]
        reported = k + cw
        read = sum(r["facelets_read"] for _, r in rows)
        wrong = sum(r["facelets_wrong"] for _, r in rows)
        rep_wrong = sum(r["facelets_wrong"] for _, r in rows if r["outcome"] in ("identified", "confident_wrong"))
        faults = sum(r["unperturbed_faults"] for _, r in rows)
        bumps = [r["bump"] for t, r in rows if t.get("bump")]
        caught = len([b for b in bumps if b in ("flagged", "compensated")])
        ci = clopper_pearson(k, n)
        up = upper_bound(cw, reported)
        c = {"n": n, "identified": k, "confident_wrong": cw, "unknown": unk, "reported": reported,
             "void": cnt["void"], "no_record": cnt["no_record"], "never_started": cnt["never_started"],
             "facelets_read": read, "facelets_wrong": wrong, "unperturbed_faults": faults, "bump_n": len(bumps),
             "bump_caught": caught, "identified_ci": ci, "h1_upper": up,
             "unknown_by_reason": dict(sorted(Counter(r["reason"] for _, r in rows if r["outcome"] == "unknown").items()))}
        crit = {}
        n6, b6 = _ph(man, "PH-6")
        crit["H1"] = ("FAIL" if cw else "NOT_JUDGED" if b6 == "undecided" else
                      "PASS" if reported >= int(n6) and up is not None and up <= H1_MAX_UPPER else "UNDERPOWERED")
        if stage == "S8" or cell == "non_bright":
            line, bl = _ph(man, "PH-7")
            nmin, bn = _ph(man, "PH-8") if stage == "S2" else (1, "decided")
            crit["H2"] = ("NOT_JUDGED" if "undecided" in (bl, bn) or line is None or nmin is None else
                          "UNDERPOWERED" if n < int(nmin) else "PASS" if ci and ci[0] >= float(line) else "FAIL")
        elif cell == "bright":
            line, bl = _ph(man, "PH-BRIGHT")
            nmin, _bn = _ph(man, "PH-12")
            crit["H2"] = ("NOT_JUDGED" if bl == "undecided" else "REPORTED" if line is None else
                          "UNDERPOWERED" if nmin is not None and n < int(nmin) else
                          "PASS" if ci and ci[0] >= float(line) else "FAIL")
        else:
            crit["H2"] = "REPORTED"
        crit["wrong_facelets"] = "NOT_JUDGED" if read == 0 else ("PASS" if wrong <= FACELET_WRONG_MAX * read else "FAIL")
        crit["reported_state_wrong_facelets"] = "FAIL" if rep_wrong else "PASS"
        cap, bc = _ph(man, "PH-UNK")
        crit["unknown_cap"] = ("NOT_JUDGED" if bc == "undecided" else "REPORTED" if cap is None else
                               "PASS" if n and unk <= float(cap) * n else "FAIL")
        p3, b3 = _ph(man, "PH-3")
        if b3 == "undecided" or p3 is None:
            crit["camera_faults"] = "NOT_JUDGED"
            if bumps:
                crit["bump_rule"] = "NOT_JUDGED"
        else:
            crit["camera_faults"] = "PASS" if faults <= int(p3["max_unperturbed_camera_faults"]) else "FAIL"
            if bumps:
                crit["bump_rule"] = ("REPORTED" if not p3.get("bump_rule_in_force") else
                                     "PASS" if caught == len(bumps) else "FAIL")
        c["criteria"] = crit
        v["cells"][cell] = c
    allc = [s for c in v["cells"].values() for s in c["criteria"].values()]
    v["stage_result"] = ("FAIL" if "FAIL" in allc else
                         "NOT_JUDGED" if ("NOT_JUDGED" in allc or "UNDERPOWERED" in allc) else "PASS")
    v["status"] = "REPORTED"
    return v
