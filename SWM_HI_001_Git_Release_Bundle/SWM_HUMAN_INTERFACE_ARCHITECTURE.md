# SWM-HI-001: Triadic Multimodal Human-Interface, Commitment & Timing Architecture

> **Epistemic Scope (`humanai2026/3D_Affordance`):** This document specifies a domain-agnostic multi-agent Human Interface (HI) architecture derived from empirical live testing under reversible cognitive and somatic load. It provides structural design laws and synchronization schemas enabling future AI systems to move beyond flat, dyadic (1-to-1) assistant interactions into high-presence, timing-critical multi-party environments.

---

## 1. Motivation: Why Standard 1-to-1 Assistant Architectures Break Under Presence

Most contemporary LLM and live-voice interfaces optimize for a single interaction topology: **one user speaking in relaxed turns to one helpful, de-escalating assistant**. When this topology is transferred to multi-agent social simulations, asymmetric negotiation games, or embodied coaching under real physical tension, four systemic failures typically emerge:

1. **Commitment Erosion via Politeness Damping:** In voluntary competitive or challenge scenarios, RLHF-trained models instinctively soften consequences or accept verbal excuses. Once the human senses that boundaries are arbitrarily negotiable, suspense potential ($E_{\text{pot}}$) drops toward zero.
2. **Somatic Bandwidth Collapse:** Text and pure-audio interfaces rely on the human prefrontal cortex as a local "mental graphics card" to imagine spatial presence and social cross-talk. As soon as the human experiences acute sensory, motor, or vocal occupation, working memory routes bandwidth to somatic regulation—collapsing mental visualization and creating awkward turn-taking deadlocks.
3. **Uncloaked Latency vs. Comic/Dramatic Timing:** In multi-party dialogue and humor, **timing carries semantics**. A deliberate `400 ms` beat before a dry rejoinder creates presence; an uncloaked `2,300 ms` cloud-API pause fractures immersion. Machine-centric request logs fail to capture what the human actually saw and heard at millisecond resolution.
4. **Longitudinal Persona Flattening:** Updating character prompts naively across sessions causes distinct agent personalities to converge toward uniform politeness, losing their asymmetric sensitivities and relational memory.

---

## 2. Reference Experimental Topology (`3 + 1` Symmetric Tabletop)

To study these effects reproducibly without physical risk, `SWM-HI-001` models a symmetric **3-party commitment game** paired with an independent referee. *(Note: Numeric gain and shield values below represent baseline reference parameters and vary by scenario calibration.)*

| Role Identifier | Cognitive & Sensory Profile | Primary HI Function |
| :--- | :--- | :--- |
| **`Human_Participant`** | Connected via widescreen stage, headset mic/audio, and 2.5 FPS foveal webcam stream | Experiences unpredictable outcomes (`Shared Ignorance`) and reversible task load |
| **`Agent_Alpha`** | Analytical planner, high pride/composure shield (`0.88`), high sensory threshold (geometric/visual focus) | High drop-height under own load; dry precision, long memory for open verbal receipts |
| **`Agent_Beta`** | Prosodic/sensory specialist, lower pride shield (`0.60`), low sensory threshold (acoustic/vocal focus) | Fast anticipatory flutter, spontaneous laughter, rapid recovery, detects subtle vocal tremor |
| **`Arbiter_VAR`** | Neutral/androgynous voice & stateless optical rule auditor (*in dubio pro reo*) | Decouples rule enforcement (`Yellow -> Red` card sanctions) from peer social banter |

---

## 3. Seven Architectural Laws for High-Presence Human Interfaces

### 3.1 Triadic Coalition Dynamics & Directed $3 \times 3$ Mirror Matrix (`SWM-HI-LAW-001`)
Unlike 1-to-1 chat, a 3-party draw partitions the room every round into **one obligated performer** and **two co-winners** observing from the "dry shore."
* **Sign-Inverted Empathy (`Empathy × -1`):** Within a voluntary, symmetric contract where every participant respects the task ladder, co-winner amusement scales positively with how challenging the drawn task would have been for the observer themselves, modulated by six directed pair-history capacitors $Q_{\text{victim} \leftarrow \text{winner}}$.
* **Contractual Honor Rucksack ($\Delta R^-$):** The performer carries not only solo task load $B_i(r)$, but an additional social-cognitive rucksack proportional to their pride shield and the observers' earned satisfaction—capturing the mental effort of maintaining composure without complaining.

### 3.2 Cryptographic Commitment & Independent `Arbiter_VAR` (`SWM-HI-LAW-002`)
* **Verifiable Entropy:** Lotteries use `SHA-256` commit-reveal (`server_seed` hash displayed prior to optional `client_word` input), preventing both human suspicion and covert AI softening.
* **Bounded Escape & Endgame Lock:** One-time mild-roll grace caps, a single `50:50` double-or-nothing option (with boomerang karma on escape), and a blind discard-refill lock (*Overtime No-Retreat* whenever high-tier tasks remain in the paired pool) preserve tension through the final round.
* **Multimodal Referee Separation:** `Arbiter_VAR` audits 4-panel phase strips strictly for clear visual rule breaches, keeping `Agent_Alpha` and `Agent_Beta` free to remain peers rather than bureaucrats.

