# -*- coding: utf-8 -*-
# subconscious_rock_atoms.py v1.8.1 (SWM-7 REM-7 Step-1: 2D Weight-Rock + Parameterized 200 Hz Diagonal Feeder)
import math
import numpy as np
from subconscious_core import BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD, ReadOnlySubconsciousBlock, Servo_BilateralArmBalanceOutrigger, Servo_PlumbedSpineAndNeck, Servo_UnipedalSphericalPillar, build_track_4_frame_record, clamp, closed_chain_stance_hip_rz_target, cos_ramp, min_jerk, open_chain_leg_gravity_ff, read_right_rel_left_xy, update_closed_chain_ego_heading, update_ego_velocities
SUBCONSCIOUS_ROCK_ATOMS_VERSION = '1.8.1'
_ARM_PREF = ('clav_', 'sh_', 'elbow_', 'forearm_', 'wrist_')
def summarize_rock_audit(ctx: dict) -> dict:
  r = ctx.get('rock_audit') or {}
  (mode, ps) = (str(r.get('rock_mode', 'diagonal_2d')), r.get('phase_steps') or {})
  (psh, pbr, pbl, phl) = (r.get('phase_r_share_sum') or {}, r.get('phase_br_sum') or {}, r.get('phase_bl_sum') or {}, r.get('phase_hal_sum') or {})
  mn = lambda d, k, df=0.0: float(d.get(k, 0.0)) / int(ps[k]) if int(ps.get(k, 0)) > 0 else df
  (all7, arms0) = (int(r.get('completed_phases', 0)) == 7, bool(r.get('arms_zero_nm_ok', True)))
  if mode == 'lateral_parallel':
    (p2r, p4l, p6r) = (mn(psh, 2), 1.0 - mn(psh, 4), mn(psh, 6, 0.5))
    g = {'gate_all_7_phases_completed': all7, 'gate_both_soles_continuously_planted_ge_60n': float(r.get('min_sole_n', 0.0)) >= 60.0, 'gate_p2_right_pillar_share_75_to_86pct': 0.75 <= p2r <= 0.86, 'gate_p4_left_pillar_share_75_to_86pct': 0.75 <= p4l <= 0.86, 'gate_sagittal_tripod_integrity_ball_ratio': float(r.get('min_br', 0.0)) >= 0.16 and float(r.get('max_br', 1.0)) <= 0.72, 'gate_p6_final_center_50_50_equilibrium': abs(p6r - 0.5) <= 0.05, 'gate_arms_strictly_0nm_pure_minimal': arms0}
    return {'rock_mode': mode, 'qualia_id': 'FEEL_PLANTAR_BILATERAL_80_20_TETHER_001', 'p2_right_share': round(p2r, 4), 'p4_left_share': round(p4l, 4), 'p6_right_share': round(p6r, 4), **g, 'all_rock_gates_pass': all(g.values())}
  if mode == 'sagittal_parallel':
    (p2b, p4b, p6b) = (0.5 * (mn(pbl, 2) + mn(pbr, 2)), 0.5 * (mn(pbl, 4) + mn(pbr, 4)), 0.5 * (mn(pbl, 6) + mn(pbr, 6)))
    hg = mn(phl, 2) - mn(phl, 4)
    g = {'gate_all_7_phases_completed': all7, 'gate_both_soles_continuously_planted_ge_250n': float(r.get('min_sole_n', 0.0)) >= 250.0, 'gate_all_4_heel_ball_pads_grounded_ge_32n': float(r.get('min_macro_pad_n', 0.0)) >= 32.0, 'gate_bilateral_50_50_symmetry_le_6pct_drift': float(r.get('max_lr_drift', 1.0)) <= 0.06, 'gate_p2_forefoot_ball_ratio_66_to_84pct': 0.66 <= p2b <= 0.84, 'gate_p4_heel_anchor_ball_ratio_15_to_27pct': 0.15 <= p4b <= 0.27, 'gate_p2_vs_p4_hallux_grip_gain_ge_12n': hg >= 12.0, 'gate_p6_final_midfoot_32_to_44pct': 0.32 <= p6b <= 0.44, 'gate_arms_strictly_0nm_pure_minimal': arms0}
    return {'rock_mode': mode, 'qualia_id': 'FEEL_PLANTAR_SAGITTAL_BALL_TO_HEEL_WAVE_001', 'p2_ball_ratio': round(p2b, 4), 'p4_ball_ratio': round(p4b, 4), 'hallux_gain_n': round(hg, 2), **g, 'all_rock_gates_pass': all(g.values())}
  (p2r, p4l, p6r) = (mn(psh, 2), 1.0 - mn(psh, 4), mn(psh, 6, 0.5))
  rg = mn(pbr, 4) - mn(pbr, 2)
  g = {'gate_all_7_phases_completed': all7, 'gate_both_soles_continuously_planted_ge_55n': float(r.get('min_sole_n', 0.0)) >= 55.0, 'gate_rear_knee_flexion_reserve_ge_010rad': float(r.get('min_rear_knee_rad', 0.0)) >= 0.1, 'gate_p2_right_pillar_share_75_to_86pct': 0.75 <= p2r <= 0.86, 'gate_p4_left_pillar_share_75_to_86pct': 0.75 <= p4l <= 0.86, 'gate_p4_front_pillar_no_heel_tip_ball_ge_020': mn(pbl, 4) >= 0.2, 'gate_p4_trailing_right_forefoot_roll_ge_008': rg >= 0.08, 'gate_p6_final_center_50_50_and_0nm_arms': abs(p6r - 0.5) <= 0.06 and float(r.get('p6_max_arm_tau_nm', 99.0)) <= 0.0001}
  if bool(r.get('arm_pole_active', True)):
    g['gate_continuous_2d_arm_pole_p2_p3_p4_and_stowed'] = float(r.get('max_arm_abd_rad', 0.0)) >= 0.65 and float(r.get('p3_min_arm_abd_rad', 0.0)) >= 0.5 and (float(r.get('final_arm_abd_rad', 9.9)) <= 0.35)
  return {'rock_mode': mode, 'qualia_id': 'FEEL_PLANTAR_DIAGONAL_ROLL_TRANSFER_001', 'p2_right_share': round(p2r, 4), 'p4_left_share': round(p4l, 4), 'trailing_forefoot_roll_gain': round(rg, 4), 'max_arm_abd_deg': round(math.degrees(float(r.get('max_arm_abd_rad', 0.0))), 2), **g, 'all_rock_gates_pass': all(g.values())}
