"""Makes the text of the G4 pre-registration from the finished trial state, for step 8 of FREEZE_PROCEDURE_R4.md (PROPOSAL: nothing here is in force, and it freezes nothing).

  python -B make_prereg_text.py make  --state STATE --text DRAFT.md --words WORDS.md      writes both files (never over an existing one, unless --again)
  python -B make_prereg_text.py check --state STATE --text DRAFT.md --words WORDS.md      exit 0: both files are exactly what STATE gives
STATE: what apply_r4.sh makes with the default YES (every patch that P-300 allows), or the first commit of the review branch (RB) plus RW4A, RW7, RW8 and Y10_candidate_120_hours. Standard library only; git for the commit table.

Three steps: (1) PILOT places by fill_rev3_pilot.py from round 4's report; (2) the exchanges of EDITS below: each names the first and the last words of the old passage, which must stand in the candidate exactly once (line breaks do not count);
(3) the note for the candidate and Appendices Y and Z go. An old passage that is not there stops the program, so a changed candidate cannot pass unnoticed.
What cannot be known yet stays in the text between ⟦ and ⟧; fill_check.py refuses the freeze while one is left. ⟦CLAIM⟧ marks words that wait for the user's answer to question 1 of FREEZE_READINESS_R4.md (P-282).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

E9 = "experiments/E9_scored_g4"
CANDIDATE, REPORT = f"{E9}/PREREG_REV3_CANDIDATE.md", "experiments/D36_pilot_report/results/pr4_pilot_final.json"
CANDIDATE_SHA = "640b6c4b1fcc049068f05ba88346886f6fc6a712bbc2e187331a60935710019e"      # after apply_r4.sh with the default YES; LF line ends
HERE = Path(__file__).resolve().parent

# ---- passages that are also shown to the user (WORDS_FOR_THE_USER_R4.md takes them from the finished text) ------------------------------------------------------
LONG = ("Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist "
        "during a half turn smaller, it does not make the cube lie straighter.")
SHORT = "arm A aims by fixed angles from earlier simulation runs, not measured by a robot"
SCOPE = "(c1 one-layer receives only, narrowed after PR2; arm A aims by fixed angles from earlier simulation runs, not measured by a robot; aiming and a more patient drop check were added after PR3)"
PASS = ("G4 passed in simulation: 20 of 20 clean tours and 10 of 10 fault tours. A clean tour has six random moves. Every grip in a handoff holds one layer only; this was narrowed after the second practice round. The third practice round was called "
        "the last, and it passed; after it two things were added, and a fourth round was flown: arm A aims, and the drop check is more patient. " + LONG + " A real robot would have to measure these angles itself; that has not been shown.")
FAILED = ("Nine of these ten tours would have passed G4's rules. The tenth, 887114, failed by the very quantity that aiming is for: a half turn twisted the core by 2.12 degrees with the angle, limit 2.0 (2.83 without it).")
KNOWN = ("**The robot that is to be frozen is known to fail one development tour:** tour 887114 was flown again with round 4's program just before that round and came out exactly equal (P-285), so it still ends with a core twist of 2.12 degrees. Round 4 itself was 10 of 10, in other tours.")
AIMING = ("**The controller was changed after PR3, for the quantity that is scored** (`FACT`). (a) *Aiming.* " + LONG + " It lays the cube near arm B's roll axis; how well depends on a forecast of where the cube will lie (`RCA_G4.md` version 2, `09197599`; "
          "review `67825e1b`). The rule reads only the plan and the fixed numbers (sha256 `d2afdcefbd1aa87b43bf090e04410a6f6919b90ef1567384e8c60773df3ae051`, frozen); no value of the running simulation enters it, and only contact moves the cube (P-16). Its "
          "numbers come from the true cube pose of development runs, and it was made to lower the very quantity that G4 limits to 2.0 degrees. It was tried on thirteen half turns of PR3 (NOT DECIDED, P-256) and on ten new development tours, picked for half turns (LESS TWIST, P-271). **" + FAILED + "** " + KNOWN + " Numbers of that test ("
          "chance test 0.043, passed only just; 38 % less **mean square** of the twist against copies without the angle, which is a twist about 21 % smaller; uncertain, 3 to 64 % of the mean square; against the robot of rounds 2 and 3 about 23 % of the mean square, a twist about "
          "12 % smaller; neither is the true gain (P-275); in three of the ten tours and in 9 of the 27 half turns it was more; without the three turns that twisted most without the angle the 38 % are 22 %; no half turn was brought from above the limit to below it). The angle in the hand before a turn becomes larger, not smaller. A better rule for quarter turns was "
          "known before PR4 and was not used, because its gain rests on one turn; both forecasts were written down beforehand (P-283). In PR4 arm A aimed at all 27 half turns; the largest twist of the core in any turn was 1.776 degrees of 2.0, and the mean square "
          "over the 27 half turns 0.73 deg². PR4 has no comparison without aiming, so it does not show that aiming made it pass (P-287). **So far 1 of 54 aimed half turns in new tours was above the limit** (27 in that test, 27 in PR4), and the scored run will have some 38 (`67825e1b`): a turn above 2.0 degrees there would be no rare event (`INFERENCE`; how likely it is: §6). (b) *Drop check.* Before a stop the robot looks again while arm B's fingers stand at a cube's width, at most 0.6 s. The "
          "change was made after a reckoning on PR2 and PR3 that the check of P-198 might stop about one in four scored runs by mistake (P-227). The older check before it had stopped tours by mistake, one of them with one-layer receives (D10, s28147, handoff 13). "
          "The check of P-198 had stopped none, but in 7 of 208 one-layer releases only its second or third look was good enough. The new part has never prevented a real false alarm in a flown tour: 0 in PR4 (83 releases, 2 looked at twice, both by the older "
          "rule). (c) *A fourth practice round* was allowed after the third had been called the last (P-209, P-277). (d) G2 tested the turn itself with a cube that was not laid at an angle on purpose; it supports G4's half turns less directly than before.")
TF5 = ("**One exception (P-295, user, 2026-12-30):** if no last contact exists and the last trace sample, at or after the decision, still has a fingertip force of at least 0.05 N on the cube, the stop counts as in time, without a latency. **Disclosed: made "
       "after a result was seen** (D45 trial A11, unscored, P-294: the robot had stopped, the cube ended against arm B's finger). It needs a whole recording (finite values, begun before the support loss, no more than one row missing in a place). The time from the "
       "support loss to the decision has no limit, with or without the exception (D45: up to 2.9 s, the cube lying on a finger); it is reported.")
WATCH = "**At an early release of a one-layer cube the drop check alone did not see the drop; the watch that follows it did** (D45: the check passed 5 of 5 such drops, the watch stopped all five). Every report on the drop check says so."
D3 = ("The five planned-fault tours (28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5; all c1) are flown **after** the freeze and before the scored run, at the frozen code (P-290, which changes the order of P-188 D-3). They had not been flown when this text "
      "was frozen. Their result stands in the decision log and in the G4 report, whatever it is. It changes no rule, no limit and no criterion of this text.")
RULE = {   # word for word as the user read them (P-300)
    1: "If arm A can't reach a position in a drawn tour, the next one drawn replaces it, within the same 5% limit.",
    2: "If our own program crashes during a planned-fault tour, the test counts as not passed. The written rules contradict themselves here.",
    3: "If the drop check never saw arm A's fingers open, the tour fails, because nothing was checked.",
    4: "The test only passes if both judges say so and agree on every tour. The second judge is frozen too.",
    5: "If a planned-fault practice tour fails after the freeze, the scored test doesn't start. We find the cause, then you choose.",
    6: ("Fixed rules for interruptions and long runs", "An interruption from outside, such as a power cut, a restart or low memory, is always resumed. Lost tours are flown again and must come out identical.",
        "One crash of our own program ends the test as not passed, even in a repeat after 30 good tours. Our program using too much memory counts as a crash.", "A second interruption without a provable cause also ends it as not passed.",
        "After 120 hours of computing, the run continues and I tell you, instead of stopping. This makes passing easier; I expect about 60 hours."),
}
RULE5 = (f'**If one of them fails, the scored run does not start** (P-300, rule 5, as the user read it: "{RULE[5]}"). No tour is flown a second time for it. The cause is worked out from the records, and the user then chooses. If the robot\'s program has to change, '
         "this text no longer holds for it: a new practice round and a new freeze come first (P-210 (2)).")
LIKELIER = (
    "**What makes a pass more likely** (1 to 9 approved by the user, the first six after results had been seen; 10 follows from his rule 6; 11 is recorded, he was not asked):\n"
    "    1. one-layer grips only (P-211): after round 2 had failed with the other grip;\n"
    "    2. arm A aims (P-277): after round 3, on the very quantity that is judged;\n"
    "    3. the more patient drop check (P-277): after round 3;\n"
    "    4. the exception for a planned early release, TF5 (P-295): after D45 trial A11 had shown a tour that would fail;\n"
    "    5. the second look of the drop check (P-198): after three false stops in D10. Before it, the first window without load stopped the tour;\n"
    "    6. the repairs of the carry and of the compiler (P-194, P-195): after a lost cube in D10;\n"
    "    7. a drawn tour that touches is replaced by the next draw (P-278); flown as it is, it would very likely fail;\n"
    "    8. a drawn tour in which arm A cannot reach a turned place is replaced, too (P-300, rule 1); it could not have passed;\n"
    "    9. after 120 hours of computing the run goes on (P-300, rule 6); stopped there, it would be NOT PASSED;\n"
    "    10. after a power cut in the middle of a line of its own logs the run can go on (P-300, rule 6); before, it would have ended there;\n"
    "    11. in a planned-fault tour with a failed turn (TF3, TF4) the second judge now also accepts a turn that came out as asked but outside the limits (P-297, `2a50f194`); before, it failed such a tour. The first judge always accepted it; since both must pass a tour (rule 4), it counts.\n"
    "    Older, decided before D10 had flown: edges 5, 6 and the rank-8 carry are left out (P-183 D1, P-184, P-188 G-1 c); a successful second try at a handoff does not fail a clean tour (P-183 D4 (a)); TF5's 0.2 s count from the last contact (P-185 (2)) and its "
    "second way to stop is accepted (P-187 #10 a). More practice rounds than planned were flown (two were allowed, then three, then four): that does not change the scored run's rules, but it gave more tries to find a robot that passes.")
HARDER = (
    "**What makes a pass harder:**\n"
    "    1. one crash of our own program ends the run as NOT PASSED, also in a repeat after 30 good tours, and so does a second interruption without a shown cause (P-300, rule 6); the verdict program finds it in the logs by itself; before, both were resumed;\n"
    "    2. every tour lost in flight is flown once more after the run and must be identical (rule 6), and without that there is no PASS; before, only two tours were;\n"
    "    3. a release in which arm A's fingers were never seen to part fails its tour (rule 3); before, one judge passed it;\n"
    "    4. both judges must pass the run and agree on every tour (rule 4); before, one judge decided;\n"
    "    5. a failed planned-fault tour after the freeze keeps the scored run from starting (rule 5);\n"
    "    6. a clean tour also fails by the guards added after D10: start guard, carry loss, empty hand (P-195, P-197); a record that does not name aiming and the more patient drop check with their registered values fails (P-277);\n"
    "    7. the first scored start is refused unless versions, robot model and tables are those of PR4 (`run.py`; new, no row of its own).\n"
    "    **Two more changes do not make this run harder to pass; they only take away a second try,** because the run was no pass before either: a program error in a planned-fault tour makes it NOT PASSED instead of INVALID (rule 2), and a run that stops with tours missing is NOT PASSED instead of INCOMPLETE (P-192 NR1 a, P-202 (2) F2).")
P300_WHERE = {1: "§3.3 (3), (4), (6)", 2: "§5.6, §7.3", 3: "§5.5, §8", 4: "§5.6, §2", 5: "§0.15, §10 item 11", 6: "§6, §7.3, §7.6"}
Y2 = ("The same holds for a compiled plan in which arm A cannot reach a turned target (P-277) within the robot's own tolerance (0.01 mm, 0.001 degrees), found by the same gap check: the tour would break off there with an error. The next draw of the same seed takes "
      "its place; the reason is `target_out_of_reach`, counted on its own and towards the 5 % (P-300, rule 1; decided before any scored plan existed). Every report says how often it happened, 0 included. This raises the chance to pass: such a tour could not have passed.")
Y3A = ("A program error after the first step is a failing record in a clean tour and in a fault tour alike: the run is then NOT PASSED, not INVALID (P-300, rule 2). Until 2026-12-30 the text of §7.3 and the program disagreed for fault tours, because such a record "
       "names no fault to compare with the registered one.")
Y3B = ("A release whose parting of arm A's fingers was never seen has decided nothing; the record is NOT_CHECKABLE and fails (P-300, rule 3). It was seen in all 83 releases of round 4 and in every release of D45.")
Y3C = ("Two programs judge the scored run: `verdict.py` with `criteria.py`, and `tools/verify_g4.py`, written apart from them (P-300, rule 4). `verdict.py` asks the second judge itself, in a process of its own, on the same files and against its own judgement of every tour, and writes both words and the checksums of all programs and record lists into its report. **PASS** only if both say PASS and agree on every tour: "
       "pass or fail, first failing criterion, all failing criteria (`verify_g4.py --compare`, exit 0). **If the second judge says NOT PASSED or INVALID, or differs on one single tour, the run is NOT PASSED.** If it gives no result (a file missing, records not committed), there is no verdict yet. **INVALID** is the word of `verdict.py`, which alone checks the re-runs (§7.6) and the rules of the list (§3.4); an end by our own program (§7.3) comes "
       "before it. Both judges are frozen: neither is changed for this run. If one of them is shown to be wrong, the report gives both readings and the cause, the result stays as it is, and what follows is a new decision of the user.")
ONE_MEASURE = ("**What their agreement does not show:** both read the same stored measurements. Turn angle, drift, twist, slip and penetration are measured once, by the program that flies the tour; if that measuring is wrong, both judges are wrong together (§12 item 25).")
Y3D = "The second judge `tools/verify_g4.py` and the write guard it loads from `tools/verify_g1.py` are frozen, too (P-300, rule 4)."
OUTSIDE = ("The run is then **always** resumed, whatever has been recorded so far: there is no choice, so no result can influence it (crash rule 1). It uses up one of the **six starts**: a run that is still incomplete after the sixth is NOT PASSED. That number was taken over from G2 (P-129); no "
           "row sets it for the scored G4 run. ⟦NOT YET TOLD TO THE USER: rule 6 of P-300 says \"always resumed\" and names no limit; his word on the six starts; §5.6, §7.3 (three places) and §7.6 follow it⟧")
INSIDE = ("- *Inside*, whatever anyone writes down: a start that ended by a signal of its own program (exit 132 to 136, 139, 159: segmentation fault, abort and the like); a Python error that only our own code can raise, in a start, in the runner or in a re-run, also when it was one of three failed attempts to begin a tour. And by the evidence: a python crash line of the run, or the runner or the worker above 1.5 GB of its own memory when it was ended. "
          "**Inside wins:** if one of these is there, it does not matter that memory was short or the machine restarted as well. The run is then never resumed. Plainly: **one crash of our own program ends the scored run as NOT PASSED**, also after the last record and in a re-run after 30 good tours, where it was a resumable interruption before (crash rule 2). It comes before INVALID, whose causes stay listed. "
          "`verdict.py` finds it in the logs; what no file shows is stated with `--failed-by-rule \"...\"`. That verdict is final by itself and waits for no re-run. ")
EITHER = ("- *Can be either:* errors whose name does not tell whose fault they were (memory, disk, files, pipes, a broken worker, Ctrl-C), also while a tour is being loaded. They need the written cause with its evidence, like every other end. ")
WRITTEN = ("- **Written down before every resume and every further re-run:** one line in `scored_logs/INTERRUPTIONS.txt` for each start and each re-run that is not known to have ended well. The line begins with the name of the log and the time of the launch, so that it can never stand for another start: \"start2.log 2027-01-31T12:00:00Z: outside | why, evidence\"; for a re-run \"rerun 4 TIME: ...\"; for a line of `STARTS.txt` whose log is gone \"STARTS 2 TIME: ...\". "
           "The programs print the beginning to copy. **Known to have ended well** is only: exit 0; exit 3 after waiting for memory in vain; exit 2 (refused) before the run's own line. **PASS must be proven:** a start without its line in `STARTS.txt`, a log that is missing or has no last line, a cause that is not written down, a lost tour without an identical repeat: each of these is \"not yet\" (INCOMPLETE), never PASS and never silently NOT PASSED. "
           "The launcher asks the same function of `verdict.py` before every resume. What the file says of the cause is still the word of whoever wrote it; the evidence is what a second reader checks.")


CUT = ("A power cut in the middle of a line of `STARTS.txt` or `LEDGER.txt` is an interruption like any other: the torn piece is copied to `set_aside/`, cut off, and named in the next start's own line and in the verdict (P-300, rule 6). A last line that is whole and lacks only its line end is a line and counts. A finished line that does not parse stays INVALID (§7.4); there is no repair. "
       "The log of the re-runs, `SELFCHECK_RUNS.txt`, is mended the same way before the next re-run; a result that was written but not yet entered is entered, so that it can neither be lost nor drawn again (`selfcheck.py`).")

CHANCE = ("**How likely is it that no turn goes above the limit?** For today's robot it was reckoned twice before round 4. The root cause page has about 3 in 4 (`experiments/D66_deep_rca/RCA_G4.md`, branch `g4-deep-rca`: 25 % for at least one such turn, 95 % range 0 to 74). Its second reader has, and this text uses, about **2 in 3** (0.68; 10 to 90 % range 0.34 to 0.97; `docs/REVIEW_RCA_G4_2026-12-27.md` section 2, branch `g4-decision-audit`, `67825e1b`; today's angle numbers), and by simple counting **about 1 in 4** (0.23, from 1 of 27). It was reckoned for 38.4 half turns; the 0.82 for round 4 in the same table, told to the user as \"about 8 of 10\" (P-281), was for 16. It counts the turn above the limit in the tour that is known to fail (887114, §12 item 19; one of the 27 half turns used); without that tour the page reckons 0.82 instead of 0.55 for round 4 and the scored run together. It covers this one danger only and is therefore "
          "**not** the chance to pass, which is lower. Since then round 4 had 0 of 27 aimed half turns above the limit; the curve was not fitted again. By simple counting it is now about 1 in 2 (`INFERENCE`: (53/54) to the power of 38.4 = 0.49). A NOT PASSED is the result of G4 and is reported as such (P-188 D-6).")
SHEET = ("**Joint ranges wider than the maker's data sheet.** The model lets joint 2 of each arm go to 120 degrees and joint 4 to -11. Both values are the maker's own (robot description, developer manual); its data sheet for this revision (1305) ends at **116 and -6** (`docs/research/PHASE_2_ROBOT_MODEL_FINDINGS.md`, sources RM-05 and RM-07; the sheet itself was not opened again for this text). "
         "**In PR4 2 of 47 carries, in 2 of 10 tours (draws 528179 and 528180), go to 120.0 degrees at arm A's joint 2, 4 degrees beyond the sheet;** in all four rounds 19 of 179 carries in 12 of 36 tours. Joint 4 stays inside it in every plan of the four rounds. A robot with the narrower range could not fly these plans as they are. The narrower ranges had been approved (P-17, for arms of revision 1305+, which P-96 (3) set; P-97 (4) with `G2_STEP2_GRIPPER_FINGERTIP_PROPOSAL.md` section 4, R2-15) and were never "
         "switched on; what follows from that is not decided (P-223). \"Feasible\" in this text means: within the ranges of the model. ⟦JOINT RANGES: the user's word, go on with the wider ranges and say so, or narrow them, which means new plans, a new practice round and a new freeze (P-210 (2)); and the number of carries and tours above 116 degrees in the scored plans⟧")
LIMITS = [   # docs/G4_LIMITS_FOUND_AFTER_PR3.md and RW9 (branch g7-stranger-test), with the numbers of round 4; the first is item 22 of section 12
    SHEET,
    "**In the simulation the wrist of arm B turns back faster than the real one can.** After each turn arm B's last joint turns back in one second, the hand open but still around the cube, which arm A holds. For a way back of 180, 270 or 360 degrees the commanded peak is 283, 424 or 565 degrees per second; the maker states at most 180, and the project's own limit of the same size (R2-17, kept by P-97 (4)) was not "
    "built in; P-234 left it open, like the joint ranges ⟦WRIST SPEED: the user's word, together with the joint ranges⟧. In PR4 this concerns 34 of 60 turns (22, 7 and 5), in PR3 29 of 60. The real speed is not recorded. The same joint comes close to its end stop: to 2.9 degrees in PR4 and 2.2 at the closest in the rounds before (commanded; no record holds the angle and no code checks it). At the stop a turn would end short, or the tour would stop.",
    "**Commands the real arm does not take.** Both arms are controlled by joint torques. The real xArm accepts only positions or speeds (P-134).",
    "**One measuring program.** The angle of a turn, the twist and the slip of the cube in arm A's hand, the drift of the other layers and the pressing of cubies into each other are measured by one program during the run and stored, and both judges read the stored values. That both agree does not test the measuring. Twist and slip can be worked out again from the poses stored at the end of each phase (done for the "
    "140 turns of D10, PR2 and PR3: the same values), but these poses come from the same run. Turn angle, drift and pressing cannot be worked out again without a new run.",
    "**Sinking pads are not judged.** The finger pads sink into the cube by up to 2.0 mm (PR4: 2.009). This is recorded, no criterion judges it, and it is not shown that real pads do the same.",
    "**Not visible in the records:** force peaks shorter than 5 ms, the forces between cubies, and the first seconds of each tour (the pick-up from the stand), for which only summary values exist.",
    "**The drop check can stop a good tour by mistake.** One such stop fails the tour, and with it G4. For the rule before round 4 the chance of at least one false stop in 20 clean tours was reckoned at about 23 % (0 to 53 %; it rests on 15 tours, and one single release makes most of it). For today's more patient rule it was not reckoned from flown tours; in PR4 there was none in 83 releases. An \"ok\" means that arm "
    "B carries weight, not that arm A has let go: in 59 of 82 releases of PR3 arm A still touched the cube.",
    "**Tested length.** No tour of the four rounds had more than 33 operations or 20 handoffs; the scored tours can have up to 24 handoffs (§0 item 3).",
    "**The start sequence.** Each tour begins with the start B1c (arm A first closes to a wide cage, squares the cube, then grips), not with the start that passed G2. B1c was checked only in unscored runs; the separate re-validation foreseen in P-160, P-163 and P-164 (7) was not carried out. The scored run tests it only for G4's start range and as part of a whole tour.",
    "**Assumed noise of the force sensor.** The drop check was built and judged with noise of 0.1 N, independent in each sample, without drift. A real sensor may behave differently.",
    "**One computer.** That a run repeats exactly was shown on one computer with one set of versions only.",
]

CHANGED = [  # row, what it said, what holds now (CLAIM_ROUND4.md section 2, brought up to 2026-12-30)
    ("P-183 D9, D2; P-187 #12 a", "both grips, balanced; even seeds one layer, odd seeds two", "one-layer grip (c1) in every tour (P-211)"),
    ("P-193 (e), P-209", "at most two practice rounds; then three, and \"round 3 is the last\"", "four. PR4 exists because the user allowed it (P-277), after round 3 had passed. A fifth does not follow by itself"),
    ("P-198", "drop check: no load and flat, then stop", "the same, but as long as arm B's width lies in 54.68 to 56.18 mm it looks again; the stop after 0.6 s stays, and so do the limits 0.11 N and 2.5 N/s (P-277, P-284)"),
    ("P-211 (a)", "\"the controller code and the G4 gate text are unchanged\"", "the gate text is unchanged; the controller has two changes, aiming and the more patient drop check (P-284)"),
    ("P-211 (b)", "scope phrase of every pass statement", "the new phrase of §5.7"),
    ("P-211 (d)", "PR3 tests \"with c1 receives the PR2 controller passes every tour\"", "PR4 tested \"with c1 receives, aiming and the more patient drop check the controller passes every tour\". No pooling with PR3 or with the ten aiming tours; no tour is taken out afterwards"),
    ("P-210 (2)", "after a pass only scoring, report and text may change", "read for PR4: any change of a controller path voids PR4 as the round of record. Two programs beside the robot's own change after PR4 although they are neither scoring nor report: the runner (`run.py`) and the re-run tool (`selfcheck.py`), §0 item 12. ⟦AFTER ROUND 4: the user's word on this exception⟧"),
    ("P-212 (1)", "seeds 28173 to 28199 are a reserve", "28173 to 28182 were PR4's; 28183 to 28199 stay free"),
    ("P-212 (2), P-188 (O-2)", "one planned stop and one restart; after a break the user chooses", "for PR4 up to six starts by a rule written before the launch; it needed two"),
    ("P-212 (3)", "no controller path changes", "the controller list grew from 41 to 45; the frozen list from 82 to 87, and with the freeze to 97"),
    ("P-212 (5)", "memory value from PR2 and PR3; self-check record and base from PR3", "memory value from the largest of PR2, PR3 and PR4 (still 2.0 GB); self-check record `PR4/s28173`; base PR4's launch commit"),
    ("P-185 (2), P-187 #10 a", "TF5: the stop must come at most 0.2 s after the last contact; without a last contact the tour fails", "the same 0.2 s, with the one exception of P-295 (§5.5)"),
    ("P-183 D6, P-187", "a drawn tour is replaced if it cannot be planned or compiled or has no place for its fault", "also if a path touches (P-278) or arm A cannot reach a turned place (P-300)"),
    ("P-188 D-3, P-199 (3), P-201 (3), P-210 (3), P-212 (6)", "planned-fault tours before the freeze, then D45", "D45 (done, P-294), freeze, planned-fault tours, scored run (P-290)"),
    ("P-187 #18 a", "120 hours: stop and ask", "120 hours: go on and tell the user (P-300, rule 6)"),
    ("P-257", "the final test with the current robot is not prepared now", "replaced by P-277"),
]
NOT_TOUCHED = ("**Not touched:** the limit of 2.0 degrees and every other limit, the 0.2 s of TF5 included; a stop in a clean tour fails it (P-183 D4); the seeds of the scored run (33000 to 33019, 33500 to 33509); 20 clean and 10 fault tours; no force that knows the target (P-16).")
NOBODY = ("**What nobody may write about a result:** \"no false alarm ever happened\", \"the robot measures\", \"the cube lies straighter\", \"aiming was shown to prevent failures\", \"the drop check was shown to work in the practice round\", or any rate for real robots.")

RUNS = "the G4 rows of `docs/DECISION_LOG.md`"
PILOT_SEEDS = ("28173 to 28182, draws 528173 to 528182, all c1, no draw replaced; 20 of the 83 releases to arm B go over the edge E_z (24.1 %, against about 28 % of the batch) (`pilot_r4/plan_check.json`, `pilot_r4/trials.json`)")


def table_changed() -> str:
    return "| Row | Said | Holds now |\n|---|---|---|\n" + "\n".join(f"| {a} | {b} | {c} |" for a, b, c in CHANGED)


def rules_text() -> str:
    six = RULE[6]
    out = ["**The six rules of P-300 (2026-12-30, before any scored plan existed), word for word as the user read them:**"]
    out += [f'- **Rule {k}** ({P300_WHERE[k]}): "{RULE[k]}"' for k in range(1, 6)]
    out.append(f'- **Rule 6** ({P300_WHERE[6]}), {six[0]}: ' + " ".join(f'"{x}"' for x in six[1:]))
    return "\n".join(out)


# ---- open differences between the words of P-300 and the text: marked, not smoothed over ------------------------------------------------------------
SETTLE = {
    "D2": "rule 6 says our program using too much memory counts as a crash. By the text here it does when the program is above 1.5 GB at the moment it is ended. A worker that grows above 1.5 GB and finishes its tour does not end the run; its memory stands in the record and is reported; the bound of 1.5 GB also stands in \"Outside\", in the rule for lost re-runs and in the paragraph on memory pressure",
}


def settle(k: str) -> str:
    return f"⟦TO SETTLE {k}: {SETTLE[k]}⟧"


# ---- the exchanges: (first words, last words, new text). "" as last words: only the first words are exchanged ---------------------------------------------------
EDITS = [
    # ---- status and change notes
    ("**Status: DRAFT PROPOSAL", "a freeze (as G2).**",
     "**Status: ⟦STATUS: \"IN FORCE since the freeze commit\", with the freeze row; until then this is a draft and not in force⟧**"),
    ("- **⟦FILL: date of application⟧ (latest), revision 3:**", "Still not in force.",
     "- **⟦DATE of the freeze⟧, revision 3:** the change note below. Since revision 2a the text carries P-186 to P-300, as far as they concern G4. The round of record is **practice round 4 (PR4)**, P-287 to P-289; every number of \"the pilot of record\" comes from its report "
     "(`experiments/D36_pilot_report/results/pr4_pilot_final.json`). Rounds 1 to 3 (D10, PR2, PR3) are reported beside it (§0 items 16 to 18). \"PF\" is branch `g4-prereview-fixes` at `27a0f2d`; it is on `main`. O-1 to O-9 are the items of `docs/G4_FREEZE_OPEN_ITEMS_2026-12-18.md` (§9.2), "
     "\"DISCREPANCIES D-1\" to \"D-12\" those of `experiments/E9_scored_g4/DISCREPANCY_RESOLUTION_2026-12-18.md`."),
    ("- Nothing here is scored. Everything marked `PROPOSAL`", "a freeze commit.",
     "- Nothing here is scored. `PROPOSAL` in a heading marks who wrote the section; what is decided carries its row, and with the freeze the whole text holds."),
    ("**Change note, revision 3 (⟦FILL: date of application⟧).**", "to the pilot commit `e3fa63b`):", "**Change note, revision 3 (⟦DATE of the freeze⟧).** What changed against revision 2a (`e3f58f0`):"),
    ("pre-freeze pilot of record (round 2) and its result run state COMPLETE", "⟦FILL: commit of the pilot results⟧.",
     "rounds 2 (failed, P-207), 3 (passed under an exception, P-223) and 4, the round of record: 10 of 10 tours passed, no exception (P-287), results committed in `a731b61d`."),
    ("rank 8 excluded by a carry stand gate decided before any pilot record; fault smoke tours on used seeds)", "", "rank 8 excluded by a carry stand gate decided before any pilot record; planned-fault tours on used seeds, flown after the freeze)"),
    ("4. Answers recorded in P-186 to P-198 folded into", "keeps only the items still open.",
     "4. The decisions P-186 to P-300 stand where they belong; §9.1 lists them, with the table of what they change. §9.2: nothing is left open but what the freeze itself fills in."),
    ("item 15 is the two-round pre-freeze pilot history of P-193)", "", "item 15 is the history of the four practice rounds)"),
    ("round-2 pilot design, seeds 28151-28160 (+28161/28162), the last allowed round (§3.4, §10 item 7b); all chosen", "tests (§0.17, §12 item 16).",
     "all chosen after seeing the D10 records and disclosed as such (§0.17, §12 item 16).\n"
     "9. After round 2: one-layer grips only (P-211; §0 item 18, §3.2). After round 3: aiming and a more patient drop check, and a fourth round (P-277 to P-289; §0 item 19, §8, §12 item 19).\n"
     "10. Plans that touch or are out of reach are replaced; every gap is measured (P-278, P-299, P-300; §3.3). Planned-fault tours after the freeze (P-290; §0 item 15). Interruptions, long runs, two judges (P-300; §5.6, §6, §7.3)."),
    # ---- section 0
    ("(P-181, P-182, P-184), and the D10 pre-freeze pilot (P-183 D10, item 12 below).", "", "(P-181, P-182, P-184), four practice rounds (D10, PR2, PR3, PR4; items 2 and 16 to 19), the aiming tests (P-256, P-271) and the deliberate drops of D45 (P-294)."),
    ("2. **The evidence for random planner sequences is two full tours**", "(`FACT`, D28 README \"3c result\";", "2. **The evidence for random planner sequences:** at first two full tours (`FACT`, D28 README \"3c result\";"),
    ("It is round 1 of at most 2 fix-and-re-pilot rounds (P-193 (e)); its root causes are in §0.16.", "are reported (P-193 (e)).",
     "Its root causes are in §0.16.\n"
     "   **Round 2 (PR2):** seeds 28151-28160, both grips by seed parity, run code `2276c24`: **failed, 7 of 10** (P-207; item 18). **Round 3 (PR3):** seeds 28163-28172, one-layer grips only, run code `49cac47f`: **passed, 10 of 10, under the exception V8** for one restart by hand (P-222 to P-224; item 18).\n"
     "   **Round 4 (PR4), the pre-freeze pilot of record** (P-288): seeds 28173-28182, one-layer grips only, with aiming and the more patient drop check on in every tour, run code `15f7ade0`: **passed, 10 of 10, no exception** (P-287). Run state COMPLETE, 10 of 10 records, every planned operation completed, "
     "`verdict.py --mode smoke` PASS (never a G4 verdict), both judges agree on all ten; starts 2026-12-28T09:07:44Z and, after the planned stop behind the first record, 11:09:43Z; results `a731b61d`. Ten of ten still fits a failure rate of up to 31 % per tour (exact, two-sided 95 %). It ran at the controller code of the freeze; "
     "its launch commit is the zero-diff base (§10 item 5). All four rounds are development data: none is part of a scored block, and all are reported (P-193 (e), P-209)."),
    ("12. **The D10 pilot's results were seen before the freeze** (`FACT` once it has run): controllers, thresholds and criteria were", "D36 report⟧ (rule §8).",
     "12. **The results of all four practice rounds were seen before the freeze** (`FACT`). Controllers, thresholds and criteria were changed as follows after the first D10 record (2026-12-12T07:28:38Z), with the user's approval:\n"
     "    - **Robot:** carry repairs, a guard at the start of a carry and the memory repair (P-194, P-195, after D10: 2 of 6 passed); a second look of the drop check (P-198, after D10); arm A aims, and the drop check is more patient (P-277, P-281, P-284, P-288, after round 3 had passed; made to lower the very twist that is judged).\n"
     "    - **Scope:** one-layer grips only (P-211, after round 2: 7 of 10, all three failures with the other grip).\n"
     "    - **Criteria:** a planned early release (TF5) counts as stopped in time while the cube still touches a finger at the end of a whole recording (P-295, P-296, after D45 trial A11 had shown a tour that would fail); a program error in a fault tour fails it, a release whose parting was never seen fails it, and both judges must agree "
     "(P-300, before any scored plan existed).\n"
     "    - **Limits of the judged quantities:** none was changed.\n"
     "    - **Plans:** a drawn tour that touches (P-278) or in which arm A cannot reach a turned place (P-300) is replaced; decided before any scored plan existed.\n"
     "    - **Rounds:** two were allowed at most (P-193), then three (P-209), then a fourth (P-277).\n"
     "    - **Run:** fixed rules for interruptions; after 120 hours the run goes on (P-300).\n"
     "\n    " + LIKELIER + "\n\n    " + HARDER + "\n\n   "),
    ("Choices made after the pilot results were seen are listed here:", "pre-freeze pilot of record⟧.",
     "Choices made after pilot results were seen, row by row: after D10 P-193 to P-206 (P-199 to P-202 before any result of PR2 had been read, P-203 and P-204 after a look at 6 of its 10 records); after PR2 P-207 to P-212, P-214 and P-217; during PR3, before any of its results had been seen, P-222; after PR3 P-223, P-224, P-227, P-228, P-277, P-278, "
     "P-281 to P-284 and P-286; after PR4 P-287 to P-290, P-292, P-293 and P-297 to P-300; after D45 P-294 to P-296."),
    ("**Decided (self-review 2026-12-18 F1, ⟦FILL: DECISION_LOG row⟧):**", "written at application by this rule⟧.",
     "**Decided (self-review 2026-12-18 F1, P-202 (2)):** the list above is keyed on rows of the log, so a commit that changes scoring, verdict, runner or list code without a row of its own would not appear. This text therefore also lists every commit from round 2's launch commit (`2276c24`) to the freeze commit that touches a frozen path, with the row it "
     "carries out and whether it can raise the chance to pass (made by `experiments/E9_scored_g4/patches/r4/frozen_commits.py`; the judgements are the author's, `INFERENCE`):\n\n{COMMITS}\n\n    ⟦COMMIT LIST: made again at the freeze commit; exit 0 of `frozen_commits.py`⟧\n   "),
    ("(`FACT`: DECISION_LOG dates 2026-12-12/13; no round-2 record exists when this text is written)", "", "(`FACT`: DECISION_LOG dates 2026-12-12/13)"),
    ("Pilot of record (plans compiled with the gate, so `INFERENCE`: no rank-8 carry):", "", "Pilot of record, PR4 (`FACT`):"),
    ("15. **Fault smoke tours on used seeds** (decided, P-188 D-3 a):", "it is a finding for the user.",
     "15. **The planned-fault tours fly after the freeze, on used seeds.** " + D3 + " " + RULE5 + "\n"
     "    The seeds were simulated before (fault pilot, P-184 reruns), so the tours are development data, not part of any scored block; the plans are new (final allowed set of §3.1), and their gaps are measured as those of the scored plans. They run through `run.py smoke`, about 4 hours (`INFERENCE`), outside the cap of §6. How each result is read was written "
     "down before any of their plans existed (`fault_smoke_d3/D3_READINGS_BEFORE_RUN.md`). Before them no fault tour has been flown with today's robot."),
    ("16. **The D10 pilot failed and the system was revised before the pilot of record**", "", "16. **Round 1, the D10 pilot, failed, and the system was revised**"),
    ("requiring a new pre-freeze pilot after merge; the A7d change waits for the D41 replays and a separate user decision (latency against false alarms; since decided: C2c, P-198, §0.17);", "", "requiring a new pre-freeze pilot after merge; the A7d change was decided apart (C2c, P-198, §0.17);"),
    ("`INFERENCE`: because the fixes follow a seen pilot failure, the pilot of record is the first test", "not a reliability estimate.",
     "`INFERENCE`: every later round is a feasibility check, not an estimate of reliability: ten passed tours still fit a failure rate of up to 31 % per tour."),
    ("17. **Changes chosen after seeing the D10 records; the last pilot round; a known detector gap**", "", "17. **Changes chosen after seeing the D10 records; a known detector gap**"),
    ("not that they generalise; the pilot of record is their first test on unseen draws. (c) **Round 2 is the last allowed pilot round**", "voids the round-2 pilot as the pilot of record.",
     "not that they generalise; round 2 was their first test on unseen draws. (c) **Rounds:** two were allowed at most (P-193 (e), P-196); what became of that is in items 18 and 19."),
    ("No recorded E_z drop exists, so C2c's detection in the E_z geometry is untested. The D45 stage 0", "docs/DECISION_LOG.md`⟧.",
     "**Tested by D45 stage 0** (`FACT`, P-291 to P-294; `dbad8334`; UNSCORED; 20 trials, with aiming and the question to arm B's fingers switched off): ten cubes were dropped, the robot stopped ten times. None of the six stops whose time could be worked out was too late; for four (one with the one-layer grip) there was no last contact, and they count as in time only since P-295. " + WATCH + " Where arm B grips too short, no cube was dropped, so that says nothing. Not shown: how often a good tour is stopped by "
     "mistake, how reliably drops are found (5 of 5 fits a miss rate of up to 45 %), and drops while arm A aims.\n"
     "18. **Round 2 failed, the scope was narrowed, and round 3 passed under an exception** (`FACT`). PR2 failed with 7 of 10 (P-207): s28151 and s28157 by a core rotation of 2.195 and 2.263 degrees in a turn (limit 2.0; s28151 also by a drift of 1.391, limit 1.0), s28153 by two refused grasps at a handoff, and one of its turns was above the limit, too (2.155). The user had looked at 6 of the 10 records (P-203). With the one-layer grip 5 of 5 tours "
     "passed, with the two-layer grip 2 of 5. **The one-layer restriction was chosen after that** (P-211 (d)): \"The c1 restriction was selected after inspecting PR2 by hold, turn type, edge and pre-turn offset; the PR2 hold difference was not significant (Fisher one-sided p = 0.083). A pre-data preference for C1 existed (P-168 D-2, 2026-12-02: 'prefer C1 if "
     "margins are similar').\" PR2's one-layer tours are not pooled with later rounds, and no tour is excluded, re-classified or re-judged by any subset after its record exists. PR3 (P-223), the robot of PR2 unchanged, passed 10 of 10. **Without the exception V8 it would not have passed:** start 2 was killed for lack of memory, another project on the "
     "laptop having used it up, and the user allowed one restart by hand, after the launch and before any result had been seen (P-222, P-224). That exception belongs to PR3 only; PR4 needed none, and the scored run has its own rules (§7.3).\n"
     "19. **After round 3 the robot was changed for the quantity that is judged, and a fourth round was flown** (P-277 to P-289). What was changed, on what evidence, and what it does not show: §12 item 19. Known before the freeze (P-227): a turn can twist the core by more than 2.0 degrees, and the drop check can stop a good tour by mistake; the largest twist "
     "with one-layer grips was 1.817 degrees in D10, 1.751 in PR3 and 1.776 in PR4. **" + FAILED.replace("these ten tours", "the ten tours of the last aiming test (P-271)") + "**"),
    # ---- section 1, 2
    ("scored plans not yet compiled; static only", "", "the 30 scored plans: §3.3; static only"),
    ("every op of every scored plan passes `compile.py`'s static checks (recorded clearances,", "", "every op of every scored plan passes `compile.py`'s static checks (feasible = within the joint ranges of the model, §12 item 22; recorded clearances,"),
    ("offline, with every turn, handoff and reorient correct and traced, and does it answer", "", "offline, with every turn, handoff and reorient correct and traced, with one-layer grips only and with arm A aiming by fixed numbers (§12 item 19), and does it answer"),
    ("only because the 29899 c1 regression to handoff 5 is bit-identical, `04365de`). `FACT`: all merged into `main` in `6b520cf` (`g4-carry-fixes` merge `30c7a7c`; C2c `002e3a9`).", "",
     "only because the 29899 c1 regression to handoff 5 is bit-identical, `04365de`), and since PR3 **aiming** (`aim.py` with `aim_numbers.json`) **and the more patient drop check** (`A7D_FINGERS`), both on in every tour (P-277, P-284; §8). `FACT`: all on `main` (`6b520cf`, `80789369`), and flown in PR4."),
    ("`FACT` (revision 2a): the runner holds a frozen-path list (`run.py`, still PROVISIONAL);", "", "`FACT`: the runner holds the frozen-path list (`run.py` `FROZEN_PATHS`, 97 paths, SHA-256 of the list `a28ef8a63b51f1dd26215cb500287caa94f5df1720a0516050dac3810addda7d`). " + Y3D + " `FACT`:"),
    ("Opened data files are covered by the manifest's artifact hashes and by a runtime test:", "is open, §9.2 O-8).",
     "Opened data files are covered by the manifest's artifact hashes and by `tests/test_g4_opened_files.py`, which runs the offline scored path with a fake executor. The test that watches which files a real worker opens was to ride on the planned-fault tours; it was not built. The test without a worker stays. **Flown with what round 4 was flown with:** the first "
     "scored start is refused unless MuJoCo, NumPy, SciPy, Python and the 41 shape, table and check files are those of PR4's manifest (35 of them are not in the repository; `run.py` `pilot_differences`)."),
    ("are added to `FROZEN_PATHS` at the freeze. The coverage scan's roots are extended to both scripts.", "", "are in `FROZEN_PATHS`, and the coverage scan starts from both scripts, too."),
    ("(since `8cf86da`; `scored_trials.json` listed in `WRITTEN_AT_FREEZE`: it does not exist before the freeze and a scored start is refused while it is missing);", "", "(since `8cf86da`);"),
    ("the list is still marked PROVISIONAL until the freeze review.", "", "added since then: the aiming files and the judge's own reckoning of the angles (P-277), the plan checks `pilot_r2/check_plans.py` and `make_trials.py`, the gap programs of D64 with their test and the gap result of the scored plans (P-278, P-299), and the second judge (P-300)."),
    ("their docstrings cite P-192 NR2 a since `c5edce0` (branch `g4-freeze-prep`; DISCREPANCIES D-6, resolved).", "", "their docstrings cite P-192 NR2 a since `c5edce0`."),
    # ---- section 3
    ("### 3.2 Holds and grasps (decided, P-183 D9; parity P-187 #12 a)", "", "### 3.2 Holds and grasps (decided, P-211 (a); before: P-183 D9, P-187 #12 a)"),
    ("- Both of B's receive holds, c1 (14 mm insertion) and straddle (25 mm)", "so no rounding rule is needed.",
     "- B's one-layer receive hold c1 (14 mm insertion; `handoff.py` `HOLDS[\"c1\"]`) for every trial (P-211 (a); `scored_list.py` rules R3 and R4). The straddle hold (25 mm, two layers) is not used in G4 and not covered by its result. This scope was chosen after PR2 (§0 item 18)."),
    ("`FACT`: not yet done for the scored list (§10 item 4). **Plan checks at the freeze step (⟦FILL: DECISION_LOG row⟧; with the continuity gate below):**", "", "**Plan checks at the freeze step (P-202 (2); with the continuity gate below):**"),
    ("**Independent gate at the freeze step (decided, O-4 A, ⟦FILL: DECISION_LOG row⟧; DISCREPANCIES D-9):**", "", "**Independent gate at the freeze step (decided, O-4 A, P-202 (2)):**"),
    ("used for the pilot of record (P-196), runs", "", "used for every practice round since PR2, runs"),
    ("One draw does not show determinism on every draw; the freeze-time run checks each.", "",
     "One draw does not show determinism on every draw; the freeze-time run checks each: ⟦PROVENANCE: outcome of `plan_provenance.py` over every scored and skipped draw; exit 0 is a condition of the freeze commit⟧.\n"
     "   **Real gaps (decided, P-278; programs P-299, SHA-256 of the three `ebe5449afab9fa8666f9ffb78af1149e3696cac8f432fd0e1b02efde121ed961`):** the planner's own gap values can be too large, so `experiments/D64_scored_plan_checks/gap_check.py` measures every path of every compiled plan again, static geometry only, with arm A at the turned places where it then "
     "goes and with cube and arm B where the robot then sends them (P-277). `scored_list.py` rule R11 opens the result at every scored start and at the verdict. The gaps are those of the places the robot is **sent** to; what the arms miss them by (PR4: up to 0.95 mm at aimed turns, 1.7 mm at others, along x) is not in them. If the smallest gap is below 5 mm "
     "without contact, the user decides whether all 30 go ahead or the work stops; no single plan is exchanged for a small gap, and after a stop neither rule nor limit changes for that list. Arm B's open fingertip beside the cube after a turn (2.2 mm in every plan) is known and no such case. Result for the 30 plans: ⟦GAPS: smallest gap, number below 5 mm with "
     "the user's row if any, SHA-256 of `results/scored_g4_gaps.json`⟧."),
    ("reason `no_eligible_fault_op`, next draw r + 1, listed, counted toward D6's 5 % (P-187 #13 a; how it is counted, (6)).", "",
     "reason `no_eligible_fault_op`, next draw r + 1, listed, counted toward D6's 5 % (P-187 #13 a; how it is counted, (6)). A compiled plan in which a path **touches** (gap of 0 or less, by the gap check of (2)) is not used either: reason `path_touches`, next draw, counted on its own and towards the 5 %; every report says how often it happened and that the "
     "planner had accepted the plan (P-278; decided before any scored plan existed). This raises the chance to pass. " + Y2),
    ("the pre-registration does not freeze; the result is reported to the user.", "", "the pre-registration does not freeze; the result is reported to the user. Outcome: ⟦SKIPPED DRAWS: number per reason, 0 included; draws needed; share⟧."),
    ("compile failures are not yet known for the allowed set.", "", "in PR2, PR3 and PR4 all 32 plans compiled (`FACT`)."),
    ("excluded + compile failures + `no_eligible_fault_op`) over", "", "excluded + compile failures + `no_eligible_fault_op` + `path_touches` + `target_out_of_reach`) over"),
    ("stated before any scored draw is compiled (⟦FILL: DECISION_LOG row confirming the reading⟧).", "", "stated before any scored draw is compiled (P-202 (2); P-278 and P-300 count within the same 5 %)."),
    ("its reason still listed separately; decided, P-188 X-1 a; `scored_list.py` reason table on branch `g4-prereview-fixes`).", "", "its reason still listed separately; decided, P-188 X-1 a), `path_touches` (P-278) and `target_out_of_reach` (P-300, rule 1), each counted on its own."),
    ("the unused-seed search below is **repeated and recorded** at the freeze (not yet done).", "", "the unused-seed search below is **repeated and recorded** at the freeze."),
    ("**Repeat at the freeze (⟦FILL: DECISION_LOG row⟧):** `E9_scored_g4/seed_search.py` over 33000-33999 (draw offset 500000, step 1000, `--rmax` ⟦FILL⟧),", "",
     "**Repeat at the freeze (P-202 (2)):** `E9_scored_g4/seed_search.py` over 33000-33999 (draw offset 500000, step 1000, `--rmax` ⟦SEED SEARCH: rmax, date, outcome, SHA-256 of its report⟧),"),
    ("Any other STRONG hit fails the search and goes to the user;", "", "**Disclosed (P-226):** the search was run once on this block by mistake, on 2026-12-22, in a throwaway copy; its output was thrown away and not used. Any other STRONG hit fails the search and goes to the user;"),
    ("C2c: 0 of 193 clean false positives,", "", "C2c: 0 of 193 clean false positives in recorded runs (not the rate to expect: §12 item 28),"),
    ("- **Sub-blocks (decided, P-187 #12 a):** clean tours 33000-33019 in trial order, even seed c1, odd seed straddle; fault tours 33500-33509 in the order TF1 c1, TF1 straddle, TF2 c1, ..., TF5 straddle", "",
     "- **Sub-blocks (decided, P-187 #12 a, as amended by P-211 (a)):** clean tours 33000-33019 in trial order, all c1; fault tours 33500-33509 in the order TF1, TF1, TF2, TF2, ..., TF5, TF5, all c1"),
    ("§7.6 re-run trials: 33000 (c1) and 33001 (straddle).", "", "§7.6 re-run trials: 33000 and 33001 (both c1)."),
    ("- **Registered seed list (⟦FILL: DECISION_LOG row⟧):**", "", "- **Registered seed list (P-202 (2)):**"),
    ("- **Registered list:** `E9_scored_g4/scored_trials.json` is a frozen path, written at the freeze. Its rules are", "",
     "- **Registered list:** `E9_scored_g4/scored_trials.json` is a frozen path (SHA-256 ⟦SCORED LIST: SHA-256⟧). It was committed with its plans and their gaps shortly **before** the freeze commit, which does not change it. Its rules are"),
    ("R3 each hold gets exactly half of each block; R4 hold by seed parity; R5", "", "R3 and R4 every trial uses hold c1 (P-211 (a)); R5"),
    ("and each plan's `meta` and `carry_stand_gate_mm` agree with them.", "",
     "and each plan's `meta` and `carry_stand_gate_mm` agree with them; R11 (P-278, P-300) the list names the one gap result of its plans, every plan in use touches nowhere and reaches every turned place, every plan replaced for that reason does not, and gaps below 5 mm need the user's row."),
    ("28145-28150 D10 pilot; since P-196, 28151-28162 the pilot of record (compiled; 28151-28160 run, 28161/28162 only by the E_z floor); the whole block", "", "28145-28150 D10 pilot; 28151-28162 PR2 (28151-28160 run); 28163-28172 PR3; 28173-28182 PR4; the whole block"),
    ("D45 (design only, `bdc6d49`) plans injection trials on development seeds only.", "", "D45 (P-294) and the aiming tests (P-256, P-271) used development seeds only."),
    ("- **Pre-freeze pilot of record (round 2 of at most 2, the last; decided, P-196, approving option C of", "(P-196, P-193 (d); §10 item 5).",
     "- **Rounds 2 and 3 (development data):** PR2 28151-28160 (28161 and 28162 compiled, not flown), P-196, P-199, P-207; PR3 28163-28172, P-209 to P-212, P-223.\n"
     "- **Round 4, the pilot of record (decided, P-277, P-281; `experiments/D67_g4_round4/DESIGN_ROUND4.md`):** label `PR4`, folder `experiments/E9_scored_g4/pilot_r4/`; ten tours, no top-up; seeds " + PILOT_SEEDS + ". Rules written down before the launch: every tour counts, no finished tour is repeated or taken out, a planned stop after the first record and a "
     "resume, at most six starts; it needed two. Plans, angles, a second forecast of the twist and all gaps were committed before the first start (P-286). Its launch commit `15f7ade0` is the zero-diff base (§10 item 5)."),
    # ---- section 4
    ("20 random six-move tours, full plan, 10 c1 / 10 straddle (**decided, P-183 D2**)", "", "20 random six-move tours, full plan, all c1 (P-183 D2 as amended by P-211 (a))"),
    ("TF1 x 2 (one c1, one straddle):", "", "TF1 x 2 (both c1, as every trial):"),
    ("n = 2 per fault, one per hold (10 fault tours).**", "", "n = 2 per fault (10 fault tours), both c1 since P-211 (a).**"),
    ("not detected by C2c's window and relies on branch (ii) or the watch (§0.17 (d)).", "", "not detected by C2c's window and relies on branch (ii) or the watch; in D45 the watch stopped all five one-layer early releases (§0.17 (d)). The more patient drop check does not act here: arm B is open, and it waits only while arm B's fingers stand at a cube's width (`INFERENCE`)."),
    # ---- section 5
    ("Checked first on the D10 records, before that change is merged (review 1 NR5):", "not a D36 report field⟧.", "Checked on the six D10 records (`FACT`, read 2026-12-30): all six carry `online_decisions` as a list and an `A7d_log`."),
    ("**Decided (O-3 A, ⟦FILL: DECISION_LOG row⟧; P-197 (1)'s rule extended):**", "", "**Decided (O-3 A, P-202 (2); P-197 (1)'s rule extended):**"),
    ("(no D10 record is a D42 record).", "", "(no D10 record is a D42 record).\n"
     "- **Aiming and the more patient drop check (P-277):** a scored record must name both with their registered values: `online_rules[\"aim\"]` = the SHA-256 of the fixed numbers, `online_rules[\"A7d_fingers\"]` = true, and for every receive before a half turn the angle that the plan gives, worked out again by the judge's own program (`aim_check.py`), none "
     "larger than 1.0 degree. A record without them, or with another angle, fails under \"8 thresholds\"."),
    ("values), the pre-freeze pilot of record (166 handoffs:", "", "values), the pre-freeze pilot of record, PR4 (166 handoffs:"),
    ("Pre-freeze pilot of record: 47 carries;", "", "Pilot of record, PR4: 47 carries;"),
    ("a re-check delays a TF5 decision by 0.15 s each (§4.1).", "", "a re-check delays a TF5 decision by 0.15 s each (§4.1).\n- **Release check (all tours):** " + Y3B),
    ("whose kind (clean or fault id) does not match its registered block. `FACT`: these binding", "", "whose kind (clean or fault id) does not match its registered block. " + Y3A + " `FACT`: these binding"),
    ("since `c5edce0` (branch `g4-freeze-prep`; DISCREPANCIES D-4) `verdict.py` keeps that", "", "since `c5edce0` `verdict.py` keeps that"),
    ("**Decided (F2, ⟦FILL: DECISION_LOG row⟧):** a scored run that stops", "", "**Decided (F2, P-202 (2)):** a scored run that stops"),
    ("(`verdict.py` `stopped_incomplete`, ⟦FILL: commit⟧).", "", "(`verdict.py` `stopped_incomplete`, in the freeze commit)."),
    ("(decided, F3, ⟦FILL: DECISION_LOG row⟧);", "", "(decided, F3, P-202 (2));"),
    ("- **PASS**: every scored trial passes (zero tolerance).", "", "- **PASS**: every scored trial passes (zero tolerance), at both judges (below)."),
    ("- **NOT PASSED**: otherwise.", "", "- **NOT PASSED**: otherwise; also every disagreement of the two judges (below) and what rule 6 of P-300 ends (§7.3)."),
    ("a): the runner stores no pass and `criteria.py` is the only verdict path. A record", "", "a): the runner stores no pass, and `verdict.py` judges by `criteria.py` alone; the second judge is a program of its own (below). A record"),
    ("INVALID (guard against a second verdict path;", "", "INVALID (guard against a verdict that comes from the run itself;"),
    ("(start cap, compute cap or abandonment) after one or more scored records", "", "(start cap or abandonment; since rule 6 of P-300 the 120 hours stop nothing) after one or more scored records"),
    ("the driver's list of pending inputs empty; any other verdict is labelled PROVISIONAL.", "", "the driver's list of pending inputs empty; any other verdict is labelled PROVISIONAL. One exception: a NOT PASSED by rule 6 of P-300 (§7.3) is final by itself and waits for no input. A scored run that passes every record but is not final reads INCOMPLETE, never PASS."),
    ("a scored run that stops (compute cap or abandonment, stated with", "", "a scored run that stops (abandonment, stated with"),
    ("- **Reported:** one-sided 95 % Clopper-Pearson", "", "- **Two judges, one word.** " + Y3C + " " + ONE_MEASURE + "\n- **Reported:** one-sided 95 % Clopper-Pearson"),
    ("the failure reason of every failing record (§7.1, report only).", "",
     "the failure reason of every failing record (§7.1, report only); every plan replaced and why (§3.3), every interruption (§7.3), which rule stopped each fault tour, and whether it was the watch (§0.17 (d)).\n\n"
     "### 5.7 The words for a pass (P-282, P-211 (b))\n"
     "- **Pass sentence, approved word for word (P-282):** \"" + PASS + "\"\n"
     "- **Scope phrase of every pass statement in one line** (sign-off line of `docs/VALIDATION_PLAN.md`, log row of the pass, README and status files, title and summary of the report): \"" + SCOPE + "\" ⟦CLAIM: this phrase, its short form, §12 item 19 and the table of changed decisions in §9.1 were not yet shown to the user word for word (P-282), nor were the two lists of §0 item 12 and what §0 item 15 adds to rule 5 "
     "(no second flight; a new practice round if the robot's program changes); his answer and its row⟧\n"
     "- **Short form for a passing mention:** \"" + SHORT + "\".\n"
     "- With every report of a result: in how many of the 30 scored plans arm A's joint 2 goes beyond 116 degrees, and in how many turns arm B's wrist turns back faster than 180 degrees per second (§12 items 22 and 23) ⟦JOINT RANGES AND WRIST SPEED: with the user's word⟧.\n- With every statement: what the number of tours allows (0 of 20 still fits a failure rate of up to 13.9 % per clean tour, one-sided 95 %), and the limitations of §12.\n"
     "- " + NOBODY),
    # ---- section 6
    ("pre-freeze pilot of record (one at a time; `INFERENCE`, `pilot_r2/README.md`: about 20-35 h for 10-12 gated tours, about 1.9-2.0 h per full tour on a quiet host, 2.7-3.0 h busy, plus about 1.2-1.6 h of compile):", "", "pilot of record, PR4 (one at a time, beside other work; the laptop slept at least twice):"),
    ("amended by ⟦FILL: cap row⟧ before the freeze)", "", "amended by P-300, rule 6, before the freeze)"),
    ("The P-188 D-3 fault smoke tours (about 5-8 h, §0.15), the scored compile,", "", "The planned-fault tours (about 4 h, §0 item 15), the scored compile,"),
    ("**Decided (O-5 A, ⟦FILL: DECISION_LOG row⟧, as P-187 #18 a reads):** only the D10 pilot and the scored run count against the cap; the pre-freeze pilot of record (round 2), the D41 replays, the D46 checks, the P-194 regression, the D-3 smoke tours and the D45 injection tests (if approved) are reported with their wall time but not counted.", "",
     "**Decided (O-5 A, P-202 (2), as P-187 #18 a reads):** only the D10 pilot and the scored run count against the cap; practice rounds 2, 3 and 4, the aiming tests, the replays and regressions, D45 and the planned-fault tours are reported with their wall time but not counted."),
    ("`D10_COMPUTE_H` = 8.95 (⟦FILL: freeze commit⟧),", "", "`D10_COMPUTE_H` = 8.95 (in the freeze commit),"),
    ("against about 82 h modelled (`INFERENCE`).", "", "against about 82 h modelled. From the hours of PR4 (1.8 to 2.1 per whole tour) about 50 to 55 h, with D10's 8.95 h about 60 (`INFERENCE`).\n\n" + CHANCE),
    ("| Option | N_clean (c1 / straddle) | Upper bound 0/N (rule of 3) |", "9.5 % (10 %) |", "| Option | N_clean | Upper bound 0/N (rule of 3) |\n|---|---|---|\n| A | 10 | 25.9 % (30 %) |\n| **B (decided, P-183 D2; all c1 since P-211 (a))** | **20** | **13.9 % (15 %)** |\n| C | 30 | 9.5 % (10 %) |"),
    ("0.40 at 3 %, 0.21 at 5 %. Per hold (10 clean tours) the 0/10 upper bound is 25.9 %.", "",
     "0.40 at 3 %, 0.21 at 5 %. What was reckoned for the robot of round 3 (P-227): a twist above 2.0 degrees in at least one of 20 clean tours about 1 in 2 (15 to 80 % fits the data), a false stop of the drop check in at least one of them about 23 % (0 to 53 %). Both changes after round 3 were made to lower these two numbers; by how much they do is not known."),
    # ---- section 7
    ("Required in scored records as §5.1 states (P-197 (1); DISCREPANCIES D-2).", "", "Required in scored records as §5.1 states (P-197 (1), P-202 (2)). **Since P-277:** `aim` (the angle of each aimed receive, and what is not aimed), `online_rules` `aim` and `A7d_fingers`, per release what the rule of P-198 alone would have said and how often the robot waited because of "
     "arm B's fingers, and an audit-only log of each turn (`turn_log.py`)."),
    ("a broken pool are interruptions (exit 3); any other exception is a failing record.", "", "a broken pool are interruptions (exit 3); any other exception is a failing record, in a fault tour as in a clean one (§5.6; P-300, rule 2). Whether an interruption is resumed is decided by its cause, below."),
    ("a tour lost this way is re-run, never scored as failed.", "", "a tour lost this way is re-run, never scored as failed, unless our own program was above 1.5 GB (below)."),
    ("The report lists every interruption with its class, its evidence, the tour lost, its re-run and the time lost.", "", "The report lists every interruption with its class, its evidence, the tour lost, its re-run and the time lost. **The recorder** (`tools/scored_run_recorder.py`) must be running before the first start and before every resume and re-run: the user starts it by hand in a second window; the launcher refuses every start and every resume while it does not run (it cannot do so for a re-run, which has no launcher), and without its file a kill for lack of memory is \"not shown\"."),
    ("`run.py` and `selfcheck.py` set `OMP_NUM_THREADS`,", "`selfcheck.py` not re-read for this.", "`run.py` sets `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` and `MKL_NUM_THREADS` to 1 before any worker is spawned (`THREAD_VARS`, `THREAD_PIN`); the values are recorded in the manifest's `environment` and compared on resume. `selfcheck.py` did not do this until 2026-12-30; it does now (patch `Y11`), and writes the values into its result."),
    ("- `run.py` and `selfcheck.py` refuse to run when `sys.flags.optimize` is set:", "", "- `run.py` refuses to run when `sys.flags.optimize` is set (`selfcheck.py` only since patch `Y11`):"),
    ("`main` `run.py` refuses in both modes when `sys.flags.optimize` is set (exit 2; `aea37cc`); `selfcheck.py` not re-read for this.", "", "`main` `run.py` refuses in both modes when `sys.flags.optimize` is set (exit 2; `aea37cc`)."),
    ("differ from it); each start's output", "", "differ from it; the launcher itself is not a frozen file: it refuses to start if it differs from the last commit, and any change of it stands in the history); each start's output"),
    ("**Launch and logs (⟦FILL: DECISION_LOG row⟧):**", "", "**Launch and logs (P-202 (2)):**"),
    ("Whether the pilot of record's peak RSS re-derives the value is not decided (§9.2). `FACT` (`c5edce0`):", "", "**Re-derived from the largest of PR2, PR3 and PR4 (P-212 (5)):** 727, 751 and 709 MB, so the value stays 2.0 GB. `FACT` (`c5edce0`):"),
    ("carries `min_free_mem_gb` = 2.0 (it was `None` with a stale \"set at the freeze\" comment, DISCREPANCIES D-7);", "", "carries `min_free_mem_gb` = 2.0;"),
    ("the pilot of record runs the merged runner, so its records carry `mem_wait`.", "", "every round since runs the merged runner, so its records carry `mem_wait`."),
    ("- **Cause of an interruption (decided before the freeze, ⟦FILL: crash rules row⟧;", "", "- **Cause of an interruption (decided before the freeze, P-300, rule 6;"),
    ("while the run and the §7.6 re-runs go on, ⟦FILL: recorder commit⟧),", "", "while the run and the §7.6 re-runs go on, `tools/scored_run_recorder.py`, `e01518be`),"),
    ("(not frozen, ⟦FILL: recorder commit⟧) must exit 0:", "", "(not frozen, `e01518be`) must exit 0:"),
    ("The run is then **always** resumed, within the 6 starts,", "no result can influence it (rule 1).", OUTSIDE),
    ("- *Inside*: a python crash line of the run,", "a resumable interruption before (rule 2).", INSIDE + settle("D2") + "\n  " + EITHER),
    ("cannot hit different tours and still end in PASS (rule 3).", "", "cannot hit different tours and still end in PASS (crash rule 3). Starts and re-runs count together."),
    ("All records exist by then, so `--run-stopped` cannot express this", "beside the verdict tool's output.", "`--failed-by-rule` states it, or the verdict finds it by itself; it is not an INVALID, although no identical repeat exists."),
    ("- **Launch procedure (P-186 (5)):** the D10 pilot and the scored run are started", "", "- **Launch procedure (P-186 (5)):** the practice rounds and the scored run are started"),
    ("The pilot of record has its own launcher and folder (`FACT`:", "The pilot of record starts from a clean, committed HEAD (FRP N7):", "Each later round has its own launcher and folder; PR4 ran from a clone of its own (`experiments/E9_scored_g4/pilot_r4/`), from a clean, committed HEAD:"),
    ("The pilot of record runs the merged runner, which logs", "", "Every round since runs the merged runner, which logs"),
    ("5. Unresolved items (TBD constants in `criteria.py`,", "", "5. The second judge `tools/verify_g4.py` reads the same records by itself, and `verdict.py` starts it with `--compare` against its own judgements (§5.6; P-300, rule 4).\n6. Unresolved items (TBD constants in `criteria.py`,"),
    ("**Disclosed (waived, ⟦FILL: DECISION_LOG row⟧; review 1 NB2 item 8):**", "", "**Disclosed (waived, P-202 (2); review 1 NB2 item 8):**"),
    ("the pre-listed trials 33000 (c1) and 33001 (straddle) (§3.4, P-187 #12 a)", "", "the pre-listed trials 33000 and 33001 (both c1) (§3.4, P-187 #12 a, P-211 (a))"),
    ("and one real re-run of a D10 pilot record at the freeze commit", "record replaces it is open, §9.2, Appendix Z item 24).", "and one real re-run of a record of the pilot of record, `PR4/s28173`, at the freeze commit (`G4_SELFCHECK_REAL_SIM=1`, §7.8; P-187 N-R3-4 a, P-212 (5))."),
    ("`experiments/E9_scored_g4/selfcheck.py rerun RESULTS_DIR EXP/TID --scratch DIR --as-runner-worker`", "", "`experiments/E9_scored_g4/selfcheck.py rerun RESULTS_DIR EXP/TID --as-runner-worker`"),
    ("each in one fresh spawned worker through `run.run_job`, into a separate scratch folder,", "", "each in one fresh spawned worker through `run.run_job`, into the registered folder beside the results,"),
    ("(`FACT`: `selfcheck.py` and `verdict.py` name `selfcheck_runs` / `SELFCHECK_RUNS`; behaviour not re-read in detail): every attempt", "", "(`FACT`, read again on 2026-12-30): every attempt"),
    ("one pytest process each for the four groups below", "", "one pytest process each for the six groups below"),
    ("naming a D10 pilot record (or a record of the pilot of record; which one is open, §9.2, Appendix Z item 24), so that", "", "naming the pilot of record's lowest trial, `PR4/s28173` (P-212 (5)), so that"),
    ("0 skipped; outputs are kept in the freeze log.", "",
     "0 skipped; outputs are kept in the freeze log.\n"
     "**Two more processes since 2026-12-30** (`tools/freeze_groups.py`): (5) the tests of the plan checks behind the scored list (D64 gap check, `test_fill_scored_trials.py`), because they load the planner's modules under short names; (6) three files that prove that nothing in them loads MuJoCo (reports of D36, the injection of D45), which cannot hold in one "
     "process with files that load it; without (6) \"0 failed, 0 skipped\" could not be reached. (4) also runs the tests of the second judge. The tests run on the freeze commit, so their outcome cannot stand here; it stands in the freeze row, and no scored start is made before it."),
    # ---- section 8
    ("| A7d watch | online | if A separates", "",
     "| A7d, more patient (\"way 4\") | online | where the A7d row above says drop because of no load, but arm B's own opening stands at a cube's width (54.68 to 56.18 mm, the band of A2), the robot looks again instead of stopping, window by window, at most until 0.6 s after the separation point; then it stops. No number of its own: band and 0.6 s are the old "
     "ones. " + Y3B + " | P-277, P-284; `seq_tour.py` `A7D_FINGERS`; reckoned on stored records (D65), acted in no tour of PR4 |\n"
     "| Aiming | in the plan, not a monitor | at every receive of arm A before a half turn arm A's hand is turned by a small angle across the approach, at most 1.0 degree, from the plan and the fixed numbers `aim_numbers.json` alone (SHA-256 in §12 item 19); arm A turns back with the cube afterwards. No signal of the running tour enters it | P-277, P-283; "
     "`aim.py`, `seq_tour.py` `AIM`; 27 of 27 half turns in PR4 |\n"
     "| A7d watch | online | if A separates"),
    ("all are tested dynamically only on development seeds (P-194 regression, D46) before the pilot of record (§0.17). The pre-freeze pilot of record had over 10 clean tours:", "", "all were first tested on development seeds (§0.17), then in rounds 2 to 4. The pilot of record, PR4, had over 10 clean tours:"),
    ("C2c re-checks and the D42 rules in the same pilot (no D36 field gives them):", "written by hand with the record ids⟧.",
     "C2c re-checks and the D42 rules in the same round: 83 releases of arm A, 20 of them over the edge E_z; 2 looked at twice (s28176 handoff 13 and s28179 handoff 9, both E_z, both ok after 0.30 s); 0 drops, 0 fail-safe stops; the more patient part acted in none, and the rule of P-198 alone would have stopped none; start guard 0 shifts and 0 stops; carry rule "
     "0; \"A empty\" 0."),
    ("Changes found necessary in the D10 pilot need the user's approval", "the next step is the user's scope decision.",
     "Every change made after a practice round needed the user's approval and another round (§0 items 12 and 16 to 19). **For the round of record (P-210 (2), read for PR4):** only scoring, report and documentation changes may follow without a new round (two programs outside the controller list, `run.py` and `selfcheck.py`, change all the same: §9.1, row P-210 (2)); any change under the frozen controller paths (this table's online rules, the controller settings of §2, the "
     "compiler) voids PR4 as the round of record."),
    # ---- section 9
    ("**Recommended and decided: B (20 clean tours, 10 per hold).**", "", "**Recommended and decided: B (20 clean tours, 10 per hold; all c1 since P-211 (a)).**"),
    ("9. **D9 — Holds.** **Decided: both holds, balanced.**", "", "9. **D9 — Holds.** **Decided: both holds, balanced; since P-211 (a) c1 only.**"),
    ("- D-3 a (P-188): fault-kind smoke tours through `run.py smoke`", "(§0.15, §2, §10 item 11, §12 item 14).",
     "- D-3 a (P-188, order changed by P-290): the five fault-kind tours, seeds 28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5, plans compiled with the final allowed set, then `verdict.py --mode smoke`; **after the freeze commit, at the frozen code, before the scored run**, outside the P-187 #18 cap (§0.15, §2, §10 item 11, §12 item 14). If one of them "
     "fails, the scored run does not start (P-300, rule 5)."),
    ("- P-199 (3): the P-188 D-3 fault smoke tours run after the round-2 pilot, on the code to be frozen (§0.15, §10 item 11).", "",
     "- P-199 (3): the P-188 D-3 fault smoke tours run after the round-2 pilot, on the code to be frozen (since P-290: after the freeze; §0.15, §10 item 11).\n\n"
     "**Answers recorded in P-200 to P-299:** P-200 (pass rule of a round, memory value, self-check record); P-201, P-290 to P-294 (D45 stage 0 approved, moved before the freeze, flown); P-202 (2), P-204, P-206 (the set of freeze edits, names of causes); P-207 (PR2 failed); P-209 to P-212 (third round, one-layer grips only); P-217 (tools for the scored list); "
     "P-222 to P-224, P-228 (PR3 and its exception); P-227 (two known risks); P-277, P-281 to P-284, P-286 to P-289 (fourth round with aiming and the more patient drop check; on `main`); P-256, P-271, P-275 (aiming tried beforehand); P-278, P-299 (gaps of the plans); P-295, P-296 (the exception for TF5); P-297 (the second judge follows this text); P-298 "
     "(freeze prepared).\n\n" + rules_text() + "\n\n**Earlier decisions that changed (the old rows keep their text):**\n\n" + table_changed() + "\n\n" + NOT_TOUCHED),
    ("### 9.2 Open items (each needs the user's decision before the freeze)", "- Not needed by G4: brief #19 (RL's home, tier 3; §12 item 11).",
     "### 9.2 Items that were open, and what became of them\n"
     "- O-1, the A7d watch keeps its rule of P-184 (3), and O-2, a release still being looked at when it ends counts as a drop: both stay as coded and as flown in every round since; no row names them. O-3, O-4, O-5 A: P-202 (2). O-6 and O-7 (self-check record, memory value from the round of record): P-212 (5). O-8 (planned-fault tours: c1, no real-worker file "
     "test): P-202 (2), P-290, §0.15. O-9 (what may follow a passed round): P-210 (2).\n"
     "- D45 stage 0 was flown before the freeze (P-294; §0.17 (d)). D32's four-arm replay was not (§12 item 10)."),
    # ---- section 10
    ("## 10. To be finished before a freeze (status ⟦FILL: date of application⟧)", "", "## 10. What had to be finished before the freeze (status ⟦DATE of the freeze⟧)"),
    ("**Open:** the items of §9.2 (watch rule;", "the pilot-derived values of §9.2.", "Everything after that: §9.1, P-200 to P-300."),
    ("**Moved to the freeze step** (review 1 NB1, NB2 item 7; ⟦FILL: DECISION_LOG row⟧):", "", "**Moved to the freeze step** (review 1 NB1, NB2 item 7; P-202 (2)):"),
    ("**Open:** the final frozen-path list at the freeze review; tests per §7.8 (D-5 a); review of everything merged since PF `27a0f2d`.", "", "The final frozen-path list: §2. Tests: §7.8."),
    ("**Done on branch `g4-freeze-prep` (`c5edce0`, not merged; scoring/report code and docstrings only, allowed under P-199 (2)):**", "", "**Done in `c5edce0` (scoring/report code and docstrings only):**"),
    ("- **Pilot of record (P-196):** seed list and trial list committed before it runs", "**Open:** close, D36 report.",
     "- **Rounds 2 and 3:** done (P-207, P-223). **After round 3 (P-277):** aiming and the more patient drop check, written on a branch, read by a second reader, flown in PR4 from `15f7ade0`, on `main` since `80789369` (P-289). **After PR4** no controller path changed; scoring and tools did (P-295 to P-299; list in §0 item 12)."),
    ("4. Scored plans compiled and hashed. **Partly:**", "(with §11 item 8).",
     "4. Scored plans compiled and hashed: ⟦SCORED PLANS: compiler commit, date, hours, number of draws⟧. The 5 % rule, the plan checks, the gaps and the recompile of every draw: §3.3; the list and the seed search: §3.4 (with §11 item 8). Before that, draws 533000-533999 planned 1000/1000, planner only (D35 §4 (a))."),
    ("base = ⟦FILL: commit of the pre-freeze pilot of record (its manifest's run code commit)⟧, no longer `e3fa63b` (the D10 pilot commit), with", "", "base = `15f7ade005b271921b171b90ddaba53b8ac4451c`, PR4's launch commit (`pilot_r4/logs/HEAD_at_launch.txt`; the same in its manifest), no longer `e3fa63b` (the D10 pilot commit), with"),
    ("P-196: \"The pilot's launch commit becomes the zero-diff baseline\"", "before filling the marker.",
     "`FACT` (2026-12-30): on `main` no controller path differs from that base. ⟦ZERO DIFF: the same at the freeze commit⟧. The earlier bases were PR2's and PR3's launch commits."),
    ("the pilot-of-record → freeze diff must still be empty (N-R3-6 a).", "", "the pilot-of-record → freeze diff must still be empty (N-R3-6 a). Since then aiming and the more patient drop check changed `seq_tour.py` as well (P-277). ⟦REGRESSION: `indep_check.py` and the bitwise regression at the freeze commit, with today's robot; or the row that waives them⟧"),
    ("**Open:** whether the pilot of record re-derives it (§9.2).", "", "Re-derived from PR2, PR3 and PR4: unchanged (P-212 (5); §7.3)."),
    ("**7b. Pre-freeze pilot of record (round 2 of at most 2, the last; P-193 (e), P-196).**", "RCA, then the user's scope decision (P-199 (2)).",
     "**7b. Rounds 2 and 3.** PR2 failed, 7 of 10 (P-207); PR3 passed under an exception (P-223); §0 item 18.\n"
     "   **7c. Round 4, the pilot of record. Done, passed** (P-287 to P-289): run state COMPLETE, 10 of 10 records, all ledgered; two starts at `15f7ade`, the first ended by the planned stop behind s28173, which start 2 reconciled and did not fly again; results `a731b61d`. Both judges agree on all ten tours; 60 of 60 turns, 166 of 166 judged handoffs, 47 of 47 "
     "carries. D8, carries, stops: §5.3, §8."),
    ("**7c. D45 stage 0 injection tests (deferred by P-198):**", "development seeds only.", "**7d. D45 stage 0.** Done (P-294; §0.17 (d))."),
    ("8. Reviews (one reviewer per round, as G2) until \"ACCEPTABLE AS IS\"; approval in DECISION_LOG; freeze commit (`FROZEN = True`). **Open.**", "", "8. Reviews of this text and of the freeze patches (the readers were AI assistants, not persons): ⟦REVIEWS: last reading of this text and its word⟧; approval of the freeze: ⟦FREEZE ROW⟧."),
    ("11. **Fault smoke tours (authorised, P-188 D-3 a; §0.15).**", "waypoints bit-identical (tested).",
     "11. **Planned-fault tours (P-188 D-3 a, order P-290).** " + D3 + " " + RULE5 + " The TF1 tour is the first of its kind that is flown to its end with `phase_end_core_pose`, so the pose rule of N-R3-1 b meets a real record there."),
    # ---- section 11
    ("on the hashed scored plans (§3.3 (2); DISCREPANCIES D-9; open in §9.2).", "", "on the hashed scored plans; `check_plans.py` does, at the freeze step (§3.3 (2); P-202 (2))."),
    ("No recorded E_z drop exists, so C2c's E_z detection is untested; D45 stage 0 (deferred, needs approval) is the planned test (§0.17 (d), §12 item 16).", "", "D45 stage 0 has tested it since (§0.17 (d), §12 item 16)."),
    ("how often that happened in clean recorded handoffs was not checked for this text. Open (§9.2).", "", "it did in none of the 83 releases of PR4. It stays as coded (§9.2)."),
    ("35. (2026-12-18) `fill_rev3_pilot.py` refuses outputs inside `pilot_d10/` only", "not as round-2 numbers.", "35. (2026-12-18) D36's report still names D10 in some fixed strings (rank-8 highlight, \"6 records\"); they are read as disclosure, not as numbers of the pilot of record."),
    ("(grep); both remain open review-1 items (§10 item 3).", "", "(grep). The first is done at the freeze step (§3.3 (2)), the second is waived and disclosed (§7.7)."),
    # ---- section 12
    ("The thinnest judged margins on allowed edges: core rotation 1.389° against 2.0° (28128 t10, D31); handoff translation 0.315 mm against 1 mm (FRP §0).", "",
     "**The thinnest judged margin of all is the twist of the core in a turn: 1.776° of 2.0° in PR4** (s28181, turn t18, L2), next 1.708° (s28173, t14); PR3 had 1.751°, D10 1.817°. **The one tour above the limit with aiming was none of a practice round:** 887114, 2.12° (item 19). Handoff: 0.343 mm of 1 mm (PR2) and 0.731° of 2° (PR4) at most."),
    ("three of five two-layer drops there would have failed.", "", "three of five two-layer drops there would have failed. How long the cube may lie on a finger before the robot stops has no limit."),
    ("(0.77-1.83 mm per carry; 2.71 mm over two consecutive carries in one holding segment),", "", "(up to 1.847 mm per carry, PR4, and 3.328 mm over one holding stretch, PR3),"),
    ("⟦RESULT: N-R3-7 four-arm replay", "Rev3 R3-42⟧.", "the four-arm replay had not run at the freeze."),
    ("in the pilot of record (the merged runner, P-196) and the pre-freeze fault smoke run (P-188 D-3 a, §10 item 11) (addendum R3-75).", "", "in a flown tour. It never did: in none of the 30 tours of rounds 2 to 4 did the runner have to wait, so the rule has not been tried in a real run."),
    ("15. **Two pre-freeze pilot rounds** (P-193, P-196): the first (D10) failed,", "pilot of record⟧ only.",
     "15. **Four practice rounds, each reported with any G4 result:** D10 failed (2 of 6: three false alarms of the drop check, one cube lost by a defect of the compiler), PR2 failed (7 of 10: a turn above 2.0 degrees in all three failed tours, and in one of them two refused grasps), PR3 passed 10 of 10 under an exception for one restart (P-223), PR4 passed 10 of 10 (P-287). At first "
     "two were allowed, and round 3 had been called the last. After each of the first three something was changed: the carry, the compiler, the drop check and the memory use after D10 (P-194, P-195, P-198); the scope after PR2 (P-211); aiming and the drop check after PR3 (P-277). The robot of the scored run has been flown in PR4 only: 10 tours, 166 judged "
     "handoffs."),
    ("no E_z drop has been recorded, so detection in that geometry rests on the D45 injection tests if they run before the freeze (§0.17 (d)), otherwise on no test.", "", "detection at an early release rests on D45 stage 0 (§0.17 (d)): " + WATCH),
    ("P-198 does not change it; open, §9.2 O-1);", "", "P-198 does not change it; §9.2);"),
    ("17. **Fault paths at the frozen code** (P-188 D-3 a; O-8 (2) a, ⟦FILL: DECISION_LOG row⟧; P-210 (3), P-211 (a)):", "narrowed after PR2).",
     "17. **Fault paths at the frozen code** (P-188 D-3 a, P-202 (2), P-211 (a), P-290): until the planned-fault tours no fault tour has been flown with today's robot. They fly one tour per fault, after the freeze; five of five would still fit a failure rate of up to 45 % per tour. Every scored fault tour uses c1."),
    ("18. **The cube states are stored readings** (⟦FILL: stored-state row⟧; decided under P-214 after the G6 closure review,", "", "18. **The cube states are stored readings** (recorded under P-214, not decided: the user has not answered on it; ⟦STORED STATES: its row in the log. A draft is there, C8 in `patches/FREEZE_COMMIT_EDITS.md` section 2.10, never entered⟧; from the G6 closure review,"),
    ("for that the tour has to be run again (§7.6).", "", "for that the tour has to be run again (§7.6).\n19. " + AIMING + "\n"
     "20. **What PR4 does not show** (P-287): it has no comparison without aiming, and the new part of the drop check acted in none of its tours. The gaps of the plans are those of the places the robot is sent to, not of the places it reaches (§3.3 (2)).\n"
     "21. **The rules of this text were written by those who built the robot, after seeing it fly.** What was changed after results were seen, and in which direction, is listed in §0 item 12. The second readers were AI assistants.\n"
     + "\n".join(f"{n}. {x}" for n, x in enumerate(LIMITS, 22))),
    ("1. Simulation only; every `ASSUMPTION` of §0.6 applies.", "", "1. Simulation only; every `ASSUMPTION` of §0.6 applies, with the limits of G1 and G2, including the unsettled fit of the magnets in a real piece."),
    ("it costs about 2.7 handoffs and 0.21 modelled h per draw (D35 §4 (a)).", "", "it costs about 2.7 handoffs and 0.21 modelled h per draw (D35 §4 (a)). Arm B receives the cube only with the one-layer grip, a restriction made after PR2's results (P-211); nothing is claimed for the two-layer grip, which failed 3 of 5 tours there."),
    ("It is reported, not judged (§5.3), and it is removed", "", "It is reported, not judged (§5.3): there is no limit for it, so a larger slip would not fail a tour by itself. It is removed"),
    ("recomputes every criterion from them with its own copy of the limits.", "", "judges every criterion from them with its own copy of the limits. Turn angle, drift, cubie penetration, twist and slip are measured once, by the executor; the script reads these stored values and does not measure them again (§12 item 25)."),
    ("recomputes each criterion from raw record values (never the stored `ok_*` flags),", "", "judges each criterion from the stored record values, never the stored `ok_*` flags (what it cannot measure again: §12 item 25),"),
    ("no E_z drop is recorded,", "", "the only E_z drop recorded before D45 (28143) was missed,"),
    ("Still so at PF `27a0f2d` (review 1 NB2 item 2; pending).", "", "*Resolved:* all are listed now (§2)."),
    ("A broken line in `STARTS.txt` or `LEDGER.txt` stays INVALID (§7.4); there is no repair.", "", CUT),
    ("- The report lists every interruption with its class,", "", WRITTEN + "\n  - The report lists every interruption with its class,"),
    ("Only a real stop with tours missing is stated to the verdict: `--run-stopped abandoned` (F2).", "", "Only a real stop with tours missing is stated to the verdict (`--run-stopped abandoned`, F2); where rule 6 of P-300 ends the run, `--failed-by-rule` (§7.3)."),
    ("the verdict is held pending only for the registered keys, so it does not notice a missing re-run of a lost tour, but it reads every attempt and a non-identical one makes the run INVALID.", "", "at that commit the verdict did not notice a missing re-run of a lost tour. Since 2026-12-30 it works the lost tours out by itself and says INCOMPLETE until each has an identical repeat; the tool is a second reading of the same. A repeat that is not identical makes the run INVALID."),
    ("plus a failed reproducibility re-run (§7.6);", "", "plus a reproducibility re-run with another result (§7.6; a re-run that our own program broke off is NOT PASSED instead, §7.3);"),
    # ---- the crash rules 1 to 4 of the patch RW7 are not the rules 1 to 6 of P-300: named apart
    ("A second \"not shown\" interruption anywhere in the run applies rule 2:", "", "A second \"not shown\" interruption anywhere in the run applies crash rule 2:"),
    ("loses no tour and is resumed like rule 1.", "", "loses no tour and is resumed like crash rule 1."),
    ("besides 33000 and 33001 (rule 4).", "", "besides 33000 and 33001 (crash rule 4)."),
    ("made again; beyond it, rule 2.", "", "made again; beyond it, crash rule 2."),
    ("- Every tour lost in flight (§7.3, rule 4) is re-run", "", "- Every tour lost in flight (§7.3, crash rule 4) is re-run"),
    # ---- pointers to the appendices that go
    ("the same consequence applies to the pilot of record, Appendix Z item 23;", "", "the same consequence applied to every later round;"),
    ("(§5.3; Appendix Z item 18).", "", "(§5.3)."),
    ("Folded into §5.6 on 2026-12-18 (Appendix Y U-18).", "", "Folded into §5.6 on 2026-12-18."),
    ("order, Appendix Z item 9);", "", "order);"),
    ("and the injection tests (D45) are deferred to after the pilot (§0.17, §11 item 32).", "", "and the injection tests (D45) were flown after PR4 (§0.17 (d))."),
    ("pilot of record uses 28151-28162, inside `SEEDS_OK`; no guard change.", "", "rounds 2 to 4 used 28151-28182, inside `SEEDS_OK`; no guard change."),
]


def swap(s: str, first: str, last: str, new: str) -> str:
    pat = lambda x: r"\s+".join(map(re.escape, x.split()))  # noqa: E731
    hits = list(re.finditer(pat(first) + (r"(?:(?!\n#{2,3} ).)*?" + pat(last) if last else ""), s, re.S))
    if len(hits) != 1:
        raise SystemExit(f"REFUSED: {len(hits)} places instead of one: {first[:90]!r} ... {last[-60:]!r}")
    m = hits[0]
    return s[:m.start()] + new + s[m.end():]


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def make(state: Path, commits_to: str = "HEAD") -> tuple[str, str]:
    cand = (state / CANDIDATE).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(cand).hexdigest() != CANDIDATE_SHA:
        raise SystemExit("REFUSED: the candidate in STATE is not the one that apply_r4.sh gives with the default YES")
    filled = pilot_values(state)
    table = subprocess.run([sys.executable, "-B", str(HERE / "frozen_commits.py"), "--repo", str(state), "--to", commits_to], capture_output=True, text=True, encoding="utf-8")
    if table.returncode:
        raise SystemExit(f"REFUSED: frozen_commits.py: {table.stderr.strip()}")
    s = filled[filled.index("**Status: DRAFT PROPOSAL"):filled.index("## Appendix Y.")]
    head = "# Phase 4 (G4) pre-registration: multi-move bimanual autonomy on random six-move sequences\n\n"
    for first, last, new in EDITS:
        s = swap(s, first, last, new.replace("{COMMITS}", table.stdout.strip()))
    s = head + s.rstrip() + "\n"
    return s, words(s)


def pilot_values(state: Path) -> str:
    """Round 4's numbers by the project's own program (its markers PILOT:key)."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "filled.md"
        r = subprocess.run([sys.executable, "-B", str(state / E9 / "fill_rev3_pilot.py"), str(state / REPORT), "--out", str(out)], capture_output=True, text=True, encoding="utf-8", cwd=state)
        if r.returncode or "unfilled 0" not in r.stdout:
            raise SystemExit(f"REFUSED: fill_rev3_pilot.py: {r.stdout[:300]} {r.stderr[:300]}")
        return out.read_text(encoding="utf-8")


