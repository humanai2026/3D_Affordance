# -*- coding: utf-8 -*-
# subconscious_squat_atoms.py v1.8.1 (SWM-7 REM-8 Step-2: Z-Axis Bilateral Barefoot Squat & Live 2-Leg Dipole)
import math
from subconscious_core import (
 BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD,
 ReadOnlySubconsciousBlock,
 Servo_PlumbedSpineAndNeck,
 build_track_4_frame_record,
 clamp,
 min_jerk_unit,
 step_spinal_spindle_bank,
 update_ego_velocities,
)
from subconscious_atoms import Atom_QuietBipedalReset

SUBCONSCIOUS_SQUAT_ATOMS_VERSION = '1.8.1'
_LEG_16 = (
 'hip_L_rx', 'hip_L_ry', 'hip_L_rz', 'knee_L_rx', 'ankle_L_rx', 'ankle_L_ry', 'ankle_L_rz', 'mtp_L_rx',
 'hip_R_rx', 'hip_R_ry', 'hip_R_rz', 'knee_R_rx', 'ankle_R_rx', 'ankle_R_ry', 'ankle_R_rz', 'mtp_R_rx',
)
_ARM_6 = ('sh_L_rx', 'sh_L_ry', 'elbow_L_flex', 'sh_R_rx', 'sh_R_ry', 'elbow_R_flex')
_ARM_18 = (
 'clav_L_rz', 'clav_L_ry', 'sh_L_rx', 'sh_L_ry', 'sh_L_rz', 'elbow_L_flex', 'forearm_L_twist', 'wrist_L_rx', 'wrist_L_ry',
 'clav_R_rz', 'clav_R_ry', 'sh_R_rx', 'sh_R_ry', 'sh_R_rz', 'elbow_R_flex', 'forearm_R_twist', 'wrist_R_rx', 'wrist_R_ry',
)
_SUB_REG_0NM = {'axial': 'subconscious', 'leg_L': 'subconscious', 'leg_R': 'subconscious', 'arms': 'passive_0nm'}
_SUB_REG_ARM = {'axial': 'subconscious', 'leg_L': 'subconscious', 'leg_R': 'subconscious', 'arms': 'subconscious'}

def summarize_squat_audit(ctx: dict) -> dict:
 a = ctx.get('squat_audit') or {}
 arm_on = bool(a.get('arm_counterbalance_active', False))
 ret_st = bool(a.get('return_to_stand', True))
 hold_ok = bool(a.get('bottom_hold_completed', False))
 fin_ok = bool(a.get('final_stand_done', False))
 dk_l = float(a.get('max_d_knee_L_rad', 0.0))
 dk_r = float(a.get('max_d_knee_R_rad', 0.0))
 min_dk = min(dk_l, dk_r)
 req_dk = max(0.28, 0.78 * float(a.get('delta_knee_target_rad', 0.64)))
 min_hl = min(float(a.get('min_heel_L_n', 0.0)), float(a.get('min_heel_R_n', 0.0)))
 min_bl = min(float(a.get('min_ball_L_n', 0.0)), float(a.get('min_ball_R_n', 0.0)))
 max_hd = float(a.get('max_hold_force_diff_n', 999.0))
 d_cy = float(a.get('max_abs_d_cy_m', 9.9))
 pk_ank = max(abs(float(a.get('min_ank_L_rx', 0.0))), abs(float(a.get('min_ank_R_rx', 0.0))))
 max_arm = float(a.get('max_arm_torque_nm', 999.0))
 end_arm = float(a.get('final_arm_torque_nm', 999.0))
 end_k = float(a.get('end_knee_return_err_rad', 9.9))
 f_diff = float(a.get('final_force_diff_n', 999.0))
 min_f = float(a.get('final_min_sole_n', 0.0))
 g = {
  'gate_squat_knee_flexion_gain_achieved': hold_ok and (min_dk >= req_dk),
  'gate_flat_heels_and_balls_planted': hold_ok and (65.0 <= min_hl < 900.0) and (55.0 <= min_bl < 900.0),
  'gate_com_kept_centered_le_28mm': hold_ok and (d_cy <= 0.028),
  'gate_bilateral_load_symmetry_le_55n': hold_ok and (max_hd <= 55.0),
  'gate_strain_and_slip_safe': float(a.get('peak_strain_04', 1.0)) < 0.95 and float(a.get('peak_slip_ratio', 1.0)) < 0.95,
 }
 if arm_on:
  min_sh = max(float(a.get('min_sh_L_rx', 0.0)), float(a.get('min_sh_R_rx', 0.0)))
  sh_req = min(-0.75, 0.88 * float(a.get('shoulder_fwd_target_rad', -1.33)))
  g['gate_arms_extended_forward_dipole'] = hold_ok and (min_sh <= sh_req) and (float(a.get('peak_live_shank_relief_rad', 0.0)) >= 0.018)
  g['gate_achilles_relief_within_corridor'] = hold_ok and (0.12 <= pk_ank <= 0.355)
 else:
  g['gate_pure_minimal_0nm_arms'] = max_arm <= 0.05
 if ret_st:
  g['gate_clean_upright_0nm_arm_finish'] = fin_ok and (end_arm <= 0.08) and (end_k <= 0.09) and (min_f >= 245.0) and (f_diff <= 25.0)
 else:
  g['gate_bottom_squat_handoff_exported'] = hold_ok and bool(a.get('handoff_exported', False))
 return {
  'qualia_id': 'FEEL_PLANTAR_FULL_SOLE_TRIPOD_FLUSH_001',
  'assist_mode_resolved': a.get('assist_mode_resolved', 'pure_minimal'),
  'arm_counterbalance_active': arm_on,
  'return_to_stand': ret_st,
  'peak_knee_gain_L_deg': round(math.degrees(dk_l), 2),
  'peak_knee_gain_R_deg': round(math.degrees(dk_r), 2),
  'com_invariant_alpha_ankle': round(float(a.get('alpha_ank', 0.4605)), 4),
  'peak_live_shank_relief_rad': round(float(a.get('peak_live_shank_relief_rad', 0.0)), 4),
  'max_forward_arm_flexion_L_R_deg': [round(math.degrees(-float(a.get('min_sh_L_rx', 0.0))), 2), round(math.degrees(-float(a.get('min_sh_R_rx', 0.0))), 2)],
  'max_abs_com_drift_mm': round(1000.0 * d_cy, 2),
  'peak_ankle_dorsiflexion_rad': round(pk_ank, 4),
  'min_heel_force_n': round(min_hl, 2),
  'min_ball_force_n': round(min_bl, 2),
  'bottom_hold_mean_heel_n': round(float(a.get('hold_heel_sum_n', 0.0)) / max(1, int(a.get('hold_samples', 0))), 2),
  'max_bottom_hold_force_diff_n': round(max_hd, 2),
  'max_arm_torque_nm': round(max_arm, 4),
  'final_arm_torque_nm': round(end_arm, 4),
  'end_knee_return_err_deg': round(math.degrees(end_k), 2),
  'final_force_diff_n': round(f_diff, 2),
  **g,
  'all_squat_gates_pass': all(g.values()),
 }

