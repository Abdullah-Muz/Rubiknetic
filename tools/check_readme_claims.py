#!/usr/bin/env python3
"""Recompute the numbers README.md quotes from the committed records. Read-only, standard library only, no simulation.

It covers the README numbers that tools/verify_g1.py to verify_g4.py do not print. Each check names the README phrase
(the anchor must still be in README.md, so a changed README fails here until the check is reviewed), the recomputed
value and the committed source. "text" in the source column means the number is only found in a committed document,
not recomputed. It imports nothing from the experiments and never imports MuJoCo.

Not covered: numbers whose evidence is only on development branches (G5), and numbers that need the verifiers
(G1 204/204: verify_g1; per-handoff pose maxima and final states: verify_g4; G3 pilots: verify_g3).

Usage (repository root):  python -B tools/check_readme_claims.py [--repo PATH]
Exit codes: 0 every check agrees; 1 a number or an anchor does not; 2 an input file is missing.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path


def cp_upper_zero(n: int, conf: float = 0.95) -> float:
    """One-sided exact upper bound on a rate after 0 failures in n."""
    return 1 - (1 - conf) ** (1 / n)


def binom_cdf(k: int, n: int, p: float) -> float:
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def cp_interval(k: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Clopper-Pearson two-sided interval by bisection."""
    a = (1 - conf) / 2

    def solve(f) -> float:                    # f decreasing in p, root of f(p) = 0
        lo, hi = 0.0, 1.0
        for _ in range(100):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(mid) > 0 else (lo, mid)
        return (lo + hi) / 2
    low = 0.0 if k == 0 else solve(lambda p: a - (1 - binom_cdf(k - 1, n, p)))
    high = 1.0 if k == n else solve(lambda p: binom_cdf(k, n, p) - a)
    return low, high


class Checks:
    def __init__(self, repo: Path):
        self.repo, self.rows = repo, []
        self.readme = " ".join((repo / "README.md").read_text(encoding="utf-8").split())

    def load(self, rel: str):
        return json.loads((self.repo / rel).read_text(encoding="utf-8"))

    def add(self, cid: str, anchor: str, value: str, ok: bool, source: str) -> None:
        here = " ".join(anchor.split()) in self.readme
        self.rows.append((cid, anchor, value, bool(ok), here, source))


def tour_records(c: Checks, folder: str) -> list[dict]:
    files = sorted((c.repo / folder).glob("s*.json"))
    if not files:
        raise FileNotFoundError(folder)
    return [json.loads(f.read_text(encoding="utf-8")) for f in files]


def moves_of(records: list[dict]) -> list[tuple[dict, str, dict]]:
    return [(r, k, t["move"]) for r in records for k, t in r["turn_logs"].items() if t.get("move")]


def g2(c: Checks) -> None:
    src = "experiments/E8_scored_g2/results/"
    man = [p for p in (c.repo / src).glob("G2-*/*.json")]
    if not man:
        raise FileNotFoundError(src)
    v = c.load("experiments/E8_scored_g2/verdict.json")
    per, slip, n_turn = [], [], 0
    for p in man:
        r = json.loads(p.read_text(encoding="utf-8"))
        if p.parent.name in ("G2-2", "G2-3", "G2-4"):
            n_turn += 1
            per += r["per_move"]
        elif p.parent.name == "G2-1":
            slip.append(r)
    te, dr = max(abs(m["turn_error_deg"]) for m in per), max(m["nontarget_drift_deg"] for m in per)
    c.add("G2-a", "100 turn trials (U, U′, U2, 5-move and 10-move random sequences), 360 moves", f"{n_turn} trials, {len(per)} moves",
          (n_turn, len(per)) == (100, 360), src)
    c.add("G2-b", "turn error ≤ 0.41°", f"{te:.3f}", round(te, 2) == 0.41, src)
    c.add("G2-c", "other layers ≤ 0.31°", f"{dr:.3f}", round(dr, 2) == 0.31, src)
    c.add("G2-d", "95 % upper bound on the per-trial failure rate 3 %", f"{100 * cp_upper_zero(100):.2f} %",
          round(100 * cp_upper_zero(100)) == 3, "0 failures in 100, exact one-sided")
    c.add("G2-e", "20 one-minute holds: the cube moves ≤ 0.16 mm", f"{len(slip)} holds, {v['holds']['slip_max_mm']:.3f} mm",
          len(slip) == 20 and round(v["holds"]["slip_max_mm"], 2) == 0.16, "verdict.json (verify_g2 regenerates it)")


