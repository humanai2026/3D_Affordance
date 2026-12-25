# -*- coding: utf-8 -*-
# subconscious_probe_atoms.py v1.8.1 (SWM-7 REM-5 Step-2: Anterior Barefoot Step-Probe & Reversible Tripod Atom)
import math
from subconscious_core import (
 BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD,
 ReadOnlySubconsciousBlock,
 Servo_BilateralArmBalanceOutrigger,
 Servo_PlumbedSpineAndNeck,
 Servo_UnipedalSphericalPillar,
 build_track_4_frame_record,
 clamp,
 min_jerk_unit,
 open_chain_swing_hip_rz_target,
 read_right_rel_left_xy,
 step_spinal_spindle_bank,
 update_ego_velocities,
)
from subconscious_atoms import Atom_BlindFootprintReturn, Atom_QuietBipedalReset, Atom_ShiftToSingleSupport
SUBCONSCIOUS_PROBE_ATOMS_VERSION = "1.8.1"
_ARM_PREF = ("clav_", "sh_", "elbow_", "forearm_", "wrist_")
def summarize_step_probe_audit(ctx: dict) -> dict:
 a = ctx.get("step_probe_audit") or {}
 ret_par = bool(a.get("return_to_parallel", True))
 loads = a.get("p3_loads") or []
 mean_p3_n = (sum(loads) / len(loads)) if loads else float(a.get("p3_mean_feeler_load_n", 0.0))
 dy_p, dx_p = float(a.get("probed_dy_m", 0.0)), float(a.get("probed_dx_m", 0.0))
 f_dy, f_dx = float(a.get("final_dy_m", 0.0)), float(a.get("final_dx_m", 0.18))
 f_diff = float(a.get("final_force_diff_n", 999.0))
 h_st, h_sw = float(a.get("final_heel_st_n", 0.0)), float(a.get("final_heel_sw_n", 0.0))
 f_abd = float(a.get("final_arm_abd_rad", 9.9))
 dwell = float(a.get("max_tripod_dwell_s", 0.0))
 req_d = float(a.get("tripod_dwell_req_s", 0.600))
 g = {
  "gate_all_probe_phases_completed": bool(a.get("completed_all", False)),
  "gate_forward_swing_clearance_ge_25mm": float(a.get("max_p2_swing_clearance_m", 0.0)) >= 0.025,
  "gate_sustained_3pad_tripod_probe_confirmed": dwell >= (req_d - 1e-4) and bool(a.get("qualia_confirmed", False)),
  "gate_probed_forward_step_135_to_220mm": float(a.get("dy_gate_lo_m", 0.135)) <= dy_p <= float(a.get("dy_gate_hi_m", 0.220)),
  "gate_probed_lateral_lane_130_to_220mm": 0.125 <= dx_p <= 0.225,
  "gate_stance_pillar_continuously_anchored_ge_85pct": float(a.get("min_stance_sole_n", 0.0)) >= 0.85 * float(a.get("w_tot", 588.6)),
  "gate_hill_strain_below_095_anschlag_lila": float(a.get("peak_strain_04", 0.0)) < 0.95,
 }
 if ret_par:
  g["gate_clean_unweight_and_airborne_retract_ge_20mm_zero_graze"] = (
   float(a.get("max_p4_retract_clearance_m", 0.0)) >= 0.020 and float(a.get("p4b_max_graze_n", 99.0)) < 1.0
  )
  g["gate_returned_parallel_50_50_stand_and_arms_stowed"] = (
   abs(f_dy) <= 0.048 and 0.130 <= f_dx <= 0.225 and f_diff <= 24.0 and h_st >= 35.0 and h_sw >= 35.0 and f_abd <= 0.28
  )
 else:
  g["gate_stitch_node_handoff_planted_8_to_38n"] = 8.0 <= float(a.get("handoff_probe_sole_n", 0.0)) <= 38.0
 return {
  "qualia_id": "FEEL_PLANTAR_FULL_SOLE_TRIPOD_FLUSH_001",
  "stance_side": a.get("stance_side", "R"),
  "probe_side": a.get("probe_side", "L"),
  "return_to_parallel": ret_par,
  "probed_forward_step_dy_m": round(dy_p, 4),
  "probed_lateral_lane_dx_m": round(dx_p, 4),
  "tripod_flush_dwell_s": round(dwell, 4),
  "p3_mean_feeler_load_n": round(mean_p3_n, 2),
  "max_p2_swing_clearance_m": round(float(a.get("max_p2_swing_clearance_m", 0.0)), 4),
  "max_p4_retract_clearance_m": round(float(a.get("max_p4_retract_clearance_m", 0.0)), 4),
  "p4b_max_graze_n": round(float(a.get("p4b_max_graze_n", 0.0)), 2),
  "final_parallel_dy_m": round(f_dy, 4),
  "final_parallel_dx_m": round(f_dx, 4),
  "final_force_diff_n": round(f_diff, 2),
  **g,
  "all_step_probe_gates_pass": all(g.values()),
 }
