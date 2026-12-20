# Note for branch `g4-pr2-rca` (`tools/after_pilot_queue.sh`): the shared machine-wide lock (PROPOSAL; not applied)

Written 2026-12-20 on `g4-optionA-dev` (D57 revision 1, review M4). Nothing on `g4-pr2-rca` was edited. This note
lists what the queue side could add. The D57 launcher works without any of it.

## What D57 does now (`FACT`, `run_candidate.sh`)

- The machine-wide lock is the queue's own lock file:
  `/mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/out/queue/.lock`. The queue takes it with
  `exec 9> "$LOGDIR/.lock"; flock -n 9` (`after_pilot_queue.sh:195-196`) and holds it for its whole run.
- `run_candidate.sh` opens that file **read-only** (`exec 8<`) and never creates or writes it. If the file is absent,
  the launcher refuses. The file existed on 2026-12-20 (0 bytes, 17:23:44 UTC).
- It takes `flock -n 8` before the gate check of every heavy job and releases the lock after the job ends. Both
  scripts lock the same inode, so:
  - while the queue runs, no D57 heavy job starts (D57 waits with `--wait-min`, or refuses);
  - while a D57 heavy job runs, the queue's start-up `flock -n` fails, and the queue refuses (exit 2).
- D57's process gate also names `after_pilot_queue.sh`, `option_test.sh`, `run_candidate.sh`, `replay*.py` and
  `x_t18_variants.py`.

## Suggested changes on the queue side (for whoever maintains `g4-pr2-rca`; `PROPOSAL`)

1. **Wait instead of refusing when D57 holds the lock.** At start the queue uses `flock -n` and dies. With
   `--wait-min N` it could use `flock -w $((N * 60)) 9`, so that a D57 job in progress delays the queue instead of
   stopping it.
2. **Add D57 to the queue's process patterns** (`after_pilot_queue.sh:207,209`): `seq_tour_dev\.py` (already matched
   by `seq_tour`), `dev_compile\.py`, `run_candidate\.sh`. Today the queue would see a running D57 tour (`seq_tour`,
   libmujoco), but not the D57 launcher between two jobs.
3. **Do not delete or recreate `out/queue/.lock`** while a D57 launcher may run. D57 refuses when the file is absent,
   and a recreated file would be a new inode that an open D57 descriptor no longer shares. Cleaning `out/` between
   runs should keep the lock file.
4. Optionally, move both scripts to a neutral lock path outside either worktree (for example
   `/home/fwdev/.rubiknetic_mujoco.lock`). Both scripts would then have to change together. Until then, the queue's
   path is the shared one.