def g3(c: Checks) -> None:
    b = c.load("experiments/G3_env/diagnostics/squaring/fresh_check_b1c/verdict.json")
    text = (c.repo / "experiments/G3_env/diagnostics/squaring/offset_fix/OFFSET_FIX_REPORT.md").read_text(encoding="utf-8")
    dev = "| **pre1** | **20/20** |" in text
    n = b["paired_n"] + 20
    c.add("G3-a", "0 failures in 58 valid episodes", f"fresh {b['b1c_pass']}/{b['paired_n']} + dev 20/20 = {n}",
          b["b1c_pass"] == b["paired_n"] == 38 and dev and n == 58, "fresh_check_b1c/verdict.json; dev 20: text (report)")
    led = c.load("experiments/D31_rl_qualification/results/ledger_2026-12-10.json")["claims_check"]["P-173_0_of_55"]
    c.add("G3-b", "0 mechanical failures in 55 handoff pilot trials", f"{led['mech_failures']}/{led['n_trials']}",
          (led["mech_failures"], led["n_trials"]) == (0, 55), "D31 ledger (ledger.py rebuilds it)")


def g4_dev(c: Checks) -> None:
    files = sorted((c.repo / "experiments/D26_handoff_pilot/turn_pilot").glob("tour_2*.json"))
    tours = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    ms = [m for _, _, m in moves_of(tours)]
    ok = [m for m in ms if m["ok_oracle"]]
    c.add("G4-a", "all 24 turns matched the independent cube-state oracle",
          f"{len(tours)} tours, {[t['handoffs_completed'] for t in tours]} handoffs, {len(ok)}/{len(ms)} turns",
          len(tours) == 4 and len(ok) == len(ms) == 24 and all(t["handoffs_completed"] == 10 for t in tours), "D26 turn_pilot/")
    f = c.load("experiments/D28_g4_planner/results/feasibility.json")["results"]["coax_L6"]
    c.add("G4-b", "1,000/1,000 random six-move sequences planned", f"{f['planned']}/{f['n']}",
          (f["planned"], f["n"]) == (1000, 1000), "D28 results/feasibility.json")
    p = c.load("experiments/D42_carry_fixes/p1_scan.json")["folders"]["batch"]
    c.add("G4-c", "About 13 % of compiled plans contained such a mismatch", f"{p['plans_with_mismatched_a_receive']}/{p['n_files']}",
          (p["plans_with_mismatched_a_receive"], p["n_files"]) == (13, 100), "D42 p1_scan.json")
    d = c.load("experiments/D43_a7d_options/results.json")["candidates"]
    old = next(v for k, v in d.items() if k.startswith("V0"))["summary"]
    new = next(v for k, v in d.items() if k.startswith("C2c"))["summary"]
    c.add("G4-d", "Offline on 199 recorded releases: 0 false alarms in 193 normal releases (was 3), the same 5 of 6 recorded drops caught",
          f"{new['clean_n'] + new['drops_n']} releases; {new['clean_fp']} (was {old['clean_fp']}); {new['drops_detected']}/{new['drops_n']}",
          (new["clean_n"], new["drops_n"], new["clean_fp"], old["clean_fp"], new["drops_detected"], old["drops_detected"])
          == (193, 6, 0, 3, 5, 5), "D43 results.json")


