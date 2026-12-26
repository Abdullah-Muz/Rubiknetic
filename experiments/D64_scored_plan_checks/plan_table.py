"""D64: the list of the compiled G4 plans (plan, seed and draw, the cube's turns in order, checksum, commit), and the check of such a list later. No MuJoCo, no planner; reads files only.

  python -B plan_table.py write  --code CODE --plans DIR [DIR ...] --trials LIST.json [...] [--no-trial 528161,528162] --out TABLE.json     also writes TABLE.md
  python -B plan_table.py write  --code CODE --plans DIR --before-list c1 --out TABLE.json          before a trial list exists: every plan in the folder, all meant for that grip depth
  python -B plan_table.py verify --code CODE --table TABLE.json [--provenance REPORT.json]
CODE: the checkout with the plans. DIR and LIST: paths inside CODE. LIST: a trial list as ``experiments/E9_scored_g4/run.py`` reads it. --no-trial: draws whose plan no trial uses, each to be named by hand.
--before-list: the program that fills the trial list has to know which plans touch, so the plans are measured before that list exists. Plans need not be committed then (noted as such); a plan that was not compiled to the end is listed, not measured.
A draw that the trial list skips with the reason "path_touches" has a finished plan; it is listed with its turns and its trial's grip depth like a used one, and measured. Other skipped draws are only named.
REPORT: what ``experiments/E9_scored_g4/plan_provenance.py --out`` wrote (it compiles every plan again; this program does not).
Exit codes: 0 nothing wrong; 1 the check of a list found a difference; 2 refused, nothing written.

What is checked for every plan, from the plan itself:
  - the file is named after its draw, says so inside, was compiled without failure and is committed unchanged;
  - every plan has a trial, every trial a plan, and no other plan lies in the folder (skipped draws of the trial list may have a file there; they are listed as such);
  - face: worked out from the cube's attitude in the hands (start attitude, turned by every carry) and the side on which arm B turns, and compared with the name of the turn in the plan;
  - amount: a half turn or a quarter turn, from the swept angles, the planner's step and the name of the turn;
  - the turns in order equal the plan's own list, the draw's scramble (``cube_logic.random_scramble``) and the trial's sequence;
  - both independent cube models (``cube_logic``) give the same, legal state after the turns; the state is written down.
Not checked: whether the sense of a quarter turn is executed as named (a plan holds the sense only as a name); whether the paths are free (``gap_check.py``); whether the plans come from the frozen planner (NR2: only with --provenance).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

KIND = "G4 plan list, version 1"
TOUCHES = "path_touches"                                                           # RULE_PROPOSAL.md; not a registered reason yet
NOT_MEASURED = ("skipped draw", "not compiled to the end")
DRAW_OFFSET, DRAW_STEP, LENGTH = 500000, 1000, 6                                  # as run.py
START = ((0, 0, 1), (1, 0, 0), (0, 1, 0))                                         # the cube's attitude at the start of every tour (cube -> world): U to +x, R to +y, B to +z
SIDES = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}
STEP_OF = {"a_receive": "handoff", "b_receive": "handoff", "carry": "reorient", "turn": "turn"}


class Refused(Exception):
    def __init__(self, problems):
        self.problems = [problems] if isinstance(problems, str) else list(problems)
        super().__init__("; ".join(self.problems))


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def cube_logic(code: Path):
    if str(code / "src") not in sys.path:
        sys.path.insert(0, str(code / "src"))
    from rubiknetic.cube_logic import convert, cubie, geometric, notation, scramble
    return notation, scramble, cubie, geometric, convert


def mul(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def git(code: Path, *args: str) -> tuple[int, bytes]:
    p = subprocess.run(["git", "--no-optional-locks", "-c", "safe.directory=*", "-C", str(code), *args], capture_output=True)
    return p.returncode, p.stdout


def committed(code: Path, rel: str, data: bytes) -> tuple[str | None, list]:
    """(the commit that last changed the file, problems)."""
    rc, out = git(code, "log", "-1", "--format=%H", "--", rel)
    commit = out.decode().strip()
    if rc or not commit:
        return None, [f"{rel}: not committed"]
    rc, blob = git(code, "show", f"{commit}:{rel}")
    if rc or blob != data and blob != data.replace(b"\r\n", b"\n"):
        return commit, [f"{rel}: the file differs from its last commit {commit[:12]}"]
    return commit, []


def turns_of(plan: dict, code: Path, name: str) -> tuple[list, list]:
    """(the turns in order, problems)."""
    N = cube_logic(code)[0]
    turns, bad, R = [], [], START
    ops, steps = plan["ops"], plan.get("steps") or []
    if [STEP_OF.get(o.get("op")) for o in ops] != [s.get("kind") for s in steps]:
        bad.append(f"{name}: the operations do not follow the planner's own steps")
        steps = []
    for i, o in enumerate(ops):
        if o["op"] == "carry":
            Q = o["plan"].get("Qc")
            if not Q or any(abs(x - round(x)) > 1e-6 for r in Q for x in r):
                bad.append(f"{name}: carry at step {i} does not turn the cube by whole quarter turns")
                continue
            R = mul(tuple(tuple(int(round(x)) for x in r) for r in Q), R)
            if steps and [[round(x) for x in r] for r in steps[i]["R_after"]] != [list(r) for r in R]:
                bad.append(f"{name}: carry at step {i}: the cube's attitude is not the one the planner wrote down")
        elif o["op"] == "turn":
            try:
                (m,) = N.parse(o["move"])
            except (ValueError, KeyError, TypeError):
                bad.append(f"{name}: step {i} has no readable turn ({o.get('move')!r})")
                continue
            side = SIDES.get(o.get("side"))
            face = next((f for f, n in N.FACE_NORMAL.items() if side == tuple(sum(R[r][c] * n[c] for c in range(3)) for r in range(3))), None)
            if face != m.face:
                bad.append(f"{name}: step {i} is called {o['move']}, but the face on side {o.get('side')} is {face}")
            need = ((o["plan"].get("turn_check") or {}).get("needed_deg") or [None, None])[1]
            if need != (180 if m.quarter_turns == 2 else 90):
                bad.append(f"{name}: step {i} is called {o['move']}, but the sweep was checked up to {need} degrees")
            if steps and (steps[i].get("move") != o["move"] or steps[i]["edge"][3] != m.quarter_turns):
                bad.append(f"{name}: step {i} is called {o['move']}, the planner's step says {steps[i].get('move')} with {steps[i]['edge'][3]} quarter turns")
            turns.append({"n": len(turns) + 1, "step": i, "turn": str(m), "face": m.face, "direction": {1: "90 degrees clockwise", 2: "180 degrees", 3: "90 degrees counter-clockwise"}[m.quarter_turns], "side": o["side"]})
        elif o["op"] not in STEP_OF:
            bad.append(f"{name}: step {i} is of an unknown kind ({o['op']!r})")
    return turns, bad


def end_state(code: Path, sequence: str, name: str) -> tuple[dict | None, list]:
    N, _, cubie, geometric, convert = cube_logic(code)
    moves = N.parse(sequence)
    a, g = cubie.CubieCube().apply_all(moves), geometric.GeometricCube().apply_all(moves)
    b = convert.geometric_to_cubie(g)
    bad = [f"{name}: {x}" for x in a.invariant_violations()]
    if a != b:
        bad.append(f"{name}: the two cube models disagree after the turns")
    return {k: [int(x) for x in getattr(a, k)] for k in ("cp", "co", "ep", "eo")}, bad


def read_json(p: Path, what: str) -> tuple[dict, bytes]:
    try:
        b = p.read_bytes()
        d = json.loads(b)
    except (OSError, ValueError) as e:
        raise Refused(f"{what} {p.name} cannot be read ({type(e).__name__})") from None
    if not isinstance(d, dict):
        raise Refused(f"{what} {p.name} is not a list of the expected form")
    return d, b


def build(code: Path, plan_dirs: list, trial_files: list, no_trial: list, before: str | None = None) -> tuple[dict, list]:
    """(the list, problems). Nothing is written."""
    N, S = cube_logic(code)[:2]
    bad, trials, skipped, sources = [], {}, {}, []
    for f in trial_files:
        d, b = read_json(code / f, "the trial list")
        sources.append({"file": str(f), "sha256": sha(b)})
        for t in d.get("trials") or []:
            if t.get("plan") in trials:
                bad.append(f"{t.get('plan')}: two trials use it")
            trials[t.get("plan")] = t
        for s in d.get("skipped_draws") or []:
            skipped[s["seed"] + DRAW_OFFSET + DRAW_STEP * s["r"]] = s
    rows, seen, left = [], set(), set(no_trial)
    for folder in plan_dirs:
        files = sorted((code / folder).glob("*"))
        if not files:
            bad.append(f"{folder}: no plans there")
        for f in files:
            rel = f"{str(folder).rstrip('/')}/{f.name}"
            draw = f.stem.removeprefix("seq_")
            if f.suffix != ".json" or not f.name.startswith("seq_") or not draw.isdigit():
                bad.append(f"{rel}: not a plan file")
                continue
            draw, t = int(draw), trials.get(rel)
            seen.add(rel)
            try:
                plan, data = read_json(f, "the plan")
            except Refused as e:
                bad += e.problems
                continue
            commit, p = committed(code, rel, data)
            if not (before and commit is None):
                bad += p
            row = {"plan": rel, "draw": draw, "sha256": sha(data), "commit": commit}
            replaced = t is None and draw in skipped and skipped[draw]["reason"] == TOUCHES
            if t is None and draw in skipped and not replaced:
                rows.append({**row, "use": "skipped draw", "seed": skipped[draw]["seed"], "r": skipped[draw]["r"], "reason": skipped[draw]["reason"]})
                continue
            if before and (plan.get("fail") is not None or not plan.get("ops")):
                rows.append({**row, "use": NOT_MEASURED[1], "seed": None, "r": None, "reason": plan.get("fail")})
                continue
            if t is None and draw not in left and not before and not replaced:
                bad.append(f"{rel}: no trial uses this plan, and it was not named as such")
            if t is not None and draw in left:
                bad.append(f"{rel}: named as unused, but trial {t.get('exp')}/{t.get('tid')} uses it")
            left.discard(draw)
            if plan.get("fail") is not None or not plan.get("ops"):
                bad.append(f"{rel}: the plan was not compiled to the end ({plan.get('fail')})")
                continue
            try:
                turns, p = turns_of(plan, code, rel)
                seq = " ".join(x["turn"] for x in turns)
                state, q = end_state(code, seq, rel)
            except (KeyError, TypeError, IndexError, ValueError, AttributeError) as e:
                bad.append(f"{rel}: not of the expected form ({type(e).__name__}: {e})")
                continue
            bad += p + q
            meta = plan.get("meta") or {}
            for what, value in (("the plan's own list of turns", meta.get("moves")), ("the scramble of the draw", N.to_string(S.random_scramble(LENGTH, draw))), *([("the trial's sequence", t.get("sequence"))] if t else [])):
                if value != seq:
                    bad.append(f"{rel}: the turns are {seq}, but {what} is {value}")
            if meta.get("seed") != draw:
                bad.append(f"{rel}: the plan says draw {meta.get('seed')}")
            row |= {"use": "trial" if t else "before the list" if before else "no trial", "seed": None if before else draw - DRAW_OFFSET, "r": None if before else 0, "turns": seq, "turns_in_order": turns, "state_after": state, "operations": len(plan["ops"]),
                    "allowed": meta.get("allowed"), "carry_stand_gate_mm": plan.get("carry_stand_gate_mm")}
            if before:
                row["grip_depth"] = before
            if replaced:
                k = skipped[draw]
                own = sorted({x.get("hold") for x in trials.values() if x.get("seed") == k["seed"]}, key=str)
                row |= {"use": "replaced draw", "seed": k["seed"], "r": k["r"], "reason": k["reason"], "grip_depth": own[0] if len(own) == 1 else None}
                if len(own) != 1:
                    bad.append(f"{rel}: replaced, but its seed {k['seed']} has no single trial with a grip depth")
            if t:
                row |= {"trial": f"{t.get('exp')}/{t.get('tid')}", "seed": t.get("seed"), "r": t.get("r"), "grip_depth": t.get("hold"), "fault": t.get("fault"), "fault_op": t.get("fault_op")}
                if t.get("draw_seed") != draw or not isinstance(t.get("seed"), int) or not isinstance(t.get("r"), int) or t["seed"] + DRAW_OFFSET + DRAW_STEP * t["r"] != draw:
                    bad.append(f"{rel}: seed {t.get('seed')}, r {t.get('r')} and draw {t.get('draw_seed')} of the trial do not belong together")
            rows.append(row)
    bad += [f"{p}: trial {t.get('exp')}/{t.get('tid')} names this plan, but it is missing" for p, t in trials.items() if p not in seen]
    bad += [f"draw {d}: named as unused, but there is no such plan" for d in sorted(left)]
    for what, key in (("draw", "draw"), ("checksum", "sha256")):
        v = [r[key] for r in rows]
        bad += [f"the {what} {x} occurs twice" for x in sorted({x for x in v if v.count(x) > 1})]
    listed = {r["draw"] for r in rows}
    bad += [f"draw {d}: replaced because a path touches, but its plan is not there" for d, k in sorted(skipped.items()) if k["reason"] == TOUCHES and d not in listed]
    rc, head = git(code, "rev-parse", "HEAD")
    return {**({"before_list": before} if before else {}), "kind": KIND, "folders": [str(x) for x in plan_dirs], "trial_lists": sources, "no_trial": sorted(no_trial), "repository_commit": head.decode().strip() if rc == 0 else None, "plans": rows}, bad


def check_table(code: Path, table: dict) -> list:
    """Every difference between a list and what lies there now."""
    if not isinstance(table, dict) or table.get("kind") != KIND or not isinstance(table.get("plans"), list) or not table["plans"]:
        return ["this is not a plan list of this program"]
    now, bad = build(code, table["folders"], [x["file"] for x in table["trial_lists"]], table["no_trial"], table.get("before_list"))
    if table.get("before_list"):                                                           # a plan that was committed since then is still the same plan
        there = {r["plan"]: r for r in now["plans"]}
        table = {**table, "plans": [{**r, "commit": there[r["plan"]]["commit"]} if r.get("commit") is None and r.get("plan") in there else r for r in table["plans"]]}
    for a, b in zip(table["trial_lists"], now["trial_lists"]):
        if a != b:
            bad.append(f"{a['file']}: the trial list has changed")
    old, new = ({r.get("plan"): r for r in t["plans"]} for t in (table, now))
    if len(old) != len(table["plans"]):
        bad.append("the list names a plan twice")
    for p in sorted(set(old) | set(new), key=str):
        if p not in new:
            bad.append(f"{p}: in the list, but not there or not readable")
        elif p not in old:
            bad.append(f"{p}: there, but not in the list")
        else:
            bad += [f"{p}: {k} differs" for k in sorted(set(old[p]) | set(new[p])) if old[p].get(k) != new[p].get(k)]
    return bad


def check_provenance(table: dict, report: dict) -> list:
    """NR2: does a report of plan_provenance.py say of every plan of the list that the frozen compiler gives exactly this file?"""
    bad = [] if report.get("ok") is True else ["the provenance report itself is not in order"]
    if not str(report.get("tool", "")).endswith("plan_provenance.py") or report.get("only"):
        bad.append("this is not a complete report of plan_provenance.py")
    if not (report.get("code") or {}).get("compiler_commit") or (report.get("code") or {}).get("problems"):
        bad.append("the report does not tie the compiler to a commit")
    got = {(r.get("plan") or {}).get("path"): r for r in report.get("results") or [] if r.get("kind") == "trial"}
    want = {r["plan"]: r for r in table["plans"] if r["use"] == "trial"}
    for p, r in want.items():
        x = (got.get(p) or {}).get("plan") or {}
        if not x:
            bad.append(f"{p}: was not compiled again")
        elif x.get("byte_identical") is not True or x.get("new_sha256") != r["sha256"]:
            bad.append(f"{p}: compiling again does not give this file")
    bad += [f"{p}: in the report, but not in the list" for p in sorted(set(got) - set(want), key=str)]
    return bad


def as_text(table: dict) -> str:
    L = ["# The compiled plans", "", f"{len(table['plans'])} plans. Turns: name without a mark = 90 degrees clockwise seen from outside, `'` = 90 degrees counter-clockwise, `2` = 180 degrees. "
         "Checksum and commit are shortened here; `plan_table.py verify` uses the full ones in the file beside this one.", "", "| Plan | Trial | Seed / draw | Grip depth | Turns in order | Steps | SHA-256 | Commit |", "|---|---|---|---|---|---|---|---|"]
    for r in table["plans"]:
        L.append(f"| `{'/'.join(r['plan'].split('/')[-2:])}` | {r.get('trial') or r['use']} | {r['seed'] or '-'} / {r['draw']} | {r.get('grip_depth') or '-'} | {r.get('turns') or r.get('reason')} | {r.get('operations', '-')} | `{r['sha256'][:16]}` | `{(r['commit'] or '-')[:12]}` |")
    return "\n".join(L) + "\n"


def write_new(p: Path, text: str) -> None:
    with open(p, "x", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["write", "verify"])
    ap.add_argument("--code", type=Path, required=True)
    ap.add_argument("--plans", nargs="+", default=[])
    ap.add_argument("--trials", nargs="+", default=[])
    ap.add_argument("--no-trial", default="")
    ap.add_argument("--before-list", choices=["c1", "straddle"], help="no trial list yet: the grip depth that all tours will use")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--table", type=Path)
    ap.add_argument("--provenance", type=Path)
    a = ap.parse_args(argv)
    try:
        if a.what == "write":
            if not a.plans or bool(a.trials) == bool(a.before_list) or not a.out or a.before_list and a.no_trial:
                raise Refused("write needs --plans, --out and either --trials or --before-list")
            if a.out.exists() or a.out.with_suffix(".md").exists():
                raise Refused(f"{a.out.name} exists already; it is not written over")
            table, bad = build(a.code, a.plans, a.trials, [int(x) for x in a.no_trial.split(",") if x], a.before_list)
            if bad:
                raise Refused(bad)
            write_new(a.out, json.dumps(table, indent=1) + "\n")
            write_new(a.out.with_suffix(".md"), as_text(table))
            print(f"{len(table['plans'])} plans written to {a.out}")
            return 0
        if not a.table:
            raise Refused("verify needs --table")
        table, _ = read_json(a.table, "the plan list")
        bad = check_table(a.code, table)
        if a.provenance and not bad:
            bad = check_provenance(table, read_json(a.provenance, "the provenance report")[0])
    except Refused as e:
        print("REFUSED:\n  " + "\n  ".join(e.problems))
        return 2
    if bad:
        print("DIFFERENT:\n  " + "\n  ".join(bad))
        return 1
    print(f"{len(table['plans'])} plans as listed. " + ("Every trial's plan was compiled again by the compiler at the commit named in the report, byte for byte the same (NR2)." if a.provenance else "NOT checked: whether the plans come from the frozen planner (NR2); that needs --provenance."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
