# -*- coding: utf-8 -*-
"""
hannah.py — Canonical Reusable Body, Physics-Audit & Blender 5.1.2 Module (v1.0)
Project: SWM-7 BabyMove Labor — Autonomous 1st-Person Embodied Motor Learning & Physics-Audit Rig

Core Design Principles:
  1. Build Once, Pose Anywhere: Motion scripts (`bm00_...`, `bm01_...`) import `hannah`,
     request a starting posture (`get_neutral_stand_pose()`), optionally inject lab props,
     run honest MuJoCo physics, and call `render_trajectory_video()` — zero duplicated rig code.
  2. Plumbed 17-Vertebra Lamellar Spine: Outer chamfered 8-gon lamellae stack vertically plumb
     (`0.0 mm` swayback drift in quiet stance) with Gravity-Matched Bowstring Synergies across
     L5..L1 (facet-locked in axial twist) and T12..T1 (rotatory thoracic chain).
  3. Female Mass Distribution without Visual Uncanny Valley: Includes the unrendered anterior
     soft-tissue inertia block (`1.20 kg` on `Vert_T6`, `physics_enabled=True`, `render_visible=False`)
     and stylized abstract octagonal `MTA_Pelvis_Root` block.
  4. Morphology-Ready Parameterization: Default arguments produce canonical Hannah (`1.680 m`,
     `60.000 kg`); optional `stature_m`, `total_mass_kg`, and `width_bmi_scale` allow future
     zero-shot morphology transfer benchmarks (e.g., Stature_A 1.72 m or Stature_B 1.60 m).
  5. 10-Second Fast Render Default: Defaults to `BLENDER_WORKBENCH` (`STUDIO` + `Cavity` + `1px`
     outlines + `OBJECT` data-space colors) with fixed Blender 5.1 `strips` / host MP4 stitching.
"""

import argparse
import glob
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

_HANNAH_DIR = os.path.dirname(os.path.abspath(__file__))
if _HANNAH_DIR not in sys.path:
    sys.path.insert(0, _HANNAH_DIR)
import barefoot_rig


HANNAH_MODULE_VERSION = "1.2.0"

# Base proportions for canonical Hannah (1.680 m, 60.000 kg exact sum)
_SPINE_LEVELS = [
    "L5", "L4", "L3", "L2", "L1",
    "T12", "T11", "T10", "T9", "T8", "T7", "T6", "T5", "T4", "T3", "T2", "T1",
]
_BASE_SPINE_HEIGHTS_M = [
    0.0310, 0.0305, 0.0300, 0.0290, 0.0285,  # L5..L1 = 0.1490 m
    0.0265, 0.0260, 0.0258, 0.0255, 0.0252, 0.0250,
    0.0250, 0.0248, 0.0246, 0.0244, 0.0242, 0.0240,  # T12..T1 = 0.3010 m
]
_BASE_SPINE_WIDTHS_M = [
    0.274, 0.258, 0.245, 0.238, 0.244,
    0.254, 0.264, 0.275, 0.285, 0.294, 0.302, 0.309, 0.314, 0.317, 0.318, 0.308, 0.294,
]
_BASE_SPINE_DEPTHS_M = [
    0.188, 0.182, 0.176, 0.172, 0.175,
    0.180, 0.186, 0.192, 0.198, 0.203, 0.206, 0.208, 0.208, 0.205, 0.200, 0.190, 0.178,
]
_BASE_SPINE_MASSES_KG = [
    1.26, 1.22, 1.18, 1.14, 1.12,
    1.06, 1.02, 0.98, 0.95, 0.93, 0.91, 0.90, 0.88, 0.86, 0.84, 0.82, 0.79,
]
# Matched to actual 1g intervertebral bending moment distribution (zero lumbar hyper-lordosis!)
_MATCHED_SAGITTAL_WEIGHTS = [
    0.09033, 0.08646, 0.08271, 0.07909, 0.07559,
    0.07215, 0.06889, 0.06576, 0.06275, 0.05983, 0.05697, 0.05418,
    0.03720, 0.03449, 0.03185, 0.02927, 0.01248,
]
_LATERAL_WEIGHTS = [
    0.088, 0.084, 0.080, 0.076, 0.072,
    0.068, 0.064, 0.060, 0.057, 0.054, 0.051, 0.049,
    0.046, 0.043, 0.040, 0.036, 0.032,
]
_TWIST_WEIGHTS = [
    0.010, 0.010, 0.010, 0.010, 0.010,
    0.079, 0.079, 0.079, 0.079, 0.079, 0.079, 0.079,
    0.079, 0.079, 0.079, 0.079, 0.080,
]


# ==============================================================================
# 1. CANONICAL ANTHROPOMETRY & WORLD SPEC GENERATOR
# ==============================================================================
def build_character_spec(
    profile_name="Hannah_Canonical_LabDummy",
    stature_m=1.680,
    total_mass_kg=60.000,
    anterior_chest_mass_kg=1.20,
    width_bmi_scale=1.0,
    hand_mode="mitt",
    footwear_mode="barefoot",
    base_mu=0.80,
):
    """Build parameterized female anthropometric tree (defaults to exact 1.680 m / 60.000 kg Hannah)."""
    h_scale = float(stature_m) / 1.680
    w_scale = float(width_bmi_scale)

    # Scale non-chest structural masses so total_mass_kg (including anterior_chest_mass_kg) is exact
    base_non_chest_kg = 60.000 - 1.20
    m_scale = (float(total_mass_kg) - float(anterior_chest_mass_kg)) / base_non_chest_kg

    # Round individual masses cleanly and absorb sub-gram rounding residual into Pelvis
    m_hf = round(0.56 * m_scale, 5)
    m_ff = round(0.22 * m_scale, 5)
    m_shank = round(2.88 * m_scale, 5)
    m_thigh = round(8.85 * m_scale, 5)
    m_clav = round(0.26 * m_scale, 5)
    m_uarm = round(1.53 * m_scale, 5)
    m_farm = round(0.83 * m_scale, 5)
    m_hand = round(0.34 * m_scale, 5)
    m_neck = round(0.62 * m_scale, 5)
    m_head = round(2.88 * m_scale, 5)
    m_eye = round(0.02 * m_scale, 5)
    sp_masses = [round(v * m_scale, 5) for v in _BASE_SPINE_MASSES_KG]
    m_chest = round(float(anterior_chest_mass_kg), 5)

    used_mass = (
        2.0 * (m_hf + m_ff + m_shank + m_thigh + m_clav + m_uarm + m_farm + m_hand)
        + sum(sp_masses)
        + m_chest
        + m_neck
        + m_head
        + m_eye
    )
    m_pelvis = round(float(total_mass_kg) - used_mass, 5)

    thigh_L = round(0.410 * h_scale, 5)
    shank_L = round(0.398 * h_scale, 5)
    ank_h = round(0.072 * h_scale, 5)
    hip_x = round(0.095 * w_scale, 5)

    # Initial ankle/hip angle (-2.0 deg / +2.0 deg) places Pelvis cleanly over midfoot
    init_ank_rx = -0.035
    init_hip_rx = +0.035
    leg_L = thigh_L + shank_L
    pel_init_y = round(leg_L * math.sin(init_ank_rx), 5)
    pel_init_z = round(ank_h + leg_L * math.cos(init_ank_rx) + 0.0003, 5)

    spine_segments = []
    for idx, lvl in enumerate(_SPINE_LEVELS):
        is_lum = lvl.startswith("L")
        sh_i = round(_BASE_SPINE_HEIGHTS_M[idx] * h_scale, 5)
        sw_i = round(_BASE_SPINE_WIDTHS_M[idx] * w_scale, 5)
        sd_i = round(_BASE_SPINE_DEPTHS_M[idx] * w_scale, 5)
        spine_segments.append({
            "name": f"Vert_{lvl}",
            "level": lvl,
            "region": "lumbar" if is_lum else "thoracic",
            "slice_height_m": sh_i,
            "contour_gap_m": 0.0022,
            "octagon_width_m": sw_i,
            "octagon_depth_m": sd_i,
            # Dorsal joint sits at y=+0.028m on Pelvis; lamella offset y=-0.028m keeps torso plumb at Y=0!
            "lamella_center_local_m": [0.0, round(-0.028 * w_scale, 5), round(0.5 * sh_i, 5)],
            "slice_com_offset_local_m": [0.0, round(-0.028 * w_scale, 5), round(0.5 * sh_i, 5)],
            "mass_kg": sp_masses[idx],
            "dorsal_core_box_half_m": [0.022, 0.016, round(0.42 * sh_i, 5)],
            "neutral_rx_rad": 0.0,
            "disc_passive_stiffness_nm_rad": 115.0 if is_lum else 95.0,
            "disc_passive_damping_nms_rad": 2.8 if is_lum else 2.2,
            "rom_rx_rad": [-0.105, 0.175] if is_lum else [-0.045, 0.075],
            "rom_ry_rad": [-0.087, 0.087] if is_lum else [-0.052, 0.052],
            "rom_rz_rad": [-0.013, 0.013] if is_lum else [-0.038, 0.038],
            "synergy_weights": {
                "spine_sagittal": _MATCHED_SAGITTAL_WEIGHTS[idx],
                "spine_lateral": _LATERAL_WEIGHTS[idx],
                "spine_twist": _TWIST_WEIGHTS[idx],
            },
        })

    bf_anatomy = barefoot_rig.build_barefoot_spec(
        h_scale=h_scale,
        w_scale=w_scale,
        m_scale=m_scale,
        footwear_mode=footwear_mode,
        base_mu=base_mu,
    )

    return {
        "character_code": profile_name,
        "module_version": HANNAH_MODULE_VERSION,
        "sex_mass_profile": "female_de_leva_1996_plumbed",
        "hand_mode": hand_mode,
        "footwear_mode": footwear_mode,
        "stature_m": round(float(stature_m), 4),
        "total_mass_kg": round(float(total_mass_kg), 4),
        "width_bmi_scale": round(w_scale, 4),
        "stance_hip_half_width_m": hip_x,
        "pelvis_root_init_pos_m": [0.0, pel_init_y, pel_init_z],
        "initial_posture_rad": {
            "hip_rx": init_hip_rx,
            "ankle_rx": init_ank_rx,
            "shoulder_abduct_L_ry": -0.090,
            "shoulder_abduct_R_ry": 0.090,
            "elbow_flex": 0.175,
        },
        "pelvis": {
            "body_name": "MTA_Pelvis_Root",
            "mass_kg": m_pelvis,
            "width_m": round(0.286 * w_scale, 5),
            "depth_m": round(0.194 * w_scale, 5),
            "z_span_local_m": [round(-0.045 * h_scale, 5), round(0.085 * h_scale, 5)],
            "com_offset_local_m": [0.0, -0.010, round(0.020 * h_scale, 5)],
            "spine_mount_local_m": [0.0, round(0.028 * w_scale, 5), round(0.085 * h_scale, 5)],
            "hip_mount_L_local_m": [hip_x, 0.0, 0.0],
            "hip_mount_R_local_m": [-hip_x, 0.0, 0.0],
            "stylized_abstract_pelvis_block": True,
        },
        "lower_limb": {
            "thigh_length_m": thigh_L,
            "thigh_mass_kg": m_thigh,
            "thigh_radius_m": round(0.068 * w_scale, 5),
            "thigh_com_z_local_m": round(-0.148 * h_scale, 5),
            "shank_length_m": shank_L,
            "shank_mass_kg": m_shank,
            "shank_radius_m": round(0.046 * w_scale, 5),
            "shank_com_z_local_m": round(-0.178 * h_scale, 5),
            "ankle_height_m": ank_h,
            "hindfoot_mass_kg": m_hf,
            "forefoot_mtp_mass_kg": m_ff,
            "mtp_joint_offset_from_ankle_m": [0.0, round(-0.095 * h_scale, 5), round(-0.050 * h_scale, 5)],
            "heel_pad_box": {
                "pos_from_ankle_m": [0.0, round(0.005 * h_scale, 5), round(-0.060 * h_scale, 5)],
                "half_size_m": [round(0.044 * w_scale, 5), round(0.045 * h_scale, 5), round(0.012 * h_scale, 5)],
            },
            "ball_pad_box": {
                "pos_from_mtp_m": [0.0, round(-0.045 * h_scale, 5), round(-0.011 * h_scale, 5)],
                "half_size_m": [round(0.046 * w_scale, 5), round(0.045 * h_scale, 5), round(0.011 * h_scale, 5)],
            },
            "barefoot_anatomy": bf_anatomy,
            "joint_rom_rad": {
                "hip_rx": [-0.52, 2.09],
                "hip_ry": [-0.70, 0.70],
                "hip_rz": [-0.60, 0.60],
                "knee_rx": [0.0, 2.35],
                "ankle_rx": [-0.65, 0.78],
                "ankle_ry": [-0.40, 0.40],
                "ankle_rz": [-0.30, 0.30],
                "mtp_rx": [-1.10, 0.35],
                "hallux_rx": [-0.85, 0.40],
                "toes_rx": [-0.78, 0.45],
            },
        },
        "spine_17_lamellae": spine_segments,
        "hidden_anterior_chest_mass": {
            "parent_vertebra": "Vert_T6",
            "span_description": "Female anterior soft-tissue inertia proxy spanning T5..T7",
            "mass_kg": m_chest,
            "pos_local_m": [0.0, round(-0.108 * w_scale, 5), 0.0125],
            "box_half_size_m": [0.110, 0.035, 0.055],
            "physics_enabled": m_chest > 0.0,
            "render_visible": False,
        },
        "shoulder_and_arms": {
            "clavicle_parent": "Vert_T2",
            "clavicle_mount_L_local_m": [round(0.028 * w_scale, 5), round(-0.048 * w_scale, 5), 0.012],
            "clavicle_mount_R_local_m": [round(-0.028 * w_scale, 5), round(-0.048 * w_scale, 5), 0.012],
            "clavicle_span_L_m": [round(0.148 * w_scale, 5), round(0.028 * w_scale, 5), 0.0],
            "clavicle_span_R_m": [round(-0.148 * w_scale, 5), round(0.028 * w_scale, 5), 0.0],
            "clavicle_mass_kg": m_clav,
            "clavicle_rom_rad": {"protract_rz": [-0.21, 0.21], "elev_ry": [-0.07, 0.175]},
            "upper_arm_length_m": round(0.278 * h_scale, 5),
            "upper_arm_mass_kg": m_uarm,
            "upper_arm_radius_m": round(0.040 * w_scale, 5),
            "forearm_length_m": round(0.242 * h_scale, 5),
            "forearm_mass_kg": m_farm,
            "forearm_radius_m": round(0.032 * w_scale, 5),
            "hand_length_m": round(0.172 * h_scale, 5),
            "hand_mass_kg": m_hand,
            "hand_half_box_m": [0.016, 0.041, round(0.086 * h_scale, 5)],
            "joint_rom_rad": {
                "sh_rx": [-1.05, 2.80],
                "sh_ry": [-1.57, 1.57],
                "sh_rz": [-1.40, 1.40],
                "elbow_flex_negx": [0.0, 2.53],
                "forearm_twist_rz": [-1.40, 1.40],
                "wrist_rx": [-1.15, 1.15],
                "wrist_ry": [-0.52, 0.35],
            },
        },
        "neck_head_visor": {
            "neck_parent": "Vert_T1",
            "neck_mount_local_m": [0.0, -0.012, round(0.024 * h_scale, 5)],
            "neck_length_m": round(0.075 * h_scale, 5),
            "neck_mass_kg": m_neck,
            "head_length_m": round(0.190 * h_scale, 5),
            "head_skull_mass_kg": m_head,
            "eye_rig_mass_kg": m_eye,
            "eye_rig_offset_in_head_m": [0.0, -0.088, round(0.095 * h_scale, 5)],
            "sight_ray_length_m": 1.60,
            "joint_rom_rad": {
                "neck_rx": [-0.60, 0.70],
                "neck_ry": [-0.55, 0.55],
                "neck_rz": [-1.15, 1.15],
                "eye_rx": [-0.436, 0.436],
                "eye_rz": [-0.436, 0.436],
            },
        },
    }


