"""Wake-11 BM-02d Part 1: 2D Static Plantar Clutch Bite Point (v2 — Repair 1/2).

Preserves the proven P3..P6 static 2D bite-point and CoM-locked ascent chain from
static_clutch_v1 (p3_mean_heel_n = 23.66 N, p3_bite_dwell_s = 1.092 s, 91.96% ball share,
0.02 mm clearance, 0 muscle sign flips, 0.34 N final stand) while overdamping the P2
sagittal approach (T_glide = 4.40 s, 0.05*s_f arm trim, 200 Hz kd_ankle=10.6 / kd_knee=8.6,
fulcrum-tapered 76 Ns/m viscous braking, and 13.0/11.5 N P2 heel_min guards) to eliminate
the transient 2-frame 0.0 N left-heel force touch at f226.
"""

import math
from typing import Any, Dict, List, Optional, Tuple

from subconscious_atoms import (
    Atom_BilateralBarefootSquat,
    Atom_QuietBipedalReset,
    summarize_squat_audit,
)
from subconscious_core import Servo_PlumbedSpineAndNeck, clamp, min_jerk_unit
from wake_runtime import (
    ConsciousControllerBase,
    ConsciousSpindleTarget,
    CorticalObservation,
    SubconsciousBus,
)

_LEG_GAINS: Dict[str, Tuple[float, float]] = {
    "hip_L_rx": (57.0, 6.8), "hip_R_rx": (57.0, 6.8),
    "hip_L_ry": (56.0, 5.8), "hip_R_ry": (56.0, 5.8),
    "hip_L_rz": (36.0, 3.8), "hip_R_rz": (36.0, 3.8),
    "knee_L_rx": (57.0, 8.6), "knee_R_rx": (57.0, 8.6),
    "ankle_L_rx": (57.0, 10.6), "ankle_R_rx": (57.0, 10.6),
    "ankle_L_ry": (53.0, 5.5), "ankle_R_ry": (53.0, 5.5),
    "ankle_L_rz": (28.0, 3.0), "ankle_R_rz": (28.0, 3.0),
    "mtp_L_rx": (14.0, 1.2), "mtp_R_rx": (14.0, 1.2),
}
_ARM_GAINS: Dict[str, Tuple[float, float]] = {
    "sh_L_rx": (28.0, 3.0), "sh_R_rx": (28.0, 3.0),
    "sh_L_ry": (16.0, 1.8), "sh_R_ry": (16.0, 1.8),
    "elbow_L_flex": (14.0, 1.5), "elbow_R_flex": (14.0, 1.5),
}
_RELAXED_CLUTCH_ZONES: List[str] = ["wrists_forearms"]


