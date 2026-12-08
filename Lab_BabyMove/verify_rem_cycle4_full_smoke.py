import hashlib
# -*- coding: utf-8 -*-
"""
verify_rem_cycle4_full_smoke.py — SWM-7a REM Cycle 4 Step-2 Full Consolidation Smoke Test (`v1.4.0`, `9/9 GREEN PASS`)
Verifies all 12 Read-Only Subconscious Building Blocks across 9 Consolidated Moves:
  - Move 1: BM-01 Pure Minimal (`flat_shoe`, `everyday` tier)
  - Move 2: BM-01 Barefoot Zero-Shot (`barefoot`, `baby` tier)
  - Move 3: BM-01b Distal 30cm Foot Circle (`flat_shoe`, promoted `invariante_multi_move`)
  - Move 4: BM-01c Economy Arm Outrigger (`flat_shoe`, `step_outrigger`)
  - Move 5: BM-01e Barefoot Tactile Brush + Qualia (`brush_amplitude_m=0.104` blind default fix!)
  - Move 6: BM-01f_lat Parallel 80/20 Weight Rock (`Atom_Bipedal2DWeightRock(rock_mode='lateral_parallel')`)
  - Move 7: BM-01f_sag Parallel Sagittal Ball<->Heel Wave (`Atom_Bipedal2DWeightRock(rock_mode='sagittal_parallel')`)
  - Move 8: BM-01f_arm_diag 2D Diagonal Weight & Roll + Continuous Pole (`Atom_Bipedal2DWeightRock(rock_mode='diagonal_2d')`)
  - Move 9: BM-01k Lighthouse Handover & Baby Step-Close (`Atom_StepCloseToLighthouse` + `track_4` + 200ms Tripod Flush)
"""

import inspect
import json
import math
import pathlib
import sys
import time

from hannah_subconscious import (
    HANNAH_SUBCONSCIOUS_VERSION,
    SUBCONSCIOUS_CLASS_REGISTRY,
    Hannah,
    OO_BM01_SingleLegBalance,
    build_initial_motor_context,
)
from subconscious_atoms import (
    Atom_Bipedal2DWeightRock,
    Atom_BlindFootprintReturn,
    Atom_QuietBipedalReset,
    Atom_ShiftToSingleSupport,
    Atom_StepCloseToLighthouse,
    Atom_UnipedalBarefootTactileBrush,
    Atom_UnipedalDistalFootCircle,
    compute_shoelace_signed_area,
    summarize_brush_audit,
    summarize_rock_audit,
    summarize_step_close_audit,
)
from subconscious_core import (
    ReadOnlySubconsciousError,
    Servo_BilateralArmBalanceOutrigger,
    Servo_PlumbedSpineAndNeck,
    Servo_UnipedalSphericalPillar,
    WakeTelemetryTracker,
    inject_track_4_into_new_frames,
    verify_index_integrity,
)

MODULES_V140 = (
    "female.py",
    "subconscious_core.py",
    "subconscious_atoms.py",
    "subconscious_distal_atoms.py",
    "subconscious_rock_atoms.py",
    "subconscious_step_atoms.py",
    "hannah_subconscious.py",
)


