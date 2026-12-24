"""D63, W-14: G4's compiler with another start and with a demanded end, as an openly named class of its own (PROPOSAL; UNSCORED; never run with MuJoCo; 2026-12-24). ``compile.py`` is not changed.

``with_ends(module)`` makes ``CompilerEnds`` from the module ``compile.py`` that the caller has loaded. The search (``_dfs``), the geometry and the check of the joints are G4's, called through
the class. Only the dozen lines of ``compile`` (583-594) are said again in ``compile_between``, because they fix the start; a test compares both on the same steps. The compiler's own start posture
``sol["A"]["q"]`` must stay as it is: ``transit`` offers it as a way whenever arm A comes back into the start grasp (298-305), and that is what makes a demanded end possible.
  q_start   arm A's joints where the plan begins. G4: always the start posture (compile.py line 582). Needed after the second view, where arm A stands in another grasp
  q_end     the last operation must leave arm A at these joints (within CONTINUITY_TOL, 0.2 rad, without a whole turn). An arm posture that ends elsewhere is a dead end, and the search
            goes on with the next one, as for any other step. Needed for the hidden first part of a G5 tour: the second plan begins at the start posture
"""
from __future__ import annotations

import numpy as np


def with_ends(module):
    class CompilerEnds(module.Compiler):
        _q_end = None

        def compile_between(self, steps, q_start=None, q_end=None) -> dict:
            qA = np.array(self.sol["A"]["q"] if q_start is None else q_start, float)
            self._q_end = None if q_end is None else np.array(q_end, float)
            self._memo, self._deep, self._nodes = set(), None, 0
            try:
                out = self._dfs(steps, 0, qA, {"kind": "fk", "q": qA.tolist()}, [])
            finally:
                self._q_end = None
            if out is None:
                _, ops, fail = self._deep
                out = {"ops": ops, "fail": fail}
            elif out["fail"] is None:
                wrong = module.continuity_fail(module.continuity_violations(out["ops"], qA))
                if wrong is not None:
                    out["fail"] = wrong
            out["search"] = {"expansions": self._nodes, "dead_ends": len(self._memo)}
            out["carry_stand_gate_mm"] = self.stand_gate_mm
            out["ends"] = {"q_start": None if q_start is None else [float(x) for x in q_start], "q_end": None if q_end is None else [float(x) for x in q_end]}
            return out

        def _dfs(self, steps, i, qA, nomA, ops):
            if i == len(steps) and self._q_end is not None:
                off = float(np.max(np.abs(np.asarray(qA, float) - self._q_end)))
                if off > module.CONTINUITY_TOL:
                    return self._dead(i, ops, {"step": i, "kind": "end", "why": f"arm A ends {off:.3f} rad away from the demanded posture"}, ("end", i, tuple(np.round(qA, 1))))
            return super()._dfs(steps, i, qA, nomA, ops)
    return CompilerEnds
