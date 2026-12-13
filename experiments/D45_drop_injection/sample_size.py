"""D45 (OFFLINE; design arithmetic only): exact binomial (Clopper-Pearson) bounds for the drop-injection test set and the
machine-time cost of its trials. No simulation, no seeds.

Run (WSL): /home/fwdev/.venvs/rubiknetic/bin/python -B sample_size.py [plan_b_receives.json]
Outputs: sample_size_out.txt (printed table).
"""
import json
import math
import os
import sys

from scipy.stats import beta

HERE = os.path.dirname(os.path.abspath(__file__))
WALL_FIXED, R_QUIET, R_LOAD = 70.0, 12.0, 30.0       # D41 README: ~70 s imports/hashing; 12 s/s quiet, ~30 s/s loaded


def cp(x, n, conf=0.95):
    """Two-sided Clopper-Pearson interval for x successes in n."""
    a = 1 - conf
    lo = 0.0 if x == 0 else beta.ppf(a / 2, x, n - x + 1)
    hi = 1.0 if x == n else beta.ppf(1 - a / 2, x + 1, n - x)
    return lo, hi


def upper1(x, n, conf=0.95):
    """One-sided upper bound on the event rate after x events in n."""
    return 1.0 if x == n else beta.ppf(conf, x + 1, n - x)


def n_zero(p, conf=0.95):
    """Smallest n with 0/n giving a one-sided upper bound <= p (exact; ~3/p)."""
    return math.ceil(math.log(1 - conf) / math.log(1 - p))


def n_for(p, x, conf=0.95):
    """Smallest n such that x events in n give a one-sided upper bound <= p."""
    n = x + 1
    while upper1(x, n, conf) > p:
        n += 1
    return n


def wall_h(t_sim_end, rate):
    return (WALL_FIXED + rate * (t_sim_end + 1.0)) / 3600.0


def main():
    L = []
    pr = lambda *a: L.append(" ".join(str(x) for x in a))
    pr("# One-sided 95 % upper bound on a failure rate (false positive or miss) after x failures in n trials")
    pr("  n     x=0     x=1     x=2")
    for n in (10, 20, 30, 45, 60, 100, 150, 200, 300):
        pr(f"  {n:<4} {upper1(0, n):6.3f}  {upper1(1, n):6.3f}  {upper1(2, n):6.3f}")
    pr("")
    pr("# Trials needed for a one-sided 95 % upper bound <= p")
    pr("  p       x=0   x=1   x=2")
    for p in (0.20, 0.10, 0.05, 0.03, 0.02, 0.01):
        pr(f"  {p:<6}  {n_zero(p):>4}  {n_for(p, 1):>4}  {n_for(p, 2):>4}")
    pr("")
    pr("# Detection probability: one-sided 95 % LOWER bound after d detections in n injected drops")
    for n in (3, 5, 10, 20, 30, 45, 60):
        pr(f"  {n}/{n}: {1 - upper1(0, n):.3f}   {n - 1}/{n}: {1 - upper1(1, n):.3f}")
    pr("")
    pr("# Two-sided 95 % Clopper-Pearson examples")
    for x, n in ((3, 3), (5, 6), (0, 193), (3, 33), (0, 23), (0, 30), (30, 30), (0, 60), (0, 100)):
        lo, hi = cp(x, n)
        pr(f"  {x}/{n}: [{lo:.4f}, {hi:.4f}]")
    pr("")
    # cost
    pl = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "plan_b_receives.json")
    pr("# Machine time per trial (single process): wall = 70 s + r x (t_end + 1 s), t_end = end of the target handoff")
    for t in (20, 40, 60, 90, 120, 180, 240):
        pr(f"  t_end {t:>4} s: {wall_h(t, R_QUIET) * 60:6.1f} min quiet (12 s/s), {wall_h(t, R_LOAD) * 60:6.1f} min loaded (30 s/s)")
    if os.path.exists(pl):
        rows = json.load(open(pl))
        first = {}
        for p in sorted(rows, key=lambda p: p["est_t_start_s"]):
            if p["geometry"].startswith("E_z") and not p["p1_carry_violation_before_op"]:
                first.setdefault(p["plan"], p)
        ends = sorted(p["est_t_end_s"] for p in first.values())
        pr("")
        pr(f"# E_z prefix cost from the compiled plans (earliest P1-clean E_z receive per plan, n = {len(ends)} plans)")
        for m in (10, 20, 30, 45, 60):
            if len(ends) >= m:
                tot_q = sum(wall_h(t, R_QUIET) for t in ends[:m])
                tot_l = sum(wall_h(t, R_LOAD) for t in ends[:m])
                pr(f"  {m} shortest: sum {tot_q:6.1f} h quiet, {tot_l:6.1f} h loaded; longest of them t_end {ends[m - 1]:.0f} s")
        x_first = {}
        for p in sorted(rows, key=lambda p: p["est_t_start_s"]):
            if p["k"] == 1:
                x_first.setdefault(p["plan"], p)
        if x_first:
            t1 = sorted(p["est_t_end_s"] for p in x_first.values())
            pr(f"  A-from--x geometry at k = 1 (first handoff of every plan): t_end ~ {t1[len(t1) // 2]:.0f} s "
               f"-> {wall_h(t1[len(t1) // 2], R_QUIET) * 60:.1f} min quiet per trial")
    txt = "\n".join(L)
    open(os.path.join(HERE, "sample_size_out.txt"), "w").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
