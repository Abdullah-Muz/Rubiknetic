# Reading of the repaired blind-test tool (2026-12-31)

Read: branch `g5-slide-blind-test`, `ee1634e5`: `experiments/D59_g5_closed_loop/blind_slide_test.py` (**tool**), `test_blind_slide_tours.py` (**tests**), `BLIND_TEST_SLIDE.md` (**BL**); beside it `carry_slide_study.py`, `expected_slide.py`, `slip_in_records.py`, and on `main` `run.py`, `seq_tour.py`, `scored_list.py`, `selfcheck.py`. By reading only. No record and no slide of PR4 was opened; of PR4 I read only the manifest's names of robot files, commit, mode and MuJoCo version.

## Verdict

**The three repairs are real:** tours come from the manifest, none takes the place of another, a void start or a crash is named, and none of these can give PASS. A good scored set is **not** refused by its fields (section 2).
**Not ready to be pinned yet.** One gap lets a PASS come from **another run** (F1). Three let a failure or a lost carry go unseen (F2 to F4). All are small changes. They have to be made before the program's hash goes into the log row, because a repair after the first scored tour costs the blindness.

## 1. Findings

**F1 (high). Nothing ties the tool to the named run.** Tool lines 61-63, 97, 157-162.
- The ten tours are "the first ten of the block in the manifest that lies there". The numbers 33000 to 33009, the block G4-1 and `mode: scored` stand nowhere in the program.
- Any run with ten clean c1 tours will do. The only protection is that its tours did not make the table (lines 98-100) and that its program versions are listed.
- **Way 2 of the choice page is hit directly:** the old table with today's versions added does not name PR4's records. The tool would then take PR4 (its manifest says `smoke`) and could say PASS for tours that have been opened. A pilot or development run flown later would do as well.
- `PROPOSAL`: constants beside `TOURS`: mode `scored`, block `G4-1`, seeds 33000 to 33019 in this order. Compare them with the manifest before any record is opened; otherwise NOT A BLIND TEST. Print the run's commit and the hash of its manifest in the result.

**F2 (medium). A failure already seen can be lost.** Two ways:
- **REFUSED** (line 86, 172, 176-177): the error leaves the loop, and everything read so far is thrown away. If s33003 is 0.6 mm off and the plan of s33006 has another checksum, the output says only REFUSED, exit code 2, and nothing of s33003. After a "repair" the run is read a second time, and nobody knows that a FAIL had been seen.
- **A lost cube** (lines 119-125): `stopped_carry` is asked only **after** `carries_of`. If the poses of that tour cannot be read, it is "not usable" and the test INCOMPLETE, although the record itself says that the carry was stopped with the cube's state UNKNOWN. By BL line 10 that is FAIL, "whatever else holds".
- `PROPOSAL`: check **all** plan checksums of the ten before the first carry is read, so that REFUSED can only come when nothing has been seen. Ask `stopped_carry` before `carries_of`, and keep its row even if the poses fail.

**F3 (medium). A carry that is missing in a record disappears silently.** `carry_slide_study.looks` skips every phase that has no pose (`if p.name not in there: continue`). For a tour that stopped this is right. For a tour that ran to its end it means that a carry was not judged, and with 40 others the result is still PASS.
- It can be checked: round 3's plans hold 51 carries (`pilot_r3/plan_check.json`), and the study found 51 (SL section 9). So in complete tours found and planned agree.
- `PROPOSAL`: for a tour without `safe_stop`, carries found = `rec["ops"].count("carry")`; otherwise not usable. For a stopped one, say both numbers. Print them for every tour.

**F4 (medium). A value that is no number passes.** Line 151 asks `a > MOST_MM or b > MOST_DEG`. For NaN both are false, so the carry counts as "at its place". `json.loads` accepts NaN, and a position can be NaN while the direction, from which the kind is found, is whole.
- `PROPOSAL`: `not (a <= MOST_MM and b <= MOST_DEG)`. d5 is written this way for the same reason (`step22_d5.py`, "a value that is no number refuses").

**F5 (low to medium). The checksum does not show which plan was flown.** Lines 80-87. `plan_sha256` in the record is copied from the manifest by `run.py` (`metadata`), which works it out at the start of the run. So record and manifest always agree; the comparison with git is the real one, and it is good. That the tour read the same bytes hours later is shown only by the clean frozen paths at each start.
- The record holds something better: `ops` and `plan_meta`, written by the tour from the plan it had really loaded. `PROPOSAL`: compare both with the plan from git (`ops` as `seq_tour.py` writes them: the name, for turns with `:move`).

