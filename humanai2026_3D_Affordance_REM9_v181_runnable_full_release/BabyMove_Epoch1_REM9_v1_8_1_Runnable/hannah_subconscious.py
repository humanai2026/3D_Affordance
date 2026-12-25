# -*- coding: utf-8 -*-
# hannah_subconscious.py v1.8.1 (SWM-7a AI-Compact)
from subconscious_step_atoms import Atom_Bipedal2DWeightRock, Atom_StepCloseToLighthouse, summarize_rock_audit, summarize_step_close_audit
import inspect
import json
import math
import pathlib
import re
import time
from female import Female
from subconscious_reversibility import Servo_SubconsciousReversibilityAppraisal, build_courage_corridor, init_reversibility_context, resolve_courage_checkpoint_dwell_s, summarize_reversibility_audit, synthesize_first_person_courage_explanation
from subconscious_core import ReadOnlySubconsciousBlock, ReadOnlySubconsciousError, RipcordAbortException, Servo_BilateralArmBalanceOutrigger, Servo_PlumbedSpineAndNeck, Servo_UnipedalSphericalPillar, WakeTelemetryTracker, init_closed_chain_ego_heading, verify_index_integrity
from subconscious_atoms import Atom_BarefootAnteriorStepOpen, Atom_BilateralBarefootSquat, Atom_BilateralPlantarClutchSquat, Atom_BlindFootprintReturn, Atom_BipedalStepAdvance, Atom_QuietBipedalReset, Atom_ShiftToSingleSupport, Atom_UnipedalAnteriorStepProbe, Atom_UnipedalBarefootTactileBrush, Atom_UnipedalDistalFootCircle, Atom_UnipedalLiftAndHold, Atom_UnipedalPosteriorLungeHeelOff, summarize_lunge_heel_off_audit, summarize_plantar_clutch_squat_audit, summarize_squat_audit, summarize_step_advance_audit, summarize_step_open_audit, summarize_step_probe_audit
HANNAH_SUBCONSCIOUS_VERSION = '1.8.1'
SUBCONSCIOUS_CLASS_REGISTRY = {'Servo_PlumbedSpineAndNeck': Servo_PlumbedSpineAndNeck, 'Servo_UnipedalSphericalPillar': Servo_UnipedalSphericalPillar, 'Servo_BilateralArmBalanceOutrigger': Servo_BilateralArmBalanceOutrigger, 'Atom_QuietBipedalReset': Atom_QuietBipedalReset, 'Atom_ShiftToSingleSupport': Atom_ShiftToSingleSupport, 'Atom_UnipedalLiftAndHold': Atom_UnipedalLiftAndHold, 'Atom_UnipedalDistalFootCircle': Atom_UnipedalDistalFootCircle, 'Atom_UnipedalBarefootTactileBrush': Atom_UnipedalBarefootTactileBrush, 'Atom_BlindFootprintReturn': Atom_BlindFootprintReturn, 'Atom_Bipedal2DWeightRock': Atom_Bipedal2DWeightRock, 'Atom_StepCloseToLighthouse': Atom_StepCloseToLighthouse, 'Atom_UnipedalAnteriorStepProbe': Atom_UnipedalAnteriorStepProbe, 'Atom_UnipedalPosteriorLungeHeelOff': Atom_UnipedalPosteriorLungeHeelOff, 'Atom_BarefootAnteriorStepOpen': Atom_BarefootAnteriorStepOpen, 'Atom_BipedalStepAdvance': Atom_BipedalStepAdvance, 'Atom_BilateralBarefootSquat': Atom_BilateralBarefootSquat, 'Atom_BilateralPlantarClutchSquat': Atom_BilateralPlantarClutchSquat, 'Servo_SubconsciousReversibilityAppraisal': Servo_SubconsciousReversibilityAppraisal}

