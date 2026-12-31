# Run card: the 30 scored plans, their gaps, the scored list (steps 4 to 7 of `FREEZE_PROCEDURE_R4.md`)

2026-12-31, second version. **Not started and not approved** (P-303 names the scored plans as not approved). It computes plans; no tour flies, nothing is frozen. Tried from block 0 to block 4 with made-up plans, plan list and gaps, the other programs real: Ctrl-C, an error of our own, a killed worker, a power cut, a plan that touches, a gap below 5 mm. No real plan or gap was made with it. Read by a second reader (`REVIEW_R4.md`, "Reading before the 30 plans"), block 2 is his.

**Before:** the user's yes, with its row in the log; steps 2 and 3 on `main`; no other computing job of this project. **Where:** one visible WSL window (Ubuntu-24.04) in `/mnt/c/dev/Rubiknetic`, on `main`, up to and including step 10 always this same folder. **Until step 7 is done nobody merges, switches or edits in this folder:** a later piece would load the changed program. **How long:** step 4 about 6.5 to 7 hours alone, beside heavy work up to twice that (`INFERENCE`: 751 s per plan in round 4, one process, about 0.7 GB), steps 5 and 6 about 20 minutes (9 to 13 s per plan and grip), step 7 seconds. Set the computer to never sleep while plugged in.

```bash
# 0. every new window begins with this block
cd /mnt/c/dev/Rubiknetic; P=/home/fwdev/.venvs/rubiknetic/bin/python; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=$PWD/src
E9=experiments/E9_scored_g4; D28=experiments/D28_g4_planner; D64=experiments/D64_scored_plan_checks; PLANS=$D28/results/compiled/scored_g4; KEEP=$HOME/g4_scored_prep; mkdir -p $KEEP
NOTE="G4 scored list, c1 only; first draws and replacements; ranks 1-4,7; 10 mm carry stand gate"
# 1. once, before the first plan: clean tree, right programs, the commit of the compiler (it stays the same for every plan and every replacement)
git status --porcelain --untracked-files=no        # the first one can take 5 minutes and more: let it run
$P -B tools/install_artifact_bundle.py --check; $P -B $D64/gap_check.py pin          # expected of the three: nothing | in order | ebe5449a...
[ -e $KEEP/compiler_commit.txt ] || git rev-parse HEAD > $KEEP/compiler_commit.txt
# 2. (step 4) the plans, in six pieces of five; the same block goes on after any break
free4() { until awk '/^MemAvailable:/ {exit !($2 >= 4194304)}' /proc/meminfo; do echo "$(date +%T) waiting for 4 GB of free memory"; sleep 60; done; }
whole() { $P -B -c "import json, sys; sys.exit(any((r['fail'] or {}).get('kind') == 'harness' for r in json.load(open(sys.argv[1]))['records']))" $1 2> /dev/null; }        # there, readable, no error of our own
compile() { local out=$D28/results/compile_scored_g4_k8x568sg10_$1.json
  whole $out && { echo "piece $1 is done"; return 0; }; free4
  (cd $D28 && timeout --foreground 3h $P -B compile_batch.py --seeds $2 --k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568-sg10 --workers 1 --keep results/compiled/scored_g4 --note "$NOTE" --out results/compile_scored_g4_k8x568sg10_$1.json) 2>&1 | tee -a $KEEP/compile.log; local rc=${PIPESTATUS[0]}
  [ $rc = 0 ] && ! whole $out && { echo "piece $1: an error of our own, see above"; rc=1; }; return $rc; }
ALL=0; for x in 1:533000,533001,533002,533003,533004 2:533005,533006,533007,533008,533009 3:533010,533011,533012,533013,533014 4:533015,533016,533017,533018,533019 5:533500,533501,533502,533503,533504 6:533505,533506,533507,533508,533509; do
  compile ${x%%:*} ${x#*:}; rc=$?; [ $rc = 124 ] && { echo "piece ${x%%:*}: no end within 3 hours (a killed worker hangs for ever); once more"; compile ${x%%:*} ${x#*:}; rc=$?; }
  [ $rc = 0 ] || { echo "STOPPED in piece ${x%%:*}"; break; }; [ ${x%%:*} = 6 ] && ALL=1; done; ls $PLANS | wc -l
[ $ALL = 1 ] && git add $PLANS $D28/results/compile_scored_g4_k8x568sg10_*.json && git commit -m "G4: the scored plans, first draws" && git log -1 --stat | tail -3        # at once; if it fails: commit again, NEVER git reset
# 3. (steps 5 and 6) the list of all plans, then their gaps
$P -B $D64/plan_table.py write --code $PWD --plans $PLANS --before-list c1 --out $D64/results/scored_g4_first_list.json
$P -B $D64/gap_check.py measure --code $PWD --table $D64/results/scored_g4_first_list.json --work $KEEP/gaps_work --out $D64/results/scored_g4_gaps.json; echo "exit $?"      # 0: measured, whatever the gaps are; 2: refused
# 4. (step 7) the scored list
$P -B $E9/scored_list.py --skeleton > $KEEP/skeleton.json
fill() { rm -f $KEEP/scored_trials.json; $P -B $E9/fill_scored_trials.py --seed-list $KEEP/skeleton.json --plans $PLANS $(printf -- '--summary-json %s ' $D28/results/compile_scored_g4_k8x568sg10_*.json) --compiler-commit $(cat $KEEP/compiler_commit.txt) --min-free-mem-gb 2.0 --out $KEEP/scored_trials.json "$@"; }
fill; echo "exit $?"
$P -B $E9/scored_list.py $KEEP/scored_trials.json && $P -B $D64/gap_check.py confirm --code $PWD --result $D64/results/scored_g4_gaps.json --list $KEEP/scored_trials.json && cp -n $KEEP/scored_trials.json $E9/scored_trials.json && cmp $KEEP/scored_trials.json $E9/scored_trials.json &&
git add $D64/results/scored_g4_first_list*.json $D64/results/scored_g4_first_list*.md $D64/results/scored_g4_gaps*.json $E9/scored_trials.json && git commit -m "G4: scored list and gaps of its plans (before the freeze)"
# 5. for the open place SCORED CARRIES of the text: how often arm A's joint 2 goes beyond 116 degrees (round 4: 2 of 47 carries, 2 of 10 tours, 120.0)
$P -B - $PLANS $E9/scored_trials.json <<'PY'
import json, math, sys
from pathlib import Path
use = {Path(t["plan"]).name for t in json.loads(Path(sys.argv[2]).read_text())["trials"]} if len(sys.argv) > 2 else None
top = [(f.name, max(math.degrees(q[1]) for q in o["plan"]["chosen"]["waypoints"])) for f in sorted(Path(sys.argv[1]).glob("seq_*.json")) if use is None or f.name in use for o in json.loads(f.read_text())["ops"] if o["op"] == "carry"]
over = [x for x in top if x[1] > 116]
print(f"{len(over)} of {len(top)} carries, {len({n for n, _ in over})} tours, largest {max(m for _, m in top):.1f} degrees")
PY
```

