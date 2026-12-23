# What G7 still needs (for the project owner, 2026-12-23)

`PROPOSAL`. G7 is the last gate: someone outside the project must be able to repeat what we claim, using only what is
public. This page says what is missing, who does it, and in what order. Decision numbers refer to `docs/G7_PLAN_DRAFT.md`
(G7-…) and `docs/release/G7_RELEASE_CHECKLIST.md` on branch `g7-repro-guide` (U-R…).

**Where we stand.** A stranger can set up the software and repeat our numbers for G3 and both failed G4 pilots. For G1 and G2 the
check exists, but was not yet run from a public copy. A stranger cannot run any robot simulation, because 35 files are missing
from the public copy.

## 1. Now, while the third pilot runs (nothing here uses much of the machine)

| Step | Who |
|---|---|
| Decide whether the G1 and G2 checks may load the simulation library without simulating. Then run them from a public copy (about 2 minutes, but 2.1 GB of memory, so better after the pilot) | **you**, then the assistant |
| Decide how the 35 files are published: as a download on GitHub, or also in an archive with a DOI (U-R1) | **you** |
| Decide how the item "compare learned and classical control" is met. No learned controller was good enough to compare (G7-1) | **you** |

## 2. When the third pilot has ended

| Step | Who |
|---|---|
| Read the result with the prepared tools and accept or correct it. Keep one of the four prepared texts in the report (4.4.9.2) | the assistant prepares, **you** decide |
| Record the result and the exception for the crash in the decision log | the assistant |
| **If it passed:** freeze the code, run the scored G4 test, sign off. **If not:** decide how G4 goes on; no fourth pilot is allowed | simulation time; **you** decide |
| Bring the finished G7 branches into `main` (guide, report, README corrections), after a freeze | the assistant |

## 3. The decision that sets the calendar

G7 as written comes after G5 and G6. Neither has a scored result, and G5's camera calibration does not work yet.
- **Wait:** one release at the end. By the current estimate G6 alone takes about 11 to 21 machine-days, after G5.
- **Release earlier:** publish G1 to G4 as they are, with the failures, and say that G5 and G6 are open. This is a release, not
  a passed G7.

**Recommendation:** release earlier, once G4 has an outcome. **You** decide (U-R2, U-R10).

## 4. Before any release

| Step | Who |
|---|---|
| Build the package with the 35 files, unpack it in a fresh public copy, and check that everything passes | the assistant |
| Show once that the robot model can be rebuilt from its public sources | the assistant, simulation library needed |
| Try the whole guide on a second computer | **you**, or someone outside the project |
| Ask at least one person who knows robotics to read the plans and the report. So far all reviews were done by AI assistants | **you** |
| Find out the terms for the cube model from GrabCAD; the site blocks automatic reading | **you** |
| Create the version tag and the release, and upload the package | **you** |

## 5. After the release

Download it once more, check it, and record the result. Then G7 can be put to you for sign-off, if G5 and G6 are done.
