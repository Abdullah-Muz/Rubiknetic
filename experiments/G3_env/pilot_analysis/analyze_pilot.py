"""G3 SAC pilot analysis (UNSCORED; P-151): learning curve and pilot-vs-B0 paired comparison.

Reads a training run directory (read-only), optionally a pilot evaluation directory written by
`../train/eval_policy.py`, and the B0 reference results (`../b0_rate/results`, pilot seeds 50000-50039). Writes CSV
tables, hand-written SVG charts and `summary.md` / `summary.json` into --out. Standard library only (the project venv
has no matplotlib or pandas; no dependency is added). Never runs a simulation and never writes into --run or --eval.

Usage (WSL, repo root):
  ~/.venvs/rubiknetic/bin/python experiments/G3_env/pilot_analysis/analyze_pilot.py \
      --run /home/fwdev/g3pilot_sac [--eval EVALDIR] --b0 experiments/G3_env/b0_rate/results --out OUTDIR

Inputs understood:
- RUN/episodes.csv (train_sac.py / train.py columns: phase,timesteps,wall_s,env,seed,moves,mis_bound_deg,g2_pass,
  return,decisions,early_terminal,void). An incomplete trailing line (live file) is ignored.
- RUN/config.json (train_sac: top-level arguments; train.py: under "args").
- RUN/sb3_log/progress.csv (train_sac) or RUN/sb3_log/seg_*/progress.csv (train.py); empty or missing is fine.
- RUN/resume_log.jsonl (train.py only): seeds abandoned or discarded on pause/resume are not counted as voids.
- EVAL/ep_<seed>.json and B0/ep_<seed>.json (same format: info.g2_pass when scored, void_start when screened out).

Episode classification (training rows):
- pass: g2_pass == True; fail: g2_pass == False, or an early-terminal row (train mode ends an episode early only
  when G2 failure is certain, ENV_SPEC T3-T7); void (mid-episode, T8): `void` column non-empty (no G2 result).
- Void starts produce no row. Environment i takes seeds lo+i, lo+i+n, lo+i+2n, ... (n = n_envs), so a skipped seed
  in an environment's sequence is a void start, except (a) exactly one seed per environment at the pre-fill -> train
  boundary, where SB3's learn() resets every environment and abandons its current episode, and (b) seeds listed as
  abandoned/discarded in train.py's resume_log.jsonl.
"""
from __future__ import annotations

import argparse
import ast
import csv
import io
import json
import math
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
DEFAULT_B0 = REPO / "experiments" / "G3_env" / "b0_rate" / "results"
RESIDUAL_ARM = REPO / "experiments" / "G3_env" / "residual" / "residual_arm.py"
# Copy of residual_arm.SEED_BLOCKS (2026-11-28), used only if that file cannot be parsed.
FALLBACK_SEED_BLOCKS = {"dev": (29900, 29999), "pilot": (50000, 50999), "pilot_train": (200000, 209999)}
EARLY_REASONS = ("magnet_missing", "contact", "pen", "guard", "magnet_validity")   # g3_env.step, train mode
MIS_BINS = ((3.0, 4.0), (4.0, 5.0), (5.0, 6.0))
Z95 = 1.959964
SAC_KEYS = ("train/ent_coef", "train/actor_loss", "train/critic_loss", "train/ent_coef_loss")


# ------------------------------------------------------------------------------------------------------------ stats
def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    """Wilson score interval for k successes in n trials; (nan, nan) when n == 0."""
    if n <= 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def binom_cdf(k: int, n: int, p: float = 0.5) -> float:
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, k + 1))


