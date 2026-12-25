# -*- coding: utf-8 -*-
"""wake_runtime.py v1.2.0 — Biological 3-Clock, Ia-Spindle FOH, Vigilance Boost & Agonist-Antagonist Muscle Runtime (W0).

Implements SWM Biological Real-Time Execution Law (v1.1 upgrades from W0 A/B forensics):
  - Clock 0 (Physics & Agonist-Antagonist Hill Muscle Pair, ~1000 Hz / dt_phys):
      Unforgiving continuous MuJoCo arrow of time + dual flexor/extensor activation dynamics per DOF
      (tau_act = 20 ms contraction, tau_deact = 45 ms relaxation; net torque tau = m_pos - m_neg).
      Allows immediate 20 ms antagonist braking across zero-crossings with natural transient co-contraction,
      while physically forbidding instantaneous 1 -> 0 -> 1 torque flips.
  - Clock 1 (Spinal & Subconscious Bus, default 200 Hz / 5 ms + Ia-Spindle First-Order Hold):
      Samples real MuJoCo sensors strictly at 200 Hz (0% sensor reads between 5 ms ticks!).
      Between 5 ms afferent impulses, Ia-spindle & vestibular velocity receptors provide causal linear
      kinematic continuity (q(t) = q_0 + qvel_0 * dt_since; com(t) = com_0 + v_200hz * dt_since),
      eliminating stroboscopic finite-difference velocity spikes in Read-Only subconscious blocks while
      keeping normal contact forces on strict 200 Hz ZOH.
  - Clock 2 (Conscious Attention Loop, dynamic 1.0 .. 24.0 Hz):
      Variable cortical attention span; conscious setpoint rates scale relativistically with f_att.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import importlib
import inspect
import json
import math
import pathlib
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

try:
    import numpy as _np
except Exception:
    _np = None

CANONICAL_40_ACTUATORS: Tuple[str, ...] = (
    "hip_L_rx", "hip_L_ry", "hip_L_rz", "knee_L_rx", "ankle_L_rx", "ankle_L_ry", "ankle_L_rz", "mtp_L_rx",
    "hip_R_rx", "hip_R_ry", "hip_R_rz", "knee_R_rx", "ankle_R_rx", "ankle_R_ry", "ankle_R_rz", "mtp_R_rx",
    "spine_sagittal", "spine_lateral", "spine_twist", "neck_rx", "neck_ry", "neck_rz",
    "clav_L_rz", "clav_L_ry", "sh_L_rx", "sh_L_ry", "sh_L_rz", "elbow_L_flex", "forearm_L_twist", "wrist_L_rx", "wrist_L_ry",
    "clav_R_rz", "clav_R_ry", "sh_R_rx", "sh_R_ry", "sh_R_rz", "elbow_R_flex", "forearm_R_twist", "wrist_R_rx", "wrist_R_ry",
)
CANONICAL_40_SET = frozenset(CANONICAL_40_ACTUATORS)


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _as_like_vec2(orig: Any, x: float, y: float) -> Any:
    if _np is not None and hasattr(orig, "dtype") and hasattr(orig, "shape"):
        return _np.array([x, y], dtype=orig.dtype)
    if isinstance(orig, tuple):
        return (x, y)
    return [x, y]


class _SpinalBalanceFOHProxy:
    """Causal 200 Hz Ia/vestibular First-Order Hold view over BalanceSense (0% intermediate sensor reads)."""

    def __init__(self, base_bal: Any, dt_since: float, vel_map: Dict[str, Any]):
        object.__setattr__(self, "_b", base_bal)
        object.__setattr__(self, "head_pitch_rad", float(base_bal.head_pitch_rad) + dt_since * vel_map["head_pitch"])
        object.__setattr__(self, "head_roll_rad", float(base_bal.head_roll_rad) + dt_since * vel_map["head_roll"])
        object.__setattr__(self, "pelvis_pitch_rad", float(base_bal.pelvis_pitch_rad) + dt_since * vel_map["pelvis_pitch"])
        object.__setattr__(self, "pelvis_roll_rad", float(base_bal.pelvis_roll_rad) + dt_since * vel_map["pelvis_roll"])
        object.__setattr__(self, "t1_pitch_rad", float(base_bal.t1_pitch_rad) + dt_since * vel_map["t1_pitch"])
        object.__setattr__(self, "t1_roll_rad", float(base_bal.t1_roll_rad) + dt_since * vel_map["t1_roll"])

        cm0 = vel_map["cm0"]
        cl0 = vel_map["cl0"]
        cr0 = vel_map["cr0"]
        hh0 = vel_map["hh0"]
        object.__setattr__(self, "com_rel_midfoot_xy", _as_like_vec2(base_bal.com_rel_midfoot_xy, cm0[0] + dt_since * vel_map["v_cm"][0], cm0[1] + dt_since * vel_map["v_cm"][1]))
        object.__setattr__(self, "com_rel_left_xy", _as_like_vec2(base_bal.com_rel_left_xy, cl0[0] + dt_since * vel_map["v_cl"][0], cl0[1] + dt_since * vel_map["v_cl"][1]))
        object.__setattr__(self, "com_rel_right_xy", _as_like_vec2(base_bal.com_rel_right_xy, cr0[0] + dt_since * vel_map["v_cr"][0], cr0[1] + dt_since * vel_map["v_cr"][1]))
        object.__setattr__(self, "hat_rel_hip_mid_xy", _as_like_vec2(base_bal.hat_rel_hip_mid_xy, hh0[0] + dt_since * vel_map["v_hh"][0], hh0[1] + dt_since * vel_map["v_hh"][1]))

    def __getattr__(self, name: str) -> Any:
        return getattr(self._b, name)


class _SpinalProprioFOHProxy:
    """Causal 200 Hz Ia-spindle First-Order Hold view over ProprioSense (contact clearances remain strict 200 Hz ZOH)."""

    def __init__(self, base_prop: Any, dt_since: float, q0: Dict[str, float], qd0: Dict[str, float], p_map: Dict[str, Any]):
        object.__setattr__(self, "_p", base_prop)
        object.__setattr__(self, "qpos", {k: q0[k] + dt_since * qd0.get(k, 0.0) for k in q0})
        object.__setattr__(self, "qvel", qd0)
        lr0, rl0 = p_map["lr0"], p_map["rl0"]
        object.__setattr__(self, "left_rel_right_xy_m", _as_like_vec2(base_prop.left_rel_right_xy_m, lr0[0] + dt_since * p_map["v_lr"][0], lr0[1] + dt_since * p_map["v_lr"][1]))
        object.__setattr__(self, "right_rel_left_xy_m", _as_like_vec2(base_prop.right_rel_left_xy_m, rl0[0] + dt_since * p_map["v_rl"][0], rl0[1] + dt_since * p_map["v_rl"][1]))

    def __getattr__(self, name: str) -> Any:
        return getattr(self._p, name)


@dataclass
class BioRuntimeConfig:
    """Configuration for the 3-Clock Biological Runtime v1.2.0 (legacy_1000hz vs bio_3clock)."""
    mode: str = "bio_3clock"  # "bio_3clock" | "legacy_1000hz"
    subconscious_hz: float = 200.0
    default_attention_hz: float = 2.0
    min_attention_hz: float = 1.0
    max_attention_hz: float = 24.0
    tau_act_s: float = 0.020
    tau_deact_s: float = 0.045
    spinal_foh_enabled: bool = True
    dual_antagonist_enabled: bool = True
    max_rotational_kp: float = 58.0
    max_torque_abs_nm: float = 140.0
    max_spindle_q_rate_rad_s: float = 3.20
    max_spindle_kp_rate_s: float = 90.0
    max_conscious_ff_rate_nm_s: float = 220.0
    vigilance_boost_enabled: bool = True
    vigilance_threshold: float = 0.55
    vigilance_tau_up_s: float = 0.020
    vigilance_tau_down_s: float = 0.450

    def validate(self) -> None:
        if self.mode not in ("bio_3clock", "legacy_1000hz"):
            raise ValueError(f"Unsupported runtime mode: {self.mode}")
        if self.subconscious_hz <= 0.0:
            raise ValueError("subconscious_hz must be > 0")
        if not (0.5 <= self.min_attention_hz <= self.default_attention_hz <= self.max_attention_hz <= 60.0):
            raise ValueError("Invalid attention Hz corridor")
        if not (0.0 <= self.vigilance_threshold < 1.0):
            raise ValueError("vigilance_threshold must be in [0.0, 1.0)")
        if self.vigilance_tau_up_s < 0.0 or self.vigilance_tau_down_s < 0.0:
            raise ValueError("vigilance tau time constants must be >= 0")


@dataclass
class ConsciousSpindleTarget:
    """Alpha-gamma muscle-spindle setpoint updated at f_att (Clock 2), damped at f_sub (Clock 1)."""
    q_des: float
    kp: float = 24.0
    kd: float = 2.5
    ff_nm: float = 0.0


@dataclass
class CorticalObservation:
    """Ego-only sensor snapshot delivered once per conscious attention cycle (0% world coordinates)."""
    sim_t: float
    dt_att: float
    attention_hz: float
    attention_focus_gamma: float
    balance: Any
    soles: Any
    proprio: Any
    body_schema: Dict[str, Any]
    subconscious_phase: str
    subconscious_done: bool
    base_attention_hz: float = 2.0
    vigilance_level: float = 0.0
    boundary_stress: float = 0.0
    boundary_channels: Dict[str, float] = field(default_factory=dict)


class BioNerveMuscleBridge:
    """Core 3-Clock scheduler, Ia-Spindle FOH, Agonist-Antagonist Hill muscles, and Track-5 flight recorder."""

    def __init__(self, real_me: Any, real_tl: Any, config: Optional[BioRuntimeConfig] = None, dt_phys: float = 0.001, ctx_ref: Optional[Dict[str, Any]] = None):
        self.cfg = config or BioRuntimeConfig()
        self.cfg.validate()
        self.real_me = real_me
        self.real_tl = real_tl
        self.ctx_ref = ctx_ref
        self.dt_phys = float(dt_phys) if dt_phys > 0.0 else 0.001
        self.phys_hz = round(1.0 / self.dt_phys, 2)

        self.is_bio = self.cfg.mode == "bio_3clock"
        self.sub_stride = max(1, int(round(1.0 / (self.cfg.subconscious_hz * self.dt_phys)))) if self.is_bio else 1
        self.dt_sub = self.sub_stride * self.dt_phys
        self.effective_sub_hz = round(1.0 / self.dt_sub, 2)

        self._bus_ref: Optional[Any] = None
        self.base_attention_hz = _clamp(self.cfg.default_attention_hz, self.cfg.min_attention_hz, self.cfg.max_attention_hz)
        self.attention_hz = self.base_attention_hz
        self.vigilance_level: float = 0.0
        self.boundary_stress: float = 0.0
        self.boundary_channels: Dict[str, float] = {
            "ankle_rom": 0.0,
            "slip": 0.0,
            "strain": 0.0,
            "vestibular": 0.0,
            "pillar_handover": 0.0,
        }
        self.next_att_t = 0.0
        self.last_att_t = 0.0
        self.cum_attention_cycles = 0

        # Latched spinal sensors & 200 Hz FOH chord-velocity state (Clock 1)
        self._step_idx = 0
        self._last_sub_step_idx = 0
        self._in_sub_tick = True
        self._latched_bal = None
        self._latched_soles = None
        self._latched_prop = None
        self._latched_q0: Dict[str, float] = {}
        self._latched_qd0: Dict[str, float] = {}
        self._bal_foh_map: Dict[str, Any] = {}
        self._prop_foh_map: Dict[str, Any] = {}

        # Neural & Dual Agonist-Antagonist Muscular state across all 40 canonical actuators
        self._muscle_initialized = False
        self.raw_cmd_nm: Dict[str, float] = {k: 0.0 for k in CANONICAL_40_ACTUATORS}
        self.prev_raw_cmd_nm: Dict[str, float] = {k: 0.0 for k in CANONICAL_40_ACTUATORS}
        self.prev_raw_d_sign: Dict[str, int] = {k: 0 for k in CANONICAL_40_ACTUATORS}

        self.latched_neural_nm: Dict[str, float] = {k: 0.0 for k in CANONICAL_40_ACTUATORS}
        self.muscle_pos_nm: Dict[str, float] = {k: 0.0 for k in CANONICAL_40_ACTUATORS}
        self.muscle_neg_nm: Dict[str, float] = {k: 0.0 for k in CANONICAL_40_ACTUATORS}
        self.muscle_actual_nm: Dict[str, float] = {k: 0.0 for k in CANONICAL_40_ACTUATORS}
        self.prev_muscle_nm: Dict[str, float] = {k: 0.0 for k in CANONICAL_40_ACTUATORS}
        self.prev_muscle_d_sign: Dict[str, int] = {k: 0 for k in CANONICAL_40_ACTUATORS}

        self.last_phase: str = "init"
        self.last_expected_soles: Any = None
        self.last_relaxed_zones: Any = None
        self.last_pure_sub_cmd: Dict[str, float] = {}
        self.last_active_blocks: List[str] = ["subconscious_auto"]
        self.last_region_source: Dict[str, str] = {
            "axial": "subconscious", "leg_L": "subconscious", "leg_R": "subconscious", "arms": "subconscious"
        }
        self.last_gate_diag: Dict[str, Any] = {}

        self._filt_spindles: Dict[str, ConsciousSpindleTarget] = {}
        self._filt_conscious_delta_nm: Dict[str, float] = {}

        self._reset_frame_window()
        self.ep_stats = {
            "total_phys_steps": 0,
            "total_sub_ticks": 0,
            "total_att_ticks": 0,
            "max_raw_slew_nm_per_s": 0.0,
            "max_muscle_slew_nm_per_s": 0.0,
            "total_raw_sign_flips": 0,
            "total_muscle_sign_flips": 0,
            "peak_nerve_muscle_lag_nm": 0.0,
            "peak_lag_joint": "none",
            "peak_antagonist_cocontraction_nm": 0.0,
            "sum_l1_cmd_nm_s": 0.0,
            "sum_l1_muscle_nm_s": 0.0,
            "attention_hz_min": self.attention_hz,
            "attention_hz_max": self.attention_hz,
            "peak_vigilance_level": 0.0,
            "peak_boundary_stress": 0.0,
            "peak_boundary_channel": "none",
            "peak_boundary_channels": {
                "ankle_rom": 0.0,
                "slip": 0.0,
                "strain": 0.0,
                "vestibular": 0.0,
                "pillar_handover": 0.0,
            },
        }
        self.last_track_5_record: Dict[str, Any] = {}
        self.last_track_4_record: Optional[Dict[str, Any]] = None

    def _reset_frame_window(self) -> None:
        self._win_steps = 0
        self._win_sub_ticks = 0
        self._win_att_ticks = 0
        self._win_raw_peak_slew = 0.0
        self._win_mus_peak_slew = 0.0
        self._win_raw_flips = 0
        self._win_mus_flips = 0
        self._win_peak_lag_nm = 0.0
        self._win_peak_lag_joint = "none"
        self._win_peak_cocontraction_nm = 0.0

    def set_attention_hz(self, hz: float) -> float:
        self.base_attention_hz = _clamp(float(hz), self.cfg.min_attention_hz, self.cfg.max_attention_hz)
        prev_hz = self.attention_hz
        eff_hz = _clamp(
            max(
                self.base_attention_hz,
                self.base_attention_hz + self.vigilance_level * (self.cfg.max_attention_hz - self.base_attention_hz),
            ),
            self.cfg.min_attention_hz,
            self.cfg.max_attention_hz,
        )
        self.attention_hz = eff_hz
        if self._step_idx == 0 and self.cum_attention_cycles == 0:
            self.ep_stats["attention_hz_min"] = self.attention_hz
            self.ep_stats["attention_hz_max"] = self.attention_hz
        else:
            self.ep_stats["attention_hz_min"] = min(self.ep_stats["attention_hz_min"], self.attention_hz)
            self.ep_stats["attention_hz_max"] = max(self.ep_stats["attention_hz_max"], self.attention_hz)
        if self.cum_attention_cycles > 0 and eff_hz > prev_hz + 1e-9:
            sim_t = self._step_idx * self.dt_phys
            refractory_t = self.last_att_t + (1.0 / self.cfg.max_attention_hz)
            wake_t = max(sim_t + self.dt_sub, self.last_att_t + (1.0 / eff_hz), refractory_t)
            self.next_att_t = min(self.next_att_t, wake_t)
        return self.base_attention_hz

    def compute_boundary_channels(self, bal: Any, soles: Any, prop: Any) -> Tuple[Dict[str, float], float]:
        """Computes 5 normalized ego boundary channels (>= 0.0) and scalar boundary_stress (0% world coordinates)."""
        q = getattr(prop, "qpos", {}) or {}
        ankle_rom = max(
            abs(float(q.get("ankle_L_ry", 0.0))) / 0.36,
            abs(float(q.get("ankle_R_ry", 0.0))) / 0.36,
            abs(float(q.get("ankle_L_rx", 0.0))) / 0.48,
            abs(float(q.get("ankle_R_rx", 0.0))) / 0.48,
        )
        slip = max(0.0, float(getattr(soles, "peak_slip_ratio", 0.0)) / 0.88)
        strain = max(0.0, float(getattr(prop, "peak_strain", 0.0)) / 0.85)
        vestibular = max(
            abs(float(getattr(bal, "head_pitch_rad", 0.0))),
            abs(float(getattr(bal, "head_roll_rad", 0.0))),
            abs(float(getattr(bal, "pelvis_pitch_rad", 0.0))),
            abs(float(getattr(bal, "pelvis_roll_rad", 0.0))),
        ) / 0.16

        pillar_handover = 0.0
        po = getattr(self._bus_ref, "pillar_override", None) if self._bus_ref is not None else None
        if po is not None:
            st = "R" if po.get("stance_side", "R") == "R" else "L"
            fn_st = float(getattr(soles, "right_n", 0.0)) if st == "R" else float(getattr(soles, "left_n", 0.0))
            fn_sw = float(getattr(soles, "left_n", 0.0)) if st == "R" else float(getattr(soles, "right_n", 0.0))
            if fn_sw >= 22.0:
                w_tot = 588.6
                if isinstance(self.ctx_ref, dict) and "w_tot" in self.ctx_ref:
                    w_tot = float(self.ctx_ref["w_tot"])
                elif self._bus_ref is not None and isinstance(getattr(self._bus_ref, "ctx", None), dict) and "w_tot" in self._bus_ref.ctx:
                    w_tot = float(self._bus_ref.ctx["w_tot"])
                elif hasattr(soles, "total_n") and float(soles.total_n) > 0.0:
                    w_tot = float(soles.total_n)
                pillar_handover = _clamp((0.90 - fn_st / max(200.0, w_tot)) / 0.35, 0.0, 1.0)

        channels = {
            "ankle_rom": float(ankle_rom),
            "slip": float(slip),
            "strain": float(strain),
            "vestibular": float(vestibular),
            "pillar_handover": float(pillar_handover),
        }
        return channels, max(channels.values())

    def _update_vigilance_clock1(self, sim_t: float) -> None:
        """Clock-1 (200 Hz) asymmetric boundary vigilance filter modulating Clock-2 effective attention_hz."""
        channels, stress = self.compute_boundary_channels(self._latched_bal, self._latched_soles, self._latched_prop)
        self.boundary_channels = channels
        self.boundary_stress = stress

        if self.cfg.vigilance_boost_enabled:
            denom = max(0.05, 1.0 - float(self.cfg.vigilance_threshold))
            raw_drive = _clamp((stress - float(self.cfg.vigilance_threshold)) / denom, 0.0, 1.0)
            tau = float(self.cfg.vigilance_tau_up_s) if raw_drive > self.vigilance_level else float(self.cfg.vigilance_tau_down_s)
            alpha = (self.dt_sub / (tau + self.dt_sub)) if tau > 0.0 else 1.0
            self.vigilance_level = _clamp(self.vigilance_level + alpha * (raw_drive - self.vigilance_level), 0.0, 1.0)
            if raw_drive == 0.0 and self.vigilance_level < 1e-6:
                self.vigilance_level = 0.0
        else:
            self.vigilance_level = 0.0

        top_ch = max(channels.items(), key=lambda kv: kv[1])[0] if stress > 0.0 else "none"
        if self.vigilance_level > self.ep_stats["peak_vigilance_level"]:
            self.ep_stats["peak_vigilance_level"] = self.vigilance_level
        if stress > self.ep_stats["peak_boundary_stress"]:
            self.ep_stats["peak_boundary_stress"] = stress
            self.ep_stats["peak_boundary_channel"] = top_ch
        for ck, cv in channels.items():
            if cv > self.ep_stats["peak_boundary_channels"].get(ck, 0.0):
                self.ep_stats["peak_boundary_channels"][ck] = cv

        prev_hz = self.attention_hz
        eff_hz = _clamp(
            max(
                self.base_attention_hz,
                self.base_attention_hz + self.vigilance_level * (self.cfg.max_attention_hz - self.base_attention_hz),
            ),
            self.cfg.min_attention_hz,
            self.cfg.max_attention_hz,
        )
        self.attention_hz = eff_hz
        self.ep_stats["attention_hz_min"] = min(self.ep_stats["attention_hz_min"], self.attention_hz)
        self.ep_stats["attention_hz_max"] = max(self.ep_stats["attention_hz_max"], self.attention_hz)
        if eff_hz > prev_hz + 1e-9:
            refractory_t = self.last_att_t + (1.0 / self.cfg.max_attention_hz)
            wake_t = max(sim_t + self.dt_sub, self.last_att_t + (1.0 / eff_hz), refractory_t)
            self.next_att_t = min(self.next_att_t, wake_t)

    def trigger_thalamic_completion_wakeup(self, sim_t: float) -> None:
        """Ascending spinal/cerebellar gate-completion interrupt (bounded by 1/max_attention_hz refractory period)."""
        refractory_t = self.last_att_t + (1.0 / self.cfg.max_attention_hz)
        wake_t = max(sim_t + self.dt_sub, refractory_t)
        if wake_t < self.next_att_t:
            self.next_att_t = wake_t

    @property
    def attention_focus_gamma(self) -> float:
        return _clamp(self.attention_hz / self.cfg.max_attention_hz, 0.04, 1.0)

    def _update_spinal_foh_snapshots(self, bal_new: Any, prop_new: Any, is_first: bool) -> None:
        """Captures immutable numeric snapshots & causal 200 Hz chord velocities strictly at Clock-1 ticks."""
        q_now = {k: float(v) for k, v in prop_new.qpos.items()}
        qd_now = {k: float(v) for k, v in prop_new.qvel.items()}

        has_bal_fields = all(
            hasattr(bal_new, attr)
            for attr in ("com_rel_midfoot_xy", "com_rel_left_xy", "com_rel_right_xy", "hat_rel_hip_mid_xy", "pelvis_pitch_rad", "pelvis_roll_rad", "head_pitch_rad", "head_roll_rad", "t1_pitch_rad", "t1_roll_rad")
        )
        has_prop_fields = all(
            hasattr(prop_new, attr)
            for attr in ("ego_clearance_left_m", "ego_clearance_right_m", "left_rel_right_xy_m", "right_rel_left_xy_m")
        )

        if has_bal_fields:
            cm = (float(bal_new.com_rel_midfoot_xy[0]), float(bal_new.com_rel_midfoot_xy[1]))
            cl = (float(bal_new.com_rel_left_xy[0]), float(bal_new.com_rel_left_xy[1]))
            cr = (float(bal_new.com_rel_right_xy[0]), float(bal_new.com_rel_right_xy[1]))
            hh = (float(bal_new.hat_rel_hip_mid_xy[0]), float(bal_new.hat_rel_hip_mid_xy[1]))
            hp, hr = float(bal_new.head_pitch_rad), float(bal_new.head_roll_rad)
            pp, pr = float(bal_new.pelvis_pitch_rad), float(bal_new.pelvis_roll_rad)
            tp, tr = float(bal_new.t1_pitch_rad), float(bal_new.t1_roll_rad)

            if is_first or not self._bal_foh_map:
                self._bal_foh_map = {
                    "cm0": cm, "cl0": cl, "cr0": cr, "hh0": hh,
                    "hp0": hp, "hr0": hr, "pp0": pp, "pr0": pr, "tp0": tp, "tr0": tr,
                    "v_cm": (0.0, 0.0), "v_cl": (0.0, 0.0), "v_cr": (0.0, 0.0), "v_hh": (0.0, 0.0),
                    "head_pitch": 0.0, "head_roll": 0.0, "pelvis_pitch": 0.0, "pelvis_roll": 0.0, "t1_pitch": 0.0, "t1_roll": 0.0,
                }
            else:
                inv = 1.0 / self.dt_sub
                old = self._bal_foh_map
                self._bal_foh_map = {
                    "cm0": cm, "cl0": cl, "cr0": cr, "hh0": hh,
                    "hp0": hp, "hr0": hr, "pp0": pp, "pr0": pr, "tp0": tp, "tr0": tr,
                    "v_cm": (_clamp((cm[0] - old["cm0"][0]) * inv, -3.0, 3.0), _clamp((cm[1] - old["cm0"][1]) * inv, -3.0, 3.0)),
                    "v_cl": (_clamp((cl[0] - old["cl0"][0]) * inv, -3.0, 3.0), _clamp((cl[1] - old["cl0"][1]) * inv, -3.0, 3.0)),
                    "v_cr": (_clamp((cr[0] - old["cr0"][0]) * inv, -3.0, 3.0), _clamp((cr[1] - old["cr0"][1]) * inv, -3.0, 3.0)),
                    "v_hh": (_clamp((hh[0] - old["hh0"][0]) * inv, -3.0, 3.0), _clamp((hh[1] - old["hh0"][1]) * inv, -3.0, 3.0)),
                    "head_pitch": _clamp((hp - old["hp0"]) * inv, -8.0, 8.0),
                    "head_roll": _clamp((hr - old["hr0"]) * inv, -8.0, 8.0),
                    "pelvis_pitch": _clamp((pp - old["pp0"]) * inv, -8.0, 8.0),
                    "pelvis_roll": _clamp((pr - old["pr0"]) * inv, -8.0, 8.0),
                    "t1_pitch": _clamp((tp - old["tp0"]) * inv, -8.0, 8.0),
                    "t1_roll": _clamp((tr - old["tr0"]) * inv, -8.0, 8.0),
                }

        if has_prop_fields:
            c_l, c_r = float(prop_new.ego_clearance_left_m), float(prop_new.ego_clearance_right_m)
            lr = (float(prop_new.left_rel_right_xy_m[0]), float(prop_new.left_rel_right_xy_m[1]))
            rl = (float(prop_new.right_rel_left_xy_m[0]), float(prop_new.right_rel_left_xy_m[1]))
            if is_first or not self._prop_foh_map:
                self._prop_foh_map = {
                    "clr_L0": c_l, "clr_R0": c_r, "lr0": lr, "rl0": rl,
                    "v_clr_L": 0.0, "v_clr_R": 0.0, "v_lr": (0.0, 0.0), "v_rl": (0.0, 0.0),
                }
            else:
                inv = 1.0 / self.dt_sub
                oldp = self._prop_foh_map
                self._prop_foh_map = {
                    "clr_L0": c_l, "clr_R0": c_r, "lr0": lr, "rl0": rl,
                    "v_clr_L": _clamp((c_l - oldp["clr_L0"]) * inv, -3.0, 3.0),
                    "v_clr_R": _clamp((c_r - oldp["clr_R0"]) * inv, -3.0, 3.0),
                    "v_lr": (_clamp((lr[0] - oldp["lr0"][0]) * inv, -4.0, 4.0), _clamp((lr[1] - oldp["lr0"][1]) * inv, -4.0, 4.0)),
                    "v_rl": (_clamp((rl[0] - oldp["rl0"][0]) * inv, -4.0, 4.0), _clamp((rl[1] - oldp["rl0"][1]) * inv, -4.0, 4.0)),
                }

        self._latched_q0 = q_now
        self._latched_qd0 = qd_now

    def begin_physics_step(self, step_idx: int) -> Tuple[bool, bool]:
        """Advance Clock 0, determine whether Clock 1 (subconscious) and Clock 2 (conscious) fire."""
        self._step_idx = int(step_idx)
        sim_t = self._step_idx * self.dt_phys
        self._in_sub_tick = (step_idx % self.sub_stride == 0)
        if self._in_sub_tick or self._latched_prop is None:
            is_first = self._latched_prop is None
            self._latched_bal = self.real_me.get_balance_loss()
            self._latched_soles = self.real_me.get_sole_sense()
            self._latched_prop = self.real_me.get_proprioception()
            self._last_sub_step_idx = self._step_idx
            if self.is_bio and self.cfg.spinal_foh_enabled:
                self._update_spinal_foh_snapshots(self._latched_bal, self._latched_prop, is_first=is_first)
            self._update_vigilance_clock1(sim_t)
            self._win_sub_ticks += 1
            self.ep_stats["total_sub_ticks"] += 1

        att_due = (sim_t + 1e-9 >= self.next_att_t)
        if att_due:
            self._win_att_ticks += 1
            self.ep_stats["total_att_ticks"] += 1
            self.cum_attention_cycles += 1
            self.last_att_t = sim_t
            self.next_att_t = sim_t + (1.0 / self.attention_hz)
        return self._in_sub_tick, att_due

    def get_spinal_balance(self) -> Any:
        if not self.is_bio or self._latched_bal is None:
            return self.real_me.get_balance_loss()
        dt_since = (self._step_idx - self._last_sub_step_idx) * self.dt_phys
        if self.cfg.spinal_foh_enabled and dt_since > 0.0 and self._bal_foh_map:
            return _SpinalBalanceFOHProxy(self._latched_bal, dt_since, self._bal_foh_map)
        return self._latched_bal

    def get_spinal_soles(self) -> Any:
        if not self.is_bio or self._latched_soles is None:
            return self.real_me.get_sole_sense()
        return self._latched_soles

    def get_spinal_proprio(self) -> Any:
        if not self.is_bio or self._latched_prop is None:
            return self.real_me.get_proprioception()
        dt_since = (self._step_idx - self._last_sub_step_idx) * self.dt_phys
        if self.cfg.spinal_foh_enabled and dt_since > 0.0 and self._prop_foh_map:
            return _SpinalProprioFOHProxy(self._latched_prop, dt_since, self._latched_q0, self._latched_qd0, self._prop_foh_map)
        return self._latched_prop

    def apply_relativistic_conscious_targets(
        self,
        dt_att: float,
        spindle_targets: Optional[Dict[str, ConsciousSpindleTarget]] = None,
        direct_delta_nm: Optional[Dict[str, float]] = None,
    ) -> None:
        """Rate-limit conscious updates relativistically to current attention_hz (Clock 2)."""
        gamma = self.attention_focus_gamma
        dt_eff = max(self.dt_phys, float(dt_att))
        max_dq = self.cfg.max_spindle_q_rate_rad_s * gamma * dt_eff
        max_dkp = self.cfg.max_spindle_kp_rate_s * gamma * dt_eff
        max_dff = self.cfg.max_conscious_ff_rate_nm_s * gamma * dt_eff

        if spindle_targets is not None:
            active_keys = set(spindle_targets.keys())
            for k in list(self._filt_spindles.keys()):
                if k not in active_keys:
                    del self._filt_spindles[k]
            q_now = self.get_spinal_proprio().qpos
            for k, tgt in spindle_targets.items():
                if k not in CANONICAL_40_SET:
                    raise KeyError(f"Non-canonical actuator key in spindle target: {k}")
                kp_cap = min(float(tgt.kp), self.cfg.max_rotational_kp)
                if not self.is_bio or k not in self._filt_spindles:
                    # Bumpless alpha-gamma recruitment: match current muscle torque equilibrium at handover
                    ff_0 = _clamp(float(tgt.ff_nm), -self.cfg.max_torque_abs_nm, self.cfg.max_torque_abs_nm)
                    if self.is_bio:
                        q_cur = float(q_now.get(k, tgt.q_des))
                        tau_cur = float(self.muscle_actual_nm.get(k, 0.0)) if self._muscle_initialized else 0.0
                        q_eq_0 = q_cur + (_clamp(tau_cur - ff_0, -45.0, 45.0) / max(8.0, kp_cap)) if kp_cap > 1e-3 else q_cur
                        q_step = q_eq_0 + _clamp(float(tgt.q_des) - q_eq_0, -max_dq, max_dq)
                    else:
                        q_step = float(tgt.q_des)
                    self._filt_spindles[k] = ConsciousSpindleTarget(
                        q_des=q_step, kp=kp_cap, kd=max(0.0, float(tgt.kd)), ff_nm=ff_0
                    )
                else:
                    cur = self._filt_spindles[k]
                    cur.q_des += _clamp(float(tgt.q_des) - cur.q_des, -max_dq, max_dq)
                    cur.kp = _clamp(cur.kp + _clamp(kp_cap - cur.kp, -max_dkp, max_dkp), 0.0, self.cfg.max_rotational_kp)
                    cur.kd = max(0.0, float(tgt.kd))
                    cur.ff_nm += _clamp(float(tgt.ff_nm) - cur.ff_nm, -max_dff, max_dff)

        if direct_delta_nm is not None:
            for k in list(self._filt_conscious_delta_nm.keys()):
                if k not in direct_delta_nm:
                    self._filt_conscious_delta_nm[k] += _clamp(0.0 - self._filt_conscious_delta_nm[k], -max_dff, max_dff)
                    if abs(self._filt_conscious_delta_nm[k]) < 1e-4:
                        del self._filt_conscious_delta_nm[k]
            for k, val in direct_delta_nm.items():
                if k not in CANONICAL_40_SET:
                    raise KeyError(f"Non-canonical actuator key in conscious delta: {k}")
                prev_v = self._filt_conscious_delta_nm.get(k, 0.0)
                self._filt_conscious_delta_nm[k] = (prev_v + _clamp(float(val) - prev_v, -max_dff, max_dff)) if self.is_bio else float(val)

    def evaluate_spinal_conscious_overlay(self) -> Dict[str, float]:
        """Evaluates filtered conscious spindle targets at Clock-1 spinal rate (200 Hz)."""
        if not self._filt_spindles and not self._filt_conscious_delta_nm:
            return {}
        prop = self.get_spinal_proprio()
        q, qd = prop.qpos, prop.qvel
        out: Dict[str, float] = {}
        for k, sp in self._filt_spindles.items():
            tau = sp.ff_nm + sp.kp * (sp.q_des - float(q[k])) - sp.kd * float(qd[k])
            out[k] = _clamp(tau, -self.cfg.max_torque_abs_nm, self.cfg.max_torque_abs_nm)
        for k, d_nm in self._filt_conscious_delta_nm.items():
            out[k] = _clamp(out.get(k, 0.0) + d_nm, -self.cfg.max_torque_abs_nm, self.cfg.max_torque_abs_nm)
        return out

    def _initialize_muscle_baseline(self, first_cmd: Dict[str, float]) -> None:
        for k in CANONICAL_40_ACTUATORS:
            c0 = float(first_cmd.get(k, 0.0))
            self.raw_cmd_nm[k] = c0
            self.prev_raw_cmd_nm[k] = c0
            self.latched_neural_nm[k] = c0
            self.muscle_pos_nm[k] = max(0.0, c0)
            self.muscle_neg_nm[k] = max(0.0, -c0)
            self.muscle_actual_nm[k] = c0
            self.prev_muscle_nm[k] = c0
        self._muscle_initialized = True

    def apply_muscles(
        self,
        torques_nm: Dict[str, float],
        phase: str = "active",
        expected_soles_n: Any = None,
        relaxed_zones: Any = None,
        pure_sub_cmd: Optional[Dict[str, float]] = None,
        active_blocks: Optional[List[str]] = None,
        region_source: Optional[Dict[str, str]] = None,
        gate_diag: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, float]:
        """Clock-1 ZOH + Clock-0 Dual Agonist-Antagonist Hill muscle kinetics + real MuJoCo actuation."""
        if not self._muscle_initialized:
            self._initialize_muscle_baseline(torques_nm)

        dt = self.dt_phys
        self._win_steps += 1
        self.ep_stats["total_phys_steps"] += 1

        if not self.is_bio or self._in_sub_tick:
            self.last_phase = str(phase)
            self.last_expected_soles = expected_soles_n
            self.last_relaxed_zones = relaxed_zones
            if active_blocks is not None:
                self.last_active_blocks = list(active_blocks)
            if region_source is not None:
                self.last_region_source = dict(region_source)
            if gate_diag is not None:
                self.last_gate_diag = dict(gate_diag)

        l1_cmd = 0.0
        l1_mus = 0.0
        step_cocon_nm = 0.0
        out_cmd: Dict[str, float] = {}

        alpha_act = dt / (self.cfg.tau_act_s + dt) if self.cfg.tau_act_s > 0.0 else 1.0
        alpha_deact = dt / (self.cfg.tau_deact_s + dt) if self.cfg.tau_deact_s > 0.0 else 1.0

        for k in CANONICAL_40_ACTUATORS:
            raw_v = float(torques_nm.get(k, 0.0))
            prev_raw = self.prev_raw_cmd_nm[k]
            d_raw = raw_v - prev_raw
            raw_slew = abs(d_raw) / dt
            if raw_slew > self._win_raw_peak_slew:
                self._win_raw_peak_slew = raw_slew
            if abs(d_raw) > 0.25:
                s_raw = 1 if d_raw > 0.0 else -1
                if self.prev_raw_d_sign[k] != 0 and s_raw != self.prev_raw_d_sign[k]:
                    self._win_raw_flips += 1
                    self.ep_stats["total_raw_sign_flips"] += 1
                self.prev_raw_d_sign[k] = s_raw
            self.prev_raw_cmd_nm[k] = raw_v
            self.raw_cmd_nm[k] = raw_v

            if not self.is_bio or self._in_sub_tick:
                self.latched_neural_nm[k] = raw_v

            u_lat = self.latched_neural_nm[k]
            cur_m = self.muscle_actual_nm[k]

            if self.is_bio:
                if self.cfg.dual_antagonist_enabled:
                    # Biological Agonist-Antagonist Pair: fresh antagonist recruits immediately with fast tau_act
                    # while prior agonist relaxes smoothly with slower tau_deact!
                    u_pos = u_lat if u_lat > 0.0 else 0.0
                    u_neg = -u_lat if u_lat < 0.0 else 0.0
                    mp = self.muscle_pos_nm[k]
                    mn = self.muscle_neg_nm[k]
                    mp += (alpha_act if u_pos > mp else alpha_deact) * (u_pos - mp)
                    mn += (alpha_act if u_neg > mn else alpha_deact) * (u_neg - mn)
                    self.muscle_pos_nm[k] = mp
                    self.muscle_neg_nm[k] = mn
                    new_m = mp - mn
                    cocon = mp if mp < mn else mn
                    if cocon > step_cocon_nm:
                        step_cocon_nm = cocon
                else:
                    contracting = (u_lat * cur_m >= 0.0) and (abs(u_lat) > abs(cur_m))
                    new_m = cur_m + (alpha_act if contracting else alpha_deact) * (u_lat - cur_m)
            else:
                new_m = u_lat

            d_mus = new_m - self.prev_muscle_nm[k]
            mus_slew = abs(d_mus) / dt
            if mus_slew > self._win_mus_peak_slew:
                self._win_mus_peak_slew = mus_slew
            if abs(d_mus) > 0.25:
                s_mus = 1 if d_mus > 0.0 else -1
                if self.prev_muscle_d_sign[k] != 0 and s_mus != self.prev_muscle_d_sign[k]:
                    self._win_mus_flips += 1
                    self.ep_stats["total_muscle_sign_flips"] += 1
                self.prev_muscle_d_sign[k] = s_mus

            lag_nm = abs(u_lat - new_m)
            if lag_nm > self._win_peak_lag_nm:
                self._win_peak_lag_nm = lag_nm
                self._win_peak_lag_joint = k
            if lag_nm > self.ep_stats["peak_nerve_muscle_lag_nm"]:
                self.ep_stats["peak_nerve_muscle_lag_nm"] = lag_nm
                self.ep_stats["peak_lag_joint"] = k

            self.prev_muscle_nm[k] = new_m
            self.muscle_actual_nm[k] = new_m
            l1_cmd += abs(u_lat)
            l1_mus += abs(new_m)
            if abs(new_m) > 1e-7 or (k in torques_nm):
                out_cmd[k] = new_m

        self._win_peak_cocontraction_nm = max(self._win_peak_cocontraction_nm, step_cocon_nm)
        self.ep_stats["peak_antagonist_cocontraction_nm"] = max(self.ep_stats["peak_antagonist_cocontraction_nm"], step_cocon_nm)
        self.ep_stats["max_raw_slew_nm_per_s"] = max(self.ep_stats["max_raw_slew_nm_per_s"], self._win_raw_peak_slew)
        self.ep_stats["max_muscle_slew_nm_per_s"] = max(self.ep_stats["max_muscle_slew_nm_per_s"], self._win_mus_peak_slew)
        self.ep_stats["sum_l1_cmd_nm_s"] += l1_cmd * dt
        self.ep_stats["sum_l1_muscle_nm_s"] += l1_mus * dt

        self.last_pure_sub_cmd = dict(pure_sub_cmd) if pure_sub_cmd is not None else dict(self.latched_neural_nm)

        self.real_me.set_muscles(
            out_cmd,
            phase=self.last_phase,
            expected_soles_n=self.last_expected_soles,
            relaxed_zones=self.last_relaxed_zones,
        )

        self.last_track_5_record = {
            "mode": self.cfg.mode,
            "runtime_version": "1.2.0",
            "phase": self.last_phase,
            "clocks_hz": {
                "phys_hz": self.phys_hz,
                "sub_hz": self.effective_sub_hz,
                "base_att_hz": round(self.base_attention_hz, 2),
                "conscious_att_hz": round(self.attention_hz, 2),
            },
            "vigilance_level": round(self.vigilance_level, 4),
            "boundary_stress": round(self.boundary_stress, 4),
            "window_counts": {
                "phys_steps": self._win_steps,
                "sub_ticks": self._win_sub_ticks,
                "att_ticks": self._win_att_ticks,
                "cum_att_cycles": self.cum_attention_cycles,
            },
            "slew_and_inertia": {
                "raw_cmd_peak_slew_nm_s": round(self._win_raw_peak_slew, 1),
                "muscle_peak_slew_nm_s": round(self._win_mus_peak_slew, 1),
                "raw_sign_flips": self._win_raw_flips,
                "muscle_sign_flips": self._win_mus_flips,
                "peak_lag_nm": round(self._win_peak_lag_nm, 3),
                "peak_lag_joint": self._win_peak_lag_joint,
                "peak_antagonist_cocontraction_nm": round(self._win_peak_cocontraction_nm, 3),
            },
            "effort_l1_nm": {
                "neural_latched_l1": round(l1_cmd, 2),
                "muscle_actual_l1": round(l1_mus, 2),
            },
            "neural_cmd_nm": {k: round(self.latched_neural_nm[k], 2) for k in CANONICAL_40_ACTUATORS if abs(self.latched_neural_nm[k]) >= 0.05},
            "muscle_actual_nm": {k: round(self.muscle_actual_nm[k], 2) for k in CANONICAL_40_ACTUATORS if abs(self.muscle_actual_nm[k]) >= 0.05},
        }

        if isinstance(self.ctx_ref, dict) and isinstance(self.ctx_ref.get("last_track_4"), dict) and self.ctx_ref["last_track_4"]:
            self.last_track_4_record = dict(self.ctx_ref["last_track_4"])
        else:
            try:
                from subconscious_core import build_track_4_frame_record
                prop_live = self.real_me.get_proprioception()
                soles_live = self.real_me.get_sole_sense()
                neural_final = {k: float(torques_nm.get(k, 0.0)) for k in CANONICAL_40_ACTUATORS if abs(float(torques_nm.get(k, 0.0))) > 1e-7 or (k in torques_nm)}
                self.last_track_4_record = build_track_4_frame_record(
                    phase=self.last_phase,
                    active_subconscious_blocks=self.last_active_blocks,
                    region_control_source=self.last_region_source,
                    pure_sub_cmd=self.last_pure_sub_cmd,
                    final_cmd=neural_final,
                    prop=prop_live,
                    soles=soles_live,
                    gate_diagnostics=self.last_gate_diag,
                )
            except Exception:
                pass
        return out_cmd

    def flush_into_new_frames(self, prev_fc: int) -> int:
        frames = getattr(self.real_tl, "frames", [])
        cur_fc = len(frames)
        if cur_fc > prev_fc:
            snap_t5 = dict(self.last_track_5_record)
            for idx in range(prev_fc, cur_fc):
                fr = frames[idx]
                if isinstance(fr, dict):
                    fr["track_5_bio_runtime"] = snap_t5
                    if "track_4_conscious_vs_subconscious" not in fr and self.last_track_4_record is not None:
                        fr["track_4_conscious_vs_subconscious"] = self.last_track_4_record
            self._reset_frame_window()
        return cur_fc

    def sync_disk_trajectory(self) -> int:
        """Guarantees track_4 and track_5_bio_runtime are persisted in REM_Stapel/<ep>/trajectory_<ep>.json."""
        frames = getattr(self.real_tl, "frames", [])
        for fr in frames:
            if isinstance(fr, dict):
                if "track_5_bio_runtime" not in fr and self.last_track_5_record:
                    fr["track_5_bio_runtime"] = dict(self.last_track_5_record)
                if "track_4_conscious_vs_subconscious" not in fr and self.last_track_4_record is not None:
                    fr["track_4_conscious_vs_subconscious"] = self.last_track_4_record

        rem_dir = getattr(self.real_tl, "rem_dir", None)
        ep_id = getattr(self.real_tl, "episode_id", None)
        if not rem_dir or not ep_id:
            return len(frames)
        traj_p = pathlib.Path(rem_dir) / f"trajectory_{ep_id}.json"
        if traj_p.is_file():
            try:
                data = json.loads(traj_p.read_text(encoding="utf-8"))
                d_frames = data.get("frames", []) if isinstance(data, dict) else []
                changed = False
                for i, d_fr in enumerate(d_frames):
                    if isinstance(d_fr, dict):
                        src_fr = frames[i] if i < len(frames) and isinstance(frames[i], dict) else {}
                        if "track_5_bio_runtime" not in d_fr:
                            d_fr["track_5_bio_runtime"] = src_fr.get("track_5_bio_runtime", self.last_track_5_record)
                            changed = True
                        if "track_4_conscious_vs_subconscious" not in d_fr:
                            t4 = src_fr.get("track_4_conscious_vs_subconscious", self.last_track_4_record)
                            if t4 is not None:
                                d_fr["track_4_conscious_vs_subconscious"] = t4
                                changed = True
                if changed:
                    traj_p.write_text(json.dumps(data), encoding="utf-8")
                return len(d_frames)
            except Exception:
                return len(frames)
        return len(frames)

    def summarize_episode_bio_metrics(self) -> Dict[str, Any]:
        dur_s = max(self.dt_phys, self.ep_stats["total_phys_steps"] * self.dt_phys)
        raw_slew = self.ep_stats["max_raw_slew_nm_per_s"]
        mus_slew = self.ep_stats["max_muscle_slew_nm_per_s"]
        slew_red_pct = (100.0 * (1.0 - mus_slew / raw_slew)) if raw_slew > 1e-6 else 0.0
        return {
            "mode": self.cfg.mode,
            "runtime_version": "1.2.0",
            "spinal_foh_enabled": bool(self.cfg.spinal_foh_enabled and self.is_bio),
            "dual_antagonist_enabled": bool(self.cfg.dual_antagonist_enabled and self.is_bio),
            "vigilance_boost_enabled": bool(self.cfg.vigilance_boost_enabled),
            "sim_duration_s": round(dur_s, 3),
            "phys_hz": self.phys_hz,
            "effective_sub_hz": self.effective_sub_hz,
            "base_attention_hz": round(self.base_attention_hz, 2),
            "mean_attention_hz": round(self.ep_stats["total_att_ticks"] / dur_s, 3),
            "attention_hz_range": [round(self.ep_stats["attention_hz_min"], 2), round(self.ep_stats["attention_hz_max"], 2)],
            "peak_vigilance_level": round(self.ep_stats["peak_vigilance_level"], 4),
            "peak_boundary_stress": round(self.ep_stats["peak_boundary_stress"], 4),
            "peak_boundary_channel": self.ep_stats["peak_boundary_channel"],
            "peak_boundary_channels": {k: round(v, 4) for k, v in self.ep_stats["peak_boundary_channels"].items()},
            "total_phys_steps": self.ep_stats["total_phys_steps"],
            "total_sub_ticks": self.ep_stats["total_sub_ticks"],
            "total_attention_cycles": self.ep_stats["total_att_ticks"],
            "max_raw_slew_nm_per_s": round(raw_slew, 1),
            "max_muscle_slew_nm_per_s": round(mus_slew, 1),
            "slew_spike_reduction_pct": round(slew_red_pct, 2),
            "total_raw_sign_flips": self.ep_stats["total_raw_sign_flips"],
            "total_muscle_sign_flips": self.ep_stats["total_muscle_sign_flips"],
            "peak_nerve_muscle_lag_nm": round(self.ep_stats["peak_nerve_muscle_lag_nm"], 3),
            "peak_lag_joint": self.ep_stats["peak_lag_joint"],
            "peak_antagonist_cocontraction_nm": round(self.ep_stats["peak_antagonist_cocontraction_nm"], 3),
            "integrated_neural_effort_nm_s": round(self.ep_stats["sum_l1_cmd_nm_s"], 2),
            "integrated_muscle_effort_nm_s": round(self.ep_stats["sum_l1_muscle_nm_s"], 2),
        }


class BioOrganismAdapter:
    """Zero-mutation proxy around `Hannah` routing sensors & muscles through BioNerveMuscleBridge."""

    def __init__(self, real_me: Any, bridge: BioNerveMuscleBridge):
        object.__setattr__(self, "_real_me", real_me)
        object.__setattr__(self, "_bridge", bridge)

    def get_balance_loss(self) -> Any:
        return self._bridge.get_spinal_balance()

    def get_sole_sense(self) -> Any:
        return self._bridge.get_spinal_soles()

    def get_proprioception(self) -> Any:
        return self._bridge.get_spinal_proprio()

    def set_muscles(self, torques_nm: Dict[str, float], phase: str = "active", expected_soles_n: Any = None, relaxed_zones: Any = None) -> None:
        self._bridge.apply_muscles(torques_nm, phase=phase, expected_soles_n=expected_soles_n, relaxed_zones=relaxed_zones)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._real_me, name)

    def __setattr__(self, name: str, value: Any) -> None:
        setattr(self._real_me, name, value)


class BioTimelineAdapter:
    """Zero-mutation proxy around `human.Timeline` driving Clock 0, Clock 1, Clock 2 & Track 4/5 capture."""

    def __init__(self, real_tl: Any, bridge: BioNerveMuscleBridge):
        object.__setattr__(self, "_real_tl", real_tl)
        object.__setattr__(self, "_bridge", bridge)

    def __iter__(self):
        prev_fc = len(getattr(self._real_tl, "frames", []))
        try:
            for step_i in self._real_tl:
                prev_fc = self._bridge.flush_into_new_frames(prev_fc)
                self._bridge.begin_physics_step(step_i)
                yield step_i
        finally:
            self._bridge.flush_into_new_frames(prev_fc)
            self._bridge.sync_disk_trajectory()

    def __getattr__(self, name: str) -> Any:
        return getattr(self._real_tl, name)

    def __setattr__(self, name: str, value: Any) -> None:
        setattr(self._real_tl, name, value)


def bind_bio_runtime(real_me: Any, real_tl: Any, ctx: Optional[Dict[str, Any]] = None, config: Optional[BioRuntimeConfig] = None) -> Tuple[BioOrganismAdapter, BioTimelineAdapter, BioNerveMuscleBridge]:
    """Wraps `(me, tl)` in the 3-Clock Biological Runtime v1.1 with zero mutation to Read-Only subconscious classes."""
    dt_phys = float(ctx["dt"]) if (isinstance(ctx, dict) and "dt" in ctx) else 0.001
    bridge = BioNerveMuscleBridge(real_me, real_tl, config=config, dt_phys=dt_phys, ctx_ref=ctx)
    return BioOrganismAdapter(real_me, bridge), BioTimelineAdapter(real_tl, bridge), bridge


# ==============================================================================
# STANDARD TOKEN-SAVING WAKE SESSION RUNTIME (Eliminates W2b wake_*.py scripts!)
# ==============================================================================

class SubconsciousBus:
    """High-level handle allowing conscious controllers to trigger/parameterize Read-Only Subconscious blocks."""

    def __init__(self, bio_me: BioOrganismAdapter, bio_tl: BioTimelineAdapter, ctx: Dict[str, Any], bridge: BioNerveMuscleBridge):
        self.me = bio_me
        self.tl = bio_tl
        self.ctx = ctx
        self.bridge = bridge
        self.bridge._bus_ref = self
        self.active_atom: Any = None
        self.active_atom_name: str = "none"
        self.spine_servo: Any = None
        self.pillar_servo: Any = None
        self.arm_servo: Any = None
        self.arm_enabled: bool = False
        self.arm_stance_side: str = "R"
        self.arm_is_stowing: Optional[bool] = None
        self.arm_pitch_trim_nm: float = 0.0
        self.pillar_override: Optional[Dict[str, Any]] = None
        self.relaxed_zones_override: Optional[List[str]] = None
        self.phase_label: str = "init"
        self.atom_done: bool = False
        self._spindle_targets: Dict[str, ConsciousSpindleTarget] = {}
        self._direct_delta_nm: Dict[str, float] = {}
        self._stop_requested: bool = False

    def set_attention_hz(self, hz: float) -> float:
        return self.bridge.set_attention_hz(hz)

    def bind_carriers(self, spine_servo: Any = None, pillar_servo: Any = None, arm_servo: Any = None) -> None:
        self.spine_servo = spine_servo
        self.pillar_servo = pillar_servo
        self.arm_servo = arm_servo
        if arm_servo is not None:
            arm_servo.reset_state(self.ctx, q_now=self.me.get_proprioception().qpos)

    def trigger_atom(self, atom: Any, phase_label: Optional[str] = None) -> None:
        self.active_atom = atom
        self.active_atom_name = type(atom).__name__
        self.atom_done = False
        self.pillar_override = None
        if phase_label:
            self.phase_label = phase_label
        q_now = self.me.get_proprioception().qpos
        bal_now = self.me.get_balance_loss()
        params = inspect.signature(atom.start).parameters
        kwargs: Dict[str, Any] = {}
        if "q_now" in params:
            kwargs["q_now"] = q_now
        if "bal_now" in params:
            kwargs["bal_now"] = bal_now
        if "organism" in params:
            kwargs["organism"] = self.me
        atom.start(self.ctx, **kwargs)

    def clear_atom(self, phase_label: str) -> None:
        self.active_atom = None
        self.active_atom_name = "none"
        self.atom_done = False
        self.phase_label = phase_label

    def configure_pillar(self, stance_side: str = "R", x_goal: Optional[float] = None, y_goal: float = -0.042, k0_st: Optional[float] = None, blend: float = 1.0) -> None:
        self.pillar_override = {"stance_side": stance_side, "x_goal": x_goal, "y_goal": y_goal, "k0_st": k0_st, "blend": float(blend)}

    def disable_pillar(self) -> None:
        self.pillar_override = None

    def configure_arm_outrigger(self, enabled: bool = True, stance_side: str = "R", is_stowing: Optional[bool] = None, pitch_trim_nm: float = 0.0) -> None:
        was_enabled = self.arm_enabled
        self.arm_enabled = bool(enabled)
        self.arm_stance_side = stance_side
        self.arm_is_stowing = is_stowing
        self.arm_pitch_trim_nm = float(pitch_trim_nm)
        if self.arm_enabled and not was_enabled and self.arm_servo is not None:
            self.arm_servo.reset_state(self.ctx, q_now=self.me.get_proprioception().qpos)

    def set_spindle_targets(self, targets: Dict[str, ConsciousSpindleTarget], relaxed_zones: Optional[List[str]] = None) -> None:
        self._spindle_targets = dict(targets)
        if relaxed_zones is not None:
            self.relaxed_zones_override = list(relaxed_zones)

    def set_conscious_delta_nm(self, delta_nm: Dict[str, float]) -> None:
        self._direct_delta_nm = dict(delta_nm)

    def request_finish(self) -> None:
        self._stop_requested = True


class ConsciousControllerBase:
    """Minimal base class for W2 `conscious_<move>.py` modules (<= 80-120 LOC)."""
    pose: str = "neutral_stand"
    footwear_mode: str = "barefoot"
    tier: str = "baby"
    max_seconds: float = 19.0
    settle_seconds: float = 0.85
    bound_subconscious_classes: List[str] = []

    def setup(self, bus: SubconsciousBus, obs: CorticalObservation) -> None:
        raise NotImplementedError

    def on_attention_tick(self, obs: CorticalObservation, bus: SubconsciousBus) -> Optional[Dict[str, Any]]:
        raise NotImplementedError

    def evaluate_custom_gates(self, bus: SubconsciousBus, obs: CorticalObservation) -> Dict[str, bool]:
        return {}

    def evaluate_plantar_qualia(self, bus: SubconsciousBus, obs: CorticalObservation) -> Optional[Dict[str, Any]]:
        return None

    def summarize_key_metrics(self, bus: SubconsciousBus, obs: CorticalObservation) -> Dict[str, Any]:
        return {}


def _write_yaml_or_json(path: pathlib.Path, data: Dict[str, Any]) -> None:
    try:
        import yaml
        path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    except Exception:
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _read_yaml_or_json(path: pathlib.Path) -> Dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        import yaml
        d = yaml.safe_load(path.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
            return d if isinstance(d, dict) else {}
        except Exception:
            return {}


def _persist_rem5_bio_mandate(rem_root: pathlib.Path) -> None:
    mandate_p = rem_root / "REM5_BIO_3CLOCK_MANDATE.yaml"
    if not mandate_p.is_file():
        _write_yaml_or_json(mandate_p, {
            "mandate_id": "SWM-REM5-BIO-3CLOCK-CONSOLIDATION-001",
            "created_in_takt": "W0_Post_REM4",
            "runtime_module": "wake_runtime.py (v1.1.1)",
            "physics_and_clock_contract": {
                "clock_0_physics_and_muscle_kinetics": "1000 Hz MuJoCo + Dual Agonist-Antagonist Hill muscles (tau_act=20ms, tau_deact=45ms)",
                "clock_1_spinal_subconscious_bus": "200 Hz afferent/efferent bus with causal Ia-spindle kinematic FOH + strict 200 Hz contact ZOH",
                "clock_2_conscious_attention": "1.0..24.0 Hz dynamic attention span with relativistic rate ceiling; consolidated subconscious moves must run at 2.0 Hz resting attention",
            },
            "rem5_mandatory_actions": [
                "1. Run all REM-5 Step-1 (v1.4-slim) and Step-2 (v1.5.0) smoke tests through `wake_runtime.bind_bio_runtime(..., BioRuntimeConfig(mode='bio_3clock'))`.",
                "2. Retro-calibrate M8 (`Atom_Bipedal2DWeightRock(diagonal_2d)`) and M9 (`Atom_StepCloseToLighthouse`) lateral/diagonal braking lead (~30-40ms earlier CoM velocity phase-lead) so 9/9 + new REM-5 moves pass GREEN under biological 20/45ms muscle inertia.",
                "3. Evaluate `track_5_bio_runtime` (attention_cycles_used, peak_antagonist_cocontraction_nm, slew_spike_reduction_pct) during REM consolidation.",
            ],
        })


class WakeSessionRuntime:
    """Executes any ConsciousControllerBase on the 3-Clock Biological Runtime without per-move wake_*.py files."""

    def __init__(self, episode_id: str, controller: ConsciousControllerBase, config: Optional[BioRuntimeConfig] = None):
        self.episode_id = episode_id
        self.controller = controller
        self.cfg = config or BioRuntimeConfig(mode="bio_3clock")

    def run(self, render_blender: bool = False, heartbeat_s: float = 1.0) -> int:
        from hannah_subconscious import Hannah, build_initial_motor_context
        from subconscious_core import WakeTelemetryTracker, RipcordAbortException, update_ego_velocities, verify_index_integrity

        verify_index_integrity("oo_subconscious_index.yaml")
        real_me = Hannah.awake(footwear_mode=self.controller.footwear_mode)
        real_tl = real_me.enter_timeline(
            pose=self.controller.pose,
            max_seconds=float(self.controller.max_seconds),
            episode_id=self.episode_id,
            fps=24,
            settle_seconds=float(self.controller.settle_seconds),
            tier=self.controller.tier,
            footwear_mode=self.controller.footwear_mode,
        )
        ctx = build_initial_motor_context(real_me)
        bs = real_me.get_body_kinematic_schema()
        bio_me, bio_tl, bridge = bind_bio_runtime(real_me, real_tl, ctx=ctx, config=self.cfg)
        bus = SubconsciousBus(bio_me, bio_tl, ctx, bridge)
        tracker = WakeTelemetryTracker(
            episode_id=self.episode_id,
            selected_candidates=list(self.controller.bound_subconscious_classes),
            ripcord_limit=0.20,
            scoped_to_base_dofs=True,
        )

        bal0 = bio_me.get_balance_loss()
        soles0 = bio_me.get_sole_sense()
        prop0 = bio_me.get_proprioception()
        ch0, stress0 = bridge.compute_boundary_channels(bal0, soles0, prop0)
        bridge.boundary_channels = ch0
        bridge.boundary_stress = stress0
        obs0 = CorticalObservation(
            sim_t=0.0, dt_att=1.0 / bridge.attention_hz, attention_hz=bridge.attention_hz,
            attention_focus_gamma=bridge.attention_focus_gamma, balance=bal0,
            soles=soles0, proprio=prop0, body_schema=bs,
            subconscious_phase="init", subconscious_done=False,
            base_attention_hz=bridge.base_attention_hz,
            vigilance_level=bridge.vigilance_level,
            boundary_stress=stress0,
            boundary_channels=dict(ch0),
        )
        self.controller.setup(bus, obs0)

        next_hb = heartbeat_s
        last_att_sim_t = 0.0
        abort_reason = None
        gate_diag: Dict[str, Any] = {}
        pillar_updates_vel: Optional[bool] = None

        try:
            for step_i in bio_tl:
                sim_t = step_i * bridge.dt_phys
                bal = bio_me.get_balance_loss()
                soles = bio_me.get_sole_sense()
                prop = bio_me.get_proprioception()
                # CRITICAL: Atom_*.step() calls update_ego_velocities(ctx, ...) internally!
                # Calling it twice in the same step zeroes out CoM velocity damping (vx_st -> 0).
                if bus.active_atom is None and (bus.pillar_override is None or pillar_updates_vel is False):
                    update_ego_velocities(ctx, bal, prop.qpos)

                if bridge._win_att_ticks > 0 and abs(sim_t - bridge.last_att_t) < 0.5 * bridge.dt_phys:
                    dt_att = max(bridge.dt_phys, sim_t - last_att_sim_t) if step_i > 0 else (1.0 / bridge.attention_hz)
                    last_att_sim_t = sim_t
                    obs = CorticalObservation(
                        sim_t=sim_t, dt_att=dt_att, attention_hz=bridge.attention_hz,
                        attention_focus_gamma=bridge.attention_focus_gamma, balance=bal, soles=soles,
                        proprio=prop, body_schema=bs, subconscious_phase=bus.phase_label,
                        subconscious_done=bus.atom_done,
                        base_attention_hz=bridge.base_attention_hz,
                        vigilance_level=bridge.vigilance_level,
                        boundary_stress=bridge.boundary_stress,
                        boundary_channels=dict(bridge.boundary_channels),
                    )
                    diag = self.controller.on_attention_tick(obs, bus)
                    if isinstance(diag, dict):
                        gate_diag = diag
                    bridge.apply_relativistic_conscious_targets(
                        dt_att=dt_att,
                        spindle_targets=bus._spindle_targets,
                        direct_delta_nm=bus._direct_delta_nm,
                    )

                pure_sub: Dict[str, float] = {}
                exp_s = None
                rel_z: List[str] = list(bus.relaxed_zones_override or [])
                active_blocks: List[str] = []

                if bus.active_atom is not None:
                    a_params = inspect.signature(bus.active_atom.step).parameters
                    akw: Dict[str, Any] = {}
                    if "spine_servo" in a_params:
                        akw["spine_servo"] = bus.spine_servo
                    if "pillar_servo" in a_params:
                        akw["pillar_servo"] = bus.pillar_servo
                    if "arm_servo" in a_params and not bus.arm_enabled:
                        akw["arm_servo"] = bus.arm_servo
                    sub_cmd, exp_s, a_rel, ph_lbl, a_done = bus.active_atom.step(bio_me, bio_tl, ctx, **akw)
                    pure_sub.update(sub_cmd)
                    if a_rel:
                        rel_z = list(a_rel)
                    bus.phase_label = ph_lbl
                    if a_done and not bus.atom_done:
                        bus.atom_done = True
                        bridge.trigger_thalamic_completion_wakeup(sim_t)
                    active_blocks.append(bus.active_atom_name)
                else:
                    if bus.spine_servo is not None:
                        pure_sub.update(bus.spine_servo.step_spine(bio_me, bal_s=bal, prop_s=prop, ctx=ctx))
                        active_blocks.append("Servo_PlumbedSpineAndNeck")

                conscious_overlay = bridge.evaluate_spinal_conscious_overlay()
                merged_cmd = {**pure_sub, **conscious_overlay}

                if bus.pillar_override is not None and bus.pillar_servo is not None:
                    po = bus.pillar_override
                    vel_before = dict(ctx.get("vel_rel", {})) if (pillar_updates_vel is None and isinstance(ctx.get("vel_rel"), dict)) else None
                    pil_merged, pure_pil = bus.pillar_servo.step_pillar(
                        bio_me, bal_s=bal, soles_s=soles, prop_s=prop, ctx=ctx,
                        stance_side=po["stance_side"], x_goal=po["x_goal"], y_goal=po["y_goal"],
                        k0_st=po["k0_st"], sw_cmd=conscious_overlay, blend=po["blend"], base_cmd=conscious_overlay,
                    )
                    if vel_before is not None and isinstance(ctx.get("vel_rel"), dict):
                        pillar_updates_vel = (ctx["vel_rel"] != vel_before)
                        if not pillar_updates_vel:
                            update_ego_velocities(ctx, bal, prop.qpos)
                    if po["blend"] > 0.99:
                        pure_sub.update(pure_pil)
                    merged_cmd.update(pil_merged)
                    active_blocks.append("Servo_UnipedalSphericalPillar")

                if bus.arm_enabled and bus.arm_servo is not None:
                    merged_cmd, rel_z, arm_cmd = bus.arm_servo.step_outrigger(
                        bio_me, ctx=ctx, stance_side=bus.arm_stance_side, phase=bus.phase_label,
                        base_cmd=merged_cmd, relaxed_zones=rel_z, is_stowing_override=bus.arm_is_stowing,
                        anterior_pitch_trim_nm=bus.arm_pitch_trim_nm,
                    )
                    pure_sub.update(arm_cmd)
                    active_blocks.append("Servo_BilateralArmBalanceOutrigger")

                tracker.record_step(pure_sub, merged_cmd, enforce_ripcord=True, scoped_to_base_dofs=True)
                bridge.apply_muscles(
                    merged_cmd, phase=bus.phase_label, expected_soles_n=exp_s, relaxed_zones=rel_z,
                    pure_sub_cmd=pure_sub, active_blocks=active_blocks, gate_diag=gate_diag,
                )

                if sim_t >= next_hb:
                    print(
                        f"[HB t={sim_t:5.2f}s | {bus.phase_label:32s} | att={bridge.attention_hz:4.1f}Hz] "
                        f"F=({soles.left_n:5.1f},{soles.right_n:5.1f})N slip={soles.peak_slip_ratio:.2f} "
                        f"lag={bridge._win_peak_lag_nm:.2f}Nm cocon={bridge._win_peak_cocontraction_nm:.2f}Nm",
                        flush=True,
                    )
                    next_hb += heartbeat_s

                if bus._stop_requested:
                    real_tl.stop_early()
                    continue

        except RipcordAbortException as exc:
            abort_reason = f"RIPCORD_ABORT({exc})"
            print(f"[ABORT] {abort_reason}", flush=True)

        bal_end = real_me.get_balance_loss()
        soles_end = real_me.get_sole_sense()
        prop_end = real_me.get_proprioception()
        ch_end, stress_end = bridge.compute_boundary_channels(bal_end, soles_end, prop_end)
        obs_end = CorticalObservation(
            sim_t=bridge.ep_stats["total_phys_steps"] * bridge.dt_phys, dt_att=0.0,
            attention_hz=bridge.attention_hz, attention_focus_gamma=bridge.attention_focus_gamma,
            balance=bal_end, soles=soles_end,
            proprio=prop_end, body_schema=bs,
            subconscious_phase=bus.phase_label, subconscious_done=bus.atom_done,
            base_attention_hz=bridge.base_attention_hz,
            vigilance_level=bridge.vigilance_level,
            boundary_stress=stress_end,
            boundary_channels=dict(ch_end),
        )
        gates = self.controller.evaluate_custom_gates(bus, obs_end)
        if abort_reason is not None:
            gates["no_runtime_abort"] = False
        if gates:
            real_tl.set_custom_gates(gates)
        tl_green = bool(real_tl.is_green())
        overall_green = tl_green and (all(gates.values()) if gates else True) and (abort_reason is None)
        tracker.record_physics_verdict(overall_green)
        tel_metrics = tracker.compute_metrics()
        tracker.save_yaml(real_tl.rem_dir)

        rem_dir_p = pathlib.Path(real_tl.rem_dir)
        _persist_rem5_bio_mandate(rem_dir_p.parent)

        # Auto-seal prior FALSIFIED intents in REM_Stapel if present in workspace
        import shutil as _sh
        for prev_ep in ("bm01l_baby_step_open_v1", "bm01l_baby_step_open_v2"):
            p_fals = pathlib.Path(f"intent_{prev_ep}__FALSIFIED.yaml")
            p_dir = rem_dir_p.parent / prev_ep
            if p_fals.is_file() and p_dir.is_dir():
                _sh.copy2(p_fals, p_dir / p_fals.name)
                old_draft = p_dir / f"intent_{prev_ep}.yaml"
                if old_draft.is_file():
                    old_draft.unlink()

        qualia_doc = self.controller.evaluate_plantar_qualia(bus, obs_end)
        if isinstance(qualia_doc, dict) and qualia_doc:
            _write_yaml_or_json(rem_dir_p / f"plantar_qualia_{self.episode_id}.yaml", qualia_doc)

        bio_sum = bridge.summarize_episode_bio_metrics()
        key_m = self.controller.summarize_key_metrics(bus, obs_end)
        bio_out = rem_dir_p / f"bio_runtime_{self.episode_id}.json"
        bio_payload = {
            "episode_id": self.episode_id,
            "verdict": "PASS" if overall_green else "FAIL",
            "timeline_is_green": tl_green,
            "abort_reason": abort_reason,
            "task_gates": gates,
            "key_metrics": key_m,
            "bio_metrics": bio_sum,
            "wake_telemetry_summary": tel_metrics,
        }
        bio_out.write_text(json.dumps(bio_payload, indent=2), encoding="utf-8")

        rep_p = rem_dir_p / f"mujoco_report_{self.episode_id}.yaml"
        audit_lines = [
            "",
            "# --- Wake Biological 3-Clock Runtime Audit (v1.2.0) ---",
            f"wake_bio_verdict: \"{bio_payload['verdict']}\"",
            f"wake_timeline_is_green: {str(tl_green).lower()}",
            f"wake_mean_attention_hz: {bio_sum['mean_attention_hz']}",
            f"wake_attention_cycles: {bio_sum['total_attention_cycles']}",
            f"wake_peak_vigilance: {bio_sum['peak_vigilance_level']}",
            f"wake_peak_boundary_stress: {bio_sum['peak_boundary_stress']}",
            f"wake_peak_boundary_channel: \"{bio_sum['peak_boundary_channel']}\"",
            f"wake_slew_reduction_pct: {bio_sum['slew_spike_reduction_pct']}",
            f"wake_muscle_sign_flips: {bio_sum['total_muscle_sign_flips']}",
            f"wake_peak_lag_nm: {bio_sum['peak_nerve_muscle_lag_nm']}",
            f"wake_peak_lag_joint: \"{bio_sum['peak_lag_joint']}\"",
            f"wake_peak_cocontraction_nm: {bio_sum['peak_antagonist_cocontraction_nm']}",
            "wake_task_gates:",
        ] + [f"  {gk}: {str(bool(gv)).lower()}" for gk, gv in gates.items()] + [
            "wake_key_metrics:",
        ] + [f"  {mk}: {mv}" for mk, mv in key_m.items()] + [""]
        if rep_p.is_file():
            existing_txt = rep_p.read_text(encoding="utf-8", errors="replace")
            if "wake_bio_verdict:" not in existing_txt:
                rep_p.write_text(existing_txt.rstrip() + "\n" + "\n".join(audit_lines), encoding="utf-8")
        else:
            rep_p.write_text("\n".join(audit_lines).lstrip(), encoding="utf-8")

        import shutil as _sh
        mod_file = pathlib.Path(inspect.getfile(type(self.controller)))
        if mod_file.is_file():
            _sh.copy2(mod_file, rem_dir_p / mod_file.name)
        intent_cand = pathlib.Path(f"intent_{self.episode_id}.yaml")
        if intent_cand.is_file():
            _sh.copy2(intent_cand, rem_dir_p / intent_cand.name)

        print("\n" + "=" * 80, flush=True)
        print(f"[WAKE RUNTIME v1.2.0 VERDICT: {'PASS' if overall_green else 'FAIL'} | timeline.is_green={tl_green}] ep={self.episode_id}", flush=True)
        print(f"  Clocks: phys={bio_sum['phys_hz']}Hz | sub={bio_sum['effective_sub_hz']}Hz | mean_att={bio_sum['mean_attention_hz']}Hz (range={bio_sum['attention_hz_range']}Hz, {bio_sum['total_attention_cycles']} cycles)", flush=True)
        print(f"  Muscle: slew_reduction={bio_sum['slew_spike_reduction_pct']}% | flips={bio_sum['total_muscle_sign_flips']} | peak_lag={bio_sum['peak_nerve_muscle_lag_nm']}Nm ({bio_sum['peak_lag_joint']}) | cocon={bio_sum['peak_antagonist_cocontraction_nm']}Nm", flush=True)
        if key_m:
            print(f"  Metrics: {key_m}", flush=True)
        if gates:
            print(f"  Gates:   {gates}", flush=True)
        print(f"  Saved:   {rem_dir_p}", flush=True)
        print("=" * 80, flush=True)

        if render_blender and overall_green:
            print("[W3 BLENDER] Launching real_tl.watch_in_blender(engine='WORKBENCH')...", flush=True)
            real_tl.watch_in_blender(engine="WORKBENCH")
            for mp4_p in pathlib.Path(".").glob(f"*{self.episode_id}*.mp4"):
                _sh.copy2(mp4_p, rem_dir_p / mp4_p.name)
        return 0 if overall_green else 1


def _cli_main() -> int:
    p = argparse.ArgumentParser(description="SWM Biological 3-Clock Wake Runtime v1.2.0")
    p.add_argument("--module", required=True, help="Python module name containing ConsciousController")
    p.add_argument("--class-name", default="ConsciousController", help="Controller class name inside module")
    p.add_argument("--episode", required=True, help="Episode ID")
    p.add_argument("--mode", default="bio_3clock", choices=["bio_3clock", "legacy_1000hz"])
    p.add_argument("--sub-hz", type=float, default=200.0)
    p.add_argument("--tau-act", type=float, default=0.020)
    p.add_argument("--tau-deact", type=float, default=0.045)
    p.add_argument("--blender", action="store_true")
    args = p.parse_args()

    mod = importlib.import_module(args.module)
    cls_obj = getattr(mod, args.class_name)
    cfg = BioRuntimeConfig(mode=args.mode, subconscious_hz=args.sub_hz, tau_act_s=args.tau_act, tau_deact_s=args.tau_deact)
    rt = WakeSessionRuntime(episode_id=args.episode, controller=cls_obj(), config=cfg)
    return rt.run(render_blender=args.blender)


if __name__ == "__main__":
    sys.exit(_cli_main())
