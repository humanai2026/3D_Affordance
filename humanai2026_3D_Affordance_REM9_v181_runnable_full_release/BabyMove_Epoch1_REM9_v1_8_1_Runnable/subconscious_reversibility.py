# -*- coding: utf-8 -*-
# subconscious_reversibility.py v1.8.1 (SWM-7 REM-9 Round-2: 200 Hz Reversibility, Courage, Fear & LLM Causal Bridge)
import math
from subconscious_core import ReadOnlySubconsciousBlock, clamp

SUBCONSCIOUS_REVERSIBILITY_VERSION = '1.8.1'
_MAX_LEDGER_ENTRIES = 28


def build_courage_corridor(registered_classes: tuple = ()) -> dict:
 reg = set(registered_classes or ())
 has_step_open = 'Atom_BarefootAnteriorStepOpen' in reg or 'Atom_BipedalStepAdvance' in reg
 has_rev_lunge = 'Atom_UnipedalPosteriorLungeHeelOff' in reg
 has_squat = 'Atom_BilateralBarefootSquat' in reg
 has_ball_clutch = 'Atom_BilateralPlantarClutchSquat' in reg
 min_dwell = 0.12 if (has_ball_clutch and has_step_open) else (0.35 if has_step_open else 0.85)
 return {
  'law_id': 'SWM-REVERSIBILITY-COURAGE-001',
  'ball_fulcrum_2d_mastered': bool(has_ball_clutch),
  'anterior_step_catch_mastered': bool(has_step_open),
  'posterior_lunge_catch_mastered': bool(has_rev_lunge),
  'bilateral_squat_mastered': bool(has_squat),
  'earned_min_checkpoint_dwell_s': round(min_dwell, 3),
  'cautious_default_checkpoint_dwell_s': 0.85,
  'dorsal_mtp_heel_lock_n': 300.0,
  'curiosity_target_fear_band': [0.60, 0.85],
  'reversible_clutch_back_threshold': 0.85,
  'subpelvic_sweet_spot_calibration': {
   'dq_ank_over_dq_knee_ratio': 1.86,
   'toe_whisker_heel_gate_n': 32.0,
   'ball_jacobian_taper_heel_n': 12.0,
   'min_pelvis_pitch_authority_nm': 45.0,
   'countersteer_reground_law': 'u_com_squared_com_first',
   'provenance_note': 'Awaiting post-REM-9 W0 active core bracing for 0.0 N airborne Gate-9 mastery',
  },
 }


def init_reversibility_context(organism=None, registered_classes: tuple = ()) -> dict:
 corridor = build_courage_corridor(registered_classes)
 return {
  'schema_version': 'swm-7-reversibility-character-v1.8.1',
  'active_servo': 'Servo_SubconsciousReversibilityAppraisal',
  'sim_t_s': 0.0,
  'appraised_ticks_200hz': 0,
  'phase': 'init',
  'topology': 'parallel_tripod',
  'character_mode': 'calm_mastered_interior',
  'jacobian_regime': 'full_3joint_grounded',
  'dorsal_mtp_locked_by_heel_load': True,
  'local_fulcrum_margin_mm': 52.0,
  'counter_impulse_reserve_mm': 16.0,
  'escape_stair_reserve_mm': 145.0 if corridor['anterior_step_catch_mastered'] else 0.0,
  'global_viability_margin_mm': 213.0 if corridor['anterior_step_catch_mastered'] else 68.0,
  'local_fulcrum_fear': 0.0,
  'fear_level': 0.0,
  'escape_relief_factor': 0.28 if corridor['anterior_step_catch_mastered'] else 1.0,
  'dominant_channel': 'cp',
  'fear_channels': {'cp': 0.0, 'toe_unloaded': 0.0, 'lat': 0.0, 'hat': 0.0},
  'available_escape_stairs': (
   ['Atom_BarefootAnteriorStepOpen'] if corridor['anterior_step_catch_mastered'] else []
  ) + (['Atom_UnipedalPosteriorLungeHeelOff'] if corridor['posterior_lunge_catch_mastered'] else []),
  'locked_escape_stairs': {},
  'recommended_escape_primitive': 'Atom_BarefootAnteriorStepOpen' if corridor['anterior_step_catch_mastered'] else 'in_place_ankle_brake',
  'courage_corridor': corridor,
  'peak_local_fear_snapshot': None,
  'peak_organism_fear_snapshot': None,
  'courage_appraisal_ledger': [],
  '_last_logged_mode': None,
  '_last_step_counter': -1,
 }


