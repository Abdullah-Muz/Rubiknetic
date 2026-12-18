"""Progress of the running PR2 pilot (round 2; UNSCORED): tours done, current tour, elapsed, ETA, SAFE_STOPs so far.

Read-only and standard library only: opens MANIFEST.json, STARTS.txt, LEDGER.txt, <exp>/<tid>.json, logs/start*.log,
logs/PILOT_DONE and the planner's plan_check.json for reading; writes nothing, imports no experiment module, no MuJoCo,
no git. Progress only: not a result and not judged.

ETA (INFERENCE): the planner's D28 wall-time model per plan (`plan_check.json` per_seed[seed].wall_model_h: 375 s per
handoff or reorient, 470 s per turn) for the current and the remaining tours, minus the time already spent in the
current tour (floored at 0); also scaled by measured / model wall of the tours so far that completed every planned op
(stopped tours are shorter than their model and are left out of the ratio). Tours run one at a time in manifest order
(workers 1); the current tour started at the later of the last start line and the last record's file time.

Usage (WSL or Windows, any directory):
  python -B experiments/D36_pilot_report/pr2_progress.py [PILOT_DIR] [--json]
PILOT_DIR defaults to experiments/E9_scored_g4/pilot_r2 of this repository; pass the main tree's folder when run from a
worktree (e.g. /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2).
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
from datetime import datetime, timedelta, timezone  # noqa: E402
from pathlib import Path  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
DEFAULT_PILOT = REPO / "experiments" / "E9_scored_g4" / "pilot_r2"
RX_EXIT = re.compile(r"^start(\d+) exit (\d+)$")
RX_RECORD = re.compile(r"^RECORD (\S+)/(\S+) void=(\S+) safe_stop=(.*) exception=(\S+)$")


def _lines(p: Path) -> list[dict]:
    out = []
    if p.is_file():
        for x in p.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                o = json.loads(x)
            except ValueError:
                continue
            if isinstance(o, dict):
                out.append(o)
    return out


def _utc(s) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(s))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def progress(pilot: Path, now: datetime | None = None) -> dict:
    pilot = Path(pilot)
    now = now or datetime.now(timezone.utc)
    res = pilot / "run" / "results"
    out: dict = {"pilot": str(pilot), "now_utc": now.isoformat(timespec="seconds"),
                 "label": "progress only (UNSCORED): not a result, not judged"}
    man_p = res / "MANIFEST.json"
    if not man_p.is_file():
        out["state"] = "no MANIFEST.json yet (not started, or not a runner folder)"
        return out
    man = json.loads(man_p.read_text(encoding="utf-8"))
    trials = man.get("trials") or []
    starts = _lines(res / "STARTS.txt")
    ledger = {(x.get("exp"), x.get("tid")) for x in _lines(res / "LEDGER.txt")}
    try:
        pc = json.loads((pilot / "plan_check.json").read_text(encoding="utf-8")).get("per_seed") or {}
    except (OSError, ValueError):
        pc = {}
    done, todo = [], []
    for t in trials:
        p = res / t["exp"] / f"{t['tid']}.json"
        model_s = (pc.get(str(t.get("seed"))) or {}).get("wall_model_h")
        model_s = model_s * 3600.0 if _num(model_s) else None
        if p.is_file():
            try:
                r = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError) as e:
                r = {"_error": f"{type(e).__name__}: {e}"}
            ss = r.get("safe_stop") if isinstance(r.get("safe_stop"), dict) else None
            n_ops = len(r.get("ops") or [])
            done.append({"id": f"{t['exp']}/{t['tid']}", "seed": t.get("seed"), "start_k": r.get("start_k"),
                         "ledgered": (t["exp"], t["tid"]) in ledger, "wall_s": r.get("wall_s"),
                         "model_s": model_s, "ops": f"{r.get('ops_completed')}/{n_ops}",
                         "complete_ops": bool(n_ops) and r.get("ops_completed") == n_ops and not ss,
                         "safe_stop": None if not ss else {k: ss.get(k) for k in ("reason", "op", "k", "state")},
                         "harness_exception": bool(r.get("harness_exception")), "record_error": r.get("_error"),
                         "mtime_utc": datetime.fromtimestamp(p.stat().st_mtime, timezone.utc)})
        else:
            todo.append({"id": f"{t['exp']}/{t['tid']}", "seed": t.get("seed"), "model_s": model_s})
    logs = pilot / "logs"
    exits, rec_lines = {}, []
    for f in sorted(logs.glob("start*.log")) if logs.is_dir() else []:
        for x in f.read_text(encoding="utf-8", errors="replace").splitlines():
            m = RX_EXIT.match(x.strip())
            if m:
                exits[f.name] = int(m[2])
            m = RX_RECORD.match(x.strip())
            if m:
                rec_lines.append({"log": f.name, "key": f"{m[1]}/{m[2]}", "safe_stop": m[4]})
    pilot_done = (logs / "PILOT_DONE").is_file()
    last_start = max((d for d in (_utc(s.get("time")) for s in starts) if d), default=None)
    last_rec = max((d["mtime_utc"] for d in done), default=None)
    cur_t0 = max((d for d in (last_start, last_rec) if d), default=None)
    running = bool(todo) and not pilot_done
    cur = todo[0] if running else None
    elapsed = (now - cur_t0).total_seconds() if (cur and cur_t0) else None
    full = [d for d in done if d["complete_ops"] and _num(d["wall_s"]) and _num(d["model_s"]) and d["model_s"] > 0]
    ratio = (sum(d["wall_s"] for d in full) / sum(d["model_s"] for d in full)) if full else None
    rem_model = None
    if running and all(_num(t["model_s"]) for t in todo):
        rem_model = sum(t["model_s"] for t in todo) - min(elapsed or 0.0, todo[0]["model_s"])
    eta = {"remaining_model_h": rem_model / 3600 if rem_model is not None else None,
           "eta_model_utc": (now + timedelta(seconds=rem_model)).isoformat(timespec="minutes")
           if rem_model is not None else None, "measured_over_model": ratio, "n_full_tours_in_ratio": len(full)}
    if running and ratio is not None and all(_num(t["model_s"]) for t in todo):
        rs = sum(t["model_s"] for t in todo) * ratio - min(elapsed or 0.0, todo[0]["model_s"] * ratio)
        eta.update(remaining_scaled_h=max(rs, 0.0) / 3600,
                   eta_scaled_utc=(now + timedelta(seconds=max(rs, 0.0))).isoformat(timespec="minutes"))
    out.update({
        "state": ("ended (PILOT_DONE present; closure needs the D36 report's COMPLETE, P-188 O-2)" if pilot_done else
                  "running" if todo else "all records present, PILOT_DONE not yet written"),
        "n_trials": len(trials), "n_done": len(done), "n_ledgered": sum(d["ledgered"] for d in done),
        "starts": [{"k": s.get("k"), "time": s.get("time"), "head": str(s.get("head"))[:10],
                    "reconciled": [r.get("key") for r in s.get("reconciled") or []]} for s in starts],
        "log_exits": exits, "pilot_done": pilot_done,
        "launched_utc": starts[0].get("time") if starts else None,
        "elapsed_total_h": ((now - _utc(starts[0]["time"])).total_seconds() / 3600)
        if starts and _utc(starts[0].get("time")) else None,
        "current": None if not cur else {"id": cur["id"], "seed": cur["seed"], "since_utc":
                                         cur_t0.isoformat(timespec="seconds") if cur_t0 else None,
                                         "elapsed_h": elapsed / 3600 if elapsed is not None else None,
                                         "model_h": cur["model_s"] / 3600 if _num(cur["model_s"]) else None},
        "done": [{**d, "mtime_utc": d["mtime_utc"].isoformat(timespec="seconds")} for d in done],
        "safe_stops_so_far": [{"id": d["id"], **d["safe_stop"]} for d in done if d["safe_stop"]],
        "record_log_lines": rec_lines, "eta": eta})
    return out


def render(p: dict) -> str:
    L = [f"PR2 progress {p['now_utc']} ({p['label']})", f"  pilot {p['pilot']}", f"  state {p['state']}"]
    if "n_trials" not in p:
        return "\n".join(L)

    def h(x):
        return "-" if x is None else f"{x:.2f} h"
    L.append(f"  tours done {p['n_done']} of {p['n_trials']} (ledgered {p['n_ledgered']}); launched "
             f"{p['launched_utc']}, elapsed {h(p['elapsed_total_h'])}")
    L.append(f"  starts {[(s['k'], s['time'], s['reconciled']) for s in p['starts']]}; log exits {p['log_exits']}; "
             f"PILOT_DONE {p['pilot_done']}")
    c = p.get("current")
    if c:
        L.append(f"  current tour {c['id']} since {c['since_utc']} ({h(c['elapsed_h'])} of a {h(c['model_h'])} model)")
    for d in p["done"]:
        L.append(f"  done {d['id']}: ops {d['ops']}, wall {h(d['wall_s'] / 3600 if _num(d['wall_s']) else None)} "
                 f"(model {h(d['model_s'] / 3600 if _num(d['model_s']) else None)}), start {d['start_k']}, "
                 f"ledgered {d['ledgered']}, SAFE_STOP {d['safe_stop']}")
    L.append(f"  SAFE_STOP so far: {p['safe_stops_so_far'] or 'none'}")
    e = p["eta"]
    L.append(f"  ETA (INFERENCE, D28 model): remaining {h(e['remaining_model_h'])} -> {e['eta_model_utc']}"
             + (f"; scaled by measured/model {e['measured_over_model']:.2f} over {e['n_full_tours_in_ratio']} full "
                f"tour(s): remaining {h(e.get('remaining_scaled_h'))} -> {e.get('eta_scaled_utc')}"
                if e.get("measured_over_model") is not None else "; no full tour yet for a measured/model ratio"))
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pilot", nargs="?", type=Path, default=DEFAULT_PILOT)
    ap.add_argument("--json", action="store_true", help="print the state as JSON")
    a = ap.parse_args(argv)
    p = progress(a.pilot)
    print(json.dumps(p, indent=1, default=str) if a.json else render(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
