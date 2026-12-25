"""Builds the registered trial list of stage S or stage R (draft v3.1; UNSCORED; NOT IN FORCE; approves no run).

  g6_registered_list.py --stage S --choices P-NNN --out S.json [--base DIR]
  g6_registered_list.py --stage R --choices P-NNN --stage-s-list S.json --out R.json [--base DIR]
  route "paper" only: --specs A.json,B.json,... --summary SUMMARY.json --plans DIR --gaps GAPS.json   (compiled plans, no redraws)
  --preview: writes the list as far as it is known, with every missing item marked; no program can start such a file

It decides nothing. What the draft fixes is written here with its section. What the draft leaves open is read from ONE decision-log row of the
user, in the words of ``CHOICES`` (``CHOICE_WORDS``). The settings and the hold are those of the preparation solves, from the go result: a registered
start compares them anyway. A list is written only if nothing is missing; otherwise every missing item is named and nothing is written.
The same inputs give the same bytes: no time, no path of this machine, no random name.

Route "camera" (draft §3.1; V3-1, recommended, the user answers): the list holds the draws, the seeds and the scrambles, but no solution and no plan (§3.2). The runner accepts such a
list, but no real start gets through before G5 has delivered its parts (``g6_camera_g5.py``) and is signed off. Route "paper" (the design of draft v2, which cannot close G6): every solve has its compiled plan.
``g6_list_check.py`` checks the finished file without any of this code.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import d53_common as C
import gap_check as GAP  # noqa: E402
import g6_camera_start as CS  # noqa: E402
import g6_exec as GX  # noqa: E402
import g6_go as GO  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_pipeline as PIPE  # noqa: E402
import g6_runner as RN  # noqa: E402
import s1_trial_list as TL  # noqa: E402
import seed_audit as SA  # noqa: E402

BLOCK_TAG = "G6-registered-52200"                       # draft v2 §3.4: registered seeds 52200-52999
KIND = {"S": "random_moves", "R": "uniform_state"}      # draft v2 §3.1: ten-move scrambles; random states
CHOICES = re.compile(
    r"registered lists: route (?P<route>camera|paper); block (?P<block>[A-Za-z0-9-]+); "
    r"stage S (?P<n_S>\d+) solves from seed (?P<first_S>\d+), names (?P<name_S>[A-Za-z0-9-]+)_SEED; "
    r"stage R (?P<n_R>\d+) solves from seed (?P<first_R>\d+), names (?P<name_R>[A-Za-z0-9-]+)_SEED; "
    r"in the order of the seeds; caps (?P<cap_S>\d+) h and (?P<cap_R>\d+) h; marks (?P<mark_S>\d+) h and (?P<mark_R>\d+) h; "
    r"memory (?P<mem>\d+) GB; disk (?P<disk>\d+) GB")
CHOICE_WORDS = ("registered lists: route ROUTE; block NAME; stage S N solves from seed SEED, names NAME_SEED; stage R N solves from seed SEED, names NAME_SEED; "
                "in the order of the seeds; caps N h and N h; marks N h and N h; memory N GB; disk N GB")
MISSING = "<<MISSING>>"


def rule_of(stage: str) -> dict:
    """Draft v2 §3.1 (ten moves), §3.3 (draw = seed + 700000 + 1000 r)."""
    return {"kind": KIND[stage], "offset": C.DRAW_OFFSET, "length": C.L_S if stage == "S" else None, "step": C.DRAW_STEP}


signed_off = C.signed_off                                # in d53_common.py (pinned): the start of a camera list asks the same question


def read_choices(texts, pid) -> tuple[dict | None, list[str]]:
    """The open values from the user's row. A row of the standing approval is not enough (``C.approval_problems``)."""
    probs, row, _ = C.approval_problems(texts, pid)
    hits = list(CHOICES.finditer(row or ""))
    if len(hits) != 1:
        probs.append(f"decision-log row {pid} does not state the open values once in the words: {CHOICE_WORDS}")
    if probs:
        return None, probs
    ch = {k: int(v) if v.isdigit() else v for k, v in hits[0].groupdict().items()}
    ch["block"], ch["row"] = str(ch["block"]), pid
    seeds = {s: range(ch[f"first_{s}"], ch[f"first_{s}"] + ch[f"n_{s}"]) for s in "SR"}
    if not all(SA.own_block_tags(x) == {BLOCK_TAG} for s in "SR" for x in seeds[s]):
        probs.append("a seed is outside the registered seeds 52200-52999 (draft v2 §3.4)")
    if not (seeds["S"].stop == seeds["R"].start or seeds["R"].stop == seeds["S"].start):
        probs.append("the seeds of S and R must be disjoint and contiguous (draft v2 §3.4)")
    if ch["name_S"] == ch["name_R"]:
        probs.append("stages S and R need different names")
    return ({**ch, "seeds_S": list(seeds["S"]), "seeds_R": list(seeds["R"])} if not probs else None), probs


