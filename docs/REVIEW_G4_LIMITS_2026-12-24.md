# Review of the proposed G4 limits 19 to 27 and the corrections (patch "RW9")

2026-12-24. Reviewed: `docs/G4_LIMITS_FOUND_AFTER_PR3.md` on `g7-stranger-test` at `3cc0f415`. The reviewer did not write it. Checked against the records and plans of D10, PR2 and PR3 (read only, own count), the code at `49cac47f`, and the source reports. No run, nothing changed, no answer of the user recorded.
PR3 is unscored and not accepted yet.

**Result: usable after changes.** The numbers are nearly all right. One correction is wrong (W1), one is incomplete (W2), and two limits say less than is known about the narrowest value and the joint ranges (W3, W4). Four limits are missing (M1 to M4).

## 1. Wrong or incomplete statements

| No. | Severity | Page | Finding | Proposed wording |
|---|---|---|---|---|
| **W1** | **High** | correction of limit 7: "core rotation 1.751° against 2.0° (PR3 s28169 t18; the next largest 1.398°)" as the thinnest margin | **Wrong.** `FACT` (records): D10 had **1.817°** (s28145 t12, half turn, one-layer, an allowed kind of turn, tour passed). And on allowed turns the limit was **exceeded** three times in PR2's two-layer tours (2.155, 2.195, 2.263°). 1.751° is only the largest of PR3 | "core rotation 1.817° against 2.0° (D10 s28145 t12); in PR3 1.751° (s28169 t18; next 1.398°). In PR2's two-layer tours it was exceeded three times (up to 2.263°)" |
| **W2** | Medium | section 1: the wrong sentence on E_z drops stands "in three places" | `FACT`: there is a **fourth**, section 11 **item 28** ("no E_z drop is recorded"; candidate at `g4-freeze-r3`). `INFERENCE`: no patch I read removes it. After RW9 the text would contradict itself | the same correction there: "the only recorded E_z drop (28143) was missed" |
| **W3** | Medium | limit 19, title "Joint ranges wider than the maker's" | **Too strong and too weak.** Too strong: the wider ranges are the maker's own as well, from its robot description and developer manual (`PHASE_2_ROBOT_MODEL_FINDINGS.md` line 90). Too weak: it does not say that the project had approved the narrower ranges | title: "Joint ranges of the maker's robot description, not of its data sheet". Add: "The narrower ranges had been approved (P-17, P-97 (4)) and were not applied; ⟦FILL: the user's answer⟧" |
| **W4** | Medium | limit 22: turn angle, drift, pressing | **Incomplete.** `FACT` (code): the **core rotation** cannot be recomputed either. The trace holds the cube's position, not its rotation (`handoff.py`, the row written each 5 ms), and both scorers read the stored `core_rot_deg` (`criteria.py:893`, `verify_g4.py:562`). It is the narrowest judged value, so it matters most | "The angle of a turn, **the rotation of the cube in the hand**, the drift ..." |
| **W5** | Low | limit 20: "commanded to 3.4° from its end stop" | True before small corrections; the closest command so far was **2.2°** (357.8°, joint report section 4). The project's own approved speed limit (R2-17) is not named | "to 3.4° from its end stop, with corrections to 2.2° so far. The project's own limit of 180°/s (R2-17) was not built in" |
| **W6** | Low | limit 25: "All recorded drops had B's hand open" | True for the six drops **at a release**. D10 s28149 lost the cube during a carry | "All six drops recorded at a release had ..." |
| **W7** | Low | limit 23: 1.9 mm in PR3 | right, but not the largest: 1.94 mm in PR2, 1.99 mm in D10 | "by up to 2.0 mm in the pilots (PR3: 1.9 mm)" |

**Confirmed by my own count** (`FACT`): 17 of 132 carries in 10 of 26 tours at exactly 120.0°, PR3 9 of 51 in 5 of 10; PR3's 29 fast ways back, 9 of them quarter turns (seen in the recorded joint torque: 11, 9 and 9 turns); peaks 283, 424, 565°/s; 33 operations and 20 handoffs at most; pad depths; 1.842 mm carry slip;
28143 gripped from above; the look's 59 of 82 and the 1.2 to 1.9 s taken from the reports.

## 2. Hard to understand or too weak

