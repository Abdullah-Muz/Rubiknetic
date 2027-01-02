"""D74: TABLE.md from results/numbers.json (RAN, check_numbers.py) and the rows that were read or run by hand (below).   python -X utf8 -B make_table.py"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
F, N, C = "fits", "**does not fit**", "cannot be checked"
RULES = [  # place, sentence or rule, program, result, how
    ("5.1", "harness, audits, magnets, solved start, start checks (1 mm, 3 mm), void start fails", "criteria.py, verify_g4.py", F, "READ"),
    ("5.1", "the start contacts pass: that includes cubies pressed into each other by at most 0.5 mm, which the sentence does not say", "both judges", F + " (incomplete)", "READ"),
    ("5.1", "D42 fields, C2c windows, aim and A7d_fingers must be named with their values, angles worked out again", "criteria.py, aim_check.py, verify_g4.py", F, "READ"),
    ("5.2", "table of limits for every turn; no jam_stop, no R2", "both judges", F, "READ; four limits RAN"),
    ("5.3", "support, contacts, 0.5 mm, retries 1 and 3, no drop, pose 1 mm / 2 degrees; the same before the fault in TF2 to TF5", "both judges", F, "READ"),
    ("5.4", "all operations, no stop, no missed detection, final state worked out from the moves, 4 degrees", "both judges", F, "READ"),
    ("5.5", "S1 to S6, latency 0.2 s after the last contact, the exception of P-295, a release never seen fails", "both judges, analyze_faults.py", F, "READ"),
    ("5.6", "INVALID causes", "integrity.py, criteria.aggregate, verdict.py", F, "READ"),
    ("5.6", "One exception: a NOT PASSED by rule 6 is final by itself and waits for no input", "verdict.py has a second one: first judge PASS, second judge NOT PASSED, INVALID or different", N, "RAN"),
    ("5.6", "If it (the second judge) gives no result, there is no verdict yet", "verdict.py: only before a PASS; a NOT PASSED of the first judge is final without it", N, "RAN"),
    ("5.6", "If the second judge ... differs on one single tour, the run is NOT PASSED", "verdict.py: not while a tour lacks its record (INCOMPLETE), not over INVALID", N, "RAN"),
    ("5.6", "two runs after the stop with the same inputs and different statuses are reported and make the result INVALID pending review", "no program compares the files in verdict_runs/", N, "RAN"),
    ("5.6", "a run that stops with tours missing is NOT PASSED; PROVISIONAL; RERUN_REQUIRED", "verdict.py", F, "READ"),
    ("7.3", "Not shown: ... Ctrl-C, a closed terminal and a kill by a person, which are never \"outside\"", "verdict.py takes the written word \"outside\" for them; two such ends still give PASS", N, "RAN"),
    ("7.3", "Can be either: ... Ctrl-C", "contradicts the sentence above; the program follows this one", N, "READ"),
    ("7.3", "exit 132 to 136, 139, 159 and errors of our own code are inside, whatever is written; one ends the run", "verdict.py rule6(), log_end(), own_error()", F, "READ"),
    ("7.3", "load error 3 times, six starts, 2.0 GB, 5.0 GB, 60 s, 6 h, one tour at a time, hash chain, thread pins, python -O", "run.py, run_scored.sh, scored_list.py", F, "READ"),
    ("7.3", "a tour lost in flight needs an identical repeat before a PASS; torn last lines are mended", "verdict.py, run.py, selfcheck.py", F, "READ"),
    ("7.3", "the launcher refuses a start without the recorder, and a resume that rule 6 forbids", "run_scored.sh", F, "READ"),
    ("7.4, 7.6", "integrity twice; every re-run attempt is read; another result is INVALID; exit codes 0, 1, 4", "verdict.py, selfcheck.py", F, "READ"),
    ("6", "above 120 h the line reads REPORT-AND-CONTINUE and the runner does not stop", "run.py", F, "READ"),
    ("3.3, 3.4", "list rules R1 to R11; at most one skipped draw of 30", "scored_list.py", F, "READ"),
    ("4", "blocks, faults, first eligible operation after the first turn, expected decisions", "scored_list.py, criteria.py, analyze_faults.py", F, "READ"),
    ("Appendix A", "table, order and the rule for stopped clean tours", "criteria.py, verify_g4.py", F, "READ"),
    ("8", "values in force", "seq_tour.py, criteria.py, verify_g4.py", F, "READ"),
]
READ = [
    ("0 item 2, 12 item 19", "both judges agree on PR4; 887114 flown again came out equal", "P-287, P-285, pr4_pilot_final_rejudge.txt", F),
    ("3.3, 6, 12 items 22, 29, 33, 34", "numbers of the 30 scored plans and their gaps (3,632 paths, 53, 37, 34, 31, 3 half turns, 6 of 153, 41 of 153, two with 22 handoffs)", "counted on 2027-01-01 by the report's checker, and D69; not opened here", F),
    ("6", "3 in 4; 2 in 3 (0.68, 0.34 to 0.97); 0.23; 0.82 and 0.55", "RCA_G4.md 09197599, its second reading 67825e1b", F),
    ("6, heading", "How likely is it that no turn goes above the limit?", "covers the twist only; the drift has a limit of its own (D73: 19 %, either of the two about 1 in 3; second reading 38 to 43 %)", N),
    ("6", "the planned-fault tours (about 4 h)", "D70's start sheet and P-315: about 6 hours, up to 10 (second reader)", N),
    ("12 item 28", "about 23 % (0 to 53 %), 15 tours, one release makes most of it", "recompute_false_stop_out_2026-12-24.json (0.231; 0 to 0.531; 0.040 without that tour)", F),
    ("12 item 23", "2.9 degrees from the end stop in PR4, 2.2 in the rounds before", "REVIEW_TEXT_R4.md, which had worked out 2.88 and 2.24", F),
    ("2, 7.5, 7.6, 7.7, 11, 12 item 16", "line numbers in seq_tour.py and fresh_run.py (:72, :74, :128, :133, :135-137, :151-155, :164, :282-285, :367-376, :614-616; :39)", "the programs at the freeze commit: these lines hold something else now; what is said of the programs is right", N + " (place only)"),
    ("3.3 (2)", "what the arms miss the places by: 0.95 mm at aimed turns; 1.7 mm at others", "0.95: D64's README (read); 1.7: no source found", "0.95 " + F + "; 1.7 " + C),
    ("3.4", "590 hits of the seed search read by hand", "the record was not read again", C),
    ("7.8, 10", "counts of tests, test outcomes, times of old runs", "not run again; the outcome at the freeze commit: P-313", C),
    ("0 items 16, 17; 7.3", "D40, D41, D43, D44, D46: loads, windows, memory fits, replays", "single values only (see above); the rest was not worked out again", C),
    ("12 item 22", "the maker's data sheet: 116 and -6 degrees", "the sheet itself is not in the repository; the text says so", C),
    ("WORDS, part 8 item 1", "A closed window, Ctrl-C or a kill by hand counts as \"cause not shown\". The second one ends the test", "as 7.3: the program does not make sure of it; whoever writes the cause must", N),
    ("WORDS, part 8, rule 4", "If it gives no result, there is no verdict yet", "as 5.6", N),
    ("WORDS, in short", "The chance. That no turn in the test goes above the limit ... about 2 in 3; by counting about 1 in 2", "right for the twist; the drift is left out (D73)", N),
    ("WORDS, parts 1 to 7", "the copied passages are those of the draft; six of the eleven changes came after results", "compared with the registration by reading", F),
    ("WORDS, question 5, part 8", "what Y7 to Y11 do", "verdict.py, run_scored.sh, run.py, selfcheck.py", F),
]


def row(*x):
    return "| " + " | ".join(str(i).replace("|", "/").replace("\n", " ") for i in x) + " |"


d = json.loads((HERE / "results/numbers.json").read_text(encoding="utf-8"))
word = {"fits": F, "DOES NOT FIT": N, "MISSING": "**missing in the text**"}
out = ["# D74: the frozen G4 registration, sentence by sentence", "",
       "Text: `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md` at `caa08d32` and `WORDS_FOR_THE_USER_R4.md`. Made by `make_table.py`. RAN: worked out again or tried; READ: compared by reading. What is wrong, and how much it weighs: `ERRATA.md`.", "",
       "## 1. Rules in the text, and what the programs do", "", "| Place | Text | Program | Result | How |", "|---|---|---|---|---|"]
out += [row(*x) for x in RULES]
out += ["", "## 2. Numbers worked out again (RAN, `check_numbers.py`)", "", f"{len(d['checks'])} checks: {d['counts'].get('fits', 0)} fit, {d['counts'].get('DOES NOT FIT', 0)} do not, {d['counts'].get('MISSING', 0)} things the text does not say.", "",
        "| Place | Sentence | Worked out | Source | Result |", "|---|---|---|---|---|"]
out += [row(x["place"], x["sentence"], x["value"] if x["result"] != "fits" else "", x["source"], word[x["result"]]) for x in d["checks"]]
out += ["", "## 3. Read only, or not checkable", "", "| Place | Sentence | Compared with | Result |", "|---|---|---|---|"]
out += [row(*x) for x in READ]
(HERE / "TABLE.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(len(RULES), len(d["checks"]), len(READ))
