# PR3: independent, sceptical look at the raw records (2026-12-24)

PR3 is **UNSCORED** and is never a G4 verdict. Its pass depends on the **crash exception V8**: start 2 was killed for lack of
memory, a third start was allowed, and two items of the kill-and-resume check, which read FAIL, are waived. V8 loosened a rule
after launch, before any result was seen. Whether WSL logged a crash of PR3's own worker was never checked (`syslog` not copied).

Method: own code in `independent_look/`, read-only on the records; neither scorer, `cube_logic` nor the executor is imported.
No simulation was run.

## Answer

Nothing found contradicts "10 of 10 tours pass". No missing, swapped, repeated or edited record was found, and no jump, freeze or
unsupported moment. The result is narrower than it sounds in four ways (findings 1 to 4).

## Findings by severity

**High: none.**

**Medium**

1. **The pass was partly lucky with sensor noise.** `FACT`: at s28166 handoff 13 the first release window had a load of 0.035 N
   (0.11 N needed) and was re-checked only because its slope was 3.16 N/s (above 2.5 needed). Without the noise the slope is
   2.91 N/s. `INFERENCE`: with the noise drawn again on the recorded forces, this release is stopped as a "drop" in 17 % of
   draws, although B held the cube with at least 18.0 N per finger. s28170 k7 gives 2.9 %, s28170 k5 0.2 %, the other 79 about 0.
   Same ten tours, new noise: about 19 % chance of at least one false stop, which fails the tour. Nearly all of it comes from one
   release, so the rate for new tours is very uncertain (exact calculation and options: `RELEASE_CHECK_RISK_2026-12-24.md`). `FACT`: 9 of 82 first windows lie below 0.216 N, the clean minimum
   behind the 0.11 N threshold (P-182).
