"""G5 (perception) scored-test infrastructure (D52; DRAFT PROPOSAL; NOT IN FORCE; UNSCORED).

Written 2026-12-19 on branch ``g5-s2-harness`` before the G5 pre-registration is frozen, so that the scored S2 / S8
tooling exists and is tested when the placeholders are decided. Nothing here has run on a real render: every test
drives the runner with a FAKE executor (``experiments/D52_g5_scored/fake_executor.py``); the real render + estimate
adapter (``real_executor.py``) is written but refuses to run (``REAL_EXECUTION_ENABLED = False``).

Modules (each is described in its own docstring and in ``experiments/D52_g5_scored/README.md``):
  placeholders   every pre-registration placeholder (PH ids) the tools depend on, with draft proposals; undecided
  registry       seed blocks, deterministic draws, skipped-draw rule, S2 / S8 trial lists pinned by SHA-256
  runio          file primitives: atomic record files, hash-chained STARTS / BEGUN / LEDGER, resume, _interrupted/
  attempts       hash-chained attempt registry with a heads file and a run-folder anchor (G6 review F2 design)
  runner         the scored runner (one process, injectable executor, memory gate, kill-resume, refusals)
  real_executor  the real render + estimate adapter (written, never run)
  truth          verdict-side ground truth from the cube state (geometric route)
  stats          verdict-side exact binomial statistics (scipy)
  integrity      verdict-side run-folder integrity (INVALID causes)
  verdict        the primary verdict (H1, H2, per-condition cells, UNKNOWN cap, camera faults, bumps)
  rescore        the independent re-scorer (no shared scoring code; cubie route, own statistics)
  combined       the combined verdict (requires agreement)
"""
