# Second reading: G6's programs for today's robot (`g6-robot-update`, `b6ee485e`)

2026-12-31. Read by a model, the reader of `REVIEW_2` and `REVIEW_3`. **By reading only: no test, no program and no simulation was run** (the laptop was on battery). So every "fails" and "passes" below is worked out from the text. Paths without a folder lie in `experiments/D49_g6_offline`.

## Verdict

**No way found by which a failed solve, or a solve of an older robot, counts as good.** Before the merge: findings 1 and 2, then the tests of the list below. The rest are small.

## The five questions

| # | Question | Answer |
|---|---|---|
| 1 | Can a bad or older solve count as good? | **Not that I can find** (next section) |
| 2 | Can a good solve be failed by mistake? | **Not for the plans we have.** One rare case with a lasting effect (finding 3) |
| 3 | Is the second reckoning independent? | **Yes as a program, no as a rule** (finding 4) |
| 4 | Were tests loosened? | **None was made more lenient, but coverage was lost** with the four made-up failures (finding 1); and one file of a reviewer's tests was left behind (finding 2) |
| 5 | Are the words of patch 0005 those of P-303? | **Yes, word for word,** in all nine files (compared with `WORDS_FOR_THE_USER_R4.md`, part 1). It still waits for G4's own template, as `APPLY_CHECK.txt` says |

## What I tried against question 1

| Attempt | What happens |
|---|---|
| plan missing, altered by one space, unreadable, no plan named | no angles; both scorers fail the solve (`g6_verdict.py:611-625`, `g6_rescore.py:1647-1665`) |
| plan of another solve | other angles, or the plan is not the one of the list; fails |
| the list or the record brings its own angles along | ignored: the angles are an attribute that only `with_angles` sets (`g6_verdict.py:602-608`) |
| the record calls itself D10, PR2 or PR3 | no effect: the round is given as "G6" by the caller (`g6_verdict.py:351`, `:366`). No program of G6 passes another name; only tests do |
| camera: the plan made during the run is swapped or changed afterwards | the file must have the SHA-256 of `START.json`; the start file is tied to the attempt registry, and the record to the start file (`g6_camera_run.py:357-366`, `:417`; second scorer `g6_rescore.py:1506`). The second scorer takes the SHA-256 from the record, but line 1506 ties that to the start file |
| robot of round 3 or D10 | stopped three times: adapter, G4's judge, second scorer |
| angles recorded, but numbers file or judge changed later | the numbers have a copy of their SHA-256 in the second scorer; `aim_check.py`, `aim.py` and the numbers are on G4's frozen list, which the run's manifest carries |

**What nobody checks, as in G4:** whether the hand was really turned. Both scorers compare what the record says was *asked for*.

## Findings, by weight

**1. (medium) The two scorers no longer meet a real failure.** `g6_fake_executor.py:205-240`, `:192`.
- Before, the end-to-end tests replayed four real failures of D10. The new ones are one good tour cut off four times at the same kind of place. All four fail with the same reasons: drop decision, stop, not finished; one also has a contact.
- Lost: s28149, the cube really lost in a carry. It was the only end-to-end case with "5.3 support" and "5.3 retries". I find no other test in the two folders that names either of them.
- *Case:* if someone breaks the support check in `g6_rescore.py`, all tests stay green, and in a real run the scorers disagree only after a cube was lost.
- *Repair:* two more corruptions in `test_record_corruptions_both_fail_and_agree` (`test_d49_rescore.py`): steps without support in a carry, and a retry too many. Or the old D10 records through both scorers once more, without the angles.
- The made-up tours are honestly labelled, and the changed step numbers in `test_d49_exec.py` follow from the other tours. I see no expectation that was weakened to pass.

**2. (medium) A reviewer's tests were left behind and will fail.** `probes/test_review_v1_probes.py:139`, `:145`, `:167`, `:171`.
- They ask `V.evaluate_solve(adapted)["pass"] is True` for a D10 record, without `flown_as="D10"`. Now that is a failure (no angles).
- The folder `probes` is started by a command of its own, so a normal run may not show it. *Repair:* `flown_as="D10"` at the calls of the two tests, also at `:176` and `:181`.
- Harmless: `D53_g6_s1_tools/probes/test_review_d53_probes.py:75` still sets the switch `d42`, which no longer exists; its text speaks of made-up D42 fields.

