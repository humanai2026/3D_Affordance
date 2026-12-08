# -*- coding: utf-8 -*-
"""BM-01l Part 1/2 Conscious Controller (`bm01l_part1_anterior_probe_return_v2`) on Frozen `wake_runtime.py v1.1.2` (<=120 LOC).
Anterior ~17cm Barefoot Step-Open + Coupled 21N 600ms 3-Pad Tripod Probe + Pure-Vertical Liftoff & Parallel Return.
"""
import math
from subconscious_core import Servo_PlumbedSpineAndNeck, Servo_UnipedalSphericalPillar, Servo_BilateralArmBalanceOutrigger
from subconscious_atoms import Atom_QuietBipedalReset, Atom_ShiftToSingleSupport, Atom_BlindFootprintReturn
from wake_runtime import ConsciousControllerBase, ConsciousSpindleTarget, CorticalObservation, SubconsciousBus

_cl = lambda v, lo, hi: lo if v < lo else (hi if v > hi else v)
_mju = lambda s: (lambda u: u * u * u * (10.0 + u * (-15.0 + 6.0 * u)))(_cl(s, 0.0, 1.0))


class ConsciousController(ConsciousControllerBase):
    pose, footwear_mode, tier, max_seconds, settle_seconds = "neutral_stand", "barefoot", "baby", 24.0, 0.85
    bound_subconscious_classes = ["Atom_QuietBipedalReset", "Atom_ShiftToSingleSupport", "Atom_BlindFootprintReturn", "Servo_PlumbedSpineAndNeck", "Servo_UnipedalSphericalPillar", "Servo_BilateralArmBalanceOutrigger"]

    def __init__(self, target_step_m: float = 0.174, reach_s: float = 1.25, lower_s: float = 0.95, lift_s: float = 0.60, retract_s: float = 1.35):
        self.step_m, self.reach_s, self.lower_s, self.lift_s, self.retract_s, self.stage, self.t0, self.done_all = float(target_step_m), float(reach_s), float(lower_s), float(lift_s), float(retract_s), "P0", 0.0, False
        self.q_p0, self.q_p1, self.p3_loads = {}, {}, []
        self.sink_k0 = self.ank_trim = self.ank_ry_tr = self.dy_trim = self.lat_trim = self.lift_ex = self.tripod_s = self.max_tripod_s = 0.0
        self.h_touch, self.k_touch, self.h_p4a, self.k_p4a, self.k0_p3, self.dx_g, self.ry_ff = None, None, -0.43, 0.52, 0.22, 0.182, -4.5
        self.probed_dy_m = self.probed_dx_m = self.max_clr_m = self.max_ret_clr_m = self.p4b_graze_n = self.peak_strain = 0.0
        self.sum_l0, self.sum_r0, self.sry_l0, self.sry_r0, self.min_st_r_n, self.ep_id = 0.006, 0.006, 0.015, 0.025, 999.0, "bm01l_part1_anterior_probe_return_v2"

    def setup(self, bus: SubconsciousBus, obs: CorticalObservation) -> None:
        self.ep_id = getattr(bus.tl, "episode_id", self.ep_id)
        bus.bind_carriers(Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar(), Servo_BilateralArmBalanceOutrigger(pole_mode="unipedal", target_abduction_rad=1.10, load_frac_start=0.68))
        bus.set_attention_hz(2.0); bus.trigger_atom(Atom_QuietBipedalReset(phase_label="P0_quiet_bipedal_tare", min_dwell_s=0.90, capture_p0_baseline=True), "P0_quiet_bipedal_tare")

    def _left_spindles(self, obs: CorticalObservation, h_des: float, k_des: float, soft: bool, toe_lift: float = 0.0) -> dict:
        q, bs, dx_now = obs.proprio.qpos, obs.body_schema, float(obs.proprio.left_rel_right_xy_m[0])
        lt, ls, gw = bs["thigh_length_m"], bs["shank_length_m"], bs["leg_mass_kg"] * 9.81
        if obs.soles.left_n < 10.0: self.lat_trim = _cl(self.lat_trim - 0.38 * (self.dx_g - dx_now) * obs.dt_att, -0.10, 0.08)
        ry_des = self.q_p0.get("hip_L_ry", 0.0) + (q["hip_R_ry"] - self.q_p0.get("hip_R_ry", 0.0)) + self.lat_trim - 0.45 * (self.dx_g - dx_now)
        ank_ry = self.sry_l0 + (q["hip_R_ry"] + q["ankle_R_ry"] - self.sry_r0) - q["hip_L_ry"] + self.ank_ry_tr
        ank_rx = self.sum_l0 + 0.002 + (q["hip_R_rx"] + q["knee_R_rx"] + q["ankle_R_rx"] - self.sum_r0) - q["hip_L_rx"] - q["knee_L_rx"] + self.ank_trim - toe_lift
        a_now, b_now = -(q["hip_L_rx"] - self.q_p0.get("hip_L_rx", 0.0)), q["knee_L_rx"] - self.q_p0.get("knee_L_rx", 0.0)
        ff_h, (kp_a, kd_a, kp_k) = -0.82 * gw * (0.267 * lt * math.sin(a_now) + 0.38 * (lt * math.sin(a_now) + 0.52 * ls * math.sin(a_now - b_now))), ((13.0, 1.5, 28.0) if soft else (20.0, 2.0, 42.0))
        return {"hip_L_rx": ConsciousSpindleTarget(h_des, 52.0, 5.0, ff_h), "knee_L_rx": ConsciousSpindleTarget(k_des, kp_k, 3.6, -0.80 * gw * 0.198 * ls * math.sin(a_now - b_now)), "hip_L_ry": ConsciousSpindleTarget(ry_des, 42.0, 4.2, self.ry_ff), "hip_L_rz": ConsciousSpindleTarget(self.q_p0.get("hip_L_rz", 0.0), 22.0, 2.2), "ankle_L_rx": ConsciousSpindleTarget(ank_rx, kp_a, kd_a), "ankle_L_ry": ConsciousSpindleTarget(ank_ry, 11.0, 1.1), "ankle_L_rz": ConsciousSpindleTarget(self.q_p0.get("ankle_L_rz", 0.0), 9.0, 0.9), "mtp_L_rx": ConsciousSpindleTarget(self.q_p0.get("mtp_L_rx", 0.0), 4.5, 0.4)}

    def on_attention_tick(self, obs: CorticalObservation, bus: SubconsciousBus) -> dict:
        self.peak_strain = max(self.peak_strain, float(obs.proprio.peak_strain))
        q, soles, bs = obs.proprio.qpos, obs.soles, obs.body_schema
        dy, dx, clr_l = -float(obs.proprio.left_rel_right_xy_m[1]), float(obs.proprio.left_rel_right_xy_m[0]), float(obs.proprio.ego_clearance_left_m)
        if self.stage == "P0" and obs.subconscious_done:
            self.q_p0, self.dx_g = dict(q), _cl(dx, 0.165, 0.192)
            self.sum_l0, self.sum_r0, self.sry_l0, self.sry_r0 = q["hip_L_rx"] + q["knee_L_rx"] + q["ankle_L_rx"], q["hip_R_rx"] + q["knee_R_rx"] + q["ankle_R_rx"], q["hip_L_ry"] + q["ankle_L_ry"], q["hip_R_ry"] + q["ankle_R_ry"]
            bus.configure_arm_outrigger(True, "R", None, 0.0); bus.set_attention_hz(4.0); bus.trigger_atom(Atom_ShiftToSingleSupport(stance_side="R", shift_duration_s=2.05), "P1_shift_to_right_pillar"); self.stage = "P1"
        elif self.stage == "P1":
            if soles.left_n < 40.0: bus.set_attention_hz(16.0)
            if obs.subconscious_done:
                self.q_p1, self.t0, self.stage, self.ry_ff = dict(q), obs.sim_t, "P2a", _cl(float(bus.bridge.muscle_actual_nm.get("hip_L_ry", -4.5)), -6.5, -3.0)
                bus.clear_atom("P2a_airborne_forward_hover_reach"); bus.set_attention_hz(22.0)
        if self.stage == "P2a":
            dt_p, u = max(0.0, obs.sim_t - self.t0), _mju(max(0.0, obs.sim_t - self.t0) / self.reach_s)
            self.max_clr_m, self.min_st_r_n = max(self.max_clr_m, clr_l), min(self.min_st_r_n, float(soles.right_n))
            h_des, k_des = (1.0 - u) * self.q_p1.get("hip_L_rx", -0.08) + u * (-0.436), (1.0 - u) * self.q_p1.get("knee_L_rx", 0.26) + u * 0.555 + 0.29 * math.sin(math.pi * u)
            bus.configure_pillar("R", None, -0.042 - 0.007 * u, self.q_p0.get("knee_R_rx", 0.01) + 0.015 * u, 1.0); bus.configure_arm_outrigger(True, "R", False, -1.08 * u)
            bus.set_spindle_targets(self._left_spindles(obs, h_des, k_des, False, 0.035 * math.sin(math.pi * u)), ["leg_L_pendulum"])
            if (u >= 0.96 and dy >= 0.142) or (dt_p >= self.reach_s + 0.75 and dy >= 0.132):
                self.t0, self.sink_k0, self.dy_trim, self.stage = obs.sim_t, 0.0, 0.0, "P2b"; bus.clear_atom("P2b_vertical_elevator_touchdown"); bus.set_attention_hz(24.0)
        elif self.stage == "P2b":
            dt_p, s = max(0.0, obs.sim_t - self.t0), _mju(max(0.0, obs.sim_t - self.t0) / self.lower_s)
            self.max_clr_m, self.min_st_r_n = max(self.max_clr_m, clr_l), min(self.min_st_r_n, float(soles.right_n))
            if s >= 0.40 and soles.left_n < 5.0: self.dy_trim = _cl(self.dy_trim - 0.65 * (self.step_m - dy) * obs.dt_att, -0.08, 0.08)
            if soles.left_n < 8.0 and s >= 0.80: self.sink_k0 = _cl(self.sink_k0 + 0.16 * obs.dt_att, 0.0, 0.09)
            h_des, k_des = (1.0 - s) * (-0.436) + s * (-0.256 + self.dy_trim), (1.0 - s) * 0.555 + s * 0.225
            bus.configure_pillar("R", None, -0.049 - 0.007 * s, self.q_p0.get("knee_R_rx", 0.01) + 0.015 + 0.160 * s + self.sink_k0, 1.0); bus.configure_arm_outrigger(True, "R", False, -1.12)
            bus.set_spindle_targets(self._left_spindles(obs, h_des, k_des, s >= 0.55, 0.0), ["leg_L_tactile_feeler"])
            if 0.145 <= dy <= 0.215 and soles.left_n >= 8.0:
                spf = bus.bridge._filt_spindles
                self.h_touch, self.k_touch, self.t0, self.tripod_s, self.stage = (float(spf["hip_L_rx"].q_des) if "hip_L_rx" in spf else h_des), max(0.19, float(spf["knee_L_rx"].q_des) if "knee_L_rx" in spf else k_des), obs.sim_t, 0.0, "P3"
                bus.clear_atom("P3_sustained_600ms_tripod_probe")
        elif self.stage == "P3":
            pads, fn_l = soles.plantar_pads_n, float(soles.left_n)
            hl, bm, bl, f_err = float(pads["heel_L"]), float(pads["ball_medial_L"]), float(pads["ball_lateral_L"]), _cl(21.0 - fn_l, -16.0, 16.0)
            self.p3_loads.append(fn_l); self.min_st_r_n = min(self.min_st_r_n, float(soles.right_n))
            k_new = _cl(self.k_touch - 0.010 * f_err * obs.dt_att, 0.140, 0.320)
            self.h_touch, self.k_touch = _cl(self.h_touch - 0.50 * (k_new - self.k_touch), -0.42, -0.20), k_new
            self.sink_k0 = _cl(self.sink_k0 + 0.015 * f_err * obs.dt_att, -0.04, 0.18)
            if fn_l >= 3.0 and ((hl < 1.5 and (bm + bl) > 1.8) or ((bm + bl) < 1.8 and hl > 2.2)): self.ank_trim = _cl(self.ank_trim + (-0.36 if hl < 1.5 else 0.36) * obs.dt_att, -0.10, 0.10)
            if fn_l >= 3.0 and ((bm < 0.35 and bl > 0.8) or (bl < 0.35 and bm > 0.8)): self.ank_ry_tr = _cl(self.ank_ry_tr + (-0.25 if bm < 0.35 else 0.25) * obs.dt_att, -0.08, 0.08)
            ok = (8.0 <= fn_l <= 38.0) and (hl >= 1.0) and ((bm + bl) >= 1.5) and (bm >= 0.2) and (bl >= 0.2) and (soles.right_n >= 0.85 * bs["w_tot"])
            if ok: self.probed_dy_m, self.probed_dx_m = dy, dx
            self.tripod_s, self.k0_p3 = (self.tripod_s + obs.dt_att) if ok else max(0.0, self.tripod_s - 0.30 * obs.dt_att), self.q_p0.get("knee_R_rx", 0.01) + 0.175 + self.sink_k0
            self.max_tripod_s = max(self.max_tripod_s, self.tripod_s); bus.configure_pillar("R", None, -0.056, self.k0_p3, 1.0); bus.set_spindle_targets(self._left_spindles(obs, self.h_touch, self.k_touch, True, 0.0), ["leg_L_tactile_feeler"])
            if self.tripod_s >= 0.600 and 0.135 <= dy <= 0.220 and 0.130 <= dx <= 0.220:
                self.probed_dy_m, self.probed_dx_m, self.t0, self.lift_ex, self.stage = dy, dx, obs.sim_t, 0.0, "P4a"
                bus.clear_atom("P4a_vertical_unweight_liftoff"); bus.set_attention_hz(22.0)
        elif self.stage == "P4a":
            dt_p, u_l = max(0.0, obs.sim_t - self.t0), _mju(max(0.0, obs.sim_t - self.t0) / self.lift_s)
            self.max_ret_clr_m, self.min_st_r_n = max(self.max_ret_clr_m, clr_l), min(self.min_st_r_n, float(soles.right_n))
            if u_l >= 0.80 and (soles.left_n > 0.0 or clr_l < 0.022): self.lift_ex = _cl(self.lift_ex + 0.36 * obs.dt_att, 0.0, 0.22)
            dk_l, k0_r = 0.34 * u_l + self.lift_ex, (1.0 - u_l) * self.k0_p3 + u_l * (self.q_p0.get("knee_R_rx", 0.01) + 0.025)
            self.h_p4a, self.k_p4a, self.ank_trim, self.ank_ry_tr = self.h_touch - 0.51 * dk_l, self.k_touch + dk_l, self.ank_trim * (1.0 - 0.20 * u_l), self.ank_ry_tr * (1.0 - 0.20 * u_l)
            bus.configure_pillar("R", None, -0.056 + 0.010 * u_l, k0_r, 1.0); bus.configure_arm_outrigger(True, "R", False, -1.12 + 0.32 * u_l)
            bus.set_spindle_targets(self._left_spindles(obs, self.h_p4a, self.k_p4a, False, 0.022 * u_l), ["leg_L_pendulum"])
            if u_l >= 0.90 and soles.left_n == 0.0 and clr_l >= 0.020:
                self.t0, self.p4b_graze_n, self.stage = obs.sim_t, 0.0, "P4b"; bus.clear_atom("P4b_airborne_retract_to_parallel_hover"); bus.set_attention_hz(20.0)
        elif self.stage == "P4b":
            dt_p, w = max(0.0, obs.sim_t - self.t0), _mju(max(0.0, obs.sim_t - self.t0) / self.retract_s)
            self.max_ret_clr_m, self.p4b_graze_n, self.min_st_r_n = max(self.max_ret_clr_m, clr_l), max(self.p4b_graze_n, float(soles.left_n)), min(self.min_st_r_n, float(soles.right_n))
            self.ank_trim, self.ank_ry_tr, self.lat_trim = self.ank_trim * (1.0 - 0.30 * w), self.ank_ry_tr * (1.0 - 0.30 * w), self.lat_trim * (1.0 - 0.20 * w)
            h_des, k_des = (1.0 - w) * self.h_p4a + w * (-0.185), (1.0 - w) * self.k_p4a + w * 0.475 + 0.16 * math.sin(math.pi * w)
            bus.configure_pillar("R", None, -0.046 + 0.004 * w, (1.0 - w) * (self.q_p0.get("knee_R_rx", 0.01) + 0.025) + w * (self.q_p0.get("knee_R_rx", 0.01) + 0.005), 1.0)
            bus.configure_arm_outrigger(True, "R", False, -0.80 * (1.0 - w)); bus.set_spindle_targets(self._left_spindles(obs, h_des, k_des, False, 0.025 * math.sin(math.pi * w)), ["leg_L_pendulum"])
            if w >= 0.98 and soles.left_n == 0.0 and clr_l >= 0.010 and abs(dy) <= 0.048:
                bus.disable_pillar(); bus.set_spindle_targets({}, []); bus.configure_arm_outrigger(True, "R", None, 0.0); bus.set_attention_hz(3.0)
                bus.trigger_atom(Atom_BlindFootprintReturn(stance_side="R"), "P5_blind_footprint_return"); self.stage = "P5"
        elif self.stage == "P5":
            if obs.subconscious_done:
                bus.configure_arm_outrigger(True, "R", True, 0.0); bus.set_attention_hz(2.0)
                bus.trigger_atom(Atom_QuietBipedalReset(phase_label="P6_final_parallel_50_50_stand", min_dwell_s=1.10, is_final_stand=True), "P6_final_parallel_50_50_stand"); self.stage = "P6"
        elif self.stage == "P6":
            bus.set_attention_hz(2.0)
            if obs.subconscious_done and abs(q.get("sh_L_ry", 0.0)) <= 0.26 and abs(q.get("sh_R_ry", 0.0)) <= 0.26: self.done_all = True; bus.request_finish()
        return {"stage": self.stage, "att_hz": round(obs.attention_hz, 1), "dy_cm": round(100.0 * dy, 1), "dx_cm": round(100.0 * dx, 1), "tripod_s": round(self.max_tripod_s, 3)}

    def summarize_key_metrics(self, bus: SubconsciousBus, obs: CorticalObservation) -> dict:
        p, s = obs.proprio, obs.soles
        return {"probed_forward_step_dy_m": round(self.probed_dy_m, 4), "probed_lateral_lane_dx_m": round(self.probed_dx_m, 4), "final_parallel_dy_m": round(-float(p.left_rel_right_xy_m[1]), 4), "final_parallel_dx_m": round(float(p.left_rel_right_xy_m[0]), 4), "max_p2_swing_clearance_m": round(self.max_clr_m, 4), "max_p4_retract_clearance_m": round(self.max_ret_clr_m, 4), "p4b_max_graze_n": round(self.p4b_graze_n, 2), "tripod_flush_dwell_s": round(self.max_tripod_s, 4), "final_left_sole_n": round(float(s.left_n), 2), "final_right_sole_n": round(float(s.right_n), 2), "final_force_diff_n": round(abs(float(s.left_n) - float(s.right_n)), 2), "min_stance_right_sole_n": round(self.min_st_r_n if self.min_st_r_n < 900.0 else 0.0, 2)}

    def evaluate_custom_gates(self, bus: SubconsciousBus, obs: CorticalObservation) -> dict:
        m, pads, q = self.summarize_key_metrics(bus, obs), obs.soles.plantar_pads_n, obs.proprio.qpos
        return {"G1_all_phases_P0_to_P6_done": bool(self.done_all), "G2_forward_swing_clearance_ge_25mm": m["max_p2_swing_clearance_m"] >= 0.025, "G3_sustained_600ms_3pad_tripod_probe": m["tripod_flush_dwell_s"] >= 0.600, "G4_probed_forward_step_in_135_to_220mm": 0.135 <= m["probed_forward_step_dy_m"] <= 0.220, "G5_probed_lateral_lane_in_130_to_220mm": 0.130 <= m["probed_lateral_lane_dx_m"] <= 0.220, "G6_clean_unweight_and_airborne_retract_ge_20mm": (m["max_p4_retract_clearance_m"] >= 0.020) and (m["p4b_max_graze_n"] < 1.0), "G7_returned_parallel_50_50_stand_and_arms_stowed": (abs(m["final_parallel_dy_m"]) <= 0.048) and (0.130 <= m["final_parallel_dx_m"] <= 0.225) and (m["final_force_diff_n"] <= 24.0) and (float(pads["heel_R"]) >= 35.0) and (float(pads["heel_L"]) >= 35.0) and (abs(q.get("sh_L_ry", 0.0)) <= 0.28), "G8_hill_strain_below_095_anschlag_lila": self.peak_strain < 0.95}

    def evaluate_plantar_qualia(self, bus: SubconsciousBus, obs: CorticalObservation) -> dict:
        return {"episode_id": self.ep_id, "footwear_mode": "barefoot", "primary_qualia_id": "FEEL_PLANTAR_FULL_SOLE_TRIPOD_FLUSH_001", "qualia_confirmed": self.max_tripod_s >= 0.600, "max_tripod_flush_dwell_s": round(self.max_tripod_s, 4), "p3_mean_feeler_load_n": round(sum(self.p3_loads) / max(1, len(self.p3_loads)), 2), "probed_step_xy_m": [round(self.probed_dx_m, 4), round(self.probed_dy_m, 4)], "final_plantar_pads_n": {k: round(float(v), 2) for k, v in obs.soles.plantar_pads_n.items()}}