class Atom_Bipedal2DWeightRock(ReadOnlySubconsciousBlock):
  (CLASS_ID, INHERITANCE_LAYER, MOTION_MATURITY, MORPHOLOGY_MATURITY) = ('Atom_Bipedal2DWeightRock', 'Human', 'invariante_multi_move', 'kandidat_1_body')
  SUPPORTED_ROCK_MODES = ('lateral_parallel', 'sagittal_parallel', 'diagonal_2d')
  SUPPORTED_ASSIST_MODES = ('auto_economy', 'economy_arm_outrigger', 'pure_minimal')
  QUALIA_IDS = ('FEEL_PLANTAR_BILATERAL_80_20_TETHER_001', 'FEEL_PLANTAR_SAGITTAL_BALL_TO_HEEL_WAVE_001', 'FEEL_PLANTAR_DIAGONAL_ROLL_TRANSFER_001')
  PHASES_BY_MODE = {'lateral_parallel': ('P0_parallel_tare_50_50', 'P1_shift_to_right_80_20', 'P2_hold_right_pillar_80_20', 'P3_traverse_to_left_80_20', 'P4_hold_left_pillar_80_20', 'P5_return_to_center_50_50', 'P6_quiet_final_tare'), 'sagittal_parallel': ('P0_midfoot_tare', 'P1_rock_forward_to_forefoot_hallux', 'P2_hold_forefoot_hallux_75_25', 'P3_traverse_back_to_heel_anchor', 'P4_hold_heel_anchor_20_80', 'P5_return_to_midfoot_center', 'P6_quiet_final_tare'), 'diagonal_2d': ('P0_diagonal_tare_50_50', 'P1_deploy_pole_and_shift_rear_right_80_20', 'P2_hold_rear_right_pillar_80_20', 'P3_continuous_diagonal_traverse_to_front_left_80_20', 'P4_hold_front_left_pillar_80_20', 'P5_return_center_and_eccentric_pole_stow', 'P6_quiet_final_tare_0nm_arms')}
  DEFAULT_PARAMS = {'rock_mode': 'diagonal_2d', 'assist_mode': 'auto_economy', 'target_pillar_share': 0.805, 'parallel_pillar_share': 0.795, 'target_forefoot_ratio': 0.74, 'target_heel_ball_ratio': 0.205, 'kp_hip_rot': 57.0, 'kp_hip_yaw': 54.0, 'kp_knee_rot': 57.0, 'kp_ankle_yaw_base': 14.0, 'kp_ankle_yaw_load': 36.0, 'kp_ankle_yaw_parallel': 52.0, 'kp_mtp_rot': 45.0, 'hip_capsule_k': 15.1}
  DOF_SIGNATURE = ('legs_bilateral_16dof', 'spine_3syn', 'neck_3dof', 'arms_0nm_or_2d_pole_8dof')
  def _validate_params(self, merged: dict) -> None:
    if merged.get('rock_mode') not in self.SUPPORTED_ROCK_MODES:
      raise ValueError(f"Unsupported rock_mode={merged.get('rock_mode')!r}")
    if merged.get('assist_mode') not in self.SUPPORTED_ASSIST_MODES:
      raise ValueError(f"Unsupported assist_mode={merged.get('assist_mode')!r}")
    mkp = max((float(merged[k]) for k in ('kp_hip_rot', 'kp_hip_yaw', 'kp_knee_rot', 'kp_ankle_yaw_parallel', 'kp_mtp_rot')))
    if mkp > BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD or float(merged['kp_ankle_yaw_base']) + float(merged['kp_ankle_yaw_load']) > BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD:
      raise ValueError('D2-NO-GO VIOLATION: Rotational Kp > 58.0 Nm/rad!')
  def _use_arm(self, organism, ctx: dict) -> bool:
    p = self._params
    if p['rock_mode'] != 'diagonal_2d' or p['assist_mode'] == 'pure_minimal':
      return False
    if p['assist_mode'] == 'auto_economy' and hasattr(organism, 'select_economy_assist_mode'):
      return organism.select_economy_assist_mode(hands_occupied=bool(ctx.get('hands_occupied', False)), arm_assist_permitted=True) == 'economy_arm_outrigger'
    return True
  def start(self, ctx: dict, q_now: dict=None, bal_now=None, organism=None) -> None:
    mode = str(self._params['rock_mode'])
    bs = ctx.get('body_schema') or (organism.get_body_kinematic_schema() if organism is not None and hasattr(organism, 'get_body_kinematic_schema') else {})
    (m_tot, m_hat) = (float(bs.get('total_mass_kg', 60.0)), float(bs.get('hat_mass_kg', 34.98)))
    h_com = float(bs.get('com_height_m', 0.88)) if mode == 'diagonal_2d' else 0.89 * (m_tot / 60.0 if m_tot != 60.0 else 1.0)
    ctx['rock_state'] = {'init': False, 'mode': mode, 'phase_idx': 0, 'phase_t': 0.0, 'stable_t': 0.0, 'u_ref': 0.0, 'env_pole': 0.0, 'i_share': 0.0, 'i_cy': 0.0, 'r_share_filt': 0.5, 'int_prx': 0.0, 'int_pry': 0.0, 'last_cx_ref': 0.0, 'min_ankle_rx_nm': 999.0, 'm_tot': m_tot, 'm_hat': m_hat, 'w_tot': m_tot * 9.81, 'h_com': h_com, 'hip_half_x': float(bs.get('hip_half_span_m', 0.095)), 'q_tare': dict(q_now) if q_now else {}, 'prx_tare': 0.0, 'br_tare': 0.378, 'com_tare': [0.0, -0.042], 'arm_pole_servo': None}
    ctx['rock_audit'] = {'rock_mode': mode, 'completed_phases': 0, 'min_sole_n': 999.0, 'min_macro_pad_n': 999.0, 'min_br': 9.9, 'max_br': 0.0, 'max_lr_drift': 0.0, 'min_rear_knee_rad': 9.9, 'arms_zero_nm_ok': True, 'arm_pole_active': False, 'max_arm_abd_rad': 0.0, 'p3_min_arm_abd_rad': 9.9, 'final_arm_abd_rad': 0.0, 'p6_max_arm_tau_nm': 0.0, 'phase_steps': {}, 'phase_r_share_sum': {}, 'phase_br_sum': {}, 'phase_bl_sum': {}, 'phase_hal_sum': {}}
  def step(self, organism, timeline, ctx: dict, spine_servo: Servo_PlumbedSpineAndNeck, pillar_servo=None, arm_servo=None):
    if 'rock_state' not in ctx:
      self.start(ctx, organism=organism)
    (rs, ra, p) = (ctx['rock_state'], ctx['rock_audit'], self._params)
    (bal, soles, prop) = (organism.get_balance_loss(), organism.get_sole_sense(), organism.get_proprioception())
    (q, qd, dt) = (prop.qpos, prop.qvel, float(ctx['dt']))
    update_ego_velocities(ctx, bal, q, soles)
    mode = rs['mode']
    if not rs['init']:
      (rs['q_tare'], rs['prx_tare']) = (dict(q), clamp(float(bal.pelvis_pitch_rad), -0.015, 0.015))
      (lx, ly0) = (0.02, -0.056) if mode == 'diagonal_2d' else (0.015, -0.052)
      rs['com_tare'] = [clamp(float(bal.com_rel_midfoot_xy[0]), -lx, lx), clamp(float(bal.com_rel_midfoot_xy[1]), ly0, -0.035)]
      rs['last_cx_ref'] = rs['com_tare'][0]
      rs['br_tare'] = clamp(0.5 * (float(soles.ball_ratio_left) + float(soles.ball_ratio_right)), 0.32, 0.44)
      rs['r_share_filt'] = clamp(float(soles.right_n) / max(float(soles.total_n), 220.0), 0.2, 0.8)
      ra['arm_pole_active'] = self._use_arm(organism, ctx)
      if ra['arm_pole_active']:
        sv = Servo_BilateralArmBalanceOutrigger(pole_mode='2d_diagonal_pole')
        sv.reset_state(ctx, q)
        ctx['arm_outrigger']['hat_xy_p0'] = ctx['arm_outrigger']['prev_hat_xy'] = (float(bal.hat_rel_hip_mid_xy[0]), float(bal.hat_rel_hip_mid_xy[1]))
        rs['arm_pole_servo'] = sv
      rs['init'] = True
    phases = self.PHASES_BY_MODE[mode]
    err_sp = float(bal.com_rel_midfoot_xy[0]) - (float(rs['com_tare'][0]) if mode == 'sagittal_parallel' else float(rs['last_cx_ref']))
    spine_cmd = spine_servo.compute(organism, bal, q, qd, err_sp, ctx['spine_rz_keys'])
    rs['phase_t'] += dt
    (idx, phase_lbl) = (rs['phase_idx'], phases[rs['phase_idx']])
    tot_n = max(float(soles.total_n), 220.0)
    r_sh = clamp(float(soles.right_n) / tot_n, 0.05, 0.95)
    vm_mid = ctx['vel_rel']['mid']
    (vx, vy) = (float(vm_mid[0]), float(vm_mid[1]))
    (l_sh, v_mag) = (1.0 - r_sh, math.hypot(vx, vy))
    (cx, cy) = (float(bal.com_rel_midfoot_xy[0]), float(bal.com_rel_midfoot_xy[1]))
    (hx, hy, prx_e, pry_e, pw) = (float(bal.hat_rel_hip_mid_xy[0]), float(bal.hat_rel_hip_mid_xy[1]), float(bal.pelvis_pitch_rad) - rs['prx_tare'], float(bal.pelvis_roll_rad), bal.pelvis_omega)
    (m_tot, m_hat, w_tot, h_com, hip_x) = (rs['m_tot'], rs['m_hat'], rs['w_tot'], rs['h_com'], rs['hip_half_x'])
    (kp_hr, kp_hy, kp_kr, kp_mtp, k_cap) = (float(p['kp_hip_rot']), float(p['kp_hip_yaw']), float(p['kp_knee_rot']), float(p['kp_mtp_rot']), float(p['hip_capsule_k']))
    (du, d2u, adv, done) = (0.0, 0.0, False, False)
    if mode == 'lateral_parallel':
      if idx == 0:
        (rs['u_ref'], rs['stable_t']) = (0.0, rs['stable_t'] + dt if abs(soles.left_n - soles.right_n) <= 42.0 and v_mag < 0.04 else 0.0)
        adv = rs['phase_t'] >= 1.15 and rs['stable_t'] >= 0.85
      elif idx == 1:
        (rs['u_ref'], du, d2u) = min_jerk(rs['phase_t'], 2.45, 0.0, 1.0)
        adv = rs['phase_t'] >= 2.45 and 0.75 <= r_sh <= 0.86 and (soles.left_n >= 65.0) and (v_mag < 0.045)
      elif idx == 2:
        (rs['u_ref'], rs['stable_t']) = (1.0, rs['stable_t'] + dt if 0.75 <= r_sh <= 0.86 and soles.left_n >= 65.0 else 0.0)
        adv = rs['phase_t'] >= 1.55 and rs['stable_t'] >= 1.25
      elif idx == 3:
        (rs['u_ref'], du, d2u) = min_jerk(rs['phase_t'], 3.35, 1.0, -1.0)
        adv = rs['phase_t'] >= 3.35 and 0.75 <= l_sh <= 0.86 and (soles.right_n >= 65.0) and (v_mag < 0.045)
      elif idx == 4:
        (rs['u_ref'], rs['stable_t']) = (-1.0, rs['stable_t'] + dt if 0.75 <= l_sh <= 0.86 and soles.right_n >= 65.0 else 0.0)
        adv = rs['phase_t'] >= 1.55 and rs['stable_t'] >= 1.25
      elif idx == 5:
        (rs['u_ref'], du, d2u) = min_jerk(rs['phase_t'], 2.45, -1.0, 0.0)
        adv = rs['phase_t'] >= 2.45 and abs(soles.left_n - soles.right_n) <= 42.0 and (v_mag < 0.038)
      else:
        (rs['u_ref'], rs['stable_t']) = (0.0, rs['stable_t'] + dt if abs(soles.left_n - soles.right_n) <= 42.0 and v_mag < 0.035 else 0.0)
        done = rs['phase_t'] >= 1.15 and rs['stable_t'] >= 0.85
      span = clamp(float(p['parallel_pillar_share']), 0.75, 0.83) - 0.5
      w_r_des = 0.5 + span * rs['u_ref']
      rs['i_share'] = clamp(rs['i_share'] + 0.35 * (w_r_des - r_sh) * dt, -0.06, 0.06) if abs(du) < 0.001 and soles.left_n > 50.0 and (soles.right_n > 50.0) else rs['i_share'] * max(0.0, 1.0 - 1.2 * dt)
      w_r_ff = clamp(0.5 + span * clamp(rs['u_ref'] + rs['i_share'] / max(span, 0.1), -1.06, 1.06), 0.16, 0.84)
      w_l_ff = 1.0 - w_r_ff
      hx_sp = 0.5 * clamp(abs(float(prop.left_rel_right_xy_m[0])), 0.145, 0.24)
      (dx_du, cx_ref) = (-2.0 * span * hx_sp, rs['com_tare'][0] + (w_l_ff - w_r_ff) * hx_sp)
      rs['last_cx_ref'] = cx_ref
      tau_ax = w_tot * -cy - 480.0 * (cy - rs['com_tare'][1]) - 175.0 * vy
      tau_ay = -m_tot * h_com * (dx_du * d2u) + (w_tot + 360.0) * (cx - cx_ref) + 155.0 * (vx - dx_du * du)
      (wl_r, wr_r) = (0.18 + 0.82 * w_l_ff, 0.18 + 0.82 * w_r_ff)
      (wt_l, wt_r) = (wl_r / (wl_r + wr_r), wr_r / (wl_r + wr_r))
      (rs['int_prx'], rs['int_pry']) = (clamp(rs['int_prx'] + prx_e * dt, -0.2, 0.2), clamp(rs['int_pry'] + pry_e * dt, -0.2, 0.2))
      (tr_ry, kp_az, cmd) = ((w_r_ff - w_l_ff) * hip_x * w_tot, float(p['kp_ankle_yaw_parallel']), dict(spine_cmd))
      for (s, ws_f, wt_s, dku) in (('L', w_l_ff, wt_l, 0.022 * max(0.0, rs['u_ref'])), ('R', w_r_ff, wt_r, 0.022 * max(0.0, -rs['u_ref']))):
        (tx, ty) = (wt_s * tau_ax - 24.0 * float(qd[f'ankle_{s}_rx']), clamp(wt_s * tau_ay, -16.5, 16.5) - 18.0 * float(qd[f'ankle_{s}_ry']))
        (kt, yw) = (max(0.022, rs['q_tare'][f'knee_{s}_rx']), 0.3 + 0.7 * ws_f)
        cmd.update({f'ankle_{s}_rx': tx, f'ankle_{s}_ry': ty, f'ankle_{s}_rz': kp_az * (rs['q_tare'][f'ankle_{s}_rz'] - float(q[f'ankle_{s}_rz'])) - 6.0 * float(qd[f'ankle_{s}_rz']), f'mtp_{s}_rx': 0.045 * max(0.0, (tx + 0.005 * ws_f * w_tot) / 0.145) + kp_mtp * (rs['q_tare'][f'mtp_{s}_rx'] - float(q[f'mtp_{s}_rx'])) - 3.5 * float(qd[f'mtp_{s}_rx']), f'knee_{s}_rx': -95.0 * ws_f * math.sin(max(0.0, float(q[f'knee_{s}_rx']) - kt)) + kp_kr * (kt + dku - float(q[f'knee_{s}_rx'])) - 28.0 * float(qd[f'knee_{s}_rx']), f'hip_{s}_rx': wt_s * (m_hat * 9.81 * -hy) + k_cap * (float(q[f'hip_{s}_rx']) - rs['q_tare'][f'hip_{s}_rx']) + kp_hr * prx_e + 72.0 * rs['int_prx'] + 25.0 * float(pw[0]) - 6.5 * float(qd[f'hip_{s}_rx']), f'hip_{s}_ry': wt_s * (m_hat * 9.81 * hx + tr_ry) + k_cap * float(q[f'hip_{s}_ry']) + kp_hr * pry_e + 72.0 * rs['int_pry'] + 25.0 * float(pw[1]) - 6.5 * float(qd[f'hip_{s}_ry']), f'hip_{s}_rz': yw * kp_hy * (rs['q_tare'][f'hip_{s}_rz'] - float(q[f'hip_{s}_rz'])) + 14.0 * float(pw[2]) - 6.0 * float(qd[f'hip_{s}_rz'])})
      (exp_soles, relaxed) = ([round((1.0 - w_r_des) * w_tot, 1), round(w_r_des * w_tot, 1)], ['arms_L_R'])
    elif mode == 'sagittal_parallel':
      br_m = 0.5 * (float(soles.ball_ratio_left) + float(soles.ball_ratio_right))
      h_min = min(float(soles.pads_n.get('heel_L', 0.0)), float(soles.pads_n.get('heel_R', 0.0)))
      b_min = min(float(soles.pads_n.get('ball_L', 0.0)), float(soles.pads_n.get('ball_R', 0.0)))
      lr_d = abs(float(soles.left_n) - float(soles.right_n))
      if idx == 0:
        (rs['u_ref'], rs['stable_t']) = (0.0, rs['stable_t'] + dt if 0.31 <= br_m <= 0.45 and lr_d <= 42.0 and (v_mag < 0.04) else 0.0)
        adv = rs['phase_t'] >= 1.15 and rs['stable_t'] >= 0.85
      elif idx == 1:
        (rs['u_ref'], du, d2u) = min_jerk(rs['phase_t'], 2.5, 0.0, 1.0)
        adv = rs['phase_t'] >= 2.5 and 0.66 <= br_m <= 0.84 and (h_min >= 38.0) and (v_mag < 0.042)
      elif idx == 2:
        (rs['u_ref'], rs['stable_t']) = (1.0, rs['stable_t'] + dt if 0.66 <= br_m <= 0.84 and h_min >= 38.0 else 0.0)
        adv = rs['phase_t'] >= 1.55 and rs['stable_t'] >= 1.25
      elif idx == 3:
        (rs['u_ref'], du, d2u) = min_jerk(rs['phase_t'], 3.4, 1.0, -1.0)
        adv = rs['phase_t'] >= 3.4 and 0.15 <= br_m <= 0.27 and (b_min >= 38.0) and (v_mag < 0.042)
      elif idx == 4:
        (rs['u_ref'], rs['stable_t']) = (-1.0, rs['stable_t'] + dt if 0.15 <= br_m <= 0.27 and b_min >= 38.0 else 0.0)
        adv = rs['phase_t'] >= 1.55 and rs['stable_t'] >= 1.25
      elif idx == 5:
        (rs['u_ref'], du, d2u) = min_jerk(rs['phase_t'], 2.45, -1.0, 0.0)
        adv = rs['phase_t'] >= 2.45 and 0.32 <= br_m <= 0.44 and (v_mag < 0.038)
      else:
        (rs['u_ref'], rs['stable_t']) = (0.0, rs['stable_t'] + dt if 0.32 <= br_m <= 0.44 and lr_d <= 42.0 and (v_mag < 0.035) else 0.0)
        done = rs['phase_t'] >= 1.15 and rs['stable_t'] >= 0.85
      (bra, brp, brt) = (clamp(float(p['target_forefoot_ratio']), 0.68, 0.8), clamp(float(p['target_heel_ball_ratio']), 0.18, 0.24), rs['br_tare'])
      (dya, dyp) = (-0.1325 * (bra - brt), 0.1325 * (brt - brp))
      (br_des, dys, cyb) = (brt + (bra - brt) * rs['u_ref'], dya, rs['com_tare'][1] + dya * rs['u_ref']) if rs['u_ref'] >= 0.0 else (brt - (brt - brp) * -rs['u_ref'], -dyp, rs['com_tare'][1] + dyp * -rs['u_ref'])
      rs['i_cy'] = clamp(rs['i_cy'] - 0.035 * (br_des - br_m) * dt, -0.015, 0.01) if abs(du) < 0.001 and soles.total_n > 400.0 else rs['i_cy'] * max(0.0, 1.0 - 1.0 * dt)
      cy_ref = clamp(cyb + rs['i_cy'], -0.106, -0.014)
      tau_ax = w_tot * -cy_ref + m_tot * h_com * (dys * d2u) - (w_tot + 420.0) * (cy - cy_ref) - 175.0 * (vy - dys * du)
      tau_ay = w_tot * cx + 460.0 * (cx - rs['com_tare'][0]) + 155.0 * vx
      (rs['int_prx'], rs['int_pry']) = (clamp(rs['int_prx'] + prx_e * dt, -0.2, 0.2), clamp(rs['int_pry'] + pry_e * dt, -0.2, 0.2))
      (hff, kp_az, cmd) = (1.35 * max(0.0, rs['u_ref']), float(p['kp_ankle_yaw_parallel']), dict(spine_cmd))
      for s in ('L', 'R'):
        (tx, ty, kt) = (0.5 * tau_ax - 24.0 * float(qd[f'ankle_{s}_rx']), 0.5 * tau_ay - 20.0 * float(qd[f'ankle_{s}_ry']), max(0.022, rs['q_tare'][f'knee_{s}_rx']))
        cmd.update({f'ankle_{s}_rx': tx, f'ankle_{s}_ry': ty, f'ankle_{s}_rz': kp_az * (rs['q_tare'][f'ankle_{s}_rz'] - float(q[f'ankle_{s}_rz'])) - 6.0 * float(qd[f'ankle_{s}_rz']), f'mtp_{s}_rx': 0.048 * max(0.0, (tx + 0.005 * 0.5 * w_tot) / 0.145) + hff + kp_mtp * (rs['q_tare'][f'mtp_{s}_rx'] - float(q[f'mtp_{s}_rx'])) - 3.5 * float(qd[f'mtp_{s}_rx']), f'knee_{s}_rx': -48.0 * math.sin(max(0.0, float(q[f'knee_{s}_rx']) - kt)) + kp_kr * (kt - float(q[f'knee_{s}_rx'])) - 28.0 * float(qd[f'knee_{s}_rx']), f'hip_{s}_rx': 0.5 * (m_hat * 9.81 * -hy) + k_cap * (float(q[f'hip_{s}_rx']) - rs['q_tare'][f'hip_{s}_rx']) + kp_hr * prx_e + 72.0 * rs['int_prx'] + 25.0 * float(pw[0]) - 6.5 * float(qd[f'hip_{s}_rx']), f'hip_{s}_ry': 0.5 * (m_hat * 9.81 * hx) + k_cap * float(q[f'hip_{s}_ry']) + kp_hr * pry_e + 72.0 * rs['int_pry'] + 25.0 * float(pw[1]) - 6.5 * float(qd[f'hip_{s}_ry']), f'hip_{s}_rz': kp_hy * (rs['q_tare'][f'hip_{s}_rz'] - float(q[f'hip_{s}_rz'])) + 14.0 * float(pw[2]) - 6.0 * float(qd[f'hip_{s}_rz'])})
      hw = round(0.5 * w_tot, 1)
      (exp_soles, relaxed) = ([hw, hw], ['arms_L_R'])
    else:
      rs['r_share_filt'] += dt / (0.02 + dt) * (r_sh - rs['r_share_filt'])
      (l_sf, stow) = (1.0 - rs['r_share_filt'], False)
      if idx == 0:
        (rs['u_ref'], rs['env_pole'], rs['stable_t']) = (0.0, 0.0, rs['stable_t'] + dt if abs(soles.left_n - soles.right_n) <= 45.0 and v_mag < 0.04 else 0.0)
        adv = rs['phase_t'] >= 1.15 and rs['stable_t'] >= 0.85
      elif idx == 1:
        (rs['u_ref'], du, d2u) = min_jerk(rs['phase_t'], 2.6, 0.0, -1.0)
        rs['env_pole'] = min_jerk(rs['phase_t'], 2.2, 0.0, 1.0)[0] if ra['arm_pole_active'] else 0.0
        adv = rs['phase_t'] >= 2.6 and 0.75 <= rs['r_share_filt'] <= 0.86 and (soles.left_n >= 60.0) and (rs['env_pole'] >= 0.99 or not ra['arm_pole_active']) and (v_mag < 0.048)
      elif idx == 2:
        (rs['u_ref'], rs['env_pole']) = (-1.0, 1.0 if ra['arm_pole_active'] else 0.0)
        rs['stable_t'] = rs['stable_t'] + dt if 0.75 <= rs['r_share_filt'] <= 0.86 and soles.left_n >= 60.0 else max(0.0, rs['stable_t'] - 0.5 * dt)
        adv = rs['phase_t'] >= 1.55 and rs['stable_t'] >= 1.2
      elif idx == 3:
        (rs['u_ref'], du, d2u) = min_jerk(rs['phase_t'], 3.85, -1.0, 1.0)
        rs['env_pole'] = 1.0 if ra['arm_pole_active'] else 0.0
        adv = rs['phase_t'] >= 3.85 and 0.75 <= l_sf <= 0.86 and (soles.right_n >= 60.0) and (v_mag < 0.048)
      elif idx == 4:
        (rs['u_ref'], rs['env_pole']) = (1.0, 1.0 if ra['arm_pole_active'] else 0.0)
        rs['stable_t'] = rs['stable_t'] + dt if 0.75 <= l_sf <= 0.86 and soles.right_n >= 60.0 else max(0.0, rs['stable_t'] - 0.5 * dt)
        adv = rs['phase_t'] >= 1.55 and rs['stable_t'] >= 1.2
      elif idx == 5:
        (rs['u_ref'], du, d2u) = min_jerk(rs['phase_t'], 2.65, 1.0, 0.0)
        (rs['env_pole'], stow) = (min_jerk(rs['phase_t'], 2.4, 1.0, 0.0)[0] if ra['arm_pole_active'] else 0.0, True)
        adv = rs['phase_t'] >= 2.65 and rs['env_pole'] <= 0.001 and (abs(soles.left_n - soles.right_n) <= 46.0) and (v_mag < 0.042) and (max(abs(float(qd['sh_L_ry'])), abs(float(qd['sh_R_ry']))) < 0.25)
      else:
        (rs['u_ref'], rs['env_pole'], rs['stable_t']) = (0.0, 0.0, rs['stable_t'] + dt if abs(soles.left_n - soles.right_n) <= 46.0 and v_mag < 0.038 else 0.0)
        done = rs['phase_t'] >= 1.2 and rs['stable_t'] >= 0.85
      span = clamp(float(p['target_pillar_share']), 0.76, 0.84) - 0.5
      w_r_des = 0.5 - span * rs['u_ref']
      if soles.left_n > 50.0 and soles.right_n > 50.0:
        rs['i_share'] = clamp(rs['i_share'] + (0.48 if abs(du) < 0.001 else 0.2) * (w_r_des - rs['r_share_filt']) * dt, -0.095, 0.095)
      u_eff = clamp(rs['u_ref'] - rs['i_share'] / max(span, 0.1), -1.14, 1.14)
      w_r_ff = clamp(0.5 - span * u_eff, 0.14, 0.86)
      w_l_ff = 1.0 - w_r_ff
      lr = np.array(prop.left_rel_right_xy_m, dtype=float)
      (ank_L, ank_R) = (0.5 * lr, -0.5 * lr)
      (y0_t, cx0_t) = (float(rs['com_tare'][1]), float(rs['com_tare'][0]))
      def _lcop(uv):
        uc = clamp(uv, -1.15, 1.15)
        return (y0_t + 0.004 * (0.5 * uc * (uc - 1.0)) - 0.018 * (0.5 * uc * (uc + 1.0)), y0_t - 0.004 * (0.5 * uc * (uc - 1.0)) - 0.046 * (0.5 * uc * (uc + 1.0)))
      def _pu(uv):
        wr = clamp(0.5 - span * uv, 0.13, 0.87)
        (yl, yr) = _lcop(uv)
        return np.array([cx0_t + (1.0 - wr) * float(ank_L[0]) + wr * float(ank_R[0]), (1.0 - wr) * (float(ank_L[1]) + yl) + wr * (float(ank_R[1]) + yr)], dtype=float)
      (r0, rp, rm) = (_pu(u_eff), _pu(u_eff + 0.0001), _pu(u_eff - 0.0001))
      (dr, d2r) = ((rp - rm) / 0.0002, (rp - 2.0 * r0 + rm) / 1e-08)
      (r_ref, v_ref, a_ref) = (r0, dr * du, dr * d2u + d2r * (du * du))
      rs['last_cx_ref'] = float(r_ref[0])
      (yl_c, yr_c) = _lcop(u_eff)
      (ex, ey, evx, evy) = (cx - float(r_ref[0]), cy - float(r_ref[1]), vx - float(v_ref[0]), vy - float(v_ref[1]))
      w_r_ctrl = clamp(0.72 * w_r_ff + 0.28 * rs['r_share_filt'], 0.12, 0.88)
      w_l_ctrl = 1.0 - w_r_ctrl
      xcop = float(r_ref[0]) - 0.9 * (h_com / 9.81) * float(a_ref[0]) + (w_tot + 420.0) / w_tot * ex + 195.0 / w_tot * evx
      ycop = float(r_ref[1]) - 0.9 * (h_com / 9.81) * float(a_ref[1]) + (w_tot + 435.0) / w_tot * ey + 210.0 / w_tot * evy
      tau_ay = w_tot * (xcop - (l_sf * float(ank_L[0]) + rs['r_share_filt'] * float(ank_R[0])))
      tau_ax = w_tot * (l_sf * float(ank_L[1]) + rs['r_share_filt'] * float(ank_R[1]) - ycop)
      (tffl, tffr) = (w_l_ctrl * w_tot * -yl_c, w_r_ctrl * w_tot * -yr_c)
      trem_ax = tau_ax - (tffl + tffr)
      (wl2, wr2) = (w_l_ctrl * w_l_ctrl, w_r_ctrl * w_r_ctrl)
      (rs['int_prx'], rs['int_pry']) = (clamp(rs['int_prx'] + prx_e * dt, -0.22, 0.22), clamp(rs['int_pry'] + pry_e * dt, -0.22, 0.22))
      (tr_ry, dym, rr, fl) = ((w_r_ff - w_l_ff) * hip_x * w_tot, clamp(cy - y0_t, -0.075, 0.065), max(0.0, -rs['u_ref']), max(0.0, rs['u_ref']))
      cmd = dict(spine_cmd)
      for (s, ws_n, fn_m, wt_a, t_ff, dkv, m_ff, m_lv) in (('L', w_l_ctrl, float(soles.left_n), wl2 / (wl2 + wr2), tffl, 2.35 * max(0.0, -dym) + 0.018 * rr, 0.55 * fl, 0.094), ('R', w_r_ctrl, float(soles.right_n), wr2 / (wl2 + wr2), tffr, 2.35 * max(0.0, +dym) + 0.018 * fl, 1.65 * fl, 0.112)):
        tx = min(m_lv * max(fn_m, 55.0), t_ff + ws_n * trem_ax) - 24.0 * float(qd[f'ankle_{s}_rx'])
        rs['min_ankle_rx_nm'] = min(rs['min_ankle_rx_nm'], tx)
        ayc = min(14.6, 0.027 * max(fn_m, 55.0))
        ty = clamp(wt_a * tau_ay, -ayc, ayc) - (8.0 + 10.0 * ws_n) * float(qd[f'ankle_{s}_ry'])
        (kparz, kt, yw) = (float(p['kp_ankle_yaw_base']) + float(p['kp_ankle_yaw_load']) * ws_n, rs['q_tare'][f'knee_{s}_rx'], 0.25 + 0.75 * ws_n)
        kg = clamp(kt + dkv, 0.14, 0.4)
        cmd.update({f'ankle_{s}_rx': tx, f'ankle_{s}_ry': ty, f'ankle_{s}_rz': kparz * (rs['q_tare'][f'ankle_{s}_rz'] - float(q[f'ankle_{s}_rz'])) - (3.5 + 3.0 * ws_n) * float(qd[f'ankle_{s}_rz']), f'mtp_{s}_rx': 0.045 * max(0.0, (tx + 0.005 * ws_n * w_tot) / 0.145) + m_ff + kp_mtp * (rs['q_tare'][f'mtp_{s}_rx'] - float(q[f'mtp_{s}_rx'])) - 3.5 * float(qd[f'mtp_{s}_rx']), f'knee_{s}_rx': -8.0 * ws_n - 95.0 * ws_n * math.sin(float(q[f'knee_{s}_rx']) - kt) + kp_kr * (kg - float(q[f'knee_{s}_rx'])) - 28.0 * float(qd[f'knee_{s}_rx']), f'hip_{s}_rx': ws_n * (m_hat * 9.81 * -hy) + k_cap * (float(q[f'hip_{s}_rx']) - rs['q_tare'][f'hip_{s}_rx']) + kp_hr * prx_e + 72.0 * rs['int_prx'] + 25.0 * float(pw[0]) - 6.5 * float(qd[f'hip_{s}_rx']), f'hip_{s}_ry': ws_n * (m_hat * 9.81 * hx + tr_ry) + k_cap * float(q[f'hip_{s}_ry']) + kp_hr * pry_e + 68.0 * rs['int_pry'] + 26.0 * float(pw[1]) - 8.5 * float(qd[f'hip_{s}_ry']), f'hip_{s}_rz': yw * kp_hy * (rs['q_tare'][f'hip_{s}_rz'] - float(q[f'hip_{s}_rz'])) + 14.0 * yw * float(pw[2]) - 6.0 * float(qd[f'hip_{s}_rz'])})
      arm_s = arm_servo or rs['arm_pole_servo']
      acmd = arm_s.compute(organism, bal, soles, q, qd, stance_side='L', phase=phase_lbl, state=ctx, dt=dt, u_ref=rs['u_ref'], env_pole=rs['env_pole'], err_x=ex, ev_x=evx, ev_y=evy, is_stowing_override=stow)[0] if arm_s is not None and ra['arm_pole_active'] else {}
      if acmd:
        cmd.update(acmd)
      (relaxed, exp_soles) = (['wrists_forearms'] if acmd else ['arms_L_R'], [round((1.0 - w_r_des) * w_tot, 1), round(w_r_des * w_tot, 1)])
    ra['min_sole_n'] = min(ra['min_sole_n'], float(soles.left_n), float(soles.right_n))
    if soles.pads_n:
      ra['min_macro_pad_n'] = min(ra['min_macro_pad_n'], min((float(v) for v in soles.pads_n.values())))
    (ra['min_br'], ra['max_br']) = (min(ra['min_br'], float(soles.ball_ratio_left), float(soles.ball_ratio_right)), max(ra['max_br'], float(soles.ball_ratio_left), float(soles.ball_ratio_right)))
    (ra['max_lr_drift'], ra['min_rear_knee_rad']) = (max(ra['max_lr_drift'], abs(r_sh - 0.5)), min(ra['min_rear_knee_rad'], float(q['knee_R_rx'])))
    abd = max(abs(float(q.get('sh_L_ry', 0.0))), abs(float(q.get('sh_R_ry', 0.0))))
    (ra['max_arm_abd_rad'], ra['final_arm_abd_rad']) = (max(ra['max_arm_abd_rad'], abd), abd)
    if idx == 3:
      ra['p3_min_arm_abd_rad'] = min(ra['p3_min_arm_abd_rad'], abd)
    if any((k.startswith(_ARM_PREF) and abs(v) > 1e-06 for (k, v) in cmd.items())):
      ra['arms_zero_nm_ok'] = False
      if idx == 6:
        ra['p6_max_arm_tau_nm'] = max(ra['p6_max_arm_tau_nm'], max((abs(v) for (k, v) in cmd.items() if k.startswith(_ARM_PREF))))
    ra['phase_steps'][idx] = ra['phase_steps'].get(idx, 0) + 1
    ra['phase_r_share_sum'][idx] = ra['phase_r_share_sum'].get(idx, 0.0) + float(soles.right_n) / max(float(soles.total_n), 1.0)
    ra['phase_bl_sum'][idx] = ra['phase_bl_sum'].get(idx, 0.0) + float(soles.ball_ratio_left)
    ra['phase_br_sum'][idx] = ra['phase_br_sum'].get(idx, 0.0) + float(soles.ball_ratio_right)
    ra['phase_hal_sum'][idx] = ra['phase_hal_sum'].get(idx, 0.0) + float(getattr(soles, 'hallux_n_left', 0.0)) + float(getattr(soles, 'hallux_n_right', 0.0))
    ra['completed_phases'] = max(ra['completed_phases'], idx + 1)
    if adv and rs['phase_idx'] < len(phases) - 1:
      (rs['phase_idx'], rs['phase_t'], rs['stable_t']) = (rs['phase_idx'] + 1, 0.0, 0.0)
    return (cmd, exp_soles, relaxed, phase_lbl, done)