def default_biological_impedance():
    return {
        "max_arm_linear_stiffness_npm": 1500.0,
        "max_wrist_arm_rot_stiffness_nm_rad": 58.0,
        "knee_rx_kp_nm_rad": 340.0,
        "knee_rx_kd_nms_rad": 36.0,
        "spine_synergy_max_torque_nm": 85.0,
        "ankle_max_torque_nm": 115.0,
        "hip_max_torque_nm": 140.0,
        "knee_max_torque_nm": 150.0,
    }


def build_world_spec(
    world_id,
    duration_s=5.0,
    fps=24,
    sim_timestep_s=0.001,
    floor_friction_mu=0.80,
    character_spec=None,
    task_parameters=None,
):
    """Assemble and return a complete Single-World JSON dict."""
    c_spec = character_spec if character_spec is not None else build_character_spec(base_mu=floor_friction_mu)
    if "barefoot_anatomy" in c_spec.get("lower_limb", {}):
        fmode = c_spec.get("footwear_mode", barefoot_rig.DEFAULT_FOOTWEAR_MODE)
        c_spec["lower_limb"]["barefoot_anatomy"]["wrapper_params"] = barefoot_rig.get_footwear_wrapper_params(
            footwear_mode=fmode, base_mu=floor_friction_mu
        )
    total_frames = int(round(float(duration_s) * int(fps)))
    world = {
        "world_id": world_id,
        "schema_ref": "swm-kopfbild-schema-v1.4",
        "hannah_module_version": HANNAH_MODULE_VERSION,
        "coordinate_convention": {
            "up_axis": "+Z",
            "anterior_forward_axis": "-Y",
            "left_side_axis": "+X",
            "right_side_axis": "-X",
            "units": {"length": "m", "mass": "kg", "angle": "rad", "force": "N", "torque": "Nm"},
        },
        "environment": {
            "gravity_mps2": [0.0, 0.0, -9.81],
            "floor_z_m": 0.0,
            "floor_friction_mu": float(floor_friction_mu),
            "fps": int(fps),
            "sim_timestep_s": float(sim_timestep_s),
            "duration_s": float(duration_s),
            "total_frames": total_frames,
        },
        "character_anthropometry": c_spec,
        "biological_impedance_limits": default_biological_impedance(),
        "task_parameters": task_parameters if task_parameters is not None else {},
    }
    return world


def save_world_spec(world, path):
    raw = (json.dumps(world, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    with open(path, "wb") as f:
        f.write(raw)
    sha256_hex = hashlib.sha256(raw).hexdigest()
    return sha256_hex, sha256_hex[:8]


def load_and_verify_world(path, expected_sha8=None):
    with open(path, "rb") as f:
        raw = f.read()
    sha256_hex = hashlib.sha256(raw).hexdigest()
    sha8 = sha256_hex[:8]
    if expected_sha8 and sha8 != expected_sha8:
        raise RuntimeError(f"SHA8 Handshake MISMATCH on {path}: got {sha8}, expected {expected_sha8}")
    return json.loads(raw.decode("utf-8")), sha256_hex, sha8


def get_neutral_stand_pose(world=None):
    """Return a clean mutable starting-pose dict (`pelvis_pos_m`, `pelvis_quat_wxyz`, `joints_rad`)."""
    anthro = (world["character_anthropometry"] if world else build_character_spec())
    ip = anthro["initial_posture_rad"]
    joints = {}
    for side in ("L", "R"):
        joints[f"hip_{side}_rx"] = float(ip["hip_rx"])
        joints[f"hip_{side}_ry"] = 0.0
        joints[f"hip_{side}_rz"] = 0.0
        joints[f"knee_{side}_rx"] = 0.0
        joints[f"ankle_{side}_rx"] = float(ip["ankle_rx"])
        joints[f"ankle_{side}_ry"] = 0.0
        joints[f"ankle_{side}_rz"] = 0.0
        joints[f"mtp_{side}_rx"] = 0.0
        joints[f"hallux_{side}_rx"] = 0.0
        joints[f"toes_{side}_rx"] = 0.0
        joints[f"clav_{side}_rz"] = 0.0
        joints[f"clav_{side}_ry"] = 0.0
        joints[f"sh_{side}_rx"] = 0.0
        joints[f"sh_{side}_ry"] = float(ip[f"shoulder_abduct_{side}_ry"])
        joints[f"sh_{side}_rz"] = 0.0
        joints[f"elbow_{side}_flex"] = float(ip["elbow_flex"])
        joints[f"forearm_{side}_twist"] = 0.0
        joints[f"wrist_{side}_rx"] = 0.0
        joints[f"wrist_{side}_ry"] = 0.0

    for seg in anthro["spine_17_lamellae"]:
        lvl = seg["level"]
        joints[f"sp_{lvl}_rx"] = float(seg["neutral_rx_rad"])
        joints[f"sp_{lvl}_ry"] = 0.0
        joints[f"sp_{lvl}_rz"] = 0.0

    for ax in ("rx", "ry", "rz"):
        joints[f"neck_{ax}"] = 0.0
    joints["eye_rx"] = 0.0
    joints["eye_rz"] = 0.0

    return {
        "pelvis_pos_m": list(anthro["pelvis_root_init_pos_m"]),
        "pelvis_quat_wxyz": [1.0, 0.0, 0.0, 0.0],
        "joints_rad": joints,
    }


# ==============================================================================
# 2. MUJOCO MJCF BUILDER, POSE APPLIER & HARD-CHECKLIST AUDITOR
# ==============================================================================
def box_diaginertia(mass, half_xyz):
    hx, hy, hz = half_xyz
    lx, ly, lz = 2.0 * hx, 2.0 * hy, 2.0 * hz
    ixx = (mass / 12.0) * (ly * ly + lz * lz)
    iyy = (mass / 12.0) * (lx * lx + lz * lz)
    izz = (mass / 12.0) * (lx * lx + ly * ly)
    return [max(ixx, 1e-5), max(iyy, 1e-5), max(izz, 1e-5)]


def cyl_z_diaginertia(mass, radius, length):
    ixx = (mass / 12.0) * (3.0 * radius * radius + length * length)
    izz = 0.5 * mass * radius * radius
    return [max(ixx, 1e-5), max(ixx, 1e-5), max(izz, 1e-5)]


def fmt_vec(vals):
    return " ".join(f"{float(v):.6f}" for v in vals)


def quat_to_euler_xyz(quat_wxyz):
    w, x, y, z = quat_wxyz
    rx = math.atan2(2.0 * (w * x + y * z), 1.0 - 2.0 * (x * x + y * y))
    sinp = 2.0 * (w * y - z * x)
    ry = math.copysign(math.pi / 2.0, sinp) if abs(sinp) >= 1.0 else math.asin(sinp)
    rz = math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z))
    return [rx, ry, rz]


