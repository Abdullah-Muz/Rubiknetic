"""Root-cause analysis of G2's core-rotation failures in the G3 3-move format, from EXISTING records only.

UNSCORED diagnostic (2026-11-30). No simulation is run and MuJoCo is not imported. Read-only inputs:
  experiments/G3_env/diagnostics/b0_merged_recheck/ep_*.json   B0 (zero residual) with G2's full per-move block
  experiments/G3_env/b0_rate/results/ep_*.json                  B0 as first measured (P-150; pass/fail, hash, t0 offset)
  experiments/G3_env/train/pilot2/eval_final/ep_*.json          pilot-2 SAC final model (actions + per-move block)
  experiments/G3_env/train/pilot2/episodes.csv                  pilot-2 training log (pre-fill = B0 + N(0, 0.05) noise)
  experiments/G3_env/diagnostics/x2_x3/x2_g*/ep_*.json          B0 + Gaussian residual noise (pass/fail only)
  experiments/E8_scored_g2/results/G2-2, G2-3, G2-4/*.json      G2's scored turn trials (+-1 deg start draw)
  experiments/D24_b0_stress_map/{results,followup/results}/*misalign*/*.json   B0 "U U' U2" at +-2..6 deg

Run (WSL, repo root):  ~/.venvs/rubiknetic/bin/python experiments/G3_env/diagnostics/rca_core_rotation/rca_records.py
Writes CSV/SVG files into this folder only and prints every table used in RCA_RECORDS_REPORT.md.
"""
from __future__ import annotations

import csv
import glob
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
G3 = REPO / "experiments" / "G3_env"
B0_DIR = G3 / "diagnostics" / "b0_merged_recheck"
B0_RATE = G3 / "b0_rate" / "results"
P2_DIR = G3 / "train" / "pilot2" / "eval_final"
P2_TRAIN = G3 / "train" / "pilot2" / "episodes.csv"
X2_DIRS = {s: G3 / "diagnostics" / "x2_x3" / f"x2_g{s}" for s in ("005", "0135", "0368")}
G2_DIRS = [REPO / "experiments" / "E8_scored_g2" / "results" / k for k in ("G2-2", "G2-3", "G2-4")]
D24_GLOBS = [REPO / "experiments" / "D24_b0_stress_map" / "results" / "S-misalign",
             REPO / "experiments" / "D24_b0_stress_map" / "results" / "S-base",
             REPO / "experiments" / "D24_b0_stress_map" / "followup" / "results" / "F-misalign"]
LIMIT = 2.0                                 # CORE_ROT_MOVE_DEG and TOTAL_ROT_DEG (two_arm.py 105, trials.py 37)
TYPES = ("U", "U'", "U2")
SIGN = {"U": 1, "U2": 1, "U'": -1}          # sign of the commanded roll delta: -pi/2 * {U: 1, U2: 2, U': -1}

PM_KEYS = ("core_rot_deg", "core_slip_mm", "nontarget_drift_deg", "turn_error_deg", "ft_tau_z_max_Nm",
           "max_roll_torque_Nm", "max_tool_torque_on_layer_Nm", "drive_impulse_Nms", "j7_lag_max_deg",
           "j7_budget_used_Nm", "pen_pad_mm", "pen_cubie_mm", "rollback_rot_deg", "armB_track_err_mm",
           "grasp_err_mm", "saturated_steps")


def hr(title: str) -> None:
    print("\n" + "=" * 110 + "\n" + title + "\n" + "=" * 110)


def q(x, p):
    return float(np.percentile(x, p)) if len(x) else float("nan")


def desc(x) -> str:
    x = np.asarray(x, float)
    if not len(x):
        return "n=0"
    return (f"n={len(x):3d} median {np.median(x):5.2f}  IQR {q(x, 25):5.2f}-{q(x, 75):5.2f}  "
            f"min {x.min():5.2f}  max {x.max():5.2f}  >2deg {int((x > LIMIT).sum())}")


def write_csv(name: str, rows: list[dict]) -> None:
    if not rows:
        return
    keys = list(rows[0].keys())
    for r in rows[1:]:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(HERE / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})


# ---- loading -----------------------------------------------------------------------------------------------------
def load_g3(d: Path) -> dict[int, dict]:
    out = {}
    for f in sorted(d.glob("ep_*.json")):
        r = json.loads(f.read_text())
        out[int(r["seed"])] = r
    return out


def scored(eps: dict[int, dict]) -> dict[int, dict]:
    return {s: r for s, r in eps.items() if "info" in r and "g2_pass" in r["info"]}


def ep_row(arm: str, r: dict, t0_off: float | None) -> dict:
    i, sp = r["info"], r["episode_spec"]
    mis = sp["overrides"]["misalign_override"]
    pms = r.get("g2_per_move", [])
    tr = r.get("g2_trial") or {}
    res0 = np.asarray(tr.get("residual_t0_deg") or [np.nan], float)
    res1 = np.asarray(tr.get("residual_end_deg") or [np.nan], float)
    moves = sp["moves"].split()
    row = {"arm": arm, "seed": r["seed"], "moves": sp["moves"], "pass": bool(i["g2_pass"]),
           "mis_bound_deg": sp["mis_bound_deg"], "abs_U": abs(mis["U"]), "abs_D": abs(mis["D"]),
           "max_abs_side": max(abs(mis[f]) for f in "FBLR"), "max_abs_all": max(abs(v) for v in mis.values()),
           "sum_abs_all": sum(abs(v) for v in mis.values()),
           "res_t0_max": float(np.nanmax(res0)), "res_t0_mean": float(np.nanmean(res0)),
           "res_end_max": float(np.nanmax(res1)),
           "t0_offset_mm": t0_off, "n_U2": moves.count("U2"),
           "n_same_dir_pairs": sum(SIGN[a] == SIGN[b] for a, b in zip(moves, moves[1:])),
           "move1": moves[0], "core_rot_total_deg": tr.get("core_rot_total_deg"),
           "core_slip_total_mm": tr.get("core_slip_total_mm"),
           "fail_reasons": "; ".join(i["fail_reasons"])}
    for k, pm in enumerate(pms):
        row[f"rot{k + 1}"] = pm["core_rot_deg"]
    rots = [pm["core_rot_deg"] for pm in pms]
    row["sum_rot"] = float(sum(rots)) if rots else None
    row["max_rot"] = float(max(rots)) if rots else None
    row["signed_sum_rot"] = abs(sum(SIGN[pm["move"]] * pm["core_rot_deg"] for pm in pms)) if pms else None
    return row


def pm_rows(arm: str, r: dict, ep_pass: bool) -> list[dict]:
    rows = []
    sp = r["episode_spec"]
    for k, pm in enumerate(r.get("g2_per_move", [])):
        row = {"arm": arm, "seed": r["seed"], "moves": sp["moves"], "ep_pass": ep_pass,
               "mis_bound_deg": sp["mis_bound_deg"], "move_idx": k + 1, "move": pm["move"],
               "prev_move": sp["moves"].split()[k - 1] if k else "", "ok_core_rot": pm["ok_core_rot"],
               "ok_all": pm["ok_all"], "guard_stop": pm.get("jam_stop") is not None}
        row.update({key: float(pm[key]) if pm.get(key) is not None else None for key in PM_KEYS})
        tf, tm = pm.get("t_tip_force_s"), pm.get("t_layer_motion_rel_core_s")
        row["causal_gap_ms"] = (tm - tf) * 1e3 if (tf is not None and tm is not None) else None
        rows.append(row)
    return rows


def load_g2_scored() -> tuple[list[dict], list[dict]]:
    pms, eps = [], []
    for d in G2_DIRS:
        for f in sorted(d.glob("*.json")):
            r = json.loads(f.read_text())
            if "per_move" not in r:
                continue
            mis = r["start_draw"]["misalign_deg"]
            eps.append({"arm": "G2scored", "trial": r["trial_id"], "moves": r["sequence"], "pass": r["pass"],
                        "n_moves": len(r["per_move"]), "max_abs_all": max(abs(v) for v in mis.values()),
                        "core_rot_total_deg": r["trial"]["core_rot_total_deg"],
                        "sum_rot": sum(pm["core_rot_deg"] for pm in r["per_move"]),
                        "max_rot": max(pm["core_rot_deg"] for pm in r["per_move"]),
                        "rot1": r["per_move"][0]["core_rot_deg"],
                        "t0_offset_mm": r.get("start", {}).get("core_offset_from_nominal_mm"),
                        "res_t0_mean": float(np.mean(r["trial"]["residual_t0_deg"])),
                        "res_t0_max": float(np.max(r["trial"]["residual_t0_deg"]))})
            for k, pm in enumerate(r["per_move"]):
                row = {"arm": "G2scored", "seed": r["trial_id"], "moves": r["sequence"], "ep_pass": r["pass"],
                       "mis_bound_deg": 1.0, "move_idx": k + 1, "move": pm["move"],
                       "prev_move": r["sequence"].split()[k - 1] if k else "", "ok_core_rot": pm["ok_core_rot"],
                       "ok_all": pm["ok_all"], "guard_stop": pm.get("jam_stop") is not None}
                row.update({key: float(pm[key]) if pm.get(key) is not None else None for key in PM_KEYS})
                pms.append(row)
    return pms, eps


