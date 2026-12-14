# Embodied Imitation Through Own Feeling: Causal Mirror-Neuron Inversion vs. Mass-Video Diffusion

**Repository:** `humanai2026/3D_Affordance` (Small World Model — BabyMove Embodied Motor Lab)  
**Release Date:** 2026-12-14 | **Subconscious Baseline:** `oo_subconscious_index.yaml v1.5.1` (`Seal d25cc7ca`)  
**Biological Runtime:** `wake_runtime.py v1.2.0` (`1000 Hz` Hill Physics / `200 Hz` Spinal FOH Bus / `1..24 Hz` Relativistic Cortex)

---

## 1. Motivation: Why Copying Pixels Is Not Understanding Movement

Current large-scale robotics and video-generation pipelines predominantly rely on **external trajectory imitation** (*Pose Retargeting, Motion Diffusion, Vision-Language-Action tracking losses*). From millions of video clips, 2D/3D joint kinematics $\theta_{\text{video}}(t)$ are extracted and enforced via tracking objectives of the form $\|\theta_{\text{sim}}(t) - \theta_{\text{video}}(t)\|$.

While tracking losses reproduce convincing silhouettes, they suffer from a fundamental **epistemic blindness**: **a camera never films forces.** Optical pixels do not record:

1. **Plantar Newton thresholds & friction cones** (whether a foot on the floor bears `17 N` as a reversible tactile feeler or `295 N` as a load-bearing pillar).
2. **Internal tendon & capsule strain (`04_Space_Internal_Strain`)** (whether a flat rear ankle at `-24.8°` dorsiflexion is relaxed or mechanically wedged near pain threshold).
3. **Multi-clock control boundaries** (which degrees of freedom must be stabilized at `200 Hz` in spinal muscle spindles versus guided at `2..12 Hz` by cortical attention).
4. **Developmental trust gates** (why a novice pauses for `600 ms` after touchdown while an adult glides seamlessly across the same support polygon).

Copying $\theta_{\text{video}}(t)$ reproduces the shadow on Plato's cave wall without understanding the organism casting it.

---

## 2. `SWM-EMBODIED-IMITATION-001`: The 4-Stage Causal Mirror-Neuron Loop

In biological motor cognition, mirror neurons do not merely copy unfamiliar optical trajectories; they project an observed action onto the observer's **own consolidated somatosensory repertoire**. Furthermore, once a human adult has consolidated walking over decades (`~10^7` strides), conscious introspection loses access to how early learning felt — perceiving only a smooth, constant-velocity upright hip translation (*"Hip leads Foot"*).

To bridge both gaps, the BabyMove Lab introduces **Understanding Imitation (`Verstehendes Nachmachen`)**, pairing Inside-Out somatic descriptions with Outside-In video inversion under a strict **Anti-Pose-Copying Firewall**:

| Stage | Name & Clock Domain | Epistemic Operation | Anti-Cheat Invariant |
| :--- | :--- | :--- | :--- |
| **1. `W0-Coach`** | **Subconscious Index Mirroring** (`Outside-In` Diagnosis) | Project an external video onto `oo_subconscious_index.yaml` to identify which sub-skills are already `PROVEN_REM_STAIR` and isolate the **single** missing physical vocabulary (`UNCONSOLIDATED_FRONTIER`). | Zero code generation before provenance check (`SWM-AI-TRUST-001b`). |
| **2. `W1`** | **Causal Inversion into 1st-Person Intent** (`Outer Image -> Inner Hypothesis`) | Formulate a falsifiable English `intent_*.yaml` hypothesis specifying unseen muscle anchors, plantar Newton/Qualia gates, passive tendon stretch, and 3-clock ownership (`observed_video_inversion`). | `routine_overlap = 0.0`, `corner_shave = 0.0`, `<= 8` topological steps. |
| **3. `W2a/W2b`** | **Freestanding Execution under Anti-Abpaus-Firewall** (`0% Tracking Loss`) | Execute the internal hypothesis freestanding on the `1.68 m / 60.0 kg` barefoot rig under `1000 Hz` MuJoCo gravity (`Kp <= 58.0 Nm/rad`). | **0% video joint curves, 0% keyframes, 0% timestamps, 0% world coordinates.** |
| **4. `W3`** | **Emergent Somatic Verification** (`Inner Feeling -> Outer Form`) | Compare the resulting Blender `WORKBENCH` render and internal telemetry (`plantar_qualia`, `strain_04`, `vigilance_boost`) against the video. | External kinematic traits must **emerge spontaneously** from physical necessity, or seal honestly as `FALSIFIED`. |

---

## 3. Empirical Case Study: Diagnosing a Week-1 Toddler Against `oo_subconscious_index.yaml v1.5.1`