def build_mjcf_xml(world, extra_worldbody_xml="", extra_actuators_xml=""):
    """Generate complete MJCF XML for Hannah + optional task props."""
    env = world["environment"]
    anthro = world["character_anthropometry"]
    pel = anthro["pelvis"]
    ll = anthro["lower_limb"]
    rom_ll = ll["joint_rom_rad"]
    spine_list = anthro["spine_17_lamellae"]
    h_chest = anthro["hidden_anterior_chest_mass"]
    sh = anthro["shoulder_and_arms"]
    rom_sh = sh["joint_rom_rad"]
    nh = anthro["neck_head_visor"]
    rom_nh = nh["joint_rom_rad"]
    imp = world["biological_impedance_limits"]

    mu = float(env["floor_friction_mu"])
    dt = float(env["sim_timestep_s"])
    grav = env["gravity_mps2"]

    lines = [
        f'<mujoco model="{world["world_id"]}">',
        '  <compiler angle="radian" coordinate="local" inertiafromgeom="false"/>',
        f'  <option timestep="{dt:.5f}" gravity="{fmt_vec(grav)}" integrator="implicit"/>',
        "  <default>",
        '    <joint limited="true" armature="0.012" damping="1.8" solreflimit="0.008 1.0" solimplimit="0.97 0.995 0.0005"/>',
        '    <geom contype="0" conaffinity="1" friction="0.80 0.01 0.002" solref="0.014 1.0" solimp="0.93 0.98 0.001"/>',
        "  </default>",
        "  <worldbody>",
        f'    <geom name="Lab_Floor" type="plane" pos="0 0 {float(env["floor_z_m"]):.6f}" size="3.0 3.0 0.05" contype="1" conaffinity="1" friction="{mu:.4f} 0.01 0.002"/>',
    ]
    if extra_worldbody_xml:
        lines.append(extra_worldbody_xml)

    p_init = anthro["pelvis_root_init_pos_m"]
    p_w = pel["width_m"] * 0.5
    p_d = pel["depth_m"] * 0.5
    p_z0, p_z1 = pel["z_span_local_m"]
    p_hz = 0.5 * (p_z1 - p_z0)
    p_zc = 0.5 * (p_z0 + p_z1)
    p_mass = float(pel["mass_kg"])
    p_iner = box_diaginertia(p_mass, [p_w, p_d, p_hz])

    lines.append(f'    <body name="MTA_Pelvis_Root" pos="{fmt_vec(p_init)}">')
    lines.append('      <freejoint name="root_free"/>')
    lines.append(f'      <inertial pos="{fmt_vec(pel["com_offset_local_m"])}" mass="{p_mass:.6f}" diaginertia="{fmt_vec(p_iner)}"/>')
    lines.append(f'      <geom name="Geom_Pelvis_Block" type="box" pos="0 0 {p_zc:.5f}" size="{p_w:.5f} {p_d:.5f} {p_hz:.5f}"/>')

    for side, hip_mount in [("L", pel["hip_mount_L_local_m"]), ("R", pel["hip_mount_R_local_m"])]:
        th_L, th_m, th_r = float(ll["thigh_length_m"]), float(ll["thigh_mass_kg"]), float(ll["thigh_radius_m"])
        sh_L, sh_m, sh_r = float(ll["shank_length_m"]), float(ll["shank_mass_kg"]), float(ll["shank_radius_m"])
        hf_m, ff_m = float(ll["hindfoot_mass_kg"]), float(ll["forefoot_mtp_mass_kg"])
        heel_box, ball_box = ll["heel_pad_box"], ll["ball_pad_box"]

        lines.append(f'      <body name="Thigh_{side}" pos="{fmt_vec(hip_mount)}">')
        lines.append(f'        <joint name="hip_{side}_rx" type="hinge" axis="1 0 0" range="{fmt_vec(rom_ll["hip_rx"])}" damping="5.0" armature="0.035"/>')
        lines.append(f'        <joint name="hip_{side}_ry" type="hinge" axis="0 1 0" range="{fmt_vec(rom_ll["hip_ry"])}" damping="5.0" armature="0.035"/>')
        lines.append(f'        <joint name="hip_{side}_rz" type="hinge" axis="0 0 1" range="{fmt_vec(rom_ll["hip_rz"])}" damping="3.5" armature="0.025"/>')
        lines.append(f'        <inertial pos="0 0 {float(ll["thigh_com_z_local_m"]):.6f}" mass="{th_m:.6f}" diaginertia="{fmt_vec(cyl_z_diaginertia(th_m, th_r, th_L))}"/>')
        lines.append(f'        <geom name="Geom_Thigh_{side}" type="capsule" fromto="0 0 0 0 0 {-th_L:.5f}" size="{th_r:.4f}"/>')

        lines.append(f'        <body name="Shank_{side}" pos="0 0 {-th_L:.6f}">')
        lines.append(f'          <joint name="knee_{side}_rx" type="hinge" axis="1 0 0" range="{fmt_vec(rom_ll["knee_rx"])}" damping="4.0" armature="0.025"/>')
        lines.append(f'          <inertial pos="0 0 {float(ll["shank_com_z_local_m"]):.6f}" mass="{sh_m:.6f}" diaginertia="{fmt_vec(cyl_z_diaginertia(sh_m, sh_r, sh_L))}"/>')
        lines.append(f'          <geom name="Geom_Shank_{side}" type="capsule" fromto="0 0 0 0 0 {-sh_L:.5f}" size="{sh_r:.4f}"/>')

        if "barefoot_anatomy" in ll:
            barefoot_rig.append_mjcf_foot_xml(lines, side, sh_L, ll, rom_ll, mu, fmt_vec, box_diaginertia)
        else:
            lines.append(f'          <body name="Hindfoot_{side}" pos="0 0 {-sh_L:.6f}">')
            lines.append(f'            <joint name="ankle_{side}_rx" type="hinge" axis="1 0 0" range="{fmt_vec(rom_ll["ankle_rx"])}" damping="4.0" armature="0.020"/>')
            lines.append(f'            <joint name="ankle_{side}_ry" type="hinge" axis="0 1 0" range="{fmt_vec(rom_ll["ankle_ry"])}" damping="3.0" armature="0.015"/>')
            lines.append(f'            <joint name="ankle_{side}_rz" type="hinge" axis="0 0 1" range="{fmt_vec(rom_ll["ankle_rz"])}" damping="2.2" armature="0.012"/>')
            lines.append(f'            <inertial pos="0 0.005 -0.035" mass="{hf_m:.6f}" diaginertia="{fmt_vec(box_diaginertia(hf_m, [0.045, 0.060, 0.025]))}"/>')
            lines.append(f'            <geom name="Feel_Sole_Heel_Pad_{side}" type="box" pos="{fmt_vec(heel_box["pos_from_ankle_m"])}" size="{fmt_vec(heel_box["half_size_m"])}" contype="1" conaffinity="1" friction="{mu:.4f} 0.01 0.002"/>')
            lines.append(f'            <body name="Forefoot_MTP_{side}" pos="{fmt_vec(ll["mtp_joint_offset_from_ankle_m"])}">')
            lines.append(f'              <joint name="mtp_{side}_rx" type="hinge" axis="1 0 0" range="{fmt_vec(rom_ll["mtp_rx"])}" stiffness="45.0" springref="0.0" damping="2.8" armature="0.008"/>')
            lines.append(f'              <inertial pos="0 -0.040 -0.008" mass="{ff_m:.6f}" diaginertia="{fmt_vec(box_diaginertia(ff_m, [0.046, 0.050, 0.015]))}"/>')
            lines.append(f'              <geom name="Feel_Sole_Ball_Pad_{side}" type="box" pos="{fmt_vec(ball_box["pos_from_mtp_m"])}" size="{fmt_vec(ball_box["half_size_m"])}" contype="1" conaffinity="1" friction="{mu:.4f} 0.01 0.002"/>')
            lines.append("            </body>")
            lines.append("          </body>")
        lines.append("        </body>")
        lines.append("      </body>")

    indent = "      "
    for idx, seg in enumerate(spine_list):
        vname, lvl = seg["name"], seg["level"]
        is_lum = seg["region"] == "lumbar"
        mount_pos = pel["spine_mount_local_m"] if idx == 0 else [0.0, 0.0, spine_list[idx - 1]["slice_height_m"]]
        vmass = float(seg["mass_kg"])
        vw, vd, vh = 0.5 * float(seg["octagon_width_m"]), 0.5 * float(seg["octagon_depth_m"]), 0.5 * float(seg["slice_height_m"])
        lam_c = seg["lamella_center_local_m"]

        k_xy = float(seg["disc_passive_stiffness_nm_rad"]) + (65.0 if is_lum else 55.0)
        k_rz = 850.0 if is_lum else 210.0
        d_disc = float(seg["disc_passive_damping_nms_rad"]) + 2.2
        rx0 = float(seg["neutral_rx_rad"])

        lines.append(f'{indent}<body name="{vname}" pos="{fmt_vec(mount_pos)}">')
        lines.append(f'{indent}  <joint name="sp_{lvl}_rx" type="hinge" axis="1 0 0" range="{fmt_vec(seg["rom_rx_rad"])}" stiffness="{k_xy:.2f}" springref="{rx0:.6f}" damping="{d_disc:.2f}" armature="0.010"/>')
        lines.append(f'{indent}  <joint name="sp_{lvl}_ry" type="hinge" axis="0 1 0" range="{fmt_vec(seg["rom_ry_rad"])}" stiffness="{k_xy:.2f}" springref="0.0" damping="{d_disc:.2f}" armature="0.010"/>')
        lines.append(f'{indent}  <joint name="sp_{lvl}_rz" type="hinge" axis="0 0 1" range="{fmt_vec(seg["rom_rz_rad"])}" stiffness="{k_rz:.2f}" springref="0.0" damping="{d_disc:.2f}" armature="0.008"/>')
        lines.append(f'{indent}  <inertial pos="{fmt_vec(seg["slice_com_offset_local_m"])}" mass="{vmass:.6f}" diaginertia="{fmt_vec(box_diaginertia(vmass, [vw, vd, vh]))}"/>')
        lines.append(f'{indent}  <geom name="Geom_{vname}" type="box" pos="{fmt_vec(lam_c)}" size="{vw:.5f} {vd:.5f} {(vh - 0.0011):.5f}"/>')

        if vname == h_chest["parent_vertebra"] and h_chest["physics_enabled"]:
            cmass = float(h_chest["mass_kg"])
            lines.append(f'{indent}  <body name="Hidden_Chest_Mass_T5_T7" pos="{fmt_vec(h_chest["pos_local_m"])}">')
            lines.append(f'{indent}    <inertial pos="0 0 0" mass="{cmass:.6f}" diaginertia="{fmt_vec(box_diaginertia(cmass, h_chest["box_half_size_m"]))}"/>')
            lines.append(f"{indent}  </body>")

        if vname == sh["clavicle_parent"]:
            for side, c_mount, c_span in [
                ("L", sh["clavicle_mount_L_local_m"], sh["clavicle_span_L_m"]),
                ("R", sh["clavicle_mount_R_local_m"], sh["clavicle_span_R_m"]),
            ]:
                cm = float(sh["clavicle_mass_kg"])
                u_L, u_m = float(sh["upper_arm_length_m"]), float(sh["upper_arm_mass_kg"])
                f_L, f_m = float(sh["forearm_length_m"]), float(sh["forearm_mass_kg"])
                hm = float(sh["hand_mass_kg"])
                abduct_ref = -0.090 if side == "L" else 0.090
                c_mid = [0.5 * v for v in c_span]

                lines.append(f'{indent}  <body name="MTA_Clavicle_{side}" pos="{fmt_vec(c_mount)}">')
                lines.append(f'{indent}    <joint name="clav_{side}_rz" type="hinge" axis="0 0 1" range="{fmt_vec(sh["clavicle_rom_rad"]["protract_rz"])}" stiffness="38.0" damping="3.0" armature="0.006"/>')
                lines.append(f'{indent}    <joint name="clav_{side}_ry" type="hinge" axis="0 1 0" range="{fmt_vec(sh["clavicle_rom_rad"]["elev_ry"])}" stiffness="45.0" damping="3.0" armature="0.006"/>')
                lines.append(f'{indent}    <inertial pos="{fmt_vec(c_mid)}" mass="{cm:.6f}" diaginertia="{fmt_vec(box_diaginertia(cm, [0.070, 0.020, 0.015]))}"/>')

                lines.append(f'{indent}    <body name="UpperArm_{side}" pos="{fmt_vec(c_span)}">')
                lines.append(f'{indent}      <joint name="sh_{side}_rx" type="hinge" axis="1 0 0" range="{fmt_vec(rom_sh["sh_rx"])}" stiffness="28.0" springref="0.0" damping="3.0" armature="0.008"/>')
                lines.append(f'{indent}      <joint name="sh_{side}_ry" type="hinge" axis="0 1 0" range="{fmt_vec(rom_sh["sh_ry"])}" stiffness="30.0" springref="{abduct_ref:.5f}" damping="3.0" armature="0.008"/>')
                lines.append(f'{indent}      <joint name="sh_{side}_rz" type="hinge" axis="0 0 1" range="{fmt_vec(rom_sh["sh_rz"])}" stiffness="20.0" springref="0.0" damping="2.0" armature="0.006"/>')
                lines.append(f'{indent}      <inertial pos="0 0 {(-0.48 * u_L):.5f}" mass="{u_m:.6f}" diaginertia="{fmt_vec(cyl_z_diaginertia(u_m, float(sh["upper_arm_radius_m"]), u_L))}"/>')

                lines.append(f'{indent}      <body name="Forearm_{side}" pos="0 0 {-u_L:.6f}">')
                lines.append(f'{indent}        <joint name="elbow_{side}_flex" type="hinge" axis="-1 0 0" range="{fmt_vec(rom_sh["elbow_flex_negx"])}" stiffness="22.0" springref="0.175" damping="2.2" armature="0.006"/>')
                lines.append(f'{indent}        <joint name="forearm_{side}_twist" type="hinge" axis="0 0 1" range="{fmt_vec(rom_sh["forearm_twist_rz"])}" stiffness="14.0" springref="0.0" damping="1.4" armature="0.004"/>')
                lines.append(f'{indent}        <inertial pos="0 0 {(-0.47 * f_L):.5f}" mass="{f_m:.6f}" diaginertia="{fmt_vec(cyl_z_diaginertia(f_m, float(sh["forearm_radius_m"]), f_L))}"/>')

                lines.append(f'{indent}        <body name="Hand_{side}" pos="0 0 {-f_L:.6f}">')
                lines.append(f'{indent}          <joint name="wrist_{side}_rx" type="hinge" axis="1 0 0" range="{fmt_vec(rom_sh["wrist_rx"])}" stiffness="12.0" springref="0.0" damping="1.0" armature="0.003"/>')
                lines.append(f'{indent}          <joint name="wrist_{side}_ry" type="hinge" axis="0 1 0" range="{fmt_vec(rom_sh["wrist_ry"])}" stiffness="12.0" springref="0.0" damping="1.0" armature="0.003"/>')
                lines.append(f'{indent}          <inertial pos="0 0 -0.075" mass="{hm:.6f}" diaginertia="{fmt_vec(box_diaginertia(hm, sh["hand_half_box_m"]))}"/>')
                lines.append(f"{indent}        </body>")
                lines.append(f"{indent}      </body>")
                lines.append(f"{indent}    </body>")
                lines.append(f"{indent}  </body>")

        indent += "  "

    nk_m, nk_L = float(nh["neck_mass_kg"]), float(nh["neck_length_m"])
    hd_m, ey_m = float(nh["head_skull_mass_kg"]), float(nh["eye_rig_mass_kg"])

    lines.append(f'{indent}<body name="Neck_Core" pos="{fmt_vec(nh["neck_mount_local_m"])}">')
    lines.append(f'{indent}  <joint name="neck_rx" type="hinge" axis="1 0 0" range="{fmt_vec(rom_nh["neck_rx"])}" stiffness="28.0" damping="3.2" armature="0.005"/>')
    lines.append(f'{indent}  <joint name="neck_ry" type="hinge" axis="0 1 0" range="{fmt_vec(rom_nh["neck_ry"])}" stiffness="28.0" damping="3.2" armature="0.005"/>')
    lines.append(f'{indent}  <joint name="neck_rz" type="hinge" axis="0 0 1" range="{fmt_vec(rom_nh["neck_rz"])}" stiffness="22.0" damping="2.5" armature="0.005"/>')
    lines.append(f'{indent}  <inertial pos="0 -0.010 {(0.5 * nk_L):.5f}" mass="{nk_m:.6f}" diaginertia="{fmt_vec(cyl_z_diaginertia(nk_m, 0.048, nk_L))}"/>')

    lines.append(f'{indent}  <body name="V6_Visor_Head" pos="0 -0.008 {nk_L:.6f}">')
    lines.append(f'{indent}    <inertial pos="0 -0.018 0.092" mass="{hd_m:.6f}" diaginertia="{fmt_vec(box_diaginertia(hd_m, [0.078, 0.095, 0.095]))}"/>')
    lines.append(f'{indent}    <body name="MTA_Eye_Rig_2DOF" pos="{fmt_vec(nh["eye_rig_offset_in_head_m"])}">')
    lines.append(f'{indent}      <joint name="eye_rx" type="hinge" axis="1 0 0" range="{fmt_vec(rom_nh["eye_rx"])}" stiffness="4.5" damping="0.4" armature="0.001"/>')
    lines.append(f'{indent}      <joint name="eye_rz" type="hinge" axis="0 0 1" range="{fmt_vec(rom_nh["eye_rz"])}" stiffness="4.5" damping="0.4" armature="0.001"/>')
    lines.append(f'{indent}      <inertial pos="0 0 0" mass="{ey_m:.6f}" diaginertia="{fmt_vec(box_diaginertia(ey_m, [0.025, 0.015, 0.015]))}"/>')
    lines.append(f"{indent}    </body>")
    lines.append(f"{indent}  </body>")
    lines.append(f"{indent}</body>")

    for _ in range(len(spine_list)):
        indent = indent[:-2]
        lines.append(f"{indent}</body>")

    lines.append("    </body>")
    lines.append("  </worldbody>")

    lines.append("  <tendon>")
    for syn_name, axis_sfx, bow_scale in [
        ("syn_spine_sagittal", "rx", 16.25),
        ("syn_spine_lateral", "ry", 16.25),
        ("syn_spine_twist", "rz", 12.0),
    ]:
        lines.append(f'    <fixed name="{syn_name}">')
        for seg in spine_list:
            lvl = seg["level"]
            w = bow_scale * float(seg["synergy_weights"][syn_name.replace("syn_", "")])
            lines.append(f'      <joint joint="sp_{lvl}_{axis_sfx}" coef="{w:.5f}"/>')
        lines.append("    </fixed>")
    lines.append("  </tendon>")

    ank_lim = float(imp["ankle_max_torque_nm"])
    kne_lim = float(imp["knee_max_torque_nm"])
    hip_lim = float(imp["hip_max_torque_nm"])
    sp_lim = float(imp["spine_synergy_max_torque_nm"])

    lines.append("  <actuator>")
    for side in ["L", "R"]:
        lines.append(f'    <motor name="act_hip_{side}_rx" joint="hip_{side}_rx" ctrlrange="{-hip_lim:.1f} {hip_lim:.1f}" gear="1"/>')
        lines.append(f'    <motor name="act_hip_{side}_ry" joint="hip_{side}_ry" ctrlrange="{-hip_lim:.1f} {hip_lim:.1f}" gear="1"/>')
        lines.append(f'    <motor name="act_hip_{side}_rz" joint="hip_{side}_rz" ctrlrange="-65.0 65.0" gear="1"/>')
        lines.append(f'    <motor name="act_knee_{side}_rx" joint="knee_{side}_rx" ctrlrange="{-kne_lim:.1f} {kne_lim:.1f}" gear="1"/>')
        lines.append(f'    <motor name="act_ankle_{side}_rx" joint="ankle_{side}_rx" ctrlrange="{-ank_lim:.1f} {ank_lim:.1f}" gear="1"/>')
        lines.append(f'    <motor name="act_ankle_{side}_ry" joint="ankle_{side}_ry" ctrlrange="-75.0 75.0" gear="1"/>')
        lines.append(f'    <motor name="act_ankle_{side}_rz" joint="ankle_{side}_rz" ctrlrange="-45.0 45.0" gear="1"/>')
        lines.append(f'    <motor name="act_mtp_{side}_rx" joint="mtp_{side}_rx" ctrlrange="-25.0 45.0" gear="1"/>')
    lines.append(f'    <motor name="act_spine_sagittal" tendon="syn_spine_sagittal" ctrlrange="{-sp_lim:.1f} {sp_lim:.1f}" gear="1.0"/>')
    lines.append(f'    <motor name="act_spine_lateral" tendon="syn_spine_lateral" ctrlrange="{-sp_lim:.1f} {sp_lim:.1f}" gear="1.0"/>')
    lines.append('    <motor name="act_spine_twist" tendon="syn_spine_twist" ctrlrange="-55.0 55.0" gear="1.0"/>')
    lines.append('    <motor name="act_neck_rx" joint="neck_rx" ctrlrange="-25.0 25.0" gear="1"/>')
    lines.append('    <motor name="act_neck_ry" joint="neck_ry" ctrlrange="-25.0 25.0" gear="1"/>')
    lines.append('    <motor name="act_neck_rz" joint="neck_rz" ctrlrange="-20.0 20.0" gear="1"/>')
    if extra_actuators_xml:
        lines.append(extra_actuators_xml)
    lines.append("  </actuator>")
    lines.append("</mujoco>")
    return "\n".join(lines)


