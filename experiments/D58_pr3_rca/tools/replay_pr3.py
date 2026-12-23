"""D58 (UNSCORED, diagnostic; PREPARED 2026-12-22, NOT RUN): a parameterised audit-only replay of ONE PR3 event
through the D41 replay machinery, the PR3 counterpart of experiments/D51_pr2_rca/replay_pr2.py (gap G-8).

DO NOT --execute while any pilot, compile or other MuJoCo job runs on this machine (one MuJoCo job at a time).
The default is a DRY RUN: it checks the arguments, prints the preset and what --execute would do, and exits. A dry run
imports nothing beyond the standard library, never loads D41's replay.py or MuJoCo, and opens no record: it reads at
most the code checkout's pilot_r3/trials.json (the committed trial list) and checks the existence of files.

replay_pr2.py fixes its presets (Q1, Q2, ... = PR2 windows). Here the event is given on the command line:
  --seed N            a PR3 seed 28163-28172 (trial id s<N>)
  --plan PATH         the plan the pilot ran for that trial, as trials.json names it (repository-relative); it must
                      equal the trial's `plan` field (D41 replay.py then also checks the plan's SHA-256 against the
                      record's plan_sha256)
  window start        --window-phase NAME (first step of that phase) or --window-time T (s)
  stop                --stop-phase-end NAME (stop before the first step after that phase ended) or --stop-time T (s)
  --tag NAME          output folder name (default P3_s<N>_<window>; must not be a D41 or D51 preset name)
The D41 machinery is used unchanged (as replay_pr2.py does): REPO, PILOT, TRIALS, REC_DIR, MANIFEST, BLOBS,
PILOT_COMMIT and PRESETS are pointed at PR3 and main() is called with --preset <tag>.

--execute (not run so far) additionally needs, else it refuses (exit 2) before D41 is loaded:
  * the PR3 marker <records>/../../../logs/PILOT_DONE (pilot_r3/logs/PILOT_DONE; existence only), or for an
    interrupted or abandoned run --run-ended <declaration of tools/post_pr3.sh --declare-ended> (run_ended.py);
    PILOT_DONE alone is no proof (ruling V8, added 2026-12-23 after start 2 was killed and before any PR3 record was
    opened): run_ended.pilot_ended also needs the highest start log's "start<k> exit N" line and no runner in /proc;
  * no live MuJoCo job of this project (run.py, run_pilot.sh, seq_tour, a replay, render or compile script) and no
    other process whose command line names mujoco or polypanda, unless --allow-concurrent P-<row> names the
    decision row that allows one (P-218 covered PR3 only); review finding 14;
  * --code: a checkout of the PR3 launch commit (--pilot-commit, 40 hex); pilot_r3/logs/HEAD_at_launch.txt must exist
    (read only after the run ended) and every `head` line in it must equal --pilot-commit (review finding 14);
  * --blobs: the PR3 commit's .py blob table (as D51's py_blobs_2276c24.tsv for PR2; made from `git ls-tree -r`);
  * the records folder, the manifest, the trial's record s<N>.json, the plan in the checkout, the git-ignored robot
    model and magnet table in the checkout (as replay_pr2.py).
Output goes to --out/<tag>/ (summary.json, audit.npz); the pilot's files are only read.

Usage (WSL):
  python -B replay_pr3.py --seed 28165 --plan <plan> --window-phase TA_t8 --stop-phase-end TURN_t8 \
      --code /mnt/c/dev/Rubiknetic_wt_pr3_code --pilot-commit <40 hex>                      (dry run)
  ... the same with --execute --blobs <tsv>   (after PR3's PILOT_DONE, one MuJoCo job at a time, free -g >= 3 GB)
Tests: test_replay_pr3.py (dry run and refusals on synthetic folders only).
The --run-ended, --allow-concurrent and HEAD_at_launch.txt rules were added 2026-12-22 after PR3 launched and before
any PR3 record was read.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAIN = Path("/mnt/c/dev/Rubiknetic")
PILOT_REL = "experiments/E9_scored_g4/pilot_r3"
PR3_RESULTS = MAIN / PILOT_REL / "run/results"
PR3_SEEDS = range(28163, 28173)                       # P-208 (2); make_trials.py PR3_SEEDS
ROBOT_REL = "third_party_cad/robot/generated/xarm7_g2_1305+.xml"                   # git-ignored (replay_pr2.py)
TABLE_REL = "experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz"  # git-ignored
RESERVED_TAGS = {"R1", "R2", "R2c", "R3", "smoke",                                 # D41 replay.py PRESETS
                 "Q1", "Q1c", "Q2", "Q2c", "Q3", "Q4"}                             # D51 replay_pr2(_t2).py
PHASE_RE = re.compile(r"^[A-Za-z0-9_]+(#[0-9]+)?$")
TAG_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
OWN_JOBS_RE = re.compile(r"(^|[ /])run\.py( |$)|run_pilot\.sh|seq_tour|replay[A-Za-z0-9_]*\.py|render[A-Za-z0-9_]*\.py"
                         r"|compile[A-Za-z0-9_]*\.py")
OTHER_MUJOCO_RE = re.compile(r"mujoco|polypanda", re.I)


class Refused(Exception):
    pass


def build_preset(seed: int, window_phase: str | None, window_time: float | None,
                 stop_phase_end: str | None, stop_time: float | None) -> dict:
    """D41 preset dict for one PR3 event (pure; unit-tested)."""
    if seed not in PR3_SEEDS:
        raise Refused(f"seed {seed} is not a PR3 seed {PR3_SEEDS[0]}-{PR3_SEEDS[-1]}")
    if (window_phase is None) == (window_time is None):
        raise Refused("give exactly one of --window-phase and --window-time")
    if (stop_phase_end is None) == (stop_time is None):
        raise Refused("give exactly one of --stop-phase-end and --stop-time")
    for name in (window_phase, stop_phase_end):
        if name is not None and not PHASE_RE.match(name):
            raise Refused(f"phase name {name!r} is not of the form NAME or NAME#k")
    for t in (window_time, stop_time):
        if t is not None and not t >= 0:
            raise Refused(f"time {t} must be >= 0")
    if window_time is not None and stop_time is not None and stop_time <= window_time:
        raise Refused(f"--stop-time {stop_time} is not after --window-time {window_time}")
    cfg = {"tid": f"s{seed}"}
    if window_phase is not None:
        cfg["window_phase"] = window_phase
    else:
        cfg["window_time"] = float(window_time)
    if stop_phase_end is not None:
        cfg["stop_phase_end"] = stop_phase_end
    else:
        cfg["stop_time"] = float(stop_time)
    return cfg


def default_tag(cfg: dict) -> str:
    w = cfg.get("window_phase") or f"t{cfg['window_time']:g}"
    return f"P3_{cfg['tid']}_{w.replace('#', '-')}"


def check_tag(tag: str) -> str:
    if tag in RESERVED_TAGS:
        raise Refused(f"tag {tag!r} is a D41/D51 preset name")
    if not TAG_RE.match(tag):
        raise Refused(f"tag {tag!r}: letters, digits, '_', '.', '-' only")
    return tag


def check_plan(trials_json: Path, tid: str, seed: int, plan: str) -> dict:
    """The trials.json entry for tid; refuses unless its seed and plan match the arguments."""
    doc = json.loads(trials_json.read_text())
    rows = [t for t in doc.get("trials", []) if t.get("tid") == tid]
    if len(rows) != 1:
        raise Refused(f"{trials_json} has {len(rows)} entries for {tid}")
    t = rows[0]
    if t.get("seed") != seed:
        raise Refused(f"{trials_json}: {tid} has seed {t.get('seed')}, not {seed}")
    if Path(t.get("plan", "")).as_posix() != Path(plan).as_posix():
        raise Refused(f"--plan {plan} differs from the trial's plan {t.get('plan')}")
    if t.get("exp") not in (None, "PR3"):
        raise Refused(f"{trials_json}: {tid} belongs to experiment {t.get('exp')!r}, not PR3")
    return t


def marker_for(records: Path) -> Path:
    """pilot_r3/logs/PILOT_DONE for a records folder <...>/pilot_r3/run/results/PR3 (fixed; not overridable)."""
    parts = records.parts
    if "pilot_r3" not in parts:
        raise Refused(f"records folder {records} is not under a pilot_r3/ folder")
    i = len(parts) - 1 - parts[::-1].index("pilot_r3")
    return Path(*parts[:i + 1]) / "logs" / "PILOT_DONE"


def plan_run(a) -> dict:
    """Everything a dry run checks and reports (no record or D41 file is opened)."""
    cfg = build_preset(a.seed, a.window_phase, a.window_time, a.stop_phase_end, a.stop_time)
    tag = check_tag(a.tag or default_tag(cfg))
    if not re.fullmatch(r"[0-9a-f]{40}", a.pilot_commit or ""):
        raise Refused("--pilot-commit must be the PR3 launch commit, 40 lowercase hex digits")
    records = Path(a.records)
    marker = marker_for(records)
    out = Path(a.out)
    if {"pilot_r2", "pilot_r3"} & set(out.parts):
        raise Refused(f"--out {out} lies under pilot_r2/ or pilot_r3/")
    plan = Path(a.plan)
    if plan.is_absolute() or ".." in plan.parts:
        raise Refused(f"--plan {a.plan} must be repository-relative (as trials.json names it)")
    code = Path(a.code) if a.code else None
    trial = None
    trials_json = code / PILOT_REL / "trials.json" if code else None
    if trials_json is not None and trials_json.exists():
        trial = check_plan(trials_json, cfg["tid"], a.seed, a.plan)
    return {"preset": {tag: cfg}, "tag": tag, "seed": a.seed, "plan": plan.as_posix(),
            "code": str(code) if code else None, "pilot_commit": a.pilot_commit,
            "records": str(records), "manifest": str(a.manifest), "marker": str(marker),
            "marker_exists": marker.exists(), "trials_json": str(trials_json) if trials_json else None,
            "plan_matches_trials_json": None if trial is None else True,
            "d41_module_paths": {"REPO": str(code) if code else None,
                                 "PILOT": str(code / PILOT_REL) if code else None,
                                 "TRIALS": str(trials_json) if trials_json else None,
                                 "REC_DIR": str(records), "MANIFEST": str(a.manifest),
                                 "BLOBS": a.blobs, "PILOT_COMMIT": a.pilot_commit[:7], "PRESETS": {tag: cfg}},
            "d41_argv": ["--preset", tag, "--out", str(out), "--min-free-gb", a.min_free_gb],
            "out_folder": str(out / tag)}


def execute_checks(a, info: dict, ps_cmd: list[str], proc="/proc") -> None:
    """The extra refusals of --execute (before D41 is loaded)."""
    marker = Path(info["marker"])
    if marker.exists() and not a.run_ended:           # ruling V8: PILOT_DONE stays from an earlier start
        sys.path.insert(0, str(HERE))
        import run_ended
        ok, why = run_ended.pilot_ended(marker.parent, proc)
        if not ok:
            raise Refused(f"{marker} exists but PR3 has not ended (ruling V8): {why}")
    else:
        if not a.run_ended:                           # (a declaration also covers a dead start, V8 review H2)
            raise Refused(f"{marker} does not exist: PR3 has not ended (an interrupted or abandoned run: --run-ended)")
        sys.path.insert(0, str(HERE))
        import run_ended
        try:
            d = run_ended.check(a.run_ended, marker.parent)   # the marker's logs folder (second review, finding 2)
        except run_ended.NotDeclared as e:
            raise Refused(f"--run-ended is not valid ({marker} {'exists' if marker.exists() else 'does not exist'}): "
                          f"{e}") from None
        print(run_ended.describe(d, a.run_ended), file=sys.stderr)
    if a.allow_concurrent is not None and not re.fullmatch(r"P-\d{3,}", a.allow_concurrent):
        raise Refused(f"--allow-concurrent needs a decision-log row P-<n>, got {a.allow_concurrent!r}")
    if a.allow_concurrent is not None:                # second review, finding 2: the row must exist in the log
        sys.path.insert(0, str(HERE))
        import run_ended
        if not run_ended.row_exists(a.allow_concurrent, marker.parent):
            raise Refused(f"--allow-concurrent {a.allow_concurrent}: no such row in "
                          f"{run_ended.decision_log(marker.parent)}")
    psr = subprocess.run(ps_cmd, capture_output=True, text=True)
    if psr.returncode != 0 or not psr.stdout.strip():  # second review, finding 8: a failed ps is not "nothing running"
        raise Refused(f"the process list could not be read ({' '.join(ps_cmd)}: exit {psr.returncode})")
    rows = [x for x in psr.stdout.splitlines()[1:] if x.split()]
    parent = {x.split()[0]: (x.split() + ["", ""])[1] for x in rows}
    me, p = set(), str(os.getpid())
    while p and p not in me:                          # this process and its ancestors (wrappers) are not other jobs
        me.add(p)
        p = parent.get(p, "")
    me.add(str(os.getppid()))
    ps = [x for x in rows if x.split()[0] not in me]
    alive = [x for x in ps if OWN_JOBS_RE.search(x)]
    if alive:
        raise Refused("a MuJoCo job of this project (run.py / run_pilot.sh / seq_tour / replay / render / compile) "
                      "is alive:\n" + "\n".join(alive))
    other = [x for x in ps if OTHER_MUJOCO_RE.search(x)]
    if other and not a.allow_concurrent:
        raise Refused("another MuJoCo job is alive (one MuJoCo job at a time; P-218 allowed this for PR3 only; give "
                      "--allow-concurrent P-<row> if a decision row allows it):\n" + "\n".join(other))
    if not a.code:
        raise Refused("--execute needs --code (a checkout of the PR3 launch commit)")
    if not a.blobs:
        raise Refused("--execute needs --blobs (the PR3 commit's .py blob table)")
    if info["plan_matches_trials_json"] is not True:
        raise Refused(f"{info['trials_json']} not found in the checkout: the trial and plan cannot be checked")
    head_file = marker.parent / "HEAD_at_launch.txt"
    if not head_file.exists():
        raise Refused(f"{head_file} does not exist: the launch commit cannot be checked")
    heads = [(ln.split() + [""])[1] for ln in head_file.read_text().splitlines() if ln.startswith("head ")]
    if not heads:
        raise Refused(f"{head_file} has no `head` line")
    bad = [h for h in heads if h != a.pilot_commit]
    if bad:
        raise Refused(f"--pilot-commit {a.pilot_commit} differs from {head_file}: {bad}")
    code = Path(a.code)
    for p in (code / "experiments/D41_rca_replay/replay.py", Path(a.records), Path(a.manifest), Path(a.blobs),
              Path(a.records) / f"s{a.seed}.json", code / a.plan, code / ROBOT_REL, code / TABLE_REL):
        if not p.exists():
            raise Refused(f"{p} not found")
    if (Path(a.out) / info["tag"]).exists():
        raise Refused(f"{Path(a.out) / info['tag']} exists (outputs are never overwritten)")


def execute(a, info: dict) -> int:                    # pragma: no cover  (never run in tests; loads MuJoCo)
    code = Path(a.code).resolve()
    replay_py = code / "experiments" / "D41_rca_replay" / "replay.py"
    spec = importlib.util.spec_from_file_location("d41_replay", replay_py)
    R = importlib.util.module_from_spec(spec)
    sys.modules["d41_replay"] = R
    spec.loader.exec_module(R)
    R.REPO = code
    R.PILOT = code / PILOT_REL
    R.TRIALS = R.PILOT / "trials.json"
    R.REC_DIR = Path(a.records)
    R.MANIFEST = Path(a.manifest)
    R.BLOBS = Path(a.blobs)
    R.PILOT_COMMIT = a.pilot_commit[:7]
    R.PRESETS = dict(info["preset"])
    Path(a.out).mkdir(parents=True, exist_ok=True)
    sys.argv = [str(replay_py), *info["d41_argv"]]
    return R.main()


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--plan", required=True, help="repository-relative plan path, as the trial's trials.json entry")
    ap.add_argument("--window-phase")
    ap.add_argument("--window-time", type=float)
    ap.add_argument("--stop-phase-end")
    ap.add_argument("--stop-time", type=float)
    ap.add_argument("--tag")
    ap.add_argument("--code", help="checkout of the PR3 launch commit (detached worktree)")
    ap.add_argument("--pilot-commit", required=True, help="PR3 launch commit (40 hex)")
    ap.add_argument("--blobs", help="the PR3 commit's .py blob table (needed by --execute)")
    ap.add_argument("--records", default=str(PR3_RESULTS / "PR3"), help="PR3 record folder (read only)")
    ap.add_argument("--manifest", default=str(PR3_RESULTS / "MANIFEST.json"), help="PR3 manifest (read only)")
    ap.add_argument("--out", default=str(HERE / "out" / "replay"))
    ap.add_argument("--min-free-gb", default="3.0")
    ap.add_argument("--execute", action="store_true", help="run the replay (default: dry run)")
    ap.add_argument("--run-ended", help="the run-ended declaration (interrupted or abandoned PR3, no PILOT_DONE)")
    ap.add_argument("--allow-concurrent", help="decision-log row allowing another MuJoCo job (P-<n>)")
    return ap


def main(argv=None, ps_cmd=("ps", "-eo", "pid,ppid,args"), proc="/proc") -> int:
    a = parser().parse_args(argv)
    try:
        info = plan_run(a)
        if a.execute:
            execute_checks(a, info, list(ps_cmd), proc)
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(json.dumps({"mode": "execute" if a.execute else "dry-run", **info}, indent=1))
    if not a.execute:
        print("DRY RUN: nothing was loaded or run (give --execute after PR3's PILOT_DONE to replay)")
        return 0
    return execute(a, info)                           # pragma: no cover


if __name__ == "__main__":
    sys.exit(main() or 0)
