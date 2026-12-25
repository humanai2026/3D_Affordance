# -*- coding: utf-8 -*-
# subconscious_locomotion_atoms.py v1.8.1 (SWM-7 REM-7 Step-2)
import math
from subconscious_core import BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD, compute_ego_foot_rel_pelvis_yaw, ReadOnlySubconsciousBlock, Servo_BilateralArmBalanceOutrigger, Servo_PlumbedSpineAndNeck, Servo_UnipedalSphericalPillar, build_track_4_frame_record, clamp, cos_ramp, min_jerk_unit, read_right_rel_left_xy, step_spinal_spindle_bank, update_ego_velocities
from subconscious_atoms import Atom_BlindFootprintReturn, Atom_QuietBipedalReset, Atom_ShiftToSingleSupport
from subconscious_probe_atoms import Atom_UnipedalAnteriorStepProbe, commit_step_euclidean_odometry, reset_step_euclidean_odometry_window, sample_step_euclidean_odometry, summarize_step_probe_audit
from subconscious_rock_atoms import compute_2d_diagonal_bipedal_suspension_cmd, evaluate_2d_diagonal_bridge_status, init_2d_diagonal_suspension_state
from subconscious_step_atoms import Atom_StepCloseToLighthouse, summarize_step_close_audit
from subconscious_reversibility import resolve_courage_checkpoint_dwell_s
SUBCONSCIOUS_LOCOMOTION_ATOMS_VERSION = '1.8.1'
_SUB_REG = {'axial': 'subconscious', 'leg_L': 'subconscious', 'leg_R': 'subconscious', 'arms': 'subconscious'}
def _t4_blks(tag: str, st: str, arm: bool) -> list:
 return ['Servo_PlumbedSpineAndNeck', 'Servo_UnipedalSphericalPillar', tag] + ([f'Servo_BilateralArmBalanceOutrigger({st})'] if arm else [])
def _chk_step_p(m: dict, modes: tuple) -> None:
 if m.get('step_side') not in ('auto', 'L', 'R'):
  raise ValueError(f"Unsupported step_side={m.get('step_side')!r}")
 if m.get('assist_mode') not in modes:
  raise ValueError(f"Unsupported assist_mode={m.get('assist_mode')!r}")
 if not 0.11 <= float(m['step_length_m']) <= 0.23:
  raise ValueError('D2-NO-GO VIOLATION: step_length_m outside [0.11, 0.23] m!')
 if not 0.135 <= float(m['lateral_lane_m']) <= 0.215:
  raise ValueError('D2-NO-GO VIOLATION: lateral_lane_m outside [0.135, 0.215] m!')
def _arm_en(am: str, org, ctx: dict) -> bool:
 return False if am == 'pure_minimal' else org.select_economy_assist_mode(hands_occupied=bool(ctx.get('hands_occupied', False)), arm_assist_permitted=True) == 'economy_arm_outrigger' if am == 'auto_economy' and hasattr(org, 'select_economy_assist_mode') else True
_ARM_PREF = ('clav_', 'sh_', 'elbow_', 'forearm_', 'wrist_')
def summarize_lunge_heel_off_audit(ctx: dict) -> dict:
 a = ctx.get('lunge_heel_off_audit') or {}
 n = max(1, int(a.get('n_ff', 0)))
 mean_ff = float(a.get('sum_ff_n', 0.0)) / n if int(a.get('n_ff', 0)) > 0 else 0.0
 mean_ball = float(a.get('sum_ball_n', 0.0)) / n if int(a.get('n_ff', 0)) > 0 else 0.0
 mean_hal = float(a.get('sum_hallux_n', 0.0)) / n if int(a.get('n_ff', 0)) > 0 else 0.0
 reach_y = float(a.get('max_posterior_reach_m', 0.0))
 lane_x = float(a.get('mean_hip_rail_dx_m', 0.0))
 dwell = float(a.get('heel_off_dwell_s', 0.0))
 req_d = float(a.get('heel_off_dwell_req_s', 0.85))
 min_hl = float(a.get('min_rear_heel_n', 999.0))
 max_br = float(a.get('max_rear_ball_ratio', 0.0))
 pitch_deg = math.degrees(float(a.get('max_rear_sole_pitch_rad', 0.0)))
 max_fk = float(a.get('max_front_knee_rad', 0.0))
 ret_par = bool(a.get('return_to_parallel', True))
 f_diff = float(a.get('final_force_diff_n', 999.0))
 f_abd = float(a.get('final_arm_abd_rad', 9.9))
 arm_on = bool(a.get('arm_assist_active', True))
 g = {'gate_front_pillar_anchored_ge_85pct': bool(a.get('p1_anchored', False)) and float(a.get('min_p2_stance_n', 0.0)) >= 0.85 * float(a.get('w_tot', 588.6)), 'gate_posterior_lunge_reach_ge_14cm_and_knee_flex': bool(a.get('td_latched', False)) and reach_y >= 0.14 and (max_fk >= 0.24), 'gate_hip_width_parallel_rail_preserved': 0.125 <= lane_x <= 0.235, 'gate_mtp_heel_off_unloaded_and_windlass_pitch': min_hl < 1.0 and max_br >= 0.9 and (pitch_deg >= 9.5) and (2.5 <= mean_ff < 22.0), 'gate_heel_off_dwell_confirmed': dwell >= req_d - 0.001, 'gate_knees_and_strain_safe': float(a.get('min_hold_knee_rad', 0.0)) >= 0.125 and float(a.get('peak_strain_04', 1.0)) < 0.95}
 if ret_par:
  g['gate_hover_tuck_and_parallel_return_25n'] = bool(a.get('completed_all', False)) and float(a.get('max_tuck_clearance_m', 0.0)) >= 0.034 and (f_diff <= 25.0) and (not arm_on or f_abd <= 0.28)
 else:
  g['gate_lunge_handoff_exported'] = bool(a.get('completed_all', False))
 return {'qualia_id': 'FEEL_PLANTAR_POSTERIOR_MTP_HEEL_OFF_PROP_001', 'stance_side': a.get('stance_side', 'R'), 'rear_prop_side': a.get('rear_side', 'L'), 'return_to_parallel': ret_par, 'heel_off_dwell_s': round(dwell, 3), 'posterior_reach_y_m': round(reach_y, 4), 'mean_hip_rail_dx_m': round(lane_x, 4), 'max_front_lunge_knee_rad': round(max_fk, 4), 'min_rear_heel_n': round(min_hl, 3), 'mean_forefoot_prop_n': round(mean_ff, 2), 'mean_metatarsal_ball_n': round(mean_ball, 2), 'mean_hallux_n': round(mean_hal, 2), 'max_rear_ball_ratio': round(max_br, 4), 'max_rear_sole_pitch_deg': round(pitch_deg, 2), 'final_force_diff_n': round(f_diff, 2), **g, 'all_lunge_heel_off_gates_pass': all(g.values())}
