"""A failed carry must end a solve safely (UNSCORED; PROPOSAL; NOT CONNECTED; page G6_AFTER_ROUND4.md, section 4). Outside the robot's controller; standard library and numpy; no MuJoCo.

  python -B carry_stop.py            reads every carry of the stored tours (rounds D10, PR2, PR3, PR4) and tries today's rule, and a longer watch, on their recorded signals

What the ROBOT does by itself: while arm A carries the cube (phase C2_carry) its own rule watches (seq_tour.carry_loss_update) and stops the tour, "carry loss suspected". Nothing here changes that.
What this file adds AFTER a solve: ``carries`` says for each carry how it ended, up to the next grip of arm B, ``after_solve`` whether the next solve may begin. A cube that was without support at any time, in a carry or not, ends the run until a
person has looked, and so does a record that does not say it: nobody then knows what the robot did without the cube. (Until 2026-12-30 only the carry's own phases were read, and a record with a program error went on unread: two holes found by a reader.) The simulation's true contacts are used for this, as in every audit; the robot never sees them."""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
E = HERE.parent
SEQ_TOUR, CRITERIA = E / "D28_g4_planner/seq_tour.py", E / "E9_scored_g4/criteria.py"
CARRY_STOP, START_STOP = "carry loss suspected", "carry/transit start discontinuity"
CLEAN, IN_TIME, KNOWN, LATE, UNNOTICED, TOUCHED, UNCLEAR = "clean", "stopped before the cube was lost", "refused before any movement", "stopped after the cube was lost", "LOST, NOT NOTICED IN THE CARRY", "TOUCHED SOMETHING, NOT NOTICED", "CANNOT BE JUDGED"
GO_ON = (CLEAN, IN_TIME, KNOWN)
CONTACTS = ("robot_cube_nonpad", "arm_arm", "robot_table", "robot_stand", "robot_block", "cube_stand")
PEN_MM = 0.5


def robots_rule() -> dict:
    """The robot's own rule, taken out of its source without loading it (loading it needs MuJoCo): functions, limits, and the width band of arm A."""
    names = {"CARRY_AP_N", "CARRY_FT_N", "CARRY_TRACK_MM", "CARRY_FT_REF_N", "carry_rule_state", "carry_loss_update"}
    text, space = SEQ_TOUR.read_text(encoding="utf-8"), {"np": np}
    keep = [n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name in names or isinstance(n, ast.Assign) and names & {x.id for t in n.targets for x in ast.walk(t) if isinstance(x, ast.Name)}]
    exec(compile("from __future__ import annotations\n" + "\n".join(ast.get_source_segment(text, n) for n in keep), str(SEQ_TOUR), "exec"), space)
    assert names <= set(space), names - set(space)
    band = next(ast.literal_eval(n.value) for n in ast.parse(CRITERIA.read_text(encoding="utf-8")).body if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "A2_BAND_APA_MM" for t in n.targets))
    return {**space, "band": tuple(band)}


# ---- after a solve ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
ALONE = ("Z_", "TP_", "TA_", "P1_", "H1_", "H2_")                         # after a carry, until arm B has closed its fingers: only arm A holds the cube


def _groups(phases, after: bool = False) -> list:
    """The carries of a record in order: [names of C1_park, C2_carry, C3_unpark]. ``after``: instead the phases that follow each carry while arm A still holds the cube alone."""
    out, then, open_ = [], [], False
    for n in phases:
        base = re.sub(r"#\d+$", "", n)
        if base == "C1_park":
            out.append([n])
            then.append([])
            open_ = True
        elif base in ("C2_carry", "C3_unpark") and out and len(out[-1]) < 3:
            out[-1].append(n)
        elif open_ and n.startswith(ALONE):
            then[-1].append(n)
        else:
            open_ = False
    return then if after else out


def carries(rec: dict) -> list:
    """[{"op", "word", "why"}] for every carry that was begun. Anything missing in the record is never "clean"."""
    ops, P, stop = rec.get("ops") or [], rec.get("phases") or {}, rec.get("safe_stop") if isinstance(rec.get("safe_stop"), dict) else None
    done = rec.get("ops_completed")
    begun = [i for i, o in enumerate(ops) if str(o) == "carry" and isinstance(done, int) and i <= done and (i < done or stop is not None and stop.get("op") == i)]
    if not isinstance(done, int):
        return [{"op": None, "word": UNCLEAR, "why": "the record does not say how far the tour came"}]
    groups, then, out = _groups(P), _groups(P, after=True), []
    for i in begun:
        ended_here = stop is not None and stop.get("op") == i
        reason = str((stop or {}).get("reason", "")) if ended_here else ""
        if ended_here and reason == START_STOP:
            out.append({"op": i, "word": KNOWN, "why": reason})
            continue
        g, later = (groups.pop(0), then.pop(0)) if groups else ([], [])
        entries = [P[n] for n in g if isinstance(P[n], dict)]
        entries, own = [*entries, *(P[n] for n in later if isinstance(P[n], dict))], len(entries)                     # until arm B has closed its fingers: for losing the cube and for touching something
        if own < 2 or len(entries) != own + len(later) or any(not isinstance(e.get(k), (int, float)) for e in entries for k in ("unsupported_steps", "pen_cubie", *CONTACTS)):
            out.append({"op": i, "word": UNCLEAR, "why": "a phase or one of its counts is missing"})
            continue
        lost, gone = sum(e["unsupported_steps"] for e in entries[:own]), [n for n in later if P[n]["unsupported_steps"]]
        touched = sorted({k for e in entries for k in CONTACTS if e[k]} | ({"pieces pressed into each other"} if any(e["pen_cubie"] > PEN_MM for e in entries) else set()))
        if ended_here and reason == CARRY_STOP:
            out.append({"op": i, "word": LATE if lost else IN_TIME, "why": f"{lost} steps without support" if lost else "the robot's own rule"})
        elif ended_here:
            out.append({"op": i, "word": UNCLEAR, "why": f"ended by an unknown reason: {reason}"})
        elif lost:
            out.append({"op": i, "word": UNNOTICED, "why": f"{lost} steps without support; the robot went on"})
        elif gone:
            out.append({"op": i, "word": UNNOTICED, "why": f"without support after the carry, before arm B had gripped ({', '.join(gone)}); the robot's watch is off there"})
        elif touched:
            out.append({"op": i, "word": TOUCHED, "why": ", ".join(touched)})
        else:
            out.append({"op": i, "word": CLEAN, "why": ""})
    return out


