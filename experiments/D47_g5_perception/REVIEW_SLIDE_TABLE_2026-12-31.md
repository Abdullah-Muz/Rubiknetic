# Second reading: the renewed slide table and its tool (2026-12-31)

Read at `edec292f` (`g5-slide-blind-test`), choice P-308 on `main`, points B1 to B7 of `BLIND_TEST_SLIDE_CHOICE_DRAFT.md`. The slides of round 4 were opened after P-308 stood on `main` and after the coordinator's message. RAN = my own program (json and numpy only, nothing imported from D59); READ = read only. No simulation.

## Verdict

**The tables are right and may be frozen. The tool is right in its word and its exit code; two small things should be changed before its hash goes into the row (T1, T2).**

## 1. My own calculation

| | Theirs | Mine (RAN) |
|---|---|---|
| round 4 against the old table, all 47 carries | at most 0.235 mm, 0.178 deg; middle 0.122 / 0.060 | 0.235 (s28181, 4th carry), 0.178 (s28173, 2nd); 0.122 / 0.060 |
| after an aimed receive (10) / others (37), largest | not given | 0.16 mm, 0.18 deg / 0.24 mm, 0.13 deg |
| round 4 against the renewed table | not given | 0.234 mm, 0.163 deg |
| renewed means from D10, PR2, PR3, PR4 (21 + 50 + 51 + 47 = 169 carries) | table | every mean equal within rounding (0.0005); counts and tours equal; 36 record hashes equal |
| old table from D10, PR2, PR3 | "comes out again" | equal in the same way; numbers identical to `expected_slide.json` |
| hashes of both files and of both number parts | as in the page | equal |

Left out, as they should be: carries after a stop (D10 two tours, PR2 one) and the one in which s28149 lost its cube. Joining by B5 is right: the largest is less than half of the line.

## 2. Findings

**T1 (medium). If the deciding table is not accepted, the scored tours are opened all the same.** `main`, lines 227-234: the old table is tested whatever came out before. If the first word is NOT A BLIND TEST or ERROR for a reason that lies in the new table only (another hash, a damaged file), the old one is still judged and its result is printed. The records are then seen, and a repair afterwards is not blind any more. Test the old table only if the first result is PASS, FAIL or INCOMPLETE.

**T2 (low). The result for carries after an aimed receive is not printed.** The choice page asks for it under B. The tool has no such line. Add it before the freeze, or say that it is worked out by hand.

**T3 (low). "25 old tours" is 26 records.** The table holds 26 (s28149 up to its loss included), the renewed one 36. P-308 and CD say 25. The second row should use the right number.

**T4 (note). The most frequent kind has two heaps.** `+y +z to +x +y`, round 4: the slide along x is about -0.83 or about -1.10 mm, nearly nothing between; the mean (-0.95) fits no single carry, all 27 lie beside it by 0.06 to 0.20 mm. So "always the same" hides a second cause. Harmless for a line of 0.5 mm, but it eats about a quarter of it, and it may be the way to the unknown cause.

## 3. Your other questions

- **Can the old table change word or exit code? No.** The first result is complete before the old table is touched, and only it gives the exit code. RAN with the old table missing and with a wrong hash: PASS, FAIL and INCOMPLETE stay as they are (codes 0, 3, 2), and the old one says ERROR or NOT A BLIND TEST.
- **L3:** **yes.** RAN on one carry of s28176, with NaN in each of the 12 numbers and in the whole direction, in the look before the carry and in the one after: 26 of 26 FAIL. Infinity: FAIL, but in the place **before** the carry the look counts as "cube gone" and the carry disappears; then the count of carries makes the tour unusable (INCOMPLETE), no PASS. An empty value (`null`): error, INCOMPLETE.
- **A scored tour that gives a wrong PASS:** none found. Known and wanted: up to 5 % of carries of an unknown kind pass, however far they slide.
- **Fields after the freeze:** the prepared patches to `run.py` change neither the record's fields nor the manifest's nor the ledger's line (READ, all `*.patch` under `E9_scored_g4/patches`). `Y9` cuts a torn last ledger line off, which the tool needs. The commit without suffix works: `split("+")`. The trial on round 4 went through the real manifest, ledger and git, which is good evidence. Left: `third_party_cad` must be a real folder in the checkout that flies.
- **B3's list of programs is not complete.** `loop_monitor.py` also loads `perception/hypothesis.py`, `perception/facelets.py` and `g5_motion/monitor.py`. Naming the git trees of the three packages covers them all.

## 4. Second log row (DRAFT; claims only what was checked; `<...>` is open)

Final form for commit `0ca55ca9`; every hash was worked out again from git at that commit. Open are only the number, the date and the status.

