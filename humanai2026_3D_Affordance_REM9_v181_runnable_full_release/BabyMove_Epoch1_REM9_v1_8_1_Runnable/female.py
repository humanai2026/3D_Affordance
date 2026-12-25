# -*- coding: utf-8 -*-
# female.py v1.8.1 (SWM-7a AI-Compact + Black-Box Lower/Upper-Limb Kinematic Schema)
import math
from human import Human

FEMALE_API_VERSION = "1.8.1"

class Female(Human):
    SUPPORTED_FOOTWEAR_MODES = ("barefoot", "socks", "flat_shoe")
    PASSIVE_HIP_RY_CAPSULE_KP_NM_PER_RAD = 15.1
    BAREFOOT_BALL_DROP_LEVER_M = 0.038

    def __init__(self, profile_name="Female_LabDummy", height_cm=168.0, weight_kg=60.0, anterior_chest_kg=1.20, bmi_width_scale=1.0, footwear_mode="flat_shoe"):
        fmode = footwear_mode if footwear_mode in self.SUPPORTED_FOOTWEAR_MODES else "flat_shoe"
        super().__init__(profile_name=profile_name, height_cm=height_cm, weight_kg=weight_kg, anterior_chest_kg=anterior_chest_kg, bmi_width_scale=bmi_width_scale, footwear_mode=fmode)

    @classmethod
    def hannah_default(cls, footwear_mode: str = "flat_shoe"):
        return cls("Hannah_Canonical_LabDummy", 168.0, 60.0, 1.20, 1.0, footwear_mode)

    def get_anterior_bowstring_nm(self) -> float:
        return 0.0 if self.anterior_chest_kg <= 0.0 else -5.50 * (self.anterior_chest_kg / 1.20)

    def get_overhang_abduction_coeff(self) -> float:
        return 0.35

    def get_hip_ry_capsule_ff_nm(self, hip_ry_ref_rad: float) -> float:
        return self.PASSIVE_HIP_RY_CAPSULE_KP_NM_PER_RAD * max(0.5, float(self.weight_kg) / 60.0) * max(-0.32, min(0.32, float(hip_ry_ref_rad)))

    def get_body_kinematic_schema(self) -> dict:
        sm, sh = float(self.weight_kg) / 60.0, float(self.height_cm) / 168.0
        anthro = getattr(self, "world", {}).get("character_anthropometry") if isinstance(getattr(self, "world", None), dict) else None
        if anthro:
            pel, ll, sa = anthro["pelvis"], anthro["lower_limb"], anthro.get("shoulder_and_arms", {})
            ms = ll.get("barefoot_anatomy", {}).get("masses_kg")
            m_foot = (sum(float(ms[k]) for k in ("hindfoot_mass_kg", "forefoot_mtp_mass_kg", "hallux_mass_kg", "toes_mass_kg")) if ms else float(ll["hindfoot_mass_kg"]) + float(ll["forefoot_mtp_mass_kg"]))
            m_th, m_sh = float(ll["thigh_mass_kg"]), float(ll["shank_mass_kg"])
            m_leg, m_tot = m_th + m_sh + m_foot, float(anthro["total_mass_kg"])
            hip_x = abs(float(pel["hip_mount_L_local_m"][0]))
            l1, l2 = float(ll.get("thigh_length_m", ll.get("thigh_len_m", 0.410 * sh))), float(ll.get("shank_length_m", ll.get("shank_len_m", 0.398 * sh)))
            uL, fL = float(sa.get("upper_arm_length_m", 0.278 * sh)), float(sa.get("forearm_length_m", 0.242 * sh))
            um, fm, hm = float(sa.get("upper_arm_mass_kg", 1.53 * sm)), float(sa.get("forearm_mass_kg", 0.83 * sm)), float(sa.get("hand_mass_kg", 0.34 * sm))
            m_arm = um + fm + hm
            l_arm = uL + fL + 0.172 * sh
            r_arm = (um * 0.48 * uL + fm * (uL + 0.47 * fL) + hm * (uL + fL + 0.075 * sh)) / max(1e-6, m_arm)
        else:
            m_tot, m_leg, m_th, m_sh, hip_x, l1, l2 = float(self.weight_kg), 12.51 * sm, 8.85 * sm, 2.88 * sm, 0.095 * sh, 0.410 * sh, 0.398 * sh
            m_arm, l_arm, r_arm = 2.70 * sm, 0.692 * sh, 0.271 * sh
        w_tot = m_tot * 9.81
        return {
            "total_mass_kg": m_tot, "hat_mass_kg": m_tot - 2.0 * m_leg, "leg_mass_kg": m_leg,
            "thigh_mass_kg": m_th, "shank_mass_kg": m_sh, "arm_mass_kg": m_arm,
            "arm_length_m": l_arm, "arm_com_lever_m": r_arm,
            "leg_weight_n": m_leg * 9.81, "w_tot": w_tot, "scale_w": w_tot / 588.6,
            "com_height_m": 0.88 * sh, "hip_half_span_m": hip_x, "thigh_length_m": l1, "shank_length_m": l2,
            "passive_hip_ry_capsule_kp": self.PASSIVE_HIP_RY_CAPSULE_KP_NM_PER_RAD * max(0.5, sm),
            "barefoot_ball_drop_lever_m": self.BAREFOOT_BALL_DROP_LEVER_M * sh,
        }

    def compute_upper_limb_sagittal_preload_ff_nm(self, q_s: dict) -> float:
        abduct = abs(float(q_s.get("sh_L_ry", 0.0))) + abs(float(q_s.get("sh_R_ry", 0.0)))
        ant_rx = max(0.0, -float(q_s.get("sh_L_rx", 0.0)) - 0.025) + max(0.0, -float(q_s.get("sh_R_rx", 0.0)) - 0.025)
        if abduct <= 0.55 and ant_rx <= 0.02:
            return 0.0
        sm = max(0.5, float(self.weight_kg) / 60.0)
        ug = 1.0
        if hasattr(self, "get_sole_sense"):
            sn = self.get_sole_sense()
            mn = min(float(sn.left_n), float(sn.right_n))
            if mn >= 12.0 * sm:
                return 0.0
            ug = 0.5 * (1.0 - math.cos(math.pi * max(0.0, min(1.0, 1.0 - mn / (12.0 * sm)))))
        s_abd = 0.5 * (1.0 - math.cos(math.pi * max(0.0, min(1.0, (abduct - 0.55) / 1.15))))
        elb = max(0.0, float(q_s.get("elbow_L_flex", 0.0)) - 0.12) + max(0.0, float(q_s.get("elbow_R_flex", 0.0)) - 0.12)
        return max(0.0, min(2.45 * sm, sm * ug * (6.20 * ant_rx + 1.90 * s_abd * elb + 0.85 * s_abd)))

    def get_verbal_ego_tags(self, applied_torques: dict = None) -> list:
        soles, bal, prop = self.get_sole_sense(), self.get_balance_loss(), self.get_proprioception()
        w_ref = max(soles.total_n, self.weight_kg * 9.81, 200.0)
        ln, rn = float(soles.left_n), float(soles.right_n)
        max_s, min_s = max(ln, rn), min(ln, rn)
        tags = ["barfuss_oder_flacher_schuh", "haende_frei_0N", "seitlicher_freiraum_frei", "freier_luftraum_vorn"]
        if self.footwear_mode == "barefoot":
            tags.append("barfuss_aktiv")
        if all(v > 0.055 * w_ref for v in soles.pads_n.values()):
            tags.append("beidbeinig_geerdet")
            if abs(ln - rn) <= 0.045 * w_ref:
                tags.extend(("symmetrischer_4pad_druck", "symmetrischer_sohlendruck"))
        hl_l, hl_r = float(soles.pads_n.get("heel_L", 0.0)), float(soles.pads_n.get("heel_R", 0.0))
        br_m = 0.5 * (float(soles.ball_ratio_left) + float(soles.ball_ratio_right))
        if min_s >= 0.42 * w_ref and 2.0 <= 0.5 * (hl_l + hl_r) <= 38.0 and min(hl_l, hl_r) >= 1.5 and br_m >= 0.80:
            tags.append("barfuss_fussballen_kupplung_schleifpunkt")
        if abs(prop.left_rel_right_xy_m[1]) > 0.06:
            tags.append("diagonal_oder_schritt_stand")
        if max_s >= 0.68 * w_ref:
            tags.append("einbein_entlastung_ab_68pct")
        if max_s >= 0.92 * w_ref:
            tags.extend(("einbein_vollbelastung", "einbein_saeule_verankert"))
        if min_s == 0.0:
            tags.append("spielbein_druckfrei_0N")
        elif max_s >= 0.85 * w_ref and 0.3 <= min_s < 22.0:
            tags.append("spielbein_federkontakt_taster")
            if float(getattr(soles, "feeler_glide_ratio", 0.0)) > 0.15:
                tags.append("barfuss_tast_gleiten_aktiv")
            sw_s = "L" if ln <= rn else "R"
            sw_hl = float(soles.pads_n.get(f"heel_{sw_s}", 99.0))
            sw_br = float(soles.ball_ratio_left if sw_s == "L" else soles.ball_ratio_right)
            if sw_hl < 1.0 and min_s >= 2.5 and sw_br >= 0.90:
                tags.append("barfuss_hinterer_mtp_heel_off_prop")
        if prop.ego_clearance_left_m >= 0.025 or prop.ego_clearance_right_m >= 0.025:
            tags.append("spielbein_in_freier_luft")
        tags.append("fester_stand" if soles.peak_slip_ratio <= 0.65 else "rutsch_warnung")
        if abs(bal.pelvis_roll_rad) < 0.08 and abs(bal.pelvis_pitch_rad) < 0.08:
            tags.extend(("ebener_untergrund", "ebener_zielboden"))
        max_arm = max((abs(v) for k, v in (applied_torques or {}).items() if k.startswith(("clav_", "sh_", "elbow_", "forearm_", "wrist_"))), default=0.0)
        if max_arm <= 1e-4:
            tags.extend(("arme_stromlos_frei", "arme_stromlos_frei_oder_skapular_ausleger", "freistehend"))
        elif max_arm <= 25.0:
            tags.extend(("arme_stromlos_frei_oder_skapular_ausleger", "freistehend"))
        return sorted(set(tags))
