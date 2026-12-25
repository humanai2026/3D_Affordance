"""Wake-11 Conscious Controller (W2a Repair 2): BM-01n 4-Step Barefoot Trapezoid Walk v4.

Eliminates the redundant post-walk Atom_QuietBipedalReset that snapped closed-chain
hip_rz/knee_rx toward t=0 p0_baseline at f2260 (causing the 40 ms thigh flash and
0.9606 slip). Trusts Atom_BipedalStepAdvance's native P5_quiet_baby_stand_0nm_arms
arrival and terminates cleanly upon Step-4 completion.
"""
from typing import Any, Dict, List, Optional
from subconscious_atoms import Atom_BipedalStepAdvance, summarize_step_advance_audit
from subconscious_core import (
    Servo_BilateralArmBalanceOutrigger,
    Servo_PlumbedSpineAndNeck,
    Servo_UnipedalSphericalPillar,
)
from wake_runtime import ConsciousControllerBase, CorticalObservation, SubconsciousBus


class ConsciousController(ConsciousControllerBase):
    pose: str = "neutral_stand"
    footwear_mode: str = "barefoot"
    tier: str = "baby"
    max_seconds: float = 110.0
    settle_seconds: float = 0.85
    bound_subconscious_classes: List[str] = [
        "Servo_PlumbedSpineAndNeck",
        "Servo_UnipedalSphericalPillar",
        "Servo_BilateralArmBalanceOutrigger",
        "Atom_BipedalStepAdvance",
    ]

    def __init__(self) -> None:
        super().__init__()
        self._target_steps: int = 4
        self._stage_idx: int = 0
        self._lead_history: List[str] = []
        self._step_chords_m: List[float] = []
        self._cum_ego_walk_m: float = 0.0
        self._last_step_audit: Dict[str, Any] = {}
        self._walk_done: bool = False
        self._peak_slip: float = 0.0
        self._peak_strain: float = 0.0
        self._peak_vigilance: float = 0.0
        self._peak_stress: float = 0.0
        self._ball_wave_samples: int = 0
        self._tripod_contact_samples: int = 0

    def _make_step_atom(self, *, chain: bool) -> Atom_BipedalStepAdvance:
        return Atom_BipedalStepAdvance(
            step_side="auto", assist_mode="auto_economy", step_length_m=0.160,
            lateral_lane_m=0.176, checkpoint_dwell_s=0.50, tripod_open_dwell_s=0.55,
            tripod_close_dwell_s=0.20, chain_continuation=chain,
        )

    def _read_live_ego_walk_m(self, bus: SubconsciousBus) -> float:
        audit = summarize_step_advance_audit(bus.ctx)
        d_ctx = float(bus.ctx.get("euclidean_ego_walk_m", 0.0) or 0.0)
        d_aud = float(audit.get("euclidean_ego_distance_m", 0.0) or 0.0)
        odo = bus.ctx.get("ego_odometry", {})
        d_odo = float(odo.get("euclidean_ego_distance_m", 0.0) or 0.0) if isinstance(odo, dict) else 0.0
        return max(self._cum_ego_walk_m, d_ctx, d_aud, d_odo)

    def setup(self, bus: SubconsciousBus, obs: CorticalObservation) -> None:
        bus.set_attention_hz(2.0)
        bus.set_spindle_targets({}, relaxed_zones=[])
        bus.set_conscious_delta_nm({})
        bus.bind_carriers(
            spine_servo=Servo_PlumbedSpineAndNeck(),
            pillar_servo=Servo_UnipedalSphericalPillar(),
            arm_servo=Servo_BilateralArmBalanceOutrigger(),
        )
        self._stage_idx = 1
        bus.trigger_atom(self._make_step_atom(chain=False), phase_label="P1_step1_advance_L")

    def on_attention_tick(self, obs: CorticalObservation, bus: SubconsciousBus) -> Optional[Dict[str, Any]]:
        self._peak_slip = max(self._peak_slip, float(obs.soles.peak_slip_ratio))
        self._peak_strain = max(self._peak_strain, float(obs.proprio.peak_strain))
        self._peak_vigilance = max(self._peak_vigilance, float(obs.vigilance_level))
        self._peak_stress = max(self._peak_stress, float(obs.boundary_stress))

        pp = obs.soles.plantar_pads_n
        for side in ("L", "R"):
            if (
                float(pp.get(f"heel_{side}", 0.0)) >= 1.0
                and float(pp.get(f"ball_medial_{side}", 0.0)) >= 0.2
                and float(pp.get(f"ball_lateral_{side}", 0.0)) >= 0.2
            ):
                self._tripod_contact_samples += 1
        if float(obs.soles.ball_ratio_left) >= 0.65 or float(obs.soles.ball_ratio_right) >= 0.65:
            self._ball_wave_samples += 1

        if obs.subconscious_done and not self._walk_done:
            if 1 <= self._stage_idx <= self._target_steps:
                step_audit = dict(summarize_step_advance_audit(bus.ctx))
                self._last_step_audit = step_audit
                prev_d = self._cum_ego_walk_m
                new_d = max(
                    prev_d,
                    float(bus.ctx.get("euclidean_ego_walk_m", 0.0) or 0.0),
                    float(step_audit.get("euclidean_ego_distance_m", 0.0) or 0.0),
                )
                chord_m = float(step_audit.get("euclidean_step_chord_m", 0.0) or 0.0)
                if chord_m <= 1e-4 and new_d > prev_d:
                    chord_m = new_d - prev_d
                self._cum_ego_walk_m = new_d
                self._step_chords_m.append(round(chord_m, 4))
                self._lead_history.append(str(bus.ctx.get("last_step_lead_side", "?")))

                if self._stage_idx < self._target_steps:
                    self._stage_idx += 1
                    exp_side = "R" if (self._stage_idx % 2 == 0) else "L"
                    bus.trigger_atom(
                        self._make_step_atom(chain=True),
                        phase_label=f"P{self._stage_idx}_step{self._stage_idx}_advance_{exp_side}",
                    )
                else:
                    self._walk_done = True
                    bus.request_finish()

        live_walk_m = self._read_live_ego_walk_m(bus)
        self._cum_ego_walk_m = max(self._cum_ego_walk_m, live_walk_m)
        return {
            "stage_idx": int(self._stage_idx),
            "steps_completed": int(bus.ctx.get("bipedal_steps_completed", 0)),
            "lead_history": list(self._lead_history),
            "euclidean_ego_walk_m": round(self._cum_ego_walk_m, 4),
            "effective_att_hz": round(float(obs.attention_hz), 3),
            "vigilance_level": round(float(obs.vigilance_level), 4),
        }

    def evaluate_custom_gates(self, bus: SubconsciousBus, obs: CorticalObservation) -> Dict[str, bool]:
        steps_done = int(bus.ctx.get("bipedal_steps_completed", 0))
        walk_m = self._read_live_ego_walk_m(bus)
        force_diff_n = abs(float(obs.soles.left_n) - float(obs.soles.right_n))
        step_audit_ok = bool(self._last_step_audit.get("all_step_advance_gates_pass", False))
        return {
            "completed_4_bipedal_steps": steps_done == 4,
            "alternating_l_r_l_r_sequence": self._lead_history == ["L", "R", "L", "R"],
            "euclidean_ego_walk_corridor": 0.48 <= walk_m <= 0.80,
            "final_bipedal_force_symmetry": force_diff_n <= 30.0 and float(obs.soles.total_n) >= 540.0,
            "final_quiet_stand_reached": self._walk_done and self._stage_idx == 4 and step_audit_ok,
        }

    def evaluate_plantar_qualia(self, bus: SubconsciousBus, obs: CorticalObservation) -> Optional[Dict[str, Any]]:
        walk_m = self._read_live_ego_walk_m(bus)
        audit_snap = self._last_step_audit if self._last_step_audit else summarize_step_advance_audit(bus.ctx)
        return {
            "qualia_ids": ["FEEL_PLANTAR_FULL_SOLE_TRIPOD_FLUSH_001", "FEEL_PLANTAR_DIAGONAL_ROLL_TRANSFER_001"],
            "footwear_mode": str(obs.soles.footwear_mode),
            "tripod_contact_cortical_samples": int(self._tripod_contact_samples),
            "forefoot_roll_cortical_samples": int(self._ball_wave_samples),
            "steps_completed": int(bus.ctx.get("bipedal_steps_completed", 0)),
            "lead_sequence": list(self._lead_history),
            "euclidean_ego_walk_m": round(walk_m, 4),
            "step_chords_m": list(self._step_chords_m),
            "subconscious_step_advance_audit": audit_snap,
        }

    def summarize_key_metrics(self, bus: SubconsciousBus, obs: CorticalObservation) -> Dict[str, Any]:
        walk_m = self._read_live_ego_walk_m(bus)
        att_cycles = int(getattr(bus.bridge, "cum_attention_cycles", 0))
        phys_steps = int(getattr(bus.bridge, "ep_stats", {}).get("total_phys_steps", 0))
        dur_s = max(1e-3, phys_steps * float(getattr(bus.bridge, "dt_phys", 0.001)))
        mean_att_hz = att_cycles / dur_s if phys_steps > 0 else float(obs.base_attention_hz)
        reserve_frac = max(0.0, 1.0 - max(self._peak_slip / 0.95, self._peak_strain / 0.95))
        return {
            "bipedal_steps_completed": int(bus.ctx.get("bipedal_steps_completed", 0)),
            "lead_sequence": list(self._lead_history),
            "euclidean_ego_walk_m": round(walk_m, 4),
            "step_chords_m": list(self._step_chords_m),
            "final_force_diff_n": round(abs(float(obs.soles.left_n) - float(obs.soles.right_n)), 3),
            "peak_slip_observed_2hz": round(self._peak_slip, 4),
            "peak_strain_observed_2hz": round(self._peak_strain, 4),
            "effortlessness_index": {
                "base_attention_hz": round(float(obs.base_attention_hz), 3),
                "mean_attention_hz_est": round(mean_att_hz, 3),
                "vigilance_overhead_hz": round(max(0.0, mean_att_hz - float(obs.base_attention_hz)), 3),
                "wake_attention_cycles": att_cycles,
                "cortical_cycles_per_meter": round(att_cycles / max(0.05, walk_m), 2),
                "peak_vigilance_level": round(self._peak_vigilance, 4),
                "peak_boundary_stress": round(self._peak_stress, 4),
                "biomechanical_reserve_frac": round(reserve_frac, 4),
            },
        }