def resolve_courage_checkpoint_dwell_s(requested_dwell, ctx: dict = None, fallback_s: float = 0.85) -> float:
 if isinstance(requested_dwell, str):
  if requested_dwell == 'auto_courage':
   rev = (ctx or {}).get('reversibility') if isinstance(ctx, dict) else None
   cor = (rev or {}).get('courage_corridor') if isinstance(rev, dict) else None
   if isinstance(cor, dict) and 'earned_min_checkpoint_dwell_s' in cor:
    return float(cor['earned_min_checkpoint_dwell_s'])
   return 0.12
  raise ValueError(f"Unsupported checkpoint_dwell_s string mode: {requested_dwell!r}")
 return float(requested_dwell if requested_dwell is not None else fallback_s)


def summarize_reversibility_audit(ctx: dict) -> dict:
 rev = (ctx or {}).get('reversibility') or {}
 pk_loc = rev.get('peak_local_fear_snapshot') or {}
 pk_org = rev.get('peak_organism_fear_snapshot') or {}
 cor = rev.get('courage_corridor') or {}
 led = rev.get('courage_appraisal_ledger') or []
 return {
  'appraised_ticks_200hz': int(rev.get('appraised_ticks_200hz', 0)),
  'final_topology': rev.get('topology', 'unknown'),
  'final_character_mode': rev.get('character_mode', 'unknown'),
  'final_local_margin_mm': rev.get('local_fulcrum_margin_mm', 0.0),
  'final_global_margin_mm': rev.get('global_viability_margin_mm', 0.0),
  'peak_local_fulcrum_fear': round(float(pk_loc.get('local_fulcrum_fear', 0.0)), 4),
  'peak_organism_fear': round(float(pk_org.get('fear_level', 0.0)), 4),
  'peak_dominant_channel': pk_org.get('dominant_channel', 'none'),
  'ball_fulcrum_2d_mastered': bool(cor.get('ball_fulcrum_2d_mastered', False)),
  'earned_min_checkpoint_dwell_s': float(cor.get('earned_min_checkpoint_dwell_s', 0.85)),
  'ledger_milestone_count': len(led),
 }