class Atom_BilateralBarefootSquat(ReadOnlySubconsciousBlock):
 (CLASS_ID, INHERITANCE_LAYER, MOTION_MATURITY, MORPHOLOGY_MATURITY) = ('Atom_BilateralBarefootSquat', 'Human', 'invariante_multi_move', 'kandidat_1_body')
 QUALIA_ID = 'FEEL_PLANTAR_FULL_SOLE_TRIPOD_FLUSH_001'
 SUPPORTED_ASSIST_MODES = ('auto_economy', 'arm_counterbalance', 'pure_minimal')
 DEFAULT_PARAMS = {
  'assist_mode': 'auto_economy',
  'include_p0_tare': 'auto',
  'return_to_stand': True,
  'delta_knee_target_rad': 0.64,
  'shoulder_fwd_target_rad': -1.33,
  'chair_hip_lean_rad': 0.066,
  'descent_duration_s': 3.2,
  'hold_duration_s': 1.6,
  'ascent_duration_s': 3.2,
  'kp_leg_sag': 56.0,
  'kp_hip_ry': 56.0,
  'kp_ankle_ry': 53.0,
  'kp_hip_rz': 36.0,
  'kp_ankle_rz': 28.0,
  'kp_mtp_rx': 18.0,
  'kp_shoulder_rx': 28.0,
  'kp_shoulder_ry': 16.0,
  'kp_elbow': 14.0,
 }
 DOF_SIGNATURE = ('legs_bilateral_16dof', 'spine_3syn', 'neck_3dof', 'arms_0nm_or_counterbalance_6dof')

 def _validate_params(self, merged: dict) -> None:
  if merged.get('assist_mode') not in self.SUPPORTED_ASSIST_MODES:
   raise ValueError(f"Unsupported assist_mode={merged.get('assist_mode')!r}")
  if merged.get('include_p0_tare') not in ('auto', True, False):
   raise ValueError(f"Unsupported include_p0_tare={merged.get('include_p0_tare')!r}")
  if not 0.18 <= float(merged['delta_knee_target_rad']) <= 0.88:
   raise ValueError('D2-NO-GO VIOLATION: delta_knee_target_rad outside [0.18, 0.88] rad flat-heel barefoot corridor!')
  if not -1.65 <= float(merged['shoulder_fwd_target_rad']) <= -0.65:
   raise ValueError('D2-NO-GO VIOLATION: shoulder_fwd_target_rad outside [-1.65, -0.65] rad!')
  if min(float(merged['descent_duration_s']), float(merged['ascent_duration_s'])) < 1.6:
   raise ValueError('D2-NO-GO VIOLATION: squat descent/ascent duration < 1.60 s violates vestibular comfort!')
  if float(merged['hold_duration_s']) < 0.35:
   raise ValueError('D2-NO-GO VIOLATION: hold_duration_s < 0.35 s!')
  mkp = max((float(merged[k]) for k in ('kp_leg_sag', 'kp_hip_ry', 'kp_ankle_ry', 'kp_hip_rz', 'kp_ankle_rz', 'kp_mtp_rx', 'kp_shoulder_rx', 'kp_shoulder_ry', 'kp_elbow')))
  if mkp > BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD:
   raise ValueError(f'D2-NO-GO VIOLATION: BilateralBarefootSquat Kp ({mkp:.1f}) > 58.0 Nm/rad!')

 def start(self, ctx: dict, q_now: dict=None, bal_now=None, organism=None) -> None:
  (ctx['squat_state'], ctx['squat_audit']) = ({'init': False}, {})

 @staticmethod
 def _leg_grav_3j(sq: dict, q_a: float, q_k: float, prx: float) -> tuple:
  (l_s, l_t, m_hh, m_t, m_s) = (sq['l_s'], sq['l_t'], sq['m_hat_half'], sq['m_t'], sq['m_s'])
  y_k = l_s * math.sin(q_a)
  y_sc = 0.553 * l_s * math.sin(q_a)
  th_t = q_k + q_a
  y_h = y_k + l_t * math.sin(th_t)
  y_tc = y_h - 0.361 * l_t * math.sin(th_t)
  dprx = prx - sq['prx0']
  y_hc = y_h - 0.008 * math.cos(dprx) - 0.26 * math.sin(dprx)
  tau_h = -(m_hh * 9.81) * (y_hc - y_h)
  m_ak = m_hh + m_t
  y_ak = (m_hh * y_hc + m_t * y_tc) / m_ak
  tau_k = -(m_ak * 9.81) * (y_ak - y_k)
  m_aa = m_ak + m_s
  y_aa = (m_ak * y_ak + m_s * y_sc) / m_aa
  return (tau_h, tau_k, -(m_aa * 9.81) * y_aa)

 @staticmethod
 def _knee_grav_dipole(sq: dict, q_a: float, q_mtp: float, q_k: float, dy_hat: float) -> float:
  qa_e = q_a + q_mtp
  y_k = sq['l_s'] * math.sin(qa_e)
  th_t = q_k + qa_e
  y_h = y_k + sq['l_t'] * math.sin(th_t)
  y_tc = y_h - 0.361 * sq['l_t'] * math.sin(th_t)
  m_ak = sq['m_hat_half'] + sq['m_t']
  y_ak = (sq['m_hat_half'] * (y_h + dy_hat) + sq['m_t'] * y_tc) / m_ak
  return -(m_ak * 9.81) * (y_ak - y_k)

 def _latch_p0(self, sq: dict, sa: dict, organism, bal, q: dict, fallback_cmd: dict) -> None:
  br = getattr(organism, '_bridge', None)
  act = dict(br.muscle_actual_nm) if (br is not None and hasattr(br, 'muscle_actual_nm') and getattr(br, '_muscle_initialized', False)) else dict(fallback_cmd)
  sq['q0'] = {k: float(q[k]) for k in _LEG_16}
  sq['tau0'] = {k: float(act.get(k, 0.0)) for k in _LEG_16}
  sq['q_arm0'] = {k: float(q[k]) for k in _ARM_6}
  sq['tau_arm0'] = {k: float(act.get(k, 0.0)) for k in _ARM_6}
  sq['init_tau'] = {**sq['tau0'], **sq['tau_arm0']}
  sq['cx0'] = float(bal.com_rel_midfoot_xy[0])
  sq['cy0'] = float(bal.com_rel_midfoot_xy[1])
  sq['dy_hat0'] = float(bal.hat_rel_hip_mid_xy[1])
  sq['prx0'] = float(bal.pelvis_pitch_rad)
  sq['grav0'] = {s: self._leg_grav_3j(sq, sq['q0'][f'ankle_{s}_rx'], sq['q0'][f'knee_{s}_rx'], sq['prx0']) for s in ('L', 'R')}
  sq['tk_grav0'] = {s: self._knee_grav_dipole(sq, sq['q0'][f'ankle_{s}_rx'], sq['q0'][f'mtp_{s}_rx'], sq['q0'][f'knee_{s}_rx'], sq['dy_hat0']) for s in ('L', 'R')}
  sq['sp'] = {}
  sa['alpha_ank'] = sq['alpha_ank']

 def _eval_squat_spindles(self, sq: dict, sa: dict, ctx: dict, bal, soles, q: dict, qd: dict, u_prog: float, dt: float) -> tuple:
  p = self._params
  vm = (ctx.get('vel_rel') or {}).get('mid', (0.0, 0.0))
  (vx_m, vy_m) = (float(vm[0]), float(vm[1]))
  (cx, cy, dy_hat, prx) = (float(bal.com_rel_midfoot_xy[0]), float(bal.com_rel_midfoot_xy[1]), float(bal.hat_rel_hip_mid_xy[1]), float(bal.pelvis_pitch_rad))
  d_cy = cy - sq['cy0']
  sa['max_abs_d_cy_m'] = max(float(sa['max_abs_d_cy_m']), abs(d_cy))
  dk_cmd = float(p['delta_knee_target_rad']) * u_prog
  (kps, khry, kary, khrz, karz, kmtp) = (float(p['kp_leg_sag']), float(p['kp_hip_ry']), float(p['kp_ankle_ry']), float(p['kp_hip_rz']), float(p['kp_ankle_rz']), float(p['kp_mtp_rx']))
  raw = {}
  relief = 0.0
  if not sq['arm_on']:
   err_x = (cx - sq['cx0']) + 0.22 * vx_m
   err_y = d_cy + 0.22 * vy_m
   t_lat = clamp(1.85 * err_x, -0.045, 0.045)
   t_sag = clamp(-3.4 * err_y, -0.055, 0.055)
   t_up = clamp(0.9 * (prx - sq['prx0']), -0.18, 0.18)
   for s in ('L', 'R'):
    (qk, qa) = (float(q[f'knee_{s}_rx']), float(q[f'ankle_{s}_rx']))
    (dk_n, da_n) = (max(-0.02, qk - sq['q0'][f'knee_{s}_rx']), qa - sq['q0'][f'ankle_{s}_rx'])
    (th_n, tk_n, ta_n) = self._leg_grav_3j(sq, qa, qk, prx)
    (th0, tk0, ta0) = sq['grav0'][s]
    raw[f'knee_{s}_rx'] = (sq['q0'][f'knee_{s}_rx'] + dk_cmd, kps, 6.5, sq['tau0'][f'knee_{s}_rx'] + clamp(tk_n - tk0, -45.0, 12.0))
    raw[f'ankle_{s}_rx'] = (sq['q0'][f'ankle_{s}_rx'] - sq['alpha_ank'] * dk_cmd + t_sag, kps, 8.5, sq['tau0'][f'ankle_{s}_rx'] + clamp(ta_n - ta0, -22.0, 22.0))
    raw[f'hip_{s}_rx'] = (sq['q0'][f'hip_{s}_rx'] - (dk_n + da_n) + t_up, kps, 7.0, sq['tau0'][f'hip_{s}_rx'] + clamp(th_n - th0, -28.0, 28.0))
    raw[f'hip_{s}_ry'] = (sq['q0'][f'hip_{s}_ry'] - t_lat, khry, 6.5, sq['tau0'][f'hip_{s}_ry'])
    raw[f'ankle_{s}_ry'] = (sq['q0'][f'ankle_{s}_ry'] + t_lat, kary, 5.5, sq['tau0'][f'ankle_{s}_ry'])
    raw[f'hip_{s}_rz'] = (sq['q0'][f'hip_{s}_rz'], khrz, 3.5, sq['tau0'][f'hip_{s}_rz'])
    raw[f'ankle_{s}_rz'] = (sq['q0'][f'ankle_{s}_rz'], karz, 2.5, sq['tau0'][f'ankle_{s}_rz'])
    raw[f'mtp_{s}_rx'] = (sq['q0'][f'mtp_{s}_rx'], kmtp, 1.5, sq['tau0'][f'mtp_{s}_rx'])
   rel_z = ['arms_L_R_0Nm', 'wrists_forearms']
  else:
   ds_l = math.sin(max(0.0, -float(q['sh_L_rx']))) - math.sin(max(0.0, -sq['q_arm0']['sh_L_rx']))
   ds_r = math.sin(max(0.0, -float(q['sh_R_rx']))) - math.sin(max(0.0, -sq['q_arm0']['sh_R_rx']))
   m_arm_fwd = sq['m_arm_1'] * sq['r_arm'] * (ds_l + ds_r)
   qa_m = 0.5 * (float(q['ankle_L_rx']) + float(q['ankle_R_rx']))
   qk_m = 0.5 * (float(q['knee_L_rx']) + float(q['knee_R_rx']))
   j_butt = 2.0 * (sq['c_ank_1'] * math.cos(qa_m) + sq['c_th_1'] * math.cos(qk_m + qa_m))
   relief = clamp(m_arm_fwd / max(10.0, j_butt), 0.0, 0.065)
   sa['peak_live_shank_relief_rad'] = max(float(sa['peak_live_shank_relief_rad']), relief)
   c_lean = float(p['chair_hip_lean_rad']) * u_prog
   dprx_e = prx - (sq['prx0'] + c_lean)
   err_x = (cx - sq['cx0']) + 0.22 * vx_m
   err_y = d_cy + 0.22 * vy_m
   f_lat = (float(soles.left_n) - float(soles.right_n)) / max(200.0, sq['w_tot'])
   t_lat = clamp(2.35 * err_x + 0.042 * f_lat, -0.055, 0.055)
   t_sag = clamp(-3.5 * err_y, -0.045, 0.045)
   t_hip = clamp(1.35 * dprx_e, -0.18, 0.18)
   dt_a = clamp(-sq['w_above_ank_1'] * d_cy, -6.0, 20.0)
   dt_h = clamp(-(sq['m_hat_half'] * 9.81) * (dy_hat - sq['dy_hat0']), -8.0, 14.0)
   for s in ('L', 'R'):
    (qk, qa, qm) = (float(q[f'knee_{s}_rx']), float(q[f'ankle_{s}_rx']), float(q[f'mtp_{s}_rx']))
    (dk_n, da_n) = (max(-0.02, qk - sq['q0'][f'knee_{s}_rx']), qa - sq['q0'][f'ankle_{s}_rx'])
    tk_n = self._knee_grav_dipole(sq, qa, qm, qk, dy_hat)
    raw[f'knee_{s}_rx'] = (sq['q0'][f'knee_{s}_rx'] + dk_cmd, kps, 6.5, sq['tau0'][f'knee_{s}_rx'] + clamp(tk_n - sq['tk_grav0'][s], -45.0, 12.0))
    raw[f'ankle_{s}_rx'] = (sq['q0'][f'ankle_{s}_rx'] - sq['alpha_ank'] * dk_cmd + relief + t_sag, kps, 8.5, sq['tau0'][f'ankle_{s}_rx'] + dt_a)
    raw[f'hip_{s}_rx'] = (sq['q0'][f'hip_{s}_rx'] - (dk_n + da_n) - c_lean + t_hip, kps, 5.5, sq['tau0'][f'hip_{s}_rx'] + dt_h)
    raw[f'hip_{s}_ry'] = (sq['q0'][f'hip_{s}_ry'] - t_lat, khry, 6.5, sq['tau0'][f'hip_{s}_ry'])
    raw[f'ankle_{s}_ry'] = (sq['q0'][f'ankle_{s}_ry'] + t_lat, kary, 5.8, sq['tau0'][f'ankle_{s}_ry'])
    raw[f'hip_{s}_rz'] = (sq['q0'][f'hip_{s}_rz'], khrz, 3.5, sq['tau0'][f'hip_{s}_rz'])
    raw[f'ankle_{s}_rz'] = (sq['q0'][f'ankle_{s}_rz'], karz, 2.5, sq['tau0'][f'ankle_{s}_rz'])
    raw[f'mtp_{s}_rx'] = (sq['q0'][f'mtp_{s}_rx'], kmtp, 1.5, sq['tau0'][f'mtp_{s}_rx'])
   g_arm = clamp(0.22 + 0.78 * u_prog, 0.22, 1.0)
   sh_gmax = sq['m_arm_1'] * 9.81 * sq['r_arm']
   sh_tgt = float(p['shoulder_fwd_target_rad'])
   for s in ('L', 'R'):
    q_s0 = sq['q_arm0'][f'sh_{s}_rx']
    q_sn = float(q[f'sh_{s}_rx'])
    dt_sh = -sh_gmax * (math.sin(max(0.0, -q_sn)) - math.sin(max(0.0, -q_s0)))
    ry_g = -0.1 if s == 'L' else 0.1
    raw[f'sh_{s}_rx'] = (q_s0 + (sh_tgt - q_s0) * u_prog, float(p['kp_shoulder_rx']) * g_arm, 3.5 * g_arm, (sq['tau_arm0'][f'sh_{s}_rx'] + dt_sh) * g_arm)
    raw[f'sh_{s}_ry'] = (sq['q_arm0'][f'sh_{s}_ry'] + (ry_g - sq['q_arm0'][f'sh_{s}_ry']) * u_prog, float(p['kp_shoulder_ry']) * g_arm, 2.0 * g_arm, 0.0)
    raw[f'elbow_{s}_flex'] = (sq['q_arm0'][f'elbow_{s}_flex'] + (0.18 - sq['q_arm0'][f'elbow_{s}_flex']) * u_prog, float(p['kp_elbow']) * g_arm, 1.6 * g_arm, 0.0)
   rel_z = ['wrists_forearms']
  sp_cmd = step_spinal_spindle_bank(sq['sp'], raw, q, qd, init_tau=sq['init_tau'], gamma=0.75, dt=dt)
  err_x_sp = cx - sq['cx0']
  return (sp_cmd, rel_z, err_x_sp, relief, d_cy)

 def step(self, organism, timeline, ctx: dict, spine_servo: Servo_PlumbedSpineAndNeck, pillar_servo=None, arm_servo=None):
  if 'squat_state' not in ctx:
   self.start(ctx, organism=organism)
  p = self._params
  (bal, soles, prop) = (organism.get_balance_loss(), organism.get_sole_sense(), organism.get_proprioception())
  (q, qd, dt) = (prop.qpos, prop.qvel, float(ctx['dt']))
  if not ctx['squat_state'].get('init'):
   bs = ctx.get('body_schema') or (organism.get_body_kinematic_schema() if hasattr(organism, 'get_body_kinematic_schema') else {})
   m_tot = float(bs.get('total_mass_kg', 60.0))
   w_tot = float(bs.get('w_tot', m_tot * 9.81))
   l_t = float(bs.get('thigh_length_m', 0.41))
   l_s = float(bs.get('shank_length_m', 0.398))
   m_hh = 0.5 * float(bs.get('hat_mass_kg', 34.98))
   m_leg = float(bs.get('leg_mass_kg', 12.51))
   m_t = float(bs.get('thigh_mass_kg', 0.7074 * m_leg))
   m_s = float(bs.get('shank_mass_kg', 0.2302 * m_leg))
   m_arm_1 = float(bs.get('arm_mass_kg', 0.045 * m_tot))
   r_arm = float(bs.get('arm_com_lever_m', 0.402 * float(bs.get('arm_length_m', 0.692))))
   c_ank_1 = m_s * (0.553 * l_s) + (m_t + m_hh) * l_s
   c_th_1 = m_t * (0.639 * l_t) + m_hh * l_t
   alpha_ank = c_th_1 / max(1.0, c_ank_1 + c_th_1)
   am = str(p['assist_mode'])
   if am == 'pure_minimal':
    arm_on = False
   elif am == 'arm_counterbalance':
    arm_on = True
   else:
    arm_on = (organism.select_economy_assist_mode(hands_occupied=bool(ctx.get('hands_occupied', False)), arm_assist_permitted=True) != 'pure_minimal') if hasattr(organism, 'select_economy_assist_mode') else (not bool(ctx.get('hands_occupied', False)))
   res_mode = 'arm_counterbalance' if arm_on else 'pure_minimal'
   ip0 = p['include_p0_tare']
   cal_ok = bool(ctx.get('p0_actively_calibrated', False))
   do_p0 = (ip0 is True) or (ip0 == 'auto' and (not cal_ok))
   a_p0 = Atom_QuietBipedalReset(phase_label='P0_quiet_parallel_tare', min_dwell_s=0.95, capture_p0_baseline=not cal_ok, re_tare_from_current=cal_ok, is_final_stand=False, max_force_diff_n=22.0)
   a_p4 = Atom_QuietBipedalReset(phase_label='P4_final_quiet_stand', min_dwell_s=0.95, capture_p0_baseline=False, re_tare_from_current=True, is_final_stand=True, max_force_diff_n=22.0)
   sq = {
    'init': True, 'arm_on': arm_on, 'res_mode': res_mode, 'w_tot': w_tot, 'l_t': l_t, 'l_s': l_s,
    'm_hat_half': m_hh, 'm_t': m_t, 'm_s': m_s, 'm_arm_1': m_arm_1, 'r_arm': r_arm,
    'c_ank_1': c_ank_1, 'c_th_1': c_th_1, 'alpha_ank': alpha_ank, 'w_above_ank_1': (m_hh + m_t + m_s) * 9.81,
    'a_p0': a_p0, 'a_p4': a_p4, 'stage': 'P0' if do_p0 else 'P1', 't_stage': 0.0, 'p0_cmd': {}, 'sp': {},
    'q0': {}, 'tau0': {}, 'q_arm0': {}, 'tau_arm0': {}, 'init_tau': {}, 'grav0': {}, 'tk_grav0': {},
    'cx0': 0.0, 'cy0': -0.04, 'dy_hat0': -0.008, 'prx0': 0.0,
   }
   sa = {
    'assist_mode_resolved': res_mode, 'arm_counterbalance_active': arm_on, 'return_to_stand': bool(p['return_to_stand']),
    'delta_knee_target_rad': float(p['delta_knee_target_rad']), 'shoulder_fwd_target_rad': float(p['shoulder_fwd_target_rad']),
    'alpha_ank': alpha_ank, 'max_d_knee_L_rad': 0.0, 'max_d_knee_R_rad': 0.0,
    'min_sh_L_rx': 0.0, 'min_sh_R_rx': 0.0, 'min_ank_L_rx': 0.0, 'min_ank_R_rx': 0.0,
    'peak_live_shank_relief_rad': 0.0, 'max_abs_d_cy_m': 0.0,
    'min_heel_L_n': 999.0, 'min_heel_R_n': 999.0, 'min_ball_L_n': 999.0, 'min_ball_R_n': 999.0,
    'hold_heel_sum_n': 0.0, 'hold_samples': 0, 'max_hold_force_diff_n': 0.0,
    'max_arm_torque_nm': 0.0, 'final_arm_torque_nm': 0.0, 'end_knee_return_err_rad': 0.0,
    'final_force_diff_n': 999.0, 'final_min_sole_n': 0.0, 'peak_strain_04': 0.0, 'peak_slip_ratio': 0.0,
    'bottom_hold_completed': False, 'final_stand_done': False, 'handoff_exported': False,
   }
   ctx['squat_state'], ctx['squat_audit'] = sq, sa
   if do_p0:
    a_p0.start(ctx, q, bal, organism=organism)
   else:
    self._latch_p0(sq, sa, organism, bal, q, ctx.get('prev_bipedal_cmd') or {})
  (sq, sa) = (ctx['squat_state'], ctx['squat_audit'])
  pads = soles.pads_n or {}
  (hl_l, hl_r, bl_l, bl_r) = (float(pads.get('heel_L', 0.0)), float(pads.get('heel_R', 0.0)), float(pads.get('ball_L', 0.0)), float(pads.get('ball_R', 0.0)))
  (ln, rn, hw) = (float(soles.left_n), float(soles.right_n), 0.5 * sq['w_tot'])
  sa['peak_strain_04'] = max(float(sa['peak_strain_04']), float(prop.peak_strain))
  sa['peak_slip_ratio'] = max(float(sa['peak_slip_ratio']), float(soles.peak_slip_ratio))
  sa['min_sh_L_rx'] = min(float(sa['min_sh_L_rx']), float(q.get('sh_L_rx', 0.0)))
  sa['min_sh_R_rx'] = min(float(sa['min_sh_R_rx']), float(q.get('sh_R_rx', 0.0)))
  (stg, done, relief_now, d_cy_now) = (sq['stage'], False, 0.0, 0.0)
  if stg == 'P0':
   (cmd, exp_s, rel_z, ph_lbl, s_done) = sq['a_p0'].step(organism, timeline, ctx, spine_servo, pillar_servo)
   sq['p0_cmd'] = dict(cmd)
   if s_done:
    self._latch_p0(sq, sa, organism, bal, q, sq['p0_cmd'])
    (sq['stage'], sq['t_stage']) = ('P1', 0.0)
  elif stg in ('P1', 'P2', 'P3'):
   update_ego_velocities(ctx, bal, q, soles)
   sq['t_stage'] += dt
   el = sq['t_stage']
   sa['min_heel_L_n'] = min(float(sa['min_heel_L_n']), hl_l)
   sa['min_heel_R_n'] = min(float(sa['min_heel_R_n']), hl_r)
   sa['min_ball_L_n'] = min(float(sa['min_ball_L_n']), bl_l)
   sa['min_ball_R_n'] = min(float(sa['min_ball_R_n']), bl_r)
   sa['min_ank_L_rx'] = min(float(sa['min_ank_L_rx']), float(q['ankle_L_rx']))
   sa['min_ank_R_rx'] = min(float(sa['min_ank_R_rx']), float(q['ankle_R_rx']))
   (dk_l, dk_r) = (float(q['knee_L_rx']) - sq['q0']['knee_L_rx'], float(q['knee_R_rx']) - sq['q0']['knee_R_rx'])
   sa['max_d_knee_L_rad'] = max(float(sa['max_d_knee_L_rad']), dk_l)
   sa['max_d_knee_R_rad'] = max(float(sa['max_d_knee_R_rad']), dk_r)
   if stg == 'P1':
    ph_lbl = 'P1_synchronous_arm_reach_butt_back_descent' if sq['arm_on'] else 'P1_flat_heel_squat_descent'
    T_d = float(p['descent_duration_s'])
    u_p = min_jerk_unit(clamp(el / T_d, 0.0, 1.0))
    (sp_c, rel_z, ex_s, relief_now, d_cy_now) = self._eval_squat_spindles(sq, sa, ctx, bal, soles, q, qd, u_p, dt)
    req_k = 0.82 * float(p['delta_knee_target_rad'])
    arms_ok = (not sq['arm_on']) or (max(float(q['sh_L_rx']), float(q['sh_R_rx'])) <= min(-0.72, 0.9 * float(p['shoulder_fwd_target_rad'])))
    if (el >= T_d and 0.5 * (dk_l + dk_r) >= req_k and arms_ok) or el >= T_d + 1.0:
     (sq['stage'], sq['t_stage']) = ('P2', 0.0)
   elif stg == 'P2':
    ph_lbl = 'P2_counterbalanced_bottom_hold' if sq['arm_on'] else 'P2_bottom_comfort_hold'
    T_h = float(p['hold_duration_s'])
    (sp_c, rel_z, ex_s, relief_now, d_cy_now) = self._eval_squat_spindles(sq, sa, ctx, bal, soles, q, qd, 1.0, dt)
    sa['max_hold_force_diff_n'] = max(float(sa['max_hold_force_diff_n']), abs(ln - rn))
    sa['hold_heel_sum_n'] = float(sa['hold_heel_sum_n']) + 0.5 * (hl_l + hl_r)
    sa['hold_samples'] = int(sa['hold_samples']) + 1
    qd_pk = max(abs(float(qd['knee_L_rx'])), abs(float(qd['knee_R_rx'])))
    if (el >= T_h and qd_pk <= 0.14) or el >= T_h + 0.7:
     sa['bottom_hold_completed'] = True
     if not bool(p['return_to_stand']):
      sa['handoff_exported'] = True
      done = True
     else:
      (sq['stage'], sq['t_stage']) = ('P3', 0.0)
   else:
    ph_lbl = 'P3_synchronous_ascent_and_arm_stow' if sq['arm_on'] else 'P3_antigravity_squat_ascent'
    T_a = float(p['ascent_duration_s'])
    u_up = min_jerk_unit(clamp(el / T_a, 0.0, 1.0))
    (sp_c, rel_z, ex_s, relief_now, d_cy_now) = self._eval_squat_spindles(sq, sa, ctx, bal, soles, q, qd, 1.0 - u_up, dt)
    rem_k = max(abs(dk_l), abs(dk_r))
    rem_sh = max(abs(float(q['sh_L_rx']) - sq['q_arm0']['sh_L_rx']), abs(float(q['sh_R_rx']) - sq['q_arm0']['sh_R_rx'])) if sq['arm_on'] else 0.0
    if (el >= T_a and rem_k <= 0.09 and rem_sh <= 0.16 and min(ln, rn) >= 240.0) or el >= T_a + 1.1:
     sq['a_p4'].start(ctx, q, bal, organism=organism)
     (sq['stage'], sq['t_stage']) = ('P4', 0.0)
   ax_c = spine_servo.compute(organism, bal, q, qd, ex_s, ctx['spine_rz_keys']) if spine_servo is not None else {}
   cmd = {**ax_c, **sp_c}
   exp_s = (hw, hw)
   if done and (not bool(p['return_to_stand'])):
    ctx['handoff'] = {
     'handoff_type': 'bilateral_squat_bottom_hold_node',
     'assist_mode_resolved': sq['res_mode'],
     'heel_L_n': round(hl_l, 2), 'heel_R_n': round(hl_r, 2),
     'ball_L_n': round(bl_l, 2), 'ball_R_n': round(bl_r, 2),
     'com_rel_midfoot_xy': [round(float(bal.com_rel_midfoot_xy[0]), 4), round(float(bal.com_rel_midfoot_xy[1]), 4)],
     'spindle_q_des': {k: round(v['q_des'], 5) for (k, v) in sq['sp'].items()},
     'last_cmd_nm': {k: round(float(v), 3) for (k, v) in cmd.items()},
    }
  else:
   (cmd, exp_s, rel_z, ph_lbl, s_done) = sq['a_p4'].step(organism, timeline, ctx, spine_servo, pillar_servo)
   if s_done:
    sa['final_stand_done'] = True
    done = True
  br_m = getattr(organism, '_bridge', None)
  m_map = br_m.muscle_actual_nm if (br_m is not None and hasattr(br_m, 'muscle_actual_nm') and getattr(br_m, '_muscle_initialized', False)) else cmd
  arm_cmd_pk = max((abs(float(cmd.get(k, 0.0))) for k in _ARM_18), default=0.0)
  arm_mus_pk = max((abs(float(m_map.get(k, 0.0))) for k in _ARM_18), default=0.0)
  sa['max_arm_torque_nm'] = max(float(sa['max_arm_torque_nm']), arm_cmd_pk, arm_mus_pk if stg in ('P1', 'P2', 'P3') else 0.0)
  if done:
   sa['final_arm_torque_nm'] = max(arm_cmd_pk, arm_mus_pk)
   if sq['q0']:
    sa['end_knee_return_err_rad'] = max(abs(float(q['knee_L_rx']) - sq['q0']['knee_L_rx']), abs(float(q['knee_R_rx']) - sq['q0']['knee_R_rx']))
  sa['final_force_diff_n'] = abs(ln - rn)
  sa['final_min_sole_n'] = min(ln, rn)
  blks = ['Servo_PlumbedSpineAndNeck', f"Atom_BilateralBarefootSquat({sq['res_mode']})"] + (['Atom_QuietBipedalReset'] if stg in ('P0', 'P4') else [])
  reg = _SUB_REG_ARM if (sq['arm_on'] and stg in ('P1', 'P2', 'P3')) else _SUB_REG_0NM
  ctx['last_track_4'] = build_track_4_frame_record(ph_lbl, blks, reg, cmd, cmd, prop, soles, {'stage': sq['stage'], 'relief_rad': round(relief_now, 4), 'd_cy_mm': round(1000.0 * d_cy_now, 2)})
  return (cmd, exp_s, rel_z, ph_lbl, done)