class Atom_UnipedalPosteriorLungeHeelOff(ReadOnlySubconsciousBlock):
 (CLASS_ID, INHERITANCE_LAYER, MOTION_MATURITY, MORPHOLOGY_MATURITY) = ('Atom_UnipedalPosteriorLungeHeelOff', 'Human', 'invariante_multi_move', 'kandidat_1_body')
 QUALIA_ID = 'FEEL_PLANTAR_POSTERIOR_MTP_HEEL_OFF_PROP_001'
 SUPPORTED_ASSIST_MODES = ('auto_economy', 'economy_arm_outrigger', 'pure_minimal')
 DEFAULT_PARAMS = {'stance_side': 'auto', 'assist_mode': 'auto_economy', 'include_p0_tare': 'auto', 'return_to_parallel': True, 'front_knee_target_rad': 0.3, 'posterior_hip_ext_rad': 0.095, 'lateral_rail_comp_rad': 0.068, 'target_sole_pitch_rad': 0.225, 'mtp_windlass_rad': -0.44, 'target_prop_force_n': 11.5, 'heel_off_dwell_req_s': 0.85, 'shift_duration_s': 2.05, 'arc_duration_s': 1.4, 'tuck_duration_s': 1.1, 'kp_hip_rx': 46.0, 'kp_hip_ry': 38.0, 'kp_hip_rz': 22.0, 'kp_knee_swing': 38.0, 'kp_knee_prop': 32.0, 'kp_ankle_rx': 26.0}
 DOF_SIGNATURE = ('front_lunge_pillar_8dof', 'posterior_mtp_windlass_prop_8dof', 'spine_3syn', 'neck_3dof', 'arms_0nm_or_outrigger_8dof')
 def _validate_params(self, merged: dict) -> None:
  if merged.get('stance_side') not in ('auto', 'L', 'R'):
   raise ValueError(f"Unsupported stance_side={merged.get('stance_side')!r}")
  if merged.get('assist_mode') not in self.SUPPORTED_ASSIST_MODES:
   raise ValueError(f"Unsupported assist_mode={merged.get('assist_mode')!r}")
  if merged.get('include_p0_tare') not in ('auto', True, False):
   raise ValueError(f"Unsupported include_p0_tare={merged.get('include_p0_tare')!r}")
  mkp = max((float(merged[k]) for k in ('kp_hip_rx', 'kp_hip_ry', 'kp_hip_rz', 'kp_knee_swing', 'kp_knee_prop', 'kp_ankle_rx')))
  if mkp > BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD:
   raise ValueError(f'D2-NO-GO VIOLATION: LungeHeelOff Kp ({mkp:.1f}) > 58.0 Nm/rad!')
  if float(merged['mtp_windlass_rad']) > -0.15:
   raise ValueError('D2-NO-GO VIOLATION: mtp_windlass_rad must be < -0.15 rad (dorsal windlass per SWM-3D-MTP-AXIS-SIGN-001)!')
  if not 3.0 <= float(merged['target_prop_force_n']) <= 20.5:
   raise ValueError('D2-NO-GO VIOLATION: target_prop_force_n outside [3.0, 20.5] N!')
  if float(merged['heel_off_dwell_req_s']) < 0.25:
   raise ValueError('D2-NO-GO VIOLATION: heel_off_dwell_req_s < 0.25 s!')
 def start(self, ctx: dict, q_now: dict=None, bal_now=None, organism=None) -> None:
  (ctx['lunge_heel_off_state'], ctx['lunge_heel_off_audit']) = ({'init': False}, {})
 def _eval_rear_spindles(self, ls: dict, q: dict, qd: dict, q_map: dict, fn_sw: float, w_ff: float, kp_k: float, gamma: float, dt: float) -> dict:
  (p, sw, sw_sc) = (self._params, ls['sw'], ls['scale_w'])
  (hd, kd) = (float(q_map[f'hip_{sw}_rx']), float(q_map[f'knee_{sw}_rx']))
  ff_h = w_ff * sw_sc * (10.4 * math.sin(hd) + 35.0 * (0.415 * math.sin(hd) + 0.21 * math.sin(hd + kd)))
  ff_k = w_ff * sw_sc * 7.35 * math.sin(hd + kd) * clamp(1.0 - fn_sw / 24.0, 0.0, 1.0)
  ff_a = w_ff * 0.115 * min(fn_sw, 22.0)
  raw = {f'hip_{sw}_rx': (hd, float(p['kp_hip_rx']), 4.5, ff_h), f'hip_{sw}_ry': (float(q_map[f'hip_{sw}_ry']), float(p['kp_hip_ry']), 4.0, 0.0), f'hip_{sw}_rz': (float(q_map[f'hip_{sw}_rz']), float(p['kp_hip_rz']), 2.4, 0.0), f'knee_{sw}_rx': (kd, float(kp_k), 3.8, ff_k), f'ankle_{sw}_rx': (float(q_map[f'ankle_{sw}_rx']), float(p['kp_ankle_rx']), 2.2, ff_a), f'ankle_{sw}_ry': (float(q_map[f'ankle_{sw}_ry']), 16.0, 1.6, 0.0), f'ankle_{sw}_rz': (float(q_map[f'ankle_{sw}_rz']), 12.0, 1.2, 0.0), f'mtp_{sw}_rx': (float(q_map[f'mtp_{sw}_rx']), 20.0, 1.5, 0.0)}
  return step_spinal_spindle_bank(ls['sp'], raw, q, qd, init_tau=ls['p1_exit_cmd'], gamma=gamma, dt=dt)
 def step(self, organism, timeline, ctx: dict, spine_servo: Servo_PlumbedSpineAndNeck, pillar_servo: Servo_UnipedalSphericalPillar, arm_servo=None):
  if 'lunge_heel_off_state' not in ctx:
   self.start(ctx, organism=organism)
  p = self._params
  (bal, soles, prop) = (organism.get_balance_loss(), organism.get_sole_sense(), organism.get_proprioception())
  (q, qd, dt) = (prop.qpos, prop.qvel, float(ctx['dt']))
  if not ctx['lunge_heel_off_state'].get('init'):
   req = str(p['stance_side'])
   st = req if req in ('L', 'R') else organism.resolve_stance_side('auto') if hasattr(organism, 'resolve_stance_side') else 'R'
   sw = 'L' if st == 'R' else 'R'
   sw_lat = 1.0 if sw == 'L' else -1.0
   w_tot = float(ctx.get('w_tot', 588.6))
   sw_sc = w_tot / 588.6
   am = str(p['assist_mode'])
   arm_on = _arm_en(am, organism, ctx)
   arm_i = Servo_BilateralArmBalanceOutrigger(pole_mode='unipedal', target_abduction_rad=1.1, load_frac_start=0.68) if arm_on else None
   if arm_i is not None:
    arm_i.reset_state(ctx, q)
   ip0 = p['include_p0_tare']
   cal_ok = bool(ctx.get('p0_actively_calibrated', False))
   do_p0 = ip0 is True or (ip0 == 'auto' and (not cal_ok))
   sh_dur = float(p['shift_duration_s']) if st == 'R' else max(2.15, float(p['shift_duration_s']))
   a_p0 = Atom_QuietBipedalReset(phase_label='P0_quiet_parallel_tare', min_dwell_s=0.95 if st == 'L' else 0.9, capture_p0_baseline=not cal_ok)
   a_p1 = Atom_ShiftToSingleSupport(stance_side=st, shift_duration_s=sh_dur)
   a_p3 = Atom_BlindFootprintReturn(stance_side=st)
   a_p4 = Atom_QuietBipedalReset(phase_label='P4_final_parallel_stand', min_dwell_s=0.95, is_final_stand=True)
   if do_p0:
    a_p0.start(ctx, q, bal, organism=organism)
   else:
    a_p1.start(ctx, q, bal)
   ctx['lunge_heel_off_state'] = {'init': True, 'st': st, 'sw': sw, 'sw_lat': sw_lat, 'w_tot': w_tot, 'scale_w': sw_sc, 'arm_on': arm_on, 'arm_i': arm_i, 'a_p0': a_p0, 'a_p1': a_p1, 'a_p3': a_p3, 'a_p4': a_p4, 'stage': 'P0' if do_p0 else 'P1', 't_stage': 0.0, 'p1_exit_cmd': {}, 'sp': {}, 'cx0': -0.002 if st == 'R' else 0.002, 'cy0': -0.042, 'k0_st': 0.02, 'kr_goal': float(p['front_knee_target_rad']), 'kr_td': float(p['front_knee_target_rad']), 'ql': {}, 'qt': {}, 'qk': {}, 'dk_search': 0.0, 'dk_int': 0.0, 'rail_trim': 0.0, 'dwell': 0.0, 'p4_reset_done': False}
   ctx['lunge_heel_off_audit'] = {'stance_side': st, 'rear_side': sw, 'w_tot': w_tot, 'arm_assist_active': arm_on, 'return_to_parallel': bool(p['return_to_parallel']), 'heel_off_dwell_req_s': float(p['heel_off_dwell_req_s']), 'p1_anchored': False, 'td_latched': False, 'completed_all': False, 'heel_off_dwell_s': 0.0, 'max_posterior_reach_m': 0.0, 'sum_rail_dx_m': 0.0, 'mean_hip_rail_dx_m': 0.175, 'min_rear_heel_n': 999.0, 'sum_ff_n': 0.0, 'sum_ball_n': 0.0, 'sum_hallux_n': 0.0, 'n_ff': 0, 'max_rear_ball_ratio': 0.0, 'max_rear_sole_pitch_rad': 0.0, 'max_front_knee_rad': 0.0, 'min_hold_knee_rad': 9.9, 'min_p2_stance_n': 999.0, 'max_tuck_clearance_m': 0.0, 'peak_strain_04': 0.0, 'final_force_diff_n': 999.0, 'final_arm_abd_rad': 9.9}
  (ls, la) = (ctx['lunge_heel_off_state'], ctx['lunge_heel_off_audit'])
  (st, sw, sw_lat, w_tot) = (ls['st'], ls['sw'], ls['sw_lat'], ls['w_tot'])
  asv = ls['arm_i'] if ls['arm_i'] is not None else arm_servo
  rel_xy = prop.left_rel_right_xy_m if sw == 'L' else read_right_rel_left_xy(prop)
  (dx_rail, y_back) = (sw_lat * float(rel_xy[0]), float(rel_xy[1]))
  fn_st = float(soles.right_n if st == 'R' else soles.left_n)
  fn_sw = float(soles.left_n if st == 'R' else soles.right_n)
  hl_sw = float(soles.pads_n.get(f'heel_{sw}', 0.0))
  bl_sw = float(soles.pads_n.get(f'ball_{sw}', 0.0))
  pp = getattr(soles, 'plantar_pads_n', None) or soles.pads_n
  ball_pure = float(pp.get(f'ball_medial_{sw}', 0.0)) + float(pp.get(f'ball_lateral_{sw}', 0.0))
  hal_n = float(pp.get(f'hallux_{sw}', 0.0))
  br_sw = float(soles.ball_ratio_left if sw == 'L' else soles.ball_ratio_right)
  clr_sw = float(prop.ego_clearance_left_m if sw == 'L' else prop.ego_clearance_right_m)
  la['peak_strain_04'] = max(float(la['peak_strain_04']), float(prop.peak_strain))
  la['max_front_knee_rad'] = max(float(la['max_front_knee_rad']), float(q.get(f'knee_{st}_rx', 0.0)))
  (stg, done) = (ls['stage'], False)
  if stg == 'P0':
   (cmd, exp_s, rel_z, ph_lbl, s_done) = ls['a_p0'].step(organism, timeline, ctx, spine_servo, pillar_servo)
   if s_done:
    if asv is not None and ls['arm_on']:
     asv.reset_state(ctx, q_now=q)
    ls['a_p1'].start(ctx, q, bal)
    (ls['stage'], ls['t_stage']) = ('P1', 0.0)
  elif stg == 'P1':
   (cmd, exp_s, rel_z, ph_lbl, s_done) = ls['a_p1'].step(organism, timeline, ctx, spine_servo, pillar_servo)
   ls['p1_exit_cmd'] = dict(cmd)
   if asv is not None and ls['arm_on']:
    (cmd, rel_z, _) = asv.step_outrigger(organism, ctx=ctx, stance_side=st, phase=ph_lbl, base_cmd=cmd, relaxed_zones=rel_z, is_stowing_override=None, anterior_pitch_trim_nm=0.0)
   if s_done:
    cst = bal.com_rel_right_xy if st == 'R' else bal.com_rel_left_xy
    ls['cx0'] = clamp(float(cst[0]), -0.032, 0.038) if st == 'R' else clamp(float(cst[0]), -0.038, 0.032)
    ls['cy0'] = clamp(float(cst[1]), -0.056, -0.028)
    ls['k0_st'] = float(q[f'knee_{st}_rx'])
    ls['kr_goal'] = max(float(p['front_knee_target_rad']), ls['k0_st'] + 0.16)
    br = getattr(organism, '_bridge', None)
    act = dict(br.muscle_actual_nm) if br is not None and hasattr(br, 'muscle_actual_nm') else dict(cmd)
    kpmap = {f'hip_{sw}_rx': float(p['kp_hip_rx']), f'hip_{sw}_ry': float(p['kp_hip_ry']), f'hip_{sw}_rz': float(p['kp_hip_rz']), f'knee_{sw}_rx': float(p['kp_knee_swing']), f'ankle_{sw}_rx': float(p['kp_ankle_rx']), f'ankle_{sw}_ry': 16.0, f'ankle_{sw}_rz': 12.0, f'mtp_{sw}_rx': 20.0}
    ls['ql'] = {k: float(q[k]) + clamp(float(act.get(k, 0.0)), -45.0, 45.0) / kp0 for (k, kp0) in kpmap.items()}
    (ls['sp'], ls['dk_search'], ls['dk_int'], ls['rail_trim'], ls['dwell']) = ({}, 0.0, 0.0, 0.0, 0.0)
    (la['p1_anchored'], ls['stage'], ls['t_stage']) = (True, 'P2a', 0.0)
  elif stg in ('P2a', 'P2b', 'P2c'):
   update_ego_velocities(ctx, bal, q, soles)
   ls['t_stage'] += dt
   dt_p = ls['t_stage']
   la['min_p2_stance_n'] = min(float(la['min_p2_stance_n']), fn_st)
   if stg in ('P2b', 'P2c'):
    la['min_hold_knee_rad'] = min(float(la['min_hold_knee_rad']), float(q[f'knee_{sw}_rx']), float(q[f'knee_{st}_rx']))
   if stg == 'P2a' and fn_sw < 5.5:
    ls['rail_trim'] = clamp(float(ls.get('rail_trim', 0.0)) - sw_lat * 0.65 * (0.178 - dx_rail) * dt, -0.14, 0.14)
   hry_rail = clamp(float(q[f'hip_{st}_ry']) + float(ls.get('rail_trim', 0.0)) - sw_lat * (0.45 * (0.178 - dx_rail) + 0.15 * float(p['lateral_rail_comp_rad'])), -0.35, 0.35)
   ary_lvl = -(float(bal.pelvis_roll_rad) + float(q[f'hip_{sw}_ry']))
   if stg == 'P2a':
    ph_lbl = 'P2a_backward_arc_and_contact_latch'
    u_sw = min_jerk_unit(dt_p / float(p['arc_duration_s']))
    arc = 0.24 * math.sin(math.pi * u_sw)
    kr_cmd = ls['k0_st'] + (ls['kr_goal'] - ls['k0_st']) * u_sw
    if u_sw >= 0.92 and fn_sw < 7.5:
     ls['dk_search'] = clamp(ls['dk_search'] - 0.13 * dt, -0.26, 0.0)
    h_ext = float(p['posterior_hip_ext_rad'])
    a_goal = clamp(float(p['target_sole_pitch_rad']) - (h_ext + 0.462), -0.42, -0.24)
    ql = ls['ql']
    qm = {f'hip_{sw}_rx': ql[f'hip_{sw}_rx'] + (h_ext - ql[f'hip_{sw}_rx']) * u_sw - 0.5 * ls['dk_search'], f'hip_{sw}_ry': ql[f'hip_{sw}_ry'] + (hry_rail - ql[f'hip_{sw}_ry']) * u_sw, f'hip_{sw}_rz': ql[f'hip_{sw}_rz'] * (1.0 - u_sw), f'knee_{sw}_rx': max(0.22, ql[f'knee_{sw}_rx'] + (0.462 - ql[f'knee_{sw}_rx']) * u_sw + arc + ls['dk_search']), f'ankle_{sw}_rx': ql[f'ankle_{sw}_rx'] + (a_goal - ql[f'ankle_{sw}_rx']) * u_sw - 0.55 * arc - 0.5 * ls['dk_search'], f'ankle_{sw}_ry': (1.0 - u_sw) * ql[f'ankle_{sw}_ry'] + u_sw * ary_lvl, f'ankle_{sw}_rz': ql[f'ankle_{sw}_rz'] * (1.0 - u_sw), f'mtp_{sw}_rx': ql[f'mtp_{sw}_rx'] + (float(p['mtp_windlass_rad']) - ql[f'mtp_{sw}_rx']) * u_sw}
    (yg_p, k0_p, w_ff, kp_k, gamma) = (ls['cy0'] - 0.01 * u_sw, kr_cmd, u_sw, float(p['kp_knee_swing']) - 2.0, 14.0 / 24.0)
    sw_ov = self._eval_rear_spindles(ls, q, qd, qm, fn_sw, w_ff, kp_k, gamma, dt)
    if (y_back >= 0.145 or u_sw >= 0.9) and fn_sw >= 7.5 and (hl_sw < 1.0) and (bl_sw >= 5.0):
     ls['qt'] = {k: float(ls['sp'][k]['q_des']) for k in qm}
     (ls['kr_td'], la['td_latched'], ls['dk_int'], ls['dwell']) = (kr_cmd, True, 0.0, 0.0)
     (ls['stage'], ls['t_stage']) = ('P2b', 0.0)
   elif stg == 'P2b':
    ph_lbl = 'P2b_mtp_heel_off_lunge_hold'
    err_f = fn_sw - float(p['target_prop_force_n'])
    ls['dk_int'] = clamp(ls['dk_int'] + (0.016 if fn_sw < 4.5 or fn_sw > 17.5 else 0.006) * err_f * dt, -0.25, 0.4)
    ls['kr_td'] += clamp(ls['kr_goal'] - ls['kr_td'], -0.18 * dt, +0.18 * dt)
    qt = ls['qt']
    k_des = max(0.22, qt[f'knee_{sw}_rx'] + clamp(ls['dk_int'] + 0.0032 * err_f, -0.25, 0.4))
    dka = k_des - qt[f'knee_{sw}_rx']
    qm = dict(qt)
    qm[f'hip_{sw}_rx'] = qt[f'hip_{sw}_rx'] - 0.5 * dka
    qm[f'knee_{sw}_rx'] = k_des
    qm[f'ankle_{sw}_rx'] = qt[f'ankle_{sw}_rx'] - 0.5 * dka
    qm[f'ankle_{sw}_ry'] = ary_lvl
    (yg_p, k0_p, w_ff, kp_k, gamma) = (ls['cy0'] - 0.01, ls['kr_td'], 1.0, float(p['kp_knee_prop']), 12.0 / 24.0)
    sw_ov = self._eval_rear_spindles(ls, q, qd, qm, fn_sw, w_ff, kp_k, gamma, dt)
    pitch_sw = float(bal.pelvis_pitch_rad) + float(q[f'hip_{sw}_rx']) + float(q[f'knee_{sw}_rx']) + float(q[f'ankle_{sw}_rx'])
    la['max_posterior_reach_m'] = max(float(la['max_posterior_reach_m']), y_back)
    la['max_rear_ball_ratio'] = max(float(la['max_rear_ball_ratio']), br_sw)
    la['max_rear_sole_pitch_rad'] = max(float(la['max_rear_sole_pitch_rad']), pitch_sw)
    if hl_sw < 1.0 and 2.5 <= fn_sw < 22.0 and (br_sw >= 0.9) and (fn_st >= 0.85 * w_tot):
     ls['dwell'] += dt
     la['heel_off_dwell_s'] = ls['dwell']
     la['min_rear_heel_n'] = min(float(la['min_rear_heel_n']), hl_sw)
     la['n_ff'] = int(la['n_ff']) + 1
     la['sum_ff_n'] = float(la['sum_ff_n']) + fn_sw
     la['sum_ball_n'] = float(la['sum_ball_n']) + ball_pure
     la['sum_hallux_n'] = float(la['sum_hallux_n']) + hal_n
     la['sum_rail_dx_m'] = float(la['sum_rail_dx_m']) + dx_rail
     la['mean_hip_rail_dx_m'] = float(la['sum_rail_dx_m']) / int(la['n_ff'])
    if ls['dwell'] >= float(p['heel_off_dwell_req_s']):
     if not bool(p['return_to_parallel']):
      (la['completed_all'], done) = (True, True)
     else:
      ls['qk'] = {k: float(ls['sp'][k]['q_des']) for k in qm}
      (ls['stage'], ls['t_stage']) = ('P2c', 0.0)
   else:
    ph_lbl = 'P2c_unweight_and_hover_tuck'
    ut = min_jerk_unit(dt_p / float(p['tuck_duration_s']))
    ul = min_jerk_unit(min(1.0, dt_p / 0.35))
    la['max_tuck_clearance_m'] = max(float(la['max_tuck_clearance_m']), clr_sw)
    tg = {f'hip_{sw}_rx': -0.34, f'hip_{sw}_ry': clamp(float(q[f'hip_{st}_ry']) - sw_lat * 0.015, -0.32, 0.32), f'hip_{sw}_rz': 0.0, f'knee_{sw}_rx': 0.86, f'ankle_{sw}_rx': -0.46, f'ankle_{sw}_ry': -(float(bal.pelvis_roll_rad) + float(q[f'hip_{st}_ry'])), f'ankle_{sw}_rz': 0.0, f'mtp_{sw}_rx': -0.08}
    qm = {k: ls['qk'][k] + (tg[k] - ls['qk'][k]) * ut for k in tg}
    qm[f'knee_{sw}_rx'] += 0.14 * ul * (1.0 - ut)
    (yg_p, k0_p, w_ff, kp_k, gamma) = (ls['cy0'] - 0.01 * (1.0 - ut), 0.14 + (ls['kr_td'] - 0.14) * (1.0 - ut), 1.0, float(p['kp_knee_swing']) + 2.0, 12.0 / 24.0)
    sw_ov = self._eval_rear_spindles(ls, q, qd, qm, fn_sw, w_ff, kp_k, gamma, dt)
    if ut >= 0.92 and fn_sw <= 0.2 and (clr_sw >= 0.036) and (float(q[f'knee_{sw}_rx']) >= 0.48):
     ls['a_p3'].start(ctx, q)
     (ls['stage'], ls['t_stage']) = ('P3', 0.0)
   sp_cmd = spine_servo.step_spine(organism, bal_s=bal, prop_s=prop, ctx=ctx)
   (pil_m, _) = pillar_servo.step_pillar(organism, bal_s=bal, soles_s=soles, prop_s=prop, ctx=ctx, stance_side=st, x_goal=ls['cx0'], y_goal=yg_p, k0_st=k0_p, sw_cmd=sw_ov, blend=1.0, base_cmd={**sp_cmd, **sw_ov})
   cmd = dict(pil_m)
   rel_z = [f'leg_{sw}_tactile_feeler'] if fn_sw < 22.0 else []
   if asv is not None and ls['arm_on']:
    (cmd, rel_z, _) = asv.step_outrigger(organism, ctx=ctx, stance_side=st, phase='hold', base_cmd=cmd, relaxed_zones=rel_z, is_stowing_override=False, anterior_pitch_trim_nm=0.0)
   else:
    rel_z = rel_z + ['arms_L_R_0Nm']
   ex_sw = 0.0 if stg == 'P2c' and fn_sw < 0.5 else round(clamp(fn_sw, 0.0, 22.0), 1)
   exp_s = (ex_sw, round(w_tot - ex_sw, 1)) if st == 'R' else (round(w_tot - ex_sw, 1), ex_sw)
   if done and (not bool(p['return_to_parallel'])):
    ctx['handoff'] = {'handoff_type': 'posterior_mtp_heel_off_lunge_node', 'stance_side': st, 'rear_prop_side': sw, 'posterior_reach_y_m': round(float(la['max_posterior_reach_m']), 4), 'hip_rail_dx_m': round(float(la['mean_hip_rail_dx_m']), 4), 'rear_prop_n': round(fn_sw, 2), 'front_stance_n': round(fn_st, 2), 'spindle_q_des': {k: round(v['q_des'], 5) for (k, v) in ls['sp'].items()}, 'last_cmd_nm': {k: round(float(v), 3) for (k, v) in cmd.items()}}
  elif stg == 'P3':
   (cmd, exp_s, rel_z, ph_lbl, s_done) = ls['a_p3'].step(organism, timeline, ctx, spine_servo, pillar_servo)
   if asv is not None and ls['arm_on']:
    (cmd, rel_z, _) = asv.step_outrigger(organism, ctx=ctx, stance_side=st, phase=ph_lbl, base_cmd=cmd, relaxed_zones=rel_z, is_stowing_override=None, anterior_pitch_trim_nm=0.0)
   if s_done:
    ls['a_p4'].start(ctx, q, bal, organism=organism)
    ls['p4_reset_done'] = False
    (ls['stage'], ls['t_stage']) = ('P4', 0.0)
  else:
   (cmd, exp_s, rel_z, ph_lbl, s_done) = ls['a_p4'].step(organism, timeline, ctx, spine_servo, pillar_servo)
   if s_done:
    ls['p4_reset_done'] = True
   if asv is not None and ls['arm_on']:
    (cmd, rel_z, _) = asv.step_outrigger(organism, ctx=ctx, stance_side=st, phase=ph_lbl, base_cmd=cmd, relaxed_zones=rel_z, is_stowing_override=True, anterior_pitch_trim_nm=0.0)
   abd_now = max(abs(float(q.get('sh_L_ry', 0.0))), abs(float(q.get('sh_R_ry', 0.0))))
   if ls['p4_reset_done'] and (not ls['arm_on'] or abd_now <= 0.26):
    (la['completed_all'], done) = (True, True)
  la['final_force_diff_n'] = abs(fn_st - fn_sw)
  la['final_arm_abd_rad'] = max(abs(float(q.get('sh_L_ry', 0.0))), abs(float(q.get('sh_R_ry', 0.0))))
  w_arm_n = float(ctx.get('arm_outrigger', {}).get('w_arm', 0.0))
  ctx['last_track_4'] = build_track_4_frame_record(ph_lbl, _t4_blks(f'Atom_UnipedalPosteriorLungeHeelOff({st}->{sw})', st, ls['arm_on'] and w_arm_n > 0.001), _SUB_REG, cmd, cmd, prop, soles, {'stage': ls['stage'], 'y_back_cm': round(100.0 * y_back, 1), 'dx_rail_cm': round(100.0 * dx_rail, 1), 'dwell_s': round(ls['dwell'], 3)})
  return (cmd, exp_s, rel_z, ph_lbl, done)
