# Independent reading of `collect_step14.sh` and the drafts

2027-01-01. Read: `23edc846` (`g4-step14-prep`). The reader is an AI assistant who wrote neither. RAN = tried on made-up folders or on a copy of the real files of my own (the script was never run on the real folder; step 13 was still in its group REST). READ = from the text.

**Ready, with the repairs below.** In the source files that were finished I found nothing private but what the README names (RAN: no name of a person or of another project, no computer name outside the XML files, no Windows folder, no mail address). The outputs of REST, PLANS and OFFLINE did not exist yet; the script looks at them.

| # | Question | Found (RAN) | Now |
|---|---|---|---|
| S1 | 1 | **Windows homes went through** as `C:\\Users\\` (so JSON writes it), `C:/Users/` and on other drives | every form is found |
| S2 | 1 | **The list of private words found nothing** if an editor of Windows had put its mark before the first word, a blank behind one, or saved it as UTF-16 | mark, blanks and CR are taken off; UTF-16 is refused |
| S3 | 1 | In a file with a zero byte a private word was not found | read as text, whatever it holds |
| S4 | 1 | A name under `third_party_cad/` without quotation marks would have stayed in a packed file (none is there today) | refused |
| S5 | 2 | The word REFUSED anywhere in the last lines of a test process, which stand in `step13.log`, refused a good step | only at the beginning of a line, as `step13.sh` writes it |

A packed file that cannot be read, or a list of words that could not be made, is a refusal now, too (READ).

**2. Right outcome?** Yes. A failed, missing or extra exit, a failed, broken or **skipped** test (then `freeze_tests.sh` itself says FAIL), five processes, another commit, a step still running: refused (RAN). On a copy of the real files with a made-up end in the form of `freeze_tests.sh` and `freeze_groups.py`: copied, 24 files. Line ends of `/mnt/c` change nothing: `evidence/** -text`.

**3. `ROW_PASSED`:** every number is right: 193,262 steps, 7 decisions, second and fifth handoff, 1 trace array and 407 signal arrays, 0 differences; the limits are those of `STEP13_READING_RULES.md`. The places for the tests are filled from the lines `junit_...: N passed`.

**To remember:** the script finds only names that stand in WORDS. Put in the names of all persons, accounts and other projects. Four names of branches that exist only on the laptop become public (README); that is for the user's ear.

Tests: 44 passed (24 before); 12 of the 20 new ones fail on the old script, the other 8 were right before.
