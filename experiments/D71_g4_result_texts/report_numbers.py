"""D71: the numbers for RESULT_REPORT_TEMPLATES.md. Read-only; decides nothing; no simulation. Written 2027-01-01, before any scored tour had flown.

  python -B report_numbers.py --results DIR --trials FILE --verdict VERDICT.json --second VERIFY_G4.txt [--d3 D3_READING.json [--d3-row P-NNN]]
                              [--analysis FILE] [--json]
  python -B report_numbers.py --d3 D3_READING.json            only the planned-fault practice tours (template F)

--verdict  the .json that verdict.py kept beside the results (verdict_runs/)
--second   what the second judge printed about every tour, with its last line "exit N", saved outside the repository:
           python -B tools/g4_criteria_dump.py --results DIR > crit.json
           python -B tools/verify_g4.py --results DIR --trials FILE --compare crit.json > second.txt
--d3-row   the row of the decision log with which the user allowed the scored run although the five planned-fault tours did not all clearly pass
--analysis the report of the cause analysis that section 5.3 requires when a cube slides more than 0.10 mm after a carry; without it no pass is claimed (letter AW)

Prints one line per placeholder: {{NAME}} = value   [where it comes from]. It writes no file. Exit codes:
  0  all numbers printed
  2  refused: a source is missing, incomplete or cannot be read. One exception: if the verdict is INVALID by the records, damaged files are its cause; then it is
     reported, and every value names what could not be used
  3  refused: the two judges differ. Both readings are printed, and the facts that neither of them decides (starts, repeats, joints), but no count of good tours
     and no measured value as if it were agreed
  4  refused: the sources contradict each other (another run's verdict, a changed record, a later verdict than the one of record)
A missing source is always named; it never reads as "none" or 0. While there is no final verdict only the letter N, what is open, the starts and the hours are
printed, so that nobody sees the outcome of a tour. Changed on 2027-01-01 after the review (REVIEW_D71.md), see REPAIRS_D71.md.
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
NAMES = {"A": "passed", "AW": "every tour passed, but no pass is claimed before the required cause analysis is reported", "B": "not passed, a tour failed", "C": "not passed, the judges disagree", "D": "invalid", "E1": "not passed, ended by the rules for interruptions",
         "E2": "not passed, stopped with tours missing", "N": "no result yet", "F": "the planned-fault practice tours did not all pass, no scored run"}

# given although the judges differ: both readings, and facts that no judge decides
UNDISPUTED = {"VERDICT", "VERDICT_FINAL", "VERDICT_BY_RECORDS", "VERDICT_FILES", "SECOND_JUDGE", "FIRST_PASSES", "SECOND_PASSES", "JUDGES_DIFFER", "MISSING_TOURS", "PROBLEMS", "STILL_OPEN", "STOPS_CLEAN", "STOPS_FAULT", "J2_PLANNED",
              "J2_FLOWN", "WRIST_FLOWN", "REPLACED", "STARTS", "INTERRUPTIONS", "ENDED_BY", "RUN_STOPPED", "LOST_TOURS", "REPEATS", "REPEATS_BROKEN_OFF", "REPEATS_ASKED", "EXCEPTIONS", "FIRST_START", "LAST_RECORD", "COMPUTE_HOURS", "MEMORY_MAX",
              "WAITED_FOR_MEMORY", "RUN_COMMIT", "MANIFEST_SHA", "FAILED_AT_BOTH", "FAILED_AT_ONE", "OTHER_REASON", "CAUSE_ANALYSIS", "RELEASES", "STORED_LARGEST"}
NEEDED_WHEN_DIFFER = ("CLEAN_GOOD", "FAULT_GOOD", "FAILED_TOURS", "TWIST_MAX", "DRIFT_MAX", "START_OFFSET_MAX")           # templates D, E1 and E2 name them; if the judges differ they are named as not given
CARRIES, TURN_MAX, HANDOFFS, SPEED_ = "carries (reported, N-R3-2 A)", "per_turn_max (G4-1)", "per_handoff (G4-1)", "throughput (G4-7, reported)"
# what verdict.py writes into every scored verdict; if one is missing, it is named and nothing is read as "none"
FIELDS = ("status", "final", "integrity", "manifest_sha256", "n_starts", "status_by_the_records", "records", "problems", "unresolved", "unresolved_inputs", "rule6", "selfcheck", "set_aside", "plans", "second_judge", "run_stopped",
          "failed_by_rule", "clean", CARRIES, TURN_MAX, HANDOFFS, SPEED_)
SUB = {"rule6": ("failed", "events", "lost"), "selfcheck": ("attempts", "aborted", "registered", "nonidentical", "folder_problems"), CARRIES: ("rca_required", "not_computable")}
DECISIONS = REPO / "docs/DECISION_LOG.md"
ALLOWS = re.compile(r"^\| P-[0-9]+ \| \*\*[^*]*\bscored (?:G4 )?(?:run|test)\b[^*]*\bmay (?:be started|start)\b", re.I)      # the bold words at the beginning of the row, not a "NOT covered: the scored run" further on
D3_TOURS = {"28135": "TF1", "28137": "TF2", "28139": "TF3", "28141": "TF4", "28143": "TF5"}      # registration, section 0, item 15
ODD = (KeyError, IndexError, TypeError, AttributeError, ValueError)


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
    run = re.search(r"^mode: \S+ \(manifest commit (.*?)\); (\d+) registered trials, (\d+) records, (\d+) start", text, re.M)
    if not word or not end or not same or not run:
        raise Refuse(2, "source incomplete: the second judge's output needs the lines 'mode: ... (manifest commit ...)', 're-judged status', 'comparison with' (--compare) and 'exit N'")
    tours = {m[1]: m[2] == "PASS" for m in re.finditer(r"^  (\S+) \S+ +\S+ +(PASS|FAIL)\b", text, re.M)}
    return {"word": word[1], "exit": int(end[-1]), "agree": (int(same[1]), int(same[2])), "tours": tours, "says": [x.strip() for x in re.findall(r"^  DISAGREE .*$", text, re.M)],
            "run": (run[1], int(run[2]), int(run[3]), int(run[4]))}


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
        said = [x.strip() for x in str(rec["harness_exception"]).splitlines() if x.strip()]
        return f"broken off by an error of the program: {said[-1][:200] if said else 'not named'}"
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


def row_of_the_user(number: str) -> str:
    """The row with which the user allowed the scored run although D-3 was not clearly passed; checked as far as a program can."""
    rows = [r for r in raw(DECISIONS, "the decision log").decode("utf-8").splitlines() if r.startswith(f"| {number} |")]
    if not re.fullmatch(r"P-[0-9]+", number) or len(rows) != 1:
        raise Refuse(2, f"--d3-row: the decision log does not have exactly one row {number!r}")
    last = rows[0].rstrip().rstrip("|").rsplit("|", 1)[-1]
    if "APPROVED" not in last or re.search("NOT APPROVED|STANDING", last, re.I) or not re.search("planned-fault|D-3", rows[0]) or not ALLOWS.search(rows[0]):
        raise Refuse(2, f"--d3-row: {number} is no approval by the user that names the planned-fault tours and whose bold words say that the scored run may start (many older rows name both only as not approved)")
    return f"{number}: {last.strip(' *')}"


def d3_values(p, row=None) -> tuple[list, bool]:
    d = load(p, "the reading of the five planned-fault practice tours (D-3)")
    per_tour, word = d.get("per_tour"), d.get("whole")
    if not isinstance(word, str) or not isinstance(per_tour, dict) or not all(isinstance(x, dict) for x in per_tour.values()):
        raise Refuse(2, f"source is not a reading of fault_smoke_d3/reading.py: {p}")
    passed = sum(x.get("tour") == "PASSED" for x in per_tour.values())
    flown = {"".join(c for c in t if c.isdigit()): x.get("fault") for t, x in per_tour.items()}
    if word != "THE USER DECIDES" and (flown != D3_TOURS or (word == "ALL FIVE PASSED") != (passed == 5)):
        raise Refuse(4, f"the D-3 reading contradicts itself or is of other tours: {word!r}, {passed} passed, tours {flown}")
    good = word == "ALL FIVE PASSED"
    per = [f"{t} {x.get('fault')}: tour {x.get('tour')}, reaction {x.get('reaction')}" + "".join(f", {lead}{x[k]}" for k, lead in (("failing", "failing "), ("must_be_said", ""), ("why", "")) if x.get(k))
           for t, x in per_tour.items()]
    broke = d.get("starts_that_broke_off")                                   # the word of the reading does not count them (D3_READINGS_BEFORE_RUN.md, question 8)
    if broke is None:
        each = [f"{t}: {', '.join(x['breaks'])}" for t, x in per_tour.items() if x.get("breaks")]
        broke = (each + ["a start that broke off with no tour open is not in this reading"]) if all("breaks" in x for x in per_tour.values()) and per_tour else ["not given: the reading does not say it"]
    allowed = "not needed, all five passed" if good else row_of_the_user(row) if row else "no row named, so nothing here allows a scored run"
    return [("D3_WORD", word, "D-3 reading: whole"), ("D3_PASSED", f"{passed} of 5", "D-3 reading: per_tour.tour"),
            ("D3_TOURS", "; ".join(per) or "no tour in the reading", "D-3 reading: per_tour"), ("D3_ALSO", d.get("also") or "nothing", "D-3 reading: also"),
            ("D3_BREAKS", "; ".join(map(str, broke)) or "none", "D-3 reading: starts_that_broke_off, per_tour.breaks"),
            ("D3_JUDGES", d.get("judges") or "not given in the reading", "D-3 reading: judges"),
            ("D3_FILES", d.get("files_do_not_hold_together") or "no finding", "D-3 reading: files_do_not_hold_together"), ("D3_ROW", allowed, "decision log: the row named with --d3-row")], good


def maker_limits(man: dict, recs: dict, root: Path, add) -> None:
    """Arm A's joint 2 and the way back of arm B's wrist, from the plans; what was flown, from the records."""
    planned, flown, back, unknown, held = [], [], [], [], 0
    for t in man["trials"]:
        key = f"{t['exp']}/{t['tid']}"
        two, ways = of_plan(load(root / t["plan"], "a compiled plan"), t["plan"])
        planned += [(key, x) for x in two.values()]
        if key in recs:
            rec = recs[key][1]
            if not isinstance(rec.get("ops_completed"), int):                    # broken off: the record does not say what was flown
                unknown.append(key)
                continue
            flown += [(key, x) for i, x in two.items() if i < rec["ops_completed"]]
            for i, _, tl in turns(rec):
                if isinstance(tl.get("move"), dict):                             # a turn that jam_stop or R2 stopped has a shorter way back, which no record holds
                    stopped = tl["move"].get("jam_stop") is not None or (tl.get("R2") or {}).get("fired") is not None
                    held += stopped
                    back += [] if stopped else [ways[i]]
    more = f"; not known for {', '.join(unknown)}: the record does not say what was flown" if unknown else ""

    def tell(w):
        far = [(k, x) for k, x in w if x > SHEET_J2 + 1e-6]
        return f"{len(far)} of {len(w)} carries, in {len({k for k, _ in far})} tours; largest angle {max((x for _, x in w), default=0):.1f} degrees"
    fast = [x for x in back if x * pi / 2 > SHEET_WRIST]                     # half a cosine in one second: the peak is pi/2 times the way
    add("J2_PLANNED", tell(planned), "plans: joint 2 in the waypoints of the carries")
    add("J2_FLOWN", tell(flown) + more, "the same, operations completed in the records")
    add("WRIST_FLOWN", f"{len(fast)} of {len(back)} turns" + "".join(f", {n} back by {x} degrees" for x, n in sorted(Counter(fast).items())) + f"; largest commanded peak {max(back, default=0) * pi / 2:.0f} degrees per second" + (f"; left out: {held} turns that the robot stopped" if held else "") + more,
        "plans: turns and pad changes; records: turn_logs that were not stopped")


def tf5_times(out: Path, recs: dict, keys: list) -> tuple[str, list]:
    """The first judge's own times of the TF5 tours, and the tours that needed the exception of P-295."""
    sys.path.insert(0, str(REPO))
    import numpy as np

    from experiments.E9_scored_g4 import criteria as C
    said, used = [], []
    for k in keys:
        p, rec = out / f"{k}.trace.npz", recs[k][1]
        if rec.get("harness_exception") or "trace" not in (rec.get("array_files") or {}):
            said.append(f"{k}: no recording, " + (stopped_by(rec) if rec.get("harness_exception") else "the record names none"))
            continue
        raw(p, f"recording of {k}")
        with np.load(p, allow_pickle=False) as z:
            x = C.tf5_latency(rec, z["tr"])
        used += [k] if x["in_contact_at_end"] and x["status"] == "PASS" else []
        said.append(f"{k}: {x['status']}, {num(x['latency_last_contact_s'])} s after the last touch, {num(x.get('latency_first_unsupported_s (reported)'))} s after the cube first lost its support")
    return "; ".join(said) or "no such tour flown", used


