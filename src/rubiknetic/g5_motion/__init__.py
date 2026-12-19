"""G5 stage S3 groundwork (DRAFT; UNSCORED; D54, 2026-12-19): reading the cube state from cameras during a G4 tour.

Nothing in this package runs MuJoCo, steps physics or renders. It plans where in a compiled G4 tour a camera check is
possible, decides what to do with the estimator's output at those points, and evaluates those decisions offline
through an injectable "render at time t + estimate" executor.

Modules:
  phases      -- the G4 executor's phase sequence for a compiled plan (seq_tour naming), with the cube situation
                 (holder, other arm, contact motion, settle, commanded cube orientation, grippers at the cube).
  visibility  -- pose-based visibility model: which facelets a fixed camera can see at a commanded cube pose, minus
                 the fingertip pads at the cube (geometry only; no rendering).
  schedule    -- check-point scheduler: the still / held / visible phase ends of a tour, each with its expected
                 belief (propagated through the independent oracle ``cube_logic`` via ``perception.hypothesis``).
  monitor     -- runtime monitor: estimator output at a check point vs the expected belief -> CONTINUE / RECHECK /
                 SAFE_STOP, every decision logged; runtime inputs only (never simulator ground truth).
  evaluate    -- offline S3 harness: executor protocol, synthetic and replay executors (fakes), belief-side fault
                 injection, false-alarm / missed-detection rates with exact (Clopper-Pearson) intervals.
  recorded    -- real adapter: D50 tour recording -> render at the check point's pose -> D47 estimate (written,
                 exercised only with injected fakes in this branch; never run on real renders).

Status labels used in the docs: FACT / INFERENCE / ASSUMPTION / PROPOSAL. Everything here is DRAFT.
"""