def load_d24() -> tuple[list[dict], list[dict]]:
    pms, eps = [], []
    for d in D24_GLOBS:
        for f in sorted(d.glob("*.json")):
            r = json.loads(f.read_text())
            if "per_move" not in r:
                continue
            mis = r["start_draw"]["misalign_deg"]
            name = f.stem
            bound = 1.0 if name.startswith("base") else float(name.split("deg")[0].replace("mis", ""))
            t0 = r.get("start", {}).get("core_offset_from_nominal_mm")
            eps.append({"arm": "D24", "trial": name, "bound": bound, "pass": r["pass"],
                        "n_moves": len(r["per_move"]), "max_abs_all": max(abs(v) for v in mis.values()),
                        "t0_offset_mm": t0, "core_rot_total_deg": r["trial"]["core_rot_total_deg"],
                        "res_t0_mean": float(np.mean(r["trial"]["residual_t0_deg"])),
                        "fail_reasons": "; ".join(r["fail_reasons"])})
            for k, pm in enumerate(r["per_move"]):
                row = {"arm": "D24", "seed": name, "moves": r["sequence"], "ep_pass": r["pass"], "mis_bound_deg": bound,
                       "move_idx": k + 1, "move": pm["move"], "prev_move": r["sequence"].split()[k - 1] if k else "",
                       "ok_core_rot": pm["ok_core_rot"], "ok_all": pm["ok_all"],
                       "guard_stop": pm.get("jam_stop") is not None}
                row.update({key: float(pm[key]) if pm.get(key) is not None else None for key in PM_KEYS})
                pms.append(row)
    return pms, eps


# ---- statistics helpers --------------------------------------------------------------------------------------------
def auc(pos, neg) -> float:
    """P(value in pos > value in neg) + 0.5 P(tie) (Mann-Whitney AUC)."""
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    if not len(pos) or not len(neg):
        return float("nan")
    gt = (pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum()
    return float(gt / (len(pos) * len(neg)))


def mw_p(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    if not len(a) or not len(b):
        return float("nan")
    return float(stats.mannwhitneyu(a, b, alternative="two-sided").pvalue)


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return float("nan"), float("nan")
    z = 1.959964
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def fisher(a, b, c, d) -> float:
    return float(stats.fisher_exact([[a, b], [c, d]]).pvalue)


# ---- window phase of a decision (residual_arm.py schedule; X1 report §0 layout check) ------------------------------
def phase_of(j: int, n: int) -> str:
    if j < 33:
        return "P3"
    if j < 39:
        return "P4"
    if j < n - 6:
        return "P5"
    return "P6"


def move_slices(moves: list[str], n_dec: int) -> list[tuple[int, int]]:
    out, k = [], 0
    for m in moves:
        n = 85 if m == "U2" else 65
        out.append((k, min(k + n, n_dec)))
        k += n
    return out


# ---- SVG (hand-written; no plotting library in the venv) ---------------------------------------------------------
SVG_STYLE = ("<style>text{font-family:Helvetica,Arial,sans-serif;font-size:11px;fill:#333}"
             ".t{font-size:13px;font-weight:bold}.ax{stroke:#888;stroke-width:1}.g{stroke:#ddd;stroke-width:1}"
             ".lim{stroke:#c0392b;stroke-width:1.2;stroke-dasharray:4 3}</style>")
COL = {"pass": "#257de0", "fail": "#f47230", "G2": "#7b8794", "P2": "#00b894", "broken": "#6a4ce2"}
# categorical slots 1, 2, 3, 7 of the dataviz reference palette (validator: all checks pass, contrast WARN for
# orange/aqua -> the same data are in the CSV files); grey = reference group (G2 scored)


def svg_legend(items: list[tuple[str, str]], x0: float, y0: float) -> list[str]:
    out, x = [], x0
    for lab, c in items:
        out.append(f'<circle cx="{x + 5:.1f}" cy="{y0 - 4:.1f}" r="4" fill="{c}"/>')
        out.append(f'<text x="{x + 13:.1f}" y="{y0:.1f}">{lab}</text>')
        x += 22 + 6.2 * len(lab)
    return out


def svg_strip(path: Path, groups: list[tuple[str, list[tuple[float, str]]]], title: str, ymax: float,
              legend: list[tuple[str, str]] | None = None) -> None:
    W, H, L, B, T = 760, 380, 55, 60, 50
    pw, ph = W - L - 15, H - B - T
    gw = pw / len(groups)
    y = lambda v: T + ph * (1 - min(v, ymax) / ymax)  # noqa: E731
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', SVG_STYLE,
         f'<rect width="{W}" height="{H}" fill="#fff"/>', f'<text class="t" x="{L}" y="20">{title}</text>']
    s += svg_legend(legend or [], L, 40)
    for v in np.arange(0, ymax + 1e-9, 0.5):
        s.append(f'<line class="g" x1="{L}" x2="{L + pw}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>')
        s.append(f'<text x="{L - 6}" y="{y(v) + 4:.1f}" text-anchor="end">{v:.1f}</text>')
    s.append(f'<line class="lim" x1="{L}" x2="{L + pw}" y1="{y(LIMIT):.1f}" y2="{y(LIMIT):.1f}"/>')
    s.append(f'<text x="{L + pw - 4}" y="{y(LIMIT) - 4:.1f}" text-anchor="end" fill="#c0392b">G2 limit 2 deg</text>')
    s.append(f'<text x="14" y="{T + ph / 2}" transform="rotate(-90 14 {T + ph / 2})" text-anchor="middle">'
             'per-move core rotation (deg)</text>')
    rng = np.random.default_rng(0)
    for gi, (label, pts) in enumerate(groups):
        cx = L + gw * (gi + 0.5)
        for v, c in pts:
            jx = cx + rng.uniform(-gw * 0.3, gw * 0.3)
            s.append(f'<circle cx="{jx:.1f}" cy="{y(v):.1f}" r="3" fill="{c}" fill-opacity="0.8" stroke="#fff" '
                     f'stroke-width="0.8"><title>{label.replace("|", " ")}: {v:.2f} deg</title></circle>')
        for k, part in enumerate(label.split("|")):
            s.append(f'<text x="{cx:.1f}" y="{T + ph + 16 + 13 * k}" text-anchor="middle">{part}</text>')
    s.append(f'<line class="ax" x1="{L}" x2="{L}" y1="{T}" y2="{T + ph}"/>')
    s.append("</svg>")
    path.write_text("\n".join(s))


def svg_scatter(path: Path, pts: list[tuple[float, float, str]], title: str, xl: str, yl: str, lim: float,
                legend: list[tuple[str, str]] | None = None) -> None:
    W, H, L, B, T = 480, 440, 55, 50, 60
    pw, ph = W - L - 15, H - B - T
    x = lambda v: L + pw * min(v, lim) / lim  # noqa: E731
    y = lambda v: T + ph * (1 - min(v, lim) / lim)  # noqa: E731
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', SVG_STYLE,
         f'<rect width="{W}" height="{H}" fill="#fff"/>', f'<text class="t" x="{L}" y="20">{title}</text>']
    s += svg_legend(legend or [], L, 42)
    for v in np.arange(0, lim + 1e-9, 0.5):
        s.append(f'<line class="g" x1="{L}" x2="{L + pw}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>')
        s.append(f'<line class="g" x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{T}" y2="{T + ph}"/>')
        s.append(f'<text x="{L - 6}" y="{y(v) + 4:.1f}" text-anchor="end">{v:.1f}</text>')
        s.append(f'<text x="{x(v):.1f}" y="{T + ph + 15}" text-anchor="middle">{v:.1f}</text>')
    s.append(f'<line class="ax" x1="{x(0)}" y1="{y(0)}" x2="{x(lim)}" y2="{y(lim)}"/>')
    s.append(f'<line class="lim" x1="{x(LIMIT)}" x2="{x(LIMIT)}" y1="{T}" y2="{T + ph}"/>')
    s.append(f'<line class="lim" x1="{L}" x2="{L + pw}" y1="{y(LIMIT)}" y2="{y(LIMIT)}"/>')
    for a, b, c in pts:
        s.append(f'<circle cx="{x(a):.1f}" cy="{y(b):.1f}" r="4" fill="{c}" fill-opacity="0.8" stroke="#fff" '
                 f'stroke-width="1"><title>B0 {a:.2f} / pilot 2 {b:.2f} deg</title></circle>')
    s.append(f'<text x="{L + pw / 2}" y="{H - 10}" text-anchor="middle">{xl}</text>')
    s.append(f'<text x="14" y="{T + ph / 2}" transform="rotate(-90 14 {T + ph / 2})" text-anchor="middle">{yl}</text>')
    s.append("</svg>")
    path.write_text("\n".join(s))


