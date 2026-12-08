# -*- coding: utf-8 -*-
# subconscious_core.py v1.4.0 (SWM-7a AI-Compact + Zero-Peek Black-Box Adapters)
import ast, hashlib, json, math, pathlib
from dataclasses import dataclass

SUBCONSCIOUS_CORE_VERSION = "1.4.0"
BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD = 58.0

def clamp(v: float, lo: float, hi: float) -> float:
    vf = float(v)
    return lo if vf < lo else (hi if vf > hi else vf)

def cos_ramp(u: float) -> float:
    return 0.5 * (1.0 - math.cos(math.pi * clamp(u, 0.0, 1.0)))

def min_jerk_unit(u: float) -> float:
    s = clamp(u, 0.0, 1.0)
    return s * s * s * (10.0 + s * (-15.0 + 6.0 * s))

def min_jerk_unit_vel(u: float, duration_s: float) -> float:
    if duration_s <= 1e-6 or u <= 0.0 or u >= 1.0:
        return 0.0
    s = clamp(u, 0.0, 1.0)
    return (30.0 * s * s * (1.0 - s) * (1.0 - s)) / float(duration_s)

def min_jerk(t: float, duration: float, x0: float, x1: float):
    if t <= 0.0: return x0, 0.0, 0.0
    if t >= duration: return x1, 0.0, 0.0
    u, dx = t / duration, x1 - x0
    return (
        x0 + dx * (10.0 * u**3 - 15.0 * u**4 + 6.0 * u**5),
        dx * (30.0 * u**2 - 60.0 * u**3 + 30.0 * u**4) / duration,
        dx * (60.0 * u - 180.0 * u**2 + 120.0 * u**3) / (duration * duration),
    )

def read_right_rel_left_xy(prop) -> tuple:
    r = getattr(prop, "right_rel_left_xy_m", None)
    if r is not None: return float(r[0]), float(r[1])
    lr = prop.left_rel_right_xy_m
    return -float(lr[0]), -float(lr[1])

def update_ego_velocities(ctx: dict, bal_s, q_s: dict) -> None:
    dt, av = ctx["dt"], ctx["dt"] / (0.018 + ctx["dt"])
    for k, xy in (("L", bal_s.com_rel_left_xy), ("R", bal_s.com_rel_right_xy), ("mid", bal_s.com_rel_midfoot_xy)):
        pv = ctx["prev_rel"][k]
        if pv is not None:
            ctx["vel_rel"][k][0] = (1.0 - av) * ctx["vel_rel"][k][0] + av * ((xy[0] - pv[0]) / dt)
            ctx["vel_rel"][k][1] = (1.0 - av) * ctx["vel_rel"][k][1] + av * ((xy[1] - pv[1]) / dt)
        ctx["prev_rel"][k] = [xy[0], xy[1]]
    arm_deg = max(abs(math.degrees(q_s["sh_L_ry"] - ctx["sh_L0"])), abs(math.degrees(q_s["sh_R_ry"] - ctx["sh_R0"])))
    ctx["audit"]["max_arm_pendulum_deg"] = max(ctx["audit"]["max_arm_pendulum_deg"], arm_deg)

@dataclass
class UnipedalEgoFrame:
    st: str; sw: str; st_sign: float; sw_sign: float; dt: float; w_tot: float; scale_w: float
    m_hat: float; w_leg: float; w0: float; w0_sq: float; bal: object; soles: object; prop: object
    q: dict; qd: dict; cx_st: float; cy_st: float; vx_st: float; vy_st: float; fn_st: float; fn_sw: float
    ball_ratio_st: float; ball_ratio_sw: float; ego_clr_sw: float; ank_rel_st_xy: list
    prx: float; pry: float; prx_err: float; pw: list; hx: float; hy: float; k0_st: float; k0_sw: float; span_x: float

def read_unipedal_ego_frame(organism, ctx: dict, stance_side: str, advance_t_phase: bool = True) -> UnipedalEgoFrame:
    st = "R" if stance_side == "R" else "L"
    sw, st_sign, is_r = ("L" if st == "R" else "R"), (-1.0 if st == "R" else 1.0), (st == "R")
    bal, soles, prop = organism.get_balance_loss(), organism.get_sole_sense(), organism.get_proprioception()
    q, qd = prop.qpos, prop.qvel
    update_ego_velocities(ctx, bal, q)
    if advance_t_phase: ctx["t_phase"] = ctx.get("t_phase", 0.0) + ctx["dt"]
    cx_st, cy_st = bal.com_rel_right_xy if is_r else bal.com_rel_left_xy
    vx_st, vy_st = ctx["vel_rel"][st]
    prx, pry = bal.pelvis_pitch_rad, bal.pelvis_roll_rad
    hx, hy = bal.hat_rel_hip_mid_xy
    w_tot = ctx["w_tot"]
    return UnipedalEgoFrame(
        st, sw, st_sign, -st_sign, ctx["dt"], w_tot, w_tot / 588.6, ctx["m_hat"], ctx["w_leg"], ctx["w0"], ctx["w0_sq"],
        bal, soles, prop, q, qd, cx_st, cy_st, vx_st, vy_st,
        soles.right_n if is_r else soles.left_n, soles.left_n if is_r else soles.right_n,
        soles.ball_ratio_right if is_r else soles.ball_ratio_left, soles.ball_ratio_left if is_r else soles.ball_ratio_right,
        prop.ego_clearance_left_m if is_r else prop.ego_clearance_right_m,
        prop.left_rel_right_xy_m if is_r else prop.right_rel_left_xy_m,
        prx, pry, prx - ctx["tare_prx"], bal.pelvis_omega, hx, hy,
        ctx["neut_leg"][st][1], ctx["neut_leg"][sw][1], clamp(abs(prop.left_rel_right_xy_m[0]), 0.145, 0.240),
    )

def level_ankle_targets(q_s: dict, side: str, prx: float, pry: float, pitch_offset: float = 0.0):
    return -(q_s[f"hip_{side}_rx"] + q_s[f"knee_{side}_rx"] + prx) + pitch_offset, -(q_s[f"hip_{side}_ry"] + pry)

