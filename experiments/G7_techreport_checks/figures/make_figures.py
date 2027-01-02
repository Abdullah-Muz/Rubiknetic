"""Two figures for sections 4.4.13 and 4.4.14 of docs/G7_TECH_REPORT_DRAFT.md, from committed records only.

Standard library only; no simulation, no renderer. Usage (repository root): python3 -I experiments/G7_techreport_checks/figures/make_figures.py REPO [OUT_DIR]
  turns_against_limits.svg   every turn of the four practice rounds: twist and drift against their limits
                             source: experiments/E9_scored_g4/pilot_{d10,r2,r3,r4}/run/results/*/s*.json (core_rot_deg, nontarget_drift_deg);
                             limits: experiments/E9_scored_g4/criteria.py
  d45_stop_times.svg         when the robot stopped after each deliberate drop
                             source: experiments/D45_drop_injection/results_stage0/score_options.json
The same input gives the same file, byte for byte.
"""
import glob
import json
import os
import re
import sys

REPO = os.path.abspath(sys.argv[1])
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(__file__))
INK, SOFT, GRID, SURF = "#191919", "#666666", "#e7e7e7", "#ffffff"
ONE, TWO = "#2a78d6", "#eb6834"                                     # one-layer grip, two-layer grip (colour pair checked for colour blindness)
FONT = "font-family=\"system-ui, 'Segoe UI', Arial, sans-serif\""


def text(x, y, s, size=12, fill=INK, anchor="start", weight="normal"):
    s = s.replace("&", "&amp;").replace("<", "&lt;")
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'


def mark(x, y, two):
    if two:
        return f'<path d="M{x:.1f} {y - 5:.1f}L{x + 5:.1f} {y:.1f}L{x:.1f} {y + 5:.1f}L{x - 5:.1f} {y:.1f}Z" fill="{TWO}" stroke="{SURF}" stroke-width="1"/>'
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{ONE}" stroke="{SURF}" stroke-width="1"/>'


def line(x1, y1, x2, y2, color=GRID, width=1, dash=""):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>"


def page(name, w, h, title, desc, body):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d" {FONT}>\n'
           f'<title id="t">{title}</title>\n<desc id="d">{desc}</desc>\n<rect width="{w}" height="{h}" fill="{SURF}"/>\n' + "\n".join(body) + "\n</svg>\n")
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)


