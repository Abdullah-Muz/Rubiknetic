# R5: the word on the moved camera, and on the wording of P-249

2026-12-25. Independent. Read: `g5-perception-kickoff` at `6fe90fc1`, and P-249 on `main`. DEVELOPMENT; UNSCORED. No picture was opened.

## The word: **NOTICED stands.** It is not a NO READING.

**The calibration is the same.** `FACT`, compared number by number in the two files in `out/`:
- `diagnostics` of both runs: 1,004 numbers, no difference. `status` and `reasons` of d3 are the same too.
- `rejected_cams` of the moved run is equal to `cams` of R5: 68 numbers, no difference, the same text. In R5 itself `cams` and `rejected_cams` are equal as well.
- d5's values differ only where they must: the four values of the poses shown again.
- Both runs used the same pictures for the 80 poses (same hashes) and the same programs (between the two commits only output files changed).

**The flag is a program fault.** `step22_d5.judge` returns `cams: None` whenever it refuses, although it judged with the rejected cameras of d3. `step23_verdict.py:82` then takes d3's cameras, and those are empty too, because d3 had also refused. Line 91 compares this empty field with R5's cameras. **So with a refusal by d3, a refusal by d5 can never give "same", whatever the calibration is.** If d3 had accepted, the flag would have been right.

**No rule asks for NO READING here.** The protocol (4.1) names the cases: camera 3 above the limit before, no fit, no valid pictures, a program that stops. None of them is there. "A different calibration counts as NO READING" was my proposal in `REVIEW_R5_PREPARATION.md`; it was meant for a calibration that really differs. This one does not.

**The conditions of NOTICED, checked:** d5 refused; camera 3 has 1.694 px, limit 0.55, before 0.048; the other three stay at 0.041, 0.025 and 0.015. By the labels camera 3 moved by 1.2000 mm across its line of sight, was not turned, and the others did not move. The same eight poses were used. Own calculation of the cube's error against the moved cameras: 0.63 mm (reported 0.65; my measure is the shift of the cube's middle, not quite the same). The setup was really bad.

**My mistake:** I called the programs ready and did not see that this comparison cannot come out true in this case. The rehearsal could not show it, because nobody was allowed to look at its content.

**For later (`PROPOSAL`):** compare `diagnostics.rejected_cams` or the cameras that d5 judged. No result file is changed; this page is the correction.

## The PASS in P-249: rightly stated, with four omissions

**Right** (each compared with the files): d5 accepted, all four lines met, cube at most 0.042 mm (own calculation 0.040), 388 pictures, limits and values of camera 3, all camera places within 0.22 mm (largest 0.2127), d3 refused, R1 named beside it, one run, no rate, S1 of the plan not passed.

**The protocol wants these in every report (section 1, and section 2 for the last); they are missing in the row:**
1. d5 is the **third** development after R1's result was seen. The row says only "made after it".
2. The pose list was **checked beforehand** (every camera must see the cube); d5's result holds only for such lists.
3. The poses shown again **had nothing to find** in the PASS: 32 of 32 pictures were the same bit for bit. That test of d5 was exercised only by the moved camera.
4. A pass is a **confirmation, not a strong test:** about 9 in 10 was expected. And 6 of the 80 poses were replaced because of contact.

None of this changes the outcome. I propose one added sentence, in a later row if this one is not to be changed. The sentence on the flag can now say: confirmed by the second reader.

**Not checked:** the fit and d5's values from the pictures; the drawing of the pictures. I compared files, read the programs and recalculated the cube's place and the cameras' movements from calibration and labels.
