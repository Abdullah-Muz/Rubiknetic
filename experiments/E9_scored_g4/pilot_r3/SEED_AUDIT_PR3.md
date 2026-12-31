# PR3 seed audit: tour seeds 28163-28172, plan draws 528163-528172

**Status: `FACT` audit, 2026-12-20 (UTC), read-only.** Required by P-212 (1) ("re-audited before compile by the
`pilot_r2/README.md` 'Seed audit' method") and confirmation sheet row 6. No MuJoCo, no compile, no simulation, no
Python run. Branch `g4-pr3-seed-audit`, cut from `main` `53c4b7b4` (contains `cf6f6ad`, P-209..P-212). Labels as
`CLAUDE.md`.

**Verdict: CLEAN.** No occurrence uses any of 28163-28172 as a run, compile, plan, record, trial list or manifest, and
no plan for draws 528163-528172 exists in any tree, branch, commit or results folder. Every occurrence is a
reservation, registry, guard, documentation, prepared-but-unexecuted PR3 kit text, an exclusive range end, or a
coincidental number. Two items are noted as ambiguous for the user (§4); neither is a use under the PR2 method.

## 1. Method (the `pilot_r2/README.md` "Seed audit" method, l. 24-28, widened)

PR2's method: file-name scan of the main tree and worktrees; content scan of every text file < 3 MB (whole-number
tokens); `git grep` of every local branch; file-name search of `Rubiknetic_private_handoff` and the G3 worktrees;
hits read by hand. There is no PR2 audit script (the PR2 audit was commands plus hand reading); the G6 registry tool
`experiments/D49_g6_offline/seed_audit.py` (branches `g6-offline-tools`, `g6-s1-tools`) was read as a registry, not run.

Tokens searched (whole numbers): seeds **28163-28172**; draws **528163-528172** (r = 0, `run.py` `DRAW_OFFSET`
500000); and, wider than asked, the replacement draws **529163-529172** (r = 1) and **530163-530172** (r = 2).
Regex (PCRE): `(?<![0-9.])(2816[3-9]|2817[0-2]|52816[3-9]|52817[0-2]|52916[3-9]|52917[0-2]|53016[3-9]|53017[0-2])(?![0-9]|\.[0-9])`.
The `.` exclusions drop decimal mantissas (e.g. `1.28166`, `9.52817e-05`); a first pass without them gave 82,723
lines, all such floats in `E7_scored_m7` REST JSON and one G3 CSV value (checked, §3 row C3).

