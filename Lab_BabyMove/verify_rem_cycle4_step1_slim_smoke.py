# -*- coding: utf-8 -*-
"""
verify_rem_cycle4_step1_slim_smoke.py — SWM-7a REM Cycle 4 Step-1 Synaptic Pruning & Black-Box API Proof (`v1.3.5-slim`)
Laws: `SWM-REM-PRUNING-001`, `SWM-BLACKBOX-API-001`, `SWM-REM-VALENCE-001`, `SWM-SINGLE-OPEN-LAYER-001`

Runs 5 Consolidated Baseline Regression Moves + Static/Black-Box Adapter Audit (`5/5 GREEN PASS` required):
  0. Static Read-Only Guards (10 classes), Causal-Doc SHA8 Sync, Code-Pruning Ledger & Black-Box Adapter Check.
  1. Move 1 (`smoke_rem4_s1_m1_bm01_flat_shoe`): BM-01 Pure Minimal (`flat_shoe`, `everyday` tier, 0.0 Nm arms).
  2. Move 2 (`smoke_rem4_s1_m2_bm01_barefoot`): BM-01 Barefoot Zero-Shot (`barefoot`, `baby` tier, 0.0 delta).
  3. Move 3 (`smoke_rem4_s1_m3_bm01b_foot_circle`): `Atom_UnipedalDistalFootCircle` (`flat_shoe`, 30 cm CW/CCW).
  4. Move 4 (`smoke_rem4_s1_m4_bm01c_economy_outrigger`): `OO_BM01_SingleLegBalance(assist_mode='auto_economy')` via `step_outrigger`.
  5. Move 5 (`smoke_rem4_s1_m5_bm01e_barefoot_brush`): `Atom_UnipedalBarefootTactileBrush` + `FEEL_PLANTAR_TACTILE_GLIDE_001`.
"""

import hashlib
import inspect
import json
import math
import pathlib
import time

from hannah_subconscious import (
    HANNAH_SUBCONSCIOUS_VERSION,
    SUBCONSCIOUS_CLASS_REGISTRY,
    Hannah,
    OO_BM01_SingleLegBalance,
    build_initial_motor_context,
)
from subconscious_atoms import (
    Atom_BlindFootprintReturn,
    Atom_QuietBipedalReset,
    Atom_ShiftToSingleSupport,
    Atom_UnipedalBarefootTactileBrush,
    Atom_UnipedalDistalFootCircle,
    compute_shoelace_signed_area,
    summarize_brush_audit,
)
from subconscious_core import (
    ReadOnlySubconsciousError,
    Servo_BilateralArmBalanceOutrigger,
    Servo_PlumbedSpineAndNeck,
    Servo_UnipedalSphericalPillar,
    WakeTelemetryTracker,
    build_track_4_frame_record,
    verify_index_integrity,
)

PRE_REM4_V130_SIZES = {
    "female.py": {"bytes": 5206, "lines": 123},
    "subconscious_core.py": {"bytes": 34431, "lines": 808},
    "subconscious_atoms.py": {"bytes": 41738, "lines": 666},
    "subconscious_distal_atoms.py": {"bytes": 37353, "lines": 629},
    "hannah_subconscious.py": {"bytes": 22371, "lines": 464},
}


