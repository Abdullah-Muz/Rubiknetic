"""D71: the numbers for RESULT_REPORT_TEMPLATES.md. Read-only; decides nothing; no simulation. Written 2027-01-01, before any scored tour had flown.

  python -B report_numbers.py --results DIR --trials FILE --verdict VERDICT.json --second VERIFY_G4.txt [--d3 D3_READING.json] [--json]
  python -B report_numbers.py --d3 D3_READING.json            only the planned-fault practice tours (template F)

--verdict  the .json that verdict.py kept beside the results (verdict_runs/)
--second   what the second judge printed about every tour, with its last line "exit N", saved outside the repository:
           python -B tools/g4_criteria_dump.py --results DIR > crit.json
           python -B tools/verify_g4.py --results DIR --trials FILE --compare crit.json > second.txt

Prints one line per placeholder: {{NAME}} = value   [where it comes from]. It writes no file. Exit codes:
  0  all numbers printed
  2  refused: a source is missing, incomplete or cannot be read
  3  refused: the two judges differ. Both readings are printed, and the facts that neither of them decides (starts, repeats, joints), but no count of good tours
     and no measured value as if it were agreed
  4  refused: the sources contradict each other (another run's verdict, a changed record, a later verdict than the one of record)
The first and the last line say what the data are. Only the registered list of 30 tours in scored mode is called SCORED RUN; practice rounds and made-up
data never are.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
from collections import Counter  # noqa: E402
from datetime import datetime  # noqa: E402
from math import degrees, pi  # noqa: E402
from pathlib import Path  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
REGISTERED = REPO / "experiments/E9_scored_g4/scored_trials.json"
TURN = {1: 90, 2: 180, 3: -90}            # quarter turns of a step -> degrees of arm B's last joint
SHEET_J2, SHEET_WRIST = 116.0, 180.0      # the maker's data sheet: degrees, degrees per second (registration, section 12, items 22 and 23)
D10_HOURS, CAP_HOURS = 8.95, 120          # section 6
NAMES = {"A": "passed", "B": "not passed, a tour failed", "C": "not passed, the judges disagree", "D": "invalid", "E1": "not passed, ended by the rules for interruptions",
         "E2": "not passed, stopped with tours missing", "N": "no result yet", "F": "the planned-fault practice tours did not all pass, no scored run"}

# given although the judges differ: both readings, and facts that no judge decides
UNDISPUTED = {"VERDICT", "VERDICT_FINAL", "VERDICT_BY_RECORDS", "VERDICT_FILES", "SECOND_JUDGE", "FIRST_PASSES", "SECOND_PASSES", "JUDGES_DIFFER", "MISSING_TOURS", "PROBLEMS", "STILL_OPEN", "STOPS_CLEAN", "STOPS_FAULT", "J2_PLANNED",
              "J2_FLOWN", "WRIST_FLOWN", "REPLACED", "STARTS", "INTERRUPTIONS", "ENDED_BY", "RUN_STOPPED", "LOST_TOURS", "REPEATS", "REPEATS_BROKEN_OFF", "REPEATS_ASKED", "EXCEPTIONS", "FIRST_START", "LAST_RECORD", "COMPUTE_HOURS", "MEMORY_MAX",
              "WAITED_FOR_MEMORY", "RUN_COMMIT", "MANIFEST_SHA"}


class Refuse(Exception):
    def __init__(self, code: int, why: str, lines=()):
        super().__init__(why)
        self.code, self.lines = code, list(lines)


def raw(p, what: str) -> bytes:
    if p is None or not Path(p).is_file():
        raise Refuse(2, f"source missing: {what} ({p})")
    return Path(p).read_bytes()


def parsed(b: bytes, what: str) -> dict:
    try:
        x = json.loads(b)
    except ValueError as e:
        raise Refuse(2, f"source cannot be read: {what}: {e}") from e
    if not isinstance(x, dict):
        raise Refuse(2, f"source is not what it should be: {what}")
    return x


def load(p, what: str) -> dict:
    return parsed(raw(p, what), f"{what} ({p})")


def lines_of(p, what: str) -> list:
    return [parsed(x, f"{what} ({p})") for x in raw(p, what).splitlines() if x.strip()]


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def num(x, n=3) -> str:
    return "-" if x is None else f"{x:.{n}f}"


def second_judge(text: str) -> dict:
    """What tools/verify_g4.py printed: its word, its exit code, pass or fail of every tour, its comparison with the first judge."""
    word = re.search(r"^re-judged status: (NOT PASSED|PASS|INCOMPLETE|INVALID)", text, re.M)
    end = re.findall(r"^exit (\d+)\s*$", text, re.M)
    same = re.search(r"^comparison with .*: (\d+) of (\d+) tours agree", text, re.M)
    if not word or not end or not same:
        raise Refuse(2, "source incomplete: the second judge's output needs the lines 're-judged status', 'comparison with' (--compare) and 'exit N'")
    tours = {m[1]: m[2] == "PASS" for m in re.finditer(r"^  (\S+) \S+ +\S+ +(PASS|FAIL)\b", text, re.M)}
    return {"word": word[1], "exit": int(end[-1]), "agree": (int(same[1]), int(same[2])), "tours": tours, "says": [x.strip() for x in re.findall(r"^  DISAGREE .*$", text, re.M)]}


def rolls(steps: list) -> dict:
    """Step -> degrees that arm B's last joint has rolled since the last turn, for pads that had to change (the rule of D61's arm_moves.rolls_of_b)."""
    out, pads, rolled = {}, "y", 0
    for i, s in enumerate(steps):
        if s["kind"] == "reorient" or (s["kind"] == "handoff" and s["edge"][1] != "A"):
            continue
        axis = "y" if s["kind"] == "turn" else s["edge"][4][-1]
        out[i] = rolled = rolled + 90 * (axis != pads)
        pads, rolled = axis, 0 if s["kind"] == "turn" else rolled
    return out


def of_plan(plan: dict, where) -> tuple[dict, dict]:
    """(operation -> largest angle of arm A's joint 2 in a carry, operation -> way back of arm B's last joint after a turn), in degrees, as commanded."""
    try:
        if len(plan["steps"]) != len(plan["ops"]):
            raise KeyError("steps and operations differ")
        r, two, back = rolls(plan["steps"]), {}, {}
        for i, (s, o) in enumerate(zip(plan["steps"], plan["ops"])):
            if o["op"] == "carry":
                two[i] = max(degrees(q[1]) for q in o["plan"]["chosen"]["waypoints"])
            if s["kind"] == "turn":
                back[i] = abs(TURN[s["edge"][3]] + (r[i] if s["face_dir"] == "+x" else 0))
        return two, back
    except (KeyError, IndexError, TypeError) as e:
        raise Refuse(2, f"source incomplete: plan {where}: {type(e).__name__} {e}") from e


def turns(rec: dict) -> list:
    """(operation, name, log) of every recorded turn, in the order flown (as criteria.turn_entries)."""
    ops = [i for i, o in enumerate(rec.get("ops") or []) if str(o).startswith("turn")]
    return [(i, tag, tl) for i, (tag, tl) in zip(ops, (rec.get("turn_logs") or {}).items())]


def releases(rec: dict) -> list:
    """Every drop check and watch of a record, once."""
    seen = [x for x in rec.get("A7d_log") or [] if isinstance(x, dict)]
    for h in (rec.get("handoff_logs") or {}).values():
        seen += [x for x in h.get("A7d") or [] if x not in seen]
    return seen


def stopped_by(rec: dict) -> str:
    """Which of the robot's rules stopped the tour; for a drop also whether it was the check or the watch (as fault_smoke_d3/reading.py)."""
    if rec.get("harness_exception"):
        return f"broken off by an error of the program: {str(rec['harness_exception'])[:120]}"
    ss = rec.get("safe_stop") or {}
    why = str(ss.get("reason") or "no stop")
    drop = [x for x in releases(rec) if x.get("result") == "drop" and str(x.get("k")) == str(ss.get("k"))] if ss and not why.startswith("A2/I1") else []
    return why + (f" ({'the watch' if drop[-1].get('mode') == 'watch' else 'the check itself'})" if drop else "")


