"""Plot figures for docs/paper/main.tex from committed records only (no simulation, no new data).

Figures written next to this file:
  fig_g2_moves.pdf    per-move wrist torque |tau_z| (guard quantity) and turn error over the 360 moves of the 100
                      scored G2 turn trials. The scored records store per-move maxima, not per-step time series, so this
                      is the finest committed series of the scored run (see the paper's caption).
  fig_margins.pdf     worst-case quantity / pre-registered limit for G1 and G2 (the numbers of Tables I and II).
Data sources (all committed):
  experiments/E8_scored_g2/results/G2-2, G2-3, G2-4/*.json   per-move values of the scored G2 turn trials
  experiments/E8_scored_g2/verdict.json                        G2 per-move and per-trial maxima (analysis script output)
  experiments/E8_scored_g2/G2_REPORT.md                        G2 limits (table in section 4) and rounded maxima
  experiments/E7_scored_m7/G1_REPORT_M7.md                     G1 maxima and limits (section 1, "Margins")
  experiments/E7_scored_m7/RESULTS.md                          G1 drift and torque maxima (analysis script output)
The script also checks that the plotted numbers appear, as printed, in docs/paper/main.tex Tables I and II.
Needs only numpy and matplotlib (no rubiknetic import).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
E7 = REPO / "experiments" / "E7_scored_m7"
E8 = REPO / "experiments" / "E8_scored_g2"
TEX = HERE.parent / "main.tex"

# Okabe-Ito (colourblind-safe)
BLUE, ORANGE, GREEN, VERM, GREY = "#0072B2", "#E69F00", "#009E73", "#D55E00", "#7f7f7f"
COL_W = 3.5  # IEEE single column, inches

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Times", "Nimbus Roman", "Nimbus Roman No9 L", "TeX Gyre Termes",
                   "STIXGeneral", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "legend.fontsize": 7,
    "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "axes.spines.top": False, "axes.spines.right": False,
    "pdf.fonttype": 42, "ps.fonttype": 42,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})

CHECKS: list[str] = []


def check(cond: bool, msg: str) -> None:
    CHECKS.append(("OK   " if cond else "FAIL ") + msg)
    if not cond:
        raise SystemExit("check failed: " + msg)


# ------------------------------------------------------------------------------------------------ G2 per-move series
BATTERIES = [("G2-2", "U_s"), ("G2-2", "Up_s"), ("G2-3", "U2_s"), ("G2-4", "seq5_s"), ("G2-4", "rand10_s")]
BATTERY_LABEL = {"U_s": "U", "Up_s": "U\u2032", "U2_s": "U2", "seq5_s": "5-move", "rand10_s": "10-move random"}


def g2_moves():
    rows = []  # (battery prefix, trial_id, move, tau_z, turn_error)
    for exp, prefix in BATTERIES:
        files = sorted((E8 / "results" / exp).glob(prefix + "*.json"))
        check(len(files) == 20, f"{exp}/{prefix}*: 20 scored records (found {len(files)})")
        for f in files:
            r = json.loads(f.read_text())
            check(r["scored"] and not r["reported_only"] and r["pass"], f"{f.name}: scored, not reported-only, pass")
            for pm in r["per_move"]:
                rows.append((prefix, r["trial_id"], pm["move"], float(pm["ft_tau_z_max_Nm"]),
                             float(pm["turn_error_deg"])))
    return rows


def fig_g2_moves(rows, verdict):
    n = len(rows)
    check(n == verdict["moves"] == 360, f"moves in records = {n}, verdict.json = {verdict['moves']}")
    tau = np.array([r[3] for r in rows])
    err = np.array([r[4] for r in rows])
    mv = [r[2] for r in rows]
    check(abs(tau.max() - verdict["per_move_max"]["ft_tau_z_max_Nm"]) < 1e-12,
          f"max |tau_z| over records {tau.max():.6f} == verdict.json")
    check(abs(np.abs(err).max() - verdict["per_move_max"]["turn_error_deg"]) < 1e-12,
          f"max |turn error| over records {np.abs(err).max():.6f} == verdict.json")
    x = np.arange(1, n + 1)
    colours = {"U": BLUE, "U'": ORANGE, "U2": GREEN}
    markers = {"U": "o", "U'": "s", "U2": "^"}
    labels = {"U": "U", "U'": "U\u2032", "U2": "U2"}

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(COL_W, 2.75), sharex=True,
                                 gridspec_kw={"height_ratios": [1.25, 1.0], "hspace": 0.12})
    for m in ("U", "U'", "U2"):
        idx = np.array([i for i, v in enumerate(mv) if v == m])
        kw = dict(s=6, marker=markers[m], facecolor=colours[m], edgecolor="none", alpha=0.85, label=labels[m])
        a1.scatter(x[idx], tau[idx], **kw)
        a2.scatter(x[idx], err[idx], **kw)
    a1.axhline(1.0, color=VERM, lw=1.0, ls="--")
    a1.text(n + 1, 1.0, "guard stop\n1.0 N$\\cdot$m", color=VERM, fontsize=6.5, va="center", ha="left")
    a1.set_ylim(0, 1.12)
    a1.set_ylabel("max $|\\tau_z|$ per move\n(N$\\cdot$m)")
    for s in (2.0, -2.0):
        a2.axhline(s, color=VERM, lw=1.0, ls="--")
    a2.text(n + 1, 2.0, "limit\n$\\pm2^\\circ$", color=VERM, fontsize=6.5, va="center", ha="left")
    a2.set_ylim(-2.4, 2.4)
    a2.set_yticks([-2, -1, 0, 1, 2])
    a2.set_ylabel("turn error ($^\\circ$)")
    a2.set_xlabel("move index in the scored battery (360 moves, 100 trials)")
    a2.set_xlim(0, n + 1)
    # battery boundaries and labels
    edges, start = [], 0
    for _, prefix in BATTERIES:
        k = sum(1 for r in rows if r[0] == prefix)
        edges.append((start, start + k, prefix))
        start += k
    for lo, hi, prefix in edges:
        for a in (a1, a2):
            if lo > 0:
                a.axvline(lo + 0.5, color=GREY, lw=0.4, ls=":")
        a1.text((lo + hi) / 2 + 0.5, 1.07, BATTERY_LABEL[prefix], ha="center", va="bottom", fontsize=6.5, color="0.25")
    a1.legend(loc="center right", bbox_to_anchor=(1.0, 0.62), ncol=3, frameon=False, handletextpad=0.1,
              columnspacing=0.6, markerscale=1.6)
    for a in (a1, a2):
        a.tick_params(length=2.5)
    out = HERE / "fig_g2_moves.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out, tau, err


# ----------------------------------------------------------------------------------------------------- margins
def md_row(text: str, first_cell: str) -> list[str]:
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == first_cell:
            return cells
    raise SystemExit(f"row {first_cell!r} not found")


def num(s: str) -> float:
    return float(re.search(r"[-+]?\d*\.?\d+", s).group())


def g1_margins():
    rep = (E7 / "G1_REPORT_M7.md").read_text(encoding="utf-8")
    res = (E7 / "RESULTS.md").read_text(encoding="utf-8")
    spec = [  # (report row, label, tex value, tex limit, note)
        ("drift", "Drift of non-target layers", r"$0.761^\circ$ & $1.0^\circ$", ""),
        ("penetration", "Penetration", r"\SI{0.293}{mm} & \SI{0.5}{mm}", ""),
        ("turn error", "Turn error", r"$0.372^\circ$ & $2.0^\circ$", ""),
        ("0–10 s rest", "Rest rotation, 0–10 s", r"$0.0035^\circ$ & $0.5^\circ$", ""),
        ("turner torque", "Turning torque", r"\SI{0.191}{N.m} & clip \SI{1.0}{N.m}", "clip"),
    ]
    tex = TEX.read_text(encoding="utf-8")
    out = []
    for row, label, texrow, note in spec:
        c = md_row(rep, row)
        v, lim = num(c[1]), num(c[2])
        check(texrow in tex, f"G1 {row}: report {c[1]} / {c[2]} appears in main.tex Table I as '{texrow}'")
        out.append((label, v, lim, note))
    # cross-check two G1 maxima against the analysis script's own output
    check("max 0.761 (n = 1376) deg" in res, "G1 drift max 0.761 deg also in E7 RESULTS.md (analyze.py output)")
    check("max 0.191 (n = 1376) N m" in res, "G1 torque max 0.191 N m also in E7 RESULTS.md (analyze.py output)")
    return out


def g2_margins(verdict):
    rep = (E8 / "G2_REPORT.md").read_text(encoding="utf-8")
    tex = TEX.read_text(encoding="utf-8")
    pm, tm = verdict["per_move_max"], verdict["trial_max"]
    spec = [  # (label, value from verdict.json, report row, cell index of value in "a / b" cells, limit, tex row, note)
        ("Turn error", pm["turn_error_deg"], "Turn error", 0, r"$0.414^\circ$ & $2^\circ$", ""),
        ("Drift of other layers", pm["nontarget_drift_deg"], "Drift (other layers)", 0, r"$0.307^\circ$ & $1^\circ$", ""),
        ("Cubie penetration", pm["pen_cubie_mm"], "Cubie penetration", 0, r"\SI{0.144}{mm} & \SI{0.5}{mm}", ""),
        ("Wrist torque $|\\tau_z|$", pm["ft_tau_z_max_Nm"], "F/T τ_z, any move", 0,
         r"\SI{0.503}{N.m} & stop at \SI{1.0}{N.m}", "stop"),
        ("Core slip per move", pm["core_slip_mm"], "Core slip per move / total", 0,
         r"0.260 / \SI{0.656}{mm} & 1 / \SI{2}{mm}", ""),
        ("Core slip, trial total", tm["core_slip_total_mm"], "Core slip per move / total", 1,
         r"0.260 / \SI{0.656}{mm} & 1 / \SI{2}{mm}", ""),
        ("Core rotation per move", pm["core_rot_deg"], "Core rotation per move / total", 0,
         r"$1.237^\circ$ & $2^\circ$", ""),
        ("End misalignment", tm["residual_end_deg"], "End misalignment", 0, r"$1.064^\circ$ & $4^\circ$", ""),
    ]
    out = []
    for label, v, row, i, texrow, note in spec:
        c = md_row(rep, row)
        vals = [num(s) for s in c[1].split("/")]
        lims = [num(s) for s in c[2].split("/")]
        lim = lims[i] if len(lims) > 1 else lims[0]
        check(abs(round(v, 3) - vals[i]) < 1e-9,
              f"G2 {label}: verdict.json {v:.6f} rounds to report value {vals[i]}")
        check(texrow in tex, f"G2 {label}: appears in main.tex Table II as '{texrow}'")
        out.append((label, v, lim, note))
    return out


def fig_margins(g1, g2):
    fig, axes = plt.subplots(2, 1, figsize=(COL_W, 3.05), sharex=True,
                             gridspec_kw={"height_ratios": [len(g1), len(g2)], "hspace": 0.18})
    for ax, data, col, title in ((axes[0], g1, BLUE, "G1 cube model (204/204)"),
                                 (axes[1], g2, ORANGE, "G2 two-arm turn (128/128)")):
        y = np.arange(len(data))[::-1]
        frac = np.array([v / lim for _, v, lim, _ in data])
        hatch = ["////" if note else None for *_, note in data]
        for yi, fi, h in zip(y, frac, hatch):
            ax.barh(yi, fi, height=0.62, color=col if h is None else "white", edgecolor=col, lw=0.8, hatch=h)
            ax.text(fi + 0.015, yi, f"{100 * fi:.0f}%" if fi >= 0.01 else f"{100 * fi:.1f}%",
                    va="center", ha="left", fontsize=6.5)
        ax.set_yticks(y)
        ax.set_yticklabels([lab + (f" ({note})" if note else "") for lab, *_ , note in data])
        ax.axvline(1.0, color=VERM, lw=1.0, ls="--")
        ax.set_title(title, loc="left", fontsize=7.5, pad=2)
        ax.tick_params(length=2.5)
        ax.set_ylim(-0.6, len(data) - 0.4)
    axes[1].set_xlim(0, 1.08)
    axes[1].set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    axes[1].set_xticklabels(["0", "25", "50", "75", "100"])
    axes[1].set_xlabel("worst case over the scored trials, % of pre-registered limit")
    axes[0].text(1.0, len(g1) - 0.45, " limit", color=VERM, fontsize=6.5, ha="left", va="bottom")
    out = HERE / "fig_margins.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out


def main() -> None:
    verdict = json.loads((E8 / "verdict.json").read_text())
    check(verdict["status"] == "PASS" and verdict["mode"] == "scored", "E8 verdict.json: scored PASS")
    rows = g2_moves()
    p1, tau, err = fig_g2_moves(rows, verdict)
    g1, g2 = g1_margins(), g2_margins(verdict)
    p2 = fig_margins(g1, g2)
    print("\n".join(CHECKS))
    print(f"\nG2 per-move |tau_z|: median {np.median(tau):.3f}, max {tau.max():.3f} N.m over {len(tau)} moves")
    print(f"G2 per-move turn error: max |e| {np.abs(err).max():.3f} deg")
    print("\nmargins (value / limit = fraction):")
    for gate, data in (("G1", g1), ("G2", g2)):
        for lab, v, lim, note in data:
            print(f"  {gate} {lab:28s} {v:.4f} / {lim:g} = {v / lim:.3f} {note}")
    print("\nwrote", p1.name, p2.name)


if __name__ == "__main__":
    main()