def run_static_and_pruning_audit() -> dict:
    print("\n=== [TEST 0/5] STATIC GUARD, PRUNING LEDGER & BLACK-BOX ADAPTER AUDIT (v1.3.5-slim) ===", flush=True)
    seal8 = verify_index_integrity("oo_subconscious_index.yaml")
    assert len(SUBCONSCIOUS_CLASS_REGISTRY) == 10, f"Expected 10 baseline classes, got {len(SUBCONSCIOUS_CLASS_REGISTRY)}"

    idx_txt = pathlib.Path("oo_subconscious_index.yaml").read_text(encoding="utf-8")
    for cid, cls_obj in sorted(SUBCONSCIOUS_CLASS_REGISTRY.items()):
        doc_p = pathlib.Path("oo_causal_docs") / f"{cid}.yaml"
        assert doc_p.is_file(), f"Missing causal doc: {doc_p}"
        raw_doc = doc_p.read_bytes()
        lf_doc = ("\n".join(raw_doc.decode("utf-8").splitlines()) + "\n").encode("utf-8")
        s_raw = hashlib.sha256(raw_doc).hexdigest()[:8]
        s_lf = hashlib.sha256(lf_doc).hexdigest()[:8]
        assert (f'causal_doc_sha8: "{s_raw}"' in idx_txt) or (f'causal_doc_sha8: "{s_lf}"' in idx_txt), (
            f"SHA8 mismatch on {cid}: raw={s_raw}, lf={s_lf}"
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
        lambda: Servo_BilateralArmBalanceOutrigger(pole_mode="invalid_mode"),
        lambda: Atom_UnipedalDistalFootCircle(retract_hover_knee_rad=0.55),
        lambda: Atom_UnipedalBarefootTactileBrush(target_forefoot_force_n=25.0),
    ):
        blocked_d2 = False
        try:
            bad_call()
        except ValueError:
            blocked_d2 = True
        assert blocked_d2, "D2-No-Go validation failed!"

    slim_files = tuple(PRE_REM4_V130_SIZES.keys())
    old_total_b = sum(v["bytes"] for v in PRE_REM4_V130_SIZES.values())
    old_total_l = sum(v["lines"] for v in PRE_REM4_V130_SIZES.values())
    new_sizes = {}
    for fn in slim_files:
        p = pathlib.Path(fn)
        raw = p.read_bytes()
        new_sizes[fn] = {"bytes": len(raw), "lines": len(raw.decode("utf-8", errors="replace").splitlines())}
    new_total_b = sum(v["bytes"] for v in new_sizes.values())
    new_total_l = sum(v["lines"] for v in new_sizes.values())
    max_single_kb = round(max(v["bytes"] for v in new_sizes.values()) / 1024.0, 1)

    print(
        f"[PRUNING LEDGER] v1.3.0 -> v1.3.5-slim: {old_total_b} B ({old_total_l} LOC) -> "
        f"{new_total_b} B ({new_total_l} LOC) [{(new_total_b - old_total_b) / old_total_b * 100:+.2f}% bytes, "
        f"{(new_total_l - old_total_l) / old_total_l * 100:+.2f}% LOC] | Largest file: {max_single_kb} KB",
        flush=True,
    )
    return {
        "index_seal_sha8": seal8,
        "v130_total_bytes": old_total_b,
        "v135_slim_total_bytes": new_total_b,
        "byte_delta_pct": round((new_total_b - old_total_b) / old_total_b * 100.0, 2),
        "v130_total_lines": old_total_l,
        "v135_slim_total_lines": new_total_l,
        "line_delta_pct": round((new_total_l - old_total_l) / old_total_l * 100.0, 2),
        "largest_single_module_kb": max_single_kb,
        "files": new_sizes,
    }


def _extract_timeline_summary(timeline) -> dict:
    frames = timeline.frames
    if not frames:
        return {}
    peak_slip = max(float(fr["track_2_mujoco_physics"]["slip_ratio"]) for fr in frames)
    max_plumb = max(float(fr.get("torso_plumb_span_mm", fr["track_2_mujoco_physics"].get("gate_9_plumb_mm", 0.0))) for fr in frames)
    peak_strain = max(float(fr["track_2_mujoco_physics"]["peak_strain_04"]) for fr in frames)
    max_dj = max(float(fr["track_3_optical_mirror"]["frame_max_joint_delta_deg"]) for fr in frames)
    worst_fr = max(frames, key=lambda fr: float(fr["track_2_mujoco_physics"]["slip_ratio"]))
    rep_p = pathlib.Path(timeline.rem_dir) / f"mujoco_report_{timeline.episode_id}.yaml"
    failed_g = []
    if rep_p.is_file():
        for ln in rep_p.read_text(encoding="utf-8").splitlines():
            s = ln.strip()
            if s.endswith(": false"):
                failed_g.append(s.split(":", 1)[0].strip())
    return {
        "is_green": bool(timeline.is_green()),
        "frames": len(frames),
        "peak_slip": round(peak_slip, 4),
        "worst_slip_phase": worst_fr["track_1_carbon_intent"]["phase"],
        "worst_slip_frame": int(worst_fr["frame"]),
        "max_plumb_mm": round(max_plumb, 2),
        "peak_strain_04": round(peak_strain, 4),
        "max_joint_delta_deg_per_f": round(max_dj, 3),
        "failed_gates": failed_g,
    }


