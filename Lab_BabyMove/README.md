# SWM Lab_BabyMove — 1st-Person Embodied Motor Learning, Biological 3-Clock Runtime & Offline REM Consolidation (`v1.4.0` / `Runtime v1.1.3`)

An autonomous, 1st-person embodied motor-learning and offline REM-sleep consolidation framework built on **MuJoCo 4.x** (contact physics, Hill muscle/tendon strain, anatomical 5-pad barefoot plantar sensing) and **headless Blender 5.1 WORKBENCH** (4 synchronous visual telemetry spaces).

Instead of training opaque black-box policies via external world-coordinate reward shaping, `Lab_BabyMove` models motor acquisition across strict neurobiologically inspired architectural boundaries: **conscious 1st-person wake exploration** (`W0..W3`), **three biological clock domains** (`1000 Hz` muscle physics, `200 Hz` spinal Ia-spindle bus, `1..24 Hz` dynamic cortical attention), and **valence-balanced offline REM-sleep code distillation** (`REM-0..REM-5`).

---

## 1. Core Architectural Laws (17 Falsifiable Principles)

1. **1st-Person Embodied Control (`SWM-METHOD-008c`):** Zero external "God sensors" (`0%` world `xpos`, `xquat`, or global `subtree_com` in active control). Controllers rely exclusively on orientation-invariant inner-ear vestibular gravity/angular rates, joint proprioception (`qpos`, `qvel`, internal Hill tendon strain `04_Space_Internal_Strain` with pain guard `< 0.95`), and 10-pad EU-37/38 plantar contact states (`ANCHORED_PILLAR`, `TACTILE_FEELER_GLIDE`, `AIRBORNE_HOVER`).
2. **Single Open Layer Lifecycle (`SWM-SINGLE-OPEN-LAYER-001`):** At any stage, at most one architectural layer is mutable:
   - **`W0` (Morphology & Runtime Workshop):** Backward-compatible body/sensor rig or `wake_runtime.py` upgrades; Subconscious is strictly `Read-Only`.
   - **`W1..W3` (Conscious Wake Practice):** Body, Runtime, and Subconscious are strictly `Read-Only` (enforced at runtime via `_ReadOnlyMeta` / `ReadOnlySubconsciousError`). Only a compact conscious controller (`conscious_<move>.py`, `<= 80-120 LOC`, max `+1` motor vocabulary) is authored.
   - **`REM-0..REM-5` (Offline REM Consolidation):** Body is strictly `Read-Only`. Subconscious building blocks are pruned first (`v1.x-slim` regression gate), extended second (`v1.(x+1).0`), and sealed with SHA256 contracts.
3. **Zero-Peek Black-Box Subconscious (`SWM-BLACKBOX-API-001`):** Wake sessions bind consolidated subconscious servos and phase atoms strictly through full, placeholder-free signatures in `oo_subconscious_index.yaml` (SHA256 seal `f961da33`) without inspecting implementation files.
4. **Biological 3-Clock Real-Time Execution (`SWM-BIO-3CLOCK-001`, `wake_runtime.py v1.1.3`):**
   - **Clock 0 (`~1000 Hz`):** Continuous MuJoCo physics + dual Agonist-Antagonist Hill muscle activation dynamics (`tau_act = 20 ms`, `tau_deact = 45 ms`), eliminating unbiological `1 -> 0 -> 1` torque spikes (`95-98%` slew spike reduction).
   - **Clock 1 (`200 Hz` / `5 ms`):** Spinal & Subconscious afferent/efferent bus with causal Ia-spindle and vestibular First-Order Hold (`_SpinalProprioFOHProxy`, `_SpinalBalanceFOHProxy`) and strict `200 Hz` contact ZOH.
   - **Clock 2 (`1.0 .. 24.0 Hz` dynamic):** Variable cortical attention rate (`2.0 Hz` resting baseline on consolidated skills, scaling up to `24.0 Hz` with relativistic setpoint rate ceilings and ascending thalamic gate-completion wakeups).
5. **Bumpless Spindle Equilibrium Latch (`SWM-SPINDLE-LATCH-001`) & Closed Sawhorse Truss Law (`SWM-CLOCK-DOMAIN-TRUSS-001`):** Discovered in `BM-01l Part 1/2` (`15/15 PASS`): tactile touchdown latches onto `q_des` (`0.000 Nm` discontinuity), and high-rate stabilization resides strictly in `200 Hz` spinal spindles (`~1,670 N/m` passive flexed-knee bipedal truss vs. `718 N/m` gravitational toppling rate) rather than phase-lagged `10-24 Hz` cortical D-loops.
6. **Capability Economy Without Policy Collapse (`SWM-CAPABILITY-ECONOMY-001`):** Using free arms (`Servo_BilateralArmBalanceOutrigger`, tightrope-pole principle) reduces effort when hands are free while preserving `0.0%` skill drift on pure unassisted balance (`0.0 Nm` arms) when hands are occupied.
7. **Valence-Balanced REM Consolidation (`SWM-REM-VALENCE-001`) & Plantar Qualia (`SWM-QUALIA-001`):** Separates mastery episodes, boundary calibration fairways, and mid-wake curriculum step-downs so high-exploration failure ratios never induce defensive stiffening (`Kp` inflation).

