# -*- coding: utf-8 -*-
# subconscious_distal_atoms.py v1.4.0 (SWM-7a AI-Compact — 100% Pure v1.3.0 Physics)
import math
from subconscious_core import BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD, min_jerk_unit, min_jerk_unit_vel, ReadOnlySubconsciousBlock, Servo_PlumbedSpineAndNeck, Servo_UnipedalSphericalPillar, clamp, cos_ramp, fuse_unipedal_pillar_and_spine, level_ankle_targets, open_chain_leg_gravity_ff, read_unipedal_ego_frame
SUBCONSCIOUS_DISTAL_ATOMS_VERSION = '1.4.0'

def estimate_ego_hallux_rel_stance_xy(ank_rel_st_xy, prx: float, pry: float, q_hip_rx: float, q_hip_ry: float, q_hip_rz: float, q_knee_rx: float, q_ank_rx: float, q_ank_ry: float, q_ank_rz: float, foot_ball_len_m: float=0.155) -> list:
    pitch_foot = prx + q_hip_rx + q_knee_rx + q_ank_rx
    yaw_foot = q_hip_rz + 0.55 * q_ank_rz - 0.3 * (pry + q_hip_ry + q_ank_ry)
    horiz_proj = foot_ball_len_m * math.cos(clamp(pitch_foot, -1.2, 1.2))
    dx_toe = horiz_proj * math.sin(yaw_foot) - 0.035 * math.sin(pry + q_hip_ry + q_ank_ry)
    dy_toe = -horiz_proj * math.cos(yaw_foot)
    return [ank_rel_st_xy[0] + dx_toe, ank_rel_st_xy[1] + dy_toe]

def compute_shoelace_signed_area(xy_trace: list) -> float:
    n = len(xy_trace)
    if n < 6:
        return 0.0
    return 0.5 * sum((xy_trace[i][0] * xy_trace[(i + 1) % n][1] - xy_trace[(i + 1) % n][0] * xy_trace[i][1] for i in range(n)))

def _blend_leg_targets(snap_q: dict, sw: str, s: float, goal: dict) -> dict:
    return {j: snap_q[f"{j.split('_', 1)[0]}_{sw}_{j.split('_', 1)[1]}"] + s * (goal[j] - snap_q[f"{j.split('_', 1)[0]}_{sw}_{j.split('_', 1)[1]}"]) for j in ('hip_rx', 'hip_ry', 'hip_rz', 'knee_rx', 'ankle_rx', 'ankle_ry', 'ankle_rz', 'mtp_rx')}

def _record_circle_active_spans(caud: dict, key_prefix: str, hallux_xy: list, ank_xy: list, q: dict, sw: str) -> None:
    caud[f'{key_prefix}_hallux_xy'].append(list(hallux_xy))
    caud[f'{key_prefix}_ankle_xy'].append(list(ank_xy))
    for (span_k, q_k) in (('knee_active_span_rad', f'knee_{sw}_rx'), ('hip_rx_active_span_rad', f'hip_{sw}_rx'), ('ankle_ry_active_span_rad', f'ankle_{sw}_ry')):
        caud[span_k][0] = min(caud[span_k][0], q[q_k])
        caud[span_k][1] = max(caud[span_k][1], q[q_k])

