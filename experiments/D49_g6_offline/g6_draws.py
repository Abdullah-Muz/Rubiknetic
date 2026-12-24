"""D49 G6 skipped-draw rule checked by code (review R4; UNSCORED; DRAFT PROPOSAL; NOT IN FORCE).

Draft §3.3 items 3-5 / decision G-8: a trial with seed s takes draw d(s, r) = s + offset + 1000 r, r = 0 first; a draw
that cannot be solved, planned, compiled or that fails the G6 post-compile gate is listed in ``skipped_draws`` and the
trial takes r + 1, "so plan selection depends on compile outcome only through this listed rule". Before this module
nothing checked that rule (R4): ``skipped_draws`` was free input copied into the manifest. ``skipped_draw_problems``
checks it against hashed evidence; the runner refuses a start on any problem (``g6_exec.load_g6_trials``) and the
verdict makes the run INVALID (``g6_integrity``).

Trials document additions (``PROPOSAL``):
  "compile_summaries": [{"path": repo-relative g6_compile.py summary JSON, "sha256": its SHA-256}, ...]
  "skipped_draws": [{"seed", "r", "draw_seed", "reason", "evidence": {...}}, ...]
Reasons (SKIP_REASONS) and the evidence each needs (``FACT``: what the code checks):
  solver_failed     evidence {"spec", "spec_sha256"}: a plan spec file with that SHA-256 whose g6 block names this
                    seed, r and draw and has status SOLVER_FAILED (g6_pipeline.build_plan_spec);
  planner_failure   the same with status PLANNER_FAILURE, or evidence {"compile_summary"}: the draw's summary record
                    failed with kind "graph" (no plan over the allowed edges);
  compile_failure   evidence {"compile_summary"}: a registered summary whose record for this draw has a compile
                    failure of a kind other than "graph" and other than COMPILE_FAIL_KINDS_NOT_PERMITTED;
  g6_gate_failure   evidence {"compile_summary"}: the draw compiled (fail null) and is in the summary's
                    g6_gates_failed list.
Further checks: every compile summary listed exists with its SHA-256 and maps meta.seeds[j] to its record j; no draw
appears in more than one registered summary (a re-compile could turn a failure into a success); a draw listed as
skipped never compiled cleanly in a registered summary; every trial's own draw compiled cleanly in exactly one
registered summary; each skipped entry names a trial's seed, an r below that trial's r, and the draw the trial's rule
gives; every r' < r of every trial is listed exactly once; r <= MAX_R; skipped / all draws <= SKIP_STOP_FRACTION
(scored: a problem, the pre-registration does not freeze; smoke: a warning).

Open decisions (brief G-8; values are the draft's proposals, not decided): MAX_R = 5 (PH-24), SKIP_STOP_FRACTION =
0.05 (PH-13). STRICT DEFAULT (no decision yet; G-8): a compile harness exception (kind "harness") is not a permitted
skip reason -- it says nothing about the draw, and allowing it would let a re-try decide which draw is kept.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_pipeline as PIPE  # noqa: E402

SKIP_REASONS = ("solver_failed", "planner_failure", "compile_failure", "g6_gate_failure")
SPEC_STATUS = {"solver_failed": "SOLVER_FAILED", "planner_failure": "PLANNER_FAILURE"}
COMPILE_FAIL_KINDS_NOT_PERMITTED = ("harness",)      # strict default (G-8 open)
MAX_R = 5                                            # PH-24 proposal (G-8 open)
SKIP_STOP_FRACTION = 0.05                            # PH-13 proposal (G-8 open)


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def load_summaries(doc: dict, base: Path) -> tuple[dict, list[str]]:
    """{draw: [(summary path, record or None, gate_failed)]} from the registered compile summaries, and problems."""
    probs: list[str] = []
    by_draw: dict = {}
    lst = doc.get("compile_summaries")
    if not isinstance(lst, list):
        return {}, ["trials file: compile_summaries must be a list of {path, sha256} (empty if none)"]
    for i, e in enumerate(lst):
        if not (isinstance(e, dict) and isinstance(e.get("path"), str) and isinstance(e.get("sha256"), str)):
            probs.append(f"compile summary {i}: not {{path, sha256}}")
            continue
        try:
            data = (Path(base) / e["path"]).read_bytes()
        except OSError as ex:
            probs.append(f"compile summary {e['path']} unreadable ({type(ex).__name__})")
            continue
        if _sha(data) != e["sha256"]:
            probs.append(f"compile summary SHA-256 differs from the trials file: {e['path']}")
            continue
        try:
            s = json.loads(data); probs += summary_data_problems(e["path"], s)  # noqa: E702
            seeds = s["meta"]["seeds"]
            recs = {r["j"]: r for r in s["records"]}
            gate_failed = {str(x) for x in s.get("g6_gates_failed") or []}
        except (ValueError, KeyError, TypeError):
            probs.append(f"compile summary {e['path']}: not a g6_compile summary (meta.seeds, records[j])")
            continue
        if sorted(recs) != list(range(len(seeds))):
            probs.append(f"compile summary {e['path']}: records j {sorted(recs)} do not match meta.seeds")
            continue
        for j, d in enumerate(seeds):
            by_draw.setdefault(d, []).append((e["path"], recs[j], str(d) in gate_failed))
    for d, hits in by_draw.items():
        if len(hits) > 1:
            probs.append(f"draw {d} appears in {len(hits)} compile summaries {[h[0] for h in hits]} (a re-compile "
                         "could turn a failure into a success)")
    return by_draw, probs


def clean(hit) -> bool:
    """A summary hit (path, record, gate_failed) compiled with no failure and passed the G6 gate."""
    return hit[1].get("fail") is None and not hit[2]


def evidence_problems(s: dict, by_draw: dict, base: Path, tag: str) -> list[str]:
    reason, ev, d = s.get("reason"), s.get("evidence"), s.get("draw_seed")
    if not isinstance(ev, dict):
        return [f"{tag}: no evidence of its reason {reason!r}"]
    hits = by_draw.get(d, [])
    if any(clean(h) for h in hits):
        return [f"{tag}: draw {d} compiled cleanly and passed the G6 gate in {[h[0] for h in hits if clean(h)]}, "
                "yet it is listed as skipped"]
    if "spec" in ev:
        if reason not in SPEC_STATUS:
            return [f"{tag}: a plan spec is no evidence for {reason!r}"]
        try:
            data = (Path(base) / ev["spec"]).read_bytes()
        except (OSError, TypeError) as ex:
            return [f"{tag}: evidence spec unreadable ({type(ex).__name__})"]
        if _sha(data) != ev.get("spec_sha256"):
            return [f"{tag}: evidence spec SHA-256 differs from spec_sha256"]
        try:
            g = json.loads(data).get("g6") or {}
        except (ValueError, AttributeError):
            return [f"{tag}: evidence spec does not parse"]
        bad = [k for k, v in (("trial_seed", s.get("seed")), ("r", s.get("r")), ("draw_seed", d)) if g.get(k) != v]
        if bad:
            return [f"{tag}: evidence spec {bad} differ from the skipped draw"]
        if g.get("status") != SPEC_STATUS[reason]:
            return [f"{tag}: evidence spec status {g.get('status')!r} != {SPEC_STATUS[reason]!r}"]
        return []
    path = ev.get("compile_summary")
    mine = [h for h in hits if h[0] == path]
    if not mine:
        return [f"{tag}: draw {d} is not in the registered compile summary {path!r}"]
    _p, rec, gate_failed = mine[0]
    fail = rec.get("fail")
    kind = fail.get("kind") if isinstance(fail, dict) else None
    if reason == "planner_failure" and kind == "graph":
        return []
    if reason == "compile_failure" and fail is not None and kind != "graph":
        if kind in COMPILE_FAIL_KINDS_NOT_PERMITTED:
            return [f"{tag}: compile failure kind {kind!r} is not a permitted skip reason (strict default, G-8)"]
        return []
    if reason == "g6_gate_failure" and fail is None and gate_failed:
        return []
    return [f"{tag}: the summary {path!r} does not show {reason!r} for draw {d} (fail {fail!r}, gate failed "
            f"{gate_failed})"]


def skipped_draw_problems(doc: dict, base: Path, mode: str | None = None) -> tuple[list[str], list[str]]:
    """(problems, warnings) of the skipped-draw rule on a trials document (or a manifest with the same fields)."""
    mode = mode or doc.get("mode")
    probs, warns = [], []
    by_draw, p = load_summaries(doc, base)
    probs += p
    trials = [t for t in doc.get("trials") or [] if isinstance(t, dict)]
    by_seed = {t.get("seed"): t for t in trials}
    for t in trials:
        if not _int(t.get("r")) or not 0 <= t["r"] <= MAX_R:
            probs.append(f"{t.get('tid')}: r = {t.get('r')!r} outside 0..{MAX_R} (PH-24; the draft's stop rule)")
        hits = by_draw.get(t.get("draw_seed"), [])
        if doc.get("start_source") != "camera" and (len(hits) != 1 or not clean(hits[0])):      # a camera list is compiled after its reading
            probs.append(f"{t.get('tid')}: its draw {t.get('draw_seed')} did not compile cleanly in exactly one "
                         f"registered compile summary ({len(hits)} found)")
    skipped = doc.get("skipped_draws")
    if not isinstance(skipped, list):
        return probs + ["skipped_draws must be a list (empty if none)"], warns
    listed: dict = {}
    for i, s in enumerate(skipped):
        tag = f"skipped draw {i}"
        if not (isinstance(s, dict) and _int(s.get("seed")) and _int(s.get("r")) and _int(s.get("draw_seed"))
                and isinstance(s.get("reason"), str)):
            probs.append(f"{tag} {s!r}: not {{seed, r, draw_seed, reason, evidence}}")
            continue
        tag = f"skipped draw {i} (seed {s['seed']}, r {s['r']})"
        if s["reason"] not in SKIP_REASONS:
            probs.append(f"{tag}: reason {s['reason']!r} is not a permitted skip reason {SKIP_REASONS}")
            continue
        t = by_seed.get(s["seed"])
        if t is None:
            probs.append(f"{tag}: no trial has seed {s['seed']}")
            continue
        if not 0 <= s["r"] < (t.get("r") if _int(t.get("r")) else 0):
            probs.append(f"{tag}: r is not below its trial's r = {t.get('r')}")
        try:
            want = PIPE.DrawRule(**t["draw_rule"]).draw_seed(s["seed"], s["r"])
        except (TypeError, ValueError, KeyError) as e:
            probs.append(f"{tag}: trial draw rule unusable ({e})")
            continue
        if s["draw_seed"] != want:
            probs.append(f"{tag}: draw_seed {s['draw_seed']} != the trial's rule value {want}")
            continue
        if (s["seed"], s["r"]) in listed:
            probs.append(f"{tag}: listed twice")
        listed[(s["seed"], s["r"])] = s
        probs += evidence_problems(s, by_draw, base, tag)
    for t in trials:
        r = t.get("r") if _int(t.get("r")) else 0
        miss = [x for x in range(r) if (t.get("seed"), x) not in listed]
        if miss:
            probs.append(f"{t.get('tid')}: draws r = {miss} before its draw r = {r} are not listed in skipped_draws")
    n = len(trials) + len(skipped)
    if n and len(skipped) / n > SKIP_STOP_FRACTION:
        msg = (f"{len(skipped)} of {n} draws skipped ({len(skipped) / n:.1%} > {SKIP_STOP_FRACTION:.0%}, PH-13): the "
               "pre-registration does not freeze (draft §3.3 item 5)")
        (probs if mode == "scored" else warns).append(msg)
    return probs, warns


# ---- the planner's data files (2026-12-24) ------------------------------------------------------------------------------------------------
# SHA-256 with line ends as LF, the values the long planner pins too (D61 pinned_files.py, 80babf9f). Another file means another planner: that needs a decision.
PLANNER_DATA = {
    "experiments/D22_face_reach/results/reach.json": "dbb0487d56293899778700a963515e0a15bd6591f927ac128ffe783cd8efdcb2",
    "experiments/D22_face_reach/results/graph.json": "444b7c53b46f11bdd38562b902496decd11086d8fd470b47480a88e400492e28",
    "experiments/D28_g4_planner/results/coverage_coax_L6.json": "65149d0ba7a2594be9cb33ca546addc025dfa440087be6dfc9ebd3e4e7c18bed"}
PLANNER_DATA_FIELD = "planner_data_sha256"           # in the compile summary (measured after the last plan), in the list and in the manifest of a run
DATA_ROOT = PIPE.RO.REPO


def planner_data_now(root: Path | None = None) -> dict:
    out = {}
    for f in PLANNER_DATA:
        p = Path(root if root is not None else DATA_ROOT) / f
        out[f] = _sha(p.read_bytes().replace(b"\r\n", b"\n")) if p.is_file() else "missing"
    return out


def summary_data_problems(path: str, summary: dict) -> list[str]:
    if isinstance(summary, dict) and isinstance(summary.get("meta"), dict) and summary["meta"].get(PLANNER_DATA_FIELD) == PLANNER_DATA:
        return []
    return [f"compile summary {path}: it was not compiled with the pinned data files of the planner"]


def planner_data_problems(doc: dict | None = None) -> list[str]:
    """Of the files on disk now and, with ``doc`` (a list or a manifest), of the values in it. A camera list needs none: its plans are made after the reading."""
    now = planner_data_now()
    p = [f"data file of the planner is not the pinned one: {f}" for f in PLANNER_DATA if now[f] != PLANNER_DATA[f]]
    if doc is not None and (PLANNER_DATA_FIELD in doc or doc.get("start_source") != "camera") and doc.get(PLANNER_DATA_FIELD) != PLANNER_DATA:
        p.append(f"{PLANNER_DATA_FIELD} is missing or not the pinned one")
    return p