def _parse_index_blocks_lightweight(index_path: str) -> list:
    txt = pathlib.Path(index_path).read_text(encoding='utf-8')
    if 'subconscious_building_blocks:' not in txt:
        return []
    sec = txt.split('subconscious_building_blocks:', 1)[1]
    tracked_lists = {'intent_track_1', 'ego_sensor_track_2', 'preconditions_whitelist', 'd2_no_go_blacklist', 'required_free_limbs'}
    blocks = []
    for chunk in re.split('\\n\\s*-\\s*class_id:\\s*', '\n' + sec)[1:]:
        lines = chunk.splitlines()
        blk = {'class_id': json.loads(lines[0].strip()), **{k: [] for k in tracked_lists}}
        cur_list = None
        for ln in lines[1:]:
            if not ln.strip() or ln.lstrip().startswith('#'):
                continue
            indent = len(ln) - len(ln.lstrip(' '))
            s = ln.strip()
            if indent == 4 and ':' in s:
                (k, v) = [x.strip() for x in s.split(':', 1)]
                if v == '':
                    cur_list = k if k in tracked_lists else None
                else:
                    cur_list = None
                    try:
                        blk[k] = json.loads(v)
                    except Exception:
                        blk[k] = v.strip('"')
            elif indent == 6 and s.startswith('- ') and (cur_list is not None):
                val_s = s[2:].strip()
                try:
                    blk[cur_list].append(json.loads(val_s))
                except Exception:
                    blk[cur_list].append(val_s.strip('"'))
        blocks.append(blk)
    return blocks