def mcnemar_exact(b: int, c: int) -> float:
    """Exact two-sided McNemar (sign test on discordant pairs), as in the G3 pre-registration draft §4.4:
    p = min(1, 2 P(X <= min(b, c))), X ~ Binomial(b + c, 0.5); p = 1 when b + c = 0."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2.0 * binom_cdf(min(b, c), n))


def min_discordant_for_significance(alpha: float = 0.05) -> int:
    """Smallest number of discordant pairs, all in one direction, that gives exact two-sided p < alpha."""
    n = 1
    while mcnemar_exact(n, 0) >= alpha:
        n += 1
    return n


def ols_slope(xs: list[float], ys: list[float]) -> dict | None:
    """Least-squares slope with a normal-approximation 95 % interval (crude for 0/1 outcomes)."""
    n = len(xs)
    if n < 3:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 0:
        return None
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    b = sxy / sxx
    a = my - b * mx
    s2 = sum((y - a - b * x) ** 2 for x, y in zip(xs, ys)) / (n - 2)
    se = math.sqrt(s2 / sxx)
    return {"n": n, "slope": b, "se": se, "lo": b - Z95 * se, "hi": b + Z95 * se}


def mis_bin(m) -> str | None:
    if m is None or not isinstance(m, (int, float)) or math.isnan(m):
        return None
    for lo, hi in MIS_BINS:
        if lo <= m < hi or (hi == MIS_BINS[-1][1] and m == hi):
            return f"{lo:g}-{hi:g}"
    return "other"


def fmt_rate(k: int, n: int) -> str:
    if n == 0:
        return "n/a (n = 0)"
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {100 * k / n:.1f} % [{100 * lo:.1f}, {100 * hi:.1f}]"


def fnum(x, nd=3) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    return f"{x:.{nd}g}" if isinstance(x, float) else str(x)


# ------------------------------------------------------------------------------------------------------------ inputs
def load_seed_blocks() -> dict:
    """SEED_BLOCKS literal from residual_arm.py, parsed with ast (the module itself is not imported: it needs MuJoCo)."""
    try:
        tree = ast.parse(RESIDUAL_ARM.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "SEED_BLOCKS" for t in node.targets):
                return {k: tuple(v) for k, v in ast.literal_eval(node.value).items()}
    except (OSError, SyntaxError, ValueError):
        pass
    return dict(FALLBACK_SEED_BLOCKS)


def load_config(run: Path) -> dict:
    """Flattened run configuration: train_sac.py writes arguments top-level, train.py under "args"."""
    p = run / "config.json"
    if not p.exists():
        return {}
    try:
        cfg = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"_unreadable": True}
    flat = dict(cfg.get("args", {}))
    flat.update({k: v for k, v in cfg.items() if k != "args"})
    return flat


def _to_bool(s: str):
    s = (s or "").strip()
    return True if s == "True" else False if s == "False" else None


def _to_float(s: str):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def _to_int(s: str):
    try:
        return int(float(s))
    except (TypeError, ValueError):
        return None


def parse_episodes_text(text: str) -> tuple[list[dict], dict]:
    """Parse episodes.csv text. A trailing line without a newline (a row being written) is dropped."""
    notes = {"dropped_partial_last_line": False, "malformed_rows": 0}
    if text and not text.endswith("\n"):
        text = text[: text.rfind("\n") + 1] if "\n" in text else ""
        notes["dropped_partial_last_line"] = True
    rows = []
    reader = csv.DictReader(io.StringIO(text))
    for i, r in enumerate(reader):
        if None in r or any(v is None for v in r.values()):
            notes["malformed_rows"] += 1
            continue
        g2 = _to_bool(r.get("g2_pass", ""))
        early = [x for x in (r.get("early_terminal") or "").split("|") if x]
        void = (r.get("void") or "").strip()
        if void:
            outcome = "void"
        elif g2 is True:
            outcome = "pass"
        elif g2 is False or early:
            outcome = "fail"
        else:
            outcome = "void"           # neither a G2 result nor an early terminal: unscored
            void = void or "no_result"
        rows.append({"row": i, "phase": r.get("phase", ""), "timesteps": _to_int(r.get("timesteps")),
                     "wall_s": _to_float(r.get("wall_s")), "env": _to_int(r.get("env")), "seed": _to_int(r.get("seed")),
                     "moves": r.get("moves", ""), "mis_bound_deg": _to_float(r.get("mis_bound_deg")),
                     "g2_pass": g2, "return": _to_float(r.get("return")), "decisions": _to_int(r.get("decisions")),
                     "early_terminal": early, "void": void, "outcome": outcome})
    rows.sort(key=lambda r: (r["wall_s"] if r["wall_s"] is not None else float("inf"), r["row"]))
    return rows, notes


def load_resume_skips(run: Path) -> dict[tuple[int, int], str]:
    """(env, seed) -> reason, for seeds train.py abandoned or discarded (no row, not a void)."""
    out: dict[tuple[int, int], str] = {}
    p = run / "resume_log.jsonl"
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("event") == "resume":
            for d in ev.get("skipped_in_progress") or []:
                if d.get("seed") is not None:
                    out[(int(d["env"]), int(d["seed"]))] = "abandoned_on_resume"
        elif ev.get("event") in ("ppo_rollout_discarded", "discarded_rows"):
            for row in ev.get("episodes_discarded") or ev.get("rows") or []:
                try:
                    out[(int(row[3]), int(row[4]))] = ev["event"]
                except (IndexError, TypeError, ValueError):
                    pass
    return out


def load_progress(run: Path) -> tuple[list[dict], list[str]]:
    """SB3 csv logger output; train_sac: sb3_log/progress.csv, train.py: sb3_log/seg_NNN/progress.csv."""
    files = []
    if (run / "sb3_log" / "progress.csv").exists():
        files.append(run / "sb3_log" / "progress.csv")
    files += sorted((run / "sb3_log").glob("seg_*/progress.csv"))
    rows: list[dict] = []
    for f in files:
        try:
            text = f.read_text(encoding="utf-8")
        except OSError:
            continue
        if text and not text.endswith("\n"):
            text = text[: text.rfind("\n") + 1] if "\n" in text else ""
        for r in csv.DictReader(io.StringIO(text)):
            rows.append({k: _to_float(v) for k, v in r.items() if k is not None})
    return rows, [str(f) for f in files]


# ------------------------------------------------------------------------------------------------------------ voids
def infer_void_starts(rows: list[dict], n_envs: int, seed_lo: int, had_prefill: bool,
                      known_skips: dict | None = None) -> dict:
    """Seed-gap analysis per environment.

    Environment e's k-th start seed is seed_lo + e + k * n_envs. Every seed in that sequence below the environment's
    last logged seed must either have a row or be explained:
    - at the pre-fill -> train boundary, exactly one seed per environment is abandoned (learn() resets the vector
      env; G3Env.reset stops the current episode). Its position inside the gap is not identifiable, so the boundary
      gap's other seeds are counted as void starts with phase "boundary";
    - (env, seed) pairs in `known_skips` (train.py resume log) are abandoned, not void;
    - every other missing seed is a void start (screened out at reset, no transitions, no row).
    Returns {"voids": [...], "abandoned": [...], "anomalies": [...], "per_env": {...}}.
    """
    known_skips = known_skips or {}
    voids, abandoned, anomalies, per_env = [], [], [], {}
    by_env: dict[int, list[dict]] = {}
    for r in rows:
        if r["env"] is None or r["seed"] is None:
            continue
        by_env.setdefault(r["env"], []).append(r)
    for e in sorted(by_env):
        rs = by_env[e]                                     # completion order
        seeds_in_order = [r["seed"] for r in rs]
        if seeds_in_order != sorted(seeds_in_order):
            anomalies.append(f"env {e}: seeds not increasing in completion order")
        rs = sorted(rs, key=lambda r: r["seed"])
        n_void = n_aband = 0
        prev_seed = seed_lo + e - n_envs                   # virtual predecessor of the first start
        prev_phase = "prefill" if had_prefill else "train"
        for r in rs:
            s = r["seed"]
            if (s - seed_lo - e) % n_envs != 0:
                anomalies.append(f"env {e}: seed {s} not in this environment's sequence (lo={seed_lo}, n={n_envs})")
                continue
            if s <= prev_seed:
                anomalies.append(f"env {e}: seed {s} logged twice or out of order")
                continue
            gap = list(range(prev_seed + n_envs, s, n_envs))
            boundary = had_prefill and prev_phase == "prefill" and r["phase"] == "train"
            unexplained = []
            for g in gap:
                if (e, g) in known_skips:
                    abandoned.append({"env": e, "seed": g, "reason": known_skips[(e, g)]})
                    n_aband += 1
                else:
                    unexplained.append(g)
            if boundary:
                if unexplained:
                    abandoned.append({"env": e, "seed": None, "reason": "prefill_to_train_reset",
                                      "gap_seeds": unexplained})
                    n_aband += 1
                    for g in unexplained[1:]:
                        voids.append({"env": e, "seed": None, "phase": "boundary", "timesteps": r["timesteps"],
                                      "wall_s": r["wall_s"], "gap_seeds": unexplained})
                        n_void += 1
                else:
                    anomalies.append(f"env {e}: no seed skipped at the pre-fill -> train boundary (one expected)")
            else:
                for g in unexplained:
                    voids.append({"env": e, "seed": g, "phase": r["phase"], "timesteps": r["timesteps"],
                                  "wall_s": r["wall_s"]})
                    n_void += 1
            prev_seed, prev_phase = s, r["phase"]
        per_env[e] = {"rows": len(rs), "void_starts": n_void, "abandoned": n_aband, "last_seed": prev_seed}
    return {"voids": voids, "abandoned": abandoned, "anomalies": anomalies, "per_env": per_env}


# ------------------------------------------------------------------------------------------------------------ training
def summarise(rows: list[dict]) -> dict:
    scored = [r for r in rows if r["outcome"] in ("pass", "fail")]
    k = sum(r["outcome"] == "pass" for r in scored)
    lo, hi = wilson(k, len(scored))
    rets = [r["return"] for r in scored if r["return"] is not None]
    reasons = {x: sum(x in r["early_terminal"] for r in scored) for x in EARLY_REASONS}
    other = sorted({x for r in scored for x in r["early_terminal"]} - set(EARLY_REASONS))
    for x in other:
        reasons[x] = sum(x in r["early_terminal"] for r in scored)
    return {"rows": len(rows), "scored": len(scored), "pass": k, "fail": len(scored) - k,
            "rate": k / len(scored) if scored else float("nan"), "wilson": [lo, hi],
            "early_terminal": sum(bool(r["early_terminal"]) for r in scored),
            "early_reasons": reasons, "g2_fail_natural_end": sum(r["outcome"] == "fail" and not r["early_terminal"]
                                                                  for r in scored),
            "void_mid_episode": sum(r["outcome"] == "void" for r in rows),
            "mean_return": sum(rets) / len(rets) if rets else float("nan"),
            "decisions": sum(r["decisions"] or 0 for r in rows)}


def rolling_by_episode(rows: list[dict], window: int) -> list[dict]:
    """Trailing window over scored episodes in completion order (partial windows at the start)."""
    scored = [r for r in rows if r["outcome"] in ("pass", "fail")]
    out = []
    for i, r in enumerate(scored):
        w = scored[max(0, i - window + 1): i + 1]
        k = sum(x["outcome"] == "pass" for x in w)
        lo, hi = wilson(k, len(w))
        rets = [x["return"] for x in w if x["return"] is not None]
        rec = {"episode": i + 1, "phase": r["phase"], "timesteps": r["timesteps"], "wall_s": r["wall_s"],
               "window_n": len(w), "pass_rate": k / len(w), "wilson_lo": lo, "wilson_hi": hi,
               "mean_return": sum(rets) / len(rets) if rets else float("nan"),
               "early_terminal_rate": sum(bool(x["early_terminal"]) for x in w) / len(w)}
        for reason in EARLY_REASONS:
            rec[f"et_{reason}"] = sum(reason in x["early_terminal"] for x in w) / len(w)
        out.append(rec)
    return out


def bins_by_timesteps(rows: list[dict], voids: list[dict], width: int) -> list[dict]:
    """Pre-fill as one bin, then train-phase bins of `width` timesteps (by the row's timesteps value)."""
    train = [r for r in rows if r["phase"] == "train" and r["timesteps"] is not None]
    groups: list[tuple[str, int | None, int | None, list[dict], int]] = [
        ("prefill", None, None, [r for r in rows if r["phase"] == "prefill"],
         sum(v["phase"] == "prefill" for v in voids))]
    if train:
        top = max(r["timesteps"] for r in train)
        nb = max(1, math.ceil(top / width)) if top > 0 else 1
        for b in range(nb):
            lo, hi = b * width, (b + 1) * width
            sel = [r for r in train if lo < r["timesteps"] <= hi or (b == 0 and r["timesteps"] == 0)]
            nv = sum(1 for v in voids if v["phase"] in ("train", "boundary") and v["timesteps"] is not None
                     and (lo < v["timesteps"] <= hi or (b == 0 and v["timesteps"] == 0)))
            groups.append(("train", lo, hi, sel, nv))
    out = []
    for phase, lo, hi, sel, nv in groups:
        s = summarise(sel)
        rec = {"phase": phase, "ts_lo": lo, "ts_hi": hi, "episodes": s["rows"], "scored": s["scored"],
               "pass": s["pass"], "pass_rate": s["rate"], "wilson_lo": s["wilson"][0], "wilson_hi": s["wilson"][1],
               "mean_return": s["mean_return"], "early_terminal": s["early_terminal"],
               "void_mid_episode": s["void_mid_episode"], "void_starts": nv, "decisions": s["decisions"]}
        for reason in EARLY_REASONS:
            rec[f"et_{reason}"] = s["early_reasons"].get(reason, 0)
        out.append(rec)
    return out


def train_quarters(rows: list[dict], total_steps: int | None) -> list[dict]:
    train = [r for r in rows if r["phase"] == "train" and r["timesteps"] is not None]
    if not train:
        return []
    top = total_steps or max(r["timesteps"] for r in train)
    edges = [round(top * q / 4) for q in range(5)]
    out = []
    for q in range(4):
        lo, hi = edges[q], edges[q + 1]
        sel = [r for r in train if (lo < r["timesteps"] <= hi) or (q == 0 and r["timesteps"] <= lo)
               or (q == 3 and r["timesteps"] > hi)]
        s = summarise(sel)
        out.append({"quarter": q + 1, "ts_lo": lo, "ts_hi": hi, **{k: s[k] for k in
                    ("scored", "pass", "rate", "wilson", "mean_return", "early_terminal", "void_mid_episode")}})
    return out


def by_mis_bin(rows: list[dict]) -> list[dict]:
    out = []
    for phase in ("prefill", "train"):
        for lo, hi in MIS_BINS:
            key = f"{lo:g}-{hi:g}"
            sel = [r for r in rows if r["phase"] == phase and mis_bin(r["mis_bound_deg"]) == key]
            s = summarise(sel)
            out.append({"phase": phase, "mis_bin_deg": key, "scored": s["scored"], "pass": s["pass"],
                        "pass_rate": s["rate"], "wilson_lo": s["wilson"][0], "wilson_hi": s["wilson"][1],
                        "early_terminal": s["early_terminal"]})
    return out


def throughput(rows: list[dict], bin_s: float) -> tuple[list[dict], dict]:
    """Decisions of completed episodes per wall-clock bin (attributed at completion), and the train phase's
    environment-transition rate from the timesteps column."""
    timed = [r for r in rows if r["wall_s"] is not None]
    out = []
    if timed:
        top = max(r["wall_s"] for r in timed)
        nb = max(1, math.ceil(top / bin_s))
        last_ts, last_wall = None, None
        for b in range(nb):
            lo, hi = b * bin_s, (b + 1) * bin_s
            sel = [r for r in timed if lo <= r["wall_s"] < hi or (b == nb - 1 and r["wall_s"] == hi)]
            dec = sum(r["decisions"] or 0 for r in sel)
            tr = [r for r in sel if r["phase"] == "train" and r["timesteps"] is not None]
            ts_rate = None
            if tr:
                t_end, w_end = tr[-1]["timesteps"], tr[-1]["wall_s"]
                if last_ts is not None and w_end > last_wall:
                    ts_rate = (t_end - last_ts) / (w_end - last_wall)
                last_ts, last_wall = t_end, w_end
            covered = min(hi, top) - lo                  # the last bin ends at the last logged episode
            out.append({"wall_lo_s": lo, "wall_hi_s": min(hi, top), "episodes_completed": len(sel),
                        "decisions_completed": dec, "decisions_per_s": dec / covered if covered > 0 else None,
                        "train_transitions_per_s": ts_rate})
    tr = [r for r in timed if r["phase"] == "train" and r["timesteps"] is not None]
    fit = ols_slope([r["wall_s"] for r in tr], [float(r["timesteps"]) for r in tr]) if len(tr) >= 3 else None
    pre = [r for r in timed if r["phase"] == "prefill"]
    overall = {"train_transitions_per_s_fit": fit["slope"] if fit else None,
               "prefill_completed_decisions": sum(r["decisions"] or 0 for r in pre),
               "prefill_last_row_wall_s": pre[-1]["wall_s"] if pre else None,
               "prefill_completed_decisions_per_s": (sum(r["decisions"] or 0 for r in pre) / pre[-1]["wall_s"])
               if pre and pre[-1]["wall_s"] else None,
               "last_row_wall_s": timed[-1]["wall_s"] if timed else None}
    return out, overall


def sac_summary(prog: list[dict]) -> dict:
    out = {"rows": len(prog)}
    for k in SAC_KEYS + ("time/total_timesteps", "train/n_updates"):
        vals = [(r.get("time/total_timesteps"), r.get(k)) for r in prog if r.get(k) is not None]
        if vals:
            ys = [v for _, v in vals]
            out[k] = {"n": len(ys), "first": ys[0], "last": ys[-1], "min": min(ys), "max": max(ys),
                      "first_ts": vals[0][0], "last_ts": vals[-1][0]}
    return out


# ------------------------------------------------------------------------------------------------------------ eval
def load_episode_json(path: Path) -> dict:
    """One eval_policy / run_b0_rate episode file -> {status, pass, mis_bound_deg, moves, fail_reasons, return}."""
    seed = int(path.stem.split("_")[-1])
    if not path.exists():
        return {"seed": seed, "status": "missing"}
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"seed": seed, "status": "unreadable", "detail": str(exc)}
    spec = d.get("episode_spec") or {}
    info = d.get("info") or {}
    rec = {"seed": seed, "mis_bound_deg": spec.get("mis_bound_deg", info.get("mis_bound_deg")),
           "moves": spec.get("moves", info.get("moves")),
           "return": sum(d["rewards"]) if d.get("rewards") else None}
    if d.get("void_start"):
        rec.update(status="void_start", detail=d["void_start"])
    elif "g2_pass" in info:
        rec.update(status="scored", g2_pass=bool(info["g2_pass"]), fail_reasons=info.get("fail_reasons") or [],
                   decisions=info.get("decisions"))
    elif d.get("error"):
        rec.update(status="error")
    elif d.get("truncated") or info.get("void"):
        rec.update(status="truncated", detail=str(info.get("void")))
    else:
        rec.update(status="no_result")
    return rec


