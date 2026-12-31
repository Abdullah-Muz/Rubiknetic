# Superseding note to `seed_audit_inventory_2026-12-19.md` (2026-12-20)

The dated inventory next to this note is a result of 2026-12-19 and is kept unchanged. Two of its registry rows are
superseded:

| Inventory row (2026-12-19) | Superseded by (registry in `seed_audit.py`, 2026-12-20) |
|---|---|
| seed 28163-28199, approved-unused, "inside SEEDS_OK; P-196 fresh range approved for the PR2 pilot only" (line 47) | seed 28163-28172, approved-unused: G4 round 3 (R3), approved in principle by P-208 (2); seed 28173-28199, reserved: unassigned G4 reserve |
| draw 528163-528199, approved-unused, "images of the P-196 seeds 28163-28199" (line 15) | draw 528163-528172, approved-unused: G4 round-3 plan draws; draw 528173-528199, reserved: images of the G4 reserve |

G6 uses none of 28151-28199 (reserved for G4 PR2/PR3 and the G4 reserve). Source (`FACT`): G4 round-3 proposal
revision 2, `docs/G4_ROUND3_PROPOSAL_DRAFT.md` on branch `g4-pr2-rca` at `d028661`, §(c) and its P-NEW-S row text,
on P-208 (`main` `docs/DECISION_LOG.md`, 2026-12-20). The round-3 proposal itself is a `PROPOSAL`, not in force; the
G6 side withdraws the 28151-28199 option regardless, so nothing depends on which round-3 variant is approved.

Code: `g6_exec.G4_RESERVED_SEEDS = (28151, 28199)`; `g6_exec.g6_config_problems` refuses a trial list with any such
seed under every `seed_guard` mode (`"dev"`, `"runner_seeds"` or any other value), at load and at execute. The real
adapter `rubiknetic.g6.seq_tour_adapter.SeqTourG6Executor.run_tour` raises before `seq_tour.scored_tour` is called
for such a seed. Tests: `test_d49_exec.py` (`test_g4_reserved_seeds_refused_under_every_guard_mode`,
`test_g4_reserved_seeds_refused_end_to_end`), `test_d49_seed_audit.py`
(`test_g4_block_rows_follow_round3_proposal_rev2`), D53 `test_d53_executor.py`
(`test_adapter_refuses_g4_reserved_seeds_before_seq_tour`).

The inventory's counts and examples are not re-run here; a new inventory would be a new dated result.
