# Fourth look: the list of files for the G6 real start

2026-12-25. Independent. Subject: `g6-offline-tools` at `37e53ec3` (base `3407818f`), after the failed start (P-250). UNSCORED.
Own files: `docs/review_g6_compiler_guard_2026-12-24/test_fourth_look.py` (29 tests, all pass) and `trace_outside.py`. Not loaded: MuJoCo, `planner.py`, any model. No real start.

## Result

**READY for a second try, if the user allows one.** "Ready" means: no file is missing by three routes that do not rest on each other. It does not mean that the start will succeed; most of it has never run in the guard (section 5).

**My own part in the failure:** in my first look I named the chain E7, E4, E5, D10, D13 and did not follow E4 to E1. I then took the list of programs as given.

## 1. The 23 explanations: all right

I read each place and who calls it.

| Places | Why the compiler does not get there |
|---|---|
| 4 lists of names (`..._FROZEN_PATHS`) | only joined at import; used in questions to git before a scored run |
| 4 in E4, 3 in E5 (tables, checks, their hashes) | called from trials, start checks and records only. The compiler takes from E7 the piece gap and the edge radius, nothing else (`hold.py`, `m7_params`) |
| 3 in D13, 1 in `magnets.py` | a run's results; the compiler builds no magnets. `robot_spec` calls only `MagnetSystem.uninstall`, which opens nothing |
| D8, `OUT` | a folder's name, put together at import; nothing is opened |
| 3 in `build_model.py` | called by `build`, which only command lines call. The compiler opens the finished model |
| `sha256_file`, `graph.load`, `calib`, `robot_spec` | they do run; what they open is on the list |

Also tested: none of the 23 is called at the top level of a listed program.

## 2. My own route

- **Trace.** I imported the real programs once in an ordinary process, with the author's stand-ins for MuJoCo and `planner.py`, and let Python write down every file opened and every program run. **Programs run and not listed: none. Data opened: the three tables, nothing else.** This does not use the walk and does not depend on entries among the modules; it would have shown E1.
- **Names made at run time:** ten places in the listed programs (`getattr` with a variable, one `__import__('hashlib')`). All ask for number fields of a setting or a model; none leads to a file. The walk does not see such places; shown with a toy.
- **Default arguments, class bodies, decorators, `try`, a function called at import:** the walk follows them (toy). A path made in a loop becomes at least an open question.
- **Late library parts:** the functions of numpy and scipy that the compiler's programs name (rotations, linear algebra, random numbers with a seed, percentiles and others) run in the guard with the list's own modules, before and after "ready", also when their first call comes after "ready". Same numbers.
- **What a mesh could draw in:** none of the 8 OBJ files names a material library. The model's text has no other file than its meshes.

## 3. The private files: right

- I read the model as XML, not by pattern: 34 files, each at the place that the text names, with the listed hash. At least three contents really lie in more than one folder, so the second fault was real and is repaired.
- No mesh name stands in the changed programs, tests, list, page or result of the first start, nor in what the comparison prints.

## 4. Guard and the one try

- `g6_guard.py`, its inside, `g6_compile_inside.py` and `g6_compile.py` are byte for byte those of `00c915b4`. My 95 tests of the third look still pass.
- The checks come before the result file is opened and before the start. A missing file gives code 22, no result file and no start (author's test, and read). The rehearsal does start a guarded process, but with stand-ins; it is not the try.

## 5. What can still fail

`FACT`: the first try ended inside the chain of imports. By the order in `compile.py`, MuJoCo **and the real `planner.py`** had been imported by then. Nothing later has run in the guard: not the changed `compile`, not the timer, no model.

What I would expect, the likeliest first:
1. **Other numbers than outside** in the last digits: code 23. That is a loaded compiler, not a failure.
2. A call that MuJoCo makes while building a model or in `mj_collision`, which reading did not show.
3. The timer's callback from C into Python after "ready".
4. Memory: 1,202 MB outside with every model built twice; the limit is 1,500. Probably enough.

**2 and 3 can be tried without the real start** (`PROPOSAL`): a made-up model in the guard, two boxes and one made-up mesh, built once, one collision question after "ready". It needs MuJoCo, so not before the aiming run has ended, and a word that this is allowed; it uses neither robot, compiler nor the one try. It would answer nearly all open questions about calls. I recommend it first, because the user has already lost one try. It is not a condition.

Small: the page says that the planner's program was only replaced here. The failed try did import the real one.

## Tests

Own: 29 passed, and 95 of the third look again. Author's: `test_d49_compiler_reach.py` 15 passed, `test_d49_compiler_start.py` 19 passed, 1 left out (it loads the planner). 0 failed.
**Not checked:** anything after the imports with MuJoCo; the other test files.
**Deviation:** none. No command was refused.