class Servo_SubconsciousReversibilityAppraisal(ReadOnlySubconsciousBlock):
 (CLASS_ID, INHERITANCE_LAYER, MOTION_MATURITY, MORPHOLOGY_MATURITY) = (
  'Servo_SubconsciousReversibilityAppraisal', 'Hannah', 'invariante_multi_move', 'kandidat_1_body'
 )
 DOF_SIGNATURE = ()
 DEFAULT_PARAMS = {
  'toe_whisker_heel_gate_n': 32.0,
  'ball_jacobian_taper_heel_n': 12.0,
  'dorsal_mtp_heel_lock_n': 300.0,
  'curiosity_target_fear_min': 0.60,
  'curiosity_target_fear_max': 0.85,
  'clutch_back_fear_threshold': 0.85,
  'tau_fear_up_s': 0.045,
  'tau_fear_down_s': 0.240,
  'step_escape_knee_lock_rad': 0.42,
  'anterior_step_capture_reserve_mm': 145.0,
  'posterior_lunge_capture_reserve_mm': 155.0,
  'heel_reground_clutch_reserve_mm': 20.0,
 }

 def _validate_params(self, merged: dict) -> None:
  if not 8.0 <= float(merged['toe_whisker_heel_gate_n']) <= 85.0:
   raise ValueError('D2-NO-GO VIOLATION: toe_whisker_heel_gate_n outside [8.0, 85.0] N!')
  if not 3.0 <= float(merged['ball_jacobian_taper_heel_n']) <= 35.0:
   raise ValueError('D2-NO-GO VIOLATION: ball_jacobian_taper_heel_n outside [3.0, 35.0] N!')
  if not (0.20 <= float(merged['curiosity_target_fear_min']) < float(merged['curiosity_target_fear_max']) <= 0.98):
   raise ValueError('D2-NO-GO VIOLATION: invalid curiosity_target_fear band!')
  if not 0.50 <= float(merged['clutch_back_fear_threshold']) <= 1.0:
   raise ValueError('D2-NO-GO VIOLATION: clutch_back_fear_threshold outside [0.50, 1.0]!')

 def start(self, ctx: dict, organism=None, registered_classes: tuple = ()) -> dict:
  rev = init_reversibility_context(organism=organism, registered_classes=registered_classes)
  if isinstance(ctx, dict):
   ctx['reversibility'] = rev
  return rev

 def _evaluate_core(self, bal, soles, prop, ctx: dict, phase: str, dt_eval: float, registered_classes: tuple = ()) -> dict:
  p = self._params
  rev = ctx.get('reversibility') if isinstance(ctx, dict) else None
  if not isinstance(rev, dict) or 'courage_corridor' not in rev:
   rev = init_reversibility_context(registered_classes=registered_classes)
   if isinstance(ctx, dict):
    ctx['reversibility'] = rev
  elif registered_classes and (not rev['courage_corridor'].get('anterior_step_catch_mastered')) and ('Atom_BarefootAnteriorStepOpen' in registered_classes):
   rev['courage_corridor'] = build_courage_corridor(registered_classes)

  cor = rev['courage_corridor']
  q = prop.qpos
  w_tot = float((ctx or {}).get('w_tot', 588.6))
  w0 = float((ctx or {}).get('w0', 3.2924))
  hands_occ = bool((ctx or {}).get('hands_occupied', False))
  (ln, rn, tot_n) = (float(soles.left_n), float(soles.right_n), max(1.0, float(soles.total_n)))
  (min_sn, max_sn) = (min(ln, rn), max(ln, rn))
  pads = soles.pads_n or {}
  pp = getattr(soles, 'plantar_pads_n', None) or pads
  (hl_l, hl_r) = (float(pp.get('heel_L', pads.get('heel_L', 0.0))), float(pp.get('heel_R', pads.get('heel_R', 0.0))))
  (heel_mean, heel_min, heel_max) = (0.5 * (hl_l + hl_r), min(hl_l, hl_r), max(hl_l, hl_r))
  toe_n = float(pp.get('hallux_L', 0.0)) + float(pp.get('toes_L', 0.0)) + float(pp.get('hallux_R', 0.0)) + float(pp.get('toes_R', 0.0))
  toe_share = toe_n / tot_n
  (k_l, k_r) = (float(q.get('knee_L_rx', 0.0)), float(q.get('knee_R_rx', 0.0)))
  k_mean = 0.5 * (k_l + k_r)
  (dx_lr, dy_lr) = (abs(float(prop.left_rel_right_xy_m[0])), float(prop.left_rel_right_xy_m[1]))
  clr_max = max(float(prop.ego_clearance_left_m), float(prop.ego_clearance_right_m))
  ank_ry_abs = max(abs(float(q.get('ankle_L_ry', 0.0))), abs(float(q.get('ankle_R_ry', 0.0))))

  vm = ((ctx or {}).get('vel_rel') or {}).get('mid')
  (vx_m, vy_m) = (float(vm[0]), float(vm[1])) if vm is not None else (float(bal.com_vel_xy[0]), float(bal.com_vel_xy[1]))
  (cx_m, cy_m) = (float(bal.com_rel_midfoot_xy[0]), float(bal.com_rel_midfoot_xy[1]))
  (x_cp_m, y_cp_m) = (cx_m + vx_m / max(w0, 1.0), cy_m + vy_m / max(w0, 1.0))

  # 1. Classify 1st-person contact/posture topology & Stage-0 local fulcrum margin
  k_lock = float(p['step_escape_knee_lock_rad'])
  is_par_fp = abs(dy_lr) <= 0.075
  is_uni = min_sn < 0.16 * w_tot and max_sn >= 0.70 * w_tot
  is_deep_sq = is_par_fp and (min_sn >= 0.30 * w_tot) and (k_l >= k_lock and k_r >= k_lock)
  outer_lat_m = 0.065
  if is_uni:
   st_s = 'R' if rn >= ln else 'L'
   med_sgn = 1.0 if st_s == 'R' else -1.0
   cst = bal.com_rel_right_xy if st_s == 'R' else bal.com_rel_left_xy
   vst = (((ctx or {}).get('vel_rel') or {}).get(st_s)) or (vx_m, vy_m)
   (x_cp_st, y_cp_st) = (float(cst[0]) + float(vst[0]) / max(w0, 1.0), float(cst[1]) + float(vst[1]) / max(w0, 1.0))
   topology = 'unipedal_pillar'
   sag_m = min(y_cp_st - (-0.118), 0.018 - y_cp_st)
   lat_m = 0.053 - abs(x_cp_st)
   outer_lat_m = 0.038 - max(0.0, -med_sgn * x_cp_st)
  elif is_deep_sq or (is_par_fp and min_sn >= 0.30 * w_tot and (k_mean >= 0.34 or heel_mean < 42.0)):
   if heel_max < 1.0 and tot_n >= 0.75 * w_tot:
    topology = 'subpelvic_airborne_hover'
   elif heel_mean <= 42.0:
    topology = 'squat_plantar_clutch_ball'
   else:
    topology = 'bilateral_squat_tripod'
   y_ant_edge = -0.1065 - 0.0035 * clamp(heel_mean / 45.0, 0.0, 1.0)
   y_post_edge = 0.016 if heel_mean >= 18.0 else (-0.068 + 0.0020 * heel_mean)
   sag_m = min(y_cp_m - y_ant_edge, y_post_edge - y_cp_m)
   lat_poly = (0.032 if heel_max < 2.0 else (0.044 if heel_mean < 38.0 else 0.5 * max(0.14, dx_lr) - 0.022))
   lat_m = min(lat_poly - abs(x_cp_m), (0.075 - ank_ry_abs) * 0.45)
   outer_lat_m = lat_m
  else:
   topology = 'diagonal_2d' if abs(dy_lr) > 0.06 else 'parallel_tripod'
   half_dy = 0.46 * abs(dy_lr)
   sag_m = min(y_cp_m - (-0.122 - half_dy), (0.018 + half_dy) - y_cp_m)
   lat_m = 0.5 * max(0.14, dx_lr) - 0.018 - abs(x_cp_m)
   outer_lat_m = lat_m

  local_margin_mm = 1000.0 * min(sag_m, lat_m)

  # 2. Stage-1 Counter-Impulse Reserve (Upper-Limb Dipole / Scapular Outrigger)
  if hands_occ:
   stage1_mm = 0.0
  else:
   sh_fwd = 0.5 * (max(0.0, -float(q.get('sh_L_rx', 0.0))) + max(0.0, -float(q.get('sh_R_rx', 0.0))))
   dip_rem = clamp((1.35 - sh_fwd) / 1.35, 0.25, 1.0)
   stage1_mm = 16.0 * dip_rem if topology not in ('squat_plantar_clutch_ball', 'subpelvic_airborne_hover') else 6.5

  # 3. Stage-2 Topological Escape Cascade across consolidated PROVEN_REM_STAIRS
  avail_stairs = []
  locked_stairs = {}
  step_locked = (is_par_fp and k_l >= k_lock and k_r >= k_lock and min_sn >= 0.30 * w_tot)
  if cor.get('anterior_step_catch_mastered'):
   if step_locked:
    locked_stairs['Atom_BarefootAnteriorStepOpen'] = 'bilateral_loaded_deep_squat_both_knees_ge_0p42rad'
   else:
    avail_stairs.append('Atom_BarefootAnteriorStepOpen')
  if cor.get('posterior_lunge_catch_mastered'):
   if step_locked:
    locked_stairs['Atom_UnipedalPosteriorLungeHeelOff'] = 'bilateral_loaded_deep_squat_both_knees_ge_0p42rad'
   else:
    avail_stairs.append('Atom_UnipedalPosteriorLungeHeelOff')
  if (topology in ('bilateral_squat_tripod', 'squat_plantar_clutch_ball', 'subpelvic_airborne_hover')) and clr_max <= 0.04:
   avail_stairs.append('posterior_heel_reground_clutch')

  is_fwd_pressure = (y_cp_m < -0.075) or (topology in ('squat_plantar_clutch_ball', 'subpelvic_airborne_hover'))
  if 'Atom_BarefootAnteriorStepOpen' in avail_stairs and (is_fwd_pressure or topology in ('parallel_tripod', 'diagonal_2d', 'unipedal_pillar')):
   stage2_mm = float(p['anterior_step_capture_reserve_mm'])
   rec_escape = 'Atom_BarefootAnteriorStepOpen'
  elif 'Atom_UnipedalPosteriorLungeHeelOff' in avail_stairs and y_cp_m > -0.015:
   stage2_mm = float(p['posterior_lunge_capture_reserve_mm'])
   rec_escape = 'Atom_UnipedalPosteriorLungeHeelOff'
  elif 'posterior_heel_reground_clutch' in avail_stairs:
   clutch_ok = clamp((local_margin_mm + 8.0) / 18.0, 0.0, 1.0)
   stage2_mm = float(p['heel_reground_clutch_reserve_mm']) * clutch_ok
   rec_escape = 'posterior_heel_reground_clutch'
  else:
   stage2_mm = 0.0
   rec_escape = 'Servo_BilateralArmBalanceOutrigger' if (not hands_occ) else 'in_place_ankle_brake'

  global_margin_mm = local_margin_mm + stage1_mm + stage2_mm

  # 4. Four-channel 1st-person Fear Gauge (0% Kp stiffening!)
  ch_cp_loc = clamp((16.0 - local_margin_mm) / 18.0, 0.0, 1.0)
  tw_gate = float(p['toe_whisker_heel_gate_n'])
  u_hunl = clamp((tw_gate - heel_mean) / max(6.0, tw_gate - 6.0), 0.0, 1.0) if (not is_uni) else 0.0
  ch_toe_loc = u_hunl * clamp((toe_share - 0.025) / 0.11, 0.0, 1.0)

  # Subtalar roll threshold accounts for natural 4-bar shank inclination in 2-foot shifts vs symmetric squat ball islands
  is_squat_topo = topology in ('bilateral_squat_tripod', 'squat_plantar_clutch_ball', 'subpelvic_airborne_hover')
  ry_thresh = 0.040 if is_squat_topo else (0.18 if is_uni else 0.22)
  lat_edge_m = outer_lat_m if is_uni else lat_m
  lat_tight = 1.30 if (topology == 'subpelvic_airborne_hover') else 1.0
  ch_lat = clamp(lat_tight * max((12.0 - 1000.0 * lat_edge_m) / 16.0, (ank_ry_abs - ry_thresh) / 0.10), 0.0, 1.0)

  sh_f_min = min(max(0.0, -float(q.get('sh_L_rx', 0.0)) - 0.22), max(0.0, -float(q.get('sh_R_rx', 0.0)) - 0.22))
  prx_nom = 0.055 * clamp(sh_f_min / 1.0, 0.0, 1.2)
  dprx = abs(float(bal.pelvis_pitch_rad) - prx_nom)
  om_x = abs(float(bal.pelvis_omega[0]))
  om_ceil = 0.16 + 0.52 * clamp(heel_min / 80.0, 0.0, 1.0)
  dprx_ceil = 0.048 + 0.045 * clamp(heel_min / 80.0, 0.0, 1.0)
  ch_hat = clamp(max((dprx - dprx_ceil) / 0.075, (om_x - om_ceil) / 0.38), 0.0, 1.0)

  raw_loc_ch = {'cp': ch_cp_loc, 'toe_unloaded': ch_toe_loc, 'lat': ch_lat, 'hat': ch_hat}
  raw_local_fear = max(raw_loc_ch.values())

  step_catch_open = ('Atom_BarefootAnteriorStepOpen' in avail_stairs)
  relief_fac = 0.28 if step_catch_open else 1.0
  org_ch = {
   'cp': ch_cp_loc * relief_fac,
   'toe_unloaded': ch_toe_loc * (0.35 if step_catch_open else 1.0),
   'lat': ch_lat * (0.65 if (not hands_occ and step_catch_open) else 1.0),
   'hat': ch_hat,
  }
  dom_ch = max(org_ch, key=org_ch.get)
  raw_org_fear = org_ch[dom_ch]

  prev_loc = float(rev.get('local_fulcrum_fear', 0.0))
  prev_org = float(rev.get('fear_level', 0.0))
  if dt_eval > 0.0 and int(rev.get('appraised_ticks_200hz', 0)) > 0:
   a_loc = clamp(dt_eval / (float(p['tau_fear_up_s']) if raw_local_fear > prev_loc else float(p['tau_fear_down_s'])), 0.0, 1.0)
   a_org = clamp(dt_eval / (float(p['tau_fear_up_s']) if raw_org_fear > prev_org else float(p['tau_fear_down_s'])), 0.0, 1.0)
   filt_loc = prev_loc + a_loc * (raw_local_fear - prev_loc)
   filt_org = prev_org + a_org * (raw_org_fear - prev_org)
  else:
   (filt_loc, filt_org) = (raw_local_fear, raw_org_fear)

  c_min, c_clu = float(p['curiosity_target_fear_min']), float(p['clutch_back_fear_threshold'])
  if global_margin_mm < 0.0 or filt_org >= 0.97:
   char_mode = 'priced_in_boundary_measurement'
  elif filt_org >= c_clu:
   char_mode = 'reversible_clutch_back'
  elif filt_org >= c_min:
   char_mode = 'curiosity_frontier_probe'
  elif filt_org >= 0.22 or filt_loc >= 0.30:
   char_mode = 'courage_corridor_cruise'
  else:
   char_mode = 'calm_mastered_interior'

  jac_reg = 'ball_fulcrum_ank_only_lt_12n' if (not is_uni and heel_min < float(p['ball_jacobian_taper_heel_n'])) else 'full_3joint_grounded'
  mtp_locked = heel_max > float(p['dorsal_mtp_heel_lock_n'])

  sim_t = round(float(rev.get('sim_t_s', 0.0)) + max(0.0, dt_eval), 4)
  ticks = int(rev.get('appraised_ticks_200hz', 0)) + 1
  snap = {
   't_s': sim_t,
   'phase': str(phase or 'active'),
   'topology': topology,
   'character_mode': char_mode,
   'jacobian_regime': jac_reg,
   'local_fulcrum_margin_mm': round(local_margin_mm, 2),
   'counter_impulse_reserve_mm': round(stage1_mm, 2),
   'escape_stair_reserve_mm': round(stage2_mm, 2),
   'global_viability_margin_mm': round(global_margin_mm, 2),
   'local_fulcrum_fear': round(filt_loc, 4),
   'fear_level': round(filt_org, 4),
   'escape_relief_factor': round(relief_fac, 3),
   'dominant_channel': dom_ch,
   'heel_mean_n': round(heel_mean, 2),
   'available_escape_stairs': list(avail_stairs),
   'locked_escape_stairs': dict(locked_stairs),
   'recommended_escape_primitive': rec_escape,
  }

  rev.update({
   'sim_t_s': sim_t,
   'appraised_ticks_200hz': ticks,
   'phase': snap['phase'],
   'topology': topology,
   'character_mode': char_mode,
   'jacobian_regime': jac_reg,
   'dorsal_mtp_locked_by_heel_load': mtp_locked,
   'local_fulcrum_margin_mm': snap['local_fulcrum_margin_mm'],
   'counter_impulse_reserve_mm': snap['counter_impulse_reserve_mm'],
   'escape_stair_reserve_mm': snap['escape_stair_reserve_mm'],
   'global_viability_margin_mm': snap['global_viability_margin_mm'],
   'local_fulcrum_fear': snap['local_fulcrum_fear'],
   'fear_level': snap['fear_level'],
   'escape_relief_factor': snap['escape_relief_factor'],
   'dominant_channel': dom_ch,
   'fear_channels': {k: round(v, 4) for (k, v) in org_ch.items()},
   'available_escape_stairs': list(avail_stairs),
   'locked_escape_stairs': dict(locked_stairs),
   'recommended_escape_primitive': rec_escape,
  })

  pk_loc = rev.get('peak_local_fear_snapshot')
  if pk_loc is None or filt_loc > float(pk_loc.get('local_fulcrum_fear', -1.0)):
   rev['peak_local_fear_snapshot'] = dict(snap)
  pk_org = rev.get('peak_organism_fear_snapshot')
  if pk_org is None or filt_org > float(pk_org.get('fear_level', -1.0)):
   rev['peak_organism_fear_snapshot'] = dict(snap)

  if char_mode != rev.get('_last_logged_mode'):
   rev['_last_logged_mode'] = char_mode
   led = rev.setdefault('courage_appraisal_ledger', [])
   if len(led) < _MAX_LEDGER_ENTRIES:
    led.append(dict(snap))
   else:
    led[-1] = dict(snap)
  return rev

 def appraise_cached(self, organism, ctx: dict = None, phase: str = 'active', registered_classes: tuple = ()) -> dict:
  bal = getattr(organism, '_bal_cache', None)
  soles = getattr(organism, '_sole_cache', None)
  prop = getattr(organism, '_prop_cache', None)
  if bal is None or soles is None or prop is None:
   return {}
  sc_now = int(getattr(organism, '_step_counter', 0))
  target_ctx = ctx if isinstance(ctx, dict) else getattr(organism, '_reversibility_fallback_ctx', None)
  if not isinstance(target_ctx, dict):
   target_ctx = {'dt': getattr(organism, 'dt', 0.001), 'w_tot': getattr(organism, 'weight_kg', 60.0) * 9.81}
   organism._reversibility_fallback_ctx = target_ctx
  rev = target_ctx.get('reversibility')
  last_sc = int(rev.get('_last_step_counter', -1)) if isinstance(rev, dict) else -1
  if sc_now == last_sc and last_sc >= 0:
   return rev
  dt_base = float(target_ctx.get('dt', getattr(organism, 'dt', 0.001)))
  dt_ev = max(dt_base, (sc_now - last_sc) * dt_base) if last_sc >= 0 and sc_now > last_sc else 0.005
  out = self._evaluate_core(bal, soles, prop, target_ctx, phase=phase, dt_eval=dt_ev, registered_classes=registered_classes)
  out['_last_step_counter'] = sc_now
  return out

 def step_appraisal(self, organism, ctx: dict, phase: str = 'active', dt: float = None, registered_classes: tuple = ()) -> dict:
  (bal, soles, prop) = (organism.get_balance_loss(), organism.get_sole_sense(), organism.get_proprioception())
  dt_ev = float(dt if dt is not None else ctx.get('dt', 0.005))
  out = self._evaluate_core(bal, soles, prop, ctx, phase=phase, dt_eval=dt_ev, registered_classes=registered_classes)
  out['_last_step_counter'] = int(getattr(organism, '_step_counter', -1))
  return out


