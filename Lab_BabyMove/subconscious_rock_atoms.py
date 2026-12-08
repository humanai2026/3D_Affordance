# -*- coding: utf-8 -*-
# subconscious_rock_atoms.py v1.4.0 (SWM-7a AI-Compact Closed-Chain 2D Weight-Rock Atom)
import math
import numpy as np
from subconscious_core import (
    BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD, ReadOnlySubconsciousBlock,
    Servo_BilateralArmBalanceOutrigger, Servo_PlumbedSpineAndNeck, Servo_UnipedalSphericalPillar,
    build_track_4_frame_record, clamp, cos_ramp, min_jerk, open_chain_leg_gravity_ff,
    read_right_rel_left_xy, update_ego_velocities,
)

SUBCONSCIOUS_ROCK_ATOMS_VERSION = "1.4.0"
_ARM_PREF = ("clav_", "sh_", "elbow_", "forearm_", "wrist_")

def summarize_rock_audit(ctx: dict) -> dict:
    r = ctx.get("rock_audit") or {}
    mode, ps = str(r.get("rock_mode", "diagonal_2d")), (r.get("phase_steps") or {})
    psh, pbr, pbl, phl = (r.get("phase_r_share_sum") or {}), (r.get("phase_br_sum") or {}), (r.get("phase_bl_sum") or {}), (r.get("phase_hal_sum") or {})
    mn = lambda d, k, df=0.0: (float(d.get(k, 0.0)) / int(ps[k])) if int(ps.get(k, 0)) > 0 else df
    all7, arms0 = (int(r.get("completed_phases", 0)) == 7), bool(r.get("arms_zero_nm_ok", True))
    if mode == "lateral_parallel":
        p2r, p4l, p6r = mn(psh, 2), 1.0 - mn(psh, 4), mn(psh, 6, 0.5)
        g = {
            "gate_all_7_phases_completed": all7,
            "gate_both_soles_continuously_planted_ge_60n": float(r.get("min_sole_n", 0.0)) >= 60.0,
            "gate_p2_right_pillar_share_75_to_86pct": 0.75 <= p2r <= 0.86,
            "gate_p4_left_pillar_share_75_to_86pct": 0.75 <= p4l <= 0.86,
            "gate_sagittal_tripod_integrity_ball_ratio": float(r.get("min_br", 0.0)) >= 0.16 and float(r.get("max_br", 1.0)) <= 0.72,
            "gate_p6_final_center_50_50_equilibrium": abs(p6r - 0.50) <= 0.05,
            "gate_arms_strictly_0nm_pure_minimal": arms0,
        }
        return {"rock_mode": mode, "qualia_id": "FEEL_PLANTAR_BILATERAL_80_20_TETHER_001", "p2_right_share": round(p2r, 4), "p4_left_share": round(p4l, 4), "p6_right_share": round(p6r, 4), **g, "all_rock_gates_pass": all(g.values())}
    if mode == "sagittal_parallel":
        p2b, p4b, p6b = 0.5 * (mn(pbl, 2) + mn(pbr, 2)), 0.5 * (mn(pbl, 4) + mn(pbr, 4)), 0.5 * (mn(pbl, 6) + mn(pbr, 6))
        hg = mn(phl, 2) - mn(phl, 4)
        g = {
            "gate_all_7_phases_completed": all7,
            "gate_both_soles_continuously_planted_ge_250n": float(r.get("min_sole_n", 0.0)) >= 250.0,
            "gate_all_4_heel_ball_pads_grounded_ge_32n": float(r.get("min_macro_pad_n", 0.0)) >= 32.0,
            "gate_bilateral_50_50_symmetry_le_6pct_drift": float(r.get("max_lr_drift", 1.0)) <= 0.06,
            "gate_p2_forefoot_ball_ratio_66_to_84pct": 0.66 <= p2b <= 0.84,
            "gate_p4_heel_anchor_ball_ratio_15_to_27pct": 0.15 <= p4b <= 0.27,
            "gate_p2_vs_p4_hallux_grip_gain_ge_12n": hg >= 12.0,
            "gate_p6_final_midfoot_32_to_44pct": 0.32 <= p6b <= 0.44,
            "gate_arms_strictly_0nm_pure_minimal": arms0,
        }
        return {"rock_mode": mode, "qualia_id": "FEEL_PLANTAR_SAGITTAL_BALL_TO_HEEL_WAVE_001", "p2_ball_ratio": round(p2b, 4), "p4_ball_ratio": round(p4b, 4), "hallux_gain_n": round(hg, 2), **g, "all_rock_gates_pass": all(g.values())}
    p2r, p4l, p6r = mn(psh, 2), 1.0 - mn(psh, 4), mn(psh, 6, 0.5)
    rg = mn(pbr, 4) - mn(pbr, 2)
    g = {
        "gate_all_7_phases_completed": all7,
        "gate_both_soles_continuously_planted_ge_55n": float(r.get("min_sole_n", 0.0)) >= 55.0,
        "gate_rear_knee_flexion_reserve_ge_010rad": float(r.get("min_rear_knee_rad", 0.0)) >= 0.10,
        "gate_p2_right_pillar_share_75_to_86pct": 0.75 <= p2r <= 0.86,
        "gate_p4_left_pillar_share_75_to_86pct": 0.75 <= p4l <= 0.86,
        "gate_p4_front_pillar_no_heel_tip_ball_ge_020": mn(pbl, 4) >= 0.20,
        "gate_p4_trailing_right_forefoot_roll_ge_008": rg >= 0.08,
        "gate_p6_final_center_50_50_and_0nm_arms": abs(p6r - 0.50) <= 0.06 and float(r.get("p6_max_arm_tau_nm", 99.0)) <= 1e-4,
    }
    if bool(r.get("arm_pole_active", True)):
        g["gate_continuous_2d_arm_pole_p2_p3_p4_and_stowed"] = float(r.get("max_arm_abd_rad", 0.0)) >= 0.65 and float(r.get("p3_min_arm_abd_rad", 0.0)) >= 0.50 and float(r.get("final_arm_abd_rad", 9.9)) <= 0.35
    return {"rock_mode": mode, "qualia_id": "FEEL_PLANTAR_DIAGONAL_ROLL_TRANSFER_001", "p2_right_share": round(p2r, 4), "p4_left_share": round(p4l, 4), "trailing_forefoot_roll_gain": round(rg, 4), "max_arm_abd_deg": round(math.degrees(float(r.get("max_arm_abd_rad", 0.0))), 2), **g, "all_rock_gates_pass": all(g.values())}

