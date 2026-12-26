# Reading of the rule, the text corrections and the hand-over row (D64)

2026-12-26. Read: branch `g4-plan-gap-check` at `f6f64606`, folder `experiments/D64_scored_plan_checks`; background `docs/REVIEW_D64_GAP_CHECK.md`, log rows P-239, P-261, P-265, P-266. Labels: `FACT`, `INFERENCE`, `PROPOSAL`.
MuJoCo was not loaded, `gap_check.py measure` and the author's tests were not run. The numbers come from the stored gap results, and the patches were tried on copies in a temporary folder.

## 1. Verdict

| Piece | Verdict |
|---|---|
| Rule (`RULE_PROPOSAL.md`) | **Change first.** The idea is right and opens no way to pick a tour. As written, it cannot be carried out, and it books a planner fault as "excluded" |
| Texts 6, 8, 9, 10a, 10b, 2, 4a, 12 | **As they stand** (6, 8, 9, 10a, 10b now; 2, 4a and 12 with the freeze). 8 and 9: see section 3 about line numbers |
| Texts 5, 7, 11a, 11b, 11c, 11d, 4b, 13 | **Small changes first** (section 3) |
| Text 1 | As it stands, once D64 is on `main` |
| Text 3 | **Drop it.** Its old text no longer exists after patch 01R |
| Hand-over row in `gap_measure.py` | **Right by reading.** Measure it before it is used |

## 2. The rule

### Does it allow choosing tours after the fact?

No, with one gap to close. What prevents it:
- The seed stays, the next draw is fixed, and the reason comes from a program.
- The 5 % limit allows one skipped draw in the whole list (1 of 31 is 3.2 %, 2 of 32 are 6.3 %; checked in `scored_list.py`, R8).

Replacing is better here than repairing the planner. A repair would change plans of the kind that PR3 flew (P-239: 9 plans, 4 of them of PR3).

**The gap (medium): sentence 2.** The paths below 5 mm go to the user "for information". It does not say what may follow. With the plans in view, that is an open door.

### Findings

1. **High: a replaced plan would not be measured (`FACT`).** `gap_check.py` leaves out every plan listed as "skipped draw" (`todo = ... if r["use"] != "skipped draw"`), and `plan_table.py` keeps no turns and no grip depth for it. As soon as a draw is listed as `path_touches`, the final gap result says nothing about it. The proposed check in `plan_provenance.py` ("the gap result must name it as touching") can then never succeed.
2. **High: the program that writes the list is missing from the table.** `fill_scored_trials.py` (branch `g4-freeze-r3`, patch SC1_01) decides which draw is used. Without a change it takes a touching plan as good, or its output has to be edited by hand.
3. **High: only one direction is checked.** The table asks for proof that a replaced plan touches. Nothing asks for proof that every plan **used** was measured and does not touch. That second check matters more.
4. **Medium: wrong category.** `excluded` means "outside the eligible set". A plan that the planner accepted and that touches is a planner fault. It bears directly on G4 item 2 ("Planner generates only feasible, collision-checked actions"). `scored_list.py` and `verdict.py` already have a category `separate`: it counts towards the 5 % and is reported under its own name.
5. **Medium: "could not be measured" is not "touches".** The rule treats them alike, but the evidence asked for is "named as touching", so an unmeasured path would fail the check. A path that our own tool cannot follow says nothing about the plan and must not remove a tour. It occurred in 0 of 3,974 paths.
6. **Medium: nothing pins the measuring programs.** If they may change after the scored plans are seen, the rule may change with them.
7. **Medium: no program shows the 5 mm.** A gap of 3 mm on a path without a planner limit is called "free" today.
8. **Small: B's open hand.** The exception must name the gap, not the whole path. The same path also has 10.7 mm to the stand, which would otherwise be hidden as well.

### Wording that I would accept (`PROPOSAL`)

> 1. **Touches** (gap of 0 or less at the grip depth of the trial, or on a path without a grip depth): the draw is not used; the next draw of the same seed takes its place. It is listed as `path_touches`, counted on its own (category `separate`) and towards the 5 % limit. Every G4 report says how often it happened and that the planner had accepted the plan.
> 2. **Not measured, or the program refuses:** no draw is replaced. The freeze waits until the path has been measured. If that needs a change of the measuring program, all plans are measured again.
> 3. **Below 5 mm, without contact:** the plan stays. The gaps are shown to the user, without the turns of the cube. The only choices are to go on with all plans or to stop the freeze. A single plan is never exchanged, and a stop is recorded with its reason. Exception: arm B's open fingertip beside the cube after a turn (2.2 mm in every plan), as long as it is not smaller than 2.2 mm.
> 4. **Below a limit of the planner, 5 mm or more:** the plan stays, and the path is reported.
> 5. **The two-layer grip** is measured and reported, but decides nothing.
> 6. The measuring programs are committed and their checksum is written into the log before the first scored plan is compiled.

### Changes in the programs

| File | Change |
|---|---|
| `scored_list.py` | reason `path_touches`, category **`separate`**; evidence: checksum of the plan and of the gap result |
| `fill_scored_trials.py` | reads the gap result; a touching plan gives `path_touches`; a plan without a result is a refusal |
| `plan_table.py`, `gap_check.py` | plans listed as `path_touches` are measured too, at the trial's grip depth; a section "below 5 mm at the grip depth of the trial" |
| `plan_provenance.py` | both directions: every replaced plan is named as touching, and **every used plan is in the result with the same checksum, neither touching nor unmeasured** |
| `run.py` and the freeze edits FC2, FC3 | the D64 programs become frozen paths. FC2 and FC3 pin the list at exactly 85 entries, FC3 also by checksum, so both must be renewed |
| pre-registration §3.3 (3), (4), (6) | see below |
| tests | also those that pin the list of reasons (`tests/test_g4_scored_list.py:101`, `:422`) |

