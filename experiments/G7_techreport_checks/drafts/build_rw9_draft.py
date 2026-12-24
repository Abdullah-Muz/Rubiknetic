"""DRAFT, not applied anywhere: writes the text of patch "RW9" (G4 limits 19 to 29 and corrections) into a copy of the
pre-registration candidate. Input: the candidate after the freeze series and RW8 (blob a53712b2). Standard library only.
Every old text must occur exactly once, otherwise it stops. How the patch file is made and proved: RW9_DRAFT.md beside it.

Usage: python3 -I build_rw9_draft.py CANDIDATE_IN CANDIDATE_OUT
"""
import re
import sys
import textwrap

LIMITS = [
    (19, "**Joint ranges of the maker's robot description, not of its data sheet.** The model lets joint 2 go to 120° and joint 4 to −11°. "
         "Both values are the maker's own (robot description, developer manual); its data sheet for the current xArm7 ends at 116° and −6°. The narrower "
         "ranges had been approved (P-17, P-97 (4)) and were not applied; ⟦FILL: joint range and speed row⟧. In the unscored pilots 17 of 132 carries, in 10 of "
         "26 tours, were planned with arm A's joint 2 exactly at 120.0° (PR3: 9 of 51 carries, 5 of 10 tours). A robot with the narrower range could not "
         "carry out these plans as they are. \"Feasible\" in this text means: within the joint ranges of the model. In the scored plans: ⟦FILL: number of carries "
         "and tours with arm A's joint 2 above 116°⟧."),
    (20, "**In the simulation the wrist of arm B turns back faster than the real one can.** After each turn arm B's last joint turns back in one second, with the "
         "hand open but still around the cube, which arm A holds. The commanded peak is 283, 424 or 565°/s for a way back of 180, 270 or 360°. The maker states at "
         "most 180°/s, and the project's own limit of the same size (R2-17, kept by P-97 (4)) was not built in. In PR3 this concerned 29 of 60 turns. The real "
         "speed is not recorded. The same joint comes close to its end stop: a half turn on arm B's nearest side (+x), after two handoffs for which B had turned "
         "its fingers by 90° each, is commanded to 3.4° from the stop, with corrections to 2.2° so far. No code checks this angle and no record holds it. At the stop "
         "a turn would end short, or the tour would stop."),
    (21, "**Commands the real arm does not take.** Both arms are controlled by joint torques. The real xArm accepts only positions or speeds (P-134)."),
    (22, "**One measuring program.** The angle of a turn, the rotation and the slip of the cube in arm A's hand, the drift of the other layers and the pressing of cubies "
         "into each other are measured by one program during the run and stored, and both scorers read the stored values. That both scorers agree therefore "
         "does not test the measurement. The trace holds no rotation of the cube and no angle of a cubie. Rotation and slip of the cube in the hand can be worked out "
         "again from the poses stored at the end of each phase (done after PR3: the same values in all 140 turns of the three pilots); these poses come from the "
         "same run. Turn angle, drift and pressing cannot be worked out again without a new run. (The cube states of limit 18 can at least be checked against the moves.)"),
    (23, "**Sinking pads are not judged.** The finger pads sink into the cube by up to 2.0 mm in the pilots (PR3: 1.9 mm). This is recorded, no criterion judges "
         "it, and it is not shown that real pads do the same."),
    (24, "**Not visible in the records:** force peaks shorter than 5 ms, the forces between cubies, and the first seconds of each tour (the pick-up from the "
         "stand), for which only summary values exist."),
    (25, "**The release check can stop a good tour by mistake.** One such stop fails the tour, and with it G4. From recorded data, the chance of at least one false stop "
         "in 20 clean tours was estimated before the scored run at about 23 % (bootstrap range 0 to 53 %; the true value is above 0). The figure rests on 15 "
         "one-layer tours; one single release makes most of it (without it about 4 %). An \"ok\" means that B carries weight, not that A has let go: in 59 of 82 "
         "releases of PR3 A still touched the cube. The robot acts on the check only when the release phase has ended, 1.2 to 1.9 s after the decision in the six "
         "recorded drops; the 0.2 s limit judges the recorded decision, not the reaction. All six drops recorded at a release had B's hand open."),
    (26, "**Tested length.** No tour before the scored run had more than 33 operations or 20 handoffs; the planned scored tours can have up to 24 handoffs (§0.3). "
         "Of 39 different movements of arm A in PR3 (counted as different if any joint ends more than 0.2 rad apart), 10 occurred only once, and a new one still "
         "appeared in the ninth tour."),
    (27, "**The start sequence.** Each tour begins with the start B1c (arm A first closes to a wide cage, squares the cube, then grips), not with the start B0 "
         "that passed G2. B1c was checked only in unscored runs; the separate re-validation foreseen in P-160, P-163 and P-164 (7) was not carried out. The scored run "
         "tests B1c for G4's start range only (within 1 mm and 1 degree), and only as part of a whole tour."),
    (28, "**Assumed noise of the force sensor.** The release check was built and judged with noise of 0.1 N, independent in each sample, without drift. A real "
         "sensor may behave differently."),
    (29, "**One computer.** That a run repeats exactly was shown on one computer with one set of versions only."),
]

