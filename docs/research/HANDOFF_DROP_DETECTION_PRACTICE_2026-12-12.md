# Handoff drop detection, grasp monitoring and re-piloting: literature and industry practice

Date: 2026-12-12. Type: research findings (external practice review). Status: **research only. This report does not change the controller, thresholds, gates or the decision log.** Every item under "Implications" is a **PROPOSAL** that needs user approval.

Labels: **FACT** = stated by a cited source, or by repository code I read. **COMPUTED** = arithmetic done for this report under stated assumptions. **INFERENCE** = my reasoning from facts. **PROPOSAL** = a suggested action. Nothing in this report is a VALIDATED_RESULT.

Verification levels in the source tables:
- **full text (sections read)**: I read the cited passages myself.
- **official doc read**: I read the vendor or project documentation page or the source code.
- **abstract-only**: I read the abstract or publisher summary only.
- **metadata-only**: Crossref confirmed the bibliographic record; content is cited from secondary sources or general knowledge, and says so.
- **search-excerpt**: I saw the content only as a search-engine excerpt, because the primary page was unreachable.
- **UNVERIFIED**: I could not confirm it.

All web access was on 2026-12-12. Crossref (api.crossref.org) confirmed the DOIs. I did not read any paywalled full text.

---

## Executive summary

1. **FACT.** The handover literature treats release timing as the main failure mode in both directions. Ortenzi et al. 2021 (T-RO review): "an early release can cause the object to fall; and a late release can cause higher interaction forces". Few systems detect drops explicitly. Most robot givers "completely release the object whenever a pull by the receiver is detected".
2. **FACT.** Robot-robot handover with force/tactile sensing (Costanzo et al. 2021) uses event conditions that combine several signals: load sharing, then a pull, then grip force reaching zero, with a slip observer. It uses low-pass filtering (0.33 s) and a noise floor (mean force error 0.2 N, so a 0.5 N lower bound). It does not use a single window-mean threshold.
3. **FACT.** Industrial grippers infer "object present / lost" from **finger position against the commanded target**, not from wrist force. Robotiq: "fingers reached requested position" means no object, or the object was lost or dropped. OnRobot RG2 exposes `grip_detected`, `lost_grip` and `measure_width`. Robotiq states that detection can miss real grasps.
4. **FACT.** Collision and contact detection practice (Haddadin, De Luca and Albu-Schäffer 2017) sets the threshold as the maximum observed collision-free residual plus a margin. That "robustly limits false positives" and accepts false negatives on light contacts. Industry also uses a "torque tube", a per-trajectory recorded reference envelope. ABB and FANUC report that wrong payload data is the main cause of false collision trips.
5. **FACT (MuJoCo docs).** `sensor/force` reports **all** interaction forces between the child body and its parent, in the site frame, pointing from child to parent. That includes gravity, inertial loads and every contact on the subtree, not only the pad-cube contact. `sensor/touch` is a non-negative sum of normal forces. The `noise` attribute "does not affect the simulation". Soft constraints allow slow slip in sticking friction.
6. **INFERENCE.** A7d's stops at −0.65 and −0.62 N are not what a drop looks like. A dropped cube gives about 0 N on B's wrist, not about −(cube weight 0.88 N). The repository's F/T noise is σ = 0.1 N per sample, so the 30-sample window mean has σ ≈ 0.018 N. Noise therefore cannot explain these values. A one-sided threshold merges "no load" with "load reversed or carried elsewhere", which are different event classes. The 0.06 N case is consistent with either a drop or a load still shared with A.
7. **COMPUTED.** 0/142 gives a one-sided 95 % upper bound of 2.1 % on the failure rate. 4/34 gives a two-sided 95 % Clopper–Pearson interval of [3.3 %, 27.4 %]. Treated as independent, the two differ (Fisher exact p ≈ 0.0012). **INFERENCE:** this fits a detector tuned on the development distribution and meeting a shifted, harder task distribution. The A7d threshold was set from 87 clean samples and only 3 injected-fault samples.
8. **FACT (methods literature).** A pilot is for feasibility, not hypothesis testing (Leon et al. 2011). Pilot reports should state the pre-specified progression criteria and any amendments (CONSORT pilot extension 2016). Tuning on test data inflates performance (Cawley and Talbot 2010; Kapoor and Narayanan 2023; Dwork et al. 2015). Showing a low failure rate needs many zero-failure trials (rule of three, n ≈ 3/p).
9. **PROPOSALS (Implications section).**
   - (P1) Confirm a suspected drop with several independent robot signals before the safe-stop: B's aperture against its band, persistence over two windows, and A's own release signals.
   - (P2) Classify the wrist-load result three ways (carried / none / reversed) instead of one threshold.
   - (P3) Monitor the grasp continuously during the carry: aperture band, a gravity-consistent payload check in low-acceleration segments, and an unexpected-contact check.
   - (P4) Re-pilot under a written protocol: failed-pilot seeds move to development, thresholds are calibrated on a separate calibration set, the next pilot uses fresh pre-committed seeds, the number of iterations is capped and every pilot is reported.

---

## A. Academic handover / bimanual systems: success and drop detection

### Findings

- **FACT (Ortenzi et al. 2021, full text, sections IV-A, IV-B, VII).**
  - During the physical exchange, force sensors are the main modality. The giver "can couple vision and force feedback to understand to which extent the receiver has grasped the object".
  - Grip force tracks load force linearly, "except when either actor is supporting very little of the object load". The giver is responsible for object safety; the receiver controls timing.
  - Under error handling: the receiver may make unwanted contact, "and the giver should not release the object". Probabilistic tactile models and machine learning have been used to tell pulls, pushes, inadvertent collisions and holds apart.
  - Object fall is detected via object acceleration from an optical sensor at the gripper (their ref. [181], Parastegari et al., ICRA 2016).
  - Under metrics: success rate "is the most popular task performance metric … by itself, it does not explain why and how the errors have occurred". Differing protocols make success rates hard to compare.