def audit_mjcf_hard_checklist(xml_str, expected_character_mass_kg, extra_prop_mass_kg=0.0):
    """Enforce SWM-7 Hard-Checklist & Anti-Self-Deception Firewall (SWM-METHOD-008b)."""
    root = ET.fromstring(xml_str)
    compiler = root.find("compiler")
    if compiler is None or compiler.attrib.get("angle") != "radian":
        raise AssertionError("HARD-CHECKLIST FAIL: Missing <compiler angle='radian'/>!")

    eq = root.find("equality")
    if eq is not None and len(list(eq)) > 0:
        raise AssertionError("FIREWALL FAIL: Skyhook / equality constraint detected!")

    masses = [float(el.attrib["mass"]) for el in root.iter("inertial")]
    total_mass = sum(masses)
    target_total = float(expected_character_mass_kg) + float(extra_prop_mass_kg)
    if abs(total_mass - target_total) > 1e-2:
        raise AssertionError(
            f"MASS AUDIT FAIL: Sum of MJCF bodies = {total_mass:.4f} kg != {target_total:.4f} kg"
        )

    joint_names = [j.attrib.get("name", "") for j in root.iter("joint")]
    for bad in ("wrist_L_rz", "wrist_R_rz"):
        if bad in joint_names:
            raise AssertionError(f"ANATOMY FAIL: Illegal axial wrist joint {bad} found!")

    return {
        "compiler_angle_radian": True,
        "zero_skyhooks_verified": True,
        "zero_wrist_axial_rz_verified": True,
        "inertial_body_count": len(masses),
        "verified_total_mass_kg": round(total_mass, 5),
    }


