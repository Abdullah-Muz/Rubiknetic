"""G7 existing-evidence ablations: recompute each comparison from committed records only (PROPOSAL analysis; no simulation).

`docs/G7_PLAN_DRAFT.md` §4 says six ablations are already answered by committed evidence. This script re-derives each
count from the committed record files themselves (not from the prose that cites them), adds confidence intervals where
the counts allow, and cross-checks against the committed summaries where one exists:

  a1_rl_room       B1c failure rate on the P-148 distribution S and under the stress cells, against the P-168 R-3
                   screen (rate >= 10 % and Wilson 95 % lower bound > 5 %); and every row of the D31 R-3 ledgers
                   (2026-12-10 and the D36 rerun that adds the D10 pilot) re-screened from its n and k
  a2_b0_vs_b1c     B0 (G2 start) vs B1c (start rule): the P-162 fresh paired set (paired_A.csv), the P-162 dev set
                   (dev_summary.txt), the stress-map cells (episodes.csv, paired by seed) and both oracle Phase A gates
                   (phaseA.json)
  a3_magnets       G1 scored magnet arm vs the pre-registered no-magnet arm E1-6n, paired by trial file (same seed,
                   sequence and commit), plus the E1-7 one-seed magnet=none screen
  a4_noslip        G1 rests: each record's unjudged 10 s warm-up without NoSlip vs its judged 60 s rest with NoSlip
                   (E1-1, REST-X, E1-7 rests), plus the E1-7 NoSlip-iteration screen
  a5_timestep_gap  G1 E1-7 screen: timestep 0.25 / 0.5 / 0.75 ms and piece gap 0.025 / 0.05 / 0.1 mm (one seed each)
  a7_pad_torsion   the P-166 (2) / P-167 pad torsional-friction re-runs (torsion_summary.json): verdict changes and
                   maximum per-move core rotation at 0, 0.005 and 0.009 m against each run's committed record

Inputs are read-only JSON / CSV / text files under the repository; nothing is written except --out. Standard library
only; no MuJoCo, no executor import. Statistics: Wilson score 95 % interval, exact Clopper-Pearson 95 % interval
(both two-sided), exact two-sided McNemar test on the discordant pairs (binomial, p = min(1, 2 P(X <= min(b, c)))).

Usage (WSL or Windows, any Python >= 3.10):
    python -B experiments/G7_ablations/existing_evidence.py [--root REPO] [--out FILE.json] [--md]
--md prints the markdown tables used in EXISTING_EVIDENCE.md.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import ast  # noqa: E402
import csv  # noqa: E402
import glob  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import statistics  # noqa: E402
from pathlib import Path  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
Z95 = 1.959963984540054

G3D = "experiments/G3_env/diagnostics"
PATHS = {
    "paired_A": f"{G3D}/squaring/fresh_check_b1c/paired_A.csv",
    "fresh_verdict": f"{G3D}/squaring/fresh_check_b1c/verdict.json",
    "dev_summary": f"{G3D}/squaring/offset_fix/dev_summary.txt",
    "stress_episodes": f"{G3D}/stress_b1c/episodes.csv",
    "phaseA_57": f"{G3D}/oracle_dist57/phaseA.json",
    "phaseA_80": f"{G3D}/oracle_dist80/phaseA.json",
    "torsion": f"{G3D}/rca_torsion/torsion_summary.json",
    "e7_mag": "experiments/E7_scored_m7/results",
    "e7_nomag": "experiments/E7_scored_m7/results_nomag",
    "d31_2026_12_10": "experiments/D31_rl_qualification/results/ledger_2026-12-10.json",
    "d31_with_d10": "experiments/D36_pilot_report/results/d10_pilot_final_d31_ledger.json",
}
MAG_EXPERIMENTS = ("E1-2", "E1-3", "E1-4", "E1-5", "E1-5s", "E1-6", "E1-6t")   # E1-6 holds E1-6a/b/c files
REST_EXPERIMENTS = ("E1-1", "REST-X")
M1_REST_LIMIT_DEG = 0.5            # M1 E1-1 rest limit (E7 run.py E11_THRESH "rest_rotation_deg": 0.5)
R3_RATE, R3_LB = 0.10, 0.05        # P-168 R-3 screen
FORCE_N = {"dist10": 10, "dist20": 20, "dist40": 40, "dist80": 80, "dist160": 160}


# ---------------------------------------------------------------------------------------------------------------------
# statistics (standard library)
# ---------------------------------------------------------------------------------------------------------------------
def wilson(k: int, n: int, z: float = Z95) -> list | None:
    if not n:
        return None
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [max(0.0, c - h), min(1.0, c + h)]


def _binom_cdf(k: int, n: int, p: float) -> float:
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    return min(1.0, sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1)))


def _bisect(f, lo: float = 0.0, hi: float = 1.0, it: int = 200) -> float:
    """Root of a decreasing function f on [lo, hi]."""
    for _ in range(it):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> list | None:
    """Exact two-sided interval: lower solves P(X >= k | p) = alpha/2, upper solves P(X <= k | p) = alpha/2."""
    if not n:
        return None
    lo = 0.0 if k == 0 else _bisect(lambda p: alpha / 2 - (1 - _binom_cdf(k - 1, n, p)))
    hi = 1.0 if k == n else _bisect(lambda p: _binom_cdf(k, n, p) - alpha / 2)
    return [lo, hi]


def mcnemar_exact(b: int, c: int) -> float | None:
    """Two-sided exact McNemar p on the discordant counts b and c."""
    m = b + c
    if m == 0:
        return None
    return min(1.0, 2 * _binom_cdf(min(b, c), m, 0.5))


def prop(k: int, n: int) -> dict:
    return {"k": k, "n": n, "rate": (k / n) if n else None, "wilson95": wilson(k, n), "cp95": clopper_pearson(k, n)}


def r3_screen(k: int, n: int) -> dict:
    w = wilson(k, n)
    rate = k / n if n else None
    return {"k": k, "n": n, "rate": rate, "wilson95": w,
            "passes": bool(n and rate >= R3_RATE and w[0] > R3_LB)}


def _b(x) -> bool:
    if isinstance(x, bool):
        return x
    return str(x).strip().lower() in ("true", "1", "yes")


def _load(root: Path, key: str):
    p = root / PATHS[key]
    return json.loads(p.read_text(encoding="utf-8"))


def _rows(root: Path, key: str) -> list[dict]:
    with open(root / PATHS[key], newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _paired_counts(pairs: list[tuple[bool, bool]]) -> dict:
    """pairs: (pass_A, pass_B). Returns per-arm pass counts and discordants (b = A fail & B pass, c = A pass & B fail)."""
    n = len(pairs)
    ka = sum(a for a, _ in pairs)
    kb = sum(b for _, b in pairs)
    b = sum(1 for a, bb in pairs if not a and bb)
    c = sum(1 for a, bb in pairs if a and not bb)
    return {"n_pairs": n, "A_pass": prop(ka, n), "B_pass": prop(kb, n), "A_fail_B_pass": b, "A_pass_B_fail": c,
            "mcnemar_exact_p": mcnemar_exact(b, c)}


# ---------------------------------------------------------------------------------------------------------------------
# A2: B0 vs B1c
# ---------------------------------------------------------------------------------------------------------------------
def fresh_paired(root: Path) -> dict:
    rows = _rows(root, "paired_A")
    pairs = [(_b(r["b0_pass"]), _b(r["b1c_pass"])) for r in rows]
    res = _paired_counts(pairs)
    res["labels"] = {"A": "B0 (G2 start)", "B": "B1c (= pre1, P-163)"}

    def mx(col):
        vals = [max(ast.literal_eval(r[col])) for r in rows if r.get(col)]
        return {"n": len(vals), "median": statistics.median(vals), "max": max(vals)} if vals else None
    res["per_move_max_core_rot_deg"] = {"B0": mx("b0_core_rot"), "B1c": mx("b1c_core_rot")}
    res["seeds"] = [int(r["seed"]) for r in rows]
    res["b0_fail_seeds"] = [int(r["seed"]) for r in rows if not _b(r["b0_pass"])]
    try:
        v = _load(root, "fresh_verdict")
        res["cross_check_verdict_json"] = {
            "paired_n": v.get("paired_n"), "b0_pass": v.get("b0_pass"), "b1c_pass": v.get("b1c_pass"),
            "mcnemar_exact_p": v.get("mcnemar_exact_p"),
            "agrees": (v.get("paired_n") == res["n_pairs"] and v.get("b0_pass") == res["A_pass"]["k"]
                       and v.get("b1c_pass") == res["B_pass"]["k"]
                       and abs((v.get("mcnemar_exact_p") or -1) - (res["mcnemar_exact_p"] or -2)) < 1e-9)}
    except FileNotFoundError:
        res["cross_check_verdict_json"] = None
    res["source"] = PATHS["paired_A"]
    return res


_DEV_RE = re.compile(r"^(\w+)\s+n\s+(\d+)\s+void\s+(\d+)\s.*\|\s*pass\s+(\d+)/(\d+)\s+non-void")


def dev_full(root: Path) -> dict:
    """The 'full 3-move episodes' block of dev_summary.txt (devsum.py output, committed)."""
    txt = (root / PATHS["dev_summary"]).read_text(encoding="utf-8").splitlines()
    out, on = {}, False
    for line in txt:
        if line.startswith("## "):
            on = "full 3-move" in line
            continue
        m = _DEV_RE.match(line) if on else None
        if m:
            arm, n, void, k, nv = m.group(1), *map(int, m.groups()[1:])
            out[arm] = {"n_starts": n, "n_void": void, **prop(k, nv)}
    return {"arms": out, "paired": None, "source": PATHS["dev_summary"],
            "note": "per-seed outcomes are not in the committed summary, so no paired test; arm 'pre1' is B1c (P-163)"}


def stress_cells(root: Path) -> dict:
    rows = _rows(root, "stress_episodes")
    cells: dict = {}
    for r in rows:
        cells.setdefault(r["cell"], {}).setdefault(r["arm"], {})[int(r["seed"])] = r
    out = {}
    for cell, arms in cells.items():
        res = {"force_N": FORCE_N.get(cell)}
        for arm, by in arms.items():
            valid = [x for x in by.values() if not _b(x["void"])]
            k_fail = sum(1 for x in valid if not _b(x["pass"]))
            k_reach = sum(1 for x in valid if _b(x["reachable_failure"]))
            res[arm] = {"n_run": len(by), "n_void": len(by) - len(valid), "fail": prop(k_fail, len(valid)),
                        "reachable_fail": prop(k_reach, len(valid)), "r3_screen_reachable": r3_screen(k_reach, len(valid))}
        if "base" in arms and "b1c" in arms:
            seeds = sorted(s for s in set(arms["base"]) & set(arms["b1c"])
                           if not _b(arms["base"][s]["void"]) and not _b(arms["b1c"][s]["void"]))
            res["paired"] = _paired_counts([(_b(arms["base"][s]["pass"]), _b(arms["b1c"][s]["pass"])) for s in seeds])
        out[cell] = res
    return {"cells": out, "source": PATHS["stress_episodes"], "labels": {"A": "B0 (base)", "B": "B1c"}}


def phase_a(root: Path, key: str) -> dict:
    d = _load(root, key)
    res = {"source": PATHS[key], "verdict_recorded": d.get("verdict"), "gate_pass_recorded": d.get("gate_pass")}
    for arm in ("base", "b1c"):
        a = d[arm]
        res[arm] = {"n_run": a["n_run"], "n_void": a["n_void"], "fail": prop(a["fail"], a["n_valid"]),
                    "reachable_fail": prop(a["reachable_fail"], a["n_valid"]),
                    "r3_screen_reachable": r3_screen(a["reachable_fail"], a["n_valid"]),
                    "fail_seeds": a.get("fail_seeds")}
    p = d.get("paired") or {}
    if p:
        b, c = p["b1c_pass_b0_fail"], p["b1c_fail_b0_pass"]
        res["paired"] = {"n_pairs": p["n"], "A_fail_B_pass": b, "A_pass_B_fail": c,
                         "mcnemar_exact_p": mcnemar_exact(b, c), "mcnemar_recorded": p.get("mcnemar_exact_p")}
    return res


def a2(root: Path) -> dict:
    return {"fresh_paired_S": fresh_paired(root), "dev_S": dev_full(root), "stress_map": stress_cells(root),
            "phaseA_dist57": phase_a(root, "phaseA_57"), "phaseA_dist80": phase_a(root, "phaseA_80")}


# ---------------------------------------------------------------------------------------------------------------------
# A1: room for RL
# ---------------------------------------------------------------------------------------------------------------------
def d31_rescreen(root: Path, key: str) -> dict | None:
    p = root / PATHS[key]
    if not p.is_file():
        return None
    d = json.loads(p.read_text(encoding="utf-8"))
    rows, mism = [], []
    for r in d["rows"]:
        s = r3_screen(r["k"], r["n"])
        w = r.get("wilson95")
        if w and s["wilson95"] and max(abs(w[0] - s["wilson95"][0]), abs(w[1] - s["wilson95"][1])) > 1e-9:
            mism.append(f"{r['skill']}/{r['sub']}/{r['source']}: wilson {w} vs {s['wilson95']}")
        rows.append({"skill": r["skill"], "sub": r["sub"], "source": r["source"], "scope": r.get("scope"),
                     "pooled": r["source"].startswith("POOLED"), "k": r["k"], "n": r["n"],
                     "k_inside": r.get("k_inside"), "k_undetermined": r.get("k_undetermined"),
                     "k_outside": r.get("k_outside"), "rate": s["rate"], "wilson95": s["wilson95"],
                     "r3_all_failures_passes": s["passes"], "recorded_r3_flag": r.get("r3_flag")})
    nonpooled = [x for x in rows if not x["pooled"]]
    return {"source": PATHS[key], "n_rows": len(rows), "n_rows_nonpooled": len(nonpooled),
            "rows_with_failures": [x for x in rows if x["k"] > 0],
            "any_row_passes_r3_on_all_failures": any(x["r3_all_failures_passes"] for x in rows),
            "wilson_mismatches_vs_recorded": mism,
            "p173_claim": (d.get("claims_check") or {}).get("P-173_0_of_55", {}).get("wilson95") and {
                k: d["claims_check"]["P-173_0_of_55"].get(k) for k in ("n_trials", "mech_failures", "agrees")}}


def a1(root: Path, a2res: dict) -> dict:
    fresh = a2res["fresh_paired_S"]
    dev = a2res["dev_S"]["arms"].get("pre1")
    k_fail_fresh = fresh["n_pairs"] - fresh["B_pass"]["k"]
    k_fail_dev = (dev["n"] - dev["k"]) if dev else 0
    n_s = fresh["n_pairs"] + (dev["n"] if dev else 0)
    s_pooled = prop(k_fail_fresh + k_fail_dev, n_s)
    cells = a2res["stress_map"]["cells"]
    p57, p80 = a2res["phaseA_dist57"], a2res["phaseA_dist80"]
    by_force = {}
    for cell in ("dist10", "dist20", "dist40", "dist80", "dist160"):
        if cell in cells and "b1c" in cells[cell]:
            c = cells[cell]["b1c"]["reachable_fail"]
            by_force[f"{FORCE_N[cell]} N map"] = {"k": c["k"], "n": c["n"], "source": "stress map"}
    by_force["57 N Phase A"] = {"k": p57["b1c"]["reachable_fail"]["k"], "n": p57["b1c"]["reachable_fail"]["n"],
                                "source": "oracle_dist57 Phase A"}
    by_force["80 N Phase A"] = {"k": p80["b1c"]["reachable_fail"]["k"], "n": p80["b1c"]["reachable_fail"]["n"],
                                "source": "oracle_dist80 Phase A"}
    m80 = cells.get("dist80", {}).get("b1c", {}).get("reachable_fail")
    if m80:
        k = m80["k"] + by_force["80 N Phase A"]["k"]
        n = m80["n"] + by_force["80 N Phase A"]["n"]
        by_force["80 N pooled (map + Phase A)"] = {"k": k, "n": n, "source": "pooled, labelled"}
    for v in by_force.values():
        v.update(r3_screen(v["k"], v["n"]))
        v["cp95"] = clopper_pearson(v["k"], v["n"])
        v["in_P164_band_10_50pct"] = bool(v["n"] and 0.10 <= v["k"] / v["n"] <= 0.50)
    return {"B1c_on_S": {"fresh_paired": prop(k_fail_fresh, fresh["n_pairs"]),
                         "dev": prop(k_fail_dev, dev["n"]) if dev else None,
                         "pooled_fail": s_pooled,
                         "upper_cp95_two_sided": s_pooled["cp95"][1] if s_pooled["cp95"] else None,
                         "note": "failures of B1c in valid full P-148 episodes; dev seeds 50300-50323 were used to "
                                 "develop pre1 (not independent), fresh seeds 50500-50539 were not"},
            "B1c_reachable_fail_by_force": by_force,
            "d31_ledger_2026_12_10": d31_rescreen(root, "d31_2026_12_10"),
            "d31_ledger_with_d10_pilot": d31_rescreen(root, "d31_with_d10")}


# ---------------------------------------------------------------------------------------------------------------------
# A3: magnets on/off (G1)
# ---------------------------------------------------------------------------------------------------------------------
KEEP_FIELDS = ("pass", "seed", "sequence", "source_commit", "integrity_ok", "fail_reasons", "rest_rotation_deg",
               "warmup_10s", "spec", "penetration_mm", "arm")
KEEP_MOVE = ("penetration_mm", "nontarget_drift_deg")


def _slim(rec: dict) -> dict:
    """Only the fields used here (records carry multi-MB time series; one record is parsed at a time)."""
    out = {k: rec.get(k) for k in KEEP_FIELDS if k in rec}
    if isinstance(rec.get("per_move"), list):
        out["per_move"] = [{k: v for k, v in m.items() if k.startswith("ok_") or k in KEEP_MOVE}
                           for m in rec["per_move"] if isinstance(m, dict)]
    return out


def _records(d: Path) -> dict:
    out = {}
    for f in sorted(glob.glob(str(d / "*.json"))):
        try:
            out[os.path.basename(f)] = _slim(json.loads(Path(f).read_text(encoding="utf-8")))
        except ValueError:
            out[os.path.basename(f)] = None
    return out


def _fail_flags(rec: dict) -> list[str]:
    fl = sorted({k for m in (rec.get("per_move") or []) for k, v in m.items()
                 if k.startswith("ok_") and k != "ok_all" and v is False})
    return fl or sorted({str(x).split(" = ")[0] for x in (rec.get("fail_reasons") or [])})


def a3(root: Path) -> dict:
    per, pooled_pairs, unequal = {}, [], []
    for e in MAG_EXPERIMENTS:
        m = _records(root / PATHS["e7_mag"] / e)
        n = _records(root / PATHS["e7_nomag"] / e)
        common = sorted(k for k in set(m) & set(n) if m[k] and n[k])
        pairs, flags = [], {}
        for k in common:
            a, b = m[k], n[k]
            for fld in ("seed", "sequence", "source_commit"):
                if a.get(fld) != b.get(fld):
                    unequal.append(f"{e}/{k}: {fld} differs")
            pairs.append((bool(a.get("pass")), bool(b.get("pass"))))
            if not b.get("pass"):
                key = "+".join(_fail_flags(b))
                flags[key] = flags.get(key, 0) + 1
        integ = all(m[k].get("integrity_ok") and n[k].get("integrity_ok") for k in common)
        r = _paired_counts(pairs)
        r.update(labels={"A": "magnets (scored arm)", "B": "no magnets (E1-6n, reported only)"},
                 only_in_one_arm=sorted(set(m) ^ set(n)), nomag_failure_flags=flags, integrity_ok_all=integ)
        per[e] = r
        pooled_pairs += pairs
    screen = {}
    for name in ("nominal", "magnet=none"):
        for seq in ("6move", "sexy6"):
            p = root / PATHS["e7_mag"] / "E1-7" / f"{name}__{seq}.json"
            if p.is_file():
                screen[f"{name}/{seq}"] = bool(json.loads(p.read_text(encoding="utf-8")).get("pass"))
    return {"per_experiment": per, "pooled_all_listed": _paired_counts(pooled_pairs),
            "pairing_problems": unequal, "e1_7_one_seed_screen": screen,
            "sources": [PATHS["e7_mag"], PATHS["e7_nomag"]]}


# ---------------------------------------------------------------------------------------------------------------------
# A4: NoSlip on/off (G1 rests)
# ---------------------------------------------------------------------------------------------------------------------
def a4(root: Path) -> dict:
    groups = {}
    sets = {e: _records(root / PATHS["e7_mag"] / e) for e in REST_EXPERIMENTS}
    sets["E1-7 rests"] = {k: v for k, v in _records(root / PATHS["e7_mag"] / "E1-7").items() if k.endswith("rest60.json")}
    allw, allr = [], []
    for g, recs in sets.items():
        w, r, both = [], [], 0
        for rec in recs.values():
            if not rec:
                continue
            wv = (rec.get("warmup_10s") or {}).get("rest_rotation_deg")
            rv = rec.get("rest_rotation_deg")
            if isinstance(wv, (int, float)) and isinstance(rv, (int, float)):
                w.append(wv)
                r.append(rv)
                both += int(rv < wv)
        groups[g] = {"n": len(w),
                     "warmup_noslip_off_10s": {"above_0p5_deg": prop(sum(x > M1_REST_LIMIT_DEG for x in w), len(w)),
                                               "median": statistics.median(w) if w else None,
                                               "max": max(w) if w else None},
                     "rest_noslip_on_60s": {"above_0p5_deg": prop(sum(x > M1_REST_LIMIT_DEG for x in r), len(r)),
                                            "median": statistics.median(r) if r else None,
                                            "max": max(r) if r else None},
                     "pairs_rest_below_warmup": both}
        if g != "E1-7 rests":
            allw += w
            allr += r
    scored = {"n": len(allw), "warmup_above_0p5": prop(sum(x > M1_REST_LIMIT_DEG for x in allw), len(allw)),
              "rest_above_0p5": prop(sum(x > M1_REST_LIMIT_DEG for x in allr), len(allr)),
              "max_warmup": max(allw) if allw else None, "max_rest": max(allr) if allr else None,
              "sign_test_p_rest_vs_warmup": mcnemar_exact(sum(1 for a, b in zip(allw, allr) if b < a),
                                                          sum(1 for a, b in zip(allw, allr) if b > a)),
              "mcnemar_exact_p_above_limit": mcnemar_exact(
                  sum(1 for a, b in zip(allw, allr) if a > M1_REST_LIMIT_DEG and b <= M1_REST_LIMIT_DEG),
                  sum(1 for a, b in zip(allw, allr) if a <= M1_REST_LIMIT_DEG and b > M1_REST_LIMIT_DEG))}
    screen = {}
    for name in ("nominal", "noslip=0", "noslip=5", "noslip=20"):
        for kind in ("6move", "sexy6", "rest60"):
            p = root / PATHS["e7_mag"] / "E1-7" / f"{name}__{kind}.json"
            if p.is_file():
                d = json.loads(p.read_text(encoding="utf-8"))
                screen[f"{name}/{kind}"] = {"pass": bool(d.get("pass")), "rest_rotation_deg": d.get("rest_rotation_deg")}
            else:
                screen[f"{name}/{kind}"] = "no record"
    return {"groups": groups, "scored_E1-1_plus_REST-X": scored, "e1_7_noslip_screen": screen,
            "limit_deg": M1_REST_LIMIT_DEG, "sources": [f"{PATHS['e7_mag']}/{e}" for e in REST_EXPERIMENTS]
            + [f"{PATHS['e7_mag']}/E1-7/*rest60.json"]}


# ---------------------------------------------------------------------------------------------------------------------
# A5: timestep and piece gap (G1 E1-7 screen)
# ---------------------------------------------------------------------------------------------------------------------
def a5(root: Path) -> dict:
    out = {}
    for name in ("timestep=0.00025", "nominal", "timestep=0.00075", "gap=2.5e-05", "gap=0.0001"):
        for kind in ("6move", "sexy6", "rest60"):
            p = root / PATHS["e7_mag"] / "E1-7" / f"{name}__{kind}.json"
            if not p.is_file():
                continue
            d = json.loads(p.read_text(encoding="utf-8"))
            pm = d.get("per_move") or []
            out[f"{name}/{kind}"] = {
                "pass": bool(d.get("pass")),
                "overrides": (d.get("spec") or {}).get("overrides"),
                "max_penetration_mm": max((m.get("penetration_mm") for m in pm), default=d.get("penetration_mm")),
                "max_nontarget_drift_deg": max((m.get("nontarget_drift_deg") for m in pm), default=None),
                "failing_moves": [i for i, m in enumerate(pm) if not m.get("ok_all")],
                "failure_flags": _fail_flags(d) if not d.get("pass") else [],
                "rest_rotation_deg": d.get("rest_rotation_deg")}
    return {"runs": out, "note": "nominal = timestep 0.5 ms, gap 0.05 mm; one seed (17000) per setting",
            "source": f"{PATHS['e7_mag']}/E1-7"}


# ---------------------------------------------------------------------------------------------------------------------
# A7: pad torsional friction
# ---------------------------------------------------------------------------------------------------------------------
def a7(root: Path) -> dict:
    d = _load(root, "torsion")
    out = {}
    for t, runs in d.items():
        rows, changed, identical = [], 0, 0
        for name, v in runs.items():
            new, ref = v.get("new") or {}, v.get("ref") or {}
            same = all(new.get(k) == ref.get(k) for k in ("pass", "fail", "core_rot", "core_slip"))
            identical += int(same)
            ch = bool(new.get("pass")) != bool(ref.get("pass"))
            changed += int(ch)
            nm, rm = max(new.get("core_rot") or [0]), max(ref.get("core_rot") or [0])
            rows.append({"run": name, "ref_pass": ref.get("pass"), "new_pass": new.get("pass"), "verdict_changed": ch,
                         "max_core_rot_ref": rm, "max_core_rot_new": nm,
                         "rel_change": (nm - rm) / rm if rm else None, "identical_to_record": same})
        out[t] = {"n_runs": len(rows), "verdict_changes": changed, "identical_to_record": identical, "runs": rows}
    b1c = {t: [r for r in v["runs"] if r["run"].startswith("fresh b1c")] for t, v in out.items()}
    return {"by_torsion_m": out, "source": PATHS["torsion"],
            "b1c_on_S_pass_at_each_value": {t: (sum(bool(r["new_pass"]) for r in rs), len(rs)) for t, rs in b1c.items()}}


# ---------------------------------------------------------------------------------------------------------------------
def analyse(root: Path = REPO) -> dict:
    root = Path(root)
    out = {"tool": "experiments/G7_ablations/existing_evidence.py", "unscored": True, "simulation": False}
    sec = {}
    try:
        sec["a2_b0_vs_b1c"] = a2(root)
    except (OSError, KeyError, ValueError) as e:
        sec["a2_b0_vs_b1c"] = {"error": f"{type(e).__name__}: {e}"}
    try:
        sec["a1_rl_room"] = a1(root, sec["a2_b0_vs_b1c"])
    except (OSError, KeyError, ValueError, TypeError) as e:
        sec["a1_rl_room"] = {"error": f"{type(e).__name__}: {e}"}
    for name, fn in (("a3_magnets", a3), ("a4_noslip", a4), ("a5_timestep_gap", a5), ("a7_pad_torsion", a7)):
        try:
            sec[name] = fn(root)
        except (OSError, KeyError, ValueError, TypeError) as e:
            sec[name] = {"error": f"{type(e).__name__}: {e}"}
    out.update(dict(sorted(sec.items())))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# markdown
# ---------------------------------------------------------------------------------------------------------------------
def _pc(x) -> str:
    return "-" if x is None else f"{100 * x:.1f} %"


def _ci(w) -> str:
    return "-" if not w else f"{100 * w[0]:.1f} to {100 * w[1]:.1f} %"


def _p(x) -> str:
    return "-" if x is None else (f"{x:.4f}" if x >= 1e-4 else f"{x:.1e}")


def _kn(d) -> str:
    return f"{d['k']}/{d['n']}"


def render_md(r: dict) -> str:
    L = []
    a = r.get("a1_rl_room", {})
    if "error" not in a:
        s = a["B1c_on_S"]
        L += ["### A1 B1c failure rate on S and by stress force", "",
              "| Set | B1c failures | rate | Wilson 95 % | Clopper-Pearson 95 % | screen |",
              "|---|---|---|---|---|---|"]
        for lab, d in (("S fresh 50500-50539", s["fresh_paired"]), ("S dev 50300-50323", s["dev"]),
                       ("S pooled", s["pooled_fail"])):
            if d:
                L.append(f"| {lab} | {_kn(d)} | {_pc(d['rate'])} | {_ci(d['wilson95'])} | {_ci(d['cp95'])} | "
                         f"R-3 (>= 10 %, LB > 5 %): {'pass' if r3_screen(d['k'], d['n'])['passes'] else 'no'} |")
        for lab, d in a["B1c_reachable_fail_by_force"].items():
            L.append(f"| {lab} (reachable failures) | {_kn(d)} | {_pc(d['rate'])} | {_ci(d['wilson95'])} | "
                     f"{_ci(d['cp95'])} | P-164 band 10-50 %: {'yes' if d['in_P164_band_10_50pct'] else 'no'} |")
        for key in ("d31_ledger_2026_12_10", "d31_ledger_with_d10_pilot"):
            dl = a.get(key)
            if not dl:
                continue
            L += ["", f"D31 ledger `{dl['source']}`: {dl['n_rows']} rows ({dl['n_rows_nonpooled']} not pooled); "
                      f"any row passing R-3 on all failures: **{dl['any_row_passes_r3_on_all_failures']}**; Wilson "
                      f"mismatches against the recorded values: {len(dl['wilson_mismatches_vs_recorded'])}."]
            fails = [x for x in dl["rows_with_failures"] if not x["pooled"]]
            if fails:
                L += ["", "| skill | sub | source | scope | k/n | rate | Wilson 95 % | inside / undet. / outside |",
                      "|---|---|---|---|---|---|---|---|"]
                for x in fails:
                    L.append(f"| {x['skill']} | {x['sub']} | {x['source']} | {x['scope']} | {x['k']}/{x['n']} | "
                             f"{_pc(x['rate'])} | {_ci(x['wilson95'])} | {x['k_inside']} / {x['k_undetermined']} / "
                             f"{x['k_outside']} |")
    a = r.get("a2_b0_vs_b1c", {})
    if "error" not in a:
        f = a["fresh_paired_S"]
        L += ["", "### A2 B0 vs B1c", "",
              "| Set | pairs | B0 pass (Wilson 95 %) | B1c pass (Wilson 95 %) | B0 fail & B1c pass | B0 pass & B1c fail | "
              "exact McNemar p |", "|---|---|---|---|---|---|---|"]

        def row(lab, d):
            return (f"| {lab} | {d['n_pairs']} | {_kn(d['A_pass'])} ({_ci(d['A_pass']['wilson95'])}) | "
                    f"{_kn(d['B_pass'])} ({_ci(d['B_pass']['wilson95'])}) | {d['A_fail_B_pass']} | {d['A_pass_B_fail']} |"
                    f" {_p(d['mcnemar_exact_p'])} |")
        L.append(row("S fresh (P-162 set A)", f))
        for cell, c in a["stress_map"]["cells"].items():
            if c.get("paired"):
                L.append(row(f"stress {cell} ({c['force_N'] or '-'} N)" if c["force_N"] else f"stress {cell}",
                             c["paired"]))
        for key in ("phaseA_dist57", "phaseA_dist80"):
            p = a[key]
            pp = p.get("paired") or {}
            L.append(f"| {key} | {pp.get('n_pairs')} | {p['base']['fail']['n'] - p['base']['fail']['k']}/"
                     f"{p['base']['fail']['n']} (valid) | {p['b1c']['fail']['n'] - p['b1c']['fail']['k']}/"
                     f"{p['b1c']['fail']['n']} (valid) | {pp.get('A_fail_B_pass')} | {pp.get('A_pass_B_fail')} | "
                     f"{_p(pp.get('mcnemar_exact_p'))} |")
        d = a["dev_S"]["arms"]
        if d:
            L += ["", "Dev set (P-162, seeds 50300-50323, full 3-move, non-void; unpaired counts only): " +
                  "; ".join(f"{k} {_kn(v)} ({_ci(v['wilson95'])})" for k, v in d.items())]
        m = f["per_move_max_core_rot_deg"]
        L += [f"Per-trial max per-move core rotation on S fresh: B0 median {m['B0']['median']:.3f} deg, max "
              f"{m['B0']['max']:.3f}; B1c median {m['B1c']['median']:.3f}, max {m['B1c']['max']:.3f}. Cross-check "
              f"with verdict.json: {(f.get('cross_check_verdict_json') or {}).get('agrees')}."]
    a = r.get("a3_magnets", {})
    if "error" not in a:
        L += ["", "### A3 Magnets on vs off (G1 scored, paired by trial)", "",
              "| Experiment | pairs | magnets pass | no magnets pass (Wilson 95 %) | mag pass & no-mag fail | reverse | "
              "exact McNemar p | no-magnet failure flags |", "|---|---|---|---|---|---|---|---|"]
        for e, d in list(a["per_experiment"].items()) + [("all listed", a["pooled_all_listed"])]:
            fl = d.get("nomag_failure_flags")
            L.append(f"| {e} | {d['n_pairs']} | {_kn(d['A_pass'])} | {_kn(d['B_pass'])} ({_ci(d['B_pass']['wilson95'])})"
                     f" | {d['A_pass_B_fail']} | {d['A_fail_B_pass']} | {_p(d['mcnemar_exact_p'])} | "
                     f"{', '.join(f'{k}: {v}' for k, v in fl.items()).replace('|', '&#124;') if fl else '-'} |")
        L += ["", f"E1-7 one-seed screen: {a['e1_7_one_seed_screen']}; pairing problems: {a['pairing_problems'] or 'none'}."]
    a = r.get("a4_noslip", {})
    if "error" not in a:
        L += ["", "### A4 NoSlip off (10 s warm-up) vs on (60 s rest), same record", "",
              "| Rests | n | warm-up > 0.5 deg (Wilson 95 %) | warm-up max | rest > 0.5 deg | rest max | rest < warm-up |",
              "|---|---|---|---|---|---|---|"]
        for g, d in a["groups"].items():
            w, s = d["warmup_noslip_off_10s"], d["rest_noslip_on_60s"]
            L.append(f"| {g} | {d['n']} | {_kn(w['above_0p5_deg'])} ({_ci(w['above_0p5_deg']['wilson95'])}) | "
                     f"{w['max']:.4f} | {_kn(s['above_0p5_deg'])} | {s['max']:.4f} | {d['pairs_rest_below_warmup']}/{d['n']} |")
        sc = a["scored_E1-1_plus_REST-X"]
        L += ["", f"Scored E1-1 + REST-X: warm-up above the limit {_kn(sc['warmup_above_0p5'])}, rest "
                  f"{_kn(sc['rest_above_0p5'])}; exact McNemar p on the limit {_p(sc['mcnemar_exact_p_above_limit'])}; "
                  f"exact sign test on the magnitudes (rest vs warm-up) p {_p(sc['sign_test_p_rest_vs_warmup'])}.",
              f"E1-7 NoSlip screen (seed 17000): " + "; ".join(
                  f"{k} {'pass' if isinstance(v, dict) and v['pass'] else v if isinstance(v, str) else 'FAIL'}"
                  for k, v in a["e1_7_noslip_screen"].items())]
    a = r.get("a5_timestep_gap", {})
    if "error" not in a:
        L += ["", "### A5 Timestep and piece gap (E1-7, seed 17000)", "",
              "| Setting / sequence | pass | max penetration (mm) | max non-target drift (deg) | failing moves | flags |",
              "|---|---|---|---|---|---|"]
        for k, d in a["runs"].items():
            if k.endswith("rest60"):
                continue
            dr = d["max_nontarget_drift_deg"]
            drs = "-" if dr is None else f"{dr:.3f}"
            L.append(f"| {k} | {d['pass']} | {d['max_penetration_mm']:.3f} | {drs} | "
                     f"{d['failing_moves'] or '-'} | {', '.join(d['failure_flags']) or '-'} |")
    a = r.get("a7_pad_torsion", {})
    if "error" not in a:
        L += ["", "### A7 Pad torsional friction (same 14 runs per value; record = 0.005 m)", "",
              "| torsion (m) | runs | verdict changes | identical to record | B1c on S pass | max core rot change (min..max) |",
              "|---|---|---|---|---|---|"]
        for t, d in a["by_torsion_m"].items():
            ch = [x["rel_change"] for x in d["runs"] if x["rel_change"] is not None]
            b = a["b1c_on_S_pass_at_each_value"].get(t, (0, 0))
            L.append(f"| {t[1:]} | {d['n_runs']} | {d['verdict_changes']} | {d['identical_to_record']} | {b[0]}/{b[1]} | "
                     f"{100 * min(ch):+.0f} %..{100 * max(ch):+.0f} % |" if ch else f"| {t} | 0 | - | - | - | - |")
        for t, d in a["by_torsion_m"].items():
            for x in d["runs"]:
                if x["verdict_changed"]:
                    L.append(f"\nVerdict change at {t[1:]} m: {x['run']} {x['ref_pass']} -> {x['new_pass']} (max core "
                             f"rotation {x['max_core_rot_ref']:.2f} -> {x['max_core_rot_new']:.2f} deg)")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", type=Path, default=REPO)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--md", action="store_true")
    a = ap.parse_args(argv)
    res = analyse(a.root)
    text = json.dumps(res, indent=1, default=str)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text + "\n", encoding="utf-8")
    if a.md:
        print(render_md(res))
    elif not a.out:
        print(text)
    errs = [k for k, v in res.items() if isinstance(v, dict) and "error" in v]
    if errs:
        print(f"sections with errors: {errs}", file=sys.stderr)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