- **FACT (Costanzo, De Maria and Natale 2021, robot-robot and human-robot, full text read through a summarizer; equations not visible).**
  - The giver first estimates object weight from fingertip force along z. It enters a "Sharing" state when the measured load drops by a scale factor, and releases only in Sharing and after a pull: "the giver releases the object only if the receiver shares a sufficient amount of weight and he/she pulls the object".
  - Release ramps grip force down at 0.3 N/s and checks whether grip force reached zero while a LuGre-type slip observer runs. The observer's friction coefficient is set slightly low, so "virtual slip" appears before real slip. If it does, the giver aborts the release and signals the receiver, which moves 2.5 cm and regrasps.
  - The receiver detects completion from a slip-velocity peak plus a torque increase.
  - Sensor noise: mean force error 0.2 N, so the controller's lower force bound is 0.5 N. Low-pass time constant 0.33 s. Fingertip sensors at 500 Hz, gripper commands at 50 Hz.
  - No success rates or trial counts were found in the text I read (single demonstrations).
- **FACT (Parastegari et al. 2018, abstract).** A human study found that givers detect a falling object mainly by vision, not touch. The robot system uses a motion sensor on the gripper plus a force sensor at the gripper base, and regrasps a falling object (Baxter). Fall detection uses **motion of the object**, not only load.
- **FACT (Chan et al. 2013, metadata; content via Ortenzi review).** A giver controller sets grip force as a function of measured load force, imitating human handovers. Release timing follows load transfer.
- **FACT (Romeo and Zollo 2020, abstract).** This slip-detection survey states that slip detection and correction methods "multiplied over the last decade" across many sensor types, but "no impact on the industrial market has been achieved".
- **FACT (Rodriguez et al. 2011, abstract via search).** A grasp attempt is classified as likely success or failure *during* execution from proprioceptive traces (motor and finger encoders). The abort/retry threshold is chosen to minimise expected completion time, modelled as a Markov chain. *Relevance:* it frames the detector threshold as an explicit cost trade-off between a false abort and a missed failure, not as a fixed physical constant.
- **FACT (Calandra et al. 2018, abstract).** Grasp outcome prediction is learned from visuo-tactile data (GelSight) over about 6,450 trials. *Relevance:* learned success classifiers need large labelled sets; Rubiknetic's tens of handoffs are far from that.
- **FACT (Li, Shao and Hsu 2026, arXiv abstract).** For robot-to-human release, an active-sensing method (small probing motions, then check the multi-directional force response) reaches 97.5 % success with 12 participants and 30 objects, "more than 30 percentage points" above two common baselines. The abstract does not name the baselines; a search excerpt described them as force-threshold and weight-threshold rules (search-excerpt only).
- **FACT (Mohandes et al. 2022, arXiv abstract).** Release is fused from a joint-torque network (pull / hold / bump) and a vision network (fingers closed on the object). The abstract reports 98 % accuracy in preliminary experiments but no trial count.
- **INFERENCE.** I found no published bimanual or robot-robot handover benchmark that reports false-positive and false-negative rates for drop detection specifically. Reported numbers are task success rates. Rubiknetic's measured detector confusion matrix against simulator ground truth (see D) would be more detailed than the norm.

### Sources A

| Title | Authors | Year | Venue | URL / DOI | Accessed | What it establishes | Level |
|---|---|---|---|---|---|---|---|
| Object Handovers: A Review for Robotics | V. Ortenzi, A. Cosgun, T. Pardi, W. P. Chan, E. Croft, D. Kulić | 2021 | IEEE T-RO 37(6):1855–1873 | doi:10.1109/TRO.2021.3075365 (arXiv:2007.12952) | 2026-12-12 | Release timing trade-off; force sensing in exchange; few papers handle falls; success-rate metric limits | full text (sections read, arXiv version) |
| Handover Control for Human-Robot and Robot-Robot Collaboration | M. Costanzo, G. De Maria, C. Natale | 2021 | Frontiers in Robotics and AI 8 | doi:10.3389/frobt.2021.672995 | 2026-12-12 | Event-driven release: load sharing + pull + grip-force-zero + slip observer; noise floor and filtering values | full text (via summarizer; equations not visible) |
| Failure Recovery in Robot–Human Object Handover | S. Parastegari, E. Noohi, B. Abbasi, M. Žefran | 2018 | IEEE T-RO 34(3):660–673 | doi:10.1109/TRO.2018.2819198 | 2026-12-12 | Fall detection from gripper motion sensor + base force sensor; regrasp | abstract-only |
| A human-inspired object handover controller | W. P. Chan, C. A. C. Parker, H. F. M. Van der Loos, E. A. Croft | 2013 | IJRR 32:971–983 | doi:10.1177/0278364913488806 | 2026-12-12 | Grip force as a function of load force (via Ortenzi review) | metadata-only |
| Methods and Sensors for Slip Detection in Robotics: A Survey | R. A. Romeo, L. Zollo | 2020 | IEEE Access 8:73027–73050 | doi:10.1109/ACCESS.2020.2987849 | 2026-12-12 | Breadth of slip methods; no industrial uptake | abstract-only |
| Human-Inspired Robotic Grasp Control With Tactile Sensing | J. M. Romano, K. Hsiao, G. Niemeyer, S. Chitta, K. J. Kuchenbecker | 2011 | IEEE T-RO 27(6):1067–1079 | doi:10.1109/TRO.2011.2162271 | 2026-12-12 | Record exists; **content not read (pages returned 403 / certificate error)** | metadata-only (content UNVERIFIED) |
| Abort and retry in grasping | A. Rodriguez, M. T. Mason, S. S. Srinivasa, M. Bernstein, A. Zirbel | 2011 | IROS 2011, pp. 1804–1810 | doi:10.1109/IROS.2011.6095100 | 2026-12-12 | Early grasp-failure classification from proprioception; threshold chosen by expected-time cost | abstract-only (via search; PDF 404) |
| More Than a Feeling: Learning to Grasp and Regrasp Using Vision and Touch | R. Calandra, A. Owens, D. Jayaraman, J. Lin, W. Yuan, J. Malik, E. Adelson, S. Levine | 2018 | IEEE RA-L 3(4):3300–3307 | doi:10.1109/LRA.2018.2852779 | 2026-12-12 | Learned grasp-outcome prediction needs about 6,450 trials | abstract-only |
| Active Contact Sensing for Robust Robot-to-Human Object Handover | L. Li, L. Shao, D. Hsu | 2026 | arXiv:2605.04610 (preprint) | https://arxiv.org/abs/2605.04610 | 2026-12-12 | Active probing beats passive threshold baselines by >30 pp (97.5 %) | abstract-only (baseline definitions UNVERIFIED) |
| Robot to Human Object Handover using Vision and Joint Torque Sensor Modalities | M. Mohandes, B. Moradi, K. Gupta, M. Mehrandezh | 2022 | arXiv:2210.15085 (preprint) | https://arxiv.org/abs/2210.15085 | 2026-12-12 | Multi-signal fusion (torque intent + vision) for release | abstract-only |
| Dual arm manipulation — A survey | C. Smith, Y. Karayiannidis, L. Nalpantidis, X. Gratal, P. Qi, D. V. Dimarogonas, D. Kragic | 2012 | Robotics and Autonomous Systems 60:1340–1353 | doi:10.1016/j.robot.2012.07.005 | 2026-12-12 | Record exists; **not read** | metadata-only |