def kept(verdict: Path) -> tuple[list, str | None]:
    """Every VERDICT_*.json beside the one given: [(name, word, final, what was stated and is open)], and why the final ones contradict each other, if they do (section 5.6)."""
    every, whole = [], {}
    for p in sorted(Path(verdict).parent.glob("VERDICT_*.json")):
        x = whole[p.name] = load(p, "a kept verdict")
        said = [f"run stated as {x['run_stopped']}"] * bool(x.get("run_stopped")) + [f"ended by rule: {x['failed_by_rule']}"] * bool(x.get("failed_by_rule"))
        every.append((p.name, x.get("status"), bool(x.get("final")), "; ".join(said + [f"open inputs: {len(x.get('unresolved_inputs') or [])}"])))
    finals = [(n, w, s) for n, w, f, s in every if f]
    stands, why = of_record([(n, whole[n]) for n, _, _ in finals])
    if finals and stands is None:
        return every, "kept final verdicts with different words, to be reviewed (section 5.6): " + "; ".join(f"{n}: {w} ({s})" for n, w, s in finals)
    if finals and stands != Path(verdict).name:
        raise Refuse(4, f"the verdict of record is {why}, {stands}, not {Path(verdict).name}")
    if len({w for _, w, _ in finals}) > 1:
        every = [(n, w, f, s + f"; THIS ONE COUNTS: {why}" * (n == stands)) for n, w, f, s in every]
    return every, None


