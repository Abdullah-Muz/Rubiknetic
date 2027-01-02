# D72: the evidence of the G4 freeze (step 14 of FREEZE_PROCEDURE_R4.md)

`PROPOSAL`, written 2027-01-01 while step 13 was still running. Nothing of the evidence is here yet, and no draft is applied.

| file | what it is |
| --- | --- |
| `collect_step14.sh` | copies the evidence into `evidence/`, or refuses and leaves nothing behind |
| `ROW_DRAFTS.md` | the log row P-313, the G4 line of the gate table and line 3 of the validation plan, each for "passed" and "failed" |
| `test_step14.py` | tests of both, and of what a later seed search makes of the copies; made-up folders only |

## How to do step 14

1. Wait until the last line of `step13.log` is `STEP 13 END`.
2. In WSL, from the repository: `bash experiments/D72_g4_after_freeze/collect_step14.sh $HOME/g4_scored_prep experiments/D72_g4_after_freeze/evidence WORDS`. `WORDS` is a file outside the repository with one private word per line (names of persons, names of other projects). The script also looks for the computer's name, Windows user folders and mail addresses.
3. If it refuses because a check has not passed, add `--failed` in front of the source. Then `FAILED.txt` says what is wrong.
4. Fill in the drafts, commit, run command 7 of the procedure, push.

## Which files, and how

Source: `$HOME/g4_scored_prep`. Sizes and checksums are `FACT`, read on 2027-01-01. `evidence/ORIGINALS.sha256` holds the checksums of all originals, `evidence/SHA256SUMS` those of the copies.

| file | bytes | sha256 | in git | why |
| --- | ---: | --- | --- | --- |
| `seed_search.json` | 779,049 | `5a8964dad03ca8f26a952702671addbb2c7db63898e6cebf0ccb83f3feba714a` | packed (88 kB) | report of step 9. **Nine file names of the private CAD folder are left out**, see below; so the unpacked copy does not have this checksum |
| `seed_search.log` | 222,679 | `a7519fa71c715539d3d0a84d560d88652448233f066d2b3f2857c922313971ed` | packed (34 kB) | its 1,357 lines with scored seeds would all come back as lines to be read by hand |
| `provenance_report.json` | 24,060 | `94196cd88b116918245c90088168297ac0d3b80065748e091ef9277530d14aa5` | packed (4 kB) | report of step 10 |
| `skeleton.json` | 16,251 | `91630a1803e7610eb1759a566d01a4653299f21a844639df5f7fe1d4c9405122` | packed (1 kB) | the registration says it is kept |
| `provenance.log` | 1,421 | `7c460038326fb2cfa68b71edc0fc6dd9543d3995b87beb70982bc3ce668226e2` | as it is | the file has this name, not `provenance_report.log` |
| `step13/STEP13_READING_RULES.md` | 1,373 | `c4e88f99c3fd11859e03335f5345c077439bf624117f8bf91bd17d52649e27e8` | as it is | written before the checks |
| `step13/step13.log` | growing | after the end | as it is | |
| `step13/indep_clean.log` | 487 | `4b7df0001c35ff36dee032f43a8850eab32522cf6cdfd318f4203c34887fa91c` | as it is | |
| `step13/indep_poison.log` | 751 | `6c2cc932667c23f1584ab66b18e396ed8746505ed494db4c95cbec64d79619aa` | as it is | |
| `step13/indep_compare.log` | 144 | `52d1b4eaeab925c0c88e17bb7893f22a226d050fd2baaf965352568e5d14ebd6` | as it is | |
| `step13/regress.log` | 5,221 | `13510e16b4141e2f479c54f2d230df8e564132f7a978ef67c194f894d5927abf` | as it is | |
| `step13/regress_compare.log` | 323 | `8e2ddf8487b23811c2c815eaada6f4d0d463dea07415872fc87061c15cc7f670` | as it is | |
| `step13/indep/indep_clean.json` | 198 | `7fb262e18beeb1ac4dadb4aa87d32f1e424a7b318196970bb6e1110b4c4a5a3a` | as it is | |
| `step13/indep/indep_poison.json` | 557 | `79c5f0ef3d2d7fb100a9ec4b8654e8445aea4693d1e2bc2729b80d88ea7f0801` | as it is | |
| `step13/indep/indep_clean.npz`, `indep_poison.npz` | 1,547,452 each | `c338e71897d15b3733b4284c643c0d6866c6b7fff36963ce13fe154ef0403b2c` (both) | checksum only | git has the same bytes: `D28_g4_planner/seq_dev/p185/indep/` |
| `step13/regress/trace_29899_c1.npz` | 5,957,245 | `723aa711cd37f96fb244c9c90dba89d4bcae7ffd27596da78853f7ae8e4d9444` | checksum only | git has the same bytes: `seq_dev/p185/regress/` |
| `step13/regress/signals_29899_c1.npz` | 2,780,426 | `3b3be3ea1f1f06740259cc4550639b05ef2d213a57d2b65f897e9722b9887c65` | checksum only | the same |
| `step13/regress/tour_29899_c1.json` | 112,091 | `ecda8867f1a0225e5d3f49ba4c7e88c0bd5af3a47677910005801d941ed3911f` | as it is | the tour's record |
| `step13/freeze_tests/freeze_tests.log`, `groups.json`, `pytest_*.txt` | being written | after the end | as it is | |
| `step13/freeze_tests/junit_*.xml` | being written | after the end | checksum only | each names the computer; the counts are in `freeze_tests.log` |

