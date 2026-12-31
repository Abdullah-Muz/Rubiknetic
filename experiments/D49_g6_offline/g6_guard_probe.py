"""The smallest program for the guarded process: it answers, and shows that the barriers can be set up here (UNSCORED; used by ``g6_guard.barriers_missing``)."""


def prepare() -> dict:
    return {"finish_reading": lambda views: {"fields": {}, "raw": views}}
