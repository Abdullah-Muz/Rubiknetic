# D82: how the second test of the straightened hand is read (written before anything is flown)

2027-01-02. DEVELOPMENT; UNSCORED. Approved by the user: P-319 ("run a second straightening test"). The first one, D78, ended NOT DECIDED (P-318): waiting alone had changed single turns too much. **No change of this page or of the programs after the first start;** the checksum (`launch2.py --check`) covers both.

## What is flown

**Which turns:** the tours of practice round 4 with at least two half turns at side +y or -y that D78 did not use: s28177, s28179, s28180, s28181, s28182. All their half turns at these sides (12: eight at +y, four at -y), and the five quarter turns at these sides before the last of them, as a check for harm. The rule does not look at drift or twist. Three unused half turns are left out (s28174 t10, s28175 t18, s28176 t2), each alone in its tour: a tour costs up to two hours.

**Every turn:** as flown (bit for bit equal to its record, before and after; otherwise nothing is read), three copies that only **wait** (1.3, 1.5, 1.7 s) and three in which arm B **squares** its hand from its own joints in the first 1.3 s and then waits 0, 0.2 or 0.4 s. 102 copies. Programs of D78, unchanged.

## The word, first line that fits

Per turn and kind: the mean of the squares of its three copies. Share = sum over the turns, squared divided by waited. Chance = exact, by swapping the signs of the turns' differences (one-sided).

| | Word | When |
|---|---|---|
| 1 | **NOT DECIDED** | a flight or copy is missing, unequal to its record, or does not count (D78's rule: the hand was not squared); or a turn broke as flown or when it only waited |
| 2 | **SQUARING DOES HARM** | one of: a squared turn broke; a check of G4 fails in at least two more squared than waited copies of a turn; squaring moved the cube in arm A's hand by more than 0.1 degrees or 0.1 mm; a turn's mean drift or twist goes above G4's limit (1.0 / 2.0), did not when it waited, and is worse by more than 0.2 / 0.3; the sum of the squared twist of the half turns is more than 1.3 times as large; the quarter turns drift more by over 0.1 or twist more by over 0.2 degrees (root mean square) |
| 3 | **SQUARING HELPS** | half turns of both sides together: share of the drift at most 2/3 and chance at most 0.05 |
| 4 | **SQUARING HELPS AT +Y** | only the eight half turns at +y: share at most 2/3 and chance at most 0.025 |
| 5 | **NOT SHOWN** | everything else |

"SQUARING HELPS" speaks of both sides together; an effect at +y alone can give it, too. The sides are reported apart, and which side a repair would touch is told from there.

**What each word means:** HELPS or HELPS AT +Y make straightening a tried candidate for the repair that is being made anyway; **building it in needs the user's own yes,** and it then flies in the new practice round. Every other word keeps it out of the robot.

## How sure the rule is (`rule_chances2.py`, run before the start with the recorded level of each turn)

D78 measured 0.115 between a waited and a flown turn: about 0.08 for a single copy. With that: if nothing changes, a wrong "helps" comes in under 1 of 100 cases; if the drift at +y falls to D78's 0.12, one of the two "helps" comes in more than 90 of 100.

## Reported beside the word

Both sides and the quarter turns apart, drift and twist; how much the three repeats of a turn differ; every copy's values.

**Written down now:** I expect the drift at +y to fall clearly and nothing clear at -y. Aiming was learnt with the crooked hand, so the twist may grow; the line 1.3 watches for that. The turns come from a round that passed; they do not show how often a turn goes wrong.