def open_places(text: str) -> list[tuple[int, str]]:
    return [(text.count("\n", 0, m.start()) + 1, " ".join(m[1].split())) for m in re.finditer(r"⟦(.*?)⟧", text, re.S)]


# ---- the page for the user --------------------------------------------------------------------------------------------------------------------------------------
def cut(text: str, first: str, last: str) -> str:
    """The passage of the finished text from ``first`` to ``last``, as it stands there."""
    pat = lambda x: r"\s+".join(map(re.escape, x.split()))  # noqa: E731
    a = re.search(pat(first), text)
    z = a and re.compile(pat(last)).search(text, a.start())
    if not z:
        raise SystemExit(f"REFUSED: the text has no passage {first[:80]!r} ... {last[-40:]!r}")
    return text[a.start():z.end()]


def quoted(p: str) -> str:
    return "\n".join("> " + ln.strip() if ln.strip() else ">" for ln in p.split("\n"))


def words(s: str) -> str:
    """The page for the user. Everything behind '> ' is cut out of the finished text; test_prereg_text.py compares it again."""
    q = lambda a, b: quoted(cut(s, a, b))  # noqa: E731
    six = "\n\n".join((
        "**Rule 1**\n\n" + q(Y2[:60], Y2[-50:]),
        "**Rule 2**\n\n" + q(Y3A[:60], Y3A[-50:]),
        "**Rule 3**\n\n" + q(Y3B[:60], Y3B[-50:]),
        "**Rule 4**\n\n" + q(Y3C[:60], Y3C[-50:]) + "\n>\n" + q(Y3D, Y3D) + "\n>\n" + q(ONE_MEASURE[:50], ONE_MEASURE[-30:]),
        "**Rule 5:** in part 7.",
        "**Rule 6, interruptions**\n\n" + q("- *Outside*: an out-of-memory kill", "⟧") + "\n>\n" + q(INSIDE[:50], "⟧") + "\n>\n" + q(EITHER[:50], EITHER[-40:]) + "\n>\n" + q("- *Not shown*: anything else", "count together.") + "\n>\n" + q("- **Every tour lost in flight is re-run once", "(crash rule 4).")
        + "\n>\n" + q("Inside (a crash line of the re-run's worker,", "a crash of our own in the run.") + "\n>\n" + q(WRITTEN[:50], WRITTEN[-40:]) + "\n>\n" + q(CUT[:50], CUT[-40:]),
        "**Rule 6, 120 hours**\n\n" + q("above the cap the line reads REPORT-AND-CONTINUE:", "the runner does not stop itself."),
    ))
    return f"""# The words for the scored G4 test, to be read before the freeze

**Nothing is in force or frozen, and a yes starts nothing: no plan, no freeze, no tour.** This first part is the matter in short; the passages follow word for word, as promised (P-282).

**What a pass would claim:** in the simulation, 20 of 20 tours without a fault and 10 of 10 with a planned fault were good by rules written before. Every grip in a handoff holds one layer only; this was narrowed after round 2 had failed. Arm A aims with fixed angles from earlier simulation runs; no robot measured them.

**What speaks against it**

- **The robot we would freeze fails one tour that we know.** Tour 887114, one of ten made to test the aiming, ended with 2.12 degrees of twist in the cube's core; the limit is 2.0. Round 4's program flew it again and it came out equal (P-271, P-285). Round 4 itself was 10 of 10, in other tours.
- **Thin margin, few tours.** The largest twist in round 4 was 1.78 degrees. In new tours 1 of 54 aimed half turns was above the limit; the test has about 38.
- **The chance.** That no turn in the test goes above the limit was reckoned before round 4 at about 2 in 3; by counting it is about 1 in 2 with round 4. The failed tour is counted both times. For round 4 you were told about 8 of 10, but that was for 16 half turns; the test has about 38. Other faults come on top, so the chance to pass is lower. One bad tour means "not passed". (How it was reckoned: part 3.)
- **The angles were learned from the cube's true place in the simulator**, which a real robot does not know.
- **No tour with a planned fault has been flown with today's robot,** and the test needs 10 of 10. Five are flown after the freeze and before the test (part 7).
- **The drop check misses some drops.** In a test without aiming it let all five early releases of a one-layer cube pass; a second watch stopped all five (part 6).
- **The real arm could not do all of this.** Some movements go beyond the maker's data sheet, one of them in more than half of the turns (question 2), and the real arm does not take the kind of commands used here (joint torques, P-134).
- **Both judges read the same stored measurements.** If the measuring is wrong, both are wrong.

**What I need from you**

| | Question | I recommend | Strongest objection |
|---|---|---|---|
| 1 | May the written rules carry the words of parts 1 to 7? | yes | six of the eleven changes that make a pass more likely were decided after results had been seen, and about one (part 4, point 11) you were not asked |
| 2 | Two limits of the maker are not kept. In 2 of round 4's 10 tours arm A's second joint goes to 120 degrees; his data sheet ends at 116, his robot description, which our model follows, at 120. And in 34 of 60 turns arm B's wrist turns back faster than his 180 degrees per second, up to 565. Go on and say so? | yes, with both numbers in every report of a result | you had approved keeping both limits (P-17, P-97) and neither was built in. A robot that keeps them could not fly these tours as they are. Doing it now needs a new practice round and a new freeze, for the joint also new plans |
| 3 | "Always resumed" ends after six starts. Keep six? | yes; round 4 needed two | you read "always resumed", and power cuts alone could then fail the test. A start that waits for memory in vain counts, too |
| 4 | "Too much memory" is a crash only if our program is above 1.5 GB when it is ended, not if such a tour finishes well. Right? | yes; the number is reported. Round 4 needed at most 0.7 GB | you read "Our program using too much memory counts as a crash", without this limit |
| 5 | After round 4 the runner (`run.py`), which starts every tour, and the repeat program (`selfcheck.py`) change: both mend their own logs after a power cut, and the runner refuses other versions than round 4's. The robot's own program does not change. By the letter of P-210 (2) only scoring, report and text may change without a new practice round. Accept them? | yes | no practice round was flown with them, and one crash of the runner would end the test as not passed (rule 6). The five planned-fault tours are its first real use |

Two things that go further than your words of rule 5 stand in part 7, and six smaller things that you have not been told yet in part 8. If you object to one of them, say so with question 1.

## 1. Short phrase, behind every one-line statement of a pass

*From here on,* behind a line on the left, and in the table of part 4, everything is copied word for word from the draft (`PREREG_TEXT_R4_DRAFT.md`; a test compares them). Text between ⟦ and ⟧ is still open.

{q(SCOPE, SCOPE)}

Shorter still, for a passing mention:

{q(SHORT, SHORT)}

## 2. The pass sentence (yours since 2026-12-27, unchanged)

{q(PASS, PASS)}

And what nobody may write:

{q(NOBODY, NOBODY)}

## 3. The paragraph on aiming, the drop check and the fourth round

{q(AIMING[:70], AIMING[-60:])}

**How the chance was reckoned** (the long form of the first part). That no turn in the test goes above the limit was reckoned before round 4 at about 2 in 3 (likely range: 1 in 3 to nearly 1). Simple counting gave about 1 in 4 then (1 bad half turn in 27) and gives about 1 in 2 with round 4 (1 in 54). The failed tour is counted each time. **For round 4 you were told about 8 of 10, and 1 of 2 by counting.** That came from the same table (`REVIEW_RCA_G4_2026-12-27.md`, section 2), but for 16 half turns; the test has about 38, and one bad turn is enough. Other faults, such as a false stop of the drop check, are not in these numbers, so the chance to pass is lower. One bad tour means "not passed". A second reckoning, by the root cause page itself, has about 3 in 4 for no such turn (`RCA_G4.md`, section 9: 25 % for at least one, 95 % range 0 to 74); that page says that neither of the two is better founded and asks that you see both.

## 4. What was changed, and in which direction

Point 7 of the second list, the comparison of versions and shapes with round 4, is new and stands in no decision row.

{quoted(LIKELIER_TEXT(s))}

{quoted(HARDER_TEXT(s))}

**Earlier decisions that changed:**

{table_changed()}

{q(NOT_TOUCHED[:30], NOT_TOUCHED[-40:])}

## 5. The exception for the planned early release (fault TF5)

It was needed for 4 of the 10 cubes dropped in D45, one of the 5 with the one-layer grip: without it such a planned-fault tour would fail although the robot had stopped.

{q(TF5[:50], TF5[-50:])}

## 6. What the drop check did not see

{q(WATCH, WATCH)}

## 7. The planned-fault tours fly after the freeze (with your rule 5)

{q(D3[:60], D3[-60:])}

{q(RULE5[:60], RULE5[-50:])}

Two things here go further than the words you approved: no tour is flown a second time, and a change of the robot's program needs a new practice round and a new freeze.

## 8. The six rules

As you read them:

{quoted(rules_text())}

**What your words did not say, and what you have not been told yet** (the limit of six starts and the memory are questions 3 and 4 above):

1. **A closed window, Ctrl-C or a kill by hand** counts as "cause not shown". The second one ends the test as not passed.
2. **A start that waits six hours for memory in vain** loses no tour, but uses up one of the six starts.
3. **"Within the same 5 % limit"** means in practice: at most one replaced tour among the 30. With two, nothing is frozen and you are asked.
4. **Neither judge may be repaired** for this run. If one is shown to be wrong, the result stays "not passed", and what follows is a new decision of yours.
5. **A lost tour whose repeat is not identical** makes the test invalid. That is no pass, but it would allow a new test.
6. **A planned-fault tour that neither passed nor failed** (it broke off, or the judges disagree) is not in your words of rule 5. You are asked before the scored run starts.

What ended a start is written down by the assistant, with the evidence. The programs check what they can see by themselves.

**What was added to the programs after your yes, so that they do what you read** (read twice by a second reader, the last small repairs taken over as given; applied nowhere):

| Change | In plain words | Passing becomes |
|---|---|---|
| `Y7`, the judge | "Passed" has to be proven: every start and every repeat ended well or has its cause written down, every lost tour was repeated identically, and the second judge was asked and agrees. A crash of our own is "not passed" whatever anybody writes. What is unknown is "not yet" | harder |
| `Y8`, the start program | Before every restart it asks the judge whether the run may go on. It also refuses to start while the recorder is not running, the program that writes down what else happens on the computer | harder |
| `Y9`, the runner | After a power cut in the middle of a line of its log the run can go on; the torn piece is kept and named. Until now the run would have ended there | easier: it does what "always resumed" says |
| `Y10`, the runner | The line at 120 hours no longer mentions an exception | no difference |
| `Y11`, the repeats | The same mending for the log of the repeats; a finished repeat is neither lost nor flown again | easier, for the same reason |

As they will stand in the text ("crash rule 1" to "4" are the four parts of your rule 6; what stands between ⟦ and ⟧ needs your word):

{six}
"""


