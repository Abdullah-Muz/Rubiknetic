# B1c offset fix on dev seeds (UNSCORED; P-160; 2026-12-01)

**Status.** Development work on the P-160 dev seeds only. No fresh seeds were run. **Proposed** for the B1c start:
**pre1**, defined in §2. It is not yet validated on fresh seeds. That step needs a rule fixed in advance and the user's
approval; a draft P-162 is given in §6.

## 1. Problem (from P-160, `FACT`)

On the P-159 fresh seeds, the cage start (P-159, frozen in `../fresh_check/FROZEN.md`) left the cube about 0.8 mm
further along the axial (world x) direction at t0 than B0 did. Both cage-only voids came from the 3 mm t0 offset limit
(3.07 and 3.33 mm). P-160 asked for that offset to be reduced, tuning on dev seeds 50300-50499 only.

## 2. Frozen candidate: pre1 (`PROPOSAL`)

pre1 is the frozen P-159 cage start followed by **one extra arm command before the stand drop**:

1. Steps 1-6 of the cage start, exactly as in `../fresh_check/FROZEN.md` §2: cage at 0.30 rad, +6 mm world-y push,
   exact return, close at 0.5 rad/s, 0.3 s hold.
2. **Re-centre.** The cube is gripped and the stand is still up. Arm A's 7 joint-position targets move by
   dq = pinv(J₆) · [−0.69, −0.44, +0.44 mm, 0, 0, 0]. J₆ is the 6×7 Jacobian of arm A's gripper base at that moment,
   with orientation held. The move follows a cosine profile over 0.3 s, then holds for 0.2 s. The targets stay there
   for the rest of the episode.
3. B0's own 0.3 s hold, stand drop (0.5 s) and 0.5 s settle then run unchanged. t0 is the end of the settle.

- **P-16.** These are robot commands only. The correction is a constant calibrated on dev seeds. No cube state, target
  or model edit is used (`model_edit` = {} in every record).
- **Code.**
  - `of_run.py` with `RECENTRE_PRE=0.69,0.44,-0.44 --cand cage --qcage 0.30 --shift 0.006`, in
    `Cage2Arm._post_close` and `_move_base`.
  - `../sq_run.py` is imported, not edited. Its sha256 `3748e253…` is the one frozen for P-159.
- **Measured motion.** Seed 50300: commanded (−0.69, −0.44, +0.44) mm. The gripper base moved (−0.50, −0.33, +0.13) mm
  and the cube core (−0.56, −0.30, +0.09) mm.

## 3. How pre1 was reached (`FACT`, all dev seeds 50300-50323)

- **cage2 (push-back).** After the cage, a second push back toward the centre (`SHIFT2` 2.5 / 3.5 / 4.5 mm; 4 seeds
  each).
  - The x offset vs B0 stayed at +0.66 to +1.06 mm, and y went to −0.49 to −0.66 mm.
  - **Rejected.**
- **cagerc** and **rc2**. These re-centred after the stand drop, during B0's 0.5 s settle (`RECENTRE`). cagerc used
  x, y only (0.78, 0.47 mm); rc2 used (0.66, 0.45, −0.60) mm.
  - cagerc removed x and y but left −0.66 mm in z.
- **rc3.** The same placement, with (0.69, 0.44, −0.44) mm.
  - The median t0 offset vs B0 was +0.03 / +0.00 / +0.07 mm.
  - **rc3 then failed G3 void screening on 22/24 starts.** The commanded move falls inside B0's stand-drop
    measurement window, so `stand drop shift` (limit 1.0 mm, `trials._pre_t0_reasons`) read 1.00-1.05 mm.
  - The first t0-only screens missed this because they did not apply the void functions. `devsum.py` now applies the
    real ones (`trials._contact_reasons("start", ..., cube_stand=False)` + `trials._pre_t0_reasons`).
- **pre1.** The same correction, moved to before the stand drop. The re-centring is then complete before B0 records
  the cube's position (c2), so the drop check measures only the drop, as for B0.

## 4. Results, t0 only (24 dev seeds, `FACT`)