def of_record(finals: list) -> tuple[str | None, str]:
    """(name of the final verdict that counts, why); None: they contradict each other and are to be reviewed. Section 5.6: the first final one; the same inputs with another word: INVALID, to be reviewed.
    With OTHER inputs the registration names no such case. Then no "not passed" is turned into "says nothing" by a later verdict, and no first PASS or INVALID outlives an end by rule 6 (section 7.3), which comes before both.
    A repeat that is not identical makes the test invalid (P-303), unless rule 6 has ended it."""
    if not finals or len({x.get("status") for _, x in finals}) == 1:
        return (finals[0][0] if finals else None), "the first final one"
    key = lambda x: json.dumps([x.get("run_stopped"), x.get("failed_by_rule"), x.get("manifest_sha256"), x.get("n_starts"), (x.get("integrity") or {}).get("problems"), (x.get("selfcheck") or {}).get("attempts"),  # noqa: E731
                                (x.get("rule6") or {}).get("events"), (x.get("second_judge") or {}).get("sha256")], sort_keys=True, default=str)
    if len({key(x) for _, x in finals}) < len({(key(x), x.get("status")) for _, x in finals}):
        return None, ""
    if finals[0][1].get("status") == "NOT PASSED" and not any((x.get("selfcheck") or {}).get("nonidentical") for _, x in finals):
        return finals[0][0], "the first final one (section 5.6); a later verdict with other inputs does not take back a 'not passed'"
    by_rule = [n for n, x in finals if x.get("status") == "NOT PASSED" and ((x.get("rule6") or {}).get("failed") or x.get("failed_by_rule"))]
    if by_rule:
        return by_rule[0], "the first one that rule 6 of P-300 ends (section 7.3)"
    return None, ""


def not_yet(v: dict, out: Path) -> list:
    """Letter N: what is open, the starts and the hours. No outcome of a tour, also not by a detour (the verdict's own word and its open points can name one)."""
    man_raw = (out / "MANIFEST.json").read_bytes() if (out / "MANIFEST.json").is_file() else None
    if man_raw is not None and v.get("manifest_sha256") != sha(man_raw):
        raise Refuse(4, "the verdict was made for another run: MANIFEST.json differs")
    todo = []
    for x in map(str, [*(v.get("unresolved_inputs") or []), *(v.get("unresolved") or [])]):
        if not x.startswith("run_stopped:"):                                 # it is open only if a tour has failed
            todo.append("the second judge has given no result that stands" if x.startswith("P-300, rule 4") else x)
    if v.get("status") == "INVALID":                                         # no outcome of a tour, and without it nobody would learn why no final word comes
        sc = v["selfcheck"]
        bad = [*((v.get("integrity") or {}).get("problems") or []), *(sc.get("folder_problems") or []), *(f"a repeat is not identical: {x['key']}" for x in sc["attempts"] if not x["identical"])]
        todo.insert(0, "the files of the run do not hold together, so it would be INVALID: " + ("; ".join(map(str, bad)) or "the list of tours breaks a rule"))
    hours = "not given: MANIFEST.json is not there"
    try:
        files = None if man_raw is None else [out / t["exp"] / f"{t['tid']}.json" for t in parsed(man_raw, "MANIFEST.json")["trials"]]
    except (Refuse, *ODD):
        files, hours = None, "not given: MANIFEST.json cannot be read"
    if files is None:
        todo.insert(0, hours.removeprefix("not given: "))
    else:
        there, wall, without = [p for p in files if p.is_file()], [], 0
        todo += [f"{len(files) - len(there)} of {len(files)} tours have no record: the run goes on, or its end is not stated"] * (len(there) < len(files))
        for p in there:
            try:
                wall.append(float(json.loads(p.read_bytes())["wall_s"]))
            except ODD:
                without += 1
        hours = f"{sum(wall) / 3600:.1f} in {len(wall)} tours" + (f"; not known for {without}" if without else "")
    return [("VERDICT_FINAL", "no", "verdict: final"), ("STILL_OPEN", "; ".join(todo) or "nothing is named; the verdict is not final", "verdict: unresolved_inputs, unresolved, without what would name an outcome; MANIFEST: trials"),
            ("STARTS", f"{v.get('n_starts')} of at most 6", "verdict: n_starts"), ("COMPUTE_HOURS", hours, "records: wall_s; lost tours and repeats are not in it")]