def LIKELIER_TEXT(s: str) -> str:
    return cut(s, LIKELIER[:45], LIKELIER[-60:])


def HARDER_TEXT(s: str) -> str:
    return cut(s, HARDER[:45], HARDER[-60:])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["make", "check"])
    ap.add_argument("--state", type=Path, required=True)
    ap.add_argument("--text", type=Path, required=True)
    ap.add_argument("--words", type=Path, required=True)
    ap.add_argument("--commits-to", default="HEAD", help="last commit of the list of commits (section 0, item 12). On the review branch and at the freeze: main before the first freeze patch, because the patches stand in the list as such")
    ap.add_argument("--again", action="store_true", help="write over the two files")
    a = ap.parse_args(argv)
    text, page = make(a.state.resolve(), a.commits_to)
    if a.what == "check":
        bad = [str(p) for p, want in ((a.text, text), (a.words, page)) if not p.is_file() or p.read_bytes().replace(b"\r\n", b"\n") != want.encode()]
        print("DIFFERENT: " + ", ".join(bad) if bad else "Both files are what the state gives.")
        return 1 if bad else 0
    if not a.again and (a.text.exists() or a.words.exists()):
        raise SystemExit("REFUSED: a file is there already (--again writes over it)")
    for p, want in ((a.text, text), (a.words, page)):
        p.write_bytes(want.encode())
    for n, x in open_places(text):
        print(f"{n}: {x[:160]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
