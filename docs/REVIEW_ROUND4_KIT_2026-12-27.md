# Second reading of the complete kit for G4 practice round 4

2026-12-27. Read: `a9b3f806` on `g4-round4-kit`, all 50 files against main `219a4479` (the gap programs of D64 only where the round uses them: read before, `f356a056`). UNSCORED, no simulation, no planner, MuJoCo blocked. Labels: `FACT`, `INFERENCE`, `PROPOSAL`.
**The branch moved while I read** (`982e0d4a`, 14:20: gaps on arm A's way back, unreachable targets, notes for the freeze). I read that difference, but did not test it. No point below is settled by it.
Tested in a clone of my own: the author's tests (`test_g4_round4.py`, 29 passed; `test_kit.py`, 28 passed) and four small programs of mine in `docs/review_round4_kit_2026-12-27/` (they run from the top of a clone; `test_start_cases.py` belongs beside `test_kit.py`).

## Answers

| Question | Word |
|---|---|
| 1. Robot program | **AGREED** |
| 2. Judges | **AGREED WITH POINTS** |
| 3. Rules | **NOT AGREED** until points 1 to 3 below are settled |
| 4. Kit | **AGREED WITH POINTS**; one error turns a perfect round into FAIL |
| 5. Claim and user's page | **AGREED WITH POINTS**; one sentence is not true |

**The page should not go to the user yet.** The corrections are small: about an hour or two of writing and programming, no machine time.

## Must be changed before the user sees it

1. **"It has not stopped a tour with today's grip" is not true** (`FOR_THE_USER_ROUND4.md:24`). `FACT`: D10's s28147 is a one-layer tour, and it was stopped at handoff 13 by exactly such a false alarm, under the older check. `CLAIM_ROUND4.md:23` says the same ("no false alarm had happened"), in the text meant for the pre-registration. "8 of 226" mixes the two checks: 18 of the 226 releases are D10's, flown under the older check, which had no second look. With today's check I count **7 of 208**. The eighth is probably s28147's own release, worked out again (`INFERENCE`). Say: "The older check once stopped a one-layer tour by mistake. Today's has not, but in 7 of 208 releases only the second or third look was good enough."
2. **A round with a failed tour can end as "incomplete".** `DESIGN_ROUND4.md`, sections 3 and 6: incomplete means "no partial result". `reading.py` and `post_pr3_lib.py` (l. 217) ask first whether all tours were flown. If tour 4 fails and the run then breaks off for good, the word is INCOMPLETE, not FAIL (`FACT` from the program text, not tried). Whoever starts the round can bring this about by not starting again, and the screen does show a stopped tour (`run.py:1128` prints `safe_stop=`), against the run card ("name of the tour, time"). **Rule needed: one finished tour that failed makes the round FAIL, whether or not the rest was flown; and stopping by choice is not an "incomplete".**
3. **The other project on the same computer is not mentioned.** P-201 (3) allows one MuJoCo job at a time; the exception P-218 was for round 3 **only**. Round 3's crash came from there (P-224). Neither the rules nor the claim page's list of changed rows says whether round 4 may run beside it. The row is needed, and the user should be asked in plain words.
4. **The user's page leaves out what a break may cost.** It says "the same command goes on". It does not say: at most six starts; after that, or after two crashes in the same tour, the round is incomplete and the hours are lost. "No tour is repeated" also needs "a finished one": a tour that broke off is flown again.
5. **The user's page does not say how weak the evidence for aiming is.** Only "is meant to make the twist smaller". One sentence is missing: in ten tests the twist was smaller, but by how much is very uncertain; in three of the ten it was larger, and no turn came from above the limit to below it. Also missing: **what a pass shows** (section 2 of the rules has it: failures of up to 26 % per tour would still fit).
6. **"These are the odds of the twist only"** is not right for the first row. The 8 in 10 already holds my allowance for quarter turns and for false alarms (5 % in 20 tours). The second row is the twist of half turns only; the third is the product.
7. **Words.** "Half turn", "too large", "release" and "today's numbers" are not explained. Enough: "a half turn turns a side by 180 degrees; the whole cube may slip round by at most 2 degrees in the hand".
8. **"The last rehearsal before the scored test"**: five tours with faults (D-3) and the drop tests (D45) come after it.

## Before proof run A

9. **A perfect round is read as FAIL if the first start never reaches the runner** (`FACT`, tried twice with made-up records, ten of ten tours good, `after_round.sh` ends with 1, `READING: FAIL failing: none`).
   - Case a: too little memory, the launcher waits 6 hours and gives up. Case b: window closed or computer restarted while it waits. In both, the next start is number 2.
   - Cause 1: `run_pilot.sh:42` writes `HEAD_at_launch.txt` only at start **1**. Then the file is missing for the whole round, and the check "same commit as at the first start" (l. 21) is skipped; the runner still compares the frozen files. Better: write it whenever it is missing.
   - Cause 2: `round2.py` looks for `start<k>.log` with the **runner's** count, but the launcher numbers the files with **its own**. After any start without a runner the two differ. A start refused by the runner (exit 2) shifts them too (read, not tried). Better: find the log by its line "start k:".
   - The kit's own test of a closed window stops at "all tours flown" and does not go on to the reading.
10. **The judges have never seen a record that the new program wrote.** All tests use round 3's records with the new entries written in. If a name or a number format differs, ten good tours fail after 23 hours. **Let both judges read proof run A's record.** Expected and nothing else: 5.2 and 5.4 (t16), and "8 thresholds" at release 1, where the check was told something false.
11. **Proof run A does not look at three values** (`FACT`, tried on step 3's real record): a wrong checksum of the numbers, `A7d_fingers = False`, and a wrong old-rule answer at a later release all come out as EQUAL. Point 10 closes all three.
    **It also flies no turn at the side +x** (`FACT`): 887114 is the only one of the ten step 3 tours with all six turns at the sides ±y. In the earlier flights 39 of 104 half turns were at +x. That branch of the program has its own lines, but both go through the same step function (l. 926 and 978), so I see little risk (`INFERENCE`). The page should name this gap, or a tour with both sides (887105, 442 simulated seconds) should be flown as well or instead.
12. **A break by memory needs no link to our program:** any "Out of memory" line since the start counts, also about somebody else's process. A crash of our own at such a time would be called "from outside". Compare the killed process number with the worker's, or say it openly in section 4. The six starts limit the harm.

## Later

13. **The exception for old rounds hangs on the record's own name.** A round 3 flight that calls itself "PR3" (or "D10", or has no name) passes both per-record judges in a PR4 list, without either switch. The full runs of both judges catch it, because they compare the name with the list (`integrity.py:380`, `verify_g4.py:1465`). Better: use the list's name in the exception itself.
14. **No judge can see whether the hand was really turned.** Round 3 records with the new entries written in pass both judges, ten of ten. Proof run A and the frozen program carry this. The new log would allow a check: report the forecast's miss for every aimed turn (`turn_reading.py` does), and look at it as a whole.
15. A release accepted only after 0.6 s passes `criteria.py`, not `verify_g4.py`. The robot cannot write such a record, and the difference of the two judges would show it. The same holds for a missing entry in the list of releases.
16. `measure_gaps.sh` asks neither for proof run A nor for committed plans, and `compile_plans.sh` accepts a `RESULT.json` that is not committed. The run card says the programs refuse. `run_pilot.sh` does refuse in both cases, so nothing can slip through, only time is lost.
17. "Below the planner's limit" (between 5 mm and the planner's own limit) and B's open fingertip at 2.2 mm beside the cube are not named in `gaps.json`. The rule text says "a gap below 5 mm: the work stops" without this exception.

## 1. Robot program

- **Exactly the two changes and the log** (`FACT`): 21 lines more in `seq_tour.py`, none changed or taken out. With the switches off the program tree is round 3's. The log has no switch; proof run A shows that it changes nothing, because step 3 flew without it.
- **The log cannot reach a decision:** it reads poses, the commanded roll and the grip command, writes only into its own notes, draws no random number and makes the same steps. Only an error inside it could end a tour; proof run A goes through it six times, on sides ±y.
- **The aiming is step 3's calculation:** the fixed numbers are equal (the file differs only in its heading), the turn of the hand has the same formula in the same order, it is applied at the same place, and three separate reckonings agree on all stored plans.
- **Way 4** acts only on "no load" with fingers at 54.68 to 56.18 mm, and the stop after 0.6 s stays.

## 2. Judges

- D10, PR2 and PR3 keep every verdict and every reason (26 records, both judges; the author's test, run by me).
- 24 altered records of my own, each in two tours. Refused by both: a wait that did not happen, a load never seen, fingers closed, a width not written, 1.2 s instead of 0.6, a turned sign, a twist of 2.01 with "ok" beside it, and others. Passed by both: points 13 and 14, and changed words without effect (text of `jam_stop`, reason of a turn without an angle, the new log missing).

## 3. Start rule

| Case | What happens | Right? |
|---|---|---|
| killed for memory | from outside; goes on | yes, with point 12 |
| power cut, restart | from outside; goes on | yes; before the runner began: point 9 |
| window closed | from outside; goes on | the same |
| crash in the program | from inside; the second one in the same tour ends the round | yes |
| same tour broken off from outside, again and again | allowed until six starts | yes, the numbers repeat bit for bit |
| killed later, in start 2 (tried to the end) | PASS | yes |

"Six starts" includes the planned stop, so **four** breaks are survived, not five. Section 4 should say so.

**Rows that change and are not on the claim page:** P-201 (3) with P-218 (point 3); P-188 (O-2), by which the user chooses how an incomplete run goes on. The new rule now does that for the first five breaks.

## 4. Kit

- Clone, commit, order and refusals work as written: `run_pilot.sh` and `compile_plans.sh` refuse without proof run A, `run_pilot.sh` without list, plan gate, gaps or second forecast (tried one by one). Linux can read the kernel's lines on this computer, the branch is on GitHub, 466 GB are free. `make_clone.sh` itself I only read.
- **Proof run A can find a wrong program:** it compares every number of the record and every value of two files of signals. On step 3's real record it says EQUAL where it should, and the inputs are in order. It writes only into the clone.
- **Dropping B and C is right.** B would show again what the comparison of the texts and run A show. C would show way 4 on real noise; the decision is the same few lines, and D-3 flies a real early release later. What stays unflown: a wait up to 0.6 s.

## 5. Kinder than the evidence

| Sentence | Why |
|---|---|
| "It has not stopped a tour with today's grip" / "no false alarm had happened" | not true, point 1 |
| "38 % less mean square against copies without the angle" (claim) | P-275 also gives 23 % against today's robot; both belong there |
| "two things were added after the third practice round" (pass sentence) | it should say that the third was called the last, and had passed |
| "No tour is repeated or taken out" | point 4 |

Both ways of reckoning the odds are there, with the right numbers. The long sentence about the angle is the same everywhere. The strongest objections are named openly.

## Not checked

No plan was compiled and no gap measured; the later gap program was read only. Not tried: `make_clone.sh`, the memory wait at full length, a real kill. That the seeds are unused was not searched again. No user answer is claimed.