def _hermite_1d_to_rest(t: float, duration: float, x0: float, v0: float, xg: float):
  T = max(float(duration), 0.25)
  if t <= 0.0:
    return (float(x0), float(v0), 0.0)
  if t >= T:
    return (float(xg), 0.0, 0.0)
  u = t / T
  u2 = u * u
  (u3, u4, u5) = (u2 * u, u2 * u2, u2 * u2 * u)
  (dx, vt) = (float(xg - x0), float(v0) * T)
  (sp, dsp, d2sp) = (10.0 * u3 - 15.0 * u4 + 6.0 * u5, (30.0 * u2 - 60.0 * u3 + 30.0 * u4) / T, (60.0 * u - 180.0 * u2 + 120.0 * u3) / (T * T))
  (pv, dpv, d2pv) = (u - 6.0 * u3 + 8.0 * u4 - 3.0 * u5, (1.0 - 18.0 * u2 + 32.0 * u3 - 15.0 * u4) / T, (-36.0 * u + 96.0 * u2 - 60.0 * u3) / (T * T))
  return (float(x0) + vt * pv + dx * sp, vt * dpv + dx * dsp, vt * d2pv + dx * d2sp)
def _solve_2link_level_diag_leg(y_ank_rel_hip: float, z_hip: float, l1: float, l2: float, prx_t: float):
  d = clamp(math.hypot(y_ank_rel_hip, z_hip), abs(l1 - l2) + 0.04, l1 + l2 - 0.002)
  k_rx = clamp(math.acos(clamp((d * d - l1 * l1 - l2 * l2) / (2.0 * l1 * l2), -0.995, 0.9995)), 0.17, 0.38)
  h_rx = math.atan2(y_ank_rel_hip, z_hip) - math.atan2(l2 * math.sin(k_rx), l1 + l2 * math.cos(k_rx)) - prx_t
  return (h_rx, k_rx, -(prx_t + h_rx + k_rx))
