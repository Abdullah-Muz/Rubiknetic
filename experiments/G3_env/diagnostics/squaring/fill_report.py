"""Fills the result tables of SQUARING_REPORT.md from summary_m1.csv and summary_full.csv (run sq_summary.py first)."""
import csv
from pathlib import Path

H = Path(__file__).resolve().parent
SEEDS = [50001, 50002, 50003, 50010, 50027, 50030, 50032, 50033, 50034, 50007, 50018, 50025, 50016, 50011, 50008]


def rd(name):
    f = H / name
    return list(csv.DictReader(open(f))) if f.exists() else []


def fl(s):
    return s.replace("[", "").replace("]", "")


m1 = rd("summary_m1.csv")
by = {(r["cand"], int(r["seed"])): r for r in m1}
lines = []
for s in SEEDS:
    c, g = by.get(("cage", s)), by.get(("regrip", s))
    b = c or g
    if b is None:
        continue
    lines.append("| " + " | ".join([
        str(s), b["moves"], "pass" if b["b0_pass_full"] == "True" else "**FAIL**", b["b0_delta0"], b["b0_split"],
        fl(b["b0_core_rot"]),
        c["delta0"] if c else "-", c["split"] if c else "-", fl(c["core_rot"]) if c else "-",
        (c["failed_flags"] or "all ok") if c else "-",
        g["delta0"] if g else "-", fl(g["core_rot"]) if g else "-", (g["failed_flags"] or "all ok") if g else "-"]) + " |")
m1_table = "\n".join(lines)

full = rd("summary_full.csv")
fb = {int(r["seed"]): r for r in full}
fl_lines = ["| Seed | Moves | B0 per-move core rot | B0 total | B0 | cage per-move core rot | cage total | cage | cage failed flags / reasons |",
            "|---|---|---|---|---|---|---|---|---|"]
nb = nc = fixed = broken = 0
for s in SEEDS:
    r = fb.get(s)
    if r is None:
        continue
    b0p = r["b0_pass_full"] == "True"
    cp = r["pass"] == "True"
    nb += b0p
    nc += cp
    fixed += (not b0p) and cp
    broken += b0p and not cp
    fl_lines.append("| " + " | ".join([str(s), r["moves"], fl(r["b0_core_rot"]), r.get("b0_core_rot_total", ""),
                                       "pass" if b0p else "**FAIL**", fl(r["core_rot"]), r["core_rot_total"],
                                       "pass" if cp else "**FAIL**",
                                       (r["failed_flags"] + " " + r["fail_reasons"]).strip() or "-"]) + " |")
summary = (f"Paired on {len(fb)} seeds: B0 {nb}/{len(fb)} pass, cage start {nc}/{len(fb)} pass; "
           f"B0 failures fixed {fixed}, B0 passes broken {broken}.")
full_md = summary + "\n\n" + "\n".join(fl_lines) if full else "(not run)"
t = (H / "SQUARING_REPORT.md").read_text(encoding="utf-8")
t = t.replace("REGRIP_TABLE_PLACEHOLDER", m1_table).replace("FULL_PLACEHOLDER", full_md)
(H / "SQUARING_REPORT.md").write_text(t, encoding="utf-8")
print(summary)
