# -*- coding: utf-8 -*-
"""
human.py — Object-Oriented 1st-Person Embodied Body-API & 3-Track REM Timeline (v1.1.0)
Leaves canonical `hannah.py` (v1.0.0, SHA8 2a6d2e38) 100% untouched on disk!

Architecture:
  - Human: Encapsulates skeleton, 40 actuators (including 0-Nm powerless arms),
    inner-ear IMU sensors (sensordata only), 4 sole pads, Hill strain (04),
    and Pelvis-local Ego Forward Kinematics (0% world coordinates in brain!).
  - Timeline: Runs dark MuJoCo physics, records synchronized 3-Track REM logs
    (1: Carbon Intent, 2: MuJoCo Physics, 3: Optical Blender Mirror) on both
    PASS and FAIL runs, and launches Blender 5.1 WORKBENCH via `hannah.py`.
"""

from dataclasses import dataclass
import hashlib
import json
import math
import os
import time
import xml.etree.ElementTree as ET
import numpy as np

try:
    import mujoco
except ImportError as exc:
    raise SystemExit("[ERROR] Please run inside your Python 3.11 MuJoCo environment.") from exc

import barefoot_rig
import hannah

BODY_API_VERSION = "1.2.8"

# --- SWM-7 Curriculum Maturity Fairway Tiers (`baby` -> `everyday` -> `ballerina`) ---
_ACTIVE_CURRICULUM_TIER = "baby"
FAIRWAY_TIERS = {
    "baby": {
        "min_pelvis_z_m": 0.80, "pel_tag": "080m",
        "max_strain_04": 0.95, "strain_tag": "095",
        "max_slip_ratio": 0.95, "slip_strict_lt": True, "slip_op_tag": "lt", "slip_tag": "095",
        "max_lumbar_twist_deg": 8.0, "lum_tag": "8deg",
        "max_visor_tilt_deg": 12.0, "head_tag": "12deg",
        "max_plumb_mm": 45.0, "plumb_tag": "45mm",
        "max_nyquist_deg_per_f": 10.0, "nyq_tag": "10deg_per_f",
    },
    "everyday": {
        "min_pelvis_z_m": 0.80, "pel_tag": "080m",
        "max_strain_04": 0.85, "strain_tag": "085",
        "max_slip_ratio": 0.85, "slip_strict_lt": False, "slip_op_tag": "le", "slip_tag": "085",
        "max_lumbar_twist_deg": 5.0, "lum_tag": "5deg",
        "max_visor_tilt_deg": 6.0, "head_tag": "6deg",
        "max_plumb_mm": 25.0, "plumb_tag": "25mm",
        "max_nyquist_deg_per_f": 8.0, "nyq_tag": "8deg_per_f",
    },
    "ballerina": {
        "min_pelvis_z_m": 0.84, "pel_tag": "084m",
        "max_strain_04": 0.65, "strain_tag": "065",
        "max_slip_ratio": 0.65, "slip_strict_lt": False, "slip_op_tag": "le", "slip_tag": "065",
        "max_lumbar_twist_deg": 4.0, "lum_tag": "4deg",
        "max_visor_tilt_deg": 5.0, "head_tag": "5deg",
        "max_plumb_mm": 18.0, "plumb_tag": "18mm",
        "max_nyquist_deg_per_f": 6.0, "nyq_tag": "6deg_per_f",
    },
}


def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def smooth_bell(t, t0, t1):
    if t <= t0 or t >= t1:
        return 0.0
    return 0.5 * (1.0 - math.cos(2.0 * math.pi * (t - t0) / (t1 - t0)))


@dataclass
class BalanceSense:
    total_loss: float          # 0.0 in calm tared stand; rises on tilt or CoM drift
    head_pitch_rad: float      # +rx = nose down (-Y)
    head_roll_rad: float       # +ry = head tilts toward ego-left (+X)
    pelvis_pitch_rad: float    # +rx = pelvis tilts forward (-Y)
    pelvis_roll_rad: float     # +ry = pelvis tilts toward ego-left (+X)
    t1_pitch_rad: float
    t1_roll_rad: float
    pelvis_omega: list         # [wx, wy, wz] in pelvis frame from IMU gyro + spindles
    t1_omega: list             # [wx, wy, wz] in T1 frame
    head_omega: list           # [wx, wy, wz] in head frame
    com_rel_midfoot_xy: list   # [dx_left, dy_post] horizontal m relative to mid-ankle
    com_rel_left_xy: list      # [dx_left, dy_post] horizontal m relative to Left ankle
    com_rel_right_xy: list     # [dx_left, dy_post] horizontal m relative to Right ankle
    com_vel_xy: list           # [vx_left, vy_post] filtered horizontal CoM velocity (m/s)
    hat_rel_hip_mid_xy: list   # [dx_left, dy_post] upper-body CoM relative to mid-hip


@dataclass
class SoleSense:
    left_n: float
    right_n: float
    total_n: float
    pads_n: dict               # Macro 2-segment contract: {'heel_L', 'ball_L', 'heel_R', 'ball_R'}
    pads_shear_n: dict         # Macro 2-segment shear forces (N)
    cop_y_left_m: float        # local foot Y (heel ~ +0.008, ball ~ -0.130, hallux ~ -0.169)
    cop_y_right_m: float
    ball_ratio_left: float
    ball_ratio_right: float
    left_unloaded: bool        # True when left_n < 5.0 N
    right_unloaded: bool       # True when right_n < 5.0 N
    peak_slip_ratio: float
    plantar_pads_n: dict = None        # High-res 10-pad barefoot tripod + hallux + toes (N)
    plantar_pads_shear_n: dict = None  # High-res 10-pad tangential shear magnitudes (N)
    cop_x_left_m: float = 0.0
    cop_x_right_m: float = 0.0
    hallux_n_left: float = 0.0
    hallux_n_right: float = 0.0
    toe_n_left: float = 0.0
    toe_n_right: float = 0.0
    footwear_mode: str = "barefoot"
    feeler_glide_ratio: float = 0.0


@dataclass
class ProprioSense:
    qpos: dict
    qvel: dict
    act_force: dict
    strain_04: dict            # ankle_L/R, hip_L/R, spine_max_disc
    peak_strain: float
    ego_clearance_left_m: float   # Left lowest pad height above Right planted pad along ego-Up
    ego_clearance_right_m: float  # Right lowest pad height above Left planted pad along ego-Up
    left_rel_right_xy_m: list     # [dx_left, dy_post] of Left sole relative to Right sole
    right_rel_left_xy_m: list     # [dx_left, dy_post] of Right sole relative to Left sole