def summarize_step_open_audit(ctx: dict) -> dict:
 a = ctx.get('step_open_audit') or {}
 pa = summarize_step_probe_audit(ctx)
 wf = float(a.get('exit_front_load_share', 0.5))
 f_sh = float(a.get('final_front_share', 0.0))
 f_diff = float(a.get('final_force_diff_n', 999.0))
 min_rh = float(a.get('p2_min_rear_heel_n', 0.0))
 ho_fn = float(a.get('handover_front_n', 0.0))
 min_k = float(a.get('min_front_knee_rad', 0.0))
 settle_ok = abs(f_sh - wf) <= 0.075 and float(a.get('final_rear_sole_n', 0.0)) >= 30.0 if wf > 0.55 else f_diff <= 48.0
 g = {'gate_probe_stitch_confirmed': bool(pa.get('all_step_probe_gates_pass', False)), 'gate_p2_capture_basin_88n_reached': bool(a.get('p2_reached', False)) and ho_fn >= 88.0, 'gate_p2_flat_rear_heel_preserved': 25.0 <= min_rh < 900.0, 'gate_front_knee_no_hyperext': 0.115 <= min_k < 8.0, 'gate_p3_diagonal_target_settled': bool(a.get('completed_all', False)) and settle_ok, 'gate_strain_below_095': float(a.get('peak_strain_04', 1.0)) < 0.95}
 return {'primary_qualia': 'FEEL_PLANTAR_FULL_SOLE_TRIPOD_FLUSH_001', 'secondary_qualia': 'FEEL_PLANTAR_DIAGONAL_ROLL_TRANSFER_001', 'stance_side': a.get('stance_side', 'R'), 'step_side': a.get('step_side', 'L'), 'probed_dy_m': pa.get('probed_forward_step_dy_m', 0.0), 'probed_dx_m': pa.get('probed_lateral_lane_dx_m', 0.0), 'handover_front_n': round(ho_fn, 2), 'p2_min_rear_heel_n': round(min_rh, 2), 'final_front_share': round(f_sh, 4), 'final_force_diff_n': round(f_diff, 2), **g, 'all_step_open_gates_pass': all(g.values())}
