# -*- coding: utf-8 -*-
"""
barefoot_rig.py — Anatomical EU 37/38 Barefoot Geometry, Tactile Tripod+Toes & Blender 5.1 Builder
Part of SWM-7 BabyMove Labor (Barefoot-First Wrapper Law, v1.2-compatible)

Coordinate convention (matches hannah.py / human.py):
  +Z = Up | -Y = Anterior (forward) | +Y = Posterior (heel) | +X = Left | -X = Right
  Medial direction (toward midline X=0): -X on Left foot ('L'), +X on Right foot ('R').
  Joint +rx around +X: positive = plantarflexion (toes press down), negative = dorsiflexion (toes lift up).
"""

BAREFOOT_RIG_VERSION = "1.1.0"
DEFAULT_FOOTWEAR_MODE = "barefoot"
SUPPORTED_FOOTWEAR_MODES = ("barefoot", "socks", "flat_shoe")

ANATOMICAL_PAD_TYPES = ("heel", "ball_medial", "ball_lateral", "hallux", "toes")

# Per-pad capacity ratio relative to legacy full-zone _col_t03 (~210 N reference)
PAD_COLOR_CAPACITY_SCALE = {
    "heel": 1.00,
    "ball": 1.00,
    "ball_medial": 0.52,
    "ball_lateral": 0.42,
    "hallux": 0.22,
    "toes": 0.18,
}


def get_footwear_wrapper_params(footwear_mode=DEFAULT_FOOTWEAR_MODE, base_mu=0.80):
    if footwear_mode not in SUPPORTED_FOOTWEAR_MODES:
        raise ValueError(
            f"Unsupported footwear_mode={footwear_mode!r}; expected {SUPPORTED_FOOTWEAR_MODES}"
        )
    if footwear_mode == "barefoot":
        return {
            "footwear_mode": "barefoot",
            "effective_mu": round(float(base_mu), 4),
            "pad_width_mult": 1.00,
            "mtp_stiffness_nm_rad": 42.0,
            "mtp_damping_nms_rad": 2.6,
            "hallux_stiffness_nm_rad": 8.5,
            "toes_stiffness_nm_rad": 6.5,
            "toe_damping_nms_rad": 0.55,
            "toe_armature": 0.004,
        }
    if footwear_mode == "socks":
        return {
            "footwear_mode": "socks",
            "effective_mu": round(min(float(base_mu), 0.52), 4),
            "pad_width_mult": 1.02,
            "mtp_stiffness_nm_rad": 43.0,
            "mtp_damping_nms_rad": 2.7,
            "hallux_stiffness_nm_rad": 9.5,
            "toes_stiffness_nm_rad": 7.5,
            "toe_damping_nms_rad": 0.60,
            "toe_armature": 0.004,
        }
    return {
        "footwear_mode": "flat_shoe",
        "effective_mu": round(float(base_mu), 4),
        "pad_width_mult": 1.12,
        "mtp_stiffness_nm_rad": 52.0,
        "mtp_damping_nms_rad": 3.0,
        "hallux_stiffness_nm_rad": 26.0,
        "toes_stiffness_nm_rad": 26.0,
        "toe_damping_nms_rad": 0.90,
        "toe_armature": 0.005,
    }