def paired_compare(b0_dir: Path, ev_dir: Path, seeds: list[int]) -> dict:
    """Pilot evaluation vs B0 on the same start seeds. Only seeds scored in both arms (same start spec) are paired.
    Void starts are excluded (ENV_SPEC §2.1: a void start is excluded from a bank, not scored); since the screening
    runs with the residual exactly 0, the void sets should agree, and a disagreement is flagged."""
    per_seed, flags = [], []
    a = b = c = d = 0
    for s in seeds:
        r0 = load_episode_json(b0_dir / f"ep_{s}.json")
        r1 = load_episode_json(ev_dir / f"ep_{s}.json")
        row = {"seed": s, "mis_bound_deg": r0.get("mis_bound_deg", r1.get("mis_bound_deg")),
               "mis_bin": mis_bin(r0.get("mis_bound_deg", r1.get("mis_bound_deg"))),
               "moves": r0.get("moves") or r1.get("moves"), "b0_status": r0["status"], "pilot_status": r1["status"],
               "b0_pass": r0.get("g2_pass"), "pilot_pass": r1.get("g2_pass"),
               "b0_return": r0.get("return"), "pilot_return": r1.get("return"),
               "b0_fail_reasons": "; ".join(r0.get("fail_reasons") or []),
               "pilot_fail_reasons": "; ".join(r1.get("fail_reasons") or []), "pair": ""}
        same_spec = True
        if r0.get("mis_bound_deg") is not None and r1.get("mis_bound_deg") is not None:
            if abs(r0["mis_bound_deg"] - r1["mis_bound_deg"]) > 1e-9 or r0.get("moves") != r1.get("moves"):
                same_spec = False
                flags.append(f"seed {s}: start spec differs between B0 and pilot files (pair excluded)")
        if r0["status"] == "scored" and r1["status"] == "scored" and same_spec:
            p0, p1 = r0["g2_pass"], r1["g2_pass"]
            if p0 and p1:
                a += 1; row["pair"] = "both_pass"          # noqa: E702
            elif not p0 and p1:
                b += 1; row["pair"] = "b0_fail_pilot_pass"  # noqa: E702
            elif p0 and not p1:
                c += 1; row["pair"] = "b0_pass_pilot_fail"  # noqa: E702
            else:
                d += 1; row["pair"] = "both_fail"          # noqa: E702
        else:
            row["pair"] = "excluded"
            if (r0["status"] == "void_start") != (r1["status"] == "void_start") and r1["status"] != "missing" \
                    and r0["status"] != "missing":
                flags.append(f"seed {s}: void start in one arm only (B0 {r0['status']}, pilot {r1['status']}); "
                             "the start screening is policy-independent, so this needs investigation")
        per_seed.append(row)
    n = a + b + c + d
    excl = [r for r in per_seed if r["pair"] == "excluded"]
    # sensitivity: pilot truncation/missing/error when B0 scored counted as a pilot failure
    sens_b, sens_c = b, c
    sens_extra = []
    for r in excl:
        if r["b0_status"] == "scored" and r["pilot_status"] in ("truncated", "missing", "error", "unreadable",
                                                                  "no_result"):
            sens_extra.append(r["seed"])
            if r["b0_pass"]:
                sens_c += 1
    by_bin = []
    for lo, hi in MIS_BINS:
        key = f"{lo:g}-{hi:g}"
        sel = [r for r in per_seed if r["mis_bin"] == key and r["pair"] != "excluded"]
        bb = sum(r["pair"] == "b0_fail_pilot_pass" for r in sel)
        cc = sum(r["pair"] == "b0_pass_pilot_fail" for r in sel)
        by_bin.append({"mis_bin_deg": key, "pairs": len(sel), "b0_pass": sum(bool(r["b0_pass"]) for r in sel),
                       "pilot_pass": sum(bool(r["pilot_pass"]) for r in sel), "b": bb, "c": cc,
                       "mcnemar_p": mcnemar_exact(bb, cc)})
    paired = [r for r in per_seed if r["pair"] != "excluded"]
    rdiff = [r["pilot_return"] - r["b0_return"] for r in paired
             if r["pilot_return"] is not None and r["b0_return"] is not None]
    k0, k1 = a + c, a + b
    b0_all = [load_episode_json(b0_dir / f"ep_{s}.json") for s in seeds]
    ev_all = [load_episode_json(ev_dir / f"ep_{s}.json") for s in seeds]

    def arm(recs):
        sc = [r for r in recs if r["status"] == "scored"]
        k = sum(r["g2_pass"] for r in sc)
        return {"scored": len(sc), "pass": k, "wilson": list(wilson(k, len(sc))),
                "status_counts": {st: sum(r["status"] == st for r in recs) for st in sorted({r["status"] for r in recs})}}
    return {"seeds": [seeds[0], seeds[-1]] if seeds else [], "n_seeds": len(seeds), "pairs": n,
            "a_both_pass": a, "b_b0_fail_pilot_pass": b, "c_b0_pass_pilot_fail": c, "d_both_fail": d,
            "mcnemar_p": mcnemar_exact(b, c),
            "b0_paired": {"pass": k0, "n": n, "wilson": list(wilson(k0, n))},
            "pilot_paired": {"pass": k1, "n": n, "wilson": list(wilson(k1, n))},
            "b0_all": arm(b0_all), "pilot_all": arm(ev_all),
            "excluded": [{"seed": r["seed"], "b0": r["b0_status"], "pilot": r["pilot_status"]} for r in excl],
            "sensitivity_unscored_pilot_as_fail": {"seeds": sens_extra, "b": sens_b, "c": sens_c,
                                                   "mcnemar_p": mcnemar_exact(sens_b, sens_c)},
            "return_diff": {"n": len(rdiff), "mean": sum(rdiff) / len(rdiff) if rdiff else None,
                            "pilot_higher": sum(x > 0 for x in rdiff)},
            "by_mis_bin": by_bin, "flags": flags, "per_seed": per_seed}


