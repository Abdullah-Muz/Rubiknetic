# G4 freeze: the ordered edit list outside the patch series (`PROPOSAL`; review R2-R4 and (c))

Prepared 2026-12-22 on `g4-freeze-r3` from `REVIEW_01R_INDEPENDENT.md` (APPROVE WITH CHANGES). Under P-214 (standing
approval, main `docs/DECISION_LOG.md`) the reviewer's recommended changes are approved. Rows used: P-210 (2), (3);
P-211 (e); P-212 (5), (6); P-201 (3); P-206. Labels: `FACT`, `INFERENCE`, `PROPOSAL`. Nothing here is applied: no
patch file is edited, the series is applied to no real branch, and no DECISION_LOG row is written here.

**Where the line numbers come from (`FACT`, 2026-12-22).** They were read in a throwaway WSL clone, deleted
afterwards. Its base is `g4-freeze-r3` `22794bc` (main `da5b4ab` merged), with merge 2 simulated (`g4-freeze-prep`
`0f0258a`, `g4-d45-inject` `d086e72`, `g4-tour-gif` `e67d2a6`, `g4-postpilot-prep` `3c04385`), then T1 R3, T2 R3B and
T3 P206, each committed. That gives the series base `d6c3534`. The series S was then applied with
`apply_freeze_patches.sh --selfcheck-key PR3/s28163` (exit 0; 15 files, +971/-112), giving `dce3ff7`. "Post-series"
means `dce3ff7`. If `main` moves before the freeze, find each edit by its quoted old text; the line numbers are guides
only.

## 1. Order of the commits these edits go into

| Commit | When | Edits here |
|---|---|---|
| M2 | after a PR3 PASS: merge 2 + T1-T3 (`APPLY_ORDER_VARIANT_B.md`) | **R4** (section 4) |
| E | before the scored compile (runbook step 10), at the latest with merge 2 | **R3**: E4A, E7A and their fills (section 3) |
| D-3, D45 | after M2, **before S** (section 5) | none (run only) |
| S | freeze STOP | `apply_freeze_patches.sh --check --selfcheck-key PR3/s<N>`, then the same without `--check` (stages) |
| SC1 | after S, staged with it (P-217 (1), (2); `APPLY_ORDER_VARIANT_B.md` row SC1) | `SC1_01`, then `SC1_02` (section 2.5) |
| P (the freeze commit) | after S and SC1, in the same commit as the staged series | **R2** and P-211 (e) (section 2), P-217 (3) (section 2.5) and the usual step-13 items |

## 2. Freeze commit (after S): ordered edit list

The PREREG edits follow P-211 (e)'s ordering rule: write them **after** S, because 01R, 04, 05 and 09 carry PREREG
context. The edits are listed in file order. All are in one commit with the staged series.

### 2.1 `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md`

