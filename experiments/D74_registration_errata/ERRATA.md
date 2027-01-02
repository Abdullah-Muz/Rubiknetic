# Errata to the frozen G4 registration (`caa08d32`) and to the words shown to the user

2027-01-01, before the scored run. UNSCORED. **Nothing frozen was changed.** Every sentence that was checked, with its source: `TABLE.md`.

**In short.** No rule in the text is looser or stricter for a tour than what the two judges do: all limits of section 5 are the same in the text and in both programs (READ; four of them RAN). One rule about interruptions is stricter in the text than in the program (E1). Three margins are missing or named wrongly (E2 to E4).

**Does one of these need a new freeze? `PROPOSAL`: no.** No limit, criterion, seed, plan or program changes, and no program reads these sentences. E1 is met by following the text by hand. If the user wants the program itself to enforce E1, `verdict.py` changes, and that is a new freeze (no new practice round: P-210 (2) allows scoring changes). Every report of the result should name this page. The decision is the user's.

## A. Touches a rule or how the verdict is reached

**E1. Ctrl-C, a closed window, a kill by hand** (§7.3; WORDS part 8, point 1). The text says they are "never 'outside'", and a second one ends the run. The user approved these words (P-303 (1)). `verdict.py` accepts the written word "outside" for them: two such ends still gave PASS (`FACT`, tried on a made-up run). §7.3 also contradicts itself: "Can be either" lists Ctrl-C.
*Right:* "These three are always written down as 'not shown'. The program does not check this; whoever writes the line must, and the second reader of the causes looks at it."
*To do before the first scored start:* put this sentence into the run instructions.

**E2. When a NOT PASSED is final** (§5.6, "One exception"). There are two exceptions. The second: the first judge says PASS and the second judge says NOT PASSED or INVALID, or differs. The program then gives a final NOT PASSED without waiting for the re-runs. If a re-run comes out different afterwards, the next verdict reads INVALID, also final.
*Right:* "Two exceptions: rule 6 of P-300, and a disagreement of the judges. Make the re-runs before the first verdict (§7.3 asks for that for lost tours already); then there is one word only."

**E3. Three smaller sentences on the two judges** (§5.6; WORDS part 8, rule 4). None can lead to a PASS.
- "If it gives no result, there is no verdict yet" holds only before a PASS. A NOT PASSED of the first judge is final without the second.
- "... or differs on one single tour, the run is NOT PASSED": not while a tour lacks its record (then INCOMPLETE), and not over INVALID.
- "Two runs after the stop with ... different statuses ... INVALID pending review": no program compares the files in `verdict_runs/`. It has to be done by hand.

## B. Changes the picture

**E4. The thinnest margin is the drift, not the twist** (§12 item 7; §0 item 19; §6, "How likely"; WORDS "Thin margin" and "The chance"). Drift of the other layers: 0.974 of 1.0 degrees (PR4, s28173, t14), 97 % of the limit. Twist: 1.776 of 2.0, 89 %. Found in D73, recorded in P-314. The chances in §6 count the twist only.
*Right:* "The thinnest judged margin in PR4 is the drift, 0.974° of 1.0°; then the twist, 1.776° of 2.0°. That at least one turn of the 20 clean tours goes above one of the two limits: about 1 in 3 (4 to 68 % fits the records; D73)." **Added on the same evening:** a second reader's reckoning has 38 %, and 43 % with the turns of the planned-fault tours (11 to 71 % fits). What is said now: about 4 in 10.