def go_result(reg_path: Path) -> tuple[dict | None, str | None, list[str]]:
    """(result, its SHA-256, preparation runs after it) of the last set, from the attempt registry and the file it names."""
    lines = GI.read_registry(Path(reg_path))
    cur = GO.sets(lines)[-1]
    line = GO.result_of(cur)
    if line is None:
        return None, None, []
    try:
        data = Path(reg_path).with_name(str(line["file"])).read_bytes()
        if C.sha256_bytes(data) != line["result_sha256"]:
            return None, None, []
        after = [x["attempt_id"] for x in GO.preparation_runs(cur["lines"][cur["lines"].index(line) + 1:])]
        return json.loads(data), line["result_sha256"], after
    except (OSError, ValueError, KeyError):
        return None, None, []


def config(stage: str, ch: dict | None, go: dict | None, sha: str | None, after: list[str]) -> dict:
    """Settings of the preparation solves, plus the values of the row."""
    cfg = {q: (go["system"]["settings"].get(q) if go else MISSING) for q in GO.SETTINGS}
    val = (lambda k: ch[k]) if ch else (lambda k: MISSING)
    cfg.update(go_result_sha256=sha or MISSING, compute_cap_h=val(f"cap_{stage}"), per_solve_wall_cap_h=val(f"mark_{stage}"), min_free_mem_gb=val("mem"),
               min_free_disk_gb=val("disk"), seed_ranges=[[ch[f"seeds_{stage}"][0], ch[f"seeds_{stage}"][-1]]] if ch else MISSING)
    return {**cfg, "runs_after_go": after} if after else cfg


def camera_trials(stage: str, ch: dict, hold: str) -> list[dict]:
    """Draws and scrambles only (draft §3.2); r = 0, no redraws."""
    rule = PIPE.DrawRule(**rule_of(stage))
    out = []
    for s in ch[f"seeds_{stage}"]:
        sc = PIPE.make_scramble(rule, rule.draw_seed(s))
        out.append({"exp": ch[f"name_{stage}"], "tid": f"{ch[f'name_{stage}']}_{s}", "seed": s, "hold": hold, "scored": True,
                    "draw_rule": rule_of(stage), "draw_seed": rule.draw_seed(s), "r": 0,
                    "scramble": {"cubie": sc["cubie"], "moves": sc["moves"]}, **dict.fromkeys(CS.AFTER_READING)})
    return out


def gap_problems(gaps: Path, trials: list[dict], summary: Path, hold: str, base: Path) -> tuple[list[str], list[str]]:
    """(problems, places below a limit): no list is registered over a plan that touches, comes nearer than 5 mm, or was not measured (GAP_RULE_PROPOSAL_2026-12-24.md). The result file is not believed:
    it must come from the tools of today, for plans that count, with this compile summary as its list; and every word is worked out again from its rows and the plan itself."""
    try:
        d, made = GAP.read_plan(Path(gaps).read_bytes()), json.loads(Path(summary).read_text(encoding="utf-8"))      # a name given twice is an error
        report = GAP.tool("clearance_report")
        p = [f"gaps: {w}" for w, ok in (("made with other measuring programs", d["tools"] == GAP.TOOLS), ("not finished", d["complete"] is True), (f"not measured for hold {hold}", d["hold"] == hold),
                                       ("not made with --counted", d["counted"] is True)) if not ok] + [f"gaps: check of the check: {x}" for x in GAP.test_problems(d["check_of_the_check"])]
        if not any(x["sha256"] == C.sha256_file(summary) and GAP.COMMIT.fullmatch(str(x["commit"])) for x in d["known"]):
            p.append("gaps: the list they were made with is not this compile summary, or it names no commit")
        p += [f"gaps: {x}" for x in GAP.made_with_problems(d.get("made_with"), made, C.REPO)]
        by, below, compiled = {}, [], set((made.get("plan_files_sha256") or {}).values())
        for r in d["plans"].values():
            by.setdefault(r["sha256"], []).append(r)
        for t in trials:
            if len(by.get(t["plan_sha256"], [])) != 1:
                p.append(f"{t['tid']}: NOT_MEASURED: its plan is " + ("not in" if t["plan_sha256"] not in by else "more than once in") + f" {Path(gaps).name}")
                continue
            (r,) = by[t["plan_sha256"]]
            if t["plan_sha256"] not in compiled:
                p.append(f"{t['tid']}: NOT_MEASURED: the compile summary does not name this plan")
                continue
            plan = GAP.read_plan((Path(base) / t["plan"]).read_bytes())
            why = list(r["not_measured"]) + GAP.whole(plan) + ([] if plan["meta"]["moves"] == t["solution"] else ["made for another cube"])
            again = GAP.judge(plan["ops"], r["rows"], hold, report)
            state = GAP.NOT_MEASURED if why and again["state"] != GAP.TOUCHES else again["state"]
            if state not in (GAP.OK, GAP.BELOW):
                p.append(f"{t['tid']}: {state}: " + "; ".join([f"operation {x['operation']}, {x['path']}, {x['real_mm']:.1f} mm" for x in again["touches"] + again["near"]][:3] + (why + again["not_measured"])[:3]))
            elif state != r["state"]:
                p.append(f"{t['tid']}: NOT_MEASURED: the file says {r['state']}, its own rows give {state}")
            below += [f"{t['tid']}: operation {x['operation']}, {x['path']}, {x['real_mm']:.1f} mm (limit {x['limit_mm']:g})" for x in again["below"]]
        return p, below
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError, StopIteration) as e:
        return [f"gaps: {gaps} cannot be used ({type(e).__name__}: {e})"[:300]], []