# ---- main --------------------------------------------------------------------------------------------------------
def main() -> None:
    b0_all, p2_all = load_g3(B0_DIR), load_g3(P2_DIR)
    b0, p2 = scored(b0_all), scored(p2_all)
    rate = load_g3(B0_RATE)
    t0 = {s: (r["critic_first"][19] * 3.0 if r.get("critic_first") else None) for s, r in rate.items()}

    hr("0. Inputs and consistency")
    print(f"B0 recheck: {len(b0_all)} records, {len(b0)} scored, pass {sum(r['info']['g2_pass'] for r in b0.values())}")
    print(f"pilot 2   : {len(p2_all)} records, {len(p2)} scored, pass {sum(r['info']['g2_pass'] for r in p2.values())}")
    same_hash = sum(rate[s]["info"]["final_qpos_sha256"] == r["info"]["final_qpos_sha256"] for s, r in b0.items()
                    if s in rate and "info" in rate[s])
    same_pass = sum(rate[s]["info"]["g2_pass"] == r["info"]["g2_pass"] for s, r in b0.items()
                    if s in rate and "info" in rate[s])
    same_rew = sum(np.allclose(rate[s]["rewards"], r["rewards"]) for s, r in b0.items() if s in rate and "info" in rate[s])
    print(f"B0 recheck vs b0_rate (P-150): same final qpos hash {same_hash}/{len(b0)}, same pass {same_pass}/{len(b0)}, "
          f"same rewards {same_rew}/{len(b0)}")
    print("seeds scored in both arms:", sorted(set(b0) & set(p2)) == sorted(b0), "void seeds:",
          sorted(set(b0_all) - set(b0)))
    nonzero = [s for s, r in b0.items() if np.abs(np.asarray(r.get("actions") or [[0]])).max() > 0]
    print("B0 records with any non-zero action:", nonzero)
    # failure-mode check: every failing check name over both arms
    for arm, eps in (("B0", b0), ("P2", p2)):
        bad = defaultdict(int)
        for r in eps.values():
            for pm in r["g2_per_move"]:
                for k, v in pm.items():
                    if k.startswith("ok_") and k != "ok_all" and not v:
                        bad[k] += 1
                if pm.get("jam_stop") is not None:
                    bad["guard_stop"] += 1
                if pm["core_slip_mm"] > 1.0:
                    bad["core_slip>1mm"] += 1
            for fr in r["info"]["fail_reasons"]:
                if fr.startswith("total") or fr.startswith("a cubie") or "moves recorded" in fr or fr.startswith("final"):
                    bad[fr.split(" deg")[0].split(" mm")[0]] += 1
        print(f"{arm}: failing per-move checks / trial reasons: {dict(bad)}")

    ep_b0 = [ep_row("B0", r, t0.get(s)) for s, r in sorted(b0.items())]
    ep_p2 = [ep_row("P2", r, t0.get(s)) for s, r in sorted(p2.items())]
    pm_b0 = [x for s, r in sorted(b0.items()) for x in pm_rows("B0", r, r["info"]["g2_pass"])]
    pm_p2 = [x for s, r in sorted(p2.items()) for x in pm_rows("P2", r, r["info"]["g2_pass"])]
    pm_g2, ep_g2 = load_g2_scored()
    pm_d24, ep_d24 = load_d24()

    # =========================== Q1 ===========================
    hr("Q1a. B0 per-move core rotation (deg) by move position and type (all 33 scored episodes, 99 moves)")
    for idx in (1, 2, 3):
        for t in TYPES:
            x = [r["core_rot_deg"] for r in pm_b0 if r["move_idx"] == idx and r["move"] == t]
            print(f"move {idx} {t:3s}: {desc(x)}")
    for t in TYPES:
        print(f"all  {t:3s}  : {desc([r['core_rot_deg'] for r in pm_b0 if r['move'] == t])}")
    for idx in (1, 2, 3):
        print(f"move {idx} all : {desc([r['core_rot_deg'] for r in pm_b0 if r['move_idx'] == idx])}")

    hr("Q1b. B0 per-move core rotation, passing vs failing episodes")
    for idx in (1, 2, 3):
        for ok in (True, False):
            x = [r["core_rot_deg"] for r in pm_b0 if r["move_idx"] == idx and r["ep_pass"] == ok]
            print(f"move {idx} episode {'PASS' if ok else 'FAIL'}: {desc(x)}")
    print("\nB0 failing episodes, per move (deg) and trial total:")
    for e in ep_b0:
        if not e["pass"]:
            print(f"  {e['seed']} {e['moves']:10s} m={e['mis_bound_deg']:.2f}  per-move "
                  f"{e.get('rot1', 0):.2f} {e.get('rot2', 0):.2f} {e.get('rot3', 0):.2f}  sum {e['sum_rot']:.2f}  "
                  f"total {e['core_rot_total_deg']:.2f}  | {e['fail_reasons']}")

    hr("Q1c. Same, G2 scored turn trials (+-1 deg draw; 100 trials, 360 moves) and D24 (B0, U U' U2, +-1..6 deg)")
    for t in TYPES:
        print(f"G2 scored {t:3s}: {desc([r['core_rot_deg'] for r in pm_g2 if r['move'] == t])}")
    print(f"G2 scored move 1 : {desc([r['core_rot_deg'] for r in pm_g2 if r['move_idx'] == 1])}")
    print(f"G2 scored move>1 : {desc([r['core_rot_deg'] for r in pm_g2 if r['move_idx'] > 1])}")
    print(f"G2 scored moves 2-3 only: {desc([r['core_rot_deg'] for r in pm_g2 if r['move_idx'] in (2, 3)])}")
    for b in sorted({r["mis_bound_deg"] for r in pm_d24}):
        for t in TYPES:
            x = [r["core_rot_deg"] for r in pm_d24 if r["mis_bound_deg"] == b and r["move"] == t]
            print(f"D24 +-{b:3.1f} {t:3s}: {desc(x)}")

    hr("Q1d. Direction: does the core rotation add up across moves? (magnitudes only are recorded)")
    print("total = |rotvec(approach o m1 o m2 o m3)|; per-move values are norms. If every move rotated the core about"
          "\nthe same axis in the direction of its turn, total ~ |sum(sign_i c_i)|; if always the same direction"
          "\nregardless of turn, total ~ sum(c_i); if unrelated, total ~ sqrt(sum c_i^2).")
    rows = []
    for e in ep_b0 + ep_p2:
        c = [e.get(f"rot{k}") for k in (1, 2, 3) if e.get(f"rot{k}") is not None]
        if len(c) < 3:
            continue
        rows.append({"arm": e["arm"], "seed": e["seed"], "moves": e["moves"], "pass": e["pass"],
                     "total": e["core_rot_total_deg"], "sum": sum(c), "rss": math.sqrt(sum(v * v for v in c)),
                     "signed": e["signed_sum_rot"], "max": max(c),
                     "all_same_sign": len({SIGN[m] for m in e["moves"].split()}) == 1})
    write_csv("direction_totals.csv", rows)
    for arm in ("B0", "P2"):
        rr = [r for r in rows if r["arm"] == arm]
        tot = np.array([r["total"] for r in rr])
        for key in ("sum", "rss", "signed", "max"):
            v = np.array([r[key] for r in rr])
            print(f"{arm} total vs {key:6s}: median ratio total/{key} {np.median(tot / v):.2f}, "
                  f"median |total-{key}| {np.median(np.abs(tot - v)):.2f} deg, Spearman {stats.spearmanr(tot, v)[0]:.2f}")
        for same in (True, False):
            sub = [r for r in rr if r["all_same_sign"] == same]
            if sub:
                print(f"   {arm} sequences with all turns {'same' if same else 'mixed'} direction (n={len(sub)}): "
                      f"median total/sum {np.median([r['total'] / r['sum'] for r in sub]):.2f}, "
                      f"median total/rss {np.median([r['total'] / r['rss'] for r in sub]):.2f}, "
                      f"median total/|signed| {np.median([r['total'] / max(r['signed'], 1e-9) for r in sub]):.2f}")
    rr = [r for r in rows if r["arm"] == "B0"]
    print("\nB0 total vs approach bound (total - sum >0 would require rotation outside moves):",
          sum(r["total"] > r["sum"] + 1e-6 for r in rr), "of", len(rr))
    print("G2 scored, per trial: median total/sum",
          f"{np.median([e['core_rot_total_deg'] / e['sum_rot'] for e in ep_g2]):.2f}",
          "(10-move sequences:",
          f"{np.median([e['core_rot_total_deg'] / e['sum_rot'] for e in ep_g2 if e['n_moves'] == 10]):.2f};",
          "1-move:", f"{np.median([e['core_rot_total_deg'] / e['sum_rot'] for e in ep_g2 if e['n_moves'] == 1]):.2f})")
    one = [e for e in ep_g2 if e["n_moves"] == 1]
    print("G2 single-move trials: |total - move| median",
          f"{np.median([abs(e['core_rot_total_deg'] - e['sum_rot']) for e in one]):.3f} deg, max "
          f"{max(abs(e['core_rot_total_deg'] - e['sum_rot']) for e in one):.3f} (= approach + composition effect)")

    hr("Q1e. Drift (other layers vs core, about U, at r1) vs core rotation: is the core turning inside the cube about U?")
    for arm, pms in (("B0", pm_b0), ("P2", pm_p2), ("G2scored", pm_g2)):
        f = [r for r in pms if r["core_rot_deg"] > LIMIT]
        ok = [r for r in pms if r["core_rot_deg"] <= LIMIT]
        if f:
            print(f"{arm}: moves with core_rot > 2: n={len(f)}, drift median {np.median([r['nontarget_drift_deg'] for r in f]):.2f}"
                  f" max {max(r['nontarget_drift_deg'] for r in f):.2f}; turn_error |.| median "
                  f"{np.median([abs(r['turn_error_deg']) for r in f]):.2f}; core_slip median "
                  f"{np.median([r['core_slip_mm'] for r in f]):.2f} mm")
        print(f"{arm}: moves with core_rot <= 2: n={len(ok)}, drift median {np.median([r['nontarget_drift_deg'] for r in ok]):.2f}"
              f", core_slip median {np.median([r['core_slip_mm'] for r in ok]):.2f} mm")
        x = np.array([r["core_rot_deg"] for r in pms])
        for key in ("nontarget_drift_deg", "core_slip_mm", "pen_pad_mm", "turn_error_deg"):
            v = np.array([abs(r[key]) for r in pms])
            print(f"   {arm} Spearman(core_rot, |{key}|) = {stats.spearmanr(x, v)[0]:+.2f} (n={len(x)})")

    hr("Q1e2. Implied lever arm: core slip (mm) / core rotation (rad), moves with core_rot > 1 deg")
    print("A rotation about an axis through the core moves the core by ~0 mm; a rotation of the whole cube about an axis"
          "\nthrough arm A's pad contact (pads on the R/L faces over D+E: the D+E block's centre is 9.5 mm below the core"
          "\nalong U; the 30 mm pad from the D face ends 1.5 mm above the core, patch centre 13.5 mm below) moves it by"
          "\nlever x angle. Translation without rotation inflates the ratio.")
    lever_rows = []
    for arm, pms in (("B0", pm_b0), ("P2", pm_p2), ("G2scored", pm_g2), ("D24", pm_d24)):
        sub = [r for r in pms if r["core_rot_deg"] > 1.0]
        lev = np.array([r["core_slip_mm"] / math.radians(r["core_rot_deg"]) for r in sub])
        x = np.array([math.radians(r["core_rot_deg"]) for r in pms])
        y = np.array([r["core_slip_mm"] for r in pms])
        slope = float((x @ y) / (x @ x))
        if len(lev):
            print(f"{arm:8s} n={len(lev):3d}  lever median {np.median(lev):5.1f} mm  IQR {q(lev, 25):5.1f}-{q(lev, 75):5.1f}  "
                  f"min {lev.min():5.1f}  max {lev.max():5.1f};  all moves: slope through 0 = {slope:5.1f} mm/rad, "
                  f"Pearson {np.corrcoef(x, y)[0, 1]:.2f}")
        for r, l in zip(sub, lev):
            lever_rows.append({"arm": arm, "seed": r["seed"], "move_idx": r["move_idx"], "move": r["move"],
                               "core_rot_deg": r["core_rot_deg"], "core_slip_mm": r["core_slip_mm"], "lever_mm": float(l)})
    write_csv("lever_arm.csv", lever_rows)
    holds = []
    for f in sorted((REPO / "experiments" / "E8_scored_g2" / "results" / "G2-1").glob("*.json")):
        r = json.loads(f.read_text())
        holds.append((r["core_rot_deg"], r["core_slip_mm"], r["hold_s"]))
    print(f"G2-1 holds (arm A alone, {holds[0][2]:.0f} s, +-1 deg start): n={len(holds)}, core rotation median "
          f"{np.median([h[0] for h in holds]):.3f} max {max(h[0] for h in holds):.3f} deg; slip max {max(h[1] for h in holds):.3f} mm")

    hr("Q1f. Phase localisation from B0's rewards (decisions at 20 Hz in P3-P6; INFERENCE)")
    print("Per-step B0 reward = dPhi - F/T penalty, Phi = P - 0.5 slip_mm - 0.25 core_rot_deg - 0.5 drift_deg (no action"
          "\npenalty, actions are 0). Segment sums per move: pre-roll A (P3+P4, decisions 0-38), roll B (P5), hold C"
          "\n(P6 up to the last decision), release R (last decision -> move end; for move 3 the +-5 is removed; for"
          "\nmoves 1-2 it also contains the next move's P2 settle). Regression of each segment sum on the move's core"
          "\nrotation, per move type: slope ~ -0.25 x (share of the core rotation accrued in that segment) if the"
          "\nother potential terms do not co-vary.")
    seg_rows = []
    for s, r in sorted(b0.items()):
        moves = r["episode_spec"]["moves"].split()
        rew = np.asarray(r["rewards"], float)
        sl = move_slices(moves, len(rew))
        for k, (a, b) in enumerate(sl):
            pm = r["g2_per_move"][k]
            n = b - a
            rw = rew[a:b].copy()
            if k == len(moves) - 1:
                rw[-1] -= 5.0 if r["info"]["g2_pass"] else -5.0
            seg = {"A": rw[:39].sum(), "B": rw[39:n - 6].sum(), "C": rw[n - 6:n - 1].sum(), "R": rw[n - 1]}
            seg_rows.append({"seed": s, "move_idx": k + 1, "move": moves[k], "core_rot_deg": pm["core_rot_deg"],
                             "core_slip_mm": pm["core_slip_mm"], "drift_deg": pm["nontarget_drift_deg"],
                             "turn_error_deg": pm["turn_error_deg"], **{f"seg_{x}": float(v) for x, v in seg.items()},
                             "min_step_A": float(rw[:39].min()), "min_step_B": float(rw[39:n - 6].min()),
                             "argmin_B": int(39 + np.argmin(rw[39:n - 6]))})
    write_csv("b0_reward_segments.csv", seg_rows)
    for t in TYPES + ("U/U'",):
        sub = [x for x in seg_rows if (x["move"] == t or (t == "U/U'" and x["move"] in ("U", "U'")))]
        c = np.array([x["core_rot_deg"] for x in sub])
        line = f"{t:5s} n={len(sub):2d}"
        for g in "ABCR":
            v = np.array([x[f"seg_{g}"] for x in sub])
            sl_, ic, rv, pv, se = stats.linregress(c, v)
            line += f" | {g}: slope {sl_:+.3f}+-{se:.3f} (r {rv:+.2f})"
        print(line)
        f = [x for x in sub if x["core_rot_deg"] > LIMIT]
        o = [x for x in sub if x["core_rot_deg"] <= LIMIT]
        print("      medians clean / >2deg:  " + "  ".join(
            f"{g} {np.median([x[f'seg_{g}'] for x in o]):+.3f} / "
            f"{(np.median([x[f'seg_{g}'] for x in f]) if f else float('nan')):+.3f}" for g in "ABCR"))
    sub3 = [x for x in seg_rows if x["move_idx"] == 3]
    print("move 3 only (release step clean of the next move):",
          f"slope R {stats.linregress([x['core_rot_deg'] for x in sub3], [x['seg_R'] for x in sub3])[0]:+.3f}",
          f"slope A+B+C {stats.linregress([x['core_rot_deg'] for x in sub3], [x['seg_A'] + x['seg_B'] + x['seg_C'] for x in sub3])[0]:+.3f}")
    print("B0 moves with core_rot > 2: the step of the largest drop inside P5 (decision index j):",
          sorted(x["argmin_B"] for x in seg_rows if x["core_rot_deg"] > LIMIT))
    print("B0 moves with core_rot <= 2: same:", sorted(x["argmin_B"] for x in seg_rows if x["core_rot_deg"] <= LIMIT)[:80])

    hr("Q1g. When inside the move does the potential fall? Per-decision deficit vs clean moves of the same type (B0)")
    print("deficit_j = reward_j - median reward_j over B0 moves of the same type with core_rot < 0.5 deg (the release"
          "\nstep of move 3 with the +-5 removed; release steps of moves 1-2 include the next move's P2). Cumulative share of"
          "\nthe total deficit of moves with core_rot > 2 deg at phase boundaries; INFERENCE (Phi mixes rotation, slip,"
          "\ndrift and progress).")
    prof_rows = []
    for t in TYPES:
        n = 85 if t == "U2" else 65
        R, C = [], []
        for s_, r in sorted(b0.items()):
            moves = r["episode_spec"]["moves"].split()
            rew = np.asarray(r["rewards"], float)
            for k, (a, b) in enumerate(move_slices(moves, len(rew))):
                if moves[k] != t or b - a != n:
                    continue
                rw = rew[a:b].copy()
                if k == len(moves) - 1:
                    rw[-1] -= 5.0 if r["info"]["g2_pass"] else -5.0
                R.append(rw)
                C.append(r["g2_per_move"][k]["core_rot_deg"])
        R, C = np.array(R), np.array(C)
        ref = np.median(R[C < 0.5], axis=0)
        bad = R[C > LIMIT] - ref
        mid = R[(C >= 0.5) & (C <= LIMIT)] - ref
        nroll = n - 6 - 39
        marks = {"P3 end": 33, "P4 end": 39, "P5 25%": 39 + nroll // 4, "P5 50%": 39 + nroll // 2,
                 "P5 75%": 39 + 3 * nroll // 4, "P5 end": n - 6, "P6 end": n - 1, "after release": n}
        for lab_, X in (("core_rot > 2", bad), ("0.5-2", mid)):
            if not len(X):
                continue
            tot = X.sum(axis=1)
            cum = {m: float(np.median(X[:, :jj].sum(axis=1) / tot)) for m, jj in marks.items()}
            print(f"{t:3s} {lab_:12s} n={len(X):2d} total deficit median {np.median(tot):+.3f}; median cumulative share: " +
                  ", ".join(f"{m} {v:.2f}" for m, v in cum.items()))
            for m, v in cum.items():
                prof_rows.append({"move": t, "group": lab_, "n": len(X), "mark": m, "median_cum_share": v,
                                  "median_total_deficit": float(np.median(tot))})
        print(f"    reference: {int((C < 0.5).sum())} clean moves; largest median single-step deficit of the >2 deg moves at j="
              f"{int(np.argmin(np.median(bad, axis=0)))} of {n}")
    write_csv("b0_deficit_profile.csv", prof_rows)

    # =========================== Q2 ===========================
    hr("Q2a. B0 episode-level predictors of failure (24 pass / 9 fail; AUC = P(fail value > pass value))")
    fail = [e for e in ep_b0 if not e["pass"]]
    pas = [e for e in ep_b0 if e["pass"]]
    for key in ("mis_bound_deg", "abs_U", "abs_D", "max_abs_side", "max_abs_all", "sum_abs_all", "res_t0_max",
                "res_t0_mean", "t0_offset_mm", "n_U2", "n_same_dir_pairs"):
        a = [e[key] for e in fail if e[key] is not None]
        b = [e[key] for e in pas if e[key] is not None]
        print(f"{key:18s} fail median {np.median(a):6.2f}  pass median {np.median(b):6.2f}  AUC {auc(a, b):.2f}  "
              f"MW p {mw_p(a, b):.3f}")
    home = [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)]
    grp = {"U layer (8)": [i for i, h in enumerate(home) if h[2] == 1 and sum(map(abs, h)) >= 2],
           "E layer edges (4)": [i for i, h in enumerate(home) if h[2] == 0 and sum(map(abs, h)) >= 2],
           "D layer (8)": [i for i, h in enumerate(home) if h[2] == -1 and sum(map(abs, h)) >= 2],
           "centres U/D (2)": [i for i, h in enumerate(home) if sum(map(abs, h)) == 1 and h[2] != 0],
           "centres F/B/L/R (4)": [i for i, h in enumerate(home) if sum(map(abs, h)) == 1 and h[2] == 0]}
    print("residual at t0 (per-cubie angle to the nearest lattice rotation in the CORE frame), group means:")
    for g, idx in grp.items():
        a = [float(np.mean(np.asarray(b0[e["seed"]]["g2_trial"]["residual_t0_deg"])[idx])) for e in fail]
        b = [float(np.mean(np.asarray(b0[e["seed"]]["g2_trial"]["residual_t0_deg"])[idx])) for e in pas]
        print(f"   {g:20s} fail median {np.median(a):.2f}  pass median {np.median(b):.2f}  AUC {auc(a, b):.2f}  MW p {mw_p(a, b):.3f}")
    a = [e["res_end_max"] for e in fail]
    b = [e["res_end_max"] for e in pas]
    print(f"   end-of-episode max residual: fail median {np.median(a):.2f}, pass median {np.median(b):.2f}")
    d0 = [np.mean(b0[e['seed']]['g2_trial']['residual_end_deg']) - e['res_t0_mean'] for e in ep_b0]
    print(f"   change of the mean residual t0 -> end: fail median "
          f"{np.median([d for d, e in zip(d0, ep_b0) if not e['pass']]):+.2f}, pass median "
          f"{np.median([d for d, e in zip(d0, ep_b0) if e['pass']]):+.2f} deg")
    print("   Spearman(res_t0_mean, sum_abs_all misalignment draw) over B0 episodes: "
          f"{stats.spearmanr([e['res_t0_mean'] for e in ep_b0], [e['sum_abs_all'] for e in ep_b0])[0]:+.2f}")
    thr = sorted(e["res_t0_mean"] for e in ep_b0)
    best = max(((sum((e["res_t0_mean"] > t_) != e["pass"] for e in ep_b0), t_) for t_ in thr))
    print(f"   best single threshold on res_t0_mean (in-sample, optimistic): {best[0]}/33 classified, fail if > {best[1]:.3f}")
    print("   res_t0_mean values  FAIL: " + " ".join(f"{e['res_t0_mean']:.2f}" for e in sorted(fail, key=lambda e: e['res_t0_mean'])))
    print("                       PASS: " + " ".join(f"{e['res_t0_mean']:.2f}" for e in sorted(pas, key=lambda e: e['res_t0_mean'])))
    X = np.array([e["res_t0_mean"] for e in ep_b0])
    Y = np.array([not e["pass"] for e in ep_b0], float)
    loo = []
    for i in range(len(X)):
        m_ = np.ones(len(X), bool)
        m_[i] = False
        mu, sd = X[m_].mean(), X[m_].std()
        w, c_ = 0.0, 0.0
        for _ in range(3000):                       # plain gradient descent with a small L2 (separation guard)
            z = (X[m_] - mu) / sd
            pr = 1 / (1 + np.exp(-(w * z + c_)))
            w -= 0.1 * (((pr - Y[m_]) * z).mean() + 0.01 * w)
            c_ -= 0.1 * (pr - Y[m_]).mean()
        loo.append(1 / (1 + np.exp(-(w * (X[i] - mu) / sd + c_))))
    loo = np.array(loo)
    print(f"   leave-one-out logistic on res_t0_mean: AUC {auc(loo[Y == 1], loo[Y == 0]):.2f}")
    print("per-face |misalignment draw| (deg): fail median / pass median / AUC / Spearman with res_t0_mean (B0 episodes)")
    for f_ in "UDFBLR":
        a = [abs(b0[e["seed"]]["episode_spec"]["overrides"]["misalign_override"][f_]) for e in fail]
        b = [abs(b0[e["seed"]]["episode_spec"]["overrides"]["misalign_override"][f_]) for e in pas]
        allv = [abs(b0[e["seed"]]["episode_spec"]["overrides"]["misalign_override"][f_]) for e in ep_b0]
        print(f"   {f_}: {np.median(a):.2f} / {np.median(b):.2f} / AUC {auc(a, b):.2f} / rho "
              f"{stats.spearmanr(allv, [e['res_t0_mean'] for e in ep_b0])[0]:+.2f}")
    for lab_, faces in (("|R|+|L| (pad faces)", "RL"), ("|F|+|B|", "FB"), ("|U|+|D|", "UD")):
        a = [sum(abs(b0[e["seed"]]["episode_spec"]["overrides"]["misalign_override"][f_]) for f_ in faces) for e in fail]
        b = [sum(abs(b0[e["seed"]]["episode_spec"]["overrides"]["misalign_override"][f_]) for f_ in faces) for e in pas]
        print(f"   {lab_:20s}: fail median {np.median(a):.2f} pass median {np.median(b):.2f} AUC {auc(a, b):.2f} MW p {mw_p(a, b):.3f}")
    print("move 1 type: fail / pass counts:", {t: (sum(e['move1'] == t for e in fail), sum(e['move1'] == t for e in pas))
                                              for t in TYPES})

    hr("Q2b. B0 move-level predictors of core_rot > 2 deg (99 moves; 16 over the limit)")
    over = [r for r in pm_b0 if r["core_rot_deg"] > LIMIT]
    under = [r for r in pm_b0 if r["core_rot_deg"] <= LIMIT]
    for key in PM_KEYS[1:] + ("causal_gap_ms",):
        a = [abs(r[key]) for r in over if r[key] is not None]
        b = [abs(r[key]) for r in under if r[key] is not None]
        x = np.array([r["core_rot_deg"] for r in pm_b0 if r[key] is not None])
        v = np.array([abs(r[key]) for r in pm_b0 if r[key] is not None])
        print(f"|{key:28s}| >2: median {np.median(a):8.3f}  <=2: median {np.median(b):8.3f}  AUC {auc(a, b):.2f}  "
              f"MW p {mw_p(a, b):.3f}  Spearman with core_rot {stats.spearmanr(x, v)[0]:+.2f}")
    print("\nB0 core_rot > 2 by move type and position:")
    for t in TYPES:
        n = sum(r["move"] == t for r in pm_b0)
        k = sum(r["move"] == t for r in over)
        lo, hi = wilson(k, n)
        print(f"  {t:3s}: {k}/{n} = {k / n:.0%} [{lo:.0%}, {hi:.0%}]")
    for i in (1, 2, 3):
        n = sum(r["move_idx"] == i for r in pm_b0)
        k = sum(r["move_idx"] == i for r in over)
        lo, hi = wilson(k, n)
        print(f"  move {i}: {k}/{n} = {k / n:.0%} [{lo:.0%}, {hi:.0%}]")
    print("  after a previous move in the same / opposite / no direction (U2 counted as U's direction):")
    for lab, cond in (("first move", lambda r: r["prev_move"] == ""),
                      ("same dir", lambda r: r["prev_move"] and SIGN[r["prev_move"]] == SIGN[r["move"]]),
                      ("opposite", lambda r: r["prev_move"] and SIGN[r["prev_move"]] != SIGN[r["move"]])):
        n = sum(1 for r in pm_b0 if cond(r))
        k = sum(1 for r in over if cond(r))
        x = [r["core_rot_deg"] for r in pm_b0 if cond(r)]
        print(f"    {lab:10s}: {k}/{n}  median core_rot {np.median(x):.2f}")
    print("\nWithin an episode: Spearman between per-move core rotations (B0):")
    m = np.array([[e["rot1"], e["rot2"], e["rot3"]] for e in ep_b0])
    print(f"  rot1~rot2 {stats.spearmanr(m[:, 0], m[:, 1])[0]:+.2f}  rot1~rot3 {stats.spearmanr(m[:, 0], m[:, 2])[0]:+.2f}  "
          f"rot2~rot3 {stats.spearmanr(m[:, 1], m[:, 2])[0]:+.2f}")
    print("  B0 episode max per-move rot vs predictors (Spearman):")
    mx = np.array([e["max_rot"] for e in ep_b0])
    for key in ("mis_bound_deg", "max_abs_all", "res_t0_max", "res_t0_mean", "t0_offset_mm", "abs_U", "n_U2"):
        v = np.array([e[key] for e in ep_b0], float)
        print(f"    {key:15s} rho {stats.spearmanr(mx, v)[0]:+.2f}  p {stats.spearmanr(mx, v)[1]:.3f}")
    print("  B0 move-1 core rotation vs predictors (Spearman, n=33):")
    r1 = np.array([e["rot1"] for e in ep_b0])
    for key in ("mis_bound_deg", "max_abs_all", "res_t0_max", "res_t0_mean", "t0_offset_mm", "abs_U", "abs_D",
                "max_abs_side"):
        v = np.array([e[key] for e in ep_b0], float)
        rho, p = stats.spearmanr(r1, v)
        print(f"    {key:15s} rho {rho:+.2f}  p {p:.3f}")

    hr("Q2c. Dose-response with misalignment across sources (episode fails core rotation)")
    for lo_, hi_ in ((3, 4), (4, 5), (5, 6)):
        sub = [e for e in ep_b0 if lo_ <= e["mis_bound_deg"] < hi_]
        print(f"G3 B0 m in [{lo_},{hi_}): {sum(not e['pass'] for e in sub)}/{len(sub)} fail; median max per-move rot "
              f"{np.median([e['max_rot'] for e in sub]):.2f}")
    for b in sorted({e["bound"] for e in ep_d24}):
        sub = [e for e in ep_d24 if e["bound"] == b]
        rot_fail = [e for e in sub if "ok_core_rot" in e["fail_reasons"] or "total core rotation" in e["fail_reasons"]]
        mx_ = [max(r["core_rot_deg"] for r in pm_d24 if r["seed"] == e["trial"]) for e in sub]
        print(f"D24 +-{b:.1f}: core-rotation fail {len(rot_fail)}/{len(sub)}; median max per-move rot {np.median(mx_):.2f}"
              f"  (max {max(mx_):.2f})")
    print(f"G2 scored (+-1): max per-move {max(r['core_rot_deg'] for r in pm_g2):.3f}, "
          f"median {np.median([r['core_rot_deg'] for r in pm_g2]):.3f} over {len(pm_g2)} moves")

    hr("Q2d. Pilot-2 training pre-fill (B0 + tanh(N(0,0.05^2)) residual; training seeds; per-move termination)")
    tr = list(csv.DictReader(open(P2_TRAIN)))
    pre = [r for r in tr if r["phase"] == "prefill" and not r["void"]]
    print(f"pre-fill episodes {len(pre)}; columns: {list(tr[0].keys())}")
    if pre:
        fails = [r for r in pre if r["early_terminal"] == "move_fail" or r["g2_pass"] == "False"]
        print(f"  pass {sum(r['g2_pass'] == 'True' for r in pre)}, move_fail early end "
              f"{sum(r['early_terminal'] == 'move_fail' for r in pre)}, failed at the natural end "
              f"{sum(r['g2_pass'] == 'False' and r['early_terminal'] != 'move_fail' for r in pre)}, "
              f"g2_pass values {sorted(set(r['g2_pass'] for r in pre))}")
        pos = defaultdict(int)
        for r in pre:
            if r["early_terminal"] != "move_fail":
                continue
            moves, nd, k, acc = r["moves"].split(), int(r["decisions"]), 0, 0
            for i, m_ in enumerate(moves):
                acc += 85 if m_ == "U2" else 65
                if nd <= acc:
                    k = i
                    break
            pos[(k + 1, moves[k])] += 1
        print("  failing move (position, type) inferred from the decision count:", dict(sorted(pos.items())))
        for lo_, hi_ in ((3, 4), (4, 5), (5, 6)):
            sub = [r for r in pre if lo_ <= float(r["mis_bound_deg"]) < hi_]
            print(f"  m in [{lo_},{hi_}): fail {sum(r['g2_pass'] != 'True' for r in sub)}/{len(sub)}")

    # =========================== Q3 ===========================
    hr("Q3. G2 scored (128/128) vs G3 3-move episodes (B0 fails 9/33): what differs")
    print("format: G2 seq trials 1 or 5 or 10 moves, misalignment U(-1,1) deg per face, cube offset U(-1,1) mm;"
          " G3 3 moves, misalignment U(-m,m), m~U(3,6), same offset draw; same per-move 2 deg and total 2 deg checks.")
    print(f"G2 scored max |misalignment| per trial: max {max(e['max_abs_all'] for e in ep_g2):.2f} deg; "
          f"G3 B0 scored: median {np.median([e['max_abs_all'] for e in ep_b0]):.2f}, min {min(e['max_abs_all'] for e in ep_b0):.2f}")
    print(f"G2 scored: moves {len(pm_g2)}, per-move rot max {max(r['core_rot_deg'] for r in pm_g2):.3f}; "
          f"G3 B0: moves {len(pm_b0)}, per-move rot median {np.median([r['core_rot_deg'] for r in pm_b0]):.2f}")
    print("Per-move judgement only (drop the trial total): B0 episodes that would pass:",
          sum(all(pm["ok_all"] and pm.get("jam_stop") is None and pm["core_slip_mm"] <= 1.0 for pm in r["g2_per_move"])
              and r["info"]["final_matches_oracle"] for r in b0.values()), "/", len(b0))
    only_rot = [e for e in ep_b0 if all("ok_core_rot" in fr or "total core rotation" in fr
                                         for fr in e["fail_reasons"].split("; ") if fr)]
    print(f"Episodes whose only failures are core-rotation reasons: {len(only_rot)}/33 (so every B0 failure is core rotation)")
    print("Total only (drop the per-move 2 deg check, keep the trial total):",
          sum(e["core_rot_total_deg"] <= LIMIT for e in ep_b0), "/ 33 pass")
    print(f"G2 scored t0 offset: median {np.median([e['t0_offset_mm'] for e in ep_g2]):.2f} max "
          f"{max(e['t0_offset_mm'] for e in ep_g2):.2f} mm; G3 B0: median "
          f"{np.median([e['t0_offset_mm'] for e in ep_b0]):.2f} max {max(e['t0_offset_mm'] for e in ep_b0):.2f} mm")
    g2r = [e["res_t0_mean"] for e in ep_g2]
    print(f"G2 scored res_t0_mean: median {np.median(g2r):.3f} max {max(g2r):.3f} deg; G3 B0 pass median "
          f"{np.median([e['res_t0_mean'] for e in pas]):.3f}, fail median {np.median([e['res_t0_mean'] for e in fail]):.3f}, "
          f"G3 min {min(e['res_t0_mean'] for e in ep_b0):.3f}")
    d24r = sorted((e["bound"], e["res_t0_mean"], e["core_rot_total_deg"], e["pass"]) for e in ep_d24)
    print("D24 per trial (bound/res_t0_mean/total rot/pass): " +
          "; ".join(f"{b_:.1f}/{r_:.2f}/{t_:.2f}/{'P' if p_ else 'F'}" for b_, r_, t_, p_ in d24r))
    allm = [(e["res_t0_mean"], max(r["core_rot_deg"] for r in pm_d24 if r["seed"] == e["trial"])) for e in ep_d24]
    allm += [(e["res_t0_mean"], e["max_rot"]) for e in ep_b0]
    allm += [(e["res_t0_mean"], e["max_rot"]) for e in ep_g2]
    rho = stats.spearmanr([a for a, _ in allm], [b for _, b in allm])
    print(f"Pooled B0 (G2 scored + D24 + G3 B0, n={len(allm)}): Spearman(res_t0_mean, max per-move core rotation) "
          f"{rho[0]:+.2f}, p {rho[1]:.1e}")
    pooled_rows = []
    for lo_, hi_ in ((0, 0.2), (0.2, 0.25), (0.25, 0.3), (0.3, 0.35), (0.35, 0.4), (0.4, 1.0)):
        sub = [b for a, b in allm if lo_ <= a < hi_]
        if sub:
            print(f"   res_t0_mean in [{lo_:.2f},{hi_:.2f}): n={len(sub):3d}, max per-move > 2 deg: {sum(v > 2 for v in sub)}, "
                  f"median max per-move {np.median(sub):.2f}")
            pooled_rows.append({"res_t0_mean_lo": lo_, "res_t0_mean_hi": hi_, "n": len(sub),
                                "n_move_over_2deg": sum(v > 2 for v in sub), "median_max_per_move": float(np.median(sub))})
    write_csv("pooled_res_t0_bins.csv", pooled_rows)
    for thr in (2.0, 2.5, 3.0, 3.5):
        n = sum(all(pm["core_rot_deg"] <= thr for pm in r["g2_per_move"]) and r["g2_trial"]["core_rot_total_deg"] <= thr
                for r in b0.values())
        print(f"  if both core-rotation limits were {thr:.1f} deg: B0 would pass {n}/33 (all other checks pass in every B0 episode)")
    print("Per-move judged with the threshold scaled to the start misalignment is not something the records can settle;"
          " see report.")

    # =========================== Q4 ===========================
    hr("Q4a. Pilot-2 actions: magnitude per phase and dimension (deterministic policy; 33 scored episodes)")
    dims = ("dp_x", "dp_y", "dp_z", "tilt_1", "tilt_2", "roll")
    act_rows = []
    per = defaultdict(list)
    for s, r in sorted(p2.items()):
        moves = r["episode_spec"]["moves"].split()
        A = np.asarray(r["actions"], float)
        for k, (a, b) in enumerate(move_slices(moves, len(A))):
            n = b - a
            for j in range(n):
                ph = phase_of(j, 85 if moves[k] == "U2" else 65)
                per[(ph, moves[k])].append(A[a + j])
                per[(ph, "all")].append(A[a + j])
    for ph in ("P3", "P4", "P5", "P6"):
        for t in TYPES + ("all",):
            X = np.array(per[(ph, t)])
            if not len(X):
                continue
            row = {"phase": ph, "move": t, "n": len(X)}
            for i, dn in enumerate(dims):
                row[f"{dn}_mean"] = float(X[:, i].mean())
                row[f"{dn}_absmean"] = float(np.abs(X[:, i]).mean())
                row[f"{dn}_sat"] = float((np.abs(X[:, i]) > 0.95).mean())
            act_rows.append(row)
            if t == "all" or ph == "P5":
                print(f"{ph} {t:3s} n={len(X):5d}  mean " + " ".join(f"{X[:, i].mean():+.2f}" for i in range(6)) +
                      "  |a| " + " ".join(f"{np.abs(X[:, i]).mean():.2f}" for i in range(6)) +
                      "  sat>0.95 " + " ".join(f"{(np.abs(X[:, i]) > 0.95).mean():.2f}" for i in range(6)))
    write_csv("p2_actions_by_phase.csv", act_rows)
    allA = np.concatenate([np.asarray(r["actions"], float) for r in p2.values()])
    print(f"all decisions n={len(allA)}: |a|_2 median {np.median(np.linalg.norm(allA, axis=1)):.2f} "
          f"(max possible {math.sqrt(6):.2f}); share of components with |a|>0.95: {(np.abs(allA) > 0.95).mean():.2f}; "
          f"|a|<0.05: {(np.abs(allA) < 0.05).mean():.2f}")
    print("physical scale at the mean action: dp (mm) = 3*a, tilt (deg) = 2*a, roll (deg) = 1.5*a")
    wstd = np.array([np.asarray(r["actions"], float).std(axis=0) for r in p2.values()])
    print("within-episode std over decisions (median over episodes):", " ".join(f"{v:.2f}" for v in np.median(wstd, axis=0)))
    d1 = np.concatenate([np.abs(np.diff(np.asarray(r["actions"], float), axis=0)) for r in p2.values()])
    print("median |a_t - a_(t-1)| per dimension:", " ".join(f"{v:.3f}" for v in np.median(d1, axis=0)))
    print("per-episode mean action (std across episodes of the episode mean):",
          " ".join(f"{np.std([np.asarray(r['actions'], float)[:, i].mean() for r in p2.values()]):.3f}" for i in range(6)))

    hr("Q4b. Paired per-move core rotation, B0 vs pilot 2 (same seeds, same moves)")
    pair_rows = []
    for s in sorted(b0):
        e0, e2 = b0[s], p2[s]
        for k, (a, b) in enumerate(zip(e0["g2_per_move"], e2["g2_per_move"])):
            pair_rows.append({"seed": s, "move_idx": k + 1, "move": a["move"], "b0_pass": e0["info"]["g2_pass"],
                              "p2_pass": e2["info"]["g2_pass"], "b0_rot": a["core_rot_deg"], "p2_rot": b["core_rot_deg"],
                              "diff": b["core_rot_deg"] - a["core_rot_deg"], "b0_slip": a["core_slip_mm"],
                              "p2_slip": b["core_slip_mm"], "b0_drift": a["nontarget_drift_deg"],
                              "p2_drift": b["nontarget_drift_deg"], "b0_ft": a["ft_tau_z_max_Nm"],
                              "p2_ft": b["ft_tau_z_max_Nm"], "b0_turn_err": a["turn_error_deg"],
                              "p2_turn_err": b["turn_error_deg"], "b0_pen_pad": a["pen_pad_mm"], "p2_pen_pad": b["pen_pad_mm"]})
    write_csv("paired_moves_b0_p2.csv", pair_rows)
    groups = {"both pass": lambda x: x["b0_pass"] and x["p2_pass"], "both fail": lambda x: not x["b0_pass"] and not x["p2_pass"],
              "broken (B0 pass, P2 fail)": lambda x: x["b0_pass"] and not x["p2_pass"],
              "fixed": lambda x: not x["b0_pass"] and x["p2_pass"]}
    for g, cond in groups.items():
        sub = [x for x in pair_rows if cond(x)]
        if not sub:
            print(f"{g}: none")
            continue
        d = np.array([x["diff"] for x in sub])
        wil = stats.wilcoxon(d).pvalue if len(d) > 5 and np.any(d != 0) else float("nan")
        print(f"{g:26s} moves {len(sub):2d}: P2-B0 median {np.median(d):+.3f} deg, mean {d.mean():+.3f}, "
              f"P2 higher in {int((d > 0).sum())}/{len(d)}, Wilcoxon p {wil:.3f}; "
              f"B0 >2: {sum(x['b0_rot'] > 2 for x in sub)}, P2 >2: {sum(x['p2_rot'] > 2 for x in sub)}")
    for t in TYPES:
        d = np.array([x["diff"] for x in pair_rows if x["move"] == t])
        print(f"  by type {t:3s}: n {len(d)}, P2-B0 median {np.median(d):+.3f}, mean {d.mean():+.3f}, P2 higher {int((d > 0).sum())}/{len(d)}")
    for i in (1, 2, 3):
        d = np.array([x["diff"] for x in pair_rows if x["move_idx"] == i])
        print(f"  by position {i}: n {len(d)}, P2-B0 median {np.median(d):+.3f}, mean {d.mean():+.3f}")
    print("\nboth-fail seeds, per move (B0 -> P2):")
    for s in sorted(b0):
        if not b0[s]["info"]["g2_pass"] and not p2[s]["info"]["g2_pass"]:
            sub = [x for x in pair_rows if x["seed"] == s]
            print(f"  {s} {b0[s]['episode_spec']['moves']:10s} " + "  ".join(
                f"{x['move']}: {x['b0_rot']:.2f}->{x['p2_rot']:.2f}" for x in sub) +
                f"  total {b0[s]['g2_trial']['core_rot_total_deg']:.2f}->{p2[s]['g2_trial']['core_rot_total_deg']:.2f}")
    sp = stats.spearmanr([x["b0_rot"] for x in pair_rows], [x["p2_rot"] for x in pair_rows])
    print(f"Spearman B0 vs P2 per-move core rotation over all {len(pair_rows)} paired moves: {sp[0]:.2f}")

    hr("Q4c. Broken seeds (B0 pass, P2 fail)")
    for s in sorted(b0):
        if b0[s]["info"]["g2_pass"] and not p2[s]["info"]["g2_pass"]:
            print(f"seed {s} {b0[s]['episode_spec']['moves']} m={b0[s]['episode_spec']['mis_bound_deg']:.2f}; P2 reasons: "
                  f"{p2[s]['info']['fail_reasons']}")
            for a, b in zip(b0[s]["g2_per_move"], p2[s]["g2_per_move"]):
                print(f"   {a['move']:3s} core_rot {a['core_rot_deg']:.2f}->{b['core_rot_deg']:.2f}  slip "
                      f"{a['core_slip_mm']:.2f}->{b['core_slip_mm']:.2f}  drift {a['nontarget_drift_deg']:.2f}->"
                      f"{b['nontarget_drift_deg']:.2f}  ft {a['ft_tau_z_max_Nm']:.2f}->{b['ft_tau_z_max_Nm']:.2f}  "
                      f"pen_pad {a['pen_pad_mm']:.2f}->{b['pen_pad_mm']:.2f}  turn_err {a['turn_error_deg']:+.2f}->"
                      f"{b['turn_error_deg']:+.2f}  trackB {a['armB_track_err_mm']:.2f}->{b['armB_track_err_mm']:.2f}")
            A = np.asarray(p2[s]["actions"], float)
            moves = p2[s]["episode_spec"]["moves"].split()
            for k, (a, b) in enumerate(move_slices(moves, len(A))):
                n = b - a
                seg = A[a:b]
                print(f"   P2 actions move {k + 1} {moves[k]}: P3/P4 mean " +
                      " ".join(f"{v:+.2f}" for v in seg[:39].mean(0)) + " | P5 mean " +
                      " ".join(f"{v:+.2f}" for v in seg[39:n - 6].mean(0)))
    # compare action stats of broken seeds vs other seeds
    br = [s for s in b0 if b0[s]["info"]["g2_pass"] and not p2[s]["info"]["g2_pass"]]
    oth = [s for s in b0 if s not in br]

    def ep_mean(s, ph):
        A = np.asarray(p2[s]["actions"], float)
        moves = p2[s]["episode_spec"]["moves"].split()
        rows = []
        for k, (a, b) in enumerate(move_slices(moves, len(A))):
            n = 85 if moves[k] == "U2" else 65
            rows += [A[a + j] for j in range(b - a) if phase_of(j, n) == ph]
        return np.mean(rows, axis=0)
    print("broken seeds vs the other 31 seeds, mean action per phase (dp_x dp_y dp_z tilt_1 tilt_2 roll):")
    for ph in ("P3", "P5"):
        mb = np.array([ep_mean(s, ph) for s in br])
        mo = np.array([ep_mean(s, ph) for s in oth])
        print(f"   {ph}: broken mean " + " ".join(f"{v:+.2f}" for v in mb.mean(0)) + " | other seeds mean " +
              " ".join(f"{v:+.2f}" for v in mo.mean(0)) + " | other min..max dp_z " +
              f"{mo[:, 2].min():+.2f}..{mo[:, 2].max():+.2f}")

    hr("Q4d. Residual noise around B0 (X2; pass/fail only; fail reasons)")
    for sg, d in X2_DIRS.items():
        eps = scored(load_g3(d))
        reasons = defaultdict(int)
        for r in eps.values():
            for fr in r["info"]["fail_reasons"]:
                reasons[fr.split(":")[-1].strip().split(" ")[0] if ":" in fr else fr.split(" ")[0]] += 1
        print(f"sigma 0.{sg[1:]}: pass {sum(r['info']['g2_pass'] for r in eps.values())}/{len(eps)}; reasons {dict(reasons)}")

    # =========================== Q5 ===========================
    hr("Q5. Plausibility: core rotation vs move duration, time held and grip/turn loads")
    for arm, pms in (("B0", pm_b0), ("G2scored", pm_g2), ("D24", pm_d24)):
        for t in TYPES:
            x = [r["core_rot_deg"] for r in pms if r["move"] == t]
            print(f"{arm:8s} {t:3s}: median {np.median(x):.2f}  mean {np.mean(x):.2f}  (roll {2 if t == 'U2' else 1} s, "
                  f"move {7.5 if t == 'U2' else 6.5:.1f} s nominal?)")
    print("U2 / U-U' ratio of mean per-move rotation: B0 "
          f"{np.mean([r['core_rot_deg'] for r in pm_b0 if r['move'] == 'U2']) / np.mean([r['core_rot_deg'] for r in pm_b0 if r['move'] != 'U2']):.2f}, "
          f"G2 {np.mean([r['core_rot_deg'] for r in pm_g2 if r['move'] == 'U2']) / np.mean([r['core_rot_deg'] for r in pm_g2 if r['move'] != 'U2']):.2f}")
    print("Episode length effect (B0): per-move rotation by position (time since t0 grows with position):",
          " ".join(f"m{i}: {np.median([r['core_rot_deg'] for r in pm_b0 if r['move_idx'] == i]):.2f}" for i in (1, 2, 3)))
    print("G2 10-move sequences: per-move rotation by position:",
          " ".join(f"m{i}: {np.median([r['core_rot_deg'] for r in pm_g2 if r['move_idx'] == i and len(r['moves'].split()) == 10]):.2f}"
                   for i in range(1, 11)))
    for key in ("max_roll_torque_Nm", "ft_tau_z_max_Nm", "max_tool_torque_on_layer_Nm", "drive_impulse_Nms",
                "j7_lag_max_deg", "pen_pad_mm"):
        x = np.array([r["core_rot_deg"] for r in pm_b0])
        v = np.array([r[key] for r in pm_b0])
        for t in TYPES:
            msk = np.array([r["move"] == t for r in pm_b0])
            rho = stats.spearmanr(x[msk], v[msk])[0]
            print(f"   B0 {t:3s} Spearman(core_rot, {key}) {rho:+.2f}", end="")
        print()

    # ---- CSV + SVG outputs ----------------------------------------------------------------------------------------
    write_csv("per_move_all.csv", pm_b0 + pm_p2 + pm_g2 + pm_d24)
    write_csv("episodes_b0_p2.csv", ep_b0 + ep_p2)
    groups = []
    for t in TYPES:
        groups.append((f"G2 scored|{t}", [(r["core_rot_deg"], COL["G2"]) for r in pm_g2 if r["move"] == t]))
    for i in (1, 2, 3):
        for t in TYPES:
            pts = [(r["core_rot_deg"], COL["pass"] if r["ep_pass"] else COL["fail"]) for r in pm_b0
                   if r["move_idx"] == i and r["move"] == t]
            groups.append((f"B0 m{i}|{t}", pts))
    svg_strip(HERE / "core_rot_per_move.svg", groups,
              "Per-move core rotation: G2 scored vs G3 B0 (by move position and type)", 4.0,
              [("G2 scored move", COL["G2"]), ("G3 B0, episode passed", COL["pass"]), ("G3 B0, episode failed", COL["fail"])])
    svg_scatter(HERE / "paired_b0_vs_p2.svg",
                [(x["b0_rot"], x["p2_rot"], COL["fail"] if not x["b0_pass"] else (COL["P2"] if x["p2_pass"] else COL["broken"]))
                 for x in pair_rows], "Per-move core rotation, B0 vs pilot 2 (99 paired moves)", "B0 (deg)",
                "pilot 2 (deg)", 4.0, [("both pass", COL["P2"]), ("both fail", COL["fail"]), ("broken", COL["broken"])])
    print("\nwrote:", ", ".join(sorted(p.name for p in HERE.glob("*.csv"))), "and 2 SVG files")


if __name__ == "__main__":
    main()
