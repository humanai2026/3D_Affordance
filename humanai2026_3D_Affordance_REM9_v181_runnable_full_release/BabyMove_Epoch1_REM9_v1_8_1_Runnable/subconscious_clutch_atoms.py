# -*- coding: utf-8 -*-
# subconscious_clutch_atoms.py v1.8.1 (SWM-7 REM-9 Step-2: 2D Forefoot-Ball Plantar Clutch Squat & Qualia #7)
import math
from subconscious_core import (
 BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD,
 ReadOnlySubconsciousBlock,
 Servo_PlumbedSpineAndNeck,
 build_track_4_frame_record,
 clamp,
 min_jerk_unit,
 min_jerk_unit_vel,
 step_spinal_spindle_bank,
 update_ego_velocities,
)
from subconscious_atoms import Atom_QuietBipedalReset
from subconscious_squat_atoms import Atom_BilateralBarefootSquat, _ARM_18, _SUB_REG_0NM, _SUB_REG_ARM, summarize_squat_audit

SUBCONSCIOUS_CLUTCH_ATOMS_VERSION = '1.8.1'
_CLUTCH_LEG_KD = {
 'hip_L_rx': 6.8, 'hip_R_rx': 6.8, 'hip_L_ry': 5.8, 'hip_R_ry': 5.8,
 'hip_L_rz': 3.8, 'hip_R_rz': 3.8, 'knee_L_rx': 8.6, 'knee_R_rx': 8.6,
 'ankle_L_rx': 10.6, 'ankle_R_rx': 10.6, 'ankle_L_ry': 5.5, 'ankle_R_ry': 5.5,
 'ankle_L_rz': 3.0, 'ankle_R_rz': 3.0, 'mtp_L_rx': 1.2, 'mtp_R_rx': 1.2,
}
_CLUTCH_ARM_KD = {'sh_L_rx': 3.0, 'sh_R_rx': 3.0, 'sh_L_ry': 1.8, 'sh_R_ry': 1.8, 'elbow_L_flex': 1.5, 'elbow_R_flex': 1.5}


def summarize_plantar_clutch_squat_audit(ctx: dict) -> dict:
 a = ctx.get('plantar_clutch_audit') or {}
 n3 = max(1, int(a.get('p3_samples', 0)))
 has_p3 = int(a.get('p3_samples', 0)) > 0
 p3_hm = float(a.get('p3_heel_mean_sum', 0.0)) / n3 if has_p3 else 0.0
 p3_bs = float(a.get('p3_ball_share_sum', 0.0)) / n3 if has_p3 else 0.0
 p3_ts = float(a.get('p3_toe_share_sum', 0.0)) / n3 if has_p3 else 1.0
 min_dy = float(a.get('min_dy_glide_m', 0.0))
 min_hm = float(a.get('min_heel_mean_n', 0.0))
 min_sh = float(a.get('min_single_heel_n', 0.0))
 max_clr = float(a.get('max_clr_m', 9.9))
 lb_s = float(a.get('liftoff_breach_s', 9.9))
 p3_dw = float(a.get('p3_bite_dwell_s', 0.0))
 req_dw = float(a.get('bite_hold_duration_s', 1.05))
 max_cx = float(a.get('max_abs_cx_m', 9.9))
 max_ary = float(a.get('max_abs_ankle_ry_rad', 9.9))
 max_mtp = float(a.get('max_mtp_rx_rad', 9.9))
 ret_st = bool(a.get('return_to_stand', True))
 end_k = float(a.get('end_knee_return_err_rad', 9.9))
 end_arm = float(a.get('final_arm_torque_nm', 999.0))
 f_diff = float(a.get('final_force_diff_n', 999.0))
 g = {
  'gate_p0_squat_handoff_clean': bool(a.get('handoff_ok', False)),
  'gate_p1_pre_glide_2d_stillness_250ms': bool(a.get('stillness_ok', False)),
  'gate_anterior_glide_in_corridor': -0.078 <= min_dy <= -0.036,
  'gate_bilateral_heel_kiss_8_to_38n': has_p3 and p3_dw >= max(0.30, req_dw - 0.25) and (8.0 <= p3_hm <= 38.0) and (2.5 <= min_hm < 900.0),
  'gate_zero_heel_liftoff_0mm': max_clr <= 0.0025 and lb_s <= 0.05,
  'gate_forefoot_ball_share_ge_82pct': has_p3 and p3_bs >= 0.82,
  'gate_passive_toes_unclawed': has_p3 and p3_ts <= 0.16 and max_mtp <= 0.14,
  'gate_bite_point_dwell_confirmed': max(0.32, req_dw - 0.25) <= p3_dw <= req_dw + 0.45,
  'gate_frontal_com_centered_le_25mm': max_cx <= 0.025,
  'gate_frontal_ankle_ry_safe_le_018rad': max_ary <= 0.18,
  'gate_strain_and_slip_safe': float(a.get('peak_strain_04', 1.0)) < 0.95 and float(a.get('peak_slip_ratio', 1.0)) < 0.95,
 }
 if ret_st:
  g['gate_p4_heels_regrounded_ge_140n'] = bool(a.get('heels_regrounded_ok', False))
  g['gate_p6_final_upright_quiet_stand'] = bool(a.get('final_stand_done', False)) and end_k <= 0.09 and end_arm <= 0.08 and f_diff <= 26.0
 else:
  g['gate_plantar_clutch_handoff_exported'] = bool(a.get('handoff_exported', False))
 q_exp = bool(g['gate_bilateral_heel_kiss_8_to_38n'] and g['gate_zero_heel_liftoff_0mm'] and g['gate_forefoot_ball_share_ge_82pct'] and g['gate_frontal_com_centered_le_25mm'])
 return {
  'qualia_id': 'FEEL_PLANTAR_CLUTCH_BITE_POINT_001',
  'qualia_experienced': q_exp,
  'ego_tag_observed': bool(a.get('clutch_ego_tag_seen', False)),
  'assist_mode_resolved': a.get('assist_mode_resolved', 'arm_counterbalance'),
  'return_to_stand': ret_st,
  'min_dy_glide_cm': round(100.0 * min_dy, 2),
  'p3_bite_dwell_s': round(p3_dw, 4),
  'total_bite_dwell_s': round(float(a.get('total_bite_dwell_s', 0.0)), 4),
  'p3_mean_heel_n': round(p3_hm, 3),
  'min_bilateral_heel_mean_n': round(min_hm, 2),
  'min_single_heel_kiss_n': round(min_sh, 2),
  'p3_mean_forefoot_ball_share': round(p3_bs, 4),
  'metatarsal_ball_share_of_forefoot': round(float(a.get('met_ball_share_at_bite', 0.0)), 4),
  'p3_mean_passive_toe_share': round(p3_ts, 4),
  'max_abs_cx_mm': round(1000.0 * max_cx, 2),
  'max_abs_ankle_ry_rad': round(max_ary, 4),
  'max_foot_clearance_m': round(max_clr, 5),
  'final_arm_torque_nm': round(end_arm, 4),
  'end_knee_return_err_deg': round(math.degrees(end_k), 2),
  'final_force_diff_n': round(f_diff, 2),
  **g,
  'all_plantar_clutch_gates_pass': all(g.values()),
 }