def run_move1_shoe_pure_minimal() -> dict:
    print("\n=== [MOVE 1/5] BM-01 PURE MINIMAL (`flat_shoe`, `everyday` tier) ===", flush=True)
    ep_id = "smoke_rem4_s1_m1_bm01_flat_shoe"
    me = Hannah.awake(footwear_mode="flat_shoe")
    timeline = me.enter_timeline(
        pose="neutral_stand", max_seconds=36.0, episode_id=ep_id, fps=24, settle_seconds=0.80, tier="everyday", footwear_mode="flat_shoe"
    )
    # Smoke-test new v1.3.5 Black-Box adapters on live initialized body before rollout
    bs = me.get_body_kinematic_schema()
    assert abs(bs["total_mass_kg"] - 60.0) < 0.05 and bs["thigh_length_m"] > 0.35
    ctx_chk = build_initial_motor_context(me)
    sp_chk = Servo_PlumbedSpineAndNeck().step_spine(me, ctx=ctx_chk)
    m_chk, psub_chk = Servo_UnipedalSphericalPillar().step_pillar(me, ctx=ctx_chk, stance_side="R", blend=0.5, base_cmd=sp_chk)
    t4_chk = build_track_4_frame_record("P0_chk", ["Servo_PlumbedSpineAndNeck"], {"spine": "SUB"}, psub_chk, m_chk, me.get_proprioception(), me.get_sole_sense())
    assert "torque_l1_split_nm" in t4_chk and len(m_chk) >= 14

    top3 = me.query_subconscious_index("freestanding_alternating_single_leg_balance", ego_tags=me.get_verbal_ego_tags(), top_k=3)
    tracker = WakeTelemetryTracker(ep_id, [c["class_id"] for c in top3], ripcord_limit=0.20)
    OO_BM01_SingleLegBalance(assist_mode="pure_minimal", heartbeat_interval_s=3.0).execute_on_timeline(
        me, timeline, tracker=tracker, conscious_delta_fn=None, enforce_ripcord=True
    )
    tel = tracker.compute_metrics()
    tracker.save_yaml(timeline.rem_dir)
    summ = _extract_timeline_summary(timeline)
    summ["overall_conscious_delta"] = tel["overall_conscious_delta"]
    print(f"[MOVE 1 RESULT] green={summ['is_green']} | plumb={summ['max_plumb_mm']} mm | slip={summ['peak_slip']} | delta={summ['overall_conscious_delta']}", flush=True)
    return summ


def run_move2_barefoot_zeroshot() -> dict:
    print("\n=== [MOVE 2/5] BM-01 BAREFOOT ZERO-SHOT (`barefoot`, `baby` tier) ===", flush=True)
    ep_id = "smoke_rem4_s1_m2_bm01_barefoot"
    me = Hannah.awake(footwear_mode="barefoot")
    timeline = me.enter_timeline(
        pose="neutral_stand", max_seconds=22.0, episode_id=ep_id, fps=24, settle_seconds=0.80, tier="baby", footwear_mode="barefoot"
    )
    top3 = me.query_subconscious_index("freestanding_alternating_single_leg_balance", ego_tags=me.get_verbal_ego_tags(), top_k=3)
    tracker = WakeTelemetryTracker(ep_id, [c["class_id"] for c in top3], ripcord_limit=0.20)
    OO_BM01_SingleLegBalance(assist_mode="pure_minimal", alternate_both_sides=False, heartbeat_interval_s=3.0).execute_on_timeline(
        me, timeline, tracker=tracker, conscious_delta_fn=None, enforce_ripcord=True
    )
    tel = tracker.compute_metrics()
    tracker.save_yaml(timeline.rem_dir)
    summ = _extract_timeline_summary(timeline)
    summ["overall_conscious_delta"] = tel["overall_conscious_delta"]
    print(f"[MOVE 2 RESULT] green={summ['is_green']} | plumb={summ['max_plumb_mm']} mm | slip={summ['peak_slip']} | delta={summ['overall_conscious_delta']}", flush=True)
    return summ