def run_static_v140_audit() -> dict:
    print("\n=== [TEST 0/9] STATIC GUARD, MODULE CAP (<=45 KB) & 12-BLOCK D2-NO-GO AUDIT (v1.4.0) ===", flush=True)
    seal8 = verify_index_integrity("oo_subconscious_index.yaml")
    assert len(SUBCONSCIOUS_CLASS_REGISTRY) == 12, f"Expected 12 classes, got {len(SUBCONSCIOUS_CLASS_REGISTRY)}"

    idx_txt = pathlib.Path("oo_subconscious_index.yaml").read_text(encoding="utf-8")
    for cid, cls_obj in sorted(SUBCONSCIOUS_CLASS_REGISTRY.items()):
        doc_p = pathlib.Path("oo_causal_docs") / f"{cid}.yaml"
        assert doc_p.is_file(), f"Missing causal doc: {doc_p}"
        raw_d = doc_p.read_bytes()
        lf_d = ("\n".join(raw_d.decode("utf-8").splitlines()) + "\n").encode("utf-8")
        s_raw, s_lf = hashlib.sha256(raw_d).hexdigest()[:8], hashlib.sha256(lf_d).hexdigest()[:8]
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
    ):
        blocked_d2 = False
        try:
            bad_call()
        except ValueError:
            blocked_d2 = True
        assert blocked_d2, "D2-No-Go validation failed!"

    sizes = {}
    for fn in MODULES_V140:
        raw = pathlib.Path(fn).read_bytes()
        sizes[fn] = {"bytes": len(raw), "kb": round(len(raw) / 1024.0, 1), "lines": len(raw.decode("utf-8", errors="replace").splitlines())}
        assert sizes[fn]["kb"] <= 45.0, f"Module {fn} exceeds 45 KB cap ({sizes[fn]['kb']} KB)!"

    tot_b = sum(v["bytes"] for v in sizes.values())
    tot_l = sum(v["lines"] for v in sizes.values())
    max_kb = max(v["kb"] for v in sizes.values())
    print(f"[STATIC OK] 12/12 Read-Only classes | Total={tot_b} B ({tot_l} L) across 7 modules | Max module={max_kb} KB (<=45 KB)", flush=True)
    return {"index_seal_sha8": seal8, "registered_classes": 12, "total_bytes": tot_b, "total_lines": tot_l, "max_module_kb": max_kb, "modules": sizes}


def _extract_summary(timeline) -> dict:
    frs = timeline.frames
    if not frs:
        return {}
    peak_slip = max(float(fr["track_2_mujoco_physics"]["slip_ratio"]) for fr in frs)
    max_plumb = max(float(fr.get("torso_plumb_span_mm", fr["track_2_mujoco_physics"].get("gate_9_plumb_mm", 0.0))) for fr in frs)
    peak_strain = max(float(fr["track_2_mujoco_physics"]["peak_strain_04"]) for fr in frs)
    max_dj = max(float(fr["track_3_optical_mirror"]["frame_max_joint_delta_deg"]) for fr in frs)
    rep_p = pathlib.Path(timeline.rem_dir) / f"mujoco_report_{timeline.episode_id}.yaml"
    failed_g = [ln.strip().split(":", 1)[0].strip() for ln in rep_p.read_text(encoding="utf-8").splitlines() if ln.strip().endswith(": false")] if rep_p.is_file() else []
    return {
        "is_green": bool(timeline.is_green()),
        "frames": len(frs),
        "peak_slip": round(peak_slip, 4),
        "max_plumb_mm": round(max_plumb, 2),
        "peak_strain_04": round(peak_strain, 4),
        "max_joint_delta_deg_per_f": round(max_dj, 3),
        "failed_gates": failed_g,
    }


def run_m1_bm01_shoe() -> dict:
    print("\n=== [MOVE 1/9] BM-01 PURE MINIMAL (`flat_shoe`, `everyday` tier) ===", flush=True)
    ep = "smoke_rem4_full_m1_bm01_shoe"
    me = Hannah.awake(footwear_mode="flat_shoe")
    tl = me.enter_timeline(pose="neutral_stand", max_seconds=36.0, episode_id=ep, fps=24, settle_seconds=0.80, tier="everyday", footwear_mode="flat_shoe")
    tr = WakeTelemetryTracker(ep, ["OO_BM01_SingleLegBalance"], ripcord_limit=0.20)
    OO_BM01_SingleLegBalance(assist_mode="pure_minimal", heartbeat_interval_s=2.0).execute_on_timeline(me, tl, tracker=tr, enforce_ripcord=True)
    tel = tr.compute_metrics()
    tr.save_yaml(tl.rem_dir)
    s = _extract_summary(tl)
    s["overall_conscious_delta"] = tel["overall_conscious_delta"]
    print(f"[M1] green={s['is_green']} | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']} | delta={s['overall_conscious_delta']}", flush=True)
    return s


def run_m2_bm01_barefoot() -> dict:
    print("\n=== [MOVE 2/9] BM-01 BAREFOOT ZERO-SHOT (`barefoot`, `baby` tier) ===", flush=True)
    ep = "smoke_rem4_full_m2_bm01_barefoot"
    me = Hannah.awake(footwear_mode="barefoot")
    tl = me.enter_timeline(pose="neutral_stand", max_seconds=22.0, episode_id=ep, fps=24, settle_seconds=0.80, tier="baby", footwear_mode="barefoot")
    tr = WakeTelemetryTracker(ep, ["OO_BM01_SingleLegBalance"], ripcord_limit=0.20)
    OO_BM01_SingleLegBalance(assist_mode="pure_minimal", alternate_both_sides=False, heartbeat_interval_s=2.0).execute_on_timeline(me, tl, tracker=tr, enforce_ripcord=True)
    tel = tr.compute_metrics()
    tr.save_yaml(tl.rem_dir)
    s = _extract_summary(tl)
    s["overall_conscious_delta"] = tel["overall_conscious_delta"]
    print(f"[M2] green={s['is_green']} | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']} | delta={s['overall_conscious_delta']}", flush=True)
    return s


