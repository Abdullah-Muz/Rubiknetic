"""FAKE render + estimate executor for the D52 tests and smoke runs (no MuJoCo, no render, no estimator call).

It returns observation records in the real format: valid observations are built with the real
``perception.contract.CubeObservation`` (so they pass the contract's own constructor) and serialised with ``.record()``;
deliberately broken ones (``illegal_known``, ``known_without_state``) are written as raw dicts. Its labels come from a
third route (``perception.facelets.from_geometric``), the route the D47 render scripts use as label route c.

Behaviours (``script = {tid: behaviour}``; default ``mix``: deterministic per tid, 3 of 4 identified, 1 of 4
UNKNOWN too_many_unknown; bump trials flagged):
  identify, identify_completed, unknown, unknown_camera_fault, wrong, wrong_facelet, fault:<camera>,
  bump_flag, bump_comp, bump_miss, illegal_known, known_without_state, label_mismatch, liar (KNOWN wrong state AND
  a label equal to it), raise, oserror, memoryerror, no_observation.
"""
from __future__ import annotations

import hashlib

from rubiknetic.cube_logic import GeometricCube, random_scramble
from rubiknetic.cube_logic.notation import Move
from rubiknetic.perception import contract as CT
from rubiknetic.perception import facelets as FL

NAME = "fake_executor_v1"
CENTRES = FL.CENTRE_INDICES


def truth_of(trial: dict, length: int) -> str:
    return "".join(FL.from_geometric(GeometricCube().apply_all(random_scramble(length, int(trial["draw_seed"])))))


def wrong_state_of(trial: dict, length: int) -> str:
    g = GeometricCube().apply_all(random_scramble(length, int(trial["draw_seed"]))).apply(Move("U", 1))
    return "".join(FL.from_geometric(g))


def _cams(names, shift=None, bumped=None):
    out = []
    for n in names:
        s = list(shift) if (shift is not None and n == bumped) else [0.0, 0.0]
        out.append({"camera": n, "accepted": 120, "alignment": {"camera": n, "shift_px": s, "fault": None}})
    return tuple(out)


def _obs(label, reason, facelets, fr, state, names, faults=None, shift=None, bumped=None):
    return CT.CubeObservation(label=label, reason=reason, detail=reason, facelets=facelets, margins=(5.0,) * 54,
                              n_samples=(9,) * 54, facelet_reason=tuple(fr), cameras=_cams(names, shift, bumped),
                              camera_faults=dict(faults or {}), image_sha256=("0" * 64,) * len(names), latency_s=0.01,
                              _state=state).record()