class Atom_Bipedal2DWeightRock(ReadOnlySubconsciousBlock):
    CLASS_ID, INHERITANCE_LAYER, MOTION_MATURITY, MORPHOLOGY_MATURITY = "Atom_Bipedal2DWeightRock", "Human", "invariante_multi_move", "kandidat_1_body"
    SUPPORTED_ROCK_MODES = ("lateral_parallel", "sagittal_parallel", "diagonal_2d")
    SUPPORTED_ASSIST_MODES = ("auto_economy", "economy_arm_outrigger", "pure_minimal")
    QUALIA_IDS = ("FEEL_PLANTAR_BILATERAL_80_20_TETHER_001", "FEEL_PLANTAR_SAGITTAL_BALL_TO_HEEL_WAVE_001", "FEEL_PLANTAR_DIAGONAL_ROLL_TRANSFER_001")
    PHASES_BY_MODE = {
        "lateral_parallel": ("P0_parallel_tare_50_50", "P1_shift_to_right_80_20", "P2_hold_right_pillar_80_20", "P3_traverse_to_left_80_20", "P4_hold_left_pillar_80_20", "P5_return_to_center_50_50", "P6_quiet_final_tare"),
        "sagittal_parallel": ("P0_midfoot_tare", "P1_rock_forward_to_forefoot_hallux", "P2_hold_forefoot_hallux_75_25", "P3_traverse_back_to_heel_anchor", "P4_hold_heel_anchor_20_80", "P5_return_to_midfoot_center", "P6_quiet_final_tare"),
        "diagonal_2d": ("P0_diagonal_tare_50_50", "P1_deploy_pole_and_shift_rear_right_80_20", "P2_hold_rear_right_pillar_80_20", "P3_continuous_diagonal_traverse_to_front_left_80_20", "P4_hold_front_left_pillar_80_20", "P5_return_center_and_eccentric_pole_stow", "P6_quiet_final_tare_0nm_arms"),
    }
    DEFAULT_PARAMS = {
        "rock_mode": "diagonal_2d", "assist_mode": "auto_economy", "target_pillar_share": 0.805, "parallel_pillar_share": 0.795,
        "target_forefoot_ratio": 0.74, "target_heel_ball_ratio": 0.205, "kp_hip_rot": 57.0, "kp_hip_yaw": 54.0,
        "kp_knee_rot": 57.0, "kp_ankle_yaw_base": 14.0, "kp_ankle_yaw_load": 36.0, "kp_ankle_yaw_parallel": 52.0,
        "kp_mtp_rot": 45.0, "hip_capsule_k": 15.1,
    }
    DOF_SIGNATURE = ("legs_bilateral_16dof", "spine_3syn", "neck_3dof", "arms_0nm_or_2d_pole_8dof")

    def _validate_params(self, merged: dict) -> None:
        if merged.get("rock_mode") not in self.SUPPORTED_ROCK_MODES: raise ValueError(f"Unsupported rock_mode={merged.get('rock_mode')!r}")
        if merged.get("assist_mode") not in self.SUPPORTED_ASSIST_MODES: raise ValueError(f"Unsupported assist_mode={merged.get('assist_mode')!r}")
        mkp = max(float(merged[k]) for k in ("kp_hip_rot", "kp_hip_yaw", "kp_knee_rot", "kp_ankle_yaw_parallel", "kp_mtp_rot"))
        if mkp > BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD or (float(merged["kp_ankle_yaw_base"]) + float(merged["kp_ankle_yaw_load"])) > BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD:
            raise ValueError("D2-NO-GO VIOLATION: Rotational Kp > 58.0 Nm/rad!")

    def _use_arm(self, organism, ctx: dict) -> bool:
        p = self._params
        if p["rock_mode"] != "diagonal_2d" or p["assist_mode"] == "pure_minimal": return False
        if p["assist_mode"] == "auto_economy" and hasattr(organism, "select_economy_assist_mode"):
            return organism.select_economy_assist_mode(hands_occupied=bool(ctx.get("hands_occupied", False)), arm_assist_permitted=True) == "economy_arm_outrigger"
        return True

    def start(self, ctx: dict, q_now: dict = None, bal_now=None, organism=None) -> None:
        mode = str(self._params["rock_mode"])
        bs = ctx.get("body_schema") or (organism.get_body_kinematic_schema() if (organism is not None and hasattr(organism, "get_body_kinematic_schema")) else {})
        m_tot, m_hat = float(bs.get("total_mass_kg", 60.0)), float(bs.get("hat_mass_kg", 34.98))
        h_com = float(bs.get("com_height_m", 0.88)) if mode == "diagonal_2d" else 0.89 * (m_tot / 60.0 if m_tot != 60.0 else 1.0)
        ctx["rock_state"] = {
            "init": False, "mode": mode, "phase_idx": 0, "phase_t": 0.0, "stable_t": 0.0, "u_ref": 0.0, "env_pole": 0.0,
            "i_share": 0.0, "i_cy": 0.0, "r_share_filt": 0.50, "int_prx": 0.0, "int_pry": 0.0, "last_cx_ref": 0.0, "min_ankle_rx_nm": 999.0,
            "m_tot": m_tot, "m_hat": m_hat, "w_tot": m_tot * 9.81, "h_com": h_com, "hip_half_x": float(bs.get("hip_half_span_m", 0.095)),
            "q_tare": dict(q_now) if q_now else {}, "prx_tare": 0.0, "br_tare": 0.378, "com_tare": [0.0, -0.042], "arm_pole_servo": None,
        }
        ctx["rock_audit"] = {
            "rock_mode": mode, "completed_phases": 0, "min_sole_n": 999.0, "min_macro_pad_n": 999.0, "min_br": 9.9, "max_br": 0.0,
            "max_lr_drift": 0.0, "min_rear_knee_rad": 9.9, "arms_zero_nm_ok": True, "arm_pole_active": False, "max_arm_abd_rad": 0.0,
            "p3_min_arm_abd_rad": 9.9, "final_arm_abd_rad": 0.0, "p6_max_arm_tau_nm": 0.0,
            "phase_steps": {}, "phase_r_share_sum": {}, "phase_br_sum": {}, "phase_bl_sum": {}, "phase_hal_sum": {},
        }

    def step(self, organism, timeline, ctx: dict, spine_servo: Servo_PlumbedSpineAndNeck, pillar_servo=None, arm_servo=None):
        if "rock_state" not in ctx: self.start(ctx, organism=organism)
        rs, ra, p = ctx["rock_state"], ctx["rock_audit"], self._params
        bal, soles, prop = organism.get_balance_loss(), organism.get_sole_sense(), organism.get_proprioception()
        q, qd, dt = prop.qpos, prop.qvel, float(ctx["dt"])
        update_ego_velocities(ctx, bal, q)
        mode = rs["mode"]
        if not rs["init"]:
            rs["q_tare"], rs["prx_tare"] = dict(q), clamp(float(bal.pelvis_pitch_rad), -0.015, 0.015)
            lx, ly0 = (0.020, -0.056) if mode == "diagonal_2d" else (0.015, -0.052)
            rs["com_tare"] = [clamp(float(bal.com_rel_midfoot_xy[0]), -lx, lx), clamp(float(bal.com_rel_midfoot_xy[1]), ly0, -0.035)]
            rs["last_cx_ref"] = rs["com_tare"][0]
            rs["br_tare"] = clamp(0.5 * (float(soles.ball_ratio_left) + float(soles.ball_ratio_right)), 0.32, 0.44)
            rs["r_share_filt"] = clamp(float(soles.right_n) / max(float(soles.total_n), 220.0), 0.20, 0.80)
            ra["arm_pole_active"] = self._use_arm(organism, ctx)
            if ra["arm_pole_active"]:
                sv = Servo_BilateralArmBalanceOutrigger(pole_mode="2d_diagonal_pole")
                sv.reset_state(ctx, q)
                ctx["arm_outrigger"]["hat_xy_p0"] = ctx["arm_outrigger"]["prev_hat_xy"] = (float(bal.hat_rel_hip_mid_xy[0]), float(bal.hat_rel_hip_mid_xy[1]))
                rs["arm_pole_servo"] = sv
            rs["init"] = True

        phases = self.PHASES_BY_MODE[mode]
        err_sp = float(bal.com_rel_midfoot_xy[0]) - (float(rs["com_tare"][0]) if mode == "sagittal_parallel" else float(rs["last_cx_ref"]))
        spine_cmd = spine_servo.compute(organism, bal, q, qd, err_sp, ctx["spine_rz_keys"])
        rs["phase_t"] += dt
        idx, phase_lbl = rs["phase_idx"], phases[rs["phase_idx"]]
        tot_n = max(float(soles.total_n), 220.0)
        r_sh = clamp(float(soles.right_n) / tot_n, 0.05, 0.95)
        l_sh, v_mag = 1.0 - r_sh, math.hypot(float(bal.com_vel_xy[0]), float(bal.com_vel_xy[1]))
        cx, cy, vx, vy = float(bal.com_rel_midfoot_xy[0]), float(bal.com_rel_midfoot_xy[1]), float(bal.com_vel_xy[0]), float(bal.com_vel_xy[1])
        hx, hy, prx_e, pry_e, pw = float(bal.hat_rel_hip_mid_xy[0]), float(bal.hat_rel_hip_mid_xy[1]), float(bal.pelvis_pitch_rad) - rs["prx_tare"], float(bal.pelvis_roll_rad), bal.pelvis_omega
        m_tot, m_hat, w_tot, h_com, hip_x = rs["m_tot"], rs["m_hat"], rs["w_tot"], rs["h_com"], rs["hip_half_x"]
        kp_hr, kp_hy, kp_kr, kp_mtp, k_cap = float(p["kp_hip_rot"]), float(p["kp_hip_yaw"]), float(p["kp_knee_rot"]), float(p["kp_mtp_rot"]), float(p["hip_capsule_k"])
        du, d2u, adv, done = 0.0, 0.0, False, False

        if mode == "lateral_parallel":
            if idx == 0:
                rs["u_ref"], rs["stable_t"] = 0.0, (rs["stable_t"] + dt if (abs(soles.left_n - soles.right_n) <= 42.0 and v_mag < 0.040) else 0.0)
                adv = rs["phase_t"] >= 1.15 and rs["stable_t"] >= 0.85
            elif idx == 1:
                rs["u_ref"], du, d2u = min_jerk(rs["phase_t"], 2.45, 0.0, 1.0)
                adv = rs["phase_t"] >= 2.45 and 0.75 <= r_sh <= 0.86 and soles.left_n >= 65.0 and v_mag < 0.045
            elif idx == 2:
                rs["u_ref"], rs["stable_t"] = 1.0, (rs["stable_t"] + dt if (0.75 <= r_sh <= 0.86 and soles.left_n >= 65.0) else 0.0)
                adv = rs["phase_t"] >= 1.55 and rs["stable_t"] >= 1.25
            elif idx == 3:
                rs["u_ref"], du, d2u = min_jerk(rs["phase_t"], 3.35, 1.0, -1.0)
                adv = rs["phase_t"] >= 3.35 and 0.75 <= l_sh <= 0.86 and soles.right_n >= 65.0 and v_mag < 0.045
            elif idx == 4:
                rs["u_ref"], rs["stable_t"] = -1.0, (rs["stable_t"] + dt if (0.75 <= l_sh <= 0.86 and soles.right_n >= 65.0) else 0.0)
                adv = rs["phase_t"] >= 1.55 and rs["stable_t"] >= 1.25
            elif idx == 5:
                rs["u_ref"], du, d2u = min_jerk(rs["phase_t"], 2.45, -1.0, 0.0)
                adv = rs["phase_t"] >= 2.45 and abs(soles.left_n - soles.right_n) <= 42.0 and v_mag < 0.038
            else:
                rs["u_ref"], rs["stable_t"] = 0.0, (rs["stable_t"] + dt if (abs(soles.left_n - soles.right_n) <= 42.0 and v_mag < 0.035) else 0.0)
                done = rs["phase_t"] >= 1.15 and rs["stable_t"] >= 0.85
            span = clamp(float(p["parallel_pillar_share"]), 0.75, 0.83) - 0.50
            w_r_des = 0.50 + span * rs["u_ref"]
            rs["i_share"] = clamp(rs["i_share"] + 0.35 * (w_r_des - r_sh) * dt, -0.06, 0.06) if (abs(du) < 1e-3 and soles.left_n > 50.0 and soles.right_n > 50.0) else rs["i_share"] * max(0.0, 1.0 - 1.2 * dt)
            w_r_ff = clamp(0.50 + span * clamp(rs["u_ref"] + rs["i_share"] / max(span, 0.10), -1.06, 1.06), 0.16, 0.84)
            w_l_ff = 1.0 - w_r_ff
            hx_sp = 0.5 * clamp(abs(float(prop.left_rel_right_xy_m[0])), 0.145, 0.240)
            dx_du, cx_ref = -2.0 * span * hx_sp, rs["com_tare"][0] + (w_l_ff - w_r_ff) * hx_sp
            rs["last_cx_ref"] = cx_ref
            tau_ax = w_tot * (-cy) - 480.0 * (cy - rs["com_tare"][1]) - 175.0 * vy
            tau_ay = -m_tot * h_com * (dx_du * d2u) + (w_tot + 360.0) * (cx - cx_ref) + 155.0 * (vx - dx_du * du)
            wl_r, wr_r = 0.18 + 0.82 * w_l_ff, 0.18 + 0.82 * w_r_ff
            wt_l, wt_r = wl_r / (wl_r + wr_r), wr_r / (wl_r + wr_r)
            rs["int_prx"], rs["int_pry"] = clamp(rs["int_prx"] + prx_e * dt, -0.20, 0.20), clamp(rs["int_pry"] + pry_e * dt, -0.20, 0.20)
            tr_ry, kp_az, cmd = (w_r_ff - w_l_ff) * hip_x * w_tot, float(p["kp_ankle_yaw_parallel"]), dict(spine_cmd)
            for s, ws_f, wt_s, dku in (("L", w_l_ff, wt_l, 0.022 * max(0.0, rs["u_ref"])), ("R", w_r_ff, wt_r, 0.022 * max(0.0, -rs["u_ref"]))):
                tx, ty = wt_s * tau_ax - 24.0 * float(qd[f"ankle_{s}_rx"]), clamp(wt_s * tau_ay, -16.5, 16.5) - 18.0 * float(qd[f"ankle_{s}_ry"])
                kt, yw = max(0.022, rs["q_tare"][f"knee_{s}_rx"]), 0.30 + 0.70 * ws_f
                cmd.update({
                    f"ankle_{s}_rx": tx, f"ankle_{s}_ry": ty, f"ankle_{s}_rz": kp_az * (rs["q_tare"][f"ankle_{s}_rz"] - float(q[f"ankle_{s}_rz"])) - 6.0 * float(qd[f"ankle_{s}_rz"]),
                    f"mtp_{s}_rx": 0.045 * max(0.0, (tx + 0.005 * ws_f * w_tot) / 0.145) + kp_mtp * (rs["q_tare"][f"mtp_{s}_rx"] - float(q[f"mtp_{s}_rx"])) - 3.5 * float(qd[f"mtp_{s}_rx"]),
                    f"knee_{s}_rx": -95.0 * ws_f * math.sin(max(0.0, float(q[f"knee_{s}_rx"]) - kt)) + kp_kr * ((kt + dku) - float(q[f"knee_{s}_rx"])) - 28.0 * float(qd[f"knee_{s}_rx"]),
                    f"hip_{s}_rx": wt_s * (m_hat * 9.81 * (-hy)) + k_cap * (float(q[f"hip_{s}_rx"]) - rs["q_tare"][f"hip_{s}_rx"]) + kp_hr * prx_e + 72.0 * rs["int_prx"] + 25.0 * float(pw[0]) - 6.5 * float(qd[f"hip_{s}_rx"]),
                    f"hip_{s}_ry": wt_s * (m_hat * 9.81 * hx + tr_ry) + k_cap * float(q[f"hip_{s}_ry"]) + kp_hr * pry_e + 72.0 * rs["int_pry"] + 25.0 * float(pw[1]) - 6.5 * float(qd[f"hip_{s}_ry"]),
                    f"hip_{s}_rz": yw * kp_hy * (rs["q_tare"][f"hip_{s}_rz"] - float(q[f"hip_{s}_rz"])) + 14.0 * float(pw[2]) - 6.0 * float(qd[f"hip_{s}_rz"]),
                })
            exp_soles, relaxed = [round((1.0 - w_r_des) * w_tot, 1), round(w_r_des * w_tot, 1)], ["arms_L_R"]

        elif mode == "sagittal_parallel":
            br_m = 0.5 * (float(soles.ball_ratio_left) + float(soles.ball_ratio_right))
            h_min = min(float(soles.pads_n.get("heel_L", 0.0)), float(soles.pads_n.get("heel_R", 0.0)))
            b_min = min(float(soles.pads_n.get("ball_L", 0.0)), float(soles.pads_n.get("ball_R", 0.0)))
            lr_d = abs(float(soles.left_n) - float(soles.right_n))
            if idx == 0:
                rs["u_ref"], rs["stable_t"] = 0.0, (rs["stable_t"] + dt if (0.31 <= br_m <= 0.45 and lr_d <= 42.0 and v_mag < 0.040) else 0.0)
                adv = rs["phase_t"] >= 1.15 and rs["stable_t"] >= 0.85
            elif idx == 1:
                rs["u_ref"], du, d2u = min_jerk(rs["phase_t"], 2.50, 0.0, 1.0)
                adv = rs["phase_t"] >= 2.50 and 0.66 <= br_m <= 0.84 and h_min >= 38.0 and v_mag < 0.042
            elif idx == 2:
                rs["u_ref"], rs["stable_t"] = 1.0, (rs["stable_t"] + dt if (0.66 <= br_m <= 0.84 and h_min >= 38.0) else 0.0)
                adv = rs["phase_t"] >= 1.55 and rs["stable_t"] >= 1.25
            elif idx == 3:
                rs["u_ref"], du, d2u = min_jerk(rs["phase_t"], 3.40, 1.0, -1.0)
                adv = rs["phase_t"] >= 3.40 and 0.15 <= br_m <= 0.27 and b_min >= 38.0 and v_mag < 0.042
            elif idx == 4:
                rs["u_ref"], rs["stable_t"] = -1.0, (rs["stable_t"] + dt if (0.15 <= br_m <= 0.27 and b_min >= 38.0) else 0.0)
                adv = rs["phase_t"] >= 1.55 and rs["stable_t"] >= 1.25
            elif idx == 5:
                rs["u_ref"], du, d2u = min_jerk(rs["phase_t"], 2.45, -1.0, 0.0)
                adv = rs["phase_t"] >= 2.45 and 0.32 <= br_m <= 0.44 and v_mag < 0.038
            else:
                rs["u_ref"], rs["stable_t"] = 0.0, (rs["stable_t"] + dt if (0.32 <= br_m <= 0.44 and lr_d <= 42.0 and v_mag < 0.035) else 0.0)
                done = rs["phase_t"] >= 1.15 and rs["stable_t"] >= 0.85
            bra, brp, brt = clamp(float(p["target_forefoot_ratio"]), 0.68, 0.80), clamp(float(p["target_heel_ball_ratio"]), 0.18, 0.24), rs["br_tare"]
            dya, dyp = -0.1325 * (bra - brt), 0.1325 * (brt - brp)
            br_des, dys, cyb = (brt + (bra - brt) * rs["u_ref"], dya, rs["com_tare"][1] + dya * rs["u_ref"]) if rs["u_ref"] >= 0.0 else (brt - (brt - brp) * (-rs["u_ref"]), -dyp, rs["com_tare"][1] + dyp * (-rs["u_ref"]))
            rs["i_cy"] = clamp(rs["i_cy"] - 0.035 * (br_des - br_m) * dt, -0.015, 0.010) if (abs(du) < 1e-3 and soles.total_n > 400.0) else rs["i_cy"] * max(0.0, 1.0 - 1.0 * dt)
            cy_ref = clamp(cyb + rs["i_cy"], -0.106, -0.014)
            tau_ax = w_tot * (-cy_ref) + m_tot * h_com * (dys * d2u) - (w_tot + 420.0) * (cy - cy_ref) - 175.0 * (vy - dys * du)
            tau_ay = w_tot * cx + 460.0 * (cx - rs["com_tare"][0]) + 155.0 * vx
            rs["int_prx"], rs["int_pry"] = clamp(rs["int_prx"] + prx_e * dt, -0.20, 0.20), clamp(rs["int_pry"] + pry_e * dt, -0.20, 0.20)
            hff, kp_az, cmd = 1.35 * max(0.0, rs["u_ref"]), float(p["kp_ankle_yaw_parallel"]), dict(spine_cmd)
            for s in ("L", "R"):
                tx, ty, kt = 0.5 * tau_ax - 24.0 * float(qd[f"ankle_{s}_rx"]), 0.5 * tau_ay - 20.0 * float(qd[f"ankle_{s}_ry"]), max(0.022, rs["q_tare"][f"knee_{s}_rx"])
                cmd.update({
                    f"ankle_{s}_rx": tx, f"ankle_{s}_ry": ty, f"ankle_{s}_rz": kp_az * (rs["q_tare"][f"ankle_{s}_rz"] - float(q[f"ankle_{s}_rz"])) - 6.0 * float(qd[f"ankle_{s}_rz"]),
                    f"mtp_{s}_rx": 0.048 * max(0.0, (tx + 0.005 * 0.5 * w_tot) / 0.145) + hff + kp_mtp * (rs["q_tare"][f"mtp_{s}_rx"] - float(q[f"mtp_{s}_rx"])) - 3.5 * float(qd[f"mtp_{s}_rx"]),
                    f"knee_{s}_rx": -48.0 * math.sin(max(0.0, float(q[f"knee_{s}_rx"]) - kt)) + kp_kr * (kt - float(q[f"knee_{s}_rx"])) - 28.0 * float(qd[f"knee_{s}_rx"]),
                    f"hip_{s}_rx": 0.5 * (m_hat * 9.81 * (-hy)) + k_cap * (float(q[f"hip_{s}_rx"]) - rs["q_tare"][f"hip_{s}_rx"]) + kp_hr * prx_e + 72.0 * rs["int_prx"] + 25.0 * float(pw[0]) - 6.5 * float(qd[f"hip_{s}_rx"]),
                    f"hip_{s}_ry": 0.5 * (m_hat * 9.81 * hx) + k_cap * float(q[f"hip_{s}_ry"]) + kp_hr * pry_e + 72.0 * rs["int_pry"] + 25.0 * float(pw[1]) - 6.5 * float(qd[f"hip_{s}_ry"]),
                    f"hip_{s}_rz": kp_hy * (rs["q_tare"][f"hip_{s}_rz"] - float(q[f"hip_{s}_rz"])) + 14.0 * float(pw[2]) - 6.0 * float(qd[f"hip_{s}_rz"]),
                })
            hw = round(0.5 * w_tot, 1)
            exp_soles, relaxed = [hw, hw], ["arms_L_R"]

        else:
            rs["r_share_filt"] += (dt / (0.035 + dt)) * (r_sh - rs["r_share_filt"])
            l_sf, stow = 1.0 - rs["r_share_filt"], False
            if idx == 0:
                rs["u_ref"], rs["env_pole"], rs["stable_t"] = 0.0, 0.0, (rs["stable_t"] + dt if (abs(soles.left_n - soles.right_n) <= 45.0 and v_mag < 0.040) else 0.0)
                adv = rs["phase_t"] >= 1.15 and rs["stable_t"] >= 0.85
            elif idx == 1:
                rs["u_ref"], du, d2u = min_jerk(rs["phase_t"], 2.60, 0.0, -1.0)
                rs["env_pole"] = min_jerk(rs["phase_t"], 2.20, 0.0, 1.0)[0] if ra["arm_pole_active"] else 0.0
                adv = rs["phase_t"] >= 2.60 and 0.75 <= rs["r_share_filt"] <= 0.86 and soles.left_n >= 60.0 and (rs["env_pole"] >= 0.99 or not ra["arm_pole_active"]) and v_mag < 0.048
            elif idx == 2:
                rs["u_ref"], rs["env_pole"] = -1.0, (1.0 if ra["arm_pole_active"] else 0.0)
                rs["stable_t"] = rs["stable_t"] + dt if (0.75 <= rs["r_share_filt"] <= 0.86 and soles.left_n >= 60.0) else max(0.0, rs["stable_t"] - 0.5 * dt)
                adv = rs["phase_t"] >= 1.55 and rs["stable_t"] >= 1.20
            elif idx == 3:
                rs["u_ref"], du, d2u = min_jerk(rs["phase_t"], 3.65, -1.0, 1.0)
                rs["env_pole"] = 1.0 if ra["arm_pole_active"] else 0.0
                adv = rs["phase_t"] >= 3.65 and 0.75 <= l_sf <= 0.86 and soles.right_n >= 60.0 and v_mag < 0.048
            elif idx == 4:
                rs["u_ref"], rs["env_pole"] = 1.0, (1.0 if ra["arm_pole_active"] else 0.0)
                rs["stable_t"] = rs["stable_t"] + dt if (0.75 <= l_sf <= 0.86 and soles.right_n >= 60.0) else max(0.0, rs["stable_t"] - 0.5 * dt)
                adv = rs["phase_t"] >= 1.55 and rs["stable_t"] >= 1.20
            elif idx == 5:
                rs["u_ref"], du, d2u = min_jerk(rs["phase_t"], 2.65, 1.0, 0.0)
                rs["env_pole"], stow = (min_jerk(rs["phase_t"], 2.40, 1.0, 0.0)[0] if ra["arm_pole_active"] else 0.0), True
                adv = rs["phase_t"] >= 2.65 and rs["env_pole"] <= 1e-3 and abs(soles.left_n - soles.right_n) <= 46.0 and v_mag < 0.042 and max(abs(float(qd["sh_L_ry"])), abs(float(qd["sh_R_ry"]))) < 0.25
            else:
                rs["u_ref"], rs["env_pole"], rs["stable_t"] = 0.0, 0.0, (rs["stable_t"] + dt if (abs(soles.left_n - soles.right_n) <= 46.0 and v_mag < 0.038) else 0.0)
                done = rs["phase_t"] >= 1.20 and rs["stable_t"] >= 0.85

            span = clamp(float(p["target_pillar_share"]), 0.76, 0.84) - 0.50
            w_r_des = 0.50 - span * rs["u_ref"]
            if soles.left_n > 50.0 and soles.right_n > 50.0:
                rs["i_share"] = clamp(rs["i_share"] + (0.48 if abs(du) < 1e-3 else 0.20) * (w_r_des - rs["r_share_filt"]) * dt, -0.095, 0.095)
            u_eff = clamp(rs["u_ref"] - rs["i_share"] / max(span, 0.10), -1.14, 1.14)
            w_r_ff = clamp(0.50 - span * u_eff, 0.14, 0.86)
            w_l_ff = 1.0 - w_r_ff
            lr = np.array(prop.left_rel_right_xy_m, dtype=float)
            ank_L, ank_R = 0.5 * lr, -0.5 * lr
            y0_t, cx0_t = float(rs["com_tare"][1]), float(rs["com_tare"][0])
            def _lcop(uv):
                uc = clamp(uv, -1.15, 1.15)
                return y0_t + 0.004 * (0.5 * uc * (uc - 1.0)) - 0.018 * (0.5 * uc * (uc + 1.0)), y0_t - 0.004 * (0.5 * uc * (uc - 1.0)) - 0.046 * (0.5 * uc * (uc + 1.0))
            def _pu(uv):
                wr = clamp(0.50 - span * uv, 0.13, 0.87)
                yl, yr = _lcop(uv)
                return np.array([cx0_t + (1.0 - wr) * float(ank_L[0]) + wr * float(ank_R[0]), (1.0 - wr) * (float(ank_L[1]) + yl) + wr * (float(ank_R[1]) + yr)], dtype=float)
            r0, rp, rm = _pu(u_eff), _pu(u_eff + 1e-4), _pu(u_eff - 1e-4)
            dr, d2r = (rp - rm) / 2e-4, (rp - 2.0 * r0 + rm) / 1e-8
            r_ref, v_ref, a_ref = r0, dr * du, dr * d2u + d2r * (du * du)
            rs["last_cx_ref"] = float(r_ref[0])
            yl_c, yr_c = _lcop(u_eff)
            ex, ey, evx, evy = cx - float(r_ref[0]), cy - float(r_ref[1]), vx - float(v_ref[0]), vy - float(v_ref[1])
            xcop = float(r_ref[0]) - (h_com / 9.81) * float(a_ref[0]) + ((w_tot + 420.0) / w_tot) * ex + (165.0 / w_tot) * evx
            ycop = float(r_ref[1]) - (h_com / 9.81) * float(a_ref[1]) + ((w_tot + 420.0) / w_tot) * ey + (175.0 / w_tot) * evy
            tau_ay = w_tot * (xcop - (l_sf * float(ank_L[0]) + rs["r_share_filt"] * float(ank_R[0])))
            tau_ax = w_tot * ((l_sf * float(ank_L[1]) + rs["r_share_filt"] * float(ank_R[1])) - ycop)
            tffl, tffr = l_sf * w_tot * (-yl_c), rs["r_share_filt"] * w_tot * (-yr_c)
            trem_ax = tau_ax - (tffl + tffr)
            wl2, wr2 = l_sf * l_sf, rs["r_share_filt"] * rs["r_share_filt"]
            rs["int_prx"], rs["int_pry"] = clamp(rs["int_prx"] + prx_e * dt, -0.22, 0.22), clamp(rs["int_pry"] + pry_e * dt, -0.22, 0.22)
            tr_ry, dym, rr, fl = (w_r_ff - w_l_ff) * hip_x * w_tot, clamp(cy - y0_t, -0.075, 0.065), max(0.0, -rs["u_ref"]), max(0.0, rs["u_ref"])
            cmd = dict(spine_cmd)
            for s, ws_n, fn_m, wt_a, t_ff, dkv, m_ff, m_lv in (
                ("L", l_sf, float(soles.left_n), wl2 / (wl2 + wr2), tffl, 2.35 * max(0.0, -dym) + 0.018 * rr, 0.55 * fl, 0.085),
                ("R", rs["r_share_filt"], float(soles.right_n), wr2 / (wl2 + wr2), tffr, 2.35 * max(0.0, +dym) + 0.018 * fl, 1.65 * fl, 0.110),
            ):
                tx = min(m_lv * max(fn_m, 55.0), t_ff + ws_n * trem_ax) - 24.0 * float(qd[f"ankle_{s}_rx"])
                rs["min_ankle_rx_nm"] = min(rs["min_ankle_rx_nm"], tx)
                ayc = min(16.5, 0.034 * max(fn_m, 55.0))
                ty = clamp(wt_a * tau_ay, -ayc, ayc) - (8.0 + 10.0 * ws_n) * float(qd[f"ankle_{s}_ry"])
                kparz, kt, yw = float(p["kp_ankle_yaw_base"]) + float(p["kp_ankle_yaw_load"]) * ws_n, rs["q_tare"][f"knee_{s}_rx"], 0.25 + 0.75 * ws_n
                kg = clamp(kt + dkv, 0.14, 0.40)
                cmd.update({
                    f"ankle_{s}_rx": tx, f"ankle_{s}_ry": ty, f"ankle_{s}_rz": kparz * (rs["q_tare"][f"ankle_{s}_rz"] - float(q[f"ankle_{s}_rz"])) - (3.5 + 3.0 * ws_n) * float(qd[f"ankle_{s}_rz"]),
                    f"mtp_{s}_rx": 0.045 * max(0.0, (tx + 0.005 * ws_n * w_tot) / 0.145) + m_ff + kp_mtp * (rs["q_tare"][f"mtp_{s}_rx"] - float(q[f"mtp_{s}_rx"])) - 3.5 * float(qd[f"mtp_{s}_rx"]),
                    f"knee_{s}_rx": -8.0 * ws_n - 95.0 * ws_n * math.sin(float(q[f"knee_{s}_rx"]) - kt) + kp_kr * (kg - float(q[f"knee_{s}_rx"])) - 28.0 * float(qd[f"knee_{s}_rx"]),
                    f"hip_{s}_rx": ws_n * (m_hat * 9.81 * (-hy)) + k_cap * (float(q[f"hip_{s}_rx"]) - rs["q_tare"][f"hip_{s}_rx"]) + kp_hr * prx_e + 72.0 * rs["int_prx"] + 25.0 * float(pw[0]) - 6.5 * float(qd[f"hip_{s}_rx"]),
                    f"hip_{s}_ry": ws_n * (m_hat * 9.81 * hx + tr_ry) + k_cap * float(q[f"hip_{s}_ry"]) + kp_hr * pry_e + 72.0 * rs["int_pry"] + 25.0 * float(pw[1]) - 6.5 * float(qd[f"hip_{s}_ry"]),
                    f"hip_{s}_rz": yw * kp_hy * (rs["q_tare"][f"hip_{s}_rz"] - float(q[f"hip_{s}_rz"])) + 14.0 * yw * float(pw[2]) - 6.0 * float(qd[f"hip_{s}_rz"]),
                })
            arm_s = arm_servo or rs["arm_pole_servo"]
            acmd = arm_s.compute(organism, bal, soles, q, qd, stance_side="L", phase=phase_lbl, state=ctx, dt=dt, u_ref=rs["u_ref"], env_pole=rs["env_pole"], err_x=ex, ev_x=evx, ev_y=evy, is_stowing_override=stow)[0] if (arm_s is not None and ra["arm_pole_active"]) else {}
            if acmd: cmd.update(acmd)
            relaxed, exp_soles = (["wrists_forearms"] if acmd else ["arms_L_R"]), [round((1.0 - w_r_des) * w_tot, 1), round(w_r_des * w_tot, 1)]

        ra["min_sole_n"] = min(ra["min_sole_n"], float(soles.left_n), float(soles.right_n))
        if soles.pads_n: ra["min_macro_pad_n"] = min(ra["min_macro_pad_n"], min(float(v) for v in soles.pads_n.values()))
        ra["min_br"], ra["max_br"] = min(ra["min_br"], float(soles.ball_ratio_left), float(soles.ball_ratio_right)), max(ra["max_br"], float(soles.ball_ratio_left), float(soles.ball_ratio_right))
        ra["max_lr_drift"], ra["min_rear_knee_rad"] = max(ra["max_lr_drift"], abs(r_sh - 0.50)), min(ra["min_rear_knee_rad"], float(q["knee_R_rx"]))
        abd = max(abs(float(q.get("sh_L_ry", 0.0))), abs(float(q.get("sh_R_ry", 0.0))))
        ra["max_arm_abd_rad"], ra["final_arm_abd_rad"] = max(ra["max_arm_abd_rad"], abd), abd
        if idx == 3: ra["p3_min_arm_abd_rad"] = min(ra["p3_min_arm_abd_rad"], abd)
        if any(k.startswith(_ARM_PREF) and abs(v) > 1e-6 for k, v in cmd.items()):
            ra["arms_zero_nm_ok"] = False
            if idx == 6: ra["p6_max_arm_tau_nm"] = max(ra["p6_max_arm_tau_nm"], max(abs(v) for k, v in cmd.items() if k.startswith(_ARM_PREF)))
        ra["phase_steps"][idx] = ra["phase_steps"].get(idx, 0) + 1
        ra["phase_r_share_sum"][idx] = ra["phase_r_share_sum"].get(idx, 0.0) + float(soles.right_n) / max(float(soles.total_n), 1.0)
        ra["phase_bl_sum"][idx] = ra["phase_bl_sum"].get(idx, 0.0) + float(soles.ball_ratio_left)
        ra["phase_br_sum"][idx] = ra["phase_br_sum"].get(idx, 0.0) + float(soles.ball_ratio_right)
        ra["phase_hal_sum"][idx] = ra["phase_hal_sum"].get(idx, 0.0) + float(getattr(soles, "hallux_n_left", 0.0)) + float(getattr(soles, "hallux_n_right", 0.0))
        ra["completed_phases"] = max(ra["completed_phases"], idx + 1)
        if adv and rs["phase_idx"] < len(phases) - 1: rs["phase_idx"], rs["phase_t"], rs["stable_t"] = rs["phase_idx"] + 1, 0.0, 0.0
        return cmd, exp_soles, relaxed, phase_lbl, done