| # | Source | Post-series location | Old text | New text |
|---|---|---|---|---|
| P1 | P-211 (e), kit B5 | status block and §0 pointers (pre-series l. 23-73; e.g. post-series l. 201) | "the pre-freeze pilot of record" = round 2 / `PR2` / `pilot_r2/`; `⟦PILOT:<key>⟧` "round 2, not D10" | Re-point to round 3 / `PR3` / `pilot_r3/`. Every `⟦PILOT:…⟧` value comes from `pr3_pilot_final.json` (`experiments/E9_scored_g4/pilot_r3/PRELAUNCH_CHANGES.md` B5). Add the B2 forking-paths text in P-211 (d)'s wording, which supersedes B2's draft wording. |
| P2 | **F1** (review C; R2) | §0, l. 350 | `this text also lists every commit from the pilot of record's launch commit (\`2276c24\`) to the freeze commit that` | `this text also lists every commit from the round-2 pilot's launch commit (\`2276c24\`), before the PR3 launch commit, which is the zero-diff base (P-212 (5)), to the freeze commit that` (reflow to the paragraph's width). Keep the `2276c24..FREEZE` range, which is a superset. Fill `⟦FILL: post_pilot_commits …⟧` (l. 352-353) by its own rule in the same edit. |
| P3 | P-211 (e), kit B7 | §0 items 16 (l. 414) and 17 (l. 445; "the last pilot round") | round 2 the last; D10 the only negative pre-freeze result | Round 3 is the last (P-209). PR2 (P-207) becomes the second recorded negative pre-freeze result, next to D10. |
| P4 | P-211 (e), kit B1 | §3.2, l. 611 ff. | "Both of B's receive holds, c1 … and straddle …, balanced … even seed c1, odd seed straddle (P-187 #12 a; rule R4)" | B1 text (c1 for every trial; straddle not used in G4; scope chosen after PR2), citing P-211 (a) instead of "P-NEW-B" |
| P5 | P-211 (e), kit B3 | §3.4 sub-blocks, l. 684 ff. | sub-blocks with c1/straddle by parity | B3 text (33000-33019 all c1; 33500-33509 TF1, TF1, …, TF5 all c1; re-runs 33000, 33001 both c1) |
| P6 | P-211 (e), kit B4 | §3.4 bullet "Pre-freeze pilot of record (round 2 of at most 2, the last; …", l. 749 | round-2 bullet | B4: round 3 of at most 3, the last; seeds 28163-28172; size 10, no top-up; c1; label `PR3`, `pilot_r3/`; kill-and-resume repeated. The round-2 text stays under a "Round 2 (PR2), FAIL 7/10, P-207" heading. `⟦FILL: pilot-of-record seeds⟧` → `pilot_r3/plan_check.json`, `pilot_r3/trials.json` |
| P7 | P-211 (e), kit B6 | §4 table rows G4-1, G4-2, l. 787-788 | "10 c1 / 10 straddle (**decided, P-183 D2**)"; "TF1 x 2 (one c1, one straddle)" | "20 random six-move tours, full plan, all c1 (P-183 D2 as amended by P-211 (a))"; "TF1 x 2 (both c1)" |
| P8 | **F2** (review C; R2; outside P-211 (e)'s list, added here explicitly) | §6, l. 1092 | `D10 pilot and the scored run count against the cap; the pre-freeze pilot of record (round 2), the D41 replays, the` | `D10 pilot and the scored run count against the cap; the pre-freeze pilots (PR2; PR3, the pilot of record), the D41 replays, the` (reflow). The counting rule does not change. |
| P9 | **F5** (review C; R2; outside P-211 (e)'s list) | §9.2, l. 1655 | `    a controller change and would void the round-2 pilot (P-199 (2)).` | `    a controller change and would void the round-2 pilot (P-199 (2)) and PR3 (P-210 (2)).` |
| P10 | P-211 (e), kit B7 | §10 item 7b, l. 1810 ("**7b. Pre-freeze pilot of record (round 2 of at most 2, the last; …**") | round 2 | as P6, short form |
| P11 | P-211 (e), "§10 item 16" | see note | — | `INFERENCE`: B7's content for "item 16" (D10 as a recorded negative result) matches §0 item 16 (P3). §10 item 16 (l. 2009) is "A7d detector limits", which has no round text. Whoever writes the rewrite checks both and records which one P-211 (e) means. |
| P12 | review B6 (`PROPOSAL`, optional) | §10 item 17, l. 2017-2019 (01R's item) | — | Optionally add: "n = 1 smoke tour per fault; the TF2-TF5 smoke tours stop at the faulted operation." Its `⟦FILL: DECISION_LOG row⟧` is filled with the other revision-3 fills (2.4). |
| P13 | P-211 (e), kit B8 | Appendix Z items 23-27, l. 2355-2382 | "applying it to the pilot of record" | read "pilot of record" as PR3 |

### 2.2 `experiments/E9_scored_g4/scored_list.py` (frozen; on `ALLOWED_TO_DIFFER`, not a controller path)

**P14, F3 (review C; R2).** The comment contradicts P-212 (5). It must be corrected at the freeze **even if the
value stays 2.0**, because otherwise nothing else touches the file at the freeze. The change is to comments only and
changes no behaviour.

- Docstring, post-series l. 62-65. Old:
  ```
  entry's compiler_commit, args allowed_tag and note. The config carries the decided values: min_free_mem_gb 2.0
  (P-200 (2): max(2.0, 1.5 P) rounded up to 0.5 GB, P = the round-2 pilot of record's peak RSS, read mechanically by
  pr2_mem_threshold.py; P-193 gave 2.0 from the D10 pilot; a value above 2.0 is set here only with its DECISION_LOG
  row) and min_free_disk_gb 5.0 (P-189). It writes no file and compiles nothing; scored_trials.json is written at the freeze.
  ```
  New:
  ```
  entry's compiler_commit, args allowed_tag and note. The config carries the decided values: min_free_mem_gb ⟦V⟧
  (the P-200 (2) rule max(2.0, 1.5 P) rounded up to 0.5 GB, P = max(PR2, PR3) peak RSS (P-212 (5); tools/post_pr3.sh
  derive); P-193 gave 2.0 from the D10 pilot; a value above 2.0 is set here only with its DECISION_LOG row) and
  min_free_disk_gb 5.0 (P-189). It writes no file and compiles nothing; scored_trials.json is written at the freeze.
  ```
- `SKELETON_CONFIG`, post-series l. 516-517. Old:
  ```
      "min_free_mem_gb": 2.0,    # P-200 (2): the rule on the round-2 pilot of record's peak RSS (pr2_mem_threshold.py;
                                 # P-193 gave 2.0 on D10); a higher value only with its DECISION_LOG row
  ```
  New:
  ```
      "min_free_mem_gb": ⟦V⟧,    # P-212 (5): the P-200 (2) rule on max(PR2, PR3) peak RSS (tools/post_pr3.sh derive;
                                 # P-193 gave 2.0 on D10); a higher value only with its DECISION_LOG row
  ```
- **⟦V⟧ is a placeholder known only after PR3.** Its source is `min_free_mem_gb` in
  `experiments/D36_pilot_report/results/pr3_pilot_final_mem_threshold.json`, written by `tools/post_pr3.sh` step
  `derive` (`post_pr3_lib.py mem-threshold`). That file holds `peak_rss_mb` {PR3, PR2, used}, `min_free_mem_gb` and
  `change_from_2_0`. If `change_from_2_0` is false, ⟦V⟧ = `2.0` (the value does not change). If it is true, ⟦V⟧ is the
  file's value, entered with its own DECISION_LOG row. P-217 (3) records the same rule for the freeze commit (item
  M1 in section 2.5). `FACT`: no test pins `SKELETON_CONFIG`'s 2.0
  (`tests/test_g4_scored_list.py`, `tests/test_scored_g4_runner.py` use test values).

**P15 (`PROPOSAL`, optional; review "seen, out of scope").** The B01 v2 comments still cite "P-NEW-B", the kit's name
for the row recorded as P-211. Change "P-NEW-B" → "P-211 (a)" **in comments only**:
- `scored_list.py`, post-series l. 90, 94, 101, 102, 111;
- `criteria.py` l. 136, 137, and the docstring at l. 1821.

Leave the two f-string messages (`scored_list.py` l. 193, 313) and the tests' "P-NEW-B" comments alone, so that the
freeze commit changes no behaviour or test text beyond P16.

### 2.3 `experiments/E9_scored_g4/fault_smoke_d3/test_fault_smoke_d3.py` (not frozen; `outside_testpaths`)

**P16, the D-3 pin (review (e); R2).** Make this edit after S, not before D-3. `FACT`: `FROZEN_PATHS` has 82 entries at
the series base `d6c3534` and 85 after S. The three added entries are `experiments/E9_scored_g4/pilot_r2/check_plans.py`
and `experiments/E9_scored_g4/pilot_r2/make_trials.py` (01R) and `tests/test_g4_check_plans.py` (02). Line 277, old:
```
    assert frozen == list(R.FROZEN_PATHS) and len(frozen) == 82        # ast parse == the imported list
```
New:
```
    assert frozen == list(R.FROZEN_PATHS) and len(frozen) == 85        # ast parse == the imported list (82 + 3: 01R, 02)
    assert {"experiments/E9_scored_g4/pilot_r2/check_plans.py", "experiments/E9_scored_g4/pilot_r2/make_trials.py",
            "tests/test_g4_check_plans.py"} <= set(frozen)            # added by freeze patches 01R and 02
```
The "82" in `frozen_check.py`'s docstring (option A history) stays.

### 2.4 The other step-13 items (not repeated here)

These follow `docs/G4_POST_PILOT_RUNBOOK.md` step 13 and `APPLY_ORDER_VARIANT_B.md` step P:
- `FROZEN = True`;
- the revision-3 fills (`fill_rev3_pilot.py` on `pr3_pilot_final`; check kit C4 first);
- `D10_COMPUTE_H`'s `⟦FILL: freeze commit⟧`;
- `scored_trials.json`;
- the freeze DECISION_LOG row, which also records the section 5 reading.

### 2.5 P-217: SC1_01, SC1_02 and the memory config (added 2026-12-22)

P-217 (main `docs/DECISION_LOG.md`, approved under P-214) adds three items. They are applied only at a G4 freeze
after a PR3 pass; nothing is applied now.

| # | P-217 item | When, in this commit | What |
|---|---|---|---|
| SC1a | (1) | right after S has been staged by `apply_freeze_patches.sh`, before the P1-P16 edits | `git apply --check experiments/E9_scored_g4/patches/scored_c1/SC1_01_fill_scored_trials_c1.patch`, then `git apply --index` the same file (SHA-256 `04f70eeb…`, `APPLY_ORDER_VARIANT_B.md` row SC1) |
| SC1b | (2) | after SC1a | the same for `scored_c1/SC1_02_verify_g4_hold_scope.patch` (`08ae965b…`). Needs the post-S `verify_g4.py` (patch 06); it does not apply before S |
| M1 | (3) | with P14 (section 2.2) | If max(PR2, PR3) peak memory implies `min_free_mem_gb` above 2.0 (`pr3_pilot_final_mem_threshold.json` `change_from_2_0` true), `scored_list.py` `SKELETON_CONFIG["min_free_mem_gb"]` takes that value **in this same freeze commit**, with P14's comment text. If it is false the value stays 2.0 and only P14's comments change. Reason (readiness 2.10, `FACT` there): `fill_scored_trials.py` refuses any `--min-free-mem-gb` other than `SKELETON_CONFIG`'s, and `run_scored.sh` refuses a threshold JSON whose value differs from the list's |

Checks after SC1a/SC1b (`FACT`, "Validation with SC1" in `APPLY_ORDER_VARIANT_B.md`, main `589f52c` + merge 2 +
T1-T3 + S + SC1 + E4A/E7A): `test_fill_scored_trials.py` and `tests/test_verify_g4.py` pass (with the freeze-tool
tests: 149 passed, 0 skipped). Without SC1a the fill tool has 2 red tests (readiness row 2.3), a P1 stop condition.
The two patches add no `FROZEN_PATHS` entry, so P16's 85 is unchanged.

## 3. R3: E4A and E7A (commit E, before the scored compile)

Apply `E4A_allowed_tag_sg10_runbook_launcherfix.patch`, then `E7A_runbook_step14_launcher_launcherfix.patch`, each
with `git apply --check` and then `--index`. The patch files stay as they are. `FACT`: both apply on the series tree
and on the merged base. The series does not touch `docs/G4_POST_PILOT_RUNBOOK.md`, so the line numbers are the same on
both. In the same commit, edit `docs/G4_POST_PILOT_RUNBOOK.md`:

| # | Line (after E4A + E7A) | Old | New |
|---|---|---|---|
| E1 | 525 (E4A) | `**Decided (G7, ⟦FILL: DECISION_LOG row⟧):**` | `**Decided (G7, P-212 (6)):**` |
| E2 | 605 (E7A) | `G4_MEM_THRESHOLD_JSON=/tmp/pr2_mem_threshold.json \` | `G4_MEM_THRESHOLD_JSON=/mnt/c/dev/Rubiknetic/experiments/D36_pilot_report/results/pr3_pilot_final_mem_threshold.json \` (the max(PR2, PR3) output of `post_pr3.sh derive`, P-212 (5); `run_scored.sh` reads its `min_free_mem_gb`) |
| E3 | 612-613 (E7A) | `**Decided (⟦FILL:` / `DECISION_LOG row⟧):**` | `**Decided (P-212 (6)):**` (reflow) |

Two notes:
- If commit E is made before PR3's `derive` has run, E2's file does not exist yet. The runbook line is still correct,
  because the launch comes later. `INFERENCE` (review section F, item 19): if the file is missing, or if PR3 raised the value,
  `run_scored.sh` refuses the start, so it fails safe.
- Optional, not frozen: `experiments/E9_scored_g4/run_scored.sh` header l. 20 and 32 still name `pr2_mem_threshold.py`
  and `/tmp/pr2_mem_threshold.json` as the example. Re-point them the same way in a later launcher-doc edit.

## 4. R4: `APPLY_ORDER.md` (commit M2, with or right after T3)

T3 (P206) changes only row 09 and the script, so the folder's own index would contradict the script. The line numbers
below are after T1-T3; S does not touch this file.

- **l. 10-11.** Old:
  `and **is reviewed before it is applied**: 09 is **AWAITING REVIEW** (note 5), and \`tools/apply_freeze_patches.sh\``
  / `refuses to apply the series while 09 is listed in its \`AWAITING_REVIEW_REAL\`.`

  New: `and **is reviewed before it is applied**: the review is recorded (P-206, 2026-12-20; \`REVIEW_09_PART_D.md\`,
  \`g4-partd-review\` \`d5a0e87\`), and \`P206_release_09_from_awaiting_review.patch\` (merge 2) empties
  \`AWAITING_REVIEW_REAL\` in \`tools/apply_freeze_patches.sh\` (note 5).`
- **l. 79** (note 5 heading). Old: `5. **Part D (09), AWAITING REVIEW (\`FACT\`, …`. New: `5. **Part D (09), reviewed
  and approved (P-206) (\`FACT\`, …`.
- **l. 83-85.** Old: `Before it is applied, the review is recorded and \`09_reason_mapping_D.patch\` is removed from
  \`AWAITING_REVIEW_REAL\` in \`tools/apply_freeze_patches.sh\` in a reviewed commit; if the review rejects it, 09 is
  removed from the series, \`SERIES_REAL\` and this table instead (01-08 do not depend on it).` New: `The review is
  recorded (P-206), and \`P206_release_09_from_awaiting_review.patch\` removed it from \`AWAITING_REVIEW_REAL\` at
  merge 2.`
- Checks:
  - `tools/test_apply_freeze_patches.py` asserts that row 09 contains "P-206" and "P-204 (3)" and not "AWAITING
    REVIEW". The text above leaves row 09 unchanged.
  - The 03R row is unchanged, so `tools/test_freeze_patch_03r.py` still finds its index listing.

## 5. (c) The D-3 smoke tours run before S (the reading adopted; to be stated in the freeze DECISION_LOG row)

**Reading.** At a PR3 PASS the order is:
1. merge 2 + T1-T3;
2. the postmerge checks;
3. the **D-3 smoke tours** (on the merged base, before the series);
4. D45 stage 0 and the GIF;
5. **S** (the series), then the freeze commit P.

P-212 (6)'s phrase "merge 2, the freeze, the D-3 smoke tours … before D45 stage 0" is read as naming the stages of
the freeze path, not as an order that puts S before D-3. The reviewer recommended this reading (review B5, (c)), and
it is approved under P-214.

What it rests on:

| Source | What it says |
|---|---|
| P-210 (3) | D-3 runs "after PR3, on the code to be frozen, all c1, before D45 stage 0" |
| P-201 (3) | "D-3 smoke tours before D45 stage 0" (the post-pilot order, read with "PR2" as "PR3" by P-212 (6)) |
| P-211 (e) | the PREREG rewrite comes after the series. 01R's item 17 says the D-3 smoke "ran … at the code to be frozen **before the scored run**" and calls it "pre-freeze" |
| `docs/G4_ROUND3_CONFIRMATION_SHEET.md` l. 280-288 (On PASS) | 1 merge 2 + R3 patch; 2 postmerge checks; **3 D-3**; 4 D45 stage 0 + GIF; **5 the freeze: 01R, the series with `PR3/s<N>`, the PREREG rewrite** |
| `docs/G4_POST_PILOT_RUNBOOK.md` step list l. 150, 154 | step **9** D-3 smoke tours; step **13** freeze commit |
| `APPLY_ORDER_VARIANT_B.md` l. 17 | S "at the freeze STOP, after the D-3 smoke tours and D45 stage 0" |
| `FACT` (this clone) | `test_fault_smoke_d3.py:277` pins 82, which holds at the series base `d6c3534` and fails after S (85), so the D-3 kit's own tests assume the pre-series tree |

What D-3 covers (review B5; `FACT`):
- D-3 runs on the **controller** code that will be frozen: S touches none of the 41 controller paths, and
  `run_smoke.sh` → `frozen_check.py` (option B) compares controller paths only.
- It does **not** run on the final scoring code, which 01R, 02 and 04-09 change. 01R's item 17 and P-210 (3) say "code
  to be frozen", which is consistent with this.
- Before D-3, `run_smoke.sh` must be re-pointed from `pilot_r2` to `pilot_r3`: kit C3, sheet step 3. This is not a
  freeze-commit item.

## 6. Validation recorded with this list (`FACT`, 2026-12-22, the throwaway clone above, deleted afterwards)

- `bash tools/apply_freeze_patches.sh --check --selfcheck-key PR3/s28163` on `d6c3534`, real mode: **exit 0**,
  **9 × `check OK`** in the order 01R, 02, 03R, 04, 05, 06, 07, 08, 09. The 03R note reads "writes no selfcheck key …
  recorded only". This confirms R1/H1 resolved on the real merged base: main `12eb1ab` contains the `freeze_groups.py`
  move.
- `tools/test_freeze_patch_03r.py` (R1 version, `22794bc`), in four states:

  | State | Result |
  |---|---|
  | series base (03R applies) | 12 passed |
  | `freeze_groups.py` drifted inside 03R's context, indices listing 03R | **exit 1: 1 failed, 3 errors** (the earlier version skipped here) |
  | same drift, with every index listing removed | 8 passed, 4 skipped |
  | after S (03R already applied) | 12 passed, 0 skipped (the earlier version skipped 3 here) |