class ConsciousController(ConsciousControllerBase):
    pose: str = "neutral_stand"
    footwear_mode: str = "barefoot"
    tier: str = "baby"
    max_seconds: float = 27.5
    settle_seconds: float = 0.85
    bound_subconscious_classes: List[str] = [
        "Servo_PlumbedSpineAndNeck",
        "Atom_BilateralBarefootSquat",
        "Atom_QuietBipedalReset",
    ]

    def __init__(self) -> None:
        super().__init__()
        self._phase: str = "init"
        self._phase_t0: float = 0.0
        self._last_sim_t: float = 0.0
        self._q_upright0: Dict[str, float] = {}
        self._q_eq_upright0: Dict[str, float] = {}
        self._cy_upright0: float = 0.0
        self._pelv_upright0: float = 0.0
        self._upright_eq_captured: bool = False
        self._q_eq0: Dict[str, float] = {}
        self._q_p4_act: Dict[str, float] = {}
        self._q_reground_eq: Dict[str, float] = {}
        self._cy_p4: float = 0.0
        self._pelv_p4: float = 0.065
        self._prev_cy_ref_p5: float = 0.0
        self._pelv_pitch0: float = 0.065
        self._cx0: float = 0.0
        self._cy0: float = 0.0
        self._glide_tau_s: float = 0.0
        self._d_cy_nom: float = 0.0
        self._d_cy_trim: float = 0.0
        self._d_cy_target: float = 0.0
        self._d_cy_exit_p3: float = 0.0
        self._still_dwell_s: float = 0.0
        self._bite_lock_dwell_s: float = 0.0
        self._p3_bite_dwell_s: float = 0.0
        self._total_bite_dwell_s: float = 0.0
        self._reground_dwell_s: float = 0.0
        self._handoff_ok: bool = False
        self._stillness_ok: bool = False
        self._heels_regrounded_ok: bool = False
        self._finished_ok: bool = False
        self._squat_audit_snap: Dict[str, Any] = {}
        self.stats: Dict[str, Any] = {}

    def setup(self, bus: SubconsciousBus, obs: CorticalObservation) -> None:
        self._q_upright0 = {k: float(v) for k, v in obs.proprio.qpos.items()}
        act_f = obs.proprio.act_force or {}
        for k, (kp, _) in list(_LEG_GAINS.items()) + list(_ARM_GAINS.items()):
            q0 = float(self._q_upright0.get(k, 0.0))
            tau0 = clamp(float(act_f.get(k, 0.0)), -35.0, 35.0)
            self._q_eq_upright0[k] = q0 + tau0 / kp
        self._cy_upright0 = float(obs.balance.com_rel_midfoot_xy[1])
        self._pelv_upright0 = float(obs.balance.pelvis_pitch_rad)
        self._last_sim_t = float(obs.sim_t)

        self.stats = {
            "min_dy_glide_m": 0.0,
            "min_heel_mean_n": 999.0,
            "min_single_heel_n": 999.0,
            "liftoff_breach_s": 0.0,
            "max_clr_m": 0.0,
            "max_abs_cx_conscious_m": 0.0,
            "max_abs_ankle_ry_rad": 0.0,
            "max_mtp_rx_rad": -9.0,
            "max_strain": 0.0,
            "max_slip": 0.0,
            "p3_samples": 0,
            "p3_heel_mean_sum": 0.0,
            "p3_ball_share_sum": 0.0,
            "p3_toe_share_sum": 0.0,
            "met_ball_share_at_bite": 0.0,
            "max_ball_ratio_min": 0.0,
        }

        bus.set_attention_hz(2.0)
        bus.set_spindle_targets({}, relaxed_zones=[])
        bus.set_conscious_delta_nm({})
        bus.bind_carriers(spine_servo=Servo_PlumbedSpineAndNeck())
        self._phase = "P0_subconscious_dipole_squat"
        self._phase_t0 = float(obs.sim_t)
        bus.trigger_atom(
            Atom_BilateralBarefootSquat(
                assist_mode="arm_counterbalance",
                return_to_stand=False,
                delta_knee_target_rad=0.64,
                shoulder_fwd_target_rad=-1.33,
                chair_hip_lean_rad=0.066,
                descent_duration_s=3.2,
                hold_duration_s=1.6,
            ),
            phase_label=self._phase,
        )

    def _latch_pure_spring_equilibrium(
        self, bus: SubconsciousBus, obs: CorticalObservation
    ) -> None:
        handoff = dict(bus.ctx.get("handoff", {}) or {})
        last_cmd = dict(handoff.get("last_cmd_nm", {}) or {})
        sp_handoff = dict(handoff.get("spindle_q_des", {}) or {})
        live_mus = dict(getattr(bus.bridge, "muscle_actual_nm", {}) or {})
        self._q_eq0 = {}
        for k, (kp, _) in list(_LEG_GAINS.items()) + list(_ARM_GAINS.items()):
            q_now = float(obs.proprio.qpos.get(k, 0.0))
            if k in live_mus:
                tau_k = clamp(float(live_mus[k]), -130.0, 130.0)
                self._q_eq0[k] = q_now + tau_k / kp
            elif k in sp_handoff:
                self._q_eq0[k] = float(sp_handoff[k])
            else:
                tau_k = clamp(float(last_cmd.get(k, 0.0)), -130.0, 130.0)
                self._q_eq0[k] = q_now + tau_k / kp
        self._cx0 = float(obs.balance.com_rel_midfoot_xy[0])
        self._cy0 = float(obs.balance.com_rel_midfoot_xy[1])
        self._pelv_pitch0 = float(obs.balance.pelvis_pitch_rad)
        self._glide_tau_s = 0.0
        self._d_cy_nom = 0.0
        self._d_cy_trim = 0.0
        self._d_cy_target = 0.0
        self._still_dwell_s = 0.0
        self._handoff_ok = (
            handoff.get("handoff_type") == "bilateral_squat_bottom_hold_node"
            or len(self._q_eq0) == 22
        )
        self._squat_audit_snap = dict(summarize_squat_audit(bus.ctx) or {})

    def _compute_live_sagittal_jacobian(
        self, obs: CorticalObservation
    ) -> Tuple[float, float, float]:
        bs = obs.body_schema
        m_tot = max(40.0, float(bs.get("total_mass_kg", 60.0)))
        m_sh = 2.0 * float(bs.get("shank_mass_kg", 2.8))
        m_th = 2.0 * float(bs.get("thigh_mass_kg", 6.3))
        m_hat_arm = float(bs.get("hat_mass_kg", 34.0)) + 2.0 * float(bs.get("arm_mass_kg", 3.0))
        l_sh = float(bs.get("shank_length_m", 0.41))
        l_th = float(bs.get("thigh_length_m", 0.42))
        l_hat = 0.32

        q_ank = 0.5 * (
            float(obs.proprio.qpos.get("ankle_L_rx", -0.33))
            + float(obs.proprio.qpos.get("ankle_R_rx", -0.33))
        )
        q_knee = 0.5 * (
            float(obs.proprio.qpos.get("knee_L_rx", 0.65))
            + float(obs.proprio.qpos.get("knee_R_rx", 0.65))
        )
        th_sh = -q_ank
        th_th = -q_ank - q_knee
        th_tr = float(obs.balance.pelvis_pitch_rad)

        j_hip = (m_hat_arm * l_hat * math.cos(th_tr)) / m_tot
        j_knee = j_hip + ((0.5 * m_th + m_hat_arm) * l_th * math.cos(th_th)) / m_tot
        j_ank = j_knee + ((0.5 * m_sh + m_th + m_hat_arm) * l_sh * math.cos(th_sh)) / m_tot
        return (
            clamp(j_ank, 0.55, 1.05),
            clamp(j_knee, 0.30, 0.78),
            clamp(j_hip, 0.12, 0.36),
        )

    def _compute_frontal_truss(
        self,
        obs: CorticalObservation,
        vx_mid: float,
        x_ref: float = 0.0,
        gain_scale: float = 1.0,
    ) -> Tuple[float, float, float, float]:
        cx = float(obs.balance.com_rel_midfoot_xy[0])
        pry = float(obs.balance.pelvis_roll_rad)
        om_y = float(obs.balance.pelvis_omega[1])
        fn_L = float(obs.soles.left_n)
        fn_R = float(obs.soles.right_n)
        fn_tot = max(200.0, float(obs.soles.total_n))

        ex = cx - x_ref
        dq_hip_ry = gain_scale * clamp(-(3.20 * ex + 0.95 * vx_mid), -0.14, 0.14)
        w_L = clamp(fn_L / 294.3, 0.25, 1.35)
        w_R = clamp(fn_R / 294.3, 0.25, 1.35)
        dq_ank_ry_L = gain_scale * clamp(w_L * (1.60 * ex + 0.48 * vx_mid), -0.065, 0.065)
        dq_ank_ry_R = gain_scale * clamp(w_R * (1.60 * ex + 0.48 * vx_mid), -0.065, 0.065)

        x_cop_des = clamp(2.15 * ex + 0.62 * vx_mid, -0.062, 0.062)
        x_cop_meas = 0.095 * (fn_L - fn_R) / fn_tot
        dk_lat = gain_scale * clamp(
            1.85 * ex + 0.52 * vx_mid + 0.85 * (x_cop_des - x_cop_meas) + 0.45 * pry + 0.06 * om_y,
            -0.095,
            0.095,
        )
        return dq_hip_ry, dq_ank_ry_L, dq_ank_ry_R, dk_lat

    def _build_2d_clutch_spindles(
        self,
        obs: CorticalObservation,
        d_cy_now: float,
        d_cy_target: float,
        vx_mid: float,
        vy_mid: float,
        vy_ref: float,
        x_ref: float = 0.0,
        apply_frontal: bool = True,
    ) -> Dict[str, ConsciousSpindleTarget]:
        w_leg = 0.5 * float(obs.body_schema.get("w_tot", 588.6))
        fwd_target_m = clamp(-d_cy_target, 0.0, 0.064)
        s_f = clamp(fwd_target_m / 0.058, 0.0, 1.10)

        pp = obs.soles.plantar_pads_n
        heel_min = min(
            float(pp.get("heel_L", obs.soles.pads_n.get("heel_L", 0.0))),
            float(pp.get("heel_R", obs.soles.pads_n.get("heel_R", 0.0))),
        )

        # 1. Flexed-knee sagittal pure-spring equilibrium shift (~35 deg flexed knees)
        dq_ank_ff = -0.046 * s_f + (w_leg * fwd_target_m) / 57.0
        dq_knee_ff = -0.080 * s_f + (0.71 * w_leg * fwd_target_m) / 57.0
        dq_hip_ff = +0.116 * s_f + (0.045 * w_leg * fwd_target_m) / 57.0

        # 2. Overdamped closed-loop 3-joint Jacobian-Transpose CoM & Pelvis-Pitch Stabilizer
        j_ank, j_knee, j_hip = self._compute_live_sagittal_jacobian(obs)
        err_cy = d_cy_now - d_cy_target
        vy_ref_eff = vy_ref * clamp((heel_min - 18.0) / 27.0, 0.0, 1.0) if vy_ref < 0.0 else vy_ref
        err_vy = clamp(vy_mid - vy_ref_eff, -0.16, 0.16)
        f_y_bal = clamp(-430.0 * err_cy - 76.0 * err_vy, -34.0, 34.0)

        pelv_ref = self._pelv_pitch0 + 0.008 * s_f
        err_pelv = clamp(float(obs.balance.pelvis_pitch_rad) - pelv_ref, -0.25, 0.25)
        tau_pelv = 52.0 * err_pelv

        # 3. Frontal 4-Bar + Pitch-Neutral Differential Knee-Length Stabilizer
        if apply_frontal:
            dq_hip_ry, dq_ank_ry_L, dq_ank_ry_R, dk_lat = self._compute_frontal_truss(
                obs, vx_mid, x_ref=x_ref, gain_scale=1.0
            )
        else:
            dq_hip_ry, dq_ank_ry_L, dq_ank_ry_R, dk_lat = 0.0, 0.0, 0.0, 0.0
        dk_L, dk_R = -dk_lat, dk_lat

        targets: Dict[str, ConsciousSpindleTarget] = {}
        for k, (kp, kd) in _LEG_GAINS.items():
            q_eq = self._q_eq0[k]
            kp_eff = kp
            if k == "ankle_L_rx":
                q_eq += dq_ank_ff + (j_ank * f_y_bal) / kp - 0.50 * dk_L
            elif k == "ankle_R_rx":
                q_eq += dq_ank_ff + (j_ank * f_y_bal) / kp - 0.50 * dk_R
            elif k == "knee_L_rx":
                q_eq += dq_knee_ff + (j_knee * f_y_bal) / kp + dk_L
            elif k == "knee_R_rx":
                q_eq += dq_knee_ff + (j_knee * f_y_bal) / kp + dk_R
            elif k == "hip_L_rx":
                q_eq += dq_hip_ff + (j_hip * f_y_bal + tau_pelv) / kp - 0.50 * dk_L
            elif k == "hip_R_rx":
                q_eq += dq_hip_ff + (j_hip * f_y_bal + tau_pelv) / kp - 0.50 * dk_R
            elif k in ("hip_L_ry", "hip_R_ry"):
                q_eq += dq_hip_ry
            elif k == "ankle_L_ry":
                q_eq += dq_ank_ry_L
            elif k == "ankle_R_ry":
                q_eq += dq_ank_ry_R
            elif k in ("mtp_L_rx", "mtp_R_rx"):
                u_toe = clamp(s_f, 0.0, 1.0)
                q_eq = (1.0 - u_toe) * self._q_eq0[k]
                kp_eff = 14.0 - 3.0 * u_toe
            targets[k] = ConsciousSpindleTarget(q_des=q_eq, kp=kp_eff, kd=kd, ff_nm=0.0)

        for k, (kp, kd) in _ARM_GAINS.items():
            q_eq_arm = self._q_eq0[k]
            if k in ("sh_L_rx", "sh_R_rx"):
                q_eq_arm -= 0.05 * s_f + (0.55 * s_f) / kp
            targets[k] = ConsciousSpindleTarget(q_des=q_eq_arm, kp=kp, kd=kd, ff_nm=0.0)
        return targets

    def _build_p5_ascent_spindles(
        self,
        obs: CorticalObservation,
        t_el: float,
        dt: float,
        vx_mid: float,
        vy_mid: float,
    ) -> Tuple[Dict[str, ConsciousSpindleTarget], float]:
        q = obs.proprio.qpos
        cy = float(obs.balance.com_rel_midfoot_xy[1])
        u_s = clamp(t_el / 3.60, 0.0, 1.0)
        s = min_jerk_unit(u_s)

        q_p4_kL = float(self._q_p4_act.get("knee_L_rx", 0.65))
        q_p4_kR = float(self._q_p4_act.get("knee_R_rx", 0.65))
        q_up_kL = float(self._q_upright0.get("knee_L_rx", 0.05))
        q_up_kR = float(self._q_upright0.get("knee_R_rx", 0.05))
        q_now_kL = float(q.get("knee_L_rx", q_p4_kL))
        q_now_kR = float(q.get("knee_R_rx", q_p4_kR))

        q_p4_k_mean = 0.5 * (q_p4_kL + q_p4_kR)
        q_up_k_mean = 0.5 * (q_up_kL + q_up_kR)
        q_now_k_mean = 0.5 * (q_now_kL + q_now_kR)
        u_k_act = clamp((q_p4_k_mean - q_now_k_mean) / max(0.18, q_p4_k_mean - q_up_k_mean), 0.0, 1.0)

        q_ref_kL = (1.0 - s) * q_p4_kL + s * q_up_kL
        q_ref_kR = (1.0 - s) * q_p4_kR + s * q_up_kR
        lift_bell = -0.14 * math.sin(math.pi * s)
        dq_lift_L = clamp(1.30 * (q_ref_kL - q_now_kL) + lift_bell, -0.40, 0.08)
        dq_lift_R = clamp(1.30 * (q_ref_kR - q_now_kR) + lift_bell, -0.40, 0.08)

        u_post = clamp(0.15 * s + 0.85 * u_k_act, 0.0, 1.0)
        u_arm = clamp(min(s, u_k_act) if u_k_act < 0.88 else max(u_k_act, s), 0.0, 1.0)

        cy_ref = (1.0 - u_post) * self._cy_p4 + u_post * self._cy_upright0
        vy_ref = clamp((cy_ref - self._prev_cy_ref_p5) / max(0.001, dt), -0.04, 0.04)
        self._prev_cy_ref_p5 = cy_ref
        pelv_ref = (1.0 - u_post) * self._pelv_p4 + u_post * self._pelv_upright0

        j_ank, j_knee, j_hip = self._compute_live_sagittal_jacobian(obs)
        f_y_bal = clamp(-430.0 * (cy - cy_ref) - 64.0 * clamp(vy_mid - vy_ref, -0.16, 0.16), -34.0, 34.0)
        tau_pelv = 52.0 * clamp(float(obs.balance.pelvis_pitch_rad) - pelv_ref, -0.25, 0.25)

        dq_hip_ry, dq_ank_ry_L, dq_ank_ry_R, dk_lat = self._compute_frontal_truss(
            obs, vx_mid, x_ref=0.0, gain_scale=(1.0 - 0.35 * u_post)
        )
        dk_L, dk_R = -dk_lat, dk_lat

        targets: Dict[str, ConsciousSpindleTarget] = {}
        for k, (kp, kd) in _LEG_GAINS.items():
            q_base = (1.0 - u_post) * self._q_reground_eq[k] + u_post * self._q_eq_upright0.get(k, 0.0)
            if k == "ankle_L_rx":
                q_base += (j_ank * f_y_bal) / kp - 0.50 * dk_L
            elif k == "ankle_R_rx":
                q_base += (j_ank * f_y_bal) / kp - 0.50 * dk_R
            elif k == "knee_L_rx":
                q_base = (1.0 - u_k_act) * self._q_reground_eq[k] + u_k_act * self._q_eq_upright0.get(k, 0.0)
                q_base += dq_lift_L + (j_knee * f_y_bal) / kp + dk_L
            elif k == "knee_R_rx":
                q_base = (1.0 - u_k_act) * self._q_reground_eq[k] + u_k_act * self._q_eq_upright0.get(k, 0.0)
                q_base += dq_lift_R + (j_knee * f_y_bal) / kp + dk_R
            elif k == "hip_L_rx":
                q_base += (j_hip * f_y_bal + tau_pelv) / kp - 0.50 * dk_L
            elif k == "hip_R_rx":
                q_base += (j_hip * f_y_bal + tau_pelv) / kp - 0.50 * dk_R
            elif k in ("hip_L_ry", "hip_R_ry"):
                q_base += dq_hip_ry
            elif k == "ankle_L_ry":
                q_base += dq_ank_ry_L
            elif k == "ankle_R_ry":
                q_base += dq_ank_ry_R
            targets[k] = ConsciousSpindleTarget(q_des=q_base, kp=kp, kd=kd, ff_nm=0.0)

        for k, (kp, kd) in _ARM_GAINS.items():
            q_arm = (1.0 - u_arm) * self._q_reground_eq[k] + u_arm * self._q_eq_upright0.get(k, 0.0)
            targets[k] = ConsciousSpindleTarget(q_des=q_arm, kp=kp, kd=kd, ff_nm=0.0)

        return targets, u_k_act

    def on_attention_tick(
        self, obs: CorticalObservation, bus: SubconsciousBus
    ) -> Optional[Dict[str, Any]]:
        sim_t = float(obs.sim_t)
        dt = clamp(sim_t - self._last_sim_t, 0.0, 0.25)
        self._last_sim_t = sim_t

        q = obs.proprio.qpos
        pp = obs.soles.plantar_pads_n
        cx = float(obs.balance.com_rel_midfoot_xy[0])
        cy = float(obs.balance.com_rel_midfoot_xy[1])
        vel_mid = bus.ctx.get("vel_rel", {}).get("mid", [0.0, 0.0])
        vx_mid, vy_mid = float(vel_mid[0]), float(vel_mid[1])

        heel_L = float(pp.get("heel_L", obs.soles.pads_n.get("heel_L", 0.0)))
        heel_R = float(pp.get("heel_R", obs.soles.pads_n.get("heel_R", 0.0)))
        heel_mean = 0.5 * (heel_L + heel_R)
        heel_min = min(heel_L, heel_R)
        ball_n = (
            float(pp.get("ball_medial_L", 0.0)) + float(pp.get("ball_lateral_L", 0.0))
            + float(pp.get("ball_medial_R", 0.0)) + float(pp.get("ball_lateral_R", 0.0))
        )
        toe_n = (
            float(pp.get("hallux_L", 0.0)) + float(pp.get("toes_L", 0.0))
            + float(pp.get("hallux_R", 0.0)) + float(pp.get("toes_R", 0.0))
        )
        fn_L, fn_R = float(obs.soles.left_n), float(obs.soles.right_n)
        total_n = max(1.0, float(obs.soles.total_n))
        ball_share = ball_n / total_n
        toe_share = toe_n / total_n
        ball_ratio_min = min(float(obs.soles.ball_ratio_left), float(obs.soles.ball_ratio_right))
        clr_max = max(float(obs.proprio.ego_clearance_left_m), float(obs.proprio.ego_clearance_right_m))

        self.stats["max_slip"] = max(self.stats["max_slip"], float(obs.soles.peak_slip_ratio))
        self.stats["max_strain"] = max(self.stats["max_strain"], float(obs.proprio.peak_strain))
        self.stats["max_clr_m"] = max(self.stats["max_clr_m"], clr_max)
        self.stats["max_abs_ankle_ry_rad"] = max(
            self.stats["max_abs_ankle_ry_rad"],
            abs(float(q.get("ankle_L_ry", 0.0))),
            abs(float(q.get("ankle_R_ry", 0.0))),
        )
        self.stats["max_mtp_rx_rad"] = max(
            self.stats["max_mtp_rx_rad"],
            float(q.get("mtp_L_rx", 0.0)),
            float(q.get("mtp_R_rx", 0.0)),
        )
        if heel_min < 0.5 or clr_max > 0.0025:
            self.stats["liftoff_breach_s"] += dt

        if not self._upright_eq_captured and 0.25 <= sim_t <= 0.80:
            live_mus = getattr(bus.bridge, "muscle_actual_nm", {}) or {}
            if live_mus:
                self._q_upright0 = {k: float(v) for k, v in q.items()}
                for k, (kp, _) in list(_LEG_GAINS.items()) + list(_ARM_GAINS.items()):
                    qk = float(q.get(k, 0.0))
                    tk = clamp(float(live_mus.get(k, 0.0)), -35.0, 35.0)
                    self._q_eq_upright0[k] = qk + tk / kp
                self._cy_upright0 = cy
                self._pelv_upright0 = float(obs.balance.pelvis_pitch_rad)
                self._upright_eq_captured = True

        if self._phase == "P0_subconscious_dipole_squat":
            if obs.subconscious_done:
                self._latch_pure_spring_equilibrium(bus, obs)
                self._handoff_ok = self._handoff_ok and heel_min >= 130.0
                self._phase = "P1_pre_glide_2d_stillness"
                self._phase_t0 = sim_t
                bus.clear_atom(self._phase)
                bus.ctx.pop("last_track_4", None)
                bus.bridge.last_region_source = {
                    "axial": "subconscious",
                    "leg_L": "conscious",
                    "leg_R": "conscious",
                    "arms": "conscious",
                }
                bus.set_attention_hz(24.0)
                bus.set_spindle_targets(
                    self._build_2d_clutch_spindles(obs, 0.0, 0.0, vx_mid, vy_mid, 0.0, x_ref=self._cx0),
                    relaxed_zones=_RELAXED_CLUTCH_ZONES,
                )
            return {"stage": self._phase, "heel_mean_n": round(heel_mean, 2)}

        if self._phase == "P6_final_quiet_bipedal_reset":
            self.stats["max_abs_cx_conscious_m"] = max(self.stats["max_abs_cx_conscious_m"], abs(cx))
            if obs.subconscious_done and not self._finished_ok:
                self._finished_ok = abs(fn_L - fn_R) <= 26.0 and abs(cx) <= 0.018
                bus.request_finish()
            return {"stage": self._phase, "cx_mm": round(cx * 1000.0, 2), "fn_diff_n": round(abs(fn_L - fn_R), 2)}

        self.stats["max_abs_cx_conscious_m"] = max(self.stats["max_abs_cx_conscious_m"], abs(cx))
        t_el = max(0.0, sim_t - self._phase_t0)

        if self._phase in (
            "P1_pre_glide_2d_stillness",
            "P2_anterior_2d_ball_glide",
            "P3_plantar_clutch_bite_hold",
            "P4_posterior_heel_reground",
        ):
            d_cy = cy - self._cy0
            d_cy_cp = d_cy + vy_mid / 3.40
            if total_n >= 520.0:
                self.stats["min_dy_glide_m"] = min(self.stats["min_dy_glide_m"], d_cy)
            vy_ref = 0.0
            x_ref = 0.0

            is_bite = (
                total_n >= 520.0
                and 6.0 <= heel_mean <= 38.0
                and heel_min >= 2.5
                and ball_share >= 0.82
                and abs(cx) <= 0.025
                and clr_max <= 0.0025
            )
            if is_bite and self._phase in (
                "P2_anterior_2d_ball_glide",
                "P3_plantar_clutch_bite_hold",
                "P4_posterior_heel_reground",
            ):
                self._total_bite_dwell_s += dt

            if self._phase == "P1_pre_glide_2d_stillness":
                x_ref = self._cx0 * (1.0 - min_jerk_unit(t_el / 0.20))
                self._d_cy_nom = 0.0
                self._d_cy_trim = 0.0
                self._d_cy_target = 0.0
                is_still = (
                    abs(vx_mid) <= 0.015
                    and abs(vy_mid) <= 0.015
                    and abs(cx) <= 0.012
                    and abs(fn_L - fn_R) <= 22.0
                    and heel_min >= 130.0
                )
                if dt > 0.0:
                    self._still_dwell_s = self._still_dwell_s + dt if is_still else max(0.0, self._still_dwell_s - 0.5 * dt)
                if self._still_dwell_s >= 0.25 or (t_el >= 1.35 and heel_min >= 125.0 and abs(cx) <= 0.016):
                    self._stillness_ok = self._still_dwell_s >= 0.24
                    self._glide_tau_s = 0.0
                    self._phase = "P2_anterior_2d_ball_glide"
                    self._phase_t0 = sim_t
                    bus.phase_label = self._phase

            elif self._phase == "P2_anterior_2d_ball_glide":
                T_glide = 4.40
                prev_nom = self._d_cy_nom
                if heel_mean > 27.0 and heel_min >= 13.0 and d_cy_cp > -0.0585:
                    self._glide_tau_s = min(T_glide, self._glide_tau_s + dt)
                u_g = clamp(self._glide_tau_s / T_glide, 0.0, 1.0)
                self._d_cy_nom = -0.0485 * min_jerk_unit(u_g)
                vy_ref = clamp((self._d_cy_nom - prev_nom) / max(0.001, dt), -0.025, 0.020)

                if heel_min < 11.5 or d_cy_cp < -0.0595:
                    v_trim = 0.008
                elif u_g >= 0.88 and abs(vy_mid) <= 0.024:
                    err_h = heel_mean - 20.0
                    v_trim = 0.0 if abs(err_h) <= 3.5 else -clamp(0.00028 * err_h, -0.007, 0.007)
                else:
                    v_trim = 0.0
                self._d_cy_trim = clamp(self._d_cy_trim + v_trim * dt, -0.014, 0.014)
                self._d_cy_target = clamp(self._d_cy_nom + self._d_cy_trim, -0.061, 0.0)

                # Static-Fulcrum Arrival Gate: require u_g >= 0.92 & quasi-zero velocity before locking P3
                in_lock = (
                    u_g >= 0.92
                    and self._d_cy_target <= -0.0445
                    and total_n >= 520.0
                    and 8.0 <= heel_mean <= 34.0
                    and heel_min >= 4.0
                    and ball_share >= 0.82
                    and abs(vy_mid) <= 0.018
                    and abs(cx) <= 0.020
                )
                self._bite_lock_dwell_s = self._bite_lock_dwell_s + dt if in_lock else 0.0
                if self._bite_lock_dwell_s >= 0.16 or (
                    t_el >= 6.40 and u_g >= 0.92 and 5.0 <= heel_mean <= 36.0 and ball_share >= 0.82
                ):
                    self._phase = "P3_plantar_clutch_bite_hold"
                    self._phase_t0 = sim_t
                    bus.phase_label = self._phase

            elif self._phase == "P3_plantar_clutch_bite_hold":
                if heel_min < 8.0 or d_cy_cp < -0.060:
                    v_vern = 0.006
                elif abs(vy_mid) <= 0.024:
                    err_h = heel_mean - 20.0
                    v_vern = 0.0 if abs(err_h) <= 3.0 else -clamp(0.00028 * err_h, -0.007, 0.007)
                else:
                    v_vern = 0.0
                self._d_cy_trim = clamp(self._d_cy_trim + v_vern * dt, -0.015, 0.016)
                self._d_cy_target = clamp(self._d_cy_nom + self._d_cy_trim, -0.061, 0.0)

                self.stats["p3_samples"] += 1
                self.stats["p3_heel_mean_sum"] += heel_mean
                self.stats["p3_ball_share_sum"] += ball_share
                self.stats["p3_toe_share_sum"] += toe_share
                if is_bite:
                    self._p3_bite_dwell_s += dt

                if self._p3_bite_dwell_s >= 1.05 or t_el >= 1.60:
                    self._d_cy_exit_p3 = self._d_cy_target
                    self._phase = "P4_posterior_heel_reground"
                    self._phase_t0 = sim_t
                    bus.phase_label = self._phase
                    bus.set_attention_hz(22.0)

            elif self._phase == "P4_posterior_heel_reground":
                u_back = clamp(t_el / 2.20, 0.0, 1.0)
                mj = min_jerk_unit(u_back)
                prev_tgt = self._d_cy_target
                self._d_cy_target = (1.0 - mj) * self._d_cy_exit_p3
                vy_ref = clamp((self._d_cy_target - prev_tgt) / max(0.001, dt), -0.020, 0.045)

                if heel_L >= 140.0 and heel_R >= 140.0 and abs(vy_mid) <= 0.025 and abs(cx) <= 0.018:
                    self._reground_dwell_s += dt
                else:
                    self._reground_dwell_s = max(0.0, self._reground_dwell_s - 0.5 * dt)

                if u_back >= 1.0 and (self._reground_dwell_s >= 0.20 or (t_el >= 3.00 and heel_min >= 140.0)):
                    self._heels_regrounded_ok = heel_L >= 140.0 and heel_R >= 140.0
                    self._q_p4_act = {k: float(v) for k, v in q.items()}
                    self._cy_p4 = cy
                    self._prev_cy_ref_p5 = cy
                    self._pelv_p4 = float(obs.balance.pelvis_pitch_rad)
                    sp_sym = self._build_2d_clutch_spindles(
                        obs, d_cy, self._d_cy_target, vx_mid, vy_mid, 0.0, apply_frontal=False
                    )
                    self._q_reground_eq = {k: sp_sym[k].q_des for k in sp_sym}
                    self._phase = "P5_controlled_squat_ascent_and_arm_stow"
                    self._phase_t0 = sim_t
                    bus.phase_label = self._phase
                    bus.set_attention_hz(20.0)

            if self._phase in ("P2_anterior_2d_ball_glide", "P3_plantar_clutch_bite_hold"):
                if total_n >= 520.0 and ball_ratio_min >= 0.55:
                    self.stats["max_ball_ratio_min"] = max(self.stats["max_ball_ratio_min"], ball_ratio_min)
                    if heel_mean < self.stats["min_heel_mean_n"]:
                        self.stats["min_heel_mean_n"] = heel_mean
                        self.stats["min_single_heel_n"] = min(self.stats["min_single_heel_n"], heel_min)
                        self.stats["met_ball_share_at_bite"] = ball_n / max(1.0, ball_n + toe_n)

            if self._phase != "P5_controlled_squat_ascent_and_arm_stow":
                bus.set_spindle_targets(
                    self._build_2d_clutch_spindles(
                        obs, d_cy, self._d_cy_target, vx_mid, vy_mid, vy_ref, x_ref=x_ref, apply_frontal=True
                    ),
                    relaxed_zones=_RELAXED_CLUTCH_ZONES,
                )

        elif self._phase == "P5_controlled_squat_ascent_and_arm_stow":
            targets, u_k_act = self._build_p5_ascent_spindles(obs, t_el, dt, vx_mid, vy_mid)
            bus.set_spindle_targets(targets, relaxed_zones=_RELAXED_CLUTCH_ZONES)

            k_err = max(
                abs(float(q.get("knee_L_rx", 0.0)) - self._q_upright0.get("knee_L_rx", 0.0)),
                abs(float(q.get("knee_R_rx", 0.0)) - self._q_upright0.get("knee_R_rx", 0.0)),
            )
            sh_err = max(
                abs(float(q.get("sh_L_rx", 0.0)) - self._q_upright0.get("sh_L_rx", 0.0)),
                abs(float(q.get("sh_R_rx", 0.0)) - self._q_upright0.get("sh_R_rx", 0.0)),
            )
            f_diff = abs(fn_L - fn_R)
            if (
                t_el >= 3.60
                and k_err <= 0.10
                and sh_err <= 0.16
                and heel_min >= 95.0
                and f_diff <= 26.0
                and abs(cx) <= 0.015
                and abs(vy_mid) <= 0.025
            ) or (t_el >= 4.70 and k_err <= 0.14):
                self._phase = "P6_final_quiet_bipedal_reset"
                self._phase_t0 = sim_t
                bus.set_spindle_targets({}, relaxed_zones=[])
                bus.set_conscious_delta_nm({})
                bus.bridge.last_region_source = {
                    "axial": "subconscious",
                    "leg_L": "subconscious",
                    "leg_R": "subconscious",
                    "arms": "subconscious",
                }
                bus.set_attention_hz(2.0)
                bus.trigger_atom(
                    Atom_QuietBipedalReset(
                        phase_label=self._phase,
                        min_dwell_s=0.95,
                        is_final_stand=True,
                        max_force_diff_n=22.0,
                    ),
                    phase_label=self._phase,
                )
            return {
                "stage": self._phase,
                "u_k_act": round(u_k_act, 3),
                "cx_mm": round(cx * 1000.0, 2),
                "heel_L_n": round(heel_L, 2),
                "heel_R_n": round(heel_R, 2),
            }

        return {
            "stage": self._phase,
            "d_cy_target_cm": round(self._d_cy_target * 100.0, 2),
            "cx_mm": round(cx * 1000.0, 2),
            "heel_L_n": round(heel_L, 2),
            "heel_R_n": round(heel_R, 2),
            "ball_share": round(ball_share, 4),
            "p3_bite_dwell_s": round(self._p3_bite_dwell_s, 3),
        }

    def evaluate_custom_gates(
        self, bus: SubconsciousBus, obs: CorticalObservation
    ) -> Dict[str, bool]:
        n3 = max(1, int(self.stats["p3_samples"]))
        p3_heel_mean = self.stats["p3_heel_mean_sum"] / n3
        p3_ball_mean = self.stats["p3_ball_share_sum"] / n3
        p3_toe_mean = self.stats["p3_toe_share_sum"] / n3
        min_dy = float(self.stats["min_dy_glide_m"])
        k_err = max(
            abs(float(obs.proprio.qpos.get("knee_L_rx", 0.0)) - self._q_upright0.get("knee_L_rx", 0.0)),
            abs(float(obs.proprio.qpos.get("knee_R_rx", 0.0)) - self._q_upright0.get("knee_R_rx", 0.0)),
        )
        return {
            "p0_squat_handoff_clean": bool(self._handoff_ok),
            "p1_pre_glide_2d_stillness_250ms": bool(self._stillness_ok),
            "anterior_glide_in_corridor": -0.078 <= min_dy <= -0.038,
            "bilateral_heel_kiss_8_to_38n": (
                int(self.stats["p3_samples"]) >= 12
                and 8.0 <= p3_heel_mean <= 38.0
                and float(self.stats["min_heel_mean_n"]) >= 2.5
            ),
            "zero_heel_liftoff_0mm": (
                float(self.stats["max_clr_m"]) <= 0.0025
                and float(self.stats["liftoff_breach_s"]) <= 0.05
            ),
            "forefoot_ball_share_ge_82pct": int(self.stats["p3_samples"]) >= 12 and p3_ball_mean >= 0.82,
            "passive_toes_unclawed": p3_toe_mean <= 0.16 and float(self.stats["max_mtp_rx_rad"]) <= 0.14,
            "bite_point_dwell_0p80_to_1p40s": 0.80 <= float(self._p3_bite_dwell_s) <= 1.40,
            "frontal_com_centered_le_25mm": float(self.stats["max_abs_cx_conscious_m"]) <= 0.025,
            "frontal_ankle_ry_safe_le_0p18rad": float(self.stats["max_abs_ankle_ry_rad"]) <= 0.18,
            "p4_heels_regrounded_ge_140n": bool(self._heels_regrounded_ok),
            "p6_final_upright_quiet_stand": bool(self._finished_ok) and k_err <= 0.09,
            "achilles_and_body_strain_lt_0p95": float(self.stats["max_strain"]) < 0.95,
        }

    def evaluate_plantar_qualia(
        self, bus: SubconsciousBus, obs: CorticalObservation
    ) -> Optional[Dict[str, Any]]:
        n3 = max(1, int(self.stats["p3_samples"]))
        p3_heel_mean = self.stats["p3_heel_mean_sum"] / n3
        p3_ball_mean = self.stats["p3_ball_share_sum"] / n3
        p3_toe_mean = self.stats["p3_toe_share_sum"] / n3
        experienced = (
            0.80 <= self._p3_bite_dwell_s <= 1.40
            and 8.0 <= p3_heel_mean <= 38.0
            and p3_ball_mean >= 0.82
            and self.stats["max_abs_cx_conscious_m"] <= 0.025
            and self.stats["max_clr_m"] <= 0.0025
        )
        return {
            "candidate_qualia_id": "FEEL_PLANTAR_CLUTCH_BITE_POINT_001",
            "qualia_experienced": bool(experienced),
            "p3_bite_dwell_s": round(self._p3_bite_dwell_s, 4),
            "total_bite_dwell_s": round(self._total_bite_dwell_s, 4),
            "p3_mean_heel_n": round(p3_heel_mean, 3),
            "min_bilateral_heel_mean_n": round(float(self.stats["min_heel_mean_n"]), 2),
            "min_single_heel_kiss_n": round(float(self.stats["min_single_heel_n"]), 2),
            "p3_mean_forefoot_ball_share": round(p3_ball_mean, 4),
            "metatarsal_ball_share_of_forefoot": round(float(self.stats["met_ball_share_at_bite"]), 4),
            "p3_mean_passive_toe_share": round(p3_toe_mean, 4),
            "max_abs_cx_m": round(float(self.stats["max_abs_cx_conscious_m"]), 4),
            "max_foot_clearance_m": round(float(self.stats["max_clr_m"]), 5),
            "subconscious_entry_squat_audit": self._squat_audit_snap,
        }

    def summarize_key_metrics(
        self, bus: SubconsciousBus, obs: CorticalObservation
    ) -> Dict[str, Any]:
        n3 = max(1, int(self.stats["p3_samples"]))
        return {
            "final_stage": self._phase,
            "min_dy_glide_cm": round(float(self.stats["min_dy_glide_m"]) * 100.0, 2),
            "min_heel_mean_n": round(float(self.stats["min_heel_mean_n"]), 2),
            "min_single_heel_n": round(float(self.stats["min_single_heel_n"]), 2),
            "p3_mean_heel_n": round(self.stats["p3_heel_mean_sum"] / n3, 2),
            "p3_mean_ball_share": round(self.stats["p3_ball_share_sum"] / n3, 4),
            "metatarsal_ball_share_of_forefoot": round(float(self.stats["met_ball_share_at_bite"]), 4),
            "p3_mean_toe_share": round(self.stats["p3_toe_share_sum"] / n3, 4),
            "p3_bite_dwell_s": round(self._p3_bite_dwell_s, 3),
            "total_bite_dwell_s": round(self._total_bite_dwell_s, 3),
            "max_abs_cx_cm": round(float(self.stats["max_abs_cx_conscious_m"]) * 100.0, 2),
            "max_abs_ankle_ry_rad": round(float(self.stats["max_abs_ankle_ry_rad"]), 4),
            "max_strain_04": round(float(self.stats["max_strain"]), 4),
        }