def open_chain_leg_gravity_ff(prx: float, hip_rx_rad: float, knee_rx_rad: float, scale_w: float = 1.0, thigh_nm: float = 26.5, shank_nm: float = 8.2, include_prx_in_thigh: bool = False):
    ts = (shank_nm * scale_w) * math.sin(clamp(prx + hip_rx_rad + knee_rx_rad, -1.35, 1.35))
    return (thigh_nm * scale_w) * math.sin(clamp((prx + hip_rx_rad) if include_prx_in_thigh else hip_rx_rad, -1.35, 0.60)) + ts, ts

def fuse_unipedal_pillar_and_spine(cmd: dict, organism, ef: UnipedalEgoFrame, ctx: dict, spine_servo, pillar_servo, x_goal: float, y_goal: float, pry_ref: float, stance_margin_scale: float = 1.0) -> float:
    err_x = ef.cx_st - x_goal
    pil = pillar_servo.compute_unipedal_pillar(
        ef.st, ef.bal, ef.q, ef.qd, ef.cx_st, ef.cy_st, ef.vx_st, ef.vy_st, x_goal, y_goal, pry_ref,
        ef.k0_st, ctx["tare_prx"], ef.q[f"hip_{ef.sw}_rx"], cmd[f"hip_{ef.sw}_rx"], cmd[f"hip_{ef.sw}_ry"], ctx, ef.dt, ef.w_tot, ef.w0,
    )
    if abs(stance_margin_scale - 1.0) > 1e-4: pil[f"ankle_{ef.st}_ry"] *= stance_margin_scale
    cmd.update(pil)
    cmd.update(spine_servo.compute(organism, ef.bal, ef.q, ef.qd, err_x, ctx["spine_rz_keys"]))
    ak = "max_abs_hip_R_rz_unipedal_rad" if ef.st == "R" else "max_abs_hip_L_rz_unipedal_rad"
    ctx["audit"][ak] = max(ctx["audit"][ak], abs(ef.q[f"hip_{ef.st}_rz"]))
    return err_x

def merge_arm_outrigger_cmd(base_cmd: dict, relaxed_zones: list, arm_cmd: dict) -> list:
    if not arm_cmd: return list(relaxed_zones)
    base_cmd.update(arm_cmd)
    out = [z for z in relaxed_zones if z not in ("arms_L_R_0Nm", "arms_L_R", "arms", "arm_L", "arm_R", "shoulders")]
    return out if "wrists_forearms" in out else out + ["wrists_forearms"]

def build_track_4_frame_record(phase: str, active_subconscious_blocks: list, region_control_source: dict, pure_sub_cmd: dict, final_cmd: dict, prop=None, soles=None, gate_diagnostics: dict = None) -> dict:
    ps, fc = pure_sub_cmd or {}, final_cmd or {}
    sub_nm = {k: round(float(v), 3) for k, v in ps.items() if abs(float(v)) > 1e-4}
    con_nm = {k: round(float(fc.get(k, 0.0)) - float(ps.get(k, 0.0)), 3) for k in sorted(set(ps) | set(fc)) if abs(float(fc.get(k, 0.0)) - float(ps.get(k, 0.0))) > 1e-4}
    sl1, cl1 = sum(abs(v) for v in sub_nm.values()), sum(abs(v) for v in con_nm.values())
    kin = {}
    if prop is not None and soles is not None:
        dx_rl, dy_rl = read_right_rel_left_xy(prop)
        kin = {"right_rel_left_xy_m": [round(dx_rl, 4), round(dy_rl, 4)], "ego_clearance_left_m": round(float(prop.ego_clearance_left_m), 4), "ego_clearance_right_m": round(float(prop.ego_clearance_right_m), 4), "left_sole_n": round(float(soles.left_n), 2), "right_sole_n": round(float(soles.right_n), 2), "peak_slip_ratio": round(float(soles.peak_slip_ratio), 4)}
    return {
        "phase": str(phase), "active_subconscious_blocks": list(active_subconscious_blocks or []),
        "region_control_source": dict(region_control_source or {}),
        "torque_l1_split_nm": {"subconscious_l1_nm": round(sl1, 2), "conscious_delta_l1_nm": round(cl1, 2), "subconscious_effort_share": round(sl1 / max(sl1 + cl1, 1e-6), 4)},
        "subconscious_torque_nm": sub_nm, "conscious_delta_torque_nm": con_nm,
        "ego_step_kinematics": kin, "phase_gate_diagnostics": dict(gate_diagnostics or {}),
    }

def inject_track_4_into_new_frames(timeline, prev_frame_count: int, record: dict) -> int:
    n = len(timeline.frames)
    for i in range(prev_frame_count, n): timeline.frames[i]["track_4_conscious_vs_subconscious"] = record
    return n

class ReadOnlySubconsciousError(PermissionError): pass
class RipcordAbortException(RuntimeError): pass

class _ReadOnlyMeta(type):
    def __setattr__(cls, name, value):
        if getattr(cls, "_SEALED_READ_ONLY", False):
            raise ReadOnlySubconsciousError(f"SWM-7a READ-ONLY VIOLATION: Cannot modify '{cls.__name__}.{name}' in wake mode!")
        super().__setattr__(name, value)

class ReadOnlySubconsciousBlock(metaclass=_ReadOnlyMeta):
    _SEALED_READ_ONLY = False
    CLASS_ID, INHERITANCE_LAYER, MOTION_MATURITY, MORPHOLOGY_MATURITY = "AbstractSubconsciousBlock", "Human", "kandidat_1_move", "kandidat_1_body"
    DEFAULT_PARAMS, DOF_SIGNATURE = {}, ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        cls._SEALED_READ_ONLY = True

    def __init__(self, **override_params):
        merged = dict(self.DEFAULT_PARAMS)
        for k, v in override_params.items():
            if k not in merged: raise KeyError(f"Unknown parameter '{k}' for '{self.CLASS_ID}'")
            merged[k] = v
        self._validate_params(merged)
        object.__setattr__(self, "_params", merged)
        object.__setattr__(self, "_locked", True)

    def _validate_params(self, merged: dict) -> None: return None
    @property
    def params(self) -> dict: return dict(self._params)
    def __setattr__(self, name, value):
        if getattr(self, "_locked", False):
            raise ReadOnlySubconsciousError(f"SWM-7a READ-ONLY VIOLATION: '{self.CLASS_ID}' frozen at runtime.")
        object.__setattr__(self, name, value)