| `fill` ends with | Meaning | Then |
|---|---|---|
| 0 | the list is written | go on in block 4 |
| 3 | a plan could not be made, **touches**, or has a turned place **out of reach**. By the rule the next draw replaces it (P-278 rule 1, P-300 rule 1); no question. It prints the draws | `compile r1 <printed draws>` (in a new window first block 0 and block 2: all pieces are done, and `compile` exists again), then the last line of block 2 once more (the commit). Rename the old list and result (`mv` of `scored_g4_first_list.json`, `.md` and `scored_g4_gaps.json` to `..._1.json`, `..._1.md`; the last line of block 4 commits them, too: they show why a draw was replaced). Then blocks 3 and 4 for **all** plans, with a new work folder (`gaps_work_1`) |
| 1 or 2 | refused; among other things **more than one replaced tour** (the 5 % limit), a path that could not be measured, a program that changed. (A plan that ended with an error of our own does not come this far: block 2 stops in that piece, and the same block makes the piece again) | nothing is frozen; back to the user or to whoever repairs it. No plan is exchanged by hand |
| **4** | **a gap below 5 mm without contact** | **the user decides, with the printed lines before him: go on with all 30, or stop.** No single plan is exchanged. After his answer a row in the log, then `fill --decision-row P-NNN` (in a new window first blocks 0 and 2 and the line `fill() ...`) and **only the lines of block 4 behind it, from `scored_list.py $KEEP/...` on**: its own `fill` without the row would end with 4 again |
| 5 | he has stopped it | the list is not used; plans and gaps are kept and reported (P-278 point 7) |

**What stops it:** Ctrl-C at any time; nothing unfinished is committed. A piece begins only with 4 GB of free memory. If the kernel ends the worker, the program would wait for ever: after 3 hours the piece is broken off and made once more. **After sleep:** it goes on by itself. **After a power cut, a closed window or Ctrl-C:** a new window, block 0, then the same block again. A finished piece is not made twice; the broken piece of five is made again from its beginning (at most about one hour; the same draw gives the same plan, and step 10 proves it). `measure` goes on at the plan where it stopped. If `git add` was done but not the commit: commit again, never `git reset`, never `git clean`.
**Nobody chooses:** the draws are fixed by the seeds (P-187). Keep `$HOME/g4_scored_prep/compile.log`; it lies outside the repository. A plan that looks bad but passes these rules stays.