class Atom_UnipedalDistalFootCircle(ReadOnlySubconsciousBlock):
    CLASS_ID = 'Atom_UnipedalDistalFootCircle'
    INHERITANCE_LAYER = 'Human'
    MOTION_MATURITY = 'invariante_multi_move'
    MORPHOLOGY_MATURITY = 'kandidat_1_body'
    DEFAULT_PARAMS = {'stance_side': 'L', 'effector_side': 'R', 'circle_diameter_m': 0.3, 'target_clearance_m': 0.072, 'reach_12h_duration_s': 1.65, 'pre_cw_dwell_s': 0.35, 'circle_duration_s': 3.8, 'do_cw': True, 'do_ccw': True, 'reversal_stop_dwell_s': 0.45, 'post_ccw_dwell_s': 0.35, 'retract_hover_duration_s': 1.35, 'retract_hover_knee_rad': 0.88, 'exit_min_clearance_m': 0.055, 'stance_left_margin_scale': 1.0}
    DOF_SIGNATURE = ('hip_sw_rx', 'hip_sw_ry', 'hip_sw_rz', 'knee_sw_rx', 'ankle_sw_rx', 'ankle_sw_ry', 'ankle_sw_rz', 'mtp_sw_rx')

    def _validate_params(self, merged: dict) -> None:
        if float(merged['retract_hover_knee_rad']) < 0.72:
            raise ValueError(f"D2-NO-GO VIOLATION: retract_hover_knee_rad={merged['retract_hover_knee_rad']} < 0.72 rad!")
        if not bool(merged['do_cw']) and (not bool(merged['do_ccw'])):
            raise ValueError('Atom_UnipedalDistalFootCircle requires do_cw or do_ccw to be True.')

    @staticmethod
    def _circle_synergy_targets(psi_rad: float, sw_sign: float, radius_scale: float, clr_trim_rad: float, prx: float) -> dict:
        (c_sag, s_lat) = (math.cos(psi_rad), math.sin(psi_rad))
        out_s = -sw_sign
        hip_rx_ref = -0.605 - 0.095 * radius_scale * c_sag - clr_trim_rad
        knee_rx_ref = 0.575 - 0.245 * radius_scale * c_sag
        hip_ry_bias = 0.03 * out_s
        ank_flat_rx = -(hip_rx_ref + knee_rx_ref + prx)
        return {'hip_rx': clamp(hip_rx_ref, -1.45, 0.25), 'hip_ry': clamp(hip_ry_bias + out_s * (0.138 * radius_scale) * s_lat, -0.52, 0.52), 'hip_rz': clamp(-out_s * (0.068 * radius_scale) * s_lat, -0.45, 0.45), 'knee_rx': clamp(knee_rx_ref, 0.12, 1.45), 'ankle_rx': clamp(ank_flat_rx + 0.215 + 0.055 * radius_scale * c_sag, -0.45, 0.62), 'ankle_ry': clamp(-hip_ry_bias + out_s * (0.155 * radius_scale) * s_lat, -0.34, 0.34), 'ankle_rz': clamp(-out_s * (0.115 * radius_scale) * s_lat, -0.26, 0.26), 'mtp_rx': -0.06}

    def start(self, ctx: dict, q_now: dict):
        ctx['circle_stage'] = 'lift_guard'
        ctx['t_stage'] = 0.0
        ctx['clr_int_rad'] = 0.0
        ctx['snap_circle_q'] = dict(q_now)
        ctx['snap_circle_q'].update(ctx.get('handoff', {}))
        ctx['circle_audit'] = {'airborne_sole_strictly_0n': True, 'min_airborne_ego_clearance_m': 9.9, 'max_airborne_ego_clearance_m': 0.0, 'cw_hallux_xy': [], 'ccw_hallux_xy': [], 'cw_ankle_xy': [], 'ccw_ankle_xy': [], 'mid_12h_stop_speed_rad_s': 9.9, 'cw_12h_closure_err_m': 9.9, 'ccw_12h_closure_err_m': 9.9, 'calf_active_peak_nm': 0.0, 'knee_active_span_rad': [9.9, -9.9], 'hip_rx_active_span_rad': [9.9, -9.9], 'ankle_ry_active_span_rad': [9.9, -9.9]}

    def step(self, organism, timeline, ctx: dict, spine_servo: Servo_PlumbedSpineAndNeck, pillar_servo: Servo_UnipedalSphericalPillar):
        p = self._params
        ef = read_unipedal_ego_frame(organism, ctx, p['stance_side'], advance_t_phase=False)
        (st, sw, q, qd) = (ef.st, ef.sw, ef.q, ef.qd)
        ctx['t_stage'] += ef.dt
        caud = ctx['circle_audit']
        if ef.fn_sw > 0.1:
            caud['airborne_sole_strictly_0n'] = False
        caud['min_airborne_ego_clearance_m'] = min(caud['min_airborne_ego_clearance_m'], ef.ego_clr_sw)
        caud['max_airborne_ego_clearance_m'] = max(caud['max_airborne_ego_clearance_m'], ef.ego_clr_sw)
        hallux_xy = estimate_ego_hallux_rel_stance_xy(ef.ank_rel_st_xy, ef.prx, ef.pry, q[f'hip_{sw}_rx'], q[f'hip_{sw}_ry'], q[f'hip_{sw}_rz'], q[f'knee_{sw}_rx'], q[f'ankle_{sw}_rx'], q[f'ankle_{sw}_ry'], q[f'ankle_{sw}_rz'])
        radius_scale = float(p['circle_diameter_m']) / 0.3
        tgt_clr = float(p['target_clearance_m'])
        stage = ctx['circle_stage']
        if stage in ('reach_12h', 'dwell_pre_cw', 'circle_cw', 'dwell_mid_12h', 'circle_ccw', 'dwell_post_ccw'):
            ctx['clr_int_rad'] = clamp(ctx['clr_int_rad'] + 0.55 * (tgt_clr - ef.ego_clr_sw) * ef.dt, -0.09, 0.12)
        clr_trim = ctx['clr_int_rad'] + 0.65 * clamp(tgt_clr - ef.ego_clr_sw, -0.04, 0.06)
        pose_12h = self._circle_synergy_targets(0.0, ef.sw_sign, radius_scale, clr_trim, ef.prx)
        y_goal = -0.036
        T_circ = float(p['circle_duration_s'])
        if stage == 'lift_guard':
            phase_lbl = f'P2a_vertical_clearance_guard_{sw}'
            s_g = cos_ramp(ctx['t_stage'] / 0.45)
            y_goal = -0.044 + s_g * 0.003
            h0 = ctx['snap_circle_q'][f'hip_{sw}_rx']
            k0 = ctx['snap_circle_q'].get('k_guard', q[f'knee_{sw}_rx'])
            (ank_rx, ank_ry) = level_ankle_targets(q, sw, ef.prx, ef.pry, pitch_offset=-0.02)
            tgt = {'hip_rx': h0 + s_g * (-0.48 - h0), 'hip_ry': q[f'hip_{st}_ry'] - 0.02 * ef.sw_sign, 'hip_rz': 0.0, 'knee_rx': max(k0, 0.56), 'ankle_rx': ank_rx, 'ankle_ry': ank_ry, 'ankle_rz': 0.0, 'mtp_rx': 0.0}
            if ctx['t_stage'] >= 0.42 and ef.ego_clr_sw >= 0.032 and (ef.fn_sw == 0.0):
                (ctx['circle_stage'], ctx['t_stage'], ctx['snap_circle_q']) = ('reach_12h', 0.0, dict(q))
        elif stage == 'reach_12h':
            phase_lbl = f'P2b_extend_brush_to_12h_{sw}'
            s_r = cos_ramp(ctx['t_stage'] / float(p['reach_12h_duration_s']))
            y_goal = -0.041 + s_r * 0.005
            tgt = _blend_leg_targets(ctx['snap_circle_q'], sw, s_r, pose_12h)
            if ctx['t_stage'] >= float(p['reach_12h_duration_s']) and abs(qd[f'knee_{sw}_rx']) < 0.16 and (ef.ego_clr_sw >= 0.028):
                (ctx['circle_stage'], ctx['t_stage']) = ('dwell_pre_cw', 0.0)
        elif stage == 'dwell_pre_cw':
            (phase_lbl, tgt) = (f'P2c_calm_12h_brush_poise_{sw}', pose_12h)
            if ctx['t_stage'] >= float(p['pre_cw_dwell_s']) and abs(ef.vx_st) < 0.032:
                go_cw = bool(p['do_cw'])
                ctx['circle_stage'] = 'circle_cw' if go_cw else 'circle_ccw'
                caud['start_12h_cw_xy' if go_cw else 'start_12h_ccw_xy'] = list(hallux_xy)
                ctx['t_stage'] = 0.0
        elif stage in ('circle_cw', 'circle_ccw'):
            is_cw = stage == 'circle_cw'
            phase_lbl = f'P3a_paint_circle_cw_30cm_{sw}' if is_cw else f'P3b_paint_circle_ccw_30cm_{sw}'
            psi = 2.0 * math.pi * cos_ramp(ctx['t_stage'] / T_circ)
            psi_dir = (+psi if sw == 'R' else -psi) if is_cw else -psi if sw == 'R' else +psi
            tgt = self._circle_synergy_targets(psi_dir, ef.sw_sign, radius_scale, clr_trim, ef.prx)
            _record_circle_active_spans(caud, 'cw' if is_cw else 'ccw', hallux_xy, ef.ank_rel_st_xy, q, sw)
            if ctx['t_stage'] >= T_circ:
                st_xy = caud.get('start_12h_cw_xy' if is_cw else 'start_12h_ccw_xy', hallux_xy)
                caud['cw_12h_closure_err_m' if is_cw else 'ccw_12h_closure_err_m'] = math.hypot(hallux_xy[0] - st_xy[0], hallux_xy[1] - st_xy[1])
                ctx['circle_stage'] = ('dwell_mid_12h' if bool(p['do_ccw']) else 'dwell_post_ccw') if is_cw else 'dwell_post_ccw'
                ctx['t_stage'] = 0.0
        elif stage == 'dwell_mid_12h':
            (phase_lbl, tgt) = (f'P3_mid_12h_reversal_stop_{sw}', pose_12h)
            j_spd = max(abs(qd[f'hip_{sw}_rx']), abs(qd[f'hip_{sw}_ry']), abs(qd[f'knee_{sw}_rx']))
            caud['mid_12h_stop_speed_rad_s'] = min(caud['mid_12h_stop_speed_rad_s'], j_spd)
            if ctx['t_stage'] >= float(p['reversal_stop_dwell_s']) and j_spd < 0.14:
                (ctx['circle_stage'], ctx['t_stage'], caud['start_12h_ccw_xy']) = ('circle_ccw', 0.0, list(hallux_xy))
        elif stage == 'dwell_post_ccw':
            (phase_lbl, tgt) = (f'P3c_finish_12h_poise_{sw}', pose_12h)
            if ctx['t_stage'] >= float(p['post_ccw_dwell_s']) and abs(qd[f'knee_{sw}_rx']) < 0.16:
                (ctx['circle_stage'], ctx['t_stage'], ctx['snap_circle_q']) = ('retract_hover', 0.0, dict(q))
        else:
            phase_lbl = f'P3d_retract_to_footprint_hover_{sw}'
            T_rh = float(p['retract_hover_duration_s'])
            s_ret = cos_ramp(ctx['t_stage'] / T_rh)
            y_goal = -0.036 + s_ret * -0.012
            (h_hover, k_hover) = (-0.56, float(p['retract_hover_knee_rad']))
            goal_hover = {'hip_rx': h_hover, 'hip_ry': q[f'hip_{st}_ry'], 'hip_rz': 0.0, 'knee_rx': k_hover, 'ankle_rx': -(h_hover + k_hover + ef.prx) - 0.02, 'ankle_ry': -(q[f'hip_{st}_ry'] + ef.pry), 'ankle_rz': 0.0, 'mtp_rx': 0.0}
            tgt = _blend_leg_targets(ctx['snap_circle_q'], sw, s_ret, goal_hover)
        (tau_hip_grav, tau_shank_grav) = open_chain_leg_gravity_ff(ef.prx, q[f'hip_{sw}_rx'], q[f'knee_{sw}_rx'], ef.scale_w, 26.5, 8.2)
        shank_world_pitch = ef.prx + q[f'hip_{sw}_rx'] + q[f'knee_{sw}_rx']
        tau_foot_grav = 1.35 * ef.scale_w * math.cos(clamp(shank_world_pitch + q[f'ankle_{sw}_rx'], -1.4, 1.4))
        tau_sw_ry_ff = 0.65 * pillar_servo.swing_leg_frontal_overhang_ff(ef.pry, q[f'hip_{sw}_ry'], w_leg=ef.w_leg, coeff=0.35)
        cmd = {f'hip_{sw}_rx': tau_hip_grav + 122.0 * ef.scale_w * (tgt['hip_rx'] - q[f'hip_{sw}_rx']) - 13.0 * qd[f'hip_{sw}_rx'], f'hip_{sw}_ry': tau_sw_ry_ff + 105.0 * ef.scale_w * (tgt['hip_ry'] - q[f'hip_{sw}_ry']) - 9.5 * qd[f'hip_{sw}_ry'], f'hip_{sw}_rz': 42.0 * ef.scale_w * (tgt['hip_rz'] - q[f'hip_{sw}_rz']) - 4.2 * qd[f'hip_{sw}_rz'], f'knee_{sw}_rx': tau_shank_grav + 92.0 * ef.scale_w * (tgt['knee_rx'] - q[f'knee_{sw}_rx']) - 9.5 * qd[f'knee_{sw}_rx'], f'ankle_{sw}_rx': tau_foot_grav + 30.0 * ef.scale_w * (tgt['ankle_rx'] - q[f'ankle_{sw}_rx']) - 2.8 * qd[f'ankle_{sw}_rx'], f'ankle_{sw}_ry': 28.0 * ef.scale_w * (tgt['ankle_ry'] - q[f'ankle_{sw}_ry']) - 2.5 * qd[f'ankle_{sw}_ry'], f'ankle_{sw}_rz': 20.0 * ef.scale_w * (tgt['ankle_rz'] - q[f'ankle_{sw}_rz']) - 1.9 * qd[f'ankle_{sw}_rz'], f'mtp_{sw}_rx': 12.0 * ef.scale_w * (tgt['mtp_rx'] - q[f'mtp_{sw}_rx']) - 1.2 * qd[f'mtp_{sw}_rx']}
        caud['calf_active_peak_nm'] = max(caud['calf_active_peak_nm'], cmd[f'ankle_{sw}_rx'])
        st_margin = float(p['stance_left_margin_scale']) if st == 'L' else 1.0
        fuse_unipedal_pillar_and_spine(cmd, organism, ef, ctx, spine_servo, pillar_servo, x_goal=ef.st_sign * 0.002, y_goal=y_goal, pry_ref=ef.st_sign * 0.024, stance_margin_scale=st_margin)
        T_rh = float(p['retract_hover_duration_s'])
        done = stage == 'retract_hover' and ctx['t_stage'] >= T_rh and (ef.ego_clr_sw >= min(float(p['exit_min_clearance_m']), 0.045)) and (ef.fn_sw == 0.0) and (abs(ef.vx_st) < 0.036 or ctx['t_stage'] >= T_rh + 0.45)
        return (cmd, (ef.w_tot, 0.0) if st == 'L' else (0.0, ef.w_tot), ['arms_L_R_0Nm'], phase_lbl, done)