# ------------------------------------------------------------------------------------------------------------ SVG
SVG_STYLE = """<style>
svg{--surface:#ffffff;--text:#191919;--text2:#666666;--grid:#e6e6e6;--axis:#8c8c8c;--ref:#7a7a7a;
--s1:#257de0;--s2:#f47230;--s3:#00b894}
@media (prefers-color-scheme: dark){svg{--surface:#191919;--text:#efefef;--text2:#9c9c9c;--grid:#333333;
--axis:#6e6e6e;--ref:#a0a0a0;--s1:#338ced;--s2:#e76624;--s3:#00a888}}
text{font-family:system-ui,-apple-system,'Segoe UI',sans-serif;fill:var(--text)}
.t2{fill:var(--text2);font-size:11px}.ttl{font-size:14px;font-weight:600}
</style>"""


def _esc(s) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _nice_ticks(lo: float, hi: float, n: int = 5) -> list[float]:
    if not (math.isfinite(lo) and math.isfinite(hi)) or hi <= lo:
        hi = lo + 1.0
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    start = math.ceil(lo / step - 1e-9) * step
    out, v = [], start
    while v <= hi + 1e-9 * step:
        out.append(round(v, 10))
        v += step
    return out


def _fmt_tick(v: float) -> str:
    if abs(v) >= 1000 and float(v).is_integer():
        return f"{v / 1000:g}k"
    return f"{v:g}"


