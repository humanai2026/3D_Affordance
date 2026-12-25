# -*- coding: utf-8 -*-
# subconscious_step_atoms.py v1.8.1 (SWM-7 REM-7 Step-1: Closed-Chain Yaw Conservation + <12N Liftoff Peel + Clean Arm Stow)
import math
import numpy as np
from subconscious_core import (
 BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD, ReadOnlySubconsciousBlock,
 Servo_BilateralArmBalanceOutrigger, Servo_PlumbedSpineAndNeck, Servo_UnipedalSphericalPillar,
 build_track_4_frame_record, clamp, closed_chain_stance_hip_rz_target, cos_ramp, min_jerk,
 open_chain_leg_gravity_ff, open_chain_swing_hip_rz_target, read_right_rel_left_xy, update_ego_velocities,
)
from subconscious_rock_atoms import Atom_Bipedal2DWeightRock, summarize_rock_audit
SUBCONSCIOUS_STEP_ATOMS_VERSION = "1.8.1"
_ARM_PREF = ("clav_", "sh_", "elbow_", "forearm_", "wrist_")
def summarize_step_close_audit(ctx: dict) -> dict:
 a = ctx.get("step_close_audit") or {}
 nf = float(a.get("initial_trail_y_m", 0.0)) - float(a.get("final_trail_y_m", 0.0))
 ls = abs(float(a.get("final_dx_m", -0.168)))
 p5s = float(a.get("p5_trail_share_sum", 0.0)) / max(1, int(a.get("p5_steps", 0))) if int(a.get("p5_steps", 0)) > 0 else 0.0
 g = {
  "gate_all_6_phases_completed": int(a.get("completed_phases", 0)) == 6,
  "gate_liftoff_gated_below_5n": float(a.get("liftoff_trail_sole_n", 999.0)) < 5.0,
  "gate_swing_foot_clean_airborne_0n_and_ge_35mm_clr": float(a.get("min_p2_trail_sole_n", 999.0)) == 0.0 and float(a.get("max_ego_trail_clr_m", 0.0)) >= 0.035,
  "gate_lighthouse_continuously_planted": float(a.get("min_st_sole_n", 0.0)) >= 180.0,
  "gate_full_sole_tripod_flush_200ms_before_settle": bool(a.get("tripod_flush_confirmed", False)) and float(a.get("max_p3_dwell_s", 0.0)) >= 0.195,
  "gate_net_forward_pull_up_ge_8cm": nf >= 0.080,
  "gate_no_overstep_relaxed_sagittal_corridor": -0.020 <= float(a.get("final_trail_y_m", 0.0)) <= 0.075,
  "gate_relaxed_baby_lateral_span_115_to_260mm": 0.115 <= ls <= 0.260,
  "gate_p5_relaxed_bipedal_share_and_0nm_arms": 0.34 <= p5s <= 0.66 and (float(a.get("p5_max_arm_tau_nm", 99.0)) <= 1e-4 if bool(a.get("stow_arms_at_end", True)) else True),
 }
 if bool(a.get("arm_assist_active", True)) and bool(a.get("stow_arms_at_end", True)):
  g["gate_arm_pole_deployed_and_stowed"] = float(a.get("max_arm_abd_rad", 0.0)) >= 0.72 and float(a.get("final_arm_abd_rad", 9.9)) <= 0.32
 return {"qualia_id": "FEEL_PLANTAR_FULL_SOLE_TRIPOD_FLUSH_001", "lighthouse_side": a.get("lighthouse_side", "L"), "net_forward_step_m": round(nf, 4), "final_lateral_span_m": round(ls, 4), "peak_swing_clearance_m": round(float(a.get("max_ego_trail_clr_m", 0.0)), 4), "sustained_touchdown_sole_n": round(float(a.get("touchdown_trail_sole_n", 0.0)), 2), "p5_trailing_share": round(p5s, 4), **g, "all_step_close_gates_pass": all(g.values())}
