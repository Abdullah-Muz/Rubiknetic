# How the table of the usual slide gets its blind test: two ways (DRAFT, 2026-12-31)

**The user has chosen way 1 (2026-12-31, about 12:42 local).** Asked: "May I renew the slide table with the ten round 4 practice tours, freeze it before the scored G4 test, and later check it on the first ten scored tours?" Answer: "yes". The user was told before: the renewed table makes passing easier, the old one is tested on the same tours and reported but decides nothing, and a table that fails is not used. Written here before the assistant opened any slide of PR4 for this. The row for the decision log (section 7) follows on `main` once the 30 scored plans are finished, because nobody edits that folder until then. Where this page still says that nothing is chosen or asked, this paragraph holds.

`PROPOSAL`; DEVELOPMENT; UNSCORED. **This has a date: it must be chosen, written down and pushed before the first scored tour of G4 flies** (after the freeze and the planned-fault tours). After that no unseen tours are left, unless new ones are flown for G5 alone.
Second version, after the reader's second look (`REVIEW_V3_2026-12-31.md` sections 12 and 13, `21727063`): his seven points are section 3 B.
Short names: **BL** = `BLIND_TEST_SLIDE.md`, **SL** = `SLIP_ACROSS_CARRIES.md`, both D59 on `g5-d59-rev7`. For this page no slide was opened: the counts below come from the stored **plans** only.

## 1. What it is about

In every carry the cube slides 0.7 to 1.8 mm in arm A's gripper, for each kind of carry in the same way (SL sections 5 and 9). A table names the slide of each kind; the slip test takes it off (plan v3 §2.4, question 5). The table comes from 25 tours of rounds D10, PR2 and PR3, and it has never been tested on others.
BL fixed on 2026-12-24: the test is made on the first ten tours of G4's next regular run. That was round 4 (PR4). The robot program had changed by then (aiming, patient drop check), so BL asked for a choice before PR4's records were opened. **No such choice is known, and the records have been opened** (`PHASE_5_G5_V3_CHANGES.md` section 4). PR4 can no longer be the blind test. G4's scored run still can.

## 2. What the plans of round 4 say (`FACT`, hand directions in the ten stored plans; `carry_kinds.py`)

| Kind (approach and pad axis, before to after) | PR4: carries / tours | In the old table |
|---|---|---|
| +y +z to +x +y | 27 / 10 | 57 |
| +y -z to -z +y | 9 / 9 | 20 |
| +y +z to -z -y | 6 / 6 | 13 |
| +x +y to -z -y | 3 / 2 | 11 |
| +x -y to -z +y | 2 / 2 | 16 |
| all | 47 | 117, and 5 of two rare kinds that are not used |

- A kind needs 5 carries in 3 tours. **From PR4 alone two of the five kinds would be missing,** 5 of 47 carries (11 %). BL allows 5 % of unknown kinds. If the scored tours are mixed alike, such a table would probably fail for that reason alone.
- **10 of the 47 carries begin in a grasp that arm A received with an angle.** The hand then starts up to 1 degree beside the plan. So nobody can confirm from the text that aiming "cannot touch a carry".

## 3. The two ways

| | **Way 1: new table** | **Way 2: same table** |
|---|---|---|
| Table that decides | the old 25 tours **and** PR4 together, made by the same program and rules as before. **The old table is frozen too and tested on the same ten tours; its result is reported beside it and decides nothing** | the numbers of 2026-12-24, unchanged |
| What BL says | "made from the first ten tours of the next regular run, tested on the next ten"; if that run has only ten, the test waits for the run after it. **Different here:** the old tours stay in, because of the two missing kinds | allowed "only if a second reader confirms that the change cannot touch a carry". **That cannot be confirmed** (section 2), so this condition would have to be dropped openly, after the fact |
| Does it matter that PR4 was opened? | no: PR4 then makes the table and is not the test | no: PR4 is used only to try the tool, after the choice |
| Blind towards the scored run? | yes, if the table is frozen before the first scored tour | yes, already today |
| Passing | easier: the table knows the robot that aims | harder: the table knows only the old robot |
| Work before the first scored tour | about 2 to 3 hours of the assistant, a second reader, minutes of computing, no simulation | about 1 to 1.5 hours (the same repairs and the same trial), a second reader |

### A. The order of way 1

1. The row of section 7 is pushed on `main` with the user's words. **Before that no slide of PR4 is opened.**
2. The programs are repaired (section 6) and tried (B4). The old table gets the version of today's robot program; its numbers stay.
3. The old table is tested on PR4 and the result is published. B5 decides whether old tours and PR4 are joined.
4. The new table is made, read by somebody else, frozen. Tables, hashes and programs are pushed, and a second row on `main` names them (B2, B3). All this before the first scored tour.
5. After G4's run is finished and judged: the one look (B6).

