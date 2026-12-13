# Paper draft: G1/G2 (IEEE conference format)

`main.tex` + `refs.bib`, draft 1, 2026-12-13. Built from `docs/writeup/G1_G2_DRAFT.md` (revision 2, fact-checked)
and `docs/writeup/G3_DRAFT.md`. Not for submission or circulation without the author's approval.

Compile (TeX Live is installed in WSL since 2026-12-13; Overleaf works too). `main.pdf` is the committed build:

    pdflatex main && bibtex main && pdflatex main && pdflatex main

Before submission:
- re-check every number against the cited records at one fixed commit;
- run a systematic literature search (the related work rests on targeted searches only);
- verify the `VERIFY`-marked bibliography entry (pre-touch sensing, ICRA 2017);
- add figures (cube model, two-arm scene, a turn time series) and the public repository URL;
- consider at least one human expert reader: all review so far was by language-model assistants.