def after_solve(rec: dict) -> dict:
    """May the runner begin the next solve? {"go_on": bool, "why": [text]}. ``go_on`` False: the run stops, nothing is repeated, this solve keeps its failure, a person looks. It never turns a failed solve into a passed one.
    What is not known never goes on; only a solve in which the arms never moved needs no such record."""
    if not rec.get("phases") and (rec.get("start_failed") or rec.get("void") is True) and not any(rec.get(k) for k in ("harness_exception", "harness_error", "aborted")):
        return {"go_on": True, "why": []}
    total, P = rec.get("unsupported_steps_total"), rec.get("phases") or {}
    why = [f"carry at operation {c['op']}: {c['word']} ({c['why']})" for c in carries(rec) if c["word"] not in GO_ON]
    if not isinstance(total, (int, float)):
        why.append("the record does not say whether the cube was held all the time" + (" (program error)" if rec.get("harness_exception") else ""))
    elif total or any(isinstance(e, dict) and e.get("unsupported_steps") for e in P.values()):
        why.append(f"the cube was without support for {total:g} steps in all (phases {', '.join(n for n, e in P.items() if isinstance(e, dict) and e.get('unsupported_steps')) or 'not named'})")
    return {"go_on": not why, "why": why}


# ---- what the stored signals say about today's rule and a longer watch ----------------------------------------------------------------------------------------------------------------------------------
def replay(rule: dict, sig, phase: str) -> dict:
    """The robot's rule on the recorded 200 Hz samples of one phase, as it runs in the robot."""
    st = rule["carry_rule_state"]()
    t = sig[f"{phase}|t"]
    ap, f, tr = (sig[f"{phase}|{k}"] for k in ("apA", "f", "track_mm"))
    for i in range(len(t)):
        rule["carry_loss_update"](st, {"t": float(t[i]), "apA": float(ap[i]), "f": f[i], "track_mm": float(tr[i])}, rule["band"])
    return st


def longer_watch(rule: dict, rec: dict, sig) -> list:
    """The width of arm A's fingers in the phases around a carry in which only arm A holds the cube: [(phase, smallest, largest, would it have stopped)]. Not in the robot today."""
    names, out = list(rec["phases"]), []
    for i, n in enumerate(names):
        if not n.startswith("C2_carry"):
            continue
        near = [names[i - 1]]
        for m in names[i + 1:]:
            if not m.startswith(("C3_unpark", *ALONE[:-1])):                       # without H2, in which arm B's fingers close: the width of A may change there
                break
            near.append(m)
        for m in near:
            if f"{m}|apA" in sig.files:
                ap = sig[f"{m}|apA"]
                bad = (ap < rule["band"][0]) | (ap > rule["band"][1])
                out.append((m, float(ap.min()), float(ap.max()), bool(np.any(bad[1:] & bad[:-1]))))
    return out


def main() -> None:
    rule, total, stops = robots_rule(), {}, []
    print(f"arm A's band {rule['band']} mm")
    for name, folder in (("D10", "pilot_d10"), ("PR2", "pilot_r2"), ("PR3", "pilot_r3"), ("PR4", "pilot_r4")):
        words: dict = {}
        fired, n, watch = [], 0, []
        for f in sorted((E / "E9_scored_g4" / folder / "run/results" / name).glob("s*.json")):
            if f.name.count(".") > 1:
                continue
            rec = json.loads(f.read_text(encoding="utf-8"))
            for c in carries(rec):
                words[c["word"]] = words.get(c["word"], 0) + 1
            a = after_solve(rec)
            if not a["go_on"]:
                stops.append((name, f.stem, a["why"]))
            with np.load(f.with_name(f.stem + ".signals.npz"), allow_pickle=False) as sig:
                for g in _groups(rec["phases"]):
                    if len(g) > 1 and f"{g[1]}|t" in sig.files:
                        n += 1
                        st = replay(rule, sig, g[1])
                        if st["fired"]:
                            fired.append((f.stem, g[1], round(st["fired"]["t"], 3), st["fired"]["why"], rec.get("first_unsupported_t")))
                watch += longer_watch(rule, rec, sig)
        total[name] = {"carries": words, "robot's rule tried on": n, "it stops at": fired, "longer watch, phases": len(watch), "it would stop at": [w for w in watch if w[3]],
                       "width seen (mm)": [round(min(w[1] for w in watch), 2), round(max(w[2] for w in watch), 2)] if watch else None}
        print(f"\n{name}")
        for k, v in total[name].items():
            print(f"  {k}: {v}")
    print("\nafter these tours the next one would not have begun:")
    for s in stops:
        print(" ", *s)


if __name__ == "__main__":
    main()