def synthesize_first_person_courage_explanation(rev: dict, causal_doc_path: str = '') -> dict:
 rev = rev or {}
 pk_loc = rev.get('peak_local_fear_snapshot') or rev
 pk_org = rev.get('peak_organism_fear_snapshot') or rev
 cor = rev.get('courage_corridor') or {}
 focus = pk_org if ('Atom_BarefootAnteriorStepOpen' in (pk_org.get('locked_escape_stairs') or {}) and float(pk_org.get('fear_level', 0.0)) >= 0.12) else (pk_loc if float(pk_loc.get('local_fulcrum_fear', 0.0)) >= float(pk_org.get('fear_level', 0.0)) else pk_org)
 topo = str(focus.get('topology', rev.get('topology', 'parallel_tripod')))
 avail = list(focus.get('available_escape_stairs') or [])
 locked = dict(focus.get('locked_escape_stairs') or {})
 loc_m = float(focus.get('local_fulcrum_margin_mm', 0.0))
 glob_m = float(focus.get('global_viability_margin_mm', 0.0))
 f_loc = float(focus.get('local_fulcrum_fear', 0.0))
 f_org = float(focus.get('fear_level', 0.0))
 rec = str(focus.get('recommended_escape_primitive', 'in_place_ankle_brake'))
 mode = str(focus.get('character_mode', 'calm_mastered_interior'))

 if 'Atom_BarefootAnteriorStepOpen' in locked:
  why = (
   f"In topology '{topo}' (phase '{focus.get('phase')}'), both legs were loaded in deep knee flexion "
   f"so protective stepping was topologically locked ({locked['Atom_BarefootAnteriorStepOpen']}). "
   f"My twin 3.5 cm forefoot balls formed the true cliff (local margin {loc_m:.1f} mm, local fear {f_loc:.2f} == organism fear {f_org:.2f}); "
   f"operating in '{mode}' with escape '{rec}' respected my exact 200 Hz braking distance without Kp stiffening."
  )
 elif 'Atom_BarefootAnteriorStepOpen' in avail:
  why = (
   f"In topology '{topo}' (phase '{focus.get('phase')}'), although my local footprint margin narrowed to {loc_m:.1f} mm "
   f"(local fulcrum fear {f_loc:.2f}), my consolidated step-open stair 'Atom_BarefootAnteriorStepOpen' remained physically "
   f"unlocked in <200 ms, expanding global viability to {glob_m:.1f} mm and calming organism fear to {f_org:.2f} ('{mode}', "
   f"earned locomotion dwell {cor.get('earned_min_checkpoint_dwell_s', 0.12)} s)."
  )
 else:
  why = (
   f"In topology '{topo}' (phase '{focus.get('phase')}'), local margin was {loc_m:.1f} mm and global viability {glob_m:.1f} mm "
   f"(organism fear {f_org:.2f}, mode '{mode}'), backed by primary recovery primitive '{rec}'."
  )

 return {
  'causal_bridge_version': 'swm-7-courage-llm-bridge-v1.8.1',
  'causal_doc_loaded': str(causal_doc_path),
  'current_appraisal': {
   'phase': rev.get('phase'),
   'topology': rev.get('topology'),
   'character_mode': rev.get('character_mode'),
   'jacobian_regime': rev.get('jacobian_regime'),
   'local_fulcrum_margin_mm': rev.get('local_fulcrum_margin_mm'),
   'global_viability_margin_mm': rev.get('global_viability_margin_mm'),
   'local_fulcrum_fear': rev.get('local_fulcrum_fear'),
   'fear_level': rev.get('fear_level'),
   'recommended_escape_primitive': rev.get('recommended_escape_primitive'),
  },
  'peak_challenge_apex': focus,
  'courage_corridor': cor,
  'courage_appraisal_ledger': list(rev.get('courage_appraisal_ledger') or []),
  'first_person_rationale': why,
 }