---

## B. Industry practice: grasp verification and drop detection

### Findings

- **FACT (Robotiq knowledge-base article, read).** Robotiq grippers have no tactile sensors. They "rely on position and force feedback to infer whether an object is present", based on whether the gripper "can reach the requested finger position within the configured speed and force settings". "Detection will not occur if the gripper is able to complete its motion — even if it briefly contacts an object." The article advises against "ambiguous mid-course commands that match the object's position".
- **FACT (Robotiq 2F-85/2F-140 manual, search-excerpt only; official HTML manual host unreachable).**
  - The `gOBJ` status values: 0x00 means fingers moving, no object detected. 0x01 and 0x02 mean the fingers stopped on contact (opening or closing respectively in the manual excerpt). 0x03 means "Fingers are at requested position. No object detected or object has been lost / dropped". `gOBJ` is valid only when `gGTO` = 1.
  - The manual reportedly cautions that detection may miss a real grasp of a thin object.
  - **Discrepancy:** the Robotiq blog assigns "detected while closing" to 0x01 and "while opening" to 0x02, the reverse of the manual excerpt. *Relevance:* even vendors' own descriptions of the "lost" signal differ; implement from the specification you control.
- **FACT (OnRobot RG2 user manual, feedback-variables table, read on manualslib).** `grip_detected` is "True if gripper has detected a work piece". `lost_grip` is "True if gripper has dropped a work piece". `measure_width` is "Width between the fingers of the gripper" in mm. The table does not give the computation rule. UR community forum users report that `grip_detected` became unreliable with small vibrations after a firmware update (forum, unverified).
- **FACT (Robotiq "Weight-Based Box Validation" article, read).**
  - Payload verification with the UR built-in force sensor zeroes the sensor "while the tool is not in contact with a box" and waits for `is_steady` before measuring. Removing the settling wait "may reduce measurement precision".
  - The sensor has "good repeatability" but limited accuracy.
  - Limits come from a 25-cycle reference run plus "slightly larger values to account for potential variations".
  - *Relevance:* industrial F/T payload checks are **static** and taken after settling, with limits from a reference run. They are not taken during transient release dynamics.
- **FACT (ABB Collision Detection product leaflet PR10044EN_R2, May 2010, read).**
  - Abnormal axis torques cause the robot to "stop quickly and thereafter back off to relieve forces". "Tuning is normally not required." The function "works together with the Load Identification functions".
  - Two system outputs reflect activation and trigger status.
  - The leaflet's claim "the reliability is 100 %" is vendor marketing, not evidence.
- **FACT (ABB IRC5 application manual §1.3.4 "How to avoid false triggering", via manualslib).** The supervision "is designed to be very sensitive, it may trigger if the load data is incorrect" or under large process forces. Remedies: correct the load data with Load Identification, raise the supervision level "in steps of 30 percent", raise it or switch it off temporarily with `MotionSup`, and as a last resort disable it.
- **UNVERIFIED (FANUC).** The FANUC America Collision Guard page returned HTTP 503. Third-party blogs (not cited as evidence) say that wrong payload data is the most common cause of false collision alarms and that sensitivity is tuned in steps. Treat this as unverified.
- **UNVERIFIED (SCHUNK).** A search excerpt mentioned a "workpiece lost" status bit and a `wp_lost_dst` parameter (default 2 mm in a later release) in a SCHUNK operating manual. I could not confirm which gripper it covers.
- **FACT (ISO 10218-1:2025 catalogue page, via search summary).** Edition 3 was published in February 2025. It replaces the 2011 edition and adds clearer functional-safety requirements. Clause text is paywalled and was not read.
- **INFERENCE.** Industrial "lost part" detection is almost always a **kinematic** test: the fingers travel past where the object would stop them, or vacuum is lost. Wrist F/T is used for static, settled weighing with empirically set bands. Threshold false trips are fixed first by correcting the model (load data) and only then by desensitising. Detection is followed by a defined reaction (stop and back off) and an operator-visible status.

### Sources B

| Title | Authors / owner | Year | Venue | URL / DOI | Accessed | What it establishes | Level |
|---|---|---|---|---|---|---|---|
| How object detection works on Robotiq grippers | Robotiq | n.d. | Robotiq knowledge base | https://blog.robotiq.com/knowledge/how-object-detection-works-on-robotiq-grippers | 2026-12-12 | Detection from position + force feedback; misses if travel completes | official doc read |
| 2F-85 & 2F-140 Instruction Manual, §4 Control (gOBJ) | Robotiq | 2019 | Robotiq manual (HTML) | https://assets.robotiq.com/website-assets/support_documents/document/online/2F-85_2F-140_Instruction_Manual_Gen_HTML_20190524.zip/2F-85_2F-140_Instruction_Manual_Gen_HTML/Content/4.%20Control.htm | 2026-12-12 | 0x03 = at requested position: no object or lost/dropped | search-excerpt (host DNS failure) |
| RG2 User Manual, feedback variables | OnRobot | n.d. | manual (third-party host) | https://www.manualslib.com/manual/2790760/Onrobot-Rg2.html?page=23 | 2026-12-12 | `grip_detected`, `lost_grip`, `measure_width` definitions | official doc read (mirror) |
| Weight-Based Box Validation for Palletizing | Robotiq | n.d. | Robotiq knowledge base | https://blog.robotiq.com/knowledge/weight-based-box-validation-for-palletizing | 2026-12-12 | Static F/T weighing; zero off-contact; wait steady; limits from reference cycles plus buffer | official doc read |
| Collision Detection, RobotWare option (PR10044EN_R2) | ABB Robotics | 2010 | product leaflet | https://library.e.abb.com/public/d4708d0240be2966c125772f00528ca9/Collision%20det%20PR10044EN_R2.pdf | 2026-12-12 | Model-based torque supervision; stop + back off; relies on load identification | official doc read |
| IRC5 Application manual, §1.3.4 How to avoid false triggering | ABB Robotics | n.d. | manual (mirror) | https://www.manualslib.com/manual/2159553/Abb-Irc5.html?page=23 | 2026-12-12 | False trips from wrong load data; raise level in 30 % steps; temporary `MotionSup` | official doc read (mirror) |
| ISO 10218-1:2025 Robotics — Safety requirements — Part 1 | ISO | 2025 | ISO standard | https://www.iso.org/standard/73933.html | 2026-12-12 | Current edition exists; content not read | search-excerpt |
| FANUC Collision Guard | FANUC America | n.d. | product page | https://www.fanucamerica.com/products/software/collision-guard | 2026-12-12 | Page returned 503 | UNVERIFIED |