def verify_index_integrity(index_path: str = "oo_subconscious_index.yaml") -> str:
    p = pathlib.Path(index_path)
    if not p.is_file(): raise FileNotFoundError(f"Subconscious index missing: {p}")
    seal_hex, body = None, []
    for ln in p.read_text(encoding="utf-8").splitlines():
        if ln.startswith("# Integrity Seal SHA256:"): seal_hex = ln.split(":", 1)[1].strip()
        elif not ln.startswith("# SWM-7a Read-Only Subconscious Index"): body.append(ln)
    calc = hashlib.sha256("\n".join(body).strip().encode("utf-8")).hexdigest()
    if seal_hex and calc != seal_hex:
        raise ReadOnlySubconsciousError(f"INDEX INTEGRITY BREACH: {p} got {calc[:8]}, expected {seal_hex[:8]}!")
    return calc[:8]

class WakeTelemetryTracker:
    def __init__(self, episode_id: str, selected_candidates: list, ripcord_limit: float = 0.20, scoped_to_base_dofs: bool = False):
        self.episode_id, self.selected_candidates, self.ripcord_limit, self.scoped_to_base_dofs = episode_id, list(selected_candidates), float(ripcord_limit), bool(scoped_to_base_dofs)
        self.base_steps = self.delta_override_steps = 0
        self.param_deviations, self.base_dofs, self.used_dofs, self.echo_checks = [], set(), set(), []
        self._echo_index_by_name, self.ripcord_triggered, self.ripcord_reason, self.physics_verdict = {}, False, None, "PENDING"

    @staticmethod
    def compute_ast_function_overlap(base_src: str, wake_src: str) -> float:
        bn, wn = [type(n).__name__ for n in ast.walk(ast.parse(base_src))], [type(n).__name__ for n in ast.walk(ast.parse(wake_src))]
        return 1.0 if (not bn and not wn) else round(min(len(bn), len(wn)) / float(max(len(bn), len(wn), 1)), 4)

    def record_param_binding(self, default_params: dict, active_params: dict):
        for k, dv in default_params.items():
            if isinstance(dv, (int, float)) and not isinstance(dv, bool) and k in active_params:
                self.param_deviations.append(min(1.0, abs(float(active_params[k]) - float(dv)) / max(abs(float(dv)), 0.10)))

    def record_step(self, base_cmd: dict, final_cmd: dict, enforce_ripcord: bool = False, scoped_to_base_dofs: bool = None):
        scoped = self.scoped_to_base_dofs if scoped_to_base_dofs is None else bool(scoped_to_base_dofs)
        fe = {k: final_cmd[k] for k in base_cmd if k in final_cmd} if scoped else final_cmd
        self.base_steps += 1
        bk, fk = {k for k, v in base_cmd.items() if abs(v) > 1e-6}, {k for k, v in fe.items() if abs(v) > 1e-6}
        self.base_dofs.update(bk); self.used_dofs.update(fk)
        uk = bk | fk
        diffs = [min(1.0, abs(float(fe.get(k, 0.0)) - float(base_cmd.get(k, 0.0))) / max(abs(float(base_cmd.get(k, 0.0))), 15.0)) for k in uk if abs(float(fe.get(k, 0.0)) - float(base_cmd.get(k, 0.0))) > 1e-4]
        if uk and (sum(diffs) / len(uk)) > 0.05: self.delta_override_steps += 1
        if enforce_ripcord and self.base_steps >= 24:
            s = self.compute_metrics()
            if s["overall_conscious_delta"] > self.ripcord_limit:
                self.ripcord_triggered, self.ripcord_reason = True, f"conscious_delta={s['overall_conscious_delta']:.3f} > {self.ripcord_limit:.2f}"
                raise RipcordAbortException(self.ripcord_reason)

    def record_sensor_echo(self, metric_name: str, measured_val: float, corridor_min: float, corridor_max: float):
        span = max(corridor_max - corridor_min, 1e-4)
        sc = 1.0 if (corridor_min <= measured_val <= corridor_max) else max(0.0, 1.0 - ((corridor_min - measured_val) if measured_val < corridor_min else (measured_val - corridor_max)) / span)
        ent = {"metric": str(metric_name), "measured": round(float(measured_val), 4), "echo_eq": round(float(sc), 4)}
        if metric_name in self._echo_index_by_name: self.echo_checks[self._echo_index_by_name[metric_name]] = ent
        else:
            self._echo_index_by_name[metric_name] = len(self.echo_checks)
            self.echo_checks.append(ent)

    def record_physics_verdict(self, v) -> None:
        if isinstance(v, bool): self.physics_verdict = "PASS" if v else "FAIL"
        elif str(v).upper() in ("PASS", "FAIL", "PENDING"): self.physics_verdict = str(v).upper()

    def compute_metrics(self) -> dict:
        alg_eq = 1.0 - (self.delta_override_steps / max(self.base_steps, 1))
        par_eq = 1.0 - (sum(self.param_deviations) / len(self.param_deviations)) if self.param_deviations else 1.0
        ud = self.base_dofs | self.used_dofs
        top_eq = (len(self.base_dofs & self.used_dofs) / len(ud)) if ud else 1.0
        echo_eq = (sum(x["echo_eq"] for x in self.echo_checks) / len(self.echo_checks)) if self.echo_checks else 1.0
        cd = clamp(1.0 - (0.45 * alg_eq + 0.35 * top_eq + 0.20 * par_eq), 0.0, 1.0)
        verd = "RIPCORD_ABORT_FALSE_POSITIVE" if (self.ripcord_triggered or cd > self.ripcord_limit) else ("EXECUTION_FAILED_NO_WHITELIST_BOOST" if self.physics_verdict == "FAIL" else ("DIRECT_HIT_WHITELIST_BOOST" if cd < 0.05 else "HEALTHY_DELTA_LEARNING_CORRIDOR"))
        return {"episode_id": self.episode_id, "candidates_evaluated": self.selected_candidates, "physics_verdict": self.physics_verdict, "algorithmic_ast_eq": round(alg_eq, 4), "parametric_eq": round(par_eq, 4), "topological_jaccard_eq": round(top_eq, 4), "sensor_echo_eq": round(echo_eq, 4), "overall_conscious_delta": round(cd, 4), "adaptation_verdict": verd, "ripcord_triggered": self.ripcord_triggered, "sensor_echo_details": self.echo_checks}

    def save_yaml(self, rem_dir: str) -> str:
        out_p = pathlib.Path(rem_dir) / f"wake_telemetry_{self.episode_id}.yaml"
        out_p.parent.mkdir(parents=True, exist_ok=True)
        if self.physics_verdict == "PENDING":
            rp = pathlib.Path(rem_dir) / f"mujoco_report_{self.episode_id}.yaml"
            if rp.is_file():
                rt = rp.read_text(encoding="utf-8")
                self.physics_verdict = "FAIL" if 'overall_verdict: "FAIL"' in rt else ("PASS" if 'overall_verdict: "PASS"' in rt else "PENDING")
        pl = self.compute_metrics()
        out_p.write_text("\n".join([f"# SWM-7a Wake Equality Telemetry — {self.episode_id}"] + [f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in pl.items()]) + "\n", encoding="utf-8")
        return str(out_p)