class Atom_UnipedalAnteriorStepProbe(ReadOnlySubconsciousBlock):
 CLASS_ID, INHERITANCE_LAYER, MOTION_MATURITY, MORPHOLOGY_MATURITY = (
  "Atom_UnipedalAnteriorStepProbe", "Human", "invariante_multi_move", "kandidat_1_body"
 )
 QUALIA_ID = "FEEL_PLANTAR_FULL_SOLE_TRIPOD_FLUSH_001"
 SUPPORTED_ASSIST_MODES = ("auto_economy", "economy_arm_outrigger", "pure_minimal")
 DEFAULT_PARAMS = {
  "probe_side": "auto",
  "assist_mode": "auto_economy",
  "return_to_parallel": True,
  "include_entry_shift": "auto",
  "target_step_m": 0.174,
  "target_lateral_lane_m": 0.0,
  "target_probe_force_n": 21.0,
  "tripod_dwell_req_s": 0.600,
  "shift_duration_s": 2.05,
  "reach_duration_s": 1.25,
  "lower_duration_s": 0.95,
  "lift_duration_s": 0.60,
  "retract_duration_s": 1.35,
  "kp_hip_rx": 52.0,
  "kp_hip_ry": 42.0,
  "kp_hip_rz": 22.0,
  "kp_knee_swing": 42.0,
  "kp_knee_soft": 28.0,
  "kp_ankle_swing": 20.0,
  "kp_ankle_soft": 13.0,
 }
 DOF_SIGNATURE = ("stance_pillar_8dof", "anterior_probe_swing_to_tripod_8dof", "spine_3syn", "neck_3dof", "arms_0nm_or_outrigger_8dof")
 def _validate_params(self, merged: dict) -> None:
  if merged.get("probe_side") not in ("auto", "L", "R"):
   raise ValueError(f"Unsupported probe_side={merged.get('probe_side')!r}")
  if merged.get("assist_mode") not in self.SUPPORTED_ASSIST_MODES:
   raise ValueError(f"Unsupported assist_mode={merged.get('assist_mode')!r}")
  if merged.get("include_entry_shift") not in ("auto", True, False):
   raise ValueError(f"Unsupported include_entry_shift={merged.get('include_entry_shift')!r}")
  mkp = max(float(merged[k]) for k in ("kp_hip_rx", "kp_hip_ry", "kp_hip_rz", "kp_knee_swing", "kp_knee_soft", "kp_ankle_swing", "kp_ankle_soft"))
  if mkp > BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD:
   raise ValueError(f"D2-NO-GO VIOLATION: StepProbe Kp ({mkp:.1f}) > 58.0 Nm/rad!")
  if float(merged["tripod_dwell_req_s"]) < 0.200:
   raise ValueError("D2-NO-GO VIOLATION: tripod_dwell_req_s < 0.200 s!")
  if not (0.10 <= float(merged["target_step_m"]) <= 0.25):
   raise ValueError("D2-NO-GO VIOLATION: target_step_m outside [0.10, 0.25] m!")
  tl_m = float(merged.get("target_lateral_lane_m", 0.0))
  if tl_m > 1e-4 and not (0.130 <= tl_m <= 0.220):
   raise ValueError("D2-NO-GO VIOLATION: target_lateral_lane_m outside [0.130, 0.220] m!")
  if not (8.0 <= float(merged["target_probe_force_n"]) <= 34.0):
   raise ValueError("D2-NO-GO VIOLATION: target_probe_force_n outside [8.0, 34.0] N!")
 def start(self, ctx: dict, q_now: dict = None, bal_now=None, organism=None) -> None:
  ctx["step_probe_state"], ctx["step_probe_audit"] = {"init": False}, {}
 def _eval_spindles(self, ps: dict, q: dict, qd: dict, fn_sw: float, dx_now: float, h_des: float, k_des: float, soft: bool, toe_lift: float, gamma: float, dt: float) -> dict:
  p, st, sw, ls_sgn = self._params, ps["st"], ps["sw"], ps["lat_s"]
  lt, lsh, gw = ps["lt"], ps["ls"], ps["gw"]
  q_p0 = ps["q_p0"]
  if fn_sw < 10.0:
   ps["lat_trim"] = clamp(ps["lat_trim"] - ls_sgn * 0.38 * (ps["dx_g"] - dx_now) * dt, -0.10, 0.10)
  ry_des = float(q_p0.get(f"hip_{sw}_ry", 0.0)) + (float(q[f"hip_{st}_ry"]) - float(q_p0.get(f"hip_{st}_ry", 0.0))) + ps["lat_trim"] - ls_sgn * 0.45 * (ps["dx_g"] - dx_now)
  ank_ry = ps["sry_sw0"] + (float(q[f"hip_{st}_ry"]) + float(q[f"ankle_{st}_ry"]) - ps["sry_st0"]) - float(q[f"hip_{sw}_ry"]) + ps["ank_ry_tr"]
  ank_rx = ps["sum_sw0"] + 0.002 + (float(q[f"hip_{st}_rx"]) + float(q[f"knee_{st}_rx"]) + float(q[f"ankle_{st}_rx"]) - ps["sum_st0"]) - float(q[f"hip_{sw}_rx"]) - float(q[f"knee_{sw}_rx"]) + ps["ank_trim"] - toe_lift
  a_now = -(float(q[f"hip_{sw}_rx"]) - float(q_p0.get(f"hip_{sw}_rx", 0.0)))
  b_now = float(q[f"knee_{sw}_rx"]) - float(q_p0.get(f"knee_{sw}_rx", 0.0))
  ff_h = -0.82 * gw * (0.267 * lt * math.sin(a_now) + 0.38 * (lt * math.sin(a_now) + 0.52 * lsh * math.sin(a_now - b_now)))
  ff_k = -0.80 * gw * 0.198 * lsh * math.sin(a_now - b_now)
  kp_a, kd_a, kp_k = (float(p["kp_ankle_soft"]), 1.5, float(p["kp_knee_soft"])) if soft else (float(p["kp_ankle_swing"]), 2.0, float(p["kp_knee_swing"]))
  raw_tgts = {
   f"hip_{sw}_rx": (h_des, float(p["kp_hip_rx"]), 5.0, ff_h),
   f"knee_{sw}_rx": (k_des, kp_k, 3.6, ff_k),
   f"hip_{sw}_ry": (ry_des, float(p["kp_hip_ry"]), 4.2, ps["ry_ff"]),
   f"hip_{sw}_rz": (float(ps.get("hrz_des", q_p0.get(f"hip_{sw}_rz", 0.0))), float(p["kp_hip_rz"]), 2.2, 0.0),
   f"ankle_{sw}_rx": (ank_rx, kp_a, kd_a, 0.0),
   f"ankle_{sw}_ry": (ank_ry, 11.0, 1.1, 0.0),
   f"ankle_{sw}_rz": (float(q_p0.get(f"ankle_{sw}_rz", 0.0)), 9.0, 0.9, 0.0),
   f"mtp_{sw}_rx": (float(q_p0.get(f"mtp_{sw}_rx", 0.0)), 4.5, 0.4, 0.0),
  }
  return step_spinal_spindle_bank(ps["sp"], raw_tgts, q, qd, init_tau=ps["p1_exit_cmd"], gamma=gamma, dt=dt)
 def _latch_p0_kinematics(self, ps: dict, q: dict, dx_now: float, ctx: dict = None) -> None:
  st, sw = ps["st"], ps["sw"]
  qp0 = dict(q)
  if isinstance(ctx, dict) and bool(ctx.get("p0_actively_calibrated", False)):
   nl = (ctx.get("p0_baseline") or {}).get("neut_leg") or {}
   for s_k in ("L", "R"):
    if s_k in nl:
     qp0[f"hip_{s_k}_rx"], qp0[f"knee_{s_k}_rx"], qp0[f"ankle_{s_k}_rx"] = float(nl[s_k][0]), float(nl[s_k][1]), float(nl[s_k][2])
  ps["q_p0"] = qp0
  tl_m = float(self._params.get("target_lateral_lane_m", 0.0))
  ps["dx_g"] = clamp(tl_m, 0.135, 0.215) if tl_m > 1e-4 else clamp(dx_now, 0.165, 0.192)
  ps["sum_sw0"] = float(q[f"hip_{sw}_rx"]) + float(q[f"knee_{sw}_rx"]) + float(q[f"ankle_{sw}_rx"])
  ps["sum_st0"] = float(q[f"hip_{st}_rx"]) + float(q[f"knee_{st}_rx"]) + float(q[f"ankle_{st}_rx"])
  ps["sry_sw0"] = float(q[f"hip_{sw}_ry"]) + float(q[f"ankle_{sw}_ry"])
  ps["sry_st0"] = float(q[f"hip_{st}_ry"]) + float(q[f"ankle_{st}_ry"])
 def step(self, organism, timeline, ctx: dict, spine_servo: Servo_PlumbedSpineAndNeck, pillar_servo: Servo_UnipedalSphericalPillar, arm_servo=None):
  if "step_probe_state" not in ctx:
   self.start(ctx, organism=organism)
  p = self._params
  bal, soles, prop = organism.get_balance_loss(), organism.get_sole_sense(), organism.get_proprioception()
  q, qd, dt = prop.qpos, prop.qvel, float(ctx["dt"])
  if not ctx["step_probe_state"].get("init"):
   req = str(p["probe_side"])
   if req in ("L", "R"):
    sw, st = req, ("R" if req == "L" else "L")
   elif hasattr(organism, "resolve_tactile_feeler_foot"):
    roles = organism.resolve_tactile_feeler_foot("auto")
    st, sw = roles["stance_side"], roles["feeler_side"]
   else:
    st, sw = "R", "L"
   lat_s = 1.0 if sw == "L" else -1.0
   bs = ctx.get("body_schema") or (organism.get_body_kinematic_schema() if hasattr(organism, "get_body_kinematic_schema") else {})
   w_tot = float(bs.get("w_tot", ctx.get("w_tot", 588.6)))
   lt, lsh, gw = float(bs.get("thigh_length_m", 0.410)), float(bs.get("shank_length_m", 0.398)), float(bs.get("leg_mass_kg", 12.51)) * 9.81
   am = str(p["assist_mode"])
   arm_on = False if am == "pure_minimal" else (
    organism.select_economy_assist_mode(hands_occupied=bool(ctx.get("hands_occupied", False)), arm_assist_permitted=True) == "economy_arm_outrigger"
    if (am == "auto_economy" and hasattr(organism, "select_economy_assist_mode")) else True
   )
   fn_st0 = float(soles.right_n if st == "R" else soles.left_n)
   fn_sw0 = float(soles.left_n if st == "R" else soles.right_n)
   ies = p["include_entry_shift"]
   already_uni = (ies is False) or (ies == "auto" and fn_st0 >= 0.88 * w_tot and fn_sw0 < 15.0)
   sh_dur = float(p["shift_duration_s"]) if st == "R" else max(2.15, float(p["shift_duration_s"]))
   cap_p0 = not bool(ctx.get("p0_actively_calibrated", False))
   chained_p0_cand = (not already_uni) and (not cap_p0) and max(float(q["knee_L_rx"]), float(q["knee_R_rx"])) > 0.06 and abs(float(prop.left_rel_right_xy_m[1])) < 0.055 and abs(fn_st0 - fn_sw0) < 45.0
   stow_g = 16.0 if bool(p["return_to_parallel"]) else 999.0
   lf_arm0, lf_full0 = (0.60, 0.88) if chained_p0_cand else (0.68, 0.96)
   arm_i = Servo_BilateralArmBalanceOutrigger(pole_mode="unipedal", target_abduction_rad=1.10, load_frac_start=lf_arm0, load_frac_full=lf_full0, return_touch_stow_gate_n=stow_g) if arm_on else None
   if arm_i is not None:
    arm_i.reset_state(ctx, q)
   a_p0 = Atom_QuietBipedalReset(phase_label="P0_quiet_bipedal_tare", min_dwell_s=(0.95 if st == "L" else 0.90), capture_p0_baseline=cap_p0, re_tare_from_current=(not cap_p0))
   a_p1 = Atom_ShiftToSingleSupport(stance_side=st, shift_duration_s=sh_dur)
   a_p5 = Atom_BlindFootprintReturn(stance_side=st)
   a_p6 = Atom_QuietBipedalReset(phase_label="P6_final_parallel_50_50_stand", min_dwell_s=1.10, is_final_stand=True)
   rel_xy0 = prop.left_rel_right_xy_m if sw == "L" else read_right_rel_left_xy(prop)
   dx0 = lat_s * float(rel_xy0[0])
   p0b = ctx.get("p0_baseline") or {}
   nl = p0b.get("neut_leg", ctx.get("neut_leg", {}))
   q_p0_init = dict(q)
   for s_k in ("L", "R"):
    if s_k in nl:
     q_p0_init[f"hip_{s_k}_rx"], q_p0_init[f"knee_{s_k}_rx"], q_p0_init[f"ankle_{s_k}_rx"] = float(nl[s_k][0]), float(nl[s_k][1]), float(nl[s_k][2])
   skip_chained_p0 = (not already_uni) and (not cap_p0) and max(float(q["knee_L_rx"]), float(q["knee_R_rx"])) > 0.06 and abs(float(prop.left_rel_right_xy_m[1])) < 0.055 and abs(fn_st0 - fn_sw0) < 45.0
   ps = {
    "init": True, "st": st, "sw": sw, "lat_s": lat_s, "w_tot": w_tot, "lt": lt, "ls": lsh, "gw": gw,
    "arm_on": arm_on, "arm_i": arm_i, "a_p0": a_p0, "a_p1": a_p1, "a_p5": a_p5, "a_p6": a_p6,
    "stage": ("P2a" if already_uni else ("P1" if skip_chained_p0 else "P0")), "t_stage": 0.0, "q_p0": q_p0_init, "q_p1": dict(q),
    "p1_exit_cmd": {}, "sp": {}, "dx_g": (clamp(float(p.get("target_lateral_lane_m", 0.0)), 0.135, 0.215) if float(p.get("target_lateral_lane_m", 0.0)) > 1e-4 else clamp(dx0, 0.165, 0.192)), "ry_ff": -4.5 * lat_s,
    "sum_sw0": 0.006, "sum_st0": 0.006, "sry_sw0": 0.015 * lat_s, "sry_st0": -0.025 * lat_s,
    "sink_k0": 0.0, "ank_trim": 0.0, "ank_ry_tr": 0.0, "dy_trim": 0.0, "lat_trim": 0.0, "lift_ex": 0.0,
    "tripod_s": 0.0, "h_touch": -0.256, "k_touch": 0.225, "h_p4a": -0.43, "k_p4a": 0.52, "k0_p3": 0.20,
    "hrz_des": float(q_p0_init.get(f"hip_{sw}_rz", 0.0)), "hrz_latched": None, "p6_reset_done": False,
   }
   if already_uni:
    self._latch_p0_kinematics(ps, q_p0_init, dx0, ctx)
   elif skip_chained_p0:
    ctx["after_p0_cold_start"] = False
    self._latch_p0_kinematics(ps, q, dx0, ctx)
    a_p1.start(ctx, q, bal)
   else:
    a_p0.start(ctx, q)
   ctx["step_probe_state"] = ps
   ctx["step_probe_audit"] = {
    "stance_side": st, "probe_side": sw, "w_tot": w_tot, "arm_assist_active": arm_on,
    "return_to_parallel": bool(p["return_to_parallel"]), "tripod_dwell_req_s": float(p["tripod_dwell_req_s"]), "dy_gate_lo_m": min(0.135, max(0.100, float(p["target_step_m"]) - 0.038)), "dy_gate_hi_m": max(0.220, float(p["target_step_m"]) + 0.042),
    "completed_all": False, "qualia_confirmed": False, "probed_dy_m": 0.0, "probed_dx_m": 0.0,
    "max_tripod_dwell_s": 0.0, "p3_loads": [], "p3_mean_feeler_load_n": 0.0,
    "max_p2_swing_clearance_m": 0.0, "max_p4_retract_clearance_m": 0.0, "p4b_max_graze_n": 0.0,
    "min_stance_sole_n": 999.0, "peak_strain_04": 0.0, "handoff_probe_sole_n": 0.0,
    "final_dy_m": 0.0, "final_dx_m": dx0, "final_force_diff_n": 999.0,
    "final_heel_st_n": 0.0, "final_heel_sw_n": 0.0, "final_arm_abd_rad": 9.9, "p6_final_arm_tau_nm": 0.0,
   }
  ps, pa = ctx["step_probe_state"], ctx["step_probe_audit"]
  st, sw, lat_s, w_tot = ps["st"], ps["sw"], ps["lat_s"], ps["w_tot"]
  asv = ps["arm_i"] if ps["arm_i"] is not None else arm_servo
  rel_xy = prop.left_rel_right_xy_m if sw == "L" else read_right_rel_left_xy(prop)
  dx, dy = lat_s * float(rel_xy[0]), -float(rel_xy[1])
  clr_sw = float(prop.ego_clearance_left_m if sw == "L" else prop.ego_clearance_right_m)
  fn_st = float(soles.right_n if st == "R" else soles.left_n)
  fn_sw = float(soles.left_n if st == "R" else soles.right_n)
  pa["peak_strain_04"] = max(float(pa["peak_strain_04"]), float(prop.peak_strain))
  stg = ps["stage"]
  done = False
  if stg == "P0":
   cmd, exp_s, rel_z, ph_lbl, s_done = ps["a_p0"].step(organism, timeline, ctx, spine_servo, pillar_servo)
   if s_done:
    self._latch_p0_kinematics(ps, q, dx, ctx)
    if asv is not None and ps["arm_on"]:
     asv.reset_state(ctx, q_now=q)
    ps["a_p1"].start(ctx, q, bal)
    ps["stage"], ps["t_stage"] = "P1", 0.0
  elif stg == "P1":
   cmd, exp_s, rel_z, ph_lbl, s_done = ps["a_p1"].step(organism, timeline, ctx, spine_servo, pillar_servo)
   ps["p1_exit_cmd"] = dict(cmd)
   if asv is not None and ps["arm_on"]:
    cmd, rel_z, _ = asv.step_outrigger(organism, ctx=ctx, stance_side=st, phase=ph_lbl, base_cmd=cmd, relaxed_zones=rel_z, is_stowing_override=None, anterior_pitch_trim_nm=0.0)
   if s_done:
    ps["q_p1"] = dict(q)
    br = getattr(organism, "_bridge", None)
    tau_ry = float(br.muscle_actual_nm.get(f"hip_{sw}_ry", cmd.get(f"hip_{sw}_ry", -4.5 * lat_s))) if (br is not None and hasattr(br, "muscle_actual_nm")) else float(cmd.get(f"hip_{sw}_ry", -4.5 * lat_s))
    ps["ry_ff"] = lat_s * clamp(lat_s * tau_ry, -6.5, -3.0)
    ps["sp"] = {}
    ps["stage"], ps["t_stage"] = "P2a", 0.0
  elif stg in ("P2a", "P2b", "P3", "P4a", "P4b"):
   update_ego_velocities(ctx, bal, q, soles)
   if not bool(p["return_to_parallel"]):
    if fn_sw < 8.0 and ps.get("hrz_latched") is None: ps["hrz_des"] = open_chain_swing_hip_rz_target(ctx, bal, q, sw, max_corr_rad=0.24)
    elif ps.get("hrz_latched") is None: ps["hrz_latched"] = float(ps["sp"].get(f"hip_{sw}_rz", {}).get("q_des", q[f"hip_{sw}_rz"])); ps["hrz_des"] = ps["hrz_latched"]
   ps["t_stage"] += dt
   dt_p = ps["t_stage"]
   pa["min_stance_sole_n"] = min(float(pa["min_stance_sole_n"]), fn_st)
   k0_base = float(ps["q_p0"].get(f"knee_{st}_rx", 0.01))
   anat_prx = float((ctx.get("p0_baseline") or {}).get("tare_prx", ctx.get("tare_prx", 0.0)))
   if fn_sw < 55.0 and not ctx["rz_latched"][st]:
    ctx["rz_latched"][st], ctx["tare_hip_rz"][st] = True, float(q[f"hip_{st}_rz"])
   if stg == "P2a":
    ph_lbl = "P2a_airborne_forward_hover_reach"
    u = min_jerk_unit(dt_p / float(p["reach_duration_s"]))
    pa["max_p2_swing_clearance_m"] = max(float(pa["max_p2_swing_clearance_m"]), clr_sw)
    h_des = (1.0 - u) * float(ps["q_p1"].get(f"hip_{sw}_rx", -0.08)) + u * (-0.436)
    k_des = (1.0 - u) * float(ps["q_p1"].get(f"knee_{sw}_rx", 0.26)) + u * 0.555 + 0.29 * math.sin(math.pi * u)
    yg, k0_r, atrim, soft, t_lift, gamma, rel_z = -0.042 - 0.007 * u, k0_base + 0.015 * u, -1.08 * u, False, 0.035 * math.sin(math.pi * u), 22.0 / 24.0, [f"leg_{sw}_pendulum"]
    sw_ov = self._eval_spindles(ps, q, qd, fn_sw, dx, h_des, k_des, soft, t_lift, gamma, dt)
    dy_g0 = min(0.142, max(0.100, float(p["target_step_m"]) - 0.024))
    if (u >= 0.96 and dy >= dy_g0) or (dt_p >= float(p["reach_duration_s"]) + 0.75 and dy >= dy_g0 - 0.012):
     ps["sink_k0"], ps["dy_trim"], ps["stage"], ps["t_stage"] = 0.0, 0.0, "P2b", 0.0
   elif stg == "P2b":
    ph_lbl = "P2b_vertical_elevator_touchdown"
    s = min_jerk_unit(dt_p / float(p["lower_duration_s"]))
    pa["max_p2_swing_clearance_m"] = max(float(pa["max_p2_swing_clearance_m"]), clr_sw)
    if s >= 0.40 and fn_sw < 5.0:
     ps["dy_trim"] = clamp(ps["dy_trim"] - 0.65 * (float(p["target_step_m"]) - dy) * dt, -0.08, 0.08)
    if fn_sw < 8.0 and s >= 0.80:
     ps["sink_k0"] = clamp(ps["sink_k0"] + 0.16 * dt, 0.0, 0.09)
    h_des = (1.0 - s) * (-0.436) + s * (-0.256 + ps["dy_trim"])
    k_des = (1.0 - s) * 0.555 + s * 0.225
    yg, k0_r, atrim, soft, t_lift, gamma, rel_z = -0.049 - 0.007 * s, k0_base + 0.015 + 0.160 * s + ps["sink_k0"], -1.12, (s >= 0.55), 0.0, 1.0, [f"leg_{sw}_tactile_feeler"]
    sw_ov = self._eval_spindles(ps, q, qd, fn_sw, dx, h_des, k_des, soft, t_lift, gamma, dt)
    dy_lo, dy_hi = min(0.145, max(0.102, float(p["target_step_m"]) - 0.032)), max(0.215, float(p["target_step_m"]) + 0.038)
    if (dy_lo <= dy <= dy_hi and fn_sw >= 8.0) or (dt_p >= float(p["lower_duration_s"]) + 0.95 and fn_sw >= 6.5):
     spf = ps["sp"]
     ps["h_touch"] = float(spf[f"hip_{sw}_rx"]["q_des"]) if f"hip_{sw}_rx" in spf else h_des
     ps["k_touch"] = max(0.19, float(spf[f"knee_{sw}_rx"]["q_des"]) if f"knee_{sw}_rx" in spf else k_des)
     ps["tripod_s"], ps["stage"], ps["t_stage"] = 0.0, "P3", 0.0
   elif stg == "P3":
    ph_lbl = "P3_sustained_600ms_tripod_probe"
    pads = getattr(soles, "plantar_pads_n", None) or getattr(soles, "pads_n", {})
    hl = float(pads.get(f"heel_{sw}", 0.0))
    bm = float(pads.get(f"ball_medial_{sw}", 0.5 * float(pads.get(f"ball_{sw}", 0.0))))
    bl = float(pads.get(f"ball_lateral_{sw}", 0.5 * float(pads.get(f"ball_{sw}", 0.0))))
    f_err = clamp(float(p["target_probe_force_n"]) - fn_sw, -16.0, 16.0)
    pa["p3_loads"].append(fn_sw)
    k_new = clamp(ps["k_touch"] - 0.010 * f_err * dt, 0.140, 0.320)
    ps["h_touch"], ps["k_touch"] = clamp(ps["h_touch"] - 0.50 * (k_new - ps["k_touch"]), -0.42, -0.20), k_new
    ps["sink_k0"] = clamp(ps["sink_k0"] + 0.015 * f_err * dt, -0.04, 0.18)
    if fn_sw >= 3.0 and ((hl < 1.5 and (bm + bl) > 1.8) or ((bm + bl) < 1.8 and hl > 2.2)):
     ps["ank_trim"] = clamp(ps["ank_trim"] + (-0.36 if hl < 1.5 else 0.36) * dt, -0.10, 0.10)
    if fn_sw >= 3.0 and ((bm < 0.35 and bl > 0.8) or (bl < 0.35 and bm > 0.8)):
     ps["ank_ry_tr"] = clamp(ps["ank_ry_tr"] + (-0.25 * lat_s if bm < 0.35 else 0.25 * lat_s) * dt, -0.08, 0.08)
    ok = (8.0 <= fn_sw <= 38.0) and (hl >= 1.0) and ((bm + bl) >= 1.5) and (bm >= 0.2) and (bl >= 0.2) and (fn_st >= 0.85 * w_tot)
    if ok:
     pa["probed_dy_m"], pa["probed_dx_m"] = dy, dx
    ps["tripod_s"] = (ps["tripod_s"] + dt) if ok else max(0.0, ps["tripod_s"] - 0.30 * dt)
    ps["k0_p3"] = k0_base + 0.175 + ps["sink_k0"]
    pa["max_tripod_dwell_s"] = max(float(pa["max_tripod_dwell_s"]), ps["tripod_s"])
    yg, k0_r, atrim, soft, t_lift, gamma, rel_z = -0.056, ps["k0_p3"], -1.12, True, 0.0, 1.0, [f"leg_{sw}_tactile_feeler"]
    sw_ov = self._eval_spindles(ps, q, qd, fn_sw, dx, ps["h_touch"], ps["k_touch"], soft, t_lift, gamma, dt)
    dy_p3_lo, dy_p3_hi = min(0.135, max(0.100, float(p["target_step_m"]) - 0.038)), max(0.220, float(p["target_step_m"]) + 0.042)
    if ps["tripod_s"] >= float(p["tripod_dwell_req_s"]) and dy_p3_lo <= dy <= dy_p3_hi and 0.125 <= dx <= 0.225:
     pa["probed_dy_m"], pa["probed_dx_m"], pa["qualia_confirmed"] = dy, dx, True
     pa["p3_mean_feeler_load_n"] = sum(pa["p3_loads"]) / max(1, len(pa["p3_loads"]))
     if not bool(p["return_to_parallel"]):
      pa["completed_all"], pa["handoff_probe_sole_n"], done = True, fn_sw, True
     else:
      ps["lift_ex"], ps["stage"], ps["t_stage"] = 0.0, "P4a", 0.0
   elif stg == "P4a":
    ph_lbl = "P4a_vertical_unweight_liftoff"
    u_l = min_jerk_unit(dt_p / float(p["lift_duration_s"]))
    pa["max_p4_retract_clearance_m"] = max(float(pa["max_p4_retract_clearance_m"]), clr_sw)
    if u_l >= 0.80 and (fn_sw > 0.0 or clr_sw < 0.022):
     ps["lift_ex"] = clamp(ps["lift_ex"] + 0.36 * dt, 0.0, 0.22)
    dk_l = 0.34 * u_l + ps["lift_ex"]
    k0_r = (1.0 - u_l) * ps["k0_p3"] + u_l * (k0_base + 0.025)
    ps["h_p4a"], ps["k_p4a"] = ps["h_touch"] - 0.51 * dk_l, ps["k_touch"] + dk_l
    dc4a = max(0.0, 1.0 - 4.4 * u_l * dt)
    ps["ank_trim"], ps["ank_ry_tr"] = ps["ank_trim"] * dc4a, ps["ank_ry_tr"] * dc4a
    yg, atrim, soft, t_lift, gamma, rel_z = -0.056 + 0.010 * u_l, -1.12 + 0.32 * u_l, False, 0.022 * u_l, 22.0 / 24.0, [f"leg_{sw}_pendulum"]
    sw_ov = self._eval_spindles(ps, q, qd, fn_sw, dx, ps["h_p4a"], ps["k_p4a"], soft, t_lift, gamma, dt)
    if u_l >= 0.90 and fn_sw == 0.0 and clr_sw >= 0.020:
     ps["stage"], ps["t_stage"] = "P4b", 0.0
   else:
    ph_lbl = "P4b_airborne_retract_to_parallel_hover"
    w = min_jerk_unit(dt_p / float(p["retract_duration_s"]))
    pa["max_p4_retract_clearance_m"] = max(float(pa["max_p4_retract_clearance_m"]), clr_sw)
    pa["p4b_max_graze_n"] = max(float(pa["p4b_max_graze_n"]), fn_sw)
    dc4b, dclat = max(0.0, 1.0 - 6.0 * w * dt), max(0.0, 1.0 - 4.0 * w * dt)
    ps["ank_trim"], ps["ank_ry_tr"], ps["lat_trim"] = ps["ank_trim"] * dc4b, ps["ank_ry_tr"] * dc4b, ps["lat_trim"] * dclat
    h_des = (1.0 - w) * ps["h_p4a"] + w * (-0.185)
    k_des = (1.0 - w) * ps["k_p4a"] + w * 0.475 + 0.16 * math.sin(math.pi * w)
    yg, k0_r, atrim, soft, t_lift, gamma, rel_z = -0.046 + 0.004 * w, (1.0 - w) * (k0_base + 0.025) + w * (k0_base + 0.005), -0.80 * (1.0 - w), False, 0.025 * math.sin(math.pi * w), 20.0 / 24.0, [f"leg_{sw}_pendulum"]
    sw_ov = self._eval_spindles(ps, q, qd, fn_sw, dx, h_des, k_des, soft, t_lift, gamma, dt)
    if w >= 0.98 and fn_sw == 0.0 and clr_sw >= 0.010 and abs(dy) <= 0.048:
     ps["a_p5"].start(ctx, q)
     ps["stage"], ps["t_stage"] = "P5", 0.0
   sp_cmd = spine_servo.step_spine(organism, bal_s=bal, prop_s=prop, ctx=ctx)
   cx_st, cy_st = bal.com_rel_right_xy if st == "R" else bal.com_rel_left_xy
   vx_st, vy_st = ctx["vel_rel"][st]
   xg = -0.002 if st == "R" else 0.002
   pil_cmd = pillar_servo.compute_unipedal_pillar(
    st, bal, q, qd, float(cx_st), float(cy_st), float(vx_st), float(vy_st),
    xg, yg, 0.0, k0_r, anat_prx, float(q[f"hip_{sw}_rx"]),
    float(sw_ov[f"hip_{sw}_rx"]), float(sw_ov[f"hip_{sw}_ry"]),
    ctx, dt, w_tot, float(ctx["w0"]),
   )
   cmd = {**sp_cmd, **sw_ov, **pil_cmd}
   if asv is not None and ps["arm_on"]:
    if not bool(p["return_to_parallel"]) and isinstance(ctx.get("arm_outrigger"), dict):
     ctx["arm_outrigger"]["in_return_stow_latched"] = False
     ctx["arm_outrigger"]["stitch_hold_open"] = True
    cmd, rel_z, _ = asv.step_outrigger(organism, ctx=ctx, stance_side=st, phase=ph_lbl, base_cmd=cmd, relaxed_zones=rel_z, is_stowing_override=False, anterior_pitch_trim_nm=atrim)
   else:
    rel_z = list(rel_z) + ["arms_L_R_0Nm"]
   ex_sw = 0.0 if stg in ("P2a", "P4b") else round(clamp(fn_sw, 0.0, 38.0), 1)
   exp_s = (ex_sw, round(w_tot - ex_sw, 1)) if st == "R" else (round(w_tot - ex_sw, 1), ex_sw)
   if done and not bool(p["return_to_parallel"]):
    ctx["handoff"] = {
     "handoff_type": "anterior_tripod_stitch_node",
     "stance_side": st, "probe_side": sw,
     "probed_dy_m": round(dy, 4), "probed_dx_m": round(dx, 4),
     "probe_sole_n": round(fn_sw, 2), "stance_sole_n": round(fn_st, 2),
     "k0_stance_rad": round(k0_r, 5), "h_probe_q_des": round(ps["h_touch"], 5), "k_probe_q_des": round(ps["k_touch"], 5),
     "ank_rx_trim_rad": round(ps["ank_trim"], 5), "ank_ry_trim_rad": round(ps["ank_ry_tr"], 5),
     "arm_pitch_trim_nm": -1.12,
     "spindle_q_des": {k: round(v["q_des"], 5) for k, v in ps["sp"].items()},
     "last_cmd_nm": {k: round(float(v), 3) for k, v in cmd.items()},
    }
  elif stg == "P5":
   cmd, exp_s, rel_z, ph_lbl, s_done = ps["a_p5"].step(organism, timeline, ctx, spine_servo, pillar_servo)
   if asv is not None and ps["arm_on"]:
    cmd, rel_z, _ = asv.step_outrigger(organism, ctx=ctx, stance_side=st, phase=ph_lbl, base_cmd=cmd, relaxed_zones=rel_z, is_stowing_override=None, anterior_pitch_trim_nm=0.0)
   if s_done:
    ps["a_p6"].start(ctx, q)
    ps["p6_reset_done"] = False
    ps["stage"], ps["t_stage"] = "P6", 0.0
  else:
   cmd, exp_s, rel_z, ph_lbl, s_done = ps["a_p6"].step(organism, timeline, ctx, spine_servo, pillar_servo)
   if s_done:
    ps["p6_reset_done"] = True
   if asv is not None and ps["arm_on"]:
    cmd, rel_z, _ = asv.step_outrigger(organism, ctx=ctx, stance_side=st, phase=ph_lbl, base_cmd=cmd, relaxed_zones=rel_z, is_stowing_override=True, anterior_pitch_trim_nm=0.0)
   abd_now = max(abs(float(q.get("sh_L_ry", 0.0))), abs(float(q.get("sh_R_ry", 0.0))))
   if ps["p6_reset_done"] and abd_now <= 0.26:
    pa["completed_all"] = True
    pa["p6_final_arm_tau_nm"] = max((abs(v) for k, v in cmd.items() if k.startswith(_ARM_PREF)), default=0.0)
    done = True
  pads_end = getattr(soles, "plantar_pads_n", None) or getattr(soles, "pads_n", {})
  pa["final_dy_m"], pa["final_dx_m"] = dy, dx
  pa["final_force_diff_n"] = abs(fn_st - fn_sw)
  pa["final_heel_st_n"] = float(pads_end.get(f"heel_{st}", 0.0))
  pa["final_heel_sw_n"] = float(pads_end.get(f"heel_{sw}", 0.0))
  pa["final_arm_abd_rad"] = max(abs(float(q.get("sh_L_ry", 0.0))), abs(float(q.get("sh_R_ry", 0.0))))
  w_arm_n = float(ctx.get("arm_outrigger", {}).get("w_arm", 0.0))
  ctx["last_track_4"] = build_track_4_frame_record(
   ph_lbl,
   ["Servo_PlumbedSpineAndNeck", "Servo_UnipedalSphericalPillar", f"Atom_UnipedalAnteriorStepProbe({sw})"] + ([f"Servo_BilateralArmBalanceOutrigger({st})"] if ps["arm_on"] and w_arm_n > 1e-3 else []),
   {"axial": "subconscious", "leg_L": "subconscious", "leg_R": "subconscious", "arms": "subconscious"},
   cmd, cmd, prop, soles,
   {"stage": ps["stage"], "dy_cm": round(100.0 * dy, 1), "dx_cm": round(100.0 * dx, 1), "tripod_s": round(float(pa["max_tripod_dwell_s"]), 3)},
  )
  return cmd, exp_s, rel_z, ph_lbl, done
