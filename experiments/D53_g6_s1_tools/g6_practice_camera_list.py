"""Builds the lists of the practice solves WITH CAMERAS (draft v3.1 §4.1; choice N, P-214): seeds, draws and scrambles, no solution and no plan (UNSCORED; PROPOSAL). No MuJoCo, no picture.

  python -B experiments/D53_g6_s1_tools/g6_practice_camera_list.py --step S1|P|L|MC                                        shows what is missing; no scramble
  python -B experiments/D53_g6_s1_tools/g6_practice_camera_list.py --step S1 --seed-decision P-NNN --out LIST.json          writes the list and LIST_registration.json
  ... --step S1 --repeat 52000 --exp S1P2_again [--no-pose-log]                                                             one of the two repeats of S1
  ... --step MC --exp MC_nolog --no-pose-log                                                                                a machine check, seed 52010 (never evidence)

| Step | Solves | Cap, mark |
|---|---|---|
| S1 | 3 short, 52000-52002 | 60 h, 19 h |
| P | 3 short, 52100-52102 | 20 h, 19 h |
| L | 1 long, 52003 | 60 h, 37 h |
| MC | 1 short, 52010 | 25 h, 19 h |

The draft's 60 hours are meant for S1, its two repeats and L TOGETHER (§6.2). These are four lists, and the runner counts each by itself: whoever starts one adds up the hours of the others (review L2).

Seeds, draws, caps, marks and settings are fixed by the draft and taken from ``s1_trial_list.py``, the builder for lists with compiled plans; nothing can be chosen here but names, which solve of S1 is
repeated, and the pose log of a repeat or a machine check. A list is written only if nothing is missing:
  * the planned code is finished (``g6_go.PLANNED``) and the camera route is connected (``g6_camera_g5.missing``): a scramble is not written down before the code that solves it stands
  * G4 is signed off
  * the user's row for exactly these seeds **and this list by its name**: it must hold the words of ``row_words``, for example "preparation seeds 52000, 52001, 52002, list S1P2". So one yes is one list
  * the runner's own check of the list (``g6_exec.load_g6_trials``)
G5 need not be signed off: practice is no result. Afterwards the list is announced (``g6_go.py --announce``) like any other.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import d53_common as C
import g6_camera_g5 as G5  # noqa: E402
import g6_camera_start as CS  # noqa: E402
import g6_exec as GX  # noqa: E402
import g6_go as GO  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_pipeline as PIPE  # noqa: E402
import g6_runner as RN  # noqa: E402
import s1_trial_list as TL  # noqa: E402

LABEL = "UNSCORED G6 practice list with cameras (not a registered G6 run)"
SHORT, LONG = "random_moves", "uniform_state"
STEPS = {"S1": ((52000, 52001, 52002), SHORT, "S1P2"), "P": ((52100, 52101, 52102), SHORT, "P"), "L": ((52003,), LONG, "L"), "MC": ((52010,), SHORT, "MC")}
SLOW_H = {SHORT: 6.2, LONG: 12.2}                       # draft §6.1: one solve at 1.9 times slower, without compiling
COMPILE_S_PER_OPERATION = 61.0                          # G6_OPEN_CHOICES_LISTS_2026-12-24.md, choice P: the slow machine


def rule_of(kind: str) -> dict:
    return {"kind": kind, "offset": C.DRAW_OFFSET, "length": C.L_S if kind == SHORT else None, "step": C.DRAW_STEP}


def choice_problems(step: str, seeds: tuple, repeat, exp: str | None, pose_log: bool) -> list[str]:
    """What may be chosen, and nothing else."""
    p = []
    if repeat is not None and (step != "S1" or repeat not in seeds):
        p.append(f"only one of the solves of S1 is repeated, not {repeat} of step {step}")
    if (repeat is not None or not pose_log) and not exp:
        p.append("a repeat, or a run without the pose log, needs a name of its own (--exp)")
    if exp is not None and (exp in {x[2] for x in STEPS.values()} and exp != STEPS[step][2] or repeat is not None and exp == STEPS[step][2]):
        p.append(f"the name {exp} belongs to another list")
    if exp is not None and (not exp or not all(ch.isascii() and (ch.isalnum() or ch in "_-") for ch in exp)):
        p.append(f"the name {exp!r} may hold letters, digits, _ and - only")
    if not pose_log and step != "MC" and repeat is None:
        p.append("without the pose log only one repeat of S1 or a machine check may run (draft §4.3)")
    return p


def row_words(step: str, seeds: list, name: str) -> str:
    return (TL.MACHINE_WORDS if step == "MC" else TL.SEED_WORDS).format(", ".join(map(str, sorted(seeds)))) + f", list {name}"


def missing(step: str, seeds: list, name: str, decision: str | None, texts) -> list[str]:
    """What must be there before a scramble is written down."""
    p = [f"planned code is not finished: {k}" for k, done in GO.PLANNED.items() if not done]
    p += [f"camera route: {x}" for x in G5.missing()]
    p += [] if C.signed_off(texts, "G4") else ["G4 is not signed off"]
    mc = step == "MC"
    row = TL.registry_problems(seeds, TL.MACHINE_CHECK_SEEDS if mc else TL.PREP_SEEDS) or TL.seed_decision_problems(seeds, decision, texts, TL.MACHINE_WORDS if mc else TL.SEED_WORDS)
    if not row:                                          # review L1: the same row must not allow the same seeds again under another name
        text = C.find_row(texts, decision)[0]
        if re.search(re.escape(row_words(step, seeds, name)) + r"(?![A-Za-z0-9_-])", text) is None or len(re.findall(r"\blist [A-Za-z0-9_-]+", text)) != 1:
            row = [f"decision-log row {decision} must name this one list in the words '{row_words(step, seeds, name)}'"]
    return p + row


def warnings(kind: str, n: int, cap_h: float) -> list[str]:
    """With cameras the plan is compiled in the middle of the solve, and that time counts for the cap."""
    need = n * (SLOW_H[kind] + sum(v for k, v in CS.PLANNING_COUNTS[kind].items() if k != "t0") * COMPILE_S_PER_OPERATION / 3600)
    return [f"on a slow machine these {n} solves need about {need:.1f} h with compiling, more than the cap of {cap_h:g} h: there is no margin, and the last one is not started if the first ones are slower still (G6_OPEN_CHOICES_LISTS_2026-12-24.md, choice R)"] if need > cap_h else []


def trials(seeds: list, kind: str, exp: str) -> list[dict]:
    rule, out = PIPE.DrawRule(**rule_of(kind)), []
    for s in seeds:
        sc = PIPE.make_scramble(rule, rule.draw_seed(s))
        out.append({"exp": exp, "tid": f"{exp.lower()}_{s}", "seed": s, "hold": RN.DECLARED_HOLD, "scored": False, "draw_rule": rule_of(kind), "draw_seed": rule.draw_seed(s), "r": 0,
                    "scramble": {"cubie": sc["cubie"], "moves": sc["moves"]}, **dict.fromkeys(CS.AFTER_READING)})
    return out


def build(step: str, *, decision: str | None = None, texts=None, repeat: int | None = None, exp: str | None = None, pose_log: bool = True, base: Path = C.REPO, preview: bool = False) -> tuple[dict | None, dict]:
    """(list, report). The list is None as long as something is missing (``report["missing"]``)."""
    seeds, kind, name = STEPS[step]
    miss = choice_problems(step, seeds, repeat, exp, pose_log)
    seeds, name = [repeat] if repeat is not None else list(seeds), exp or name
    limits, more = TL.config_for(seeds, {kind}, machine_check=step == "MC")
    miss += more if miss else more + missing(step, seeds, name, decision, C.decision_log_texts() if texts is None else texts)
    cfg = {**TL.S1P2_CONFIG, **limits, "pose_log": pose_log, "seed_ranges": [[min(seeds), max(seeds)]]}
    rep = {"label": LABEL, "step": step, "seeds": seeds, "kind": kind, "name": name, "machine_check": step == "MC", "repeat_of": repeat, "seed_decision": decision, "pose_log": pose_log,
           "config": cfg, "missing": miss, "warnings": warnings(kind, len(seeds), cfg["compute_cap_h"])}
    if miss or preview:
        return None, rep
    doc = {"mode": "smoke", "label": LABEL, "start_source": CS.START_SOURCE, "config": cfg, "skipped_draws": [], "compile_summaries": [], "trials": trials(seeds, kind, name)}
    try:
        _doc, info = GX.load_g6_trials(doc, base=base)
    except (GX.Refusal, ValueError, KeyError, TypeError) as e:
        return None, {**rep, "missing": [f"the runner's own check refuses the list: {type(e).__name__}: {e}"]}
    return doc, {**rep, "registered_list_sha256": GI.registered_list_sha256(doc), "n_trials": len(doc["trials"]), "warnings": rep["warnings"] + list(info["warnings"]), "totals": info.get("totals")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--step", choices=tuple(STEPS), required=True)
    ap.add_argument("--repeat", type=int, help="S1 only: the seed of the solve that is run again")
    ap.add_argument("--exp", help="another name for the list and its solves")
    ap.add_argument("--no-pose-log", action="store_true")
    ap.add_argument("--seed-decision", help="P-NNN: the user's row for exactly these seeds")
    ap.add_argument("--out", type=Path, help="without it nothing is written")
    a = ap.parse_args(argv)
    reg = a.out.with_name(a.out.stem + "_registration.json") if a.out else None
    if a.out and (a.out.exists() or reg.exists()):
        print(f"refused: {a.out} or {reg.name} exists (never overwritten)", file=sys.stderr)
        return 2
    doc, rep = build(a.step, decision=a.seed_decision, repeat=a.repeat, exp=a.exp, pose_log=not a.no_pose_log, preview=a.out is None)
    if doc is None:
        print(json.dumps({k: rep[k] for k in ("step", "seeds", "kind", "name", "config", "warnings")}, indent=1))
        print("\n".join([*(f"missing: {x}" for x in rep["missing"]), "refused, nothing was written" if a.out else "preview, nothing was written; no scramble is shown"]))
        return 2 if a.out or rep["missing"] else 0
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    with open(reg, "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({**rep, "trials_file_sha256": C.sha256_file(a.out)}, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({k: rep[k] for k in ("registered_list_sha256", "n_trials", "warnings")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
