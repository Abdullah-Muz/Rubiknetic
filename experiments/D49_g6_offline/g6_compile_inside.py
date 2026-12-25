"""What the compiler's guarded process loads (UNSCORED; PROPOSAL; NOT CONNECTED; G6_COMPILER_GUARD_2026-12-24.md). ``g6_guard.Program(module="g6_compile_inside", ..., disk=True)``.

``prepare`` opens everything that needs a file while files are still there. "compile_plan" gets the planning result and nothing else; what comes out still has to pass ``g6_compile.checked_outside`` in the
caller. The switch ``READING_COMPILE_ENABLED`` holds here too: as long as it is False, nothing is compiled."""
import g6_compile as G


def prepare() -> dict:
    G.prepare_inside()
    return {"loaded": lambda: {"loaded": True}, "compile_plan": G.compile_inside}