class Atom_BarefootAnteriorStepOpen(ReadOnlySubconsciousBlock):
 (CLASS_ID, INHERITANCE_LAYER, MOTION_MATURITY, MORPHOLOGY_MATURITY) = ('Atom_BarefootAnteriorStepOpen', 'Human', 'invariante_multi_move', 'kandidat_1_body')
 QUALIA_IDS = ('FEEL_PLANTAR_FULL_SOLE_TRIPOD_FLUSH_001', 'FEEL_PLANTAR_DIAGONAL_ROLL_TRANSFER_001')
 SUPPORTED_ASSIST_MODES = ('auto_economy', 'economy_arm_outrigger', 'pure_minimal')
 DEFAULT_PARAMS = {'step_side': 'auto', 'assist_mode': 'auto_economy', 'include_p0_tare': 'auto', 'include_entry_shift': 'auto', 'step_length_m': 0.165, 'lateral_lane_m': 0.18, 'tripod_dwell_req_s': 0.55, 'open_shift_duration_s': 2.05, 'glide_bridge_duration_s': 1.35, 'settle_dwell_s': 0.9, 'exit_front_load_share': 0.5, 'stow_arms_at_exit': True}
 DOF_SIGNATURE = ('rear_pillar_to_diagonal_8dof', 'anterior_step_to_diagonal_8dof', 'spine_3syn', 'neck_3dof', 'arms_0nm_or_outrigger_8dof')
 def _validate_params(self, merged: dict) -> None:
  _chk_step_p(merged, self.SUPPORTED_ASSIST_MODES)
  if float(merged['tripod_dwell_req_s']) < 0.2:
   raise ValueError('D2-NO-GO VIOLATION: tripod_dwell_req_s < 0.20 s!')
  if not 0.0 <= float(merged['settle_dwell_s']) <= 2.2:
   raise ValueError('D2-NO-GO VIOLATION: settle_dwell_s outside [0.0, 2.20] s!')
  if not 0.48 <= float(merged['exit_front_load_share']) <= 0.86:
   raise ValueError('D2-NO-GO VIOLATION: exit_front_load_share outside [0.48, 0.86]!')
 def start(self, ctx: dict, q_now: dict=None, bal_now=None, organism=None) -> None:
  (ctx['step_open_state'], ctx['step_open_audit']) = ({'init': False}, {})
 def _eval_p2_front_spindles(self, os_d: dict, q: dict, qd: dict, u1: float, u2: float, dt: float) -> dict:
  (sw, ql) = (os_d['sw'], os_d['q_latch'])
  kl = float(ql[f'knee_{sw}_rx'])
  yw_f = abs(float(os_d.get('al_st0', 0.0))) > 0.08
  kd_des = max(0.125, kl - ((0.041 if yw_f else 0.036) * u1 + (0.034 if yw_f else 0.022) * u2))
  dk = kd_des - kl
  raw = {f'hip_{sw}_rx': (float(ql[f'hip_{sw}_rx']) - 0.5 * dk, 44.0, 4.5), f'hip_{sw}_ry': (float(ql[f'hip_{sw}_ry']), 38.0, 4.0), f'hip_{sw}_rz': (float(ql[f'hip_{sw}_rz']), 22.0, 2.4), f'knee_{sw}_rx': (kd_des, 32.0 + 12.0 * u1, 3.8), f'ankle_{sw}_rx': (float(ql[f'ankle_{sw}_rx']) - 0.5 * dk, 16.0, 1.8), f'ankle_{sw}_ry': (float(ql[f'ankle_{sw}_ry']), 15.0, 1.6), f'ankle_{sw}_rz': (float(ql[f'ankle_{sw}_rz']), 12.0, 1.2), f'mtp_{sw}_rx': (float(ql[f'mtp_{sw}_rx']), 8.0, 0.7)}
  for (k, (qd_t, kp_t, kd_t)) in raw.items():
   if k not in os_d['p2_sp']:
    os_d['p2_sp'][k] = {'q_des': float(ql.get(k, qd_t)), 'kp': kp_t, 'kd': kd_t, 'ff': 0.0}
  return step_spinal_spindle_bank(os_d['p2_sp'], raw, q, qd, init_tau=None, gamma=10.0 / 24.0, dt=dt)
 def step(self, organism, timeline, ctx: dict, spine_servo: Servo_PlumbedSpineAndNeck, pillar_servo: Servo_UnipedalSphericalPillar, arm_servo=None):
  if 'step_open_state' not in ctx:
   self.start(ctx, organism=organism)
  p = self._params
  (bal, soles, prop) = (organism.get_balance_loss(), organism.get_sole_sense(), organism.get_proprioception())
  (q, qd, dt) = (prop.qpos, prop.qvel, float(ctx['dt']))
  if not ctx['step_open_state'].get('init'):
   req = str(p['step_side'])
   if req in ('L', 'R'):
    sw = req
   elif hasattr(organism, 'resolve_tactile_feeler_foot'):
    sw = organism.resolve_tactile_feeler_foot('auto')['feeler_side']
   else:
    sw = 'L'
   st = 'R' if sw == 'L' else 'L'
   w_tot = float(ctx.get('w_tot', 588.6))
   am = str(p['assist_mode'])
   arm_on = _arm_en(am, organism, ctx)
   arm_i = Servo_BilateralArmBalanceOutrigger(pole_mode='unipedal', target_abduction_rad=1.1, load_frac_start=0.68, return_touch_stow_gate_n=999.0) if arm_on else None
   if arm_i is not None:
    arm_i.reset_state(ctx, q)
   ip0 = p['include_p0_tare']
   cal_ok = bool(ctx.get('p0_actively_calibrated', False))
   do_p0 = ip0 is True
   a_p0 = Atom_QuietBipedalReset(phase_label='P0_quiet_parallel_tare', min_dwell_s=0.95 if st == 'L' else 0.9, capture_p0_baseline=not cal_ok)
   a_probe = Atom_UnipedalAnteriorStepProbe(probe_side=sw, assist_mode=am, return_to_parallel=False, include_entry_shift=p['include_entry_shift'], target_step_m=float(p['step_length_m']), target_lateral_lane_m=float(p['lateral_lane_m']), tripod_dwell_req_s=float(p['tripod_dwell_req_s']), shift_duration_s=float(p['open_shift_duration_s']))
   if do_p0:
    a_p0.start(ctx, q, bal, organism=organism)
   else:
    a_probe.start(ctx, q, bal, organism=organism)
   ctx['step_open_state'] = {'init': True, 'st': st, 'sw': sw, 'w_tot': w_tot, 'arm_on': arm_on, 'arm_i': arm_i, 'a_p0': a_p0, 'a_probe': a_probe, 'a_p3': None, 'st_d': None, 'stage': 'P0' if do_p0 else 'P1', 't_stage': 0.0, 'cx0': 0.016, 'cy0': -0.042, 'k0_st': 0.165, 'q_latch': {}, 'p2_sp': {}, 'p3_reset_done': False}
   ctx['step_open_audit'] = {'stance_side': st, 'step_side': sw, 'exit_front_load_share': float(p['exit_front_load_share']), 'p2_reached': False, 'completed_all': False, 'handover_front_n': 0.0, 'p2_min_rear_heel_n': 999.0, 'min_front_knee_rad': 9.9, 'peak_strain_04': 0.0, 'final_front_share': 0.0, 'final_rear_sole_n': 0.0, 'final_force_diff_n': 999.0}
  (os_d, oa) = (ctx['step_open_state'], ctx['step_open_audit'])
  (st, sw, w_tot) = (os_d['st'], os_d['sw'], os_d['w_tot'])
  fn_f = float(soles.left_n if sw == 'L' else soles.right_n)
  fn_r = float(soles.right_n if sw == 'L' else soles.left_n)
  oa['peak_strain_04'] = max(float(oa['peak_strain_04']), float(prop.peak_strain))
  (stg, done) = (os_d['stage'], False)
  if stg == 'P0':
   (cmd, exp_s, rel_z, ph_lbl, s_done) = os_d['a_p0'].step(organism, timeline, ctx, spine_servo, pillar_servo)
   if s_done:
    if os_d['arm_i'] is not None and os_d['arm_on']:
     os_d['arm_i'].reset_state(ctx, q_now=q)
    os_d['a_probe'].start(ctx, q, bal, organism=organism)
    (os_d['stage'], os_d['t_stage']) = ('P1', 0.0)
  elif stg == 'P1':
   (cmd, exp_s, rel_z, ph_lbl, s_done) = os_d['a_probe'].step(organism, timeline, ctx, spine_servo, pillar_servo, arm_servo=os_d['arm_i'])
   if s_done:
    ho = dict(ctx.get('handoff') or {})
    cst = bal.com_rel_right_xy if st == 'R' else bal.com_rel_left_xy
    (os_d['cx0'], os_d['cy0']) = (float(cst[0]), clamp(float(cst[1]), -0.058, -0.036))
    os_d['k0_st'] = float(ho.get('k0_stance_rad', q[f'knee_{st}_rx']))
    sp_h = ho.get('spindle_q_des') or {}
    os_d['q_latch'] = {sfx.replace('X', sw): float(sp_h.get(sfx.replace('X', sw), q[sfx.replace('X', sw)])) for sfx in ('hip_X_rx', 'hip_X_ry', 'hip_X_rz', 'knee_X_rx', 'ankle_X_rx', 'ankle_X_ry', 'ankle_X_rz', 'mtp_X_rx')}
    os_d['al_st0'] = compute_ego_foot_rel_pelvis_yaw(bal, q, st)
    os_d['p2_sp'] = {}
    (os_d['stage'], os_d['t_stage']) = ('P2', 0.0)
  elif stg == 'P2':
   update_ego_velocities(ctx, bal, q, soles)
   os_d['t_stage'] += dt
   dt_b = os_d['t_stage']
   ph_lbl = 'P2_dual_embodied_glide_bridge'
   oa['min_front_knee_rad'] = min(float(oa['min_front_knee_rad']), float(q[f'knee_{sw}_rx']))
   rh = float(soles.pads_n.get(f'heel_{st}', 0.0))
   fh = float(soles.pads_n.get(f'heel_{sw}', 0.0))
   fb = float(soles.pads_n.get(f'ball_{sw}', 0.0))
   clr_f = float(prop.ego_clearance_left_m if sw == 'L' else prop.ego_clearance_right_m)
   oa['p2_min_rear_heel_n'] = min(float(oa['p2_min_rear_heel_n']), rh)
   t_u1 = max(0.75, float(p['glide_bridge_duration_s']))
   u1 = min_jerk_unit(dt_b / t_u1)
   u2 = min_jerk_unit((dt_b - t_u1) / 1.15) if dt_b > t_u1 else 0.0
   lat = 1.0 if st == 'R' else -1.0
   yw_p2 = abs(float(os_d.get('al_st0', 0.0))) > 0.08
   xg = clamp(os_d['cx0'] + u1 * (lat * 0.05 - os_d['cx0']), -0.052, 0.052)
   yg = os_d['cy0'] + u1 * (-0.074 - os_d['cy0']) + u2 * (-0.016 if yw_p2 else -0.014)
   k0_p2 = os_d['k0_st'] + (0.046 if yw_p2 else 0.038) * u1 + (0.04 if yw_p2 else 0.022) * u2
   pry_p2 = lat * (0.004 * u1 + 0.006 * u2) if yw_p2 else 0.0
   sw_ov = self._eval_p2_front_spindles(os_d, q, qd, u1, u2, dt)
   sp_cmd = spine_servo.step_spine(organism, bal_s=bal, prop_s=prop, ctx=ctx)
   (pil_m, _) = pillar_servo.step_pillar(organism, bal_s=bal, soles_s=soles, prop_s=prop, ctx=ctx, stance_side=st, x_goal=xg, y_goal=yg, pry_ref=pry_p2, k0_st=k0_p2, sw_cmd=sw_ov, blend=1.0, base_cmd={**sp_cmd, **sw_ov})
   cmd = dict(pil_m)
   rel_z = [f'leg_{sw}_tactile_feeler'] if fn_f < 22.0 else []
   if os_d['arm_i'] is not None and os_d['arm_on']:
    (cmd, rel_z, _) = os_d['arm_i'].step_outrigger(organism, ctx=ctx, stance_side=st, phase=ph_lbl, base_cmd=cmd, relaxed_zones=rel_z, is_stowing_override=False, anterior_pitch_trim_nm=-1.12)
   else:
    rel_z = rel_z + ['arms_L_R_0Nm']
   exp_s = (round(fn_f, 1), round(w_tot - fn_f, 1)) if st == 'R' else (round(w_tot - fn_f, 1), round(fn_f, 1))
   if fn_f >= 88.0 and rh >= 25.0 and (clr_f <= 0.0022) and (fh >= 1.0) and (fb >= 10.0):
    (oa['p2_reached'], oa['handover_front_n']) = (True, fn_f)
    ctx['handoff']['last_cmd_nm'] = dict(cmd)
    wf = float(p['exit_front_load_share'])
    sdw = float(p['settle_dwell_s'])
    if wf <= 0.55 and sdw >= 0.15:
     a_p3 = Atom_QuietBipedalReset(phase_label='P3_diagonal_sprung_settle', min_dwell_s=max(0.2, sdw), capture_p0_baseline=False, re_tare_from_current=True, is_final_stand=False, max_force_diff_n=45.0, max_com_x_m=0.028)
     a_p3.start(ctx, q, bal, organism=organism)
     (os_d['a_p3'], os_d['p3_reset_done'], os_d['stage'], os_d['t_stage']) = (a_p3, False, 'P3_SETTLE', 0.0)
    else:
     wf_eff = max(0.58, wf) if wf <= 0.55 else wf
     t_gl = clamp(max(0.45, sdw), 0.45, 1.95) if wf <= 0.55 else None
     os_d['st_d'] = init_2d_diagonal_suspension_state(ctx, organism, q, bal, retare=True, target_front_share=wf_eff, glide_duration_s=t_gl)
     (os_d['stage'], os_d['t_stage']) = ('P3_FEED', 0.0)
  elif stg == 'P3_SETTLE':
   oa['min_front_knee_rad'] = min(float(oa['min_front_knee_rad']), float(q[f'knee_{sw}_rx']))
   (cmd, exp_s, rel_z, ph_lbl, s_done) = os_d['a_p3'].step(organism, timeline, ctx, spine_servo, pillar_servo)
   if s_done:
    os_d['p3_reset_done'] = True
   stow_ov = True if bool(p['stow_arms_at_exit']) else False
   if os_d['arm_i'] is not None and os_d['arm_on']:
    (cmd, rel_z, _) = os_d['arm_i'].step_outrigger(organism, ctx=ctx, stance_side=st, phase=ph_lbl, base_cmd=cmd, relaxed_zones=rel_z, is_stowing_override=stow_ov, anterior_pitch_trim_nm=0.0)
   abd_now = max(abs(float(q.get('sh_L_ry', 0.0))), abs(float(q.get('sh_R_ry', 0.0))))
   arms_ok = not os_d['arm_on'] or not bool(p['stow_arms_at_exit']) or abd_now <= 0.28
   if os_d['p3_reset_done'] and arms_ok:
    (oa['completed_all'], done) = (True, True)
  else:
   update_ego_velocities(ctx, bal, q, soles)
   os_d['t_stage'] += dt
   ph_lbl = 'P3_diagonal_2d_feeder'
   oa['min_front_knee_rad'] = min(float(oa['min_front_knee_rad']), float(q[f'knee_{sw}_rx']))
   st_d = os_d['st_d']
   cmd = compute_2d_diagonal_bipedal_suspension_cmd(organism, bal, soles, prop, ctx, st_d, spine_servo=spine_servo)
   st_stat = evaluate_2d_diagonal_bridge_status(bal, soles, prop, ctx, st_d)
   rel_z = []
   stow_ov = True if bool(p['stow_arms_at_exit']) else False
   if os_d['arm_i'] is not None and os_d['arm_on']:
    (cmd, rel_z, _) = os_d['arm_i'].step_outrigger(organism, ctx=ctx, stance_side=sw, phase='hold', base_cmd=cmd, relaxed_zones=rel_z, is_stowing_override=stow_ov, anterior_pitch_trim_nm=-0.45)
   else:
    rel_z = ['arms_L_R_0Nm']
   wf_t = float(st_d.get('target_front_share', 0.58))
   exp_s = (round(wf_t * w_tot, 1), round((1.0 - wf_t) * w_tot, 1)) if sw == 'L' else (round((1.0 - wf_t) * w_tot, 1), round(wf_t * w_tot, 1))
   if st_stat['bridge_converged'] or (os_d['t_stage'] >= float(st_d['T_glide']) + 0.35 and fn_f >= 180.0 and (fn_r >= 30.0)):
    ctx['prev_bipedal_cmd'] = dict(cmd)
    (oa['completed_all'], done) = (True, True)
  tot_n = max(float(soles.total_n), 200.0)
  oa['final_front_share'] = fn_f / tot_n
  oa['final_rear_sole_n'] = fn_r
  oa['final_force_diff_n'] = abs(fn_f - fn_r)
  if done:
   ctx['last_step_open_side'] = sw
  w_arm_n = float(ctx.get('arm_outrigger', {}).get('w_arm', 0.0))
  ctx['last_track_4'] = build_track_4_frame_record(ph_lbl, _t4_blks(f'Atom_BarefootAnteriorStepOpen({sw})', st, os_d['arm_on'] and w_arm_n > 0.001), _SUB_REG, cmd, cmd, prop, soles, {'stage': os_d['stage'], 'fn_front_n': round(fn_f, 1), 'fn_rear_n': round(fn_r, 1)})
  return (cmd, exp_s, rel_z, ph_lbl, done)