2. **Ten tours say little about the tour failure rate.** See "Statistics".
3. **The turn angle rests on one measuring program.** `FACT`: the traces hold no cubie or layer angle. Both scorers read the
   executor's stored `observed_state`, `turn_error_deg`, drift and cubie penetration. I could confirm from other data: the right
   face was gripped in 60 of 60 turns (B's approach axis within 1.3 deg of it), both arms gripped, and the stored states equal my
   own cube model after every move. I could not confirm the angles themselves.
4. **Pad penetration has no limit.** `FACT`: the largest is 1.915 mm (s28166 t10, U2, turn ending at 320.9 s), then 1.910 mm
   (s28172 t8) and 1.896 mm (s28170 t10). All 60 turns exceed 0.5 mm, the limit for cubie-to-cubie penetration. It is systematic:
   turns on the +y side reach 1.27 to 1.92 mm, all others 0.76 to 1.19 mm. `INFERENCE`: this is the compliance of the pad model,
   not a one-off fault; whether a real pad gives this much is not shown. A pass does not say that it is acceptable.

**Low**

5. `FACT`: in 59 of 82 releases the check said "ok" while A still touched the cube (up to 0.99 s longer, at most 1 N in the
   longest cases). It shows that B carries load, not that A has let go. In every handoff A was fully clear by the last phase.
6. `FACT`: `wall_s` is not a reliable duration. It is 762 to 1,426 s shorter than the file times for the first three tours and
   156 to 213 s longer for s28167 and s28168. Cause not established. Pass or fail does not use it.
7. `FACT`: `PILOT_DONE` dates from start 2 (00:57Z on 12-23). The end of PR3 is shown by "start3 exit 0", not by that file.
8. `FACT`: the first 6.9 s of each tour (pick-up from the stand) are not in the trace, only summary values.

## 1. Identity (`FACT`, no problem found)

- Ten records, s28163-s28172, all c1. Seed, moves, plan, plan hash, operation list and commit match `trials.json`, the plans and
  the manifest. `trials.json` is byte-identical to the launch commit. All sequences and all array hashes differ.
- All 30 file hashes match the ledger. The start log's hash chain is intact. No record is newer than the ledger's last write.
- One late ledger line, explained: s28163 was written at start 1 and entered at start 2, as the scripted stop intends.

## 2. Physics (`FACT` unless marked)

- 164 handoffs, 60 turns and 51 carries are all visible in the finger forces. Each handoff has at least 3.5 s of double grip, and the
  giver's force ends at exactly 0. A held throughout every carry and turn.
- Weakest grip at any 5 ms sample: 15.7 N on the weaker finger (s28164, 433.73 s); the support threshold is 0.5 N. The
  executor's count over every step is 0 unsupported steps.
- Largest cube movement between samples 0.15 mm (30 mm/s). No two consecutive rows are identical. Time steps are all 5 ms.
- The cube's centre stays between 294.9 and 302.8 mm; the stand drops 30 mm, so the cube never rests on it.
- Largest finger force 51.2 N, always as A closes, nearly equal in all tours. Largest change 18.6 N in 5 ms.
- Cube orientation in both grippers follows the planned carries within 3.1 deg in all 164 handoffs.
- **Not visible:** force peaks shorter than 5 ms, and forces between cubies.

## 3. Margins

Five narrowest, one per quantity:

| Quantity | Value | Limit | Tour, time |
|---|---|---|---|
| Core rotation in a turn | 1.751 deg | 2.0 | s28169 t18 (R2), turn ending 548.1 s |
| Release check, slope that allowed a re-check | 3.16 N/s | above 2.5 | s28166 k13, 398.4 s |
| Release check, load that gave "ok" | 0.144 N | at least 0.11 | s28165 k17, 487.0 s (next: 0.148 N, s28170 k7, 216.2 s) |
| Drift of the other layers | 0.624 deg | 1.0 | s28169 t2 (L2), turn ending 71.7 s |
| B's closing aperture | 54.969 mm | 54.68 to 56.18 | s28170 k9, 265.8 s |

- Low load at s28165 k17 would have led to a re-check (slope 5.3 N/s); at s28170 k7 (2.0 N/s) to a stop.
- The largest use of any other limit is 57 % (aperture during a roll, measured from 54.6 mm). Handoff pose: 0.183 mm of 1 mm and
  0.687 deg of 2 deg. Cubie penetration: 0.167 mm of 0.5 mm.
- Tightest limit per tour, share used: s28163 54 %, s28164 70 %, s28165 76 %, s28166 79 % (the slope above), s28167 61 %,
  s28168 56 %, s28169 88 %, s28170 74 %, s28171 51 %, s28172 57 %.
- **Carry slip has no limit**, only a trigger on drift after the carry (largest 0.035 mm of 0.10 mm). Largest slip at the end of a
  carry: 1.842 mm (s28163 carry 2, 78.1 s). Largest in one holding segment: 3.328 mm (s28163, 462.2 s, two carries in a row).

**The four re-checked releases** (s28166 k5 and k13, s28169 k17, s28172 k15). `FACT`: A's pads still touched the cube 0.35 to 0.46 s
after the nominal separation point, with up to 1.6 to 2.4 N, which hides or reverses the load on B. B held at least 18.0 N per finger
and the cube moved at most 0.07 mm in B's grip. None was a near-drop. Under the rule before P-198 all four would have been stopped.

## 4. The resume

- `FACT`: the model-build message appears 1, 2 and 8 times in the three start logs: 11 tours begun, 10 recorded. The extra one is
  the reported s28165 attempt.
- `FACT`: that attempt ran for about 3 h 10 min and left no file. The only item in `_interrupted/` is a second name (hard link) of
  the finished s28163 record, with the same hash. s28163 was not run again.
- `INFERENCE`: no sign that the interrupted attempt influenced a record, or of an unreported repeat or selection. A tour's
  outcome is logged only when it ends, so how the lost attempt was going cannot be known. That a rerun gives the same tour was
  not tested here.
- `FACT`: no other file named after these seeds exists under the main tree's `experiments/`. Other worktrees and WSL folders were
  not fully searched.

## 5. The sleep

- **Tour running: s28166.** `FACT`: s28165 was written at 05:50:20Z and s28166 at 18:53:41Z; Windows logged standby from 06:28:29Z to
  16:48:44Z (37,215 s), with short wake-ups at 07:41Z and 14:05Z, and hibernation from 14:05Z.
- **Simulated time is continuous:** 108,475 samples, every step 5 ms, no jump or repeated row.
- **The 9,830 s do not include the sleep.** From record to record 47,000 s passed; minus 37,215 s leaves 9,785 s. The earlier
  note that `wall_s` would include up to 10.3 h was wrong, and no sleep correction is needed.

## 6. Statistics

| Count | 95 % upper bound, one-sided | two-sided |
|---|---|---|
| 0 of 10 tours | 25.9 % | 30.8 % |
| 0 of 164 handoffs | 1.8 % | 2.2 % |
| 0 of 60 turns | 4.9 % | 6.0 % |
| 0 of 51 carries | 5.7 % | 7.0 % |

- Only the tour row is a sound basis. The other rows assume independent operations; within a tour they share the cube, the grip offset and
  the noise stream, so those bounds are too optimistic by an unknown amount.
- A true tour failure rate of 10 % would still give 10 of 10 in 35 % of cases, and 20 of 20 in 12 %.
- `INFERENCE` (uniform prior): chance of 20 of 20 in a new clean block about 0.35 from PR3 alone.
- **Supported:** c1 tours of six moves with these plans usually finish in this simulation. All 18 move types occurred.
- **Not supported:** a low failure rate; the straddle hold; the excluded edges 5, 6 and 8; longer sequences; fault handling (no
  fault was injected); camera-based state; real hardware. c1 was chosen after PR2 showed the hold split (P-208, P-211).

## Not checked

No re-simulation, so neither repeatability nor the stored turn values were tested. The code, the plans' clearances and the kernel log
behind V8 were not reviewed. Contact counts with the stand, the table and between the arms are stored values, all 0.

## Scripts

`independent_look/run.sh <script>`: `look_identity.py`, `look_traces.py`, `look_margins.py`, `look_pads.py`, `look_release.py` (noise redraw),
`look_release_contact.py`, `look_stats.py`. All print only.