def gap_record(gaps: Path, trials: list[dict]) -> dict:
    """What the list says about its gaps, under the list's own hash (review 27331c66, G1): the file, and the word of every plan. Asked for only after ``gap_problems`` found nothing."""
    raw = Path(gaps).read_bytes()
    words = {r["sha256"]: r["state"] for r in GAP.read_plan(raw)["plans"].values()}
    return {"file": Path(gaps).name, "sha256": C.sha256_bytes(raw), "words": {t["tid"]: words[t["plan_sha256"]] for t in trials}}


def paper_trials(stage: str, ch: dict, hold: str, cfg: dict, base: Path, paper: dict) -> tuple[list, list, list[str]]:
    """(trials, compile summaries, problems): checked by the builder of the preparation lists, then marked as registered."""
    if not all(paper.get(k) for k in ("specs", "summary", "plans", "gaps")):
        return [], [], ["route paper needs --specs, --summary and --plans (compiled plans; draft v2 §3.3), and --gaps (their measured gaps)"]
    try:
        doc, _ = TL.build(paper["specs"], paper["summary"], paper["plans"], base, exp=ch[f"name_{stage}"], tid_prefix=ch[f"name_{stage}"],
                          config_over={**cfg, "compute_cap_h": 1e6}, seed_check="none")
    except TL.BuildError as e:
        return [], [], [f"compiled plans: {p}" for p in e.args[0]]
    probs, trials = [], sorted(doc["trials"], key=lambda t: t["seed"])
    want = rule_of(stage)
    if [t["seed"] for t in trials] != ch[f"seeds_{stage}"]:
        probs.append(f"the plans are not those of the seeds {ch[f'seeds_{stage}'][0]}-{ch[f'seeds_{stage}'][-1]}")
    for t in trials:
        if {k: t["draw_rule"].get(k) for k in want} != want:
            probs.append(f"{t['tid']}: draw rule {t['draw_rule']} is not that of stage {stage}")
        if t["r"] != 0:
            probs.append(f"{t['tid']}: r = {t['r']}; this builder does not write the evidence of skipped draws (draft v2 §3.3)")
    more, below = gap_problems(paper["gaps"], trials, paper["summary"], hold, base)
    for x in below:
        print("below a limit, flown as it is and named in the report:", x)
    return [{**t, "scored": True, "hold": hold} for t in trials], doc["compile_summaries"], probs + more


def stage_s_problems(path, ch: dict, cfg_s: dict) -> tuple[str | None, list[str]]:
    """(SHA-256 of the finished stage S list, problems): the partner of this stage R list."""
    if not path:
        return None, ["--stage-s-list is needed: stage R names the SHA-256 of the stage S list (draft §4.1, G-29)"]
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        got = (d["mode"], d["block"], [t["seed"] for t in d["trials"]], {t["exp"] for t in d["trials"]}, d["config"], CS.is_camera(d))
    except (OSError, ValueError, KeyError, TypeError) as e:
        return None, [f"stage S list {path} cannot be used ({type(e).__name__}: {e})"]
    want = ("scored", ch["block"], ch["seeds_S"], {ch["name_S"]}, cfg_s, ch["route"] == "camera")
    names = ("mode", "block", "seeds", "name", "config", "route")
    bad = [n for n, a, b in zip(names, got, want) if a != b]
    return GI.registered_list_sha256(d), [f"the stage S list was not built from the same row and go result: {bad} differ"] if bad else []