def summarize_brush_audit(ctx: dict) -> dict:
    b = ctx.get('brush_audit') or {}
    n = max(1, int(b.get('active_brush_steps', 0)))
    heel_f = b.get('heel_free_steps', 0) / n
    feath_f = b.get('in_feather_window_steps', 0) / n
    mean_f = b.get('force_sum_n', 0.0) / n
    out_span = b.get('dx_outer_peak_m', 0.0) - b.get('dx_home_start_m', 0.0)
    ret_err = abs(b.get('dx_home_end_m', 0.0) - b.get('dx_home_start_m', 0.0))
    rev_spd = b.get('min_outer_dwell_speed_mps', 99.0) if b.get('dwell_steps', 0) > 0 else 99.0
    knee_deg = math.degrees(max(0.0, b.get('max_knee_rad', 0.0) - b.get('min_knee_rad', 99.0))) if b.get('active_brush_steps', 0) > 0 else 0.0
    gates = {'gate_heel_free_ge_90pct': heel_f >= 0.9, 'gate_feather_0p3_15n_ge_80pct': feath_f >= 0.8, 'gate_mean_2_to_8n': 2.0 <= mean_f <= 8.0, 'gate_peak_lt_22n': b.get('peak_feeler_force_n', 99.0) < 22.0, 'gate_clearance_le_4mm': b.get('max_feeler_clearance_m', 99.0) <= 0.004, 'gate_outward_10cm_ok': 0.085 <= out_span <= 0.125, 'gate_inward_return_ok': ret_err <= 0.015, 'gate_zero_corner_shave_stop_ok': rev_spd <= 0.025}
    return {'active_brush_steps': int(b.get('active_brush_steps', 0)), 'heel_free_time_frac': round(heel_f, 4), 'forefoot_feather_window_frac': round(feath_f, 4), 'mean_feeler_force_n': round(mean_f, 3), 'peak_feeler_force_n': round(float(b.get('peak_feeler_force_n', 0.0)), 3), 'max_feeler_clearance_m': round(float(b.get('max_feeler_clearance_m', 0.0)), 5), 'outward_brush_span_m': round(out_span, 4), 'inward_return_err_m': round(ret_err, 4), 'outer_reversal_min_speed_mps': round(rev_spd, 5), 'knee_compensation_span_deg': round(knee_deg, 2), 'mean_feeler_glide_ratio': round(b.get('feeler_glide_sum', 0.0) / n, 4), 'tactile_glide_feeling_frac': round(b.get('feeler_glide_active_steps', 0) / n, 4), 'exit_tuck_clearance_m': round(float(b.get('exit_tuck_clearance_m', 0.0)), 5), 'min_stance_load_frac': round(float(b.get('min_stance_load_frac', 1.0)), 4), **gates, 'coach_brush_gate_all_pass': all(gates.values())}

