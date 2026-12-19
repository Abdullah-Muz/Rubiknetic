"""D49 C13: analysis of a parallel throughput probe (c13_probe.sh) into the D48 §1.3 table (UNSCORED; PREPARED).

Inputs: OUTDIR/probe.log (HOST, LEVEL_START / LEVEL_END / LEVEL_SKIP, TOUR_START / TOUR_END, SAMPLE / HOSTSAMPLE
lines) and each tour's JSON written by seq_tour.py (``sim_time_s``, ``wall_s``; a tour with ``harness_error``, a
non-zero exit or no JSON is excluded and listed). Pure Python, no MuJoCo. Tested on synthetic logs only; the probe has
never run.

Per level c (labels: FACT = read from the log / JSON; INFERENCE = derived):
  * per-tour RTF = sim_time_s / wall_s (FACT); mean, min, max;
  * aggregate RTF = summed sim_time_s / level wall span (first TOUR_START to last TOUR_END);
  * speed-up vs c = 1 = aggregate RTF(c) / mean per-tour RTF(1) -- D48 §1.3's "aggregate throughput vs one tour
    alone"; per-tour slowdown = RTF(1) / RTF(c);
  * peak RSS per tour (max VmHWM over samples; a lower bound when the peak falls between samples), RSS slope
    (least squares over samples, MiB per wall s, then / RTF = MiB per simulated s);
  * per-minute RTF (INFERENCE): CPU share per sample interval x the tour's simulated s per CPU s (from its last CPU
    sample; assumes a constant simulated-s-per-CPU-s over the tour; identical tours make this comparable);
  * min MemAvailable and mean load during the level.
Then: nearest D48 scenario (pessimistic / middle / optimistic) by summed |difference| over the measured c's, the D48
D-1 rule (speed-up < 1.5 at c = 2 -> stay at c = 1), and machine-day projections for 30 / 100 full solves at the D48
basis of 1,930 simulated s per solve (INFERENCE; every attempt to completion, compile excluded).

Usage (WSL): python experiments/D49_g6_offline/c13_analyze.py OUTDIR [--json FILE] [--md FILE]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

D48_SCENARIOS = {"pessimistic": {2: 1.2, 4: 1.4, 8: 1.5}, "middle": {2: 1.5, 4: 2.4, 8: 2.8},
                 "optimistic": {2: 1.9, 4: 3.5, 8: 4.1}}           # D48 §1.3 table (FACT: copied)
D1_MIN_SPEEDUP_C2 = 1.5                                          # D48 D-1 "what would change it"
SOLVE_SIM_S = 1930.0                                             # D48 §1.2 full-solve simulated s (INFERENCE)


def _kv(line: str) -> tuple[str, dict]:
    parts = line.split()
    if not parts:
        return "", {}
    out = {}
    for p in parts[1:]:
        if "=" in p:
            k, v = p.split("=", 1)
            out[k] = v
    return parts[0], out


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def parse_log(text: str) -> dict:
    host, levels, notes = {}, {}, []

    def lv(c):
        return levels.setdefault(int(c), {"start_ts": None, "end_ts": None, "skip": None, "tours": {},
                                          "samples": [], "host_samples": []})

    for n, line in enumerate(text.splitlines(), 1):
        kind, kv = _kv(line)
        if not kind:
            continue
        try:
            if kind == "HOST":
                host = kv
            elif kind == "LEVEL_SKIP":
                lv(kv["c"])["skip"] = kv.get("reason")
            elif kind == "LEVEL_START":
                lv(kv["c"])["start_ts"] = _f(kv.get("ts"))
            elif kind == "LEVEL_END":
                lv(kv["c"])["end_ts"] = _f(kv.get("ts"))
            elif kind == "TOUR_START":
                lv(kv["c"])["tours"].setdefault(kv["tag"], {})["start_ts"] = _f(kv.get("ts"))
            elif kind == "TOUR_END":
                t = lv(kv["c"])["tours"].setdefault(kv["tag"], {})
                t.update({"end_ts": _f(kv.get("ts")), "rc": int(kv.get("rc", -1)), "json": kv.get("json")})
            elif kind == "SAMPLE":
                lv(kv["c"])["samples"].append({"ts": _f(kv["ts"]), "worker": kv["worker"], "pid": kv.get("pid"),
                                               "rss_kb": _f(kv.get("rss_kb")), "hwm_kb": _f(kv.get("hwm_kb")),
                                               "cpu_ticks": _f(kv.get("cpu_ticks")), "load1": _f(kv.get("load1")),
                                               "memavail_mb": _f(kv.get("memavail_mb"))})
            elif kind == "HOSTSAMPLE":
                lv(kv["c"])["host_samples"].append({"ts": _f(kv.get("ts")), "load1": _f(kv.get("load1")),
                                                    "memavail_mb": _f(kv.get("memavail_mb"))})
            elif kind not in ("DONE",):
                notes.append(f"line {n}: unknown kind {kind}")
        except (KeyError, ValueError) as e:
            notes.append(f"line {n}: unparsable ({e})")
    return {"host": host, "levels": levels, "notes": notes}


def _lsq_slope(xs, ys):
    n = len(xs)
    if n < 2:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx


def _stats(v):
    v = [x for x in v if x is not None]
    if not v:
        return None
    return {"mean": sum(v) / len(v), "min": min(v), "max": max(v), "n": len(v)}


def _median(v):
    v = sorted(x for x in v if x is not None)
    if not v:
        return None
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2


def analyse(parsed: dict, read_json=None) -> dict:
    read_json = read_json or (lambda p: json.loads(Path(p).read_text(encoding="utf-8")))
    clk = _f(parsed["host"].get("clk_tck")) or 100.0
    out_levels, excluded = {}, []
    for c in sorted(parsed["levels"]):
        L = parsed["levels"][c]
        if L["skip"]:
            out_levels[c] = {"skipped": L["skip"]}
            continue
        tours = {}
        for tag, t in sorted(L["tours"].items()):
            why = None
            rec = None
            if t.get("rc") != 0:
                why = f"exit status {t.get('rc')}"
            else:
                try:
                    rec = read_json(t["json"])
                except (OSError, ValueError, KeyError, TypeError) as e:
                    why = f"tour JSON unreadable: {e}"
            if rec is not None and (rec.get("harness_error") or not _f(rec.get("sim_time_s"))
                                    or not _f(rec.get("wall_s"))):
                why = "harness_error or sim_time_s / wall_s missing"
            if why:
                excluded.append({"c": c, "tag": tag, "why": why})
                continue
            sim, wall = float(rec["sim_time_s"]), float(rec["wall_s"])
            s = sorted((x for x in L["samples"] if x["worker"] == tag and x["ts"] is not None), key=lambda x: x["ts"])
            t0 = t.get("start_ts")
            peak = max((x["hwm_kb"] for x in s if x["hwm_kb"] is not None), default=None)
            slope = _lsq_slope([x["ts"] - (t0 or s[0]["ts"]) for x in s if x["rss_kb"] is not None],
                               [x["rss_kb"] / 1024 for x in s if x["rss_kb"] is not None]) if s else None
            rtf = sim / wall
            cpu = [(x["ts"], x["cpu_ticks"] / clk) for x in s if x["cpu_ticks"] is not None]
            minute_rtf = []
            if len(cpu) >= 2 and cpu[-1][1] > 0:
                sim_per_cpu = sim / cpu[-1][1]
                for (ta, ca), (tb, cb) in zip(cpu, cpu[1:]):
                    if tb > ta:
                        minute_rtf.append((cb - ca) / (tb - ta) * sim_per_cpu)
            tours[tag] = {"sim_s": sim, "wall_s": wall, "rtf": rtf, "n_samples": len(s),
                          "peak_hwm_mib": None if peak is None else peak / 1024,
                          "rss_slope_mib_per_wall_s": slope,
                          "rss_slope_mib_per_sim_s": None if slope is None else slope / rtf,
                          "per_minute_rtf_inferred": {"median": _median(minute_rtf),
                                                      "min": min(minute_rtf) if minute_rtf else None,
                                                      "n": len(minute_rtf)}}
        starts = [L["tours"][k].get("start_ts") for k in tours]
        ends = [L["tours"][k].get("end_ts") for k in tours]
        span = (max(ends) - min(starts)) if tours and None not in starts + ends else None
        mem = [x["memavail_mb"] for x in L["samples"] + L["host_samples"] if x["memavail_mb"] is not None]
        load = [x["load1"] for x in L["samples"] + L["host_samples"] if x["load1"] is not None]
        out_levels[c] = {"tours_started": len(L["tours"]), "tours_ok": len(tours), "tours": tours,
                         "rtf": _stats([t["rtf"] for t in tours.values()]), "span_s": span,
                         "aggregate_rtf": (sum(t["sim_s"] for t in tours.values()) / span) if span else None,
                         "peak_hwm_mib_max": max((t["peak_hwm_mib"] for t in tours.values()
                                                  if t["peak_hwm_mib"] is not None), default=None),
                         "rss_slope_mib_per_sim_s": _stats([t["rss_slope_mib_per_sim_s"] for t in tours.values()]),
                         "min_memavail_gb": min(mem) / 1024 if mem else None,
                         "mean_load1": sum(load) / len(load) if load else None,
                         "complete": len(tours) == int(c)}
    base = (out_levels.get(1) or {}).get("rtf")
    rtf1 = base["mean"] if base else None
    speed = {}
    for c, L in out_levels.items():
        if "skipped" in L or rtf1 is None or not L.get("aggregate_rtf"):
            continue
        L["speedup_vs_c1"] = L["aggregate_rtf"] / rtf1
        L["per_tour_slowdown"] = rtf1 / L["rtf"]["mean"]
        L["d48"] = {k: v.get(c) for k, v in D48_SCENARIOS.items()}
        if c > 1:
            speed[c] = L["speedup_vs_c1"]
    nearest = None
    common = {c: s for c, s in speed.items() if c in D48_SCENARIOS["middle"]}
    if common:
        dist = {k: sum(abs(common[c] - v[c]) for c in common) for k, v in D48_SCENARIOS.items()}
        nearest = {"scenario": min(dist, key=dist.get), "distances": dist, "levels": sorted(common)}
    if 2 in speed:
        rule = ("stay at c = 1 (speed-up at c = 2 below 1.5; D48 D-1)" if speed[2] < D1_MIN_SPEEDUP_C2 else
                "parallel runs worthwhile: choose c from this curve and the memory gate (user decision)")
    else:
        rule = "c = 2 not measured: D-1 rule not applicable"
    proj = {}
    if rtf1:
        for c in [1] + sorted(speed):
            sp = 1.0 if c == 1 else speed[c]
            proj[c] = {n: round(n * SOLVE_SIM_S / (rtf1 * sp) / 3600 / 24, 2) for n in (30, 100)}
    return {"label": "UNSCORED C13 probe analysis (D49); FACT = log/JSON values, INFERENCE = derived",
            "host": parsed["host"], "levels": out_levels, "excluded": excluded, "notes": parsed["notes"],
            "nearest_d48_scenario": nearest, "d1_rule": rule,
            "machine_days_full_solves_inferred": proj}


def markdown(res: dict) -> str:
    rows = ["| c | tours ok / started | per-tour RTF mean (min-max) | aggregate RTF | speed-up vs c = 1 | D48 pess / mid / "
            "opt | peak VmHWM MiB (max) | RSS slope MiB per sim s (mean) | min MemAvailable GB | mean load |",
            "|---|---|---|---|---|---|---|---|---|---|"]

    def f(x, nd=3):
        return "-" if x is None else f"{x:.{nd}f}"
    for c, L in sorted(res["levels"].items()):
        if "skipped" in L:
            rows.append(f"| {c} | skipped ({L['skipped']}) | | | | | | | | |")
            continue
        r = L["rtf"] or {}
        d = L.get("d48") or {}
        rows.append(f"| {c} | {L['tours_ok']} / {L['tours_started']} | {f(r.get('mean'), 4)} ({f(r.get('min'), 4)}-"
                    f"{f(r.get('max'), 4)}) | {f(L['aggregate_rtf'], 4)} | {f(L.get('speedup_vs_c1'), 2)}× | "
                    f"{' / '.join('-' if d.get(k) is None else f'{d[k]:g}' for k in ('pessimistic', 'middle', 'optimistic'))} | "
                    f"{f(L['peak_hwm_mib_max'], 0)} | {f((L['rss_slope_mib_per_sim_s'] or {}).get('mean'), 3)} | "
                    f"{f(L['min_memavail_gb'], 1)} | {f(L['mean_load1'], 1)} |")
    near = res["nearest_d48_scenario"]
    rows += ["", f"- Nearest D48 scenario (INFERENCE): {near['scenario'] if near else 'n/a'}",
             f"- D-1 rule: {res['d1_rule']}",
             f"- Machine-days for 30 / 100 full solves (INFERENCE, {SOLVE_SIM_S:g} simulated s each): "
             + "; ".join(f"c = {c}: {v[30]} / {v[100]} d" for c, v in res["machine_days_full_solves_inferred"].items()),
             f"- Excluded tours: {res['excluded'] or 'none'}"]
    return "\n".join(rows) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D49 C13 probe analysis")
    ap.add_argument("outdir", type=Path)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--md", type=Path)
    a = ap.parse_args(argv)
    res = analyse(parse_log((a.outdir / "probe.log").read_text(encoding="utf-8")))
    md = markdown(res)
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    if a.md:
        a.md.write_text(md, encoding="utf-8")
    print(md)
    return 0 if res["levels"] else 1


if __name__ == "__main__":
    sys.exit(main())