---

## 2. Verified Milestone Snapshot (`REM-4 v1.4.0` + `Wake-5 Bio-3Clock v1.1.3`)

- **Consolidated Subconscious (`v1.4.0`, 12 Read-Only Classes across 7 Python modules `<= 41 KB`, SHA256 Seal `f961da33`):**
  - **9/9 Consolidated Moves `GREEN PASS` (`0.0` conscious delta):**
    1. `M1` Unipedal Balance (`flat_shoe`, pure minimal `0 Nm` arms)
    2. `M2` Unipedal Balance (`barefoot` EU-38 5-pad zero-shot)
    3. `M3` Unipedal Distal `30 cm` CW/CCW Foot Circle (`16.83 deg` subtalar synergy)
    4. `M4` Economy Scapular Arm Outrigger (`auto_economy`)
    5. `M5` Barefoot Anterior/Posterior Tactile Floor Brush (`FEEL_PLANTAR_TACTILE_GLIDE_001`)
    6. `M6` Bipedal Lateral `80/20` Weight Rock (`FEEL_PLANTAR_BILATERAL_80_20_TETHER_001`)
    7. `M7` Bipedal Sagittal Ball-to-Heel Wave (`FEEL_PLANTAR_SAGITTAL_BALL_TO_HEEL_WAVE_001`)
    8. `M8` Bipedal 2D Diagonal Roll Transfer + Continuous C2 Pole (`FEEL_PLANTAR_DIAGONAL_ROLL_TRANSFER_001`)
    9. `M9` Lighthouse Step-Close (`+14.63 cm` net step, `200 ms` 3-pad tripod flush `FEEL_PLANTAR_FULL_SOLE_TRIPOD_FLUSH_001`, non-minimum-phase `w_sw(cx)` transfer)
- **First Native 3-Clock Wake Milestone (`BM-01l Part 1/2` on `wake_runtime.py v1.1.3`):**
  - `bm01l_part1_anterior_probe_return_v2` (`conscious_step_open.py`): **15/15 Gates `GREEN PASS`** (`16.79 cm` barefoot anterior probe step, `604.8 ms` 3-pad tripod flush at `16.47 N`, `45.2 mm` clean `0.0 N` vertical liftoff & return, `10.83 Hz` mean cortical attention, `97.61%` slew spike reduction, `2` muscle sign flips).

---

## 3. Quickstart & Verification

### Prerequisites
- Python 3.10+ with `mujoco` (`>= 3.x / 4.x`), `numpy`, and `pyyaml` (optional `imageio-ffmpeg` and Blender 5.1+ for `--blender` video rendering).

### A. Static Integrity, SHA256 Seal & Read-Only Guard Check (< 1 second)
```bash
python verify_rem_cycle4_full_smoke.py --static-only
```

### B. Run Full 9/9 Subconscious Regression Suite (~6 minutes headless)
```bash
python verify_rem_cycle4_full_smoke.py
```

### C. Run Native 3-Clock Conscious Wake Episode (`BM-01l Part 1/2`)
```bash
python wake_runtime.py --module conscious_step_open --episode bm01l_part1_anterior_probe_return_v2
# Optional: append --blender to render 24-FPS Blender 5.1 WORKBENCH 4-space telemetry MP4
```

---

## 4. Repository Layout

- `human.py`, `female.py`, `hannah.py`, `barefoot_rig.py` — 1st-person embodied skeleton, 17-vertebra lamellar spine (`Gate 9` plumb-line guard), 40 actuators, Hill tendon strain (`04`), and EU-38 5-pad barefoot rig (`Read-Only` outside `W0`).
- `wake_runtime.py` — Biological 3-Clock runtime (`v1.1.3`), Ia-spindle FOH proxies, Agonist-Antagonist Hill muscle kinetics, `SubconsciousBus`, and `track_4` / `track_5_bio_runtime` flight recorders.
- `subconscious_core.py`, `subconscious_atoms.py`, `subconscious_distal_atoms.py`, `subconscious_rock_atoms.py`, `subconscious_step_atoms.py`, `hannah_subconscious.py` — Consolidated Read-Only Subconscious (`v1.4.0`).
- `oo_subconscious_index.yaml` & `oo_causal_docs/*.yaml` — SHA256-sealed Zero-Peek API contract (`f961da33`) and human-readable causal derivations (`0 Byte` runtime overhead).
- `conscious_step_open.py` & `REM_Stapel/` — Verified `BM-01l Part 1/2` 3-clock wake controller, sealed `__LEARNED.yaml` Kopfbild (`v1.5`), and W0 A/B 3-clock telemetry baselines.
- `epistemic_specs/` — Machine-readable YAML causal specifications, including the **Supine Bidirectional Self-Perception Roadmap (`SWM-SELF-TOUCH-001`)**.

---

## 5. License

Released under the **MIT License** (see `LICENSE`). External runtime tools (`mujoco`, `Blender`) are installed separately by the user under their respective licenses.
