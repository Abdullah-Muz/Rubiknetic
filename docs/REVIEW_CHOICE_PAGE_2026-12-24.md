# Review of `docs/G4_CHOICE_AFTER_THE_TEST.md` (`g7-stranger-test`, `5de10867`)

2026-12-24, written **before any result of the straight-cube test was seen**; I did not look whether it runs. Nothing decided, no answer of the user, no file of the author changed. `FACT` (read or recalculated), `INFERENCE`, `PROPOSAL`.
Compared with the test's fixed page (`C5_X4_READINGS_BEFORE_RUN.md`, `e9c6f253`), my three reviews on this branch, and P-219 to P-227.

**Verdict: good idea, right borders for A and B. USE AFTER CORRECTIONS, and make them before the result is opened.** One reason in version C is calculated wrongly and favours way I. A version for "no reading" is missing.

| No. | Severity | Finding |
|---|---|---|
| **K1** | **HIGH** | **The 70 % are wrong for the choice that is offered.** They are 38 / 54.5: they assume that **nothing** is left if pressing fails. But the page and annex 1 say that round 3 stays valid and way I stays open. Then way II's first step costs time, not chance |
| **K2** | **HIGH** | **"No reading" is hidden in version C**, with C's recommendation. The fixed page says: fewer than three half turns, a program error or a failed replay give no reading at all. They say nothing about pressing, and a failed replay says something bad about this machine |
| **K3** | **MEDIUM** | **P-214 is not named.** By it a recommendation counts as approved unless the user objects. Here a recommendation, fixed before the result, would then make the choice by itself. P-223 says that the user chooses |
| **K4** | **MEDIUM** | **The table compares unlike things.** Way I: the scored run alone. Way II: "at best 2 in 3" for the scored run, with the extra round in half a sentence. With the round it is about 54 % |
| **K5** | **MEDIUM** | **Joint ranges and speed are missing from the price of way I.** They were approved and not carried out (P-17, R2-17); way I leaves them so. The fixed page keeps them apart from every letter |
| **K6** | **MEDIUM** | "Share and straight copies disagree" has **two opposite cases**; the page recommends way I for both. In the first (little share, but the straight copies twist clearly less) straightness may still help |
| K7 | LOW | "At least about ⟦low⟧ of a large twist goes away" and "clearly smaller" say more than the test: it is a 95 % range for four turns, and A needs only 10 % less twist |
| K8 | LOW | B: "would change little". The fixed page allows B up to a share of 0.10, which is 38 to 26 or 58 to 46 % at best. And B can come out wrongly (up to 48 % on the border, if only the size of the crookedness counts) |
| K9 | LOW | P-223 is not used: P4 and P7 were falsified. They **weaken the other explanation**, that the half turn itself twists the cube. After a B, no tested explanation would be left |

## 1. Does each version say what the test allows?

- **A:** borders right; the 0.20 is not part of the test and is marked as a proposal: right. Wording: K7.
- **B:** borders right. Meaning a little too strong: K8.
- **C:** "must not be read as 'pressing does not help'" is right and important. Wrong: K2, K6.
- Not shown anywhere: the **second, wider range** (the four turns as a sample of all large half turns), each turn's own share, the quarter turn, and the shift of the cube. The fixed page reports them. If the wide range crosses a border that the narrow one does not, the reader must see it.

## 2. Are the recommendations justified?

**The bet, calculated again** (both dangers, independent; pressing reaches three quarters of the measured share; the two figures belong to the two curves; `INFERENCE`):

| Measured share | Risk of a turn above 2.0, best case with pressing | Neither danger in the scored run | Neither in the round **and** the scored run |
|---|---|---|---|
| way I | 38 / 58 % | **48 / 32 %** | (no round) |
| 0.15 | 25 / 45 % | 58 / 43 % | 44 / 28 % |
| 0.20 | 21 / 40 % | 61 / 46 % | **47 / 31 %** |
| 0.25 | 17 / 36 % | 64 / 50 % | 51 / 35 % |
| 0.30 | 14 / 31 % | 66 / 53 % | 54 / 39 % |
| 0.40 | 9 / 23 % | 70 / 59 % | 59 / 46 % |
| 0.50 | 5 / 16 % | 73 / 65 % | 62 / 52 % |
| 0.70 | 2 / 6 % | 75 / 72 % | 65 / 61 % |

- **The border 0.20 is confirmed:** there both ways are equal, if pressing works. Below it way I is right. Above it, trying is right.
- **K1.** If way II is only a first step and way I stays open, the chance is w x 54.5 + (1 - w) x 38 %. It is never below way I: 41 % if pressing works with a chance of 20 %, 46 % at 50 %, 50 % at 70 %. **What is lost is 7 to 11 days and 60 machine-hours**, and the risk that development takes a useless repair for a good one. So "way I" after an open test can be recommended because of time and simplicity, **not as the better
  bet.**
- "At best 2 in 3" is not the best case: with a large share it is up to 3 in 4. The drop check alone limits it to 77 %.
- The drop check is right (23 %, not touched), but its range, 0 to 53 %, should stand there.
- Three quarters (I wrote "about three quarters"; 0.75) is an estimate from a fitted rule. Right as used.
- **P4 and P7:** they change no border. I had named the withdrawn line for half turns as one support for reading the test by direction; the arithmetic of that point does not need it.

## 3. Missing cases

1. **No reading** (K2): an own version D, below.
2. Three of four half turns count: a reading, but wider. The page has a place for it; good.
3. The check for program errors is missing (zero copy crashed): must be written beside the result.
4. Wide range, single turns that differ strongly (two near 0, two near 1 give a clean C of 0.5): "the mean stands for nobody".
5. The test was stopped, or the user does not want to wait: version D as well.
6. **Joint ranges and speed** in way I (K5): asked "each by itself" only after the choice. They belong into the question.