class Human:
    """Base Embodied Human Class (Java-style configurable organism + 1st-person Body-API)."""

    def __init__(
        self,
        profile_name="Human_Base",
        height_cm=172.0,
        weight_kg=68.0,
        anterior_chest_kg=0.0,
        bmi_width_scale=1.0,
        footwear_mode="barefoot",
    ):
        if footwear_mode not in barefoot_rig.SUPPORTED_FOOTWEAR_MODES:
            raise ValueError(f"Unsupported footwear_mode={footwear_mode!r}")
        self.profile_name = profile_name
        self.height_cm = float(height_cm)
        self.weight_kg = float(weight_kg)
        self.anterior_chest_kg = float(anterior_chest_kg)
        self.bmi_width_scale = float(bmi_width_scale)
        self.hand_mode = "mitt"
        self.footwear_mode = str(footwear_mode)

        self.world = None
        self.model = None
        self.data = None
        self._timeline = None
        self._active_relaxed_zones = ()
        self._pose_mode = "neutral_stand"
        self._diag_tare_q = {}

    def set_footwear_mode(self, mode: str):
        if mode not in barefoot_rig.SUPPORTED_FOOTWEAR_MODES:
            raise ValueError(
                f"Unsupported footwear_mode={mode!r}; expected {barefoot_rig.SUPPORTED_FOOTWEAR_MODES}"
            )
        self.footwear_mode = str(mode)
        return self

    def get_footwear_mode(self) -> str:
        mode = str(getattr(self, "footwear_mode", barefoot_rig.DEFAULT_FOOTWEAR_MODE))
        if mode not in barefoot_rig.SUPPORTED_FOOTWEAR_MODES:
            raise ValueError(
                f"Unsupported footwear_mode={mode!r}; expected {barefoot_rig.SUPPORTED_FOOTWEAR_MODES}"
            )
        return mode

    def set_weight_kg(self, kg):
        self.weight_kg = float(kg)
        return self

    def set_height_cm(self, cm):
        self.height_cm = float(cm)
        return self

    def set_bmi_width_scale(self, scale):
        self.bmi_width_scale = float(scale)
        return self

    def _build_world_and_mjcf(self, world_id, duration_s, fps=24, task_parameters=None):
        active_fmode = self.get_footwear_mode()
        self.footwear_mode = active_fmode
        cspec = hannah.build_character_spec(
            profile_name=self.profile_name,
            stature_m=self.height_cm / 100.0,
            total_mass_kg=self.weight_kg,
            anterior_chest_mass_kg=self.anterior_chest_kg,
            width_bmi_scale=self.bmi_width_scale,
            hand_mode=self.hand_mode,
            footwear_mode=active_fmode,
        )
        # v1.1 sagittal ROM sign fix: -rx is anterior flexion toward -Y!
        cspec["lower_limb"]["joint_rom_rad"]["hip_rx"] = [-2.09, 0.52]
        cspec["shoulder_and_arms"]["joint_rom_rad"]["sh_rx"] = [-2.80, 1.05]

        world = hannah.build_world_spec(
            world_id=world_id,
            duration_s=duration_s,
            fps=fps,
            character_spec=cspec,
            task_parameters=task_parameters or {},
        )
        world["hannah_body_api"] = BODY_API_VERSION

        xml_base = hannah.build_mjcf_xml(world)
        root = ET.fromstring(xml_base)
        sh = cspec["shoulder_and_arms"]
        uL, fL = float(sh["upper_arm_length_m"]), float(sh["forearm_length_m"])

        # Self-collision capsules on group 2 (arms <-> pelvis/thighs, zero floor/spine side effects)
        for g in root.iter("geom"):
            if g.attrib.get("name") in ("Geom_Pelvis_Block", "Geom_Thigh_L", "Geom_Thigh_R"):
                g.set("contype", "2")
                g.set("conaffinity", "2")

        arm_caps = {
            "UpperArm": (f"0 0 -0.04 0 0 {-uL + 0.02:.4f}", "0.030"),
            "Forearm": (f"0 0 -0.02 0 0 {-fL + 0.02:.4f}", "0.025"),
            "Hand": ("0 0 -0.02 0 0 -0.14", "0.018"),
        }
        for b in root.iter("body"):
            bname = b.attrib.get("name", "")
            for pref, (ft, rad) in arm_caps.items():
                if bname.startswith(pref + "_"):
                    ET.SubElement(b, "geom", name=f"Col_{bname}", type="capsule", fromto=ft, size=rad, contype="2", conaffinity="2")
            if bname == "V6_Visor_Head":
                ET.SubElement(b, "site", name="imu_head", pos="0 -0.018 0.092", size="0.008")

        # Low resting impedance (zeta ~ 0.35-0.45) for honest passive arm & swing-shank pendulums
        soft_joints = {
            "clav_": ("14.0", "1.2"), "sh_": ("2.4", "0.42"), "elbow_": ("2.0", "0.32"),
            "forearm_": ("1.4", "0.20"), "wrist_": ("1.2", "0.18"),
        }
        for j in root.iter("joint"):
            jn = j.attrib.get("name", "")
            for pref, (kp, kd) in soft_joints.items():
                if jn.startswith(pref):
                    j.set("stiffness", kp)
                    j.set("damping", kd)
            if jn.startswith("knee_") or jn.startswith("ankle_"):
                j.set("damping", "1.2")

        # Powerless arm actuators (strictly 0.0 Nm unless commanded) + inner-ear IMU sensors
        act_el = root.find("actuator")
        for side in ("L", "R"):
            for jn, lim in [
                (f"clav_{side}_rz", 35), (f"clav_{side}_ry", 35),
                (f"sh_{side}_rx", 45), (f"sh_{side}_ry", 45), (f"sh_{side}_rz", 35),
                (f"elbow_{side}_flex", 40), (f"forearm_{side}_twist", 20),
                (f"wrist_{side}_rx", 18), (f"wrist_{side}_ry", 18),
            ]:
                ET.SubElement(act_el, "motor", name=f"act_{jn}", joint=jn, ctrlrange=f"{-lim} {lim}", gear="1")

        sens_el = ET.SubElement(root, "sensor")
        ET.SubElement(sens_el, "framexaxis", name="imu_x", objtype="site", objname="imu_head")
        ET.SubElement(sens_el, "frameyaxis", name="imu_y", objtype="site", objname="imu_head")
        ET.SubElement(sens_el, "framezaxis", name="imu_z", objtype="site", objname="imu_head")
        ET.SubElement(sens_el, "accelerometer", name="imu_acc", site="imu_head")
        ET.SubElement(sens_el, "gyro", name="imu_gyro", site="imu_head")

        xml_out = ET.tostring(root, encoding="unicode")
        checklist = hannah.audit_mjcf_hard_checklist(xml_out, self.weight_kg)
        return world, xml_out, checklist

    def _init_handles(self):
        self.dt = float(self.world["environment"]["sim_timestep_s"])
        ll = self.world["character_anthropometry"]["lower_limb"]
        if "barefoot_anatomy" in ll:
            self.mu = float(ll["barefoot_anatomy"]["wrapper_params"]["effective_mu"])
        else:
            self.mu = float(self.world["environment"]["floor_friction_mu"])
        self._jq, self._jd = {}, {}
        for j in range(self.model.njnt):
            jn = mujoco.mj_id2name(self.model, mujoco.mjtObj.mjOBJ_JOINT, j)
            if jn != "root_free":
                self._jq[jn] = self.model.jnt_qposadr[j]
                self._jd[jn] = self.model.jnt_dofadr[j]
        self._act = {mujoco.mj_id2name(self.model, mujoco.mjtObj.mjOBJ_ACTUATOR, i): i for i in range(self.model.nu)}
        self._floor_gid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_GEOM, "Lab_Floor")

        self._pads = {}
        self._pad_half_z = {}
        if "barefoot_anatomy" in ll:
            bf = ll["barefoot_anatomy"]
            for s in ("L", "R"):
                sdat = bf["sides"][s]
                pad_map = {
                    f"heel_{s}": sdat["heel_pad"],
                    f"ball_medial_{s}": sdat["ball_medial_pad"],
                    f"ball_lateral_{s}": sdat["ball_lateral_pad"],
                    f"hallux_{s}": sdat["hallux"]["pad"],
                    f"toes_{s}": sdat["toes"]["pad"],
                }
                for pk, pspec in pad_map.items():
                    gid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_GEOM, pspec["geom_name"])
                    self._pads[pk] = gid
                    self._pad_half_z[pk] = float(pspec["half_size_m"][2])
        else:
            for s in ("L", "R"):
                for p, box_k in (("heel", "heel_pad_box"), ("ball", "ball_pad_box")):
                    pk = f"{p}_{s}"
                    self._pads[pk] = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_GEOM, f"Feel_Sole_{p.capitalize()}_Pad_{s}")
                    self._pad_half_z[pk] = float(ll[box_k]["half_size_m"][2])
        self._gid_to_pad = {gid: pk for pk, gid in self._pads.items() if gid >= 0}

        self._sadr = {
            sn: self.model.sensor_adr[mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_SENSOR, sn)]
            for sn in ("imu_x", "imu_y", "imu_z", "imu_acc", "imu_gyro")
        }
        self._prev_com_mid = None
        self._com_vel_xy = np.zeros(2, dtype=float)
        self._tare_pitch = 0.0
        self._tare_roll = 0.0
        self._tare_com_xy = np.array([0.0, -0.042], dtype=float)
        self._cached_step = -1

    def _update_ego_state(self):
        if self._cached_step == self._step_counter:
            return
        self._cached_step = self._step_counter

        q = {jn: float(self.data.qpos[adr]) for jn, adr in self._jq.items()}
        qd = {jn: float(self.data.qvel[adr]) for jn, adr in self._jd.items()}
        af = {an: float(self.data.actuator_force[idx]) for an, idx in self._act.items()}

        anthro = self.world["character_anthropometry"]
        ll = anthro["lower_limb"]
        rom = ll["joint_rom_rad"]
        spine = anthro["spine_17_lamellae"]
        has_bf = "barefoot_anatomy" in ll

        anat_fn = {k: 0.0 for k in self._pads}
        anat_ft_vec = {k: np.zeros(2, dtype=float) for k in self._pads}
        c6 = np.zeros(6, dtype=float)
        for ci in range(self.data.ncon):
            con = self.data.contact[ci]
            if con.geom1 != self._floor_gid and con.geom2 != self._floor_gid:
                continue
            other = con.geom2 if con.geom1 == self._floor_gid else con.geom1
            pk = self._gid_to_pad.get(other)
            if pk is not None:
                mujoco.mj_contactForce(self.model, self.data, ci, c6)
                anat_fn[pk] += max(0.0, float(c6[0]))
                sign_t = 1.0 if con.geom1 == self._floor_gid else -1.0
                anat_ft_vec[pk][0] += sign_t * float(c6[1])
                anat_ft_vec[pk][1] += sign_t * float(c6[2])

        plantar_fn = {k: float(v) for k, v in anat_fn.items()}
        plantar_ft = {k: float(math.hypot(v[0], v[1])) for k, v in anat_ft_vec.items()}

        if has_bf:
            bf = ll["barefoot_anatomy"]
            fmode = str(bf.get("footwear_mode", self.get_footwear_mode()))
            macro_fn, macro_ft = {}, {}
            cop_xy, hal_n, toe_n = {}, {}, {}
            for s in ("L", "R"):
                ff_keys = (f"ball_medial_{s}", f"ball_lateral_{s}", f"hallux_{s}", f"toes_{s}")
                macro_fn[f"heel_{s}"] = plantar_fn[f"heel_{s}"]
                macro_fn[f"ball_{s}"] = sum(plantar_fn[k] for k in ff_keys)
                macro_ft[f"heel_{s}"] = plantar_ft[f"heel_{s}"]
                ff_vec = sum((anat_ft_vec[k] for k in ff_keys), np.zeros(2, dtype=float))
                macro_ft[f"ball_{s}"] = float(math.hypot(ff_vec[0], ff_vec[1]))
                hal_n[s] = plantar_fn[f"hallux_{s}"]
                toe_n[s] = plantar_fn[f"hallux_{s}"] + plantar_fn[f"toes_{s}"]

                sdat = bf["sides"][s]
                p_mtp_a = np.array(ll["mtp_joint_offset_from_ankle_m"], dtype=float)
                R_mtp = _rx(q.get(f"mtp_{s}_rx", 0.0))
                R_hal = R_mtp @ _rx(q.get(f"hallux_{s}_rx", 0.0))
                R_toe = R_mtp @ _rx(q.get(f"toes_{s}_rx", 0.0))

                pts_ank = {
                    f"heel_{s}": np.array(sdat["heel_pad"]["pos_local_m"], dtype=float),
                    f"ball_medial_{s}": p_mtp_a + R_mtp @ np.array(sdat["ball_medial_pad"]["pos_local_m"], dtype=float),
                    f"ball_lateral_{s}": p_mtp_a + R_mtp @ np.array(sdat["ball_lateral_pad"]["pos_local_m"], dtype=float),
                    f"hallux_{s}": p_mtp_a + R_mtp @ np.array(sdat["hallux"]["mount_from_mtp_m"], dtype=float) + R_hal @ np.array(sdat["hallux"]["pad"]["pos_local_m"], dtype=float),
                    f"toes_{s}": p_mtp_a + R_mtp @ np.array(sdat["toes"]["mount_from_mtp_m"], dtype=float) + R_toe @ np.array(sdat["toes"]["pad"]["pos_local_m"], dtype=float),
                }
                fn_s = macro_fn[f"heel_{s}"] + macro_fn[f"ball_{s}"]
                if fn_s > 2.0:
                    cx_s = sum(plantar_fn[k] * float(pts_ank[k][0]) for k in pts_ank) / fn_s
                    cy_s = sum(plantar_fn[k] * float(pts_ank[k][1]) for k in pts_ank) / fn_s
                    cop_xy[s] = (cx_s, cy_s)
                else:
                    cop_xy[s] = (0.0, -0.045)
            cop_x_L, cop_L = cop_xy["L"]
            cop_x_R, cop_R = cop_xy["R"]
            hal_L, hal_R = hal_n["L"], hal_n["R"]
            toe_L, toe_R = toe_n["L"], toe_n["R"]
        else:
            fmode = self.get_footwear_mode()
            macro_fn = dict(plantar_fn)
            macro_ft = dict(plantar_ft)
            y_heel = float(ll["heel_pad_box"]["pos_from_ankle_m"][1])
            y_ball = float(ll["mtp_joint_offset_from_ankle_m"][1]) + float(ll["ball_pad_box"]["pos_from_mtp_m"][1])
            fn_l = macro_fn["heel_L"] + macro_fn["ball_L"]
            fn_r = macro_fn["heel_R"] + macro_fn["ball_R"]
            cop_L = (macro_fn["heel_L"] * y_heel + macro_fn["ball_L"] * y_ball) / fn_l if fn_l > 2.0 else -0.045
            cop_R = (macro_fn["heel_R"] * y_heel + macro_fn["ball_R"] * y_ball) / fn_r if fn_r > 2.0 else -0.045
            cop_x_L, cop_x_R = 0.0, 0.0
            hal_L, hal_R = 0.0, 0.0
            toe_L, toe_R = 0.0, 0.0

        ln = macro_fn["heel_L"] + macro_fn["ball_L"]
        rn = macro_fn["heel_R"] + macro_fn["ball_R"]
        # v1.2.3 3-State Plantar Contact Law (`SWM-METHOD-008b` guarded):
        # A foot explicitly declared as `leg_<s_>_tactile*` in `relaxed_zones` is treated as an
        # intentional gliding feeler ONLY while its normal load stays < 22.0 N AND the opposite
        # stance pillar carries >= 85% body weight. Stance pads are ALWAYS strictly slip-guarded!
        rz_low = getattr(self, "_active_relaxed_zones", ())
        min_pillar_n = 0.85 * 9.81 * self.weight_kg
        feeler_l = any(("leg_l_tactile" in z or "foot_l_tactile" in z) for z in rz_low) and (ln < 22.0) and (rn >= min_pillar_n)
        feeler_r = any(("leg_r_tactile" in z or "foot_r_tactile" in z) for z in rz_low) and (rn < 22.0) and (ln >= min_pillar_n)
        feeler_pads = set()
        if feeler_l:
            feeler_pads.update(("heel_L", "ball_L"))
        if feeler_r:
            feeler_pads.update(("heel_R", "ball_R"))
        slip = max(
            (macro_ft[k] / (self.mu * macro_fn[k]) for k in macro_fn if k not in feeler_pads and macro_fn[k] > 5.0),
            default=0.0,
        )
        feeler_glide = max(
            (macro_ft[k] / (self.mu * macro_fn[k]) for k in feeler_pads if macro_fn[k] > 0.5),
            default=0.0,
        )

        self._sole_cache = SoleSense(
            left_n=ln, right_n=rn, total_n=ln + rn,
            pads_n=macro_fn, pads_shear_n=macro_ft,
            cop_y_left_m=cop_L, cop_y_right_m=cop_R,
            ball_ratio_left=(macro_fn["ball_L"] / ln if ln > 5.0 else 0.0),
            ball_ratio_right=(macro_fn["ball_R"] / rn if rn > 5.0 else 0.0),
            left_unloaded=(ln < 5.0), right_unloaded=(rn < 5.0),
            peak_slip_ratio=slip,
            plantar_pads_n=plantar_fn,
            plantar_pads_shear_n=plantar_ft,
            cop_x_left_m=cop_x_L, cop_x_right_m=cop_x_R,
            hallux_n_left=hal_L, hallux_n_right=hal_R,
            toe_n_left=toe_L, toe_n_right=toe_R,
            footwear_mode=fmode,
            feeler_glide_ratio=feeler_glide,
        )

        # Inner-Ear Vestibular (ONLY Z-projection of head axes + gyro from sensordata -> 100% yaw/pos invariant!)
        sd = self.data.sensordata
        u_head = np.array([
            float(sd[self._sadr["imu_x"] + 2]),
            float(sd[self._sadr["imu_y"] + 2]),
            float(sd[self._sadr["imu_z"] + 2]),
        ], dtype=float)
        u_head /= max(float(np.linalg.norm(u_head)), 1e-6)
        w_head = np.array(sd[self._sadr["imu_gyro"] : self._sadr["imu_gyro"] + 3], dtype=float)

        pel = anthro["pelvis"]
        sh = anthro["shoulder_and_arms"]
        nh = anthro["neck_head_visor"]
        h_chest = anthro["hidden_anterior_chest_mass"]

        m_sum = float(pel["mass_kg"])
        w_com = m_sum * np.array(pel["com_offset_local_m"], dtype=float)
        leg_wc, leg_m, ank_p, low_p, sole_c = {}, {}, {}, {}, {}

        th_L, sh_L = float(ll["thigh_length_m"]), float(ll["shank_length_m"])
        m_th, m_sh = float(ll["thigh_mass_kg"]), float(ll["shank_mass_kg"])
        hb, bb = ll["heel_pad_box"], ll["ball_pad_box"]

        for s, hm in [("L", pel["hip_mount_L_local_m"]), ("R", pel["hip_mount_R_local_m"])]:
            p_hip = np.array(hm, dtype=float)
            R_th = _rx(q[f"hip_{s}_rx"]) @ _ry(q[f"hip_{s}_ry"]) @ _rz(q[f"hip_{s}_rz"])
            c_th = p_hip + R_th @ np.array([0.0, 0.0, float(ll["thigh_com_z_local_m"])])
            p_kn = p_hip + R_th @ np.array([0.0, 0.0, -th_L])
            R_sh = R_th @ _rx(q[f"knee_{s}_rx"])
            c_sh = p_kn + R_sh @ np.array([0.0, 0.0, float(ll["shank_com_z_local_m"])])
            p_ak = p_kn + R_sh @ np.array([0.0, 0.0, -sh_L])
            R_hf = R_sh @ _rx(q[f"ankle_{s}_rx"]) @ _ry(q[f"ankle_{s}_ry"]) @ _rz(q[f"ankle_{s}_rz"])
            p_mtp = p_ak + R_hf @ np.array(ll["mtp_joint_offset_from_ankle_m"])
            R_ff = R_hf @ _rx(q[f"mtp_{s}_rx"])

            # Canonical footprint reference midpoint (unchanged for blind footprint return!)
            p_hb_ref = p_ak + R_hf @ (np.array(hb["pos_from_ankle_m"]) + np.array([0.0, 0.0, -hb["half_size_m"][2]]))
            p_bb_ref = p_mtp + R_ff @ (np.array(bb["pos_from_mtp_m"]) + np.array([0.0, 0.0, -bb["half_size_m"][2]]))
            sole_c[s] = 0.5 * (p_hb_ref + p_bb_ref)

            if has_bf:
                bf = ll["barefoot_anatomy"]
                ms_bf = bf["masses_kg"]
                sdat = bf["sides"][s]
                m_hf = float(ms_bf["hindfoot_mass_kg"])
                m_ff = float(ms_bf["forefoot_mtp_mass_kg"])
                m_hal = float(ms_bf["hallux_mass_kg"])
                m_toe = float(ms_bf["toes_mass_kg"])

                c_hf = p_ak + R_hf @ np.array([0.0, 0.005, -0.035])
                c_ff = p_mtp + R_ff @ np.array([0.0, -0.032, -0.008])

                p_hal = p_mtp + R_ff @ np.array(sdat["hallux"]["mount_from_mtp_m"])
                R_hal = R_ff @ _rx(q.get(f"hallux_{s}_rx", 0.0))
                c_hal = p_hal + R_hal @ np.array(sdat["hallux"]["com_local_m"])

                p_toe = p_mtp + R_ff @ np.array(sdat["toes"]["mount_from_mtp_m"])
                R_toe = R_ff @ _rx(q.get(f"toes_{s}_rx", 0.0))
                c_toe = p_toe + R_toe @ np.array(sdat["toes"]["com_local_m"])

                ms = m_th + m_sh + m_hf + m_ff + m_hal + m_toe
                wc = m_th * c_th + m_sh * c_sh + m_hf * c_hf + m_ff * c_ff + m_hal * c_hal + m_toe * c_toe

                low_p[s] = (
                    p_ak + R_hf @ (np.array(sdat["heel_pad"]["pos_local_m"]) + np.array([0.0, 0.0, -sdat["heel_pad"]["half_size_m"][2]])),
                    p_mtp + R_ff @ (np.array(sdat["ball_medial_pad"]["pos_local_m"]) + np.array([0.0, 0.0, -sdat["ball_medial_pad"]["half_size_m"][2]])),
                    p_mtp + R_ff @ (np.array(sdat["ball_lateral_pad"]["pos_local_m"]) + np.array([0.0, 0.0, -sdat["ball_lateral_pad"]["half_size_m"][2]])),
                    p_hal + R_hal @ (np.array(sdat["hallux"]["pad"]["pos_local_m"]) + np.array([0.0, 0.0, -sdat["hallux"]["pad"]["half_size_m"][2]])),
                    p_toe + R_toe @ (np.array(sdat["toes"]["pad"]["pos_local_m"]) + np.array([0.0, 0.0, -sdat["toes"]["pad"]["half_size_m"][2]])),
                )
            else:
                m_hf, m_ff = float(ll["hindfoot_mass_kg"]), float(ll["forefoot_mtp_mass_kg"])
                c_hf = p_ak + R_hf @ np.array([0.0, 0.005, -0.035])
                c_ff = p_mtp + R_ff @ np.array([0.0, -0.040, -0.008])
                ms = m_th + m_sh + m_hf + m_ff
                wc = m_th * c_th + m_sh * c_sh + m_hf * c_hf + m_ff * c_ff
                low_p[s] = (p_hb_ref, p_bb_ref)

            leg_m[s], leg_wc[s] = ms, wc
            m_sum += ms
            w_com += wc
            ank_p[s] = p_ak

        p_sp = np.array(pel["spine_mount_local_m"], dtype=float)
        R_sp = np.eye(3)
        w_chain_pel = np.zeros(3, dtype=float)
        for idx, seg in enumerate(spine):
            lvl = seg["level"]
            if idx > 0:
                p_sp = p_sp + R_sp @ np.array([0.0, 0.0, float(spine[idx - 1]["slice_height_m"])])
            Rx_i = _rx(q[f"sp_{lvl}_rx"])
            Ry_i = _ry(q[f"sp_{lvl}_ry"])
            w_chain_pel += R_sp[:, 0] * qd[f"sp_{lvl}_rx"]
            R_sp = R_sp @ Rx_i
            w_chain_pel += R_sp[:, 1] * qd[f"sp_{lvl}_ry"]
            R_sp = R_sp @ Ry_i
            w_chain_pel += R_sp[:, 2] * qd[f"sp_{lvl}_rz"]
            R_sp = R_sp @ _rz(q[f"sp_{lvl}_rz"])

            mv = float(seg["mass_kg"])
            m_sum += mv
            w_com += mv * (p_sp + R_sp @ np.array(seg["slice_com_offset_local_m"]))
            if seg["name"] == h_chest["parent_vertebra"] and h_chest["physics_enabled"]:
                mc = float(h_chest["mass_kg"])
                m_sum += mc
                w_com += mc * (p_sp + R_sp @ np.array(h_chest["pos_local_m"]))
            if seg["name"] == sh["clavicle_parent"]:
                cm = float(sh["clavicle_mass_kg"])
                uL, um = float(sh["upper_arm_length_m"]), float(sh["upper_arm_mass_kg"])
                fL, fm = float(sh["forearm_length_m"]), float(sh["forearm_mass_kg"])
                hm_a = float(sh["hand_mass_kg"])
                for s, cmnt, cspn in [("L", sh["clavicle_mount_L_local_m"], sh["clavicle_span_L_m"]), ("R", sh["clavicle_mount_R_local_m"], sh["clavicle_span_R_m"])]:
                    p_cl = p_sp + R_sp @ np.array(cmnt)
                    R_cl = R_sp @ _rz(q[f"clav_{s}_rz"]) @ _ry(q[f"clav_{s}_ry"])
                    csp = np.array(cspn, dtype=float)
                    m_sum += cm
                    w_com += cm * (p_cl + R_cl @ (0.5 * csp))
                    p_sh = p_cl + R_cl @ csp
                    R_ua = R_cl @ _rx(q[f"sh_{s}_rx"]) @ _ry(q[f"sh_{s}_ry"]) @ _rz(q[f"sh_{s}_rz"])
                    m_sum += um
                    w_com += um * (p_sh + R_ua @ np.array([0.0, 0.0, -0.48 * uL]))
                    p_el = p_sh + R_ua @ np.array([0.0, 0.0, -uL])
                    R_fa = R_ua @ _rx(-q[f"elbow_{s}_flex"]) @ _rz(q[f"forearm_{s}_twist"])
                    m_sum += fm
                    w_com += fm * (p_el + R_fa @ np.array([0.0, 0.0, -0.47 * fL]))
                    p_wr = p_el + R_fa @ np.array([0.0, 0.0, -fL])
                    R_hw = R_fa @ _rx(q[f"wrist_{s}_rx"]) @ _ry(q[f"wrist_{s}_ry"])
                    m_sum += hm_a
                    w_com += hm_a * (p_wr + R_hw @ np.array([0.0, 0.0, -0.075]))

        R_t1 = R_sp.copy()
        w_spine_pel = w_chain_pel.copy()

        nkL, nkm = float(nh["neck_length_m"]), float(nh["neck_mass_kg"])
        p_nk = p_sp + R_t1 @ np.array(nh["neck_mount_local_m"])
        R_nk = R_t1.copy()
        w_chain_pel += R_nk[:, 0] * qd["neck_rx"]
        R_nk = R_nk @ _rx(q["neck_rx"])
        w_chain_pel += R_nk[:, 1] * qd["neck_ry"]
        R_nk = R_nk @ _ry(q["neck_ry"])
        w_chain_pel += R_nk[:, 2] * qd["neck_rz"]
        R_nk = R_nk @ _rz(q["neck_rz"])

        m_sum += nkm
        w_com += nkm * (p_nk + R_nk @ np.array([0.0, -0.010, 0.5 * nkL]))
        p_hd = p_nk + R_nk @ np.array([0.0, -0.008, nkL])
        R_head = R_nk
        hdm, eym = float(nh["head_skull_mass_kg"]), float(nh["eye_rig_mass_kg"])
        m_sum += hdm + eym
        w_com += hdm * (p_hd + R_head @ np.array([0.0, -0.018, 0.092])) + eym * (p_hd + R_head @ np.array(nh["eye_rig_offset_in_head_m"]))

        com_pel = w_com / m_sum
        m_hat = m_sum - leg_m["L"] - leg_m["R"]
        hat_pel = (w_com - leg_wc["L"] - leg_wc["R"]) / m_hat

        u_pel = R_head @ u_head
        u_pel /= max(float(np.linalg.norm(u_pel)), 1e-6)
        u_t1 = R_t1.T @ u_pel
        w_pel = R_head @ w_head - w_chain_pel
        w_t1 = R_t1.T @ (w_pel + w_spine_pel)

        head_pitch = math.atan2(u_head[1], u_head[2])
        head_roll = math.atan2(-u_head[0], math.hypot(u_head[1], u_head[2]))
        pel_pitch = math.atan2(u_pel[1], u_pel[2])
        pel_roll = math.atan2(-u_pel[0], math.hypot(u_pel[1], u_pel[2]))
        t1_pitch = math.atan2(u_t1[1], u_t1[2])
        t1_roll = math.atan2(-u_t1[0], math.hypot(u_t1[1], u_t1[2]))

        ex_raw = np.array([1.0, 0.0, 0.0]) - u_pel[0] * u_pel
        ex_h = ex_raw / max(float(np.linalg.norm(ex_raw)), 1e-6)
        ey_h = np.cross(u_pel, ex_h)

        proj_xy = lambda v: [float(np.dot(v, ex_h)), float(np.dot(v, ey_h))]
        ank_mid = 0.5 * (ank_p["L"] + ank_p["R"])
        hip_mid = 0.5 * (np.array(pel["hip_mount_L_local_m"]) + np.array(pel["hip_mount_R_local_m"]))
        com_mid_xy = np.array(proj_xy(com_pel - ank_mid), dtype=float)

        if self._prev_com_mid is not None:
            raw_v = (com_mid_xy - self._prev_com_mid) / self.dt
            alpha = self.dt / (0.016 + self.dt)
            self._com_vel_xy = (1.0 - alpha) * self._com_vel_xy + alpha * raw_v
        self._prev_com_mid = com_mid_xy.copy()

        z_L = min(float(np.dot(pt, u_pel)) for pt in low_p["L"])
        z_R = min(float(np.dot(pt, u_pel)) for pt in low_p["R"])
        clr_L = max(0.0, z_L - z_R)
        clr_R = max(0.0, z_R - z_L)

        dp = abs(pel_pitch - self._tare_pitch)
        dr = abs(pel_roll - self._tare_roll)
        dc = float(np.linalg.norm(com_mid_xy - self._tare_com_xy))
        w_mag = float(np.linalg.norm(w_pel[:2]))
        raw_loss = math.hypot(dp / 0.06, dr / 0.06) + 0.6 * (dc / 0.05) + 0.15 * w_mag
        bal_loss = 0.0 if raw_loss < 0.025 else round(raw_loss - 0.025, 4)

        self._bal_cache = BalanceSense(
            total_loss=bal_loss,
            head_pitch_rad=head_pitch, head_roll_rad=head_roll,
            pelvis_pitch_rad=pel_pitch, pelvis_roll_rad=pel_roll,
            t1_pitch_rad=t1_pitch, t1_roll_rad=t1_roll,
            pelvis_omega=[float(v) for v in w_pel],
            t1_omega=[float(v) for v in w_t1],
            head_omega=[float(v) for v in w_head],
            com_rel_midfoot_xy=[float(v) for v in com_mid_xy],
            com_rel_left_xy=proj_xy(com_pel - ank_p["L"]),
            com_rel_right_xy=proj_xy(com_pel - ank_p["R"]),
            com_vel_xy=[float(v) for v in self._com_vel_xy],
            hat_rel_hip_mid_xy=proj_xy(hat_pel - hip_mid),
        )

        strain = {}
        for s, fn_s in [("L", ln), ("R", rn)]:
            strain[f"ankle_{s}"] = hannah.compute_hill_strain(q[f"ankle_{s}_rx"], 0.0, rom["ankle_rx"], abs(af[f"act_ankle_{s}_rx"]) / 115.0, 0.30 * fn_s / 588.6)
            strain[f"hip_{s}"] = hannah.compute_hill_strain(q[f"hip_{s}_rx"], 0.0, rom["hip_rx"], abs(af[f"act_hip_{s}_rx"]) / 140.0, 0.25 * fn_s / 588.6)
        u_sp = min(1.0, (abs(af["act_spine_sagittal"]) + abs(af["act_spine_lateral"])) / 85.0)
        strain["spine_max_disc"] = max(
            max(
                hannah.compute_hill_strain(q[f"sp_{seg['level']}_rx"], float(seg["neutral_rx_rad"]), seg["rom_rx_rad"], 0.45 * u_sp, 0.10),
                hannah.compute_hill_strain(q[f"sp_{seg['level']}_ry"], 0.0, seg["rom_ry_rad"], 0.45 * u_sp, 0.10),
            )
            for seg in spine
        )
        self._prop_cache = ProprioSense(
            qpos=q, qvel=qd, act_force=af, strain_04=strain,
            peak_strain=max(strain.values()),
            ego_clearance_left_m=clr_L,
            ego_clearance_right_m=clr_R,
            left_rel_right_xy_m=proj_xy(sole_c["L"] - sole_c["R"]),
            right_rel_left_xy_m=proj_xy(sole_c["R"] - sole_c["L"]),
        )

    def get_balance_loss(self) -> BalanceSense:
        self._update_ego_state()
        return self._bal_cache

    def get_sole_sense(self) -> SoleSense:
        self._update_ego_state()
        return self._sole_cache

    def get_proprioception(self) -> ProprioSense:
        self._update_ego_state()
        return self._prop_cache

    def get_bipedal_stand_reflex(self) -> dict:
        """Innate 1st-person brainstem standing tone (0% world coordinates!)."""
        if getattr(self, "_pose_mode", "neutral_stand") in ("diagonal_stand_L_fwd", "diagonal_stand_R_fwd"):
            bal = self.get_balance_loss()
            soles = self.get_sole_sense()
            prop = self.get_proprioception()
            q, qd = prop.qpos, prop.qvel
            anthro = self.world["character_anthropometry"]
            ll = anthro["lower_limb"]
            if "barefoot_anatomy" in ll:
                ms_bf = ll["barefoot_anatomy"]["masses_kg"]
                m_foot = float(ms_bf["hindfoot_mass_kg"]) + float(ms_bf["forefoot_mtp_mass_kg"]) + float(ms_bf["hallux_mass_kg"]) + float(ms_bf["toes_mass_kg"])
            else:
                m_foot = float(ll["hindfoot_mass_kg"]) + float(ll["forefoot_mtp_mass_kg"])
            m_leg = float(ll["thigh_mass_kg"]) + float(ll["shank_mass_kg"]) + m_foot
            m_tot = float(anthro["total_mass_kg"])
            m_hat = m_tot - 2.0 * m_leg
            w_tot = m_tot * 9.81

            cx, cy = bal.com_rel_midfoot_xy
            vx, vy = bal.com_vel_xy
            hx, hy = bal.hat_rel_hip_mid_xy
            prx, pry = bal.pelvis_pitch_rad, bal.pelvis_roll_rad
            pw, tw = bal.pelvis_omega, bal.t1_omega

            lr = prop.left_rel_right_xy_m
            x_L, y_L = 0.5 * float(lr[0]), 0.5 * float(lr[1])
            x_R, y_R = -x_L, -y_L
            y_goal = -0.042
            err_x = cx
            err_y = cy - y_goal

            tau_tot_ax = w_tot * (-cy) - 480.0 * err_y - 175.0 * vy
            tau_tot_ay = w_tot * cx + 460.0 * err_x + 155.0 * vx

            cmd = {}
            for s in ("L", "R"):
                tau_ax = 0.5 * tau_tot_ax - 24.0 * qd[f"ankle_{s}_rx"]
                tau_ay = 0.5 * tau_tot_ay - 20.0 * qd[f"ankle_{s}_ry"]
                cmd[f"ankle_{s}_rx"] = tau_ax
                cmd[f"ankle_{s}_ry"] = tau_ay
                cmd[f"ankle_{s}_rz"] = -52.0 * q[f"ankle_{s}_rz"] - 6.0 * qd[f"ankle_{s}_rz"]
                f_ball = max(0.0, (tau_ax + 0.005 * 0.5 * w_tot) / 0.145)
                cmd[f"mtp_{s}_rx"] = 0.045 * f_ball - 44.0 * q[f"mtp_{s}_rx"] - 3.5 * qd[f"mtp_{s}_rx"]
                k_ref = float(self._diag_tare_q.get(f"knee_{s}_rx", 0.220))
                cmd[f"knee_{s}_rx"] = -4.0 + 340.0 * (k_ref - q[f"knee_{s}_rx"]) - 36.0 * qd[f"knee_{s}_rx"]
                cmd[f"hip_{s}_rx"] = 0.5 * m_hat * 9.81 * (-hy) + 15.1 * q[f"hip_{s}_rx"] + 135.0 * prx + 26.0 * pw[0] - 6.0 * qd[f"hip_{s}_rx"]
                cmd[f"hip_{s}_ry"] = 0.5 * m_hat * 9.81 * hx + 15.1 * q[f"hip_{s}_ry"] + 145.0 * pry + 26.0 * pw[1] - 6.0 * qd[f"hip_{s}_ry"]
                rz_ref = float(self._diag_tare_q.get(f"hip_{s}_rz", 0.0))
                cmd[f"hip_{s}_rz"] = 55.0 * (rz_ref - q[f"hip_{s}_rz"]) + 14.0 * pw[2] - 6.0 * qd[f"hip_{s}_rz"]

            t1_rel_rx = bal.t1_pitch_rad - prx
            t1_rel_ry = bal.t1_roll_rad - pry
            t1_rel_rz = sum(q[f"sp_{seg['level']}_rz"] for seg in anthro["spine_17_lamellae"])
            cmd["spine_sagittal"] = -5.50 - 75.0 * t1_rel_rx - 10.5 * tw[0] + 16.0 * err_y
            cmd["spine_lateral"] = -65.0 * t1_rel_ry - 9.5 * tw[1] - 22.0 * err_x
            cmd["spine_twist"] = -22.0 * t1_rel_rz - 4.0 * (tw[2] - pw[2])
            cmd["neck_rx"] = -0.58 + 48.0 * (-bal.t1_pitch_rad - q["neck_rx"]) - 4.5 * qd["neck_rx"]
            cmd["neck_ry"] = 48.0 * (-bal.t1_roll_rad - q["neck_ry"]) - 4.5 * qd["neck_ry"]
            cmd["neck_rz"] = -28.0 * q["neck_rz"] - 3.2 * qd["neck_rz"]
            return cmd
        bal = self.get_balance_loss()
        prop = self.get_proprioception()
        q, qd = prop.qpos, prop.qvel

        anthro = self.world["character_anthropometry"]
        ll = anthro["lower_limb"]
        m_leg = float(ll["thigh_mass_kg"]) + float(ll["shank_mass_kg"]) + float(ll["hindfoot_mass_kg"]) + float(ll["forefoot_mtp_mass_kg"])
        m_tot = float(anthro["total_mass_kg"])
        m_hat = m_tot - 2.0 * m_leg
        g = 9.81

        cx, cy = bal.com_rel_midfoot_xy
        vx, vy = bal.com_vel_xy
        err_y = cy - (-0.042)
        err_x = cx
        hx, hy = bal.hat_rel_hip_mid_xy
        prx, pry = bal.pelvis_pitch_rad, bal.pelvis_roll_rad
        pw = bal.pelvis_omega
        tw = bal.t1_omega

        cmd = {}
        for s in ("L", "R"):
            tau_ax = 0.5 * m_tot * g * (-cy) - 480.0 * err_y - 175.0 * vy - 24.0 * qd[f"ankle_{s}_rx"]
            tau_ay = 0.5 * m_tot * g * cx + 460.0 * err_x + 155.0 * vx - 20.0 * qd[f"ankle_{s}_ry"]
            cmd[f"ankle_{s}_rx"] = tau_ax
            cmd[f"ankle_{s}_ry"] = tau_ay
            cmd[f"ankle_{s}_rz"] = -55.0 * q[f"ankle_{s}_rz"] - 6.0 * qd[f"ankle_{s}_rz"]
            f_ball = max(0.0, (tau_ax + 0.005 * 0.5 * m_tot * g) / 0.145)
            cmd[f"mtp_{s}_rx"] = 0.045 * f_ball - 45.0 * q[f"mtp_{s}_rx"] - 3.5 * qd[f"mtp_{s}_rx"]
            cmd[f"knee_{s}_rx"] = 340.0 * (0.025 - q[f"knee_{s}_rx"]) - 36.0 * qd[f"knee_{s}_rx"]
            cmd[f"hip_{s}_rx"] = 0.5 * m_hat * g * (-hy) + 135.0 * prx + 26.0 * pw[0] - 6.0 * qd[f"hip_{s}_rx"]
            cmd[f"hip_{s}_ry"] = 0.5 * m_hat * g * hx + 145.0 * pry + 26.0 * pw[1] - 6.0 * qd[f"hip_{s}_ry"]
            cmd[f"hip_{s}_rz"] = 16.0 * pw[2] - 6.0 * qd[f"hip_{s}_rz"]

        t1_rel_rx = bal.t1_pitch_rad - prx
        t1_rel_ry = bal.t1_roll_rad - pry
        t1_rel_rz = sum(q[f"sp_{seg['level']}_rz"] for seg in anthro["spine_17_lamellae"])
        cmd["spine_sagittal"] = -5.50 - 75.0 * t1_rel_rx - 10.5 * tw[0] + 16.0 * err_y
        cmd["spine_lateral"] = -65.0 * t1_rel_ry - 9.5 * tw[1] - 22.0 * err_x
        cmd["spine_twist"] = -22.0 * t1_rel_rz - 4.0 * (tw[2] - pw[2])
        cmd["neck_rx"] = -0.58 + 48.0 * (-bal.t1_pitch_rad - q["neck_rx"]) - 4.5 * qd["neck_rx"]
        cmd["neck_ry"] = 48.0 * (-bal.t1_roll_rad - q["neck_ry"]) - 4.5 * qd["neck_ry"]
        cmd["neck_rz"] = -28.0 * q["neck_rz"] - 3.2 * qd["neck_rz"]
        return cmd

    def set_muscles(self, torques_nm: dict, phase="active", expected_soles_n=None, relaxed_zones=None):
        """Apply muscle torques in Nm; all omitted muscles (e.g. arms, swing knee) stay strictly 0.0 Nm."""
        self.data.ctrl[:] = 0.0
        applied = {}
        for k, val in torques_nm.items():
            aname = k if k.startswith("act_") else f"act_{k}"
            idx = self._act.get(aname)
            if idx is None:
                raise KeyError(f"Unknown muscle actuator: '{k}' (resolved as '{aname}')")
            fval = float(val)
            self.data.ctrl[idx] = fval
            applied[aname] = fval
        self._active_relaxed_zones = tuple(str(z).lower() for z in relaxed_zones) if relaxed_zones else ()
        if self._timeline is not None:
            self._timeline._record_carbon_intent(phase, applied, expected_soles_n, relaxed_zones)

    def enter_timeline(
        self,
        pose="neutral_stand",
        max_seconds=5.0,
        episode_id="bm_episode",
        fps=24,
        settle_seconds=0.35,
        perturbations=None,
        tier="baby",
        footwear_mode=None,
    ):
        global _ACTIVE_CURRICULUM_TIER
        if tier not in FAIRWAY_TIERS:
            raise ValueError(f"Unsupported curriculum tier: {tier!r} (expected {tuple(FAIRWAY_TIERS)})")
        if footwear_mode is not None:
            self.set_footwear_mode(footwear_mode)
        else:
            self.footwear_mode = self.get_footwear_mode()
        _ACTIVE_CURRICULUM_TIER = tier
        self.world, xml_str, checklist = self._build_world_and_mjcf(
            world_id=f"swm_{episode_id}",
            duration_s=max_seconds,
            fps=fps,
            task_parameters={
                "pose": pose,
                "perturbations": perturbations or [],
                "curriculum_tier": tier,
                "footwear_mode": self.get_footwear_mode(),
            },
        )
        self.model = mujoco.MjModel.from_xml_string(xml_str)
        self.data = mujoco.MjData(self.model)
        self._pose_mode = str(pose)
        self._diag_tare_q = {}
        if pose == "neutral_stand":
            hannah.apply_pose_to_mujoco(self.model, self.data, hannah.get_neutral_stand_pose(self.world), mujoco)
        elif pose in ("diagonal_stand_L_fwd", "diagonal_stand_R_fwd"):
            hannah.apply_pose_to_mujoco(self.model, self.data, hannah.get_neutral_stand_pose(self.world), mujoco)
        else:
            raise ValueError(f"Unsupported start pose: {pose}")

        self._step_counter = 0
        self._init_handles()

        if pose in ("diagonal_stand_L_fwd", "diagonal_stand_R_fwd"):
            fwd_s, rear_s = ("L", "R") if pose == "diagonal_stand_L_fwd" else ("R", "L")
            diag_q = {
                f"hip_{fwd_s}_rx": -0.2011, f"knee_{fwd_s}_rx": 0.2566, f"ankle_{fwd_s}_rx": -0.0555,
                f"hip_{rear_s}_rx": -0.0078, f"knee_{rear_s}_rx": 0.2200, f"ankle_{rear_s}_rx": -0.2122,
                "mtp_L_rx": 0.0, "mtp_R_rx": 0.0,
            }
            for jn, jv in diag_q.items():
                if jn in self._jq:
                    self.data.qpos[self._jq[jn]] = float(jv)
            self._diag_tare_q = {jn: float(self.data.qpos[adr]) for jn, adr in self._jq.items()}
            mujoco.mj_forward(self.model, self.data)
            min_sole_z = min(
                float(self.data.geom_xpos[gid][2]) - self._pad_half_z[pk]
                for pk, gid in self._pads.items() if gid >= 0
            )
            root_jid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, "root_free")
            z_adr = (self.model.jnt_qposadr[root_jid] + 2) if root_jid >= 0 else 2
            self.data.qpos[z_adr] -= (min_sole_z - 0.0005)
            mujoco.mj_forward(self.model, self.data)
            self._cached_step = -1
            self._update_ego_state()
            self._tare_com_xy = np.array(self._bal_cache.com_rel_midfoot_xy, dtype=float)
            self._cached_step = -1

        # Pre-settle onto floor BEFORE Timeline t=0 so shoes establish ~588.6 N contact & IMU zeroes cleanly!
        settle_steps = int(round(float(settle_seconds) / self.dt))
        self._timeline = None
        self._active_relaxed_zones = ()
        for _ in range(settle_steps):
            self.set_muscles(self.get_bipedal_stand_reflex())
            mujoco.mj_step(self.model, self.data)
            self._step_counter += 1

        self.data.time = 0.0
        self._com_vel_xy[:] = 0.0
        self._update_ego_state()
        self._tare_pitch = self._bal_cache.pelvis_pitch_rad
        self._tare_roll = self._bal_cache.pelvis_roll_rad
        self._tare_com_xy = np.array(self._bal_cache.com_rel_midfoot_xy, dtype=float)
        self._cached_step = -1

        self._timeline = Timeline(self, episode_id=episode_id, checklist=checklist, perturbations=perturbations or [])
        return self._timeline