def run_move3_distal_foot_circle() -> dict:
    print("\n=== [MOVE 3/5] BM-01b FOOT CIRCLE (`Atom_UnipedalDistalFootCircle`, `flat_shoe`) ===", flush=True)
    ep_id = "smoke_rem4_s1_m3_bm01b_foot_circle"
    me = Hannah.awake(footwear_mode="flat_shoe")
    timeline = me.enter_timeline(
        pose="neutral_stand", max_seconds=32.0, episode_id=ep_id, fps=24, settle_seconds=0.80, tier="baby", footwear_mode="flat_shoe"
    )
    ctx = build_initial_motor_context(me)
    top3 = me.query_subconscious_index("paint_cw_ccw_distal_foot_circles", ego_tags=me.get_verbal_ego_tags(), top_k=3)
    tracker = WakeTelemetryTracker(ep_id, [c["class_id"] for c in top3], ripcord_limit=0.20)

    spine_servo, pillar_servo = Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar()
    roles = me.resolve_distal_skill_foot("auto")
    st, eff = roles["stance_side"], roles["effector_side"]
    atoms = [
        Atom_QuietBipedalReset(phase_label="P0_quiet_bipedal_calibration", min_dwell_s=0.95, capture_p0_baseline=True),
        Atom_ShiftToSingleSupport(stance_side=st),
        Atom_UnipedalDistalFootCircle(stance_side=st, effector_side=eff, circle_diameter_m=0.30),
        Atom_BlindFootprintReturn(stance_side=st),
        Atom_QuietBipedalReset(phase_label="P5_final_neutral_stand", min_dwell_s=1.00, is_final_stand=True),
    ]

    idx, next_hb, last_ph, t_wall0 = 0, 3.0, None, time.perf_counter()
    atoms[0].start(ctx, me.get_proprioception().qpos)
    for step_i in timeline:
        base_cmd, exp_soles, relaxed, phase_lbl, done = atoms[idx].step(me, timeline, ctx, spine_servo, pillar_servo)
        tracker.record_step(base_cmd, base_cmd, enforce_ripcord=True)
        sim_t = step_i * ctx["dt"]
        if phase_lbl != last_ph or sim_t >= next_hb:
            soles_hb = me.get_sole_sense()
            print(f"[BM-01b|Slim] sim={sim_t:5.2f}s wall={time.perf_counter()-t_wall0:5.1f}s | {phase_lbl:38s} | soles=({soles_hb.left_n:5.1f},{soles_hb.right_n:5.1f})N", flush=True)
            last_ph = phase_lbl
            while next_hb <= sim_t:
                next_hb += 3.0
        me.set_muscles(base_cmd, phase=phase_lbl, expected_soles_n=exp_soles, relaxed_zones=relaxed)
        if done:
            idx += 1
            if idx >= len(atoms):
                timeline.stop_early()
                continue
            nxt = atoms[idx]
            q_now = me.get_proprioception().qpos
            if "bal_now" in inspect.signature(nxt.start).parameters:
                nxt.start(ctx, q_now, me.get_balance_loss())
            else:
                nxt.start(ctx, q_now)

    caud = ctx["circle_audit"]
    cw_xy, ccw_xy = caud["cw_hallux_xy"], caud["ccw_hallux_xy"]
    cw_diam = [(max(p[0] for p in cw_xy) - min(p[0] for p in cw_xy)) if cw_xy else 0.0, (max(p[1] for p in cw_xy) - min(p[1] for p in cw_xy)) if cw_xy else 0.0]
    ccw_diam = [(max(p[0] for p in ccw_xy) - min(p[0] for p in ccw_xy)) if ccw_xy else 0.0, (max(p[1] for p in ccw_xy) - min(p[1] for p in ccw_xy)) if ccw_xy else 0.0]
    ank_ry_deg = math.degrees(max(0.0, caud["ankle_ry_active_span_rad"][1] - caud["ankle_ry_active_span_rad"][0]))

    timeline.set_custom_gates({
        "bm01b_unloaded_lt_5n_before_lift": ctx["audit"]["right_unloaded_before_lift"],
        "bm01b_airborne_sole_strictly_0n_zero_graze": caud["airborne_sole_strictly_0n"],
        "bm01b_cw_circle_xy_diameter_22_to_38cm": 0.22 <= cw_diam[0] <= 0.38 and 0.22 <= cw_diam[1] <= 0.38,
        "bm01b_ccw_circle_xy_diameter_22_to_38cm": 0.22 <= ccw_diam[0] <= 0.38 and 0.22 <= ccw_diam[1] <= 0.38,
        "bm01b_cw_neg_and_ccw_pos_chirality_verified": compute_shoelace_signed_area(cw_xy) < -0.03 and compute_shoelace_signed_area(ccw_xy) > 0.03,
        "bm01b_hip_knee_calf_ankle_synergy_active": ank_ry_deg >= 10.0,
        "bm01b_stance_hip_rz_codman_anchored_le_012rad": ctx["audit"]["max_abs_hip_L_rz_unipedal_rad"] <= 0.12,
        "bm01b_final_neutral_stand_recovered": ctx["audit"]["final_stand_recovered"],
    })
    tracker.record_physics_verdict(timeline.is_green())
    tel = tracker.compute_metrics()
    tracker.save_yaml(timeline.rem_dir)
    summ = _extract_timeline_summary(timeline)
    summ.update({"cw_diam_cm": [round(x * 100.0, 1) for x in cw_diam], "ccw_diam_cm": [round(x * 100.0, 1) for x in ccw_diam], "ankle_ry_span_deg": round(ank_ry_deg, 2), "overall_conscious_delta": tel["overall_conscious_delta"]})
    print(f"[MOVE 3 RESULT] green={summ['is_green']} | CW={summ['cw_diam_cm']}cm | ank_ry={summ['ankle_ry_span_deg']}deg | plumb={summ['max_plumb_mm']} mm | delta={summ['overall_conscious_delta']}", flush=True)
    return summ