**E5. The planned early release (TF5): a decision to stop came 0.175 s after the last contact, limit 0.2 s** (§12 item 7, §4 "Detection margins measured so far"; not in WORDS). Both places name +0.04 s (28143). D45, flown before the freeze, has +0.175 s: trial A06, one-layer grip, stopped by the watch. §0 item 17 says only "none ... too late". The same five one-layer trials hold one without a last contact (A11, P-295). Two scored tours are of this kind and both must pass.
*Right:* "TF5: +0.175 s of +0.2 s (D45, A06), 88 % of the limit. How often a stop comes too late was not reckoned."
`INFERENCE`: five trials that were set up on purpose give no rate. **The user has not been told this number.** Worked out on the same day in `experiments/D75_early_release_margin/README.md`: why it took 0.175 s, and what can be said about the chance. **Two things to add:** the text says rightly "the stopping decision" (§5.5), but nowhere that the program acts on it only when the release is over (A06: 2.04 s after the parting); and the danger exists only if arm A holds the cube from above.

**E6. The place of the cube at the start is not among the limits** (§12). It is judged (§5.1, 3 mm): 2.19 mm in PR4. **Corrected on the same day:** this point first said "2.85 mm in the worst of 181 starts, about 5 % in 20 tours" (from D73), and the user was told so. Those starts include 23 with twice the range of the scored run. With the registered range (1 mm per axis) the worst was 2.57 mm of 148, and no start above 3.0 mm is to be expected (`experiments/D73_drift_margin/start_correction.py`). The point weighs little.

**E7. The robot of the scored run has flown one more tour than "PR4 only"** (§12 item 15). Proof run A was flown with the same program: tour 887114, which fails (2.12 degrees). §12 item 19 says so; item 15 does not.

**E8. Small loads that the drop check called "ok"** (§8 and §12 item 7 name old, larger margins: 0.216 N). In the rounds the smallest was 0.117 N (PR2), 0.144 (PR3) and 0.127 (PR4); the limit is 0.11 N. Today a load below it is looked at again for up to 0.6 s while arm B's fingers stand at a cube's width.

## C. Wording or a number beside the point

| | Place | Text | Right |
|---|---|---|---|
| E9 | §12 item 10 | at most 3.328 mm over one holding stretch (PR3) | 3.365 mm (PR2). PR2's report had broken off in this section and read 0 carries; its verdict section has the value. Not judged |
| E10 | §5.4 | all other recorded segments 0.98 to 1.43 mm | true of the records of 2026-12-10 only; since then up to 3.37 mm |
| E11 | §12 item 34 | first half turns with a twist of 0.02 and 0.39 degrees | the judged twist was 0.14 (s28149) and 0.43 (s28168); the text gives only the part across the hand's approach axis |
| E12 | §12 item 22 | 19 of 179 carries in 12 of 36 tours | that counts plans; flown were 18 of 170 carries, in 11 tours |
| E13 | §6 | 1.8 to 2.1 hours per tour, 50 to 55 h | computing time. By the clock PR4 took 2.4 hours per tour, 23.7 h instead of 19.7 for the ten; the laptop slept at least twice (P-287), which probably explains it (`INFERENCE`) |
| E16 | §6 | the planned-fault tours take about 4 h | about 6 hours, up to 10; the user was asked so (P-315). Found by the second reader |
| E14 | §5.1 | "the start contacts ... pass" | both judges also ask for at most 0.5 mm of cubies pressed into each other at the start |
| E15 | §0, §5.1, §7, §11, §12 item 16 | line numbers in `seq_tour.py` and `fresh_run.py` | they point to older versions; what is said of the programs is right |

Beside the registration: row P-207 says "no report section errors" for PR2. Its section on carries had ten (E9). The verdict of PR2 does not rest on it. The log was not touched.

## Limits of this check

Not worked out again: the 30 scored plans (counted before, not opened here), the values of D40, D41, D44 and D46, old test counts, the seed search, one number without a source (1.7 mm, §3.3; the 0.95 mm beside it stands in D64's README). One reader, an AI assistant that had worked on D73 before; **a second reader (an AI assistant, too) has since checked E1 to E5, E7 and E8 and ten sentences marked as fitting** (`../D75_early_release_margin/REVIEW_2027-01-01.md`): all seven right, eight of the ten right, two not checked; E16 comes from that reading.