Left out, not part of step 14: `scored_trials.json` (git has the same bytes, `cc990053...`), `scored_trials_1.json` (the list before P-310), `compile.log`, `before.txt`, `compiler_commit.txt` (steps 4 to 7) and the folders `gaps_work*`.

**A finding beyond the regression rule (`FACT`):** the two arrays of the regression and the two of the independence check are not only equal in their common part, the whole files have the same sha256 as those of P-185.

## What is private in them

- **Left out:** the nine names under `third_party_cad/` in `seed_search.json` (its list of files too large to read). They are names only, no content; four of them occur nowhere on `main`. The script writes `(name left out)` in their place.
- **Left out:** the computer's name, in the `junit_*.xml` only.
- **Stays, because `main` has it already:** the paths `/home/fwdev/...` (515 files on `main`) and `/mnt/c/dev/Rubiknetic`, and the name of the WSL user in one `ls` line of `provenance.log`.
- **Stays, to be named:** `seed_search.json` and `.log` list branches that exist on the laptop only: `g4-freeze-text-final`, `paper-draft3`, `privacy-username-redaction`, `rehearsal-merge-2026-12-24`. The second and third are named on `main` already. The hits quoted from them are their versions of files that are in git.
- **Not found** in the files that are finished: names of other projects, the user's name, mail addresses, CAD or magnet data. The tests' files are to be looked at when they are finished; the script does it.

## Why packed: the condition of the procedure

A later seed search must not take these reports for tours that have been flown. `FACT`, from `E9_scored_g4/seed_search.py`:

- It reads every file of the folder and of every local branch. In `.json` and `.jsonl` a scored seed, draw or plan name counts as a use and **stops the search** (FAIL), unless the file is on its list of known uses or named with `--own`. That list is frozen.
- In other text (`.log`, `.md`, `.txt`) a scored seed gives a line to be read by hand. It never decides.
- It never reads the content of files with certain endings, `.gz` among them. It does look at their names; none of these names holds a seed.

Shown in `test_step14.py` with made-up copies in a small repository, once over the folder and once over a branch: packed, the search says PASS with 0 hits; each of the three JSON files laid beside them unpacked makes it FAIL.

**Limit:** packing hides the files from the search. That is right here, because they are reports about the seeds and not flights, but nobody should pack a record of a flown tour.