class FakeExecutor:
    name = NAME

    def __init__(self, script: dict | None = None, default: str = "mix"):
        self.script = dict(script or {})
        self.default = default
        self.calls: list[str] = []

    def describe(self) -> dict:
        return {"name": NAME, "artifacts": {}, "fake": True}

    def behaviour(self, trial: dict) -> str:
        b = self.script.get(trial["tid"], self.default)
        if b != "mix":
            return b
        if trial.get("bump"):
            return "bump_flag"
        h = int(hashlib.sha256(trial["tid"].encode()).hexdigest(), 16)
        return "unknown" if h % 4 == 0 else "identify"

    def run_trial(self, trial: dict, config: dict):
        self.calls.append(trial["tid"])
        length = int(config["scramble_len"])
        names = list(config.get("cameras") or ["c0", "c1", "c2", "c3"])
        truth = truth_of(trial, length)
        b = self.behaviour(trial)
        ok = ["ok"] * 54
        label = truth
        bump_label = None
        if trial.get("bump"):
            bump_label = {"camera": trial["bump"]["camera"], "required_shift_px": [3.0, -1.5]}
        if b == "raise":
            raise ValueError("fake harness failure")
        if b == "oserror":
            raise OSError("fake I/O failure")
        if b == "memoryerror":
            raise MemoryError("fake out of memory")
        if b == "no_observation":
            return {"labels": {"truth_facelets": truth}}, {}
        if b == "identify":
            obs = _obs("KNOWN", "all_facelets_read_legal", truth, ok, truth, names)
        elif b == "identify_completed":
            fac = list(truth)
            fr = list(ok)
            for i in (0, 9):
                fac[i], fr[i] = FL.UNKNOWN, "unseen"
            obs = _obs("KNOWN", "completed_by_legality", "".join(fac), fr, truth, names)
        elif b in ("unknown", "unknown_camera_fault"):
            fac, fr = list(truth), list(ok)
            for i in range(54):
                if i % 4 == 1 and i not in CENTRES:
                    fac[i], fr[i] = FL.UNKNOWN, "unseen"
            faults = {names[0]: "alignment_alias"} if b == "unknown_camera_fault" else None
            obs = _obs("UNKNOWN", "camera_fault" if faults else "too_many_unknown", "".join(fac), fr, None, names, faults)
        elif b == "wrong":
            w = wrong_state_of(trial, length)
            obs = _obs("KNOWN", "all_facelets_read_legal", w, ok, w, names)
        elif b == "liar":
            w = wrong_state_of(trial, length)
            obs = _obs("KNOWN", "all_facelets_read_legal", w, ok, w, names)
            label = w
        elif b == "wrong_facelet":
            fac, fr = list(truth), list(ok)
            j = next(i for i in range(54) if i not in CENTRES)
            fac[j] = next(c for c in "URFDLB" if c != truth[j])
            for i in range(54):
                if i % 3 == 2 and i not in CENTRES and i != j:
                    fac[i], fr[i] = FL.UNKNOWN, "unseen"
            obs = _obs("UNKNOWN", "illegal_reading", "".join(fac), fr, None, names)
        elif b.startswith("fault:"):
            obs = _obs("KNOWN", "all_facelets_read_legal", truth, ok, truth, names, {b.split(":", 1)[1]: "poor_alignment"})
        elif b in ("bump_flag", "bump_comp", "bump_miss"):
            cam = trial["bump"]["camera"]
            if b == "bump_flag":
                fac, fr = list(truth), list(ok)
                obs = _obs("KNOWN", "all_facelets_read_legal", truth, ok, truth, names, {cam: "alignment_alias"})
            else:
                shift = [3.5, -1.0] if b == "bump_comp" else [8.0, 4.0]
                obs = _obs("KNOWN", "all_facelets_read_legal", truth, ok, truth, names, None, shift, cam)
        elif b == "illegal_known":
            fac = list(truth)
            e1, e2 = 1, 3                              # two edge facelets of U swapped: illegal (or a wrong count)
            fac[e1], fac[e2] = fac[e2], fac[e1]
            if fac == list(truth):
                fac[e1] = "U" if truth[e1] != "U" else "R"
            s = "".join(fac)
            obs = {"label": "KNOWN", "reason": "all_facelets_read_legal", "detail": "", "state": s, "facelets": s,
                   "facelet_reason": ok, "cameras": list(_cams(names)), "camera_faults": {}, "image_sha256": [],
                   "latency_s": 0.0, "problems": []}
        elif b == "known_without_state":
            obs = {"label": "KNOWN", "reason": "all_facelets_read_legal", "detail": "", "state": None,
                   "facelets": truth, "facelet_reason": ok, "cameras": list(_cams(names)), "camera_faults": {},
                   "image_sha256": [], "latency_s": 0.0, "problems": []}
        elif b == "label_mismatch":
            obs = _obs("KNOWN", "all_facelets_read_legal", truth, ok, truth, names)
            label = wrong_state_of(trial, length)
        else:
            raise KeyError(f"unknown fake behaviour {b!r}")
        body = {"observation": obs, "labels": {"truth_facelets": label, "routes_agree": True, "note": "FAKE"},
                "bump_label": bump_label, "harness": {"renders": 0, "fake": True, "behaviour": b}}
        return body, {"images": f"fake-images-{trial['tid']}".encode()}