| # | Scope | Command (summary) | Size |
|---|---|---|---|
| 1 | every branch tip | `git -C C:/dev/Rubiknetic grep -I -n -P <regex> <79 refs: refs/heads/* refs/remotes/*>` | 79 refs |
| 2 | all history, incl. reflog | `git log --all --reflog -E -G '(^\|[^0-9.])(<tokens>)([^0-9.]\|$\|\.[^0-9]\|\.$)' --name-status` | 860 commits; 28 match |
| 3 | every path ever committed | `git rev-list --all --reflog --objects`, path column grepped for the tokens | 16,860 objects |
| 4 | file names on disk | `find C:/dev/Rubiknetic* -name .git -prune -o -print`, grepped | 28 folders, 315,575 paths |
| 5 | file contents on disk (incl. untracked and git-ignored) | `rg -uuu -P -n --max-filesize 3M -g '!.git' <regex> C:/dev/Rubiknetic*` | 882 lines |
| 6 | private handoff | `tar tzf Rubiknetic_private_handoff/rubiknetic_gitignored_data_2026-12-11.tar.gz`, grepped | 4,386 names |
| 7 | WSL home and temp (G3 worktrees, scratch, pytest temp), Windows temp (names only) | `find /home/fwdev /tmp /var/tmp -xdev` for `seq_5281[67][0-9].json`, `dryrun_summary.txt`, `*2816[3-9]*`, `*2817[0-2]*`; same names by Git Bash `find` in `C:/Users/abdul/AppData/Local/Temp` | §4; other hits were `seq_528160`-`528162` (PR2, glob artefact) and an unrelated `...-328163` file |
| 8 | compiled plans | `ls experiments/D28_g4_planner/results/compiled/*` (main tree; all trees by #4) | — |
| 9 | registries | G6 `seed_audit.py` REGISTRY and inventory, G5 open decisions and prereg, D55 `bench.py`, D50 `make_tour_gif.py` | — |

Re-check for concurrent commits: refs were compared before and after the scans. Four refs moved during the audit
(`main` 53c4b7b4 -> 1c72db67, `g4-pr2-rca` ac86426 -> 4bbb499, `origin/g5-perception-kickoff` 3a9fd9f -> 6953803,
`origin/HEAD`/`origin/main`); their added lines were grepped (`git diff <old> <new>`). New hits: only D50 and
`AFTER_PILOT_FAIL_PATH.md` documentation/guard lines (rows A2, A5 below). `main` 1c72db67 (B01 v2 applied) adds no token.

## 2. Results

| Check | Result |
|---|---|
| #3 any committed path (any commit, any branch, reflog) naming a token | **0** |
| #4 any file name on disk naming a token | **0** |
| #6 private handoff tarball names | **0** |
| #8 `D28_g4_planner/results/compiled/`: plans present | `pilot_r2/seq_528151`-`528162`, `pilot_d10/seq_528145`-`528150`, `batch*/`, `dev/` (178xxx). **No `pilot_r3/` folder; no `seq_52816[3-9]`/`seq_52817[0-2]` (nor 529163+/530163+) anywhere** |
| PR3 trial list `pilot_r3/trials.json`, results, logs, manifest | **absent** in every tree and every branch |
| #2 history | 28 commits match; every file they touch is one of the files in §3 (no deleted or rewritten file carried a token) |
| #1/#5 content | 47 tracked files at the first scan, plus `AFTER_PILOT_FAIL_PATH.md` committed during the audit (§3), plus 3 third-party `.venv` lines; all read by hand |

## 3. Every occurrence, classified

Line numbers are those at the branch tips listed (refs/heads; the matching `origin/*` refs hold the same text).
Class (a) = reservation / registry / guard / documentation (allowed). Class (b) = use as run, compile, plan, record or
draw (disqualifying): **none found.**

| Row | File : lines | Branches | What it is | Class |
|---|---|---|---|---|
| A1 | `docs/DECISION_LOG.md:287` (P-208), `:291` (P-212) | main | the approval and the re-audit requirement | (a) registry |
| A1 | `experiments/D49_g6_offline/seed_audit.py:149,172` | g6-offline-tools | G6 REGISTRY: 28163-28172 and 528163-528172 "approved-unused" (G4 round 3) | (a) registry |
| A1 | `experiments/D49_g6_offline/seed_audit.py:144,166` | g6-s1-tools | older REGISTRY: 28163-28199 / 528163-528199 "approved-unused" (P-196), not yet split | (a) registry (stale, §4 note) |
| A1 | `experiments/D49_g6_offline/results/seed_audit_inventory_2026-12-19.md:15,47`; `..._SUPERSEDING_NOTE_2026-12-20.md:8,9` | g6-offline-tools (inventory also g6-s1-tools) | inventory rows; 0 uses recorded | (a) registry |
| A1 | `experiments/D49_g6_offline/` `G6_DECISIONS_SHEET.md:46`, `G6_DECISION_BRIEF_DRAFT.md:58,118`, `G6_PREREG_OUTLINE_DRAFT.md:279,304,347,394`, `PHASE_6_G6_PREREGISTRATION_DRAFT_v0.md:210`, `README.md:283,399,1283,1288,1291,1292,1294`, `STATUS.md:36` | g6-offline-tools, g6-s1-tools | G6 documents: option (i) withdrawn, block reserved for G4 | (a) documentation |
| A1 | `experiments/D47_g5_perception/G5_OPEN_DECISIONS.md:100,280` | g5-perception-kickoff | "28163-28172 lie inside G5's excluded range 28151-28199" (G5 prereg `PHASE_5_G5_PREREGISTRATION_DRAFT_v0.md:200`, g5-s3-motion, excludes 28151-28199) | (a) registry |
| A1 | `experiments/D55_scaling_bench/PROTOCOL.md:26`, `bench.py:61` | g6-scaling-bench | D55 uses seed 29899; `G4_RESERVED_SEEDS = range(28151, 28200)` added to `FORBIDDEN_SEEDS` (l. 62-63) | (a) guard |
| A2 | `experiments/D49_g6_offline/g6_exec.py:42,787`; `test_d49_exec.py:285,290,301,305,308,322`; `experiments/D53_g6_s1_tools/test_d53_executor.py:167`; `experiments/D55_scaling_bench/tests/test_bench.py:110,113` | g6-offline-tools, g6-s1-tools, g6-scaling-bench | guard code and tests that assert these seeds are **refused** (fixtures in pytest `tmp_path`, fake executor; draw in the D49 fixture is the D10 draw 528145) | (a) guard |
| A2 | `experiments/D50_tour_gif/make_tour_gif.py:22,57`, `test_make_tour_gif.py:31`, `README.md:17`, `README_SNIPPET.md:15` | g4-tour-gif, g4-pr2-rca (merged 13967ed) | `BLOCKED_SEEDS = range(28161, 28200)` and its test/docs | (a) guard |
| A3 | `docs/G4_ROUND3_PROPOSAL_DRAFT.md` (35 lines), `docs/G4_ROUND3_CONFIRMATION_SHEET.md` (20 lines), `docs/G4_SCOPE_DECISION_BRIEF_{DRAFT:238,FILLED:279}.md`, `experiments/D51_pr2_rca/OPTION_DESIGNS.md:359`, `experiments/D56_g4_round3/README.md:9`, `REVIEW_ROUND3_INDEPENDENT.md:34,100` | main and the G4 round-3 branches | proposal, confirmation, review text naming the PR3 block | (a) documentation |
| A4 | `experiments/E9_scored_g4/pilot_r3/` `compile_plans.sh:2,42,43`, `prepare.sh:9,30`, `run_pilot.sh:3,16,17,77,80,83,86,87,89`, `make_trials.py:11,13,15,17,21,36,40,79`, `README.md` (17 lines), `PRELAUNCH_CHANGES.md:17-50`; `experiments/D56_g4_round3/patches/B01_c1_only_scoring{,_v2}.patch`; `experiments/E9_scored_g4/patches/R3_apply_freeze_patches.patch` | main, g4-round3-kit, g4-round3-confirm, g4-freeze-r3 | the **prepared PR3 kit** (the authorised future use). Not executed for real: no `trials.json`, no `compiled/pilot_r3/`, no records exist (§2) | (a) prepared, unexecuted |
| A4 | `pilot_r3/test_kit.py` (25 lines), `tools/test_post_pr3.py` (11), `tools/test_freeze_patch_03r.py` (7), `experiments/D56_g4_round3/test_d56.py:193` | same | unit tests; plan fixtures are `"{}\n"` placeholders in pytest `tmp_path` | (a) guard/test |
| A4 | `pilot_r3/dryrun/dryrun.sh:100-133`, `make_fake_plans.py:3,4,42`, `standin.py:7` | same | the synthetic dry run (§4 item 1) | (a) rehearsal; ambiguous note |
| A5 | `experiments/D51_pr2_rca/AFTER_PILOT_FAIL_PATH.md:277,447` | g4-pr2-rca (commit 4bbb499, during this audit) | "PR3 (28163-28172) runs first"; D50 GIF tour avoids the round-3 seeds | (a) documentation |
| C1 | `experiments/D49_g6_offline/test_d49_compile.py:75,78,159,162,175,178`; `pilot_r3/make_trials.py:37,42` | g6-offline-tools, g6-s1-tools; main | `range(528151, 528163)` / `range(28151, 28163)`: exclusive end, i.e. PR2 528151-528162 / 28151-28162 | (a) not a reference |
| C2 | `.venv/Lib/site-packages/numpy/_core/numerictypes.py:322`, `numpy/dtypes.pyi:584` (gh-28165); `scipy/io/arff/tests/data/test10.arff:8` | main tree, untracked venv | third-party text | (a) coincidental |
| C3 | (first pass only) `experiments/E7_scored_m7/results/**.json`, `experiments/G3_env/diagnostics/rca_core_rotation/per_move_all.csv:206` | many | float mantissas (`x.28163e-05`, `1.28166`) | (a) coincidental |

## 4. Ambiguous items (not uses under the PR2 method; listed for the user)

1. **Synthetic dry run of the PR3 kit (2026-12-20; `pilot_r3/README.md` "Dry run", main l. 120-139).** In a throwaway
   clone, `dryrun/make_fake_plans.py` wrote 10 SYNTHETIC files `seq_528163`-`528172.json` (PR2 plans rebound; every
   joint path is PR2's) and computed `run.scramble_string(draw)` for draws 528163-528172, printing the six-move
   scrambles to its scratch output; `standin.py` wrote criteria-format synthetic records labelled `PR3/s28163`-`s28172`.
   No compile, no executor, no MuJoCo (guard log empty, per the README). `INFERENCE`: this is not a compile, run or
   record under the PR2 criterion, and a scramble is a public deterministic function of the draw; but the PR3
   scrambles have been computed once. The dry-run scratch folder was not found: no `dryrun_summary.txt` and no `seq_52816[3-9]`/`seq_52817[0-2]` file exists
   under `/home/fwdev`, `/tmp`, `/var/tmp`, `C:/Users/abdul/AppData/Local/Temp` or `C:/dev/Rubiknetic*` (the script
   tells the operator to delete it). Nothing from it was committed.
2. **Pytest temp fixtures (WSL, seen then rotated away).** During the scan `/tmp/pytest-of-fwdev/pytest-1234/*/repo/
   experiments/D28_g4_planner/results/compiled/pilot_r3/seq_528162`-`528172.json` existed (146 files) from
   `pilot_r3/test_kit.py`; by the test code (l. 168, 237) each is the placeholder `"{}\n"`. Pytest's temp rotation
   removed them during the audit (only `pytest-1245`+ and older numbered folders remain, none with these names).
   Not plans.
3. **Stale/partial registries (guard gaps, not uses).** `g6-s1-tools` `seed_audit.py:144,166` still lists
   28163-28199 as "approved-unused" (P-196 wording; `g6-offline-tools` has the split). These are branch registries,
   not used seeds.

## 5. Conclusion

`FACT`: 28163-28172 and 528163-528172 (and replacement draws 529163-529172, 530163-530172) are unused: no record,
log, plan, trial list, manifest, results folder or compiled draw names them in any of the 28 trees on disk, 79 refs,
860 commits, WSL scratch or the private handoff. **Verdict CLEAN.** §4 item 1 (the synthetic
dry run computed the PR3 scrambles once, in a deleted throwaway clone) is reported for the user's awareness; under
the PR2 method it is a rehearsal, not a use.