def build_barefoot_spec(h_scale=1.0, w_scale=1.0, m_scale=1.0, footwear_mode=DEFAULT_FOOTWEAR_MODE, base_mu=0.80):
    """
    Build EU 37/38 female barefoot spec (~0.238 m total length at stature 1.680 m).
    Preserves exact canonical per-foot total mass (0.56 + 0.22 = 0.78 kg at m_scale=1.0)
    and exact standing sole plane z = -0.072 * h_scale below ankle center.
    """
    wrap = get_footwear_wrapper_params(footwear_mode=footwear_mode, base_mu=base_mu)
    wm = wrap["pad_width_mult"]

    m_foot_total = round(round(0.56 * m_scale, 5) + round(0.22 * m_scale, 5), 5)
    m_hallux = round(0.030 * m_scale, 5)
    m_toes = round(0.040 * m_scale, 5)
    m_forefoot = round(0.190 * m_scale, 5)
    m_hindfoot = round(m_foot_total - m_forefoot - m_hallux - m_toes, 5)

    mtp_offset = [0.0, round(-0.095 * h_scale, 5), round(-0.050 * h_scale, 5)]
    sides = {}
    for side in ("L", "R"):
        med = -1.0 if side == "L" else 1.0
        lat = -med
        sides[side] = {
            "medial_sign_x": med,
            "lateral_sign_x": lat,
            "heel_pad": {
                "geom_name": f"Feel_Sole_Heel_Pad_{side}",
                "pos_local_m": [0.0, round(0.008 * h_scale, 5), round(-0.062 * h_scale, 5)],
                "half_size_m": [
                    round(0.031 * w_scale * wm, 5),
                    round(0.035 * h_scale, 5),
                    round(0.010 * h_scale, 5),
                ],
            },
            "ball_medial_pad": {
                "geom_name": f"Feel_Sole_BallMedial_Pad_{side}",
                "pos_local_m": [
                    round(med * 0.022 * w_scale, 5),
                    round(-0.034 * h_scale, 5),
                    round(-0.012 * h_scale, 5),
                ],
                "half_size_m": [
                    round(0.020 * w_scale * wm, 5),
                    round(0.024 * h_scale, 5),
                    round(0.010 * h_scale, 5),
                ],
            },
            "ball_lateral_pad": {
                "geom_name": f"Feel_Sole_BallLateral_Pad_{side}",
                "pos_local_m": [
                    round(lat * 0.023 * w_scale, 5),
                    round(-0.028 * h_scale, 5),
                    round(-0.012 * h_scale, 5),
                ],
                "half_size_m": [
                    round(0.020 * w_scale * wm, 5),
                    round(0.023 * h_scale, 5),
                    round(0.010 * h_scale, 5),
                ],
            },
            "hallux": {
                "body_name": f"Hallux_{side}",
                "joint_name": f"hallux_{side}_rx",
                "mount_from_mtp_m": [
                    round(med * 0.023 * w_scale, 5),
                    round(-0.050 * h_scale, 5),
                    round(-0.010 * h_scale, 5),
                ],
                "com_local_m": [0.0, round(-0.022 * h_scale, 5), round(-0.003 * h_scale, 5)],
                "length_m": round(0.047 * h_scale, 5),
                "rom_rx_rad": [-0.85, 0.40],
                "pad": {
                    "geom_name": f"Feel_Sole_Hallux_Pad_{side}",
                    "pos_local_m": [0.0, round(-0.024 * h_scale, 5), round(-0.005 * h_scale, 5)],
                    "half_size_m": [
                        round(0.013 * w_scale * wm, 5),
                        round(0.021 * h_scale, 5),
                        round(0.007 * h_scale, 5),
                    ],
                },
            },
            "toes": {
                "body_name": f"Toes_{side}",
                "joint_name": f"toes_{side}_rx",
                "mount_from_mtp_m": [
                    round(lat * 0.019 * w_scale, 5),
                    round(-0.047 * h_scale, 5),
                    round(-0.010 * h_scale, 5),
                ],
                "com_local_m": [0.0, round(-0.019 * h_scale, 5), round(-0.003 * h_scale, 5)],
                "length_m": round(0.041 * h_scale, 5),
                "rom_rx_rad": [-0.78, 0.45],
                "pad": {
                    "geom_name": f"Feel_Sole_Toes_Pad_{side}",
                    "pos_local_m": [0.0, round(-0.020 * h_scale, 5), round(-0.005 * h_scale, 5)],
                    "half_size_m": [
                        round(0.021 * w_scale * wm, 5),
                        round(0.018 * h_scale, 5),
                        round(0.007 * h_scale, 5),
                    ],
                },
            },
        }

    return {
        "schema": f"swm_barefoot_eu38_v{BAREFOOT_RIG_VERSION}",
        "footwear_mode": footwear_mode,
        "wrapper_params": wrap,
        "foot_length_m": round(0.238 * h_scale, 5),
        "heel_posterior_y_from_ankle_m": round(0.044 * h_scale, 5),
        "hallux_tip_y_from_ankle_m": round(-0.194 * h_scale, 5),
        "arch_vault_clearance_m": round(0.016 * h_scale, 5),
        "masses_kg": {
            "hindfoot_mass_kg": m_hindfoot,
            "forefoot_mtp_mass_kg": m_forefoot,
            "hallux_mass_kg": m_hallux,
            "toes_mass_kg": m_toes,
            "total_per_foot_kg": m_foot_total,
        },
        "mtp_joint_offset_from_ankle_m": mtp_offset,
        "sides": sides,
    }