class Hannah(Female):
    LATERALITY_PROFILE = {'dominant_hemisphere': 'left_cortex_right_body', 'axial_ratio_RL': (0.5, 0.5), 'lower_limb_balance_ratio_RL': (0.7, 0.3), 'upper_limb_precision_ratio_RL': (0.9, 0.1), 'preferred_stance_side': 'R', 'preferred_distal_skill_foot': 'R', 'preferred_tactile_feeler_foot': 'L', 'preferred_precision_hand': 'R', 'preferred_support_hand': 'L'}

    def __init__(self, index_path: str='oo_subconscious_index.yaml', causal_docs_dir: str='oo_causal_docs', context_state_slot=None, footwear_mode: str='barefoot'):
        super().__init__(profile_name='Hannah_Canonical_LabDummy', height_cm=168.0, weight_kg=60.0, anterior_chest_kg=1.2, bmi_width_scale=1.0, footwear_mode=footwear_mode)
        self.index_path = str(index_path)
        self.causal_docs_dir = str(causal_docs_dir)
        self.context_state_slot = context_state_slot
        self.index_seal_sha8 = verify_index_integrity(self.index_path)
        self._index_blocks = _parse_index_blocks_lightweight(self.index_path)
        self.wakeup_interrupt_log = []
        self._rev_servo = Servo_SubconsciousReversibilityAppraisal()
        self._bound_motor_ctx = None
        self._reversibility_fallback_ctx = None

    @classmethod
    def awake(cls, index_path: str='oo_subconscious_index.yaml', causal_docs_dir: str='oo_causal_docs', footwear_mode: str='barefoot'):
        return cls(index_path=index_path, causal_docs_dir=causal_docs_dir, context_state_slot=None, footwear_mode=footwear_mode)

    def resolve_stance_side(self, requested_side: str='auto') -> str:
        return requested_side if requested_side in ('L', 'R') else self.LATERALITY_PROFILE['preferred_stance_side']

    def resolve_distal_skill_foot(self, requested_foot: str='auto') -> dict:
        eff = requested_foot if requested_foot in ('L', 'R') else self.LATERALITY_PROFILE['preferred_distal_skill_foot']
        return {'effector_side': eff, 'stance_side': 'L' if eff == 'R' else 'R'}

    def resolve_tactile_feeler_foot(self, requested_stance_side: str='auto') -> dict:
        st = self.resolve_stance_side(requested_stance_side)
        return {'stance_side': st, 'feeler_side': 'L' if st == 'R' else 'R'}

    def resolve_hand_roles(self, requested_precision_hand: str='auto') -> dict:
        prec = requested_precision_hand if requested_precision_hand in ('L', 'R') else self.LATERALITY_PROFILE['preferred_precision_hand']
        return {'precision_hand': prec, 'support_hand': 'L' if prec == 'R' else 'R', 'non_dominant_penalty': prec == 'L'}

    def select_economy_assist_mode(self, hands_occupied: bool=False, arm_assist_permitted: bool=True) -> str:
        return 'economy_arm_outrigger' if not hands_occupied and arm_assist_permitted else 'pure_minimal'

    def modulate_muscles_pass_through(self, torques_nm: dict) -> dict:
        return torques_nm if self.context_state_slot is None else dict(torques_nm)

    def set_muscles(self, torques_nm: dict, phase='active', expected_soles_n=None, relaxed_zones=None):
        if getattr(self, '_cached_step', -1) == getattr(self, '_step_counter', -2):
            self._rev_servo.appraise_cached(self, ctx=self._bound_motor_ctx, phase=str(phase), registered_classes=tuple(SUBCONSCIOUS_CLASS_REGISTRY))
        return super().set_muscles(self.modulate_muscles_pass_through(torques_nm), phase=phase, expected_soles_n=expected_soles_n, relaxed_zones=relaxed_zones)

    def get_reversibility_appraisal(self, ctx: dict=None, phase: str='query') -> dict:
        c_eff = ctx if isinstance(ctx, dict) else self._bound_motor_ctx
        if isinstance(c_eff, dict):
            return self._rev_servo.step_appraisal(self, c_eff, phase=phase, dt=0.0, registered_classes=tuple(SUBCONSCIOUS_CLASS_REGISTRY))
        tmp_c = {'dt': self.dt, 'w_tot': self.weight_kg * 9.81}
        return self._rev_servo.step_appraisal(self, tmp_c, phase=phase, dt=0.0, registered_classes=tuple(SUBCONSCIOUS_CLASS_REGISTRY))

    def explain_courage_appraisal(self, ctx: dict=None, reason: str='courage_mutprobe_introspection') -> dict:
        intr = self.trigger_wakeup_interrupt('Servo_SubconsciousReversibilityAppraisal', reason=reason)
        c_eff = ctx if isinstance(ctx, dict) else (self._bound_motor_ctx or self._reversibility_fallback_ctx or {})
        rev = c_eff.get('reversibility') if isinstance(c_eff, dict) else None
        if not isinstance(rev, dict) or int(rev.get('appraised_ticks_200hz', 0)) == 0:
            rev = self.get_reversibility_appraisal(ctx=c_eff if isinstance(c_eff, dict) else None, phase=reason)
        return synthesize_first_person_courage_explanation(rev, causal_doc_path=intr.get('causal_doc_loaded', ''))

    def query_subconscious_index(self, intent_query: str, ego_tags: list=None, top_k: int=3) -> list:
        active_tags = set(ego_tags if ego_tags is not None else self.get_verbal_ego_tags())
        q_tokens = set(re.findall('[a-z0-9]+', intent_query.lower()))
        scored = []
        for blk in self._index_blocks:
            t1_list = blk.get('intent_track_1', [])
            t1_tokens = {tok for item in t1_list for tok in re.findall('[a-z0-9]+', item.lower())}
            score_t1 = max(1.0 if intent_query in t1_list else 0.0, len(q_tokens & t1_tokens) / max(len(q_tokens), 1) if q_tokens else 0.0)
            req_tags = set(blk.get('ego_sensor_track_2', []))
            score_t2 = len(req_tags & active_tags) / float(len(req_tags)) if req_tags else 1.0
            scored.append({'class_id': blk['class_id'], 'role': blk.get('role', 'phase_atom'), 'combined_score': round(0.65 * score_t1 + 0.35 * score_t2, 4), 'track_1_intent_score': round(score_t1, 4), 'track_2_sensor_match': round(score_t2, 4), 'delta_focus_missing_tags': sorted(req_tags - active_tags) if req_tags else [], 'preferred_side_default': blk.get('preferred_side_default', 'R'), 'motion_maturity': blk.get('motion_maturity', 'kandidat_1_move'), 'required_free_limbs': blk.get('required_free_limbs', [])})
        scored.sort(key=lambda x: x['combined_score'], reverse=True)
        for (rank, item) in enumerate(scored[:top_k], start=1):
            item['priority_slot'] = f'prio_{rank}'
        return scored[:top_k]

    def trigger_wakeup_interrupt(self, class_id: str, reason: str) -> dict:
        doc_path = pathlib.Path(self.causal_docs_dir) / f'{class_id}.yaml'
        doc_text = doc_path.read_text(encoding='utf-8') if doc_path.is_file() else 'CAUSAL_DOC_NOT_FOUND'
        entry = {'class_id': class_id, 'reason': reason, 'causal_doc_loaded': str(doc_path), 'causal_doc_excerpt': doc_text[:600]}
        self.wakeup_interrupt_log.append(entry)
        return entry