---

## C. Detecting object loss and unexpected contact during transport

### Findings

- **FACT (Haddadin, De Luca and Albu-Schäffer 2017, post-print full text, sections I, IV-A, Table).**
  - The collision pipeline runs pre-collision, detection, isolation, identification, classification, reaction, then post-collision. "A major practical problem is the selection of a threshold on the monitoring signals, so as to avoid false positives and achieve high sensitivity at the same time."
  - The recommended threshold is ε = max|r(t)| over collision-free motions of length T plus a safety margin. "This thresholding scheme robustly limits false positives. At the same time it may produce false negatives for light contacts and possibly delayed positives for softer contacts", and adaptive or time-variant thresholds can fix that.
  - The generalised momentum observer gives a first-order filtered estimate of external joint torque without joint acceleration. Higher observer gain is faster; noise and model error set the practical limit (25–75 s⁻¹ on their robot against ≥500 s⁻¹ ideal).
  - Industrial schemes: absolute torque, torque change, and the "torque tube". The torque tube records motor torques along a given trajectory to build "a time-dependent reference profile … together with a robustness margin", used as a dynamic threshold the next time that trajectory runs.
  - Classification separates "accidental" from "intentional" contacts and "permanent, transient, or repetitive" ones. In the post-collision phase the robot decides whether to resume or abandon the task.
- **FACT (De Luca et al. 2006, metadata).** This is the original DLR-III collision detection and reaction paper based on the momentum observer. Not read.
- **FACT (Kubus, Kröger and Wahl 2008, metadata).** Online (in-motion) estimation of payload inertial parameters from wrist F/T via recursive total least squares. Not read; cited as evidence that dynamic payload checks during motion are an established topic needing excitation and inertia compensation.
- **FACT (Isermann 1997, metadata; content per secondary description).** Classical fault detection and diagnosis: residual generation, then thresholding/evaluation, then diagnosis, including detection in transient states. Not read.
- **FACT (Page 1954 CUSUM; Wald 1945 SPRT, metadata).** These are the standard sequential change-detection and sequential testing procedures. They make false-alarm rate against detection delay an explicit design parameter. Cited for the concepts; not re-read.
- **INFERENCE for transport monitoring.**
  - During a carry, the grasp should be monitored by signals that are **valid during motion**: finger aperture against the grasp band (kinematic, unaffected by acceleration) and arm-level contact residuals.
  - Wrist F/T payload checks during motion need the gripper-plus-object inertial term compensated, or should run only in low-acceleration segments, which is the industrial "wait steady" practice.
  - Unexpected arm-arm contact is a *collision event*. Practice is to classify it and then check task state (here: is the cube still held?) before continuing. The pilot's loss went unnoticed until a later handoff, which shows that this post-collision state check is missing.

### Sources C