def outcome(v: dict, differ: bool) -> str:
    """The letter of the template. The verdict's own words decide; nothing is judged here."""
    word, by_records = v.get("status"), v.get("status_by_the_records")
    if not v.get("final") or word not in ("PASS", "NOT PASSED", "INVALID"):
        return "N"
    if word == "INVALID":
        return "D"
    if (v.get("rule6") or {}).get("failed") or v.get("failed_by_rule"):
        return "E1"
    if v.get("stopped_incomplete") or v.get("failed_while_incomplete") or any("without a record" in str(x) for x in v.get("problems") or []):
        return "E2"
    if differ or word == "NOT PASSED" and by_records == "PASS":
        return "C"
    return "A" if word == "PASS" else "B"


def d3_values(p) -> tuple[list, bool]:
    d = load(p, "the reading of the five planned-fault practice tours (D-3)")
    if "whole" not in d or not isinstance(d.get("per_tour"), dict):
        raise Refuse(2, f"source is not a reading of fault_smoke_d3/reading.py: {p}")
    per = [f"{t} {x.get('fault')}: tour {x.get('tour')}, reaction {x.get('reaction')}" + "".join(f", {lead}{x[k]}" for k, lead in (("failing", "failing "), ("must_be_said", ""), ("why", "")) if x.get(k))
           for t, x in d["per_tour"].items()]
    return [("D3_WORD", d["whole"], "D-3 reading: whole"), ("D3_PASSED", f"{sum(x.get('tour') == 'PASSED' for x in d['per_tour'].values())} of 5", "D-3 reading: per_tour.tour"),
            ("D3_TOURS", "; ".join(per), "D-3 reading: per_tour"), ("D3_ALSO", d.get("also") or "nothing", "D-3 reading: also"), ("D3_JUDGES", d.get("judges"), "D-3 reading: judges"),
            ("D3_FILES", d.get("files_do_not_hold_together") or "no finding", "D-3 reading: files_do_not_hold_together")], d["whole"] == "ALL FIVE PASSED"