def init_2d_diagonal_suspension_state(ctx: dict, organism, q_now: dict, bal_now=None, retare: bool=False, target_front_share: float=0.5, glide_duration_s: float=None) -> dict:
  bal = bal_now if bal_now is not None else organism.get_balance_loss()
  (soles, prop) = (organism.get_sole_sense(), organism.get_proprioception())
  (dx_lr, dy_lr) = (float(prop.left_rel_right_xy_m[0]), float(prop.left_rel_right_xy_m[1]))
  pose_m = getattr(organism, '_pose_mode', 'neutral_stand')
  (is_geom_diag, is_pose_diag) = (abs(dy_lr) > 0.06, pose_m in ('diagonal_stand_L_fwd', 'diagonal_stand_R_fwd'))
  is_diag = is_geom_diag or is_pose_diag
  leg_now = {s: (float(q_now[f'hip_{s}_rx']), float(q_now[f'knee_{s}_rx']), float(q_now[f'ankle_{s}_rx'])) for s in ('L', 'R')}
  rz_now = {'L': float(q_now.get('hip_L_rz', 0.0)), 'R': float(q_now.get('hip_R_rz', 0.0))}
  if retare or is_geom_diag:
    ctx['stance_2d_tare'] = {'q_2d': dict(q_now), 'leg_2d': dict(leg_now), 'prx_2d': float(bal.pelvis_pitch_rad), 'pry_2d': float(bal.pelvis_roll_rad), 'com_mid_xy': (float(bal.com_rel_midfoot_xy[0]), float(bal.com_rel_midfoot_xy[1])), 'dx_lr': dx_lr, 'dy_lr': dy_lr, 'hip_rz_tare': dict(rz_now), 'is_diagonal': bool(is_diag)}
  bs = ctx.get('body_schema') or (organism.get_body_kinematic_schema() if hasattr(organism, 'get_body_kinematic_schema') else {})
  (l1, l2) = (float(bs.get('thigh_length_m', 0.41)), float(bs.get('shank_length_m', 0.398)))
  h_sc = (l1 + l2) / 0.808
  prx_t = clamp(float((ctx.get('p0_baseline') or {}).get('tare_prx', bal.pelvis_pitch_rad)), -0.02, 0.02)
  z_ent = 0.5 * sum((l1 * math.cos(prx_t + float(q_now[f'hip_{s}_rx'])) + l2 * math.cos(prx_t + float(q_now[f'hip_{s}_rx']) + float(q_now[f'knee_{s}_rx'])) for s in ('L', 'R')))
  z_susp = clamp(z_ent, 0.795 * h_sc, 0.7985 * h_sc)
  tot_n = max(float(soles.total_n), 220.0)
  r_sh0 = clamp(float(soles.right_n) / tot_n, 0.08, 0.92)
  wf = clamp(float(target_front_share), 0.14, 0.88)
  front_side = 'L' if dy_lr <= 0.0 else 'R'
  wf0 = 1.0 - r_sh0 if front_side == 'L' else r_sh0
  if glide_duration_s is not None:
    t_gl = max(0.35, float(glide_duration_s))
  elif abs(wf - 0.5) <= 0.0001:
    t_gl = clamp(0.95 + 1.4 * abs(r_sh0 - 0.5), 0.95, 1.55)
  else:
    t_gl = clamp(1.1 + 1.65 * abs(wf - wf0), 1.1, 2.2)
  vm0 = (ctx.get('vel_rel') or {}).get('mid') or [0.0, 0.0]
  br = getattr(organism, '_bridge', None)
  entry_cmd = dict(br.muscle_actual_nm) if br is not None and getattr(br, '_muscle_initialized', False) else dict((ctx.get('handoff') or {}).get('last_cmd_nm') or ctx.get('prev_bipedal_cmd') or {})
  st_d = {'ready': True, 'use_2d_susp': bool(is_geom_diag and (not is_pose_diag) or abs(wf - 0.5) > 0.001), 'target_front_share': wf, 'front_side': front_side, 't_el': 0.0, 'T_glide': t_gl, 'w_r0': r_sh0, 'r_sh_f': r_sh0, 'i_sh': 0.0, 'i_dk': 0.0, 'com0': np.array([clamp(float(bal.com_rel_midfoot_xy[0]), -0.095, 0.095), clamp(float(bal.com_rel_midfoot_xy[1]), -0.135, 0.045)], dtype=float), 'vel0': np.array([clamp(float(vm0[0]), -0.18, 0.18), clamp(float(vm0[1]), -0.18, 0.18)], dtype=float), 'prx_t': prx_t, 'pry0': clamp(float(bal.pelvis_roll_rad), -0.06, 0.06), 'int_prx': 0.0, 'int_pry': 0.0, 'q_ent': dict(q_now), 'z_susp': z_susp, 'entry_cmd': entry_cmd}
  ctx['qbr_diag_susp'] = st_d
  return st_d