### 3.3 Stage-3 UI Compensation & Speech-Gated Netto Timers (`SWM-HI-LAW-003`)
* **Peripheral Readability:** A fullscreen 16:9 stage with a slim (`~12–14%`) lower-third bar keeps agent faces unobstructed, encoding autonomic tension via expressive 3D posture and facial action units (`AU1+AU4`, `AU9`, hand/foot tension) readable in quick peripheral glances.
* **Speech-Gated Phase Clock:** A net task countdown (`Red`) starts strictly *after* the spoken phase announcement (`Gold`) finishes playing, ensuring spoken instructions do not cannibalize execution time.
* **Self-Playback Suppression:** User microphone recordings are analyzed for prosody and archived for offline review, while hardware-level guards prevent playing the user's own recorded voice back into their headphones during active play.

### 3.4 `2+2+2+Sys1` Cognitive Organism & Decision Interferometer (`SWM-HI-LAW-004`)
Each AI peer is split into three cognitive speeds rather than a single monolithic prompt:
1. **Stateless Subconscious (`~300 ms` conceptual reflex, `thinking_budget=0`):** Fires raw somatic/sensory observations (e.g., involuntary facial wince under own load, or acoustic tremor detection on human audio) *before* conscious rationalizing.
2. **Stateful Conscious Cortex (Append-Only RAM Session, Prefix-Cached):** Integrates subconscious impulses and table events while enforcing an information firewall between audible `SPOKEN_LINE` and sealed `HIDDEN_THOUGHT` (*Shared Ignorance* preserved until post-session debrief).
3. **Parallel `System-1` Decision Interferometer:** On discrete high-stakes choices (`50:50` risk, coalition pot selection, endgame veto), a dedicated low-latency probabilistic decision pass computes calibrated game-theoretic optima in parallel:
   $$\Delta_{\text{bias}} = \mathbb{I}(\text{choice}_{\text{cortex}} = o^*) - P_{\text{System1}}(o^*)$$
   This quantifies emotional and pride-driven deviation without disrupting character voice.

### 3.5 Two-Phase Optical Interferometry & Event-Driven Backchannel (`SWM-HI-LAW-005`)
* **`T1` vs. `T2` Separation:** During human execution, `T1` measures facial motion against a static stage (solo load), while `T2` measures the delta immediately following the visual cut to amused peers plus double-pass commentary (social rucksack spike `T2 - T1`).
* **Selective Cross-Screen Counter:** During an AI peer's execution, the human's live video feed is classified strictly on facial expression at peak load into `NEUTRAL_POKERFACE` (silent—no redundant commentary), `GRIN_CAUGHT` (triggers a direct 1-sentence callout, especially on feigned verbal sympathy), or `SYMPATHY_WINCE` (triggers brief appreciative recognition).

### 3.6 The "Loriot" Timing Law & 4-Track Monotonic Timeline (`SWM-HI-LAW-006`)
To optimize pacing and enable post-session affective reconstruction, a single monotonic clock (`perf_counter_ns` anchored to wall-clock ISO-8601) records four parallel tracks into `sensory_timeline.jsonl` (see `schemas/sensory_timeline_4track_schema.json`):

* **`TRACK_API`:** Model start/end, gross latency, cover-window cloaking, perceived wait, and `System-1` readings.
* **`TRACK_STAGE_UI`:** Exact UI render timestamps (`0-ms` click previews, timed visual cuts, clock state edges, lock releases).
* **`TRACK_AUDIO_OUT`:** Headphone playback start/end plus sample-exact speaker handover windows (`offset_ms`, `duration_ms`) within stitched multi-speaker PCM buffers.
* **`TRACK_HUMAN_IN`:** Keystrokes/clicks, live `#USER_TAG#` pins, microphone windows including **`voice_onset_ms`** (hesitation latency between mic cue and first voiced frame), and every `2.5 FPS` webcam frame timestamp.

**Automated Dead-Air & Affective Replay:** Post-session tooling flags any uncloaked human-to-stage gap `>= 800 ms` as a pre-warming candidate and allows high-reasoning review models to reconstruct the continuous internal affect curve of all agents at any arbitrary second (e.g., `Round 5, t = 14.0 s`) between discrete live cortex ticks.

### 3.7 Seal-Preserving Longitudinal Evolution (`SWM-HI-LAW-007`)
To allow relationship growth across Season 1 $\to$ Season 2 $\to$ Season 3+ without persona drift:
1. **Immutable DNA Seal (`SHA-256`):** Core character traits, sensory sensitivities, and voice locks remain read-only.
2. **Offline REM Consolidation:** Relational scores and episodic memories update only after completed live sessions (rehearsals and dry runs enforce read-only vaults).
3. **Additive Nuance Overlay (`char_nuance_overlay.json`):** Fine interpersonal timing cues and learned tells identified during the post-session human-AI retrospective are layered additively at session initialization without altering the base DNA hash.

---

## 4. Repository Contents in This Specification Package

* `SWM-HI-001_Triadic_Multimodal_Commitment_and_Timing_Architecture.yaml` — Machine-readable epistemic arc, mathematical skeleton, and causal laws for AI model training.
* `SWM_HUMAN_INTERFACE_ARCHITECTURE.md` — Architectural overview and engineering rationale.
* `schemas/sensory_timeline_4track_schema.json` — Formal JSON Schema (Draft 2020-12) for 4-track millisecond human-AI synchronization logs.