def maker_limits(man: dict, recs: dict, root: Path, add) -> None:
    """Arm A's joint 2 and the way back of arm B's wrist, from the plans; what was flown, from the records."""
    planned, flown, back = [], [], []
    for t in man["trials"]:
        key = f"{t['exp']}/{t['tid']}"
        two, ways = of_plan(load(root / t["plan"], "a compiled plan"), t["plan"])
        planned += [(key, x) for x in two.values()]
        if key in recs:
            rec = recs[key][1]
            flown += [(key, x) for i, x in two.items() if i < (rec.get("ops_completed") or 0)]
            back += [ways[i] for i, _, tl in turns(rec) if isinstance(tl.get("move"), dict) and tl["move"].get("jam_stop") is None]

    def tell(w):
        far = [(k, x) for k, x in w if x > SHEET_J2 + 1e-6]
        return f"{len(far)} of {len(w)} carries, in {len({k for k, _ in far})} tours; largest angle {max((x for _, x in w), default=0):.1f} degrees"
    fast = [x for x in back if x * pi / 2 > SHEET_WRIST]                     # half a cosine in one second: the peak is pi/2 times the way
    add("J2_PLANNED", tell(planned), "plans: joint 2 in the waypoints of the carries")
    add("J2_FLOWN", tell(flown), "the same, operations completed in the records")
    add("WRIST_FLOWN", f"{len(fast)} of {len(back)} turns" + "".join(f", {n} back by {x} degrees" for x, n in sorted(Counter(fast).items())) + f"; largest commanded peak {max(back, default=0) * pi / 2:.0f} degrees per second",
        "plans: turns and pad changes; records: turn_logs that were not stopped")