class Servo_PlumbedSpineAndNeck(ReadOnlySubconsciousBlock):
    CLASS_ID, INHERITANCE_LAYER, MOTION_MATURITY, MORPHOLOGY_MATURITY = "Servo_PlumbedSpineAndNeck", "Female", "invariante_multi_move", "kandidat_1_body"
    DEFAULT_PARAMS = {"sagittal_pitch_lean_ref_rad": 0.0, "neck_pitch_bias_nm": -0.58, "enable_arm_preload_ff": True, "arm_preload_ff_scale": 1.0}
    DOF_SIGNATURE = ("spine_sagittal", "spine_lateral", "spine_twist", "neck_rx", "neck_ry", "neck_rz")

    @staticmethod
    def _fallback_arm_preload_ff_nm(q_s: dict) -> float:
        abd = abs(float(q_s.get("sh_L_ry", 0.0))) + abs(float(q_s.get("sh_R_ry", 0.0)))
        arx = max(0.0, -float(q_s.get("sh_L_rx", 0.0)) - 0.025) + max(0.0, -float(q_s.get("sh_R_rx", 0.0)) - 0.025)
        if abd <= 0.55 and arx <= 0.02: return 0.0
        sa = cos_ramp((abd - 0.55) / 1.15)
        elb = max(0.0, float(q_s.get("elbow_L_flex", 0.0)) - 0.12) + max(0.0, float(q_s.get("elbow_R_flex", 0.0)) - 0.12)
        return clamp(6.20 * arx + 1.90 * sa * elb + 0.85 * sa, 0.0, 2.45)

    def compute(self, organism, bal_s, q_s: dict, qd_s: dict, err_x_lat: float, spine_rz_keys: tuple) -> dict:
        p = self._params
        bow = organism.get_anterior_bowstring_nm() if hasattr(organism, "get_anterior_bowstring_nm") else -5.50
        arm_ff = float(p.get("arm_preload_ff_scale", 1.0)) * (organism.compute_upper_limb_sagittal_preload_ff_nm(q_s) if hasattr(organism, "compute_upper_limb_sagittal_preload_ff_nm") else self._fallback_arm_preload_ff_nm(q_s)) if p.get("enable_arm_preload_ff", True) else 0.0
        pw, tw = bal_s.pelvis_omega, bal_s.t1_omega
        return {
            "spine_sagittal": (bow + arm_ff) - 98.0 * (bal_s.t1_pitch_rad - float(p["sagittal_pitch_lean_ref_rad"])) - 40.0 * (bal_s.t1_pitch_rad - bal_s.pelvis_pitch_rad) - 14.0 * tw[0],
            "spine_lateral": -85.0 * bal_s.t1_roll_rad - 12.0 * tw[1] - 18.0 * clamp(err_x_lat, -0.025, 0.025),
            "spine_twist": -28.0 * sum(q_s[k] for k in spine_rz_keys) - 4.5 * (tw[2] - pw[2]),
            "neck_rx": float(p["neck_pitch_bias_nm"]) + 52.0 * (-bal_s.t1_pitch_rad - q_s["neck_rx"]) - 5.0 * qd_s["neck_rx"],
            "neck_ry": 54.0 * (-bal_s.t1_roll_rad - q_s["neck_ry"]) - 5.0 * qd_s["neck_ry"],
            "neck_rz": -30.0 * q_s["neck_rz"] - 3.2 * qd_s["neck_rz"],
        }

    def step_spine(self, organism, bal_s=None, prop_s=None, ctx: dict = None, err_x_lat: float = 0.0) -> dict:
        bal = bal_s if bal_s is not None else organism.get_balance_loss()
        prop = prop_s if prop_s is not None else organism.get_proprioception()
        rzk = ctx["spine_rz_keys"] if (ctx and "spine_rz_keys" in ctx) else tuple(k for k in prop.qpos if k.startswith("sp_") and k.endswith("_rz"))
        return self.compute(organism, bal, prop.qpos, prop.qvel, err_x_lat, rzk)