def apply_pose_to_mujoco(model, data, pose_dict, mujoco_pkg):
    """Write a `pose_dict` (`pelvis_pos_m`, `pelvis_quat_wxyz`, `joints_rad`) into `data.qpos`."""
    root_jid = mujoco_pkg.mj_name2id(model, mujoco_pkg.mjtObj.mjOBJ_JOINT, "root_free")
    r_adr = model.jnt_qposadr[root_jid]
    data.qpos[r_adr : r_adr + 3] = pose_dict["pelvis_pos_m"]
    data.qpos[r_adr + 3 : r_adr + 7] = pose_dict["pelvis_quat_wxyz"]
    for jname, val in pose_dict["joints_rad"].items():
        jid = mujoco_pkg.mj_name2id(model, mujoco_pkg.mjtObj.mjOBJ_JOINT, jname)
        if jid >= 0:
            data.qpos[model.jnt_qposadr[jid]] = float(val)
    mujoco_pkg.mj_forward(model, data)


def compute_hill_strain(theta, theta_neutral, rom_pair, u_act, u_ext):
    lo, hi = rom_pair
    half_span = max(0.5 * (hi - lo), 1e-4)
    norm_exc = abs(theta - theta_neutral) / half_span
    s_passive = 0.52 * (norm_exc ** 2.4)
    return float(min(1.5, s_passive + 0.44 * min(1.0, abs(u_act)) + 0.50 * min(1.0, abs(u_ext))))


def dump_simple_yaml(data, indent=0):
    sp = "  " * indent
    out = []
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, (dict, list)) and len(v) > 0:
                out.append(f"{sp}{k}:")
                out.append(dump_simple_yaml(v, indent + 1))
            elif isinstance(v, list) and len(v) == 0:
                out.append(f"{sp}{k}: []")
            elif isinstance(v, bool):
                out.append(f"{sp}{k}: {'true' if v else 'false'}")
            elif isinstance(v, float):
                out.append(f"{sp}{k}: {v:.5f}")
            elif v is None:
                out.append(f"{sp}{k}: null")
            elif isinstance(v, str):
                out.append(f'{sp}{k}: "{v}"')
            else:
                out.append(f"{sp}{k}: {v}")
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                first = True
                for k, v in item.items():
                    prefix = f"{sp}- " if first else f"{sp}  "
                    first = False
                    if isinstance(v, float):
                        out.append(f"{prefix}{k}: {v:.5f}")
                    elif isinstance(v, str):
                        out.append(f'{prefix}{k}: "{v}"')
                    elif isinstance(v, list):
                        out.append(f"{prefix}{k}: [{', '.join(str(x) for x in v)}]")
                    else:
                        out.append(f"{prefix}{k}: {v}")
            else:
                out.append(f"{sp}- {item}")
    return "\n".join(out)


# ==============================================================================
# 3. 24-FPS NYQUIST GUARD & FAST BLENDER 5.1.2 WORKBENCH / EEVEE RENDERER
# ==============================================================================
def unwrap_angle_rad(curr, prev):
    diff = curr - prev
    while diff > math.pi:
        curr -= 2.0 * math.pi
        diff = curr - prev
    while diff < -math.pi:
        curr += 2.0 * math.pi
        diff = curr - prev
    return curr


def run_24fps_nyquist_guard(world, traj, guard_yaml_path):
    frames = traj["frames"]
    max_joint_delta_deg = 0.0
    worst_joint_name = "none"
    worst_joint_frame = 1
    max_head_delta_deg = 0.0
    worst_head_frame = 1

    prev_joints = None
    prev_h = None
    spine_levels = [s["level"] for s in world["character_anthropometry"]["spine_17_lamellae"]]

    for fr in frames:
        fno = int(fr["frame"])
        jmap = fr["joints_rad"]
        pel_rpy = fr["pelvis_rpy_rad"]
        hd_rx = float(pel_rpy[0]) + sum(float(jmap[f"sp_{l}_rx"]) for l in spine_levels) + float(jmap["neck_rx"])
        hd_ry = float(pel_rpy[1]) + sum(float(jmap[f"sp_{l}_ry"]) for l in spine_levels) + float(jmap["neck_ry"])
        hd_rz = float(pel_rpy[2]) + sum(float(jmap[f"sp_{l}_rz"]) for l in spine_levels) + float(jmap["neck_rz"])

        if prev_joints is not None:
            for jn, val in jmap.items():
                u_val = unwrap_angle_rad(float(val), prev_joints[jn])
                d_deg = abs(math.degrees(u_val - prev_joints[jn]))
                prev_joints[jn] = u_val
                if d_deg > max_joint_delta_deg:
                    max_joint_delta_deg, worst_joint_name, worst_joint_frame = d_deg, jn, fno

            ux = unwrap_angle_rad(hd_rx, prev_h[0])
            uy = unwrap_angle_rad(hd_ry, prev_h[1])
            uz = unwrap_angle_rad(hd_rz, prev_h[2])
            h_deg = math.degrees(math.sqrt((ux - prev_h[0]) ** 2 + (uy - prev_h[1]) ** 2 + (uz - prev_h[2]) ** 2))
            prev_h = (ux, uy, uz)
            if h_deg > max_head_delta_deg:
                max_head_delta_deg, worst_head_frame = h_deg, fno
        else:
            prev_joints = {jn: float(val) for jn, val in jmap.items()}
            prev_h = (hd_rx, hd_ry, hd_rz)

    guard_pass = (max_joint_delta_deg <= 8.0) and (max_head_delta_deg <= 2.3)
    report_obj = {
        "guard_id": f"swm_rsi2_24fps_guard_{world['world_id']}",
        "world_spec_sha8": traj["world_spec_sha8"],
        "overall_guard_verdict": "PASS" if guard_pass else "FAIL",
        "max_joint_delta_deg_per_frame": round(max_joint_delta_deg, 5),
        "worst_joint_name": worst_joint_name,
        "worst_joint_frame": worst_joint_frame,
        "joint_limit_deg_per_frame": 8.0,
        "max_head_vestibular_delta_deg_per_frame": round(max_head_delta_deg, 5),
        "worst_head_frame": worst_head_frame,
        "head_vestibular_limit_deg_per_frame": 2.3,
    }
    with open(guard_yaml_path, "w", encoding="utf-8") as f:
        f.write(dump_simple_yaml(report_obj) + "\n")
    if not guard_pass:
        raise RuntimeError(f"24-FPS Guard FAIL: joint={max_joint_delta_deg:.2f} deg/f, head={max_head_delta_deg:.2f} deg/f")
    return max_joint_delta_deg, max_head_delta_deg


def find_blender_executable(explicit_path=""):
    if explicit_path and os.path.isfile(explicit_path):
        return explicit_path
    env_bin = os.environ.get("BLENDER_EXE", "")
    if env_bin and os.path.isfile(env_bin):
        return env_bin
    which_bin = shutil.which("blender")
    if which_bin:
        return which_bin
    candidates = [
        r"C:\Program Files\Blender Foundation\Blender 5.1\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 5.1.2\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe",
    ]
    for pat in [r"C:\Program Files\Blender Foundation\Blender*\blender.exe", r"C:\Blender*\blender.exe"]:
        candidates.extend(sorted(glob.glob(pat), reverse=True))
    for c in candidates:
        if os.path.isfile(c):
            return c
    return ""


def _find_ffmpeg_binary():
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        try:
            import imageio_ffmpeg
            ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            ffmpeg_bin = ""
    return ffmpeg_bin or ""