def run_move4_economy_arm_outrigger() -> dict:
    print("\n=== [MOVE 4/5] BM-01c ECONOMY ARM OUTRIGGER (`step_outrigger` Adapter Check) ===", flush=True)
    ep_id = "smoke_rem4_s1_m4_bm01c_economy_outrigger"
    me = Hannah.awake(footwear_mode="flat_shoe")
    timeline = me.enter_timeline(
        pose="neutral_stand", max_seconds=36.0, episode_id=ep_id, fps=24, settle_seconds=0.80, tier="baby", footwear_mode="flat_shoe"
    )
    top3 = me.query_subconscious_index("spread_arms_for_easier_balance", ego_tags=me.get_verbal_ego_tags(), top_k=3)
    tracker = WakeTelemetryTracker(ep_id, [c["class_id"] for c in top3], ripcord_limit=0.20)
    res = OO_BM01_SingleLegBalance(assist_mode="auto_economy", heartbeat_interval_s=3.0).execute_on_timeline(
        me, timeline, tracker=tracker, conscious_delta_fn=None, enforce_ripcord=True
    )
    tel = tracker.compute_metrics()
    tracker.save_yaml(timeline.rem_dir)
    summ = _extract_timeline_summary(timeline)
    summ.update({"assist_mode_used": res["assist_mode_used"], "overall_conscious_delta": tel["overall_conscious_delta"]})
    print(f"[MOVE 4 RESULT] green={summ['is_green']} | mode={summ['assist_mode_used']} | plumb={summ['max_plumb_mm']} mm | max_dj={summ['max_joint_delta_deg_per_f']} deg/f | delta={summ['overall_conscious_delta']}", flush=True)
    return summ