class Timeline:
    """Dark MuJoCo Execution Loop + Synchronized 3-Track REM Oscilloscope + Blender Mirror."""

    def __init__(self, human: Human, episode_id: str, checklist: dict, perturbations: list):
        self.human = human
        self.episode_id = episode_id
        self.checklist = checklist
        self.perturbations = list(perturbations)
        self.rem_dir = os.path.join("REM_Stapel", episode_id)
        os.makedirs(self.rem_dir, exist_ok=True)

        self.world_path = os.path.join(self.rem_dir, f"meta_{episode_id}_world.json")
        self.traj_path = os.path.join(self.rem_dir, f"trajectory_{episode_id}.json")
        self.report_path = os.path.join(self.rem_dir, f"mujoco_report_{episode_id}.yaml")
        self.world_sha256, self.world_sha8 = hannah.save_world_spec(human.world, self.world_path)

        env = human.world["environment"]
        self.fps = int(env["fps"])
        self.dt = float(env["sim_timestep_s"])
        self.steps_per_frame = int(round(1.0 / (self.fps * self.dt)))
        self.max_steps = int(env["total_frames"]) * self.steps_per_frame

        self.frames = []
        self._stop_requested = False
        self._custom_gates = {}
        self._sealed = False
        self._last_intent = {"phase": "init", "applied": {}, "expected_soles_n": None, "relaxed_zones": []}
        self._t_wall0 = time.perf_counter()

        m = human.model
        self._pel_bid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "MTA_Pelvis_Root")
        self._head_bid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "V6_Visor_Head")
        self._lam_gids = [
            mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, f"Geom_{s['name']}")
            for s in human.world["character_anthropometry"]["spine_17_lamellae"]
        ]
        self._pad_gids = human._pads
        self._export_joints = [
            mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j)
            for j in range(m.njnt)
            if mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) != "root_free"
        ]
        self._prev_frame_joints = None
        self._verdict = "PENDING"

    def trigger_perturbation(self, body_name, force_world_n, delay_s=0.0, duration_s=0.60, tag="p2b_pelvis"):
        """Schedule state-coupled lab perturbation (e.g. +0.35 s after single-leg hold confirmed)."""
        t_start = float(self.human.data.time) + float(delay_s)
        self.perturbations.append({
            "body": body_name,
            "t_window_s": [t_start, t_start + float(duration_s)],
            "peak_force_world_n": list(force_world_n),
            "tag": tag,
        })

    def stop_early(self):
        self._stop_requested = True

    def set_custom_gates(self, gates_dict: dict):
        """Register task-specific gates (can be called inside OR right after the timeline loop)."""
        self._custom_gates.update({k: bool(v) for k, v in gates_dict.items()})
        if self._sealed:
            self._finalize_and_seal(quiet=False)

    def _record_carbon_intent(self, phase, applied, expected_soles_n, relaxed_zones):
        self._last_intent = {
            "phase": str(phase),
            "applied": applied,
            "expected_soles_n": expected_soles_n,
            "relaxed_zones": list(relaxed_zones) if relaxed_zones else ["arms_L_R"],
        }

    def __iter__(self):
        m, d = self.human.model, self.human.data
        for step in range(self.max_steps):
            if self._stop_requested:
                break
            t_s = step * self.dt
            d.xfrc_applied[:] = 0.0
            p_weights = {"p2a_chest": 0.0, "p2b_pelvis": 0.0, "p2c_twist": 0.0}
            for p in self.perturbations:
                w = smooth_bell(t_s, p["t_window_s"][0], p["t_window_s"][1])
                if w > 0.0:
                    bid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, p["body"])
                    if "peak_force_world_n" in p:
                        d.xfrc_applied[bid, :3] += w * np.array(p["peak_force_world_n"], dtype=float)
                    if "peak_torque_world_nm" in p:
                        d.xfrc_applied[bid, 3:6] += w * np.array(p["peak_torque_world_nm"], dtype=float)
                    tag = p.get("tag", "p2b_pelvis")
                    if tag in p_weights:
                        p_weights[tag] = max(p_weights[tag], w)

            yield step

            mujoco.mj_step(m, d)
            self.human._step_counter += 1

            if (step + 1) % self.steps_per_frame == 0:
                self._capture_24fps_frame(p_weights)
                if float(d.xpos[self._pel_bid][2]) < 0.55:
                    break

        self._sealed = True
        self._finalize_and_seal(quiet=bool(self._custom_gates))

    def _capture_24fps_frame(self, p_weights):
        d = self.human.data
        bal = self.human.get_balance_loss()
        soles = self.human.get_sole_sense()
        prop = self.human.get_proprioception()

        fno = len(self.frames) + 1
        pel_pos = [round(float(v), 6) for v in d.xpos[self._pel_bid]]
        pel_quat = [round(float(v), 6) for v in d.xquat[self._pel_bid]]
        pel_rpy = [round(float(v), 6) for v in hannah.quat_to_euler_xyz(pel_quat)]
        com_w = [round(float(v), 6) for v in d.subtree_com[self._pel_bid]]

        hz_map = self.human._pad_half_z
        clr_w_L = min(
            float(d.geom_xpos[gid][2]) - hz_map[pk]
            for pk, gid in self._pad_gids.items() if pk.endswith("_L")
        )
        clr_w_R = min(
            float(d.geom_xpos[gid][2]) - hz_map[pk]
            for pk, gid in self._pad_gids.items() if pk.endswith("_R")
        )
        lam_ys = [float(d.geom_xpos[gid][1]) for gid in self._lam_gids]
        plumb_mm = (max(lam_ys) - min(lam_ys)) * 1000.0
        hrpy = hannah.quat_to_euler_xyz(d.xquat[self._head_bid])
        head_tilt_deg = math.degrees(math.hypot(hrpy[0], hrpy[1]))

        jmap = {jn: round(prop.qpos[jn], 6) for jn in self._export_joints}
        max_j_delta_deg = 0.0
        if self._prev_frame_joints is not None:
            max_j_delta_deg = max(abs(math.degrees(jmap[jn] - self._prev_frame_joints[jn])) for jn in jmap)
        self._prev_frame_joints = dict(jmap)

        exp_s = self._last_intent["expected_soles_n"]
        surprise_n = 0.0
        if exp_s is not None:
            surprise_n = abs(soles.left_n - float(exp_s[0])) + abs(soles.right_n - float(exp_s[1]))

        af = prop.act_force
        eff_sp = abs(af["act_spine_sagittal"]) + abs(af["act_spine_lateral"])
        m02 = {
            "calf_L": round(min(1.0, abs(af["act_ankle_L_rx"]) / 55.0), 4),
            "calf_R": round(min(1.0, abs(af["act_ankle_R_rx"]) / 55.0), 4),
            "quad_L": round(min(1.0, abs(af["act_knee_L_rx"]) / 75.0), 4),
            "quad_R": round(min(1.0, abs(af["act_knee_R_rx"]) / 75.0), 4),
            "glute_hip_L": round(min(1.0, math.hypot(af["act_hip_L_rx"], af["act_hip_L_ry"]) / 65.0), 4),
            "glute_hip_R": round(min(1.0, math.hypot(af["act_hip_R_rx"], af["act_hip_R_ry"]) / 65.0), 4),
            "deltoid_L": round(min(1.0, math.hypot(af["act_sh_L_rx"], af["act_sh_L_ry"]) / 16.0), 4),
            "deltoid_R": round(min(1.0, math.hypot(af["act_sh_R_rx"], af["act_sh_R_ry"]) / 16.0), 4),
            "erector_spinae": round(min(1.0, (eff_sp + 4.0) / 35.0), 4),
        }

        self.frames.append({
            "frame": fno,
            "t_s": round(float(d.time), 4),
            "pelvis_pos_m": pel_pos,
            "pelvis_quat_wxyz": pel_quat,
            "pelvis_rpy_rad": pel_rpy,
            "whole_body_com_m": com_w,
            "torso_plumb_span_mm": round(plumb_mm, 3),
            "joints_rad": jmap,
            "tactile_03_sole_pads_n": {k: round(v, 3) for k, v in soles.pads_n.items()},
            "tactile_03_plantar_pads_n": {k: round(v, 3) for k, v in (soles.plantar_pads_n or soles.pads_n).items()},
            "total_grf_n": round(soles.total_n, 3),
            "muscles_02_activation": m02,
            "strain_04_summary": {k: round(v, 4) for k, v in prop.strain_04.items()},
            "perturbation_weights": {k: round(v, 3) for k, v in p_weights.items()},
            "track_1_carbon_intent": {
                "phase": self._last_intent["phase"],
                "felt_balance_loss": bal.total_loss,
                "ego_clearance_m": {"L": round(prop.ego_clearance_left_m, 4), "R": round(prop.ego_clearance_right_m, 4)},
                "tactile_surprise_delta_n": round(surprise_n, 2),
                "relaxed_zones": self._last_intent["relaxed_zones"],
                "active_knee_cmd_nm": {
                    "L": round(self._last_intent["applied"].get("act_knee_L_rx", 0.0), 3),
                    "R": round(self._last_intent["applied"].get("act_knee_R_rx", 0.0), 3),
                },
            },
            "track_2_mujoco_physics": {
                "world_sole_clearance_m": {"L": round(clr_w_L, 4), "R": round(clr_w_R, 4)},
                "sole_forces_n": {"L": round(soles.left_n, 2), "R": round(soles.right_n, 2)},
                "slip_ratio": round(soles.peak_slip_ratio, 4),
                "peak_strain_04": round(prop.peak_strain, 4),
                "gate_9_plumb_mm": round(plumb_mm, 3),
            },
            "track_3_optical_mirror": {
                "frame_max_joint_delta_deg": round(max_j_delta_deg, 4),
                "visor_head_tilt_deg": round(head_tilt_deg, 3),
                "human_qs_label": "PENDING_REVIEW",
            },
        })

    def _finalize_and_seal(self, quiet=False):
        actual_frames = len(self.frames)
        self.human.world["environment"]["total_frames"] = actual_frames
        self.human.world["environment"]["duration_s"] = round(actual_frames / float(self.fps), 4)
        self.world_sha256, self.world_sha8 = hannah.save_world_spec(self.human.world, self.world_path)

        min_pel_z = min((fr["pelvis_pos_m"][2] for fr in self.frames), default=0.0)
        peak_strain = max((fr["track_2_mujoco_physics"]["peak_strain_04"] for fr in self.frames), default=9.9)
        peak_slip = max((fr["track_2_mujoco_physics"]["slip_ratio"] for fr in self.frames), default=9.9)
        max_plumb = max((fr["torso_plumb_span_mm"] for fr in self.frames), default=999.0)
        max_head_deg = max((fr["track_3_optical_mirror"]["visor_head_tilt_deg"] for fr in self.frames), default=99.0)
        max_j_deg = max((fr["track_3_optical_mirror"]["frame_max_joint_delta_deg"] for fr in self.frames), default=99.0)

        spine_lum = [s["level"] for s in self.human.world["character_anthropometry"]["spine_17_lamellae"] if s["region"] == "lumbar"]
        max_lum_tw = max((abs(math.degrees(sum(fr["joints_rad"][f"sp_{l}_rz"] for l in spine_lum))) for fr in self.frames), default=99.0)

        tier = getattr(self, "_tier", _ACTIVE_CURRICULUM_TIER)
        ts = FAIRWAY_TIERS[tier]
        base_gates = {
            f"gate_no_fall_pelvis_above_{ts['pel_tag']}": min_pel_z >= ts["min_pelvis_z_m"],
            f"gate_zero_anschlag_lila_strain_lt_{ts['strain_tag']}": peak_strain < ts["max_strain_04"],
            f"gate_friction_cone_slip_{ts['slip_op_tag']}_{ts['slip_tag']}": (
                peak_slip < ts["max_slip_ratio"] if ts["slip_strict_lt"] else peak_slip <= ts["max_slip_ratio"]
            ),
            f"gate_lumbar_facet_twist_le_{ts['lum_tag']}": max_lum_tw <= ts["max_lumbar_twist_deg"],
            f"gate_visor_horizon_tilt_le_{ts['head_tag']}": max_head_deg <= ts["max_visor_tilt_deg"],
            f"gate_9_torso_plumb_le_{ts['plumb_tag']}": max_plumb <= ts["max_plumb_mm"],
            f"gate_nyquist_joint_le_{ts['nyq_tag']}": max_j_deg <= ts["max_nyquist_deg_per_f"],
        }
        base_gates.update(self._custom_gates)
        self._gates = base_gates
        self._verdict = "PASS" if (actual_frames > 0 and all(base_gates.values())) else "FAIL"
        wall_ms = (time.perf_counter() - self._t_wall0) * 1000.0

        traj_payload = {
            "episode_id": self.episode_id,
            "body_api_version": BODY_API_VERSION,
            "curriculum_tier": tier,
            "world_spec_filename": os.path.basename(self.world_path),
            "world_spec_sha256": self.world_sha256,
            "world_spec_sha8": self.world_sha8,
            "overall_verdict": self._verdict,
            "rem_seal_status": "LEARNED_CANDIDATE" if self._verdict == "PASS" else "FALSIFIED",
            "fps": self.fps,
            "total_frames": actual_frames,
            "frames": self.frames,
        }
        with open(self.traj_path, "w", encoding="utf-8") as f:
            json.dump(traj_payload, f, indent=2)
        traj_sha8 = hashlib.sha256(open(self.traj_path, "rb").read()).hexdigest()[:8]

        report = {
            "report_id": f"mujoco_report_{self.episode_id}",
            "body_api_version": BODY_API_VERSION,
            "world_spec_sha8": self.world_sha8,
            "trajectory_sha8": traj_sha8,
            "overall_verdict": self._verdict,
            "compute_wall_time_ms": round(wall_ms, 2),
            "total_frames": actual_frames,
            "duration_s": round(actual_frames / float(self.fps), 3),
            "hard_checklist_audit": self.checklist,
            "gates": base_gates,
            "summary_metrics": {
                "min_pelvis_z_m": round(min_pel_z, 4),
                "max_torso_plumb_span_mm": round(max_plumb, 3),
                "peak_strain_04": round(peak_strain, 4),
                "peak_slip_ratio": round(peak_slip, 4),
                "max_visor_head_tilt_deg": round(max_head_deg, 3),
                "max_lumbar_twist_deg": round(max_lum_tw, 3),
                "max_joint_delta_deg_per_f": round(max_j_deg, 3),
            },
        }
        with open(self.report_path, "w", encoding="utf-8") as f:
            f.write(hannah.dump_simple_yaml(report) + "\n")

        if not quiet:
            print("=" * 74)
            print(f"[SWM-7 BODY-API v{BODY_API_VERSION}] EPISODE '{self.episode_id}' -> {self._verdict} ({wall_ms:.1f} ms)")
            print(f"  Frames: {actual_frames} ({actual_frames/self.fps:.2f} s) | Plumb max: {max_plumb:.2f} mm | Strain max: {peak_strain:.3f}")
            print(f"  3-Track REM Log sealed -> {self.traj_path}")
            for gk, gv in base_gates.items():
                print(f"    {'[PASS]' if gv else '[FAIL]'} {gk}")
            print("=" * 74)

    def set_tier(self, tier: str):
        if tier not in FAIRWAY_TIERS:
            raise ValueError(f"Unsupported curriculum tier: {tier!r} (expected {tuple(FAIRWAY_TIERS)})")
        self._tier = tier

    def is_green(self) -> bool:
        return self._verdict == "PASS"

    def watch_in_blender(
        self,
        engine="WORKBENCH",
        cam_azim=-34.0,
        cam_elev=10.5,
        cam_dist=3.42,
        blender_exe="",
        views=("hull", "muscles", "sensors"),
        make_split3=True,
        allow_failed=False,
        cam_follow="auto",
    ):
        """Render Hannah in the Blender 5.1 3-View + Split-3 mirror (supports forensic FALSIFIED renders when allow_failed=True)."""
        env_allow = os.environ.get("SWM_ALLOW_FAILED_RENDER", "").strip().lower() in ("1", "true", "yes")
        eff_allow_failed = bool(allow_failed or env_allow)
        if not self.is_green() and not eff_allow_failed:
            raise RuntimeError(
                f"MuJoCo verdict is {self._verdict} — refusing Blender render (pass allow_failed=True or run `python hannah.py --episode {self.episode_id} --allow-failed`)."
            )
        abs_rem = os.path.abspath(self.rem_dir)
        abs_world = os.path.abspath(self.world_path)
        abs_traj = os.path.abspath(self.traj_path)
        abs_blender = os.path.abspath(blender_exe) if blender_exe and os.path.exists(blender_exe) else blender_exe
        os.makedirs(abs_rem, exist_ok=True)
        prev_cwd = os.getcwd()
        try:
            os.chdir(abs_rem)
            return hannah.render_trajectory_video(
                world_json_path=abs_world,
                traj_json_path=abs_traj,
                out_tag=f"render_{self.episode_id}",
                expected_sha8=self.world_sha8,
                engine=engine,
                cam_azim=cam_azim,
                cam_elev=cam_elev,
                cam_dist=cam_dist,
                blender_exe=abs_blender,
                views=views,
                make_split3=make_split3,
                allow_failed=eff_allow_failed,
                cam_follow=cam_follow,
            )
        finally:
            os.chdir(prev_cwd)
