# One long flight: does the cube lie more and more crooked? (protocol, DRAFT)

2026-12-30. `PROPOSAL`; UNSCORED; development. **Not approved, not asked, nothing prepared to start.** Written before any such flight exists. Reasons and numbers: `G6_AFTER_ROUND4.md`, section 2; programs `crooked.py` (`word_of_flight`, `one_flight`, `tell_apart`).

## 1. The question

With every handoff pair the cube lies a little more crooked in arm A's hand: 0.31 deg² after the first pair, 1.20 after pairs 8 to 10 (`FACT`, rounds 3 and 4). A solve of 20 turns has about 30 pairs. **Does that level off, or does it keep growing?**

| | Expected over the last ten pairs of the flight |
|---|---|
| **levels off** (bookkeeping of today's records, carried on) | about 1.1 deg² |
| **keeps growing** (straight line through today's records) | about 2.9 deg² |

## 2. The flight

- **One** tour with plan 880021: 19 turns, 29 handoff pairs, 8 half turns. Today's robot from `main`, unchanged, aiming and the finger rule on. The commit is named in the row of the start.
- One development seed that was never used. It is looked up and named before the question is asked.
- About 7 machine hours, up to 13 on a busy laptop. One start. If something from outside ends it, it may begin again once.

**Before it may start:** the plan is compiled (step 1 of the page) and is not changed; its gaps are measured **with** the angles, nothing touches and nothing is nearer than 5 mm; a second reader has read this page and the reading program; the user's yes in a row of its own; no run of G4 waits for the laptop.

## 3. What is read, fixed now

After every receive of arm A (phase `R6_k`) the record holds the cube's true position in arm A's hand. Its crookedness squared is one value, 29 in all. **The word comes from the mean over the last 10 handoff pairs:**

| Mean | Word |
|---|---|
| at most 1.6 deg² | **LEVELS OFF** |
| at least 2.2 deg² | **KEEPS GROWING** |
| between | **NOT DECIDED** |
| the tour ended before it had at least 25 handoff pairs, or a value is missing | **NOT DECIDED**; the values are shown |

**How sure is one flight?** (`INFERENCE`, 4,000 made-up flights with today's spread)

| If in truth it | says LEVELS OFF | NOT DECIDED | says KEEPS GROWING |
|---|---|---|---|
| levels off | **89 %** | 9 % | 2 % |
| keeps growing along the line | 7 % | 21 % | **72 %** |

**Shown beside it, without a word:** all 29 values; the twist of each of the 19 turns, half turns apart, and the three half turns on side +y without a carry before them (after pairs 4, 19 and 28); how far the forecast missed; whether G4's own rules would have passed the tour, and at which operation it stopped if it did.

**Whether the tour passes is not the question.** By today's records it fails about as often as not.

## 4. What follows

| Word | Then |
|---|---|
| LEVELS OFF | the chances in the page stand as they are. No rate follows, and no claim |
| KEEPS GROWING | long solves need something new: straightening the cube on the way, measuring its place by camera, or plans with fewer handoffs. All of it is the user's decision, and anything in the controller needs its own round of record. G4's result for six turns is not touched |
| NOT DECIDED | it stays open. A second flight needs a new question; the first one is reported either way |

The word is reported whatever it is. Limits, plan and seed are not changed after the start. No second flight is made because the first word is not liked.

## 5. Limits

- One plan, one seed, one flight. It says something about the crookedness, nothing about how often long solves pass.
- The bookkeeping was too low at the end of today's tours (0.97 against 1.20 deg² at pairs 8 to 10). If the truth is a level somewhat higher than 1.1, the flight may end at NOT DECIDED.
- "Growing along a straight line" is an `ASSUMPTION`; slower growth would be missed more often.
- The spread of the made-up flights is that of 20 tours of six turns.

## 6. When

After G4's scored run, when the laptop is free, and before G6 registers any long solve.