def append_mjcf_foot_xml(lines, side, sh_L, ll, rom_ll, mu, fmt_vec_fn, box_iner_fn):
    """Emit Hindfoot -> Forefoot_MTP -> (Hallux + Toes) MJCF hierarchy for `side`."""
    bf = ll["barefoot_anatomy"]
    wrap = bf["wrapper_params"]
    ms = bf["masses_kg"]
    sdat = bf["sides"][side]
    eff_mu = float(wrap["effective_mu"])
    t_arm = float(wrap.get("toe_armature", 0.004))

    hf_m = float(ms["hindfoot_mass_kg"])
    ff_m = float(ms["forefoot_mtp_mass_kg"])
    hal_m = float(ms["hallux_mass_kg"])
    toe_m = float(ms["toes_mass_kg"])

    hp = sdat["heel_pad"]
    bmp = sdat["ball_medial_pad"]
    blp = sdat["ball_lateral_pad"]
    hal = sdat["hallux"]
    toes = sdat["toes"]

    lines.append(f'          <body name="Hindfoot_{side}" pos="0 0 {-sh_L:.6f}">')
    lines.append(f'            <joint name="ankle_{side}_rx" type="hinge" axis="1 0 0" range="{fmt_vec_fn(rom_ll["ankle_rx"])}" damping="4.0" armature="0.020"/>')
    lines.append(f'            <joint name="ankle_{side}_ry" type="hinge" axis="0 1 0" range="{fmt_vec_fn(rom_ll["ankle_ry"])}" damping="3.0" armature="0.015"/>')
    lines.append(f'            <joint name="ankle_{side}_rz" type="hinge" axis="0 0 1" range="{fmt_vec_fn(rom_ll["ankle_rz"])}" damping="2.2" armature="0.012"/>')
    lines.append(f'            <inertial pos="0 0.005 -0.035" mass="{hf_m:.6f}" diaginertia="{fmt_vec_fn(box_iner_fn(hf_m, [0.032, 0.055, 0.024]))}"/>')
    lines.append(f'            <geom name="{hp["geom_name"]}" type="box" pos="{fmt_vec_fn(hp["pos_local_m"])}" size="{fmt_vec_fn(hp["half_size_m"])}" contype="1" conaffinity="1" priority="1" friction="{eff_mu:.4f} 0.01 0.002"/>')

    lines.append(f'            <body name="Forefoot_MTP_{side}" pos="{fmt_vec_fn(ll["mtp_joint_offset_from_ankle_m"])}">')
    lines.append(
        f'              <joint name="mtp_{side}_rx" type="hinge" axis="1 0 0" range="{fmt_vec_fn(rom_ll["mtp_rx"])}" '
        f'stiffness="{wrap["mtp_stiffness_nm_rad"]:.1f}" springref="0.0" damping="{wrap["mtp_damping_nms_rad"]:.2f}" armature="0.008"/>'
    )
    lines.append(f'              <inertial pos="0 -0.032 -0.008" mass="{ff_m:.6f}" diaginertia="{fmt_vec_fn(box_iner_fn(ff_m, [0.040, 0.032, 0.012]))}"/>')
    lines.append(f'              <geom name="{bmp["geom_name"]}" type="box" pos="{fmt_vec_fn(bmp["pos_local_m"])}" size="{fmt_vec_fn(bmp["half_size_m"])}" contype="1" conaffinity="1" priority="1" friction="{eff_mu:.4f} 0.01 0.002"/>')
    lines.append(f'              <geom name="{blp["geom_name"]}" type="box" pos="{fmt_vec_fn(blp["pos_local_m"])}" size="{fmt_vec_fn(blp["half_size_m"])}" contype="1" conaffinity="1" priority="1" friction="{eff_mu:.4f} 0.01 0.002"/>')

    lines.append(f'              <body name="{hal["body_name"]}" pos="{fmt_vec_fn(hal["mount_from_mtp_m"])}">')
    lines.append(
        f'                <joint name="{hal["joint_name"]}" type="hinge" axis="1 0 0" range="{fmt_vec_fn(hal["rom_rx_rad"])}" '
        f'stiffness="{wrap["hallux_stiffness_nm_rad"]:.1f}" springref="0.0" damping="{wrap["toe_damping_nms_rad"]:.2f}" armature="{t_arm:.4f}"/>'
    )
    lines.append(f'                <inertial pos="{fmt_vec_fn(hal["com_local_m"])}" mass="{hal_m:.6f}" diaginertia="{fmt_vec_fn(box_iner_fn(hal_m, [0.013, 0.022, 0.008]))}"/>')
    lines.append(f'                <geom name="{hal["pad"]["geom_name"]}" type="box" pos="{fmt_vec_fn(hal["pad"]["pos_local_m"])}" size="{fmt_vec_fn(hal["pad"]["half_size_m"])}" contype="1" conaffinity="1" priority="1" friction="{eff_mu:.4f} 0.01 0.002"/>')
    lines.append("              </body>")

    lines.append(f'              <body name="{toes["body_name"]}" pos="{fmt_vec_fn(toes["mount_from_mtp_m"])}">')
    lines.append(
        f'                <joint name="{toes["joint_name"]}" type="hinge" axis="1 0 0" range="{fmt_vec_fn(toes["rom_rx_rad"])}" '
        f'stiffness="{wrap["toes_stiffness_nm_rad"]:.1f}" springref="0.0" damping="{wrap["toe_damping_nms_rad"]:.2f}" armature="{t_arm:.4f}"/>'
    )
    lines.append(f'                <inertial pos="{fmt_vec_fn(toes["com_local_m"])}" mass="{toe_m:.6f}" diaginertia="{fmt_vec_fn(box_iner_fn(toe_m, [0.021, 0.019, 0.008]))}"/>')
    lines.append(f'                <geom name="{toes["pad"]["geom_name"]}" type="box" pos="{fmt_vec_fn(toes["pad"]["pos_local_m"])}" size="{fmt_vec_fn(toes["pad"]["half_size_m"])}" contype="1" conaffinity="1" priority="1" friction="{eff_mu:.4f} 0.01 0.002"/>')
    lines.append("              </body>")

    lines.append("            </body>")
    lines.append("          </body>")