class Servo_UnipedalSphericalPillar(ReadOnlySubconsciousBlock):
    CLASS_ID, INHERITANCE_LAYER, MOTION_MATURITY, MORPHOLOGY_MATURITY = "Servo_UnipedalSphericalPillar", "Human", "invariante_multi_move", "kandidat_1_body"
    DEFAULT_PARAMS = {"dyn_sagittal_counter_scale": 0.55, "early_codman_latch_weight_frac": 55.0 / 588.6, "nominal_pelvic_hike_rad": 0.024, "anterior_reach_midfoot_trim_m": 0.0}
    DOF_SIGNATURE = ("ankle_st_rx", "ankle_st_ry", "ankle_st_rz", "mtp_st_rx", "knee_st_rx", "hip_st_rx", "hip_st_ry", "hip_st_rz")

    @staticmethod
    def signed_sagittal_pelvic_brace(sw_hip_q: float, sw_hip_cmd: float, w_tot: float = 588.6, dyn_scale: float = 0.55) -> float:
        qe = max(-1.35, sw_hip_q) if sw_hip_q <= 0.0 else (0.0 if sw_hip_q <= 0.075 else min(0.45, sw_hip_q - 0.075))
        tg = (26.5 * (w_tot / 588.6)) * math.sin(qe)
        return -(tg + dyn_scale * (sw_hip_cmd - tg))

    @staticmethod
    def swing_leg_frontal_overhang_ff(pry_rad: float, hip_sw_ry_rad: float, w_leg: float = 122.7231, coeff: float = 0.35) -> float:
        return +coeff * w_leg * math.sin(pry_rad + hip_sw_ry_rad)

    @staticmethod
    def compute_anterior_reach_y_trim(sw_hip_q: float, sw_knee_q: float, max_trim_m: float = 0.010) -> float:
        return 0.0 if (max_trim_m <= 0.0 or sw_hip_q >= -0.45 or sw_knee_q >= 0.68) else float(max_trim_m) * cos_ramp((-0.45 - sw_hip_q) / 0.25) * cos_ramp((0.68 - sw_knee_q) / 0.32)

    def compute_unipedal_pillar(self, st: str, bal_s, q_s: dict, qd_s: dict, cx_st: float, cy_st: float, vx_st: float, vy_st: float, x_goal: float, y_goal: float, pry_ref: float, k0_st: float, tare_prx: float, sw_hip_q: float, sw_hip_rx_cmd: float, sw_hip_ry_cmd: float, state: dict, dt: float, w_tot: float = 588.6, w0: float = 3.2924) -> dict:
        p, sw_s = self._params, w_tot / 588.6
        m_hat, st_sign, sw = (w_tot / 9.81) - 2.0 * (12.51 * sw_s), (-1.0 if st == "R" else 1.0), ("L" if st == "R" else "R")
        yg = float(y_goal)
        mt = float(p.get("anterior_reach_midfoot_trim_m", 0.010))
        if yg <= -0.042 and mt > 0.0: yg += self.compute_anterior_reach_y_trim(sw_hip_q, float(q_s.get(f"knee_{sw}_rx", 1.0)), mt)
        ex, ey = cx_st - x_goal, cy_st - yg
        prx_e, pry, pw = bal_s.pelvis_pitch_rad - tare_prx, bal_s.pelvis_roll_rad, bal_s.pelvis_omega
        _, hy = bal_s.hat_rel_hip_mid_xy
        if abs(ex) < 0.025: state["int_x"] = clamp(state["int_x"] + ex * dt, -0.06, 0.06)
        if abs(ey) < 0.030: state["int_y"] = clamp(state["int_y"] + ey * dt, -0.06, 0.06)
        state["int_prx"] = clamp(state["int_prx"] + prx_e * dt, -0.14, 0.14)
        state["int_pry"] = clamp(state["int_pry"] + (pry - pry_ref) * dt, -0.12, 0.12)
        if state["rz_latched"][st]: state["int_rz"] = clamp(state["int_rz"] + (q_s[f"hip_{st}_rz"] - state["tare_hip_rz"][st]) * dt, -0.08, 0.08)
        xcop = x_goal + 2.35 * (ex + vx_st / w0) + 0.60 * state["int_x"]
        alim = 20.5 * sw_s
        tax = w_tot * (-cy_st) - (500.0 * sw_s) * ey - (185.0 * sw_s) * vy_st - (38.0 * sw_s) * state["int_y"] - 24.0 * qd_s[f"ankle_{st}_rx"]
        s_br = self.signed_sagittal_pelvic_brace(sw_hip_q, sw_hip_rx_cmd, w_tot=w_tot, dyn_scale=float(p["dyn_sagittal_counter_scale"]))
        return {
            f"ankle_{st}_rx": tax, f"ankle_{st}_ry": alim * math.tanh((w_tot * xcop) / alim) - 16.0 * qd_s[f"ankle_{st}_ry"],
            f"ankle_{st}_rz": -62.0 * q_s[f"ankle_{st}_rz"] - 6.5 * qd_s[f"ankle_{st}_rz"],
            f"mtp_{st}_rx": 0.050 * max(0.0, (tax + 2.5 * sw_s) / 0.145) - 45.0 * q_s[f"mtp_{st}_rx"] - 3.5 * qd_s[f"mtp_{st}_rx"],
            f"knee_{st}_rx": (380.0 * sw_s) * (max(k0_st, 0.018) - q_s[f"knee_{st}_rx"]) - 38.0 * qd_s[f"knee_{st}_rx"],
            f"hip_{st}_rx": m_hat * 9.81 * (-hy) + s_br + (210.0 * sw_s) * prx_e + (95.0 * sw_s) * state["int_prx"] + 30.0 * pw[0] - 6.5 * qd_s[f"hip_{st}_rx"],
            f"hip_{st}_ry": -st_sign * (55.9 * sw_s) - sw_hip_ry_cmd + (230.0 * sw_s) * (pry - pry_ref) + (65.0 * sw_s) * state["int_pry"] + 36.0 * pw[1] - 6.5 * qd_s[f"hip_{st}_ry"],
            f"hip_{st}_rz": (-90.0 * (q_s[f"hip_{st}_rz"] - state["tare_hip_rz"][st]) - 28.0 * state["int_rz"] + 18.0 * pw[2] - 7.5 * qd_s[f"hip_{st}_rz"]) if state["rz_latched"][st] else (16.0 * pw[2] - 6.5 * qd_s[f"hip_{st}_rz"]),
        }

    def step_pillar(self, organism, bal_s=None, soles_s=None, prop_s=None, ctx: dict = None, stance_side: str = "R", x_goal: float = None, y_goal: float = -0.042, pry_ref: float = 0.0, k0_st: float = None, sw_cmd: dict = None, blend: float = 1.0, base_cmd: dict = None) -> tuple:
        st, sw = ("R" if stance_side == "R" else "L"), ("L" if stance_side == "R" else "R")
        bal, soles, prop = (bal_s or organism.get_balance_loss()), (soles_s or organism.get_sole_sense()), (prop_s or organism.get_proprioception())
        q, qd, w_tot = prop.qpos, prop.qvel, float(ctx["w_tot"])
        if float(soles.left_n if st == "R" else soles.right_n) < float(self._params["early_codman_latch_weight_frac"]) * w_tot and not ctx["rz_latched"][st]:
            ctx["rz_latched"][st], ctx["tare_hip_rz"][st] = True, float(q[f"hip_{st}_rz"])
        cx_st, cy_st = bal.com_rel_right_xy if st == "R" else bal.com_rel_left_xy
        vx_st, vy_st = ctx["vel_rel"][st]
        xg = (-0.002 if st == "R" else 0.002) if x_goal is None else float(x_goal)
        k0 = float(ctx["neut_leg"][st][1]) if k0_st is None else float(k0_st)
        rsw = sw_cmd if sw_cmd is not None else (base_cmd or {})
        pil = self.compute_unipedal_pillar(st, bal, q, qd, float(cx_st), float(cy_st), float(vx_st), float(vy_st), xg, float(y_goal), float(pry_ref), k0, float(ctx["tare_prx"]), float(q[f"hip_{sw}_rx"]), float(rsw.get(f"hip_{sw}_rx", 0.0)), float(rsw.get(f"hip_{sw}_ry", 0.0)), ctx, float(ctx["dt"]), w_tot, float(ctx["w0"]))
        bp = clamp(blend, 0.0, 1.0)
        psub = {k: bp * v for k, v in pil.items()}
        if base_cmd is not None:
            m = dict(base_cmd)
            for k, v in pil.items(): m[k] = ((1.0 - bp) * float(base_cmd.get(k, 0.0)) + bp * v) if bp < 1.0 else v
            return m, psub
        return pil, psub