Way 2 is the same without step 3's joining and without a new table; its row says that BL's condition is dropped, and why.

### B. What must be written down and pushed before the first scored tour

The proof is not a date in a file: **the rows must lie in the history of the commit that the scored run names in its manifest.**

1. **The choice,** with the user's words and date, before any slide of PR4 is opened; and whether anybody had counted the kinds of carry in the scored plans by then (they are being made now, P-306; the lines "at least 40 carries" and "at most 5 % unknown kinds" are not blind for somebody who has counted).
2. **Two hashes of each table:** of the whole file, and of the numbers alone. The numbers alone = the field `kinds` as `json.dumps(kinds, sort_keys=True, separators=(",", ":"))`, SHA-256. Adding a program version may change the first, never the second. The old table today (`FACT`): file `25680295def27c98…`, numbers `1a6bfb3022701fe9a078af5fd51de6fcbc4b1c9710671716362c67531e3cc9d2`.
3. **The hashes of the programs that read the tours,** with their commit: `blind_slide_test.py`, `carry_slide_study.py`, `expected_slide.py`, and what they load: `slip_in_records.py`, `loop_monitor.py`, `slip_interface.py`, `carry_counts.py`, `g5_motion/schedule.py`, `g5_motion/phases.py`, `perception/slip.py`, and the noise file that `carry_slide_study.py` names.
4. **A trial of the tool before the flight on tours of today's robot:** the old table against PR4, with its result published; and a made-up slide of 0.6 mm, which has to give FAIL. That it refuses PR4 as a blind test does not show that it can read a record.
5. **The rule for joining:** if any single carry of a known kind in PR4 lies more than 0.5 mm or 0.5 degrees beside the old table, old tours and PR4 are not joined. Then the table is not used, unless a new choice is pushed before the first scored tour.
6. **The tours by number:** block G4-1, 33000 to 33009; fewer than 40 carries: 33010 to 33019, once. A replaced draw keeps its number. Tours that stop count up to the stop; a lost cube is a FAIL. The planned-fault tours (G4-2 to G4-6), the D-3 tours and the repeats of 33000 and 33001 do not count.
   **The test is made and reported whatever G4's result is.** A tour without the needed fields (void start, crash of the program) is named and is **not** filled up by the next number; fewer than ten complete clean tours: INCOMPLETE, the table is not used.
7. **After the test:** S5, S7, S8a and S8b use exactly the tested numbers (second hash). Scored tours are never put into the table. If the tool must be repaired after the first scored tour has flown, the test counts as not blind and the table is not used.

**Which table decides stands in the row.** A change of that afterwards is not allowed, whatever the other table shows.
Lines as in BL: every carry of a known kind at most 0.5 mm and 0.5 degrees beside its place, at most 5 % of unknown kinds, no cube lost. One look. The result is given apart for the carries that follow an aimed receive (10 of 47 in PR4). Nothing of G4 changes: no program, no rule, no verdict.

**If nothing is chosen in time,** or if G4's run stops early: the table is not used. Slip is then compared only between looks at the same pose of the hand, already built in D59, and the claim says that slip while the cube is turned over was not tested (v3 §2.4). Or ten tours are flown for this alone, about 20 machine hours (`INFERENCE`, 1.8 to 2.1 hours each in PR4).

## 4. Recommendation: way 1

It follows BL's own rule as far as possible, the table then belongs to the robot that will fly S7 and S8b, and the open question of who has seen PR4 no longer matters.

**Strongest objection:** the table is made anew after the first chance was lost, with a mixture (old tours plus PR4) that nobody had planned, chosen after the counts of section 2 were known. It makes passing easier. Way 2 tests numbers that were fixed a week ago, before any tour of the new robot existed; if it passed, that would say more. **Answer:** the old table flies along and its result is reported beside it. If the old one fails and the new one passes, every report says so.
**What speaks against that:** way 2 needs a rule dropped after the fact, and if it fails because of aiming, the only unseen tours are used up.

## 5. What a pass would not show

- That the slide does no harm; that cameras see it; that a real robot slides alike. Its cause is still unknown.
- **The line of 0.5 mm is wide against the spread seen so far** (at most 0.31 mm). A pass shows that the usual slide is right to half a millimetre, not that aiming has no effect.

## 6. Two checks at the source (`FACT`, by reading `main` at `40235ea2` and D59 at `dedadccf`; nothing was run)

**Has a scored G4 record every field that `blind_slide_test.py` needs? Yes for a tour that flew, also for one that stopped. Not for a void start or a crash.**

