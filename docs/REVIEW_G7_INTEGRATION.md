# G7 integration branch before its merge: independent reading

2026-12-26. Read: `g7-integration` at `aa17f683`, based on `main` `ee5582a3`. Labels: `FACT`, `INFERENCE`, `PROPOSAL`.
No MuJoCo, no simulation, no planner. The checks marked "clone" ran in a new small clone of this branch from GitHub (1.2 GB, as `docs/REPRODUCE.md` §0.1 describes it).

## 1. Verdict

**The content is clean and may go to `main`. Four small text corrections first (section 2), and one run of the automatic tests.** I found no private data, no restricted file, no exchanged record and no change to a signed-off page, a result or a frozen path.

## 2. Change first

1. **The release checklist leaves out parts of the gate's own list** (`docs/release/G7_RELEASE_CHECKLIST.md`, first screen).
   - It says a release is not the gate, and that the gate "also needs G4's outcome and the user's sign-off". `VALIDATION_PLAN.md` §G7 asks for more.
   - **Commands tried from a clean environment** stand on the page under "not blocking". For a release that is right, for the gate it is not.
   - **The comparisons of the classical controller with learning** are missing. The open question is G7-1 in `docs/G7_PLAN_DRAFT.md`: G3 closed without a learned skill.
   - **A runnable demonstration** needs the 35 files, so it waits for the licence answer.
   - What the release and the gate say about **G5 and G6** is not named either.
   - `PROPOSAL`: one short table "Still missing for the gate", apart from "blocks a release".
2. **The fourth command of the new README section fails in the small clone** that the README itself points to (`FACT`, clone: exit 2, input missing). It needs four more folders. With them it gives 20 of 20, exit 0. Add to `REPRODUCE.md` §0.1:
   ```bash
   git sparse-checkout add /experiments/D31_rl_qualification/results/ /experiments/D26_handoff_pilot/turn_pilot/ \
       /experiments/D42_carry_fixes/p1_scan.json /experiments/D43_a7d_options/results.json
   ```
3. **Eight published records are explained nowhere:** `offset_fix/runs/full_rc3_*.json`. All eight say "not passed". The report has the starts of this variant (22 of 24 void), but not these full runs, which were stopped. One sentence in `OFFSET_FIX_REPORT.md` avoids a wrong impression: "The full runs of rc3 were stopped after eight; all eight are void starts and are not counted."
4. **A dead link:** `docs/release/THIRD_PARTY_NOTICES.md` links to `LICENSE` in its own folder; the file is two levels up. The other 73 links in the changed pages work.

**And:** the automatic tests run only on `main`. This branch has never seen them. Start them once by hand on the branch before the merge.

## 3. What becomes public

`FACT`: I searched every object the merge brings, not only the last state: 1,694 file versions, 30.0 MB, and the messages of all commits. JSON files were also read as data, so that escaped text is found. There are no binary, packed or encoded parts; all 1,583 JSON versions can be read.

| Searched for | Found |
|---|---|
| Windows login, computer name, e-mail addresses, passwords and keys, telephone numbers, session numbers | nothing (only made-up addresses in tests) |
| Names of the user's other projects | nothing |
| Local paths | the project's own folder on the record computer and the Linux user of the test system, in a few pages and two scripts. Both already stand in hundreds of files on `main` |
| Robot files, CAD, magnet tables | no such file. Only their names, sizes and checksums. The builder refuses CAD |
| Paper | no content, two mentions of a folder name |
| Attribution to an AI tool | none in the commits. The pages say, as `main` does, that reviews were made by AI assistants |
| The project owner's name | in one more draft, `docs/release/CITATION_DRAFT.cff`, like the one that is on `main` already |

I also listed every kind of text that stands inside the records: names of steps, grasps and turns, reasons for a failure, checksums. Nothing else.

## 4. The records and plans are the right ones