**F6 (low). Records are not compared with the run's ledger.** `LEDGER.txt` holds the SHA-256 of every record. G4's resume and its judges compare it; this tool does not. A record changed afterwards would be judged. One comparison is enough.

**F7 (low). An unexpected error looks like FAIL.** Lines 121 and 176 catch four kinds and `Refused`. Any other error (`AttributeError`, a failed `git`, a missing manifest) ends Python with exit code 1, and 1 means FAIL here. Give FAIL another code, or catch everything in `main` and end with 2 and the word ERROR.

**F8 (low). INCOMPLETE has no consequence in BL.** For fewer than 40 carries the next ten follow. For an unusable tour nothing is said. Needed: "INCOMPLETE for a missing or unusable tour: the table is not used; no second run of the test on this run". BL line 15 still describes the old behaviour (hold and fault "from each record", tours "listed with the reason").

## 2. Can a good set be refused by mistake?

Compared with what `run.py` and `seq_tour.py` on `main` write:

| Field | In a scored record or manifest | Tool | |
|---|---|---|---|
| `trials`: `exp`, `tid`, `seed`, `hold`, `fault`, `plan`, `plan_sha256` | written by `manifest_trial` | lines 63, 82-84, 106 | fits |
| clean tours | block G4-1, 33000 to 33019, all c1, `fault` None; faults 33500 on in other blocks | line 63 | fits. A replaced draw keeps its number |
| `manifest_commit` | the run's commit, full, without "+smoke" | line 53 | fits; `split("+")` does no harm |
| `hold`, `fault` | "c1"; None for a clean tour | lines 51-52 | fits |
| `void`, `void_start` | `void` False in good tours; `void_start` only for a void one | line 72 | fits |
| `harness_exception` | only in a crash record, which has no `hold` | line 70 | fits |
| `ops`, `phase_end_core_pose`, `safe_stop` with `op` and `state` | as the tool expects; `ops` holds "carry" | lines 75-76, 138-139 | fits |
| robot files in `artifacts`, `environment.mujoco` | names relative to the repository (seen in PR3's and PR4's manifests) | lines 43-46 | fits |
| re-runs of 33000 and 33001 | in `selfcheck_runs`, beside the results folder | not read any more | fits; also no files are searched now |

Two conditions remain. **(a)** `third_party_cad` must be a real folder in the checkout of the scored run. If it is a link to another place, `run.py` writes full paths, the tool finds no robot model and says NOT A BLIND TEST. Rounds 3 and 4 were in order. **(b)** The table must name the program versions of the freeze (step B of the choice page), or a good set is refused, on purpose.
A tour that G4 itself fails still counts here, and that is right.

## 3. The order

- FAIL before INCOMPLETE: **right** for a carry beside its place and for a lost cube, also when another tour is missing (lines 126-132, tested).
- **Not right** with REFUSED, and with a lost cube whose poses cannot be read (F2).
- Too many unknown kinds with nine usable tours give INCOMPLETE, not FAIL (line 152). Both keep the table out of use, and the share is printed. Acceptable.
- The next ten are opened only if the first ten are all usable, without a FAIL, and hold fewer than 40 carries: right.
- NOT A BLIND TEST comes before any record is opened: right.

## 4. Do the tests test it?

**They would all fail with the old program, but nearly all for a trivial reason:** the fixture replaces `B.carries_of` (tests line 42) and calls `B.look`, and neither existed before. So "red before, green now" is no evidence here. By reading, they do test the new behaviour: numbers, no replacement, void start, crash record in the shape that `run.py` writes, checksum in three places, and the way from the command line.

What they do not test:

| Gap | Where |
|---|---|
| Everything of F1 to F4 | no case with another run, REFUSED after a FAIL, a stopped carry with unreadable poses, NaN, or a missing carry in a finished tour |
| "A tour that stopped counts **up to its stop**" | tests lines 121-123: the stand-in returns all carries anyway. Only "a stopped tour is usable" is shown |
| The real reader | line 196 accepts any number from 1 to the planned one; it would not notice F3. For a complete plan it can ask for equality |
| Manifest and versions | line 168 replaces `settings_of_run` by nothing, so the comparison of robot and programs is not part of the command-line test |
| `test_V6` in `test_review_revision9.py` | only looks for three words in the program's text; it passes with old and new |