def col_t03_pad(pad_key: str, fn: float, base_col_t03_fn):
    """Normalized tactile color mapper so smaller ball/toe pads light up proportionally."""
    base_type = pad_key.rsplit("_", 1)[0]
    cap = PAD_COLOR_CAPACITY_SCALE.get(base_type, 1.0)
    return base_col_t03_fn(float(fn) / max(cap, 0.05))


def _make_lofted_mesh_obj(name, rings_xyz, parent, mat, col_obj):
    import bpy
    import bmesh

    bm = bmesh.new()
    v_rings = [[bm.verts.new(pt) for pt in ring] for ring in rings_xyz]
    n_seg = len(v_rings[0])
    # Cap start and end
    bm.faces.new(list(reversed(v_rings[0])))
    bm.faces.new(v_rings[-1])
    for r_i in range(len(v_rings) - 1):
        r0, r1 = v_rings[r_i], v_rings[r_i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new([r0[j], r0[jn], r1[jn], r1[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    if parent:
        ob.parent = parent
    ob.data.materials.append(mat)
    ob.color = mat.diffuse_color
    col_obj.objects.link(ob)
    return ob


def _thin_wafer_spec(pspec):
    """Convert thick MuJoCo collision box into a sleek 2.2 mm visual plantar sensor wafer at sole bottom."""
    hx, hy, hz = pspec["half_size_m"]
    px, py, pz = pspec["pos_local_m"]
    wafer_hz = 0.0022
    z_bottom = pz - hz
    return [hx * 0.94, hy * 0.94, wafer_hz], [px, py, z_bottom + wafer_hz]


def build_blender_foot_rig(side, ap, ll, pivots, t_objs, add_piv_fn, add_box_fn, add_limb_fn, mats, h_scale=1.0, w_scale=1.0, vol_col=None):
    """
    Construct cohesive anatomical EU 37/38 barefoot (or sock/flat_shoe wrapper) in 01_Space_Volume
    plus sleek plantar sensor wafers in 03_Space_Extero_Tactile.
    """
    bf = ll["barefoot_anatomy"]
    fmode = bf["footwear_mode"]
    sdat = bf["sides"][side]
    med = sdat["medial_sign_x"]
    lat = sdat["lateral_sign_x"]

    # Cohesive steel-blue mannequin aesthetic in barefoot mode (no uncanny severed-flesh contrast!)
    m_foot = mats["body"] if fmode == "barefoot" else (mats["socks"] if fmode == "socks" else mats["shoe"])
    m_dyn = mats["dyn"]

    if fmode == "flat_shoe":
        add_box_fn(
            f"Vol_Shoe_Hind_{side}",
            (0.039 * w_scale, 0.054 * h_scale, 0.024 * h_scale),
            (0, -0.018 * h_scale, -0.038 * h_scale),
            ap, m_foot, "01_Space_Volume",
        )
    else:
        # Smooth ankle-to-talus bridge + single closed 8-point lofted hindfoot & vaulted arch shell
        add_limb_fn(
            f"Vol_Foot_AnkleBridge_{side}",
            (0.0, 0.002 * h_scale, 0.004 * h_scale),
            (0.0, -0.012 * h_scale, -0.034 * h_scale),
            0.033 * w_scale, ap, m_foot, "01_Space_Volume", True,
        )
        if vol_col is not None:
            def _ring(xm, xl, y, z_bot_m, z_bot_l, z_top, z_crest):
                # 8-point cross-section ordered around Y-axis for clean smooth shading
                pts = [
                    (xm * w_scale, y * h_scale, z_bot_m * h_scale),
                    (0.0, y * h_scale, 0.5 * (z_bot_m + z_bot_l) * h_scale),
                    (xl * w_scale, y * h_scale, z_bot_l * h_scale),
                    (1.06 * xl * w_scale, y * h_scale, 0.5 * (z_bot_l + z_top) * h_scale),
                    (0.75 * xl * w_scale, y * h_scale, z_top * h_scale),
                    (0.0, y * h_scale, z_crest * h_scale),
                    (0.78 * xm * w_scale, y * h_scale, z_top * h_scale),
                    (1.05 * xm * w_scale, y * h_scale, 0.5 * (z_bot_m + z_top) * h_scale),
                ]
                return pts if side == "L" else list(reversed(pts))

            arch_rings = [
                _ring(med * 0.018, lat * 0.018, +0.038, -0.062, -0.062, -0.026, -0.022),  # Rounded posterior calcaneus
                _ring(med * 0.027, lat * 0.027, +0.012, -0.069, -0.069, -0.016, -0.010),  # Full heel pad + malleolus base
                _ring(med * 0.026, lat * 0.029, -0.025, -0.056, -0.066, -0.016, -0.010),  # Rising navicular arch
                _ring(med * 0.028, lat * 0.033, -0.062, -0.051, -0.066, -0.026, -0.021),  # High medial arch vault (21 mm clear!)
                _ring(med * 0.036, lat * 0.039, -0.095, -0.063, -0.065, -0.037, -0.033),  # Smooth handover into MTP ball
            ]
            _make_lofted_mesh_obj(f"Vol_Foot_ArchShell_{side}", arch_rings, ap, m_foot, vol_col)

    hp_sz, hp_pos = _thin_wafer_spec(sdat["heel_pad"])
    t_objs[f"heel_{side}"] = add_box_fn(
        sdat["heel_pad"]["geom_name"], hp_sz, hp_pos, ap, m_dyn, "03_Space_Extero_Tactile"
    )

    # Forefoot MTP segment (origin at [0, -0.095, -0.050] -> sole plane at local z = -0.022)
    mp = add_piv_fn(f"MTA_MTP_{side}", ap, ll["mtp_joint_offset_from_ankle_m"], "ZYX")
    pivots[f"mtp_{side}"] = mp

    if fmode == "flat_shoe":
        add_box_fn(
            f"Vol_Shoe_Fore_{side}",
            (0.042 * w_scale, 0.046 * h_scale, 0.014 * h_scale),
            (0, -0.040 * h_scale, -0.004 * h_scale),
            mp, m_foot, "01_Space_Volume",
        )
    elif vol_col is not None:
        def _ff_ring(xm, xl, y, zb, zt):
            pts = [
                (xm * w_scale, y * h_scale, zb * h_scale),
                (0.0, y * h_scale, zb * h_scale),
                (xl * w_scale, y * h_scale, zb * h_scale),
                (1.06 * xl * w_scale, y * h_scale, 0.5 * (zb + zt) * h_scale),
                (0.78 * xl * w_scale, y * h_scale, zt * h_scale),
                (0.0, y * h_scale, (zt + 0.004) * h_scale),
                (0.80 * xm * w_scale, y * h_scale, zt * h_scale),
                (1.06 * xm * w_scale, y * h_scale, 0.5 * (zb + zt) * h_scale),
            ]
            return pts if side == "L" else list(reversed(pts))

        ff_rings = [
            _ff_ring(med * 0.036, lat * 0.039, +0.004, -0.014, +0.013),
            _ff_ring(med * 0.039, lat * 0.042, -0.026, -0.019, +0.007),
            _ff_ring(med * 0.036, lat * 0.038, -0.048, -0.018, +0.002),
        ]
        _make_lofted_mesh_obj(f"Vol_Forefoot_Ball_{side}", ff_rings, mp, m_foot, vol_col)

    for pk, pspec in ((f"ball_medial_{side}", sdat["ball_medial_pad"]), (f"ball_lateral_{side}", sdat["ball_lateral_pad"])):
        wsz, wpos = _thin_wafer_spec(pspec)
        t_objs[pk] = add_box_fn(pspec["geom_name"], wsz, wpos, mp, m_dyn, "03_Space_Extero_Tactile")

    # Articulated Hallux (Big Toe)
    hal = sdat["hallux"]
    hal_piv = add_piv_fn(f"MTA_Hallux_{side}", mp, hal["mount_from_mtp_m"], "ZYX")
    pivots[f"hallux_{side}"] = hal_piv
    if fmode == "flat_shoe":
        add_box_fn(f"Vol_Shoe_TipMed_{side}", (0.016 * w_scale, 0.022 * h_scale, 0.010 * h_scale), (0, -0.022 * h_scale, 0.0), hal_piv, m_foot, "01_Space_Volume")
    else:
        add_limb_fn(
            f"Vol_Hallux_{side}",
            (0.0, 0.002 * h_scale, -0.001 * h_scale),
            (0.0, -0.042 * h_scale, -0.003 * h_scale),
            0.0118 * w_scale, hal_piv, m_foot, "01_Space_Volume", True,
        )
    h_wsz, h_wpos = _thin_wafer_spec(hal["pad"])
    t_objs[f"hallux_{side}"] = add_box_fn(hal["pad"]["geom_name"], h_wsz, h_wpos, hal_piv, m_dyn, "03_Space_Extero_Tactile")

    # Articulated Lesser Toes (Digits 2..5 smoothly tapered)
    toes = sdat["toes"]
    toes_piv = add_piv_fn(f"MTA_Toes_{side}", mp, toes["mount_from_mtp_m"], "ZYX")
    pivots[f"toes_{side}"] = toes_piv
    if fmode == "flat_shoe":
        add_box_fn(f"Vol_Shoe_TipLat_{side}", (0.023 * w_scale, 0.019 * h_scale, 0.009 * h_scale), (0, -0.019 * h_scale, 0.0), toes_piv, m_foot, "01_Space_Volume")
    else:
        toe_offsets_x = [-0.012, -0.0035, 0.005, 0.0135]
        toe_lengths_y = [0.038, 0.034, 0.029, 0.023]
        toe_radii = [0.0068, 0.0064, 0.0060, 0.0055]
        for idx_t in range(4):
            tx = lat * toe_offsets_x[idx_t] * w_scale
            ty = -toe_lengths_y[idx_t] * h_scale
            tr = toe_radii[idx_t] * w_scale
            add_limb_fn(
                f"Vol_Toe{idx_t + 2}_{side}",
                (tx, 0.002 * h_scale, -0.001 * h_scale),
                (tx, ty, -0.003 * h_scale),
                tr, toes_piv, m_foot, "01_Space_Volume", True,
            )
    t_wsz, t_wpos = _thin_wafer_spec(toes["pad"])
    t_objs[f"toes_{side}"] = add_box_fn(toes["pad"]["geom_name"], t_wsz, t_wpos, toes_piv, m_dyn, "03_Space_Extero_Tactile")