**3. (low, but lasting) A plan file that cannot be read for a moment counts as a failed solve.** `g6_verdict.py:618-624`, `g6_exec.py:1460-1489`.
- The rule "stage R stops when its first ten all failed" now depends on reading plan files. Its stop is written into the registry and never taken back.
- *Case:* nine of the first ten failed, the tenth passed, and its plan cannot be read just then (locked file, wrong root). Then all ten count as failed, and stage R is over for good.
- *Repair:* if no angles can be worked out for a record that otherwise passes, `first_ten_failed` should refuse with an error and not decide.

**4. (low) The second reckoning shares the first one's assumptions.** `g6_rescore.py:1609-1644`.
- Written apart: other axes (the room, not the hand), other steps, nothing imported, own copy of the checksum. I followed both step by step for receive, carry, quarter and half turn; they are the same rule. An arithmetic slip in one would show.
- Shared: the text of the rule, the table, the field that names the hand's direction, and that **a pair of grips or a carry that the table does not know counts as zero without a word** (`g6_rescore.py`, both `.get(..., [0.0] * 3)`; `aim_check.py`, the same).
- *Case:* a plan made from the cameras uses a handoff pair that is not in the table. Robot and both scorers agree on angles that rest on a zero nobody chose, and the solve can pass without a remark. No stored one-layer plan has such a step.
- *Repair:* no failure, but a line in the verdict that names unknown steps.

**5. (low) No test changes a camera plan.** `test_d49_aim_angles.py` tries missing and altered files for lists on paper only. A good camera solve is tested (`test_d49_camera_run.py:103-109`). Add: `plan.json` altered after the run, and a record that names another attempt.

**6. (low, older than this branch) A void start becomes "a crash of our own".** `seq_tour.py` returns early for a void start, before `carry_logs` and `turn_places` exist. The adapter then raises an error (`src/rubiknetic/g6/seq_tour_adapter.py:186-197`). The solve fails either way, but with the wrong reason. The D42 check did this already; the new check adds a second cause. *Repair:* skip both checks if `void` is true.

**7. (low) Two sentences for the draft v3.1.**
- Section 7 quotes the lower bounds and means of D69, but not what still fits (for 20 turns about 1 in 10 to 19 in 20). D69 says the one must not be quoted without the other.
- P-303 (2): every report of a G4 result names two limits of the maker that are not kept (arm A's joint 2 to 120 instead of 116 degrees, arm B's wrist at up to 565 instead of 180 degrees per second). G6 flies the same robot. I found neither number in G6's pages or in D69. `PROPOSAL`: say it in section 3.5, too.

## Good solves: what I went through for question 2

- **Half turn right after a carry, or as the first step:** not aimed in either reckoning, and G4's judge wants it under `not_aimed`. Good.
- **Quarter turns:** no angle expected. Good.
- **A side without a number:** no angles can be worked out, so the solve fails. The robot stops with an error at the same place before anything moves, so no good solve is lost. The three sides in use have numbers.
- **20 turns:** nothing in either reckoning depends on the length.
- **Camera plan:** both scorers read the plan of the attempt that wrote the record. Good.
- **Rounding:** both round to four decimals after different arithmetic. A difference in the last place is possible in principle, but at about 1 in 100 million; the test over all stored plans would show a real one.

## Run these first

1. `test_d49_aim_angles.py` (all: the three reckonings on every plan, and both scorers)
2. `test_d49_rescore.py`, `test_d49_dry_verdict.py`, `test_d49_exec.py`
3. `test_d49_camera_run.py`, `test_d49_planned_code.py` (stop of stage R), `test_d49_go.py`
4. `test_d49_verdict.py`, `test_d49_reasons.py`, `test_d49_recolour.py`, `test_d49_record_order.py`, `test_d49_adapter_contract.py`
5. `D53_g6_s1_tools/test_d53_executor.py`, `test_d53_contract_check.py`, `test_d53_whole_path.py`
6. `probes` in both folders (finding 2)
7. `test_d49_g4_reason_mapping.py`, `test_d49_docs_consistency.py` (line numbers; I did not check them)

## Not checked

- Whether any test passes; the stored reports `r4_dry_verdict_2026-12-31.json` and `adapter_contract_r4_2026-12-31.json` were not made again.
- The moved line numbers one by one, and the replacement of the mapping's line table.
- Whether patch 0005 applies; I compared its words only. Nor whether the new sign-off row will be in G4's template as it stands here.
- `g6_rerun.py`, the interruption rules and the pose log, beyond the calls that changed.
- The pausing tour: its angles have to be worked out again after a pause. That is another branch; without it both scorers fail the solve, which is the safe side.