class Atom_UnipedalBarefootTactileBrush(ReadOnlySubconsciousBlock):
    CLASS_ID = 'Atom_UnipedalBarefootTactileBrush'
    INHERITANCE_LAYER = 'Human'
    MOTION_MATURITY = 'invariante_multi_move'
    MORPHOLOGY_MATURITY = 'kandidat_1_body'
    QUALIA_ID = 'FEEL_PLANTAR_TACTILE_GLIDE_001'
    DEFAULT_PARAMS = {'stance_side': 'R', 'feeler_side': 'L', 'peel_duration_s': 0.42, 'peel_max_duration_s': 0.95, 'brush_out_duration_s': 2.4, 'brush_out_max_duration_s': 3.25, 'outer_dwell_s': 0.36, 'outer_dwell_max_s': 0.7, 'brush_in_duration_s': 2.4, 'brush_in_max_duration_s': 3.25, 'unweight_tuck_duration_s': 0.78, 'unweight_tuck_max_duration_s': 1.25, 'brush_amplitude_m': 0.09, 'max_safe_dx_outer_m': 0.294, 'target_forefoot_force_n': 4.6, 'heel_unloaded_gate_n': 1.0, 'nominal_foot_pitch_rad': 0.145, 'max_extra_feeler_pitch_rad': 0.065, 'ball_drop_lever_m': 0.038, 'thigh_shank_len_m': 0.83, 'lateral_arc_radius_m': 0.855, 'tuck_fold_rad': 0.28, 'tuck_exit_min_clearance_m': 0.035, 'frontal_grav_moment_nm': 44.0, 'airborne_frontal_grav_moment_nm': 36.0, 'passive_hip_ry_capsule_kp_nm_per_rad': 15.1, 'kp_hip_rx': 36.0, 'kd_hip_rx': 3.8, 'kp_hip_ry': 52.0, 'kd_hip_ry': 6.2, 'kp_hip_rz': 24.0, 'kd_hip_rz': 2.4, 'kp_knee_rx': 34.0, 'kd_knee_rx': 3.6, 'kp_ankle_rx': 24.0, 'kd_ankle_rx': 2.0, 'kp_ankle_ry': 20.0, 'kd_ankle_ry': 1.8, 'kp_ankle_rz': 14.0, 'kd_ankle_rz': 1.2, 'kp_mtp_rx': 6.5, 'kd_mtp_rx': 0.55, 'kp_dx_vernier_nm_per_m': 46.0, 'kd_vx_vernier_nm_per_mps': 5.5, 'kp_dy_vernier_nm_per_m': 22.0, 'kd_vy_vernier_nm_per_mps': 3.2, 'dx_outer_tol_m': 0.013, 'dx_home_tol_m': 0.0095, 'vx_reversal_stop_tol_mps': 0.024}
    DOF_SIGNATURE = ('hip_sw_rx', 'hip_sw_ry', 'hip_sw_rz', 'knee_sw_rx', 'ankle_sw_rx', 'ankle_sw_ry', 'ankle_sw_rz', 'mtp_sw_rx')

    def _validate_params(self, merged: dict) -> None:
        max_kp = max((float(merged[k]) for k in ('kp_hip_rx', 'kp_hip_ry', 'kp_hip_rz', 'kp_knee_rx', 'kp_ankle_rx', 'kp_ankle_ry', 'kp_ankle_rz', 'kp_mtp_rx')))
        if max_kp > BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD:
            raise ValueError(f'D2-NO-GO VIOLATION: Brush Kp ({max_kp:.1f}) > {BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD:.1f} Nm/rad!')
        if float(merged['target_forefoot_force_n']) >= 18.0 or float(merged['target_forefoot_force_n']) < 0.8:
            raise ValueError(f"D2-NO-GO VIOLATION: target_forefoot_force_n={merged['target_forefoot_force_n']} outside [0.8, 18.0) N!")
        if float(merged['tuck_exit_min_clearance_m']) < 0.032:
            raise ValueError(f"D2-NO-GO VIOLATION: tuck_exit_min_clearance_m={merged['tuck_exit_min_clearance_m']} < 0.032 m!")
        if float(merged['max_safe_dx_outer_m']) > 0.305:
            raise ValueError(f"D2-NO-GO VIOLATION: max_safe_dx_outer_m={merged['max_safe_dx_outer_m']} > 0.305 m!")

    def start(self, ctx: dict, q_now: dict, bal_now=None):
        p = self._params
        st = 'R' if p['stance_side'] == 'R' else 'L'
        sw = 'L' if st == 'R' else 'R'
        neut_leg = ctx.get('neut_leg', {}).get(sw, (0.045, 0.008, -0.056))
        q_neut = {f'hip_{sw}_rx': float(neut_leg[0]), f'hip_{sw}_ry': 0.0, f'hip_{sw}_rz': 0.0, f'knee_{sw}_rx': float(neut_leg[1]), f'ankle_{sw}_rx': float(neut_leg[2]), f'ankle_{sw}_ry': 0.0, f'ankle_{sw}_rz': 0.0, f'mtp_{sw}_rx': 0.0}
        q_start = {k: float(q_now.get(k, q_neut[k])) for k in q_neut}
        prx0 = float(getattr(bal_now, 'pelvis_pitch_rad', ctx.get('tare_prx', 0.0))) if bal_now is not None else float(ctx.get('tare_prx', 0.0))
        pry0 = float(getattr(bal_now, 'pelvis_roll_rad', 0.0)) if bal_now is not None else float(ctx.get('handoff', {}).get('pry', 0.0))
        dx_home = abs(float(ctx.get('dx_lr0', 0.19)))
        dy_home = float(ctx.get('dy_lr0', 0.0)) if sw == 'L' else -float(ctx.get('dy_lr0', 0.0))
        dx_outer = min(float(p['max_safe_dx_outer_m']), dx_home + float(p['brush_amplitude_m']))
        ho = ctx.get('handoff', {})
        ctx['brush_state'] = {'subphase': 'P2_peel', 't_sub': 0.0, 't_total': 0.0, 'q_neut': q_neut, 'q_start': q_start, 'pry_start_rad': pry0, 'pitch_start_rad': clamp(prx0 + q_start[f'hip_{sw}_rx'] + q_start[f'knee_{sw}_rx'] + q_start[f'ankle_{sw}_rx'], -0.06, 0.2), 'dx_home_m': dx_home, 'dx_outer_goal_m': dx_outer, 'dy_home_m': dy_home, 'prev_dx_m': None, 'prev_dy_m': None, 'vx_lp_mps': 0.0, 'vy_lp_mps': 0.0, 'dk_int': 0.0, 'dx_ry_int': 0.0, 'heel_pitch_int': 0.0, 'feeler_pitch_int': 0.0, 'hip_ry_outer_latched': 0.0, 'dx_outer_latched_m': dx_outer, 'q_tuck_start': {}, 'pitch_tuck_start': 0.0, 'pry_tuck_start': 0.0, 'p1_cx_st': float(ho.get('cx_st', -0.002 if st == 'R' else 0.002)), 'p1_cy_st': float(ho.get('cy_st', -0.043)), 'p1_pry': float(ho.get('pry', pry0))}
        ctx['brush_audit'] = {'active_brush_steps': 0, 'out_steps': 0, 'dwell_steps': 0, 'in_steps': 0, 'heel_free_steps': 0, 'in_feather_window_steps': 0, 'force_sum_n': 0.0, 'peak_feeler_force_n': 0.0, 'peak_heel_force_in_brush_n': 0.0, 'max_feeler_clearance_m': 0.0, 'dx_home_start_m': dx_home, 'dx_outer_peak_m': dx_home, 'dx_home_end_m': dx_home, 'min_outer_dwell_speed_mps': 99.0, 'min_knee_rad': 99.0, 'max_knee_rad': 0.0, 'feeler_glide_sum': 0.0, 'feeler_glide_active_steps': 0, 'exit_tuck_clearance_m': 0.0, 'min_stance_load_frac': 1.0, 'max_stance_slip': 0.0}

    def step(self, organism, timeline, ctx: dict, spine_servo: Servo_PlumbedSpineAndNeck, pillar_servo: Servo_UnipedalSphericalPillar):
        p = self._params
        ef = read_unipedal_ego_frame(organism, ctx, p['stance_side'], advance_t_phase=False)
        (st, sw, q, qd) = (ef.st, ef.sw, ef.q, ef.qd)
        out_s = -1.0 if sw == 'L' else +1.0
        dt_s = clamp(ef.dt, 0.0001, 0.05)
        bs = ctx['brush_state']
        ba = ctx['brush_audit']
        bs['t_sub'] += dt_s
        bs['t_total'] += dt_s
        dx_now = float(ef.prop.left_rel_right_xy_m[0]) if sw == 'L' else -float(ef.prop.right_rel_left_xy_m[0])
        dy_now = float(ef.prop.left_rel_right_xy_m[1]) if sw == 'L' else float(ef.prop.right_rel_left_xy_m[1])
        if bs['prev_dx_m'] is None:
            (bs['prev_dx_m'], bs['prev_dy_m']) = (dx_now, dy_now)
        alpha_v = dt_s / (0.025 + dt_s)
        bs['vx_lp_mps'] += alpha_v * ((dx_now - bs['prev_dx_m']) / dt_s - bs['vx_lp_mps'])
        bs['vy_lp_mps'] += alpha_v * ((dy_now - bs['prev_dy_m']) / dt_s - bs['vy_lp_mps'])
        (bs['prev_dx_m'], bs['prev_dy_m']) = (dx_now, dy_now)
        pads = ef.soles.pads_n
        (f_heel, f_sw, clr_sw) = (float(pads.get(f'heel_{sw}', 0.0)), ef.fn_sw, ef.ego_clr_sw)
        glide_ratio = float(getattr(ef.soles, 'feeler_glide_ratio', 0.0))
        hip_ry_now = float(q[f'hip_{sw}_ry'])
        hip_st_ry_now = float(q[f'hip_{st}_ry'])
        hip_st_rx_now = float(q[f'hip_{st}_rx'])
        if bs['t_total'] <= 2.0 * dt_s:
            bs['q_start'][f'hip_{sw}_ry'] = hip_ry_now - out_s * (dx_now - bs['dx_home_m']) / float(p['lateral_arc_radius_m'])
        hip_ry_home = bs['q_start'][f'hip_{sw}_ry']
        arc_r = float(p['lateral_arc_radius_m'])
        hip_ry_outer_nom = hip_ry_home + out_s * ((bs['dx_outer_goal_m'] - bs['dx_home_m']) / arc_r)
        lim_hip_ry = hip_ry_home + out_s * ((float(p['max_safe_dx_outer_m']) - bs['dx_home_m'] + 0.008) / arc_r)

        def _cap_outer_ry(val: float) -> float:
            return max(lim_hip_ry, val) if out_s < 0.0 else min(lim_hip_ry, val)

        def _upd_tactile(f_h_eff: float) -> None:
            err_f = f_sw - float(p['target_forefoot_force_n'])
            bs['dk_int'] = clamp(bs['dk_int'] + 0.03 * (1.45 if f_sw < 1.5 else 1.0) * err_f * dt_s, -0.22, 0.34)
            bs['heel_pitch_int'] = clamp(bs['heel_pitch_int'] + 0.04 * (f_h_eff - 0.1) * dt_s, 0.0, 0.08) if f_h_eff > 0.25 else max(0.0, bs['heel_pitch_int'] - 0.008 * dt_s)
            if f_sw < 2.4:
                bs['feeler_pitch_int'] = clamp(bs['feeler_pitch_int'] + 0.075 * (2.4 - f_sw) * dt_s, 0.0, float(p['max_extra_feeler_pitch_rad']))
            elif f_sw > 5.5:
                bs['feeler_pitch_int'] = max(0.0, bs['feeler_pitch_int'] - 0.07 * (f_sw - 5.5) * dt_s)

        def _rec_brush() -> None:
            ba['active_brush_steps'] += 1
            ba['heel_free_steps'] += int(f_heel < float(p['heel_unloaded_gate_n']))
            ba['in_feather_window_steps'] += int(0.3 <= f_sw <= 15.0)
            ba['force_sum_n'] += f_sw
            ba['peak_feeler_force_n'] = max(ba['peak_feeler_force_n'], f_sw)
            ba['peak_heel_force_in_brush_n'] = max(ba['peak_heel_force_in_brush_n'], f_heel)
            ba['max_feeler_clearance_m'] = max(ba['max_feeler_clearance_m'], clr_sw)
            ba['dx_outer_peak_m'] = max(ba['dx_outer_peak_m'], dx_now)
            ba['dx_home_end_m'] = dx_now
            ba['min_knee_rad'] = min(ba['min_knee_rad'], float(q[f'knee_{sw}_rx']))
            ba['max_knee_rad'] = max(ba['max_knee_rad'], float(q[f'knee_{sw}_rx']))
            ba['feeler_glide_sum'] += glide_ratio
            ba['feeler_glide_active_steps'] += int(0.3 <= f_sw < 22.0 and glide_ratio > 0.15)
            ba['min_stance_load_frac'] = min(ba['min_stance_load_frac'], ef.fn_st / max(1.0, ef.w_tot))
            ba['max_stance_slip'] = max(ba['max_stance_slip'], float(ef.soles.peak_slip_ratio))
        (y_nudge, vernier_ry_scale, caps_weight, done) = (0.0, 1.0, 1.0, False)
        sub = bs['subphase']
        if sub == 'P2_peel':
            u_p = min_jerk_unit(bs['t_sub'] / float(p['peel_duration_s']))
            foot_pitch_base = (1.0 - u_p) * bs['pitch_start_rad'] + u_p * float(p['nominal_foot_pitch_rad'])
            (dx_ref, vx_ref, hip_ry_vel_ref, out_frac) = (bs['dx_home_m'], 0.0, 0.0, 0.0)
            bs['dx_ry_int'] = clamp(bs['dx_ry_int'] - out_s * 0.14 * (dx_now - dx_ref) * dt_s, -0.025, 0.025)
            hip_ry_ref = hip_ry_home + bs['dx_ry_int']
            _upd_tactile(f_heel if u_p > 0.55 else 0.0)
            if bs['t_sub'] >= float(p['peel_duration_s']) and f_heel < float(p['heel_unloaded_gate_n']) and (1.8 <= f_sw <= 12.0) and (clr_sw <= 0.0025) or bs['t_sub'] >= float(p['peel_max_duration_s']):
                (bs['subphase'], bs['t_sub']) = ('P2_brush_out', 0.0)
        elif sub == 'P2_brush_out':
            T_o = float(p['brush_out_duration_s'])
            u_o = bs['t_sub'] / T_o
            (s_o, ds_o) = (min_jerk_unit(u_o), min_jerk_unit_vel(u_o, T_o))
            (out_frac, foot_pitch_base) = (s_o, float(p['nominal_foot_pitch_rad']))
            dx_ref = (1.0 - s_o) * bs['dx_home_m'] + s_o * bs['dx_outer_goal_m']
            vx_ref = (bs['dx_outer_goal_m'] - bs['dx_home_m']) * ds_o
            bs['dx_ry_int'] = clamp(bs['dx_ry_int'] - out_s * 0.35 * (dx_now - dx_ref) * dt_s, -0.025, 0.025)
            hip_ry_ref = _cap_outer_ry((1.0 - s_o) * hip_ry_home + s_o * hip_ry_outer_nom + bs['dx_ry_int'])
            hip_ry_vel_ref = (hip_ry_outer_nom - hip_ry_home) * ds_o
            _upd_tactile(f_heel)
            ba['out_steps'] += 1
            _rec_brush()
            if bs['t_sub'] >= T_o and abs(dx_now - bs['dx_outer_goal_m']) <= float(p['dx_outer_tol_m']) and (abs(bs['vx_lp_mps']) <= float(p['vx_reversal_stop_tol_mps'])) or bs['t_sub'] >= float(p['brush_out_max_duration_s']):
                (bs['hip_ry_outer_latched'], bs['dx_outer_latched_m']) = (hip_ry_ref, dx_now)
                (bs['subphase'], bs['t_sub']) = ('P2_outer_dwell', 0.0)
        elif sub == 'P2_outer_dwell':
            (out_frac, foot_pitch_base) = (1.0, float(p['nominal_foot_pitch_rad']))
            (dx_ref, vx_ref, hip_ry_vel_ref, vernier_ry_scale) = (bs['dx_outer_latched_m'], 0.0, 0.0, 0.0)
            hip_ry_ref = _cap_outer_ry(bs['hip_ry_outer_latched'])
            _upd_tactile(f_heel)
            ba['dwell_steps'] += 1
            ba['min_outer_dwell_speed_mps'] = min(ba['min_outer_dwell_speed_mps'], abs(bs['vx_lp_mps']))
            _rec_brush()
            if bs['t_sub'] >= float(p['outer_dwell_s']) and abs(bs['vx_lp_mps']) <= float(p['vx_reversal_stop_tol_mps']) or bs['t_sub'] >= float(p['outer_dwell_max_s']):
                (bs['hip_ry_outer_latched'], bs['dx_outer_latched_m'], bs['dx_ry_int']) = (hip_ry_now, dx_now, 0.0)
                (bs['subphase'], bs['t_sub']) = ('P2_brush_in', 0.0)
        elif sub == 'P2_brush_in':
            T_i = float(p['brush_in_duration_s'])
            u_i = bs['t_sub'] / T_i
            (s_i, ds_i) = (min_jerk_unit(u_i), min_jerk_unit_vel(u_i, T_i))
            (out_frac, foot_pitch_base) = (1.0 - s_i, float(p['nominal_foot_pitch_rad']))
            dx_ref = (1.0 - s_i) * bs['dx_outer_latched_m'] + s_i * bs['dx_home_m']
            vx_ref = (bs['dx_home_m'] - bs['dx_outer_latched_m']) * ds_i
            bs['dx_ry_int'] = clamp(bs['dx_ry_int'] - out_s * 0.35 * (dx_now - dx_ref) * dt_s, -0.038, 0.038)
            hip_ry_ref = (1.0 - s_i) * bs['hip_ry_outer_latched'] + s_i * hip_ry_home + bs['dx_ry_int']
            hip_ry_vel_ref = (hip_ry_home - bs['hip_ry_outer_latched']) * ds_i
            _upd_tactile(f_heel)
            ba['in_steps'] += 1
            _rec_brush()
            if bs['t_sub'] >= T_i and abs(dx_now - bs['dx_home_m']) <= float(p['dx_home_tol_m']) and (abs(bs['vx_lp_mps']) <= float(p['vx_reversal_stop_tol_mps'])) or bs['t_sub'] >= float(p['brush_in_max_duration_s']):
                bs['q_tuck_start'] = {k: float(q[k]) for k in bs['q_neut']}
                bs['pitch_tuck_start'] = clamp(ef.prx + float(q[f'hip_{sw}_rx']) + float(q[f'knee_{sw}_rx']) + float(q[f'ankle_{sw}_rx']), -0.05, 0.28)
                bs['pry_tuck_start'] = ef.pry
                (bs['subphase'], bs['t_sub']) = ('P2_unweight_tuck', 0.0)
        else:
            T_t = float(p['unweight_tuck_duration_s'])
            s_tuck = min_jerk_unit(bs['t_sub'] / T_t)
            (out_frac, foot_pitch_base, dx_ref, vx_ref, hip_ry_vel_ref) = (0.0, (1.0 - s_tuck) * bs['pitch_tuck_start'], bs['dx_home_m'], 0.0, 0.0)
            caps_weight = clamp(f_sw / 3.5, 0.0, 1.0) * (1.0 - s_tuck)
            vernier_ry_scale = 1.0 - 0.55 * s_tuck
            hip_ry_ref = (1.0 - s_tuck) * bs['q_tuck_start'][f'hip_{sw}_ry'] + s_tuck * hip_st_ry_now
            y_nudge = -0.004 * s_tuck
            ba['exit_tuck_clearance_m'] = clr_sw
            if bs['t_sub'] >= T_t and f_sw == 0.0 and (clr_sw >= float(p['tuck_exit_min_clearance_m'])) and (abs(float(qd[f'knee_{sw}_rx'])) <= 0.16) or bs['t_sub'] >= float(p['unweight_tuck_max_duration_s']):
                done = True
        sub_now = bs['subphase']
        if sub_now == 'P2_unweight_tuck':
            s_tuck = min_jerk_unit(bs['t_sub'] / float(p['unweight_tuck_duration_s']))
            foot_pitch_cmd = foot_pitch_base
            k_tuck_goal = max(0.005, bs['q_neut'][f'knee_{sw}_rx']) + 2.0 * float(p['tuck_fold_rad'])
            h_tuck_goal = hip_st_rx_now - float(p['tuck_fold_rad'])
            knee_ref = clamp((1.0 - s_tuck) * bs['q_tuck_start'][f'knee_{sw}_rx'] + s_tuck * k_tuck_goal, 0.02, 0.95)
            hip_rx_ref = clamp((1.0 - s_tuck) * bs['q_tuck_start'][f'hip_{sw}_rx'] + s_tuck * h_tuck_goal, -0.85, 0.35)
            (ank_flat_rx, ank_flat_ry) = level_ankle_targets(q, sw, ef.prx, ef.pry)
            (ankle_rx_ref, ankle_ry_ref) = (clamp(ank_flat_rx + foot_pitch_cmd, -0.5, 0.62), clamp(ank_flat_ry, -0.32, 0.32))
            mtp_rx_ref = clamp((1.0 - s_tuck) * bs['q_tuck_start'][f'mtp_{sw}_rx'], -0.85, 0.25)
            suggested_pry_ref = (1.0 - s_tuck) * bs['pry_tuck_start'] + s_tuck * (ef.st_sign * 0.024)
        else:
            foot_pitch_cmd = foot_pitch_base + bs['heel_pitch_int'] + bs['feeler_pitch_int']
            roll_start = bs['pry_start_rad'] + bs['q_start'][f'hip_{sw}_ry']
            roll_now = ef.pry + hip_ry_now
            dz_ball = float(p['ball_drop_lever_m']) * max(0.0, math.sin(max(0.0, foot_pitch_cmd)) - math.sin(max(0.0, bs['pitch_start_rad'])))
            dz_abd = 0.892 * max(0.0, math.cos(roll_start) - math.cos(roll_now))
            k_base = max(0.02, bs['q_start'][f'knee_{sw}_rx'])
            dk_geom = 2.0 * math.acos(clamp(math.cos(0.5 * k_base) - (dz_ball - dz_abd) / float(p['thigh_shank_len_m']), 0.85, 0.99995)) - bs['q_start'][f'knee_{sw}_rx']
            dk_prop = 0.011 * max(0.0, f_sw - 5.6)
            dk_ref = clamp(dk_geom + bs['dk_int'] + dk_prop, -0.22, 0.68)
            ank_fast_yield = clamp(0.0045 * max(0.0, f_sw - 5.6), 0.0, 0.045)
            knee_ref = clamp(bs['q_start'][f'knee_{sw}_rx'] + dk_ref, 0.012, 0.9)
            hip_rx_ref = clamp(bs['q_start'][f'hip_{sw}_rx'] - 0.5 * (knee_ref - bs['q_start'][f'knee_{sw}_rx']), -0.85, 0.35)
            (ank_flat_rx, ank_flat_ry) = level_ankle_targets(q, sw, ef.prx, ef.pry)
            (ankle_rx_ref, ankle_ry_ref) = (clamp(ank_flat_rx + foot_pitch_cmd - ank_fast_yield, -0.5, 0.62), clamp(0.9 * ank_flat_ry, -0.32, 0.32))
            mtp_rx_ref = clamp(-0.82 * foot_pitch_cmd, -0.85, 0.25)
            suggested_pry_ref = -ef.st_sign * 0.018 * out_frac
        scale_leg = ef.w_leg / 122.7231
        grav_m = float(p['airborne_frontal_grav_moment_nm']) + caps_weight * (float(p['frontal_grav_moment_nm']) - float(p['airborne_frontal_grav_moment_nm']))
        tau_grav_ry = grav_m * scale_leg * math.sin(clamp(ef.pry + hip_ry_now, -0.5, 0.5))
        tau_caps_ry = caps_weight * float(p['passive_hip_ry_capsule_kp_nm_per_rad']) * scale_leg * clamp(hip_ry_ref, -0.32, 0.32)
        tau_fric_ry = out_s * caps_weight * clamp(0.72 * min(f_sw, 8.0) * 0.86 * math.tanh(vx_ref / 0.02), -4.8, 4.8)
        (ff_hrx, ff_krx) = open_chain_leg_gravity_ff(ef.prx, float(q[f'hip_{sw}_rx']), float(q[f'knee_{sw}_rx']), scale_leg, 26.5, 8.36, include_prx_in_thigh=True)
        (ff_hry, ff_arx) = (tau_grav_ry + tau_caps_ry + tau_fric_ry, -0.45 * scale_leg)
        tau_vernier_ry = -out_s * vernier_ry_scale * clamp(float(p['kp_dx_vernier_nm_per_m']) * (dx_now - dx_ref) + float(p['kd_vx_vernier_nm_per_mps']) * (bs['vx_lp_mps'] - vx_ref), -6.5, 6.5)
        tau_vernier_rx = clamp(-float(p['kp_dy_vernier_nm_per_m']) * (dy_now - bs['dy_home_m']) + float(p['kd_vy_vernier_nm_per_mps']) * bs['vy_lp_mps'], -3.0, 3.0)
        fence_m = float(p['max_safe_dx_outer_m']) - dx_now
        tau_fence = -out_s * clamp(12.0 * bs['vx_lp_mps'] + 180.0 * max(0.0, -fence_m), 0.0, 9.0) if fence_m < 0.008 and bs['vx_lp_mps'] > 0.0 else 0.0
        cmd = {f'hip_{sw}_rx': clamp(ff_hrx + float(p['kp_hip_rx']) * (hip_rx_ref - float(q[f'hip_{sw}_rx'])) - float(p['kd_hip_rx']) * float(qd[f'hip_{sw}_rx']) + tau_vernier_rx, -28.0, 28.0), f'hip_{sw}_ry': clamp(ff_hry + float(p['kp_hip_ry']) * (hip_ry_ref - hip_ry_now) + float(p['kd_hip_ry']) * (hip_ry_vel_ref - float(qd[f'hip_{sw}_ry'])) + tau_vernier_ry + tau_fence, -34.0, 34.0), f'hip_{sw}_rz': clamp(float(p['kp_hip_rz']) * (bs['q_neut'][f'hip_{sw}_rz'] - float(q[f'hip_{sw}_rz'])) - float(p['kd_hip_rz']) * float(qd[f'hip_{sw}_rz']), -12.0, 12.0), f'knee_{sw}_rx': clamp(ff_krx + float(p['kp_knee_rx']) * (knee_ref - float(q[f'knee_{sw}_rx'])) - float(p['kd_knee_rx']) * float(qd[f'knee_{sw}_rx']), -28.0, 28.0), f'ankle_{sw}_rx': clamp(ff_arx + float(p['kp_ankle_rx']) * (ankle_rx_ref - float(q[f'ankle_{sw}_rx'])) - float(p['kd_ankle_rx']) * float(qd[f'ankle_{sw}_rx']), -14.0, 14.0), f'ankle_{sw}_ry': clamp(float(p['kp_ankle_ry']) * (ankle_ry_ref - float(q[f'ankle_{sw}_ry'])) - float(p['kd_ankle_ry']) * float(qd[f'ankle_{sw}_ry']), -10.0, 10.0), f'ankle_{sw}_rz': clamp(float(p['kp_ankle_rz']) * (bs['q_neut'][f'ankle_{sw}_rz'] - float(q[f'ankle_{sw}_rz'])) - float(p['kd_ankle_rz']) * float(qd[f'ankle_{sw}_rz']), -6.0, 6.0), f'mtp_{sw}_rx': clamp(float(p['kp_mtp_rx']) * (mtp_rx_ref - float(q[f'mtp_{sw}_rx'])) - float(p['kd_mtp_rx']) * float(qd[f'mtp_{sw}_rx']), -5.0, 5.0)}
        blend_in = min(1.0, bs['t_total'] / 0.35)
        x_goal = (1.0 - blend_in) * bs['p1_cx_st'] + blend_in * (ef.st_sign * 0.002)
        y_goal = (1.0 - blend_in) * bs['p1_cy_st'] + blend_in * (-0.044 + y_nudge)
        pry_ref = (1.0 - blend_in) * bs['p1_pry'] + blend_in * suggested_pry_ref
        fuse_unipedal_pillar_and_spine(cmd, organism, ef, ctx, spine_servo, pillar_servo, x_goal, y_goal, pry_ref)
        is_air_tuck = sub_now == 'P2_unweight_tuck' and f_sw == 0.0
        relaxed = ['arms_L_R_0Nm'] if is_air_tuck else [f'leg_{sw}_tactile_brush', 'arms_L_R_0Nm']
        exp_f_sw = 0.0 if sub_now == 'P2_unweight_tuck' else float(p['target_forefoot_force_n'])
        exp_soles = (exp_f_sw, ef.w_tot - exp_f_sw) if st == 'R' else (ef.w_tot - exp_f_sw, exp_f_sw)
        return (cmd, exp_soles, relaxed, f'P2_subconscious_barefoot_brush_{sub_now}', done)
