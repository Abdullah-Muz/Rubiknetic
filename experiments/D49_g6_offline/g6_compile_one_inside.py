"""What the guarded process loads for ``g6_compile_one.py`` (UNSCORED; PROPOSAL; G6_COMPILE_ONE_PLAN_2026-12-26.md): the compiler of ``g6_compile_inside.py``, unchanged, with the switch for plans from a reading
turned on **in this one process only**. In the file ``g6_compile.py`` it stays off."""
import g6_compile as G
import g6_compile_inside as I


def prepare() -> dict:
    G.READING_COMPILE_ENABLED = True
    return I.prepare()