def evaluate_2d_diagonal_bridge_status(bal, soles, prop, ctx: dict, qbr_state: dict) -> dict:
  dy_lr = float(prop.left_rel_right_xy_m[1])
  f_side = 'L' if dy_lr <= 0.0 else 'R'
  r_side = 'R' if f_side == 'L' else 'L'
  tot_n = max(float(soles.total_n), 200.0)
  fn_f = float(soles.left_n if f_side == 'L' else soles.right_n)
  fn_r = float(soles.right_n if f_side == 'L' else soles.left_n)
  f_sh = fn_f / tot_n
  cf = bal.com_rel_left_xy if f_side == 'L' else bal.com_rel_right_xy
  (cx_f, cy_f) = (float(cf[0]), float(cf[1]))
  vm = (ctx.get('vel_rel') or {}).get('mid') or [0.0, 0.0]
  v_mid = math.hypot(float(vm[0]), float(vm[1]))
  wf = float(qbr_state.get('target_front_share', 0.5))
  t_done = float(qbr_state.get('t_el', 0.0)) >= float(qbr_state.get('T_glide', 1.4))
  in_cone = abs(cx_f) <= 0.035
  sh_ok = abs(f_sh - wf) <= 0.055 and fn_r >= 32.0
  return {'front_side': f_side, 'rear_side': r_side, 'front_share': round(f_sh, 4), 'front_sole_n': round(fn_f, 2), 'rear_sole_n': round(fn_r, 2), 'cx_front_m': round(cx_f, 4), 'cy_front_m': round(cy_f, 4), 'v_mid_mps': round(v_mid, 4), 'in_capture_cone_035m': in_cone, 'bridge_converged': bool(t_done and sh_ok and (in_cone if wf >= 0.8 else True) and (v_mid <= 0.048))}