def _med_f(vals: list, default: float = 0.0) -> float:
 if not vals:
  return float(default)
 sv = sorted(float(x) for x in vals)
 m = len(sv) // 2
 return sv[m] if (len(sv) % 2 == 1) else 0.5 * (sv[m - 1] + sv[m])
def reset_step_euclidean_odometry_window(ctx: dict, nominal_lane_m: float = 0.176) -> dict:
 od = ctx.setdefault("ego_odometry", {"steps": [], "parallel_close_residual_m": 0.0, "cumulative_chord_m": 0.0, "euclidean_ego_distance_m": 0.0})
 ctx.setdefault("step_chords_m", [float(s["chord_m"]) for s in od.get("steps", [])])
 ctx.setdefault("euclidean_ego_walk_m", float(od.get("euclidean_ego_distance_m", 0.0)))
 od["_win"] = {"nominal_lane_m": float(nominal_lane_m), "probe_lanes_m": [], "split_r2d_m": [], "fallback_r2d_m": [], "last_tick": -1}
 return od
def sample_step_euclidean_odometry(ctx: dict, prop, soles) -> None:
 od = ctx.get("ego_odometry")
 if not isinstance(od, dict) or "_win" not in od:
  od = reset_step_euclidean_odometry_window(ctx)
 w = od["_win"]
 tk = int(ctx.get("_ego_vel_tick", 0))
 if w.get("last_tick") == tk:
  return
 w["last_tick"] = tk
 dx_lr, dy_lr = float(prop.left_rel_right_xy_m[0]), float(prop.left_rel_right_xy_m[1])
 if abs(dy_lr) < 0.065:
  return
 ln, rn = float(soles.left_n), float(soles.right_n)
 lo_n, hi_n = min(ln, rn), max(ln, rn)
 if 10.0 <= lo_n <= 85.0 and hi_n >= 480.0 and len(w["probe_lanes_m"]) < 400:
  w["probe_lanes_m"].append(clamp(abs(dx_lr), 0.135, 0.225))
 if lo_n >= 60.0 and len(w["fallback_r2d_m"]) < 600:
  r2 = math.hypot(dx_lr, dy_lr)
  w["fallback_r2d_m"].append(r2)
  if lo_n >= 110.0:
   w["split_r2d_m"].append(r2)