class Servo_BilateralArmBalanceOutrigger(ReadOnlySubconsciousBlock):
    CLASS_ID, INHERITANCE_LAYER, MOTION_MATURITY, MORPHOLOGY_MATURITY = "Servo_BilateralArmBalanceOutrigger", "Human", "invariante_multi_move", "kandidat_1_body"
    ACTIVE_ARM_DOFS = ("clav_L_ry", "clav_R_ry", "sh_L_ry", "sh_R_ry", "sh_L_rx", "sh_R_rx", "elbow_L_flex", "elbow_R_flex")
    PASSIVE_OMITTED_ARM_DOFS = ("clav_L_rz", "clav_R_rz", "sh_L_rz", "sh_R_rz", "forearm_L_twist", "forearm_R_twist", "wrist_L_rx", "wrist_R_rx", "wrist_L_ry", "wrist_R_ry")
    DOF_SIGNATURE = ACTIVE_ARM_DOFS
    _NEUT_DEFAULTS = {"clav_L_ry": 0.175, "clav_R_ry": -0.070, "sh_L_ry": -0.198, "sh_R_ry": 0.100, "sh_L_rx": 0.002, "sh_R_rx": 0.011, "elbow_L_flex": 0.106, "elbow_R_flex": 0.101}
    DEFAULT_PARAMS = {
        "pole_mode": "unipedal", "target_abduction_rad": 1.12, "scapular_pitch_rx_rad": -0.085, "elbow_flex_rad": 0.25,
        "clav_girdle_ff_ratio": 0.18, "shoulder_kp": 18.0, "clav_kp": 16.0, "scapular_rx_kp": 12.0, "elbow_kp": 9.5,
        "load_frac_start": 0.86, "load_frac_full": 0.96, "return_touch_stow_gate_n": 16.0,
        "left_stance_protective_boost": 0.06, "right_arm_vernier_lead_scale": 1.06,
        "rise_duration_s": 1.05, "stow_duration_s": 1.45, "seesaw_vernier_gain": 1.0, "anterior_pitch_trim_nm": 0.0,
    }

    def _validate_params(self, merged: dict) -> None:
        if merged.get("pole_mode") not in ("unipedal", "2d_diagonal_pole"): raise ValueError(f"Unsupported pole_mode={merged.get('pole_mode')!r}")
        mkp = max(float(merged[k]) for k in ("shoulder_kp", "clav_kp", "scapular_rx_kp", "elbow_kp"))
        if mkp > BIOLOGICAL_ROT_IMPEDANCE_MAX_NM_PER_RAD: raise ValueError(f"D2-NO-GO VIOLATION: Arm Kp ({mkp:.1f}) > 58.0!")
        if float(merged["clav_girdle_ff_ratio"]) >= 0.50: raise ValueError("D2-NO-GO VIOLATION: clav_girdle_ff_ratio >= 0.50!")
        if merged.get("pole_mode") == "unipedal" and float(merged["load_frac_start"]) < 0.60: raise ValueError("D2-NO-GO VIOLATION: load_frac_start < 0.60!")

    def reset_state(self, state: dict, q_now: dict = None) -> dict:
        q0 = {k: float(q_now[k]) for k in self.ACTIVE_ARM_DOFS if q_now and k in q_now}
        b = {"p0_tared": bool(q0), "q_p0": q0, "hat_xy_p0": (0.0, 0.0), "prev_hat_xy": None, "vhat_xy_filt": (0.0, 0.0), "w_arm": 0.0, "active_stance_side": "R", "in_return_stow_latched": False, "last_phase_key": ""}
        if state is not None: state["arm_outrigger"] = b
        return b

    @staticmethod
    def filter_relaxed_zones(relaxed) -> list:
        if not relaxed: return ["wrists_forearms"]
        out = [z for z in relaxed if z not in ("arms", "arm_L", "arm_R", "shoulders")]
        return out if "wrists_forearms" in out else out + ["wrists_forearms"]

    @staticmethod
    def _classify_mode(phase_str: str, soles_s, w_tot: float) -> str:
        low = (phase_str or "").lower()
        if "reset" in low or low.startswith(("p0", "p5")) or "final_neutral" in low or "final_barefoot" in low: return "reset"
        if any(t in low for t in ("lift", "hold", "circle", "brush", "poise")): return "hold"
        if any(t in low for t in ("return", "hover_align", "first_touch", "descent")): return "return"
        if "shift" in low or "unweight" in low: return "shift"
        return "hold" if abs(float(soles_s.right_n) - float(soles_s.left_n)) > 0.35 * w_tot else "reset"

    def _emit_8dof(self, q_s, qd_s, q0, w_env, gain_env, ff_weight, stow_kd, scale_w, abd_tgt, rx_tgt, elb_tgt, delta_rx, d_ry_L, d_ry_R, anch_L, kp_rx, rx_anch_L, ant_trim) -> dict:
        p, sh_g, cr = self._params, 7.16 * scale_w, float(self._params["clav_girdle_ff_ratio"])
        ff_rx, ff_el, out = w_env * (-0.30 * scale_w), w_env * (0.65 * scale_w), {}
        for side, sgn, kda, dry, rxa in (("L", -1.0, anch_L, d_ry_L, rx_anch_L), ("R", 1.0, 1.00, d_ry_R, 1.00)):
            kc, kry, krx, kel = f"clav_{side}_ry", f"sh_{side}_ry", f"sh_{side}_rx", f"elbow_{side}_flex"
            q0c, q0ry, q0rx, q0el = q0.get(kc, self._NEUT_DEFAULTS[kc]), q0.get(kry, self._NEUT_DEFAULTS[kry]), q0.get(krx, self._NEUT_DEFAULTS[krx]), q0.get(kel, self._NEUT_DEFAULTS[kel])
            try_v, trx_v, tel_v = (1.0 - w_env) * q0ry + w_env * (sgn * abd_tgt) + dry, (1.0 - w_env) * q0rx + w_env * rx_tgt + delta_rx, (1.0 - w_env) * q0el + w_env * elb_tgt
            ff_ry = ff_weight * sh_g * math.sin(try_v)
            out[kc] = clamp(cr * ff_ry + gain_env * float(p["clav_kp"]) * (q0c - float(q_s.get(kc, q0c))) - gain_env * 2.2 * stow_kd * kda * float(qd_s.get(kc, 0.0)), -35.0, 35.0)
            out[kry] = clamp(ff_ry + gain_env * float(p["shoulder_kp"]) * (try_v - float(q_s.get(kry, q0ry))) - gain_env * 2.7 * stow_kd * kda * float(qd_s.get(kry, 0.0)), -45.0, 45.0)
            raw_rx = ff_rx + gain_env * kp_rx * (trx_v - float(q_s.get(krx, q0rx))) - gain_env * 1.8 * stow_kd * rxa * float(qd_s.get(krx, 0.0))
            out[krx] = clamp(clamp(raw_rx, -45.0, 45.0) + ant_trim, -45.0, 45.0) if abs(ant_trim) > 1e-9 else clamp(raw_rx, -45.0, 45.0)
            out[kel] = clamp(ff_el + gain_env * float(p["elbow_kp"]) * (tel_v - float(q_s.get(kel, q0el))) - gain_env * 1.4 * stow_kd * kda * float(qd_s.get(kel, 0.0)), -40.0, 40.0)
        return out

    def compute(self, organism, bal_s, soles_s, q_s: dict, qd_s: dict, stance_side: str = "R", phase: str = "hold", state: dict = None, dt: float = 0.001, u_ref: float = None, env_pole: float = None, err_x: float = None, ev_x: float = 0.0, ev_y: float = 0.0, is_stowing_override: bool = None, anterior_pitch_trim_nm: float = None):
        if state is None: state = {}
        st_b, p = state.get("arm_outrigger") or self.reset_state(state, q_s), self._params
        w_tot = float(state.get("w_tot", max(soles_s.total_n, 588.6)))
        scale_w = w_tot / 588.6
        hx, hy = float(bal_s.hat_rel_hip_mid_xy[0]), float(bal_s.hat_rel_hip_mid_xy[1])
        if st_b["prev_hat_xy"] is None: st_b["prev_hat_xy"] = (hx, hy)
        av = clamp(dt / (0.035 + dt), 0.01, 0.50)
        idt = 1.0 / max(dt, 1e-4)
        st_b["vhat_xy_filt"] = ((1.0 - av) * st_b["vhat_xy_filt"][0] + av * (hx - st_b["prev_hat_xy"][0]) * idt, (1.0 - av) * st_b["vhat_xy_filt"][1] + av * (hy - st_b["prev_hat_xy"][1]) * idt)
        st_b["prev_hat_xy"] = (hx, hy)
        ant_trim = float(p["anterior_pitch_trim_nm"]) if anterior_pitch_trim_nm is None else float(anterior_pitch_trim_nm)

        if p.get("pole_mode") == "2d_diagonal_pole" or u_ref is not None:
            uv, w = (0.0 if u_ref is None else float(u_ref)), clamp(0.0 if env_pole is None else float(env_pole), 0.0, 1.0)
            st_b["w_arm"] = w
            if w <= 1e-4:
                if float(soles_s.left_n) > 200.0 * scale_w and float(soles_s.right_n) > 200.0 * scale_w:
                    for k in self.ACTIVE_ARM_DOFS:
                        if k in q_s: st_b["q_p0"][k] = 0.92 * st_b["q_p0"].get(k, float(q_s[k])) + 0.08 * float(q_s[k])
                    st_b["hat_xy_p0"] = (hx, hy) if not st_b["p0_tared"] else (0.95 * st_b["hat_xy_p0"][0] + 0.05 * hx, 0.95 * st_b["hat_xy_p0"][1] + 0.05 * hy)
                    st_b["p0_tared"] = True
                return {}, ()
            stow = bool(is_stowing_override)
            hdx, hdy = hx - st_b["hat_xy_p0"][0], hy - st_b["hat_xy_p0"][1]
            ex = float(bal_s.com_rel_midfoot_xy[0]) if err_x is None else float(err_x)
            dry = w * clamp(1.35 * ex + 0.45 * float(ev_x) + 0.95 * hdx + 0.25 * st_b["vhat_xy_filt"][0], -0.14, 0.14)
            drx = w * clamp(-1.30 * hdy - 0.35 * float(ev_y) - 0.20 * st_b["vhat_xy_filt"][1], -0.08, 0.09)
            return self._emit_8dof(q_s, qd_s, st_b["q_p0"], w, w * (0.28 + 0.72 * w), w * (0.68 + 0.32 * w) if stow else w, 1.35 if stow else 1.00, scale_w, 0.72 + 0.22 * uv * uv, -0.095 + 0.035 * uv, 0.26, drx, 0.94 * dry, 1.06 * dry, 1.05, 12.5, 1.00, ant_trim), ("arm_L", "arm_R", "shoulders")

        if phase != st_b["last_phase_key"]:
            lp = (phase or "").lower()
            if "return" not in lp and "hover_align" not in lp: st_b["in_return_stow_latched"] = False
            st_b["last_phase_key"] = str(phase)
        mode = self._classify_mode(str(phase), soles_s, w_tot)
        if stance_side in ("R", "L"): st_b["active_stance_side"] = stance_side
        elif abs(float(soles_s.right_n) - float(soles_s.left_n)) > 35.0: st_b["active_stance_side"] = "R" if float(soles_s.right_n) > float(soles_s.left_n) else "L"
        st_s = st_b["active_stance_side"]
        if mode == "reset" and float(soles_s.left_n) > 220.0 * scale_w and float(soles_s.right_n) > 220.0 * scale_w:
            for k in self.ACTIVE_ARM_DOFS:
                if k in q_s: st_b["q_p0"][k] = 0.92 * st_b["q_p0"].get(k, float(q_s[k])) + 0.08 * float(q_s[k])
            st_b["hat_xy_p0"] = (hx, hy) if not st_b["p0_tared"] else (0.95 * st_b["hat_xy_p0"][0] + 0.05 * hx, 0.95 * st_b["hat_xy_p0"][1] + 0.05 * hy)
            st_b["p0_tared"] = True
        st_n, sw_n = (float(soles_s.right_n), float(soles_s.left_n)) if st_s == "R" else (float(soles_s.left_n), float(soles_s.right_n))
        lf, fs, fsp = st_n / max(w_tot, 100.0), float(p["load_frac_start"]), max(float(p["load_frac_full"]) - float(p["load_frac_start"]), 0.05)
        stow = False
        if mode == "reset": wg, stow = 0.0, (st_b["w_arm"] > 1e-3)
        elif mode == "shift": wg = cos_ramp((lf - fs) / fsp)
        elif mode == "hold": wg = 1.0
        else:
            if sw_n >= float(p["return_touch_stow_gate_n"]): st_b["in_return_stow_latched"] = True
            stow = st_b["in_return_stow_latched"]
            wg = cos_ramp((lf - fs) / fsp) if stow else 1.0
        sr = dt / (max(float(p["rise_duration_s"]), 0.25) if wg > st_b["w_arm"] else max(float(p["stow_duration_s"]), 0.35))
        st_b["w_arm"] = min(wg, st_b["w_arm"] + sr) if wg > st_b["w_arm"] else max(wg, st_b["w_arm"] - sr)
        ws = cos_ramp(st_b["w_arm"])
        if ws <= 1e-3: return {}, ()
        lb = 1.0 + (float(p["left_stance_protective_boost"]) if st_s == "L" else 0.0)
        cx_st = float(bal_s.com_rel_right_xy[0]) if st_s == "R" else float(bal_s.com_rel_left_xy[0])
        vx, vy = float(bal_s.com_vel_xy[0]), float(bal_s.com_vel_xy[1])
        hdx, hdy = hx - st_b["hat_xy_p0"][0], hy - st_b["hat_xy_p0"][1]
        dry = ws * clamp(float(p["seesaw_vernier_gain"]) * lb * (1.60 * cx_st + 0.55 * vx + 1.20 * hdx + 0.30 * st_b["vhat_xy_filt"][0]), -0.16, 0.16)
        rl = float(p["right_arm_vernier_lead_scale"])
        drx = ws * clamp(0.025 - 1.60 * hdy - 0.45 * vy, -0.08, 0.10)
        abd_t = float(p["target_abduction_rad"]) * (1.0 + 0.02 * (lb - 1.0) / 0.06 if lb > 1.0 else 1.0)
        return self._emit_8dof(q_s, qd_s, st_b["q_p0"], ws, 0.22 + 0.78 * ws, max(ws, 0.35 * math.sqrt(ws)) if stow else ws, 1.38 if stow else 1.00, scale_w, abd_t, float(p["scapular_pitch_rx_rad"]), float(p["elbow_flex_rad"]), drx, dry * (2.0 - rl), dry * rl, 1.06, float(p["scapular_rx_kp"]), 1.06, ant_trim), ("arm_L", "arm_R", "shoulders")

    def step_outrigger(self, organism, ctx: dict, stance_side: str = "R", phase: str = "hold", base_cmd: dict = None, relaxed_zones: list = None, **kw) -> tuple:
        prop = organism.get_proprioception()
        arm_cmd, _ = self.compute(organism, organism.get_balance_loss(), organism.get_sole_sense(), prop.qpos, prop.qvel, stance_side=stance_side, phase=phase, state=ctx, dt=ctx["dt"], **kw)
        out_cmd = dict(base_cmd) if base_cmd is not None else {}
        rel = merge_arm_outrigger_cmd(out_cmd, list(relaxed_zones or []), arm_cmd)
        return out_cmd, rel, arm_cmd