def swarm(values, scale, gap=8.4, step=3.5, most=11):
    """Places marks that would overlap on rows above and below the middle; the x position is never moved."""
    placed, out = [], []
    for v, two in sorted(values):
        x = scale(v)
        for k in range(2 * most + 1):
            dy = ((k + 1) // 2) * (1 if k % 2 else -1) * step
            if all((x - a) ** 2 + (dy - b) ** 2 >= gap ** 2 for a, b in placed) or k == 2 * most:
                break
        placed.append((x, dy))
        out.append((x, dy, v, two))
    return out


def legend(x, y):
    return [mark(x, y, False), text(x + 10, y + 4, "one-layer grip", 12, SOFT), mark(x + 112, y, True), text(x + 122, y + 4, "two-layer grip", 12, SOFT)]


# ------------------------------------------------------------------ figure 1
with open(f"{REPO}/experiments/E9_scored_g4/criteria.py", encoding="utf-8") as f:
    crit = f.read()
LIM = {k: float(re.search(rf"^{k} = ([\d.]+)", crit, re.M)[1]) for k in ("CORE_ROT_MOVE_MAX_DEG", "NONTARGET_DRIFT_MAX_DEG")}
ROUNDS = (("pilot_d10", "D10", "Round 1 (D10)", "failed, 2 of 6"), ("pilot_r2", "PR2", "Round 2 (PR2)", "failed, 7 of 10"), ("pilot_r3", "PR3", "Round 3 (PR3)", "10 of 10, by exception"),
          ("pilot_r4", "PR4", "Round 4 (PR4)", "10 of 10, with aiming"))
data = {}
for folder, label, _, _ in ROUNDS:
    for path in sorted(glob.glob(f"{REPO}/experiments/E9_scored_g4/{folder}/run/results/{label}/s*.json")):
        with open(path, encoding="utf-8") as f:
            r = json.load(f)
        for v in r["turn_logs"].values():
            data.setdefault(label, []).append((v["move"]["core_rot_deg"], v["move"]["nontarget_drift_deg"], r["hold"] != "c1"))
W, H, TOP, ROW = 900, 520, 104, 86
body = [text(20, 28, "In round 4 the drift came closer to its limit than the twist", 17, INK, weight="600"),
        text(20, 48, "Every turn of the four practice rounds. A turn beyond the dashed line fails its tour.", 13, SOFT), *legend(24, 68)]
for which, (x0, width, top, ticks, limit, name) in enumerate(((180, 330, 2.4, (0, 0.5, 1, 1.5, 2), LIM["CORE_ROT_MOVE_MAX_DEG"], "Twist of the cube in arm A's hand, degrees"),
                                                             (550, 330, 1.5, (0, 0.25, 0.5, 0.75, 1), LIM["NONTARGET_DRIFT_MAX_DEG"], "Drift of the layers that should stay still, degrees"))):
    def sx(v, x0=x0, width=width, top=top):
        return x0 + width * v / top
    bottom = TOP + ROW * 4
    for t in ticks:
        body += [line(sx(t), TOP, sx(t), bottom), text(sx(t), bottom + 16, f"{t:g}", 12, SOFT, "middle")]
    body += [line(sx(limit), TOP - 6, sx(limit), bottom, SOFT, 1.5, "6 4"), text(sx(limit), TOP - 11, f"limit {limit:g}", 12, INK, "middle"), text(x0, bottom + 36, name, 12, SOFT)]
    for i, (_, label, long, result) in enumerate(ROUNDS):
        y = TOP + ROW * i + ROW / 2
        if which == 0:
            body += [text(20, y - 1, long, 13, INK, weight="600"), text(20, y + 15, result, 12, SOFT)]
        pts = swarm([(d[which], d[2]) for d in data[label]], sx)
        body += [mark(x, y + dy, two) for x, dy, _, two in pts]
        x, dy, v, _ = max(pts, key=lambda p: p[2])
        word = f"{v:.3f}" if which else f"{v:.2f}"
        near = x < sx(limit) < x + 44                                # the word would stand on the limit line: above the mark instead
        body.append(text(x + 4, y + dy - 9, word, 12, INK, "end") if near else text(x + 9, y + dy + 4, word, 12, INK))
body.append(text(20, H - 8, "Not in the picture: tour 887114, a development tour that today's robot fails with a twist of 2.12 degrees.", 12, SOFT))
page("turns_against_limits.svg", W, H, "Twist and drift of every turn in the four practice rounds, against their limits",
     "Largest twist: " + ", ".join(f"{k} {max(d[0] for d in v):.3f}" for k, v in data.items()) + " of 2.0 degrees. Largest drift: "
     + ", ".join(f"{k} {max(d[1] for d in v):.3f}" for k, v in data.items()) + " of 1.0 degree.", body)

# ------------------------------------------------------------------ figure 2
with open(f"{REPO}/experiments/D45_drop_injection/results_stage0/score_options.json", encoding="utf-8") as f:
    trials = [t for t in json.load(f)["trials"] if t["id"].startswith("A")]
rows = []
for t in trials:
    a = t["options"]["a"]
    check = a["decision"] != "ok"
    rows.append((t["hold"] != "c1", t["id"], "check" if check else "watch", a["after_last_contact_s" if check else "watch_after_last_contact_s"]))
rows.sort(key=lambda r: (r[0], r[1]))
W, H, TOP, ROW, X0, WIDTH, LOW, HIGH = 900, 446, 104, 27, 250, 430, -1.1, 0.3


def tx(v):
    return X0 + WIDTH * (v - LOW) / (HIGH - LOW)


bottom = TOP + ROW * len(rows)
body = [text(20, 28, "No stop came too late, but four of the ten have no time", 17, INK, weight="600"),
        text(20, 48, "Ten deliberate early releases (D45, aiming off): when the robot stopped, counted from the last touch of a fingertip.", 13, SOFT), *legend(24, 68)]
for t in (-1, -0.75, -0.5, -0.25, 0):
    body += [line(tx(t), TOP, tx(t), bottom), text(tx(t), bottom + 16, f"{t:g}".replace("-", "−"), 12, SOFT, "middle")]
body += [line(tx(0.2), TOP - 6, tx(0.2), bottom, SOFT, 1.5, "6 4"), text(tx(0.2), TOP - 11, "limit 0.2", 12, INK, "middle"), text(X0, bottom + 36, "Seconds after the last touch (left of 0: stopped before it)", 12, SOFT)]
for i, (two, name, by, late) in enumerate(rows):
    y = TOP + ROW * i + ROW / 2
    body.append(text(20, y + 4, f"{name}, {'two layers' if two else 'one layer'}, stopped by the {by}", 12, INK))
    if late is None:
        body.append(text(tx(0.3) + 12, y + 4, "no time: still touching at the end", 12, SOFT))
    else:
        body += [mark(tx(late), y, two), text(tx(0.3) + 12, y + 4, f"{late:.3f} s".replace("-", "−"), 12, INK)]
body.append(text(20, H - 8, "The drop check stopped none of the five one-layer drops; the watch after it did. Since P-295 a stop without a time counts as in time.", 12, SOFT))
page("d45_stop_times.svg", W, H, "When the robot stopped after ten deliberate drops",
     "; ".join(f"{n}: {b}, " + ("no time" if v is None else f"{v:.3f} s") for _, n, b, v in rows), body)
