# -*- coding: utf-8 -*-
# subconscious_atoms.py v1.4.0 (SWM-7a AI-Compact — Pure v1.3.0 Physics + Auto Feeler-Handoff Preset)
import math
from subconscious_core import ReadOnlySubconsciousBlock, Servo_PlumbedSpineAndNeck, Servo_UnipedalSphericalPillar, clamp, cos_ramp, fuse_unipedal_pillar_and_spine, level_ankle_targets, min_jerk, open_chain_leg_gravity_ff, read_unipedal_ego_frame, update_ego_velocities
from subconscious_step_atoms import Atom_Bipedal2DWeightRock, Atom_StepCloseToLighthouse, summarize_rock_audit, summarize_step_close_audit
from subconscious_distal_atoms import Atom_UnipedalBarefootTactileBrush, Atom_UnipedalDistalFootCircle, compute_shoelace_signed_area, estimate_ego_hallux_rel_stance_xy, summarize_brush_audit
SUBCONSCIOUS_ATOMS_VERSION = '1.4.0'
FREE_AIR_SPRING_GATE_SOLE_N = 1.0
_INT_KEYS = ('int_x', 'int_y', 'int_prx', 'int_pry', 'int_rz')

class Atom_QuietBipedalReset(ReadOnlySubconsciousBlock):
    CLASS_ID = 'Atom_QuietBipedalReset'
    INHERITANCE_LAYER = 'Human'
    MOTION_MATURITY = 'invariante_multi_move'
    DEFAULT_PARAMS = {'phase_label': 'P5_true_bipedal_center_reset', 'min_dwell_s': 0.95, 'capture_p0_baseline': False, 're_tare_from_current': False, 'is_final_stand': False, 'max_force_diff_n': 22.0, 'max_com_x_m': 0.014, 'max_vel_x_mps': 0.025}
    DOF_SIGNATURE = ('legs_bilateral_16dof', 'spine_3syn', 'neck_3dof')

    def start(self, ctx: dict, q_now: dict):
        ctx['t_phase'] = 0.0
        ctx['snap_q'] = dict(q_now)

    def step(self, organism, timeline, ctx: dict, spine_servo=None, pillar_servo=None):
        p = self._params
        dt = ctx['dt']
        bal = organism.get_balance_loss()
        soles = organism.get_sole_sense()
        prop = organism.get_proprioception()
        q = prop.qpos
        update_ego_velocities(ctx, bal, q)
        ctx['t_phase'] += dt
        decay = max(0.0, 1.0 - dt / 0.1)
        ctx['int_x_sh'] = 0.0
        for ik in _INT_KEYS:
            ctx[ik] = 0.0 if abs(ctx[ik]) < 1e-05 else ctx[ik] * decay
        ctx['rz_latched']['L'] = False
        ctx['rz_latched']['R'] = False
        cmd = organism.get_bipedal_stand_reflex()
        ctx['prev_bipedal_cmd'] = dict(cmd)
        half_w = 0.5 * ctx['w_tot']
        scale_w = ctx['w_tot'] / 588.6
        retare = bool(p.get('re_tare_from_current', False))
        pads_ok = soles.left_n > 180.0 * scale_w and soles.right_n > 180.0 * scale_w if retare else all((v > 35.0 * scale_w for v in soles.pads_n.values()))
        sym_ok = pads_ok and abs(soles.left_n - soles.right_n) <= float(p['max_force_diff_n']) * scale_w and (abs(bal.com_rel_midfoot_xy[0]) <= float(p['max_com_x_m'])) and (abs(ctx['vel_rel']['mid'][0]) <= float(p['max_vel_x_mps']))
        done = False
        if ctx['t_phase'] >= float(p['min_dwell_s']) and sym_ok:
            for ik in _INT_KEYS:
                ctx[ik] = 0.0
            if p['capture_p0_baseline'] or retare:
                ctx['after_p0_cold_start'] = bool(p['capture_p0_baseline'])
                ctx['tare_prx'] = bal.pelvis_pitch_rad
                for s in ('L', 'R'):
                    ctx['neut_leg'][s] = (q[f'hip_{s}_rx'], q[f'knee_{s}_rx'], q[f'ankle_{s}_rx'])
                (ctx['dx_lr0'], ctx['dy_lr0']) = (prop.left_rel_right_xy_m[0], prop.left_rel_right_xy_m[1])
            if p['is_final_stand']:
                ctx['audit']['final_stand_recovered'] = True
            elif not p['capture_p0_baseline']:
                ctx['after_p0_cold_start'] = False
                ctx['audit']['center_reset_integrators_zero'] = True
            done = True
        return (cmd, (half_w, half_w), ['arms_L_R_0Nm'], str(p['phase_label']), done)

