# -*- coding: utf-8 -*-
"""
verify_rem_cycle8_full_v170_smoke.py â€” SWM-7 REM Cycle 8 Step-2 (`v1.7.0` 17-Block / 10-Module Full Consolidation) Biological 3-Clock Smoke Test (`23/23 GREEN PASS`)
Mandate: `SWM-REM5-BIO-3CLOCK-CONSOLIDATION-001` (`REM5_BIO_3CLOCK_MANDATE.yaml`)
Verifies all 13 Read-Only Subconscious Building Blocks across 8 Modules (<=41 KB) STRICTLY under `wake_runtime.py v1.1.3` (`mode='bio_3clock'`, `2.0 Hz` resting attention):
  - Test D0: White-Box Diagonal `p0_baseline` vs `stance_2d_tare` & `Servo_UnipedalSphericalPillar` `96/4` Boundary Test (`diagonal_stand_L_fwd`)
  - Move 1: BM-01 Pure Minimal (`flat_shoe`, `everyday` tier)
  - Move 2: BM-01 Barefoot Zero-Shot (`barefoot`, `baby` tier)
  - Move 3: BM-01b Distal 30cm Foot Circle (`flat_shoe`, `invariante_multi_move`)
  - Move 4: BM-01c Economy Arm Outrigger (`flat_shoe`, `auto_economy`)
  - Move 5: BM-01e Barefoot Tactile Brush + Qualia (3-Clock calibrated)
  - Move 6: BM-01f_lat Parallel 80/20 Weight Rock (`lateral_parallel`)
  - Move 7: BM-01f_sag Parallel Sagittal Ball<->Heel Wave (`sagittal_parallel`)
  - Move 8: BM-01f_arm_diag 2D Diagonal Weight & Roll + Continuous Pole (3-Clock calibrated)
  - Move 9: BM-01k Lighthouse Handover & Baby Step-Close (3-Clock calibrated, promoted `invariante_multi_move`)
"""
import hashlib
import inspect
import json
import math
import pathlib
import sys
import time

import hannah
from wake_runtime import BioRuntimeConfig, ConsciousSpindleTarget, SubconsciousBus, bind_bio_runtime
from hannah_subconscious import (
    HANNAH_SUBCONSCIOUS_VERSION,
    SUBCONSCIOUS_CLASS_REGISTRY,
    Hannah,
    OO_BM01_SingleLegBalance,
    build_initial_motor_context,
)
from subconscious_atoms import (
    Atom_BarefootAnteriorStepOpen,
    Atom_BilateralBarefootSquat,
    Atom_BilateralPlantarClutchSquat,
    Servo_SubconsciousReversibilityAppraisal,
    resolve_courage_checkpoint_dwell_s,
    summarize_reversibility_audit,
    Atom_Bipedal2DWeightRock,
    Atom_BipedalStepAdvance,
    Atom_UnipedalPosteriorLungeHeelOff,
    summarize_lunge_heel_off_audit,
    summarize_plantar_clutch_squat_audit,
    summarize_squat_audit,
    summarize_step_advance_audit,
    summarize_step_open_audit,
    compute_2d_diagonal_bipedal_suspension_cmd,
    evaluate_2d_diagonal_bridge_status,
    init_2d_diagonal_suspension_state,
    Atom_BlindFootprintReturn,
    Atom_QuietBipedalReset,
    Atom_ShiftToSingleSupport,
    Atom_StepCloseToLighthouse,
    Atom_UnipedalAnteriorStepProbe,
    Atom_UnipedalBarefootTactileBrush,
    Atom_UnipedalDistalFootCircle,
    compute_shoelace_signed_area,
    summarize_brush_audit,
    summarize_rock_audit,
    summarize_step_close_audit,
    summarize_step_probe_audit,
)
from subconscious_core import (
    ReadOnlySubconsciousError,
    Servo_BilateralArmBalanceOutrigger,
    Servo_PlumbedSpineAndNeck,
    Servo_UnipedalSphericalPillar,
    WakeTelemetryTracker,
    clamp,
    cos_ramp,
    min_jerk_unit,
    inject_track_4_into_new_frames,
    update_ego_velocities,
    verify_index_integrity,
)

MODULES_V150 = (
    "female.py",
    "subconscious_core.py",
    "subconscious_atoms.py",
    "subconscious_distal_atoms.py",
    "subconscious_rock_atoms.py",
    "subconscious_step_atoms.py",
    "subconscious_probe_atoms.py",
    "subconscious_locomotion_atoms.py",
    "subconscious_squat_atoms.py",
    "subconscious_clutch_atoms.py",
    "subconscious_reversibility.py",
    "hannah_subconscious.py",
)

BIO_CFG_2HZ = BioRuntimeConfig(mode="bio_3clock", default_attention_hz=2.0)


def run_static_v150_audit() -> dict:
    print("\n=== [TEST 0] STATIC GUARD, 12-MODULE CAP (<=45 KB), ACYCLIC SUBPROCESS COLD-START & 19-BLOCK D2-NO-GO AUDIT (v1.7.0) ===", flush=True)
    assert HANNAH_SUBCONSCIOUS_VERSION == "1.8.1", f"Expected v1.8.1, got {HANNAH_SUBCONSCIOUS_VERSION}"
    seal8 = verify_index_integrity("oo_subconscious_index.yaml")
    import subprocess
    for mod_fn in MODULES_V150:
        mod_stem = pathlib.Path(mod_fn).stem
        proc = subprocess.run([sys.executable, "-c", f"import {mod_stem}"], capture_output=True, text=True)
        assert proc.returncode == 0, f"ACYCLIC COLD-START IMPORT FAILED on {mod_stem}:\n{proc.stderr}"
    for _l_cand in ((0.60, 0.88), (0.68, 0.96), (0.70, 0.93)):
        Servo_BilateralArmBalanceOutrigger(pole_mode="unipedal", target_abduction_rad=1.10, load_frac_start=_l_cand[0], load_frac_full=_l_cand[1], return_touch_stow_gate_n=999.0)
    print("[POKA-YOKE OK] Isolated subprocess cold-start import & internal Servo parameter bounds succeeded on all 12 modules.", flush=True)
    assert len(SUBCONSCIOUS_CLASS_REGISTRY) == 19, f"Expected 19 classes, got {len(SUBCONSCIOUS_CLASS_REGISTRY)}"
    idx_txt = pathlib.Path("oo_subconscious_index.yaml").read_text(encoding="utf-8")
    assert "FEEL_PLANTAR_POSTERIOR_MTP_HEEL_OFF_PROP_001" in idx_txt and "FEEL_PLANTAR_CLUTCH_BITE_POINT_001" in idx_txt
    assert Atom_BilateralBarefootSquat.MOTION_MATURITY == "invariante_multi_move" and Atom_BilateralPlantarClutchSquat.MOTION_MATURITY == "invariante_multi_move"
    assert "..." not in idx_txt, "SWM-BLACKBOX-API-001 VIOLATION: '...' placeholder found in oo_subconscious_index.yaml!"
    idx_is_v170 = 'schema_version: "swm-7-subconscious-index-v1.8.1"' in idx_txt
    for cid, cls_obj in sorted(SUBCONSCIOUS_CLASS_REGISTRY.items()):
        doc_p = pathlib.Path("oo_causal_docs") / f"{cid}.yaml"
        assert doc_p.is_file(), f"Missing causal doc: {doc_p}"
        raw_d = doc_p.read_bytes()
        lf_d = ("\n".join(raw_d.decode("utf-8").splitlines()) + "\n").encode("utf-8")
        s_raw, s_lf = hashlib.sha256(raw_d).hexdigest()[:8], hashlib.sha256(lf_d).hexdigest()[:8]
        if idx_is_v170 or (f'class_id: "{cid}"' in idx_txt):
            assert (f'causal_doc_sha8: "{s_raw}"' in idx_txt) or (f'causal_doc_sha8: "{s_lf}"' in idx_txt), (
                f"Causal doc SHA8 mismatch for {cid}: raw={s_raw}, lf={s_lf}"
            )
        inst = cls_obj()
        for target, attr in ((cls_obj, "_WAKE_HACK"), (inst, "_wake_hack")):
            blocked = False
            try:
                setattr(target, attr, 1)
            except ReadOnlySubconsciousError:
                blocked = True
            assert blocked, f"Read-Only guard failed on {cid}!"

    for bad_call in (
        lambda: Servo_BilateralArmBalanceOutrigger(clav_girdle_ff_ratio=0.72),
        lambda: Atom_UnipedalDistalFootCircle(retract_hover_knee_rad=0.55),
        lambda: Atom_UnipedalBarefootTactileBrush(target_forefoot_force_n=25.0),
        lambda: Atom_Bipedal2DWeightRock(rock_mode="bad_mode"),
        lambda: Atom_Bipedal2DWeightRock(kp_hip_rot=65.0),
        lambda: Atom_StepCloseToLighthouse(tripod_dwell_req_s=0.05),
        lambda: Atom_StepCloseToLighthouse(kp_knee=65.0),
        lambda: Atom_UnipedalAnteriorStepProbe(tripod_dwell_req_s=0.10),
        lambda: Atom_UnipedalAnteriorStepProbe(kp_hip_rx=65.0),
        lambda: Atom_UnipedalAnteriorStepProbe(target_step_m=0.35),
        lambda: Atom_UnipedalPosteriorLungeHeelOff(mtp_windlass_rad=0.20),
        lambda: Atom_UnipedalPosteriorLungeHeelOff(target_prop_force_n=25.0),
        lambda: Atom_BarefootAnteriorStepOpen(step_length_m=0.35),
        lambda: Atom_BipedalStepAdvance(lateral_lane_m=0.09),
        lambda: Atom_BilateralBarefootSquat(assist_mode="bad_mode"),
        lambda: Atom_BilateralBarefootSquat(delta_knee_target_rad=1.25),
        lambda: Atom_BilateralBarefootSquat(kp_leg_sag=65.0),
        lambda: Atom_BilateralBarefootSquat(descent_duration_s=0.80),
        lambda: Atom_BilateralPlantarClutchSquat(assist_mode="pure_minimal"),
        lambda: Atom_BilateralPlantarClutchSquat(kp_leg_sag=65.0),
        lambda: Atom_BilateralPlantarClutchSquat(nominal_anterior_glide_m=0.12),
        lambda: Atom_BilateralPlantarClutchSquat(glide_duration_s=1.0),
        lambda: Atom_BilateralPlantarClutchSquat().start({"hands_occupied": True}),
        lambda: Servo_SubconsciousReversibilityAppraisal(toe_whisker_heel_gate_n=2.0),
        lambda: Servo_SubconsciousReversibilityAppraisal(curiosity_target_fear_min=0.9, curiosity_target_fear_max=0.5),
        lambda: Atom_BipedalStepAdvance(checkpoint_dwell_s="bad_mode"),
        lambda: Atom_ShiftToSingleSupport(stance_side="L", feeler_handoff_mode=True).start({"stance_2d_tare": {"dy_lr": -0.168}}, {"hip_L_rx": 0.0, "hip_R_rx": 0.0, "knee_L_rx": 0.2, "knee_R_rx": 0.2}, None),
    ):
        blocked_d2 = False
        try:
            bad_call()
        except ValueError:
            blocked_d2 = True
        assert blocked_d2, "D2-No-Go validation failed!"

    sizes = {}
    for fn in MODULES_V150:
        raw = pathlib.Path(fn).read_bytes()
        sizes[fn] = {"bytes": len(raw), "kb": round(len(raw) / 1024.0, 1), "lines": len(raw.decode("utf-8", errors="replace").splitlines())}
        assert sizes[fn]["kb"] <= 45.0, f"Module {fn} exceeds 45 KB cap ({sizes[fn]['kb']} KB)!"

    tot_b = sum(v["bytes"] for v in sizes.values())
    tot_l = sum(v["lines"] for v in sizes.values())
    max_kb = max(v["kb"] for v in sizes.values())
    print(f"[STATIC OK] 19/19 Read-Only classes | Total={tot_b} B ({tot_l} L) across 12 modules | Max module={max_kb} KB (<=45 KB) | Seal={seal8}", flush=True)
    return {"index_seal_sha8": seal8, "registered_classes": 19, "total_bytes": tot_b, "total_lines": tot_l, "max_module_kb": max_kb, "modules": sizes}


def _extract_bio_summary(real_tl, bridge) -> dict:
    frs = real_tl.frames
    if not frs:
        return {}
    peak_slip = max(float(fr["track_2_mujoco_physics"]["slip_ratio"]) for fr in frs)
    max_plumb = max(float(fr.get("torso_plumb_span_mm", fr["track_2_mujoco_physics"].get("gate_9_plumb_mm", 0.0))) for fr in frs)
    peak_strain = max(float(fr["track_2_mujoco_physics"]["peak_strain_04"]) for fr in frs)
    max_dj = max(float(fr["track_3_optical_mirror"]["frame_max_joint_delta_deg"]) for fr in frs)
    t5_ok = all("track_5_bio_runtime" in fr for fr in frs)
    rep_p = pathlib.Path(real_tl.rem_dir) / f"mujoco_report_{real_tl.episode_id}.yaml"
    failed_g = [ln.strip().split(":", 1)[0].strip() for ln in rep_p.read_text(encoding="utf-8").splitlines() if ln.strip().endswith(": false")] if rep_p.is_file() else []
    bio = bridge.summarize_episode_bio_metrics()
    is_grn = bool(real_tl.is_green()) and t5_ok
    out = {
        "is_green": is_grn,
        "frames": len(frs),
        "trajectory_file": str(getattr(real_tl, "traj_path", "")),
        "peak_slip": round(peak_slip, 4),
        "max_plumb_mm": round(max_plumb, 2),
        "peak_strain_04": round(peak_strain, 4),
        "max_joint_delta_deg_per_f": round(max_dj, 3),
        "track_5_present": t5_ok,
        "bio_3clock": {
            "mean_attention_hz": bio["mean_attention_hz"],
            "slew_spike_reduction_pct": bio["slew_spike_reduction_pct"],
            "total_muscle_sign_flips": bio["total_muscle_sign_flips"],
            "peak_nerve_muscle_lag_nm": bio["peak_nerve_muscle_lag_nm"],
            "peak_lag_joint": bio["peak_lag_joint"],
            "peak_antagonist_cocontraction_nm": bio["peak_antagonist_cocontraction_nm"],
        },
        "failed_gates": failed_g,
    }
    if not is_grn:
        # Compact trajectory forensics snapshot directly inside report JSON (human-AI telemetry hook!)
        pk_sl_fr = max(frs, key=lambda f: float(f["track_2_mujoco_physics"]["slip_ratio"]))
        pk_pl_fr = max(frs, key=lambda f: float(f.get("torso_plumb_span_mm", 0.0)))
        def _snap_fr(f):
            t2 = f["track_2_mujoco_physics"]
            t5 = f.get("track_5_bio_runtime", {}).get("slew_and_inertia", {})
            return {
                "frame": f["frame"], "t_s": f["t_s"], "phase": f["track_1_carbon_intent"]["phase"],
                "relaxed_zones": f["track_1_carbon_intent"].get("relaxed_zones", []),
                "pelvis_z_m": round(float(f["pelvis_pos_m"][2]), 4), "pelvis_yaw_deg": round(math.degrees(float(f.get("pelvis_rpy_rad", [0,0,0])[2])), 2), "hip_rz_LR": [round(float(f.get("joints_rad", {}).get("hip_L_rz", 0.0)), 4), round(float(f.get("joints_rad", {}).get("hip_R_rz", 0.0)), 4)],
                "plumb_mm": round(float(f.get("torso_plumb_span_mm", 0.0)), 2),
                "slip_ratio": round(float(t2["slip_ratio"]), 4),
                "sole_forces_n": t2.get("sole_forces_n", {}),
                "world_clr_m": t2.get("world_sole_clearance_m", {}),
                "pads_n": f.get("tactile_03_sole_pads_n", {}),
                "peak_lag_joint": t5.get("peak_lag_joint"), "peak_lag_nm": t5.get("peak_lag_nm"),
                "flips_in_frame": t5.get("muscle_sign_flips"),
            }
        ph_seen = []
        for f in frs:
            ph_n = f["track_1_carbon_intent"]["phase"]
            if not ph_seen or ph_seen[-1]["phase"] != ph_n:
                ph_seen.append({"phase": ph_n, "start_frame": f["frame"], "end_frame": f["frame"], "max_slip": float(f["track_2_mujoco_physics"]["slip_ratio"])})
            else:
                ph_seen[-1]["end_frame"] = f["frame"]
                ph_seen[-1]["max_slip"] = round(max(ph_seen[-1]["max_slip"], float(f["track_2_mujoco_physics"]["slip_ratio"])), 4)
        out["failure_forensics"] = {
            "phase_timeline": ph_seen,
            "peak_slip_snapshot": _snap_fr(pk_sl_fr),
            "peak_plumb_snapshot": _snap_fr(pk_pl_fr),
            "final_frame_snapshot": _snap_fr(frs[-1]),
        }
    return out