## 4. Sentences to lean on unfairly

- **For way I:** the 70 % (K1); the silence about joint ranges and speed (K5); C's "way I" also when the straight copies twist less (K6); in B "would change little".
- **For way II:** "at best about 2 in 3" beside "4 in 10" (K4); in A "At least about ... goes away" (K7).
- Fair and to be kept: both strongest objections; "a reason, not a proof"; "Nobody has tried it"; the third way "stop here" in B.

## 5. Clear to a new reader?

Mostly. Short sentences, one table. Not clear without explanation: **share**, **letter**, **freeze**, **scored run**, "merge 2", "D45", "D-3", "row", "in development". `PROPOSAL`: four lines "Words" at the top (below), and the last table without internal numbers.

## Replacement sentences

**After the first paragraph (K3), new:**
> "**This choice is yours. The standing approval of my recommendations (P-214) does not apply to it:** without your explicit answer neither way begins."

**Words, new, before the question:**
> "*Scored run:* the 30 tours that decide G4. *Freeze:* the program is locked before it. *Practice round:* ten tours that must all pass first. *Share:* how much of a large twist goes away if the cube lies straight; 0 is nothing, 1 is everything."

**Table, row "Chance" (K4):**
> way I: "about 4 in 10 (15 to 65 %)" · way II: "**together with the new round, which must be passed first: about ⟦z⟧ (at a share of 0.20 the same as way I, at 0.50 about 5 to 6 in 10), if pressing works as well as it can.** For the scored run alone about ⟦y⟧, at most 3 in 4. If pressing shows nothing in development: way I is still open, 7 to 11 days later"

**Table, row "What you give up" (K5):**
> way I: "the repair, unless the scored run fails; **and two things you approved that were not carried out: narrower joint ranges and the joint speed limit. In 5 of the 10 tours of round 3 arm A's joint 2 is planned beyond the data sheet, and arm B's last joint turns back faster than allowed. Way I means that this stays and is written down as a limit; it needs its own yes**"

**"True in every case", third sentence and drop check:**
> "It uses the program of round 2, and four turns from three tours. ... The danger of a false drop stop (about 23 %, range 0 to 53 %) is untouched by it. **The other explanation, that the half turn itself twists the cube, was weakened by round 3 (P-223), but not ruled out.**"

**The result, add:**
> "Each turn's own share: ⟦…⟧. Wider range, if the four turns stand for all large half turns: ⟦…⟧. Quarter turn: ⟦…⟧. Largest shift of the cube: ⟦…⟧ mm. Check for program errors: ⟦done / missing⟧."

**Version A, "What it means" (K7):**
> "In these four turns the twist became ⟦fall⟧ smaller when the cube lay straight. The share is ⟦s⟧; with 95 % certainty for these turns it is not below ⟦low⟧. Pressing reaches about three quarters of it. At best the risk of a turn above 2.0 degrees falls from 38 to ⟦x⟧ or from 58 to ⟦y⟧ % *(estimate)*." (⟦x⟧, ⟦y⟧ from the table in section 2.)

**Version A, recommendation:** keep; add to the first line:
> "If the wider range reaches below 0.10, the reason is weaker: it holds for these turns, not surely for others."

**Version B, "What it means" (K8, K9):**
> "With a straight cube the large twists stayed almost as large. Even a perfectly straight cube would lower the risk at best from 38 to 26 or from 58 to 46 %, pressing to about 29 or 49 %. That does not pay for one more round. The letter can be wrong if only the size of the crookedness counts and not its direction. **No tested explanation for the twist would be left.**"

**Version C, whole recommendation (K1, K6):**
> "**Recommendation, fixed now** (`PROPOSAL`), by the share and the reason:
> - *Range too wide, share below 0.20:* **way I,** because it gives a result 2 to 3 weeks earlier. It is not the better bet: trying pressing first leaves way I open and costs 7 to 11 days.
> - *Range too wide, share 0.20 or more:* **no recommendation.** Both are honest: sooner a result, or 7 to 11 days to learn whether pressing helps.
> - *Little share, but the straight copies twist clearly less:* **no recommendation either.** A straight cube may help, or the turns were picked for being large; the test cannot tell which.
> - *Large share, but the straight copies twist about as much:* **way I.** The twist only changes its direction."

(The sentence with "about 70 %" is deleted, here and in annex 2 (2) of the decision page. If it is kept: "This holds only if a failed repair would also close way I. It does not.")

**Version D, new: "no reading"**
> "*Used if fewer than three half turns count, the check found a program error, an unchanged turn did not repeat its record, or the test was not finished.*
> **What it means.** The test says nothing about pressing. What we know is what we knew before. Reason: ⟦…⟧.
> **If an unchanged turn did not repeat its record:** this machine no longer repeats old tours exactly. That must be explained first, because the drop test D45, the proof of the pausing tour and every comparison with old tours need it.
> **Recommendation, fixed now** (`PROPOSAL`): find the cause; a repeat of the test needs your yes. If you do not want to wait, choose as after an open result with a small share: way I for an earlier result, or the first step of way II."

**"After your answer":** "merge 2, D45, D-3, plan text, freeze" -> "checks, plan text, freeze; the scored run needs its own yes".

## Not checked

The calendar and the hours; the links; whether the test has started. The table in section 2 rests on 105 turns, two curves and independence: good for comparing the ways, not for the second digit.