def start_logs(out: Path) -> dict:
    p = out.parent / "scored_logs"
    logs = [f for f in p.iterdir() if re.fullmatch(r"start\d+\.log", f.name)] if p.is_dir() else []
    return {f.name: f.read_text(encoding="utf-8", errors="replace") for f in sorted(logs, key=lambda f: (len(f.name), f.name))}


def ends(out: Path, events: list) -> list:
    """Every start and repeat that did not end with exit 0: those the verdict names, and those it counts as well ended (waiting for memory in vain, refused before the run's first line)."""
    said = [f"{e['what']} ({e['time']}): {e['cause'] or 'CAUSE NOT WRITTEN DOWN'}" + (f" ({e['own_error']})" if e.get("own_error") else "") for e in events]
    for name, text in start_logs(out).items():
        m = re.search(r"^start\d+ exit (-?\d+)\s*\Z", text, re.M)
        if name not in {e["what"] for e in events} and m and m[1] != "0":
            said.append(f"{name}: " + ("waited for memory in vain, no tour in flight; it used up a start" if "low memory before tour " in text
                                       else "refused before the run's first line (exit 2); no start used" if m[1] == "2" else f"exit {m[1]}"))
    return said


def lost(r6: dict, out: Path, order: list, have: set) -> list:
    """Tours lost in flight. rule6 names those that have a record by now. One tour flies at a time, in list order, so a start that broke off and is not among them lost the first tour that has no record."""
    said = [f"{x['key']} ({x['start']}), repeated identically: {'yes' if x['repeated'] else 'NO'}" for x in r6["lost"]]
    gone, logs, known = next((k for k in order if k not in have), None), start_logs(out), {x["start"] for x in r6["lost"]}
    began = [e["what"] for e in r6["events"] if not e["what"].startswith("rerun") and e["what"] not in known
             and (e["what"].startswith("STARTS ") or re.search(r"^start \d+: commit ", logs.get(e["what"], ""), re.M))]
    return said + ([f"{gone} ({', '.join(began)}), no record and no repeat"] if gone and began else [])


def cause_analysis(v: dict, given) -> tuple[str, bool]:
    """(what is to be said about the slide after a carry, whether a required analysis is still missing). Section 5.3: above 0.10 mm a cause analysis is reported with the result before any G4 claim."""
    c = v.get(CARRIES)
    if not isinstance(c, dict):
        return "not given: the verdict has no carries", False
    need, nc = c.get("rca_required") or [], sorted({str(x.get("trial")) for x in c.get("not_computable") or []})
    top = c.get("max_post_carry_static_drift_mm")
    said = f"largest slide after a carry {num(top)} mm in {c.get('n_carries')} carries" if top is not None else "no slide could be worked out"
    said += f"; NOT WORKED OUT for {', '.join(nc)}" if nc else ""
    if not need:
        return said + (f"; no known value is above 0.10 mm, but whether a cause analysis is required is NOT KNOWN for {', '.join(nc)}" if nc else "; no value is above 0.10 mm, so no cause analysis is required" if top is not None
                       else "; no carry was looked at, so nothing requires a cause analysis"), False
    said += "; CAUSE ANALYSIS REQUIRED for " + ", ".join(f"{x['trial']} carry {x['carry']} ({num(x['post_carry_static_drift_mm'])} mm)" for x in need)
    if given is None:
        return said + "; it is NOT REPORTED YET", True
    b = raw(given, "the cause analysis")
    absent = [x["trial"] for x in need if str(x["trial"]).split("/")[-1] not in b.decode("utf-8", "replace")]
    if absent:
        raise Refuse(2, f"the cause analysis {given} does not name {', '.join(absent)}")
    return said + f"; reported in {Path(given).name}, sha256 {sha(b)}", False