| The tool reads | In a scored record |
|---|---|
| folder `results/G4-1`, `MANIFEST.json` above it, files `s*.json` | yes: `record_path` = `<exp>/<tid>.json`; clean block G4-1, names `s33000` to `s33019` |
| `hold`, `fault`, `ops`, `safe_stop` (`op`, `state`), `plan` | yes, written by `seq_tour.run` |
| `phase_end_core_pose` with `A`: `p_mm`, `R` | yes; written after the loop, so also after a safe stop |
| `trial_id`, `manifest_commit` | yes, `run.py` `metadata`; the commit is the manifest's, without "+smoke" |
| manifest: `commit`, `artifacts` (robot model, gripper calibration), `environment.mujoco` | yes |
| the plan's `ops` and `steps` | yes, in the compiled plan |

Holes found, to be repaired **before** the flight (no decision needed, but a program of D59; not done yet):
1. **Void start:** `seq_tour.run` returns before `phase_end_core_pose` exists; the tool would end with an error.
2. **Crash of the tour program:** `exception_record` has no `hold`; the tool would leave the tour out **and take the next number in its place.** That breaks "the first ten". B6 says what must happen instead.
3. **The plan is read from the path in the record** (for PR4 a folder of its own, `/mnt/c/dev/Rubiknetic_pr4_run`) **and its checksum is not compared** with `plan_sha256`. It should be.

**Would a log row between G4's freeze and the first scored tour disturb a G4 check? No, if it is committed; and there is a better place.**
- `docs/DECISION_LOG.md` is not in `FROZEN_PATHS` of `run.py`, nor in the lists of D-3's `frozen_check.py`. The launcher compares only frozen paths with the freeze commit, and the freeze commit only has to be in HEAD's history. A resume compares frozen paths too.
- The launcher refuses **any uncommitted change of a tracked file.** So the row must be committed before a start, never lie half written in the main folder, and nobody may commit there while a start is being checked.
- G4's own procedure writes a log row after the freeze commit (`FREEZE_PROCEDURE_R4.md`, step 14).
- **Now is the wrong moment:** while the 30 plans, their gaps and the list are being made, nobody may edit, merge or switch in the main folder (`RUN_CARD_PLANS_R4.md`, up to step 7).
- **Best place** (`INFERENCE`): after step 7 is committed and before step 9 begins. After the freeze, together with step 14, is allowed too. The latest moment is before the first start of the scored run, because its manifest names HEAD.
- **Seed search:** numbers such as 33000 in a `.md` file, the log included, are listed for reading by hand and never decide. In a JSON file on any local branch a name like `s33000` would make the search fail at the freeze. So the named tours stand in `.md` files only until the freeze.

## 7. The row for the decision log (DRAFT; claims no answer; everything in `<...>` is open)

```text
| P-NNN | **G5: which table of the usual slide is tested on G4's scored tours (DEVELOPMENT; UNSCORED; nothing of G4 changes)** (user, <date>: "<the user's words>", to the question in `experiments/D47_g5_perception/BLIND_TEST_SLIDE_CHOICE_DRAFT.md` section 8, <commit>). Choice: <way 1, a new table from the old 25 tours and PR4 / way 2, the old table / neither>. The table that decides: <new / old>; the other one is <tested on the same tours and reported, decides nothing / not tested>. Pinned: the points B1 to B7 of that page. Slides of PR4 opened before this row: <none / what, by whom>. Kinds of carry in the scored plans counted before this row: <no / by whom>. Written before the first scored tour; the tables, both hashes of each and the hashes of the programs follow in a second row, also before it. Without that second row the test is not made and the table is not used. | <status: open until the user has answered> |
```

Second row:

```text
| P-NNN | **G5: tables and programs of the blind test are frozen (DEVELOPMENT; UNSCORED)** New table: file <sha256>, numbers <sha256>; old table: file <sha256>, numbers `1a6bfb30…`. Programs: <list with git blobs>, commit <commit>. Trial: old table against PR4 <result>; made-up slide of 0.6 mm <FAIL>. Joining (B5): <joined / not joined>. Read by <who>. | RECORDED <date> |
```

## 8. Question for the user (draft, not asked)

> **When the arm turns the cube over, the cube slides a little, always alike. We have a table of how much. May I renew this table with the ten tours of the last practice round, before the final test of G4 flies, and then check it on the first ten tours of that final test?**
> - It changes nothing in G4's test and costs no computing time worth naming. We look only after G4's result is fixed.
> - **I recommend yes.** The robot has changed since the table was made.
> - **Strongest objection:** the other way, keeping the old table, would be the harder and more convincing test. With the renewed one, passing is easier. So I would check the old table on the same tours too and tell you both results; only the new one decides.
> - If it does not pass, the table is not used, and we say that slipping while the cube is turned over was not tested.
> - **It has a date:** once the first final tour flies, it is too late. Without an answer the table is not used either.