def svg_chart(title: str, xlabel: str, ylabel: str, series: list[dict], hlines: list[dict] | None = None,
              vlines: list[dict] | None = None, ylim: tuple | None = None, xlim: tuple | None = None,
              xticklabels: dict | None = None, note: str = "") -> str:
    """One-axis chart. series: {name, color ('s1'|'s2'|'s3'), kind ('line'|'points'), pts [(x, y)],
    err [(lo, hi)] optional, tips [str] optional}. Returns SVG text (light and dark styles)."""
    W, H, L, R, T, B = 760, 400, 70, 150, 72, 56
    pw, ph = W - L - R, H - T - B
    hlines, vlines = hlines or [], vlines or []
    xs = [x for s in series for x, _ in s["pts"] if x is not None]
    ys = [y for s in series for _, y in s["pts"] if y is not None and math.isfinite(y)]
    ys += [v for s in series for e in s.get("err", []) for v in e if v is not None and math.isfinite(v)]
    ys += [h["y"] for h in hlines if h.get("y") is not None and math.isfinite(h["y"])]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
             f'role="img" aria-label="{_esc(title)}">', SVG_STYLE,
             f'<rect width="{W}" height="{H}" fill="var(--surface)"/>',
             f'<text x="{L}" y="24" class="ttl">{_esc(title)}</text>']
    if not xs or not ys:
        parts.append(f'<text x="{W / 2}" y="{H / 2}" text-anchor="middle" class="t2">no data yet</text></svg>')
        return "\n".join(parts)
    x0, x1 = xlim if xlim else (min(xs), max(xs))
    if x1 <= x0:
        x0, x1 = x0 - 1, x1 + 1
    y0, y1 = ylim if ylim else (min(ys), max(ys))
    if y1 <= y0:
        y0, y1 = y0 - 1, y1 + 1
    if not ylim:
        pad = 0.06 * (y1 - y0)
        y0, y1 = y0 - pad, y1 + pad

    def X(v):
        return L + (v - x0) / (x1 - x0) * pw

    def Y(v):
        return T + ph - (v - y0) / (y1 - y0) * ph
    for t in _nice_ticks(y0, y1):
        if y0 - 1e-12 <= t <= y1 + 1e-12:
            parts.append(f'<line x1="{L}" x2="{L + pw}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="var(--grid)"/>')
            parts.append(f'<text x="{L - 8}" y="{Y(t) + 4:.1f}" text-anchor="end" class="t2">{_fmt_tick(t)}</text>')
    xt = sorted(xticklabels) if xticklabels else [t for t in _nice_ticks(x0, x1) if x0 - 1e-12 <= t <= x1 + 1e-12]
    for t in xt:
        lab = xticklabels[t] if xticklabels else _fmt_tick(t)
        parts.append(f'<text x="{X(t):.1f}" y="{T + ph + 18}" text-anchor="middle" class="t2">{_esc(lab)}</text>')
    parts.append(f'<line x1="{L}" x2="{L + pw}" y1="{T + ph}" y2="{T + ph}" stroke="var(--axis)"/>')
    parts.append(f'<text x="{L + pw / 2}" y="{H - 14}" text-anchor="middle" class="t2">{_esc(xlabel)}</text>')
    parts.append(f'<text transform="translate(16,{T + ph / 2}) rotate(-90)" text-anchor="middle" class="t2">'
                 f'{_esc(ylabel)}</text>')
    for v in vlines:
        if x0 <= v["x"] <= x1:
            parts.append(f'<line x1="{X(v["x"]):.1f}" x2="{X(v["x"]):.1f}" y1="{T}" y2="{T + ph}" stroke="var(--ref)" '
                         f'stroke-dasharray="2 3"/><text x="{X(v["x"]) + 4:.1f}" y="{T + 12}" class="t2">'
                         f'{_esc(v["label"])}</text>')
    for h in hlines:
        if h.get("y") is None or not (y0 <= h["y"] <= y1):
            continue
        dash = h.get("dash", "6 4")
        parts.append(f'<line x1="{L}" x2="{L + pw}" y1="{Y(h["y"]):.1f}" y2="{Y(h["y"]):.1f}" stroke="var(--ref)" '
                     f'stroke-width="1.5" stroke-dasharray="{dash}"><title>{_esc(h["label"])}</title></line>'
                     f'<text x="{L + pw + 6}" y="{Y(h["y"]) + 4:.1f}" class="t2">{_esc(h["label"])}</text>')
    for s in series:
        col = f"var(--{s.get('color', 's1')})"
        pts = [(x, y) for x, y in s["pts"] if x is not None and y is not None and math.isfinite(y)]
        tips = s.get("tips") or [None] * len(s["pts"])
        if s.get("kind", "line") == "line" and len(pts) >= 2:
            path = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in pts)
            parts.append(f'<polyline points="{path}" fill="none" stroke="{col}" stroke-width="2" '
                         f'stroke-linejoin="round"/>')
        else:
            for i, (x, y) in enumerate(s["pts"]):
                if x is None or y is None or not math.isfinite(y):
                    continue
                if s.get("err"):
                    lo, hi = s["err"][i]
                    if lo is not None and hi is not None and math.isfinite(lo) and math.isfinite(hi):
                        parts.append(f'<line x1="{X(x):.1f}" x2="{X(x):.1f}" y1="{Y(lo):.1f}" y2="{Y(hi):.1f}" '
                                     f'stroke="{col}" stroke-width="1.5"/>')
                tip = f"<title>{_esc(tips[i])}</title>" if tips[i] else ""
                parts.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="4.5" fill="{col}" stroke="var(--surface)" '
                             f'stroke-width="2">{tip}</circle>')
    if len(series) >= 2:                                    # one legend row under the title
        lx = L
        for s in series:
            parts.append(f'<rect x="{lx}" y="{T - 22}" width="12" height="12" rx="2" '
                         f'fill="var(--{s.get("color", "s1")})"/><text x="{lx + 17}" y="{T - 12}" '
                         f'class="t2">{_esc(s["name"])}</text>')
            lx += 40 + 7 * len(s["name"])
    if note:
        parts.append(f'<text x="{L}" y="{T - 30}" class="t2">{_esc(note)}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


# ------------------------------------------------------------------------------------------------------------ output
def write_csv(path: Path, rows: list[dict]) -> None:
    keys: list[str] = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys or ["empty"])
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in r.items()})


def b0_reference_rate(b0_dir: Path, seeds: list[int]) -> dict:
    recs = [load_episode_json(b0_dir / f"ep_{s}.json") for s in seeds]
    sc = [r for r in recs if r["status"] == "scored"]
    k = sum(r["g2_pass"] for r in sc)
    return {"scored": len(sc), "pass": k, "void_start": sum(r["status"] == "void_start" for r in recs),
            "missing": sum(r["status"] == "missing" for r in recs), "rate": k / len(sc) if sc else float("nan"),
            "wilson": list(wilson(k, len(sc)))}