def build(stage: str, *, texts, choices_pid, reg_path: Path, base: Path = C.REPO, stage_s_list=None, paper: dict | None = None, preview: bool = False) -> tuple:
    """(document, missing items). With missing items the document is only good for a preview."""
    miss = [f"planned code is not finished: {k}" for k, done in GO.PLANNED.items() if not done]
    ch, probs = read_choices(texts, choices_pid)
    miss += [f"open values of the draft: {p}" for p in probs]
    miss += [] if signed_off(texts, "G4") else ["G4 is not signed off (draft §0.2)"]
    if ch and ch["route"] == "camera" and not signed_off(texts, "G5"):
        miss.append("G5 is not signed off: the registered runs of the camera route start after it (draft §3)")
    go, sha, after = go_result(reg_path)
    if go is None:
        miss.append("no go result of the preparation solves in the attempt registry (draft §5.3)")
    elif go["decision"] != "go" and stage == "R":
        miss.append(f"the go rule says {go['decision']!r}: no stage R under this plan (draft §5.3)")
    hold = go["system"]["hold"] if go else MISSING
    cfg = config(stage, ch, go, sha, after)
    doc = {"mode": "scored", "block": ch["block"] if ch else MISSING, "config": cfg, "skipped_draws": [], "compile_summaries": [], "trials": []}
    if ch and ch["route"] == "camera":
        doc["start_source"] = CS.START_SOURCE
    if stage == "R":
        s_sha, probs = stage_s_problems(stage_s_list, ch, config("S", ch, go, sha, after)) if ch and go else (None, ["the stage S list needs the items above first"])
        doc["stage_s_registered_list_sha256"] = s_sha or MISSING
        miss += probs
    if preview or miss:                                  # a scramble is not shown before its list can be written
        doc["trials"] = [{"seed": s, "tid": f"{ch[f'name_{stage}']}_{s}", "scramble": "<<HIDDEN until the list is written>>"} for s in ch[f"seeds_{stage}"]] if ch else []
        return {**doc, "mode": "preview", "PREVIEW_ONLY": "cannot be started", "missing": miss}, miss
    if ch["route"] == "camera":
        doc["trials"] = camera_trials(stage, ch, hold)
    else:
        doc["trials"], doc["compile_summaries"], miss = paper_trials(stage, ch, hold, cfg, base, paper or {})
        doc["planner_data_sha256"] = dict(GI.GD.PLANNER_DATA)      # the runner's check below refuses a compile summary with other values
        if not miss:
            doc["gaps"] = gap_record(paper["gaps"], doc["trials"])
    if not miss:                                          # the runner's own checks, and those of a registered start
        miss = [f"runner check: {p}" for p in RN.validate_trials(doc, base=base)["problems"] + GX.g6_config_problems(cfg, doc["trials"])
                + GX.missing_rule_items(doc)]
        miss += GO.start_problems(doc, reg_path)
    return doc, miss


def to_bytes(doc: dict) -> bytes:
    return (json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--stage", choices=("S", "R"), required=True)
    ap.add_argument("--choices", required=True, metavar="P-NNN", help="the user's decision-log row with the open values")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--base", type=Path, default=C.REPO, help="root of the list's relative paths, as given to the runner")
    ap.add_argument("--stage-s-list", type=Path, help="stage R: the finished list of stage S")
    ap.add_argument("--specs", help="route paper: comma-separated plan specs")
    ap.add_argument("--summary", type=Path, help="route paper: the compile summary")
    ap.add_argument("--plans", type=Path, help="route paper: the folder of compiled plans")
    ap.add_argument("--gaps", type=Path, help="route paper: the output of gap_check.py --counted over these plans")
    ap.add_argument("--preview", action="store_true", help="show the list with its missing items; the file cannot be started")
    a = ap.parse_args(argv)
    if a.out.exists():
        print(f"REFUSED: {a.out} exists (never overwritten)", file=sys.stderr)
        return 2
    paper = {"specs": [Path(x) for x in (a.specs or "").split(",") if x.strip()], "summary": a.summary, "plans": a.plans, "gaps": a.gaps}
    doc, miss = build(a.stage, texts=C.decision_log_texts(), choices_pid=a.choices, reg_path=GO.registry_of_record(), base=a.base,
                      stage_s_list=a.stage_s_list, paper=paper, preview=a.preview)
    if miss and not a.preview:
        print("REFUSED, nothing written. Missing:\n  " + "\n  ".join(miss), file=sys.stderr)
        return 2
    with open(a.out, "xb") as fh:
        fh.write(to_bytes(doc))
    if a.preview:
        print(f"PREVIEW written: {a.out}. It cannot be started. Missing: {len(miss)}" + "".join(f"\n  {m}" for m in miss))
        return 1 if miss else 0
    print(f"written: {a.out}, stage {a.stage}, {len(doc['trials'])} solves\nregistered-list SHA-256 {GI.registered_list_sha256(doc)} (to be pinned at the freeze)\n"
          "Nothing is approved or started by this. Check it with g6_list_check.py.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
