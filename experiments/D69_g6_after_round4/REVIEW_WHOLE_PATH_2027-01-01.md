# Independent reading of the repair of G6's whole path

2027-01-01. Read: `2bc50e9b..cb11262e` (`g6-whole-path-repair`) and `WHOLE_PATH_2027-01-01.md`. The reader is an AI assistant and wrote neither. No simulation, no planner, MuJoCo blocked; `C:\dev\Rubiknetic_wt_g6_offline_tools` (`679dfc3c`) was only read and is unchanged. RAN = tried, READ = from the text.

## In short

**The repair is right and harmless, but it has a price that the page does not name:** on this branch run A does not count any more, so the prepared run B would be refused. There is a repair without that price (point 1, `PROPOSAL`). The tests were not made weaker. The script still let three things pass in silence; repaired here.

## 1. The guarded compiler

- **Content: as meant (RAN).** `d49_readonly.py` is byte for byte what `c243e622` made of it (`19c92959`): one path and one function, `aim_check()`. It imports nothing more, opens nothing when it is loaded, and gives no permission. No other of the 49 files names it. `aim_check.py` is not on the list, so a call inside the guard would fail, not pass.
- **All 49 checksums are right (RAN).** The one of `scramble.py` is that of its substitute without a generator (`g6_guard_no_generator.py`), on purpose.
- **Run A (RAN):** its stored result names the list of `679dfc3c`. With the new list `run_a_problems` says: "run A (seq_528164) is not SAME with today's guard and list". So on this branch **run B and the other stored plans wait until run A is made once more** (about 10 minutes of the compiler, with a yes of its own), and a finished answer of the long plans made with the old list would not count either. The page says only that the list "has another checksum".
- **In `Rubiknetic_wt_g6_offline_tools` nothing changes (RAN):** old list, old file, run A counts. Run B can be asked for there, as its card says.
- **`PROPOSAL`, not done here:** move the path and `aim_check()` out of `d49_readonly.py` into a file that is not on the list (only `g6_verdict.py` and tests call it), and put file and list back as they were. Then guard, list and run A hold on this branch too, and the judge's side cannot disturb the compiler's side again. To be decided before anything is run from here.

## 2. The stand-ins

Not weaker (READ, and the files RAN):
- **Whole path:** one stand-in less; G4's real `thresholds_in_force` is asked now. The offset comes from the fixture's own constant; that is no copy of the program, whose rule is another one (700000) and has its own tests.
- **Probe M2:** records of the robot of D10 are asked for by name, and the test itself checks that they lack the fields.
- **Pose log:** the field names are taken from the adapter. That agrees with the adapter by copying it, but the subject of this file is the pose log; that the adapter's list is G4's is asked elsewhere (`test_d53_executor.py`). Fine.

**The skipped tests (RAN, all 89 files, each by itself, with the script as it was):** 1822 passed, 204 skipped, 31 expected failures; none failed. One less passed and one more skipped than on the page, because my clone lacks the branch with the aiming programs.

| Skipped | Reason given | True? |
|---|---|---|
| 201 | "BLOCKED: would load the real planner" (196), "the guarded process would load ..." (5) | yes: the script's own hook says it at the moment of the load. They need a run that the user allows |
| 1 | slow, switched on by `RUBIKNETIC_SLOW` | yes; it asks the planner, too |
| 1 | the aiming programs are not in this repository | only in my clone |
| **1** | **"only meaningful when the whole D49 directory is collected"** | true, but then **nobody ever runs it,** for the script goes file by file. It compares the numbers of tests in `STATUS.md`. I counted by hand: three were old (34 is 47, 7 is 8, 31 is 33). Corrected there |

Two files are skipped as a whole (`test_d49_compiler_guard_data`, `test_d49_compiler_guard_handover`, 15 cases): "all 89 files pass" is true of 87.

## 3. `run_open_tests.sh`

A file that fails, or that is named in the script and gone, ended with 1 before, too. Three things did not (RAN in a made-up tree; `test_d49_run_open_tests.py`, 9 cases, 5 fail on the old script):

| Passed in silence | Now |
|---|---|
| a file found by `ls` only (most of them) that is deleted | compared with what git knows: "MISSING", exit 1 |
| a file in which **every** test was skipped: "exit 0", counted as good and never repeated | "exit 0, BUT NO TEST RAN", exit 1, asked again. The two files named above are named, but do not make the end a 1, or it would never be 0 |
| with changed files or without a commit: the "exit 0" of an earlier state was taken over, though the files had changed since | nothing is taken over; the old list is kept under another name |

With words after the command it still ends with 0 although files were left out; the last line names them. That is said in its head.

## 4. Not checked

Anything that loads the planner; the three files that are never run here; a real start of the guarded compiler. The new script ran in the made-up tree only, not over all files.
