"""G6 offline building blocks (D49; UNSCORED; DRAFT PROPOSAL, not in force).

Pure Python, no MuJoCo. Reads the G2-frozen ``rubiknetic.cube_logic`` oracle and ``rubiknetic.cube_solve`` read-only;
adds nothing to either.

* ``cube``   -- uniform random-state sampler, cubie inverse, two-model state records, and the D48 D-3 "recolouring"
               representation (cube physically at home, logically relabelled to a scramble X; success = colour-solved).
* ``stats``  -- exact (Clopper-Pearson) binomial intervals for solve-level k/N and per-op rates.
* ``ledger`` -- C11 SHA-256 ledger of record arrays kept outside git, with a verify command.
* ``recolour`` -- recolouring adapter: an executor record's oracle states mapped to the logical state X * P of a
               registered scramble X; "colour-solved" by cubie, facelet and geometric paths; the required report
               wording (``REPORT_WORDING``).
"""