# (place, old text with free line breaks, new text)
CHANGES = [
    ("0.17", "C2c: 0 of 193 clean false positives,", "C2c: 0 of 193 clean false positives in recorded runs (not the rate to expect: §12 item 25),"),
    ("0.17 (d)", "No recorded E_z drop exists, so C2c's detection in the E_z geometry is untested.",
     "The only recorded E_z drop is 28143, which C2c's window missed; it has not been tested further in the E_z geometry."),
    ("1", "every op of every scored plan passes `compile.py`'s static checks (recorded clearances,",
     "every op of every scored plan passes `compile.py`'s static checks (feasible = within the joint ranges of the model, §12 item 19; recorded clearances,"),
    ("5", "recomputes every criterion from them with its own copy of the limits.",
     "judges every criterion from them with its own copy of the limits. Turn angle, drift, cubie penetration, core rotation and core slip are measured once, by the executor; the script reads these stored values and does not measure them again (§12 item 22)."),
    ("7.5", "recomputes each criterion from raw record values (never the stored `ok_*` flags),",
     "judges each criterion from the stored record values, never the stored `ok_*` flags (what it cannot measure again: §12 item 22),"),
    ("11 item 28", "no E_z drop is recorded, and the injection tests (D45)", "the only recorded E_z drop (28143) was missed, and the injection tests (D45)"),
    ("11 item 32", "No recorded E_z drop exists, so C2c's E_z detection is untested;",
     "The only recorded E_z drop is 28143, which C2c's window missed; it has not been tested further there;"),
    ("12 item 1", "1. Simulation only; every `ASSUMPTION` of §0.6 applies.",
     "1. Simulation only; every `ASSUMPTION` of §0.6 applies, with the limits of G1 and G2, including the unsettled fit of the magnets in a real piece."),
    ("12 item 3", "it costs about 2.7 handoffs and 0.21 modelled h per draw (D35 §4 (a)).",
     "it costs about 2.7 handoffs and 0.21 modelled h per draw (D35 §4 (a)). Arm B receives the cube only with the one-layer grip (c1), a restriction made after "
     "PR2's results (P-211). Nothing is claimed for the two-layer grip, which failed 3 of 5 PR2 tours."),
    ("12 item 7", "core rotation 1.389° against 2.0° (28128 t10, D31); handoff translation 0.315 mm against 1 mm (FRP §0).",
     "core rotation 1.817° against 2.0° (D10 s28145 t12, one-layer grip); in PR3 1.751° (s28169 t18; the next largest 1.398°); in PR2's two-layer tours it was exceeded "
     "three times (up to 2.263°). Handoff: 0.343 mm against 1 mm (PR2) and 0.687° against 2° (PR3)."),
    ("12 item 10", "2.71 mm over two consecutive carries in one holding segment)", "2.71 mm over two consecutive carries in one holding segment; in PR3 up to 1.84 mm per carry and 3.33 mm over two carries)"),
    ("12 item 10", "It is reported, not judged (§5.3), and", "It is reported, not judged (§5.3); there is no limit for it, so a larger slip would not fail a tour by itself; and"),
    ("12 item 16", "no E_z drop has been recorded, so detection in that geometry rests on",
     "the only recorded E_z drop is 28143, which this check missed; the second watch (P-184 (3)) stopped the repeated tour 0.04 s after the last contact. That watch is "
     "off in normal releases. More evidence in that geometry rests on"),
]
WIDTH = 118


def change(text: str, old: str, new: str) -> str:
    """Replaces `old`; only the changed lines are wrapped again, so that the patch stays small; tables never."""
    hits = list(re.finditer(r"\s+".join(map(re.escape, old.split())), text))
    if len(hits) != 1:
        raise SystemExit(f"{len(hits)} times instead of once: {old[:70]!r}")
    m = hits[0]
    lines = text.split("\n")
    first = text.count("\n", 0, m.start())
    last = text.count("\n", 0, m.end())
    if lines[first].startswith("|"):
        return text[:m.start()] + new + text[m.end():]
    end = last + 1
    start = sum(len(x) + 1 for x in lines[:first])
    stop = sum(len(x) + 1 for x in lines[:end]) - 1
    body = text[start:m.start()] + new + text[m.end():stop]
    lead = re.match(r"\s*", body)[0]
    item = re.match(r"(\d+\. )", body)
    rest = " " * len(item[0]) if item else lead
    body = textwrap.fill(" ".join(body.split()), WIDTH, initial_indent=lead, subsequent_indent=rest, break_long_words=False, break_on_hyphens=False)
    return text[:start] + body + text[stop:]


def main() -> None:
    t = open(sys.argv[1], encoding="utf-8", newline="").read()
    for _, old, new in CHANGES:
        t = change(t, old, new)
    at = t.index("\n## Appendix A. Failure-reason table")
    head = t[:at].rstrip("\n")
    if "\n18. **The cube states are stored readings**" not in head or "\n19. " in head[head.index("\n## 12. Limitations"):]:
        raise SystemExit("limit 18 (RW8) is not there, or a limit 19 is there already")
    add = "\n".join(textwrap.fill(f"{n}. {x}", WIDTH, subsequent_indent="    ", break_long_words=False, break_on_hyphens=False) for n, x in LIMITS)
    open(sys.argv[2], "w", encoding="utf-8", newline="").write(head + "\n" + add + "\n" + t[at:])


if __name__ == "__main__":
    main()