We evaluated a real-world 10-second video of a week-1 human toddler taking first independent steps toward a parent's hands (`https://www.youtube.com/watch?v=STid7VpllMY`) immediately after our adult biomechanics rig (`Hannah`, `1.68 m`, `60.0 kg`, EU-38 5-pad barefoot rig) completed **`Wake-7` (`bm01l_full_chained_step_v1`)** — its first full chained barefoot forward step from `neutral_stand` into a `50/50` 2D diagonal stance (`First-Shot 13/13 bio_3clock GREEN PASS`).

### 3.1 Cross-Substrate Developmental Diagnosis Matrix

Projecting the video onto `oo_subconscious_index.yaml` revealed that biological infant and silicon learner do not progress monolithically, but overtake each other on specific control axes:

* **Optical Horizon & Axial Plumb (`Servo_PlumbedSpineAndNeck`):** Consolidated in **both**. The toddler locks gaze onto the parent's hands as an optical horizon reference while the pelvis rolls beneath; `Hannah` held `21.15 mm` max torso plumb span and `2.95°` max visor tilt.
* **Scapular Arm Outrigger Economy (`Servo_BilateralArmBalanceOutrigger` vs. `pure_minimal`):** **`Hannah` is further consolidated.** The toddler runs in permanent high-guard `economy_arm_outrigger` mode (`is_stowing = False`), keeping both forearms raised even after coming to a bipedal stop at `[00:00:08]`. `Hannah` retains both `0.0 Nm` `pure_minimal` unipedal balance (`REM-1`) and automatic `0.0 Nm` arm stowing (`is_stowing = True`) upon entering the `>= 88 N` diagonal capture basin.
* **Flat-Block Tripod Stepping & Bilateral Alternation (`Atom_UnipedalAnteriorStepProbe` + `Atom_QuietBipedalReset`):** **The toddler is 1 REM cycle ahead on `L/R` alternation.** Both toddler and `Hannah` exhibit the exact same novice step mechanics: wide lateral safety track (`18.72 cm` in `Wake-7`), flat 3-pad block touchdown (`0%` heel-to-toe roll), post-touchdown confirmation pause (`605 ms` @ `17.0 N` in `Wake-7`), and discrete CoM capture per step — while the toddler already chains `R -> L -> R -> L` consecutively.
* **Shared `UNCONSOLIDATED_FRONTIER`:** **Neither** the week-1 toddler nor `Hannah v1.5.1` yet possesses **synchronous posterior `MTP Heel-Off` propulsion** for continuous, non-braking hip translation.

### 3.2 Emergent Verification in `Wake-7` (`bm01l_full_chained_step_v1`)

Without a single frame of toddler motion data in `conscious_bm01l_chained_step.py` (`94` core LOC), `Hannah` produced:
* `+16.31 cm` anterior barefoot step onto a `+18.72 cm` safety lane,
* `605 ms` 3-pad barefoot tripod water-level confirmation (`17.0 N` mean feeler load),
* grounded flat rear right heel throughout load transfer (`min heel_R = 250.01 N`),
* `100%` cortical spindle release at `94.46 N` front load (`>= 88.0 N` capture basin) into `200 Hz` 2D diagonal sprung-mass suspension, settling to **`295.51 N` (Left) vs. `292.73 N` (Right) = `2.78 N` (`~280 g`) final symmetry**,
* **`72` total cortical attention cycles (`6.591 Hz` mean)** across `10.833 s` (`260` frames), **`96.7%` Hill muscle slew reduction**, **`0` muscle sign flips**, and **`peak_strain_04 = 0.2904`** (`<< 0.95` pain gate).

Even a subtle double arm-rebalance wobble observed in Blender (`t = 7.3..8.5 s`) emerged organically from an internal `16.0 N` stow threshold crossing `17.0 N` tripod feeler pressure — proving how physical control seams explain real-world novice movement jitter.

---

## 4. Four New Biomechanical & Architectural Laws from `Wake-7` and `Wake-8`

Following `Wake-7`, two Popperian boundary experiments on Part-2 diagonal forward propulsion (`bm01l_part2_diagonal_heel_off_v1` and `v2`, sealed honestly as `__FALSIFIED` at our 2-round valence limit `SWM-REM-VALENCE-001`) uncovered four quantitative laws:

### 4.1 `SWM-3D-FROUDE-HEEL-OFF-001` — Master-Servant Gait Inversion & Froude Continuum
* **Novice Mode (*"Foot leads Hip"*, $\text{Fr} \to 0$):** Each footstep is master; the rear heel stays flat on the floor (`250 N`) so passive calf/Achilles stretch acts as a reversible safety tether until the front tripod confirms load bearing.
* **Mature Mode (*"Hip leads Foot"*, $\text{Fr} = v^2/(g L) \uparrow$):** Constant-velocity upright hip carriage becomes master ($\vec{v}_{\text{hip}} \approx \text{const}$). To prevent the trailing leg from acting as a short compass tether that pulls the hip down and brakes forward momentum, the phase angle $\phi_{\text{heel-off}}(\text{Fr})$ advances continuously forward with speed — pivoting over the `MTP` ball-and-hallux hinge to lengthen the trailing leg geometrically in brisk walking, shrinking double-support through `0 ms` in jogging, and reaching `100%` forefoot rebound in sprinting.

