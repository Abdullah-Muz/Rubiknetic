# Third look at R6: N1 to N5

2026-12-25. Independent. Subject: `g5-perception-kickoff` at `c7b92d46` (base `c698285b`), this change only. Second look: `REVIEW_R6_SECOND_LOOK_2026-12-25.md` (`577f9485`). DEVELOPMENT; UNSCORED.
Own tests: `docs/review_g5_r6_2026-12-25/test_review_r6_third.py`, 9, all pass. No MuJoCo, no picture, no verdict that counts, neither launcher started.

## Result

**N1 to N5 are closed. Nothing has to change before the rehearsal.** I will agree to `c7b92d46` if the rehearsal passes on exactly this code and shows nothing new. The word itself comes after it, in the file that the gate reads; this page is not it.

## 1. N1 to N5

| Point | State |
|---|---|
| N1 other projects | **closed.** I ran both commands of the run card: they work and show at once what is busy, also programs of other projects that the gate does not know. The table is clear enough to follow: not ours and busy or paused: not now; not clear: ask the user. My test still passes because it looks at the unchanged step 20 program; that is formal |
| N2 "not now", commit | **closed.** Eight of them in a row count no start (author's test) |
| N3 unscored verdict | **closed.** My test now ends as SERIOUS |
| N4 sign of life | **closed.** A missed one is noted and harmless; a broken watcher ends its step first |
| N5 closing | **closed.** The whole line is looked at. My test still passes because it looks at the old list, which is not used for this any more; formal |

## 2. Scoring before the end

- **A second verdict: no. A second score: no. A score before its verdict: no.** I ran 90 made-up trials with trouble in a verdict or a score (killed, killed after writing, failed), followed by the same command, by repaired code, or by closing, and counted what really ran. Each verdict and each score came to its end once, the verdict always first. The scoring program itself refuses without a verdict and never writes over a score.
- **A firm end: yes, the two hours.** "Not now" costs no start, but its time counts (tested). A commit during the run has no time of its own; it cannot go on by itself, because every start needs a person.
- The closing score has its own ten minutes (tested).

## 3. Repeated writing

**No half and no doubled entry.** Only the opening of the journal is repeated, not the writing; a refused opening has written nothing (tested with one and three refusals before every line). The verdict is written beside and linked, so it is whole or not there. If a file is held for longer than the attempts, the watcher stops, and the next start finds the finished verdict and takes it (tested).

**On the real disk:** the rehearsal and the author's tests write to WSL's own disk, the trial writes to the Windows disk. I tried it there: a whole made-up trial with one kill, the writing of a verdict by hard link, and 300 signs of life. All of it works.

## 4. Small, may stand

None of these can spoil the trial or its reading.
1. If the scoring before the end is killed from outside every time, the trial can neither end nor be closed. Theoretical: it needs less than 0.5 GB.
2. Run card: besides `init`, `systemd` and shells, idle system services are normal in WSL, and `System` and the virus scan in Windows.
3. The warning on the screen shows the beginning of other programs' command lines. Do not copy it into a report; the page says so for the names.
4. Section 6 has a stray comma after "three moved camera setups".

## For the word after the rehearsal

I will need: the commit with `results_step24_rehearsal.json`, `ok` true, made with `c7b92d46`; no program, list or page changed since. The commit that I name must hold that file, otherwise the gate refuses.

## Tests, limits

- Own: 9 passed. My file of the second look: 10 passed, 3 fail because the gaps are closed, 1 left out for time (135 trials on the names of the outcomes; the table is unchanged).
- Author's: `test_perception_step24_rigs.py` 73 passed, `test_perception_no_leaks.py` 46 passed.
- **Not checked:** the rehearsal; everything with MuJoCo; a file that is really held by another program on this disk.
- No command was refused.