| Title | Authors | Year | Venue | URL / DOI | Accessed | What it establishes | Level |
|---|---|---|---|---|---|---|---|
| Robot Collisions: A Survey on Detection, Isolation, and Identification | S. Haddadin, A. De Luca, A. Albu-Schäffer | 2017 | IEEE T-RO 33(6):1292–1312 | doi:10.1109/TRO.2017.2723903 (post-print https://iris.uniroma1.it/bitstream/11573/1071580/5/Haddadin_Postprint_Robot-Collisions_2017.pdf) | 2026-12-12 | Threshold = max collision-free residual + margin; FP/FN trade-off; torque tube; collision pipeline incl. classification and post-collision | full text (sections read) |
| Collision Detection and Safe Reaction with the DLR-III Lightweight Manipulator Arm | A. De Luca, A. Albu-Schäffer, S. Haddadin, G. Hirzinger | 2006 | IROS 2006, pp. 1623–1630 | doi:10.1109/IROS.2006.282053 | 2026-12-12 | Momentum-observer collision detection (origin) | metadata-only |
| On-line estimation of inertial parameters using a recursive total least-squares approach | D. Kubus, T. Kröger, F. M. Wahl | 2008 | IROS 2008, pp. 3845–3852 | doi:10.1109/IROS.2008.4650672 | 2026-12-12 | In-motion payload estimation is a topic of its own | metadata-only |
| Supervision, fault-detection and fault-diagnosis methods — An introduction | R. Isermann | 1997 | Control Engineering Practice 5(5):639–652 | doi:10.1016/S0967-0661(97)00046-4 | 2026-12-12 | Residual → threshold → diagnosis framework | metadata-only |
| Continuous Inspection Schemes | E. S. Page | 1954 | Biometrika 41:100–115 | doi:10.1093/biomet/41.1-2.100 | 2026-12-12 | CUSUM change detection | metadata-only |
| Sequential Tests of Statistical Hypotheses | A. Wald | 1945 | Ann. Math. Stat. 16:117–186 | doi:10.1214/aoms/1177731118 | 2026-12-12 | SPRT | metadata-only |

---

## D. Simulation-specific pitfalls (MuJoCo) and validation against ground truth

### Findings

- **FACT (MuJoCo XML reference, `sensor/force`, read from `doc/XMLreference.rst` at commit 20a2a58, 2026-12-10).**
  - "The sensor outputs three numbers, which are the interaction force between a child and a parent body, expressed in the site frame … the force points from the child towards the parent. The computation here takes into account all forces acting on the system, including contacts as well as external perturbations." It triggers `mj_rnePostConstraint`.
  - "The physical sensor being modeled could of course be attached to the parent body, in which case the sensor data would have the opposite sign."
  - **Consequence (INFERENCE):** a wrist F/T in MuJoCo measures the net load transmitted through the wrist: gravity and inertia of everything distal, plus **every** contact on the distal subtree (cube-pad, but also pad or finger contacts with arm A, and so on). A tare taken at one instant removes the static term only. Arm acceleration during the decision window, and any contact other than the cube's weight, enter the reading directly.
- **FACT (`sensor/touch`).** It is a site-volume-gated sum of normal contact forces. "The output of this sensor is a non-negative scalar." It includes contacts whose normal ray intersects the zone, because soft contacts can leave the zone "from the back … and cause an erroneous force reading".
- **FACT (`sensor/contact`).** It reports matched contacts from `mjData.contact`/`efc_force` in fixed-size slots. The default "unsorted" reduction "is potentially non-deterministic".
- **FACT (sensor `noise` attribute).** "This attribute does not affect the simulation; it serves as a convenient location for storing standard deviation information for later use." (Repository FACT: `experiments/D26_handoff_pilot/signals.py` adds its own Gaussian noise, `FT_NOISE_N = 0.1` N per axis at `FT_RATE = 200` Hz, rotates force to the world frame with B's own kinematics, and tares at H0.)
- **FACT (MuJoCo computation chapter).** MuJoCo's convex soft-contact model allows complementarity violation by design. Under "NoSlip": "the soft-constraint formulation allows slow slip in sticking friction dimensions", which `noslip_iterations` post-processing suppresses. **INFERENCE:** a grasp held only by friction during a long carry can creep in simulation. Object loss during carry should be checked for physical credibility (slip history) before it is treated as a controller defect.
- **FACT (robosuite source, `manipulation_env.py::_check_grasp`, `lift.py::_check_success`, commit 5ce6643).** A standard MuJoCo benchmark defines "grasp" as at least one contact between each finger-pad geom group and the object. Success is the object height above the table plus 0.04 m. These are **privileged simulator labels**, used for reward and evaluation, not robot-observable signals.
- **FACT (Acosta, Yang and Posa 2022, abstract).** Fitting contact parameters to real data, Drake, MuJoCo and Bullet "capture inelastic impacts well while failing to capture elastic impacts". Simulator contact outputs need validation against independent data.
- **FACT (Erez, Tassa and Todorov 2015, metadata).** Comparison of Bullet, Havok, MuJoCo, ODE and PhysX for model-based robotics. Not read.
- **INFERENCE (validation practice).** Simulation lets a robot-signal detector be validated against privileged ground truth on every trial: cube-pad contacts per pad and per arm, cube pose relative to each gripper, cube height. Detector quality can then be reported as a confusion matrix (TP/FP/FN/TN) with intervals, separately for each event class. Ground truth stays audit-only, never a control input, consistent with CLAUDE.md's privileged-state isolation. The repository already logs "missed_detections" for the turn oracle; the same pattern applies to A7d.

### Sources D

| Title | Authors / owner | Year | Venue | URL / DOI | Accessed | What it establishes | Level |
|---|---|---|---|---|---|---|---|
| MuJoCo XML Reference (sensor/touch, force, torque, contact; sensor noise) | Google DeepMind MuJoCo team | 2026 (main, commit 20a2a58) | docs | https://raw.githubusercontent.com/google-deepmind/mujoco/main/doc/XMLreference.rst ; https://mujoco.readthedocs.io/en/stable/XMLreference.html | 2026-12-12 | Force sensor = all forces child→parent in site frame; touch non-negative; noise not applied; contact sensor reduction nondeterminism | official doc read (main branch; project pins mujoco==4.0.1, so check against that version) |
| MuJoCo Computation chapter (soft contacts, NoSlip) | Google DeepMind MuJoCo team | 2026 (main) | docs | https://raw.githubusercontent.com/google-deepmind/mujoco/main/doc/computation/index.rst | 2026-12-12 | Soft constraints permit slow slip; noslip post-processing | official doc read |
| MuJoCo Modeling chapter (CSensor noise) | Google DeepMind MuJoCo team | 2026 (main) | docs | https://raw.githubusercontent.com/google-deepmind/mujoco/main/doc/modeling.rst | 2026-12-12 | `noise` "does not affect the simulation" | official doc read |
| robosuite `manipulation_env.py`, `lift.py` | ARISE Initiative | 2026 (master 5ce6643) | source code | https://github.com/ARISE-Initiative/robosuite | 2026-12-12 | Grasp = contact on both pad groups; success = height threshold (privileged labels) | source read |
| Validating Robotics Simulators on Real-World Impacts | B. Acosta, W. Yang, M. Posa | 2022 | IEEE RA-L 7(3):6471–6478 | doi:10.1109/LRA.2022.3174367 | 2026-12-12 | Simulators match inelastic impacts and fail elastic ones; contact outputs need external validation | abstract-only |
| Simulation tools for model-based robotics: Comparison of Bullet, Havok, MuJoCo, ODE and PhysX | T. Erez, Y. Tassa, E. Todorov | 2015 | ICRA 2015, pp. 4397–4404 | doi:10.1109/ICRA.2015.7139807 | 2026-12-12 | Record exists; not read | metadata-only |

---

## E. Experimental method: failed pilots, held-out evaluation, sample sizes

### Findings

- **FACT (Leon, Davis and Kraemer 2011, abstract).**
  - "A pilot study is not a hypothesis testing study." Pilots evaluate feasibility.
  - "A pilot study does not provide a meaningful effect size estimate for planning subsequent studies due to the imprecision inherent in data from small samples."
  - "Pilot results can inform feasibility and identify modifications needed in the design of a larger, ensuing hypothesis testing study."
- **FACT (Eldridge et al. 2016, CONSORT pilot extension; checklist item text seen as search excerpt).** Reports should give "If applicable, prespecified criteria used to judge whether, or how, to proceed with future definitive trial". They should also give "Implications for progression from pilot to future definitive trial, including any proposed amendments".
- **FACT (FDA 2019 adaptive-design guidance, definition via search excerpt).** An adaptive design "allows for prospectively planned modifications to one or more aspects of the design based on accumulating data". The prospective planning is what preserves validity; unplanned changes do not have this protection. The type-I-error text of the final guidance was not read.
- **FACT (Nosek et al. 2018, abstract).** Preregistration separates prediction from postdiction. "Mistaking generation of postdictions with testing of predictions reduces the credibility of research findings."
- **FACT (Cawley and Talbot 2010, abstract).** Model selection on a performance estimate with non-negligible variance causes over-fitting of the selection criterion. "The degradation in performance due to over-fitting the model selection criterion can be surprisingly large."
- **FACT (Kapoor and Narayanan 2023, abstract).** Leakage was found in 17 fields and 294 papers, "in some cases, leading to wildly overoptimistic conclusions". The paper gives a taxonomy of eight leakage types.
- **FACT (Dwork et al. 2015, metadata + Google Research summary).** Reusing a holdout adaptively invalidates standard guarantees unless access is restricted (the reusable-holdout mechanism).
- **FACT (Recht et al. 2019, abstract via search).** On fresh replications of CIFAR-10 and ImageNet test sets, accuracy fell 3–15 % and 11–14 %. The authors attribute the drop mainly to a distribution shift toward slightly harder images, **not** to adaptive overfitting. *Relevance:* a failure on new draws can come from distribution shift as much as from tuning. Both explanations must be tested, not assumed.
- **FACT (Agarwal et al. 2021, abstract via search).** Point estimates from few runs ignore statistical uncertainty. The paper recommends interval estimates and robust aggregates (rliable).
- **FACT (Hanley and Lippman-Hand 1983; Eypasch et al. 1995 abstract).** With zero events in n trials, the upper 95 % confidence limit on the event probability is about 3/n ("rule of three"). Eypasch states it for n > 30.
- **FACT (Brown, Cai and DasGupta 2001, abstract-level via search).** The Wald interval has erratic coverage. They recommend Wilson or Jeffreys for small n and Agresti–Coull for larger n. Clopper–Pearson (1934) is the exact, conservative interval.
- **FACT (Kalra and Paddock 2016; Butler and Finelli 1993, abstracts).**
  - Demonstrating low failure rates by testing alone can need an infeasible number of trials. Kalra and Paddock report hundreds of millions of miles for autonomous-vehicle fatalities.
  - Butler and Finelli: "the quantification of life-critical software reliability is infeasible using statistical methods". Independence assumptions between redundant versions "cannot be justified by experimentation in the ultrareliability region".
  - *Relevance:* claims must match what the trial count can support.
- **FACT (Angelopoulos and Bates 2023, arXiv abstract).** Conformal methods give distribution-free, finite-sample coverage guarantees. The exchangeability assumption and calibration split are standard in the method but were **not stated in the abstract** I read. **FACT (Wilks 1941, metadata only):** distribution-free tolerance limits from order statistics. *Use (INFERENCE):* if a threshold is set at the k-th smallest of n clean calibration values, and future clean values are exchangeable with them, the false-alarm probability is at most about k/(n+1). The guarantee fails under distribution shift.

### COMPUTED for Rubiknetic (scipy.stats; binomial; assumes independent handoffs, which within-tour correlation likely violates)

| Data | Point | Two-sided 95 % CI (Clopper–Pearson) | One-sided 95 % upper | Wilson 95 % |
|---|---|---|---|---|
| 0 / 142 (pre-pilot handoffs, development distribution) | 0 % | [0, 2.56 %] | 2.09 % (3/n = 2.11 %) | [0, 2.63 %] |
| 4 / 34 (this pilot, new draws) | 11.8 % | [3.3 %, 27.4 %] | 24.9 % | [4.7 %, 26.6 %] |
| 3 / 34 (sensitivity row: one failure fewer, e.g. if one stop is reclassified) | 8.8 % | [1.9 %, 23.7 %] | 21.3 % | [3.1 %, 23.0 %] |

- Fisher exact test, 0/142 against 4/34: p ≈ 0.0012. This is not valid as a formal test, because handoffs are not independent and the 142 were development data. It shows how large the shift is.
- Zero-failure trials needed for a one-sided 95 % bound below p: 5 % needs 59, 2 % needs 149, 1 % needs 299 (from ln 0.05 / ln(1−p)).
- A7d's threshold came from 87 clean windows (minimum 0.216 N) and **3** injected-fault windows (maximum 0.013 N) (repository FACT, `seq_tour.py` line 87). With 3 fault samples, the detection probability is barely constrained: 3/3 detected gives a one-sided 95 % lower bound of about 37 % (COMPUTED as 0.05^(1/3)). Under exchangeability, a new clean window falls below the clean minimum with probability about 1/88 ≈ 1.1 %. Three or four of 34 new-draw windows is far above that, so **INFERENCE:** the pilot windows are not exchangeable with the calibration windows. Either the task distribution shifted or a different physical event occurred (see the negative readings).

### Sources E

| Title | Authors | Year | Venue | URL / DOI | Accessed | What it establishes | Level |
|---|---|---|---|---|---|---|---|
| The role and interpretation of pilot studies in clinical research | A. C. Leon, L. L. Davis, H. C. Kraemer | 2011 | J. Psychiatric Research 45:626–629 | doi:10.1016/j.jpsychires.2010.10.008 | 2026-12-12 | Pilots test feasibility, not hypotheses; no meaningful effect sizes | abstract-only |
| CONSORT 2010 statement: extension to randomised pilot and feasibility trials | S. M. Eldridge, C. L. Chan, M. J. Campbell, C. M. Bond, S. Hopewell, L. Thabane, G. A. Lancaster | 2016 | BMJ 355:i5239 | doi:10.1136/bmj.i5239 | 2026-12-12 | Report prespecified progression criteria and amendments | metadata + search-excerpt |
| Adaptive Designs for Clinical Trials of Drugs and Biologics — Guidance for Industry | U.S. FDA (CDER/CBER) | 2019 | FDA guidance | https://www.fda.gov/media/78495/download | 2026-12-12 | Adaptations must be prospectively planned | search-excerpt |
| The preregistration revolution | B. A. Nosek, C. R. Ebersole, A. C. DeHaven, D. T. Mellor | 2018 | PNAS 115:2600–2606 | doi:10.1073/pnas.1708274114 | 2026-12-12 | Prediction against postdiction; preregistration | abstract-only |
| On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation | G. C. Cawley, N. L. C. Talbot | 2010 | JMLR 11:2079–2107 | https://www.jmlr.org/papers/v11/cawley10a.html | 2026-12-12 | Selection on noisy estimates overfits | abstract-only |
| Leakage and the reproducibility crisis in machine-learning-based science | S. Kapoor, A. Narayanan | 2023 | Patterns 4:100804 | doi:10.1016/j.patter.2023.100804 | 2026-12-12 | Leakage taxonomy; 294 affected papers | abstract-only |
| The reusable holdout: Preserving validity in adaptive data analysis | C. Dwork, V. Feldman, M. Hardt, T. Pitassi, O. Reingold, A. Roth | 2015 | Science 349:636–638 | doi:10.1126/science.aaa9375 | 2026-12-12 | Adaptive holdout reuse breaks guarantees unless controlled | metadata + blog summary |
| Do ImageNet Classifiers Generalize to ImageNet? | B. Recht, R. Roelofs, L. Schmidt, V. Shankar | 2019 | ICML (PMLR 97:5389–5400) | https://proceedings.mlr.press/v97/recht19a ; arXiv:1902.10811 | 2026-12-12 | New-draw drop attributed to distribution shift, not adaptivity | abstract-only |
| Deep RL at the Edge of the Statistical Precipice | R. Agarwal, M. Schwarzer, P. S. Castro, A. Courville, M. G. Bellemare | 2021 | NeurIPS 2021 | arXiv:2108.13264 | 2026-12-12 | Interval estimates over point estimates for few runs | abstract-only |
| If Nothing Goes Wrong, Is Everything All Right? Interpreting Zero Numerators | J. A. Hanley, A. Lippman-Hand | 1983 | JAMA 249:1743–1745 | doi:10.1001/jama.1983.03330370053031 | 2026-12-12 | Rule of three | metadata-only (rule confirmed by Eypasch abstract) |
| Probability of adverse events that have not yet occurred: a statistical reminder | E. Eypasch, R. Lefering, C. K. Kum, H. Troidl | 1995 | BMJ 311:619–620 | doi:10.1136/bmj.311.7005.619 | 2026-12-12 | 3/n upper 95 % limit, n > 30 | abstract-only |
| Interval Estimation for a Binomial Proportion | L. D. Brown, T. T. Cai, A. DasGupta | 2001 | Statistical Science 16:101–133 | doi:10.1214/ss/1009213286 | 2026-12-12 | Wald erratic; Wilson/Jeffreys for small n | abstract-level (search) |
| The use of confidence or fiducial limits illustrated in the case of the binomial | C. J. Clopper, E. S. Pearson | 1934 | Biometrika 26:404–413 | doi:10.1093/biomet/26.4.404 | 2026-12-12 | Exact binomial interval | metadata-only |
| Probable Inference, the Law of Succession, and Statistical Inference | E. B. Wilson | 1927 | JASA 22:209–212 | doi:10.1080/01621459.1927.10502953 | 2026-12-12 | Score (Wilson) interval | metadata-only |
| Driving to safety: How many miles of driving would it take to demonstrate autonomous vehicle reliability? | N. Kalra, S. M. Paddock | 2016 | Transportation Research A 94:182–193 (RAND RR1478) | doi:10.1016/j.tra.2016.09.010 | 2026-12-12 | Testing alone cannot show very low failure rates | abstract-only (RAND summary) |
| The infeasibility of quantifying the reliability of life-critical real-time software | R. W. Butler, G. B. Finelli | 1993 | IEEE TSE 19:3–12 | doi:10.1109/32.210303 | 2026-12-12 | Statistical testing infeasible for ultra-reliability; independence unjustifiable | abstract-only |
| Conformal Prediction: A Gentle Introduction | A. N. Angelopoulos, S. Bates | 2023 | Foundations and Trends in ML 16:494–591 (arXiv:2107.07511) | doi:10.1561/2200000101 | 2026-12-12 | Distribution-free finite-sample coverage | abstract-only |
| Determination of Sample Sizes for Setting Tolerance Limits | S. S. Wilks | 1941 | Ann. Math. Stat. 12:91–96 | doi:10.1214/aoms/1177731788 | 2026-12-12 | Order-statistic tolerance limits | metadata-only |

---

## Implications for Rubiknetic (all PROPOSAL; user approval required; no code changed)

Context (repository FACT):
- A7d is defined in `experiments/D28_g4_planner/seq_tour.py`, lines 24 and 170–228.
- It averages B's tared world-vertical wrist force over `A7D_WIN_S = 0.15` s, starting when A's measured aperture exceeds 57.0 mm (58.5 mm when A's pad axis is vertical). It declares a drop if the mean is below `A7D_MIN_N = 0.11` N.
- The cube weighs 0.88 N (`signals.py`, dev3 comment). The tare is taken at H0.
- All of the following must respect the zero-diff/freeze rule and P-16. Privileged simulator state may be used **only** for offline audit and labelling, never as a controller input.

### Problem 1: A7d false alarms (or real loss of support)

- **P1.1 Multi-signal confirmation before SAFE_STOP** (industry: kinematic "lost grip"; Costanzo: conjunctive events; Parastegari: object motion).
  - Replace "window mean < threshold ⇒ drop" with "window mean < threshold ⇒ **suspect**". Confirm a drop only if at least one independent robot signal agrees:
    - (a) B's aperture leaves its grasp band toward closed, the Robotiq/OnRobot logic of "fingers reached requested position ⇒ object lost". This needs B's close command to target past the cube width so that loss produces travel; check this against current B commands.
    - (b) B's wrist torque or lateral-force pattern changes in a way consistent with loss.
    - (c) The low load persists over a second, non-overlapping window.
  - Otherwise log "suspect, not confirmed" and continue under a heightened watch.
  - Pre-register the confirmation rule and its timing budget. Account for the added latency: 0.15 s of free fall is about 11 cm.
- **P1.2 Three-way load classification instead of a one-sided threshold** (INFERENCE from section D).
  - For the window mean F: "carried" when F ≈ +cube weight; "no load" when |F| is small (candidate drop); "reversed / externally supported" when F ≤ −δ.
  - −0.65 N is about −0.74 × cube weight. That points to an extra contact or force path (for example A's pad still bearing on the cube, or B pressing the cube against A) or an inertial transient, not a drop.
  - "Reversed" should map to its own reaction, such as "A not clear: open or retreat A further, then re-check", not to "drop".
  - Thresholds for each class should be set from calibration data (P4.3), not from this pilot.
- **P1.3 Tie the decision window to physical separation, not to an aperture crossing alone** (Costanzo: release is complete when grip force reaches zero).
  - Use A's own signals as the "A has let go" condition, for example A's gripper effort or contact estimate and A's wrist load change, in addition to aperture.
  - An aperture threshold equals pad separation only if the cube sits centred and untilted in A's jaws. The G3 history (cube tilt in arm A's grip) suggests that assumption can fail. This is INFERENCE; confirming it is the RCA agents' job.
- **P1.4 Measure the detector, not only the tour** (section D practice; Haddadin: threshold from observed fault-free maxima).
  - For every handoff, compute an audit-only ground-truth label from privileged state: cube-pad contacts per arm and pad, cube pose relative to B.
  - Report A7d's confusion matrix with Clopper–Pearson intervals for each event class.
  - Increase injected-drop fault trials from 3 to at least about 30, so that detection probability has a usable bound (30/30 gives a one-sided 95 % lower bound of about 90 %).
- **P1.5 Check the sensor semantics in the pinned MuJoCo (4.0.1).**
  - `sensor/force` includes all distal contacts, gravity and inertia.
  - Log, audit-only, the decomposition of B's wrist reading into cube-pad contact force, any A-B or A-cube contact transmitted through B, and B's distal inertial term over the A7d window. This explains the negative readings without changing the controller.

### Problem 2: object lost during carry with arm-arm contact, unnoticed until the next handoff

- **P2.1 Continuous grasp monitor during transport.**
  - Check B's (or the holding arm's) aperture against its grasp band at every monitor sample throughout the carry, the industrial `lost_grip` analogue. Use debouncing (N consecutive samples) of the kind R2 already uses.
  - Add a payload-consistency check (world-z load ≈ cube weight) only in segments where commanded acceleration is below a bound, following the "wait is_steady" practice, or with inertial compensation (Kubus et al. style).
- **P2.2 Unexpected-contact detection on the carrying arms** (Haddadin; torque tube).
  - Monitor an external-torque residual (generalised-momentum observer from joint torques and positions, which the arm model provides) or a per-trajectory reference envelope.
  - Set the threshold from the maximum over contact-free carries plus a margin, from development seeds only.
  - On a trigger, run the post-collision step: stop, run the grasp check (P2.1), and only then continue or SAFE_STOP with state KNOWN or UNKNOWN.
- **P2.3 Check credibility of the loss.** Before calling it a controller defect, use audit-only privileged state to check whether the cube was knocked out by contact or crept out under sustained friction loading. MuJoCo soft constraints allow slow slip; `noslip_iterations` is relevant. If creep, this is a model-credibility question for engineering review (CLAUDE.md), not something to tune away.

### Problem 3: honest fix-and-retest

- **P3.1 Treat the failed pilot as a recorded negative feasibility result.** Preserve it unchanged. Write the progression decision and amendments in the CONSORT-pilot style: what failed, which pre-specified criterion, what is changed and why.
- **P3.2 Seed hygiene.**
  - The failed pilot's seeds, and anything examined during RCA, become **development** data and must never be used for scoring.
  - Before re-piloting, commit a fresh, disjoint seed range, for example from a hash of a commit id that exists only after the freeze. No outcomes may be inspected before the freeze.
- **P3.3 Three-way split for detector thresholds.**
  - Development seeds: designing signals.
  - Calibration seeds: setting thresholds once, by a pre-registered rule such as the k-th order statistic of clean windows, giving a false-alarm rate of about k/(n+1) under exchangeability.
  - Fresh pilot/evaluation seeds: testing.
  - A clean-sample count of about 100 or more per event class is needed for about a 1 % false-alarm guarantee (COMPUTED from 1/(n+1)).
  - Also check whether pilot draws are exchangeable with calibration draws. Compare task-parameter distributions, because Recht et al. show that distribution shift can produce the same signature as overfitting.
- **P3.4 Pre-register the adaptation budget** (FDA: prospectively planned modifications).
  - State in advance the maximum number of fix → re-pilot cycles (for example 2) and the allowed change classes.
  - Report all pilots, including superseded ones, so the number of attempts is visible (Nosek; Cawley and Talbot).
  - The existing zero-diff rule already enforces "any change forces a new pilot". This adds the cap and the reporting.
- **P3.5 Size the claim to the trials.**
  - With about 34 handoffs per pilot, the strongest zero-failure claim is about 3/34 ≈ 9 % (one-sided 95 %).
  - To claim handoff failure below 5 % needs 59 consecutive successful handoffs on fresh seeds; below 2 % needs 149.
  - Optionally pre-register a sequential (SPRT-style) stopping rule so a re-pilot can stop early for failure without inflating error rates.
  - Report Clopper–Pearson or Wilson intervals, never bare rates, and note within-tour correlation, for example by also reporting per-tour success.

---

## Open questions

1. Does B's receive command close toward a target beyond the cube width (so a lost cube makes B's aperture travel out of band), or does it stop at a band target? P1.1(a) and P2.1 depend on this.
2. What physical event produces −0.6 N on B's tared vertical wrist force with the cube barely moving: A's pad still bearing, B-A contact, or an inertial transient? This belongs to the D40 RCA agents; P1.5 is a way to answer it audit-only.
3. Are the 34 new-draw handoffs drawn from the same task-parameter distribution as the 142 development handoffs? If not, the jump from 0/142 to 4/34 is partly distribution shift, and the evaluation distribution needs a decision.
4. Does mujoco==4.0.1's `sensor/force` documentation match the main-branch text quoted here? Main was read on 2026-12-12.
5. Is a joint-torque residual (momentum observer) available from the xArm7 model as a robot-observable signal, or only privileged `qfrc_constraint`? Only the former may be used online.
6. Not verified: Romano et al. 2011 content; FANUC and SCHUNK documentation; the exact Robotiq manual `gOBJ` wording (host unreachable); CONSORT pilot full checklist wording; FDA 2019 type-I-error text.