def compute_2d_diagonal_bipedal_suspension_cmd(organism, bal, soles, prop, ctx: dict, qbr_state: dict, spine_servo: Servo_PlumbedSpineAndNeck=None, target_front_share: float=None) -> dict:
  """Parameterized 200 Hz 2D Diagonal Suspension & CoM Feeder (50/50 settle OR 50/50 -> ~82..86% inside |cx_st|<=0.035m)."""
  (q, qd, dt) = (prop.qpos, prop.qvel, float(ctx['dt']))
  update_closed_chain_ego_heading(ctx, bal, soles, q)
  bs = ctx.get('body_schema') or (organism.get_body_kinematic_schema() if hasattr(organism, 'get_body_kinematic_schema') else {})
  m_tot = float(bs.get('total_mass_kg', 60.0))
  w_tot = float(ctx.get('w_tot', m_tot * 9.81))
  sw_sc = w_tot / 588.6
  m_hat = float(ctx.get('m_hat', bs.get('hat_mass_kg', 34.98 * sw_sc)))
  (h_com, hip_x) = (float(bs.get('com_height_m', 0.88)), float(bs.get('hip_half_span_m', 0.095)))
  (l1, l2) = (float(bs.get('thigh_length_m', 0.41)), float(bs.get('shank_length_m', 0.398)))
  l_leg = max(0.65, l1 + l2)
  if target_front_share is not None:
    qbr_state['target_front_share'] = clamp(float(target_front_share), 0.14, 0.88)
  wf = clamp(float(qbr_state.get('target_front_share', 0.5)), 0.14, 0.88)
  qbr_state['t_el'] = float(qbr_state.get('t_el', 0.0)) + dt
  (t_el, T_glide) = (qbr_state['t_el'], float(qbr_state.get('T_glide', 1.4)))
  s_g = min_jerk(t_el, T_glide, 0.0, 1.0)[0]
  tot_n = max(float(soles.total_n), 220.0 * sw_sc)
  r_sh_raw = clamp(float(soles.right_n) / tot_n, 0.05, 0.95)
  qbr_state['r_sh_f'] += dt / (0.018 + dt) * (r_sh_raw - qbr_state['r_sh_f'])
  r_sf = qbr_state['r_sh_f']
  l_sf = 1.0 - r_sf
  lr = np.array(prop.left_rel_right_xy_m, dtype=float)
  (ank_L, ank_R) = (0.5 * lr, -0.5 * lr)
  dx_signed = float(lr[0]) if abs(float(lr[0])) >= 0.12 else 0.185 if float(lr[0]) >= 0.0 else -0.185
  dy_signed = float(lr[1])
  slope_yx = dy_signed / dx_signed
  front_side = 'L' if dy_signed <= 0.0 else 'R'
  w_l_goal = wf if front_side == 'L' else 1.0 - wf
  w_r_goal = 1.0 - w_l_goal
  ank_fx = float(ank_L[0] if front_side == 'L' else ank_R[0])
  x_base = (w_l_goal - 0.5) * dx_signed
  if wf >= 0.8:
    x_base = clamp(x_base, ank_fx - 0.028, ank_fx + 0.028)
  (cx, cy) = (float(bal.com_rel_midfoot_xy[0]), float(bal.com_rel_midfoot_xy[1]))
  vm = ctx['vel_rel']['mid']
  (vx, vy) = (float(vm[0]), float(vm[1]))
  min_f_gate = (42.0 if abs(wf - 0.5) > 0.001 else 70.0) * sw_sc
  if float(soles.left_n) > min_f_gate and float(soles.right_n) > min_f_gate and (s_g >= 0.8):
    qbr_state['i_sh'] = clamp(qbr_state['i_sh'] + 0.36 * (w_r_goal - r_sf) * dt, -0.075, 0.075)
  xg_goal = x_base - qbr_state['i_sh'] * dx_signed
  if wf >= 0.8:
    xg_goal = clamp(xg_goal, ank_fx - 0.032, ank_fx + 0.032)
  (rx_ref, vx_ref, ax_ref) = _hermite_1d_to_rest(t_el, T_glide, float(qbr_state['com0'][0]), float(qbr_state['vel0'][0]), xg_goal)
  (y_diag_ref, vy_ref, ay_ref) = (-0.042 + slope_yx * rx_ref, slope_yx * vx_ref, slope_yx * ax_ref)
  s_pull = cos_ramp(t_el / 0.36)
  y_off0 = float(qbr_state['com0'][1]) - (-0.042 + slope_yx * float(qbr_state['com0'][0]))
  ry_ref = y_diag_ref + (1.0 - s_pull) * y_off0
  (ex, ey, evx, evy) = (cx - rx_ref, cy - ry_ref, vx - vx_ref, vy - vy_ref)
  xcop = rx_ref - 0.88 * (h_com / 9.81) * ax_ref + (w_tot + 460.0 * sw_sc) / w_tot * ex + 205.0 * sw_sc / w_tot * evx
  ycop = ry_ref - 0.88 * (h_com / 9.81) * ay_ref + (w_tot + 450.0 * sw_sc) / w_tot * ey + 210.0 * sw_sc / w_tot * evy
  w_l_cx = clamp(0.5 + cx / dx_signed, 0.06, 0.94)
  w_l_req = clamp(0.5 + xcop / dx_signed, 0.06, 0.94)
  err_wl = l_sf - w_l_req
  qbr_state['i_dk'] = clamp(qbr_state['i_dk'] + 0.24 * err_wl * dt, -0.045, 0.045)
  dk_alloc = clamp(0.24 * err_wl + qbr_state['i_dk'], -0.07, 0.07)
  w_l_ctrl = clamp(0.65 * w_l_req + 0.35 * w_l_cx, 0.08, 0.92)
  w_r_ctrl = 1.0 - w_l_ctrl
  tau_ay = w_tot * (xcop - (l_sf * float(ank_L[0]) + r_sf * float(ank_R[0])))
  y_ank_ctrl = w_l_ctrl * float(ank_L[1]) + w_r_ctrl * float(ank_R[1])
  tau_ax_tot = w_tot * (y_ank_ctrl - ycop)
  (t_sag_L, t_sag_R) = (w_l_ctrl * tau_ax_tot, w_r_ctrl * tau_ax_tot)
  (wl2, wr2) = (w_l_ctrl * w_l_ctrl, w_r_ctrl * w_r_ctrl + 1e-06)
  prx_t = float(qbr_state['prx_t'])
  (prx_e, pry_e) = (float(bal.pelvis_pitch_rad) - prx_t, float(bal.pelvis_roll_rad) - (1.0 - s_g) * float(qbr_state['pry0']))
  qbr_state['int_prx'] = clamp(qbr_state['int_prx'] + prx_e * dt, -0.22, 0.22)
  qbr_state['int_pry'] = clamp(qbr_state['int_pry'] + pry_e * dt, -0.22, 0.22)
  (hx, hy, pw) = (float(bal.hat_rel_hip_mid_xy[0]), float(bal.hat_rel_hip_mid_xy[1]), bal.pelvis_omega)
  tr_ry = clamp(w_r_ctrl - w_l_ctrl + 0.75 * err_wl, -0.95, 0.95) * hip_x * w_tot
  (q_ent, z_susp) = (qbr_state['q_ent'], float(qbr_state.get('z_susp', 0.7985)))
  sp_sv = spine_servo or qbr_state.get('sp_sv') or Servo_PlumbedSpineAndNeck()
  qbr_state['sp_sv'] = sp_sv
  cmd = dict(sp_sv.compute(organism, bal, q, qd, ex, ctx['spine_rz_keys']))
  (kp_hr, kp_hy, kp_kr, kp_mtp, k_cap) = (57.0, 54.0, 57.0, 45.0, 15.1 * sw_sc)
  for (s, ank_s, hip_mx, ws_n, fn_m, wt_a, t_sag, dk_s, m_lv) in (('L', ank_L, +hip_x, w_l_ctrl, float(soles.left_n), wl2 / (wl2 + wr2), t_sag_L, +dk_alloc, 0.098), ('R', ank_R, -hip_x, w_r_ctrl, float(soles.right_n), wr2 / (wl2 + wr2), t_sag_R, -dk_alloc, 0.114)):
    (h_sym, k_sym, a_sym) = _solve_2link_level_diag_leg(0.011 + float(ank_s[1]), z_susp, l1, l2, prx_t)
    fg = cos_ramp((fn_m - 18.0 * sw_sc) / (65.0 * sw_sc))
    k_raw = float(q_ent.get(f'knee_{s}_rx', k_sym))
    kg = clamp((1.0 - s_g) * clamp(k_raw, 0.14, 0.42) + s_g * k_sym + dk_s, 0.155, 0.4)
    dk_h = kg - ((1.0 - s_g) * k_raw + s_g * k_sym)
    h_ref = (1.0 - s_g) * float(q_ent.get(f'hip_{s}_rx', h_sym)) + s_g * h_sym - 0.5 * dk_h
    a_ref = (1.0 - s_g) * float(q_ent.get(f'ankle_{s}_rx', a_sym)) + s_g * a_sym - 0.5 * dk_h
    hry_sym = clamp(-(float(ank_s[0]) - hip_mx) / l_leg, -0.055, 0.055)
    hry_ref = (1.0 - s_g) * float(q_ent.get(f'hip_{s}_ry', hry_sym)) + s_g * hry_sym
    ary_ref = (1.0 - s_g) * float(q_ent.get(f'ankle_{s}_ry', -hry_sym)) + s_g * -hry_sym
    rz_goal = closed_chain_stance_hip_rz_target(ctx, q, s, gain=0.65, max_corr_rad=0.2)
    rz_ref = (1.0 - s_g) * float(q_ent.get(f'hip_{s}_rz', 0.0)) + s_g * rz_goal
    (arz_ref, mtp_ref) = ((1.0 - 0.65 * s_g) * float(q_ent.get(f'ankle_{s}_rz', 0.0)), (1.0 - s_g) * float(q_ent.get(f'mtp_{s}_rx', 0.0)))
    tcop = min(m_lv * max(fn_m, 55.0 * sw_sc), t_sag)
    tx = fg * tcop + (1.0 - fg) * 44.0 * (a_ref - float(q[f'ankle_{s}_rx'])) - (6.0 + 18.0 * fg) * float(qd[f'ankle_{s}_rx'])
    ayc = min(15.2 * sw_sc, 0.028 * max(fn_m, 40.0 * sw_sc))
    ty = fg * clamp(wt_a * tau_ay, -ayc, ayc) + (1.0 - fg) * 34.0 * (ary_ref - float(q[f'ankle_{s}_ry'])) - (6.0 + 12.0 * ws_n) * float(qd[f'ankle_{s}_ry'])
    (kparz, yw) = (14.0 + 36.0 * ws_n, 0.25 + 0.75 * ws_n)
    k_err = kg - float(q[f'knee_{s}_rx'])
    k_bias = -9.0 * ws_n * sw_sc * cos_ramp((float(q[f'knee_{s}_rx']) - 0.15) / 0.045)
    tau_k = k_bias + (135.0 * ws_n + 40.0) * sw_sc * math.sin(clamp(k_err, -0.35, 0.35)) + kp_kr * k_err - (12.0 + 18.0 * fg) * float(qd[f'knee_{s}_rx'])
    is_rear_roll = s != front_side and wf >= 0.78
    m_ff_b = 1.35 * s_g * sw_sc if is_rear_roll else 0.0
    hl_s = float((getattr(soles, 'pads_n', None) or {}).get(f'heel_{s}', 0.0))
    dorsal_ent = float(q_ent.get(f'mtp_{s}_rx', 0.0)) < -0.04 and hl_s > 200.0 * sw_sc
    (mtp_tcop_sc, kp_mtp_eff, kd_mtp_eff) = ((s_g * s_g, 20.0 + 25.0 * s_g, 4.4) if dorsal_ent else (1.0, kp_mtp, 3.5))
    cmd.update({f'ankle_{s}_rx': tx, f'ankle_{s}_ry': ty, f'ankle_{s}_rz': kparz * (arz_ref - float(q[f'ankle_{s}_rz'])) - (3.5 + 3.0 * ws_n) * float(qd[f'ankle_{s}_rz']), f'mtp_{s}_rx': mtp_tcop_sc * 0.045 * max(0.0, (tcop + 0.005 * ws_n * w_tot) / 0.145) + m_ff_b + kp_mtp_eff * (mtp_ref - float(q[f'mtp_{s}_rx'])) - kd_mtp_eff * float(qd[f'mtp_{s}_rx']), f'knee_{s}_rx': tau_k, f'hip_{s}_rx': fg * (ws_n * (m_hat * 9.81 * -hy) + kp_hr * prx_e + 85.0 * sw_sc * qbr_state['int_prx'] + 26.0 * float(pw[0])) + (1.0 - fg) * kp_hr * (h_ref - float(q[f'hip_{s}_rx'])) + k_cap * (float(q[f'hip_{s}_rx']) - h_ref) - 6.5 * float(qd[f'hip_{s}_rx']), f'hip_{s}_ry': fg * (ws_n * (m_hat * 9.81 * hx) + (0.68 if ws_n >= 0.5 else 0.32) * tr_ry + kp_hr * pry_e + 90.0 * sw_sc * qbr_state['int_pry'] + 26.0 * float(pw[1])) + (1.0 - fg) * 46.0 * (hry_ref - float(q[f'hip_{s}_ry'])) + k_cap * float(q[f'hip_{s}_ry']) - 8.5 * float(qd[f'hip_{s}_ry']), f'hip_{s}_rz': yw * kp_hy * (rz_ref - float(q[f'hip_{s}_rz'])) + 14.0 * yw * float(pw[2]) - 6.0 * float(qd[f'hip_{s}_rz'])})
  prev_c = qbr_state.get('entry_cmd')
  if prev_c and t_el < 0.22:
    sb = cos_ramp(t_el / 0.22)
    for (k_l, v_l) in list(cmd.items()):
      if k_l in prev_c and (not k_l.startswith(('spine_', 'neck_', 'clav_', 'sh_', 'elbow_', 'forearm_', 'wrist_'))):
        cmd[k_l] = (1.0 - sb) * float(prev_c[k_l]) + sb * float(v_l)
  return cmd