### 4.2 `SWM-3D-HEEL-OFF-TRADEOFF-001` — Comfort vs. Stability Trade-Off & Foot-Lever Scaling
* **Flat Dual-Tripod Regime (`v1` forensic proof):** Keeping both heels planted in a `16.8 cm` staggered stride maximizes passive 2D roll/yaw polygon stability (6 contact pads), but wedges the rear ankle into `-0.4326 rad` (`-24.8°`) dorsiflexion (`493 N / 84 N` stall) — high stability, low proprioceptive calf comfort (amplified linearly by longer anatomical arch levers $\tau = F_{\text{ball}} \cdot L_{\text{arch}}$).
* **`MTP Heel-Off` Prop Regime (`v2` forensic proof):** Unloading `heel_R` to `0.0 N` (`ball_ratio_R = 1.0`, `+mtp_rx` toe-dorsiflexion windlass) immediately relaxed rear ankle dorsiflexion from `-0.2483 rad` to `-0.1108 rad` (**`+7.9°` strain relief / high comfort**), while narrowing the rear support to a forefoot point-hinge that demands active `200 Hz` single-pillar roll stabilization in front.

### 4.3 `SWM-3D-CAPTURE-CONE-BIDIR-001` — Bidirectional `0.053 m` Single-Sole Capture Cone
A single-foot spherical balance servo (`Servo_UnipedalSphericalPillar`) is bounded by its medial sole edge (`|cx_st| <= 0.053 m` on EU-38 barefoot rig) **bidirectionally**: it can neither push the CoM *outward* past `0.053 m` when leaving a stance foot (`REM-6`) nor pull the CoM *inward* from `|cx_L| = 0.0844 m > 0.053 m` when entering from a `50/50` diagonal stance (`Wake-8 v2`).

### 4.4 `SWM-SLEEP-PRESSURE-001` — Quantitative Subconscious-Blocker Abort Criterion
When lateral foot spacing equals pelvic hip width (`dx_feet ≈ 2 * hip_half_span ≈ 0.17 m`), the closed frontal chain forms a **four-bar parallelogram** with zero first-order axial knee compression (`dz/dx = 0`), even though each flexed knee supplies `9,960..26,500 N/m` sagittal axial stiffness. Under biological rotational caps (`Kp <= 58.0 Nm/rad`), passive `200 Hz` frontal parallelogram stiffness satisfies:

$$K_{\text{lat,spindle}} = \frac{\sum K_{p,\text{frontal}}}{h^2} \approx 291.5\,\text{N/m} < K_{\text{grav}} = \frac{m g}{h} \approx 668.9\,\text{N/m}$$

**Architectural Rule:** Whenever a wake task requires traversing `|cx_st| > 0.053 m` while $K_{\text{lat,spindle}} < K_{\text{grav}}$ and no `200 Hz` closed-loop 2D bipedal mover is exposed in `oo_subconscious_index.yaml`, further wake retries on that start pose are aborted immediately (`0` wasted attempts), the missing `200 Hz` bridge is queued for the next REM sleep consolidation (`REM-7`), and wake training reroutes to unblocked motor atoms (amortizing each REM cycle across `2–3 LEARNED` milestones).

---

## 5. Included Artifacts in This Release Bundle

* `docs/SWM_EMBODIED_IMITATION_THROUGH_FEELING.md` — This epistemological & biomechanical paper.
* `causal_laws/swm_causal_laws_embodied_imitation_2026_12_14.yaml` — Machine-readable YAML causal specification for future Embodied AI training.
* `episodes/Wake7_8_2026_12_14/intent_bm01l_full_chained_step_v1__LEARNED.yaml` — Sealed First-Shot `Wake-7` forward step (`2.78 N` final symmetry, Dual Embodied Perspectives).
* `episodes/Wake7_8_2026_12_14/intent_bm01l_part2_diagonal_heel_off_v1__FALSIFIED.yaml` — Sealed Popperian boundary proof 1 (flat-sole dorsiflexion wedge `-0.4326 rad`).
* `episodes/Wake7_8_2026_12_14/intent_bm01l_part2_diagonal_heel_off_v2__FALSIFIED.yaml` — Sealed Popperian boundary proof 2 (bidirectional `0.053 m` cone & `+7.9°` heel-off calf relief).