def tf5_times(out: Path, recs: dict, keys: list) -> tuple[str, list]:
    """The first judge's own times of the TF5 tours, and the tours that needed the exception of P-295."""
    sys.path.insert(0, str(REPO))
    import numpy as np

    from experiments.E9_scored_g4 import criteria as C
    said, used = [], []
    for k in keys:
        p = out / f"{k}.trace.npz"
        raw(p, f"recording of {k}")
        with np.load(p, allow_pickle=False) as z:
            x = C.tf5_latency(recs[k][1], z["tr"])
        used += [k] if x["in_contact_at_end"] and x["status"] == "PASS" else []
        said.append(f"{k}: {x['status']}, {num(x['latency_last_contact_s'])} s after the last touch, {num(x.get('latency_first_unsupported_s (reported)'))} s after the cube first lost its support")
    return "; ".join(said) or "no such tour flown", used


def collect(a) -> tuple[str, str, list]:
    """(what the data are, letter of the template, [(placeholder, value, source)])."""
    out, trials_raw = Path(a.results), raw(a.trials, "the trial list")
    v, two = load(a.verdict, "the kept verdict"), second_judge(raw(a.second, "the second judge's output").decode("utf-8", "replace"))
    man_raw = raw(out / "MANIFEST.json", "MANIFEST.json")
    man, registered = parsed(man_raw, "MANIFEST.json"), parsed(trials_raw, "the trial list")
    starts, ledger = lines_of(out / "STARTS.txt", "STARTS.txt"), lines_of(out / "LEDGER.txt", "LEDGER.txt")
    in_scored_mode = v.get("mode") == "scored"
    scored = in_scored_mode and sha(trials_raw) == sha(raw(REGISTERED, "the registered list"))
    kind = "SCORED RUN" if scored else "MADE-UP OR COPIED DATA, NOT THE SCORED RUN" if in_scored_mode else "PRACTICE ROUND, NOT A SCORED RESULT"
    # ---- do the sources belong together?
    if v.get("mode") != man.get("mode") or v.get("manifest_sha256") != sha(man_raw):
        raise Refuse(4, "the verdict was made for another run: mode or MANIFEST.json differ")
    order = [f"{t['exp']}/{t['tid']}" for t in man["trials"]]
    if order != [f"{t['exp']}/{t['tid']}" for t in registered["trials"]]:
        raise Refuse(4, "the trial list is not the one of the run")
    if v.get("n_starts") != len(starts):
        raise Refuse(4, f"the verdict knows {v.get('n_starts')} starts, STARTS.txt has {len(starts)}")
    if v.get("status") == "RERUN_REQUIRED":
        raise Refuse(4, "the verdict program read the files twice and did not find the same: that is no verdict, it has to be run again (section 7.4)")
    recs, booked = {}, {f"{x['exp']}/{x['tid']}": x["sha256"] for x in ledger}
    for t, k in zip(man["trials"], order):
        if (out / f"{k}.json").is_file():
            b = raw(out / f"{k}.json", "a record")
            if booked.get(k) != sha(b):
                raise Refuse(4, f"record {k} is not the one in LEDGER.txt")
            recs[k] = (t, parsed(b, f"record {k}"))
    first = {k: bool(x["pass"]) for k, x in (v.get("records") or {}).items()}
    if set(first) != set(recs) or set(booked) != set(recs):
        raise Refuse(4, f"records: {len(recs)} files, {len(booked)} in LEDGER.txt, {len(first)} judged")
    every = []
    if in_scored_mode:                                                       # section 5.6: the verdict of record is the first final one
        every = [(p.name, x.get("status"), bool(x.get("final"))) for p in sorted(Path(a.verdict).parent.glob("VERDICT_*.json")) for x in [load(p, "a kept verdict")]]
        finals = [(n, s) for n, s, f in every if f]
        if len({s for _, s in finals}) > 1:
            raise Refuse(4, f"kept final verdicts with different words: {finals}. Section 5.6: to be reviewed, no report")
        if finals and finals[0][0] != Path(a.verdict).name:
            raise Refuse(4, f"the verdict of record is the first final one, {finals[0][0]}, not {Path(a.verdict).name}")
    vals: list = []

    def add(name, value, source):
        vals.append((name, value, source))
    # ---- the two judges
    asked, by_records = v.get("second_judge"), v.get("status_by_the_records", v.get("status"))
    mine = {k.split("/", 1)[1]: x for k, x in first.items()}
    differ = []
    if mine != two["tours"]:
        differ.append(f"tours judged differently: {', '.join(sorted(t for t in {*mine, *two['tours']} if mine.get(t) != two['tours'].get(t)))}")
    if two["agree"] != (len(mine), len(mine)):
        differ.append(f"the second judge's comparison agrees on {two['agree'][0]} of {two['agree'][1]} tours")
    if asked and asked.get("differs"):
        differ.append(f"the verdict found a difference when it asked the second judge: {asked.get('word')}, exit {asked.get('exit')}")
    # a run stated as stopped reads NOT PASSED in verdict.py (F2), while the second judge, who is not told of the stop, says INCOMPLETE: no difference
    if by_records in ("PASS", "NOT PASSED") and two["word"] != by_records and not (v.get("stopped_incomplete") and two["word"] == "INCOMPLETE"):
        differ.append(f"by the records the first judge says {by_records}, the second {two['word']}")
    if asked and not differ and (asked.get("word"), asked.get("exit")) != (two["word"], two["exit"]):
        raise Refuse(4, f"the saved output of the second judge ({two['word']}, exit {two['exit']}) is not what the verdict got ({asked.get('word')}, exit {asked.get('exit')})")
    letter = outcome(v, bool(differ)) if in_scored_mode else "none, a practice round has no G4 result"
    add("VERDICT", v.get("status"), "verdict: status")
    add("VERDICT_FINAL", "yes" if v.get("final") else "no", "verdict: final")
    add("VERDICT_BY_RECORDS", by_records, "verdict: status_by_the_records")
    add("VERDICT_FILES", "; ".join(f"{n}: {s}, {'final' if f else 'not final'}" for n, s, f in every) or "not kept beside the results", "every VERDICT_*.json beside the one given")
    add("SECOND_JUDGE", f"{two['word']}, exit {two['exit']}", "second judge: 're-judged status', 'exit'")
    add("FIRST_PASSES", f"{sum(mine.values())}: {', '.join(k for k, x in mine.items() if x) or 'none'}", "verdict: records.pass")
    add("SECOND_PASSES", f"{sum(two['tours'].values())}: {', '.join(k for k, x in two['tours'].items() if x) or 'none'}", "second judge: per tour")
    if differ:
        add("JUDGES_DIFFER", "; ".join(differ + two["says"]), "verdict: second_judge; second judge: comparison")
    add("JUDGES_AGREE", f"{two['agree'][0]} of {two['agree'][1]}", "second judge: 'comparison with'")
    # ---- the tours
    asked_for = Counter(t["fault"] or "clean" for t in man["trials"])
    clean, faulty = [k for k in recs if recs[k][0]["fault"] is None], [k for k in recs if recs[k][0]["fault"] is not None]
    why = v.get("failure_reasons") if isinstance(v.get("failure_reasons"), dict) else {}
    upper = (v.get("clean") or {}).get("failure_rate_upper95")
    add("CLEAN_GOOD", f"{sum(first[k] for k in clean)} of {asked_for['clean']}", "verdict: records; MANIFEST: trials")
    add("FAULT_GOOD", f"{sum(first[k] for k in faulty)} of {len(order) - asked_for['clean']}", "verdict: records; MANIFEST: trials")
    add("FAULT_GOOD_EACH", "; ".join(f"{f} {sum(first[k] for k in faulty if recs[k][0]['fault'] == f)} of {n}" for f, n in sorted(asked_for.items()) if f != "clean") or "no planned-fault tour in the list", "verdict: records; MANIFEST: trials.fault")
    add("CLEAN_RATE_UPPER", f"{100 * upper:.1f} %" if upper is not None and len(clean) == asked_for["clean"] else "not given, tours are missing", "verdict: clean.failure_rate_upper95 (one-sided 95 %)")
    add("FAILED_TOURS", "; ".join(f"{k} ({recs[k][0]['fault'] or 'clean'}): first {w.get('first_failing')}, all {', '.join(w.get('criteria') or []) or None}, cause {w.get('reason')}, robot: {stopped_by(recs[k][1])}"
                                  for k in first if not first[k] for w in [why.get(k) or {}]) or "none", "verdict: failure_reasons; record: safe_stop")
    add("MISSING_TOURS", ", ".join(k for k in order if k not in recs) or "none", "MANIFEST: trials without a record")
    add("PROBLEMS", "; ".join(map(str, v.get("problems") or [])) or "none", "verdict: problems")
    add("STILL_OPEN", "; ".join(map(str, [*(v.get("unresolved_inputs") or []), *(v.get("unresolved") or [])])) or "nothing", "verdict: unresolved_inputs, unresolved")
    # ---- turns and handoffs
    flown = [(k, tag, tl) for k in recs for _, tag, tl in turns(recs[k][1]) if isinstance(tl.get("move"), dict)]
    free = [x for x in flown if x[2].get("fault") is None]
    twist = [(tl["move"]["core_rot_deg"], k, tag, tl.get("face")) for k, tag, tl in free if isinstance(tl["move"].get("core_rot_deg"), (int, float))]
    big, known = max((x for x, k, *_ in twist if k in clean), default=None), (v.get("per_turn_max (G4-1)") or {}).get("core_rot_deg")
    if v.get("per_turn_max (G4-1)") and (big is None) != (known is None) or None not in (big, known) and abs(big - known) > 1e-9:
        raise Refuse(4, f"largest twist in the clean tours: {big} from the records, {known} in the verdict")
    aimed = [x for x, k, tag, face in twist if str(face).endswith("2") and tag.lstrip("t").rstrip("+") in ((recs[k][1].get("aim") or {}).get("angles_deg") or {})]
    m, h = v.get("per_turn_max (G4-1)") or {}, v.get("per_handoff (G4-1)") or {}
    pose, checks = h.get("pose_change") or {}, [x for k in recs for x in releases(recs[k][1]) if x.get("mode") != "watch"]
    add("TURNS_FLOWN", f"{len(free)} without a fault of their own, {len(flown) - len(free)} with one", "records: turn_logs")
    add("TWIST_MAX", "no turn flown" if not twist else "{:.3f} degrees ({} {} {})".format(*max(twist)), "records: turn_logs.move.core_rot_deg, turns without a fault of their own; clean tours compared with verdict: per_turn_max")
    add("TWIST_ABOVE", f"{sum(x[0] > 2.0 for x in twist)} of {len(twist)}", "the same, above 2.0 degrees")
    add("AIMED_HALF_TURNS", f"{len(aimed)}, above 2.0 degrees: {sum(x > 2.0 for x in aimed)}" + (f", mean square {sum(x * x for x in aimed) / len(aimed):.2f} deg2" if aimed else ""), "records: aim.angles_deg, turn_logs")
    add("TURN_ERROR_MAX", num(m.get("turn_error_deg")) + " degrees", "verdict: per_turn_max (G4-1), clean tours")
    add("DRIFT_MAX", num(m.get("nontarget_drift_deg")) + " degrees", "verdict: per_turn_max (G4-1), clean tours")
    add("SLIP_MAX", num(m.get("core_slip_mm")) + " mm", "verdict: per_turn_max (G4-1), clean tours")
    add("HANDOFF_MAX", f"{num(pose.get('max_translation_mm'))} mm and {num(pose.get('max_rotation_deg'))} degrees in {pose.get('n')} handoffs", "verdict: per_handoff (G4-1).pose_change, clean tours")
    add("RELEASES", f"{len(checks)}, looked at more than once: {sum(len(x.get('windows') or []) > 1 for x in checks)}", "records: A7d_log, handoff_logs.A7d, without the watch")
    add("STOPS_CLEAN", "; ".join(f"{k}: {stopped_by(recs[k][1])}" for k in clean if recs[k][1].get("safe_stop")) or "none", "records: safe_stop, A7d_log")
    add("STOPS_FAULT", "; ".join(f"{k} {recs[k][0]['fault']}: {stopped_by(recs[k][1])}" for k in faulty) or "no planned-fault tour flown", "records: safe_stop, A7d_log")
    times, used = tf5_times(out, recs, [k for k in faulty if recs[k][0]["fault"] == "TF5"])
    add("TF5_TIMES", times, "criteria.tf5_latency on record and recording")
    maker_limits(man, recs, a.plan_root or REPO, add)
    # ---- replaced, lost, repeated, exceptions
    none = "none" if in_scored_mode else "not read by the verdict of a practice round"
    pl, r6, sc, drawn_again = v.get("plans") or {}, v.get("rule6") or {}, v.get("selfcheck") or {}, man.get("skipped_draws") or []
    sep, events = pl.get("separate") or {}, r6.get("events") or []
    add("REPLACED", f"{len(drawn_again)} of {len(order) + len(drawn_again)} draws (path touches: {sep.get('path_touches', 'not counted')}, place out of reach: {sep.get('target_out_of_reach', 'not counted')}, "
        f"cannot be planned: {pl.get('excluded')}, cannot be compiled: {pl.get('compile_failures')})", "MANIFEST: skipped_draws; verdict: plans")
    add("STARTS", f"{len(starts)} of at most 6", "STARTS.txt")
    add("INTERRUPTIONS", "; ".join(f"{e['what']} ({e['time']}): {e['cause'] or 'CAUSE NOT WRITTEN DOWN'}" + (f" ({e['own_error']})" if e.get("own_error") else "") for e in events) or none, "verdict: rule6.events")
    add("ENDED_BY", "; ".join([*(r6.get("failed") or []), *([v["failed_by_rule"]] if v.get("failed_by_rule") else [])]) or "no rule", "verdict: rule6.failed, failed_by_rule")
    add("RUN_STOPPED", v.get("run_stopped") or ("six starts used" if len(starts) >= 6 and letter == "E2" else "not stated"), "verdict: run_stopped; STARTS.txt")
    add("LOST_TOURS", "; ".join(f"{x['key']} ({x['start']}), repeated identically: {'yes' if x['repeated'] else 'NO'}" for x in r6.get("lost") or []) or none, "verdict: rule6.lost")
    add("REPEATS", "; ".join(f"{x['key']}: {'identical' if x['identical'] else 'NOT IDENTICAL'}" for x in sc.get("attempts") or []) or "none", "verdict: selfcheck.attempts")
    add("REPEATS_BROKEN_OFF", len(sc.get("aborted") or []), "verdict: selfcheck.aborted")
    add("REPEATS_ASKED", ", ".join(sc.get("registered") or []) or "none registered", "trial list: selfcheck_rerun")
    unknown, row = sum(e.get("cause") == "not shown" for e in events), (registered.get("gap_check") or {}).get("go_on_row")
    say = [f"a late stop counts because the cube still touched a finger (P-295): {', '.join(used)}"] * bool(used) + [f"interruption without a shown cause (one is allowed): {unknown}"] * bool(unknown)
    say += [f"flown in spite of a gap below 5 mm: {row}"] * bool(row) + [f"second tries at a handoff in clean tours (allowed if they succeed, P-183 D4 (a)): {h.get('retries_total')}"] * bool(h.get("retries_total"))
    add("EXCEPTIONS", "; ".join(say + [f"torn last line set aside after a power cut: {x['file']}" for x in v.get("set_aside") or []]) or "none", "criteria.tf5_latency; verdict: rule6, per_handoff, set_aside; trial list: gap_check")
    # ---- the run
    hours = sum(r.get("wall_s") or 0 for _, r in recs.values()) / 3600
    add("COMPUTE_HOURS", f"{hours:.1f}" + (f", with the {D10_HOURS} of practice round 1 {hours + D10_HOURS:.1f} (above {CAP_HOURS} the user is told)" if in_scored_mode else ""), "records: wall_s; lost tours and repeats are not in it")
    add("FIRST_START", starts[0].get("time") if starts else "no start", "STARTS.txt")
    add("LAST_RECORD", datetime.fromtimestamp(max((out / f"{k}.json").stat().st_mtime for k in recs)).astimezone().isoformat(timespec="seconds") if recs else "no record", "file time of the records; right only in the folder the run wrote, not in a clone")
    add("MEMORY_MAX", f"{max((r.get('peak_rss_mb') or 0 for _, r in recs.values()), default=0):.0f} MB", "records: peak_rss_mb")
    add("WAITED_FOR_MEMORY", sum(bool(r.get("mem_wait")) for _, r in recs.values()), "records: mem_wait")
    add("SPEED", f"{num((v.get('throughput (G4-7, reported)') or {}).get('rtf_median'))} times real time", "verdict: throughput (G4-7), middle value")
    add("RUN_COMMIT", man.get("commit"), "MANIFEST: commit")
    add("MANIFEST_SHA", sha(man_raw), "MANIFEST.json")
    if scored or a.d3:
        more, good = d3_values(a.d3)
        vals += more
        if scored and not good:
            raise Refuse(4, "a scored run exists although the five planned-fault practice tours did not all pass: to be settled with the user first")
    if differ:
        raise Refuse(3, "the two judges differ. Only both readings are given, and the facts that neither of them decides",
                     [f"DATA: {kind}", f"TEMPLATE: {letter}" + (f" ({NAMES[letter]}), with the judges' block of template C" if letter in NAMES else ""), *shown([x for x in vals if x[0] in UNDISPUTED or x[0].startswith("D3_")]), f"DATA: {kind}"])
    return kind, letter, vals


