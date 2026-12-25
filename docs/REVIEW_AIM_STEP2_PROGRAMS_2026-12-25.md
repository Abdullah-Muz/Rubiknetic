# Second reader: programs for aiming, step 2 (`863fabda`, checksum `a490d07b115e0cfb`)

2026-12-25. DEVELOPMENT; UNSCORED; P-246. Judged from the code and own tries. No simulation, no real replay, no `SEALED_*` file opened, no twist value seen or printed. Own tests: `docs/review_aim_step2_2026-12-25/test_review_aim_step2.py`, made-up data only. `FACT` unless marked.

## READY to start

**Checksum read and confirmed by the program itself: `a490d07b115e0cfb`.** No finding that would lose or spoil the run or the reading. Five small points stand in section 7; none needs a change of the code. **Before the start fix in writing what section 6 says.**

| Tests | Result |
|---|---|
| mine | **93 passed, 1 skipped** (the question to git about step 1's table; asked by hand instead: the same) |
| author's `test_d62_aim.py` | 42 passed |
| author's `test_d62_aim_launch.py` | 36 passed |
| dry run in the real folder | READY, exit 0; nothing in the folder changed. 503 program files, 51 inputs and the records as in round 3; tour program loaded without a step |
| other starts: `trial`, `step1`, an unknown step, `P-243` | all refused, exit 2 |

## 1. The same test as the page

- **The nine half turns** and their order are those of the page and of P-246. With step 1 they are the 13.
- **All nine angles worked out anew** (own program, other way of reckoning, from plans and fixed numbers): equal to 0.0001 degrees, as are the four of step 1. Receive, move and side fit too. None is above 1.0 degree.
- **The fixed numbers** are read from step 1's table; its SHA-256 stands in the new table and is right. `aim_table.json`, its checksum, its program, `aim_hand.py`, `seq_tour_aim.py` and the page are byte for byte those of step 1.
- **Sign, arm, moment:** arm A, in the last receive before the half turn, after `T1` and before `R1`. A hand turned by +h finds the cube turned by -h in its axes; the angle has the sign that brings the expected twist to zero.
- **Step 1's results** are read with step 1's table (the job's name decides).

## 2. `aim_replay.py` against step 1

**Nothing changes how a replay or branch flies.** New are: which table, its stored checksum, the check of the records against round 3's ledger, and the kernel's death signal, which only acts when the parent is dead.
Step 2 has no zero branch, as in step 1; before every branch the replay is compared with its record bit for bit. The zero branch belonged to the trial.

## 3. The reader

- **Words:** an own version of the rule gave the same word in 600 made-up results, each word at least 20 times. The limits 0.25 and 0.10 lie where the page puts them.
- **The slope's range is the page's function,** letter for letter, and it stood so in `e64d63f1`, before the first run. The seed (3) is its default there. The report adds the range over all possible draws; the word goes by the 300 draws. That is fixed, also if the two disagree.
- **Too favourable by a missing value? No.** "No number" put in each of the 13 places, four kinds each (52 cases): never the good word. No change of the start at all: not the good word.
- **It refuses** while any of the six jobs lacks its mark, and gives no report if a mark is there without its files.
- **s28169 t18:** no next handoff; only that line of the table rests on 12, everything that decides rests on 13. The paper's forecast exists for all 13, so the report cannot fail there at the very end.

## 4. The launcher

- Only `step2`, only P-246 with the user's own yes, only the read checksum.
- **Own 10 hours.** The plan's simulated seconds agree with the records. All four jobs fit even at 22 seconds each (9.4 h).
- **A killed launcher:** the author's test with real processes and a real SIGKILL passed; replay and branch are gone, the time is counted. A replay left behind is noticed and refused.
- **No job twice,** with one harmless exception: killed in the seconds between the end of a job and its mark, the job is flown again; the old files are put aside unread.

## 5. The branch to the end of the tour (s28169 t18)

Read through once more, and tried with what the tour really hands over (handoffs with numbers as names, `HOLD_end` as the last phase):
- the end is saved whole, read back and called complete; a safe stop on the way is saved as one;
- if the turn, its log, a place or a value is missing, it is **not** called complete (4 cases);
- in the plan t18 really is the last operation, right after the last receive.

**I see no fault.** What stays untried is the simulation itself: memory while a branch holds a whole tour (round 3 needed 0.7 GB for this tour, so `INFERENCE` about 1.5 GB for replay and branch together).
**If it fails there,** the first three jobs keep their marks. Only this job, about 2.7 hours, is flown again.

## 6. The author's open points and the coordinator's proposal

**I agree with the proposal:** hours used up before all nine are complete: **NOT DECIDED**, sealed files closed. After a hard stop: **STOP.** Reasons:
- a word from some of the turns would be a word from a choice, because they stand in order of cost, and two of the three largest twists are in the last job;
- version 1 of the page had the same word for it.

**Three additions, to be written down before the start** (the run card is not part of the checksum):
1. A hard stop goes first, also if the hours run out later.
2. The same word holds if the work is given up for another reason (three interruptions, a program error that is not repaired).
3. The program itself gives no word in these cases, only exit 2, 5 or 7. The main session writes it, without opening a file.

The other open points (t2 of s28171 flown again; "next handoff" in arm B's hand; 22 seconds reckoned) are right as they are.

## 7. Small points

1. **A sleeping laptop costs hours.** Hours are wall-clock time. Tried with a made-up jump of 10 hours: the job is ended and the step is over, "hours used up". On 2026-12-23 the laptop slept for ten hours. The energy settings now say "never" for sleep, with mains and battery; **the lid is not covered by that. Leave it open.**
2. **At most about 2.5 hours may be lost** before the last job, at step 1's speed; then its start is refused.
3. **Another program of this project** that loads MuJoCo or is called like a replay or render makes the next job refuse to start (exit 2). The same command goes on. Better start none.
4. The reader does not compare the table's checksum inside the sealed files with the table. The launcher's order makes a mix-up unlikely.
5. If the report says that s28171 t2 is **not** as in the trial, the simulation does not repeat itself. That does not change the word, but it must be named and looked into.

## Not checked

The simulation with an angle; real memory and time; the death signal inside a real replay; the geometry (`aim_geometry_step2`), only read; step 1's sealed files, only that they are there (by the launcher). `press_*` files only where step 2 uses them.
