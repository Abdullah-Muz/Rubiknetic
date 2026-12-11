"""Solver and facelet layer built on ``rubiknetic.cube_logic`` (G5/G6 groundwork, 2026-12-10; UNSCORED).

Kept outside ``cube_logic`` because ``src/rubiknetic/cube_logic`` is a frozen path of the G2 scored run
(``experiments/E8_scored_g2/run.py``): new files there would change a frozen directory after its freeze.
Modules: ``solver`` (bounded two-phase solver), ``facelets`` (54 facelets <-> CubieCube, legality reasons).
"""