def collect(a) -> tuple[str, str, list]:
    """(what the data are, letter of the template, [(placeholder, value, source)])."""
    out, v = Path(a.results), load(a.verdict, "the kept verdict")
    in_scored_mode, clash, every = v.get("mode") == "scored", None, []
    if v.get("status") == "RERUN_REQUIRED":
        raise Refuse(4, "the verdict program read the files twice and did not find the same: that is no verdict, it has to be run again (section 7.4)")
    if in_scored_mode:
        lacks = [f for f in FIELDS if f not in v] + [f"{f}.{x}" for f, xs in SUB.items() for x in xs if f in v and x not in (v[f] or {})]
        if lacks:
            raise Refuse(2, f"source incomplete: the verdict lacks {', '.join(lacks)}, so it was not written by the frozen verdict.py. Nothing is read as 'none'")
        every, clash = kept(a.verdict)                                       # section 5.6: the verdict of record is the first final one
        if clash and not v.get("final"):
            raise Refuse(4, clash + ". Name one of the final ones")
        if not clash and outcome(v, False) == "N":
            is_list = a.trials and Path(a.trials).is_file() and sha(Path(a.trials).read_bytes()) == sha(raw(REGISTERED, "the registered list"))
            return "SCORED MODE, NO RESULT YET" if is_list else "MADE-UP OR COPIED DATA, NOT THE SCORED RUN", "N", not_yet(v, out) + (d3_values(a.d3, a.d3_row)[0] if a.d3 else [])
    by_records, asked = v.get("status_by_the_records", v.get("status")), v.get("second_judge")
    broken, gaps = in_scored_mode and by_records == "INVALID", []            # damaged files are a cause of INVALID: they are named, not refused

    def get(f, instead=None):
        try:
            return f()
        except Refuse as e:
            if not broken:
                raise
            gaps.append(str(e))
        except ODD as e:
            if not broken:
                raise Refuse(2, f"a source is not in the expected form: {type(e).__name__} {e}") from e
            gaps.append(f"a source is not in the expected form: {type(e).__name__} {e}")
        return instead

    def wrong(why: str):
        if not broken:
            raise Refuse(4, why)
        gaps.append(why)
    trials_raw, man_raw = get(lambda: raw(a.trials, "the trial list"), b""), get(lambda: raw(out / "MANIFEST.json", "MANIFEST.json"), b"")
    if v.get("manifest_sha256") != (sha(man_raw) if man_raw else None):
        raise Refuse(4, "the verdict was made for another run: mode or MANIFEST.json differ")
    man, registered = get(lambda: parsed(man_raw, "MANIFEST.json"), {}), get(lambda: parsed(trials_raw, "the trial list"), {})
    if v.get("mode") != man.get("mode"):
        wrong("the verdict was made for another run: mode or MANIFEST.json differ")
    listed = [get(lambda d=d: {f"{t['exp']}/{t['tid']}": t for t in d["trials"]}, {}) for d in (man, registered)]
    if list(listed[0]) != list(listed[1]):
        wrong("the trial list is not the one of the run")
    trial = listed[0] or listed[1]
    order = list(trial)
    starts, ledger = get(lambda: lines_of(out / "STARTS.txt", "STARTS.txt")), get(lambda: lines_of(out / "LEDGER.txt", "LEDGER.txt"), [])
    scored = in_scored_mode and (not trials_raw or sha(trials_raw) == sha(raw(REGISTERED, "the registered list")))
    kind = ("SCORED MODE, BUT THE TRIAL LIST CANNOT BE READ" if scored and not trials_raw else "SCORED RUN" if scored else "MADE-UP OR COPIED DATA, NOT THE SCORED RUN" if in_scored_mode
            else "PRACTICE ROUND, NOT A SCORED RESULT")
    # ---- do the sources belong together?
    if starts is not None and v.get("n_starts") != len(starts):
        wrong(f"the verdict knows {v.get('n_starts')} starts, STARTS.txt has {len(starts)}")
    recs, booked = {}, get(lambda: {f"{x['exp']}/{x['tid']}": x["sha256"] for x in ledger}, {})
    for k, t in trial.items():
        if (out / f"{k}.json").is_file():
            b = raw(out / f"{k}.json", "a record")
            if booked.get(k) != sha(b):
                wrong(f"record {k} is not the one in LEDGER.txt")
            elif (r := get(lambda b=b, k=k: parsed(b, f"record {k}"))) is not None:
                recs[k] = (t, r)
    first = get(lambda: {k: bool(x["pass"]) for k, x in (v.get("records") or {}).items()}, {})
    if set(first) != set(recs) or set(booked) != set(recs):
        wrong(f"records: {len(recs)} files that can be used, {len(booked)} in LEDGER.txt, {len(first)} judged")
    late = []
    if in_scored_mode:                                                       # repeats made after the verdict
        sys.path.insert(0, str(REPO))
        from experiments.E9_scored_g4 import verdict as V
        seen = {x["attempt"] for x in v["selfcheck"]["attempts"]}
        late = [x for x in get(lambda: V.selfcheck_runs_findings(out, v.get("manifest_sha256"))["attempts"], []) if x["attempt"] not in seen]
        if any(not x["identical"] for x in late) and not clash and outcome(v, False) not in ("D", "E1"):
            raise Refuse(4, f"a repeat made after the verdict is not identical ({', '.join(x['key'] for x in late if not x['identical'])}): the verdict program has to be run again")
    vals: list = []

    def add(name, value, source):
        """``value``: the text, or a function that works it out."""
        if callable(value):
            n = len(gaps)
            value = get(value)
            value = f"not given: {gaps.pop()}" if len(gaps) > n else value
        if gaps and name in FROM_RECORDS:
            value = f"{value}; NOT COMPLETE, could not be used: {'; '.join(gaps)}"
        vals.append((name, value, source))
    # ---- the two judges
    silent = bool(asked) and asked.get("word") is None                       # the verdict asked and got no word; then none is needed here
    if in_scored_mode and not broken and not asked:
        raise Refuse(2, "source incomplete: the verdict does not say that the second judge was asked (second_judge)")
    two, no_word = None, "the second judge gave no word"
    try:
        two = second_judge(raw(a.second, "the second judge's output").decode("utf-8", "replace"))
    except Refuse as e:
        if not (broken or silent):
            raise
        no_word = f"{no_word}: {e}" + (f"; the verdict heard: {asked.get('said')}" if silent else "")
    here = (str(man.get("commit")), len(order), len(first), v.get("n_starts"))
    if two and two["run"] != here:
        why = f"the second judge's output is of another run or another state of it: commit, tours, records, starts {two['run']}, here {here}"
        if not broken:
            raise Refuse(4, why)
        two, no_word = None, f"{no_word} that can be used: {why}"
    mine, differ, by_tour = {k.split("/", 1)[1]: x for k, x in first.items()}, [], False
    if two:
        if mine != two["tours"]:
            differ.append(f"tours judged differently: {', '.join(sorted(t for t in {*mine, *two['tours']} if mine.get(t) != two['tours'].get(t)))}")
        if two["agree"] != (len(mine), len(mine)):
            differ.append(f"the second judge's comparison agrees on {two['agree'][0]} of {two['agree'][1]} tours")
        by_tour = bool(differ)
        if asked and asked.get("differs"):
            differ.append(f"the verdict found a difference when it asked the second judge: {asked.get('word')}, exit {asked.get('exit')}")
        # a run stated as stopped reads NOT PASSED in verdict.py (F2), while the second judge, who is not told of the stop, says INCOMPLETE: no difference
        if by_records in ("PASS", "NOT PASSED") and two["word"] != by_records and not (v.get("stopped_incomplete") and two["word"] == "INCOMPLETE"):
            differ.append(f"by the records the first judge says {by_records}, the second {two['word']}")
        # the verdict asked the second judge itself: if the saved output says something else, one of the two is not of this state of the run
        if asked and not silent and (asked.get("word") != two["word"] or bool(asked.get("differs")) != by_tour or v.get("status") == "PASS" and asked.get("exit") != two["exit"]):
            raise Refuse(4, f"the saved output of the second judge ({two['word']}, exit {two['exit']}, {'differs on a tour' if by_tour else 'agrees on every tour'}) is not what the verdict got "
                            f"({asked.get('word')}, exit {asked.get('exit')}, {'differs' if asked.get('differs') else 'agrees'}). Let the second judge print once more on the files of the verdict and save that")
    analysis, waits = cause_analysis(v, a.analysis)
    letter = "none, a practice round has no G4 result" if not in_scored_mode else "D" if clash else outcome(v, bool(differ))
    letter = "AW" if letter == "A" and waits else letter
    add("VERDICT", "INVALID, to be reviewed" if clash else v.get("status"), "verdict: status; every kept verdict")
    add("VERDICT_FINAL", "yes" if v.get("final") else "no", "verdict: final")
    add("VERDICT_BY_RECORDS", by_records, "verdict: status_by_the_records")
    add("VERDICT_FILES", "; ".join(f"{n}: {s}, {'final' if f else 'not final'} ({w})" for n, s, f, w in every) or "not kept beside the results", "every VERDICT_*.json beside the one given: word, final, what was stated, open inputs")

    def passes(x: dict) -> str:
        return f"{sum(x.values())}: {', '.join(k for k, p in x.items() if p) or 'no tour'}"
    add("SECOND_JUDGE", f"{two['word']}, exit {two['exit']}" if two else no_word, "second judge: 're-judged status', 'exit'")
    add("FIRST_PASSES", passes(mine), "verdict: records.pass")
    add("SECOND_PASSES", passes(two["tours"]) if two else no_word, "second judge: per tour")
    if differ:
        other = two["tours"]
        names = sorted({*mine, *other})
        both = [t for t in names if mine.get(t) is False and other.get(t) is False]
        add("JUDGES_DIFFER", "; ".join(differ + two["says"]), "verdict: second_judge; second judge: comparison")
        add("FAILED_AT_BOTH", f"{len(both)} of {len(order)} tours" + (f" ({', '.join(both)})" if both else ""), "verdict: records.pass; second judge: per tour")
        add("FAILED_AT_ONE", ", ".join(f"{t} (first judge {'passes' if mine[t] else 'fails'}, second {'passes' if other[t] else 'fails'})" for t in names if t in mine and t in other and mine[t] != other[t]) or "no tour", "the same")
        add("OTHER_REASON", ", ".join(t for t in names if t in mine and mine[t] == other.get(t) and any(x.startswith(f"DISAGREE {t}:") for x in two["says"])) or "no tour", "the same; second judge: DISAGREE")
    add("JUDGES_AGREE", f"{two['agree'][0]} of {two['agree'][1]}" if two else f"not given: {no_word}", "second judge: 'comparison with'")
    # ---- the tours
    fault = {k: t.get("fault") for k, t in trial.items()}
    asked_for = Counter(f or "clean" for f in fault.values())
    kinds = [f for f in sorted(asked_for) if f != "clean"]
    clean, faulty = [k for k in recs if fault[k] is None], [k for k in recs if fault[k] is not None]

    def good(*which) -> int:
        return sum(x for k, x in first.items() if (fault.get(k) or "clean") in which)

    def failed(k: str) -> str:
        w = (v.get("failure_reasons") or {}).get(k) if isinstance(v.get("failure_reasons"), dict) else None
        said = f"first {w.get('first_failing')}, all {', '.join(w.get('criteria') or []) or 'not named'}, cause {w.get('reason')}" if w else "the verdict gives no reasons"
        return f"{k} ({fault.get(k) or 'clean'}): {said}, " + (f"robot: {stopped_by(recs[k][1])}" if k in recs else "the record cannot be used")
    upper = (v.get("clean") or {}).get("failure_rate_upper95")
    add("CLEAN_GOOD", f"{good('clean')} of {asked_for['clean']}", "verdict: records; MANIFEST: trials")
    add("FAULT_GOOD", f"{good(*kinds)} of {len(order) - asked_for['clean']}", "verdict: records; MANIFEST: trials")
    add("FAULT_GOOD_EACH", "; ".join(f"{f} {good(f)} of {asked_for[f]}" for f in kinds) or "no planned-fault tour in the list", "verdict: records; MANIFEST: trials.fault")
    add("CLEAN_RATE_UPPER", f"{100 * upper:.1f} %" if upper is not None and len(clean) == asked_for["clean"] else "not given, tours are missing", "verdict: clean.failure_rate_upper95 (one-sided 95 %)")
    add("FAILED_TOURS", lambda: "; ".join(failed(k) for k in first if not first[k]) or "none", "verdict: failure_reasons; record: safe_stop, harness_exception")
    add("MISSING_TOURS", ", ".join(k for k in order if k not in first) or "none", "MANIFEST: trials without a judged record")
    add("PROBLEMS", "; ".join([*([clash] if clash else []), *map(str, v.get("problems") or [])]) or "none", "verdict: problems; kept verdicts")
    add("STILL_OPEN", "; ".join(map(str, [*(v.get("unresolved_inputs") or []), *(v.get("unresolved") or [])])) or "nothing", "verdict: unresolved_inputs, unresolved")
    # ---- turns and handoffs
    flown = [(k, tag, tl) for k in recs for _, tag, tl in turns(recs[k][1]) if isinstance(tl.get("move"), dict)]
    free = [x for x in flown if x[2].get("fault") is None]
    twist = [(tl["move"]["core_rot_deg"], k, tag, tl.get("face")) for k, tag, tl in free if isinstance(tl["move"].get("core_rot_deg"), (int, float))]
    m, h = v.get(TURN_MAX) or {}, v.get(HANDOFFS) or {}
    big, known = max((x for x, k, *_ in twist if k in clean), default=None), m.get("core_rot_deg")
    if m and (big is None) != (known is None) or None not in (big, known) and abs(big - known) > 1e-9:
        wrong(f"largest twist in the clean tours: {big} from the records, {known} in the verdict")
    drift = [(tl["move"]["nontarget_drift_deg"], k, tag, tl.get("face")) for k, tag, tl in free if isinstance(tl["move"].get("nontarget_drift_deg"), (int, float))]
    big, known = max((x for x, k, *_ in drift if k in clean), default=None), m.get("nontarget_drift_deg")
    if m and (big is None) != (known is None) or None not in (big, known) and abs(big - known) > 1e-9:
        wrong(f"largest drift of the other layers in the clean tours: {big} from the records, {known} in the verdict")
    undrifted = f"; no value for {len(free) - len(drift)} turns" if len(free) > len(drift) else ""
    offs = {k: ((recs[k][1].get("t0") or {}).get("start") or {}).get("core_offset_from_nominal_mm") for k in recs}
    places, unplaced = [(x, k) for k, x in offs.items() if isinstance(x, (int, float))], [k for k, x in offs.items() if not isinstance(x, (int, float))]
    aimed = [x for x, k, tag, face in twist if str(face).endswith("2") and tag.lstrip("t") in ((recs[k][1].get("aim") or {}).get("angles_deg") or {})]
    unread = f"; no value for {len(free) - len(twist)} turns" if len(free) > len(twist) else ""
    pose, checks = h.get("pose_change") or {}, [x for k in recs for x in releases(recs[k][1]) if x.get("mode") != "watch"]

    def measured(x, unit: str) -> str:
        return "not given: no value in the verdict" if x is None else f"{num(x)} {unit}"
    add("TURNS_FLOWN", f"{len(free)} without a fault of their own, {len(flown) - len(free)} with one", "records: turn_logs")
    add("TWIST_MAX", ("no turn flown" if not twist else "{:.3f} degrees ({} {} {})".format(*max(twist))) + unread, "records: turn_logs.move.core_rot_deg, turns without a fault of their own; clean tours compared with verdict: per_turn_max")
    add("DRIFT_MAX", ("no turn flown" if not free else "not given: no record names it" if not drift else "{:.3f} degrees ({} {} {})".format(*max(drift))) + (undrifted if drift else ""),
        "records: turn_logs.move.nontarget_drift_deg, turns without a fault of their own; clean tours compared with verdict: per_turn_max")
    add("DRIFT_ABOVE", f"{sum(x[0] > 1.0 for x in drift)} of {len(drift)}{undrifted}", "the same, above 1.0 degree")
    add("START_OFFSET_MAX", ("no tour flown" if not recs else "not given: no record names it" if not places else "{:.3f} mm ({})".format(*max(places))) + (f"; no value for {', '.join(unplaced)}" if places and unplaced else ""),
        "records: t0.start.core_offset_from_nominal_mm, every tour; limit 3.0 mm (section 5.1), beyond it the start is void and the tour fails")
    add("STORED_LARGEST", "; ".join(f"{w} {dict((n, x) for n, x, _ in vals)[n]}" for w, n in (("twist", "TWIST_MAX"), ("drift of the other layers", "DRIFT_MAX"), ("cube off its place at the start", "START_OFFSET_MAX"))),
        "the three values above; no judge's word is in them")
    add("TWIST_ABOVE", f"{sum(x[0] > 2.0 for x in twist)} of {len(twist)}{unread}", "the same, above 2.0 degrees")
    add("AIMED_HALF_TURNS", f"{len(aimed)}, above 2.0 degrees: {sum(x > 2.0 for x in aimed)}" + (f", mean square {sum(x * x for x in aimed) / len(aimed):.2f} deg2" if aimed else ""), "records: aim.angles_deg, turn_logs")
    add("TURN_ERROR_MAX", measured(m.get("turn_error_deg"), "degrees"), "verdict: per_turn_max (G4-1), clean tours")
    add("SLIP_MAX", measured(m.get("core_slip_mm"), "mm"), "verdict: per_turn_max (G4-1), clean tours")
    add("HANDOFF_MAX", measured(pose.get("max_translation_mm"), "mm") + (f" and {measured(pose.get('max_rotation_deg'), 'degrees')} in {pose.get('n')} handoffs" if pose.get("max_translation_mm") is not None else ""),
        "verdict: per_handoff (G4-1).pose_change, clean tours")
    add("RELEASES", f"{len(checks)}, looked at more than once: {sum(len(x.get('windows') or []) > 1 for x in checks)}", "records: A7d_log, handoff_logs.A7d, without the watch")
    add("CAUSE_ANALYSIS", analysis, "verdict: carries (rca_required, not_computable, max_post_carry_static_drift_mm); --analysis")
    add("STOPS_CLEAN", lambda: "; ".join(f"{k}: {stopped_by(recs[k][1])}" for k in clean if recs[k][1].get("safe_stop") or recs[k][1].get("harness_exception")) or "none", "records: safe_stop, harness_exception, A7d_log")
    add("STOPS_FAULT", lambda: "; ".join(f"{k} {fault[k]}: {stopped_by(recs[k][1])}" for k in faulty) or "no planned-fault tour flown", "records: safe_stop, harness_exception, A7d_log")
    times = get(lambda: tf5_times(out, recs, [k for k in faulty if fault[k] == "TF5"]), ("not given: a recording cannot be used", []))
    add("TF5_TIMES", times[0], "criteria.tf5_latency on record and recording")
    limits: list = []
    if get(lambda: maker_limits({"trials": list(trial.values())}, recs, a.plan_root or REPO, lambda *x: limits.append(x)) or True, False):
        for x in limits:
            add(*x)
    else:
        for n in ("J2_PLANNED", "J2_FLOWN", "WRIST_FLOWN"):
            add(n, "not given: a plan or record cannot be used", "plans; records")
    # ---- replaced, lost, repeated, exceptions
    none = "none" if in_scored_mode else "not read by the verdict of a practice round"
    pl, r6, sc, drawn_again = v.get("plans") or {}, v.get("rule6") or {}, v.get("selfcheck") or {}, man.get("skipped_draws")
    sep, events = pl.get("separate") or {}, r6.get("events") or []

    def count(x):
        return "not counted" if x is None else x
    add("REPLACED", "not given: MANIFEST.json does not say it" if drawn_again is None else
        f"{len(drawn_again)} of {len(order) + len(drawn_again)} draws (path touches: {count(sep.get('path_touches'))}, place out of reach: {count(sep.get('target_out_of_reach'))}, no place for the fault: "
        f"{count(sep.get('no_eligible_fault_op'))}, cannot be planned: {count(pl.get('excluded'))}, cannot be compiled: {count(pl.get('compile_failures'))})", "MANIFEST: skipped_draws; verdict: plans")
    add("STARTS", f"{v.get('n_starts')} of at most 6", "verdict: n_starts, compared with STARTS.txt")
    add("INTERRUPTIONS", lambda: "; ".join(ends(out, events) if in_scored_mode else []) or none, "verdict: rule6.events; scored_logs: starts that did not end with exit 0")
    add("ENDED_BY", "; ".join([*(r6.get("failed") or []), *([v["failed_by_rule"]] if v.get("failed_by_rule") else [])]) or "no rule", "verdict: rule6.failed, failed_by_rule")
    add("RUN_STOPPED", v.get("run_stopped") or ("six starts used" if (v.get("n_starts") or 0) >= 6 and letter == "E2" else "not stated"), "verdict: run_stopped, n_starts")
    add("LOST_TOURS", lambda: "; ".join(lost(r6, out, order, set(first)) if in_scored_mode else []) or none, "verdict: rule6.lost; without a record: rule6.events, start logs, MANIFEST: trials")
    add("REPEATS", "; ".join(f"{x['key']}: {'identical' if x['identical'] else 'NOT IDENTICAL'}" + (" (made after the verdict)" if x in late else "") for x in [*(sc.get("attempts") or []), *late]) or none, "verdict: selfcheck.attempts; selfcheck_runs")
    add("REPEATS_BROKEN_OFF", f"{len(sc['aborted'])}" + (f" ({', '.join(str(x.get('key')) for x in sc['aborted'])})" if sc["aborted"] else "") if "aborted" in sc else none, "verdict: selfcheck.aborted")
    add("REPEATS_ASKED", ", ".join(sc.get("registered") or []) or "none registered", "trial list: selfcheck_rerun")
    unknown, row = sum(e.get("cause") == "not shown" for e in events), (registered.get("gap_check") or {}).get("go_on_row")
    say = [f"a late stop counts because the cube still touched a finger (P-295): {', '.join(times[1])}"] * bool(times[1]) + [f"interruption without a shown cause (one is allowed): {unknown}"] * bool(unknown)
    say += [f"flown in spite of a gap below 5 mm: {row}"] * bool(row) + [f"second tries at a handoff in clean tours (allowed if they succeed, P-183 D4 (a)): {h.get('retries_total')}"] * bool(h.get("retries_total"))
    add("EXCEPTIONS", "; ".join(say + [f"torn last line set aside after a power cut: {x['file']}" for x in v.get("set_aside") or []]) or "none", "criteria.tf5_latency; verdict: rule6, per_handoff, set_aside; trial list: gap_check")

    # ---- the run
    def each(field: str) -> tuple[list, str]:
        lacks = [k for k, (_, r) in recs.items() if field not in r]
        return [r[field] for _, r in recs.values() if field in r], f"; not known for {', '.join(lacks)}" if lacks else ""
    (wall, no_wall), (peak, no_peak), (waited, no_waited) = each("wall_s"), each("peak_rss_mb"), each("mem_wait")
    hours = sum(x or 0 for x in wall) / 3600
    add("COMPUTE_HOURS", ("not given" if not wall else f"{hours:.1f}" + (f", with the {D10_HOURS} of practice round 1 {hours + D10_HOURS:.1f} (above {CAP_HOURS} the user is told)" if in_scored_mode else "")) + no_wall, "records: wall_s; lost tours and repeats are not in it")
    add("FIRST_START", lambda: "no start" if starts == [] else starts[0]["time"], "STARTS.txt")
    add("LAST_RECORD", datetime.fromtimestamp(max((out / f"{k}.json").stat().st_mtime for k in recs)).astimezone().isoformat(timespec="seconds") if recs else "no record", "file time of the records; right only in the folder the run wrote, not in a clone")
    add("MEMORY_MAX", (f"{max(x for x in peak if x is not None):.0f} MB" if any(x is not None for x in peak) else "not given") + no_peak, "records: peak_rss_mb")
    add("WAITED_FOR_MEMORY", (f"before {sum(bool(x) for x in waited)} of {len(waited)} tours" if waited else "not given") + no_waited, "records: mem_wait")
    rate = (v.get(SPEED_) or {}).get("rtf_median")
    add("SPEED", "speed not given: no value in the verdict" if rate is None else f"{num(rate)} times real time", "verdict: throughput (G4-7), middle value")
    add("RUN_COMMIT", man.get("commit") or "not given: MANIFEST.json does not name it", "MANIFEST: commit")
    add("MANIFEST_SHA", sha(man_raw) if man_raw else "not given: MANIFEST.json is not there", "MANIFEST.json")
    if scored or a.d3:
        more, all_five = d3_values(a.d3, a.d3_row)
        vals += more
        if scored and not all_five and not a.d3_row:
            raise Refuse(4, "a scored run exists although the five planned-fault practice tours did not all clearly pass. Name the row with which the user allowed it (--d3-row P-NNN)")
    else:
        vals += [(n, "not given: no reading of the planned-fault practice tours was named (--d3)", "D-3 reading") for n in ("D3_WORD", "D3_PASSED", "D3_TOURS", "D3_BREAKS", "D3_ROW")]
    if differ:
        given = lambda n: n in UNDISPUTED or n.startswith("D3_")  # noqa: E731
        keep = [(n, x if given(n) else "not given: the judges differ, see the block of template C", s) for n, x, s in vals if given(n) or n in NEEDED_WHEN_DIFFER and letter != "C"]
        raise Refuse(3, "the two judges differ. Only both readings are given, and the facts that neither of them decides",
                     [f"DATA: {kind}", f"TEMPLATE: {letter}" + (f" ({NAMES[letter]}), with the judges' block of template C" if letter in NAMES else ""), *shown(keep), f"DATA: {kind}"])
    return kind, letter, vals