### Does it fit the waiting patches?

`FACT`, tried on copies of `g4-freeze-prep`:
- The change in `scored_list.py` and an addition in §3.3 (3) leave patch 01R intact.
- **A change in the first line of §3.3 (6) makes 01R fail.** A later line of (6) does not.
- 01R itself adds a sentence to §3.3 (4) that lists the counted reasons. `path_touches` is missing there.

So the text belongs into the freeze commit, **after** the patches, as P-211 (e) already orders for this file. 01R and its checksum then stay as they are.

**E1C.** The choice is made: P-202 (2) approved the recommended set, and E1C is part of it (01R contains it). Its sentence "carry >= 10 mm, transit >= 15 mm" reads the planner's own values. The note that they can be too large is needed. It can be a separate edit after 01R, so the remark that 01R must change is not right.

## 3. The texts

Checked: every old text occurs exactly once on `main` (`21b53300`), and page and JSON are the same. Every measured value in the new texts that I looked up in the stored results is right: 13 of 221, 4 of 205, 10.3 and 13.4, 29.0 and 28.4, 22.8, 23.6, 26.4, 12.95, 9.1, 9.9, 0.6. No carry changes its verdict at the 10 mm gate. With 2, 4a, 4b, 12, 13 (and 1), all of 01R, 04, 05, 09, RW4A **or RW4B**, RW7 and RW8 still apply in a row; RW4B had not been tried before.

**No text changes a recorded result.** One removes an old number without a trace (11d). All others keep the old value or mark the addition.

| No. | Exact change |
|---|---|
| 11d | It deletes the historical "(31.8 mm)". Write "well below the next carry (31.8 mm; really 22.8 mm in the 28 pilot plans, P-239, P-261)" |
| 11b, 11d, 4b | 22.8 mm was found in the 28 pilot plans only. Add "in the 28 pilot plans" |
| 11a | Add: "Arm B's open hand rolling back after a turn, which was not looked at here, comes as near to the stand as 10.7 mm." Otherwise "every other allowed motion is ≥ 12.1 mm" (line 157) and "(1.2, 12.1]" (line 96) read as if they covered it |
| 4b, 7, 11a to 11d, 13 | The values 22.8, 23.6 and 26.4 are not in P-239 or its page. Cite "P-239, P-261"; P-261 names the result that holds them |
| 5 | "at one of the two grip depths" becomes "at one or both of the two grip depths": three of the 13 lie below at both |
| 13 | "0.86" becomes "0.87", as in D35 (stored value 0.865) |
| 3 | Drop. In its place, after 01R: "This check reads the compiler's own values, which can be too large (P-239); the real gaps are in the result of `gap_check.py`" |

**When:**
- **Now on `main`:** 5, 6, 7, 8, 9, 10a, 10b, 11a to 11d, after these changes.
- **With the freeze, after the patches:** 2, 4a, 4b, 12, 13. The patches would fit earlier too, but the draft was reviewed and P-211 (e) sets the order.

**Line numbers (`FACT`, small).** 8 and 9 add lines to `experiments/D28_g4_planner/README.md`. `docs/G7_TECH_REPORT_DRAFT.md` points to that file by line number (70-106, 76, 90-102, 138-140, 188-195, 277-284, 318-321). These must be moved in the same commit: by 1 after line 72, by 3 after line 105. The same applies to its references to the pre-registration when 2, 4a, 4b and 13 are applied.

## 4. The hand-over row

**Right by reading.** Compared with `seq_tour.py` (H1 to H5, R1 to R5) and `reach.py` (`set_arm`):

| Question | Answer |
|---|---|
| Order | Right. Receiver closes (H2, R2), giver opens afterwards (H4, R4), both arms stand still |
| Who gives, who receives | Right in both directions. A receives: A at its new grasp, B at its hold. B receives: B at its hold, A where it is |
| Position | Right. Each row begins where "A goes to its new grasp" or "B's line to its grasp" ends, and ends where the giver leaves |
| Both hands closed | Contained, exactly, as end of the first and start of the second part |
| Joints of the hand | All set together, as the planner's scene does; the arm posture is not touched |
| Expected values | 56.95 - 30 - 25 = 1.95 mm with two layers, 56.95 - 30 - 14 = 12.95 mm with one |

Two remarks, no change needed:
- "Closed" is the calibrated width of 57 mm. In a tour the hands close a little further (55 to 57 mm measured). `INFERENCE`: the tips then stand up to about half a millimetre further forward per hand. This does not matter at 12.95 mm.
- The row has no planner limit, so the two-layer 1.95 mm will be called "free". The section "below 5 mm" cures that.

Before use: run the two waiting tests, then measure all 28 plans again. The old results no longer belong to this program, as the README says.

## 5. What needs the user's own word

1. **The rule as a whole.** It adds a reason for replacing a scored draw. The list of reasons (P-187) and the 5 % limit (P-183 D6) were the user's decisions, so I would ask and not use the standing approval.
2. Within it: **replace a touching plan, or stop the freeze.** I recommend replacing.
3. Within it: **below 5 mm only "all or none".**

No own word needed: the text corrections (P-239 orders them), E1C (P-202), the hand-over row. The user should be told that the G7 draft and four result pages in the public repository change.

## 6. Not checked

- The tests, and anything that needs MuJoCo; the hand-over values themselves.
- `text_corrections.py` beyond a first reading; I used a check of my own.
- Whether the whole freeze series applies with the program changes of section 2; only 01R was tried.
- Whether further pages name gaps from the same contact list; I read only the listed ones.