class Atom_ShiftToSingleSupport(ReadOnlySubconsciousBlock):
    CLASS_ID = 'Atom_ShiftToSingleSupport'
    INHERITANCE_LAYER = 'Human'
    MOTION_MATURITY = 'invariante_multi_move'
    DEFAULT_PARAMS = {'stance_side': 'R', 'shift_duration_s': 2.05, 'left_cold_start_duration_s': 2.15, 'auto_left_cold_margin': True, 'in_shift_pelvic_roll_rad': 0.009, 'unweight_pelvic_hike_rad': 0.024, 'codman_latch_sole_n': 55.0, 'overhang_gate_sole_n': 6.5, 'overhang_coeff': 0.35, 'unloading_gate_n': 5.0, 'unloading_dwell_s': 0.1, 'exit_clearance_m': 0.015, 'feeler_handoff_mode': False}
    DOF_SIGNATURE = ('stance_leg_8dof', 'unloading_leg_8dof')

    def __init__(self, **override_params):
        has_explicit_dur = 'shift_duration_s' in override_params
        if override_params.get('feeler_handoff_mode'):
            for (k_fh, v_fh) in (('shift_duration_s', 1.85), ('unweight_pelvic_hike_rad', 0.0), ('unloading_gate_n', 8.5), ('unloading_dwell_s', 0.06), ('exit_clearance_m', 0.0)):
                override_params.setdefault(k_fh, v_fh)
            has_explicit_dur = True
        super().__init__(**override_params)
        object.__setattr__(self, '_explicit_shift_dur', has_explicit_dur)

    def start(self, ctx: dict, q_now: dict, bal_now):
        st = self._params['stance_side']
        rel_xy = bal_now.com_rel_right_xy if st == 'R' else bal_now.com_rel_left_xy
        (ctx['subphase'], ctx['t_phase'], ctx['int_x_sh']) = ('shift', 0.0, 0.0)
        (ctx['unload_dwell_s'], ctx['feeler_dwell_s'], ctx['al_unw']) = (0.0, 0.0, 0.0)
        ctx['h_sw_planted'] = {'L': q_now['hip_L_rx'], 'R': q_now['hip_R_rx']}
        ctx['k_sw_planted'] = {'L': q_now['knee_L_rx'], 'R': q_now['knee_R_rx']}
        ctx['snap_q'] = dict(q_now, cx0=rel_xy[0], cy0=rel_xy[1])

    def step(self, organism, timeline, ctx: dict, spine_servo: Servo_PlumbedSpineAndNeck, pillar_servo: Servo_UnipedalSphericalPillar):
        p = self._params
        ef = read_unipedal_ego_frame(organism, ctx, p['stance_side'])
        (st, sw, q, qd) = (ef.st, ef.sw, ef.q, ef.qd)
        (dt, w_tot, scale_w) = (ef.dt, ef.w_tot, ef.scale_w)
        ov_coeff = float(p['overhang_coeff'])
        if ef.fn_sw < float(p['codman_latch_sole_n']) * scale_w and (not ctx['rz_latched'][st]):
            ctx['tare_hip_rz'][st] = q[f'hip_{st}_rz']
            ctx['rz_latched'][st] = True
        cmd = {}
        relaxed = ['arms_L_R_0Nm']
        if ctx['subphase'] == 'shift':
            phase_lbl = 'P1a_flat_sole_shift_onto_right' if st == 'R' else 'P6a_flat_sole_shift_onto_left'
            use_cold_l = st == 'L' and bool(p.get('auto_left_cold_margin', True)) and (not getattr(self, '_explicit_shift_dur', False))
            T_sh = float(p['left_cold_start_duration_s'] if use_cold_l else p['shift_duration_s'])
            x_goal = ef.st_sign * 0.002
            (xr, vr, ar) = min_jerk(ctx['t_phase'], T_sh, ctx['snap_q']['cx0'], x_goal)
            s_prog = clamp(ctx['t_phase'] / T_sh, 0.0, 1.0)
            s_smooth = cos_ramp(s_prog)
            err_x = ef.cx_st - xr
            if s_prog > 0.55 and abs(err_x) < 0.03:
                ctx['int_x_sh'] = clamp(ctx['int_x_sh'] + err_x * dt, -0.04, 0.04)
            xcop_cmd = xr - ar / ef.w0_sq + 2.25 * (err_x + (ef.vx_st - vr) / ef.w0) + 0.55 * ctx['int_x_sh']
            w_sw_des = clamp(xcop_cmd * -ef.st_sign / ef.span_x, 0.0, 1.0)
            w_st_des = 1.0 - w_sw_des
            exp_soles = (w_tot * w_sw_des, w_tot * w_st_des) if st == 'R' else (w_tot * w_st_des, w_tot * w_sw_des)
            tot_fn = max(ef.soles.total_n, 250.0 * scale_w)
            tau_rem = w_tot * (xcop_cmd - ef.fn_sw / tot_fn * (-ef.st_sign * ef.span_x))
            lim_st = max(2.0 * scale_w, 20.5 * scale_w * (ef.fn_st / w_tot))
            lim_sw = max(0.4 * scale_w, 20.5 * scale_w * (ef.fn_sw / w_tot))
            err_y = ef.cy_st - (ctx['snap_q']['cy0'] + s_smooth * (-0.043 - ctx['snap_q']['cy0']))
            tau_ax_tot = w_tot * -ef.cy_st - 480.0 * scale_w * err_y - 175.0 * scale_w * ef.vy_st
            tau_ax_st = w_st_des * tau_ax_tot - 22.0 * qd[f'ankle_{st}_rx']
            cmd[f'ankle_{st}_rx'] = tau_ax_st
            cmd[f'ankle_{st}_ry'] = lim_st * math.tanh(tau_rem * (ef.fn_st / tot_fn) / lim_st) - 16.0 * qd[f'ankle_{st}_ry']
            cmd[f'ankle_{st}_rz'] = -55.0 * q[f'ankle_{st}_rz'] - 6.0 * qd[f'ankle_{st}_rz']
            cmd[f'mtp_{st}_rx'] = 0.048 * max(0.0, (tau_ax_st + 2.0 * scale_w) / 0.145) - 45.0 * q[f'mtp_{st}_rx'] - 3.5 * qd[f'mtp_{st}_rx']
            cmd[f'knee_{st}_rx'] = 360.0 * scale_w * (max(ef.k0_st, 0.015) - q[f'knee_{st}_rx']) - 36.0 * qd[f'knee_{st}_rx']
            pry_ref = ef.st_sign * float(p['in_shift_pelvic_roll_rad']) * s_smooth
            if ef.fn_sw > 30.0 * scale_w:
                (ctx['h_sw_planted'][sw], ctx['k_sw_planted'][sw]) = (q[f'hip_{sw}_rx'], q[f'knee_{sw}_rx'])
            w_con_sw = clamp((ef.fn_sw - 12.0 * scale_w) / (55.0 * scale_w), 0.0, 1.0)
            free_air = clamp(1.0 - ef.fn_sw / FREE_AIR_SPRING_GATE_SOLE_N, 0.0, 1.0)
            (ank_flat_rx, ank_flat_ry) = level_ankle_targets(q, sw, ef.prx, ef.pry)
            tau_bal_trim_sw = -20.0 * scale_w * cos_ramp((ef.fn_sw - 25.0 * scale_w) / (40.0 * scale_w)) * (ef.ball_ratio_sw - 0.35)
            cmd[f'ankle_{sw}_rx'] = w_con_sw * (w_sw_des * tau_ax_tot + tau_bal_trim_sw) + free_air * (14.0 * (ank_flat_rx - q[f'ankle_{sw}_rx'])) - (14.0 * w_con_sw + 3.0) * qd[f'ankle_{sw}_rx']
            cmd[f'ankle_{sw}_ry'] = w_con_sw * lim_sw * math.tanh(tau_rem * (ef.fn_sw / tot_fn) / lim_sw) + free_air * (12.0 * (ank_flat_ry - q[f'ankle_{sw}_ry'])) - (10.0 * w_con_sw + 2.5) * qd[f'ankle_{sw}_ry']
            cmd[f'ankle_{sw}_rz'] = -(35.0 * w_con_sw + 16.0 * free_air) * q[f'ankle_{sw}_rz'] - 2.5 * qd[f'ankle_{sw}_rz']
            cmd[f'mtp_{sw}_rx'] = -20.0 * q[f'mtp_{sw}_rx'] - 2.0 * qd[f'mtp_{sw}_rx']
            kp_k_sw = (320.0 * w_con_sw + 75.0 * (1.0 - w_con_sw)) * scale_w
            kd_k_sw = 32.0 * w_con_sw + 9.0 * (1.0 - w_con_sw)
            cmd[f'knee_{sw}_rx'] = kp_k_sw * (max(ctx['k_sw_planted'][sw], 0.008) - q[f'knee_{sw}_rx']) - kd_k_sw * qd[f'knee_{sw}_rx']
            cmd[f'hip_{sw}_rx'] = w_con_sw * (0.5 * ef.m_hat * 9.81 * -ef.hy + 110.0 * scale_w * ef.prx_err) + (1.0 - w_con_sw) * (55.0 * scale_w * (ctx['h_sw_planted'][sw] - q[f'hip_{sw}_rx'])) - 9.5 * qd[f'hip_{sw}_rx']
            unw_grav_sw = clamp(1.0 - ef.fn_sw / (float(p['overhang_gate_sole_n']) * scale_w), 0.0, 1.0)
            tau_overhang = unw_grav_sw * pillar_servo.swing_leg_frontal_overhang_ff(ef.pry, q[f'hip_{sw}_ry'], w_leg=ef.w_leg, coeff=ov_coeff)
            kd_hip_sw_ry = 8.0 * w_con_sw + 2.0 * (1.0 - w_con_sw) + 6.0 * free_air
            cmd[f'hip_{sw}_ry'] = w_con_sw * (90.0 * scale_w * (ef.pry - pry_ref)) + tau_overhang + free_air * (65.0 * (q[f'hip_{st}_ry'] - q[f'hip_{sw}_ry'])) - kd_hip_sw_ry * qd[f'hip_{sw}_ry']
            cmd[f'hip_{sw}_rz'] = -18.0 * free_air * q[f'hip_{sw}_rz'] - 3.5 * qd[f'hip_{sw}_rz']
            sag_brace = pillar_servo.signed_sagittal_pelvic_brace(q[f'hip_{sw}_rx'], cmd[f'hip_{sw}_rx'], w_tot=w_tot)
            cmd[f'hip_{st}_rx'] = (0.5 + 0.5 * s_smooth) * ef.m_hat * 9.81 * -ef.hy + unw_grav_sw * sag_brace + 180.0 * scale_w * ef.prx_err + 28.0 * ef.pw[0] - 6.5 * qd[f'hip_{st}_rx']
            cmd[f'hip_{st}_ry'] = -ef.st_sign * (55.9 * scale_w) * w_st_des - unw_grav_sw * cmd[f'hip_{sw}_ry'] + 220.0 * scale_w * (ef.pry - pry_ref) + 34.0 * ef.pw[1] - 6.5 * qd[f'hip_{st}_ry']
            cmd[f'hip_{st}_rz'] = -90.0 * (q[f'hip_{st}_rz'] - ctx['tare_hip_rz'][st]) + 18.0 * ef.pw[2] - 7.5 * qd[f'hip_{st}_rz'] if ctx['rz_latched'][st] else 16.0 * ef.pw[2] - 6.5 * qd[f'hip_{st}_rz']
            cmd.update(spine_servo.compute(organism, ef.bal, q, qd, err_x, ctx['spine_rz_keys']))
            if ctx['t_phase'] < 0.16:
                sb = cos_ramp(ctx['t_phase'] / 0.16)
                for (k_act, prev_v) in ctx['prev_bipedal_cmd'].items():
                    if k_act in cmd:
                        cmd[k_act] = (1.0 - sb) * prev_v + sb * cmd[k_act]
            ready_settled = ctx['t_phase'] >= max(1.45, 0.78 * T_sh) and ef.fn_st >= 565.0 * scale_w and (abs(ef.cx_st - x_goal) <= 0.012) and (abs(ef.vx_st) <= 0.025)
            ready_timer = ctx['t_phase'] >= T_sh and ef.fn_st >= 555.0 * scale_w and (abs(ef.cx_st - x_goal) <= 0.016) and (abs(ef.vx_st) <= 0.03)
            if bool(p.get('feeler_handoff_mode', False)):
                f_ok = ef.fn_st >= 0.965 * w_tot and 0.5 <= ef.fn_sw <= 10.5 * scale_w and (ef.ego_clr_sw <= 0.0035) and (abs(ef.cx_st) <= 0.018) and (abs(ef.vx_st) <= 0.035)
                ctx['feeler_dwell_s'] = ctx.get('feeler_dwell_s', 0.0) + dt if f_ok else max(0.0, ctx.get('feeler_dwell_s', 0.0) - 0.5 * dt)
                if ctx['feeler_dwell_s'] >= float(p['unloading_dwell_s']):
                    if not ctx['rz_latched'][st]:
                        (ctx['tare_hip_rz'][st], ctx['rz_latched'][st]) = (q[f'hip_{st}_rz'], True)
                    ctx['int_x'] = clamp(ctx['int_x_sh'], -0.04, 0.04)
                    (ctx['int_x_sh'], ctx['after_p0_cold_start']) = (0.0, False)
                    ctx['handoff'] = {'cx_st': clamp(ef.cx_st, -0.014, 0.014), 'cy_st': clamp(ef.cy_st, -0.056, -0.025), 'pry': clamp(ef.pry, -0.022, 0.022)}
                    return (cmd, exp_soles, relaxed, phase_lbl, True)
            if ready_settled or ready_timer:
                ctx['int_x'] = clamp(ctx['int_x_sh'], -0.04, 0.04)
                (ctx['int_x_sh'], ctx['subphase'], ctx['t_phase']) = (0.0, 'unweight', 0.0)
                (ctx['unload_dwell_s'], ctx['al_unw']) = (0.0, 0.0)
                ctx['snap_q'] = dict(q, pry_start=pry_ref)
            return (cmd, exp_soles, relaxed, phase_lbl, False)
        phase_lbl = 'P1b_vertical_unweight_left_lt_5n' if st == 'R' else 'P6b_vertical_unweight_right_lt_5n'
        (x_goal, y_goal) = (ef.st_sign * 0.002, -0.044)
        (err_x, err_y) = (ef.cx_st - x_goal, ef.cy_st - y_goal)
        pry_start = ctx['snap_q'].get('pry_start', ef.st_sign * float(p['in_shift_pelvic_roll_rad']))
        pry_ref = pry_start + (ef.st_sign * float(p['unweight_pelvic_hike_rad']) - pry_start) * cos_ramp(ctx['t_phase'] / 0.42)
        if abs(err_x) < 0.025:
            ctx['int_x'] = clamp(ctx['int_x'] + err_x * dt, -0.05, 0.05)
        if abs(err_y) < 0.03:
            ctx['int_y'] = clamp(ctx['int_y'] + err_y * dt, -0.05, 0.05)
        ctx['int_prx'] = clamp(ctx['int_prx'] + ef.prx_err * dt, -0.14, 0.14)
        ctx['int_pry'] = clamp(ctx['int_pry'] + (ef.pry - pry_ref) * dt, -0.12, 0.12)
        if ctx['rz_latched'][st]:
            ctx['int_rz'] = clamp(ctx['int_rz'] + (q[f'hip_{st}_rz'] - ctx['tare_hip_rz'][st]) * dt, -0.08, 0.08)
        if ef.fn_sw > 0.5:
            ctx['al_unw'] = min(0.28, ctx['al_unw'] + 0.42 * dt)
        elif ef.ego_clr_sw < float(p['exit_clearance_m']) + 0.001:
            ctx['al_unw'] = min(0.28, ctx['al_unw'] + 0.18 * dt)
        al_unw = ctx['al_unw']
        tot_fn = max(ef.soles.total_n, 250.0 * scale_w)
        xcop_cmd = x_goal + 2.3 * (err_x + ef.vx_st / ef.w0) + 0.55 * ctx['int_x']
        tau_rem = w_tot * (xcop_cmd - ef.fn_sw / tot_fn * (-ef.st_sign * ef.span_x))
        ank_lim = 20.5 * scale_w
        tau_ax_st = w_tot * -ef.cy_st - 490.0 * scale_w * err_y - 180.0 * scale_w * ef.vy_st - 35.0 * scale_w * ctx['int_y'] - 24.0 * qd[f'ankle_{st}_rx']
        cmd[f'ankle_{st}_rx'] = tau_ax_st
        cmd[f'ankle_{st}_ry'] = ank_lim * math.tanh(tau_rem / ank_lim) - 16.0 * qd[f'ankle_{st}_ry']
        cmd[f'ankle_{st}_rz'] = -62.0 * q[f'ankle_{st}_rz'] - 6.5 * qd[f'ankle_{st}_rz']
        cmd[f'mtp_{st}_rx'] = 0.05 * max(0.0, (tau_ax_st + 2.5 * scale_w) / 0.145) - 45.0 * q[f'mtp_{st}_rx'] - 3.5 * qd[f'mtp_{st}_rx']
        cmd[f'knee_{st}_rx'] = 380.0 * scale_w * (max(ef.k0_st, 0.018) - q[f'knee_{st}_rx']) - 38.0 * qd[f'knee_{st}_rx']
        (h_start_sw, k_start_sw) = (ctx['snap_q'][f'hip_{sw}_rx'], max(ctx['snap_q'][f'knee_{sw}_rx'], 0.01))
        free_air = clamp(1.0 - ef.fn_sw / FREE_AIR_SPRING_GATE_SOLE_N, 0.0, 1.0)
        unw_grav_sw = clamp(1.0 - ef.fn_sw / (float(p['overhang_gate_sole_n']) * scale_w), 0.0, 1.0)
        cmd[f'hip_{sw}_rx'] = 108.0 * scale_w * (h_start_sw - al_unw - q[f'hip_{sw}_rx']) - 10.0 * qd[f'hip_{sw}_rx']
        tau_sw_abduct = unw_grav_sw * pillar_servo.swing_leg_frontal_overhang_ff(ef.pry, q[f'hip_{sw}_ry'], w_leg=ef.w_leg, coeff=ov_coeff)
        cmd[f'hip_{sw}_ry'] = tau_sw_abduct + 85.0 * free_air * (q[f'hip_{st}_ry'] - q[f'hip_{sw}_ry']) - (2.5 + 6.0 * free_air) * qd[f'hip_{sw}_ry']
        cmd[f'hip_{sw}_rz'] = -(28.0 * free_air) * q[f'hip_{sw}_rz'] - 3.5 * qd[f'hip_{sw}_rz']
        tau_k_unw = 95.0 * scale_w * (k_start_sw + 2.0 * al_unw - q[f'knee_{sw}_rx']) - 9.5 * qd[f'knee_{sw}_rx']
        cmd[f'knee_{sw}_rx'] = tau_k_unw
        (ank_flat_rx, ank_flat_ry) = level_ankle_targets(q, sw, ef.prx, ef.pry)
        cmd[f'ankle_{sw}_rx'] = (6.0 + 16.0 * free_air) * (ank_flat_rx - q[f'ankle_{sw}_rx']) - 2.4 * qd[f'ankle_{sw}_rx']
        cmd[f'ankle_{sw}_ry'] = 16.0 * free_air * (ank_flat_ry - q[f'ankle_{sw}_ry']) - 1.8 * qd[f'ankle_{sw}_ry']
        cmd[f'ankle_{sw}_rz'] = -(16.0 * free_air) * q[f'ankle_{sw}_rz'] - 1.6 * qd[f'ankle_{sw}_rz']
        cmd[f'mtp_{sw}_rx'] = -14.0 * q[f'mtp_{sw}_rx'] - 1.4 * qd[f'mtp_{sw}_rx']
        sag_brace = pillar_servo.signed_sagittal_pelvic_brace(q[f'hip_{sw}_rx'], cmd[f'hip_{sw}_rx'], w_tot=w_tot)
        cmd[f'hip_{st}_rx'] = ef.m_hat * 9.81 * -ef.hy + sag_brace + 205.0 * scale_w * ef.prx_err + 90.0 * scale_w * ctx['int_prx'] + 30.0 * ef.pw[0] - 6.5 * qd[f'hip_{st}_rx']
        cmd[f'hip_{st}_ry'] = -ef.st_sign * (55.9 * scale_w) - cmd[f'hip_{sw}_ry'] + 230.0 * scale_w * (ef.pry - pry_ref) + 65.0 * scale_w * ctx['int_pry'] + 35.0 * ef.pw[1] - 6.5 * qd[f'hip_{st}_ry']
        cmd[f'hip_{st}_rz'] = -90.0 * (q[f'hip_{st}_rz'] - ctx['tare_hip_rz'][st]) - 28.0 * ctx['int_rz'] + 18.0 * ef.pw[2] - 7.5 * qd[f'hip_{st}_rz'] if ctx['rz_latched'][st] else 16.0 * ef.pw[2] - 6.5 * qd[f'hip_{st}_rz']
        cmd.update(spine_servo.compute(organism, ef.bal, q, qd, err_x, ctx['spine_rz_keys']))
        if ctx['rz_latched'][st]:
            ak = 'max_abs_hip_R_rz_unipedal_rad' if st == 'R' else 'max_abs_hip_L_rz_unipedal_rad'
            ctx['audit'][ak] = max(ctx['audit'][ak], abs(q[f'hip_{st}_rz']))
        if ef.fn_sw < float(p['unloading_gate_n']) * scale_w and ef.fn_st > 565.0 * scale_w and (0.18 <= ef.ball_ratio_st <= 0.8):
            ctx['unload_dwell_s'] += dt
        else:
            ctx['unload_dwell_s'] = 0.0
        done = ctx['unload_dwell_s'] >= float(p['unloading_dwell_s']) and ef.fn_sw == 0.0 and (ef.ego_clr_sw >= float(p['exit_clearance_m'])) and (abs(ef.cx_st - x_goal) <= 0.015) and (abs(ef.vx_st) <= 0.032)
        if bool(p.get('feeler_handoff_mode', False)) and (not done):
            f_ok = ef.fn_st >= 0.965 * w_tot and 0.5 <= ef.fn_sw <= 10.5 * scale_w and (ef.ego_clr_sw <= 0.0035) and (abs(ef.cx_st) <= 0.018) and (abs(ef.vx_st) <= 0.035)
            ctx['feeler_dwell_s'] = ctx.get('feeler_dwell_s', 0.0) + dt if f_ok else max(0.0, ctx.get('feeler_dwell_s', 0.0) - 0.5 * dt)
            if ctx['feeler_dwell_s'] >= float(p['unloading_dwell_s']):
                done = True
        if done:
            if not ctx['rz_latched'][st]:
                (ctx['tare_hip_rz'][st], ctx['rz_latched'][st]) = (q[f'hip_{st}_rz'], True)
            ctx['audit']['left_unloaded_before_lift' if st == 'R' else 'right_unloaded_before_lift'] = True
            ctx['after_p0_cold_start'] = False
            ctx['handoff'] = {'k_guard': q[f'knee_{sw}_rx'], 'tau_k0': tau_k_unw, 'cx_st': clamp(ef.cx_st, -0.014, 0.014), 'cy_st': clamp(ef.cy_st, -0.056, -0.025), 'pry': clamp(ef.pry, -0.022, 0.022)}
        return (cmd, (0.0, w_tot) if st == 'R' else (w_tot, 0.0), relaxed, phase_lbl, done)