def stitch_pngs_to_mp4(png_dir, mp4_path, fps=24):
    ffmpeg_bin = _find_ffmpeg_binary()
    if ffmpeg_bin:
        cmd = [
            ffmpeg_bin, "-y", "-framerate", str(fps),
            "-i", os.path.join(png_dir, "frame_%04d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", mp4_path,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        return "ffmpeg_host"
    return ""


def stitch_split3_mp4(mp4_hull, mp4_muscles, mp4_sensors, out_split3_mp4):
    """Stitch synchronized 3-panel side-by-side overview (Hull | Muscles | Sensors) via FFmpeg."""
    ffmpeg_bin = _find_ffmpeg_binary()
    if not ffmpeg_bin:
        return ""
    if os.path.isfile(out_split3_mp4):
        os.remove(out_split3_mp4)
    filt = (
        "[0:v]scale=640:360[v0];"
        "[1:v]scale=640:360[v1];"
        "[2:v]scale=640:360[v2];"
        "[v0][v1][v2]hstack=inputs=3[vout]"
    )
    cmd = [
        ffmpeg_bin, "-y",
        "-i", mp4_hull,
        "-i", mp4_muscles,
        "-i", mp4_sensors,
        "-filter_complex", filt,
        "-map", "[vout]",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        "-preset", "veryfast",
        out_split3_mp4,
    ]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return out_split3_mp4 if (res.returncode == 0 and os.path.isfile(out_split3_mp4)) else ""


def _normalize_blender_mp4(target_mp4):
    if os.path.isfile(target_mp4):
        return target_mp4
    base_no_ext = os.path.splitext(target_mp4)[0]
    candidates = sorted(glob.glob(base_no_ext + "*.mp4"), key=os.path.getmtime, reverse=True)
    if candidates:
        os.replace(candidates[0], target_mp4)
    return target_mp4 if os.path.isfile(target_mp4) else ""


VIEW_FILE_TAG = {
    "hull": "01_hull",
    "muscles": "02_muscles",
    "sensors": "03_sensors",
}


def render_trajectory_video(
    world_json_path,
    traj_json_path,
    out_tag,
    expected_sha8=None,
    engine="WORKBENCH",
    cam_azim=-34.0,
    cam_elev=10.5,
    cam_dist=3.42,
    cam_target=(0.0, -0.02, 0.85),
    cam_lens=32.0,
    res_x=1280,
    res_y=720,
    blender_exe="",
    views=("hull", "muscles", "sensors"),
    make_split3=True,
):
    """Host-callable helper: runs 24-FPS guard, renders 3 diagnostic views in 1 Blender session, + Split-3 MP4."""
    world, _, w_sha8 = load_and_verify_world(world_json_path, expected_sha8=expected_sha8)
    with open(traj_json_path, "r", encoding="utf-8") as f:
        traj = json.load(f)
    if traj.get("world_spec_sha8") != w_sha8:
        raise RuntimeError("Trajectory SHA8 mismatch with world spec!")
    if traj.get("overall_verdict") != "PASS":
        raise RuntimeError("Refusing to render: MuJoCo trajectory verdict is not PASS!")

    req_views = [v.strip().lower() for v in (views.split(",") if isinstance(views, str) else views) if v.strip()]
    for v in req_views:
        if v not in VIEW_FILE_TAG:
            raise ValueError(f"Unsupported render view {v!r}; expected subset of {tuple(VIEW_FILE_TAG)}")

    guard_path = f"blender_guard_{out_tag}.yaml"
    mj_deg, mh_deg = run_24fps_nyquist_guard(world, traj, guard_path)
    print(f"[SWM-7 24-FPS GUARD PASS] max_joint={mj_deg:.3f} deg/f | max_head={mh_deg:.3f} deg/f -> {guard_path}")

    b_exe = find_blender_executable(blender_exe)
    if not b_exe:
        raise RuntimeError("Could not auto-find blender.exe. Set BLENDER_EXE or pass --blender-exe.")

    sfx = "workbench" if engine.upper() == "WORKBENCH" else "eevee"
    canonical_mp4 = os.path.abspath(f"{out_tag}_{sfx}.mp4")
    view_paths = {v: os.path.abspath(f"{out_tag}_{VIEW_FILE_TAG[v]}_{sfx}.mp4") for v in req_views}
    for p_rm in [canonical_mp4] + list(view_paths.values()):
        if os.path.isfile(p_rm):
            os.remove(p_rm)

    cmd = [
        b_exe, "--background", "--python", os.path.abspath(__file__), "--",
        "--world", os.path.abspath(world_json_path),
        "--traj", os.path.abspath(traj_json_path),
        "--out-tag", out_tag,
        "--engine", engine.upper(),
        "--views", ",".join(req_views),
        "--cam-azim", str(cam_azim),
        "--cam-elev", str(cam_elev),
        "--cam-dist", str(cam_dist),
        "--cam-tx", str(cam_target[0]),
        "--cam-ty", str(cam_target[1]),
        "--cam-tz", str(cam_target[2]),
        "--cam-lens", str(cam_lens),
        "--res-x", str(res_x),
        "--res-y", str(res_y),
    ]
    t0 = time.perf_counter()
    res = subprocess.run(cmd)
    if res.returncode != 0:
        raise RuntimeError(f"Blender render exited with code {res.returncode}")

    for v, vp in view_paths.items():
        if not _normalize_blender_mp4(vp):
            raise RuntimeError(f"Expected {v} MP4 was not created at {vp}")

    # Preserve canonical `<out_tag>_<sfx>.mp4` pointing to clean outer hull (or first requested view)
    primary_src = view_paths.get("hull", view_paths[req_views[0]])
    shutil.copy2(primary_src, canonical_mp4)

    split3_mp4 = ""
    if make_split3 and all(k in view_paths for k in ("hull", "muscles", "sensors")):
        split3_target = os.path.abspath(f"{out_tag}_00_split3_{sfx}.mp4")
        split3_mp4 = stitch_split3_mp4(
            view_paths["hull"], view_paths["muscles"], view_paths["sensors"], split3_target
        )

    dt_s = time.perf_counter() - t0
    print(f"[SWM-7 MULTI-VIEW READY] ({dt_s:.1f} s total)")
    if split3_mp4:
        print(f"  [00 SPLIT-3] {split3_mp4}")
    for v in req_views:
        print(f"  [{VIEW_FILE_TAG[v].upper():10s}] {view_paths[v]}")
    return canonical_mp4


# ==============================================================================
# 4. INTERNAL BLENDER WORKER (invoked automatically via `blender --background --python hannah.py`)
# ==============================================================================
def _lerp_c(c0, c1, u):
    u = max(0.0, min(1.0, float(u)))
    return (c0[0] + (c1[0] - c0[0]) * u, c0[1] + (c1[1] - c0[1]) * u, c0[2] + (c1[2] - c0[2]) * u, 1.0)


def _col_m02(u):
    u = max(0.0, min(1.0, float(u)))
    return _lerp_c((0.26, 0.30, 0.35), (0.92, 0.56, 0.08), u / 0.5) if u < 0.5 else _lerp_c((0.92, 0.56, 0.08), (0.86, 0.09, 0.12), (u - 0.5) / 0.5)


def _col_t03(fn):
    if fn <= 100.0:
        return _lerp_c((0.20, 0.25, 0.30), (0.10, 0.72, 0.78), fn / 100.0)
    if fn <= 210.0:
        return _lerp_c((0.10, 0.72, 0.78), (0.95, 0.74, 0.14), (fn - 100.0) / 110.0)
    return _lerp_c((0.95, 0.74, 0.14), (0.96, 0.20, 0.14), (fn - 210.0) / 120.0)


def _col_s04(s):
    s = max(0.0, float(s))
    if s >= 0.95:
        return (0.85, 0.05, 1.00, 1.0)
    if s <= 0.50:
        return _lerp_c((0.22, 0.62, 0.36), (0.94, 0.62, 0.10), s / 0.50)
    return _lerp_c((0.94, 0.62, 0.10), (0.78, 0.08, 0.96), (s - 0.50) / 0.45)


def _run_inside_blender():
    import bpy
    import bmesh
    from mathutils import Euler, Quaternion, Vector

    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--world", required=True)
    p.add_argument("--traj", required=True)
    p.add_argument("--out-tag", required=True)
    p.add_argument("--engine", default="WORKBENCH")
    p.add_argument("--views", default="hull,muscles,sensors")
    p.add_argument("--cam-azim", type=float, default=-34.0)
    p.add_argument("--cam-elev", type=float, default=10.5)
    p.add_argument("--cam-dist", type=float, default=3.42)
    p.add_argument("--cam-tx", type=float, default=0.0)
    p.add_argument("--cam-ty", type=float, default=-0.02)
    p.add_argument("--cam-tz", type=float, default=0.85)
    p.add_argument("--cam-lens", type=float, default=32.0)
    p.add_argument("--res-x", type=int, default=1280)
    p.add_argument("--res-y", type=int, default=720)
    args = p.parse_args(argv)

    with open(args.world, "r", encoding="utf-8") as f:
        world = json.load(f)
    with open(args.traj, "r", encoding="utf-8") as f:
        traj = json.load(f)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = int(traj["total_frames"])
    scene.render.fps = int(traj["fps"])

    cols = {}
    for cname in [
        "00_Stage_Cams_and_Rig",
        "01_Space_Volume",
        "02_Space_Muscles",
        "03_Space_Extero_Tactile",
        "04_Space_Internal_Strain",
        "05_Space_Vestibular_Perturb",
    ]:
        c = bpy.data.collections.new(cname)
        scene.collection.children.link(c)
        cols[cname] = c

    def make_mat(name, rgba, rough=0.42, met=0.08, obj_col=False, emit=0.0):
        mat = bpy.data.materials.new(name=name)
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF") or nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = met
        if obj_col:
            oi = nt.nodes.new("ShaderNodeObjectInfo")
            nt.links.new(oi.outputs["Color"], bsdf.inputs["Base Color"])
            if emit > 0.0 and "Emission Color" in bsdf.inputs:
                nt.links.new(oi.outputs["Color"], bsdf.inputs["Emission Color"])
                bsdf.inputs["Emission Strength"].default_value = emit
        mat.diffuse_color = rgba
        return mat

    c_floor = (0.16, 0.19, 0.22, 1.0)
    c_grid = (0.30, 0.36, 0.42, 1.0)
    c_body = (0.46, 0.56, 0.67, 1.0)
    c_pelvis = (0.31, 0.39, 0.49, 1.0)
    c_shoe = (0.85, 0.87, 0.90, 1.0)
    c_visor = (0.07, 0.13, 0.20, 1.0)
    c_ray = (0.15, 0.85, 0.95, 1.0)

    m_floor = make_mat("Mat_Floor", c_floor, 0.75, 0.05)
    m_grid = make_mat("Mat_Grid", c_grid, 0.55, 0.10)
    m_body = make_mat("Mat_Body", c_body, 0.38, 0.15)
    m_pel = make_mat("Mat_Pelvis", c_pelvis, 0.45, 0.12)
    m_shoe = make_mat("Mat_Shoe", c_shoe, 0.40, 0.05)
    m_barefoot = make_mat("Mat_Barefoot", (0.76, 0.62, 0.56, 1.0), 0.52, 0.02)
    m_socks = make_mat("Mat_Socks", (0.66, 0.70, 0.75, 1.0), 0.65, 0.02)
    m_vis = make_mat("Mat_Visor", c_visor, 0.15, 0.45)
    m_ray = make_mat("Mat_Ray", c_ray, 0.30, 0.0, False, 0.5)
    m_dyn = make_mat("Mat_Dynamic_Telemetry", (0.5, 0.5, 0.5, 1.0), 0.35, 0.05, True, 0.35)

    def add_piv(name, parent, loc, rmode):
        e = bpy.data.objects.new(name, None)
        e.empty_display_type = "ARROWS"
        e.empty_display_size = 0.025
        e.location = Vector(loc)
        e.rotation_mode = rmode
        if parent:
            e.parent = parent
        cols["00_Stage_Cams_and_Rig"].objects.link(e)
        return e

    def add_box(name, half_xyz, center_xyz, parent, mat, col_key, init_rgba=None):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=2.0)
        bmesh.ops.scale(bm, vec=Vector(half_xyz), verts=bm.verts)
        bmesh.ops.translate(bm, vec=Vector(center_xyz), verts=bm.verts)
        me = bpy.data.meshes.new(name + "_M")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        if parent:
            ob.parent = parent
        ob.data.materials.append(mat)
        ob.color = init_rgba if init_rgba else mat.diffuse_color
        cols[col_key].objects.link(ob)
        return ob

    def add_oct(name, wx, dy, hz_full, center_xyz, parent, mat, col_key):
        bm = bmesh.new()
        rx, ry, hz, c = 0.5 * wx, 0.5 * dy, 0.5 * hz_full, 0.72
        ring = [(rx, c * ry), (c * rx, ry), (-c * rx, ry), (-rx, c * ry), (-rx, -c * ry), (-c * rx, -ry), (c * rx, -ry), (rx, -c * ry)]
        cx, cy, cz = center_xyz
        bv = [bm.verts.new((cx + x, cy + y, cz - hz)) for x, y in ring]
        tv = [bm.verts.new((cx + x, cy + y, cz + hz)) for x, y in ring]
        bm.faces.new(list(reversed(bv)))
        bm.faces.new(tv)
        for i in range(8):
            bm.faces.new([bv[i], bv[(i + 1) % 8], tv[(i + 1) % 8], tv[i]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name + "_M")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        ob.parent = parent
        ob.data.materials.append(mat)
        ob.color = mat.diffuse_color
        cols[col_key].objects.link(ob)
        return ob

    def add_limb(name, p0, p1, rad, parent, mat, col_key, cap=True, init_rgba=None):
        v0, v1 = Vector(p0), Vector(p1)
        sv = v1 - v0
        L = sv.length
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=rad, radius2=rad * 0.90, depth=max(L, 1e-4))
        rq = Vector((0, 0, 1)).rotation_difference(sv.normalized()) if L > 1e-5 else Quaternion()
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rq.to_matrix(), verts=bm.verts)
        bmesh.ops.translate(bm, vec=0.5 * (v0 + v1), verts=bm.verts)
        if cap:
            uv = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=rad * 1.03)
            bmesh.ops.translate(bm, vec=v0, verts=uv["verts"])
        me = bpy.data.meshes.new(name + "_M")
        bm.to_mesh(me)
        bm.free()
        for poly in me.polygons:
            poly.use_smooth = True
        ob = bpy.data.objects.new(name, me)
        ob.parent = parent
        ob.data.materials.append(mat)
        ob.color = init_rgba if init_rgba else mat.diffuse_color
        cols[col_key].objects.link(ob)
        return ob

    # Floor & studio world
    add_box("Lab_Floor_Slab", (1.6, 1.6, 0.012), (0.0, 0.0, -0.012), None, m_floor, "00_Stage_Cams_and_Rig")
    add_box("Floor_Axis_X", (0.45, 0.004, 0.001), (0.0, -0.042, 0.0006), None, m_grid, "00_Stage_Cams_and_Rig")
    add_box("Floor_Axis_Y", (0.004, 0.45, 0.001), (0.0, -0.042, 0.0006), None, m_grid, "00_Stage_Cams_and_Rig")

    w_bg = bpy.data.worlds.new("SWM_Lab_World")
    scene.world = w_bg
    bg_node = w_bg.node_tree.nodes.get("Background")
    if bg_node:
        bg_node.inputs[0].default_value = (0.12, 0.14, 0.17, 1.0)

    if args.engine.upper() != "WORKBENCH":
        ld = bpy.data.lights.new(name="Sun_Key", type="SUN")
        ld.energy = 2.8
        lo = bpy.data.objects.new(name="Sun_Key", object_data=ld)
        lo.rotation_euler = Euler((math.radians(48.0), math.radians(-18.0), math.radians(32.0)), "XYZ")
        cols["00_Stage_Cams_and_Rig"].objects.link(lo)

    anthro = world["character_anthropometry"]
    pel, ll, sh, nh = anthro["pelvis"], anthro["lower_limb"], anthro["shoulder_and_arms"], anthro["neck_head_visor"]
    spine_list = anthro["spine_17_lamellae"]
    h_chest = anthro["hidden_anterior_chest_mass"]

    pivots, m_objs, t_objs, s_objs = {}, {}, {}, {}
    pel_piv = add_piv("MTA_Pelvis_Root", None, anthro["pelvis_root_init_pos_m"], "QUATERNION")
    pivots["pelvis"] = pel_piv
    pz0, pz1 = pel["z_span_local_m"]
    add_box("Vol_Pelvis_Block", (0.5 * pel["width_m"], 0.5 * pel["depth_m"], 0.5 * (pz1 - pz0)), (0, 0, 0.5 * (pz0 + pz1)), pel_piv, m_pel, "01_Space_Volume")

    for side, hm in [("L", pel["hip_mount_L_local_m"]), ("R", pel["hip_mount_R_local_m"])]:
        th_L, th_r = float(ll["thigh_length_m"]), float(ll["thigh_radius_m"])
        sh_L, sh_r = float(ll["shank_length_m"]), float(ll["shank_radius_m"])

        hp = add_piv(f"MTA_Hip_{side}", pel_piv, hm, "ZYX")
        pivots[f"hip_{side}"] = hp
        add_limb(f"Vol_Thigh_{side}", (0, 0, 0), (0, 0, -th_L), th_r, hp, m_body, "01_Space_Volume")
        m_objs[f"glute_hip_{side}"] = add_limb(f"Musc_Hip_{side}", (0, 0.016, -0.04), (0, 0.012, -0.24), th_r * 0.62, hp, m_dyn, "02_Space_Muscles", True)
        m_objs[f"quad_{side}"] = add_limb(f"Musc_Quad_{side}", (0, -0.018, -0.08), (0, -0.014, -0.35), th_r * 0.58, hp, m_dyn, "02_Space_Muscles", False)
        s_objs[f"hip_{side}"] = add_box(f"Strain_Hip_{side}", (th_r * 0.88, th_r * 0.88, 0.014), (0, 0, -0.02), hp, m_dyn, "04_Space_Internal_Strain")

        kp = add_piv(f"MTA_Knee_{side}", hp, (0, 0, -th_L), "ZYX")
        pivots[f"knee_{side}"] = kp
        add_limb(f"Vol_Shank_{side}", (0, 0, 0), (0, 0, -sh_L), sh_r, kp, m_body, "01_Space_Volume")
        m_objs[f"calf_{side}"] = add_limb(f"Musc_Calf_{side}", (0, 0.014, -0.05), (0, 0.010, -0.27), sh_r * 0.68, kp, m_dyn, "02_Space_Muscles", True)

        ap = add_piv(f"MTA_Ankle_{side}", kp, (0, 0, -sh_L), "ZYX")
        pivots[f"ankle_{side}"] = ap
        s_objs[f"ankle_{side}"] = add_box(f"Strain_Ankle_{side}", (sh_r * 0.82, sh_r * 0.82, 0.010), (0, 0.002, -0.004), ap, m_dyn, "04_Space_Internal_Strain")
        if "barefoot_anatomy" in ll:
            barefoot_rig.build_blender_foot_rig(
                side=side,
                ap=ap,
                ll=ll,
                pivots=pivots,
                t_objs=t_objs,
                add_piv_fn=add_piv,
                add_box_fn=add_box,
                add_limb_fn=add_limb,
                mats={"body": m_body, "barefoot": m_barefoot, "socks": m_socks, "shoe": m_shoe, "dyn": m_dyn},
                h_scale=float(anthro.get("stature_m", 1.680)) / 1.680,
                w_scale=float(anthro.get("width_bmi_scale", 1.0)),
                vol_col=cols["01_Space_Volume"],
            )
        else:
            hb = ll["heel_pad_box"]
            add_box(f"Vol_Shoe_Hind_{side}", (0.043, 0.055, 0.025), (0, -0.020, -0.036), ap, m_shoe, "01_Space_Volume")
            t_objs[f"heel_{side}"] = add_box(f"Feel_Sole_Heel_Pad_{side}", [v * 1.06 for v in hb["half_size_m"]], hb["pos_from_ankle_m"], ap, m_dyn, "03_Space_Extero_Tactile")
            mp = add_piv(f"MTA_MTP_{side}", ap, ll["mtp_joint_offset_from_ankle_m"], "ZYX")
            pivots[f"mtp_{side}"] = mp
            bb = ll["ball_pad_box"]
            add_box(f"Vol_Shoe_Fore_{side}", (0.045, 0.048, 0.015), (0, -0.045, -0.001), mp, m_shoe, "01_Space_Volume")
            t_objs[f"ball_{side}"] = add_box(f"Feel_Sole_Ball_Pad_{side}", [v * 1.06 for v in bb["half_size_m"]], bb["pos_from_mtp_m"], mp, m_dyn, "03_Space_Extero_Tactile")

    curr_p = pel_piv
    disc_objs, erec_objs = [], []
    for idx, seg in enumerate(spine_list):
        lvl = seg["level"]
        mpos = pel["spine_mount_local_m"] if idx == 0 else (0.0, 0.0, spine_list[idx - 1]["slice_height_m"])
        sp = add_piv(f"MTA_Vert_{lvl}", curr_p, mpos, "ZYX")
        pivots[f"sp_{lvl}"] = sp
        vh, gap = float(seg["slice_height_m"]), float(seg["contour_gap_m"])
        add_oct(f"Vol_Lamella_{lvl}", float(seg["octagon_width_m"]), float(seg["octagon_depth_m"]), vh - gap, seg["lamella_center_local_m"], sp, m_body, "01_Space_Volume")
        dc = seg["dorsal_core_box_half_m"]
        disc_objs.append(add_box(f"Strain_Disc_{lvl}", dc, (0.0, 0.056, 0.5 * vh), sp, m_dyn, "04_Space_Internal_Strain"))
        erec_objs.append(add_box(f"Musc_Erector_{lvl}", (0.040, 0.015, 0.38 * vh), (0.0, 0.022, 0.5 * vh), sp, m_dyn, "02_Space_Muscles"))

        if seg["name"] == h_chest["parent_vertebra"] and h_chest.get("render_visible", False):
            add_box("Vol_Hidden_Chest", h_chest["box_half_size_m"], h_chest["pos_local_m"], sp, m_body, "01_Space_Volume")

        if seg["name"] == sh["clavicle_parent"]:
            for side, cmnt, cspn in [("L", sh["clavicle_mount_L_local_m"], sh["clavicle_span_L_m"]), ("R", sh["clavicle_mount_R_local_m"], sh["clavicle_span_R_m"])]:
                cp = add_piv(f"MTA_Clav_{side}", sp, cmnt, "XYZ")
                pivots[f"clav_{side}"] = cp
                add_limb(f"Vol_Clav_{side}", (0, 0, 0), cspn, 0.018, cp, m_body, "01_Space_Volume")

                shp = add_piv(f"MTA_Sh_{side}", cp, cspn, "ZYX")
                pivots[f"sh_{side}"] = shp
                uL, ur = float(sh["upper_arm_length_m"]), float(sh["upper_arm_radius_m"])
                add_limb(f"Vol_UpperArm_{side}", (0, 0, 0), (0, 0, -uL), ur, shp, m_body, "01_Space_Volume")
                m_objs[f"deltoid_{side}"] = add_limb(f"Musc_Delt_{side}", (0, 0, -0.01), (0, 0, -0.14), ur * 0.76, shp, m_dyn, "02_Space_Muscles", True)

                elp = add_piv(f"MTA_Elb_{side}", shp, (0, 0, -uL), "ZYX")
                pivots[f"elbow_{side}"] = elp
                fL, fr_r = float(sh["forearm_length_m"]), float(sh["forearm_radius_m"])
                add_limb(f"Vol_Forearm_{side}", (0, 0, 0), (0, 0, -fL), fr_r, elp, m_body, "01_Space_Volume")

                wrp = add_piv(f"MTA_Wrist_{side}", elp, (0, 0, -fL), "ZYX")
                pivots[f"wrist_{side}"] = wrp
                hbx = sh["hand_half_box_m"]
                add_box(f"Vol_Hand_{side}", hbx, (0, 0, -hbx[2]), wrp, m_body, "01_Space_Volume")

        curr_p = sp

    nkp = add_piv("Neck_Core", curr_p, nh["neck_mount_local_m"], "ZYX")
    pivots["neck"] = nkp
    nkL = float(nh["neck_length_m"])
    add_limb("Vol_Neck", (0, 0, 0), (0, -0.008, nkL), 0.044, nkp, m_body, "01_Space_Volume")

    hdp = add_piv("V6_Visor_Head", nkp, (0, -0.008, nkL), "ZYX")
    add_oct("Vol_Head", 0.154, 0.186, 0.185, (0, -0.015, 0.095), hdp, m_body, "01_Space_Volume")
    add_box("Vol_Visor", (0.076, 0.022, 0.026), (0, -0.098, 0.098), hdp, m_vis, "01_Space_Volume")

    eyp = add_piv("MTA_Eye_Rig_2DOF", hdp, nh["eye_rig_offset_in_head_m"], "ZYX")
    pivots["eye"] = eyp
    add_limb("VisualGate_Coaxial_SightRay", (0, 0, 0), (0, -float(nh["sight_ray_length_m"]), 0), 0.003, eyp, m_ray, "05_Space_Vestibular_Perturb", False)

    # Non-clipping external perturbation indicators (routed to 05_Space_Vestibular_Perturb!)
    p_chest = add_limb("Pulse2a_ChestPush", (0.0, -0.39, 0.012), (0.0, -0.21, 0.012), 0.011, pivots["sp_T6"], m_dyn, "05_Space_Vestibular_Perturb", False)
    p_pel = add_limb("Pulse2b_PelvisPush", (-0.39, 0.0, 0.02), (-0.21, 0.0, 0.02), 0.011, pel_piv, m_dyn, "05_Space_Vestibular_Perturb", False)
    p_twi = add_box("Pulse2c_Twist", (0.20, 0.010, 0.010), (0.0, -0.17, 0.02), pivots["sp_T3"], m_dyn, "05_Space_Vestibular_Perturb")

    az, el, dist = math.radians(args.cam_azim), math.radians(args.cam_elev), args.cam_dist
    tgt = Vector((args.cam_tx, args.cam_ty, args.cam_tz))
    cpos = Vector((tgt.x + dist * math.cos(el) * math.sin(az), tgt.y - dist * math.cos(el) * math.cos(az), tgt.z + dist * math.sin(el)))
    cd = bpy.data.cameras.new("Cam_RSI2_Active")
    cd.lens = args.cam_lens
    co = bpy.data.objects.new("Cam_RSI2_Active", cd)
    co.location = cpos
    co.rotation_euler = (tgt - cpos).to_track_quat("-Z", "Y").to_euler()
    cols["00_Stage_Cams_and_Rig"].objects.link(co)
    scene.camera = co

    for fr in traj["frames"]:
        fno = int(fr["frame"])
        j = fr["joints_rad"]
        pel_piv.location = Vector(fr["pelvis_pos_m"])
        pel_piv.rotation_quaternion = Quaternion(fr["pelvis_quat_wxyz"])
        pel_piv.keyframe_insert(data_path="location", frame=fno)
        pel_piv.keyframe_insert(data_path="rotation_quaternion", frame=fno)

        for side in ("L", "R"):
            for k_piv, vals, mode in [
                (f"hip_{side}", (j[f"hip_{side}_rx"], j[f"hip_{side}_ry"], j[f"hip_{side}_rz"]), "ZYX"),
                (f"knee_{side}", (j[f"knee_{side}_rx"], 0.0, 0.0), "ZYX"),
                (f"ankle_{side}", (j[f"ankle_{side}_rx"], j[f"ankle_{side}_ry"], j[f"ankle_{side}_rz"]), "ZYX"),
                (f"mtp_{side}", (j[f"mtp_{side}_rx"], 0.0, 0.0), "ZYX"),
                (f"clav_{side}", (0.0, j[f"clav_{side}_ry"], j[f"clav_{side}_rz"]), "XYZ"),
                (f"sh_{side}", (j[f"sh_{side}_rx"], j[f"sh_{side}_ry"], j[f"sh_{side}_rz"]), "ZYX"),
                (f"elbow_{side}", (-j[f"elbow_{side}_flex"], 0.0, j[f"forearm_{side}_twist"]), "ZYX"),
                (f"wrist_{side}", (j[f"wrist_{side}_rx"], j[f"wrist_{side}_ry"], 0.0), "ZYX"),
            ]:
                pivots[k_piv].rotation_euler = Euler(vals, mode)
                pivots[k_piv].keyframe_insert(data_path="rotation_euler", frame=fno)
            for toe_k in (f"hallux_{side}", f"toes_{side}"):
                if toe_k in pivots:
                    pivots[toe_k].rotation_euler = Euler((j.get(f"{toe_k}_rx", 0.0), 0.0, 0.0), "ZYX")
                    pivots[toe_k].keyframe_insert(data_path="rotation_euler", frame=fno)

        for seg in spine_list:
            lvl = seg["level"]
            pivots[f"sp_{lvl}"].rotation_euler = Euler((j[f"sp_{lvl}_rx"], j[f"sp_{lvl}_ry"], j[f"sp_{lvl}_rz"]), "ZYX")
            pivots[f"sp_{lvl}"].keyframe_insert(data_path="rotation_euler", frame=fno)

        pivots["neck"].rotation_euler = Euler((j["neck_rx"], j["neck_ry"], j["neck_rz"]), "ZYX")
        pivots["neck"].keyframe_insert(data_path="rotation_euler", frame=fno)
        pivots["eye"].rotation_euler = Euler((j["eye_rx"], 0.0, j["eye_rz"]), "ZYX")
        pivots["eye"].keyframe_insert(data_path="rotation_euler", frame=fno)

        m02 = fr["muscles_02_activation"]
        k_cmd = fr.get("track_1_carbon_intent", {}).get("active_knee_cmd_nm", {})
        for mk in ("calf_L", "calf_R", "glute_hip_L", "glute_hip_R"):
            m_objs[mk].color = _col_m02(m02[mk])
            m_objs[mk].keyframe_insert(data_path="color", frame=fno)
        for s_m in ("L", "R"):
            q_act = m02.get(f"quad_{s_m}", min(1.0, abs(float(k_cmd.get(s_m, 0.0))) / 75.0))
            d_act = m02.get(f"deltoid_{s_m}", min(1.0, max(0.0, (abs(float(j.get(f"sh_{s_m}_ry", 0.0))) - 0.22) / 0.90)))
            m_objs[f"quad_{s_m}"].color = _col_m02(q_act)
            m_objs[f"quad_{s_m}"].keyframe_insert(data_path="color", frame=fno)
            m_objs[f"deltoid_{s_m}"].color = _col_m02(d_act)
            m_objs[f"deltoid_{s_m}"].keyframe_insert(data_path="color", frame=fno)
        ce = _col_m02(m02["erector_spinae"])
        for eo in erec_objs:
            eo.color = ce
            eo.keyframe_insert(data_path="color", frame=fno)

        t03 = fr.get("tactile_03_plantar_pads_n") or fr["tactile_03_sole_pads_n"]
        for pk, po in t_objs.items():
            po.color = barefoot_rig.col_t03_pad(pk, t03.get(pk, 0.0), _col_t03)
            po.keyframe_insert(data_path="color", frame=fno)

        s04 = fr["strain_04_summary"]
        for sk in ("ankle_L", "ankle_R", "hip_L", "hip_R"):
            s_objs[sk].color = _col_s04(s04[sk])
            s_objs[sk].keyframe_insert(data_path="color", frame=fno)
        cd_col = _col_s04(s04["spine_max_disc"])
        for do in disc_objs:
            do.color = cd_col
            do.keyframe_insert(data_path="color", frame=fno)

        pw = fr.get("perturbation_weights", {})
        for ind_o, wv, pcol in [
            (p_chest, pw.get("p2a_chest", 0.0), (1.0, 0.42, 0.10, 1.0)),
            (p_pel, pw.get("p2b_pelvis", 0.0), (0.15, 0.78, 1.0, 1.0)),
            (p_twi, pw.get("p2c_twist", 0.0), (0.98, 0.82, 0.15, 1.0)),
        ]:
            act = float(wv) > 0.04
            ind_o.hide_render = not act
            ind_o.hide_viewport = not act
            ind_o.color = pcol
            ind_o.keyframe_insert(data_path="hide_render", frame=fno)
            ind_o.keyframe_insert(data_path="hide_viewport", frame=fno)
            ind_o.keyframe_insert(data_path="color", frame=fno)

    # Configure ultra-fast BLENDER_WORKBENCH (default ~0.08 s/frame!) or fast EEVEE
    if args.engine.upper() == "WORKBENCH":
        scene.render.engine = "BLENDER_WORKBENCH"
        shd = scene.display.shading
        shd.light = "STUDIO"
        shd.color_type = "OBJECT"
        shd.show_cavity = True
        shd.show_object_outline = True
        shd.object_outline_color = (0.05, 0.07, 0.10)
    else:
        enum_e = [it.identifier for it in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
        scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in enum_e else "BLENDER_EEVEE_NEXT"
        if hasattr(scene, "eevee"):
            if hasattr(scene.eevee, "samples"):
                scene.eevee.samples = 8
            elif hasattr(scene.eevee, "taa_render_samples"):
                scene.eevee.taa_render_samples = 8
            if hasattr(scene.eevee, "use_raytracing"):
                scene.eevee.use_raytracing = False

    scene.render.resolution_x = args.res_x
    scene.render.resolution_y = args.res_y
    scene.render.resolution_percentage = 100

    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "REALTIME"
    if hasattr(scene.render.ffmpeg, "audio_codec"):
        scene.render.ffmpeg.audio_codec = "NONE"

    vol_orig_colors = {ob.name: tuple(ob.color) for ob in cols["01_Space_Volume"].objects}

    def _apply_view_mode(vmode):
        is_wb = args.engine.upper() == "WORKBENCH"
        if vmode == "hull":
            cols["01_Space_Volume"].hide_render = False
            cols["02_Space_Muscles"].hide_render = True
            cols["03_Space_Extero_Tactile"].hide_render = True
            cols["04_Space_Internal_Strain"].hide_render = True
            cols["05_Space_Vestibular_Perturb"].hide_render = True
            for ob in cols["01_Space_Volume"].objects:
                r, g, b, _ = vol_orig_colors[ob.name]
                ob.color = (r, g, b, 1.0)
            if is_wb:
                scene.display.shading.show_object_outline = True
                scene.display.shading.show_backface_culling = False
        elif vmode == "muscles":
            cols["01_Space_Volume"].hide_render = False
            cols["02_Space_Muscles"].hide_render = False
            cols["03_Space_Extero_Tactile"].hide_render = True
            cols["04_Space_Internal_Strain"].hide_render = True
            cols["05_Space_Vestibular_Perturb"].hide_render = True
            for ob in cols["01_Space_Volume"].objects:
                r, g, b, _ = vol_orig_colors[ob.name]
                ob.color = (r, g, b, 0.28 if ob.name == "Vol_Visor" else 0.16)
            if is_wb:
                scene.display.shading.show_object_outline = False
                scene.display.shading.show_backface_culling = True
        elif vmode == "sensors":
            cols["01_Space_Volume"].hide_render = False
            cols["02_Space_Muscles"].hide_render = True
            cols["03_Space_Extero_Tactile"].hide_render = False
            cols["04_Space_Internal_Strain"].hide_render = False
            cols["05_Space_Vestibular_Perturb"].hide_render = False
            for ob in cols["01_Space_Volume"].objects:
                r, g, b, _ = vol_orig_colors[ob.name]
                ob.color = (r, g, b, 0.28 if ob.name == "Vol_Visor" else 0.16)
            if is_wb:
                scene.display.shading.show_object_outline = False
                scene.display.shading.show_backface_culling = True

    # Save .blend in clean outer-hull default state, then render all requested views in 1 session
    _apply_view_mode("hull")
    blend_path = os.path.abspath(f"{args.out_tag}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[SWM-7 BLENDER SAVED] {blend_path}")

    sfx = "workbench" if args.engine.upper() == "WORKBENCH" else "eevee"
    req_views = [v.strip().lower() for v in args.views.split(",") if v.strip()]
    for vmode in req_views:
        vtag = VIEW_FILE_TAG[vmode]
        _apply_view_mode(vmode)
        out_mp4 = os.path.abspath(f"{args.out_tag}_{vtag}_{sfx}.mp4")
        scene.render.filepath = out_mp4
        print(f"[SWM-7 RENDER VIEW '{vtag}'] {args.engine.upper()} -> {out_mp4} ...")
        bpy.ops.render.render(animation=True)
        print(f"[SWM-7 VIEW DONE   '{vtag}'] Saved: {out_mp4}")


if __name__ == "__main__":
    try:
        import bpy as _bpy_check
        _run_inside_blender()
    except ImportError:
        w_demo = build_world_spec("swm_hannah_canonical_selftest")
        xml_demo = build_mjcf_xml(w_demo)
        audit = audit_mjcf_hard_checklist(xml_demo, 60.0)
        raw_demo = (json.dumps(w_demo, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        sha8 = hashlib.sha256(raw_demo).hexdigest()[:8]
        print(f"[hannah.py v{HANNAH_MODULE_VERSION}] Self-test OK | SHA8: {sha8} | Audit: {audit}")