| Group | Compared with | Result (`FACT`) |
|---|---|---|
| Plans `batch` and `batch_greedy`, 200 | the two committed summaries: turns, cost, operations, failure, search, edges, clearances, choices | **200 of 200 agree** in every field |
| Plans `batch_dfs_nowrap_partial`, 55 | no summary of its own is committed | counted in D35's committed table (264 plans), not compared one by one. None is a copy of a `batch` plan |
| First fresh check, 280 | job list and `starts.csv` | names as in the job list; **280 of 280** starts and 72 of 72 paired rows, to the last digit |
| Second fresh check, 380 | the same | **380 of 380**, 76 of 76 |
| Stress map, 168 | `episodes.csv` | **168 of 168** |
| Oracle baselines, 160 | `phaseA.json` | void starts, failed and reachable seeds equal in all four groups |
| Offset fix, 220 | `dev_summary.txt` | number, middle and largest tilt equal in all nine groups of starts |
| Squaring, 95 | its two summary tables | 45 runs rebuilt equal by the committed program. The other 50 are short start tests; not compared |
| Cause analysis, 9 | `runs_summary.csv` | 13 of 13 values |

**Clone:** the programs for both fresh checks, the stress map, both baselines and the squaring tables were run again. Every committed file came out with the same content.
`INFERENCE`: a repeated or development record under the same name would have shown in the groups compared to the last digit. The 17 records in the three `validation_runs` folders and the 50 short tests cannot be checked against a table; their folder names say what they are.

## 5. Signed-off pages, results, frozen paths

- **Frozen paths:** none of the 1,638 files lies under a frozen path of G1, G2 or G4 (checked by program against the lists in the runners).
- **The seven G3 pages:** only sentences about where the records lie were changed, each with its date. No number, table or conclusion was touched. Two are marked "Note" or are a paragraph of their own; in the other five the old sentence was replaced, and the new one says that the files "were git-ignored before". That is enough.
- **The other pages** of D14 to D41: added notes, and one corrected size in D14.
- **Two outputs of the number check** of the technical report have new checksums, because the report and the log changed.

## 6. The README section and the corrections

- **True and plain.** It names what is not checked: the 35 files, a real rebuild, another computer.
- **The corrections are right** (`FACT`): two of the three false alarms were replayed (s28148, s28150); memory 0.7 instead of 1.1 GB; M1, M4 and M5 failed.
- **Commands in the clone:** `verify_g3.py` exit 0, PASS. `verify_g2.py --no-artifacts` exit 0, equal to the committed verdict, tried with an empty stand-in for MuJoCo, which I was not to load. `check_readme_claims.py` see section 2. `g4_verdict_ro.py --no-artifacts` 7 of 10, as documented.
- **Not run:** `verify_g1.py` (2.1 GB of memory, more than I was allowed) and the installation of the environment.

## 7. The package tools, K1 to K7

**All seven repairs are right, and they fail on the safe side.** Tests: 296 passed, 1 skipped, 4 expected failures, exactly as the page says. When the old test cases were taken over, no assertion was changed.
My own tries: 17 made-up reader's pages, 14 names, three commits.
- The line "Released" is not accepted in a comment, a code example, a quotation, twice, or with another version. A commit that is not on `main`, or not checked out, is refused.
- **What still passes** is a page that has the line "Released" and besides says in other words that there is nothing yet, or has the line inside a `~~~` example. The maintainer's page names the first case. Whoever writes that line decides. No repair needed.

## 8. Are 28 MB of records right for `main`?

**Yes** (`PROPOSAL`: leave them in `main`).

| Place | For | Against |
|---|---|---|
| **`main`** | Five pages call the plans "committed"; counts behind the stand limit rest on them; checksums and commit go together; one download. **They take only 3.3 MB packed,** beside 2.2 GB of history and 3.3 GB of files today, so about 0.15 % | cannot be taken back; 1,611 more files |
| Release attachment | no growth of the repository | there is no release yet; a reader checks a second source; pages and scripts would have to be changed |
| Separate branch | small `main` | nobody finds it; the scripts count too few plans there **without a warning** |

For the large traces (199 MB) the release attachment stays the right place, as the guide says.

## 9. What the user must decide

Nothing for this merge, if the four corrections are made. **For the release** the list in the checklist is right: publish or first ask about the licence of 25 files; the one measured length; channel, version and notice text; what the release says about G4. **For the gate** he must also decide how the comparison with learning is met (G7-1), and whether a clean second computer is wanted.

## 10. Waits for MuJoCo, or not checked

- `verify_g1.py`, `verify_g2.py` with the real package, the test suite, the installation, the viewer command.
- The clearances inside the plans; the 55 plans of the partial batch one by one.
- The package from the real 35 files; Windows.
- The text of `REPRODUCE.md` beyond sections 0 and 7.3, and `ARTIFACT_BUNDLE_README.md` line by line.
- Whether the licence texts are complete in law.