def run_move5_barefoot_tactile_brush() -> dict:
    print("\n=== [MOVE 5/5] BM-01e BAREFOOT TACTILE BRUSH + QUALIA (`FEEL_PLANTAR_TACTILE_GLIDE_001`) ===", flush=True)
    ep_id = "smoke_rem4_s1_m5_bm01e_barefoot_brush"
    me = Hannah.awake(footwear_mode="barefoot")
    timeline = me.enter_timeline(
        pose="neutral_stand", max_seconds=28.0, episode_id=ep_id, fps=24, settle_seconds=0.85, tier="baby", footwear_mode="barefoot"
    )
    ctx = build_initial_motor_context(me)
    top3 = me.query_subconscious_index("barefoot_forefoot_out_and_in_tactile_floor_brush", ego_tags=me.get_verbal_ego_tags(), top_k=3)
    tracker = WakeTelemetryTracker(ep_id, [c["class_id"] for c in top3], ripcord_limit=0.20)

    spine_servo, pillar_servo = Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar()
    arm_servo = Servo_BilateralArmBalanceOutrigger()
    arm_servo.reset_state(ctx, me.get_proprioception().qpos)
    roles = me.resolve_tactile_feeler_foot("auto")
    st, feeler = roles["stance_side"], roles["feeler_side"]

    atoms = [
        Atom_QuietBipedalReset(phase_label="P0_barefoot_5pad_tare", min_dwell_s=0.95, capture_p0_baseline=True),
        Atom_ShiftToSingleSupport(stance_side=st, feeler_handoff_mode=True),
        Atom_UnipedalBarefootTactileBrush(stance_side=st, feeler_side=feeler),
        Atom_BlindFootprintReturn(stance_side=st),
        Atom_QuietBipedalReset(phase_label="P4_final_barefoot_stand", min_dwell_s=1.00, is_final_stand=True),
    ]

    idx, next_hb, last_ph, t_wall0 = 0, 3.0, None, time.perf_counter()
    atoms[0].start(ctx, me.get_proprioception().qpos)
    for step_i in timeline:
        active_atom = atoms[idx]
        base_cmd, exp_soles, relaxed, phase_lbl, done = active_atom.step(me, timeline, ctx, spine_servo, pillar_servo)
        base_cmd, relaxed, _ = arm_servo.step_outrigger(
            me, ctx, stance_side=active_atom.params.get("stance_side", st),
            phase=phase_lbl, base_cmd=base_cmd, relaxed_zones=relaxed,
        )
        tracker.record_step(base_cmd, base_cmd, enforce_ripcord=True)
        sim_t = step_i * ctx["dt"]
        if phase_lbl != last_ph or sim_t >= next_hb:
            soles_hb = me.get_sole_sense()
            print(f"[BM-01e|Slim] sim={sim_t:5.2f}s wall={time.perf_counter()-t_wall0:5.1f}s | {phase_lbl:42s} | soles=({soles_hb.left_n:5.1f},{soles_hb.right_n:5.1f})N", flush=True)
            last_ph = phase_lbl
            while next_hb <= sim_t:
                next_hb += 3.0
        me.set_muscles(base_cmd, phase=phase_lbl, expected_soles_n=exp_soles, relaxed_zones=relaxed)
        if done:
            idx += 1
            if idx >= len(atoms):
                timeline.stop_early()
                continue
            nxt = atoms[idx]
            q_now = me.get_proprioception().qpos
            if "bal_now" in inspect.signature(nxt.start).parameters:
                nxt.start(ctx, q_now, me.get_balance_loss())
            else:
                nxt.start(ctx, q_now)

    baud = summarize_brush_audit(ctx)
    q_end = me.get_proprioception().qpos
    arm_stowed = abs(q_end.get("sh_L_ry", 0.0)) <= 0.25 and abs(q_end.get("sh_R_ry", 0.0)) <= 0.25
    timeline.set_custom_gates({
        "bm01e_coach_brush_all_gates_pass": baud["coach_brush_gate_all_pass"],
        "bm01e_qualia_glide_active_ge_70pct": baud["tactile_glide_feeling_frac"] >= 0.70,
        "bm01e_tuck_exit_clearance_ge_32mm": baud["exit_tuck_clearance_m"] >= 0.032,
        "bm01e_final_stand_and_arm_stow_ok": bool(ctx["audit"]["final_stand_recovered"]) and arm_stowed,
    })
    tracker.record_physics_verdict(timeline.is_green())
    tel = tracker.compute_metrics()
    tracker.save_yaml(timeline.rem_dir)
    summ = _extract_timeline_summary(timeline)
    summ.update({
        "glide_frac_pct": round(baud["tactile_glide_feeling_frac"] * 100.0, 1),
        "mean_feeler_n": baud["mean_feeler_force_n"],
        "out_span_cm": round(baud["outward_brush_span_m"] * 100.0, 2),
        "overall_conscious_delta": tel["overall_conscious_delta"],
    })
    print(
        f"[MOVE 5 RESULT] green={summ['is_green']} | glide={summ['glide_frac_pct']}% | "
        f"mean_f={summ['mean_feeler_n']}N | plumb={summ['max_plumb_mm']} mm | delta={summ['overall_conscious_delta']}",
        flush=True,
    )
    return summ