def analyse(args) -> dict:
    run, out = Path(args.run), Path(args.out)
    out_r = out.resolve()
    for src in [run] + ([Path(args.eval)] if args.eval else []):
        sr = src.resolve()
        if out_r == sr or sr in out_r.parents:
            raise SystemExit(f"--out must not be inside an input directory ({src}); inputs are read-only")
    out.mkdir(parents=True, exist_ok=True)
    cfg = load_config(run)
    ep_path = run / "episodes.csv"
    text = ep_path.read_text(encoding="utf-8") if ep_path.exists() else ""
    rows, parse_notes = parse_episodes_text(text)
    n_envs = args.n_envs or cfg.get("n_envs")
    blocks = load_seed_blocks()
    block = cfg.get("block")
    seed_lo = args.seed_lo if args.seed_lo is not None else (blocks.get(block, (None,))[0] if block else None)
    seed_lo_note = "config block" if args.seed_lo is None and seed_lo is not None else "--seed-lo"
    if seed_lo is None and rows:
        cand = [r["seed"] - r["env"] for r in rows if r["seed"] is not None and r["env"] is not None]
        seed_lo = min(cand) if cand else None
        seed_lo_note = "inferred from the lowest logged seed (leading void starts would be missed)"
    if not n_envs and rows:
        n_envs = max(r["env"] for r in rows if r["env"] is not None) + 1
    had_prefill = bool(cfg.get("prefill", 0)) or any(r["phase"] == "prefill" for r in rows)
    skips = load_resume_skips(run)
    vinfo = (infer_void_starts(rows, int(n_envs), int(seed_lo), had_prefill, skips)
             if rows and n_envs and seed_lo is not None else {"voids": [], "abandoned": [], "anomalies": [],
                                                               "per_env": {}})
    voids = vinfo["voids"]
    prefill_rows = [r for r in rows if r["phase"] == "prefill"]
    train_rows = [r for r in rows if r["phase"] == "train"]
    s_all, s_pre, s_train = summarise(rows), summarise(prefill_rows), summarise(train_rows)
    roll = rolling_by_episode(rows, args.window)
    tbins = bins_by_timesteps(rows, voids, args.ts_bin)
    quarters = train_quarters(rows, cfg.get("steps"))
    mbins = by_mis_bin(rows)
    thr, thr_all = throughput(rows, args.wall_bin)
    prog, prog_files = load_progress(run)
    sac = sac_summary(prog)
    tr_scored = [r for r in train_rows if r["outcome"] in ("pass", "fail") and r["timesteps"] is not None]
    slope_all = ols_slope([r["timesteps"] / 1e4 for r in tr_scored], [float(r["outcome"] == "pass") for r in tr_scored])
    half = (cfg.get("steps") or (max((r["timesteps"] for r in tr_scored), default=0))) / 2
    tr2 = [r for r in tr_scored if r["timesteps"] >= half]
    slope_2nd = ols_slope([r["timesteps"] / 1e4 for r in tr2], [float(r["outcome"] == "pass") for r in tr2])
    seeds = list(range(args.seeds[0], args.seeds[1] + 1))
    b0_dir = Path(args.b0)
    b0_ref = b0_reference_rate(b0_dir, seeds)
    paired = None
    eval_summary = None
    if args.eval:
        ev = Path(args.eval)
        paired = paired_compare(b0_dir, ev, seeds)
        if (ev / "summary.json").exists():
            try:
                eval_summary = json.loads((ev / "summary.json").read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                eval_summary = {"_unreadable": True}
            if isinstance(eval_summary, dict) and "g2_pass" in eval_summary:
                pa = paired["pilot_all"]
                if eval_summary.get("g2_pass") != pa["pass"] or eval_summary.get("scored") != pa["scored"]:
                    paired["flags"].append(f"eval summary.json (scored {eval_summary.get('scored')}, pass "
                                           f"{eval_summary.get('g2_pass')}) differs from the per-episode files "
                                           f"(scored {pa['scored']}, pass {pa['pass']}) in the seed range")
    status = {"config_finished": "finished" in cfg, "final_model_exists": (run / "final_model.zip").exists(),
              "checkpoints": sorted(p.name for p in (run / "checkpoints").glob("*.zip"))
              if (run / "checkpoints").exists() else [],
              "episodes_csv_mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ep_path.stat().st_mtime))
              if ep_path.exists() else None}

    # tables
    write_csv(out / "episodes_parsed.csv", [{k: (("|".join(v)) if k == "early_terminal" else v)
                                             for k, v in r.items()} for r in rows])
    write_csv(out / "rolling_by_episode.csv", roll)
    write_csv(out / "bins_by_timesteps.csv", tbins)
    write_csv(out / "by_mis_bin_training.csv", mbins)
    write_csv(out / "throughput.csv", thr)
    write_csv(out / "void_starts.csv", [{**v, "gap_seeds": v.get("gap_seeds", "")} for v in voids]
              + [{"env": x["env"], "seed": x["seed"], "phase": "abandoned:" + x["reason"],
                  "gap_seeds": x.get("gap_seeds", "")} for x in vinfo["abandoned"]])
    if prog:
        write_csv(out / "sac_progress.csv", prog)
    if paired:
        write_csv(out / "paired_per_seed.csv", paired["per_seed"])
        write_csv(out / "paired_by_mis_bin.csv", paired["by_mis_bin"])

    # charts
    pre_rate = s_pre["rate"] if s_pre["scored"] else None
    b0_rate = b0_ref["rate"] if b0_ref["scored"] else None
    hl = []
    if pre_rate is not None:
        hl.append({"y": pre_rate, "label": f"pre-fill B0 {100 * pre_rate:.0f}% (n={s_pre['scored']})"})
    if b0_rate is not None:
        hl.append({"y": b0_rate, "label": f"B0 pilot seeds {100 * b0_rate:.0f}% (n={b0_ref['scored']})",
                   "dash": "2 3"})
    tb = [x for x in tbins if x["phase"] == "train" and x["scored"]]
    (out / "learning_curve.svg").write_text(svg_chart(
        "G2 pass rate per training-timestep bin (train phase, stochastic policy)", "timesteps (learning)",
        "G2 pass rate", [{"name": "train bin", "kind": "points", "color": "s1",
                          "pts": [((x["ts_lo"] + x["ts_hi"]) / 2, x["pass_rate"]) for x in tb],
                          "err": [(x["wilson_lo"], x["wilson_hi"]) for x in tb],
                          "tips": [f"{x['ts_lo']}-{x['ts_hi']}: {x['pass']}/{x['scored']}" for x in tb]}],
        hlines=hl, ylim=(0, 1), xlim=(0, max(args.ts_bin, cfg.get("steps") or 0,
                                         max((x["ts_hi"] for x in tb), default=0))),
        note="whiskers: Wilson 95 %; UNSCORED pilot"), encoding="utf-8")
    first_train = next((x["episode"] for x in roll if x["phase"] == "train"), None)
    vl = [{"x": first_train, "label": "train starts"}] if first_train else []
    (out / "rolling_pass_by_episode.svg").write_text(svg_chart(
        f"Rolling G2 pass rate, trailing {args.window} scored episodes", "scored episode (completion order)",
        "G2 pass rate", [{"name": "pass rate", "kind": "line", "color": "s1",
                          "pts": [(x["episode"], x["pass_rate"]) for x in roll]},
                         {"name": "early-terminal rate", "kind": "line", "color": "s2",
                          "pts": [(x["episode"], x["early_terminal_rate"]) for x in roll]}],
        hlines=hl, vlines=vl, ylim=(0, 1), note="partial windows at the start; UNSCORED pilot"), encoding="utf-8")
    (out / "rolling_return_by_episode.svg").write_text(svg_chart(
        f"Rolling mean episode return, trailing {args.window} scored episodes", "scored episode (completion order)",
        "mean return", [{"name": "mean return", "kind": "line", "color": "s1",
                         "pts": [(x["episode"], x["mean_return"]) for x in roll]}], vlines=vl), encoding="utf-8")
    thr_max = max([2.65] + [v for x in thr for v in (x["decisions_per_s"], x["train_transitions_per_s"])
                            if v is not None])
    (out / "throughput.svg").write_text(svg_chart(
        f"Decisions/s from completed episodes, {args.wall_bin / 3600:g} h bins", "wall time (h)", "decisions per s",
        [{"name": "completed decisions/s", "kind": "points", "color": "s1",
          "pts": [((x["wall_lo_s"] + x["wall_hi_s"]) / 7200, x["decisions_per_s"]) for x in thr]},
         {"name": "train transitions/s", "kind": "points", "color": "s3",
          "pts": [((x["wall_lo_s"] + x["wall_hi_s"]) / 7200, x["train_transitions_per_s"]) for x in thr]}],
        hlines=[{"y": 2.65, "label": "P-150: 2.65 (8 envs)"}], ylim=(0, 1.1 * thr_max),
        note="decisions attributed at episode completion (lumpy); voids cost time but no decisions"),
        encoding="utf-8")
    for key, fname in (("train/ent_coef", "sac_ent_coef.svg"), ("train/actor_loss", "sac_actor_loss.svg"),
                       ("train/critic_loss", "sac_critic_loss.svg")):
        pts = [(r.get("time/total_timesteps"), r.get(key)) for r in prog if r.get(key) is not None]
        (out / fname).write_text(svg_chart(f"SAC {key} (SB3 log)", "timesteps", key,
                                           [{"name": key, "kind": "line", "color": "s1", "pts": pts}]),
                                 encoding="utf-8")
    if paired:
        n = paired["pairs"]
        pts, err, tips = [], [], []
        for i, (lab, k) in enumerate((("B0", paired["b0_paired"]["pass"]), ("pilot", paired["pilot_paired"]["pass"]))):
            if n:
                lo, hi = wilson(k, n)
                pts.append((i, k / n)); err.append((lo, hi)); tips.append(f"{lab}: {k}/{n}")  # noqa: E702
        (out / "paired_rates.svg").write_text(svg_chart(
            f"G2 pass rate on {n} paired pilot seeds (scored in both arms)", "", "G2 pass rate",
            [{"name": "rate", "kind": "points", "color": "s1", "pts": pts, "err": err, "tips": tips}],
            ylim=(0, 1), xlim=(-0.6, 1.6), xticklabels={0: "B0", 1: "pilot SAC"},
            note=f"b={paired['b_b0_fail_pilot_pass']}, c={paired['c_b0_pass_pilot_fail']}, exact McNemar "
                 f"p={paired['mcnemar_p']:.3g}; whiskers Wilson 95 %"), encoding="utf-8")

    result = {"generated": time.strftime("%Y-%m-%d %H:%M:%S"), "inputs": {"run": str(run), "eval": args.eval,
              "b0": str(b0_dir), "progress_files": prog_files}, "status": status, "config": cfg,
              "parse_notes": parse_notes, "n_envs": n_envs, "seed_lo": seed_lo, "seed_lo_source": seed_lo_note,
              "all": s_all, "prefill": s_pre, "train": s_train, "train_quarters": quarters, "by_mis_bin": mbins,
              "void_starts": {"total": len(voids), "by_phase": {p: sum(v["phase"] == p for v in voids)
                                                                for p in ("prefill", "boundary", "train")},
                              "abandoned": len(vinfo["abandoned"]), "anomalies": vinfo["anomalies"],
                              "per_env": vinfo["per_env"]},
              "throughput": thr_all, "sac": sac, "slope_pass_per_10k_all": slope_all,
              "slope_pass_per_10k_second_half": slope_2nd, "b0_reference": b0_ref, "paired": paired,
              "eval_summary_json": eval_summary, "min_discordant_for_p05": min_discordant_for_significance()}
    (out / "summary.json").write_text(json.dumps({k: v for k, v in result.items()}, indent=1, default=str),
                                      encoding="utf-8")
    (out / "summary.md").write_text(render_md(result, args), encoding="utf-8")
    return result


def _overlap(w1, w2) -> bool:
    return not (w1[1] < w2[0] or w2[1] < w1[0])


def render_md(res: dict, args) -> str:
    cfg, st = res["config"], res["status"]
    pre, tr = res["prefill"], res["train"]
    L = ["# G3 SAC pilot analysis (UNSCORED pilot; P-151)", "",
         f"Generated {res['generated']} by `experiments/G3_env/pilot_analysis/analyze_pilot.py`. "
         "Labels: `FACT` = counted from the files; `INFERENCE` = a reading of those counts. "
         "This is a single-seed pilot on 40 evaluation starts: it informs the choice of the per-seed budget "
         "(1e5 vs 2e5, P-151, the user's decision) and is not a G3 result.", "",
         "## Inputs and run status (`FACT`)",
         f"- Run: `{res['inputs']['run']}`; evaluation: `{res['inputs']['eval'] or 'not given'}`; "
         f"B0: `{res['inputs']['b0']}`.",
         f"- Configuration: steps {cfg.get('steps')}, pre-fill {cfg.get('prefill')}, n_envs {res['n_envs']}, "
         f"seed {cfg.get('seed')}, block {cfg.get('block')} (seed_lo {res['seed_lo']}, from {res['seed_lo_source']}), "
         f"gamma {cfg.get('gamma')}, log_std {cfg.get('log_std')}.",
         f"- Finished: config 'finished' = {st['config_finished']}, final_model.zip present = "
         f"{st['final_model_exists']}; checkpoints: {', '.join(st['checkpoints']) or 'none'}; "
         f"episodes.csv modified {st['episodes_csv_mtime']}."
         + (" **The run is not finished: every number below is partial.**"
            if not (st["config_finished"] and st["final_model_exists"]) else ""),
         f"- episodes.csv: {res['all']['rows']} rows ({pre['rows']} pre-fill, {tr['rows']} train)"
         + (", an incomplete last line was ignored" if res["parse_notes"]["dropped_partial_last_line"] else "")
         + (f", {res['parse_notes']['malformed_rows']} malformed rows skipped"
            if res["parse_notes"]["malformed_rows"] else "") + ".",
         f"- SB3 progress log: {res['sac']['rows']} rows from {len(res['inputs']['progress_files'])} file(s).", "",
         "## Training episodes (`FACT`)",
         "Pass = G2 pass. Fail = G2 fail at the natural end, or an early terminal (train mode ends an episode only "
         "when G2 failure is certain). Voids are unscored. Train-phase episodes use SAC's **stochastic** policy "
         "(exploration noise) on training seeds, so they do not measure the deterministic policy.", "",
         "| Phase | Scored | G2 pass, Wilson 95 % | Early terminal | Natural-end fail | Mid-episode void | "
         "Mean return |", "|---|---|---|---|---|---|---|"]
    for name, s in (("pre-fill (B0, zero residual)", pre), ("train", tr)):
        L.append(f"| {name} | {s['scored']} | {fmt_rate(s['pass'], s['scored'])} | {s['early_terminal']} | "
                 f"{s['g2_fail_natural_end']} | {s['void_mid_episode']} | {fnum(s['mean_return'])} |")
    er = res["all"]["early_reasons"]
    L += ["", "Early-terminal reasons (an episode can have several; all phases): "
          + ", ".join(f"{k} {v}" for k, v in er.items()) + ".", ""]
    vs = res["void_starts"]
    L += [f"**Void starts (seed gaps):** {vs['total']} (pre-fill {vs['by_phase']['prefill']}, at the pre-fill/train "
          f"boundary {vs['by_phase']['boundary']}, train {vs['by_phase']['train']}); {vs['abandoned']} seed(s) counted "
          "as abandoned, not void (one per environment at the pre-fill/train reset, plus any from a resume log). "
          "`INFERENCE` on method: a gap is attributed to a void start because each environment takes its seeds in a "
          "fixed stride and logs every finished episode; the in-progress episode at the end of the log leaves no gap.",
          ""]
    if vs["anomalies"]:
        L += ["**Seed-sequence anomalies:**"] + [f"- {a}" for a in vs["anomalies"]] + [""]
    if res["train_quarters"]:
        L += ["### Train phase by quarter of the timestep budget", "",
              "| Quarter | Timesteps | Scored | G2 pass, Wilson 95 % | Early terminal | Mean return |",
              "|---|---|---|---|---|---|"]
        for q in res["train_quarters"]:
            L.append(f"| {q['quarter']} | {q['ts_lo']}-{q['ts_hi']} | {q['scored']} | {fmt_rate(q['pass'], q['scored'])}"
                     f" | {q['early_terminal']} | {fnum(q['mean_return'])} |")
        L.append("")
    L += ["### By misalignment bound m", "", "| Phase | m (deg) | Scored | G2 pass, Wilson 95 % |", "|---|---|---|---|"]
    for b in res["by_mis_bin"]:
        L.append(f"| {b['phase']} | {b['mis_bin_deg']} | {b['scored']} | {fmt_rate(b['pass'], b['scored'])} |")
    th = res["throughput"]
    L += ["", "### Throughput",
          f"- Train phase, least-squares slope of timesteps on wall time: "
          f"{fnum(th['train_transitions_per_s_fit'])} transitions/s (includes learner time and void starts). "
          f"P-150 measured 2.65 decisions/s for B0 alone at 8 environments.",
          f"- Pre-fill: {th['prefill_completed_decisions']} decisions in completed episodes by "
          f"{fnum(th['prefill_last_row_wall_s'])} s = {fnum(th['prefill_completed_decisions_per_s'])} /s "
          "(a lower bound: unfinished episodes are not counted).",
          f"- Last logged episode at {fnum(th['last_row_wall_s'])} s wall time. Per-bin values: `throughput.csv`, "
          "`throughput.svg`.", "", "### SAC statistics (SB3 log)"]
    sac = res["sac"]
    if sac["rows"] == 0:
        L.append("- No rows yet (SB3 writes its CSV log only after learning has started).")
    for k in SAC_KEYS:
        if k in sac:
            v = sac[k]
            L.append(f"- `{k}`: first {fnum(v['first'])} (at {fnum(v['first_ts'])} steps), last {fnum(v['last'])} "
                     f"(at {fnum(v['last_ts'])}), range {fnum(v['min'])} to {fnum(v['max'])}, {v['n']} rows.")
    L.append("")
    b0r = res["b0_reference"]
    L += ["## B0 reference on the pilot seeds (`FACT`, `b0_rate/results`)",
          f"- Seeds {args.seeds[0]}-{args.seeds[1]}: {b0r['scored']} scored, {b0r['void_start']} void starts, "
          f"{b0r['missing']} missing; G2 pass {fmt_rate(b0r['pass'], b0r['scored'])}.", ""]
    p = res["paired"]
    if p is None:
        L += ["## Pilot evaluation vs B0", "- Not available: no `--eval` directory given (the evaluation runs after "
              "training: `eval_policy.py --model RUN/final_model.zip --seeds 50000 50039 --block pilot`).", ""]
    else:
        L += ["## Pilot evaluation vs B0, paired by start seed (`FACT`)",
              "Only seeds scored in both arms with the same start specification are paired. Void starts are excluded "
              "(ENV_SPEC §2.1). Truncated (T8) or missing pilot episodes are unscored and listed; a sensitivity line "
              "counts them as pilot failures (the pre-registration draft proposes this for a non-finite action).", "",
              f"- Pairs: {p['pairs']} of {p['n_seeds']} seeds. Both pass {p['a_both_pass']}, B0 fail / pilot pass "
              f"(b) {p['b_b0_fail_pilot_pass']}, B0 pass / pilot fail (c) {p['c_b0_pass_pilot_fail']}, both fail "
              f"{p['d_both_fail']}.",
              f"- B0 on the pairs: {fmt_rate(p['b0_paired']['pass'], p['b0_paired']['n'])}; pilot: "
              f"{fmt_rate(p['pilot_paired']['pass'], p['pilot_paired']['n'])}.",
              f"- Exact two-sided McNemar on the {p['b_b0_fail_pilot_pass'] + p['c_b0_pass_pilot_fail']} discordant "
              f"pairs: p = {p['mcnemar_p']:.4g}.",
              f"- Each arm on all its scored seeds in the range: B0 {fmt_rate(p['b0_all']['pass'], p['b0_all']['scored'])}"
              f" (status {p['b0_all']['status_counts']}); pilot {fmt_rate(p['pilot_all']['pass'], p['pilot_all']['scored'])}"
              f" (status {p['pilot_all']['status_counts']}).",
              f"- Excluded seeds: " + (", ".join(f"{e['seed']} (B0 {e['b0']}, pilot {e['pilot']})" for e in p["excluded"])
                                       or "none") + ".",
              f"- Sensitivity, unscored pilot episodes counted as failures (seeds {p['sensitivity_unscored_pilot_as_fail']['seeds'] or 'none'}): "
              f"b {p['sensitivity_unscored_pilot_as_fail']['b']}, c {p['sensitivity_unscored_pilot_as_fail']['c']}, "
              f"p = {p['sensitivity_unscored_pilot_as_fail']['mcnemar_p']:.4g}.",
              f"- Episode return, pilot minus B0, on {p['return_diff']['n']} pairs: mean "
              f"{fnum(p['return_diff']['mean'])}; pilot higher on {p['return_diff']['pilot_higher']}.", ""]
        if p["flags"]:
            L += ["**Flags:**"] + [f"- {f}" for f in p["flags"]] + [""]
        L += ["| m (deg) | Pairs | B0 pass | Pilot pass | b | c | McNemar p |", "|---|---|---|---|---|---|---|"]
        for b in p["by_mis_bin"]:
            L.append(f"| {b['mis_bin_deg']} | {b['pairs']} | {b['b0_pass']} | {b['pilot_pass']} | {b['b']} | {b['c']} | "
                     f"{b['mcnemar_p']:.3g} |")
        disc = [r for r in p["per_seed"] if r["pair"] in ("b0_fail_pilot_pass", "b0_pass_pilot_fail")]
        if disc:
            L += ["", "Discordant seeds:", "", "| Seed | m (deg) | Moves | Pair | B0 fail reasons | Pilot fail reasons |",
                  "|---|---|---|---|---|---|"]
            for r in disc:
                L.append(f"| {r['seed']} | {fnum(r['mis_bound_deg'])} | {r['moves']} | {r['pair']} | "
                         f"{r['b0_fail_reasons'] or '-'} | {r['pilot_fail_reasons'] or '-'} |")
        L.append("")
    # statements
    L += ["## Statements", ""]
    L.append(f"- `FACT`: pre-fill (B0) G2 pass rate {fmt_rate(pre['pass'], pre['scored'])}; train-phase "
             f"{fmt_rate(tr['pass'], tr['scored'])}.")
    if pre["scored"] and b0r["scored"]:
        same = _overlap(pre["wilson"], b0r["wilson"])
        L.append(f"- `INFERENCE`: the pre-fill B0 rate on training seeds and B0 on the pilot seeds "
                 f"({100 * b0r['rate']:.0f} %) have {'overlapping' if same else 'non-overlapping'} Wilson intervals; "
                 + ("these small samples do not show a difficulty difference between the seed blocks." if same else
                    "the training seeds may differ in difficulty from the pilot seeds (or chance); check the m bins."))
    qs = [q for q in res["train_quarters"] if q["scored"]]
    if pre["scored"] and qs:
        last = qs[-1]
        ov = _overlap(pre["wilson"], last["wilson"])
        L.append(f"- `INFERENCE`: the last train quarter with data (Q{last['quarter']}, "
                 f"{fmt_rate(last['pass'], last['scored'])}) and the pre-fill rate have "
                 f"{'overlapping' if ov else 'non-overlapping'} Wilson intervals"
                 + ("; the training curve alone does not show a change in G2 pass rate." if ov else
                    "; this suggests a change during training, measured under exploration noise on training seeds."))
    for lab, sl in (("all train episodes", res["slope_pass_per_10k_all"]),
                    ("second half of the budget", res["slope_pass_per_10k_second_half"])):
        if sl:
            L.append(f"- `INFERENCE` (crude: least squares on 0/1 outcomes, normal interval, correlated episodes): "
                     f"pass-rate slope over {lab} = {100 * sl['slope']:+.1f} percentage points per 10k steps "
                     f"[{100 * sl['lo']:+.1f}, {100 * sl['hi']:+.1f}], n = {sl['n']}. "
                     + ("The interval excludes 0." if (sl["lo"] > 0 or sl["hi"] < 0) else "The interval includes 0."))
    if p is not None:
        nd = p["b_b0_fail_pilot_pass"] + p["c_b0_pass_pilot_fail"]
        L.append(f"- `FACT`: on {p['pairs']} paired seeds the pilot policy passed {p['pilot_paired']['pass']} and B0 "
                 f"{p['b0_paired']['pass']}; discordant b = {p['b_b0_fail_pilot_pass']}, c = "
                 f"{p['c_b0_pass_pilot_fail']}, exact McNemar p = {p['mcnemar_p']:.3g}.")
        L.append(f"- `INFERENCE`: an exact two-sided p < 0.05 needs at least {res['min_discordant_for_p05']} "
                 f"discordant pairs all in one direction; with {nd} discordant pair(s) this pilot "
                 + ("cannot reach it." if nd < res["min_discordant_for_p05"] else "can, in principle.")
                 + " A p >= 0.05 here does not show that the policy equals B0, and a p < 0.05 on one seed and 40 starts "
                   "is not a pre-registered result.")
    L.append("- `INFERENCE`: the per-seed budget choice (1e5 vs 2e5) rests with the user (P-151). This report gives "
             "the curve and the pilot comparison only; it does not recommend a budget.")
    L += ["", "## Files", "`summary.json`, `episodes_parsed.csv`, `rolling_by_episode.csv`, `bins_by_timesteps.csv`, "
          "`by_mis_bin_training.csv`, `throughput.csv`, `void_starts.csv`, `sac_progress.csv` (if logged), "
          "`paired_per_seed.csv` / `paired_by_mis_bin.csv` (with --eval); charts `learning_curve.svg`, "
          "`rolling_pass_by_episode.svg`, `rolling_return_by_episode.svg`, `throughput.svg`, `sac_*.svg`, "
          "`paired_rates.svg` (with --eval).", ""]
    return "\n".join(L)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", required=True, help="training run directory (read-only)")
    ap.add_argument("--eval", default=None, help="eval_policy.py output directory (optional, read-only)")
    ap.add_argument("--b0", default=str(DEFAULT_B0), help="B0 per-episode results (ep_<seed>.json)")
    ap.add_argument("--out", required=True, help="output directory (must not be inside --run or --eval)")
    ap.add_argument("--seeds", type=int, nargs=2, default=[50000, 50039], help="evaluation seed range, inclusive")
    ap.add_argument("--window", type=int, default=50, help="rolling window, scored episodes")
    ap.add_argument("--ts-bin", type=int, default=5000, help="timestep bin width (train phase)")
    ap.add_argument("--wall-bin", type=float, default=3600.0, help="wall-time bin width, s")
    ap.add_argument("--seed-lo", type=int, default=None, help="first seed of the training block (default: config)")
    ap.add_argument("--n-envs", type=int, default=None, help="number of environments (default: config)")
    return ap


def main(argv=None) -> None:
    args = build_parser().parse_args(argv)
    res = analyse(args)
    p = res["paired"]
    print(f"rows {res['all']['rows']} | pre-fill {fmt_rate(res['prefill']['pass'], res['prefill']['scored'])} | "
          f"train {fmt_rate(res['train']['pass'], res['train']['scored'])} | void starts "
          f"{res['void_starts']['total']}" + (f" | paired {p['pairs']}: b {p['b_b0_fail_pilot_pass']}, "
                                              f"c {p['c_b0_pass_pilot_fail']}, p {p['mcnemar_p']:.3g}" if p else ""))
    print(f"wrote {args.out}/summary.md")


if __name__ == "__main__":
    main()