def summarize_step_advance_audit(ctx: dict) -> dict:
 a = ctx.get('step_advance_audit') or {}
 oa = summarize_step_open_audit(ctx)
 ca = summarize_step_close_audit(ctx)
 fin_dy = float(a.get('final_parallel_dy_m', 9.9))
 fin_dx = float(a.get('final_parallel_dx_m', 0.175))
 fin_diff = float(a.get('final_force_diff_n', 999.0))
 net_adv = float(ca.get('net_forward_step_m', 0.0))
 g = {'gate_beat1_step_open_and_flat_heel': bool(oa.get('gate_p2_capture_basin_88n_reached', False)) and bool(oa.get('gate_p2_flat_rear_heel_preserved', False)), 'gate_beat2_lighthouse_pull_up_ge_8cm': bool(ca.get('all_step_close_gates_pass', False)) and net_adv >= 0.08, 'gate_final_advanced_parallel_stand': bool(a.get('completed_all', False)) and fin_dy <= 0.065 and (0.115 <= fin_dx <= 0.255) and (fin_diff <= 38.0), 'gate_strain_below_095': float(a.get('peak_strain_04', 1.0)) < 0.95}
 od = ctx.get('ego_odometry') or {}
 return {'primary_qualia': 'FEEL_PLANTAR_FULL_SOLE_TRIPOD_FLUSH_001', 'secondary_qualia': 'FEEL_PLANTAR_DIAGONAL_ROLL_TRANSFER_001', 'lead_step_side': a.get('lead_side', 'L'), 'trailing_close_side': a.get('trail_side', 'R'), 'steps_completed_in_ctx': int(ctx.get('bipedal_steps_completed', 0)), 'euclidean_step_chord_m': round(float(a.get('euclidean_step_chord_m', 0.0)), 5), 'euclidean_ego_distance_m': round(float(od.get('euclidean_ego_distance_m', 0.0)), 5), 'beat1_open_dy_m': oa.get('probed_dy_m', 0.0), 'beat1_open_dx_m': oa.get('probed_dx_m', 0.0), 'beat1_min_rear_heel_n': oa.get('p2_min_rear_heel_n', 0.0), 'midpoint_diagonal_dy_m': round(float(a.get('midpoint_dy_m', 0.0)), 4), 'beat2_net_close_advance_m': round(net_adv, 4), 'final_parallel_dy_m': round(fin_dy, 4), 'final_parallel_dx_m': round(fin_dx, 4), 'final_force_diff_n': round(fin_diff, 2), **g, 'all_step_advance_gates_pass': all(g.values())}
