# D49 C11 — G6 record storage policy (PROPOSAL, not in force)

**Status: `PROPOSAL` for the user (D48 D-9). Nothing here is decided; no existing record, runner or frozen file is
changed.** Tool: `src/rubiknetic/g6/ledger.py` (tests: `test_d49_ledger.py`).

## Problem (`FACT` / `INFERENCE`)

- `FACT` (D48 §1.1): G4 records take about 47 KB per simulated second (json + `trace.npz` + `signals.npz`); the D10
  pilot's six records with arrays are committed to git (for example s28146: 268 KB json, 7.8 MB signals, 17 MB trace).
- `INFERENCE` (D48 §1.2): a full solve is about 1,930 simulated s, so about 90 MB per solve record; 30 solves about
  2.7 GB, 100 solves about 9 GB. That is not workable as ordinary git content.
- `FACT` (D10 records): each record already carries `array_files: {trace|signals: {file, sha256}}`, written by the
  G4 runner, so the JSON record pins the bytes of its arrays.

## Proposal

1. **What goes into git:** every record JSON (small: 80-270 KB for six-move tours, `INFERENCE` about 1 MB for a full
   solve), the runner's MANIFEST / STARTS / LEDGER files as today, and one **array ledger** per run directory
   (`ARRAY_LEDGER.json`, written by `python -m rubiknetic.g6.ledger build`).
2. **What stays outside git:** the `*.npz` arrays, in an archive directory (for example
   `~/rubiknetic_archive/<run>/`, plus at least one off-machine copy). The archive is write-once: files are never
   edited or replaced; a ledger is never overwritten (the tool refuses).
3. **Ledger content:** per file the relative path, byte size and SHA-256; canonical JSON (sorted keys) so that git
   diffs are readable. `sha256sum` export for checks without Python.
4. **Verification (any reader holding the archive):**
   - `python -m rubiknetic.g6.ledger verify ARCHIVE --ledger ARRAY_LEDGER.json` — every ledgered file present, same
     size and hash; unledgered `*.npz` files are reported as `extra` (a failure);
   - `python -m rubiknetic.g6.ledger check-records RECORDS_DIR --ledger ARRAY_LEDGER.json` — the records' own
     `array_files[*].sha256` agree with the ledger (two independent hash sources: runner at write time, ledger at
     archive time).
   `FACT` (test): on the committed D10 records, a ledger built from the committed arrays matches all 12
   record-embedded hashes.
5. **When:** for blocks above 10 solves (D48 D-9 a). Smaller pilots may keep committing arrays as D10 did.
6. **Verdict dependency:** the G6 verdict (`g6_verdict.py`) needs only the JSON records; the G4 criteria read a trace
   only for TF5 latency and reported carry values. A G6 verdict run therefore does not need the archive, but an
   audit or RCA does, and must run `verify` first.

## Open points for the user

- Archive location and the off-machine copy (another disk, cloud bucket, release asset).
- Whether git LFS is preferred to a plain external archive (D48 D-9 "what would change it").
- Retention: keep every array, or keep arrays only for failed solves plus a sample of passes (hashes kept for all).
- Whether the G6 runner should write the ledger itself at the end of a run (frozen-runner change: not proposed for
  the G4 runner; a G6 runner would do it in its own code).