def build_initial_motor_context(organism: Female) -> dict:
    prop0, bal0 = organism.get_proprioception(), organism.get_balance_loss()
    scale_w, h_scale = organism.weight_kg / 60.0, organism.height_cm / 168.0
    w_tot, m_leg, w0_sq = 60.0 * 9.81 * scale_w, 12.51 * scale_w, 9.81 / (0.905 * h_scale)
    q0, dx0, dy0 = prop0.qpos, float(prop0.left_rel_right_xy_m[0]), float(prop0.left_rel_right_xy_m[1])
    is_diag0 = abs(dy0) > 0.06 or getattr(organism, '_pose_mode', 'neutral_stand') in ('diagonal_stand_L_fwd', 'diagonal_stand_R_fwd')
    ip = getattr(organism, 'world', {}).get('character_anthropometry', {}).get('initial_posture_rad', {}) if isinstance(getattr(organism, 'world', None), dict) else {}
    anat_t = (float(ip.get('hip_rx', 0.0468)), 0.0085, float(ip.get('ankle_rx', -0.0575)))
    anat_leg = {s: (anat_t if is_diag0 else (float(q0[f'hip_{s}_rx']), float(q0[f'knee_{s}_rx']), float(q0[f'ankle_{s}_rx']))) for s in ('L', 'R')}
    anat_prx = 0.0 if is_diag0 else float(bal0.pelvis_pitch_rad)
    rz0 = {'L': float(q0.get('hip_L_rz', 0.0)), 'R': float(q0.get('hip_R_rz', 0.0))}
    p0_baseline = {'neut_leg': dict(anat_leg), 'tare_prx': anat_prx, 'dx_lr0': (0.190 * h_scale if is_diag0 else dx0), 'dy_lr0': (0.0 if is_diag0 else dy0), 'is_parallel_calibrated': not is_diag0}
    stance_2d_tare = {'q_2d': dict(q0), 'leg_2d': {s: (float(q0[f'hip_{s}_rx']), float(q0[f'knee_{s}_rx']), float(q0[f'ankle_{s}_rx'])) for s in ('L', 'R')}, 'prx_2d': float(bal0.pelvis_pitch_rad), 'pry_2d': float(bal0.pelvis_roll_rad), 'com_mid_xy': (float(bal0.com_rel_midfoot_xy[0]), float(bal0.com_rel_midfoot_xy[1])), 'dx_lr': dx0, 'dy_lr': dy0, 'hip_rz_tare': dict(rz0), 'is_diagonal': bool(is_diag0)}
    ctx_out = {'dt': organism.dt, '_ego_vel_tick': 0, 'body_schema': organism.get_body_kinematic_schema() if hasattr(organism, 'get_body_kinematic_schema') else {}, 'w_tot': w_tot, 'm_leg': m_leg, 'w_leg': m_leg * 9.81, 'm_hat': organism.weight_kg - 2.0 * m_leg, 'w0_sq': w0_sq, 'w0': math.sqrt(w0_sq), 'footwear_mode': getattr(organism, 'footwear_mode', 'barefoot'), 'hands_occupied': False, 'after_p0_cold_start': False, 'p0_actively_calibrated': False, 'spine_rz_keys': tuple((k for k in q0 if k.startswith('sp_') and k.endswith('_rz'))), 'p0_baseline': p0_baseline, 'stance_2d_tare': stance_2d_tare, 'tare_prx': anat_prx, 'tare_hip_rz': dict(rz0), 'rz_latched': {'L': False, 'R': False}, 'neut_leg': dict(anat_leg), 'dx_lr0': p0_baseline['dx_lr0'], 'dy_lr0': p0_baseline['dy_lr0'], 'prev_rel': {'L': None, 'R': None, 'mid': None}, 'vel_rel': {'L': [0.0, 0.0], 'R': [0.0, 0.0], 'mid': [0.0, 0.0]}, 'int_x_sh': 0.0, 'int_x': 0.0, 'int_y': 0.0, 'int_prx': 0.0, 'int_pry': 0.0, 'int_rz': 0.0, 'prev_bipedal_cmd': organism.get_bipedal_stand_reflex(), 'sh_L0': q0['sh_L_ry'], 'sh_R0': q0['sh_R_ry'], 'snap_q': dict(q0), 'handoff': {}, 'last_step_lead_side': None, 'bipedal_steps_completed': 0, 'euclidean_ego_walk_m': 0.0, 'step_chords_m': [], 'audit': {'left_unloaded_before_lift': False, 'right_unloaded_before_lift': False, 'left_knee_released_above_25mm': False, 'right_knee_released_above_25mm': False, 'left_knee_release_ego_clr_mm': 0.0, 'right_knee_release_ego_clr_mm': 0.0, 'left_graze_after_lift_start': False, 'right_graze_after_lift_start': False, 'left_hover_align_graze': False, 'right_hover_align_graze': False, 'left_hold_2s_in_15_20cm': False, 'right_hold_2s_in_15_20cm': False, 'swing_knee_strictly_0nm_in_holds': True, 'center_reset_integrators_zero': False, 'final_stand_recovered': False, 'max_abs_hip_R_rz_unipedal_rad': 0.0, 'max_abs_hip_L_rz_unipedal_rad': 0.0, 'max_arm_pendulum_deg': 0.0, 'left_shank_pendulum_span_rad': [99.0, -99.0], 'right_shank_pendulum_span_rad': [99.0, -99.0], 'left_pulse_com_excursion_m': 0.0, 'right_pulse_com_excursion_m': 0.0, 'left_touch_dy_mm': 0.0, 'right_touch_dy_mm': 0.0, 'left_touch_dx_err_mm': 0.0, 'right_touch_dx_err_mm': 0.0, 'left_touch_fn_n': 0.0, 'right_touch_fn_n': 0.0, 'hold_ref_cx_R': None, 'hold_ref_cx_L': None, 'outrigger_r_hold_span_ok': False, 'outrigger_l_hold_span_ok': False, 'outrigger_final_stow_ok': False}}
    init_closed_chain_ego_heading(ctx_out, bal0, q0, reset_corridor_ref=True)
    ctx_out['reversibility'] = init_reversibility_context(organism=organism, registered_classes=tuple(SUBCONSCIOUS_CLASS_REGISTRY))
    if hasattr(organism, '_bound_motor_ctx'):
        organism._bound_motor_ctx = ctx_out
    return ctx_out