```text
| P-NNN | **G5: tables and programs of the blind test of the usual slide are fixed (second row to P-308; DEVELOPMENT; UNSCORED; nothing of G4 changes).** Branch `g5-slide-blind-test`, commit `0ca55ca96fd18851ab9e017e6b2d245729be68c6`, folder `experiments/D59_g5_closed_loop`. SHA-256 with LF line ends. **Table that decides:** `results/slide_table_renewed.json`, file `f5ffb4ffcc63829acbddd8a3f1c500c8050ae9e9027f729d5bb06518c3adde0e`, numbers `ad7b8db3df612917cfb0be5991c8f77e8eb8d089039b10050101bfb6016bf91e` (36 records: 26 of D10, PR2 and PR3, where P-308 says 25 tours, and 10 of PR4). **Beside it, decides nothing:** `results/slide_table_2026-12-24.json`, file `5edc63992afc0afdbd5fb47173f38439c469331835ee106c4f06d948ec92e236`, numbers `1a6bfb3022701fe9a078af5fd51de6fcbc4b1c9710671716362c67531e3cc9d2`. Numbers = SHA-256 of `json.dumps(kinds, sort_keys=True, separators=(",", ":"))`. **Programs:** `blind_slide_test.py` `d1b4d6c7173d3bfa945d65e017a3bc38fd48934f0efd7d04ade3c460170dcf91`; `carry_slide_study.py` `0113dae46bd03a4251c513a75e99a9e4df9276a3f21e28f63a8a1548aa676a7d`; `expected_slide.py` `4deb72e868bc3da4de673ba1318d99d3ce661fa6ce93d11b8bed43e08df65c9a`; `slip_in_records.py` `d53cc5c7b2980bf22246dc775cb0ea93330cb082e93b2d09a479904496bb1d5f`; `loop_monitor.py` `ce20a47dd641bd608cd4fbeed798031dbd144a939a0f6bdaebfef231bfdd8bb9`; `slip_interface.py` `a5f431fa2ab20d72c48608e4bd5699d96f5dbcd1424a4ed4cba10820f3ac1626`; `carry_counts.py` `13537b6f2bbec803dd11f81ef0102cfe28b945db53f5c3db6d48f9b71e87a353`; `results_step18_slip.json` of D47 `825afad74c63714676c21204587f5df647a34b0819d1a4b9a752c018099c0722`; git trees of `src/rubiknetic/perception` `8f6315be047fec46ad2d007ad18d19c51ff7f233`, `g5_motion` `8ac78978a21e8b0e3e11d13ed0b76585d583e784`, `cube_logic` `1c262bf82b315f839f67d7380356ff9352a24e78`. **Trial on round 4** (`results/round4_trial.json`, `3c9086c2aff6705cdedf416fe0229cf0d6d09b455e46e21b587db00922bb9d83`, made by `round4_trial.py` `467c5214221b57aae7d5ba51d01fffad46464678fbe4d1ae80be0509868bbf19`; round 4 had been opened before, so this is no blind test): old table, 47 of 47 carries, at most 0.235 mm and 0.178 degrees beside it; a made-up slide of 0.6 mm gives FAIL along each axis. After its first trial the tool was repaired (commit with a suffix; then two points of the second reader: the old table is opened only if the new one was judged, and carries after an aimed receive are reported apart and decide nothing); the trial was repeated, same table. Joined by B5: yes. Both tables and the 47 carries worked out again by a second reader (a model) with a program of its own: same values (`REVIEW_SLIDE_TABLE_2026-12-31.md`, `g5-v3-review`). Lines, tours and what follows afterwards: B1 to B7 of the page named in P-308. Both tables name tour program `65a46f0d`; if G4's freeze changes it or another named program, the test refuses until a further row names the new version, before the first scored tour; the numbers may not change. NOT checked: the fields of a real scored record (none exists). | RECORDED <date> |
```

Before the first scored tour somebody has to check by hand, and name in the report: the row's commit is an ancestor of the commit in the scored manifest (`git merge-base --is-ancestor`), and the checkout that runs the tool has exactly these hashes.

## 5. Not checked

`tests/test_d59_loop.py` and the rest of D59's tests were not run; `test_blind_slide_tours.py` and `tests/test_d59_revision9.py` were, all 56 pass. `round4_trial.py` was not started again. That the slide does no harm, and that cameras see it, is not part of this.

## 6. Last look at the repairs (`edec292f` to `0ca55ca9`, that diff only)

- **T1 repaired:** the old table is opened only after PASS, FAIL or INCOMPLETE.
- **T2 repaired.** RAN: `aimed()` names the same 10 of 47 carries in round 4 as my own rule (the last receive before the carry is arm A's, and a half turn follows it directly), and the same for 47 shortened versions of these tours, each ending after one of its carries. Receives of both arms are counted, as in `aim.py`.
- **Word and exit code:** `apart` adds a field of its own and is never asked. It gave no error for no rows, NaN, infinity, a lost cube and an unknown kind (RAN). An error in `aimed()` would need a damaged field `aim`; the carries already read stay in, so a FAIL stays a FAIL, and a PASS would become INCOMPLETE, never the other way round.
- Tests: 57 pass. Tables and the other programs are unchanged, hash for hash.

**The tool may be frozen.**