| Arm | void | stand drop shift med / max | distance from nominal at t0 med / max | δ0 at t0 med / max | median t0 offset vs B0 (x / y / z) |
|---|---|---|---|---|---|
| B0 | 4 | 0.10 / 0.17 mm | 0.91 / 2.71 mm | 0.63° / 5.42° | — |
| cage (P-159) | 4 | 0.17 / 0.20 mm | 1.18 / 2.01 mm | 0.27° / 0.64° | +0.78 / +0.47 / −0.04 mm |
| rc3 | 22 | 1.03 / 1.05 mm | 0.96 / 2.34 mm | 0.29° / 0.69° | +0.03 / +0.00 / +0.07 mm |
| **pre1** | **4** | **0.10 / 0.13 mm** | **0.97 / 2.36 mm** | **0.28° / 0.67°** | **+0.03 / −0.01 / +0.07 mm** |

- **The 4 voids** are the same seeds in B0, cage and pre1: 50303, 50305, 50316 and 50322, each with start cubie
  penetration of 0.79-1.10 mm during the stand settle, before the arms' starts differ.
- **Distances from nominal above 2.5 mm:** B0 1, cage 0, pre1 0.

## 5. Results, full 3-move P-148 episodes (24 dev seeds, zero residual, `FACT`)

| Arm | pass / valid | fixed vs B0 | broken vs B0 | per-move max core rotation med / p90 / max | guard stops | failed `ok_*` flags |
|---|---|---|---|---|---|---|
| B0 | 17/20 | — | — | 0.70° / 1.78° / 5.18° | 0 | `ok_core_rot` |
| cage | 20/20 | 3 (50300, 50306, 50323) | 0 | 0.28° / 0.46° / 0.52° | 0 | none |
| **pre1** | **20/20** | **3 (50300, 50306, 50323)** | **0** | **0.26° / 0.49° / 0.63°** | **0** | **none** |

- All three B0 failures are core rotation: totals 3.20°, 2.80° and 2.89°.
- Full episodes were run with `sq_run.py --nmoves 3`. Void status comes from the start record, using the same functions
  as above.
- *Note, 2026-12-26:* `runs/` also holds eight full episodes of rc3 (`full_rc3_50300.json` to `full_rc3_50307.json`). All eight are void starts for the reasons of section 3: seven by the stand drop shift (1.01 to 1.05 mm), one of
  these (50303) and 50305 by cubie penetration. Their `"pass": false` names only these reasons and no turn; they are not counted above. The list was broken off after them: the logs of 50308 and 50309 end without a result (on the record host, not in the repository), and the next list, `jobs_full_bc.txt`, has B0 and cage only.
- **Caution.** In full-episode records, `core_offset_world_mm` is measured after the last move, not at t0 (see
  `sq_run.t0_metrics`). `devsum.py` labels it "at end".

**Interpretation (`INFERENCE`).**
- On dev seeds, pre1 removes the cage's t0 offset relative to B0 without new voids, and keeps the cage's tilt
  correction and its turn results.
- 20 paired dev seeds with 3 B0 failures are too few to separate pre1 from cage. The dev seeds were also used to tune
  the correction, so these numbers are not evidence for fresh seeds.

## 6. Next step (`PROPOSAL`, needs user approval as P-162)

A short fresh-seed check of B1c = pre1, set up like P-159. pre1's settings and code hashes are frozen in a FROZEN.md
before any fresh seed runs. The arms, seeds and rule are given in the chat message that goes with this commit, and
are recorded in `docs/DECISION_LOG.md` only after the user approves them.

## 7. Files

- `of_run.py`: dev runner (wraps `../sq_run.py`).
- `devsum.py`: summary with the real void functions.
- `queue.sh`, `jobs_*.txt`: job lists.
- `delta3.py`, `paired.py`, `summ.py`, `trace_dx.py`: earlier helpers.
- Raw records in `runs/` (committed since 2026-12-24, `e4db7f8f`; they were git-ignored before)
  and logs in `logs/` (git-ignored). Library versions are those of the WSL venv
  `~/.venvs/rubiknetic`, as P-159.

sha256 at freeze:
```
2fe73a17c34395b54512d51b1df249977d79a2ab7304f3a2630dd4ce35c0a206  experiments/G3_env/diagnostics/squaring/offset_fix/of_run.py
3748e253908ceb9fcf05b6c4e4d79e304fd80c6540b4cbb14203238840e1c3bd  experiments/G3_env/diagnostics/squaring/sq_run.py
```
