"""G5 groundwork (UNSCORED; D47): camera-based cube-state perception prototype.

Nothing in this package reads simulator state. Inputs are RGB arrays, a camera calibration, the cube's design
geometry and colour priors, and an assumed cube pose (in G5 this would come from robot encoders and the plan).
Legality of a reported state is checked by the independent oracle ``rubiknetic.cube_logic`` through its public API
only (read-only use; that package is G2-frozen and is not modified).

Modules:
  facelets   -- 54-facelet indexing (URFDLB net order), facelets <-> cube_logic GeometricCube, validation.
  camera     -- pinhole camera model and calibration I/O (numpy only).
  cube_model -- 3D sticker geometry in the cube frame and its world placement for an assumed pose.
  colour     -- per-sample colour features, nearest-prototype classification with confidence.
  estimator  -- multi-view estimate: per-facelet colour/confidence/UNKNOWN, then a legality-checked state or UNKNOWN.
"""