def commit_step_euclidean_odometry(ctx: dict, prop, lead_side: str, nominal_lane_m: float = 0.176) -> dict:
 od = ctx.get("ego_odometry")
 if not isinstance(od, dict) or "_win" not in od:
  od = reset_step_euclidean_odometry_window(ctx, nominal_lane_m=nominal_lane_m)
 w = od["_win"]
 rs = w["split_r2d_m"] or w["fallback_r2d_m"]
 w_ref = _med_f(w["probe_lanes_m"], float(w.get("nominal_lane_m", nominal_lane_m)))
 r_med = _med_f(rs, 0.0)
 chord_m = math.sqrt(max(0.0, r_med * r_med - w_ref * w_ref)) if rs else 0.0
 dy_end = float(prop.left_rel_right_xy_m[1])
 if abs(dy_end) < 0.055:
  od["parallel_close_residual_m"] = round(-0.5 * dy_end if lead_side == "R" else 0.5 * dy_end, 5)
 rec = {"step_index": len(od["steps"]) + 1, "lead_side": str(lead_side), "chord_m": round(chord_m, 5), "calibrated_lane_m": round(w_ref, 4), "r_2d_median_m": round(r_med, 5)}
 od["steps"].append(rec)
 cum = sum(float(s["chord_m"]) for s in od["steps"])
 od["cumulative_chord_m"] = round(cum, 5)
 od["euclidean_ego_distance_m"] = round(max(0.0, cum + float(od.get("parallel_close_residual_m", 0.0))), 5)
 ctx["step_chords_m"] = [float(s["chord_m"]) for s in od["steps"]]
 ctx["euclidean_ego_walk_m"] = od["euclidean_ego_distance_m"]
 return rec