One real record of an **old** round (PR3) through `carries_of`, with the count compared to the plan, would show more than all the stand-ins, and it opens nothing new.

## 5. Not checked

Nothing was run, the new tests included. I did not check that they pass. The fields were compared in the text of the programs, not in a scored record, because none exists. `expected_slide.problems` for the versions of the coming freeze was not worked through. G4's freeze patches (`Y9`, `Y11`, `E1R4`) were not read for changes of the record's fields; `run.py` changes with them, so section 2 should be looked at once more after the freeze. Way 1 or way 2 is not judged here again.

---

# Last look, same day, at `fabf0c1d`

By reading only; nothing of PR4 opened. Line numbers are those of `blind_slide_test.py` at `fabf0c1d`.

## 6. May its hash go into the log row as it stands?

**No, for one plain reason: the file has to change once more anyway.** Line 32 holds the hash of the **old table file**. That table does not list today's `seq_tour.py` (`65a46f0d` on `main`), so the tool would answer NOT A BLIND TEST on G4's scored run (line 207). Way 1 makes a new table, way 2 adds a version: in both the table's hash changes, then line 32, then the hash of the tool. A row written today would name a tool that can never give a result.
The order: choice, table, line 32, tests, **then** the hashes into the row. The two small points of section 7 fit into the same change. The other programs of the table that I compared (compiler, handoff, arms, trials, layout, signals) are the listed ones.

**With that change: yes.** F1 to F8 are repaired. I found no way to a PASS with other, fewer, missing or changed tours, and no FAIL that disappears without the word ERROR or REFUSED.

## 7. What is left

| | Line | Weight | What |
|---|---|---|---|
| L1 | 32 | **must** | see section 6 |
| L2 | 163 | low, do it now | Five kinds of error are caught. Any other one in tour 8 ends in ERROR (line 226), and what was seen in tours 1 to 7 is not printed, a FAIL included. The programs that are read raise no other kind on purpose, so this is unlikely, and by BL the table is then not used if the tool is changed. `except Exception` costs one word |
| L3 | 187-192 | low, do it now | The repair of F4 looks only at known kinds. If the **direction** of the cube is no number, the kind comes out as an unknown one, and up to 5 % unknown kinds may pass: 2 of 47 carries. Put every carry with a value that is no number beside the line, whatever its kind |
| L4 | 205 | low | The result names run, manifest and table, but not the tool. Whoever runs it has to write down the commit and compare the hashes of the row by hand. That the row lies in the history of the run's commit is not checked either: one `git merge-base --is-ancestor`, by hand, named in the report |

## 8. The new parts

- **Exit codes** (227-229): right. 1 means nothing any more; wrong arguments give 2.
- **Carries of a stopped tour** (126-131): right. A stop at operation n asks for every carry before n and allows the one at n. The case in which the stopped carry hides a missing earlier one does no harm: with the state UNKNOWN it is a FAIL, and with KNOWN the arm had not moved, so there is no pose that could be counted. A record without `op` in its stop is "not usable".
- **REFUSED in the second ten** (144-147): right. The second ten are opened only without a FAIL and without an unusable tour, so nothing worse than "too few carries" can stand in `seen_before`, and it is printed.
- **The order** (145, 156, 165): all evidence before the first pose; a lost cube is asked first and stays a FAIL also when the tour is not usable.
- **Ledger** (196-198): fits what `run.py` writes. A last line cut by a power failure would give ERROR; G4's patch `Y9` cuts such a line off, so the scored run should not have one.
- **Tests:** they now cover F1 to F6 and F7, one real excerpt of round 3 through the real reader (6 of 6 carries, one taken away, one shifted by 0.6 mm), and the robot and program versions. Not covered: L2 and L3.

## 9. Not checked

Nothing was run. The excerpt of round 3 was not compared with the full record. The other programs that belong in the row (`carry_slide_study.py`, `expected_slide.py`, `slip_in_records.py`, `loop_monitor.py`, the schedule, `slip.py`) are pinned by nobody yet; the tool does not check them itself. The fields of `run.py` have to be looked at once more after G4's freeze, as BL now says.