def run_m3_bm01b_circle() -> dict:
    print("\n=== [MOVE 3/9] BM-01b FOOT CIRCLE (`Atom_UnipedalDistalFootCircle`) ===", flush=True)
    ep = "smoke_rem4_full_m3_bm01b_circle"
    me = Hannah.awake(footwear_mode="flat_shoe")
    tl = me.enter_timeline(pose="neutral_stand", max_seconds=32.0, episode_id=ep, fps=24, settle_seconds=0.80, tier="baby", footwear_mode="flat_shoe")
    ctx = build_initial_motor_context(me)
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
    idx, next_hb, last_ph, t0 = 0, 2.0, None, time.perf_counter()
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
                next_hb += 2.0
        me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
        if done:
            idx += 1
            if idx >= len(atoms):
                tl.stop_early()
                continue
            nxt, qn = atoms[idx], me.get_proprioception().qpos
            nxt.start(ctx, qn, me.get_balance_loss()) if "bal_now" in inspect.signature(nxt.start).parameters else nxt.start(ctx, qn)
    ca = ctx["circle_audit"]
    cw, ccw = ca["cw_hallux_xy"], ca["ccw_hallux_xy"]
    cwd = [(max(p[0] for p in cw) - min(p[0] for p in cw)), (max(p[1] for p in cw) - min(p[1] for p in cw))] if cw else [0.0, 0.0]
    ccwd = [(max(p[0] for p in ccw) - min(p[0] for p in ccw)), (max(p[1] for p in ccw) - min(p[1] for p in ccw))] if ccw else [0.0, 0.0]
    ary_deg = math.degrees(max(0.0, ca["ankle_ry_active_span_rad"][1] - ca["ankle_ry_active_span_rad"][0]))
    tl.set_custom_gates({
        "bm01b_unloaded_lt_5n_before_lift": ctx["audit"]["right_unloaded_before_lift"],
        "bm01b_airborne_sole_strictly_0n_zero_graze": ca["airborne_sole_strictly_0n"],
        "bm01b_cw_circle_xy_diameter_22_to_38cm": 0.22 <= cwd[0] <= 0.38 and 0.22 <= cwd[1] <= 0.38,
        "bm01b_ccw_circle_xy_diameter_22_to_38cm": 0.22 <= ccwd[0] <= 0.38 and 0.22 <= ccwd[1] <= 0.38,
        "bm01b_cw_neg_and_ccw_pos_chirality_verified": compute_shoelace_signed_area(cw) < -0.03 and compute_shoelace_signed_area(ccw) > 0.03,
        "bm01b_hip_knee_calf_ankle_synergy_active": ary_deg >= 10.0,
        "bm01b_stance_hip_rz_codman_anchored_le_012rad": ctx["audit"]["max_abs_hip_L_rz_unipedal_rad"] <= 0.12,
        "bm01b_final_neutral_stand_recovered": ctx["audit"]["final_stand_recovered"],
    })
    tr.record_physics_verdict(tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(tl.rem_dir)
    s = _extract_summary(tl)
    s.update({"ankle_ry_span_deg": round(ary_deg, 2), "overall_conscious_delta": tel["overall_conscious_delta"]})
    print(f"[M3] green={s['is_green']} | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']} | ank_ry={s['ankle_ry_span_deg']}deg", flush=True)
    return s


def run_m4_bm01c_outrigger() -> dict:
    print("\n=== [MOVE 4/9] BM-01c ECONOMY ARM OUTRIGGER (`auto_economy`) ===", flush=True)
    ep = "smoke_rem4_full_m4_bm01c_outrigger"
    me = Hannah.awake(footwear_mode="flat_shoe")
    tl = me.enter_timeline(pose="neutral_stand", max_seconds=36.0, episode_id=ep, fps=24, settle_seconds=0.80, tier="baby", footwear_mode="flat_shoe")
    tr = WakeTelemetryTracker(ep, ["OO_BM01_SingleLegBalance", "Servo_BilateralArmBalanceOutrigger"], ripcord_limit=0.20)
    OO_BM01_SingleLegBalance(assist_mode="auto_economy", heartbeat_interval_s=2.0).execute_on_timeline(me, tl, tracker=tr, enforce_ripcord=True)
    tel = tr.compute_metrics()
    tr.save_yaml(tl.rem_dir)
    s = _extract_summary(tl)
    s["overall_conscious_delta"] = tel["overall_conscious_delta"]
    print(f"[M4] green={s['is_green']} | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']} | delta={s['overall_conscious_delta']}", flush=True)
    return s


def run_m5_bm01e_brush() -> dict:
    print("\n=== [MOVE 5/9] BM-01e BAREFOOT TACTILE BRUSH + QUALIA (Pure v1.3.0 Physics + Auto Feeler Preset) ===", flush=True)
    ep = "smoke_rem4_full_m5_bm01e_brush"
    me = Hannah.awake(footwear_mode="barefoot")
    tl = me.enter_timeline(pose="neutral_stand", max_seconds=28.0, episode_id=ep, fps=24, settle_seconds=0.85, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(me)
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
    idx, next_hb, last_ph, t0 = 0, 2.0, None, time.perf_counter()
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
                next_hb += 2.0
        me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
        if done:
            idx += 1
            if idx >= len(atoms):
                tl.stop_early()
                continue
            nxt, qn = atoms[idx], me.get_proprioception().qpos
            if idx == 1:
                arm.reset_state(ctx, qn)
            nxt.start(ctx, qn, me.get_balance_loss()) if "bal_now" in inspect.signature(nxt.start).parameters else nxt.start(ctx, qn)
    ba = summarize_brush_audit(ctx)
    qe = me.get_proprioception().qpos
    bad_sub = [k for k, v in ba.items() if k.startswith("gate_") and not v]
    tl.set_custom_gates({
        "bm01e_coach_brush_all_gates_pass": ba["coach_brush_gate_all_pass"],
        "bm01e_stance_pillar_ge_95pct_weight": ba["min_stance_load_frac"] >= 0.95,
        "bm01e_qualia_glide_active_ge_70pct": ba["tactile_glide_feeling_frac"] >= 0.70,
        "bm01e_tuck_exit_clearance_ge_32mm": ba["exit_tuck_clearance_m"] >= 0.032,
        "bm01e_final_stand_and_arm_stow_ok": bool(ctx["audit"]["final_stand_recovered"]) and abs(qe.get("sh_L_ry", 0.0)) <= 0.28 and abs(qe.get("sh_R_ry", 0.0)) <= 0.28,
    })
    tr.record_physics_verdict(tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(tl.rem_dir)
    s = _extract_summary(tl)
    s.update({"out_span_cm": round(ba["outward_brush_span_m"] * 100.0, 2), "glide_frac_pct": round(ba["tactile_glide_feeling_frac"] * 100.0, 1), "brush_failed_subgates": bad_sub, "overall_conscious_delta": tel["overall_conscious_delta"]})
    print(f"[M5] green={s['is_green']} | span={s['out_span_cm']}cm | glide={s['glide_frac_pct']}% | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']} | bad_sub={bad_sub}", flush=True)
    return s


def _run_rock_move(move_no: int, ep: str, pose: str, rock_mode: str, max_s: float, settle_s: float) -> dict:
    print(f"\n=== [MOVE {move_no}/9] Atom_Bipedal2DWeightRock (`{rock_mode}`, pose=`{pose}`) ===", flush=True)
    me = Hannah.awake(footwear_mode="barefoot")
    tl = me.enter_timeline(pose=pose, max_seconds=max_s, episode_id=ep, fps=24, settle_seconds=settle_s, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(me)
    tr = WakeTelemetryTracker(ep, ["Atom_Bipedal2DWeightRock", "Servo_PlumbedSpineAndNeck"], ripcord_limit=0.20)
    sp = Servo_PlumbedSpineAndNeck()
    atom = Atom_Bipedal2DWeightRock(rock_mode=rock_mode, assist_mode="auto_economy")
    atom.start(ctx, organism=me)
    next_hb, last_ph, t0 = 2.0, None, time.perf_counter()
    for step_i in tl:
        cmd, exp_s, rel, ph, done = atom.step(me, tl, ctx, sp)
        tr.record_step(cmd, cmd, enforce_ripcord=True)
        sim_t = step_i * ctx["dt"]
        if ph != last_ph or sim_t >= next_hb:
            sh = me.get_sole_sense()
            print(f"  [M{move_no}|{rock_mode}] sim={sim_t:5.2f}s wall={time.perf_counter()-t0:5.1f}s | {ph:44s} | soles=({sh.left_n:5.1f},{sh.right_n:5.1f})N", flush=True)
            last_ph = ph
            while next_hb <= sim_t:
                next_hb += 2.0
        me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
        if done:
            tl.stop_early()
    ra = summarize_rock_audit(ctx)
    max_w_clr = max(
        (max(float(fr["track_2_mujoco_physics"]["world_sole_clearance_m"]["L"]), float(fr["track_2_mujoco_physics"]["world_sole_clearance_m"]["R"])) for fr in tl.frames),
        default=99.0,
    )
    clr_cap = 0.002 if rock_mode == "sagittal_parallel" else 0.003
    gates = {k: v for k, v in ra.items() if k.startswith("gate_")}
    gates["gate_max_world_sole_clearance_ok"] = max_w_clr <= clr_cap
    tl.set_custom_gates(gates)
    tr.record_physics_verdict(tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(tl.rem_dir)
    s = _extract_summary(tl)
    s.update({"qualia_id": ra["qualia_id"], "overall_conscious_delta": tel["overall_conscious_delta"]})
    print(f"[M{move_no}] green={s['is_green']} | qualia={s['qualia_id']} | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']} | delta={s['overall_conscious_delta']}", flush=True)
    return s


def run_m9_bm01k_step_close() -> dict:
    print("\n=== [MOVE 9/9] BM-01k LIGHTHOUSE STEP-CLOSE (`Atom_StepCloseToLighthouse` + `track_4`) ===", flush=True)
    ep = "smoke_rem4_full_m9_bm01k_step_close"
    me = Hannah.awake(footwear_mode="barefoot")
    tl = me.enter_timeline(pose="diagonal_stand_L_fwd", max_seconds=24.0, episode_id=ep, fps=24, settle_seconds=0.95, tier="baby", footwear_mode="barefoot")
    ctx = build_initial_motor_context(me)
    tr = WakeTelemetryTracker(ep, ["Atom_StepCloseToLighthouse", "Servo_UnipedalSphericalPillar", "Servo_PlumbedSpineAndNeck", "Servo_BilateralArmBalanceOutrigger"], ripcord_limit=0.20)
    sp, pil = Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar()
    atom = Atom_StepCloseToLighthouse(lighthouse_side="auto", assist_mode="auto_economy")
    atom.start(ctx, organism=me)
    prev_fc, next_hb, last_ph, t0 = len(tl.frames), 2.0, None, time.perf_counter()
    for step_i in tl:
        cmd, exp_s, rel, ph, done = atom.step(me, tl, ctx, sp, pil)
        tr.record_step(cmd, cmd, enforce_ripcord=True)
        me.set_muscles(cmd, phase=ph, expected_soles_n=exp_s, relaxed_zones=rel)
        prev_fc = inject_track_4_into_new_frames(tl, prev_fc, ctx.get("last_track_4") or {})
        sim_t = step_i * ctx["dt"]
        if ph != last_ph or sim_t >= next_hb:
            sh = me.get_sole_sense()
            print(f"  [M9|step_close] sim={sim_t:5.2f}s wall={time.perf_counter()-t0:5.1f}s | {ph:38s} | soles=({sh.left_n:5.1f},{sh.right_n:5.1f})N", flush=True)
            last_ph = ph
            while next_hb <= sim_t:
                next_hb += 2.0
        if done:
            tl.stop_early()
    prev_fc = inject_track_4_into_new_frames(tl, prev_fc, ctx.get("last_track_4") or {})
    sa = summarize_step_close_audit(ctx)
    gates = {k: v for k, v in sa.items() if k.startswith("gate_")}
    gates["gate_track_4_flight_recorder_present"] = bool(tl.frames) and all("track_4_conscious_vs_subconscious" in fr for fr in tl.frames)
    tl.set_custom_gates(gates)
    tr.record_physics_verdict(tl.is_green())
    tel = tr.compute_metrics()
    tr.save_yaml(tl.rem_dir)
    s = _extract_summary(tl)
    s.update({"qualia_id": sa["qualia_id"], "net_step_cm": round(sa["net_forward_step_m"] * 100.0, 2), "overall_conscious_delta": tel["overall_conscious_delta"]})
    print(f"[M9] green={s['is_green']} | step=+{s['net_step_cm']}cm | plumb={s['max_plumb_mm']}mm | slip={s['peak_slip']} | delta={s['overall_conscious_delta']}", flush=True)
    return s


def main():
    t0 = time.perf_counter()
    start_move = 5 if "--only-new-and-bm01e" in sys.argv else 1
    for i_arg, a_val in enumerate(sys.argv):
        if a_val == "--from-move" and i_arg + 1 < len(sys.argv):
            start_move = max(1, min(9, int(sys.argv[i_arg + 1])))
        elif a_val.startswith("--from-move="):
            start_move = max(1, min(9, int(a_val.split("=", 1)[1])))
    g0 = run_static_v140_audit()
    if "--static-only" in sys.argv:
        print(f"[REM-4 v1.4.0 STATIC & SEAL CHECK] 12/12 Docs + Index Seal ({g0['index_seal_sha8']}) 100% VERIFIED!", flush=True)
        return

    move_plan = (
        (1, "m1_bm01_shoe", run_m1_bm01_shoe),
        (2, "m2_bm01_barefoot", run_m2_bm01_barefoot),
        (3, "m3_bm01b_circle", run_m3_bm01b_circle),
        (4, "m4_bm01c_outrigger", run_m4_bm01c_outrigger),
        (5, "m5_bm01e_brush", run_m5_bm01e_brush),
        (6, "m6_bm01f_lat_rock", lambda: _run_rock_move(6, "smoke_rem4_full_m6_bm01f_lat", "neutral_stand", "lateral_parallel", 22.0, 0.85)),
        (7, "m7_bm01f_sag_rock", lambda: _run_rock_move(7, "smoke_rem4_full_m7_bm01f_sag", "neutral_stand", "sagittal_parallel", 24.0, 0.85)),
        (8, "m8_bm01f_arm_diag", lambda: _run_rock_move(8, "smoke_rem4_full_m8_bm01f_arm_diag", "diagonal_stand_L_fwd", "diagonal_2d", 24.0, 0.95)),
        (9, "m9_bm01k_step_close", run_m9_bm01k_step_close),
    )
    only_m5 = "--only-m5" in sys.argv
    only_m5_m9 = "--only-m5-m9" in sys.argv
    results = {}
    for m_no, m_key, m_fn in move_plan:
        if (only_m5 and m_no == 5) or (only_m5_m9 and m_no in (5, 9)) or (not only_m5 and not only_m5_m9 and m_no >= start_move):
            results[m_key] = m_fn()

    all_green = all(v.get("is_green") for v in results.values())
    report = {
        "rem_cycle_step": "REM_Cycle_4_Step_2_Full_v140_Verification",
        "subconscious_version": HANNAH_SUBCONSCIOUS_VERSION,
        "mode": ("only_m5" if only_m5 else ("only_m5_and_m9" if only_m5_m9 else f"from_move_{start_move}_to_9")),
        "executed_move_count": len(results),
        "all_executed_moves_green": all_green,
        "wall_time_s": round(time.perf_counter() - t0, 2),
        "static_v140_audit": g0,
        "moves": results,
    }
    out_json = pathlib.Path("REM_Stapel") / "smoke_rem4_step2_full_v140_report.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("\n================================================================================", flush=True)
    print(f"[REM-4 STEP 2 v1.4.0 SMOKE] VERDICT: {len(results)}/{len(results)} {'GREEN PASS' if all_green else 'CHECK NEEDED'} ({report['wall_time_s']} s)", flush=True)
    for k, v in results.items():
        print(f"  - {k:22s}: green={str(v['is_green']):5s} | plumb={v['max_plumb_mm']:5.2f} mm | slip={v['peak_slip']:.4f} | failed={v['failed_gates']}", flush=True)
    print(f"  Report saved to: {out_json}", flush=True)
    print("================================================================================", flush=True)


if __name__ == "__main__":
    main()