- **Limit 25** does not say what follows: *"One such stop fails the tour, and with it G4."* It also hides how thin the figure is. Add: *"The figure rests on 15 one-layer tours; one single release makes most of it (without it about 4 %)."*
- **Limit 26:** "39 different movements" depends on a counting rule. Add: *"(counted as different if any joint ends more than 0.2 rad apart)"*. Add also: *"The planned scored tours can have up to 24 handoffs."*
- **Limit 20** needs one plain first sentence: *"In the simulation the wrist of arm B turns back faster than the real one can."*
- **Limit 21** is clear. **Limit 24** is clear. **Limit 27** is right and says what the audit says.
- **Limit 10:** after "no limit for it" add *"so a larger slip would not fail a tour by itself"*.
- For readers outside the project, "side +x", "changes of the pads" and "B1c" need three words of explanation each.

## 3. Missing limits

| No. | Severity | Missing | Proposed wording |
|---|---|---|---|
| **M1** | Medium | **One-layer receives.** Section 12 names c1 only inside items 15 and 17 | in item 3: "Arm B receives the cube only with the one-layer grip (c1), a restriction made after PR2's results (P-211). Nothing is claimed for the two-layer grip, which failed 3 of 5 PR2 tours" |
| **M2** | Medium | **The force sensor's noise is assumed.** Independent noise of 0.1 N per sample, no drift. The drop check and the 23 % rest on it. Section 0.6 lists it; the limits do not | "The drop check was built and judged with assumed sensor noise: 0.1 N, independent in each sample, without drift. A real sensor may behave differently" |
| **M3** | Low | **One computer.** Bit-for-bit repeats were shown only on this machine and these versions; a second one was never tried (technical report 6.5) | "That a run repeats exactly was shown on one computer with one set of versions only" |
| **M4** | Low | **The magnets** (audit A1): inherited from G1, no G4 result depends on it | one half-sentence in item 1: "with the limits of G1 and G2, including the unsettled fit of the magnets in a real piece" |

**V8** is in item 15's draft. Because item 15 waits for a hand edit that is not in the list P1 to P13, it is the disclosure most easily forgotten: put it into that list now.
The wall-time differences and the 25.9 % bound can stay outside the list, as the page says.

## 4. Contradictions with the rest of the plan text

| Place | Contradiction | Repair |
|---|---|---|
| section 5 ("recomputes every criterion") and 7.5 ("from raw record values") | with limit 22 | as the page proposes. **It must be part of RW9,** not a later hand edit; otherwise the frozen text says both |
| section 1 ("only feasible ... actions") | with limit 19 | the same |
| section 0.17 ("0 of 193 clean false positives") | with limit 25: true for recorded runs, but a reader takes it for the rate to expect | add "in recorded runs; see limit 25" |
| the case 28143 in item 32 and in the new item 16 | no contradiction once W2 is done | - |
| RW4A, RW7, RW8 | **none found.** RW8 (states) and limit 22 (angles) fit together with the bracket in limit 22 | - |
| "validated" | not used for a result in the plan text | - |

## 5. README and technical report

| Limit | README (`main`) | Technical report (`7464fed8`) |
|---|---|---|
| 19 | needed: line 49 says "revision 1305+" and "limits". The draft in section 6 is right; use W3's words | there (2.2, 6.5), the same numbers. Better balanced than the page, because it names P-17. It should add that the wide ranges come from the maker too |
| 20, 21 | one short sentence, as drafted | there, more exact than the page |
| 22 | one sentence when G4 is reported | there (4.4.9), but **without the core rotation** (W4) |
| 23 | not needed | there |
| 24 | not needed | **missing** |
| 25 | needed with any G4 result | there, with the 4 % and the 1 of 6 |
| 26 | "at most 33 operations" is enough | **missing** as a limit of G4 |
| 27 | not needed | there, the same words |
| 7 (W1) | not needed | says that 1.751° "is also larger than any c1 turn of PR2 (1.563°)". True, but D10's 1.817° in a one-layer tour is left out. Add it |
| V8, c1 after PR2 | needed with PR3's result | there |

## Not checked

The maker's data sheet and robot description themselves; the 23 % again; the last sentence of limit 16 beyond the time 0.040 s, which I had confirmed earlier with the author's scorer; the patch as a file, its hashes and whether it applies (it is not in the repository); sections of the plan text not named above; G5 and G6 texts.