def g4_pilots(c: Checks) -> None:
    d10 = tour_records(c, "experiments/E9_scored_g4/pilot_d10/run/results/D10")
    pr2 = tour_records(c, "experiments/E9_scored_g4/pilot_r2/run/results/PR2")
    m10, m2 = moves_of(d10), moves_of(pr2)
    c.add("D10-a", "all 24 turns matched the independent cube-state oracle, the per-handoff cube-pose check passed",
          f"{sum(m['ok_oracle'] for _, _, m in m10)}/{len(m10)}", len(m10) == 24 and all(m["ok_oracle"] for _, _, m in m10),
          "pilot_d10 records")
    c.add("PR2-a", "all 56 turns matched the independent cube-state oracle", f"{sum(m['ok_oracle'] for _, _, m in m2)}/{len(m2)}",
          len(m2) == 56 and all(m["ok_oracle"] for _, _, m in m2), "pilot_r2 records")
    bad = [(r["seed"], k, m["core_rot_deg"], m["nontarget_drift_deg"]) for r, k, m in m2 if not m["ok_all"]]
    c.add("PR2-b", "more than the 2.0° limit (2.2°, 2.2° and 2.3°)", str([(s, k, round(x, 3)) for s, k, x, _ in bad]),
          [round(b[2], 1) for b in bad] == [2.2, 2.2, 2.3], "pilot_r2 records")
    c.add("PR2-c", "drifted 1.4° (limit 1.0°)", f"{max(b[3] for b in bad):.3f}", round(max(b[3] for b in bad), 1) == 1.4, "pilot_r2 records")
    # a tour passes here if it has no failed turn and no safe stop; verify_g4.py applies the full criteria
    fail = {r["seed"] for r in pr2 if r["safe_stop"]} | {b[0] for b in bad}
    hold = {h: (sum(r["hold"] == h and r["seed"] not in fail for r in pr2), sum(r["hold"] == h for r in pr2)) for h in ("c1", "straddle")}
    c.add("PR2-d", "passed 5 of 5 and tours with the \"straddle\" hold (a two-layer, 25 mm deep grip) 2 of 5", str(hold),
          hold == {"c1": (5, 5), "straddle": (2, 5)}, "pilot_r2 records")
    p = math.comb(5, 3) * math.comb(5, 0) / math.comb(10, 3)
    c.add("PR2-e", "one-sided p = 0.08", f"{p:.3f}", round(p, 2) == 0.08, "Fisher exact, 0/5 vs 3/5 failures")
    ops = sum(r["ops_completed"] + (1 if r["safe_stop"] else 0) + 1 for r in pr2)       # +1: the t0 grasp
    k = len(bad) + sum(1 for r in pr2 if r["safe_stop"])
    lo, hi = cp_interval(k, ops)
    c.add("PR2-f", "4 of 265 (1.5 %, 95 % interval 0.4–3.8 %)", f"{k}/{ops} = {100 * k / ops:.2f} % [{100 * lo:.2f}, {100 * hi:.2f}]",
          (k, ops) == (4, 265) and (round(100 * lo, 1), round(100 * hi, 1)) == (0.4, 3.8), "pilot_r2 records")
    need = 1 - 0.8 ** (1 / 98)
    c.add("G6-a", "fall about 23-fold from the first pilot's 5.2 % (about 7-fold from the second pilot's 1.5 %)",
          f"allowed {100 * need:.3f} %: {6 / 116 / need:.1f}x, {k / ops / need:.1f}x",
          round(6 / 116 / need) == 23 and round(k / ops / need) == 7, "98 operations, 6/116: text (docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md)")
    r10, r2 = max(r["peak_rss_mb"] for r in d10), max(r["peak_rss_mb"] for r in pr2)
    c.add("MEM", "about 0.7 GB per tour at most instead of about 1.1 GB", f"{r2:.0f} MiB (second pilot) vs {r10:.0f} MiB (first pilot)",
          round(r2 / 1024, 1) == 0.7 and round(r10 / 1024, 1) == 1.1, "peak_rss_mb of the pilot records")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    c = Checks(ap.parse_args().repo.resolve())
    try:
        for f in (g2, g3, g4_dev, g4_pilots):
            f(c)
    except FileNotFoundError as e:
        print(f"INPUT MISSING: {e}")
        return 2
    bad = 0
    for cid, anchor, value, ok, here, source in c.rows:
        state = "OK      " if ok and here else "MISMATCH" if not ok else "ANCHOR? "
        bad += not (ok and here)
        print(f"[{state}] {cid:6s} README: \"{anchor}\"\n            recomputed: {value}   ({source})")
    print(f"{len(c.rows) - bad} of {len(c.rows)} README numbers reproduced from committed records")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
