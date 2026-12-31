"""Stands inside the guarded process in the place of ``rubiknetic/cube_logic/scramble.py`` (UNSCORED; review 2d477d62, question 5). ``cube_logic/__init__`` and D28's planner import that
module, but solver and planner never call it. With the real one a program that knew the range of the draws could try them all and find draw and length from a reading."""


def random_scramble(*_a, **_k):
    raise RuntimeError("the generator of scrambles is not here")
