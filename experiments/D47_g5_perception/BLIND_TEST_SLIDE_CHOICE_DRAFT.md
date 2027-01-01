# How the table of the usual slide gets its blind test: two ways (DRAFT, 2026-12-31)

**Nobody has chosen.** `PROPOSAL`; DEVELOPMENT; UNSCORED. **This has a date: it must be chosen, written down and pushed before the first scored tour of G4 flies** (after the freeze and the planned-fault tours). After that no unseen tours are left, unless new ones are flown for G5 alone.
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
| Table | the old 25 tours **and** PR4 together, made by the same program and rules as before | the numbers of 2026-12-24, unchanged |
| What BL says | "made from the first ten tours of the next regular run, tested on the next ten"; if that run has only ten, the test waits for the run after it. **Different here:** the old tours stay in, because of the two missing kinds | allowed "only if a second reader confirms that the change cannot touch a carry". **That cannot be confirmed** (section 2), so this condition would have to be dropped openly, after the fact |
| Does it matter that PR4 was opened? | no: PR4 then makes the table and is not the test | no: PR4 is not used at all |
| Blind towards the scored run? | yes, if the table is frozen before the first scored tour | yes, already today |
| Passing | easier: the table knows the robot that aims | harder: the table knows only the old robot |
| Work before the first scored tour | about 1 to 2 hours of the assistant, a second reader, minutes of computing, no simulation | about half an hour, a second reader |

### What way 1 needs, in this order

1. This choice in writing, pushed, with name and date, **before** any slide of PR4 is opened.
2. The rule for making the table, written before the look: the program and limits of D59 unchanged (5 carries in 3 tours; nothing of 2 mm or more). **If a kind in PR4 lies more than 0.5 mm or 0.5 degrees beside the old table, the two are not put together:** stop, say so, ask again.
3. The table is made, frozen by its SHA-256, read by somebody else, pushed. `blind_slide_test.py` gets the new hash and is tried on PR4's manifest, where it has to refuse (PR4 made the table).
4. Steps A to D below.

### What way 2 needs, in this order

1. This choice in writing, pushed; it says that BL's condition is dropped and why.
2. The versions of today's robot program are added to the table's list. Its numbers stay, its hash changes; both hashes are named. Read by somebody else.
3. Steps A to D below.

### Both ways, so that G4's scored run can serve

- **A.** Named before the flight: the first ten clean tours in the order of their numbers, seeds 33000 to 33009 (hold c1, no planned fault). Fewer than 40 carries: the next ten, 33010 to 33019, once. PR4 had 47 carries in ten tours. The ten planned-fault tours, the D-3 tours and the repeats of 33000 and 33001 (G4's check that a tour comes out the same twice) do not count.
- **B.** After G4's freeze, before the first scored tour: robot model, grip, carry time and the ten named programs plus the cube's model are compared with the table. If the freeze has changed one, the test would refuse; the version is then added openly, still before the flight.
- **C.** The scored records are opened for this only after G4's run is finished and judged. Nothing of G4 changes: no program, no rule, no verdict.
- **D.** The lines of BL stay: every carry of a known kind at most 0.5 mm and 0.5 degrees beside its place, at most 5 % of unknown kinds, no cube lost. One look. FAIL: the table is not used, nothing is adjusted and tested again on the same tours.

**If nothing is chosen in time,** or if G4's run stops early: the table is not used. Slip is then compared only between looks at the same pose of the hand, already built in D59, and the claim says that slip during a carry is not tested. Or ten tours are flown for this alone, about 20 machine hours (`INFERENCE`, 1.8 to 2.1 hours each in PR4).

## 4. Recommendation: way 1

It follows BL's own rule as far as possible, the table then belongs to the robot that will fly S7 and S8b, and the open question of who has seen PR4 no longer matters.

**Strongest objection:** the table is made anew after the first chance was lost, with a mixture (old tours plus PR4) that nobody had planned, chosen after the counts of section 2 were known. It makes passing easier. Way 2 tests numbers that were fixed a week ago, before any tour of the new robot existed; if it passed, that would say more.
**What speaks against that:** way 2 needs a rule dropped after the fact, and if it fails because of aiming, the only unseen tours are used up.

## 5. What a pass would not show

That the slide does no harm; that cameras see it; that a real robot slides alike. Its cause is still unknown.

## 6. Question for the user (draft, not asked)

> **When the arm turns the cube over, the cube slides a little, always alike. We have a table of how much. May I renew this table with the ten tours of the last practice round, before the final test of G4 flies, and then check it on the first ten tours of that final test?**
> - It changes nothing in G4's test and costs no computing time worth naming. We look only after G4's result is fixed.
> - **I recommend yes.** The robot has changed since the table was made.
> - **Strongest objection:** the other way, keeping the old table, would be the harder and more convincing test. With the renewed one, passing is easier.
> - **It has a date:** once the first final tour flies, it is too late. Without an answer the table is not used, and we claim less.