class Atom_UnipedalLiftAndHold(ReadOnlySubconsciousBlock):
    CLASS_ID = 'Atom_UnipedalLiftAndHold'
    INHERITANCE_LAYER = 'Human'
    MOTION_MATURITY = 'invariante_multi_move'
    DEFAULT_PARAMS = {'stance_side': 'R', 'target_clearance_m': 0.18, 'target_hip_rx_rad': -1.01, 'target_hip_ry_offset_rad': 0.0, 'lift_duration_s': 1.5, 'min_knee_release_clearance_m': 0.025, 'hold_duration_s': 2.05, 'pelvis_push_n': 8.0, 'overhang_coeff': 0.35}
    DOF_SIGNATURE = ('hip_sw_rx', 'hip_sw_ry', 'hip_sw_rz', 'ankle_sw_3dof', 'mtp_sw_rx')

    def start(self, ctx: dict, q_now: dict):
        (ctx['subphase'], ctx['t_phase']) = ('lift', 0.0)
        (ctx['knee_rel_started'], ctx['t_knee_rel'], ctx['tau_k_rel0']) = (False, 0.0, 0.0)
        (ctx['hold_valid_s'], ctx['pulse_triggered']) = (0.0, False)
        ctx['snap_q'] = dict(q_now, **ctx.get('handoff', {}))

    def step(self, organism, timeline, ctx: dict, spine_servo: Servo_PlumbedSpineAndNeck, pillar_servo: Servo_UnipedalSphericalPillar):
        p = self._params
        ef = read_unipedal_ego_frame(organism, ctx, p['stance_side'])
        (st, sw, q, qd) = (ef.st, ef.sw, ef.q, ef.qd)
        (scale_w, dt) = (ef.scale_w, ef.dt)
        sw_word = 'left' if st == 'R' else 'right'
        (x_goal, y_goal, pry_ref) = (ef.st_sign * 0.002, -0.048, ef.st_sign * 0.024)
        (tgt_clr, tgt_hip_rx) = (float(p['target_clearance_m']), float(p['target_hip_rx_rad']))
        (ry_off, ov_coeff) = (float(p['target_hip_ry_offset_rad']), float(p['overhang_coeff']))
        (cmd, relaxed) = ({}, ['arms_L_R_0Nm'])
        if ctx['subphase'] == 'lift':
            phase_lbl = 'P2_lift_left_foot_to_18cm' if st == 'R' else 'P7_lift_right_foot_to_18cm'
            if ef.fn_sw > 0.1:
                ctx['audit'][f'{sw_word}_graze_after_lift_start'] = True
            s_lift = cos_ramp(ctx['t_phase'] / float(p['lift_duration_s']))
            h0_snap = ctx['snap_q'][f'hip_{sw}_rx']
            hip_target = h0_snap + s_lift * (tgt_hip_rx - h0_snap)
            if s_lift > 0.85 and tgt_hip_rx < -0.5:
                hip_target = clamp(hip_target - 0.9 * (tgt_clr - ef.ego_clr_sw), tgt_hip_rx - 0.06, tgt_hip_rx + 0.08)
            tau_sw_ff = 26.5 * scale_w * math.sin(clamp(hip_target, -1.2, 0.52))
            cmd[f'hip_{sw}_rx'] = tau_sw_ff + 115.0 * scale_w * (hip_target - q[f'hip_{sw}_rx']) - 12.5 * qd[f'hip_{sw}_rx']
            tau_sw_ry_ff = (1.0 - 0.45 * s_lift) * pillar_servo.swing_leg_frontal_overhang_ff(ef.pry, q[f'hip_{sw}_ry'], w_leg=ef.w_leg, coeff=ov_coeff)
            cmd[f'hip_{sw}_ry'] = tau_sw_ry_ff + 95.0 * scale_w * (q[f'hip_{st}_ry'] + ry_off - q[f'hip_{sw}_ry']) - 8.5 * qd[f'hip_{sw}_ry']
            cmd[f'hip_{sw}_rz'] = -30.0 * q[f'hip_{sw}_rz'] - 3.5 * qd[f'hip_{sw}_rz']
            if not ctx['knee_rel_started']:
                k_guard = ctx['snap_q'].get('k_guard', q[f'knee_{sw}_rx'])
                tau_k_guard = 78.0 * scale_w * (k_guard - q[f'knee_{sw}_rx']) - 8.0 * qd[f'knee_{sw}_rx']
                cmd[f'knee_{sw}_rx'] = tau_k_guard
                (kp_ank_sw, ank_toe_margin) = (20.0, 0.025)
                if ef.ego_clr_sw >= float(p['min_knee_release_clearance_m']):
                    (ctx['knee_rel_started'], ctx['t_knee_rel'], ctx['tau_k_rel0']) = (True, 0.0, tau_k_guard)
                    ctx['audit'][f'{sw_word}_knee_released_above_25mm'] = True
                    ctx['audit'][f'{sw_word}_knee_release_ego_clr_mm'] = ef.ego_clr_sw * 1000.0
            else:
                ctx['t_knee_rel'] += dt
                s_k_rel = cos_ramp(ctx['t_knee_rel'] / 0.3)
                kp_ank_sw = 20.0 * (1.0 - s_k_rel) + 5.5 * s_k_rel
                ank_toe_margin = 0.025 * (1.0 - s_k_rel) + 0.018 * s_k_rel
                if ctx['t_knee_rel'] < 0.3:
                    cmd[f'knee_{sw}_rx'] = (1.0 - s_k_rel) * ctx['tau_k_rel0']
                else:
                    relaxed = ['arms_L_R_0Nm', f'knee_{sw}_0Nm_pendulum']
            (ank_rest, ank_ry) = level_ankle_targets(q, sw, ef.prx, ef.pry, pitch_offset=-ank_toe_margin)
            cmd[f'ankle_{sw}_rx'] = kp_ank_sw * (ank_rest - q[f'ankle_{sw}_rx']) - 0.11 * kp_ank_sw * qd[f'ankle_{sw}_rx']
            cmd[f'ankle_{sw}_ry'] = 6.0 * (ank_ry - q[f'ankle_{sw}_ry']) - 0.8 * qd[f'ankle_{sw}_ry']
            cmd[f'ankle_{sw}_rz'] = -5.0 * q[f'ankle_{sw}_rz'] - 0.6 * qd[f'ankle_{sw}_rz']
            cmd[f'mtp_{sw}_rx'] = -4.0 * q[f'mtp_{sw}_rx'] - 0.4 * qd[f'mtp_{sw}_rx']
            knee_free = ctx['knee_rel_started'] and ctx['t_knee_rel'] >= 0.3
            clr_ok = tgt_clr - 0.018 <= ef.ego_clr_sw <= tgt_clr + 0.016 if tgt_hip_rx < -0.5 else ef.ego_clr_sw >= 0.04
            if ctx['t_phase'] >= float(p['lift_duration_s']) + 0.05 and knee_free and (ef.fn_sw == 0.0) and clr_ok and (abs(qd[f'hip_{sw}_rx']) < 0.1):
                ctx['audit'][f'hold_ref_cx_{st}'] = ef.cx_st
                (ctx['subphase'], ctx['t_phase'], ctx['hold_valid_s'], ctx['pulse_triggered']) = ('hold', 0.0, 0.0, False)
                ctx['snap_q'] = dict(q)
        else:
            phase_lbl = 'P3_hold_left_18cm_with_8n_pelvis_pulse' if st == 'R' else 'P8_hold_right_18cm_with_8n_pelvis_pulse'
            push_mag = float(p['pelvis_push_n'])
            if not ctx['pulse_triggered'] and push_mag > 0.0 and (timeline is not None):
                timeline.trigger_perturbation('MTA_Pelvis_Root', [+push_mag if st == 'R' else -push_mag, 0.0, 0.0], delay_s=0.35, duration_s=0.6, tag='p2b_pelvis')
                ctx['pulse_triggered'] = True
            hip_hold_ref = clamp(tgt_hip_rx - 1.15 * (tgt_clr - ef.ego_clr_sw), tgt_hip_rx - 0.06, tgt_hip_rx + 0.08) if tgt_hip_rx < -0.5 else tgt_hip_rx
            tau_sw_ff = 26.5 * scale_w * math.sin(clamp(hip_hold_ref, -1.2, 0.52))
            cmd[f'hip_{sw}_rx'] = tau_sw_ff + 115.0 * scale_w * (hip_hold_ref - q[f'hip_{sw}_rx']) - 12.5 * qd[f'hip_{sw}_rx']
            tau_sw_ry_ff = 0.55 * pillar_servo.swing_leg_frontal_overhang_ff(ef.pry, q[f'hip_{sw}_ry'], w_leg=ef.w_leg, coeff=ov_coeff)
            cmd[f'hip_{sw}_ry'] = tau_sw_ry_ff + 95.0 * scale_w * (q[f'hip_{st}_ry'] + ry_off - q[f'hip_{sw}_ry']) - 8.5 * qd[f'hip_{sw}_ry']
            cmd[f'hip_{sw}_rz'] = -30.0 * q[f'hip_{sw}_rz'] - 3.5 * qd[f'hip_{sw}_rz']
            relaxed = ['arms_L_R_0Nm', f'knee_{sw}_0Nm_pendulum']
            (ank_rest, ank_ry) = level_ankle_targets(q, sw, ef.prx, ef.pry, pitch_offset=-0.018)
            cmd[f'ankle_{sw}_rx'] = 5.5 * (ank_rest - q[f'ankle_{sw}_rx']) - 0.7 * qd[f'ankle_{sw}_rx']
            cmd[f'ankle_{sw}_ry'] = 5.5 * (ank_ry - q[f'ankle_{sw}_ry']) - 0.7 * qd[f'ankle_{sw}_ry']
            cmd[f'ankle_{sw}_rz'] = -4.5 * q[f'ankle_{sw}_rz'] - 0.5 * qd[f'ankle_{sw}_rz']
            cmd[f'mtp_{sw}_rx'] = -3.5 * q[f'mtp_{sw}_rx'] - 0.4 * qd[f'mtp_{sw}_rx']
            sp = ctx['audit'][f'{sw_word}_shank_pendulum_span_rad']
            (sp[0], sp[1]) = (min(sp[0], q[f'knee_{sw}_rx']), max(sp[1], q[f'knee_{sw}_rx']))
            ctx['audit'][f'{sw_word}_pulse_com_excursion_m'] = max(ctx['audit'][f'{sw_word}_pulse_com_excursion_m'], abs(ef.cx_st - ctx['audit'][f'hold_ref_cx_{st}']))
            if ef.fn_sw == 0.0 and (tgt_clr - 0.03 <= ef.ego_clr_sw <= tgt_clr + 0.02 if tgt_hip_rx < -0.5 else ef.ego_clr_sw >= 0.04):
                ctx['hold_valid_s'] += dt
        err_x = fuse_unipedal_pillar_and_spine(cmd, organism, ef, ctx, spine_servo, pillar_servo, x_goal, y_goal, pry_ref)
        hold_req = float(p['hold_duration_s'])
        done = ctx['subphase'] == 'hold' and ctx['hold_valid_s'] >= hold_req and (ctx['t_phase'] >= hold_req + 0.2) and (abs(ef.vx_st) < 0.028) and (abs(err_x) < 0.012)
        if done:
            ctx['audit'][f'{sw_word}_hold_2s_in_15_20cm'] = True
        return (cmd, (0.0, ef.w_tot) if st == 'R' else (ef.w_tot, 0.0), relaxed, phase_lbl, done)

