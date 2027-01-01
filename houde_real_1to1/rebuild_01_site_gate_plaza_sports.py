"""
Step 1 of architect-grade rebuild for 赣州市厚德外国语学校（兴国路校区）:
- Clean Blender 5.2 scene with Nishita daylight, AgX contrast & 512MB shadow pool
- Exact OSM 13-vertex campus boundary, zoned ground planes & Xingguo Rd 6-lane SOUTH elevated viaduct
- Realistic southern-Chinese residential towers (warm cream/tan w/ roof crowns & balcony textures)
- Smooth 48-segment Ganzhou Sports Center west silhouette
- Exact photo-faithful South Main Gate (slanted top pylon, 3D crest, cream guardhouse, 兴国路8 on pier, 4 bollards)
- Compact stepped dark-granite Confucius pedestal on dark slate + pebble axis
- Weathered terracotta 400m track, worn natural-grass FIFA soccer pitch, tubular goals,
  3 west basketball courts + 2 satellite-verified SE-wing basketball courts + east tennis/sport courts
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import arch_common as ac

# Surrounding OSM residential/commercial towers (warm cream/tan/grey southern-Chinese style)
SURROUNDING_TOWERS = [
    (-19.0, 90.0, 192.0, 255.0, 16.0, "warm"),
    (-92.0, -48.0, 204.0, 232.0, 10.0, "grey"),
    (-157.0, -136.0, 178.0, 192.0, 32.0, "cream"),
    (-186.0, -157.0, 178.0, 192.0, 32.0, "cream"),
    (-150.0, -136.0, 198.0, 232.0, 56.0, "cream"),
    (-182.0, -143.0, 244.0, 272.0, 62.0, "cream"),
    # Modern diagonal high-rise compound directly east of East 2/3
    (112.0, 142.0, -8.0, 26.0, 76.0, "cream"),
    (150.0, 180.0, 16.0, 50.0, 74.0, "cream"),
    (118.0, 148.0, -86.0, -60.0, 72.0, "cream"),
    (158.0, 210.0, -108.0, -78.0, 78.0, "grey"),
    # Low-rise village houses NE/E of sports track (satellite verified!)
    (38.0, 74.0, 146.0, 164.0, 15.0, "warm"),
    (56.0, 92.0, 118.0, 136.0, 14.0, "warm"),
    (74.0, 112.0, 88.0, 106.0, 15.0, "grey"),
    (82.0, 120.0, 58.0, 76.0, 14.0, "warm"),
    # South of Xingguo Rd elevated viaduct
    (-148.0, -82.0, -230.0, -206.0, 34.0, "grey"),
    (-179.0, -141.0, -205.0, -182.0, 20.0, "warm"),
    (-22.0, 42.0, -246.0, -208.0, 42.0, "cream"),
    (72.0, 134.0, -244.0, -204.0, 52.0, "warm"),
]


def setup_scene_and_lighting():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    if hasattr(scene.eevee, "shadow_pool_size"):
        scene.eevee.shadow_pool_size = "1024"
    if hasattr(scene.eevee, "shadow_resolution_scale"):
        scene.eevee.shadow_resolution_scale = 0.85

    world = bpy.data.worlds.new("World_Ganzhou_Daylight")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(30.0)
    sky.sun_rotation = math.radians(140.0)
    sky.air_density = 1.25
    bg.inputs["Strength"].default_value = 0.12
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_cam = ac.get_or_reset_collection("07_Cameras_Sun")
    sun_d = bpy.data.lights.new("Sun_Ganzhou_Afternoon", type="SUN")
    sun_d.energy = 7.2
    sun_d.color = (1.0, 0.90, 0.74)
    sun_d.angle = math.radians(0.85)
    sun_o = bpy.data.objects.new("Sun_Ganzhou_Afternoon", sun_d)
    sun_o.rotation_euler = (math.radians(58.0), math.radians(15.0), math.radians(-38.0))
    col_cam.objects.link(sun_o)

    cam_d = bpy.data.cameras.new("Cam_Real_Main")
    cam_d.lens = 26.0
    cam_d.clip_start = 0.5
    cam_d.clip_end = 1800.0
    cam_o = bpy.data.objects.new("Cam_Real_Main", cam_d)
    col_cam.objects.link(cam_o)
    scene.camera = cam_o

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -0.25
    return scene


def add_tower(bm, uv, x0, x1, y0, y1, h, mi_side, mi_roof, mi_trim):
    sx, sy = x1 - x0, y1 - y0
    ux, uy, vh = max(1.0, sx / 20.0), max(1.0, sy / 20.0), max(1.0, h / 48.0)
    quads = [
        ((x0, y0, -0.14), (x1, y0, -0.14), (x1, y0, h), (x0, y0, h), ux),
        ((x1, y1, -0.14), (x0, y1, -0.14), (x0, y1, h), (x1, y1, h), ux),
        ((x0, y1, -0.14), (x0, y0, -0.14), (x0, y0, h), (x0, y1, h), uy),
        ((x1, y0, -0.14), (x1, y1, -0.14), (x1, y1, h), (x1, y0, h), uy),
    ]
    for p00, p10, p11, p01, uu in quads:
        ac.add_uv_quad(bm, uv, p00, p10, p11, p01, mi=mi_side, u_max=uu, v_max=vh)
    # Articulated roof crown & parapet frame (no plain flat box tops!)
    ac.add_box(bm, x0 - 0.35, x1 + 0.35, y0 - 0.35, y1 + 0.35, h - 0.1, h + 1.15, mi=mi_trim)
    ac.add_box(bm, x0 + 0.6, x1 - 0.6, y0 + 0.6, y1 - 0.6, h + 0.2, h + 0.9, mi=mi_roof)
    if h >= 30.0:
        cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        ac.add_box(bm, cx - 4.2, cx + 4.2, cy - 3.5, cy + 3.5, h + 0.9, h + 4.2, mi=mi_trim)


def build_site_and_context(bank):
    col = ac.get_or_reset_collection("01_Site_Terrain_Roads_Context")

    m_asphalt = bank["asphalt_pbr"]
    m_line_w = ac.pbr_mat("Arch_Paint_White", (0.92, 0.92, 0.90), None, rough=0.52)
    m_line_y = ac.pbr_mat("Arch_Paint_Yellow", (0.92, 0.68, 0.10), None, rough=0.48)
    m_viaduct = ac.pbr_mat("Arch_Viaduct_Concrete", (0.56, 0.57, 0.58), (0.64, 0.65, 0.66), rough=0.72, noise_scale=20.0)
    m_stadium_silver = ac.pbr_mat("Arch_Stadium_WavySilver", (0.74, 0.77, 0.80), (0.84, 0.86, 0.89), rough=0.32, metallic=0.58)
    m_stadium_blue = ac.pbr_mat("Arch_Stadium_BlueRim", (0.14, 0.34, 0.62), None, rough=0.40, metallic=0.30)
    m_tower_cream = ac.image_mat("Arch_Tower_CreamTex", "tex_tower_cream.png", fallback_col=(0.82, 0.78, 0.72), rough=0.66)
    m_tower_grey = ac.image_mat("Arch_Tower_GreyTex", "tex_tower_grey.png", fallback_col=(0.74, 0.75, 0.77), rough=0.64)
    m_tower_warm = ac.image_mat("Arch_Tower_WarmTex", "tex_tower_warm.png", fallback_col=(0.80, 0.72, 0.64), rough=0.66)
    m_park_green = ac.pbr_mat("Arch_Context_WoodedPark", (0.12, 0.28, 0.10), (0.19, 0.37, 0.14), rough=0.90, noise_scale=12.0)

    mats = [
        bank["concrete_plaza"],  # 0
        bank["granite_light"],   # 1
        bank["slate_paving"],    # 2
        m_asphalt,               # 3
        m_line_w,                # 4
        bank["lawn"],            # 5
        bank["trim_stone"],      # 6
        bank["alum_dark"],       # 7
        m_viaduct,               # 8
        bank["plinth_dark"],     # 9
        m_park_green,            # 10
        m_line_y,                # 11
    ]

    # 1. Vast horizon urban ground (visible_shadow=False saves shadow pool!)
    bm_hor = bmesh.new()
    ac.add_box(bm_hor, -950.0, 950.0, -950.0, 950.0, -1.8, ac.Z_WORLD_GROUND, mi=0)
    # Lush wooded park north of campus & center-south (satellite verified)
    ac.add_box(bm_hor, -125.0, 35.0, 192.0, 310.0, ac.Z_WORLD_GROUND, -0.08, mi=10)
    ac.add_box(bm_hor, -75.0, 48.0, -250.0, -172.0, ac.Z_WORLD_GROUND, -0.08, mi=10)
    ac.make_mesh_obj(bm_hor, "Site_Horizon_Ground", mats, col, cast_shadow=False)

    # 2. Exact OSM campus slab, non-overlapping zoned hardscape, COMPLETE campus road/footpath network & Xingguo Rd
    # Every horizontal layer is cleanly separated by >= 3-4cm and trimmed non-overlapping -> ZERO Z-fighting!
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    ac.add_poly_prism(bm, ac.CAMPUS_BOUNDARY, ac.Z_WORLD_GROUND, ac.Z_CAMPUS_BASE, mi_side=6, mi_top=0)

    z_pl = ac.Z_ROADS_PLAZAS       # 0.060m: granite plazas & courtyards
    z_rd = ac.Z_ROAD_SURFACE       # 0.095m: asphalt roads cleanly above plazas (+3.5cm)
    z_mk = z_rd + 0.018            # 0.113m: crisp white/yellow road lane markings (+1.8cm)
    z_walk = z_rd + 0.030          # 0.125m: raised granite sidewalks & OSM footpaths (+3.0cm)
    z_curb = z_walk + 0.020        # 0.145m: stone curbs

    # A) Non-overlapping zoned campus granite plazas (strictly inside campus — NO municipal asphalt inside school!)
    ac.add_box(bm, -99.4, -50.6, -129.0, -82.5, ac.Z_CAMPUS_BASE, z_pl, mi=0)       # SW bus parking / entrance plaza
    ac.add_box(bm, -32.8, 25.6, -129.0, -82.5, ac.Z_CAMPUS_BASE, z_pl, mi=1)        # SE basketball & entrance plaza
    ac.add_box(bm, -99.4, 24.4, -66.2, -57.5, ac.Z_CAMPUS_BASE, z_pl, mi=1)         # South-middle cross plaza
    ac.add_box(bm, -99.4, 24.4, -43.8, -18.4, ac.Z_CAMPUS_BASE, z_pl, mi=1)         # Qiusuo North courtyard
    ac.add_box(bm, -99.4, 24.4, -3.6, 4.3, ac.Z_CAMPUS_BASE, z_pl, mi=1)            # Cloister south promenade
    ac.add_box(bm, -99.4, 24.4, 18.9, 28.5, ac.Z_CAMPUS_BASE, z_pl, mi=1)           # Cloister-to-Track apron

    # B) Building-free INTERNAL campus pedestrian walkways (light granite paving + stone borders, ZERO asphalt/yellow lines!)
    # 1. South-central internal granite promenade between SE Wing (x1=17.53) and East Bldg 3 (x0=26.20)
    ac.add_box(bm, 18.5, 25.5, -129.0, -70.0, z_pl, z_walk, mi=1)
    ac.add_box(bm, 18.3, 18.5, -129.0, -70.0, z_pl, z_curb, mi=6)
    ac.add_box(bm, 25.5, 25.7, -129.0, -70.0, z_pl, z_curb, mi=6)
    # 2. Central N-S internal granite promenade between Badminton Hall (x1=24.38) and East Bldg 2 / Skybridge (x0=31.20),
    #    stopping cleanly at Y=26.0 (2.8m clear south of East Bldg 1 WEST y0=28.80 -> ZERO building overlap!)
    ac.add_box(bm, 24.8, 30.6, -70.0, 26.0, ac.Z_CAMPUS_BASE, z_walk, mi=1)
    ac.add_box(bm, 24.6, 24.8, -70.0, 26.0, ac.Z_CAMPUS_BASE, z_curb, mi=6)
    ac.add_box(bm, 30.6, 30.8, -70.0, 26.0, ac.Z_CAMPUS_BASE, z_curb, mi=6)
    # 3. East Gate internal granite courtyard walkway (strictly east of Skybridge E23 x1=36.55 -> East Gate X=83.8)
    ac.add_box(bm, 36.8, 83.8, -51.0, -45.0, ac.Z_CAMPUS_BASE, z_walk, mi=1)
    ac.add_box(bm, 36.8, 83.8, -51.2, -51.0, ac.Z_CAMPUS_BASE, z_curb, mi=6)
    ac.add_box(bm, 36.8, 83.8, -45.0, -44.8, ac.Z_CAMPUS_BASE, z_curb, mi=6)

    # C) OSM Campus Pedestrian Footpath Network (way 973975660) + Ceremonial Slate Avenue
    # Ceremonial slate-blue flagstone avenue (South Gate -> Confucius Plaza -> Qiusuo, trimmed south of Qiusuo y0=-57.43)
    ac.add_box(bm, -47.5, -35.9, -132.0, -57.45, ac.Z_CAMPUS_BASE, z_walk, mi=2)
    ac.add_uv_quad(
        bm, uv,
        (-47.5, -132.0, z_walk + 0.008),
        (-35.9, -132.0, z_walk + 0.008),
        (-35.9, -57.45, z_walk + 0.008),
        (-47.5, -57.45, z_walk + 0.008),
        mi=2, u_max=1.0, v_max=12.0,
    )
    # Semicircular dark-grey drop-off apron in front of Qiusuo Hall (cleanly seated below slate top -> zero overlap flicker!)
    ac.add_cyl(bm, -41.72, -57.5, ac.Z_CAMPUS_BASE, z_rd + 0.012, 12.2, 12.2, segs=36, mi=9, smooth=False)
    # Landscaped green border strips along south axial walkway
    ac.add_box(bm, -50.6, -47.6, -128.0, -82.5, ac.Z_CAMPUS_BASE, z_walk + 0.05, mi=5)
    ac.add_box(bm, -35.8, -32.8, -128.0, -82.5, ac.Z_CAMPUS_BASE, z_walk + 0.05, mi=5)
    # Courtyard axial granite footpaths (Qiusuo -> Twin Wings -> Cloister)
    ac.add_box(bm, -54.0, -29.0, -43.5, -39.5, z_pl, z_walk, mi=1)
    ac.add_box(bm, -44.2, -39.2, -39.5, -18.5, z_pl, z_walk, mi=1)
    ac.add_box(bm, -44.2, -39.2, -3.5, 4.2, z_pl, z_walk, mi=1)

    # D) External Municipal Urban Road Network (STRICTLY OUTSIDE CAMPUS_BOUNDARY & clear of ALL surrounding towers!)
    # 1. South: Xingguo Road (兴国路) 4-lane ground arterial + south sidewalk bordering campus wall
    ac.add_box(bm, -260.0, 260.0, -135.8, -132.25, ac.Z_WORLD_GROUND, z_rd, mi=1)
    ac.add_box(bm, -260.0, 260.0, -168.0, -135.8, ac.Z_WORLD_GROUND, -0.02, mi=3)
    # Double yellow centerline + dashed white lane dividers + crosswalk
    ac.add_box(bm, -255.0, 255.0, -144.35, -144.15, -0.02, 0.005, mi=11)
    ac.add_box(bm, -255.0, 255.0, -143.85, -143.65, -0.02, 0.005, mi=11)
    for wy_l in (-139.8, -148.2):
        for lx in range(-220, 225, 14):
            ac.add_box(bm, lx, lx + 5.5, wy_l - 0.12, wy_l + 0.12, -0.02, 0.005, mi=4)
    for cx_w in range(-72, -59, 1):
        ac.add_box(bm, cx_w, cx_w + 0.55, -142.8, -136.4, -0.02, 0.008, mi=4)
    # 2. West external city road (strictly outside west wall X=-105.01, >=10m clear of west towers X<=-136 & Sports Center X<=-143)
    ac.add_box(bm, -109.0, -105.2, -135.8, 186.0, ac.Z_WORLD_GROUND, z_rd, mi=1)
    ac.add_box(bm, -126.0, -109.0, -135.8, 195.0, ac.Z_WORLD_GROUND, -0.02, mi=3)
    for ly in range(-128, 190, 14):
        ac.add_box(bm, -117.6, -117.4, ly, ly + 6.0, -0.02, 0.005, mi=11)
    # 3. East external city road (strictly outside east wall max X=98.15, clear west of east towers X>=112,
    #    and stopping at Y=50.0 -> 8m clear south of NE village house Y=[58, 76]!)
    ac.add_box(bm, 100.0, 110.5, -135.8, 50.0, ac.Z_WORLD_GROUND, -0.02, mi=3)
    for ly in range(-128, 46, 14):
        ac.add_box(bm, 105.15, 105.35, ly, ly + 6.0, -0.02, 0.005, mi=11)
    # Short external East Gate approach driveway connecting 东门 (outside east wall X>=86.2) to east external road (X=100.0)
    ac.add_box(bm, 86.2, 100.0, -51.5, -44.5, ac.Z_WORLD_GROUND, -0.02, mi=3)

    # 6-lane divided ELEVATED VIADUCT running E-W along SOUTH edge (satellite + campus_202302.jpg verified!)
    ac.add_box(bm, -360.0, 360.0, -169.5, -146.5, 6.2, 7.6, mi=8)      # Concrete box-girder deck
    ac.add_box(bm, -360.0, 360.0, -168.8, -147.2, 7.6, 7.66, mi=3)     # Asphalt roadway top
    # Central median barrier & outer concrete parapets
    ac.add_box(bm, -360.0, 360.0, -158.35, -157.65, 7.66, 8.65, mi=8)
    ac.add_box(bm, -360.0, 360.0, -169.5, -168.9, 7.6, 8.85, mi=8)
    ac.add_box(bm, -360.0, 360.0, -147.1, -146.5, 7.6, 8.85, mi=8)
    # Dashed lane dividers on viaduct deck
    for vy in (-165.2, -161.8, -154.2, -150.8):
        for lx in range(-320, 325, 16):
            ac.add_box(bm, lx, lx + 6.0, vy - 0.1, vy + 0.1, 7.66, 7.69, mi=4)
    # Viaduct concrete piers every 28m
    for px in range(-280, 285, 28):
        ac.add_cyl(bm, px, -162.8, -0.14, 6.25, 1.05, 1.05, segs=12, mi=8)
        ac.add_cyl(bm, px, -153.2, -0.14, 6.25, 1.05, 1.05, segs=12, mi=8)
        ac.add_box(bm, px - 1.2, px + 1.2, -167.2, -148.8, 5.6, 6.25, mi=8)

    # Exact 13-vertex OSM perimeter wall & wrought-iron fence with 6 real gate openings matching user Amap labels!
    def _lerp_pt(pa, pb, t):
        return (pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t)

    def _split_edge_by_gaps(p0, p1, gaps_t):
        segs_out = []
        gate_pairs = []
        cur = 0.0
        for ta, tb in sorted(gaps_t):
            ta = max(0.0, min(1.0, ta))
            tb = max(0.0, min(1.0, tb))
            if ta > cur + 0.002:
                segs_out.append((_lerp_pt(p0, p1, cur), _lerp_pt(p0, p1, ta)))
            gate_pairs.append((_lerp_pt(p0, p1, ta), _lerp_pt(p0, p1, tb)))
            cur = max(cur, tb)
        if cur < 0.998:
            segs_out.append((_lerp_pt(p0, p1, cur), p1))
        return segs_out, gate_pairs

    cn_font = ac.find_cn_font()
    secondary_gates = []
    for i in range(len(ac.CAMPUS_BOUNDARY) - 1):
        p0, p1 = ac.CAMPUS_BOUNDARY[i], ac.CAMPUS_BOUNDARY[i + 1]
        gate_pairs = []
        if i == 8:
            # 南门 (East-to-West south edge: p0=(90.62,-129.8) -> (-31.2,-131.2) | GAP | (-58.2,-131.6) -> p1=(-95.59,-132.25))
            segs = [(p0, (-31.2, -131.2)), ((-58.2, -131.6), p1)]
        elif i == 11:
            # 西2门 [-28.5, -21.5], 西1门 [21.5, 28.5], 西门 [166.5, 173.5] along S->N west boundary
            dy_e = p1[1] - p0[1]
            specs = [((-28.5, -21.5), "西2门", "medium"), ((21.5, 28.5), "西1门", "medium"), ((166.5, 173.5), "西门", "standard")]
            gaps = [((ya - p0[1]) / dy_e, (yb - p0[1]) / dy_e) for (ya, yb), _, _ in specs]
            segs, gate_pairs = _split_edge_by_gaps(p0, p1, gaps)
            for gp, (_, lbl, sty) in zip(gate_pairs, specs):
                secondary_gates.append((gp[0], gp[1], lbl, sty, "W"))
        elif i == 2:
            # 东北门: 7.0m gap centered at t=0.42 along NW->SE diagonal
            ln_d = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            dt = 3.5 / ln_d
            segs, gate_pairs = _split_edge_by_gaps(p0, p1, [(0.42 - dt, 0.42 + dt)])
            for gp in gate_pairs:
                secondary_gates.append((gp[0], gp[1], "东北门", "standard", "NE"))
        elif i == 6:
            # 东门: Y in [-51.5, -44.5] along N->S east boundary (t(-44.5) < t(-51.5))
            dy_e = p1[1] - p0[1]
            segs, gate_pairs = _split_edge_by_gaps(p0, p1, [((-44.5 - p0[1]) / dy_e, (-51.5 - p0[1]) / dy_e)])
            for gp in gate_pairs:
                secondary_gates.append((gp[0], gp[1], "东门", "major", "E"))
        else:
            segs = [(p0, p1)]
        for a, b in segs:
            dx, dy = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(dx, dy)
            if ln < 1.0:
                continue
            ac.add_strip(bm, a, b, 0.42, 0.0, 0.85, mi=6)
            ac.add_strip(bm, a, b, 0.08, 2.38, 2.48, mi=7)
            ac.add_strip(bm, a, b, 0.08, 0.96, 1.04, mi=7)
            n_pick = max(2, int(ln / 0.95))
            for pk in range(n_pick + 1):
                tp = pk / n_pick
                ac.add_box(bm, a[0] + dx * tp - 0.02, a[0] + dx * tp + 0.02, a[1] + dy * tp - 0.02, a[1] + dy * tp + 0.02, 0.85, 2.46, mi=7)
            n_piers = max(1, int(ln / 10.0))
            for k in range(n_piers + 1):
                t = k / n_piers
                px, py = a[0] + dx * t, a[1] + dy * t
                ac.add_box(bm, px - 0.30, px + 0.30, py - 0.30, py + 0.30, 0.0, 2.70, mi=6)
                ac.add_box(bm, px - 0.36, px + 0.36, py - 0.36, py + 0.36, 2.70, 2.86, mi=9)

    ac.make_mesh_obj(bm, "Site_Campus_Ground_Viaduct_Fence", mats, col, cast_shadow=True)

    # Upgraded architectural secondary gates (东门 / 西1门 / 西2门 / 西门 / 东北门 — NO 金洲城侧门!)
    g_mats = [
        bank["east_white"],     # 0: guardhouse wall
        bank["alum_dark"],      # 1: canopy / frame / iron gate
        bank["glass_clear"],    # 2: kiosk glass
        bank["trim_stone"],     # 3: piers & bollards
        bank["plinth_dark"],    # 4: pier plinth & cap
        bank["steel_silver"],   # 5: retractable electric gate
        bank["sign_red"],       # 6: boom arm stripe
        bank["bench_blue"],     # 7: pedestrian turnstile body
        bank["concrete_plaza"], # 8: apron slab
    ]
    bm_g = bmesh.new()
    for ga, gb, lbl, sty, facing in secondary_gates:
        dx, dy = gb[0] - ga[0], gb[1] - ga[1]
        ln = max(1.0, math.hypot(dx, dy))
        ux, uy = dx / ln, dy / ln
        # Outward normal pointing outside campus
        if facing == "E":
            nx, ny = -uy, ux
            if nx < 0:
                nx, ny = -nx, -ny
        elif facing == "W":
            nx, ny = -uy, ux
            if nx > 0:
                nx, ny = -nx, -ny
        else:  # NE
            nx, ny = -uy, ux
            if nx + ny < 0:
                nx, ny = -nx, -ny
        rz = math.atan2(uy, ux)
        mx, my = 0.5 * (ga[0] + gb[0]), 0.5 * (ga[1] + gb[1])
        # Paved gate apron extending outside boundary
        ac.add_box_rot(bm_g, mx + nx * 1.6, my + ny * 1.6, 0.03, ln + 2.8, 5.2, 0.08, rot_z=rz, mi=8)
        # Tall stone gate piers
        ph_g = 3.55 if sty == "major" else 3.25
        for px, py in (ga, gb):
            ac.add_box_rot(bm_g, px, py, 0.35, 0.92, 0.92, 0.70, rot_z=rz, mi=4)
            ac.add_box_rot(bm_g, px, py, 0.70 + (ph_g - 0.70) * 0.5, 0.84, 0.84, ph_g - 0.70, rot_z=rz, mi=3)
            ac.add_box_rot(bm_g, px, py, ph_g + 0.10, 0.98, 0.98, 0.22, rot_z=rz, mi=4)
        # Security guardhouse positioned just inside next to pier A
        kh = 3.15 if sty == "major" else 2.80
        kw, kd = (3.8, 2.8) if sty == "major" else (2.5, 2.1)
        kx = ga[0] - ux * (kw * 0.5 + 0.55) - nx * (kd * 0.5 + 0.25)
        ky = ga[1] - uy * (kw * 0.5 + 0.55) - ny * (kd * 0.5 + 0.25)
        ac.add_box_rot(bm_g, kx, ky, kh * 0.5, kw, kd, kh, rot_z=rz, mi=0)
        ac.add_box_rot(bm_g, kx, ky, kh + 0.12, kw + 0.45, kd + 0.45, 0.26, rot_z=rz, mi=1)
        ac.add_box_rot(bm_g, kx + nx * (kd * 0.5 + 0.02), ky + ny * (kd * 0.5 + 0.02), 1.65, kw * 0.70, 0.08, 1.15, rot_z=rz, mi=2)
        # Overhead flat cantilevered gate canopy on major/medium gates + signage
        if sty in ("major", "medium"):
            cz_can = 4.25 if sty == "major" else 3.85
            ac.add_box_rot(bm_g, mx, my, cz_can, ln + 2.2, 3.0, 0.34, rot_z=rz, mi=1)
            ac.add_box_rot(bm_g, mx, my, cz_can + 0.22, ln + 2.4, 3.15, 0.16, rot_z=rz, mi=0)
            # Support steel columns seated on piers
            for px, py in (ga, gb):
                ac.add_box_rot(bm_g, px, py, ph_g + 0.42, 0.26, 0.26, max(0.3, cz_can - ph_g), rot_z=rz, mi=1)
        # Retractable stainless electric gate (major) or wrought-iron double gates + boom arm
        if sty == "major":
            for si in range(9):
                t_s = 0.08 + si * 0.045
                gx_s, gy_s = _lerp_pt(ga, gb, t_s)
                ac.add_cyl(bm_g, gx_s, gy_s, 0.08, 1.68, 0.03, 0.03, segs=6, mi=5)
            ac.add_box_rot(bm_g, _lerp_pt(ga, gb, 0.26)[0], _lerp_pt(ga, gb, 0.26)[1], 1.68, ln * 0.38, 0.08, 0.08, rot_z=rz, mi=5)
            # Dedicated red-white boom barrier pedestal + horizontal arm across vehicle lane (clear of turnstiles!)
            bp_x, bp_y = _lerp_pt(ga, gb, 0.62)
            ac.add_box_rot(bm_g, bp_x + nx * 0.45, bp_y + ny * 0.45, 0.54, 0.36, 0.36, 1.08, rot_z=rz, mi=6)
            ac.add_box_rot(bm_g, bp_x + nx * 0.45, bp_y + ny * 0.45, 1.10, 0.40, 0.40, 0.08, rot_z=rz, mi=0)
            ac.add_box_rot(bm_g, bp_x - ux * 1.55 + nx * 0.45, bp_y - uy * 1.55 + ny * 0.45, 1.02, 3.1, 0.08, 0.10, rot_z=rz, mi=6)
        else:
            for leaf_a, leaf_b in ((ga, _lerp_pt(ga, gb, 0.34)), (gb, _lerp_pt(gb, ga, 0.34))):
                ac.add_strip(bm_g, leaf_a, leaf_b, 0.09, 0.25, 0.35, mi=1)
                ac.add_strip(bm_g, leaf_a, leaf_b, 0.09, 2.28, 2.38, mi=1)
                for pk in range(6):
                    lp = _lerp_pt(leaf_a, leaf_b, pk / 5.0)
                    ac.add_box(bm_g, lp[0] - 0.025, lp[0] + 0.025, lp[1] - 0.025, lp[1] + 0.025, 0.25, 2.38, mi=1)
        # Blue pedestrian turnstiles on major/medium gates
        if sty in ("major", "medium"):
            for ti in (0.78, 0.86, 0.94):
                tx_t, ty_t = _lerp_pt(ga, gb, ti)
                ac.add_box_rot(bm_g, tx_t - nx * 0.3, ty_t - ny * 0.3, 0.52, 0.22, 0.95, 0.96, rot_z=rz, mi=7)
        # Protective granite bollards outside gate
        n_bol = 4 if sty == "major" else 3
        for bi in range(n_bol):
            bt = 0.20 + 0.60 * (bi / max(1, n_bol - 1))
            bx_b, by_b = _lerp_pt(ga, gb, bt)
            ac.add_cyl(bm_g, bx_b + nx * 1.9, by_b + ny * 1.9, 0.05, 0.68, 0.14, 0.12, segs=10, mi=3)
        # 3D Gate Sign Label facing outward
        title = "厚德外国语学校·东门" if sty == "major" else lbl
        cz_txt = (4.45 if sty == "major" else 4.02) if sty in ("major", "medium") else 3.55
        rot_txt = (math.pi * 0.5, 0.0, math.atan2(ny, nx) + math.pi * 0.5)
        ac.make_text_obj(
            f"Gate_Sign_{lbl}", title,
            (mx + nx * 1.62, my + ny * 1.62, cz_txt),
            0.52 if sty == "major" else 0.46, 0.04, bank["sign_gold"], col,
            rot=rot_txt, font=cn_font, space_char=1.18,
        )
    ac.make_mesh_obj(bm_g, "Site_Secondary_Gates", g_mats, col, cast_shadow=True)

    # 3. Surrounding southern-Chinese residential towers & Ganzhou Sports Center (west)
    ctx_mats = [m_tower_cream, m_tower_grey, m_tower_warm, bank["roof_beige"], bank["trim_stone"], m_stadium_silver, m_stadium_blue, bank["glass_dark"]]
    bm_ctx = bmesh.new()
    uv_ctx = bm_ctx.loops.layers.uv.new("UVMap")
    for x0, x1, y0, y1, h, style in SURROUNDING_TOWERS:
        mi_s = {"cream": 0, "grey": 1, "warm": 2}[style]
        add_tower(bm_ctx, uv_ctx, x0, x1, y0, y1, h, mi_s, 3, 4)

    # Ganzhou Sports Center (elliptical podium matched cleanly to wavy canopy — ZERO pier-bowl clipping!)
    scx, scy = -215.0, 42.0
    n_seg = 48
    rx_in, ry_in = 46.0, 62.0
    rx_out, ry_out = 72.0, 94.0
    bowl_pts = [(scx + rx_out * 0.94 * math.cos(2.0 * math.pi * i / n_seg), scy + ry_out * 0.94 * math.sin(2.0 * math.pi * i / n_seg)) for i in range(n_seg)]
    ac.add_poly_prism(bm_ctx, bowl_pts, -0.14, 10.8, mi_side=4, mi_top=4)
    prev = None
    for i in range(n_seg + 1):
        ang = 2.0 * math.pi * (i / n_seg)
        ca, sa = math.cos(ang), math.sin(ang)
        wave = 1.0 + 0.22 * math.cos(2.0 * ang)
        z_out = 19.5 * wave
        z_in = 24.5 * wave
        pi_b = bm_ctx.verts.new((scx + rx_in * ca, scy + ry_in * sa, z_in - 1.2))
        po_b = bm_ctx.verts.new((scx + rx_out * ca, scy + ry_out * sa, z_out - 1.2))
        pi_t = bm_ctx.verts.new((scx + rx_in * ca, scy + ry_in * sa, z_in))
        po_t = bm_ctx.verts.new((scx + rx_out * ca, scy + ry_out * sa, z_out))
        if prev is not None:
            for fv, mi in [
                ([prev[2], prev[3], po_t, pi_t], 5),
                ([prev[0], pi_b, po_b, prev[1]], 4),
                ([prev[1], po_b, po_t, prev[3]], 6),
                ([pi_b, prev[0], prev[2], pi_t], 7),
            ]:
                f = bm_ctx.faces.new(fv)
                f.material_index = mi
                f.smooth = (mi == 5)
            # Continuous elliptical glazed drum bridging bowl edge z=10.5 cleanly to canopy underside!
            ang_p = 2.0 * math.pi * ((i - 1) / n_seg)
            pd_prev = bm_ctx.verts.new((scx + rx_out * 0.94 * math.cos(ang_p), scy + ry_out * 0.94 * math.sin(ang_p), 10.5))
            pd0 = bm_ctx.verts.new((scx + rx_out * 0.94 * ca, scy + ry_out * 0.94 * sa, 10.5))
            f_drum = bm_ctx.faces.new([pd_prev, pd0, po_b, prev[1]])
            f_drum.material_index = 7
        # Structural steel pier columns seated cleanly OUTSIDE the elliptical bowl (flat-shaded — NO dark gradient!)
        if i < n_seg and i % 2 == 0:
            ac.add_cyl(bm_ctx, scx + rx_out * 0.99 * ca, scy + ry_out * 0.99 * sa, -0.14, z_out - 0.8, 0.85, 0.65, segs=10, mi=5, smooth=False)
        prev = (pi_b, po_b, pi_t, po_t)
    ac.make_mesh_obj(bm_ctx, "Site_Context_Towers_And_SportsCenter", ctx_mats, col, cast_shadow=False)


def build_sports_complex(bank):
    col = ac.get_or_reset_collection("02_Sports_Track_Soccer_Courts")

    m_track = bank["track_pbr"]
    m_turf = bank["lawn"]
    m_line = ac.pbr_mat("Arch_Sport_WhiteLine", (0.93, 0.93, 0.90), None, rough=0.52)
    m_teal = ac.pbr_mat("Arch_Court_TealGreen", (0.07, 0.38, 0.32), (0.10, 0.45, 0.38), rough=0.60, noise_scale=24.0)
    m_terra = ac.pbr_mat("Arch_Court_Terracotta", (0.56, 0.18, 0.12), (0.64, 0.23, 0.15), rough=0.64, noise_scale=24.0)
    m_sand = ac.pbr_mat("Arch_Sport_Sandpit", (0.72, 0.63, 0.46), (0.80, 0.72, 0.54), rough=0.92, noise_scale=42.0)
    m_blue_pole = ac.pbr_mat("Arch_Sport_BluePole", (0.08, 0.28, 0.64), None, rough=0.36, metallic=0.65)
    m_orange = ac.pbr_mat("Arch_Sport_OrangeRim", (0.88, 0.34, 0.08), None, rough=0.38)
    m_fence_post = ac.pbr_mat("Arch_Fence_DarkGreen", (0.07, 0.18, 0.11), None, rough=0.45, metallic=0.55)
    m_fence_mesh = ac.glass_mat("Arch_Fence_NetMesh", tint=(0.12, 0.28, 0.16), alpha=0.14, rough=0.65, coat=0.0)
    m_goal_net = ac.glass_mat("Arch_Goal_NetMesh", tint=(0.88, 0.90, 0.92), alpha=0.06, rough=0.70, coat=0.0)
    m_banner = ac.image_mat("Arch_Track_SportsBannerTex", "tex_track_fence_banner.png", fallback_col=(0.74, 0.10, 0.10), rough=0.46)
    m_rostrum_banner = ac.image_mat("Arch_Rostrum_BannerTex", "tex_rostrum_banner.png", fallback_col=(0.74, 0.10, 0.10), rough=0.46)

    mats = [
        m_track,        # 0
        m_turf,         # 1
        m_line,         # 2
        m_teal,         # 3
        m_terra,        # 4
        m_sand,         # 5
        m_blue_pole,    # 6
        m_orange,       # 7
        m_fence_post,   # 8
        m_banner,       # 9
        m_rostrum_banner, # 10
        bank["east_white"], # 11
        bank["steel_silver"], # 12
    ]

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # 1. Convex 400m oval track (X centered at -42.5, Y=[30..170])
    tcx, tcy, h_str, r_out, r_in = -42.5, 100.0, 36.5, 34.5, 25.2
    segs = 32
    def oval_pts(rad):
        pts = []
        for i in range(segs + 1):
            a = math.pi * (i / segs)
            pts.append((tcx + rad * math.cos(a), tcy + h_str + rad * math.sin(a)))
        for i in range(segs + 1):
            a = math.pi + math.pi * (i / segs)
            pts.append((tcx + rad * math.cos(a), tcy - h_str + rad * math.sin(a)))
        return pts

    ac.add_poly_prism(bm, oval_pts(r_out), ac.Z_CAMPUS_BASE, ac.Z_TRACK, mi_side=2, mi_top=0)
    # 8 white lane lines on oval
    for lane in range(9):
        rl = r_in + (r_out - r_in) * (lane / 8.0)
        pts = oval_pts(rl)
        for i in range(len(pts)):
            ac.add_strip(bm, pts[i], pts[(i + 1) % len(pts)], 0.08 if lane in (0, 8) else 0.055, ac.Z_TRACK, ac.Z_TRACK + 0.015, mi=2)

    # Inner worn-grass soccer field (clean Z above track -> zero Z-fighting!)
    ac.add_poly_prism(bm, oval_pts(r_in - 0.12), ac.Z_TRACK, ac.Z_TURF_COURTS, mi_side=2, mi_top=1)

    # FIFA soccer markings (penalty boxes pointing INWARD!)
    sx0, sx1, sy0, sy1 = tcx - 21.5, tcx + 21.5, tcy - 34.5, tcy + 34.5
    zl = ac.Z_COURT_LINES
    for p0, p1 in [((sx0, sy0), (sx1, sy0)), ((sx1, sy0), (sx1, sy1)), ((sx1, sy1), (sx0, sy1)), ((sx0, sy1), (sx0, sy0)), ((sx0, tcy), (sx1, tcy))]:
        ac.add_strip(bm, p0, p1, 0.14, ac.Z_TURF_COURTS, zl, mi=2)
    # Center circle
    for i in range(36):
        a0, a1 = 2 * math.pi * i / 36, 2 * math.pi * (i + 1) / 36
        ac.add_strip(bm, (tcx + 7.5 * math.cos(a0), tcy + 7.5 * math.sin(a0)), (tcx + 7.5 * math.cos(a1), tcy + 7.5 * math.sin(a1)), 0.12, ac.Z_TURF_COURTS, zl, mi=2)
    # Penalty & 6-yard boxes pointing INWARD + tubular white steel goals
    for gy, sgn in ((sy0, 1.0), (sy1, -1.0)):
        # 18-yard box
        by = gy + sgn * 12.0
        for p0, p1 in [((tcx - 14.5, gy), (tcx - 14.5, by)), ((tcx + 14.5, gy), (tcx + 14.5, by)), ((tcx - 14.5, by), (tcx + 14.5, by))]:
            ac.add_strip(bm, p0, p1, 0.12, ac.Z_TURF_COURTS, zl, mi=2)
        # 6-yard box
        by2 = gy + sgn * 4.5
        for p0, p1 in [((tcx - 6.8, gy), (tcx - 6.8, by2)), ((tcx + 6.8, gy), (tcx + 6.8, by2)), ((tcx - 6.8, by2), (tcx + 6.8, by2))]:
            ac.add_strip(bm, p0, p1, 0.12, ac.Z_TURF_COURTS, zl, mi=2)
        # Penalty spot
        ac.add_cyl(bm, tcx, gy + sgn * 8.6, ac.Z_TURF_COURTS, zl + 0.005, 0.22, 0.22, segs=12, mi=2)
        # Tubular steel goal frame
        ac.add_cyl(bm, tcx - 3.66, gy, ac.Z_TURF_COURTS, ac.Z_TURF_COURTS + 2.44, 0.06, 0.06, segs=10, mi=2)
        ac.add_cyl(bm, tcx + 3.66, gy, ac.Z_TURF_COURTS, ac.Z_TURF_COURTS + 2.44, 0.06, 0.06, segs=10, mi=2)
        ac.add_box(bm, tcx - 3.66, tcx + 3.66, gy - 0.06, gy + 0.06, ac.Z_TURF_COURTS + 2.38, ac.Z_TURF_COURTS + 2.50, mi=2)
        # Rear net stanchions
        gd = gy - sgn * 1.8
        ac.add_cyl(bm, tcx - 3.66, gd, ac.Z_TURF_COURTS, ac.Z_TURF_COURTS + 2.40, 0.04, 0.04, segs=8, mi=2)
        ac.add_cyl(bm, tcx + 3.66, gd, ac.Z_TURF_COURTS, ac.Z_TURF_COURTS + 2.40, 0.04, 0.04, segs=8, mi=2)
        ac.add_box(bm, tcx - 3.66, tcx + 3.66, gd - 0.04, gd + 0.04, ac.Z_TURF_COURTS + 2.36, ac.Z_TURF_COURTS + 2.44, mi=2)

    # Long-jump sandpit in north D-zone (satellite verified!)
    ac.add_box(bm, tcx - 5.2, tcx + 5.2, 141.0, 145.5, ac.Z_TURF_COURTS, ac.Z_TURF_COURTS + 0.06, mi=2)
    ac.add_box(bm, tcx - 4.9, tcx + 4.9, 141.3, 145.2, ac.Z_TURF_COURTS + 0.03, ac.Z_TURF_COURTS + 0.08, mi=5)

    # 2. Helper for Basketball Court (teal-green court + terracotta border + blue steel hoops + orange rim!)
    def add_bball_court(cx, cy, cw=15.0, cl=28.0):
        ac.add_box(bm, cx - cw * 0.5 - 1.2, cx + cw * 0.5 + 1.2, cy - cl * 0.5 - 1.2, cy + cl * 0.5 + 1.2, ac.Z_CAMPUS_BASE, ac.Z_TRACK, mi=4)
        ac.add_box(bm, cx - cw * 0.5, cx + cw * 0.5, cy - cl * 0.5, cy + cl * 0.5, ac.Z_TRACK, ac.Z_TURF_COURTS, mi=3)
        # Keys painted terracotta
        ac.add_box(bm, cx - 2.4, cx + 2.4, cy - cl * 0.5, cy - cl * 0.5 + 5.8, ac.Z_TURF_COURTS, ac.Z_TURF_COURTS + 0.014, mi=4)
        ac.add_box(bm, cx - 2.4, cx + 2.4, cy + cl * 0.5 - 5.8, cy + cl * 0.5, ac.Z_TURF_COURTS, ac.Z_TURF_COURTS + 0.014, mi=4)
        ac.add_cyl(bm, cx, cy, ac.Z_TURF_COURTS, ac.Z_TURF_COURTS + 0.014, 1.8, 1.8, segs=24, mi=4)
        # White lines
        for p0, p1 in [
            ((cx - cw * 0.5, cy - cl * 0.5), (cx + cw * 0.5, cy - cl * 0.5)),
            ((cx - cw * 0.5, cy + cl * 0.5), (cx + cw * 0.5, cy + cl * 0.5)),
            ((cx - cw * 0.5, cy - cl * 0.5), (cx - cw * 0.5, cy + cl * 0.5)),
            ((cx + cw * 0.5, cy - cl * 0.5), (cx + cw * 0.5, cy + cl * 0.5)),
            ((cx - cw * 0.5, cy), (cx + cw * 0.5, cy)),
        ]:
            ac.add_strip(bm, p0, p1, 0.10, ac.Z_TURF_COURTS, ac.Z_COURT_LINES, mi=2)
        # Blue steel hoop poles, white backboards & orange rims
        for sgn in (-1.0, 1.0):
            hy = cy + sgn * (cl * 0.5 + 0.55)
            ac.add_cyl(bm, cx, hy, ac.Z_TRACK, 3.30, 0.11, 0.09, segs=12, mi=6)
            ac.add_box(bm, cx - 0.10, cx + 0.10, min(hy, hy - sgn * 1.1), max(hy, hy - sgn * 1.1), 3.15, 3.32, mi=6)
            ac.add_box(bm, cx - 0.90, cx + 0.90, hy - sgn * 1.14, hy - sgn * 1.06, 2.88, 3.92, mi=2)
            ac.add_cyl(bm, cx, hy - sgn * 1.42, 3.02, 3.08, 0.23, 0.23, segs=16, mi=7)

    # 3 West Basketball Courts (OSM verified)
    for cx, cy in ((-92.7, 45.5), (-91.8, 78.4), (-90.1, 110.8)):
        add_bball_court(cx, cy)

    # 2 MISSING South-East Front Basketball Courts (south of SE_Wing — satellite verified!)
    for cx, cy in ((-14.0, -104.5), (4.5, -104.5)):
        add_bball_court(cx, cy, cw=14.4, cl=27.0)

    # East sports courts along east edge of track (full tennis lines, service boxes, nets & posts!)
    for (tx0, tx1, ty0, ty1, c_mi) in (
        (6.0, 23.0, 80.5, 96.0, 6),   # North faded blue/slate tennis court
        (6.0, 23.0, 62.0, 79.0, 4),   # Mid terracotta tennis court
        (6.0, 24.5, 48.0, 60.5, 3),   # South dark-green multi-sport court north of East1
    ):
        ac.add_box(bm, tx0, tx1, ty0, ty1, ac.Z_CAMPUS_BASE, ac.Z_TURF_COURTS, mi=c_mi)
        cx_t, cy_t = 0.5 * (tx0 + tx1), 0.5 * (ty0 + ty1)
        for p0, p1 in [
            ((tx0 + 1.0, ty0 + 1.0), (tx1 - 1.0, ty0 + 1.0)),
            ((tx0 + 1.0, ty1 - 1.0), (tx1 - 1.0, ty1 - 1.0)),
            ((tx0 + 1.0, ty0 + 1.0), (tx0 + 1.0, ty1 - 1.0)),
            ((tx1 - 1.0, ty0 + 1.0), (tx1 - 1.0, ty1 - 1.0)),
            ((tx0 + 1.0, ty0 + 2.4), (tx1 - 1.0, ty0 + 2.4)),
            ((tx0 + 1.0, ty1 - 2.4), (tx1 - 1.0, ty1 - 2.4)),
            ((cx_t - 4.2, ty0 + 2.4), (cx_t - 4.2, ty1 - 2.4)),
            ((cx_t + 4.2, ty0 + 2.4), (cx_t + 4.2, ty1 - 2.4)),
            ((cx_t - 4.2, cy_t), (cx_t + 4.2, cy_t)),
            ((cx_t, ty0 + 1.0), (cx_t, ty1 - 1.0)),
        ]:
            ac.add_strip(bm, p0, p1, 0.08, ac.Z_TURF_COURTS, ac.Z_COURT_LINES, mi=2)
        # Net posts & white top net tape
        ac.add_cyl(bm, cx_t, ty0 + 0.6, ac.Z_TURF_COURTS, ac.Z_TURF_COURTS + 1.08, 0.05, 0.05, segs=8, mi=8)
        ac.add_cyl(bm, cx_t, ty1 - 0.6, ac.Z_TURF_COURTS, ac.Z_TURF_COURTS + 1.08, 0.05, 0.05, segs=8, mi=8)
        ac.add_strip(bm, (cx_t, ty0 + 0.6), (cx_t, ty1 - 0.6), 0.05, ac.Z_TURF_COURTS + 0.94, ac.Z_TURF_COURTS + 1.02, mi=2)

    # Compact school-level rostrum (主席台) w/ stepped dais, columns, cantilevered canopy, back wall & flying flags!
    ac.add_box(bm, -6.5, -1.5, 92.0, 108.0, ac.Z_CAMPUS_BASE, 0.85, mi=11)
    ac.add_box(bm, -7.2, -6.5, 94.0, 106.0, ac.Z_CAMPUS_BASE, 0.42, mi=11)
    ac.add_box(bm, -2.2, -1.5, 92.0, 108.0, 0.85, 4.65, mi=11)
    ac.add_box(bm, -6.6, -1.4, 91.6, 108.4, 4.55, 4.95, mi=11)
    ac.add_box(bm, -6.7, -1.3, 91.5, 108.5, 4.95, 5.18, mi=4)
    for ry in (92.5, 97.5, 102.5, 107.5):
        ac.add_cyl(bm, -5.8, ry, 0.85, 4.55, 0.14, 0.14, segs=10, mi=12)
    ac.add_box(bm, -5.6, -4.8, 99.3, 100.7, 0.85, 1.95, mi=4)  # Lectern
    ac.add_uv_quad(bm, uv, (-6.72, 107.8, 4.58), (-6.72, 92.2, 4.58), (-6.72, 92.2, 5.14), (-6.72, 107.8, 5.14), mi=10)
    # 3 stainless steel flagpoles behind rostrum with flying red flags
    for fy, fh, fmi in ((96.5, 11.8, 6), (100.0, 13.6, 4), (103.5, 11.8, 6)):
        ac.add_cyl(bm, -0.4, fy, 0.0, fh, 0.10, 0.055, segs=10, mi=12, smooth=False)
        ac.add_box(bm, -0.35, 1.65, fy - 0.03, fy + 0.03, fh - 1.35, fh - 0.15, mi=fmi)

    # Perimeter fence posts + red sports-meet banners along west side (Douyin 7160608758366883085!)
    fence_loops = [
        ((-78.2, 31.0), (-78.2, 169.5)),
        ((-78.2, 169.5), (-7.8, 169.5)),
        ((-7.8, 169.5), (-7.8, 31.0)),
        ((-7.8, 31.0), (-78.2, 31.0)),
    ]
    for p0, p1 in fence_loops:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        ln = math.hypot(dx, dy)
        n = max(2, int(ln / 4.2))
        for i in range(n + 1):
            t = i / n
            ac.add_cyl(bm, p0[0] + dx * t, p0[1] + dy * t, 0.0, 3.8, 0.055, 0.055, segs=8, mi=8)
        ac.add_strip(bm, p0, p1, 0.08, 3.74, 3.82, mi=8)
    for by0 in (46.0, 74.0, 106.0, 136.0):
        ac.add_uv_quad(bm, uv, (-78.12, by0, 1.35), (-78.12, by0 + 14.0, 1.35), (-78.12, by0 + 14.0, 2.75), (-78.12, by0, 2.75), mi=9)

    # 6 Tall Sports Floodlights
    for fx, fy in ((-79.5, 42.0), (-79.5, 100.0), (-79.5, 158.0), (-6.5, 42.0), (-6.5, 100.0), (-6.5, 158.0)):
        ac.add_cyl(bm, fx, fy, 0.0, 16.5, 0.22, 0.12, segs=10, mi=12, smooth=False)
        ac.add_box(bm, fx - 0.9, fx + 0.9, fy - 0.35, fy + 0.35, 16.2, 16.9, mi=11)

    ac.make_mesh_obj(bm, "Sports_Track_Courts_Posts_Banners", mats, col, cast_shadow=True)

    # Transparent BLENDED wire-mesh fence sheets & goal nets (cast_shadow=False -> zero shadow overflow!)
    bm_net = bmesh.new()
    for p0, p1 in fence_loops:
        ac.add_strip(bm_net, p0, p1, 0.03, 0.08, 3.75, mi=0)
    for gy, sgn in ((sy0, 1.0), (sy1, -1.0)):
        gd = gy - sgn * 1.8
        ac.add_box(bm_net, tcx - 3.66, tcx + 3.66, min(gy, gd), max(gy, gd), ac.Z_TURF_COURTS + 2.38, ac.Z_TURF_COURTS + 2.42, mi=1)
        ac.add_box(bm_net, tcx - 3.66, tcx + 3.66, gd - 0.02, gd + 0.02, ac.Z_TURF_COURTS + 0.05, ac.Z_TURF_COURTS + 2.40, mi=1)
    ac.make_mesh_obj(bm_net, "Sports_Transparent_Nets_And_Mesh", [m_fence_mesh, m_goal_net], col, cast_shadow=False)


def build_south_gate_and_confucius(bank):
    """Photo-faithful South Main Gate (official_campus_2021_gate.jpg) & compact Confucius pedestal."""
    col = ac.get_or_reset_collection("03_SouthGate_And_ConfuciusPlaza")
    m_gate_sign = ac.image_mat("Arch_Gate_NameSignTex", "tex_south_gate_name_sign.png", fallback_col=(0.90, 0.88, 0.84), rough=0.45)
    m_couplet_l = ac.image_mat("Arch_Gate_CoupletLTex", "tex_gate_couplet_left.png", fallback_col=(0.64, 0.09, 0.09), rough=0.45)
    m_couplet_r = ac.image_mat("Arch_Gate_CoupletRTex", "tex_gate_couplet_right.png", fallback_col=(0.64, 0.09, 0.09), rough=0.45)
    m_num_8 = ac.image_mat("Arch_Gate_HouseNum8Tex", "tex_xingguo_8_plaque.png", fallback_col=(0.06, 0.28, 0.62), rough=0.35)
    m_bronze = ac.pbr_mat("Arch_Confucius_Bronze", (0.20, 0.14, 0.09), (0.32, 0.24, 0.15), rough=0.34, metallic=0.86)
    m_flower_r = ac.pbr_mat("Arch_Flower_Red", (0.80, 0.12, 0.12), None, rough=0.62)
    m_flower_y = ac.pbr_mat("Arch_Flower_Yellow", (0.90, 0.70, 0.12), None, rough=0.62)

    mats = [
        bank["cream_wall"],    # 0
        bank["plinth_dark"],   # 1
        bank["steel_silver"],  # 2
        bank["alum_dark"],     # 3
        bank["glass_clear"],   # 4
        m_gate_sign,           # 5
        m_couplet_l,           # 6
        m_couplet_r,           # 7
        m_num_8,               # 8
        bank["fin_lime"],      # 9
        bank["fin_cyan"],      # 10
        bank["fin_yellow"],    # 11
        bank["tan_masonry"],   # 12
        m_bronze,              # 13
        bank["sign_gold"],     # 14
        bank["leaf_dark"],     # 15
        m_flower_r,            # 16
        m_flower_y,            # 17
        bank["bench_wood"],    # 18
        bank["tex_board_green"], # 19
        bank["trim_stone"],    # 20
        bank["bench_blue"],    # 21: pedestrian turnstiles
        bank["barrier_yellow"],# 22: movable safety barriers
        bank["tex_motto_wall_main"],  # 23: P0 校训墙
        bank["tex_slogan_citizen"],   # 24: P0 入口标语1
        bank["tex_slogan_happiness"], # 25: P0 入口标语2
    ]

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    gy = -132.2

    # Helper for slanted-top stone pier
    def add_slanted_pier(x0, x1, y0, y1, z_left, z_right, mi_body=0, mi_plinth=1):
        ac.add_box(bm, x0 - 0.08, x1 + 0.08, y0 - 0.08, y1 + 0.08, 0.0, 1.35, mi=mi_plinth)
        vs = [
            bm.verts.new((x0, y0, 1.35)), bm.verts.new((x1, y0, 1.35)),
            bm.verts.new((x1, y1, 1.35)), bm.verts.new((x0, y1, 1.35)),
            bm.verts.new((x0, y0, z_left)), bm.verts.new((x1, y0, z_right)),
            bm.verts.new((x1, y1, z_right)), bm.verts.new((x0, y1, z_left)),
        ]
        for fv in [(vs[0], vs[1], vs[5], vs[4]), (vs[2], vs[3], vs[7], vs[6]), (vs[1], vs[2], vs[6], vs[5]), (vs[3], vs[0], vs[4], vs[7]), (vs[4], vs[5], vs[6], vs[7])]:
            f = bm.faces.new(fv)
            f.material_index = mi_body

    # 1. Warm-cream Guardhouse (far left) w/ crenellated roof parapet & blue "兴国路 8" on SOLID pier!
    ac.add_box(bm, -58.2, -52.2, gy - 0.4, gy + 3.8, 0.0, 0.65, mi=1)
    ac.add_box(bm, -58.2, -52.2, gy - 0.4, gy + 3.8, 0.65, 3.25, mi=0)
    # Crenellated/slotted parapet cap
    ac.add_box(bm, -58.4, -52.0, gy - 0.55, gy + 3.95, 3.25, 3.55, mi=0)
    for kx in range(-58, -52):
        ac.add_box(bm, kx + 0.1, kx + 0.72, gy - 0.55, gy - 0.35, 3.55, 3.88, mi=0)
    # Recessed window + security bars
    ac.add_box(bm, -56.6, -53.2, gy - 0.44, gy - 0.34, 1.25, 2.55, mi=4)
    for bx in (-56.6, -55.5, -54.4, -53.2):
        ac.add_box(bm, bx - 0.03, bx + 0.03, gy - 0.47, gy - 0.40, 1.25, 2.55, mi=3)
    # Blue "兴国路 8" plaque mounted cleanly on the SOLID LEFT MASONRY PIER (NOT glass!)
    ac.add_uv_quad(bm, uv, (-58.08, gy - 0.46, 1.75), (-56.82, gy - 0.46, 1.75), (-56.82, gy - 0.46, 2.40), (-58.08, gy - 0.46, 2.40), mi=8)

    # Wrought-iron pedestrian gate bridging guardhouse to left couplet pier + Douyin-verified 3-lane blue turnstiles!
    ac.add_strip(bm, (-52.2, gy - 0.1), (-50.5, gy - 0.1), 0.08, 0.15, 0.23, mi=3)
    ac.add_strip(bm, (-52.2, gy - 0.1), (-50.5, gy - 0.1), 0.08, 2.25, 2.33, mi=3)
    for i in range(9):
        px = -52.1 + i * 0.19
        ac.add_cyl(bm, px, gy - 0.1, 0.15, 2.33, 0.025, 0.025, segs=6, mi=3)
    for tx in (-52.0, -51.2, -50.4):
        ac.add_box(bm, tx - 0.10, tx + 0.10, gy + 0.45, gy + 1.55, 0.08, 1.02, mi=21)
        ac.add_box(bm, tx - 0.12, tx + 0.12, gy + 0.42, gy + 0.56, 1.02, 1.24, mi=4)
    # Yellow-black movable safety barriers flanking driveway entrance
    for bx in (-47.6, -37.2):
        ac.add_box(bm, bx - 0.95, bx + 0.95, gy - 1.35, gy - 1.21, 0.08, 0.92, mi=22)
        ac.add_box(bm, bx - 0.65, bx - 0.35, gy - 1.37, gy - 1.19, 0.08, 0.92, mi=3)
        ac.add_box(bm, bx + 0.35, bx + 0.65, gy - 1.37, gy - 1.19, 0.08, 0.92, mi=3)

    # 2. Left Couplet Pier (sloping down to the LEFT!)
    add_slanted_pier(-50.5, -48.1, gy - 0.85, gy + 0.85, 4.45, 5.25)
    ac.add_uv_quad(bm, uv, (-50.0, gy - 0.89, 1.55), (-48.6, gy - 0.89, 1.55), (-48.6, gy - 0.89, 4.42), (-50.0, gy - 0.89, 4.42), mi=6)

    # 3. Right Dual Stepped Piers: inner couplet pier + taller outer monument pylon (sloping down RIGHT!)
    add_slanted_pier(-35.9, -33.7, gy - 0.85, gy + 0.85, 5.25, 4.45)
    ac.add_uv_quad(bm, uv, (-35.5, gy - 0.89, 1.55), (-34.1, gy - 0.89, 1.55), (-34.1, gy - 0.89, 4.42), (-35.5, gy - 0.89, 4.42), mi=7)

    add_slanted_pier(-33.7, -30.1, gy - 1.15, gy + 1.15, 7.65, 6.75)
    ac.add_uv_quad(bm, uv, (-33.15, gy - 1.19, 1.80), (-30.65, gy - 1.19, 1.80), (-30.65, gy - 1.19, 6.60), (-33.15, gy - 1.19, 6.60), mi=5)

    # 3D multicolored sculpted HD crest atop the tall right pylon
    crest_x, crest_z = -31.9, 7.95
    ac.add_cyl(bm, crest_x, gy, crest_z - 0.6, crest_z + 0.15, 0.25, 0.35, segs=12, mi=2)
    ac.add_box_rot(bm, crest_x - 0.42, gy, crest_z + 0.45, 0.85, 0.22, 0.95, rot_z=0.18, mi=9)
    ac.add_box_rot(bm, crest_x + 0.35, gy, crest_z + 0.55, 0.72, 0.22, 0.82, rot_z=-0.22, mi=10)
    ac.add_cyl(bm, crest_x + 0.05, gy, crest_z + 0.85, crest_z + 1.25, 0.28, 0.28, segs=14, mi=11)

    # 4. Single silver stainless-steel retractable scissor gate (mostly open, parked neatly at right!) + 4 grey stone bollards
    for i in range(10):
        gx = -38.8 + i * 0.28
        ac.add_cyl(bm, gx, gy, 0.08, 1.72, 0.025, 0.025, segs=6, mi=2)
    ac.add_box(bm, -38.9, -36.1, gy - 0.04, gy + 0.04, 1.66, 1.74, mi=2)
    for bx in (-47.2, -43.8, -40.2, -36.8):
        ret = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=0.28)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((bx, gy - 2.3, 0.24)) @ Matrix.Diagonal((1.0, 1.0, 0.86, 1.0)), verts=ret["verts"])
        ac._set_faces_mat(bm, ret["verts"], 20, smooth=True)

    # Semicircular floral beds at base of gate piers
    for fx in (-49.3, -34.8):
        ac.add_cyl(bm, fx, gy - 1.15, 0.05, 0.28, 1.45, 1.45, segs=18, mi=15)
        for k in range(8):
            a = math.pi + math.pi * (k / 7.0)
            px, py = fx + 1.15 * math.cos(a), gy - 1.15 + 0.95 * math.sin(a)
            ac.add_cyl(bm, px, py, 0.24, 0.42, 0.20, 0.20, segs=8, mi=16 if k % 2 == 0 else 17)

    # 5. Compact Stepped Dark-Granite Confucius Pedestal & Bronze Statue (NO wedding-cake fountain!)
    cx_c, cy_c = -41.72, -73.8
    # Split-stone flanking axial planters along the avenue
    for side in (-1, 1):
        px0 = cx_c + side * 6.0 - 1.15
        px1 = cx_c + side * 6.0 + 1.15
        ac.add_box(bm, px0, px1, -124.0, -83.5, 0.05, 0.55, mi=12)
        ac.add_box(bm, px0 + 0.22, px1 - 0.22, -123.7, -83.8, 0.55, 1.05, mi=15)
    # Compact dark-granite pedestal
    ac.add_box(bm, cx_c - 2.35, cx_c + 2.35, cy_c - 2.35, cy_c + 2.35, 0.05, 0.30, mi=1)
    ac.add_box(bm, cx_c - 1.85, cx_c + 1.85, cy_c - 1.85, cy_c + 1.85, 0.30, 0.55, mi=1)
    ac.add_box(bm, cx_c - 1.30, cx_c + 1.30, cy_c - 1.15, cy_c + 1.15, 0.55, 2.75, mi=1)
    ac.add_box(bm, cx_c - 1.45, cx_c + 1.45, cy_c - 1.28, cy_c + 1.28, 2.75, 2.95, mi=1)
    # Sculptural bronze Confucius figure
    ac.add_cyl(bm, cx_c, cy_c, 2.95, 4.75, 0.62, 0.44, segs=18, mi=13)
    ac.add_cyl(bm, cx_c, cy_c, 4.75, 5.55, 0.42, 0.32, segs=16, mi=13)
    ac.add_cyl(bm, cx_c, cy_c, 5.55, 6.08, 0.22, 0.18, segs=14, mi=13)

    # Flanking wooden-roofed campus display boards
    for bx in (cx_c - 9.2, cx_c + 9.2):
        ac.add_box(bm, bx - 0.12, bx + 0.12, cy_c - 2.2, cy_c + 2.2, 0.05, 2.45, mi=18)
        ac.add_box(bm, bx - 0.38, bx + 0.38, cy_c - 2.4, cy_c + 2.4, 2.45, 2.62, mi=18)
        ac.add_uv_quad(bm, uv, (bx - 0.14, cy_c + 2.0, 0.85), (bx - 0.14, cy_c - 2.0, 0.85), (bx - 0.14, cy_c - 2.0, 2.28), (bx - 0.14, cy_c + 2.0, 2.28), mi=19)
        ac.add_uv_quad(bm, uv, (bx + 0.14, cy_c - 2.0, 0.85), (bx + 0.14, cy_c + 2.0, 0.85), (bx + 0.14, cy_c + 2.0, 2.28), (bx + 0.14, cy_c - 2.0, 2.28), mi=19)

    # P0 Campus Identity: Freestanding 校训墙 ("厚德 乐学 健康 阳光") & Entrance Slogan Walls
    # 1) 校训墙 flanking east side of ceremonial entry (clear of planters & buses, facing south toward entering visitors)
    mw_x0, mw_x1, mw_y = -29.8, -21.2, -125.6
    ac.add_box(bm, mw_x0 - 0.25, mw_x1 + 0.25, mw_y - 0.45, mw_y + 0.45, 0.05, 0.55, mi=1)
    ac.add_box(bm, mw_x0, mw_x1, mw_y - 0.28, mw_y + 0.28, 0.55, 3.35, mi=0)
    ac.add_box(bm, mw_x0 - 0.14, mw_x1 + 0.14, mw_y - 0.36, mw_y + 0.36, 3.35, 3.55, mi=20)
    ac.add_uv_quad(bm, uv, (mw_x0 + 0.25, mw_y - 0.30, 0.72), (mw_x1 - 0.25, mw_y - 0.30, 0.72), (mw_x1 - 0.25, mw_y - 0.30, 3.18), (mw_x0 + 0.25, mw_y - 0.30, 3.18), mi=23)
    ac.add_uv_quad(bm, uv, (mw_x1 - 0.25, mw_y + 0.30, 0.72), (mw_x0 + 0.25, mw_y + 0.30, 0.72), (mw_x0 + 0.25, mw_y + 0.30, 3.18), (mw_x1 - 0.25, mw_y + 0.30, 3.18), mi=23)
    # 2) Twin Entrance Slogan Boards flanking the axial ceremonial avenue entry (Y=-127.8)
    for sx0, sx1, s_mi in ((-58.4, -51.4, 24), (-32.4, -25.4, 25)):
        sy_s = -127.8
        ac.add_box(bm, sx0 - 0.12, sx1 + 0.12, sy_s - 0.22, sy_s + 0.22, 0.05, 0.45, mi=1)
        ac.add_box(bm, sx0, sx1, sy_s - 0.14, sy_s + 0.14, 0.45, 2.15, mi=0)
        ac.add_box(bm, sx0 - 0.08, sx1 + 0.08, sy_s - 0.18, sy_s + 0.18, 2.15, 2.28, mi=20)
        ac.add_uv_quad(bm, uv, (sx0 + 0.14, sy_s - 0.16, 0.58), (sx1 - 0.14, sy_s - 0.16, 0.58), (sx1 - 0.14, sy_s - 0.16, 2.02), (sx0 + 0.14, sy_s - 0.16, 2.02), mi=s_mi)

    ac.make_mesh_obj(bm, "SouthGate_And_ConfuciusPlaza", mats, col, cast_shadow=True)

    cn_font = ac.find_cn_font()
    ac.make_text_obj("Confucius_Pedestal_Text", "孔子", (cx_c, cy_c - 1.18, 1.75), 0.56, 0.03, bank["sign_gold"], col, font=cn_font, space_char=1.8)


def main():
    scene = setup_scene_and_lighting()
    bank = ac.get_material_bank()
    build_site_and_context(bank)
    build_sports_complex(bank)
    build_south_gate_and_confucius(bank)
    bpy.ops.wm.save_as_mainfile(filepath=ac.BLEND_PATH, compress=True)
    print(f"REBUILD_01_DONE -> {ac.BLEND_PATH}")


if __name__ == "__main__":
    main()