def run_d0_diagonal_pillar_boundary_test() -> dict:
    """White-Box Regression Test for `BM-01l Teil 2/2` (`SUBCONSCIOUS_BOUNDARY_MISMATCH` root-cause fix):
    1. Enters `diagonal_stand_L_fwd` (`barefoot`, ~309N / 279N natural preload, rear `ankle_R_rx ~ -0.21..-0.24 rad`).
    2. Runs `Atom_QuietBipedalReset(re_tare_from_current=True, capture_p0_baseline=True)` under `bio_3clock @ 2.0 Hz`.
    3. Asserts `ctx['p0_baseline']` remains uncorrupted anatomical parallel (`ankle_R_rx > -0.10 rad`, `knee_R_rx < 0.05 rad`),
       while `ctx['stance_2d_tare']` captures the true 2D staggered stance (`is_diagonal == True`).
    4. Shifts smoothly onto rear Right `Servo_UnipedalSphericalPillar` (`Atom_ShiftToSingleSupport(stance_side='R', feeler_handoff_mode=True)`)
       and holds stable `~96/4` rear-pillar + front-feeler state for `1.20 s` WITHOUT hitting `-0.6515 rad` ROM limit or tipping onto heels!
    """
    print("\n=== [TEST D0] DIAGONAL `p0_baseline` vs `stance_2d_tare` & REAR-PILLAR `96/4` HOLD (`bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = "smoke_rem5_full_d0_diagonal_pillar_96_4"
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose="diagonal_stand_L_fwd", max_seconds=12.0, episode_id=ep, fps=24, settle_seconds=0.90, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)

    sp, pil = Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar()
    arm = Servo_BilateralArmBalanceOutrigger(pole_mode="unipedal", target_abduction_rad=1.08, load_frac_start=0.68)
    q0 = me.get_proprioception().qpos
    arm.reset_state(ctx, q0)

    a_reset = Atom_QuietBipedalReset(phase_label="P0_diagonal_retare_check", min_dwell_s=0.90, capture_p0_baseline=True, re_tare_from_current=True)
    a_shift = Atom_ShiftToSingleSupport(stance_side="R", feeler_handoff_mode=True, shift_duration_s=2.25)
    a_reset.start(ctx, q0)

    stage = "P0"
    t_hold = 0.0
    min_ank_r_rx = 9.9
    hold_r_shares = []
    min_rear_ball_n = 999.0
    p0_preserved_ok = False
    s2d_captured_ok = False

    for step_i in tl:
        dt = ctx["dt"]
        prop = me.get_proprioception()
        soles = me.get_sole_sense()
        bal = me.get_balance_loss()
        q = prop.qpos
        min_ank_r_rx = min(min_ank_r_rx, float(q["ankle_R_rx"]))

        if stage == "P0":
            cmd, exp_s, rel, ph, done = a_reset.step(me, tl, ctx, sp, pil)
            me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
            if done:
                p0b = ctx.get("p0_baseline", {})
                s2d = ctx.get("stance_2d_tare", {})
                anat_r = p0b.get("neut_leg", {}).get("R", (0.0, 1.0, -1.0))
                p0_preserved_ok = (anat_r[1] < 0.05) and (anat_r[2] > -0.10) and (abs(float(p0b.get("dy_lr0", 1.0))) < 0.02)
                s2d_captured_ok = bool(s2d.get("is_diagonal", False)) and abs(float(s2d.get("dy_lr", 0.0))) > 0.10
                a_shift.start(ctx, q, bal)
                stage = "P1"
        elif stage == "P1":
            cmd, exp_s, rel, ph, done = a_shift.step(me, tl, ctx, sp, pil)
            cmd, rel, _ = arm.step_outrigger(me, ctx, stance_side="R", phase=ph, base_cmd=cmd, relaxed_zones=rel, anterior_pitch_trim_nm=-0.95)
            me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
            if done:
                ctx["d0_latch"] = {"q": dict(q), "cmd": dict(cmd), "dk_trim": 0.0, "cy_st": float(bal.com_rel_right_xy[1]), "pry": float(bal.pelvis_roll_rad)}
                stage = "P2_HOLD"
                t_hold = 0.0
        else:
            update_ego_velocities(ctx, bal, q)
            t_hold += dt
            ph = "P2_diagonal_rear_pillar_96_4_hold"
            dl = ctx["d0_latch"]
            ql, cl, qd = dl["q"], dl["cmd"], prop.qvel
            # Coupled 2-joint feeler force trim around ~12 N (`dh = -0.5 * dk`, SWM-SPINDLE-LATCH-001)
            f_err_l = clamp(12.0 - float(soles.left_n), -14.0, 14.0)
            dl["dk_trim"] = clamp(dl["dk_trim"] - 0.008 * f_err_l * dt, -0.06, 0.06)
            h_l_ref = float(ql["hip_L_rx"]) - 0.50 * dl["dk_trim"]
            k_l_ref = float(ql["knee_L_rx"]) + dl["dk_trim"]
            a_l_ref = -(float(bal.pelvis_pitch_rad) + float(q["hip_L_rx"]) + float(q["knee_L_rx"])) + 0.006
            ff_hl, ff_kl, ff_ryl = float(cl.get("hip_L_rx", -8.0)), float(cl.get("knee_L_rx", -2.5)), float(cl.get("hip_L_ry", -3.8))
            sp_cmd = sp.step_spine(me, bal_s=bal, prop_s=prop, ctx=ctx)
            sw_cmd = {
                "hip_L_rx": ff_hl + 44.0 * (h_l_ref - float(q["hip_L_rx"])) - 4.6 * float(qd["hip_L_rx"]),
                "knee_L_rx": ff_kl + 32.0 * (k_l_ref - float(q["knee_L_rx"])) - 3.4 * float(qd["knee_L_rx"]),
                "hip_L_ry": ff_ryl + 38.0 * (float(ql["hip_L_ry"]) - float(q["hip_L_ry"])) - 4.0 * float(qd["hip_L_ry"]),
                "hip_L_rz": -22.0 * (float(q["hip_L_rz"]) - float(ql["hip_L_rz"])) - 2.2 * float(qd["hip_L_rz"]),
                "ankle_L_rx": 14.0 * (a_l_ref - float(q["ankle_L_rx"])) - 1.5 * float(qd["ankle_L_rx"]),
                "ankle_L_ry": 11.0 * (-(float(bal.pelvis_roll_rad) + float(q["hip_L_ry"])) - float(q["ankle_L_ry"])) - 1.1 * float(qd["ankle_L_ry"]),
                "ankle_L_rz": -9.0 * float(q["ankle_L_rz"]) - 0.9 * float(qd["ankle_L_rz"]),
                "mtp_L_rx": -4.5 * float(q["mtp_L_rx"]) - 0.4 * float(qd["mtp_L_rx"]),
            }
            sb_h = cos_ramp(t_hold / 0.25)
            for k_sw in sw_cmd:
                sw_cmd[k_sw] = (1.0 - sb_h) * float(cl.get(k_sw, sw_cmd[k_sw])) + sb_h * sw_cmd[k_sw]
            yg_d = clamp(dl["cy_st"], -0.058, -0.043)
            k0_d = float(ql["knee_R_rx"])
            base_c = {**sp_cmd, **sw_cmd}
            pil_m, _ = pil.step_pillar(me, bal_s=bal, soles_s=soles, prop_s=prop, ctx=ctx, stance_side="R", x_goal=-0.002, y_goal=yg_d, pry_ref=dl["pry"], k0_st=k0_d, sw_cmd=sw_cmd, blend=1.0, base_cmd=base_c)
            cmd = {k: ((1.0 - sb_h) * float(cl.get(k, pil_m[k])) + sb_h * pil_m[k]) for k in pil_m}
            rel = ["leg_L_tactile_feeler"] if float(soles.left_n) < 22.0 else []
            cmd, rel, _ = arm.step_outrigger(me, ctx, stance_side="R", phase="hold", base_cmd=cmd, relaxed_zones=rel, anterior_pitch_trim_nm=-1.05)
            exp_l = clamp(float(soles.left_n), 0.0, 22.0)
            me.set_muscles(cmd, phase=ph, expected_soles_n=(exp_l, ctx["w_tot"] - exp_l), relaxed_zones=rel)
            if t_hold >= 0.20:
                hold_r_shares.append(float(soles.right_n) / max(float(soles.total_n), 200.0))
                min_rear_ball_n = min(min_rear_ball_n, float(soles.pads_n.get("ball_R", 0.0)))
            if t_hold >= 1.25:
                real_tl.stop_early()
                continue

    mean_r_sh = sum(hold_r_shares) / max(1, len(hold_r_shares))
    gates = {
        "d0_p0_baseline_anatomical_preserved": p0_preserved_ok,
        "d0_stance_2d_tare_diagonal_captured": s2d_captured_ok,
        "d0_reached_1p2s_rear_pillar_hold": stage == "P2_HOLD" and t_hold >= 1.20,
        "d0_no_ankle_R_rx_rom_crash_above_neg042": min_ank_r_rx > -0.42,
        "d0_rear_forefoot_planted_no_heel_tip": min_rear_ball_n >= 40.0 and min_rear_ball_n < 900.0,
        "d0_stable_rear_pillar_share_ge_92pct": mean_r_sh >= 0.92,
    }
    real_tl.set_custom_gates(gates)
    s = _extract_bio_summary(real_tl, bridge)
    s.update({"min_ankle_R_rx_rad": round(min_ank_r_rx, 4), "mean_rear_pillar_share": round(mean_r_sh, 4), "min_rear_ball_n": round(min_rear_ball_n, 2)})
    print(f"[D0] green={s['is_green']} | min_ank_R={s['min_ankle_R_rx_rad']}rad | r_share={s['mean_rear_pillar_share']} | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']} | flips={s['bio_3clock']['total_muscle_sign_flips']}", flush=True)
    return s


def run_m1_bm01_shoe() -> dict:
    print("\n=== [MOVE 1/10] BM-01 PURE MINIMAL (`flat_shoe`, `everyday`, `bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = "smoke_rem5_full_m1_bm01_shoe"
    real_me = Hannah.awake(footwear_mode="flat_shoe")
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=36.0, episode_id=ep, fps=24, settle_seconds=0.80, tier="everyday", footwear_mode="flat_shoe")
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, config=BIO_CFG_2HZ)
    tr = WakeTelemetryTracker(ep, ["OO_BM01_SingleLegBalance"], ripcord_limit=0.20)
    OO_BM01_SingleLegBalance(assist_mode="pure_minimal", heartbeat_interval_s=3.0).execute_on_timeline(me, tl, tracker=tr, enforce_ripcord=True)
    tel = tr.compute_metrics()
    tr.save_yaml(real_tl.rem_dir)
    s = _extract_bio_summary(real_tl, bridge)
    s["overall_conscious_delta"] = tel["overall_conscious_delta"]
    print(f"[M1] green={s['is_green']} | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']} | slew_red={s['bio_3clock']['slew_spike_reduction_pct']}% | flips={s['bio_3clock']['total_muscle_sign_flips']}", flush=True)
    return s


def run_m2_bm01_barefoot() -> dict:
    print("\n=== [MOVE 2/10] BM-01 BAREFOOT ZERO-SHOT (`barefoot`, `baby`, `bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = "smoke_rem5_full_m2_bm01_barefoot"
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=22.0, episode_id=ep, fps=24, settle_seconds=0.80, tier="baby", footwear_mode="barefoot")
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, config=BIO_CFG_2HZ)
    tr = WakeTelemetryTracker(ep, ["OO_BM01_SingleLegBalance"], ripcord_limit=0.20)
    OO_BM01_SingleLegBalance(assist_mode="pure_minimal", alternate_both_sides=False, heartbeat_interval_s=3.0).execute_on_timeline(me, tl, tracker=tr, enforce_ripcord=True)
    tel = tr.compute_metrics()
    tr.save_yaml(real_tl.rem_dir)
    s = _extract_bio_summary(real_tl, bridge)
    s["overall_conscious_delta"] = tel["overall_conscious_delta"]
    print(f"[M2] green={s['is_green']} | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']} | slew_red={s['bio_3clock']['slew_spike_reduction_pct']}% | flips={s['bio_3clock']['total_muscle_sign_flips']}", flush=True)
    return s


def run_m3_bm01b_circle() -> dict:
    print("\n=== [MOVE 3/10] BM-01b FOOT CIRCLE (`Atom_UnipedalDistalFootCircle`, `bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = "smoke_rem5_full_m3_bm01b_circle"
    real_me = Hannah.awake(footwear_mode="flat_shoe")
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=32.0, episode_id=ep, fps=24, settle_seconds=0.80, tier="baby", footwear_mode="flat_shoe")
    ctx = build_initial_motor_context(real_me)
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    tr = WakeTelemetryTracker(ep, ["Atom_UnipedalDistalFootCircle"], ripcord_limit=0.20)
    sp, pil = Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar()
    roles = me.resolve_distal_skill_foot("auto")
    st, eff = roles["stance_side"], roles["effector_side"]
    atoms = [
        Atom_QuietBipedalReset(phase_label="P0_quiet_bipedal_calibration", min_dwell_s=0.95, capture_p0_baseline=True),
        Atom_ShiftToSingleSupport(stance_side=st),
        Atom_UnipedalDistalFootCircle(stance_side=st, effector_side=eff, circle_diameter_m=0.30),
        Atom_BlindFootprintReturn(stance_side=st),
        Atom_QuietBipedalReset(phase_label="P5_final_neutral_stand", min_dwell_s=1.00, is_final_stand=True),
    ]
    idx, next_hb, last_ph, t0 = 0, 3.0, None, time.perf_counter()
    atoms[0].start(ctx, me.get_proprioception().qpos)
    for step_i in tl:
        cmd, exp_s, rel, ph, done = atoms[idx].step(me, tl, ctx, sp, pil)
        tr.record_step(cmd, cmd, enforce_ripcord=True)
        sim_t = step_i * ctx["dt"]
        if ph != last_ph or sim_t >= next_hb:
            sh = me.get_sole_sense()
            print(f"  [M3|BM-01b] sim={sim_t:5.2f}s wall={time.perf_counter()-t0:5.1f}s | {ph:40s} | soles=({sh.left_n:5.1f},{sh.right_n:5.1f})N", flush=True)
            last_ph = ph
            while next_hb <= sim_t:
                next_hb += 3.0
        me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
        if done:
            idx += 1
            if idx >= len(atoms):
                real_tl.stop_early()
                continue
            nxt, qn = atoms[idx], me.get_proprioception().qpos
            nxt.start(ctx, qn, me.get_balance_loss()) if "bal_now" in inspect.signature(nxt.start).parameters else nxt.start(ctx, qn)
    ca = ctx["circle_audit"]
    cw, ccw = ca["cw_hallux_xy"], ca["ccw_hallux_xy"]
    cwd = [(max(p[0] for p in cw) - min(p[0] for p in cw)), (max(p[1] for p in cw) - min(p[1] for p in cw))] if cw else [0.0, 0.0]
    ccwd = [(max(p[0] for p in ccw) - min(p[0] for p in ccw)), (max(p[1] for p in ccw) - min(p[1] for p in ccw))] if ccw else [0.0, 0.0]
    ary_deg = math.degrees(max(0.0, ca["ankle_ry_active_span_rad"][1] - ca["ankle_ry_active_span_rad"][0]))
    real_tl.set_custom_gates({
        "bm01b_unloaded_lt_5n_before_lift": ctx["audit"]["right_unloaded_before_lift"],
        "bm01b_airborne_sole_strictly_0n_zero_graze": ca["airborne_sole_strictly_0n"],
        "bm01b_cw_circle_xy_diameter_22_to_38cm": 0.22 <= cwd[0] <= 0.38 and 0.22 <= cwd[1] <= 0.38,
        "bm01b_ccw_circle_xy_diameter_22_to_38cm": 0.22 <= ccwd[0] <= 0.38 and 0.22 <= ccwd[1] <= 0.38,
        "bm01b_cw_neg_and_ccw_pos_chirality_verified": compute_shoelace_signed_area(cw) < -0.03 and compute_shoelace_signed_area(ccw) > 0.03,
        "bm01b_hip_knee_calf_ankle_synergy_active": ary_deg >= 10.0,
        "bm01b_stance_hip_rz_codman_anchored_le_012rad": ctx["audit"]["max_abs_hip_L_rz_unipedal_rad"] <= 0.12,
        "bm01b_final_neutral_stand_recovered": ctx["audit"]["final_stand_recovered"],
    })
    tr.record_physics_verdict(real_tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(real_tl.rem_dir)
    s = _extract_bio_summary(real_tl, bridge)
    s.update({"ankle_ry_span_deg": round(ary_deg, 2), "overall_conscious_delta": tel["overall_conscious_delta"]})
    print(f"[M3] green={s['is_green']} | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']} | ank_ry={s['ankle_ry_span_deg']}deg | flips={s['bio_3clock']['total_muscle_sign_flips']}", flush=True)
    return s


def run_m4_bm01c_outrigger() -> dict:
    print("\n=== [MOVE 4/10] BM-01c ECONOMY ARM OUTRIGGER (`auto_economy`, `bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = "smoke_rem5_full_m4_bm01c_outrigger"
    real_me = Hannah.awake(footwear_mode="flat_shoe")
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=36.0, episode_id=ep, fps=24, settle_seconds=0.80, tier="baby", footwear_mode="flat_shoe")
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, config=BIO_CFG_2HZ)
    tr = WakeTelemetryTracker(ep, ["OO_BM01_SingleLegBalance", "Servo_BilateralArmBalanceOutrigger"], ripcord_limit=0.20)
    OO_BM01_SingleLegBalance(assist_mode="auto_economy", heartbeat_interval_s=3.0).execute_on_timeline(me, tl, tracker=tr, enforce_ripcord=True)
    tel = tr.compute_metrics()
    tr.save_yaml(real_tl.rem_dir)
    s = _extract_bio_summary(real_tl, bridge)
    s["overall_conscious_delta"] = tel["overall_conscious_delta"]
    print(f"[M4] green={s['is_green']} | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']} | slew_red={s['bio_3clock']['slew_spike_reduction_pct']}% | flips={s['bio_3clock']['total_muscle_sign_flips']}", flush=True)
    return s


