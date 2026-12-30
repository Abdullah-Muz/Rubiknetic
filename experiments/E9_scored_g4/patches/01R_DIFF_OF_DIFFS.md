# Patch 01R: what changed from patch 01, and why (diff of diffs; `PROPOSAL`, not reviewed, not in force)

Prepared 2026-12-20 on branch `g4-freeze-r3` for P-211 (e) ("Freeze patch 01 is regenerated so that its item 17 no
longer says the straddle fault path went untested") and P-212 (6) ("patch 01 is regenerated; SHA-256 values are
re-recorded in `APPLY_ORDER.md` and `SERIES_REAL`; all are independently reviewed before the freeze (review M4)").
Labels: `FACT`, `INFERENCE`, `PROPOSAL`. Patch 01 itself is not edited; it stays in this folder as superseded.

| | File | SHA-256 |
|---|---|---|
| old | `01_appendix_B_recommended_set.patch` (`g4-postpilot-prep` `3c04385`) | `82e77234d0faf52a036e203ea4bed2934d60651d166019ab6b646868caa8c725` |
| new | `01R_appendix_B_recommended_set_variant_b.patch` | `b73e82285000c7067d3ea94da33c460f890c70208513773354b0bdb6cba26347` |

## How 01R was made (`FACT`, 2026-12-20, throwaway WSL-git clone in the session scratchpad, push disabled, deleted afterwards)

1. Checked out `g4-freeze-prep` `0f0258a` (patch 01's recorded base), `git apply` patch 01, `git add -N` its new file.
2. `git diff --abbrev=7` of that tree is **byte-identical** to patch 01 (`cmp`: no difference). So the method
   reproduces 01 exactly. Plain `git diff` differs only in the abbreviated blob hashes on the six `index` lines,
   because git 2.43 picks 8 characters in this repository.
3. Replaced the three lines of item 17 in `PREREG_REV3_CANDIDATE.md` and nothing else. Wrote `git diff --abbrev=7`
   as 01R. No CR characters.

## The whole diff between the two patch files (`diff 01 01R`, verbatim)

```diff
2c2
< index 192db5a..a447bba 100644
---
> index 192db5a..ebbb232 100644
216,218c216,218
< +17. **Fault paths at the frozen code** (P-188 D-3 a; O-8 (2) a, ⟦FILL: DECISION_LOG row⟧): the pre-freeze D-3 fault
< +    smoke ran one tour per fault on B's c1 hold only; the straddle fault path, which the scored fault blocks use
< +    for one tour each, was not run at the code to be frozen before the scored run.
---
> +17. **Fault paths at the frozen code** (P-188 D-3 a; O-8 (2) a, ⟦FILL: DECISION_LOG row⟧; P-210 (3), P-211 (a)): the
> +    pre-freeze D-3 fault smoke ran one tour per fault, on B's c1 hold, at the code to be frozen before the scored
> +    run; every scored fault tour also uses c1 (c1 one-layer receives only, narrowed after PR2).
```

Nothing else differs. Every other hunk, every other file (`pilot_r2/check_plans.py`, `run.py`, `scored_list.py`,
`seed_search_ack.json`, `verdict.py`) and every hunk header is byte-identical. Item 17 keeps three lines, so the
last hunk's header `@@ -1969,6 +2000,9 @@` is unchanged.

## Each change explained

| # | Change | Reason |
|---|---|---|
| C1 | PREREG `index` line: post-image blob `a447bba` → `ebbb232` | It follows from C2-C4: the patched PREREG file has different content. The pre-image `192db5a` is unchanged, so 01R needs the same base as 01. |
| C2 | Removed "on B's c1 hold only; the straddle fault path, which the scored fault blocks use for one tour each, was not run" | This was untrue under variant B. P-211 (a): "Every PR3 tour and every scored trial uses hold c1". The fault blocks are "unchanged, all c1". No scored fault tour uses straddle, so 01R makes no claim about straddle at all. That is the review M4 (b) finding and the P-211 (e) instruction. |
| C3 | Added "every scored fault tour also uses c1 (c1 one-layer receives only, narrowed after PR2)" | This states the c1-only scored list. It carries the scope phrase P-211 (b) requires of G4 pass statements, verbatim. It replaces the coverage gap that is gone with something true: the D-3 smoke hold and the scored fault hold are the same. The `INFERENCE` limit stays: one smoke tour per fault (n = 1) at the frozen code. |
| C4 | Citation added: "P-210 (3), P-211 (a)" | P-210 (3): the D-3 tours run after PR3, on the code to be frozen, all c1, before D45 stage 0. P-211 (a): the c1 rule. Both are recorded rows on `main` `cf6f6ad`. The `⟦FILL: DECISION_LOG row⟧` for O-8 (2) a is kept, because O-8 (2) a (D-3 on c1, as P-188 names) is still the choice and still has no row of its own. |
| C5 | "ran ... before the scored run" (the tense is kept) | As in 01, the text describes the state at the freeze commit. The D-3 tours come before the freeze (P-201 (3) order, P-210 (3)), so "ran" is correct when 01R is applied. |

## Left identical on purpose: please confirm in review (`FACT`: these are in 01 and in 01R)

The task was to keep every other item of 01 identical. These passages are round-2 specific. They are **not** changed
in 01R, and they are listed here so that the reviewer decides on each:

| # | Where in 01R | Text | Status under P-209..P-212 (`INFERENCE`) |
|---|---|---|---|
| F1 | PREREG hunk 1 (patch l. 18-19), the post-pilot commit list | "every commit from the pilot of record's launch commit (`2276c24`) to the freeze commit" | `2276c24` is PR2's launch commit. P-212 (5) makes the PR3 launch commit the zero-diff base, so the label "the pilot of record's launch commit" is wrong under round 3. The range `2276c24..FREEZE` is a superset of the PR3 range, so the list itself loses nothing. Either correct this when the fills are written in the freeze commit (P-211 (e) does not list §0.x), or produce 01R v2. |
| F2 | PREREG §6 compute-cap hunk (patch l. 144) | "the pre-freeze pilot of record (round 2), the D41 replays, ... are reported ... but not counted" | The rule (pilot not counted) still holds. The label "(round 2)" is out of date: PR2 and PR3 are both pilots and neither is counted. This is a candidate for the freeze-commit rewrite. |
| F3 | `scored_list.py` docstring l. 63-65 and `SKELETON_CONFIG` comment (patch l. 313-315, 325-326) | "P = the round-2 pilot of record's peak RSS, read mechanically by pr2_mem_threshold.py" | P-212 (5): the scored `min_free_mem_gb` is re-derived "from max(PR2, PR3) peak RSS". This is a comment in a **frozen code file**, not PREREG text. So the P-211 (e) PREREG rewrite does not reach it. The value 2.0 and the code are unaffected. The reviewer should decide between: accept it as a comment fixed with the value edit at the freeze (its own row, as `APPLY_ORDER.md` note 3), or 01R v2. |
| F4 | PREREG §3.4 hunk, **context** lines (patch l. 86-89) | "even seed c1, odd seed straddle ... TF1 c1, TF1 straddle ... 33001 (straddle)" | These are context, not added text. They must stay as they are for 01R to apply. The ordering rule (P-211 (e), review M4 (c)) rewrites §3.4 **after** the series, in the freeze commit (kit list B3). If §3.4 were rewritten first, 01R's hunk at l. 672 would fail, as 01's would. |
| F5 | PREREG §9.2 hunk, context (patch l. 189) | "would void the round-2 pilot (P-199 (2))" | Context only. P-210 (2) carries the same voiding clause to PR3. Rewriting it is left to the freeze commit. |
