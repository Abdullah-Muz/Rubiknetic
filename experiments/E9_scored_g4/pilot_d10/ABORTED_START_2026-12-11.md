# D10 pilot: start of 2026-12-11 abandoned (no record written)

- Started 2026-12-11 17:58:48 UTC (09:58 PST) by the user in their own WSL terminal, smoke mode, at commit
  `4c8a818`; STARTS entry k=1, free memory 13.7 GB, 6 of 6 trials to run.
- Ended no later than 12:00 PST the same day, during the first tour (28145), because the development machine was
  retired (see `docs/HANDOFF_2026-12-11.md`). No trial record had been written at 11:00 PST; the partial output folder `run/` and
  `logs/` were not committed.
- Restart on the new machine from scratch: `run/` must not exist (otherwise the runner resumes), then
  `bash experiments/E9_scored_g4/pilot_d10/run_pilot.sh` in the foreground of the user's own WSL terminal, after the
  cross-host bit-identity check in the handoff document.

## Correction 2026-12-11 (evening)

The development machine was not retired; the user is keeping it. The run was stopped mid-tour 28145 (its `start1.log`
ends after setup with no exit line). The partial `run/` (MANIFEST.json, STARTS.txt only) and `logs/start1.log` were
moved out of the repository, so the restart begins from scratch on the same machine and needs no cross-host check.