def main():
    t0 = time.perf_counter()
    g0 = run_static_and_pruning_audit()
    m1 = run_move1_shoe_pure_minimal()
    m2 = run_move2_barefoot_zeroshot()
    m3 = run_move3_distal_foot_circle()
    m4 = run_move4_economy_arm_outrigger()
    m5 = run_move5_barefoot_tactile_brush()

    all_green = all(x.get("is_green") for x in (m1, m2, m3, m4, m5))
    report = {
        "rem_cycle_step": "REM_Cycle_4_Step_1_Slim_Baseline_Verification",
        "subconscious_version": HANNAH_SUBCONSCIOUS_VERSION,
        "all_5_baseline_moves_green": all_green,
        "wall_time_s": round(time.perf_counter() - t0, 2),
        "pruning_and_static_audit": g0,
        "move_1_bm01_flat_shoe": m1,
        "move_2_bm01_barefoot_zeroshot": m2,
        "move_3_bm01b_foot_circle": m3,
        "move_4_bm01c_economy_outrigger": m4,
        "move_5_bm01e_barefoot_brush": m5,
    }
    out_json = pathlib.Path("REM_Stapel") / "smoke_rem4_step1_slim_report.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("\n================================================================================", flush=True)
    print(f"[REM-4 STEP 1 SLIM SMOKE] VERDICT: {'5/5 GREEN PASS' if all_green else 'CHECK NEEDED'} ({report['wall_time_s']} s)", flush=True)
    print(f"  Code Pruning          : {g0['v130_total_bytes']} B ({g0['v130_total_lines']} L) -> {g0['v135_slim_total_bytes']} B ({g0['v135_slim_total_lines']} L) [{g0['byte_delta_pct']:+.2f}% B, {g0['line_delta_pct']:+.2f}% LOC]", flush=True)
    print(f"  1) BM-01 Shoe Pure    : green={m1['is_green']} | plumb={m1['max_plumb_mm']:5.2f} mm | slip={m1['peak_slip']:.4f} | delta={m1['overall_conscious_delta']}", flush=True)
    print(f"  2) BM-01 Barefoot ZS  : green={m2['is_green']} | plumb={m2['max_plumb_mm']:5.2f} mm | slip={m2['peak_slip']:.4f} | delta={m2['overall_conscious_delta']}", flush=True)
    print(f"  3) BM-01b Foot Circle : green={m3['is_green']} | plumb={m3['max_plumb_mm']:5.2f} mm | slip={m3['peak_slip']:.4f} | ank_ry={m3['ankle_ry_span_deg']:.1f} deg", flush=True)
    print(f"  4) BM-01c Arm Assist  : green={m4['is_green']} | plumb={m4['max_plumb_mm']:5.2f} mm | slip={m4['peak_slip']:.4f} | max_dj={m4['max_joint_delta_deg_per_f']:.2f} deg/f", flush=True)
    print(f"  5) BM-01e Brush+Qualia: green={m5['is_green']} | plumb={m5['max_plumb_mm']:5.2f} mm | slip={m5['peak_slip']:.4f} | glide={m5['glide_frac_pct']:.1f}%", flush=True)
    print(f"  Report saved to: {out_json}", flush=True)
    print("================================================================================", flush=True)


if __name__ == "__main__":
    main()