class Atom_BipedalStepAdvance(ReadOnlySubconsciousBlock):
 (CLASS_ID, INHERITANCE_LAYER, MOTION_MATURITY, MORPHOLOGY_MATURITY) = ('Atom_BipedalStepAdvance', 'Human', 'invariante_multi_move', 'kandidat_1_body')
 QUALIA_IDS = ('FEEL_PLANTAR_FULL_SOLE_TRIPOD_FLUSH_001', 'FEEL_PLANTAR_DIAGONAL_ROLL_TRANSFER_001')
 SUPPORTED_ASSIST_MODES = ('auto_economy', 'economy_arm_outrigger', 'pure_minimal')
 DEFAULT_PARAMS = {'step_side': 'auto', 'assist_mode': 'auto_economy', 'step_length_m': 0.16, 'lateral_lane_m': 0.176, 'checkpoint_dwell_s': 0.85, 'open_shift_duration_s': 2.05, 'shift_duration_s': 3.3, 'swing_pull_duration_s': 1.7, 'tripod_open_dwell_s': 0.55, 'tripod_close_dwell_s': 0.2, 'chain_continuation': False}
 DOF_SIGNATURE = ('legs_bilateral_stepping_16dof', 'spine_3syn', 'neck_3dof', 'arms_0nm_or_outrigger_8dof')
 def _validate_params(self, merged: dict) -> None:
  _chk_step_p(merged, self.SUPPORTED_ASSIST_MODES)
  cdw_v = merged['checkpoint_dwell_s']
  if cdw_v != 'auto_courage' and (not 0.0 <= float(cdw_v) <= 2.2):
   raise ValueError('D2-NO-GO VIOLATION: checkpoint_dwell_s outside [0.0, 2.20] s (or auto_courage)!')
  if float(merged['tripod_open_dwell_s']) < 0.2 or float(merged['tripod_close_dwell_s']) < 0.12:
   raise ValueError('D2-NO-GO VIOLATION: tripod dwell below tactile safety floor!')
  if not 1.8 <= float(merged['shift_duration_s']) <= 4.2:
   raise ValueError('D2-NO-GO VIOLATION: shift_duration_s outside [1.80, 4.20] s!')
 def start(self, ctx: dict, q_now: dict=None, bal_now=None, organism=None) -> None:
  (ctx['step_advance_state'], ctx['step_advance_audit']) = ({'init': False}, {})
 def step(self, organism, timeline, ctx: dict, spine_servo: Servo_PlumbedSpineAndNeck, pillar_servo: Servo_UnipedalSphericalPillar, arm_servo=None):
  if 'step_advance_state' not in ctx:
   self.start(ctx, organism=organism)
  p = self._params
  (bal, soles, prop) = (organism.get_balance_loss(), organism.get_sole_sense(), organism.get_proprioception())
  q = prop.qpos
  if not ctx['step_advance_state'].get('init'):
   req = str(p['step_side'])
   if req in ('L', 'R'):
    lead = req
   else:
    prev_lead = ctx.get('last_step_lead_side')
    if prev_lead in ('L', 'R'):
     lead = 'R' if prev_lead == 'L' else 'L'
    elif hasattr(organism, 'resolve_tactile_feeler_foot'):
     lead = organism.resolve_tactile_feeler_foot('auto')['feeler_side']
    else:
     lead = 'L'
   trail = 'R' if lead == 'L' else 'L'
   cdw = resolve_courage_checkpoint_dwell_s(p['checkpoint_dwell_s'], ctx=ctx, fallback_s=0.85)
   fluent = cdw < 0.35
   stow_mid = not fluent
   chain_c = bool(p['chain_continuation'])
   reset_step_euclidean_odometry_window(ctx, nominal_lane_m=float(p['lateral_lane_m']))
   a_open = Atom_BarefootAnteriorStepOpen(step_side=lead, assist_mode=str(p['assist_mode']), include_p0_tare='auto', include_entry_shift='auto', step_length_m=float(p['step_length_m']), lateral_lane_m=float(p['lateral_lane_m']), tripod_dwell_req_s=float(p['tripod_open_dwell_s']), open_shift_duration_s=float(p['open_shift_duration_s']), settle_dwell_s=max(0.08, cdw) if fluent else cdw, exit_front_load_share=0.58 if fluent else 0.5, stow_arms_at_exit=stow_mid)
   a_close = Atom_StepCloseToLighthouse(lighthouse_side=lead, assist_mode=str(p['assist_mode']), shift_duration_s=float(p['shift_duration_s']), swing_pull_duration_s=float(p['swing_pull_duration_s']), tripod_dwell_req_s=float(p['tripod_close_dwell_s']), target_lateral_span_m=float(p['lateral_lane_m']), final_stand_dwell_s=0.3 if chain_c else 0.85, skip_p0_tare=fluent, stow_arms_at_end=True)
   a_open.start(ctx, q, bal, organism=organism)
   ctx['step_advance_state'] = {'init': True, 'lead': lead, 'trail': trail, 'a_open': a_open, 'a_close': a_close, 'beat': 1, 'step_counted': False}
   ctx['step_advance_audit'] = {'lead_side': lead, 'trail_side': trail, 'midpoint_dy_m': 0.0, 'euclidean_step_chord_m': 0.0, 'peak_strain_04': 0.0, 'completed_all': False, 'final_parallel_dy_m': 9.9, 'final_parallel_dx_m': 0.175, 'final_force_diff_n': 999.0}
  (sa_s, sa_a) = (ctx['step_advance_state'], ctx['step_advance_audit'])
  sa_a['peak_strain_04'] = max(float(sa_a['peak_strain_04']), float(prop.peak_strain))
  sample_step_euclidean_odometry(ctx, prop, soles)
  done = False
  if sa_s['beat'] == 1:
   (cmd, exp_s, rel_z, ph_lbl, b1_done) = sa_s['a_open'].step(organism, timeline, ctx, spine_servo, pillar_servo, arm_servo=arm_servo)
   if b1_done:
    (dx_rl, dy_rl) = read_right_rel_left_xy(prop)
    sa_a['midpoint_dy_m'] = abs(dy_rl)
    sa_s['a_close'].start(ctx, q, bal, organism=organism)
    sa_s['beat'] = 2
  else:
   (cmd, exp_s, rel_z, ph_lbl, b2_done) = sa_s['a_close'].step(organism, timeline, ctx, spine_servo, pillar_servo, arm_servo=arm_servo)
   if b2_done:
    (sa_a['completed_all'], done) = (True, True)
    if not bool(sa_s.get('step_counted', False)):
     sa_s['step_counted'] = True
     ctx['last_step_lead_side'] = sa_s['lead']
     ctx['bipedal_steps_completed'] = int(ctx.get('bipedal_steps_completed', 0)) + 1
     od_rec = commit_step_euclidean_odometry(ctx, prop, sa_s['lead'], nominal_lane_m=float(p['lateral_lane_m']))
     sa_a['euclidean_step_chord_m'] = float(od_rec.get('chord_m', 0.0))
  (dx_end, dy_end) = read_right_rel_left_xy(prop)
  (sa_a['final_parallel_dx_m'], sa_a['final_parallel_dy_m']) = (abs(dx_end), abs(dy_end))
  sa_a['final_force_diff_n'] = abs(float(soles.left_n) - float(soles.right_n))
  t4 = ctx.get('last_track_4')
  if isinstance(t4, dict):
   blks = list(t4.get('active_subconscious_blocks') or [])
   tag = f"Atom_BipedalStepAdvance({sa_s['lead']})"
   if tag not in blks:
    t4['active_subconscious_blocks'] = blks + [tag]
  return (cmd, exp_s, rel_z, ph_lbl, done)
