# Reading rule: the drop check on the ten aiming tours

**2026-12-26, written before the first aiming tour ended. UNSCORED; development; offline.** It belongs to `DROP_CHECK_PLAN.md` and replaces the rule in its section 4 (review `c6523dca`, point 3.2). It changes nothing in the aiming test (P-260) and nothing in the robot. No aiming file has been opened for it.

**Question:** on tours nobody has seen, would the two repairs of the false drop alarm hold? Way 3: one more look before a stop. Way 4: look again while arm B's fingers stand at the width of a cube (54.68 to 56.18 mm), at most until 0.6 s.

## When it is read

**Only after the aiming report is committed,** and only if it carries a word with open values: LESS TWIST IN NEW TOURS, DOES NOT HELP (also when the look after five tours ended the test; then five tours are read), NOT DECIDED, NOT DECIDED: too few large turns, NOT DECIDED: too few pairs.
**If the aiming test ends with STOP or "not complete", nothing is opened.** The word is NOT TESTED for both ways. What the launcher or the main session writes about kinds of stops is no part of this reading.

## What is read

The **main line only** (the tour flown with the angle), never the copies: `SEALED_tour.json`, `.trace.npz`, `.signals.npz` of every tour the report counts. **Every release from arm A to arm B that was made,** also in a tour that ended early.

| Term | Exact meaning |
|---|---|
| chance of a false alarm | chance that the rule would stop at this release under new sensor noise, the recorded motion kept (`drop_rules.false_stop`; noise 0.1 N per sample, one zero error per tour) |
| held | both fingertips of arm B have force above 0 at every written instant (5 ms) from the start of the release to the end of the phase after it |
| not shown as held | anything else |
| low | noise-free mean load at the first look below 0.216 N |

## The words, for way 3 and way 4 each

| Word | Condition, from top to bottom |
|---|---|
| **DOES NOT HOLD** | at any held release the way's own chance of a false alarm is **above 1 %**; or at any release not shown as held the present rule stops on the recorded signal and the way stops later or not at all |
| **HOLDS ON THESE TOURS** | not the first, **and** at least one held release at which the **present** rule has a chance above 1 % |
| **NOT TESTED** | everything else, also when nothing was read |

**The present rule gets no word;** its chances above 1 % and the number of low releases are reported. A release in which arm A's fingers never part gives no decision and is named.
Always said with it: "These tours are aimed and picked for half turns. No rate for the scored run follows." HOLDS is no proof, and no word chooses a way. Nothing is changed after the reading; another reading made later is called post hoc.

## Program

`read_ten_tours.py` with `drop_rules.py`, checksum of both: **`471b97c9240b8f46`** (`python -B read_ten_tours.py sum`). It compares the report with the committed one before it opens anything else, and prints the checksums of all files read. A changed program needs a new row before the report exists; afterwards a change is post hoc.

```bash
bash run.sh read_ten_tours.py read --run <aiming folder>/out/aim3 --git-dir <repository>/.git --report <commit>:<path of the report>
```

Tried on three tours of round 3 laid out like an aiming run: it gives the published chances (16.5 % and 2.9 %) and the robot's own decision at every release. Not tried on a real aiming file.