class OO_BM01_SingleLegBalance(ReadOnlySubconsciousBlock):
    CLASS_ID = 'OO_BM01_SingleLegBalance'
    INHERITANCE_LAYER = 'Hannah'
    MOTION_MATURITY = 'invariante_multi_move'
    MORPHOLOGY_MATURITY = 'kandidat_1_body'
    SUPPORTED_ASSIST_MODES = ('pure_minimal', 'economy_arm_outrigger', 'auto_economy')
    DEFAULT_PARAMS = {'first_stance_side': 'auto', 'alternate_both_sides': True, 'target_clearance_m': 0.18, 'hold_duration_s': 2.05, 'pelvis_push_n': 8.0, 'assist_mode': 'pure_minimal', 'heartbeat_interval_s': 1.0}
    DOF_SIGNATURE = ('lower_body_16dof', 'spine_3syn', 'neck_3dof', 'arms_0nm_or_optional_outrigger_8dof')

    def _validate_params(self, merged: dict) -> None:
        if merged.get('assist_mode') not in self.SUPPORTED_ASSIST_MODES:
            raise ValueError(f"Unsupported assist_mode='{merged.get('assist_mode')}'; expected {self.SUPPORTED_ASSIST_MODES}")

    def _resolve_active_assist(self, organism: Hannah, ctx: dict) -> str:
        mode = str(self._params['assist_mode'])
        if mode == 'auto_economy':
            return organism.select_economy_assist_mode(hands_occupied=bool(ctx.get('hands_occupied', False)), arm_assist_permitted=True)
        return mode

    def build_sequence(self, organism: Hannah) -> tuple:
        p = self._params
        s1 = organism.resolve_stance_side(p['first_stance_side'])
        s2 = 'L' if s1 == 'R' else 'R'
        (spine_servo, pillar_servo) = (Servo_PlumbedSpineAndNeck(), Servo_UnipedalSphericalPillar())

        def _leg_block(st_side: str):
            return [Atom_ShiftToSingleSupport(stance_side=st_side), Atom_UnipedalLiftAndHold(stance_side=st_side, target_clearance_m=float(p['target_clearance_m']), hold_duration_s=float(p['hold_duration_s']), pelvis_push_n=float(p['pelvis_push_n'])), Atom_BlindFootprintReturn(stance_side=st_side)]
        seq = [Atom_QuietBipedalReset(phase_label='P0_quiet_bipedal_calibration', min_dwell_s=0.95 if s1 == 'L' else 0.9, capture_p0_baseline=True)]
        seq.extend(_leg_block(s1))
        if p['alternate_both_sides']:
            seq.append(Atom_QuietBipedalReset(phase_label='P5_true_bipedal_center_reset', min_dwell_s=0.95))
            seq.extend(_leg_block(s2))
        seq.append(Atom_QuietBipedalReset(phase_label='P9b_final_neutral_stand', min_dwell_s=1.0, is_final_stand=True))
        return (spine_servo, pillar_servo, seq)

    def execute_on_timeline(self, organism: Hannah, timeline, tracker: WakeTelemetryTracker=None, conscious_delta_fn=None, enforce_ripcord: bool=True) -> dict:
        (spine_servo, pillar_servo, atoms) = self.build_sequence(organism)
        ctx = build_initial_motor_context(organism)
        resolved_assist = self._resolve_active_assist(organism, ctx)
        arm_servo = Servo_BilateralArmBalanceOutrigger() if resolved_assist == 'economy_arm_outrigger' else None
        if tracker is not None:
            core_defaults = {k: self.DEFAULT_PARAMS[k] for k in ('target_clearance_m', 'hold_duration_s', 'pelvis_push_n')}
            tracker.record_param_binding(core_defaults, self._params)
        idx = 0
        q0 = organism.get_proprioception().qpos
        if arm_servo is not None:
            arm_servo.reset_state(ctx, q0)
        atoms[0].start(ctx, q0)
        hb_interval = float(self._params.get('heartbeat_interval_s', 1.0))
        t_wall0 = time.perf_counter()
        next_hb_sim_s = hb_interval if hb_interval > 0.0 else 1000000000.0
        last_phase_printed = None
        outrigger_hits = {'R': 0, 'L': 0}
        for step_i in timeline:
            active_atom = atoms[idx]
            (base_cmd, exp_soles, relaxed, phase_lbl, done) = active_atom.step(organism, timeline, ctx, spine_servo, pillar_servo)
            if arm_servo is not None:
                prop_now = organism.get_proprioception()
                (base_cmd, relaxed, _) = arm_servo.step_outrigger(organism, ctx, stance_side=active_atom.params.get('stance_side', 'R'), phase=phase_lbl, base_cmd=base_cmd, relaxed_zones=relaxed)
                if prop_now.qpos.get('sh_L_ry', 0.0) <= -0.92 and prop_now.qpos.get('sh_R_ry', 0.0) >= 0.92:
                    if phase_lbl == 'P3_hold_left_18cm_with_8n_pelvis_pulse':
                        outrigger_hits['R'] += 1
                    elif phase_lbl == 'P8_hold_right_18cm_with_8n_pelvis_pulse':
                        outrigger_hits['L'] += 1
            final_cmd = conscious_delta_fn({'step': step_i, 'atom_id': active_atom.CLASS_ID, 'stance_side': active_atom.params.get('stance_side'), 'phase': phase_lbl, 'ctx': ctx}, dict(base_cmd)) if conscious_delta_fn is not None else base_cmd
            if tracker is not None:
                tracker.record_step(base_cmd, final_cmd, enforce_ripcord=enforce_ripcord)
            sim_t = step_i * ctx['dt']
            if hb_interval > 0.0 and (phase_lbl != last_phase_printed or sim_t >= next_hb_sim_s):
                soles_hb = organism.get_sole_sense()
                print(f'[OO_BM01|{resolved_assist}] sim={sim_t:5.2f}s wall={time.perf_counter() - t_wall0:5.1f}s | {phase_lbl:42s} | soles=({soles_hb.left_n:5.1f},{soles_hb.right_n:5.1f})N', flush=True)
                last_phase_printed = phase_lbl
                while next_hb_sim_s <= sim_t:
                    next_hb_sim_s += hb_interval
            organism.set_muscles(final_cmd, phase=phase_lbl, expected_soles_n=exp_soles, relaxed_zones=relaxed)
            if done:
                idx += 1
                if idx >= len(atoms):
                    timeline.stop_early()
                    continue
                nxt = atoms[idx]
                q_now = organism.get_proprioception().qpos
                if 'bal_now' in inspect.signature(nxt.start).parameters:
                    nxt.start(ctx, q_now, organism.get_balance_loss())
                else:
                    nxt.start(ctx, q_now)

        def _hold_world_s(target_phase: str, sw_key: str) -> float:
            return sum((1.0 / timeline.fps for fr in timeline.frames if fr['track_1_carbon_intent']['phase'] == target_phase and fr['track_2_mujoco_physics']['sole_forces_n'][sw_key] == 0.0 and (0.15 <= fr['track_2_mujoco_physics']['world_sole_clearance_m'][sw_key] <= 0.2)))
        w_hold = {'R': _hold_world_s('P3_hold_left_18cm_with_8n_pelvis_pulse', 'L'), 'L': _hold_world_s('P8_hold_right_18cm_with_8n_pelvis_pulse', 'R')}
        aud = ctx['audit']
        shank_deg = {'R': math.degrees(max(0.0, aud['left_shank_pendulum_span_rad'][1] - aud['left_shank_pendulum_span_rad'][0])), 'L': math.degrees(max(0.0, aud['right_shank_pendulum_span_rad'][1] - aud['right_shank_pendulum_span_rad'][0]))}
        q_final = organism.get_proprioception().qpos
        aud['outrigger_r_hold_span_ok'] = outrigger_hits['R'] >= 250
        aud['outrigger_l_hold_span_ok'] = outrigger_hits['L'] >= 250
        aud['outrigger_final_stow_ok'] = abs(q_final.get('sh_L_ry', 0.0)) <= 0.24 and abs(q_final.get('sh_R_ry', 0.0)) <= 0.24
        s1_exec = organism.resolve_stance_side(self._params['first_stance_side'])
        both_exec = bool(self._params['alternate_both_sides'])
        exec_stances = (s1_exec, 'L' if s1_exec == 'R' else 'R') if both_exec else (s1_exec,)
        gates = {}
        for (st_s, sw_w, st_w) in (('R', 'left', 'right'), ('L', 'right', 'left')):
            if st_s in exec_stances:
                gates.update({f'bm01_{sw_w}_unloaded_lt_5n_before_lift': aud[f'{sw_w}_unloaded_before_lift'], f'bm01_{sw_w}_knee_released_above_25mm_zero_graze': aud[f'{sw_w}_knee_released_above_25mm'] and (not aud[f'{sw_w}_graze_after_lift_start']) and (not aud[f'{sw_w}_hover_align_graze']), f'bm01_{sw_w}_world_clearance_15_20cm_ge_2s': w_hold[st_s] >= 1.95, f'bm01_{sw_w}_perturbation_response_real_gt_2_5mm': aud[f'{sw_w}_pulse_com_excursion_m'] * 1000.0 >= 2.5, f'bm01_{st_w}_stance_hip_rz_anchored_le_012rad': aud[f'max_abs_hip_{st_s}_rz_unipedal_rad'] <= 0.12})
        if both_exec:
            gates['bm01_true_bipedal_center_reset_integrators_zero'] = aud['center_reset_integrators_zero']
        gates['bm01_swing_knee_strictly_0nm_in_holds'] = aud['swing_knee_strictly_0nm_in_holds']
        gates['bm01_final_neutral_stand_recovered'] = aud['final_stand_recovered']
        shanks_ok = all((shank_deg[s] > 0.2 for s in exec_stances))
        if arm_servo is None:
            gates['bm01_passive_pendulums_alive_gt_02deg'] = aud['max_arm_pendulum_deg'] > 0.2 and shanks_ok
        else:
            gates['bm01_shank_pendulums_alive_gt_02deg'] = shanks_ok
            gates['bm01_arm_outriggers_deployed_and_stowed'] = (not 'R' in exec_stances or aud['outrigger_r_hold_span_ok']) and (not 'L' in exec_stances or aud['outrigger_l_hold_span_ok']) and aud['outrigger_final_stow_ok']
        timeline.set_custom_gates(gates)
        if tracker is not None:
            tracker.record_physics_verdict(timeline.is_green())
            if timeline.frames:
                peak_slip = max((fr['track_2_mujoco_physics']['slip_ratio'] for fr in timeline.frames))
                max_plumb = max((fr.get('torso_plumb_span_mm', fr['track_2_mujoco_physics'].get('gate_9_plumb_mm', 0.0)) for fr in timeline.frames))
                (f_lo, f_hi) = (580.0, 650.0) if both_exec else (290.0, 365.0)
                tracker.record_sensor_echo('total_frames_24fps', float(len(timeline.frames)), f_lo, f_hi)
                tracker.record_sensor_echo('peak_slip_ratio', float(peak_slip), 0.0, 0.8)
                tracker.record_sensor_echo('max_plumb_mm', float(max_plumb), 0.0, 18.0)
        return {'assist_mode_used': resolved_assist, 'world_hold_L_s': round(w_hold['R'], 3), 'world_hold_R_s': round(w_hold['L'], 3), 'audit': aud}
SUBCONSCIOUS_CLASS_REGISTRY['OO_BM01_SingleLegBalance'] = OO_BM01_SingleLegBalance