class Atom_StepCloseToLighthouse(ReadOnlySubconsciousBlock):
 CLASS_ID, INHERITANCE_LAYER, MOTION_MATURITY, MORPHOLOGY_MATURITY = "Atom_StepCloseToLighthouse", "Human", "invariante_multi_move", "kandidat_1_body"
 QUALIA_ID = "FEEL_PLANTAR_FULL_SOLE_TRIPOD_FLUSH_001"
 SUPPORTED_ASSIST_MODES = ("auto_economy", "economy_arm_outrigger", "pure_minimal")
 DEFAULT_PARAMS = {
  "lighthouse_side": "auto", "assist_mode": "auto_economy", "shift_duration_s": 2.50, "swing_pull_duration_s": 1.65,
  "tripod_dwell_req_s": 0.200, "settle_duration_s": 1.85, "final_stand_dwell_s": 0.85, "target_lateral_span_m": 0.168, "skip_p0_tare": False, "stow_arms_at_end": True,
  "anterior_arm_trim_scale_nm": -1.95, "kp_hip": 55.0, "kp_knee": 56.0, "kp_ankle": 46.0, "kp_yaw": 42.0, "kp_mtp": 40.0, "hip_capsule_k": 15.1,
 }
 DOF_SIGNATURE = ("lighthouse_leg_8dof", "trailing_swing_to_tripod_8dof", "spine_3syn", "neck_3dof", "arms_0nm_or_outrigger_8dof")
 def __init__(self, **override_params):
  exp_sh = "shift_duration_s" in override_params
  exp_yw = "kp_yaw" in override_params
  super().__init__(**override_params)
  object.__setattr__(self, "_explicit_shift_dur", exp_sh)
  object.__setattr__(self, "_explicit_kp_yaw", exp_yw)
 def _validate_params(self, merged: dict) -> None:
  if merged.get("lighthouse_side") not in ("auto", "L", "R"): raise ValueError(f"Unsupported lighthouse_side={merged.get('lighthouse_side')!r}")
  if merged.get("assist_mode") not in self.SUPPORTED_ASSIST_MODES: raise ValueError(f"Unsupported assist_mode={merged.get('assist_mode')!r}")
  if max(float(merged[k]) for k in ("kp_hip", "kp_knee", "kp_ankle", "kp_yaw", "kp_mtp")) > BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD:
   raise ValueError("D2-NO-GO VIOLATION: StepClose Kp > 58.0 Nm/rad!")
  if float(merged["tripod_dwell_req_s"]) < 0.12:
   raise ValueError("D2-NO-GO VIOLATION: tripod_dwell_req_s < 0.12 s!")
 def start(self, ctx: dict, q_now: dict = None, bal_now=None, organism=None) -> None:
  ctx["step_close_state"], ctx["step_close_audit"] = {"init": False}, {}
 def _swing_cmd(self, sc, ctx, bal, q, qd, prx, pry, dxd, dyd, zd, rsw, toe, hry_ff=0.0, akp=None, kkp=52.0, roff=0.0) -> dict:
  p, st, sw, sgn = self._params, sc["st"], sc["sw"], sc["sgn"]
  kph, kpy, kpm, kcap = float(p["kp_hip"]), float(sc["kpy_eff"]), float(p["kp_mtp"]), float(p["hip_capsule_k"])
  ak = float(p["kp_ankle"]) if akp is None else float(akp)
  l1, l2, hx, sw_sc, wl = sc["l1"], sc["l2"], sc["hip_half_x"], sc["scale_w"], sc["w_leg"]
  hst, kst = float(q[f"hip_{st}_rx"]), float(q[f"knee_{st}_rx"])
  yh, zh = -(l1 * math.sin(prx + hst) + l2 * math.sin(prx + hst + kst)), (l1 * math.cos(prx + hst) + l2 * math.cos(prx + hst + kst)) + 2.0 * hx * math.sin(sgn * pry)
  dyh, dzh = (dyd + clamp(0.48 * (dyd - float(rsw[1])) + sc["int_dy"], -0.032, 0.032)) - yh, max(0.55, zh - zd)
  rd = max(math.hypot(dyh, dzh), 1e-4)
  sl = clamp(rd, abs(l1 - l2) + 0.040, l1 + l2 - 0.0012) / rd
  dyh, dzh, d = dyh * sl, dzh * sl, rd * sl
  kr = clamp(math.acos(clamp((d * d - l1 * l1 - l2 * l2) / (2.0 * l1 * l2), -0.995, 0.9998)), 0.04, 1.65)
  hr = clamp(math.atan2(dyh, dzh) - math.atan2(l2 * math.sin(kr), l1 + l2 * math.cos(kr)) - prx, -1.45, 0.42)
  tff, kff = open_chain_leg_gravity_ff(prx, hr, kr, scale_w=sw_sc, include_prx_in_thigh=True)
  hry = clamp(-pry + sgn * hry_ff - clamp(0.95 * (dxd - float(rsw[0])) + sc["int_dx"], -0.115, 0.115) / max(zh, 0.65), -0.38, 0.38)
  arx, ary = -(prx + hr + kr) + toe, -(pry + hry) + roff
  hrz_t = float(sc["hrz_touch"]) if sc.get("hrz_touch") is not None else open_chain_swing_hip_rz_target(ctx, bal, q, sw, max_corr_rad=0.28)
  return {
   f"hip_{sw}_rx": tff + kph * (hr - float(q[f"hip_{sw}_rx"])) - 5.8 * float(qd[f"hip_{sw}_rx"]),
   f"knee_{sw}_rx": kff + kkp * (kr - float(q[f"knee_{sw}_rx"])) - 5.2 * float(qd[f"knee_{sw}_rx"]),
   f"hip_{sw}_ry": 0.35 * wl * math.sin(pry + hry) + kcap * hry + kph * (hry - float(q[f"hip_{sw}_ry"])) - 5.5 * float(qd[f"hip_{sw}_ry"]),
   f"hip_{sw}_rz": kpy * (hrz_t - float(q[f"hip_{sw}_rz"])) - 4.5 * float(qd[f"hip_{sw}_rz"]),
   f"ankle_{sw}_rx": ak * (arx - float(q[f"ankle_{sw}_rx"])) - 3.6 * float(qd[f"ankle_{sw}_rx"]),
   f"ankle_{sw}_ry": min(40.0, ak) * (ary - float(q[f"ankle_{sw}_ry"])) - 3.2 * float(qd[f"ankle_{sw}_ry"]),
   f"ankle_{sw}_rz": 34.0 * (-float(q[f"ankle_{sw}_rz"])) - 2.8 * float(qd[f"ankle_{sw}_rz"]),
   f"mtp_{sw}_rx": kpm * (-0.4 * min(0.0, toe) - float(q[f"mtp_{sw}_rx"])) - 2.2 * float(qd[f"mtp_{sw}_rx"]),
  }
 def _bipedal_cmd(self, sc, bal, soles, q, qd, rsw, r_ref, v_ref, a_ref, w_sw_ff, kstg, kswg, ystl, yswl, q_ref, m_ff_sw=0.0, settle=False, vel_mid=None) -> dict:
  p, st, sw = self._params, sc["st"], sc["sw"]
  kph, kpk, kpa, kpy, kpm, kcap = float(p["kp_hip"]), float(p["kp_knee"]), float(p["kp_ankle"]), float(sc["kpy_eff"]), float(p["kp_mtp"]), float(p["hip_capsule_k"])
  wt, mh, hc, hx_s = sc["w_tot"], sc["m_hat"], sc["h_com"], sc["hip_half_x"]
  sw_s = clamp(0.75 * w_sw_ff + 0.25 * sc["sw_share_filt"], 0.05, 0.95) if settle else sc["sw_share_filt"]
  st_s, ast_p, asw_p = 1.0 - sw_s, -0.5 * rsw, 0.5 * rsw
  cx, cy = float(bal.com_rel_midfoot_xy[0]), float(bal.com_rel_midfoot_xy[1])
  vx, vy = (float(vel_mid[0]), float(vel_mid[1])) if vel_mid is not None else (float(bal.com_vel_xy[0]), float(bal.com_vel_xy[1]))
  xc = float(r_ref[0]) - (hc / 9.81) * float(a_ref[0]) + ((wt + 420.0) / wt) * (cx - float(r_ref[0])) + (195.0 / wt) * (vx - float(v_ref[0]))
  yc = float(r_ref[1]) - (hc / 9.81) * float(a_ref[1]) + ((wt + 420.0) / wt) * (cy - float(r_ref[1])) + (205.0 / wt) * (vy - float(v_ref[1]))
  tay = wt * (xc - (st_s * float(ast_p[0]) + sw_s * float(asw_p[0])))
  tax = wt * ((st_s * float(ast_p[1]) + sw_s * float(asw_p[1])) - yc)
  tff_st, tff_sw, wst2, wsw2 = st_s * wt * (-ystl), sw_s * wt * (-yswl), st_s * st_s, sw_s * sw_s + 1e-6
  trem, prxe, prye, pw = tax - (tff_st + tff_sw), float(bal.pelvis_pitch_rad) - sc["prx_tare"], float(bal.pelvis_roll_rad), bal.pelvis_omega
  hx_v = clamp(float(bal.hat_rel_hip_mid_xy[0]), -0.022, 0.022) if settle else float(bal.hat_rel_hip_mid_xy[0])
  hy_v, tr_ry = float(bal.hat_rel_hip_mid_xy[1]), (2.0 * (w_sw_ff if st == "L" else (1.0 - w_sw_ff)) - 1.0) * hx_s * wt
  fn_st, fn_sw, out = float(soles.left_n if st == "L" else soles.right_n), float(soles.right_n if st == "L" else soles.left_n), {}
  for s, ws, fnm, wt_a, t_ff, kg, mff, mlv in ((st, st_s, fn_st, wst2 / (wst2 + wsw2), tff_st, kstg, 0.0, 0.095), (sw, sw_s, fn_sw, wsw2 / (wst2 + wsw2), tff_sw, kswg, m_ff_sw, 0.110)):
   fg, dk = cos_ramp((fnm - 15.0) / 65.0), kg - float(q_ref[f"knee_{s}_rx"])
   qpw, ag, hg = ((0.32 + 0.68 * (1.0 - fg)) if settle else (1.0 - fg)), float(q_ref[f"ankle_{s}_rx"]) - 0.5 * dk, float(q_ref[f"hip_{s}_rx"]) - 0.5 * dk
   tcop, ayc = clamp(t_ff + ws * trem, -0.032 * fnm, mlv * fnm), (min(15.0, 0.025 * fnm) if settle else min(16.2, 0.031 * fnm))
   out.update({
    f"ankle_{s}_rx": fg * tcop + (1.0 - 0.78 * fg) * kpa * (ag - float(q[f"ankle_{s}_rx"])) - (6.0 + 18.0 * fg) * float(qd[f"ankle_{s}_rx"]),
    f"ankle_{s}_ry": fg * clamp(wt_a * tay, -ayc, ayc) + (1.0 - 0.75 * fg) * 38.0 * (float(q_ref[f"ankle_{s}_ry"]) - float(q[f"ankle_{s}_ry"])) - (4.0 + 12.0 * fg) * float(qd[f"ankle_{s}_ry"]),
    f"ankle_{s}_rz": (14.0 + 34.0 * ws) * (float(q_ref[f"ankle_{s}_rz"]) - float(q[f"ankle_{s}_rz"])) - (3.5 + 3.0 * ws) * float(qd[f"ankle_{s}_rz"]),
    f"mtp_{s}_rx": 0.045 * max(0.0, (tcop + 0.005 * ws * wt) / 0.145) + mff + kpm * (float(q_ref[f"mtp_{s}_rx"]) - float(q[f"mtp_{s}_rx"])) - 3.5 * float(qd[f"mtp_{s}_rx"]),
    f"knee_{s}_rx": -8.0 * ws - 90.0 * ws * math.sin(float(q[f"knee_{s}_rx"]) - kg) + kpk * (kg - float(q[f"knee_{s}_rx"])) - (8.0 + 18.0 * fg) * float(qd[f"knee_{s}_rx"]),
    f"hip_{s}_rx": fg * (ws * mh * 9.81 * (-hy_v) + kph * prxe + 68.0 * sc["int_prx"] + 24.0 * float(pw[0])) + (1.0 - fg) * kph * (hg - float(q[f"hip_{s}_rx"])) + kcap * clamp(float(q[f"hip_{s}_rx"]) - hg, -0.25, 0.25) - 6.5 * float(qd[f"hip_{s}_rx"]),
    f"hip_{s}_ry": fg * (ws * (mh * 9.81 * hx_v + tr_ry) + kph * prye + 68.0 * sc["int_pry"] + 24.0 * float(pw[1])) + qpw * kph * (float(q_ref[f"hip_{s}_ry"]) - float(q[f"hip_{s}_ry"])) + kcap * clamp(float(q[f"hip_{s}_ry"]), -0.25, 0.25) - 7.5 * float(qd[f"hip_{s}_ry"]),
    f"hip_{s}_rz": (0.25 + 0.75 * ws) * (kpy * (float(q_ref[f"hip_{s}_rz"]) - float(q[f"hip_{s}_rz"])) + 12.0 * float(pw[2])) - 6.5 * float(qd[f"hip_{s}_rz"]),
   })
  return out
 def step(self, organism, timeline, ctx: dict, spine_servo: Servo_PlumbedSpineAndNeck, pillar_servo: Servo_UnipedalSphericalPillar, arm_servo=None):
  if "step_close_state" not in ctx: self.start(ctx, organism=organism)
  bal, soles, prop = organism.get_balance_loss(), organism.get_sole_sense(), organism.get_proprioception()
  q, qd, dt = prop.qpos, prop.qvel, float(ctx["dt"])
  update_ego_velocities(ctx, bal, q, soles)
  p = self._params
  if not ctx["step_close_state"].get("init"):
   dx_rl, dy_rl = read_right_rel_left_xy(prop)
   req = str(p["lighthouse_side"])
   st = req if req in ("L", "R") else (("L" if dy_rl > 0.0 else "R") if abs(dy_rl) > 0.05 else (organism.resolve_stance_side("auto") if hasattr(organism, "resolve_stance_side") else "L"))
   sw, sgn = ("R" if st == "L" else "L"), (1.0 if st == "L" else -1.0)
   sw_w, st_w = ("right", "left") if st == "L" else ("left", "right")
   bs = ctx.get("body_schema") or (organism.get_body_kinematic_schema() if hasattr(organism, "get_body_kinematic_schema") else {})
   m_tot = float(bs.get("total_mass_kg", 60.0))
   wt = m_tot * 9.81
   sc_w = wt / 588.6
   rsw0 = (dx_rl, dy_rl) if st == "L" else (-dx_rl, -dy_rl)
   chord0 = math.hypot(float(rsw0[0]), float(rsw0[1]))
   is_pose_diag = getattr(organism, "_pose_mode", "neutral_stand") in ("diagonal_stand_L_fwd", "diagonal_stand_R_fwd")
   t_sh_eff = float(p["shift_duration_s"])
   if not getattr(self, "_explicit_shift_dur", False) and not is_pose_diag and chord0 >= 0.215:
    t_sh_eff = max(t_sh_eff, 3.30 if st == "L" else 3.15)
   kpy_eff = max(float(p["kp_yaw"]), 54.0) if (not getattr(self, "_explicit_kp_yaw", False) and (st == "L" or not is_pose_diag) and chord0 >= 0.215) else float(p["kp_yaw"])
   cst0 = bal.com_rel_left_xy if st == "L" else bal.com_rel_right_xy
   prxt = clamp(float(bal.pelvis_pitch_rad), -0.015, 0.015)
   ctx["rz_latched"][st] = False
   for ik in ("int_x", "int_y", "int_prx", "int_pry", "int_rz"): ctx[ik] = 0.0
   am = str(p["assist_mode"])
   arm_on = False if am == "pure_minimal" else (organism.select_economy_assist_mode(hands_occupied=bool(ctx.get("hands_occupied", False)), arm_assist_permitted=True) == "economy_arm_outrigger" if (am == "auto_economy" and hasattr(organism, "select_economy_assist_mode")) else True)
   arm_i = Servo_BilateralArmBalanceOutrigger(load_frac_start=0.70, load_frac_full=0.93, target_abduction_rad=1.04, stow_duration_s=1.18, return_touch_stow_gate_n=9.0) if arm_on else None
   if arm_i is not None: arm_i.reset_state(ctx, q)
   cm0 = np.array([clamp(float(bal.com_rel_midfoot_xy[0]), -0.02, 0.02), clamp(float(bal.com_rel_midfoot_xy[1]), -0.056, -0.032)])
   ctx["step_close_state"] = {
    "init": True, "st": st, "sw": sw, "sgn": sgn, "t_sh_eff": t_sh_eff, "kpy_eff": kpy_eff, "sw_pre_twisted": abs(float(q[f"hip_{sw}_rz"]) + float(q[f"ankle_{sw}_rz"])) > 0.22,
    "phases": ("P0_split_tare", f"P1_shift_to_front_{st_w}_pillar", f"P2_lift_and_pull_{sw_w}_foot_up", "P3_feather_tripod_flush_confirm", "P4_bumpless_bipedal_settle_and_stow", "P5_quiet_baby_stand_0nm_arms"),
    "m_tot": m_tot, "m_hat": float(bs.get("hat_mass_kg", 35.0 * sc_w)), "w_tot": wt, "scale_w": sc_w,
    "w_leg": float(bs.get("leg_weight_n", 122.72 * sc_w)), "h_com": float(bs.get("com_height_m", 0.88)),
    "hip_half_x": float(bs.get("hip_half_span_m", 0.095)), "l1": float(bs.get("thigh_length_m", 0.410)), "l2": float(bs.get("shank_length_m", 0.398)),
    "q_tare": dict(q), "q_sw_follow": dict(q), "q_land": dict(q), "p3_exit_cmd": {}, "prx_tare": prxt,
    "com_mid_p0": cm0, "com_mid_p4_0": cm0.copy(), "com_st_p0": np.array([float(cst0[0]), float(cst0[1])]),
    "dx_0": rsw0[0], "dy_0": clamp(rsw0[1], 0.10, 0.22), "z_0": 0.0, "k_st_0": float(q[f"knee_{st}_rx"]),
    "sw_share_filt": clamp(float(soles.right_n if st == "L" else soles.left_n) / max(float(soles.total_n), 220.0), 0.2, 0.8),
    "phase_idx": (1 if bool(p.get("skip_p0_tare", False)) else 0), "phase_t": 0.0, "stable_t": 0.0, "unweight_t": 0.0, "fn_sw_peel": float(soles.right_n if st == "L" else soles.left_n), "touch_dwell_t": 0.0, "z_press": 0.0,
    "int_prx": 0.0, "int_pry": 0.0, "int_dx": 0.0, "int_dy": 0.0, "i_share": 0.0, "toe_adapt": 0.0, "roll_adapt": 0.0,
    "hrz_touch": None, "p4_stow_active": False, "last_spine_err_x": 0.0, "arm_on": arm_on, "arm_i": arm_i,
   }
   ctx["step_close_audit"] = {
    "lighthouse_side": st, "arm_assist_active": arm_on, "stow_arms_at_end": bool(p.get("stow_arms_at_end", True)), "completed_phases": (2 if bool(p.get("skip_p0_tare", False)) else 1),
    "initial_dx_m": rsw0[0], "initial_trail_y_m": rsw0[1], "final_dx_m": rsw0[0], "final_trail_y_m": rsw0[1],
    "liftoff_trail_sole_n": 999.0, "touchdown_trail_sole_n": 0.0, "tripod_flush_confirmed": False, "max_p3_dwell_s": 0.0,
    "min_p2_trail_sole_n": 999.0, "max_ego_trail_clr_m": 0.0, "min_st_sole_n": 999.0,
    "max_arm_abd_rad": 0.0, "final_arm_abd_rad": 0.0, "min_anterior_arm_trim_nm": 0.0, "p5_max_arm_tau_nm": 0.0, "p5_steps": 0, "p5_trail_share_sum": 0.0,
   }
  sc, sa = ctx["step_close_state"], ctx["step_close_audit"]
  st, sw, sgn, phases, idx = sc["st"], sc["sw"], sc["sgn"], sc["phases"], sc["phase_idx"]
  wt, sc_w = sc["w_tot"], sc["scale_w"]
  fn_st, fn_sw = float(soles.left_n if st == "L" else soles.right_n), float(soles.right_n if st == "L" else soles.left_n)
  phase_lbl, hint = phases[idx], ("reset", "shift", "hold", "hold", "return", "reset")[idx]
  spine_cmd = spine_servo.compute(organism, bal, q, qd, sc["last_spine_err_x"], ctx["spine_rz_keys"])
  asv = sc["arm_i"] if sc["arm_i"] is not None else arm_servo
  if idx == 4 and bool(p.get("stow_arms_at_end", True)) and (sc.get("p4_stow_active") or (fn_st >= 85.0 * sc_w and fn_sw >= 85.0 * sc_w)):
   sc["p4_stow_active"] = True
  stow_ov = True if (idx == 4 and sc.get("p4_stow_active")) else None
  arm_cmd = asv.compute(organism, bal, soles, q, qd, stance_side=st, phase=hint, state=ctx, dt=dt, is_stowing_override=stow_ov)[0] if (asv is not None and sc["arm_on"]) else {}
  sc["phase_t"] += dt
  prx, pry = float(bal.pelvis_pitch_rad), float(bal.pelvis_roll_rad)
  dx_rl, dy_rl = read_right_rel_left_xy(prop)
  rsw = np.array([dx_rl, dy_rl] if st == "L" else [-dx_rl, -dy_rl], dtype=float)
  pads = getattr(soles, "plantar_pads_n", None) or getattr(soles, "pads_n", None) or {}
  sc["sw_share_filt"] += (dt / (0.018 + dt)) * (clamp(fn_sw / max(float(soles.total_n), 220.0), 0.0, 1.0) - sc["sw_share_filt"])
  vm_mid = ctx["vel_rel"]["mid"]
  v_mid = math.hypot(float(vm_mid[0]), float(vm_mid[1]))
  vx_st, vy_st = ctx["vel_rel"][st]
  v_st = math.hypot(float(vx_st), float(vy_st))
  cst = bal.com_rel_left_xy if st == "L" else bal.com_rel_right_xy
  cx_st, cy_st = float(cst[0]), float(cst[1])
  clr_sw = float(prop.ego_clearance_right_m if sw == "R" else prop.ego_clearance_left_m)
  heel_sw, bm_sw, bl_sw = float(pads.get(f"heel_{sw}", 0.0)), float(pads.get(f"ball_medial_{sw}", 0.0)), float(pads.get(f"ball_lateral_{sw}", 0.0))
  fore_sw = bm_sw + bl_sw + float(pads.get(f"hallux_{sw}", 0.0)) + float(pads.get(f"toes_{sw}", 0.0))
  fn_latch_g = float(sc.get("fn_sw_peel", fn_sw)) if idx == 1 else fn_sw
  if idx in (1, 2, 3) and fn_latch_g < (9.5 if idx == 1 else 22.0) * sc_w and not ctx["rz_latched"][st]:
   ctx["rz_latched"][st] = True
   ctx["tare_hip_rz"][st] = closed_chain_stance_hip_rz_target(ctx, q, st, gain=0.90, max_corr_rad=0.24, relax_ankle=True)
  leg_sw = tuple(f"{j}_{sw}_{a}" for j, a in (("hip", "rx"), ("hip", "ry"), ("hip", "rz"), ("knee", "rx"), ("ankle", "rx"), ("ankle", "ry"), ("ankle", "rz"), ("mtp", "rx")))
  leg_st = tuple(f"{j}_{st}_{a}" for j, a in (("ankle", "rx"), ("ankle", "ry"), ("ankle", "rz"), ("mtp", "rx"), ("knee", "rx"), ("hip", "rx"), ("hip", "ry"), ("hip", "rz")))
  fol_sw = tuple(f"{j}_{sw}_{a}" for j, a in (("hip", "rx"), ("hip", "ry"), ("hip", "rz"), ("ankle", "rx"), ("ankle", "ry"), ("ankle", "rz"), ("mtp", "rx")))
  yaw_sw_keys = (f"hip_{sw}_rz", f"ankle_{sw}_rz", f"ankle_{sw}_ry")
  cmd, adv, done, bp, w_arm_n = dict(spine_cmd), False, False, 0.0, float(ctx.get("arm_outrigger", {}).get("w_arm", 0.0))
  if idx == 1:
   T_sh = float(sc["t_sh_eff"])
   s, ds, d2s = min_jerk(sc["phase_t"], T_sh, 0.0, 1.0)
   prev_peel = float(sc.get("fn_sw_peel", fn_sw))
   if s >= 0.45 and fn_st >= 0.80 * wt:
    a_p = dt / ((0.012 if fn_sw < prev_peel else 0.110) + dt)
    sc["fn_sw_peel"] = prev_peel + a_p * (fn_sw - prev_peel)
   else:
    sc["fn_sw_peel"] = fn_sw
   fn_p = float(sc["fn_sw_peel"])
   af_align = cos_ramp((fn_p - 12.0 * sc_w) / (22.0 * sc_w))
   af_sag = cos_ramp((fn_p - 76.0 * sc_w) / (36.0 * sc_w))
   sag_sw_keys = (f"ankle_{sw}_rx", f"mtp_{sw}_rx")
   for rk in fol_sw:
    af_r = af_sag if rk in sag_sw_keys else af_align
    sc["q_sw_follow"][rk] = sc["q_sw_follow"].get(rk, float(q[rk])) + af_r * (float(q[rk]) - sc["q_sw_follow"].get(rk, float(q[rk])))
   ptw = bool(sc.get("sw_pre_twisted", False))
   u_hp = (cos_ramp((s - 0.44) / 0.28) * cos_ramp((105.0 * sc_w - fn_p) / (62.0 * sc_w))) if fn_st >= 0.78 * wt else 0.0
   dx_s, dy_s = (sgn * 0.004) - float(sc["com_st_p0"][0]), -0.042 - float(sc["com_st_p0"][1])
   dk_base = 0.22 * cos_ramp((s - 0.52) / 0.48)
   dk_hp = 0.055 * u_hp
   dk_s = dk_base + dk_hp
   xsg, ysg, kstr = float(sc["com_st_p0"][0]) + dx_s * s, float(sc["com_st_p0"][1]) + dy_s * s, sc["q_tare"][f"knee_{st}_rx"] + 0.02 * math.sin(math.pi * s)
   u_rel = cos_ramp((21.0 * sc_w - fn_p) / (15.0 * sc_w)) if (ptw and fn_st >= 0.88 * wt and fn_p < 21.0 * sc_w) else 0.0
   c_dk_ank = 0.5 * dk_s + 0.095 * u_hp
   c_dk_hip = 0.5 * dk_base + 0.15 * dk_hp - 0.22 * u_rel * dk_base
   hrz_sw_p1 = clamp(sc["q_sw_follow"][f"hip_{sw}_rz"] + 0.55 * u_rel * float(q[f"ankle_{sw}_rz"]), -0.36, 0.36) if u_rel > 0.0 else sc["q_sw_follow"][f"hip_{sw}_rz"]
   mtp_sw_p1 = (1.0 - u_hp) * float(sc["q_sw_follow"][f"mtp_{sw}_rx"]) - 0.11 * u_hp
   qp1 = {**sc["q_tare"], **sc["q_sw_follow"], f"ankle_{sw}_rx": sc["q_sw_follow"][f"ankle_{sw}_rx"] + c_dk_ank, f"hip_{sw}_rx": sc["q_sw_follow"][f"hip_{sw}_rx"] + c_dk_hip, f"hip_{sw}_rz": hrz_sw_p1, f"mtp_{sw}_rx": mtp_sw_p1, f"hip_{st}_rz": closed_chain_stance_hip_rz_target(ctx, q, st, gain=0.45, max_corr_rad=0.14)}
   yswl_p1 = float(sc["com_mid_p0"][1]) - 0.055 * s - 0.048 * u_hp
   mff_p1 = (1.0 - u_hp) * 1.8 * s * cos_ramp((fn_p - 48.0) / 80.0)
   bil = self._bipedal_cmd(sc, bal, soles, q, qd, rsw, -0.5 * rsw + np.array([xsg, ysg]), np.array([dx_s * ds, dy_s * ds]), np.array([dx_s * d2s, dy_s * d2s]), 0.5 * (1.0 - s), kstr, sc["q_tare"][f"knee_{sw}_rx"] + dk_s + 0.05 * u_rel, float(sc["com_mid_p0"][1]) * (1.0 - s) - 0.042 * s, yswl_p1, qp1, mff_p1, vel_mid=vm_mid)
   if u_hp > 0.0:
    bil[f"ankle_{sw}_rx"] += 2.4 * sc_w * u_hp * cos_ramp((fn_p - 6.0 * sc_w) / (18.0 * sc_w))
   if u_rel > 0.0:
    bil[f"hip_{sw}_rz"] -= u_rel * (0.25 + 0.75 * sc["sw_share_filt"]) * 12.0 * float(bal.pelvis_omega[2])
    bil[f"knee_{sw}_rx"] += 2.8 * sc_w * u_rel
   if (s >= 0.85 or (s >= 0.68 and fn_st >= 0.92 * wt)) and fn_st >= 0.88 * wt and fn_p < 32.0 * sc_w: sc["unweight_t"] = min(0.75, sc["unweight_t"] + dt)
   bp, sp = cos_ramp((s - 0.55) / 0.42), cos_ramp(sc["unweight_t"] / 0.50)
   bp_yaw = bp * cos_ramp((11.0 * sc_w - fn_p) / (8.0 * sc_w))
   sp_yaw = sp * cos_ramp((9.0 * sc_w - fn_p) / (6.0 * sc_w))
   sp_lat = sp * cos_ramp((8.5 * sc_w - fn_p) / (5.5 * sc_w))
   sp_sag = sp * max(cos_ramp((6.5 * sc_w - fn_p) / (4.5 * sc_w)), cos_ramp((sc["phase_t"] - (T_sh - 0.24)) / 0.22) * cos_ramp((14.0 * sc_w - fn_p) / (9.0 * sc_w)))
   swc_rx_br, swc_ry_br = bil[f"hip_{sw}_rx"], 0.0
   if sp > 1e-3:
    swc = self._swing_cmd(sc, ctx, bal, q, qd, prx, pry, float(rsw[0]), float(rsw[1]) - (0.01 * sp if fn_sw < 1.0 else 0.0), 0.022 * sp, rsw, 0.06 * (1.0 - sp) - 0.05 * sp)
    g_lat_rel = 1.0 - cos_ramp((8.5 * sc_w - fn_p) / (5.5 * sc_w))
    swc[f"hip_{sw}_ry"] -= g_lat_rel * 0.35 * sc["w_leg"] * math.sin(pry + float(q[f"hip_{sw}_ry"]))
    if fn_sw > 0.2: swc[f"knee_{sw}_rx"] = max(swc[f"knee_{sw}_rx"], bil[f"knee_{sw}_rx"])
    for rk in leg_sw:
     w_rk = sp_yaw if rk in yaw_sw_keys else (sp_lat if rk == f"hip_{sw}_ry" else sp_sag)
     bil[rk] = (1.0 - w_rk) * bil[rk] + w_rk * swc[rk]
    swc_rx_br, swc_ry_br = bil[f"hip_{sw}_rx"], sp_lat * swc[f"hip_{sw}_ry"]
   fn_pil_sw = (25.0 * sc_w - (25.0 * sc_w - fn_p) * cos_ramp((10.0 * sc_w - fn_p) / (7.5 * sc_w))) if fn_p > 2.5 * sc_w else fn_p
   pil = pillar_servo.compute_unipedal_pillar(st=st, bal_s=bal, q_s=q, qd_s=qd, cx_st=cx_st + 0.022 * float(vx_st), cy_st=cy_st + 0.022 * float(vy_st), vx_st=float(vx_st), vy_st=float(vy_st), x_goal=xsg, y_goal=ysg, pry_ref=sgn * 0.022 * bp, k0_st=kstr, tare_prx=sc["prx_tare"], sw_hip_q=float(q[f"hip_{sw}_rx"]), sw_hip_rx_cmd=swc_rx_br, sw_hip_ry_cmd=swc_ry_br, state=ctx, dt=dt, w_tot=wt, w0=ctx["w0"], fn_st=fn_st, fn_sw=fn_pil_sw)
   yaw_st_keys = (f"hip_{st}_rz", f"ankle_{st}_rz")
   for lk in leg_st:
    w_lk = bp_yaw if lk in yaw_st_keys else bp
    bil[lk] = (1.0 - w_lk) * bil[lk] + w_lk * pil[lk]
   cmd.update(bil)
   sc["last_spine_err_x"], ex_sw = cx_st - xsg, max(0.0, round(0.5 * (1.0 - s) * (1.0 - sp) * wt, 1))
   exp_soles = [round(wt - ex_sw, 1), ex_sw] if st == "L" else [ex_sw, round(wt - ex_sw, 1)]
   relaxed = [f"leg_{sw}_tactile_feeler"] if (fn_sw < 22.0 and fn_st >= 0.85 * wt) else []
   if sc["phase_t"] >= T_sh and fn_sw < 5.0 and fn_st >= 550.0 * sc_w and v_st < 0.055:
    sa["liftoff_trail_sole_n"], sc["dx_0"], sc["dy_0"], sc["z_0"], sc["k_st_0"], sc["hrz_touch"], adv = fn_sw, float(rsw[0]), float(rsw[1]), max(0.0, clr_sw), float(q[f"knee_{st}_rx"]), None, True
  elif idx in (2, 3):
   T_sw = float(p["swing_pull_duration_s"])
   sl, sf, sp = cos_ramp(sc["phase_t"] / 0.65), min_jerk(max(0.0, sc["phase_t"] - 0.45), T_sw, 0.0, 1.0)[0], min_jerk(sc["phase_t"], 0.70, 0.0, 1.0)[0]
   if idx == 2:
    sc["hrz_touch"] = None
    dxd, dyd, zd = -sgn * float(p["target_lateral_span_m"]), (1.0 - sf) * sc["dy_0"] + 0.018 * sf, (1.0 - sl) * sc["z_0"] + 0.048 * sl + 0.018 * math.sin(math.pi * sf)
    kstd, pryr, toe, akp, kkp, hff, xgst = (1.0 - sf) * sc["k_st_0"] + 0.165 * sf, sgn * 0.022 * (1.0 - 0.35 * sf), -0.085 * math.sin(math.pi * clamp(0.15 + 0.85 * sf, 0.0, 1.0)), float(p["kp_ankle"]), 52.0, 0.085 * sl, sgn * (0.004 * (1.0 - sf) - 0.006 * sf)
    sc["int_dx"], sc["int_dy"] = clamp(sc["int_dx"] + 0.35 * (dxd - float(rsw[0])) * dt, -0.04, 0.04), clamp(sc["int_dy"] + 0.25 * (dyd - float(rsw[1])) * dt, -0.022, 0.022)
   else:
    if fn_sw >= 6.0 and sc.get("hrz_touch") is None:
     sc["hrz_touch"] = float(q[f"hip_{sw}_rz"])
    np_f = (fn_sw < 12.0 or heel_sw < 1.0 or fore_sw < 1.5) and fn_sw < 24.0
    fl_p3 = bool(p.get("skip_p0_tare", False))
    sc["z_press"] = clamp(sc["z_press"] + (-0.016 if np_f else (((0.034 if (fl_p3 and fn_sw > 36.0) else 0.014)) if fn_sw > 28.0 else 0.0)) * dt, -0.022, 0.040 if (fl_p3 and (fn_sw > 36.0 or sc["z_press"] > 0.012)) else 0.012) if sc["phase_t"] > 0.45 else 0.0
    if fn_sw > 1.0:
     sc["toe_adapt"] = clamp(sc["toe_adapt"] + (0.16 if (heel_sw > 1.0 and fore_sw < 2.0) else (-0.12 if (fore_sw > 3.5 and heel_sw < 1.0) else 0.0)) * dt, -0.04, 0.065)
     sc["roll_adapt"] = clamp(sc["roll_adapt"] + sgn * (-0.12 if (bm_sw > 0.6 and bl_sw < 0.3) else (0.12 if (bl_sw > 0.6 and bm_sw < 0.3) else 0.0)) * dt, -0.055, 0.055)
    lat_w = float(p["target_lateral_span_m"])
    w_lo, w_hi = min(0.152, max(0.128, lat_w - 0.024)), max(0.190, min(0.225, lat_w + 0.022))
    dxd = clamp(sc["dx_0"], -w_hi, -w_lo) if sgn > 0 else clamp(sc["dx_0"], w_lo, w_hi)
    dyd, zd, kstd, pryr = sc["dy_0"], (1.0 - sp) * sc["z_0"] - 0.002 * sp + sc["z_press"], sc["k_st_0"], sgn * 0.014 * (1.0 - 0.4 * sp)
    toe, akp, kkp, hff, xgst = 0.018 * sp + sc["toe_adapt"], (16.0 if fn_sw > 1.0 else float(p["kp_ankle"])), (20.0 if fn_sw > 1.5 else 52.0), 0.085, -sgn * 0.008
   swc = self._swing_cmd(sc, ctx, bal, q, qd, prx, pry, dxd, dyd, zd, rsw, toe, hry_ff=hff, akp=akp, kkp=kkp, roff=sc["roll_adapt"])
   if idx == 3 and fn_sw > 1.5: swc[f"ankle_{sw}_rx"], swc[f"knee_{sw}_rx"] = swc[f"ankle_{sw}_rx"] - 4.0 * float(qd[f"ankle_{sw}_rx"]), swc[f"knee_{sw}_rx"] - 7.0 * float(qd[f"knee_{sw}_rx"])
   fn_pil_p3 = min(fn_sw, 11.0 * sc_w) if (idx == 3 and bool(p.get("skip_p0_tare", False))) else fn_sw
   pil = pillar_servo.compute_unipedal_pillar(st=st, bal_s=bal, q_s=q, qd_s=qd, cx_st=cx_st + 0.022 * float(vx_st), cy_st=cy_st + 0.022 * float(vy_st), vx_st=float(vx_st), vy_st=float(vy_st), x_goal=xgst, y_goal=-0.042, pry_ref=pryr, k0_st=kstd, tare_prx=sc["prx_tare"], sw_hip_q=float(q[f"hip_{sw}_rx"]), sw_hip_rx_cmd=swc[f"hip_{sw}_rx"], sw_hip_ry_cmd=swc[f"hip_{sw}_ry"], state=ctx, dt=dt, w_tot=wt, w0=ctx["w0"], fn_st=fn_st, fn_sw=fn_pil_p3)
   cmd.update({**swc, **pil})
   tok = (8.0 <= fn_sw <= 38.0) and (heel_sw >= 1.0) and (fore_sw >= 1.5) and ((bm_sw >= 0.20 and bl_sw >= 0.20) or sc["phase_t"] > 1.80)
   sc["last_spine_err_x"], sc["touch_dwell_t"] = cx_st - xgst, (((sc["touch_dwell_t"] + dt) if tok else 0.0) if idx == 3 else 0.0)
   ex_sw = 0.0 if idx == 2 else round(clamp(fn_sw, 0.0, 38.0), 1)
   exp_soles = [round(wt - ex_sw, 1), ex_sw] if st == "L" else [ex_sw, round(wt - ex_sw, 1)]
   relaxed = [f"leg_{sw}_swing"] if idx == 2 else ([f"leg_{sw}_tactile_feeler"] if fn_sw < 22.0 else [])
   lok = (-0.255 <= float(rsw[0]) <= -0.125) if sgn > 0 else (0.125 <= float(rsw[0]) <= 0.255)
   if idx == 2 and sc["phase_t"] >= (T_sw + 0.45) and fn_sw == 0.0 and lok and (-0.025 <= float(rsw[1]) <= 0.070) and clr_sw >= 0.020:
    sc["dx_0"], sc["dy_0"], sc["z_0"], sc["k_st_0"], sc["touch_dwell_t"], sc["z_press"], sc["toe_adapt"], sc["roll_adapt"], adv = float(rsw[0]), float(rsw[1]), clr_sw, float(q[f"knee_{st}_rx"]), 0.0, 0.0, 0.0, 0.0, True
   elif idx == 3 and sc["touch_dwell_t"] >= float(p["tripod_dwell_req_s"]) and v_st < 0.055:
    sa["tripod_flush_confirmed"], sa["touchdown_trail_sole_n"], sc["q_land"], sc["p3_exit_cmd"] = True, fn_sw, dict(q), dict(cmd)
    sc["com_mid_p4_0"], sc["int_prx"], sc["int_pry"], sc["i_share"], sc["p4_stow_active"], adv = np.array([float(bal.com_rel_midfoot_xy[0]), float(bal.com_rel_midfoot_xy[1])]), 0.0, 0.0, 0.0, False, True
  else:
   if idx == 0: sc["q_sw_follow"] = dict(q)
   T_set = float(p["settle_duration_s"])
   s, ds, d2s = (0.0, 0.0, 0.0) if idx == 0 else (min_jerk(sc["phase_t"], T_set, 0.0, 1.0) if idx == 4 else (1.0, 0.0, 0.0))
   bp, span_x = (cos_ramp(1.0 - sc["phase_t"] / 0.48) if idx == 4 else 0.0), max(abs(float(rsw[0])), 0.12)
   ctx["rz_latched"][st] = ctx["rz_latched"][st] if (idx == 4 and sc["phase_t"] < 0.48) else False
   w_sw = clamp(0.50 - sgn * float(bal.com_rel_midfoot_xy[0]) / span_x, 0.05, 0.50) if idx == 4 else 0.50
   sc["int_prx"], sc["int_pry"] = clamp(sc["int_prx"] + (prx - sc["prx_tare"]) * dt, -0.18, 0.18), clamp(sc["int_pry"] + (pry - sgn * 0.010 * bp) * (1.0 - 0.7 * bp) * dt, -0.18, 0.18)
   if idx >= 4 and s >= 0.85 and fn_st > 140.0 and fn_sw > 140.0: sc["i_share"] = clamp(sc["i_share"] + 0.22 * (0.50 - sc["sw_share_filt"]) * dt, -0.020, 0.020)
   dm, k_mid, thx = np.array([-sgn * sc["i_share"], -0.042]) - sc["com_mid_p4_0"], clamp(0.5 * (sc["q_land"][f"knee_{st}_rx"] + sc["q_land"][f"knee_{sw}_rx"]), 0.17, 0.24), clamp((sc["hip_half_x"] - 0.5 * span_x) / 0.80, -0.06, 0.06)
   rz_st_g = closed_chain_stance_hip_rz_target(ctx, q, st, gain=1.0, max_corr_rad=0.26, relax_ankle=True)
   rz_sw_g = closed_chain_stance_hip_rz_target(ctx, q, sw, gain=1.0, max_corr_rad=0.26, relax_ankle=True)
   arz_st_g = 0.0
   arz_sw_g = 0.0
   q_sym = {**sc["q_land"], f"hip_{st}_rx": sc["prx_tare"] - 0.48 * k_mid, f"hip_{sw}_rx": sc["prx_tare"] - 0.48 * k_mid, f"ankle_{st}_rx": -0.52 * k_mid, f"ankle_{sw}_rx": -0.52 * k_mid, f"hip_{st}_ry": sgn * thx, f"ankle_{st}_ry": -sgn * thx, f"hip_{sw}_ry": -sgn * thx, f"ankle_{sw}_ry": sgn * thx, f"hip_{st}_rz": rz_st_g, f"hip_{sw}_rz": rz_sw_g, f"ankle_{st}_rz": arz_st_g, f"ankle_{sw}_rz": arz_sw_g, f"mtp_{st}_rx": 0.0, f"mtp_{sw}_rx": 0.0}
   q_tare_0 = dict(sc["q_tare"])
   if idx == 0:
    q_tare_0[f"hip_{st}_rz"] = closed_chain_stance_hip_rz_target(ctx, q, st, gain=0.55, max_corr_rad=0.16)
    q_tare_0[f"hip_{sw}_rz"] = closed_chain_stance_hip_rz_target(ctx, q, sw, gain=0.55, max_corr_rad=0.16)
   q_ref = q_tare_0 if idx == 0 else {k: (1.0 - s) * float(sc["q_land"].get(k, v)) + s * float(v) for k, v in q_sym.items()}
   r_ref = sc["com_mid_p0"] if idx == 0 else (sc["com_mid_p4_0"] + dm * s if idx == 4 else np.array([-sgn * sc["i_share"], -0.042]))
   kstg, kswg, yl = (sc["q_tare"][f"knee_{st}_rx"], sc["q_tare"][f"knee_{sw}_rx"], float(sc["com_mid_p0"][1])) if idx == 0 else ((1.0 - s) * sc["q_land"][f"knee_{st}_rx"] + s * k_mid, (1.0 - s) * sc["q_land"][f"knee_{sw}_rx"] + s * k_mid, -0.042)
   par, bf_s = self._bipedal_cmd(sc, bal, soles, q, qd, rsw, r_ref, dm * ds, dm * d2s, w_sw, kstg, kswg, yl, yl, q_ref, settle=(idx >= 4), vel_mid=vm_mid), (cos_ramp(sc["phase_t"] / 0.48) if idx == 4 else 1.0)
   par.update({rk: (1.0 - bf_s) * float(sc["p3_exit_cmd"].get(rk, par[rk])) + bf_s * par[rk] for rk in leg_sw})
   if bp > 1e-3:
    pil = pillar_servo.compute_unipedal_pillar(st=st, bal_s=bal, q_s=q, qd_s=qd, cx_st=cx_st + 0.022 * float(vx_st), cy_st=cy_st + 0.022 * float(vy_st), vx_st=float(vx_st), vy_st=float(vy_st), x_goal=-sgn * 0.014, y_goal=-0.042, pry_ref=sgn * 0.010 * bp, k0_st=kstg, tare_prx=sc["prx_tare"], sw_hip_q=float(q[f"hip_{sw}_rx"]), sw_hip_rx_cmd=par[f"hip_{sw}_rx"], sw_hip_ry_cmd=par[f"hip_{sw}_ry"], state=ctx, dt=dt, w_tot=wt, w0=ctx["w0"], fn_st=fn_st, fn_sw=fn_sw)
    par.update({lk: (1.0 - bp) * par[lk] + bp * pil[lk] for lk in leg_st})
   cmd.update(par)
   sc["last_spine_err_x"], ex_sw = float(bal.com_rel_midfoot_xy[0]) - float(r_ref[0]), round(w_sw * wt, 1)
   exp_soles = [round(wt - ex_sw, 1), ex_sw] if st == "L" else [ex_sw, round(wt - ex_sw, 1)]
   relaxed = [] if idx == 4 else ["arms_L_R"]
   ok_st = (abs(fn_st - fn_sw) <= 55.0 and v_mid < 0.040) if idx == 0 else (fn_st >= 185.0 * sc_w and fn_sw >= 185.0 * sc_w and v_mid < 0.042)
   sc["stable_t"] = ((sc["stable_t"] + dt) if ok_st else 0.0) if idx in (0, 5) else 0.0
   abd_now = max(abs(float(q.get("sh_L_ry", 0.0))), abs(float(q.get("sh_R_ry", 0.0))))
   arms_stowed_ok = (not sc["arm_on"]) or (not bool(p.get("stow_arms_at_end", True))) or (w_arm_n <= 0.008 and abd_now <= 0.25) or (sc["phase_t"] >= T_set + 1.35 and w_arm_n <= 0.02 and abd_now <= 0.30)
   if idx == 0 and sc["phase_t"] >= 1.00 and sc["stable_t"] >= 0.75: sc["com_st_p0"], adv = np.array([cx_st, cy_st]), True
   elif idx == 4 and sc["phase_t"] >= (T_set + 0.05) and fn_st >= 185.0 * sc_w and fn_sw >= 185.0 * sc_w and v_mid < 0.042 and arms_stowed_ok: adv = True
   done = idx == 5 and sc["phase_t"] >= (float(p["final_stand_dwell_s"]) + 0.30) and sc["stable_t"] >= float(p["final_stand_dwell_s"])
   if done:
    ctx["prev_bipedal_cmd"] = dict(cmd)
    (dx_lr_e, dy_lr_e) = (float(prop.left_rel_right_xy_m[0]), float(prop.left_rel_right_xy_m[1]))
    leg_e = {s_k: (float(q[f"hip_{s_k}_rx"]), float(q[f"knee_{s_k}_rx"]), float(q[f"ankle_{s_k}_rx"])) for s_k in ("L", "R")}
    rz_e = {"L": float(q.get("hip_L_rz", 0.0)), "R": float(q.get("hip_R_rz", 0.0))}
    ctx["stance_2d_tare"] = {"q_2d": dict(q), "leg_2d": leg_e, "prx_2d": prx, "pry_2d": pry, "com_mid_xy": (float(bal.com_rel_midfoot_xy[0]), float(bal.com_rel_midfoot_xy[1])), "dx_lr": dx_lr_e, "dy_lr": dy_lr_e, "hip_rz_tare": rz_e, "is_diagonal": abs(dy_lr_e) > 0.06}
    ctx["after_p0_cold_start"] = False
  if arm_cmd and (idx in (1, 2, 3, 4) or (idx == 5 and not bool(p.get("stow_arms_at_end", True)))):
   cmd.update(arm_cmd)
   atrim = float(p["anterior_arm_trim_scale_nm"]) * sc_w * cos_ramp(w_arm_n) * clamp(float(rsw[1]) / max(sc["dy_0"], 0.10), 0.0, 1.1)
   sa["min_anterior_arm_trim_nm"] = min(float(sa["min_anterior_arm_trim_nm"]), atrim)
   cmd["sh_L_rx"], cmd["sh_R_rx"] = clamp(cmd["sh_L_rx"] + atrim, -45.0, 45.0), clamp(cmd["sh_R_rx"] + atrim, -45.0, 45.0)
   relaxed.append("wrists_forearms")
  sa["final_dx_m"], sa["final_trail_y_m"], sa["min_st_sole_n"], sa["max_ego_trail_clr_m"] = float(rsw[0]), float(rsw[1]), min(float(sa["min_st_sole_n"]), fn_st), max(float(sa["max_ego_trail_clr_m"]), clr_sw)
  if idx == 2: sa["min_p2_trail_sole_n"] = min(float(sa["min_p2_trail_sole_n"]), fn_sw)
  if idx == 3: sa["max_p3_dwell_s"] = max(float(sa["max_p3_dwell_s"]), sc["touch_dwell_t"])
  abd = max(abs(float(q.get("sh_L_ry", 0.0))), abs(float(q.get("sh_R_ry", 0.0))))
  sa["max_arm_abd_rad"], sa["final_arm_abd_rad"] = max(float(sa["max_arm_abd_rad"]), abd), abd
  if idx == 5:
   sa["p5_steps"] += 1
   sa["p5_trail_share_sum"] += fn_sw / max(float(soles.total_n), 1.0)
   sa["p5_max_arm_tau_nm"] = max(float(sa["p5_max_arm_tau_nm"]), max((abs(v) for k, v in cmd.items() if k.startswith(_ARM_PREF)), default=0.0))
  sa["completed_phases"] = max(int(sa["completed_phases"]), idx + 1)
  ctx["last_track_4"] = build_track_4_frame_record(
   phase_lbl, ["Servo_PlumbedSpineAndNeck", f"Atom_StepCloseToLighthouse({st})"] + ([f"Servo_BilateralArmBalanceOutrigger({st})"] if idx in (1, 2, 3, 4) and sc["arm_on"] else []),
   {"spine_neck_6dof": "SUBCONSCIOUS:Servo_PlumbedSpineAndNeck", "legs_16dof": f"SUBCONSCIOUS:Atom_StepCloseToLighthouse({st})", "arms_8dof": ("PASSIVE_0NM" if idx in (0, 5) or not sc["arm_on"] else f"SUBCONSCIOUS:ArmOutrigger({w_arm_n:.2f})")},
   cmd, cmd, prop, soles, {"phase_t_s": round(sc["phase_t"], 3), "dx_sw_m": round(float(rsw[0]), 4), "dy_sw_m": round(float(rsw[1]), 4), "clr_sw_m": round(clr_sw, 4), "sw_n": round(fn_sw, 1), "touch_dwell_s": round(sc["touch_dwell_t"], 3)},
  )
  if adv and sc["phase_idx"] < len(phases) - 1: sc["phase_idx"], sc["phase_t"], sc["stable_t"] = sc["phase_idx"] + 1, 0.0, 0.0
  return cmd, exp_soles, relaxed, phase_lbl, done
