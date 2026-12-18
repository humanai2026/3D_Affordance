# 3D Affordance & Small World Model (SWM) Benchmark

**Human-Verified 3D/4D Spatial Reasoning, Bottom-Up Embodied Motor Learning (`BabyMove`), Somatosensory Grounding, and Multi-Agent Human-Interface Synchronization (`SWM-HI-001`) for AI World Models.**

---

## 1. Overview & Epistemic Purpose

Large Language and Multimodal Models frequently exhibit structural blind spots—such as snapshot blindness, Euler-angle chain drift, chord-shortcut collisions, missing contact impedance, and conflict-averse dyadic assistant priors—when translating internal mental models (*"Kopfbild"*) into physical 4D trajectories or timing-critical multi-party interactions.

Rather than relying on brute-force video mimicry or post-hoc text rationalization, this repository provides **falsifiable causal benchmarks, machine-readable schemas (`.yaml` / `.json`), and deterministic verification methodologies** built around a single epistemic principle:

$$\Delta = \text{Reality (Ist)} - \text{Mental Prediction (Soll)}$$

Every artifact documents the complete learning arc:
1. **Blind `Soll` Baseline (*Kopfbild*):** Explicit pre-execution spatial, physical, or social hypotheses formulated without looking ahead at solver outputs.
2. **Independent `Ist` Oracle:** Unfiltered physical contact resolution (**MuJoCo 4.1**), deterministic volumetric/kinematic rendering (**Blender 5.1**), or millisecond-synchronized multimodal human-AI telemetry.
3. **Causal Law Distillation:** Root-cause classification across four layers (mental topology, world geometry, physics mapping, rendering/timing) and consolidation into reusable, zero-peek architectural laws.

---

## 2. The Four Research Pillars

### Pillar I — 3D/4D Spatial Affordance, Contact Mechanics & Somatosensory Bridge
* **Cognitive Root-Cause & Scene-Graph Benchmarks:** Pairs explicit failure diagnoses (`.yaml`) with CSG primitive hierarchies, time-continuous URDF kinematic timelines (`pass_sensorfusion.json`), and zero-crutch Blender verification pipelines (`swm_compiler.py`, `create_mesh.py`).
* **Hardware Affordance & Force-Servant Hand Cascade (`SWM-3D-012`):** Deducing passive mechanical degrees of freedom (such as spherical ball joints beneath leg shells), Kapandji thumb-saddle tripods (`5.3x` rotational stiffness gain via palm-arch contact), 4-stage outside-in grasping cascades (controlled force intent $\to$ distal finger pads $\to$ inverse `CMC-1` saddle $\to$ proximal body nullspace), and bimanual counter-bracing under realistic human arm impedance (`<= 1,500 N/m`).
* **Somatosensory Bridge & 4-Dataspace Separation (`SWM-METHOD-003`):** Decouples neutral outer volume (`01_Space_Volume`), active muscle actuation (`02_Space_Muscles`), exteroceptive contact pressure (`03_Space_Extero_Tactile`), and additive Hill-type internal tendon/ligament strain (`04_Space_Internal_Strain`), paired with `RSI 2.0` Nyquist high-frequency guards (`<= 8.0 deg/frame` continuous Riemann unwrapping and foot-swing clearance checks) in `SWM-METHOD-007`.

### Pillar II — `BabyMove` Lab: Curriculum-Based Bottom-Up Embodied Motor Learning
* **Bottom-Up Sensorimotor Curriculum vs. Mass Video Retargeting (`SWM-METHOD-008` & `SWM-EMBODIED-IMITATION-001`):** Instead of copying external pixel trajectories via pose-tracking loss, an adult biomechanical skeletal rig (`1.68 m`, `60.0 kg`, 17-vertebra synergetic spine, 40 actuators, 5-pad articulated barefoot skeleton) acquires motor primitives from scratch under `1,000 Hz` rigid-body gravity—mirroring early human motor development without artificial frame limits or premature corner-shaving.
* **1st-Person Embodied Control & Sensor Honesty (`SWM-METHOD-008c`):** Active controllers have no access to global world coordinates (`xpos`, `xquat`, or world `CoM`). Control relies strictly on ego-invariant channels: plantar tactile pads (3 contact states across 6 discovered barefoot plantar qualia, including 3-pad tripod leveling and posterior `MTP` heel-off), head-frame vestibular gravity/angular velocity, and muscle/tendon proprioception, structured by human hemispheric laterality (`50/50` axial, `70/30` lower-limb stance/feeler preference, `90/10` upper-limb precision/support).
* **Biological 3-Clock Runtime (`SWM-BIO-3CLOCK-001`):**
  * **Clock 0 (`~1,000 Hz`):** Rigid-body contact physics and dual flexor/extensor Hill muscle activation dynamics (`tau_act = 20 ms`, `tau_deact = 45 ms`), suppressing unbiological single-sample torque flips.
  * **Clock 1 (`200 Hz`):** Spinal Ia-spindle first-order hold (`FOH`) bus providing passive closed-chain truss stability (`SWM-CLOCK-DOMAIN-TRUSS-001`) and bump-less spindle equilibrium latching (`SWM-SPINDLE-LATCH-001`).
  * **Clock 2 (`1.0–24.0 Hz`):** Relativistic conscious cortical attention (`<= 80–120 LOC` per task) that hands control over to consolidated subconscious capture basins at `2.0 Hz` resting "window gaze" (`SWM-AI-TRUST-001`).
* **Dual-Mode Offline REM Consolidation (`SWM-BLACKBOX-API-001` & `SWM-REM-DIAGNOSE-001`):** Separates active wake learning from offline REM sleep (`Expansion-REM` for distilling new invariant motor atoms vs. `Diagnostic-REM` for white-box seam repair without defensive stiffness inflation). Consolidated capabilities (currently `16` invariant servos/atoms across `9` read-only modules, verified across `20/20` regression benchmarks up to chained bipedal barefoot walking) are exposed strictly through a placeholder-free two-sided Black-Box API contract (`oo_subconscious_index.yaml`).