def shown(vals: list) -> list:
    return [f"{{{{{n}}}}} = {x}   [{s}]" for n, x, s in vals]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for n in ("results", "trials", "verdict", "second", "d3", "plan-root"):
        ap.add_argument(f"--{n}", type=Path)
    ap.add_argument("--json", action="store_true", help="the same as JSON")
    a = ap.parse_args(argv)
    try:
        if a.d3 and not any((a.results, a.trials, a.verdict, a.second)):
            vals, good = d3_values(a.d3)
            kind, letter = "THE FIVE PLANNED-FAULT PRACTICE TOURS, UNSCORED", "none, all five passed" if good else "F"
        elif a.results is None:
            raise Refuse(2, "source missing: the results folder (--results)")
        else:
            kind, letter, vals = collect(a)
    except Refuse as e:
        print("\n".join([f"REFUSED (exit {e.code}): {e}", *e.lines]))
        return e.code
    if a.json:
        print(json.dumps({"data": kind, "template": letter, "values": {n: x for n, x, _ in vals}, "sources": {n: s for n, _, s in vals}}, indent=1, default=str))
    else:
        print("\n".join([f"DATA: {kind}", f"TEMPLATE: {letter}" + (f" ({NAMES[letter]})" if letter in NAMES else ""), *shown(vals), f"DATA: {kind}"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