class Atom_BilateralPlantarClutchSquat(ReadOnlySubconsciousBlock):
 (CLASS_ID, INHERITANCE_LAYER, MOTION_MATURITY, MORPHOLOGY_MATURITY) = ('Atom_BilateralPlantarClutchSquat', 'Human', 'invariante_multi_move', 'kandidat_1_body')
 QUALIA_ID = 'FEEL_PLANTAR_CLUTCH_BITE_POINT_001'
 QUALIA_IDS = ('FEEL_PLANTAR_FULL_SOLE_TRIPOD_FLUSH_001', 'FEEL_PLANTAR_CLUTCH_BITE_POINT_001')
 SUPPORTED_ASSIST_MODES = ('auto_economy', 'arm_counterbalance')
 DEFAULT_PARAMS = {
  'assist_mode': 'auto_economy',
  'include_p0_tare': 'auto',
  'include_squat_entry': 'auto',
  'return_to_stand': True,
  'delta_knee_target_rad': 0.64,
  'shoulder_fwd_target_rad': -1.33,
  'chair_hip_lean_rad': 0.066,
  'nominal_anterior_glide_m': 0.0485,
  'target_heel_kiss_n': 20.0,
  'glide_duration_s': 4.4,
  'bite_hold_duration_s': 1.05,
  'reground_duration_s': 2.2,
  'ascent_duration_s': 3.6,
  'kp_leg_sag': 57.0,
  'kp_hip_ry': 56.0,
  'kp_ankle_ry': 53.0,
  'kp_hip_rz': 36.0,
  'kp_ankle_rz': 28.0,
  'kp_mtp_rx': 14.0,
  'kp_shoulder_rx': 28.0,
  'kp_shoulder_ry': 16.0,
  'kp_elbow': 14.0,
 }
 DOF_SIGNATURE = ('legs_bilateral_16dof', 'spine_3syn', 'neck_3dof', 'arms_counterbalance_6dof')

 def _validate_params(self, merged: dict) -> None:
  if merged.get('assist_mode') not in self.SUPPORTED_ASSIST_MODES:
   raise ValueError(f"D2-NO-GO VIOLATION: Unsupported assist_mode={merged.get('assist_mode')!r} (0-Nm pure_minimal plantar clutch is UNCONSOLIDATED_FRONTIER)!")
  if merged.get('include_p0_tare') not in ('auto', True, False) or merged.get('include_squat_entry') not in ('auto', True, False):
   raise ValueError('Unsupported include_p0_tare or include_squat_entry flag!')
  if not 0.18 <= float(merged['delta_knee_target_rad']) <= 0.88:
   raise ValueError('D2-NO-GO VIOLATION: delta_knee_target_rad outside [0.18, 0.88] rad!')
  if not 0.025 <= float(merged['nominal_anterior_glide_m']) <= 0.064:
   raise ValueError('D2-NO-GO VIOLATION: nominal_anterior_glide_m outside [0.025, 0.064] m ball-fulcrum corridor!')
  if not 8.0 <= float(merged['target_heel_kiss_n']) <= 36.0:
   raise ValueError('D2-NO-GO VIOLATION: target_heel_kiss_n outside [8.0, 36.0] N plantar clutch bite window!')
  if float(merged['glide_duration_s']) < 2.2 or float(merged['ascent_duration_s']) < 1.8 or float(merged['bite_hold_duration_s']) < 0.35:
   raise ValueError('D2-NO-GO VIOLATION: plantar clutch duration below overdamped/vestibular safety floor!')
  mkp = max((float(merged[k]) for k in ('kp_leg_sag', 'kp_hip_ry', 'kp_ankle_ry', 'kp_hip_rz', 'kp_ankle_rz', 'kp_mtp_rx', 'kp_shoulder_rx', 'kp_shoulder_ry', 'kp_elbow')))
  if mkp > BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD:
   raise ValueError(f'D2-NO-GO VIOLATION: BilateralPlantarClutchSquat Kp ({mkp:.1f}) > 58.0 Nm/rad!')

 def start(self, ctx: dict, q_now: dict=None, bal_now=None, organism=None) -> None:
  if isinstance(ctx, dict) and bool(ctx.get('hands_occupied', False)):
   raise ValueError('D2-NO-GO VIOLATION: Atom_BilateralPlantarClutchSquat requires free upper-limb counterbalance dipole (hands_occupied=False)!')
  (ctx['plantar_clutch_state'], ctx['plantar_clutch_audit']) = ({'init': False}, {})

 def _kp_kd_maps(self) -> tuple:
  p = self._params
  kps = float(p['kp_leg_sag'])
  leg = {
   'hip_L_rx': (kps, _CLUTCH_LEG_KD['hip_L_rx']), 'hip_R_rx': (kps, _CLUTCH_LEG_KD['hip_R_rx']),
   'hip_L_ry': (float(p['kp_hip_ry']), _CLUTCH_LEG_KD['hip_L_ry']), 'hip_R_ry': (float(p['kp_hip_ry']), _CLUTCH_LEG_KD['hip_R_ry']),
   'hip_L_rz': (float(p['kp_hip_rz']), _CLUTCH_LEG_KD['hip_L_rz']), 'hip_R_rz': (float(p['kp_hip_rz']), _CLUTCH_LEG_KD['hip_R_rz']),
   'knee_L_rx': (kps, _CLUTCH_LEG_KD['knee_L_rx']), 'knee_R_rx': (kps, _CLUTCH_LEG_KD['knee_R_rx']),
   'ankle_L_rx': (kps, _CLUTCH_LEG_KD['ankle_L_rx']), 'ankle_R_rx': (kps, _CLUTCH_LEG_KD['ankle_R_rx']),
   'ankle_L_ry': (float(p['kp_ankle_ry']), _CLUTCH_LEG_KD['ankle_L_ry']), 'ankle_R_ry': (float(p['kp_ankle_ry']), _CLUTCH_LEG_KD['ankle_R_ry']),
   'ankle_L_rz': (float(p['kp_ankle_rz']), _CLUTCH_LEG_KD['ankle_L_rz']), 'ankle_R_rz': (float(p['kp_ankle_rz']), _CLUTCH_LEG_KD['ankle_R_rz']),
   'mtp_L_rx': (float(p['kp_mtp_rx']), _CLUTCH_LEG_KD['mtp_L_rx']), 'mtp_R_rx': (float(p['kp_mtp_rx']), _CLUTCH_LEG_KD['mtp_R_rx']),
  }
  arm = {
   'sh_L_rx': (float(p['kp_shoulder_rx']), _CLUTCH_ARM_KD['sh_L_rx']), 'sh_R_rx': (float(p['kp_shoulder_rx']), _CLUTCH_ARM_KD['sh_R_rx']),
   'sh_L_ry': (float(p['kp_shoulder_ry']), _CLUTCH_ARM_KD['sh_L_ry']), 'sh_R_ry': (float(p['kp_shoulder_ry']), _CLUTCH_ARM_KD['sh_R_ry']),
   'elbow_L_flex': (float(p['kp_elbow']), _CLUTCH_ARM_KD['elbow_L_flex']), 'elbow_R_flex': (float(p['kp_elbow']), _CLUTCH_ARM_KD['elbow_R_flex']),
  }
  return (leg, arm)

 @staticmethod
 def _live_sagittal_jacobian(bs: dict, q: dict, prx: float) -> tuple:
  m_tot = max(40.0, float(bs.get('total_mass_kg', 60.0)))
  m_sh = 2.0 * float(bs.get('shank_mass_kg', 2.88))
  m_th = 2.0 * float(bs.get('thigh_mass_kg', 8.85))
  m_ha = float(bs.get('hat_mass_kg', 34.98)) + 2.0 * float(bs.get('arm_mass_kg', 2.7))
  l_sh = float(bs.get('shank_length_m', 0.398))
  l_th = float(bs.get('thigh_length_m', 0.41))
  qa = 0.5 * (float(q.get('ankle_L_rx', -0.33)) + float(q.get('ankle_R_rx', -0.33)))
  qk = 0.5 * (float(q.get('knee_L_rx', 0.65)) + float(q.get('knee_R_rx', 0.65)))
  j_hip = (m_ha * 0.32 * math.cos(prx)) / m_tot
  j_knee = j_hip + ((0.5 * m_th + m_ha) * l_th * math.cos(-qa - qk)) / m_tot
  j_ank = j_knee + ((0.5 * m_sh + m_th + m_ha) * l_sh * math.cos(-qa)) / m_tot
  return (clamp(j_ank, 0.55, 1.05), clamp(j_knee, 0.3, 0.78), clamp(j_hip, 0.12, 0.36))

 @staticmethod
 def _frontal_truss(bal, soles, vx_mid: float, x_ref: float=0.0, g_sc: float=1.0) -> tuple:
  cx = float(bal.com_rel_midfoot_xy[0])
  pry = float(bal.pelvis_roll_rad)
  omy = float(bal.pelvis_omega[1])
  (fn_l, fn_r, fn_t) = (float(soles.left_n), float(soles.right_n), max(200.0, float(soles.total_n)))
  ex = cx - x_ref
  dq_hry = g_sc * clamp(-(3.2 * ex + 0.95 * vx_mid), -0.14, 0.14)
  (wl, wr) = (clamp(fn_l / 294.3, 0.25, 1.35), clamp(fn_r / 294.3, 0.25, 1.35))
  dq_al = g_sc * clamp(wl * (1.6 * ex + 0.48 * vx_mid), -0.065, 0.065)
  dq_ar = g_sc * clamp(wr * (1.6 * ex + 0.48 * vx_mid), -0.065, 0.065)
  xcop_d = clamp(2.15 * ex + 0.62 * vx_mid, -0.062, 0.062)
  xcop_m = 0.095 * (fn_l - fn_r) / fn_t
  dk_lat = g_sc * clamp(1.85 * ex + 0.52 * vx_mid + 0.85 * (xcop_d - xcop_m) + 0.45 * pry + 0.06 * omy, -0.095, 0.095)
  return (dq_hry, dq_al, dq_ar, dk_lat)

 def _latch_bottom_handoff(self, cs: dict, ca: dict, organism, ctx: dict, bal, soles, q: dict, leg_g: dict, arm_g: dict) -> None:
  ho = dict(ctx.get('handoff') or {})
  last_cmd = dict(ho.get('last_cmd_nm') or {})
  sp_ho = dict(ho.get('spindle_q_des') or {})
  br = getattr(organism, '_bridge', None)
  live_m = dict(br.muscle_actual_nm) if (br is not None and hasattr(br, 'muscle_actual_nm') and getattr(br, '_muscle_initialized', False)) else {}
  sq = ctx.get('squat_state') or {}
  if not cs['up_captured'] and sq.get('q0'):
   q_u = {**dict(sq.get('q0') or {}), **dict(sq.get('q_arm0') or {})}
   t_u = {**dict(sq.get('tau0') or {}), **dict(sq.get('tau_arm0') or {})}
   cs['q_up0'] = dict(q_u)
   cs['q_eq_up0'] = {k: float(q_u.get(k, 0.0)) + clamp(float(t_u.get(k, 0.0)), -35.0, 35.0) / kp for (k, (kp, _)) in list(leg_g.items()) + list(arm_g.items())}
   cs['cy_up0'] = float(sq.get('cy0', -0.042))
   cs['pelv_up0'] = float(sq.get('prx0', 0.0))
   cs['up_captured'] = True
  cs['q_eq0'] = {}
  cs['sp'] = {}
  for (k, (kp, kd)) in list(leg_g.items()) + list(arm_g.items()):
   qn = float(q.get(k, 0.0))
   if k in live_m:
    eq = qn + clamp(float(live_m[k]), -130.0, 130.0) / kp
   elif k in sp_ho:
    eq = float(sp_ho[k])
   else:
    eq = qn + clamp(float(last_cmd.get(k, 0.0)), -130.0, 130.0) / kp
   cs['q_eq0'][k] = eq
   cs['sp'][k] = {'q_des': eq, 'kp': kp, 'kd': kd, 'ff': 0.0}
  cs['cx0'] = float(bal.com_rel_midfoot_xy[0])
  cs['cy0'] = float(bal.com_rel_midfoot_xy[1])
  cs['pelv0'] = float(bal.pelvis_pitch_rad)
  (cs['glide_tau_s'], cs['d_cy_nom'], cs['d_cy_trim'], cs['d_cy_tgt'], cs['still_s']) = (0.0, 0.0, 0.0, 0.0, 0.0)
  pp = getattr(soles, 'plantar_pads_n', None) or soles.pads_n or {}
  h_min = min(float(pp.get('heel_L', soles.pads_n.get('heel_L', 0.0))), float(pp.get('heel_R', soles.pads_n.get('heel_R', 0.0))))
  ca['handoff_ok'] = (ho.get('handoff_type') == 'bilateral_squat_bottom_hold_node' or len(cs['q_eq0']) == 22) and h_min >= 130.0
  ca['entry_squat_audit'] = dict(summarize_squat_audit(ctx) or {})

 def _raw_2d_clutch_targets(self, cs: dict, bal, soles, q: dict, leg_g: dict, arm_g: dict, d_cy_now: float, d_cy_tgt: float, vx_m: float, vy_m: float, vy_ref: float, heel_min: float, x_ref: float=0.0, apply_fr: bool=True) -> dict:
  w_leg = 0.5 * cs['w_tot']
  fwd_m = clamp(-d_cy_tgt, 0.0, 0.064)
  s_f = clamp(fwd_m / 0.058, 0.0, 1.1)
  kps = float(self._params['kp_leg_sag'])
  dq_a_ff = -0.046 * s_f + (w_leg * fwd_m) / kps
  dq_k_ff = -0.08 * s_f + (0.71 * w_leg * fwd_m) / kps
  dq_h_ff = 0.116 * s_f + (0.045 * w_leg * fwd_m) / kps
  (j_a, j_k, j_h) = self._live_sagittal_jacobian(cs['bs'], q, float(bal.pelvis_pitch_rad))
  vy_r_eff = vy_ref * clamp((heel_min - 18.0) / 27.0, 0.0, 1.0) if vy_ref < 0.0 else vy_ref
  f_yb = clamp(-430.0 * (d_cy_now - d_cy_tgt) - 76.0 * clamp(vy_m - vy_r_eff, -0.16, 0.16), -34.0, 34.0)
  tau_p = 52.0 * clamp(float(bal.pelvis_pitch_rad) - (cs['pelv0'] + 0.008 * s_f), -0.25, 0.25)
  (dq_hry, dq_al, dq_ar, dk_lat) = self._frontal_truss(bal, soles, vx_m, x_ref=x_ref, g_sc=1.0) if apply_fr else (0.0, 0.0, 0.0, 0.0)
  (dk_l, dk_r) = (-dk_lat, dk_lat)
  raw = {}
  for (k, (kp, kd)) in leg_g.items():
   qe = cs['q_eq0'][k]
   kpe = kp
   if k == 'ankle_L_rx':
    qe += dq_a_ff + (j_a * f_yb) / kp - 0.5 * dk_l
   elif k == 'ankle_R_rx':
    qe += dq_a_ff + (j_a * f_yb) / kp - 0.5 * dk_r
   elif k == 'knee_L_rx':
    qe += dq_k_ff + (j_k * f_yb) / kp + dk_l
   elif k == 'knee_R_rx':
    qe += dq_k_ff + (j_k * f_yb) / kp + dk_r
   elif k == 'hip_L_rx':
    qe += dq_h_ff + (j_h * f_yb + tau_p) / kp - 0.5 * dk_l
   elif k == 'hip_R_rx':
    qe += dq_h_ff + (j_h * f_yb + tau_p) / kp - 0.5 * dk_r
   elif k in ('hip_L_ry', 'hip_R_ry'):
    qe += dq_hry
   elif k == 'ankle_L_ry':
    qe += dq_al
   elif k == 'ankle_R_ry':
    qe += dq_ar
   elif k in ('mtp_L_rx', 'mtp_R_rx'):
    ut = clamp(s_f, 0.0, 1.0)
    qe = (1.0 - ut) * cs['q_eq0'][k]
    kpe = max(8.0, kp - 3.0 * ut)
   raw[k] = (qe, kpe, kd, 0.0)
  for (k, (kp, kd)) in arm_g.items():
   qa = cs['q_eq0'][k] - (0.05 * s_f + (0.55 * s_f) / kp if k in ('sh_L_rx', 'sh_R_rx') else 0.0)
   raw[k] = (qa, kp, kd, 0.0)
  return raw

 def _raw_p5_ascent_targets(self, cs: dict, bal, soles, q: dict, leg_g: dict, arm_g: dict, t_el: float, dt: float, vx_m: float, vy_m: float) -> tuple:
  T_a = float(self._params['ascent_duration_s'])
  s = min_jerk_unit(clamp(t_el / T_a, 0.0, 1.0))
  (qp_l, qp_r) = (float(cs['q_p4_act'].get('knee_L_rx', 0.65)), float(cs['q_p4_act'].get('knee_R_rx', 0.65)))
  (qu_l, qu_r) = (float(cs['q_up0'].get('knee_L_rx', 0.02)), float(cs['q_up0'].get('knee_R_rx', 0.02)))
  (qn_l, qn_r) = (float(q.get('knee_L_rx', qp_l)), float(q.get('knee_R_rx', qp_r)))
  qp_m = 0.5 * (qp_l + qp_r)
  qu_m = 0.5 * (qu_l + qu_r)
  u_ka = clamp((qp_m - 0.5 * (qn_l + qn_r)) / max(0.18, qp_m - qu_m), 0.0, 1.0)
  lb = -0.14 * math.sin(math.pi * s)
  dql_l = clamp(1.3 * ((1.0 - s) * qp_l + s * qu_l - qn_l) + lb, -0.4, 0.08)
  dql_r = clamp(1.3 * ((1.0 - s) * qp_r + s * qu_r - qn_r) + lb, -0.4, 0.08)
  u_post = clamp(0.15 * s + 0.85 * u_ka, 0.0, 1.0)
  u_arm = clamp(min(s, u_ka) if u_ka < 0.88 else max(u_ka, s), 0.0, 1.0)
  cy_r = (1.0 - u_post) * cs['cy_p4'] + u_post * cs['cy_up0']
  vy_raw = clamp((cy_r - cs['prev_cy_p5']) / max(0.001, dt), -0.06, 0.06)
  cs['prev_cy_p5'] = cy_r
  cs['vy_p5_lp'] += (dt / (0.025 + dt)) * (vy_raw - cs['vy_p5_lp'])
  vy_r = clamp(cs['vy_p5_lp'], -0.04, 0.04)
  pelv_r = (1.0 - u_post) * cs['pelv_p4'] + u_post * cs['pelv_up0']
  (j_a, j_k, j_h) = self._live_sagittal_jacobian(cs['bs'], q, float(bal.pelvis_pitch_rad))
  f_yb = clamp(-430.0 * (float(bal.com_rel_midfoot_xy[1]) - cy_r) - 64.0 * clamp(vy_m - vy_r, -0.16, 0.16), -34.0, 34.0)
  tau_p = 52.0 * clamp(float(bal.pelvis_pitch_rad) - pelv_r, -0.25, 0.25)
  (dq_hry, dq_al, dq_ar, dk_lat) = self._frontal_truss(bal, soles, vx_m, x_ref=0.0, g_sc=1.0 - 0.35 * u_post)
  (dk_l, dk_r) = (-dk_lat, dk_lat)
  raw = {}
  for (k, (kp, kd)) in leg_g.items():
   qb = (1.0 - u_post) * cs['q_reg_eq'][k] + u_post * cs['q_eq_up0'].get(k, 0.0)
   if k == 'ankle_L_rx':
    qb += (j_a * f_yb) / kp - 0.5 * dk_l
   elif k == 'ankle_R_rx':
    qb += (j_a * f_yb) / kp - 0.5 * dk_r
   elif k == 'knee_L_rx':
    qb = (1.0 - u_ka) * cs['q_reg_eq'][k] + u_ka * cs['q_eq_up0'].get(k, 0.0) + dql_l + (j_k * f_yb) / kp + dk_l
   elif k == 'knee_R_rx':
    qb = (1.0 - u_ka) * cs['q_reg_eq'][k] + u_ka * cs['q_eq_up0'].get(k, 0.0) + dql_r + (j_k * f_yb) / kp + dk_r
   elif k == 'hip_L_rx':
    qb += (j_h * f_yb + tau_p) / kp - 0.5 * dk_l
   elif k == 'hip_R_rx':
    qb += (j_h * f_yb + tau_p) / kp - 0.5 * dk_r
   elif k in ('hip_L_ry', 'hip_R_ry'):
    qb += dq_hry
   elif k == 'ankle_L_ry':
    qb += dq_al
   elif k == 'ankle_R_ry':
    qb += dq_ar
   raw[k] = (qb, kp, kd, 0.0)
  for (k, (kp, kd)) in arm_g.items():
   raw[k] = ((1.0 - u_arm) * cs['q_reg_eq'][k] + u_arm * cs['q_eq_up0'].get(k, 0.0), kp, kd, 0.0)
  return (raw, u_ka)

 def step(self, organism, timeline, ctx: dict, spine_servo: Servo_PlumbedSpineAndNeck, pillar_servo=None, arm_servo=None):
  if 'plantar_clutch_state' not in ctx:
   self.start(ctx, organism=organism)
  p = self._params
  (bal, soles, prop) = (organism.get_balance_loss(), organism.get_sole_sense(), organism.get_proprioception())
  (q, qd, dt) = (prop.qpos, prop.qvel, float(ctx['dt']))
  (leg_g, arm_g) = self._kp_kd_maps()
  if not ctx['plantar_clutch_state'].get('init'):
   if bool(ctx.get('hands_occupied', False)):
    raise ValueError('D2-NO-GO VIOLATION: Atom_BilateralPlantarClutchSquat requires hands_occupied=False!')
   bs = ctx.get('body_schema') or (organism.get_body_kinematic_schema() if hasattr(organism, 'get_body_kinematic_schema') else {})
   w_tot = float(bs.get('w_tot', ctx.get('w_tot', 588.6)))
   ise = p['include_squat_entry']
   ho0 = ctx.get('handoff') or {}
   already_sq = (ise is False) or (ise == 'auto' and ho0.get('handoff_type') == 'bilateral_squat_bottom_hold_node' and max(float(q.get('knee_L_rx', 0.0)), float(q.get('knee_R_rx', 0.0))) > 0.35)
   a_sq = Atom_BilateralBarefootSquat(
    assist_mode='arm_counterbalance', include_p0_tare=p['include_p0_tare'], return_to_stand=False,
    delta_knee_target_rad=float(p['delta_knee_target_rad']), shoulder_fwd_target_rad=float(p['shoulder_fwd_target_rad']),
    chair_hip_lean_rad=float(p['chair_hip_lean_rad']), descent_duration_s=3.2, hold_duration_s=1.6,
   )
   act_f0 = prop.act_force or {}
   p0b = ctx.get('p0_baseline') or {}
   nl = p0b.get('neut_leg') or {}
   q_up_init = {k: float(q.get(k, 0.0)) for k in list(leg_g) + list(arm_g)}
   for sk in ('L', 'R'):
    if sk in nl and already_sq:
     (q_up_init[f'hip_{sk}_rx'], q_up_init[f'knee_{sk}_rx'], q_up_init[f'ankle_{sk}_rx']) = (float(nl[sk][0]), float(nl[sk][1]), float(nl[sk][2]))
   q_eq_up_init = {k: q_up_init[k] + (0.0 if already_sq else clamp(float(act_f0.get(k, 0.0)), -35.0, 35.0) / kp) for (k, (kp, _)) in list(leg_g.items()) + list(arm_g.items())}
   cs = {
    'init': True, 'res_mode': 'arm_counterbalance', 'bs': bs, 'w_tot': w_tot,
    'a_sq': a_sq, 'a_p6': None, 'stage': 'P1' if already_sq else 'P0', 't_stage': 0.0, 't_total': 0.0,
    'up_captured': False, 'q_up0': q_up_init, 'q_eq_up0': q_eq_up_init,
    'cy_up0': -0.042 if already_sq else float(bal.com_rel_midfoot_xy[1]),
    'pelv_up0': float(p0b.get('tare_prx', 0.0)) if already_sq else float(bal.pelvis_pitch_rad),
    'q_eq0': {}, 'sp': {}, 'cx0': 0.0, 'cy0': -0.042, 'pelv0': 0.065,
    'glide_tau_s': 0.0, 'd_cy_nom': 0.0, 'd_cy_trim': 0.0, 'd_cy_tgt': 0.0, 'd_cy_exit_p3': 0.0,
    'still_s': 0.0, 'lock_s': 0.0, 'p3_bite_s': 0.0, 'reg_s': 0.0,
    'q_p4_act': {}, 'q_reg_eq': {}, 'cy_p4': -0.042, 'pelv_p4': 0.065, 'prev_cy_p5': -0.042, 'vy_p5_lp': 0.0,
   }
   ca = {
    'assist_mode_resolved': 'arm_counterbalance', 'return_to_stand': bool(p['return_to_stand']),
    'bite_hold_duration_s': float(p['bite_hold_duration_s']), 'handoff_ok': False, 'stillness_ok': False,
    'heels_regrounded_ok': False, 'final_stand_done': False, 'handoff_exported': False, 'clutch_ego_tag_seen': False,
    'min_dy_glide_m': 0.0, 'min_heel_mean_n': 999.0, 'min_single_heel_n': 999.0, 'liftoff_breach_s': 0.0,
    'max_clr_m': 0.0, 'max_abs_cx_m': 0.0, 'max_abs_ankle_ry_rad': 0.0, 'max_mtp_rx_rad': -9.0,
    'peak_strain_04': 0.0, 'peak_slip_ratio': 0.0, 'p3_samples': 0, 'p3_heel_mean_sum': 0.0,
    'p3_ball_share_sum': 0.0, 'p3_toe_share_sum': 0.0, 'p3_bite_dwell_s': 0.0, 'total_bite_dwell_s': 0.0,
    'met_ball_share_at_bite': 0.0, 'final_arm_torque_nm': 999.0, 'end_knee_return_err_rad': 9.9, 'final_force_diff_n': 999.0,
   }
   (ctx['plantar_clutch_state'], ctx['plantar_clutch_audit']) = (cs, ca)
   if already_sq:
    self._latch_bottom_handoff(cs, ca, organism, ctx, bal, soles, q, leg_g, arm_g)
   else:
    a_sq.start(ctx, q, bal, organism=organism)
  (cs, ca) = (ctx['plantar_clutch_state'], ctx['plantar_clutch_audit'])
  cs['t_total'] += dt
  pp = getattr(soles, 'plantar_pads_n', None) or soles.pads_n or {}
  heel_L = float(pp.get('heel_L', soles.pads_n.get('heel_L', 0.0)))
  heel_R = float(pp.get('heel_R', soles.pads_n.get('heel_R', 0.0)))
  (heel_mean, heel_min) = (0.5 * (heel_L + heel_R), min(heel_L, heel_R))
  ball_n = float(pp.get('ball_medial_L', 0.0)) + float(pp.get('ball_lateral_L', 0.0)) + float(pp.get('ball_medial_R', 0.0)) + float(pp.get('ball_lateral_R', 0.0))
  toe_n = float(pp.get('hallux_L', 0.0)) + float(pp.get('toes_L', 0.0)) + float(pp.get('hallux_R', 0.0)) + float(pp.get('toes_R', 0.0))
  (fn_L, fn_R, tot_n) = (float(soles.left_n), float(soles.right_n), max(1.0, float(soles.total_n)))
  (ball_share, toe_share) = (ball_n / tot_n, toe_n / tot_n)
  br_min = min(float(soles.ball_ratio_left), float(soles.ball_ratio_right))
  clr_max = max(float(prop.ego_clearance_left_m), float(prop.ego_clearance_right_m))
  (cx, cy) = (float(bal.com_rel_midfoot_xy[0]), float(bal.com_rel_midfoot_xy[1]))
  ca['peak_slip_ratio'] = max(float(ca['peak_slip_ratio']), float(soles.peak_slip_ratio))
  ca['peak_strain_04'] = max(float(ca['peak_strain_04']), float(prop.peak_strain))
  ca['max_clr_m'] = max(float(ca['max_clr_m']), clr_max)
  ca['max_abs_ankle_ry_rad'] = max(float(ca['max_abs_ankle_ry_rad']), abs(float(q.get('ankle_L_ry', 0.0))), abs(float(q.get('ankle_R_ry', 0.0))))
  ca['max_mtp_rx_rad'] = max(float(ca['max_mtp_rx_rad']), float(q.get('mtp_L_rx', 0.0)), float(q.get('mtp_R_rx', 0.0)))
  if heel_min < 0.5 or clr_max > 0.0025:
   ca['liftoff_breach_s'] = float(ca['liftoff_breach_s']) + dt

  if not cs['up_captured'] and 0.25 <= cs['t_total'] <= 0.80 and cs['stage'] == 'P0':
   br_u = getattr(organism, '_bridge', None)
   lm_u = br_u.muscle_actual_nm if (br_u is not None and hasattr(br_u, 'muscle_actual_nm') and getattr(br_u, '_muscle_initialized', False)) else {}
   if lm_u:
    cs['q_up0'] = {k: float(q.get(k, 0.0)) for k in list(leg_g) + list(arm_g)}
    cs['q_eq_up0'] = {k: float(q.get(k, 0.0)) + clamp(float(lm_u.get(k, 0.0)), -35.0, 35.0) / kp for (k, (kp, _)) in list(leg_g.items()) + list(arm_g.items())}
    (cs['cy_up0'], cs['pelv_up0'], cs['up_captured']) = (cy, float(bal.pelvis_pitch_rad), True)

  (stg, done, hw) = (cs['stage'], False, 0.5 * cs['w_tot'])
  if stg == 'P0':
   (cmd, exp_s, rel_z, ph_lbl, s_done) = cs['a_sq'].step(organism, timeline, ctx, spine_servo, pillar_servo)
   if s_done:
    self._latch_bottom_handoff(cs, ca, organism, ctx, bal, soles, q, leg_g, arm_g)
    (cs['stage'], cs['t_stage']) = ('P1', 0.0)
  elif stg == 'P6':
   ca['max_abs_cx_m'] = max(float(ca['max_abs_cx_m']), abs(cx))
   (cmd, exp_s, rel_z, ph_lbl, s_done) = cs['a_p6'].step(organism, timeline, ctx, spine_servo, pillar_servo)
   if s_done:
    ca['final_stand_done'] = abs(fn_L - fn_R) <= 26.0 and abs(cx) <= 0.022
    done = True
  else:
   update_ego_velocities(ctx, bal, q, soles)
   cs['t_stage'] += dt
   t_el = cs['t_stage']
   vm = (ctx.get('vel_rel') or {}).get('mid') or (0.0, 0.0)
   (vx_m, vy_m) = (float(vm[0]), float(vm[1]))
   ca['max_abs_cx_m'] = max(float(ca['max_abs_cx_m']), abs(cx))
   d_cy = cy - cs['cy0']
   d_cy_cp = d_cy + vy_m / 3.4
   if tot_n >= 520.0 and stg in ('P1', 'P2', 'P3', 'P4'):
    ca['min_dy_glide_m'] = min(float(ca['min_dy_glide_m']), d_cy)
   is_bite = tot_n >= 520.0 and 6.0 <= heel_mean <= 38.0 and heel_min >= 2.5 and ball_share >= 0.82 and abs(cx) <= 0.025 and clr_max <= 0.0025
   if is_bite and stg in ('P2', 'P3', 'P4'):
    ca['total_bite_dwell_s'] = float(ca['total_bite_dwell_s']) + dt
   (vy_ref, x_ref, gamma_sp) = (0.0, 0.0, 1.0)

   if stg == 'P1':
    ph_lbl = 'P1_pre_glide_2d_stillness'
    x_ref = cs['cx0'] * (1.0 - min_jerk_unit(t_el / 0.2))
    (cs['d_cy_nom'], cs['d_cy_trim'], cs['d_cy_tgt']) = (0.0, 0.0, 0.0)
    is_st = abs(vx_m) <= 0.015 and abs(vy_m) <= 0.015 and abs(cx) <= 0.012 and abs(fn_L - fn_R) <= 22.0 and heel_min >= 130.0
    cs['still_s'] = cs['still_s'] + dt if is_st else max(0.0, cs['still_s'] - 0.5 * dt)
    raw = self._raw_2d_clutch_targets(cs, bal, soles, q, leg_g, arm_g, d_cy, 0.0, vx_m, vy_m, 0.0, heel_min, x_ref=x_ref, apply_fr=True)
    if cs['still_s'] >= 0.25 or (t_el >= 1.35 and heel_min >= 125.0 and abs(cx) <= 0.016):
     ca['stillness_ok'] = cs['still_s'] >= 0.24
     (cs['glide_tau_s'], cs['lock_s'], cs['stage'], cs['t_stage']) = (0.0, 0.0, 'P2', 0.0)
   elif stg == 'P2':
    ph_lbl = 'P2_anterior_2d_ball_glide'
    T_gl = float(p['glide_duration_s'])
    nom_m = float(p['nominal_anterior_glide_m'])
    h_kiss = float(p['target_heel_kiss_n'])
    adv_g = heel_mean > (h_kiss + 7.0) and heel_min >= 13.0 and d_cy_cp > -0.0585
    if adv_g:
     cs['glide_tau_s'] = min(T_gl, cs['glide_tau_s'] + dt)
    u_g = clamp(cs['glide_tau_s'] / T_gl, 0.0, 1.0)
    cs['d_cy_nom'] = -nom_m * min_jerk_unit(u_g)
    vy_ref = clamp(-nom_m * min_jerk_unit_vel(u_g, T_gl), -0.025, 0.02) if (adv_g and u_g < 1.0) else 0.0
    if heel_min < 11.5 or d_cy_cp < -0.0595:
     v_tr = 0.008
    elif u_g >= 0.88 and abs(vy_m) <= 0.024:
     eh = heel_mean - h_kiss
     v_tr = 0.0 if abs(eh) <= 3.5 else -clamp(0.00028 * eh, -0.007, 0.007)
    else:
     v_tr = 0.0
    cs['d_cy_trim'] = clamp(cs['d_cy_trim'] + v_tr * dt, -0.014, 0.014)
    cs['d_cy_tgt'] = clamp(cs['d_cy_nom'] + cs['d_cy_trim'], -0.061, 0.0)
    raw = self._raw_2d_clutch_targets(cs, bal, soles, q, leg_g, arm_g, d_cy, cs['d_cy_tgt'], vx_m, vy_m, vy_ref, heel_min, x_ref=0.0, apply_fr=True)
    in_lk = u_g >= 0.92 and cs['d_cy_tgt'] <= -(nom_m - 0.004) and tot_n >= 520.0 and 8.0 <= heel_mean <= 34.0 and heel_min >= 4.0 and ball_share >= 0.82 and abs(vy_m) <= 0.018 and abs(cx) <= 0.02
    cs['lock_s'] = cs['lock_s'] + dt if in_lk else 0.0
    if cs['lock_s'] >= 0.16 or (t_el >= T_gl + 2.0 and u_g >= 0.92 and 5.0 <= heel_mean <= 36.0 and ball_share >= 0.82):
     (cs['p3_bite_s'], cs['stage'], cs['t_stage']) = (0.0, 'P3', 0.0)
   elif stg == 'P3':
    ph_lbl = 'P3_plantar_clutch_bite_hold'
    h_kiss = float(p['target_heel_kiss_n'])
    if heel_min < 8.0 or d_cy_cp < -0.06:
     v_vn = 0.006
    elif abs(vy_m) <= 0.024:
     eh = heel_mean - h_kiss
     v_vn = 0.0 if abs(eh) <= 3.0 else -clamp(0.00028 * eh, -0.007, 0.007)
    else:
     v_vn = 0.0
    cs['d_cy_trim'] = clamp(cs['d_cy_trim'] + v_vn * dt, -0.015, 0.016)
    cs['d_cy_tgt'] = clamp(cs['d_cy_nom'] + cs['d_cy_trim'], -0.061, 0.0)
    raw = self._raw_2d_clutch_targets(cs, bal, soles, q, leg_g, arm_g, d_cy, cs['d_cy_tgt'], vx_m, vy_m, 0.0, heel_min, x_ref=0.0, apply_fr=True)
    ca['p3_samples'] = int(ca['p3_samples']) + 1
    ca['p3_heel_mean_sum'] = float(ca['p3_heel_mean_sum']) + heel_mean
    ca['p3_ball_share_sum'] = float(ca['p3_ball_share_sum']) + ball_share
    ca['p3_toe_share_sum'] = float(ca['p3_toe_share_sum']) + toe_share
    if not ca['clutch_ego_tag_seen'] and hasattr(organism, 'get_verbal_ego_tags'):
     if 'barfuss_fussballen_kupplung_schleifpunkt' in organism.get_verbal_ego_tags():
      ca['clutch_ego_tag_seen'] = True
    if is_bite:
     cs['p3_bite_s'] += dt
     ca['p3_bite_dwell_s'] = cs['p3_bite_s']
    req_b = float(p['bite_hold_duration_s'])
    if cs['p3_bite_s'] >= req_b or t_el >= req_b + 0.55:
     cs['d_cy_exit_p3'] = cs['d_cy_tgt']
     if not bool(p['return_to_stand']):
      ca['handoff_exported'] = True
      done = True
     else:
      (cs['reg_s'], cs['stage'], cs['t_stage']) = (0.0, 'P4', 0.0)
   elif stg == 'P4':
    ph_lbl = 'P4_posterior_heel_reground'
    gamma_sp = 22.0 / 24.0
    T_rg = float(p['reground_duration_s'])
    u_bk = clamp(t_el / T_rg, 0.0, 1.0)
    cs['d_cy_tgt'] = (1.0 - min_jerk_unit(u_bk)) * cs['d_cy_exit_p3']
    vy_ref = clamp(-cs['d_cy_exit_p3'] * min_jerk_unit_vel(u_bk, T_rg), -0.02, 0.045) if u_bk < 1.0 else 0.0
    raw = self._raw_2d_clutch_targets(cs, bal, soles, q, leg_g, arm_g, d_cy, cs['d_cy_tgt'], vx_m, vy_m, vy_ref, heel_min, x_ref=0.0, apply_fr=True)
    if heel_L >= 140.0 and heel_R >= 140.0 and abs(vy_m) <= 0.025 and abs(cx) <= 0.018:
     cs['reg_s'] += dt
    else:
     cs['reg_s'] = max(0.0, cs['reg_s'] - 0.5 * dt)
    if u_bk >= 1.0 and (cs['reg_s'] >= 0.2 or (t_el >= T_rg + 0.8 and heel_min >= 140.0)):
     ca['heels_regrounded_ok'] = heel_L >= 140.0 and heel_R >= 140.0
     cs['q_p4_act'] = {k: float(q.get(k, 0.0)) for k in leg_g}
     (cs['cy_p4'], cs['prev_cy_p5'], cs['vy_p5_lp'], cs['pelv_p4']) = (cy, cy, 0.0, float(bal.pelvis_pitch_rad))
     raw_sym = self._raw_2d_clutch_targets(cs, bal, soles, q, leg_g, arm_g, d_cy, cs['d_cy_tgt'], vx_m, vy_m, 0.0, heel_min, apply_fr=False)
     cs['q_reg_eq'] = {k: float(raw_sym[k][0]) for k in raw_sym}
     (cs['stage'], cs['t_stage']) = ('P5', 0.0)
   else:
    ph_lbl = 'P5_controlled_squat_ascent_and_arm_stow'
    gamma_sp = 20.0 / 24.0
    (raw, _) = self._raw_p5_ascent_targets(cs, bal, soles, q, leg_g, arm_g, t_el, dt, vx_m, vy_m)
    T_a = float(p['ascent_duration_s'])
    k_err = max(abs(float(q.get('knee_L_rx', 0.0)) - cs['q_up0'].get('knee_L_rx', 0.0)), abs(float(q.get('knee_R_rx', 0.0)) - cs['q_up0'].get('knee_R_rx', 0.0)))
    sh_err = max(abs(float(q.get('sh_L_rx', 0.0)) - cs['q_up0'].get('sh_L_rx', 0.0)), abs(float(q.get('sh_R_rx', 0.0)) - cs['q_up0'].get('sh_R_rx', 0.0)))
    if (t_el >= T_a and k_err <= 0.1 and sh_err <= 0.16 and heel_min >= 95.0 and abs(fn_L - fn_R) <= 26.0 and abs(cx) <= 0.015 and abs(vy_m) <= 0.025) or (t_el >= T_a + 1.1 and k_err <= 0.14):
     yaw_ret = max(abs(float(q.get('hip_L_rz', 0.0))), abs(float(q.get('hip_R_rz', 0.0)))) > 0.06
     cs['a_p6'] = Atom_QuietBipedalReset(phase_label='P6_final_quiet_bipedal_reset', min_dwell_s=0.95, capture_p0_baseline=False, re_tare_from_current=yaw_ret, is_final_stand=True, max_force_diff_n=25.0 if yaw_ret else 22.0)
     cs['a_p6'].start(ctx, q, bal, organism=organism)
     (cs['stage'], cs['t_stage']) = ('P6', 0.0)

   if stg in ('P2', 'P3') and tot_n >= 520.0 and br_min >= 0.55 and heel_mean < float(ca['min_heel_mean_n']):
    ca['min_heel_mean_n'] = heel_mean
    ca['min_single_heel_n'] = min(float(ca['min_single_heel_n']), heel_min)
    ca['met_ball_share_at_bite'] = ball_n / max(1.0, ball_n + toe_n)
   elif stg in ('P2', 'P3') and tot_n >= 520.0 and br_min >= 0.55:
    ca['min_single_heel_n'] = min(float(ca['min_single_heel_n']), heel_min)

   sp_c = step_spinal_spindle_bank(cs['sp'], raw, q, qd, init_tau=None, gamma=gamma_sp, dt=dt)
   ax_c = spine_servo.compute(organism, bal, q, qd, cx, ctx['spine_rz_keys']) if spine_servo is not None else {}
   cmd = {**ax_c, **sp_c}
   (exp_s, rel_z) = ((hw, hw), ['wrists_forearms'])
   if done and (not bool(p['return_to_stand'])):
    ctx['handoff'] = {
     'handoff_type': 'bilateral_plantar_clutch_bite_node',
     'assist_mode_resolved': cs['res_mode'],
     'heel_L_n': round(heel_L, 2), 'heel_R_n': round(heel_R, 2), 'heel_mean_n': round(heel_mean, 2),
     'forefoot_ball_share': round(ball_share, 4), 'd_cy_glide_m': round(d_cy, 5),
     'com_rel_midfoot_xy': [round(cx, 4), round(cy, 4)],
     'spindle_q_des': {k: round(v['q_des'], 5) for (k, v) in cs['sp'].items()},
     'last_cmd_nm': {k: round(float(v), 3) for (k, v) in cmd.items()},
    }

  br_m = getattr(organism, '_bridge', None)
  m_map = br_m.muscle_actual_nm if (br_m is not None and hasattr(br_m, 'muscle_actual_nm') and getattr(br_m, '_muscle_initialized', False)) else cmd
  if done:
   ca['final_arm_torque_nm'] = max(max((abs(float(cmd.get(k, 0.0))) for k in _ARM_18), default=0.0), max((abs(float(m_map.get(k, 0.0))) for k in _ARM_18), default=0.0))
   ca['end_knee_return_err_rad'] = max(abs(float(q.get('knee_L_rx', 0.0)) - cs['q_up0'].get('knee_L_rx', 0.0)), abs(float(q.get('knee_R_rx', 0.0)) - cs['q_up0'].get('knee_R_rx', 0.0)))
  ca['final_force_diff_n'] = abs(fn_L - fn_R)
  blks = ['Servo_PlumbedSpineAndNeck', f"Atom_BilateralPlantarClutchSquat({cs['res_mode']})"] + (['Atom_BilateralBarefootSquat(arm_counterbalance)'] if stg == 'P0' else ['Atom_QuietBipedalReset'] if stg == 'P6' else [])
  reg = _SUB_REG_0NM if stg == 'P6' else _SUB_REG_ARM
  ctx['last_track_4'] = build_track_4_frame_record(ph_lbl, blks, reg, cmd, cmd, prop, soles, {'stage': cs['stage'], 'heel_mean_n': round(heel_mean, 2), 'ball_share': round(ball_share, 4), 'p3_bite_s': round(cs['p3_bite_s'], 3)})
  return (cmd, exp_s, rel_z, ph_lbl, done)