# what is worked out from the records: in an INVALID run it says which of them could not be used
FROM_RECORDS = {"TURNS_FLOWN", "DRIFT_MAX", "DRIFT_ABOVE", "START_OFFSET_MAX", "STORED_LARGEST", "TWIST_MAX", "TWIST_ABOVE", "AIMED_HALF_TURNS", "RELEASES", "STOPS_CLEAN", "STOPS_FAULT", "TF5_TIMES", "J2_FLOWN", "WRIST_FLOWN", "EXCEPTIONS", "COMPUTE_HOURS", "LAST_RECORD", "MEMORY_MAX", "WAITED_FOR_MEMORY",
                "CLEAN_GOOD", "FAULT_GOOD", "FAILED_TOURS", "MISSING_TOURS"}


def shown(vals: list) -> list:
    return [f"{{{{{n}}}}} = {x}   [{s}]" for n, x, s in vals]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for n in ("results", "trials", "verdict", "second", "d3", "plan-root", "analysis"):
        ap.add_argument(f"--{n}", type=Path)
    ap.add_argument("--d3-row")
    ap.add_argument("--json", action="store_true", help="the same as JSON")
    a = ap.parse_args(argv)
    try:
        if a.d3 and not any((a.results, a.trials, a.verdict, a.second)):
            vals, good = d3_values(a.d3, a.d3_row)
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
