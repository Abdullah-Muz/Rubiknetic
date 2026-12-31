# D46: C2c verification runs before merge (P-198)

Two development runs on branch `g4-a7d-c2c` (002e3a9), run by the user in WSL on 2026-12-13 (UNSCORED; development
seeds only: 29899 is the regression seed, 28148 is D10 pilot data, development under P-193 (c)).

| Run | Command (from `experiments/D28_g4_planner`) | Result (FACT) |
|---|---|---|
| `regress/` | `seq_tour.py --seed 29899 --hold c1 --plan results/compiled/d22_tour.json --stop-after 5`, then `cmp_prefix.py` against `seq_dev/p185/regress` and `../D26_handoff_pilot/turn_dev4` | **Bit-identical** to both references (trace 1 array, signals 407 arrays, 0 diffs each); 9 ops, 5 handoffs, no stop, final state as expected. Every release decided in its first window. |
| `s28148/` | `seq_tour.py --seed 28148 --hold straddle --plan results/compiled/pilot_d10/seq_528148.json --stop-after 8` | **No stop.** 13 ops, 8 handoffs, final state as expected, 0 unsupported steps. Release k=7 (the D10 A7d false stop): window 1 mean −0.648 N, slope 10.6 N/s → re-check; window 2 mean +0.585 N → ok, 0.30 s after the separation point (the D10 record and D41 R1 give the same first window: −0.648 N, 10.60 N/s). Releases k=1/3/5 ok in the first window. The criteria's C2c consistency checks find nothing. |

Interpretation (INFERENCE): the executor's C2c is integrated correctly, leaves releases that resolve in the first
window bit-identical, and resolves the D10 false-alarm case as designed. It says nothing about real drops in the
E_z geometry (D45 injection tests, deferred by P-198).

## Raw files that are not committed in this folder (added 2026-12-26)

The time traces of both runs stay on the record host. The two of `regress/` are in the repository all the same: the run repeated its reference byte for byte, so they equal the files of the same names in `experiments/D28_g4_planner/seq_dev/p185/regress/`. The two of `s28148/` are nowhere in the repository. The results above are in the committed `tour_*.json`, `cmp*.txt` and `run.log`.

| File | Bytes | SHA-256 |
|---|---|---|
| `regress/signals_29899_c1.npz` | 2,780,426 | `3b3be3ea1f1f06740259cc4550639b05ef2d213a57d2b65f897e9722b9887c65` |
| `regress/trace_29899_c1.npz` | 5,957,245 | `723aa711cd37f96fb244c9c90dba89d4bcae7ffd27596da78853f7ae8e4d9444` |
| `s28148/signals_28148_straddle.npz` | 4,041,803 | `92b520a9552ce5d449d0cba88663d901a1849f80d20533bda19f17dd6a962a14` |
| `s28148/trace_28148_straddle.npz` | 8,626,799 | `6e5ebb180502eeb25016a5ef5605e0d56f112b9597335af8ab8286cf381ddd05` |
