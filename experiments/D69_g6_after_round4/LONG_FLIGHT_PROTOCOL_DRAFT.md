# One long flight: does the cube lie more and more crooked? (protocol, DRAFT)

2026-12-30, second version, after the second reading (`REVIEW_2_2026-12-30.md`, section 4). `PROPOSAL`; UNSCORED; development. **Not approved, not asked, nothing prepared to start.** Written before any such flight exists. Reasons and numbers: `G6_AFTER_ROUND4.md`, section 2.
Programs: `crooked.py`: `values_of` reads the values out of the flight's record and names every gap, `word_of_flight` gives the word. The first one was missing until now. Both are tested on tours of round 4 and on made-up flights and were read once by a second reader (`REVIEW_3_2026-12-30.md`). **To be done before a flight** (section 3 there): values must also be saved during the flight, because a crash leaves none today; how the flight ended must come from the record, not from a word given by hand; values after a lost cube must not count; a record without the number of completed operations must be refused.

## 1. The question

With every handoff pair the cube lies more crooked in arm A's hand. A solve of 20 turns has about 30 pairs; nobody has flown more than 11. **How crooked does it lie after 20 to 29 pairs?**

What today's tours lead one to expect over the last ten pairs (`INFERENCE`):

| Tours | If the bookkeeping is right | If it grows on along a straight line |
|---|---|---|
| round 4 (aiming, ten tours) | 1.2 deg² | 1.9 deg² |
| the 20 aimed tours (second reading) | – | **2.2 deg²** |
| round 3 (without aiming; that robot no longer flies) | 1.1 deg² | 3.9 deg² |

## 2. The flight

- **One** tour with plan 880021: 19 turns, 29 handoff pairs, 8 half turns. Today's robot from `main`, unchanged, aiming and the finger rule on. The commit is named in the row of the start.
- One development seed that was never used. It is looked up and named before the question is asked.
- About 7 machine hours, up to 13 on a busy laptop.

**Before it may start:** the plan is compiled and is not changed afterwards; its gaps are measured **with** the angles, nothing touches, nothing is nearer than 5 mm, and arm A reaches every turned place; a second reader has read this page and both programs; the user's yes in a row of its own; no run of G4 waits for the laptop.

**If plan 880021 does not compile, touches, comes nearer than 5 mm or has a place out of reach** (`PROPOSAL`): plan 880020 (20 turns, 31 pairs) takes its place, with the same limits and the same last ten pairs. If that one fails too, **there is no flight.** This is settled before anything is flown, so nothing can be chosen by its result. That 880021 could not be used is reported with the flight.

**A second start** (`PROPOSAL`, after G4's rules in P-300):

| What ended it | Then |
|---|---|
| shown to be from outside: power cut, restart, low memory | the same tour is flown again from its beginning, once. What was already flown must come out identical; if it does not, the flight gets the word ENDED EARLY with the reason "not identical"; both starts are shown, no further one is made, and the cause is sought. (Today a crash leaves nothing to compare, see the head of this page) |
| **an error or crash of our own program,** or our program held more memory than planned | **no second start.** If values were saved, they are read; today a crash leaves none, and the word is then ENDED EARLY |
| a cause that cannot be shown | the first time it counts as one from outside |
| a second interruption, of any kind | no further start; the word is given from what is there |
| **the robot stopped itself** | no second start. That is a result |

## 3. What is read, fixed now

After every receive of arm A the record holds the cube's true position in arm A's hand. Its crookedness squared is one value, 29 in all. The mean is taken over the **last 10 handoff pairs that were flown and have a value** (over all, if there are fewer, but at least three). **The first line that fits gives the word:**

| # | What the flight shows | Word |
|---|---|---|
| 1 | the mean is at least 2.2 deg², **whatever ended the flight, and also if values are missing** | **HIGH** |
| 2 | the flight did not get to the end of the plan | **ENDED EARLY**, always with the number of pairs and the reason |
| 3 | it got to the end, but values are missing | **VALUES MISSING**, with the pairs named |
| 4 | the mean is above 1.6 deg² | **IN BETWEEN** |
| 5 | the mean is at most 1.6 deg², but more than 0.5 deg² above the mean of the ten pairs before | **LOW, BUT STILL RISING** |
| 6 | everything else | **STAYS LOW** |

Beside every word stand: how the flight ended ("flown to the end", "stopped by the robot", "ended from outside", "ended by an error of ours"), the pairs flown, the mean, the rise, the largest value (the last one is not given by `word_of_flight` yet).
- A growth to 6 deg² reads HIGH, also if it ends the flight after 5 or 24 pairs. In the first version it read "not decided".
- HIGH after an early end is hardly ever a false alarm: by the bookkeeping of round 4 it happens in 0 to 2 % of flights, after 5, 10, 15 or 24 pairs.
- **STAYS LOW does not mean "levels off".** It says only what was measured.

**How much can one flight tell? For the robot that will fly: not much about a slow growth** (`INFERENCE`; flights made up with today's spread)

| If it grows on along the line of | low (words 5 and 6) | in between | **high** |
|---|---|---|---|
| **the 20 aimed tours** (second reading; limits 1.6 and 2.2) | **24 %** | 33 % | **44 %** |
| round 4 alone | about 36 % | 36 % | 29 % |
| rounds 3 and 4 together (the first version's table) | 8 % | 20 % | 72 % |

If the bookkeeping is right, the flight says low in about 84 % of cases and high in 3 % (round 4). The line of the 20 aimed tours was worked out twice by the second reader, not by the author. **So: one flight can rule out a strong growth. It cannot rule out a slow one: that is wrongly read as low about one time in four.** The user should know this before saying yes.

**Shown beside it, without a word:** all values; the twist of each turn, half turns apart, and the three half turns on side +y without a carry before them (after pairs 4, 19 and 28); how far the forecast missed.

## 4. What follows

**Whatever the word is, the flight goes into the table of chances** (`G6_AFTER_ROUND4.md`, section 3): every handoff, carry and turn that was flown, and **every failure by G4's own rules,** a twist above 2 degrees and a stop of the robot included. The chances are worked out again and the page is changed in the same commit as the result. A failed tour is reported as a failed tour in the first sentence, beside the word.

| Word | Then |
|---|---|
| **STAYS LOW** | a strong growth is unlikely. A slow one is not ruled out. No claim |
| **LOW, BUT STILL RISING**; **IN BETWEEN** | open. A second flight needs a new question |
| **HIGH** | long solves probably need something new: straightening the cube on the way, measuring its place by camera, or plans with fewer handoffs. All of it is the user's decision; anything in the controller needs its own round of record. G4's result for six turns is not touched |
| **ENDED EARLY** | the reason comes first. If the robot stopped itself, that is a failed long tour, and it says more about long solves than the crookedness does |
| **VALUES MISSING** | an error of ours in the record; its cause is sought. No second flight without a new question |

The result is reported whatever it is. Limits, plan and seed are not changed after the start. No second flight is made because the first word is not liked.

## 5. Limits

- One plan, one seed, one flight. No rate follows.
- "Growing along a straight line" is an `ASSUMPTION`. The spread of the made-up flights is that of tours of six turns.
- The limits 1.6 and 2.2 were chosen with rounds 3 and 4 together. For the aimed robot the two answers lie closer together. **I left them as they are** and did not search for a better pair. Another pair would have to be set before the flight.

## 6. When

After G4's scored run, when the laptop is free, and before G6 registers any long solve.