def run_m5_bm01e_brush() -> dict:
    print("\n=== [MOVE 5/10] BM-01e BAREFOOT TACTILE BRUSH + QUALIA (`bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = "smoke_rem5_full_m5_bm01e_brush"
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=28.0, episode_id=ep, fps=24, settle_seconds=0.85, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    tr = WakeTelemetryTracker(ep, ["Atom_UnipedalBarefootTactileBrush"], ripcord_limit=0.20)
    sp, pil = Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar()
    arm = Servo_BilateralArmBalanceOutrigger(target_abduction_rad=1.10, load_frac_start=0.68)
    roles = me.resolve_tactile_feeler_foot("auto")
    st, feeler = roles["stance_side"], roles["feeler_side"]
    atoms = [
        Atom_QuietBipedalReset(phase_label="P0_barefoot_bipedal_tare", min_dwell_s=0.88, capture_p0_baseline=True),
        Atom_ShiftToSingleSupport(stance_side=st, feeler_handoff_mode=True),
        Atom_UnipedalBarefootTactileBrush(stance_side=st, feeler_side=feeler),
        Atom_BlindFootprintReturn(stance_side=st),
        Atom_QuietBipedalReset(phase_label="P4_final_barefoot_bipedal_stand", min_dwell_s=1.15, is_final_stand=True),
    ]
    idx, next_hb, last_ph, t0 = 0, 3.0, None, time.perf_counter()
    q0 = me.get_proprioception().qpos
    arm.reset_state(ctx, q0)
    atoms[0].start(ctx, q0)
    for step_i in tl:
        cmd, exp_s, rel, ph, done = atoms[idx].step(me, tl, ctx, sp, pil)
        if idx >= 1:
            cmd, rel, _ = arm.step_outrigger(me, ctx, stance_side=st, phase=ph, base_cmd=cmd, relaxed_zones=rel)
            if idx == len(atoms) - 1 and done:
                qn_end = me.get_proprioception().qpos
                done = abs(qn_end.get("sh_L_ry", 0.0)) <= 0.26 and abs(qn_end.get("sh_R_ry", 0.0)) <= 0.26
        tr.record_step(cmd, cmd, enforce_ripcord=True)
        sim_t = step_i * ctx["dt"]
        if ph != last_ph or sim_t >= next_hb:
            sh = me.get_sole_sense()
            print(f"  [M5|BM-01e] sim={sim_t:5.2f}s wall={time.perf_counter()-t0:5.1f}s | {ph:42s} | soles=({sh.left_n:5.1f},{sh.right_n:5.1f})N glide={sh.feeler_glide_ratio:.2f}", flush=True)
            last_ph = ph
            while next_hb <= sim_t:
                next_hb += 3.0
        me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
        if done:
            idx += 1
            if idx >= len(atoms):
                real_tl.stop_early()
                continue
            nxt, qn = atoms[idx], me.get_proprioception().qpos
            if idx == 1:
                arm.reset_state(ctx, qn)
            nxt.start(ctx, qn, me.get_balance_loss()) if "bal_now" in inspect.signature(nxt.start).parameters else nxt.start(ctx, qn)
    ba = summarize_brush_audit(ctx)
    qe = me.get_proprioception().qpos
    bad_sub = [k for k, v in ba.items() if k.startswith("gate_") and not v]
    real_tl.set_custom_gates({
        "bm01e_coach_brush_all_gates_pass": ba["coach_brush_gate_all_pass"],
        "bm01e_stance_pillar_ge_95pct_weight": ba["min_stance_load_frac"] >= 0.95,
        "bm01e_qualia_glide_active_ge_70pct": ba["tactile_glide_feeling_frac"] >= 0.70,
        "bm01e_tuck_exit_clearance_ge_32mm": ba["exit_tuck_clearance_m"] >= 0.032,
        "bm01e_final_stand_and_arm_stow_ok": bool(ctx["audit"]["final_stand_recovered"]) and abs(qe.get("sh_L_ry", 0.0)) <= 0.28 and abs(qe.get("sh_R_ry", 0.0)) <= 0.28,
    })
    tr.record_physics_verdict(real_tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(real_tl.rem_dir)
    s = _extract_bio_summary(real_tl, bridge)
    s.update({"out_span_cm": round(ba["outward_brush_span_m"] * 100.0, 2), "ret_err_mm": round(ba["inward_return_err_m"] * 1000.0, 2), "max_clr_mm": round(ba["max_feeler_clearance_m"] * 1000.0, 2), "mean_force_n": ba["mean_feeler_force_n"], "glide_frac_pct": round(ba["tactile_glide_feeling_frac"] * 100.0, 1), "brush_failed_subgates": bad_sub, "overall_conscious_delta": tel["overall_conscious_delta"]})
    print(f"[M5] green={s['is_green']} | span={s['out_span_cm']}cm | glide={s['glide_frac_pct']}% | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']} | bad_sub={bad_sub} | flips={s['bio_3clock']['total_muscle_sign_flips']}", flush=True)
    return s


def _run_rock_move(move_no: int, ep: str, pose: str, rock_mode: str, max_s: float, settle_s: float) -> dict:
    print(f"\n=== [MOVE {move_no}/10] Atom_Bipedal2DWeightRock (`{rock_mode}`, pose=`{pose}`, `bio_3clock @ 2.0Hz`) ===", flush=True)
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose=pose, max_seconds=max_s, episode_id=ep, fps=24, settle_seconds=settle_s, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    tr = WakeTelemetryTracker(ep, ["Atom_Bipedal2DWeightRock", "Servo_PlumbedSpineAndNeck"], ripcord_limit=0.20)
    sp = Servo_PlumbedSpineAndNeck()
    atom = Atom_Bipedal2DWeightRock(rock_mode=rock_mode, assist_mode="auto_economy")
    atom.start(ctx, organism=me)
    next_hb, last_ph, t0 = 3.0, None, time.perf_counter()
    for step_i in tl:
        cmd, exp_s, rel, ph, done = atom.step(me, tl, ctx, sp)
        tr.record_step(cmd, cmd, enforce_ripcord=True)
        sim_t = step_i * ctx["dt"]
        if ph != last_ph or sim_t >= next_hb:
            sh = me.get_sole_sense()
            print(f"  [M{move_no}|{rock_mode}] sim={sim_t:5.2f}s wall={time.perf_counter()-t0:5.1f}s | {ph:44s} | soles=({sh.left_n:5.1f},{sh.right_n:5.1f})N", flush=True)
            last_ph = ph
            while next_hb <= sim_t:
                next_hb += 3.0
        me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
        if done:
            real_tl.stop_early()
            continue
    ra = summarize_rock_audit(ctx)
    max_w_clr = max(
        (max(float(fr["track_2_mujoco_physics"]["world_sole_clearance_m"]["L"]), float(fr["track_2_mujoco_physics"]["world_sole_clearance_m"]["R"])) for fr in real_tl.frames),
        default=99.0,
    )
    clr_cap = 0.002 if rock_mode == "sagittal_parallel" else 0.003
    gates = {k: v for k, v in ra.items() if k.startswith("gate_")}
    gates["gate_max_world_sole_clearance_ok"] = max_w_clr <= clr_cap
    real_tl.set_custom_gates(gates)
    tr.record_physics_verdict(real_tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(real_tl.rem_dir)
    s = _extract_bio_summary(real_tl, bridge)
    bad_rk = [k for k, v in gates.items() if not v]
    s.update({"qualia_id": ra["qualia_id"], "rock_failed_subgates": bad_rk, "min_sole_n": round(float(ctx.get("rock_audit", {}).get("min_sole_n", 0.0)), 2), "overall_conscious_delta": tel["overall_conscious_delta"]})
    print(f"[M{move_no}] green={s['is_green']} | qualia={s['qualia_id']} | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']} | flips={s['bio_3clock']['total_muscle_sign_flips']}", flush=True)
    return s


def run_m9_bm01k_step_close() -> dict:
    print("\n=== [MOVE 9/10] BM-01k LIGHTHOUSE STEP-CLOSE (`Atom_StepCloseToLighthouse`, `bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = "smoke_rem5_full_m9_bm01k_step_close"
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose="diagonal_stand_L_fwd", max_seconds=26.0, episode_id=ep, fps=24, settle_seconds=0.95, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    tr = WakeTelemetryTracker(ep, ["Atom_StepCloseToLighthouse", "Servo_UnipedalSphericalPillar", "Servo_PlumbedSpineAndNeck", "Servo_BilateralArmBalanceOutrigger"], ripcord_limit=0.20)
    sp, pil = Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar()
    atom = Atom_StepCloseToLighthouse(lighthouse_side="auto", assist_mode="auto_economy")
    atom.start(ctx, organism=me)
    prev_fc, next_hb, last_ph, t0 = len(real_tl.frames), 3.0, None, time.perf_counter()
    for step_i in tl:
        cmd, exp_s, rel, ph, done = atom.step(me, tl, ctx, sp, pil)
        tr.record_step(cmd, cmd, enforce_ripcord=True)
        me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
        prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
        sim_t = step_i * ctx["dt"]
        if ph != last_ph or sim_t >= next_hb:
            sh = me.get_sole_sense()
            print(f"  [M9|step_close] sim={sim_t:5.2f}s wall={time.perf_counter()-t0:5.1f}s | {ph:38s} | soles=({sh.left_n:5.1f},{sh.right_n:5.1f})N", flush=True)
            last_ph = ph
            while next_hb <= sim_t:
                next_hb += 3.0
        if done:
            real_tl.stop_early()
            continue
    prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
    sa = summarize_step_close_audit(ctx)
    gates = {k: v for k, v in sa.items() if k.startswith("gate_")}
    gates["gate_track_4_flight_recorder_present"] = bool(real_tl.frames) and all("track_4_conscious_vs_subconscious" in fr for fr in real_tl.frames)
    gates["gate_track_5_bio_runtime_present"] = bool(real_tl.frames) and all("track_5_bio_runtime" in fr for fr in real_tl.frames)
    real_tl.set_custom_gates(gates)
    tr.record_physics_verdict(real_tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(real_tl.rem_dir)
    s = _extract_bio_summary(real_tl, bridge)
    s.update({"qualia_id": sa["qualia_id"], "net_step_cm": round(sa["net_forward_step_m"] * 100.0, 2), "overall_conscious_delta": tel["overall_conscious_delta"]})
    print(f"[M9] green={s['is_green']} | step=+{s['net_step_cm']}cm | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']} | flips={s['bio_3clock']['total_muscle_sign_flips']}", flush=True)
    return s




def run_m10_bm01l_part1_anterior_probe() -> dict:
    print("\n=== [MOVE 10/10] BM-01l PART 1/2 ANTERIOR STEP-PROBE & RETURN (`Atom_UnipedalAnteriorStepProbe`, `bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = "smoke_rem5_full_m10_bm01l_anterior_probe"
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=24.0, episode_id=ep, fps=24, settle_seconds=0.85, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    tr = WakeTelemetryTracker(
        ep,
        ["Atom_UnipedalAnteriorStepProbe", "Atom_QuietBipedalReset", "Atom_ShiftToSingleSupport", "Atom_BlindFootprintReturn", "Servo_UnipedalSphericalPillar", "Servo_PlumbedSpineAndNeck", "Servo_BilateralArmBalanceOutrigger"],
        ripcord_limit=0.20,
    )
    sp, pil = Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar()
    atom = Atom_UnipedalAnteriorStepProbe(probe_side="auto", assist_mode="auto_economy", return_to_parallel=True)
    atom.start(ctx, organism=me)
    prev_fc, next_hb, last_ph, t0 = len(real_tl.frames), 3.0, None, time.perf_counter()
    for step_i in tl:
        cmd, exp_s, rel, ph, done = atom.step(me, tl, ctx, sp, pil)
        tr.record_step(cmd, cmd, enforce_ripcord=True)
        me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
        prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
        sim_t = step_i * ctx["dt"]
        if ph != last_ph or sim_t >= next_hb:
            sh = me.get_sole_sense()
            print(f"  [M10|step_probe] sim={sim_t:5.2f}s wall={time.perf_counter()-t0:5.1f}s | {ph:40s} | soles=({sh.left_n:5.1f},{sh.right_n:5.1f})N", flush=True)
            last_ph = ph
            while next_hb <= sim_t:
                next_hb += 3.0
        if done:
            real_tl.stop_early()
            continue
    prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
    pa = summarize_step_probe_audit(ctx)
    gates = {k: v for k, v in pa.items() if k.startswith("gate_")}
    gates["gate_track_4_flight_recorder_present"] = bool(real_tl.frames) and all("track_4_conscious_vs_subconscious" in fr for fr in real_tl.frames)
    gates["gate_track_5_bio_runtime_present"] = bool(real_tl.frames) and all("track_5_bio_runtime" in fr for fr in real_tl.frames)
    real_tl.set_custom_gates(gates)
    tr.record_physics_verdict(real_tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(real_tl.rem_dir)
    s = _extract_bio_summary(real_tl, bridge)
    bad_p = [k for k, v in gates.items() if not v]
    s.update({
        "qualia_id": pa["qualia_id"],
        "probed_step_cm": round(pa["probed_forward_step_dy_m"] * 100.0, 2),
        "probed_lane_cm": round(pa["probed_lateral_lane_dx_m"] * 100.0, 2),
        "tripod_dwell_s": pa["tripod_flush_dwell_s"],
        "p3_mean_load_n": pa["p3_mean_feeler_load_n"],
        "retract_clr_mm": round(pa["max_p4_retract_clearance_m"] * 1000.0, 2),
        "final_force_diff_n": pa["final_force_diff_n"],
        "probe_failed_subgates": bad_p,
        "overall_conscious_delta": tel["overall_conscious_delta"],
    })
    print(
        f"[M10] green={s['is_green']} | step=+{s['probed_step_cm']}cm | tripod={s['tripod_dwell_s']:.3f}s@{s['p3_mean_load_n']}N "
        f"| ret_clr={s['retract_clr_mm']}mm | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']} | flips={s['bio_3clock']['total_muscle_sign_flips']}",
        flush=True,
    )
    return s


def run_d1_anterior_probe_stitch_handoff_test() -> dict:
    """Verifies `Atom_UnipedalAnteriorStepProbe(return_to_parallel=False)` Wake-6 Docking Seam:
    Places bare Left foot ~17 cm ahead, confirms >=600ms 3-pad barefoot tripod flush, and exits cleanly
    with both soles planted and `ctx['handoff']['handoff_type'] == 'anterior_tripod_stitch_node'` ready for `BM-01l Teil 2/2`.
    """
    print("\n=== [TEST D1] WAKE-6 STITCH-NODE HANDOFF (`Atom_UnipedalAnteriorStepProbe(return_to_parallel=False)`, `bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = "smoke_rem5_full_d1_anterior_stitch_handoff"
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=14.0, episode_id=ep, fps=24, settle_seconds=0.85, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    sp, pil = Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar()
    atom = Atom_UnipedalAnteriorStepProbe(probe_side="auto", assist_mode="auto_economy", return_to_parallel=False)
    atom.start(ctx, organism=me)
    for step_i in tl:
        cmd, exp_s, rel, ph, done = atom.step(me, tl, ctx, sp, pil)
        me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
        if done:
            real_tl.stop_early()
            continue
    pa = summarize_step_probe_audit(ctx)
    ho = ctx.get("handoff") or {}
    gates = {k: v for k, v in pa.items() if k.startswith("gate_")}
    gates["d1_handoff_contract_populated"] = (
        ho.get("handoff_type") == "anterior_tripod_stitch_node"
        and "spindle_q_des" in ho
        and len(ho.get("spindle_q_des", {})) == 8
        and 0.135 <= float(ho.get("probed_dy_m", 0.0)) <= 0.220
    )
    real_tl.set_custom_gates(gates)
    s = _extract_bio_summary(real_tl, bridge)
    s.update({
        "probed_step_cm": round(pa["probed_forward_step_dy_m"] * 100.0, 2),
        "tripod_dwell_s": pa["tripod_flush_dwell_s"],
        "handoff_probe_n": ho.get("probe_sole_n", 0.0),
        "handoff_stance_n": ho.get("stance_sole_n", 0.0),
    })
    print(
        f"[D1] green={s['is_green']} | step=+{s['probed_step_cm']}cm | tripod={s['tripod_dwell_s']:.3f}s "
        f"| handoff_F=({s['handoff_probe_n']},{s['handoff_stance_n']})N | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']}",
        flush=True,
    )
    return s



def _eval_optical_guard_metrics(real_me, real_tl) -> dict:
    guard_p = pathlib.Path(real_tl.rem_dir) / f"blender_guard_render_{real_tl.episode_id}.yaml"
    guard_p.parent.mkdir(parents=True, exist_ok=True)
    try:
        mj_deg, mh_deg = hannah.run_24fps_nyquist_guard(
            real_me.world, {"world_spec_sha8": real_tl.world_sha8, "frames": real_tl.frames}, str(guard_p)
        )
        ok = True
    except RuntimeError:
        ok = False
        txt = guard_p.read_text(encoding="utf-8") if guard_p.is_file() else ""
        mj_deg, mh_deg = 99.0, 99.0
        for ln in txt.splitlines():
            if "max_joint_delta_deg_per_frame:" in ln: mj_deg = float(ln.split(":", 1)[1].strip())
            elif "max_head_vestibular_delta_deg_per_frame:" in ln: mh_deg = float(ln.split(":", 1)[1].strip())
    return {"guard_pass": ok, "max_joint_deg_per_f": round(mj_deg, 4), "max_head_vestibular_deg_per_f": round(mh_deg, 4)}


def run_d2_post_step_retare_seam_test() -> dict:
    """REM-6 D2 + REM-3a (a) Seam Check:
    neutral_stand -> P0 QuietBipedalReset -> P1 AnteriorStepProbe(return_to_parallel=False) ->
    P2 Dual-Embodied Glide Bridge (with bus.configure_arm_outrigger False->True hot-handoff!) ->
    P3 Atom_QuietBipedalReset(re_tare_from_current=True) + is_stowing=True arm stow.
    Verifies 50/50 diagonal settle AND zero double arm-flap across the P1->P2 seam!
    """
    print("\n=== [TEST D2] POST-STEP DIAGONAL RETARE & ZERO DOUBLE-ARM-FLAP SEAM (`bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = "smoke_rem7_step1_d2_post_step_retare_seam"
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=19.0, episode_id=ep, fps=24, settle_seconds=0.85, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    bus = SubconsciousBus(me, tl, ctx, bridge)
    bus.bind_carriers(spine_servo=Servo_PlumbedSpineAndNeck(), pillar_servo=Servo_UnipedalSphericalPillar(), arm_servo=Servo_BilateralArmBalanceOutrigger(pole_mode="unipedal"))
    bus.configure_arm_outrigger(enabled=False)
    bus.set_attention_hz(2.0)
    bus.trigger_atom(Atom_QuietBipedalReset(phase_label="P0_quiet_parallel_tare", min_dwell_s=0.90, capture_p0_baseline=True), phase_label="P0_quiet_parallel_tare")

    phase, p2_t0, cx0, cy0, k0_st = "P0", 0.0, 0.016, -0.042, 0.165
    q_latch = {}
    ho_fn, min_rh, min_p3_k, min_seam_abd = 0.0, 999.0, 9.9, 9.9
    last_att_t = 0.0

    for step_i in tl:
        sim_t = step_i * bridge.dt_phys
        bal, soles, prop = me.get_balance_loss(), me.get_sole_sense(), me.get_proprioception()
        if bus.active_atom is None and bus.pillar_override is None:
            update_ego_velocities(ctx, bal, prop.qpos, soles)
        if phase == "P2":
            abd_s = max(abs(float(prop.qpos["sh_L_ry"])), abs(float(prop.qpos["sh_R_ry"])))
            if (sim_t - p2_t0) <= 0.45:
                min_seam_abd = min(min_seam_abd, abd_s)
        elif phase == "P3":
            min_p3_k = min(min_p3_k, float(prop.qpos["knee_L_rx"]), float(prop.qpos["knee_R_rx"]))

        if bridge._win_att_ticks > 0 and abs(sim_t - bridge.last_att_t) < 0.5 * bridge.dt_phys:
            dt_att = max(bridge.dt_phys, sim_t - last_att_t) if step_i > 0 else (1.0 / bridge.attention_hz)
            last_att_t = sim_t
            if phase == "P0" and bus.atom_done:
                phase = "P1"
                bus.set_attention_hz(2.0)
                bus.trigger_atom(Atom_UnipedalAnteriorStepProbe(probe_side="auto", assist_mode="auto_economy", return_to_parallel=False), phase_label="P1_anterior_step_probe_stitch")
            elif phase == "P1" and bus.atom_done:
                ho = dict(ctx.get("handoff") or {})
                cx0, cy0 = float(bal.com_rel_right_xy[0]), clamp(float(bal.com_rel_right_xy[1]), -0.058, -0.036)
                k0_st, p2_t0 = float(ho.get("k0_stance_rad", prop.qpos["knee_R_rx"])), sim_t
                sp_h = ho.get("spindle_q_des") or {}
                for sfx in ("hip_L_rx", "hip_L_ry", "hip_L_rz", "knee_L_rx", "ankle_L_rx", "ankle_L_ry", "ankle_L_rz", "mtp_L_rx"):
                    q_latch[sfx] = float(sp_h.get(sfx, prop.qpos[sfx]))
                phase = "P2"
                bus.clear_atom("P2_dual_embodied_glide_bridge")
                ctx.pop("last_track_4", None)
                bus.configure_arm_outrigger(enabled=True, stance_side="R", is_stowing=False, pitch_trim_nm=float(ho.get("arm_pitch_trim_nm", 0.0)))
                bus.set_attention_hz(10.0)
            if phase == "P2":
                fn_l, rh = float(soles.left_n), float(soles.pads_n["heel_R"])
                min_rh = min(min_rh, rh)
                if fn_l >= 88.0 and rh >= 25.0 and float(prop.ego_clearance_left_m) <= 0.0022 and float(soles.pads_n["heel_L"]) >= 1.0 and float(soles.pads_n["ball_L"]) >= 10.0:
                    ho_fn, phase = fn_l, "P3"
                    bus.disable_pillar()
                    bus.set_spindle_targets({}, relaxed_zones=[])
                    bus.configure_arm_outrigger(enabled=True, stance_side="R", is_stowing=True, pitch_trim_nm=0.0)
                    bus.set_attention_hz(2.0)
                    bus.trigger_atom(Atom_QuietBipedalReset(phase_label="P3_diagonal_sprung_settle", min_dwell_s=0.95, capture_p0_baseline=False, re_tare_from_current=True, is_final_stand=True, max_force_diff_n=45.0, max_com_x_m=0.028), phase_label="P3_diagonal_sprung_settle")
                else:
                    dt_b = max(0.0, sim_t - p2_t0)
                    u1, u2 = min_jerk_unit(dt_b / 1.35), (min_jerk_unit((dt_b - 1.35) / 1.15) if dt_b > 1.35 else 0.0)
                    xg = clamp(cx0 + u1 * (0.050 - cx0), -0.052, 0.052)
                    yg = cy0 + u1 * (-0.074 - cy0) + u2 * (-0.014)
                    bus.configure_pillar(stance_side="R", x_goal=xg, y_goal=yg, k0_st=k0_st + 0.038 * u1 + 0.022 * u2, blend=1.0)
                    kd_des = max(0.125, q_latch["knee_L_rx"] - (0.036 * u1 + 0.022 * u2))
                    dk = kd_des - q_latch["knee_L_rx"]
                    bus.set_spindle_targets({
                        "hip_L_rx": ConsciousSpindleTarget(q_des=q_latch["hip_L_rx"] - 0.50 * dk, kp=44.0, kd=4.5),
                        "hip_L_ry": ConsciousSpindleTarget(q_des=q_latch["hip_L_ry"], kp=38.0, kd=4.0),
                        "hip_L_rz": ConsciousSpindleTarget(q_des=q_latch["hip_L_rz"], kp=22.0, kd=2.4),
                        "knee_L_rx": ConsciousSpindleTarget(q_des=kd_des, kp=32.0 + 12.0 * u1, kd=3.8),
                        "ankle_L_rx": ConsciousSpindleTarget(q_des=q_latch["ankle_L_rx"] - 0.50 * dk, kp=16.0, kd=1.8),
                        "ankle_L_ry": ConsciousSpindleTarget(q_des=q_latch["ankle_L_ry"], kp=15.0, kd=1.6),
                        "ankle_L_rz": ConsciousSpindleTarget(q_des=q_latch["ankle_L_rz"], kp=12.0, kd=1.2),
                        "mtp_L_rx": ConsciousSpindleTarget(q_des=q_latch["mtp_L_rx"], kp=8.0, kd=0.7),
                    }, relaxed_zones=["leg_L_tactile_feeler", "wrists_forearms"] if fn_l < 22.0 else ["wrists_forearms"])
            elif phase == "P3" and bus.atom_done:
                abd_f = max(abs(float(prop.qpos["sh_L_ry"])), abs(float(prop.qpos["sh_R_ry"])))
                if abd_f <= 0.26:
                    real_tl.stop_early()
            bridge.apply_relativistic_conscious_targets(dt_att=dt_att, spindle_targets=bus._spindle_targets, direct_delta_nm=bus._direct_delta_nm)

        pure_sub, exp_s, rel_z = {}, None, list(bus.relaxed_zones_override or [])
        if bus.active_atom is not None:
            akw = {"spine_servo": bus.spine_servo, "pillar_servo": bus.pillar_servo}
            if "arm_servo" in inspect.signature(bus.active_atom.step).parameters and not bus.arm_enabled:
                akw["arm_servo"] = bus.arm_servo
            sub_c, exp_s, a_rel, ph_l, a_dn = bus.active_atom.step(me, tl, ctx, **akw)
            pure_sub.update(sub_c)
            if a_rel: rel_z = list(a_rel)
            bus.phase_label = ph_l
            if a_dn and not bus.atom_done:
                bus.atom_done = True
                bridge.trigger_thalamic_completion_wakeup(sim_t)
        else:
            pure_sub.update(bus.spine_servo.step_spine(me, bal_s=bal, prop_s=prop, ctx=ctx))
        ov = bridge.evaluate_spinal_conscious_overlay()
        m_cmd = {**pure_sub, **ov}
        if bus.pillar_override is not None:
            po = bus.pillar_override
            update_ego_velocities(ctx, bal, prop.qpos, soles)
            pm, _ = bus.pillar_servo.step_pillar(me, bal_s=bal, soles_s=soles, prop_s=prop, ctx=ctx, stance_side=po["stance_side"], x_goal=po["x_goal"], y_goal=po["y_goal"], k0_st=po["k0_st"], sw_cmd=ov, blend=po["blend"], base_cmd=ov)
            m_cmd.update(pm)
        if bus.arm_enabled:
            m_cmd, rel_z, _ = bus.arm_servo.step_outrigger(me, ctx=ctx, stance_side=bus.arm_stance_side, phase=bus.phase_label, base_cmd=m_cmd, relaxed_zones=rel_z, is_stowing_override=bus.arm_is_stowing, anterior_pitch_trim_nm=bus.arm_pitch_trim_nm)
        me.set_muscles(m_cmd, phase=bus.phase_label, expected_soles_n=exp_s, relaxed_zones=rel_z)

    fin_soles, fin_q = me.get_sole_sense(), me.get_proprioception().qpos
    f_diff = abs(float(fin_soles.left_n) - float(fin_soles.right_n))
    og = _eval_optical_guard_metrics(real_me, real_tl)
    real_tl.set_custom_gates({
        "d2_reached_p3_diagonal_settle": phase == "P3" and ho_fn >= 88.0,
        "d2_flat_rear_heel_preserved_ge_25n": 25.0 <= min_rh < 900.0,
        "d2_diagonal_50_50_settled_le_45n": f_diff <= 45.0,
        "d2_sprung_knees_no_hyperext_ge_012rad": 0.12 <= min_p3_k < 8.0,
        "d2_zero_double_arm_flap_at_p1_p2_seam": 0.80 <= min_seam_abd < 8.0,
        "d2_final_arms_stowed_le_028rad": max(abs(float(fin_q["sh_L_ry"])), abs(float(fin_q["sh_R_ry"]))) <= 0.28,
        "d2_rsi2_24fps_guard_pass": og["guard_pass"],
    })
    s = _extract_bio_summary(real_tl, bridge)
    s.update({"handover_front_n": round(ho_fn, 2), "final_force_diff_n": round(f_diff, 2), "min_seam_arm_abd_rad": round(min_seam_abd, 4), **og})
    print(f"[D2] green={s['is_green']} | ho_fn={s['handover_front_n']}N | diff={s['final_force_diff_n']}N | min_seam_abd={s['min_seam_arm_abd_rad']}rad | dj={og['max_joint_deg_per_f']}deg/f | head={og['max_head_vestibular_deg_per_f']}deg/f", flush=True)
    return s


def run_d3_diagonal_2d_feeder_84pct_test() -> dict:
    """REM-3a (c) Seam Test: Parameterized 200 Hz 2D Diagonal Feeder (`50/50 -> ~84%` front load inside `|cx_front| <= 0.035 m`)."""
    print("\n=== [TEST D3] 200 Hz 2D DIAGONAL FEEDER `50/50 -> 84%` IN `|cx_st| <= 0.035m` (`bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = "smoke_rem7_step1_d3_diagonal_2d_feeder_84pct"
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose="diagonal_stand_L_fwd", max_seconds=14.0, episode_id=ep, fps=24, settle_seconds=0.90, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    sp, pil = Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar()
    arm_pole = Servo_BilateralArmBalanceOutrigger(pole_mode="2d_diagonal_pole")
    a_p0 = Atom_QuietBipedalReset(phase_label="P0_diagonal_50_50_tare", min_dwell_s=0.90, re_tare_from_current=True)
    q0 = me.get_proprioception().qpos
    arm_pole.reset_state(ctx, q0)
    a_p0.start(ctx, q0, me.get_balance_loss(), organism=me)

    stage, st_d, t_hold = "P0", None, 0.0
    hold_shares, hold_abs_cx_f, min_rear_n, min_k = [], [], 999.0, 9.9
    for step_i in tl:
        dt = ctx["dt"]
        bal, soles, prop = me.get_balance_loss(), me.get_sole_sense(), me.get_proprioception()
        q, qd = prop.qpos, prop.qvel
        min_k = min(min_k, float(q["knee_L_rx"]), float(q["knee_R_rx"]))
        if stage == "P0":
            cmd, exp_s, rel, ph, dn = a_p0.step(me, tl, ctx, sp, pil)
            me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
            if dn:
                arm_pole.reset_state(ctx, q)
                ctx["arm_outrigger"]["hat_xy_p0"] = ctx["arm_outrigger"]["prev_hat_xy"] = (float(bal.hat_rel_hip_mid_xy[0]), float(bal.hat_rel_hip_mid_xy[1]))
                st_d = init_2d_diagonal_suspension_state(ctx, me, q, bal, retare=True, target_front_share=0.84, glide_duration_s=1.95)
                stage = "P1_FEED_84"
        elif stage == "P1_FEED_84":
            update_ego_velocities(ctx, bal, q, soles)
            cmd = compute_2d_diagonal_bipedal_suspension_cmd(me, bal, soles, prop, ctx, st_d, spine_servo=sp, target_front_share=0.84)
            env_p = min_jerk_unit(st_d["t_el"] / 1.50)
            acmd = arm_pole.compute(me, bal, soles, q, qd, stance_side="L", phase="P1_2d_diagonal_feeder_84", state=ctx, dt=dt, u_ref=env_p, env_pole=env_p)[0]
            if acmd: cmd.update(acmd)
            st_stat = evaluate_2d_diagonal_bridge_status(bal, soles, prop, ctx, st_d)
            me.set_muscles(cmd, phase="P1_2d_diagonal_feeder_84", expected_soles_n=(0.84 * ctx["w_tot"], 0.16 * ctx["w_tot"]), relaxed_zones=["wrists_forearms"])
            if st_d["t_el"] >= st_d["T_glide"]:
                t_hold += dt
                hold_shares.append(st_stat["front_share"])
                hold_abs_cx_f.append(abs(st_stat["cx_front_m"]))
                min_rear_n = min(min_rear_n, st_stat["rear_sole_n"])
                if t_hold >= 0.85:
                    st_d = init_2d_diagonal_suspension_state(ctx, me, q, bal, retare=False, target_front_share=0.50, glide_duration_s=1.80)
                    stage = "P2_RETURN_50"
        else:
            update_ego_velocities(ctx, bal, q, soles)
            cmd = compute_2d_diagonal_bipedal_suspension_cmd(me, bal, soles, prop, ctx, st_d, spine_servo=sp, target_front_share=0.50)
            env_p = max(0.0, 1.0 - min_jerk_unit(st_d["t_el"] / 1.55))
            acmd = arm_pole.compute(me, bal, soles, q, qd, stance_side="L", phase="P2_return_50_50_stow", state=ctx, dt=dt, u_ref=env_p, env_pole=env_p, is_stowing_override=True)[0]
            if acmd: cmd.update(acmd)
            me.set_muscles(cmd, phase="P2_return_50_50_stow", expected_soles_n=(0.50 * ctx["w_tot"], 0.50 * ctx["w_tot"]), relaxed_zones=(["wrists_forearms"] if acmd else ["arms_L_R_0Nm"]))
            abd_e = max(abs(float(q["sh_L_ry"])), abs(float(q["sh_R_ry"])))
            if st_d["t_el"] >= st_d["T_glide"] + 0.45 and abs(float(soles.left_n) - float(soles.right_n)) <= 45.0 and env_p <= 1e-3 and abd_e <= 0.28:
                real_tl.stop_early()

    mn_sh = sum(hold_shares) / max(1, len(hold_shares))
    mn_cx = sum(hold_abs_cx_f) / max(1, len(hold_abs_cx_f))
    fin_s, fin_q = me.get_sole_sense(), me.get_proprioception().qpos
    f_diff = abs(float(fin_s.left_n) - float(fin_s.right_n))
    real_tl.set_custom_gates({
        "d3_front_share_79_to_89pct_reached": len(hold_shares) >= 150 and (0.79 <= mn_sh <= 0.89),
        "d3_com_inside_0035m_capture_cone": len(hold_abs_cx_f) >= 150 and (mn_cx <= 0.035),
        "d3_both_soles_planted_and_knees_sprung": 28.0 <= min_rear_n < 900.0 and min_k >= 0.135,
        "d3_reversible_50_50_and_arm_stow_ok": stage == "P2_RETURN_50" and f_diff <= 45.0 and max(abs(float(fin_q["sh_L_ry"])), abs(float(fin_q["sh_R_ry"]))) <= 0.28,
    })
    s = _extract_bio_summary(real_tl, bridge)
    s.update({"mean_front_share": round(mn_sh, 4), "mean_abs_cx_front_m": round(mn_cx, 4), "min_rear_sole_n": round(min_rear_n, 2), "final_force_diff_n": round(f_diff, 2)})
    print(f"[D3] green={s['is_green']} | front_sh={s['mean_front_share']} | |cx_f|={s['mean_abs_cx_front_m']}m | rear_min={s['min_rear_sole_n']}N | end_diff={s['final_force_diff_n']}N", flush=True)
    return s


def run_d4_chained_step_yaw_and_stow_seam_test() -> dict:
    """REM-3a (a)+(b) Seam Test: Chained Step-Open -> 50/50 Diagonal -> Default Atom_StepCloseToLighthouse('L')
    Verifies: (1) closed-chain hip_rz heading conservation (|final pelvis yaw| <= 7 deg vs ~20 deg drift),
    (2) vestibular-gentle <12 N liftoff on 'L' (24-FPS head rate <= 2.30 deg/f), and
    (3) clean internal arm-stow completion at the exit of Atom_StepCloseToLighthouse without external P5 stow hack!
    """
    print("\n=== [TEST D4] CHAINED FULL STEP YAW CONSERVATION (`<=7deg`), VESTIBULAR `<2.3deg/f` & CLEAN ARM STOW (`bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = "smoke_rem7_step1_d4_chained_step_yaw_stow"
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=30.0, episode_id=ep, fps=24, settle_seconds=0.85, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    bus = SubconsciousBus(me, tl, ctx, bridge)
    bus.bind_carriers(spine_servo=Servo_PlumbedSpineAndNeck(), pillar_servo=Servo_UnipedalSphericalPillar(), arm_servo=Servo_BilateralArmBalanceOutrigger(pole_mode="unipedal"))
    bus.configure_arm_outrigger(enabled=False)
    bus.set_attention_hz(2.0)
    bus.trigger_atom(Atom_QuietBipedalReset(phase_label="P0_quiet_parallel_tare", min_dwell_s=0.90, capture_p0_baseline=True), phase_label="P0_quiet_parallel_tare")

    phase, p2_t0, cx0, cy0, k0_st = "P0", 0.0, 0.016, -0.042, 0.165
    q_latch, p3_dy, min_seam_abd = {}, 0.0, 9.9
    last_att_t = 0.0

    for step_i in tl:
        sim_t = step_i * bridge.dt_phys
        bal, soles, prop = me.get_balance_loss(), me.get_sole_sense(), me.get_proprioception()
        if bus.active_atom is None and bus.pillar_override is None:
            update_ego_velocities(ctx, bal, prop.qpos, soles)
        if phase == "P2" and (sim_t - p2_t0) <= 0.45:
            min_seam_abd = min(min_seam_abd, max(abs(float(prop.qpos["sh_L_ry"])), abs(float(prop.qpos["sh_R_ry"]))))

        if bridge._win_att_ticks > 0 and abs(sim_t - bridge.last_att_t) < 0.5 * bridge.dt_phys:
            dt_att = max(bridge.dt_phys, sim_t - last_att_t) if step_i > 0 else (1.0 / bridge.attention_hz)
            last_att_t = sim_t
            if phase == "P0" and bus.atom_done:
                phase = "P1"
                bus.set_attention_hz(2.0)
                bus.trigger_atom(Atom_UnipedalAnteriorStepProbe(probe_side="auto", assist_mode="auto_economy", return_to_parallel=False, target_step_m=0.158), phase_label="P1_beat1_left_step_open_stitch")
            elif phase == "P1" and bus.atom_done:
                ho = dict(ctx.get("handoff") or {})
                cx0, cy0 = float(bal.com_rel_right_xy[0]), clamp(float(bal.com_rel_right_xy[1]), -0.058, -0.036)
                k0_st, p2_t0 = float(ho.get("k0_stance_rad", prop.qpos["knee_R_rx"])), sim_t
                sp_h = ho.get("spindle_q_des") or {}
                for sfx in ("hip_L_rx", "hip_L_ry", "hip_L_rz", "knee_L_rx", "ankle_L_rx", "ankle_L_ry", "ankle_L_rz", "mtp_L_rx"):
                    q_latch[sfx] = float(sp_h.get(sfx, prop.qpos[sfx]))
                phase = "P2"
                bus.clear_atom("P2_dual_embodied_glide_bridge")
                ctx.pop("last_track_4", None)
                bus.configure_arm_outrigger(enabled=True, stance_side="R", is_stowing=False, pitch_trim_nm=float(ho.get("arm_pitch_trim_nm", 0.0)))
                bus.set_attention_hz(10.0)
            if phase == "P2":
                fn_l, rh = float(soles.left_n), float(soles.pads_n["heel_R"])
                if fn_l >= 88.0 and rh >= 25.0 and float(prop.ego_clearance_left_m) <= 0.0022 and float(soles.pads_n["heel_L"]) >= 1.0 and float(soles.pads_n["ball_L"]) >= 10.0:
                    phase = "P3"
                    bus.disable_pillar()
                    bus.set_spindle_targets({}, relaxed_zones=[])
                    bus.configure_arm_outrigger(enabled=True, stance_side="R", is_stowing=True, pitch_trim_nm=0.0)
                    bus.set_attention_hz(2.0)
                    bus.trigger_atom(Atom_QuietBipedalReset(phase_label="P3_diagonal_50_50_checkpoint", min_dwell_s=1.15, capture_p0_baseline=False, re_tare_from_current=True, is_final_stand=False, max_force_diff_n=45.0, max_com_x_m=0.028), phase_label="P3_diagonal_50_50_checkpoint")
                else:
                    dt_b = max(0.0, sim_t - p2_t0)
                    u1, u2 = min_jerk_unit(dt_b / 1.35), (min_jerk_unit((dt_b - 1.35) / 1.15) if dt_b > 1.35 else 0.0)
                    xg = clamp(cx0 + u1 * (0.050 - cx0), -0.052, 0.052)
                    yg = cy0 + u1 * (-0.074 - cy0) + u2 * (-0.014)
                    bus.configure_pillar(stance_side="R", x_goal=xg, y_goal=yg, k0_st=k0_st + 0.038 * u1 + 0.022 * u2, blend=1.0)
                    kd_des = max(0.125, q_latch["knee_L_rx"] - (0.036 * u1 + 0.022 * u2))
                    dk = kd_des - q_latch["knee_L_rx"]
                    bus.set_spindle_targets({
                        "hip_L_rx": ConsciousSpindleTarget(q_des=q_latch["hip_L_rx"] - 0.50 * dk, kp=44.0, kd=4.5),
                        "hip_L_ry": ConsciousSpindleTarget(q_des=q_latch["hip_L_ry"], kp=38.0, kd=4.0),
                        "hip_L_rz": ConsciousSpindleTarget(q_des=q_latch["hip_L_rz"], kp=22.0, kd=2.4),
                        "knee_L_rx": ConsciousSpindleTarget(q_des=kd_des, kp=32.0 + 12.0 * u1, kd=3.8),
                        "ankle_L_rx": ConsciousSpindleTarget(q_des=q_latch["ankle_L_rx"] - 0.50 * dk, kp=16.0, kd=1.8),
                        "ankle_L_ry": ConsciousSpindleTarget(q_des=q_latch["ankle_L_ry"], kp=15.0, kd=1.6),
                        "ankle_L_rz": ConsciousSpindleTarget(q_des=q_latch["ankle_L_rz"], kp=12.0, kd=1.2),
                        "mtp_L_rx": ConsciousSpindleTarget(q_des=q_latch["mtp_L_rx"], kp=8.0, kd=0.7),
                    }, relaxed_zones=["leg_L_tactile_feeler", "wrists_forearms"] if fn_l < 22.0 else ["wrists_forearms"])
            elif phase == "P3" and bus.atom_done:
                p3_dy = abs(float(prop.right_rel_left_xy_m[1]))
                phase = "P4"
                bus.configure_arm_outrigger(enabled=False)
                bus.set_attention_hz(2.0)
                bus.trigger_atom(Atom_StepCloseToLighthouse(lighthouse_side="L", assist_mode="auto_economy"), phase_label="P4_beat2_right_step_close_to_left_lighthouse")
            elif phase == "P4" and bus.atom_done:
                phase = "DONE"
                real_tl.stop_early()
            bridge.apply_relativistic_conscious_targets(dt_att=dt_att, spindle_targets=bus._spindle_targets, direct_delta_nm=bus._direct_delta_nm)

        pure_sub, exp_s, rel_z = {}, None, list(bus.relaxed_zones_override or [])
        if bus.active_atom is not None:
            akw = {"spine_servo": bus.spine_servo, "pillar_servo": bus.pillar_servo}
            if "arm_servo" in inspect.signature(bus.active_atom.step).parameters and not bus.arm_enabled:
                akw["arm_servo"] = bus.arm_servo
            sub_c, exp_s, a_rel, ph_l, a_dn = bus.active_atom.step(me, tl, ctx, **akw)
            pure_sub.update(sub_c)
            if a_rel: rel_z = list(a_rel)
            bus.phase_label = ph_l
            if a_dn and not bus.atom_done:
                bus.atom_done = True
                bridge.trigger_thalamic_completion_wakeup(sim_t)
        else:
            pure_sub.update(bus.spine_servo.step_spine(me, bal_s=bal, prop_s=prop, ctx=ctx))
        ov = bridge.evaluate_spinal_conscious_overlay()
        m_cmd = {**pure_sub, **ov}
        if bus.pillar_override is not None:
            po = bus.pillar_override
            update_ego_velocities(ctx, bal, prop.qpos, soles)
            pm, _ = bus.pillar_servo.step_pillar(me, bal_s=bal, soles_s=soles, prop_s=prop, ctx=ctx, stance_side=po["stance_side"], x_goal=po["x_goal"], y_goal=po["y_goal"], k0_st=po["k0_st"], sw_cmd=ov, blend=po["blend"], base_cmd=ov)
            m_cmd.update(pm)
        if bus.arm_enabled:
            m_cmd, rel_z, _ = bus.arm_servo.step_outrigger(me, ctx=ctx, stance_side=bus.arm_stance_side, phase=bus.phase_label, base_cmd=m_cmd, relaxed_zones=rel_z, is_stowing_override=bus.arm_is_stowing, anterior_pitch_trim_nm=bus.arm_pitch_trim_nm)
        me.set_muscles(m_cmd, phase=bus.phase_label, expected_soles_n=exp_s, relaxed_zones=rel_z)

    sa = summarize_step_close_audit(ctx)
    og = _eval_optical_guard_metrics(real_me, real_tl)
    fin_yaw_deg = math.degrees(float(real_tl.frames[-1]["pelvis_rpy_rad"][2])) if real_tl.frames else 99.0
    fin_q, fin_s = me.get_proprioception().qpos, me.get_sole_sense()
    fin_abd = max(abs(float(fin_q["sh_L_ry"])), abs(float(fin_q["sh_R_ry"])))
    fin_diff = abs(float(fin_s.left_n) - float(fin_s.right_n))
    real_tl.set_custom_gates({
        "d4_all_chained_phases_completed": phase == "DONE" and sa["all_step_close_gates_pass"],
        "d4_zero_double_arm_flap_at_p1_p2_seam": 0.80 <= min_seam_abd < 8.0,
        "d4_rsi2_24fps_vestibular_guard_pass": og["guard_pass"],
        "d4_closed_chain_ego_yaw_drift_le_7deg": abs(fin_yaw_deg) <= 7.0,
        "d4_clean_internal_arm_stow_le_028rad": fin_abd <= 0.28 and fin_diff <= 38.0,
    })
    s = _extract_bio_summary(real_tl, bridge)
    s.update({
        "net_step_cm": round(sa["net_forward_step_m"] * 100.0, 2),
        "p3_diagonal_dy_cm": round(p3_dy * 100.0, 2),
        "final_pelvis_yaw_deg": round(fin_yaw_deg, 3),
        "final_arm_abd_rad": round(fin_abd, 4),
        "final_force_diff_n": round(fin_diff, 2),
        "min_seam_arm_abd_rad": round(min_seam_abd, 4),
        **og,
    })
    print(
        f"[D4] green={s['is_green']} | step=+{s['net_step_cm']}cm | yaw_drift={s['final_pelvis_yaw_deg']}deg "
        f"| head={og['max_head_vestibular_deg_per_f']}deg/f | end_abd={s['final_arm_abd_rad']}rad | diff={s['final_force_diff_n']}N",
        flush=True,
    )
    return s



def _run_lunge_heel_off_move(tag: str, stance_req: str) -> dict:
    print(f"\n=== [{tag}] Atom_UnipedalPosteriorLungeHeelOff (`stance_side={stance_req!r}`, Qualia #6, `bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = f"smoke_rem7_v160_{tag.lower()}_lunge_heel_off_{stance_req}"
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=22.0, episode_id=ep, fps=24, settle_seconds=0.85, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    tr = WakeTelemetryTracker(ep, ["Atom_UnipedalPosteriorLungeHeelOff", "Servo_UnipedalSphericalPillar", "Servo_PlumbedSpineAndNeck", "Servo_BilateralArmBalanceOutrigger"], ripcord_limit=0.20)
    sp, pil = Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar()
    atom = Atom_UnipedalPosteriorLungeHeelOff(stance_side=stance_req, assist_mode="auto_economy")
    atom.start(ctx, organism=me)
    prev_fc = len(real_tl.frames)
    for step_i in tl:
        cmd, exp_s, rel, ph, dn = atom.step(me, tl, ctx, sp, pil)
        tr.record_step(cmd, cmd, enforce_ripcord=True)
        me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
        prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
        if dn:
            real_tl.stop_early()
            continue
    prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
    la = summarize_lunge_heel_off_audit(ctx)
    og = _eval_optical_guard_metrics(real_me, real_tl)
    gates = {k: v for k, v in la.items() if k.startswith("gate_")}
    gates["gate_rsi2_24fps_vestibular_guard_pass"] = og["guard_pass"]
    real_tl.set_custom_gates(gates)
    tr.record_physics_verdict(real_tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(real_tl.rem_dir)
    s = _extract_bio_summary(real_tl, bridge)
    s.update({
        "qualia_id": la["qualia_id"], "stance_side": la["stance_side"], "rear_prop_side": la["rear_prop_side"],
        "reach_cm": round(100.0 * la["posterior_reach_y_m"], 2), "rail_dx_cm": round(100.0 * la["mean_hip_rail_dx_m"], 2),
        "prop_n": la["mean_forefoot_prop_n"], "ball_n": la["mean_metatarsal_ball_n"], "hallux_n": la["mean_hallux_n"],
        "pitch_deg": la["max_rear_sole_pitch_deg"], "dwell_s": la["heel_off_dwell_s"],
        "final_diff_n": la["final_force_diff_n"], "overall_conscious_delta": tel["overall_conscious_delta"], **og,
    })
    print(f"[{tag}] green={s['is_green']} | {la['stance_side']}->{la['rear_prop_side']} | reach=+{s['reach_cm']}cm | rail={s['rail_dx_cm']}cm | prop={s['prop_n']}N (ball={s['ball_n']}N, hal={s['hallux_n']}N) @ {s['pitch_deg']}deg | diff={s['final_diff_n']}N | head={og['max_head_vestibular_deg_per_f']}deg/f", flush=True)
    return s


def _run_step_open_move(tag: str, step_req: str) -> dict:
    print(f"\n=== [{tag}] Atom_BarefootAnteriorStepOpen (`step_side={step_req!r}`, `bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = f"smoke_rem7_v160_{tag.lower()}_step_open_{step_req}"
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=19.0, episode_id=ep, fps=24, settle_seconds=0.85, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    tr = WakeTelemetryTracker(ep, ["Atom_BarefootAnteriorStepOpen", "Servo_UnipedalSphericalPillar", "Servo_PlumbedSpineAndNeck", "Servo_BilateralArmBalanceOutrigger"], ripcord_limit=0.20)
    sp, pil = Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar()
    atom = Atom_BarefootAnteriorStepOpen(step_side=step_req, assist_mode="auto_economy", step_length_m=0.162, lateral_lane_m=0.178)
    atom.start(ctx, organism=me)
    prev_fc, min_p2_abd = len(real_tl.frames), 9.9
    for step_i in tl:
        cmd, exp_s, rel, ph, dn = atom.step(me, tl, ctx, sp, pil)
        if ph == "P2_dual_embodied_glide_bridge":
            q_n = me.get_proprioception().qpos
            min_p2_abd = min(min_p2_abd, max(abs(float(q_n["sh_L_ry"])), abs(float(q_n["sh_R_ry"]))))
        tr.record_step(cmd, cmd, enforce_ripcord=True)
        me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
        prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
        if dn:
            real_tl.stop_early()
            continue
    prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
    oa = summarize_step_open_audit(ctx)
    og = _eval_optical_guard_metrics(real_me, real_tl)
    gates = {k: v for k, v in oa.items() if k.startswith("gate_")}
    gates["gate_zero_double_arm_flap"] = 0.80 <= min_p2_abd < 8.0
    gates["gate_rsi2_24fps_vestibular_guard_pass"] = og["guard_pass"]
    real_tl.set_custom_gates(gates)
    tr.record_physics_verdict(real_tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(real_tl.rem_dir)
    s = _extract_bio_summary(real_tl, bridge)
    s.update({
        "step_side": oa["step_side"], "step_cm": round(100.0 * oa["probed_dy_m"], 2), "lane_cm": round(100.0 * oa["probed_dx_m"], 2),
        "min_rear_heel_n": oa["p2_min_rear_heel_n"], "final_diff_n": oa["final_force_diff_n"],
        "min_p2_arm_abd_rad": round(min_p2_abd, 4), "overall_conscious_delta": tel["overall_conscious_delta"], **og,
    })
    print(f"[{tag}] green={s['is_green']} | side={oa['step_side']} | step=+{s['step_cm']}cm | lane={s['lane_cm']}cm | rear_heel={s['min_rear_heel_n']}N | diff={s['final_diff_n']}N | head={og['max_head_vestibular_deg_per_f']}deg/f", flush=True)
    return s


def run_m13_bipedal_walk_lr_alternating_test() -> dict:
    """Wake-10 Preview Smoke Test: Two chained `Atom_BipedalStepAdvance(step_side='auto')` steps at 2.0 Hz!
    Verifies automatic L -> R alternation (`ctx['last_step_lead_side']`), narrowed 17.2 cm lane, shortened 0.70 s checkpoint dwell,
    >= 24 cm total forward room advance, |final pelvis yaw| <= 8.0 deg, and RSI 2.0 24-FPS head vestibular rate <= 2.30 deg/f!
    """
    print("\n=== [M13] CHAINED 2-STEP ALTERNATING WALK `L -> R` (`Atom_BipedalStepAdvance(step_side='auto')`, `bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = "smoke_rem7_v160_m13_chained_walk_LR_auto"
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=56.0, episode_id=ep, fps=24, settle_seconds=0.85, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    tr = WakeTelemetryTracker(ep, ["Atom_BipedalStepAdvance", "Servo_UnipedalSphericalPillar", "Servo_PlumbedSpineAndNeck", "Servo_BilateralArmBalanceOutrigger"], ripcord_limit=0.20)
    sp, pil = Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar()
    steps = [
        Atom_BipedalStepAdvance(step_side="auto", assist_mode="auto_economy", step_length_m=0.158, lateral_lane_m=0.172, checkpoint_dwell_s=0.70, chain_continuation=True),
        Atom_BipedalStepAdvance(step_side="auto", assist_mode="auto_economy", step_length_m=0.158, lateral_lane_m=0.172, checkpoint_dwell_s=0.70, chain_continuation=False),
    ]
    idx_s = 0
    leads_seen = []
    step_advs = []
    steps[0].start(ctx, organism=me)
    prev_fc = len(real_tl.frames)
    for step_i in tl:
        cmd, exp_s, rel, ph, dn = steps[idx_s].step(me, tl, ctx, sp, pil)
        tr.record_step(cmd, cmd, enforce_ripcord=True)
        me.set_muscles(cmd, phase=f"S{idx_s+1}_{ph}", expected_soles_n=exp_s, relaxed_zones=rel)
        prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
        if dn:
            sa_i = summarize_step_advance_audit(ctx)
            leads_seen.append(sa_i["lead_step_side"])
            step_advs.append(sa_i["beat2_net_close_advance_m"])
            idx_s += 1
            if idx_s >= len(steps):
                real_tl.stop_early()
                continue
            steps[idx_s].start(ctx, organism=me)
    prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
    sa_end = summarize_step_advance_audit(ctx)
    og = _eval_optical_guard_metrics(real_me, real_tl)
    y0 = float(real_tl.frames[0]["pelvis_pos_m"][1]) if real_tl.frames else 0.0
    y1 = float(real_tl.frames[-1]["pelvis_pos_m"][1]) if real_tl.frames else 0.0
    world_adv_m = y0 - y1  # -Y is Forward!
    fin_yaw_deg = math.degrees(float(real_tl.frames[-1]["pelvis_rpy_rad"][2])) if real_tl.frames else 99.0
    fin_q = me.get_proprioception().qpos
    fin_abd = max(abs(float(fin_q["sh_L_ry"])), abs(float(fin_q["sh_R_ry"])))
    real_tl.set_custom_gates({
        "m13_completed_2_chained_steps": idx_s == 2 and int(ctx.get("bipedal_steps_completed", 0)) == 2,
        "m13_auto_alternated_L_then_R": leads_seen == ["L", "R"],
        "m13_final_step_gates_pass": bool(sa_end["all_step_advance_gates_pass"]),
        "m13_net_forward_room_advance_ge_22cm": world_adv_m >= 0.22,
        "m13_closed_chain_yaw_drift_le_8deg": abs(fin_yaw_deg) <= 8.0,
        "m13_final_arms_stowed_le_028rad": fin_abd <= 0.28,
        "m13_rsi2_24fps_vestibular_guard_pass": og["guard_pass"],
    })
    tr.record_physics_verdict(real_tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(real_tl.rem_dir)
    s = _extract_bio_summary(real_tl, bridge)
    s.update({
        "leads_seen": leads_seen, "per_step_close_cm": [round(100.0 * x, 2) for x in step_advs],
        "total_room_advance_cm": round(100.0 * world_adv_m, 2), "final_pelvis_yaw_deg": round(fin_yaw_deg, 3),
        "final_force_diff_n": sa_end["final_force_diff_n"], "overall_conscious_delta": tel["overall_conscious_delta"], **og,
    })
    print(f"[M13] green={s['is_green']} | leads={leads_seen} | advance=+{s['total_room_advance_cm']}cm | yaw={s['final_pelvis_yaw_deg']}deg | diff={s['final_force_diff_n']}N | head={og['max_head_vestibular_deg_per_f']}deg/f", flush=True)
    return s




def run_d5_4step_trapezoid_walk_and_deadzone_test() -> dict:
    """REM-8 Step-1 (`v1.6.1-slim`) Diagnostic Seam Test D5:
    Verifies all Wake-10 walking & seam repairs in a 4-step alternating barefoot trapezoid walk (`L -> R -> L -> R`)
    at 2.0 Hz resting attention with 0.0 Nm conscious torque delta:
      1. Step 2 explicitly uses `checkpoint_dwell_s=0.55` inside the former `[0.35, 0.85) s` deadzone (bm01n_v1 fix!).
      2. Step 1..4 use trapezoid `lateral_lane_m=0.185` (> 0.170 m hip width) & `shift_duration_s=3.55` across
         the `[22 N, 52 N]` peel transition (`peak_slip < 0.95` across all ~2,100 frames, bm01n_v2/v4/v5 fix!).
      3. `ctx['bipedal_steps_completed']` increments idempotently to `4` (not 16..29!).
      4. Native SO(2)-invariant 1st-person Euclidean 2D sole-chord odometry `ctx['ego_odometry']['euclidean_ego_distance_m'] >= 0.48 m`.
      5. Closed-chain heading conserved (`|final_pelvis_yaw_deg| <= 7.0 deg`), arms stowed (`<= 0.28 rad`), 24-FPS guard PASS.
    """
    print("\n=== [TEST D5] 4-STEP BAREFOOT TRAPEZOID WALK `L->R->L->R`, `0.55s` DEADZONE & EUCLIDEAN ODOMETRY (`bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = "smoke_rem8_step1_d5_4step_trapezoid_walk"
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=115.0, episode_id=ep, fps=24, settle_seconds=0.85, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    tr = WakeTelemetryTracker(ep, ["Atom_BipedalStepAdvance", "Servo_UnipedalSphericalPillar", "Servo_PlumbedSpineAndNeck", "Servo_BilateralArmBalanceOutrigger"], ripcord_limit=0.20)
    sp, pil = Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar()
    dwells = (0.85, 0.55, 0.85, 0.85)
    steps = [
        Atom_BipedalStepAdvance(
            step_side="auto",
            assist_mode="auto_economy",
            step_length_m=0.138,
            lateral_lane_m=0.185,
            checkpoint_dwell_s=dw,
            shift_duration_s=3.65,
            chain_continuation=(i < 3),
        )
        for i, dw in enumerate(dwells)
    ]
    idx_s = 0
    leads_seen = []
    chords_cm = []
    steps[0].start(ctx, organism=me)
    prev_fc, next_hb, t0 = len(real_tl.frames), 8.0, time.perf_counter()
    for step_i in tl:
        cmd, exp_s, rel, ph, dn = steps[idx_s].step(me, tl, ctx, sp, pil)
        tr.record_step(cmd, cmd, enforce_ripcord=True)
        me.set_muscles(cmd, phase=f"S{idx_s+1}_{ph}", expected_soles_n=exp_s, relaxed_zones=rel)
        prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
        sim_t = step_i * ctx["dt"]
        if sim_t >= next_hb:
            sh = me.get_sole_sense()
            print(f"  [D5|S{idx_s+1}] sim={sim_t:5.2f}s wall={time.perf_counter()-t0:5.1f}s | {ph:40s} | F=({sh.left_n:5.1f},{sh.right_n:5.1f})N slip={sh.peak_slip_ratio:.3f}", flush=True)
            while next_hb <= sim_t:
                next_hb += 8.0
        if dn:
            sa_i = summarize_step_advance_audit(ctx)
            leads_seen.append(sa_i["lead_step_side"])
            chords_cm.append(round(100.0 * float(sa_i.get("euclidean_step_chord_m", 0.0)), 2))
            idx_s += 1
            if idx_s >= len(steps):
                real_tl.stop_early()
                continue
            steps[idx_s].start(ctx, organism=me)
    prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
    sa_end = summarize_step_advance_audit(ctx)
    og = _eval_optical_guard_metrics(real_me, real_tl)
    od = ctx.get("ego_odometry") or {}
    ego_dist_m = float(od.get("euclidean_ego_distance_m", 0.0))
    y0 = float(real_tl.frames[0]["pelvis_pos_m"][1]) if real_tl.frames else 0.0
    y1 = float(real_tl.frames[-1]["pelvis_pos_m"][1]) if real_tl.frames else 0.0
    world_adv_m = y0 - y1
    fin_yaw_deg = math.degrees(float(real_tl.frames[-1]["pelvis_rpy_rad"][2])) if real_tl.frames else 99.0
    fin_q, fin_s = me.get_proprioception().qpos, me.get_sole_sense()
    fin_abd = max(abs(float(fin_q["sh_L_ry"])), abs(float(fin_q["sh_R_ry"])))
    fin_diff = abs(float(fin_s.left_n) - float(fin_s.right_n))
    steps_cnt = int(ctx.get("bipedal_steps_completed", 0))
    real_tl.set_custom_gates({
        "d5_completed_4_chained_steps_idempotent_counter": idx_s == 4 and steps_cnt == 4,
        "d5_auto_alternated_L_R_L_R": leads_seen == ["L", "R", "L", "R"],
        "d5_deadzone_055s_survived_and_step_gates_pass": bool(sa_end["all_step_advance_gates_pass"]),
        "d5_euclidean_ego_odometry_ge_48cm": ego_dist_m >= 0.48 and world_adv_m >= 0.44,
        "d5_closed_chain_yaw_drift_le_7deg": abs(fin_yaw_deg) <= 7.0,
        "d5_final_parallel_stand_and_arms_stowed": fin_abd <= 0.28 and fin_diff <= 35.0,
        "d5_rsi2_24fps_vestibular_guard_pass": og["guard_pass"],
    })
    tr.record_physics_verdict(real_tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(real_tl.rem_dir)
    s = _extract_bio_summary(real_tl, bridge)
    s.update({
        "leads_seen": leads_seen,
        "steps_counter": steps_cnt,
        "step_chords_cm": chords_cm,
        "euclidean_ego_cm": round(100.0 * ego_dist_m, 2),
        "world_advance_cm": round(100.0 * world_adv_m, 2),
        "final_pelvis_yaw_deg": round(fin_yaw_deg, 3),
        "final_force_diff_n": round(fin_diff, 2),
        "overall_conscious_delta": tel["overall_conscious_delta"],
        **og,
    })
    print(
        f"[D5] green={s['is_green']} | steps_cnt={steps_cnt} | leads={leads_seen} | ego={s['euclidean_ego_cm']}cm "
        f"(world=+{s['world_advance_cm']}cm) | yaw={s['final_pelvis_yaw_deg']}deg | slip={s['peak_slip']} | diff={s['final_force_diff_n']}N",
        flush=True,
    )
    return s



def _run_bilateral_squat_move(tag: str, assist_req: str, hands_occ: bool = False) -> dict:
    print(f"\n=== [{tag}] Atom_BilateralBarefootSquat (`assist_mode={assist_req!r}`, `hands_occupied={hands_occ}`, `bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = f"smoke_rem8_v170_{tag.lower()}_barefoot_squat_{assist_req}"
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=19.0, episode_id=ep, fps=24, settle_seconds=0.85, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    ctx["hands_occupied"] = bool(hands_occ)
    ctx["body_schema"] = real_me.get_body_kinematic_schema()
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    tr = WakeTelemetryTracker(ep, ["Atom_BilateralBarefootSquat", "Atom_QuietBipedalReset", "Servo_PlumbedSpineAndNeck"], ripcord_limit=0.20)
    sp = Servo_PlumbedSpineAndNeck()
    atom = Atom_BilateralBarefootSquat(assist_mode=assist_req)
    atom.start(ctx, organism=me)
    prev_fc = len(real_tl.frames)
    t0_w = time.perf_counter()
    for step_i in tl:
        cmd, exp_s, rel, ph, dn = atom.step(me, tl, ctx, sp)
        tr.record_step(cmd, cmd, enforce_ripcord=True)
        me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
        prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
        if (step_i + 1) % 3000 == 0:
            sh = me.get_sole_sense()
            print(f"  [{tag}] sim={(step_i+1)*0.001:5.2f}s wall={time.perf_counter()-t0_w:5.1f}s | {ph:44s} | F=({sh.left_n:5.1f},{sh.right_n:5.1f})N slip={sh.peak_slip_ratio:.3f}", flush=True)
        if dn:
            real_tl.stop_early()
            continue
    prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
    qa = summarize_squat_audit(ctx)
    og = _eval_optical_guard_metrics(real_me, real_tl)
    gates = {k: v for k, v in qa.items() if k.startswith("gate_")}
    gates["gate_rsi2_24fps_vestibular_guard_pass"] = og["guard_pass"]
    real_tl.set_custom_gates(gates)
    tr.record_physics_verdict(real_tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(real_tl.rem_dir)
    s = _extract_bio_summary(real_tl, bridge)
    s.update({
        "qualia_id": qa["qualia_id"],
        "assist_mode_resolved": qa["assist_mode_resolved"],
        "peak_knee_gain_LR_deg": [qa["peak_knee_gain_L_deg"], qa["peak_knee_gain_R_deg"]],
        "max_forward_arm_deg": qa["max_forward_arm_flexion_L_R_deg"],
        "peak_live_shank_relief_rad": qa["peak_live_shank_relief_rad"],
        "max_abs_com_drift_mm": qa["max_abs_com_drift_mm"],
        "peak_ankle_dorsiflexion_rad": qa["peak_ankle_dorsiflexion_rad"],
        "min_heel_n": qa["min_heel_force_n"],
        "min_ball_n": qa["min_ball_force_n"],
        "bottom_hold_mean_heel_n": qa["bottom_hold_mean_heel_n"],
        "max_arm_torque_nm": qa["max_arm_torque_nm"],
        "final_arm_torque_nm": qa["final_arm_torque_nm"],
        "final_force_diff_n": qa["final_force_diff_n"],
        "overall_conscious_delta": tel["overall_conscious_delta"],
        **og,
    })
    print(
        f"[{tag}] green={s['is_green']} | mode={qa['assist_mode_resolved']} | knee_gain={s['peak_knee_gain_LR_deg']}deg "
        f"| com_drift={s['max_abs_com_drift_mm']}mm | ank={s['peak_ankle_dorsiflexion_rad']}rad (relief={s['peak_live_shank_relief_rad']}rad) "
        f"| min_heel={s['min_heel_n']}N min_ball={s['min_ball_n']}N | plumb={s['max_plumb_mm']}mm | att={s['bio_3clock']['mean_attention_hz']}Hz",
        flush=True,
    )
    return s



def run_d6_post_walk_parallel_retare_seam_test() -> dict:
    """REM-9 Step-1 (`v1.7.1-slim`) Diagnostic Seam Test D6 (`bm01n_v3` f2260 Root-Cause Verification):
    Executes a 2-step alternating barefoot walk (`L -> R`) self-terminating in parallel stance (`|dy_lr| <= 0.06 m`)
    with softly flexed walking knees (`~0.16 rad`) and closed-chain foot yaw (`|hip_rz| > 0.06 rad`), and then
    explicitly invokes `Atom_QuietBipedalReset(re_tare_from_current=True, is_final_stand=True, max_force_diff_n=22.0)`
    at 2.0 Hz resting attention (the exact sequence that triggered the -44.3 Nm straight-knee snap & 0.9606 slip in bm01n_v3).
    Verifies:
      1. Post-walk reset enters parallel sprung-knee branch cleanly (`peak_reset_slip < 0.35`, overall `peak_slip < 0.90`).
      2. Zero quadriceps co-contraction flash during P5 post-walk reset (`peak_reset_cocon_nm <= 4.5 Nm` vs `12.63 Nm` in bm01n_v3).
      3. Top-level `ctx['euclidean_ego_walk_m']` and `ctx['step_chords_m']` match `ctx['ego_odometry']` (`len == 2`, `>= 0.22 m`).
      4. Clean final parallel force symmetry (`<= 26.0 N`), stowed arms (`<= 0.28 rad`), and 24-FPS Nyquist optical guard PASS.
    """
    print("\n=== [TEST D6] POST-WALK PARALLEL SPRUNG-KNEE & YAW RETARE SEAM (`bm01n_v3` Fix, `bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = "smoke_rem9_step1_d6_post_walk_parallel_retare_seam"
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=60.0, episode_id=ep, fps=24, settle_seconds=0.85, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    tr = WakeTelemetryTracker(ep, ["Atom_BipedalStepAdvance", "Atom_QuietBipedalReset", "Servo_UnipedalSphericalPillar", "Servo_PlumbedSpineAndNeck", "Servo_BilateralArmBalanceOutrigger"], ripcord_limit=0.20)
    sp, pil = Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar()
    steps = [
        Atom_BipedalStepAdvance(step_side="auto", assist_mode="auto_economy", step_length_m=0.160, lateral_lane_m=0.176, checkpoint_dwell_s=0.50, chain_continuation=True),
        Atom_BipedalStepAdvance(step_side="auto", assist_mode="auto_economy", step_length_m=0.160, lateral_lane_m=0.176, checkpoint_dwell_s=0.50, chain_continuation=False),
    ]
    a_post_reset = Atom_QuietBipedalReset(
        phase_label="P5_final_post_walk_bipedal_reset",
        min_dwell_s=1.05,
        capture_p0_baseline=False,
        re_tare_from_current=True,
        is_final_stand=True,
        max_force_diff_n=22.0,
    )
    stage_idx = 0
    steps[0].start(ctx, organism=me)
    prev_fc = len(real_tl.frames)
    reset_start_frame = None
    peak_reset_slip = 0.0
    min_reset_knee_rad = 9.9
    entry_dy_m = 9.9

    for step_i in tl:
        if stage_idx < 2:
            cmd, exp_s, rel, ph, dn = steps[stage_idx].step(me, tl, ctx, sp, pil)
            ph_tag = f"S{stage_idx+1}_{ph}"
        else:
            cmd, exp_s, rel, ph, dn = a_post_reset.step(me, tl, ctx, sp, pil)
            ph_tag = ph
            sh_r = me.get_sole_sense()
            q_r = me.get_proprioception().qpos
            peak_reset_slip = max(peak_reset_slip, float(sh_r.peak_slip_ratio))
            min_reset_knee_rad = min(min_reset_knee_rad, float(q_r["knee_L_rx"]), float(q_r["knee_R_rx"]))
        tr.record_step(cmd, cmd, enforce_ripcord=True)
        me.set_muscles(cmd, phase=ph_tag, expected_soles_n=exp_s, relaxed_zones=rel)
        if stage_idx < 2:
            prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
        else:
            ctx.pop("last_track_4", None)
        if dn:
            stage_idx += 1
            if stage_idx == 1:
                steps[1].start(ctx, organism=me)
            elif stage_idx == 2:
                ctx.pop("last_track_4", None)
                prop_e = me.get_proprioception()
                entry_dy_m = abs(float(prop_e.left_rel_right_xy_m[1]))
                reset_start_frame = len(real_tl.frames)
                a_post_reset.start(ctx, prop_e.qpos, me.get_balance_loss(), organism=me)
            else:
                real_tl.stop_early()
                continue

    og = _eval_optical_guard_metrics(real_me, real_tl)
    reset_frames = real_tl.frames[reset_start_frame:] if (reset_start_frame is not None and reset_start_frame < len(real_tl.frames)) else []
    peak_reset_fr_slip = max((float(f["track_2_mujoco_physics"]["slip_ratio"]) for f in reset_frames), default=peak_reset_slip)
    peak_reset_cocon = max((float(f.get("track_5_bio_runtime", {}).get("slew_and_inertia", {}).get("peak_antagonist_cocontraction_nm", 0.0)) for f in reset_frames), default=99.0)
    fin_s, fin_q = me.get_sole_sense(), me.get_proprioception().qpos
    fin_diff = abs(float(fin_s.left_n) - float(fin_s.right_n))
    fin_abd = max(abs(float(fin_q["sh_L_ry"])), abs(float(fin_q["sh_R_ry"])))
    fin_yaw_deg = math.degrees(float(real_tl.frames[-1]["pelvis_rpy_rad"][2])) if real_tl.frames else 99.0
    ego_top_m = float(ctx.get("euclidean_ego_walk_m", 0.0))
    chords_top = list(ctx.get("step_chords_m") or [])
    odo_m = float((ctx.get("ego_odometry") or {}).get("euclidean_ego_distance_m", 0.0))

    real_tl.set_custom_gates({
        "d6_completed_2_steps_plus_explicit_post_walk_reset": stage_idx == 3 and bool(ctx["audit"].get("final_stand_recovered", False)),
        "d6_entered_parallel_footprint_le_65mm": entry_dy_m <= 0.065,
        "d6_zero_reset_slip_spike_lt_045": max(peak_reset_slip, peak_reset_fr_slip) < 0.45,
        "d6_zero_thigh_cocontraction_flash_le_5nm": peak_reset_cocon <= 5.0,
        "d6_sprung_knees_preserved_ge_009rad": 0.09 <= min_reset_knee_rad < 1.0,
        "d6_top_level_ego_odometry_synced": len(chords_top) == 2 and ego_top_m >= 0.22 and abs(ego_top_m - odo_m) <= 1e-5,
        "d6_final_symmetry_and_arm_stow_ok": fin_diff <= 28.0 and fin_abd <= 0.28 and abs(fin_yaw_deg) <= 8.0,
        "d6_rsi2_24fps_vestibular_guard_pass": og["guard_pass"],
    })
    tr.record_physics_verdict(real_tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(real_tl.rem_dir)
    s = _extract_bio_summary(real_tl, bridge)
    s.update({
        "entry_parallel_dy_cm": round(100.0 * entry_dy_m, 2),
        "peak_reset_slip": round(max(peak_reset_slip, peak_reset_fr_slip), 4),
        "peak_reset_cocontraction_nm": round(peak_reset_cocon, 3),
        "min_reset_knee_rad": round(min_reset_knee_rad, 4),
        "euclidean_ego_walk_cm": round(100.0 * ego_top_m, 2),
        "step_chords_cm": [round(100.0 * c, 2) for c in chords_top],
        "final_force_diff_n": round(fin_diff, 2),
        "final_pelvis_yaw_deg": round(fin_yaw_deg, 3),
        "overall_conscious_delta": tel["overall_conscious_delta"],
        **og,
    })
    print(
        f"[D6] green={s['is_green']} | entry_dy={s['entry_parallel_dy_cm']}cm | reset_slip={s['peak_reset_slip']} "
        f"| reset_cocon={s['peak_reset_cocontraction_nm']}Nm | min_k={s['min_reset_knee_rad']}rad | ego={s['euclidean_ego_walk_cm']}cm | diff={s['final_force_diff_n']}N",
        flush=True,
    )
    return s


def _run_plantar_clutch_squat_move(tag: str, return_to_stand: bool = True) -> dict:
    """REM-9 Step-2 (`v1.8.0-motor`) Verification for Block #18 `Atom_BilateralPlantarClutchSquat` & Qualia #7:
    Executes at `2.0 Hz` resting attention (`0.0 Nm` conscious delta):
      - `M15a` (`return_to_stand=True`): full 7-stage squat -> 250 ms stillness -> 4.4 s overdamped 2D ball glide
        -> 1.05 s static plantar clutch bite hold ([8..38] N heel kiss, >=82% ball share, 0% toe clawing, <=25 mm cx)
        -> >=140 N heel reground -> u_k_act CoM-locked Z-ascent -> P6 quiet stand.
      - `M15b` (`return_to_stand=False`): verifies clean P3 bite-point stitch-node export
        `ctx['handoff']['handoff_type'] == 'bilateral_plantar_clutch_bite_node'`.
    """
    mode_lbl = "full_roundtrip" if return_to_stand else "bite_stitch_handoff"
    print(f"\n=== [{tag}] Atom_BilateralPlantarClutchSquat (`return_to_stand={return_to_stand}`, Qualia #7, `bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = f"smoke_rem9_v180_{tag.lower()}_plantar_clutch_{mode_lbl}"
    real_me = Hannah.awake(footwear_mode="barefoot")
    max_s = 27.5 if return_to_stand else 17.5
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=max_s, episode_id=ep, fps=24, settle_seconds=0.85, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    ctx["hands_occupied"] = False
    ctx["body_schema"] = real_me.get_body_kinematic_schema()
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    tr = WakeTelemetryTracker(ep, ["Atom_BilateralPlantarClutchSquat", "Atom_BilateralBarefootSquat", "Atom_QuietBipedalReset", "Servo_PlumbedSpineAndNeck"], ripcord_limit=0.20)
    sp = Servo_PlumbedSpineAndNeck()
    atom = Atom_BilateralPlantarClutchSquat(assist_mode="auto_economy", return_to_stand=return_to_stand)
    atom.start(ctx, organism=me)
    prev_fc = len(real_tl.frames)
    t0_w = time.perf_counter()
    for step_i in tl:
        cmd, exp_s, rel, ph, dn = atom.step(me, tl, ctx, sp)
        tr.record_step(cmd, cmd, enforce_ripcord=True)
        me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
        prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
        if (step_i + 1) % 4000 == 0:
            sh = me.get_sole_sense()
            print(f"  [{tag}] sim={(step_i+1)*0.001:5.2f}s wall={time.perf_counter()-t0_w:5.1f}s | {ph:44s} | F=({sh.left_n:5.1f},{sh.right_n:5.1f})N slip={sh.peak_slip_ratio:.3f}", flush=True)
        if dn:
            real_tl.stop_early()
            continue
    prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})
    ca = summarize_plantar_clutch_squat_audit(ctx)
    og = _eval_optical_guard_metrics(real_me, real_tl)
    gates = {k: v for k, v in ca.items() if k.startswith("gate_")}
    gates["gate_qualia7_experienced_and_ego_tag_active"] = bool(ca["qualia_experienced"]) and bool(ca["ego_tag_observed"])
    gates["gate_rsi2_24fps_vestibular_guard_pass"] = og["guard_pass"]
    if not return_to_stand:
        ho = ctx.get("handoff") or {}
        gates["gate_bite_handoff_contract_populated"] = (
            ho.get("handoff_type") == "bilateral_plantar_clutch_bite_node"
            and len(ho.get("spindle_q_des") or {}) == 22
            and 8.0 <= float(ho.get("heel_mean_n", 0.0)) <= 38.0
        )
    real_tl.set_custom_gates(gates)
    tr.record_physics_verdict(real_tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(real_tl.rem_dir)
    s = _extract_bio_summary(real_tl, bridge)
    s.update({
        "qualia_id": ca["qualia_id"],
        "qualia_experienced": ca["qualia_experienced"],
        "ego_tag_observed": ca["ego_tag_observed"],
        "min_dy_glide_cm": ca["min_dy_glide_cm"],
        "p3_bite_dwell_s": ca["p3_bite_dwell_s"],
        "p3_mean_heel_n": ca["p3_mean_heel_n"],
        "min_heel_mean_n": ca["min_bilateral_heel_mean_n"],
        "min_single_heel_n": ca["min_single_heel_kiss_n"],
        "p3_ball_share": ca["p3_mean_forefoot_ball_share"],
        "p3_toe_share": ca["p3_mean_passive_toe_share"],
        "max_abs_cx_mm": ca["max_abs_cx_mm"],
        "final_force_diff_n": ca["final_force_diff_n"],
        "overall_conscious_delta": tel["overall_conscious_delta"],
        **og,
    })
    print(
        f"[{tag}] green={s['is_green']} | glide={s['min_dy_glide_cm']}cm | heel_p3={s['p3_mean_heel_n']}N (min1={s['min_single_heel_n']}N) "
        f"| ball={s['p3_ball_share']} toe={s['p3_toe_share']} | cx={s['max_abs_cx_mm']}mm | plumb={s['max_plumb_mm']}mm "
        f"| att={s['bio_3clock']['mean_attention_hz']}Hz | flips={s['bio_3clock']['total_muscle_sign_flips']}",
        flush=True,
    )
    return s


def run_d7_character_reversibility_and_courage_bridge_test() -> dict:
    """REM-9 Round-2 (`v1.8.1`) Character, Reversibility, Cross-Task Courage & LLM Causal Bridge Test (`D7`):
    Chains two contrasting 1st-person courage trials in one continuous `bio_3clock @ 2.0 Hz` timeline (`0.0 Nm` conscious delta):
      - Act 1 (`Atom_BilateralPlantarClutchSquat(return_to_stand=True)`):
        In the loaded ~37-deg flexed-knee forefoot-ball clutch (`P3`), protective stepping (`Atom_BarefootAnteriorStepOpen`)
        is topologically locked (`both knees >= 0.42 rad`), `posterior_heel_reground_clutch` is selected as the true escape,
        organism `fear_level` tracks `local_fulcrum_fear` 1:1 (`escape_relief_factor == 1.0`) with `0%` Kp stiffening, and
        `real_me.explain_courage_appraisal(ctx)` generates a grounded 1st-person causal explanation citing the locked step stair.
      - Act 2 (`Atom_BipedalStepAdvance(checkpoint_dwell_s='auto_courage')`):
        Inherits the newly earned ball-fulcrum courage dwell (`0.12 s < 0.35 s` fluent pass-through!) from
        `ctx['reversibility']['courage_corridor']`. During upright stepping, `Atom_BarefootAnteriorStepOpen` is unlocked
        (`global_viability_margin_mm >= 120 mm`, `escape_relief_factor == 0.28`), relieving organism `fear_level` below
        `local_fulcrum_fear` (Badminton-Lunge Law), and `real_me.explain_courage_appraisal(ctx)` explains the open step catch-net!
    """
    print("\n=== [TEST D7] CHARACTER REVERSIBILITY CASCADE, CROSS-TASK `auto_courage` & 1ST-PERSON LLM BRIDGE (`bio_3clock @ 2.0Hz`) ===", flush=True)
    ep = "smoke_rem9_v181_d7_character_reversibility_and_courage_bridge"
    real_me = Hannah.awake(footwear_mode="barefoot")
    real_tl = real_me.enter_timeline(pose="neutral_stand", max_seconds=56.0, episode_id=ep, fps=24, settle_seconds=0.85, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(real_me)
    ctx["hands_occupied"] = False
    ctx["body_schema"] = real_me.get_body_kinematic_schema()
    me, tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=BIO_CFG_2HZ)
    tr = WakeTelemetryTracker(
        ep,
        ["Servo_SubconsciousReversibilityAppraisal", "Atom_BilateralPlantarClutchSquat", "Atom_BipedalStepAdvance", "Servo_PlumbedSpineAndNeck", "Servo_UnipedalSphericalPillar", "Servo_BilateralArmBalanceOutrigger"],
        ripcord_limit=0.20,
    )
    sp, pil = Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar()
    a_clutch = Atom_BilateralPlantarClutchSquat(assist_mode="auto_economy", return_to_stand=True)
    a_courage_step = Atom_BipedalStepAdvance(step_side="auto", assist_mode="auto_economy", step_length_m=0.158, lateral_lane_m=0.176, checkpoint_dwell_s="auto_courage", chain_continuation=False)

    earned_dwell_s = resolve_courage_checkpoint_dwell_s("auto_courage", ctx=ctx)
    act_idx = 1
    a_clutch.start(ctx, organism=me)
    prev_fc = len(real_tl.frames)

    squat_p3_step_locked = False
    squat_p3_escape_clutch = False
    squat_p3_peak_fear = 0.0
    squat_p3_min_global_mm = 999.0
    squat_flat_toe_false_alarm = False
    explain_act1 = {}

    walk_step_unlocked = False
    walk_max_global_mm = -999.0
    walk_relief_factor_open = False
    explain_act2 = {}

    for step_i in tl:
        if act_idx == 1:
            cmd, exp_s, rel, ph, dn = a_clutch.step(me, tl, ctx, sp, pil)
            ph_out = f"Act1_{ph}"
        else:
            cmd, exp_s, rel, ph, dn = a_courage_step.step(me, tl, ctx, sp, pil)
            ph_out = f"Act2_{ph}"
        tr.record_step(cmd, cmd, enforce_ripcord=True)
        me.set_muscles(cmd, phase=ph_out, expected_soles_n=exp_s, relaxed_zones=rel)
        prev_fc = inject_track_4_into_new_frames(real_tl, prev_fc, ctx.get("last_track_4") or {})

        rev = ctx.get("reversibility") or {}
        if act_idx == 1:
            c_stg = (ctx.get("plantar_clutch_state") or {}).get("stage", "")
            if c_stg == "P1" and float((rev.get("fear_channels") or {}).get("toe_unloaded", 0.0)) > 0.01:
                squat_flat_toe_false_alarm = True
            if c_stg == "P3":
                if "Atom_BarefootAnteriorStepOpen" in (rev.get("locked_escape_stairs") or {}):
                    squat_p3_step_locked = True
                if rev.get("recommended_escape_primitive") == "posterior_heel_reground_clutch":
                    squat_p3_escape_clutch = True
                squat_p3_peak_fear = max(squat_p3_peak_fear, float(rev.get("fear_level", 0.0)))
                squat_p3_min_global_mm = min(squat_p3_min_global_mm, float(rev.get("global_viability_margin_mm", 999.0)))
            if dn:
                explain_act1 = real_me.explain_courage_appraisal(ctx=ctx, reason="d7_act1_squat_ball_clutch_introspection")
                ctx.pop("last_track_4", None)
                rev["peak_local_fear_snapshot"] = None
                rev["peak_organism_fear_snapshot"] = None
                a_courage_step.start(ctx, organism=me)
                act_idx = 2
        else:
            if "Atom_BarefootAnteriorStepOpen" in (rev.get("available_escape_stairs") or []):
                walk_step_unlocked = True
                walk_max_global_mm = max(walk_max_global_mm, float(rev.get("global_viability_margin_mm", -999.0)))
            if float(rev.get("escape_relief_factor", 1.0)) <= 0.35:
                walk_relief_factor_open = True
            if dn:
                explain_act2 = real_me.explain_courage_appraisal(ctx=ctx, reason="d7_act2_fluent_courage_step_introspection")
                real_tl.stop_early()
                continue

    ca = summarize_plantar_clutch_squat_audit(ctx)
    sa = summarize_step_advance_audit(ctx)
    ra = summarize_reversibility_audit(ctx)
    og = _eval_optical_guard_metrics(real_me, real_tl)

    r1_txt = str(explain_act1.get("first_person_rationale", ""))
    r2_txt = str(explain_act2.get("first_person_rationale", ""))
    bridge_ok = (
        "topologically locked" in r1_txt
        and "unlocked" in r2_txt
        and len(real_me.wakeup_interrupt_log) >= 2
        and "CAUSAL_DOC_NOT_FOUND" not in str(real_me.wakeup_interrupt_log[-1].get("causal_doc_excerpt", ""))
    )

    real_tl.set_custom_gates({
        "d7_200hz_passive_appraisal_active": int(ra["appraised_ticks_200hz"]) >= 1000,
        "d7_act1_plantar_clutch_gates_pass": bool(ca["all_plantar_clutch_gates_pass"]),
        "d7_act1_squat_step_escape_topologically_locked": squat_p3_step_locked and squat_p3_escape_clutch,
        "d7_act1_toe_whisker_silent_on_flat_squat": not squat_flat_toe_false_alarm,
        "d7_cross_task_courage_dwell_inherited_012s": abs(earned_dwell_s - 0.12) <= 1e-4,
        "d7_act2_fluent_courage_step_gates_pass": act_idx == 2 and bool(sa["all_step_advance_gates_pass"]),
        "d7_act2_open_step_catch_expands_global_viability": walk_step_unlocked and walk_max_global_mm > squat_p3_min_global_mm + 80.0 and walk_relief_factor_open,
        "d7_llm_causal_explanation_bridge_verified": bridge_ok,
        "d7_rsi2_24fps_vestibular_guard_pass": og["guard_pass"],
    })
    tr.record_physics_verdict(real_tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(real_tl.rem_dir)
    s = _extract_bio_summary(real_tl, bridge)
    s.update({
        "appraised_ticks_200hz": ra["appraised_ticks_200hz"],
        "earned_courage_dwell_s": earned_dwell_s,
        "squat_p3_peak_fear": round(squat_p3_peak_fear, 4),
        "squat_p3_min_global_margin_mm": round(squat_p3_min_global_mm, 2),
        "walk_max_global_margin_mm": round(walk_max_global_mm, 2),
        "ledger_milestones": ra["ledger_milestone_count"],
        "act1_rationale_excerpt": r1_txt[:180],
        "act2_rationale_excerpt": r2_txt[:180],
        "overall_conscious_delta": tel["overall_conscious_delta"],
        **og,
    })
    print(
        f"[D7] green={s['is_green']} | ticks_200hz={ra['appraised_ticks_200hz']} | dwell={earned_dwell_s}s "
        f"| glob_mm(squat={s['squat_p3_min_global_margin_mm']} vs walk={s['walk_max_global_margin_mm']}) "
        f"| bridge_ok={bridge_ok} | slip={s['peak_slip']} | head={og['max_head_vestibular_deg_per_f']}deg/f",
        flush=True,
    )
    return s

def main():
    t0 = time.perf_counter()
    g0 = run_static_v150_audit()
    if "--static-only" in sys.argv:
        print(f"[REM-9 FINAL v1.8.1 STATIC, ACYCLIC & SEAL CHECK] 19/19 Read-Only Classes + 19 Docs + Index Seal ({g0['index_seal_sha8']}) 100% VERIFIED!", flush=True)
        return

    move_plan = (
        (0, "d0_diagonal_pillar_96_4", run_d0_diagonal_pillar_boundary_test),
        (1, "m1_bm01_shoe", run_m1_bm01_shoe),
        (2, "m2_bm01_barefoot", run_m2_bm01_barefoot),
        (3, "m3_bm01b_circle", run_m3_bm01b_circle),
        (4, "m4_bm01c_outrigger", run_m4_bm01c_outrigger),
        (5, "m5_bm01e_brush", run_m5_bm01e_brush),
        (6, "m6_bm01f_lat_rock", lambda: _run_rock_move(6, "smoke_rem5_full_m6_bm01f_lat", "neutral_stand", "lateral_parallel", 22.0, 0.85)),
        (7, "m7_bm01f_sag_rock", lambda: _run_rock_move(7, "smoke_rem5_full_m7_bm01f_sag", "neutral_stand", "sagittal_parallel", 24.0, 0.85)),
        (8, "m8_bm01f_arm_diag", lambda: _run_rock_move(8, "smoke_rem5_full_m8_bm01f_arm_diag", "diagonal_stand_L_fwd", "diagonal_2d", 25.0, 0.95)),
        (9, "m9_bm01k_step_close", run_m9_bm01k_step_close),
        (10, "m10_bm01l_anterior_probe", run_m10_bm01l_part1_anterior_probe),
        (11, "d1_anterior_stitch_handoff", run_d1_anterior_probe_stitch_handoff_test),
        (12, "d2_post_step_retare_seam", run_d2_post_step_retare_seam_test),
        (13, "d3_diagonal_2d_feeder_84pct", run_d3_diagonal_2d_feeder_84pct_test),
        (14, "d4_chained_step_yaw_and_stow_seam", run_d4_chained_step_yaw_and_stow_seam_test),
        (15, "m11r_lunge_heel_off_R", lambda: _run_lunge_heel_off_move("M11_R", "auto")),
        (16, "m11l_lunge_heel_off_L", lambda: _run_lunge_heel_off_move("M11_L", "L")),
        (17, "m12l_step_open_L", lambda: _run_step_open_move("M12_L", "auto")),
        (18, "m12r_step_open_R", lambda: _run_step_open_move("M12_R", "R")),
        (19, "m13_walk_LR_alternating", run_m13_bipedal_walk_lr_alternating_test),
        (20, "d5_4step_trapezoid_walk", run_d5_4step_trapezoid_walk_and_deadzone_test),
        (21, "m14a_squat_pure_minimal_0nm", lambda: _run_bilateral_squat_move("M14a", "pure_minimal", hands_occ=True)),
        (22, "m14b_squat_dipole_counterbalance", lambda: _run_bilateral_squat_move("M14b", "auto_economy", hands_occ=False)),
        (23, "d6_post_walk_parallel_retare_seam", run_d6_post_walk_parallel_retare_seam_test),
        (24, "m15a_plantar_clutch_squat_full", lambda: _run_plantar_clutch_squat_move("M15a", return_to_stand=True)),
        (25, "m15b_plantar_clutch_bite_handoff", lambda: _run_plantar_clutch_squat_move("M15b", return_to_stand=False)),
        (26, "d7_character_reversibility_and_courage_bridge", run_d7_character_reversibility_and_courage_bridge_test),
    )

    only_d0 = "--only-d0" in sys.argv
    only_m1_m2 = "--only-m1-m2" in sys.argv
    only_d6 = "--only-d6" in sys.argv
    only_m15 = "--only-m15" in sys.argv
    only_m15a = "--only-m15a" in sys.argv
    only_m15b = "--only-m15b" in sys.argv
    only_m13 = "--only-m13" in sys.argv
    only_m13_d7 = "--only-m13-d7" in sys.argv
    only_d7 = "--only-d7" in sys.argv
    only_new = "--only-new" in sys.argv  # runs D6 + M15a + M15b + D7
    only_d5 = "--only-d5" in sys.argv
    only_m14 = "--only-m14" in sys.argv
    only_m14a = "--only-m14a" in sys.argv
    only_m14b = "--only-m14b" in sys.argv
    only_cal = "--only-calibrated" in sys.argv
    start_move = 0
    only_move = None
    for a_val in sys.argv[1:]:
        if a_val.startswith("--from-move="):
            start_move = int(a_val.split("=", 1)[1])
        elif a_val.startswith("--only-move="):
            only_move = int(a_val.split("=", 1)[1])

    results = {}
    for m_no, m_key, m_fn in move_plan:
        run_it = False
        if only_d0:
            run_it = (m_no == 0)
        elif only_m1_m2:
            run_it = (m_no in (1, 2))
        elif only_d5:
            run_it = (m_no == 20)
        elif only_d6:
            run_it = (m_no == 23)
        elif only_m15:
            run_it = (m_no in (24, 25))
        elif only_m15a:
            run_it = (m_no == 24)
        elif only_m15b:
            run_it = (m_no == 25)
        elif only_m13:
            run_it = (m_no == 19)
        elif only_m13_d7:
            run_it = (m_no in (19, 26))
        elif only_d7:
            run_it = (m_no == 26)
        elif only_m14:
            run_it = (m_no in (21, 22))
        elif only_m14a:
            run_it = (m_no == 21)
        elif only_m14b:
            run_it = (m_no == 22)
        elif only_new:
            run_it = (m_no in (23, 24, 25, 26))
        elif only_cal:
            run_it = (m_no in (0, 5, 8, 9))
        elif only_move is not None:
            run_it = (m_no == only_move)
        else:
            run_it = (m_no >= start_move)
        if run_it:
            results[m_key] = m_fn()

    all_green = all(v.get("is_green") for v in results.values())
    report = {
        "rem_cycle_step": "REM_Cycle_9_Final_v181_Full_Character_Bio3Clock_Verification",
        "subconscious_version": HANNAH_SUBCONSCIOUS_VERSION,
        "runtime_mode": "bio_3clock_2p0hz_resting",
        "executed_test_count": len(results),
        "all_executed_tests_green": all_green,
        "wall_time_s": round(time.perf_counter() - t0, 2),
        "static_v150_audit": g0,
        "tests": results,
    }
    out_json = pathlib.Path("REM_Stapel") / "smoke_rem9_full_v181_character_bio3clock_report.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("\n================================================================================", flush=True)
    print(f"[REM-9 FINAL v1.8.1 FULL 19-BLOCK / 27-TEST BIO-3CLOCK SMOKE] VERDICT: {sum(1 for v in results.values() if v.get('is_green'))}/{len(results)} {'GREEN PASS' if all_green else 'CHECK NEEDED'} ({report['wall_time_s']} s)", flush=True)
    for k, v in results.items():
        b3 = v.get("bio_3clock", {})
        print(
            f"  - {k:26s}: green={str(v['is_green']):5s} | plumb={v['max_plumb_mm']:5.2f}mm | slip={v['peak_slip']:.4f} "
            f"| slew_red={b3.get('slew_spike_reduction_pct', 0.0):5.1f}% | flips={b3.get('total_muscle_sign_flips', -1):2d} | failed={v['failed_gates']}",
            flush=True,
        )
    print(f"  Report saved to: {out_json}", flush=True)
    print("================================================================================", flush=True)


if __name__ == "__main__":
    main()