class Atom_BlindFootprintReturn(ReadOnlySubconsciousBlock):
    CLASS_ID = 'Atom_BlindFootprintReturn'
    INHERITANCE_LAYER = 'Human'
    MOTION_MATURITY = 'invariante_multi_move'
    DEFAULT_PARAMS = {'stance_side': 'R', 'hover_fold_rad': 0.265, 'target_dx_offset_m': 0.0, 'target_dy_offset_m': 0.0, 'first_touch_gate_n': 16.0, 'return_duration_s': 2.15}
    DOF_SIGNATURE = ('swing_feeler_to_pillar_8dof', 'stance_bumpless_handover_8dof')

    def start(self, ctx: dict, q_now: dict):
        (ctx['subphase'], ctx['t_phase']) = ('descent', 0.0)
        (ctx['hover_ready'], ctx['t_desc_start']) = (False, 0.0)
        (ctx['al_desc'], ctx['al_feeler'], ctx['pry_sink']) = (float(self._params['hover_fold_rad']), 0.02, 0.0)
        (ctx['dy_trim'], ctx['dx_trim'], ctx['trim_frozen']) = (0.0, 0.0, False)
        ctx['snap_q'] = dict(q_now)

    def step(self, organism, timeline, ctx: dict, spine_servo: Servo_PlumbedSpineAndNeck, pillar_servo: Servo_UnipedalSphericalPillar):
        p = self._params
        ef = read_unipedal_ego_frame(organism, ctx, p['stance_side'])
        (st, sw, q, qd) = (ef.st, ef.sw, ef.q, ef.qd)
        (dt, w_tot, scale_w) = (ef.dt, ef.w_tot, ef.scale_w)
        sw_word = 'left' if st == 'R' else 'right'
        (relaxed, cmd) = (['arms_L_R_0Nm'], {})
        if ctx['subphase'] == 'descent':
            phase_lbl = 'P4a_hover_align_and_soft_first_touch_left' if st == 'R' else 'P9a_hover_align_and_soft_first_touch_right'
            y_goal = -0.048 + 0.005 * cos_ramp(min(1.0, ctx['t_phase'] / 1.25))
            if not ctx['hover_ready']:
                x_goal = ef.st_sign * 0.002
                pry_ref = ef.st_sign * (0.024 + 0.004 * cos_ramp(ctx['t_phase'] / 0.6))
            else:
                s_desc_prog = cos_ramp(min(1.0, (ctx['t_phase'] - ctx['t_desc_start']) / 1.15))
                x_goal = ef.st_sign * 0.002 * (1.0 - s_desc_prog) + -ef.st_sign * 0.008 * s_desc_prog
                if ctx['al_desc'] < 0.07 and ef.fn_sw < 19.0 * scale_w:
                    ctx['pry_sink'] = min(0.022, ctx['pry_sink'] + 0.026 * dt)
                elif ef.fn_sw > 24.0 * scale_w:
                    ctx['pry_sink'] = max(0.0, ctx['pry_sink'] - 0.03 * dt)
                pry_ref = ef.st_sign * (0.028 * (1.0 - s_desc_prog)) - ef.st_sign * ctx['pry_sink']
            exp_soles = (0.0, w_tot) if st == 'R' else (w_tot, 0.0)
            err_dy_lr = ef.prop.left_rel_right_xy_m[1] - (ctx['dy_lr0'] + float(p['target_dy_offset_m']))
            err_dx_lr = ef.prop.left_rel_right_xy_m[0] - (ctx['dx_lr0'] + float(p['target_dx_offset_m']))
            dy_sw = err_dy_lr if sw == 'L' else -err_dy_lr
            dx_sw = -err_dx_lr if sw == 'L' else +err_dx_lr
            if ef.fn_sw < FREE_AIR_SPRING_GATE_SOLE_N and (not ctx['trim_frozen']):
                s_align = cos_ramp((ctx['t_phase'] - 0.85) / 0.35) if ctx['t_phase'] > 0.85 else 0.0
                ctx['dy_trim'] = clamp(ctx['dy_trim'] + s_align * 2.2 * -dy_sw * dt, -0.045, 0.045)
                ctx['dx_trim'] = clamp(ctx['dx_trim'] + s_align * 2.0 * -dx_sw * dt, -0.04, 0.04)
            elif ctx['hover_ready'] and ef.fn_sw >= FREE_AIR_SPRING_GATE_SOLE_N:
                ctx['trim_frozen'] = True
            (k_base_sw, h_fold) = (max(ef.k0_sw, 0.005), float(p['hover_fold_rad']))
            (ank_flat_rx, ank_flat_ry) = level_ankle_targets(q, sw, ef.prx, ef.pry)
            if not ctx['hover_ready']:
                if ef.fn_sw > 0.1:
                    ctx['audit'][f'{sw_word}_hover_align_graze'] = True
                s1 = cos_ramp(ctx['t_phase'] / 1.2)
                h_ref = ctx['snap_q'][f'hip_{sw}_rx'] + s1 * (q[f'hip_{st}_rx'] - h_fold + ctx['dy_trim'] - ctx['snap_q'][f'hip_{sw}_rx'])
                k_ref = ctx['snap_q'][f'knee_{sw}_rx'] + s1 * (k_base_sw + 2.0 * h_fold - ctx['snap_q'][f'knee_{sw}_rx'])
                a_ref = (1.0 - s1) * ctx['snap_q'][f'ankle_{sw}_rx'] + s1 * ank_flat_rx
                cmd[f'hip_{sw}_rx'] = 26.5 * scale_w * math.sin(clamp(h_ref, -1.1, 0.0)) + 120.0 * scale_w * (h_ref - q[f'hip_{sw}_rx']) - 12.0 * qd[f'hip_{sw}_rx']
                cmd[f'knee_{sw}_rx'] = (55.0 + 75.0 * s1) * scale_w * (k_ref - q[f'knee_{sw}_rx']) - (6.0 + 6.5 * s1) * qd[f'knee_{sw}_rx']
                cmd[f'ankle_{sw}_rx'] = 26.0 * (a_ref - q[f'ankle_{sw}_rx']) - 2.8 * qd[f'ankle_{sw}_rx']
                tau_sw_ry_ff = (0.55 + 0.45 * s1) * pillar_servo.swing_leg_frontal_overhang_ff(ef.pry, q[f'hip_{sw}_ry'], w_leg=ef.w_leg, coeff=0.31)
                cmd[f'hip_{sw}_ry'] = tau_sw_ry_ff + 115.0 * scale_w * (q[f'hip_{st}_ry'] + ctx['dx_trim'] - q[f'hip_{sw}_ry']) - 9.5 * qd[f'hip_{sw}_ry']
                cmd[f'ankle_{sw}_ry'] = 24.0 * (ank_flat_ry - q[f'ankle_{sw}_ry']) - 2.4 * qd[f'ankle_{sw}_ry']
                cmd[f'hip_{sw}_rz'] = -30.0 * q[f'hip_{sw}_rz'] - 3.5 * qd[f'hip_{sw}_rz']
                cmd[f'ankle_{sw}_rz'] = -20.0 * q[f'ankle_{sw}_rz'] - 2.0 * qd[f'ankle_{sw}_rz']
                cmd[f'mtp_{sw}_rx'] = -18.0 * q[f'mtp_{sw}_rx'] - 1.8 * qd[f'mtp_{sw}_rx']
                if ctx['t_phase'] >= 1.22 and ef.ego_clr_sw >= 0.024 and (abs(qd[f'knee_{sw}_rx']) < 0.18):
                    (ctx['hover_ready'], ctx['t_desc_start'], ctx['al_desc']) = (True, ctx['t_phase'], h_fold)
            else:
                ctx['al_desc'] = max(0.0, ctx['al_desc'] - 0.21 * dt) if ef.fn_sw < 20.0 * scale_w else clamp(ctx['al_desc'] + 0.001 * (ef.fn_sw - 22.0 * scale_w) * dt, 0.0, 0.16)
                al_desc = ctx['al_desc']
                (h_ref, k_ref) = (q[f'hip_{st}_rx'] - al_desc + ctx['dy_trim'], k_base_sw + 2.0 * al_desc)
                cmd[f'hip_{sw}_rx'] = 26.5 * scale_w * math.sin(clamp(h_ref, -0.5, 0.0)) + 110.0 * scale_w * (h_ref - q[f'hip_{sw}_rx']) - 11.0 * qd[f'hip_{sw}_rx']
                cmd[f'knee_{sw}_rx'] = 105.0 * scale_w * (k_ref - q[f'knee_{sw}_rx']) - 11.0 * qd[f'knee_{sw}_rx']
                cmd[f'ankle_{sw}_rx'] = 24.0 * (ank_flat_rx - q[f'ankle_{sw}_rx']) - 2.6 * qd[f'ankle_{sw}_rx']
                free_sw = clamp(1.0 - ef.fn_sw / (35.0 * scale_w), 0.0, 1.0)
                tau_sw_ry_ff = free_sw * pillar_servo.swing_leg_frontal_overhang_ff(ef.pry, q[f'hip_{sw}_ry'], w_leg=ef.w_leg, coeff=0.31)
                cmd[f'hip_{sw}_ry'] = tau_sw_ry_ff + (55.0 + 60.0 * free_sw) * scale_w * (q[f'hip_{st}_ry'] + ctx['dx_trim'] - q[f'hip_{sw}_ry']) - 9.0 * qd[f'hip_{sw}_ry']
                cmd[f'ankle_{sw}_ry'] = 22.0 * (ank_flat_ry - q[f'ankle_{sw}_ry']) - 2.2 * qd[f'ankle_{sw}_ry']
                cmd[f'hip_{sw}_rz'] = -26.0 * free_sw * q[f'hip_{sw}_rz'] - 3.5 * qd[f'hip_{sw}_rz']
                cmd[f'ankle_{sw}_rz'] = -20.0 * q[f'ankle_{sw}_rz'] - 2.2 * qd[f'ankle_{sw}_rz']
                cmd[f'mtp_{sw}_rx'] = -18.0 * q[f'mtp_{sw}_rx'] - 1.8 * qd[f'mtp_{sw}_rx']
                cap_f = min(ef.fn_sw, 28.0 * scale_w)
                exp_soles = (cap_f, w_tot - cap_f) if st == 'R' else (w_tot - cap_f, cap_f)
            fuse_unipedal_pillar_and_spine(cmd, organism, ef, ctx, spine_servo, pillar_servo, x_goal, y_goal, pry_ref)
            if ctx['hover_ready'] and (ef.fn_sw >= float(p['first_touch_gate_n']) * scale_w and ctx['t_phase'] - ctx['t_desc_start'] >= 0.35 or ctx['t_phase'] >= 4.2):
                ctx['trim_frozen'] = True
                dy_err = (ef.prop.left_rel_right_xy_m[1] - ctx['dy_lr0']) * (1000.0 if st == 'R' else -1000.0)
                ctx['audit'][f'{sw_word}_touch_dy_mm'] = dy_err
                ctx['audit'][f'{sw_word}_touch_dx_err_mm'] = (ef.prop.left_rel_right_xy_m[0] - ctx['dx_lr0']) * 1000.0
                ctx['audit'][f'{sw_word}_touch_fn_n'] = ef.fn_sw
                (ctx['al_feeler'], ctx['subphase'], ctx['t_phase']) = (max(0.0, ctx['al_desc']), 'return', 0.0)
                ctx['snap_q'] = dict(q, cx_mid0=ef.bal.com_rel_midfoot_xy[0], pry_touch=ef.pry, dy_trim_touch=ctx['dy_trim'], dx_trim_touch=ctx['dx_trim'])
            return (cmd, exp_soles, relaxed, phase_lbl, False)
        phase_lbl = 'P4b_bumpless_com_driven_return_from_right' if st == 'R' else 'P9c_bumpless_com_driven_return_from_left'
        T_ret = float(p['return_duration_s'])
        (cx_mid, cy_mid) = ef.bal.com_rel_midfoot_xy
        (vx_mid, vy_mid) = ctx['vel_rel']['mid']
        cx_mid0 = ctx['snap_q']['cx_mid0']
        (xr, vr, ar) = min_jerk(ctx['t_phase'], T_ret, cx_mid0, 0.0)
        s_com = clamp(1.0 - cx_mid / (cx_mid0 if abs(cx_mid0) > 0.02 else ef.st_sign * 0.09), 0.0, 1.0)
        s_bi = clamp(ef.fn_sw / (14.0 * scale_w), 0.0, 1.0) * cos_ramp(clamp((s_com - 0.12) / 0.82, 0.0, 1.0))
        if s_com > 0.45:
            decay_ret = max(0.0, 1.0 - dt / 0.22)
            for ik in _INT_KEYS:
                ctx[ik] *= decay_ret
        (err_x, err_y) = (cx_mid - xr, cy_mid + 0.043)
        xcop_mid_cmd = xr - ar / ef.w0_sq + 2.15 * (err_x + (vx_mid - vr) / ef.w0)
        w_L_des = clamp(0.5 + xcop_mid_cmd / ef.span_x, 0.035, 0.965)
        w_R_des = 1.0 - w_L_des
        (w_st_des, w_sw_des) = (w_R_des, w_L_des) if st == 'R' else (w_L_des, w_R_des)
        exp_soles = (w_tot * w_L_des, w_tot * w_R_des)
        tot_fn = max(ef.soles.total_n, 250.0 * scale_w)
        tau_rem = w_tot * (xcop_mid_cmd - (ef.soles.left_n - ef.soles.right_n) / tot_fn * (0.5 * ef.span_x))
        tau_ax_tot = w_tot * -cy_mid - 480.0 * scale_w * err_y - 175.0 * scale_w * vy_mid
        f_excess_sw = ef.fn_sw - w_sw_des * w_tot
        ctx['al_feeler'] = clamp(ctx['al_feeler'] + (0.0014 * f_excess_sw / scale_w - 0.14 * s_com) * dt, 0.0, 0.16) if s_com < 0.75 else max(0.0, ctx['al_feeler'] - 0.2 * dt)
        al_feeler = ctx['al_feeler']
        w_con_sw = clamp(ef.fn_sw / (45.0 * scale_w), 0.0, 1.0)
        lim_sw = max(0.6 * scale_w, 20.5 * scale_w * (ef.fn_sw / w_tot))
        (ank_flat_rx_sw, ank_flat_ry_sw) = level_ankle_targets(q, sw, ef.prx, ef.pry)
        tau_ax_sw = w_sw_des * tau_ax_tot - (18.0 * w_sw_des + 4.0) * qd[f'ankle_{sw}_rx']
        cmd[f'ankle_{sw}_rx'] = s_bi * tau_ax_sw + (1.0 - s_bi) * (20.0 * (ank_flat_rx_sw - q[f'ankle_{sw}_rx']) - 2.5 * qd[f'ankle_{sw}_rx'])
        cmd[f'ankle_{sw}_ry'] = s_bi * w_con_sw * lim_sw * math.tanh(tau_rem * (ef.fn_sw / tot_fn) / lim_sw) + (1.0 - s_bi * w_con_sw) * (18.0 * (ank_flat_ry_sw - q[f'ankle_{sw}_ry'])) - (12.0 * s_bi + 2.2) * qd[f'ankle_{sw}_ry']
        cmd[f'ankle_{sw}_rz'] = -(45.0 * s_bi + 16.0 * (1.0 - s_bi)) * q[f'ankle_{sw}_rz'] - 4.5 * qd[f'ankle_{sw}_rz']
        cmd[f'mtp_{sw}_rx'] = 0.045 * max(0.0, (cmd[f'ankle_{sw}_rx'] + 1.5 * scale_w) / 0.145) * s_bi - (20.0 + 25.0 * s_bi) * q[f'mtp_{sw}_rx'] - 2.5 * qd[f'mtp_{sw}_rx']
        cmd[f'knee_{sw}_rx'] = (62.0 + 285.0 * s_bi) * scale_w * (max(ef.k0_sw, 0.006) + 2.0 * al_feeler - q[f'knee_{sw}_rx']) - (8.0 + 26.0 * s_bi) * qd[f'knee_{sw}_rx']
        (dy_tt, dx_tt) = (ctx['snap_q'].get('dy_trim_touch', 0.0), ctx['snap_q'].get('dx_trim_touch', 0.0))
        tau_hip_sw_uni = 95.0 * scale_w * (q[f'hip_{st}_rx'] - al_feeler + dy_tt - q[f'hip_{sw}_rx']) - 9.5 * qd[f'hip_{sw}_rx']
        tau_hip_sw_bi = w_sw_des * ef.m_hat * 9.81 * -ef.hy + 155.0 * scale_w * ef.prx_err + 28.0 * ef.pw[0] - 6.0 * qd[f'hip_{sw}_rx']
        cmd[f'hip_{sw}_rx'] = (1.0 - s_bi) * tau_hip_sw_uni + s_bi * tau_hip_sw_bi
        tau_couple_tot = 0.5 * ef.span_x * w_tot * (w_R_des - w_L_des)
        free_sw_ret = clamp(1.0 - ef.fn_sw / (40.0 * scale_w), 0.0, 1.0)
        tau_hip_sw_ry_uni = free_sw_ret * pillar_servo.swing_leg_frontal_overhang_ff(ef.pry, q[f'hip_{sw}_ry'], w_leg=ef.w_leg, coeff=0.31) + 55.0 * scale_w * (q[f'hip_{st}_ry'] + dx_tt - q[f'hip_{sw}_ry']) - 8.0 * qd[f'hip_{sw}_ry']
        tau_hip_sw_ry_bi = w_sw_des * tau_couple_tot + w_sw_des * ef.m_hat * 9.81 * ef.hx + 185.0 * scale_w * ef.pry + 32.0 * ef.pw[1] - 6.5 * qd[f'hip_{sw}_ry']
        cmd[f'hip_{sw}_ry'] = (1.0 - s_bi) * tau_hip_sw_ry_uni + s_bi * tau_hip_sw_ry_bi
        cmd[f'hip_{sw}_rz'] = -18.0 * (1.0 - s_bi) * q[f'hip_{sw}_rz'] + 16.0 * s_bi * ef.pw[2] - 5.5 * qd[f'hip_{sw}_rz']
        lim_st = max(2.0 * scale_w, 20.5 * scale_w * (ef.fn_st / w_tot))
        tau_ax_st = w_st_des * tau_ax_tot - (18.0 * w_st_des + 6.0) * qd[f'ankle_{st}_rx']
        cmd[f'ankle_{st}_rx'] = tau_ax_st
        cmd[f'ankle_{st}_ry'] = lim_st * math.tanh(tau_rem * (ef.fn_st / tot_fn) / lim_st) - 16.0 * qd[f'ankle_{st}_ry']
        cmd[f'ankle_{st}_rz'] = -58.0 * q[f'ankle_{st}_rz'] - 6.0 * qd[f'ankle_{st}_rz']
        cmd[f'mtp_{st}_rx'] = 0.048 * max(0.0, (tau_ax_st + 2.0 * scale_w) / 0.145) - 45.0 * q[f'mtp_{st}_rx'] - 3.5 * qd[f'mtp_{st}_rx']
        cmd[f'knee_{st}_rx'] = (380.0 * (1.0 - s_bi) + 345.0 * s_bi) * scale_w * (max(ef.k0_st, 0.015) - q[f'knee_{st}_rx']) - 36.0 * qd[f'knee_{st}_rx']
        sag_brace = pillar_servo.signed_sagittal_pelvic_brace(q[f'hip_{sw}_rx'], cmd[f'hip_{sw}_rx'], w_tot=w_tot)
        tau_hip_st_rx_uni = ef.m_hat * 9.81 * -ef.hy + sag_brace + 210.0 * scale_w * ef.prx_err + 95.0 * scale_w * ctx['int_prx'] + 30.0 * ef.pw[0] - 6.5 * qd[f'hip_{st}_rx']
        tau_hip_st_rx_bi = w_st_des * ef.m_hat * 9.81 * -ef.hy + 155.0 * scale_w * ef.prx_err + 28.0 * ef.pw[0] - 6.0 * qd[f'hip_{st}_rx']
        cmd[f'hip_{st}_rx'] = (1.0 - s_bi) * tau_hip_st_rx_uni + s_bi * tau_hip_st_rx_bi
        pry_ref_ret = (1.0 - s_bi) * ctx['snap_q']['pry_touch']
        tau_hip_st_ry_uni = -ef.st_sign * (55.9 * scale_w) - tau_hip_sw_ry_uni + 230.0 * scale_w * (ef.pry - pry_ref_ret) + 65.0 * scale_w * ctx['int_pry'] + 36.0 * ef.pw[1] - 6.5 * qd[f'hip_{st}_ry']
        tau_hip_st_ry_bi = w_st_des * tau_couple_tot + w_st_des * ef.m_hat * 9.81 * ef.hx + 185.0 * scale_w * ef.pry + 32.0 * ef.pw[1] - 6.5 * qd[f'hip_{st}_ry']
        cmd[f'hip_{st}_ry'] = (1.0 - s_bi) * tau_hip_st_ry_uni + s_bi * tau_hip_st_ry_bi
        tau_hip_st_rz_uni = -90.0 * (q[f'hip_{st}_rz'] - ctx['tare_hip_rz'][st]) - 28.0 * ctx['int_rz'] + 18.0 * ef.pw[2] - 7.5 * qd[f'hip_{st}_rz']
        tau_hip_st_rz_bi = -14.0 * w_st_des * q[f'hip_{st}_rz'] + 16.0 * ef.pw[2] - 6.5 * qd[f'hip_{st}_rz']
        cmd[f'hip_{st}_rz'] = (1.0 - s_bi) * tau_hip_st_rz_uni + s_bi * tau_hip_st_rz_bi
        cmd.update(spine_servo.compute(organism, ef.bal, q, qd, err_x, ctx['spine_rz_keys']))
        done = ctx['t_phase'] >= T_ret and abs(ef.soles.left_n - ef.soles.right_n) <= 22.0 * scale_w and (abs(cx_mid) <= 0.013) and (abs(vx_mid) <= 0.025)
        return (cmd, exp_soles, relaxed, phase_lbl, done)
