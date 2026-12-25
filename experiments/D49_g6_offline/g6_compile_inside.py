"""What the compiler's guarded process loads (UNSCORED; PROPOSAL; NOT CONNECTED; G6_COMPILER_GUARD_2026-12-24.md). ``g6_guard.Program(module="g6_compile_inside", ..., disk=True)``.

``prepare`` opens everything that needs a file while files are still there. "compile_plan" gets the planning result and nothing else; what comes out still has to pass ``g6_compile.checked_outside`` in the
caller. The switch ``READING_COMPILE_ENABLED`` holds here too: as long as it is False, nothing is compiled."""
import sys

import g6_compile as G


def one_thread() -> None:
    """MuJoCo reads meshes with several threads, and a new thread ends the guarded process. Its own switch ``usethread`` is set to off for every model before it is built.
    FACT (MuJoCo 4.0.1, src/user/user_model.cc): the switch is asked in two places. Meshes and textures: the same function for each of them, one after the other instead of side by side. Length ranges of
    actuators: the same. That the finished models are the same byte for byte was tried outside (results/g6_compiler_files_2026-12-25.json)."""
    mj = sys.modules.get("mujoco")
    if mj is None:                                     # a stand-in for the compiler
        return
    build = mj.MjSpec.compile

    def compile(self, *a, **k):  # noqa: A001
        self.compiler.usethread = 0
        return build(self, *a, **k)
    mj.MjSpec.compile = compile


def no_timer() -> None:
    """MuJoCo's Python part starts a timer that asks the kernel's clock. ``mj_collision`` asks it several times in every call, and without an answer the process ends itself; after "ready" there is no
    answer. So a timer that always says 0 takes its place. Its numbers are only MuJoCo's own statistics (``MjData.timer``). FACT (4.0.1, python/mujoco/callbacks.cc): ``set_mjcb_time(None)`` would bring the
    clock back."""
    mj = sys.modules.get("mujoco")
    if mj is not None:
        mj.set_mjcb_time(lambda: 0.0)


def ask_model() -> dict:
    """One harmless question after the files are closed: collisions of one fixed posture, and the stand's check once more. Positions and distances only. A file or thread that is wanted late shows here,
    not in the first solve. The numbers can be compared with those from outside the guard."""
    c = G._cb().W["C"]
    out, q = {}, c.sol["A"]["q"]
    if hasattr(c, "sc"):
        c.sc.set_cube("full")
        c.sc.set_arm("A", q, "closed")
        c.sc.set_arm("B", c.sol["B"]["q"], "open")
        out["posture_m"] = {k: float(v) for k, v in c.sc.check({"A": "grasp", "B": "free"}).items()}
    if hasattr(c, "carry_stand_clear"):
        out["stand_m"] = [float(x) for x in c.carry_stand_clear([q, q])[:1] if isinstance(x, (int, float))]
    return {"loaded": True, **out}


def prepare() -> dict:
    G._cb()                                            # loads the compiler's program, and MuJoCo with it; no model yet
    one_thread()
    no_timer()
    import rubiknetic.cube_solve.facelets  # noqa: F401  (``read_reading_plan`` wants it when the plan arrives; if its file is missing, that shows here)
    G.prepare_inside()
    return {"loaded": ask_model, "compile_plan": G.compile_inside}