### Pillar III — Non-Verbal Subtext, Respiratory Carrier Waves & Perspective Cascades
* **Bidirectional Timeline Scrubbing ($t_0 \leftrightarrow t_1$):** Extracting unspoken semantic states (hesitation, pride drop-height, cognitive overload) from 4D kinematics by combining forward causal buildup with retrograde intention analysis.
* **Global Respiratory Carrier Wave (`SWM-RESP-002`) & Peripheral Overflow (`SWM-3D-010`):** Continuous `0.2–0.3 Hz` thoracic/abdominal respiration establishes baseline biological presence and makes sudden autonomic *tonic freezes* legible, while blocked proximal degrees of freedom overflow distally into ankle supination, toe curling, and isometric hand tension.
* **Isolated Multi-Agent 1st-Person Cascade (`SWM-METHOD-009`):** Replaces omniscient multi-character scripting with a directed, non-retroactive perspective cascade separating sealed `private` internal states from `public` observable surface signals.

### Pillar IV — `SWM-HI-001`: Triadic Multimodal Human-Interface & Timing Architecture
* **Beyond Dyadic Assistant Loops (`SWM_HUMAN_INTERFACE_ARCHITECTURE.md`):** Models a symmetric `3+1` tabletop commitment and poker-face paradigm (`Human_Participant`, analytical high-pride `Agent_Alpha`, prosodic fast-threshold `Agent_Beta`, and independent optical rule auditor `Arbiter_VAR`) operating under voluntary, reversible cognitive or sensory load.
* **Triadic Coalition Shifts & Cryptographic Commitment (`SWM-HI-LAW-001 / 002`):** Combines a directed $3 \times 3$ mirror-neuron and contractual honor-rucksack matrix (`Empathy × -1` in voluntary competition) with `SHA-256` commit-reveal randomness and independent `Yellow -> Red` referee sanctions.
* **Stage-3 Peripheral UI & Speech-Gated Netto Timers (`SWM-HI-LAW-003`):** Mitigates human prefrontal bandwidth collapse under load via unobstructed 16:9 expressive avatars, net task timers that start strictly *after* spoken instructions conclude, and hardware-level user self-playback suppression.
* **`2+2+2+Sys1` Cognitive Organism & Decision Interferometer (`SWM-HI-LAW-004`):** Pairs fast stateless subconscious reflexes (`thinking_budget=0`) and prefix-cached stateful character cortices with a parallel low-latency **System-1 Decision Interferometer**, quantifying emotional and pride-driven deviation ($\Delta_{\text{bias}}$) from game-theoretic optimality without split-brain dialogue breaks.
* **"Loriot" Timing Law & 4-Track Monotonic Timeline (`SWM-HI-LAW-006 / 007`):** Anchors wall-clock ISO-8601 time to hardware `perf_counter_ns` across `TRACK_API`, `TRACK_STAGE_UI`, `TRACK_AUDIO_OUT` (including sample-exact multi-speaker syllable handovers), and `TRACK_HUMAN_IN` (`voice_onset_ms` hesitation latency and `2.5 FPS` foveal frames; see `schemas/sensory_timeline_4track_schema.json`). Enables automated Dead-Air detection (`>= 800 ms`), post-session continuous affect reconstruction between cortex ticks, and seal-preserving character evolution (`SHA-256` DNA seal + offline REM + additive `char_nuance_overlay.json`).

---

## 3. Repository Artifact Map

*Note: Exact filenames vary across incremental releases; all public specifications exclude private user data and sensitive or non-public character scripts.*

| Domain / Layer | Key Specifications & Schemas | Primary Purpose for AI World-Model Training |
| :--- | :--- | :--- |
| **Epistemology & Method** | `SWM_KOPFBILD_EPISTEMOLOGY.md`<br>`SWM-METHOD-003_*.yaml`<br>`SWM-METHOD-007_*.yaml` | Formalizes the `Soll/Ist` causal delta, somatosensory physics bridge, and autonomous `RSI 2.0` Nyquist/visual verification pipeline. |
| **Spatial & Kinematic Benchmarks** | `pass_sensorfusion.json`<br>`swm_compiler.py` / `create_mesh.py`<br>`*.yaml` root-cause analyses | Deterministic CSG + URDF 4D trajectories, mechanical ball-joint affordances, and tendon/ligament invariance benchmarks. |
| **`BabyMove` Embodied Motor Lab** | `oo_subconscious_index.yaml` *(contract spec)*<br>`oo_causal_docs/*.yaml`<br>`intent_bm*__(FALSIFIED\|LEARNED).yaml` | Bottom-up 1st-person motor curriculum, biological 3-clock telemetry, 6 barefoot plantar qualia, and dual-embodied perspectives (human vs. silicon 3-clock). |
| **Human Interface & Timing (`HI`)** | `SWM-HI-001_Triadic_Multimodal_Commitment_and_Timing_Architecture.yaml`<br>`SWM_HUMAN_INTERFACE_ARCHITECTURE.md`<br>`schemas/sensory_timeline_4track_schema.json` | Triadic coalition dynamics, `2+2+2+Sys1` emotion-vs-optimum interferometry, speech-gated Stage-3 UI laws, and 4-track millisecond perception logging. |

---

## 4. Citation & License

If you use these causal schemas, embodied motor learning protocols, or Human-Interface synchronization laws in research or model training, please cite this repository via `CITATION.cff`.

Released under the **MIT License** for open AI research, human-AI alignment, and world-model training.
