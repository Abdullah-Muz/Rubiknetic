# D59 revision 6: git's settings, failures of the network, tours that were stopped

2026-12-24. DEVELOPMENT; UNSCORED; NOT IN FORCE. Answers the closing check of revision 5 (`REVIEW_REVISION_4_2026-12-24.md`, last section, S1 to S5 and H8). No MuJoCo, render or simulation. Thresholds, the limit of 6 turns, the numbers of tours and the six starts are unchanged; the plan (v2.1) is not edited.
All tours are made up. Nobody has reviewed revision 6. **No registered run can start: the pinned form is empty.**

## 1. The findings

| Finding | Answer |
|---|---|
| **S1** git's settings can send the pinned address elsewhere | Git gets an environment of its own: no settings of user or system, a fixed `PATH`, an empty home, no ssh settings, no redirects. The settings of the bare folder are written anew before every command. Before each look or push, git is asked which settings it uses (only ours are accepted) and which address it would really call (it must be the pinned one, letter by letter). The re-scorer does the same with its own code. Tested with eight ways to redirect |
| **S2** one failure stops the run | **Six tries, 60 seconds apart** (`PROPOSAL`), also at the start of a run. During a run, every failure is a line in the witness. After the last try the run stops |
| **S3** a small step of the clock | 5 seconds back between two commits are allowed, as elsewhere |
| **S4** a stop can be used to choose | section 3 |
| **S5** ABSTAIN beside a clear reading | reported (`abstain_beside_a_clear_reading`); it changes no result |

**Passwords:** without the user's settings git has no stored password. For a protected branch the variable `D59_CREDENTIAL_HELPER` may name a helper. It can give a password, not an address.

## 2. Does a stop of the network cost a start? Written down beforehand: yes

Every stop costs one of the six starts, whatever its reason. **Reason:** a stop that costs nothing could be made by pulling the cable. Not counted are refusals before a start (the remote cannot be reached at the beginning). The other side: a network that is away for longer than five minutes six times ends the run as INCOMPLETE, although nothing is wrong with the robot.

## 3. Tours that were stopped

**What is recorded now.** Every stop leaves a line: reason, number of checks seen, length and SHA-256 of the frames so far. After a kill or a power failure the next start writes the line from the frames that are still there, marked late.

**What the code does now.** The repeat has the same seeds, so it must show the same pictures up to the stop, byte for byte.

| What is known of the earlier run | Result |
|---|---|
| the repeat shows **other pictures** than were seen before the stop | INVALID |
| the earlier run is a **part** of the repeat | the tour counts, as plan 5.3 says, and is reported |
| it had been seen **to its end**, or **nothing is known** of it | *doubtful*. Registered data: INCOMPLETE until it is decided what such a tour counts |

**Proposed rule for doubtful tours** (`PROPOSAL`; a new version of the plan and a row are needed before S7):

> "A tour that was begun more than once counts with its last run if the frames of every earlier run are a true beginning of the frames of the last one. Otherwise it counts against the system: a clean tour as not completed, a fault tour as missed. Every restarted tour is named in the report with reason and last known state."

It is not built in. Until the row exists the run stays INCOMPLETE, so that nobody finds out afterwards what suits.

**The strongest objection:** the rule trusts a file on the laptop of the person who may want to choose. The frames of a stopped tour are only announced on the remote at the next push. Somebody who cuts the network, shortens the frame file and then starts again passes the rule; this is not found. Only a push at every check (about 32 more for each tour) or "every restarted tour
counts against the system" would close it. The second is simple and safe, but one power failure during one of 24 fault tours would then end G5, in a run of about a week.
**The second objection:** the rule needs a simulator that repeats itself to the last bit, on this machine, also beside another program. G4's replays did so; for a tour with a pause and cameras it has not been shown.

## 4. H8: the drafted change of the plan, corrected

**The switch stays off** (`SLIP_COSTS_COMPLETION = False` in both scorers) until the row exists. The coordinator has told the user that the stricter rule is recommended under the standing approval (P-214). This replaces the draft in `DESIGN_REVISION_5.md`, section 4, whose sentence was not what the code does.

> **Plan, section 2.3 (5), add:** "A clean tour does not count as completed if, at any check inside a grasp of arm A after the first, the simulator's log shows a harmful slip (section 2.4) that this check did not flag, or if a slip check that section 2.4 asks for could not be measured. Slip in arm B's hand or across a handoff is not covered."
> **H8 in section 1.1:** the same meaning of "completed"; 10 of 12 unchanged. **The chances in section 6** are for the completion rate under the new meaning.

> `| P-NNN | **G5 plan: two conditions added to "completed" (H8)** <the user's words and date>. In a clean tour, a harmful slip that the check at that moment did not flag (checks inside a grasp of arm A after the first), or a needed slip check that was not measured, costs the completion. H8's number (10 of 12) is unchanged; fewer tours can pass. Decided before any S7 or S8b tour. Code: SLIP_COSTS_COMPLETION in loop_verdict.py and loop_rescore.py becomes True. | <status> |`

**To be known first:** how often slip cannot be measured. If one check in 300 fails and a tour has about 10 such checks, 3 % of the tours are lost by the second condition alone (`INFERENCE`, made-up rate). S5 can measure it. The two stricter lines `record` and `monitor` need a row of the same kind.

## 5. What stays unprotected

As in `DESIGN_REVISION_5.md`, section 2, and: the names of computers on the network (a changed `hosts` file; `https` and known ssh keys help), the git program itself, the password helper, and the shortened frame file of section 3.

## 6. Tests

WSL, one process, MuJoCo blocked, in parts under three minutes; no single run of everything. **`tests/test_d59_loop.py` was not run and not edited in this revision.**

| File | Result |
|---|---|
| `tests/test_d59_revision6.py` (new) | 15 passed |
| `test_review_revision5.py` | 15 passed; **the five expected failures are normal tests** |
| `tests/test_d59_revision5.py`, `test_review_revision4.py`, `tests/test_d59_revision4.py` | 27, 19 and 26 passed |
| `test_review_attacks.py`, `_2`, `_3` | 31 passed and 4 expected failures as before; 8; 16 |

**Changed in the reviewer's file,** marked there: S4, network cut: the lines about the failed tries are taken away as well. S4, stopped by hand: the case recorded as a fact that both scorers accept such a run; now it must be INCOMPLETE. S2 asks in addition that the failure is on record. In my own test of revision 5 a commit is now 6 seconds older instead of 1 (S3).

## 7. Still open before a registered run

1. The user's decisions: the rule of section 3, the two conditions of section 4, the lines `record` and `monitor`.
2. The pinned form with a protected branch; package versions; S6 does not use the form yet.
3. The real executor with a proof that a tour repeats itself; the plan's words for `check` and `shot` in the noise keys.
4. `test_d59_loop.py`, and a real reader on a whole tour. A review of this revision.
