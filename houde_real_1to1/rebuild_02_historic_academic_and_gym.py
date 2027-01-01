"""
Step 2 of architect-grade rebuild for 赣州市厚德外国语学校（兴国路校区）:
Historic & Central Academic Wings + Clear-Span West Gymnasium — ALL true hollow shells
with real floor slabs, punched transparent windows, walkable corridors, stairwells,
and instanced classroom interiors (off-white sliding whiteboards, 86" LCD smartboard,
sky-blue paired desks, linear LED lights, taupe curtains).

Satellite & Photo Ground-Truth Anchors:
- Qiusuo Hall (求索楼): 4F (satellite + classroom_xx_b.png!), 5-bay deep recessed semicircular arched
  open loggias, flush cylindrical corner stairwell turrets, flat 1F portico + LED screen,
  clean clear-sky flat roofline carrying freestanding 3D red "厚德博学" / "文化天下" + hollow gable!
- SW ("行知") & SE ("至善") Wings: strictly symmetrical 4F open-corridor (外廊式) wings with
  rounded cantilevered INNER balcony heads & direct cream-parapet calligraphy (NO red billboards!)
- Twin 4F Wings + 110m 3F bright-cream-roof Cloister + cerulean-blue corrugated-roof CE Connector + Shangde
- West Gymnasium: authentic clear-span sports hall w/ solid lower walls, high clerestory windows,
  smooth 32-seg silver-white standing-seam arched roof, full indoor maple court & exposed steel trusses!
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


def build_qiusuo_hall(bank):
    """4F Hero Qiusuo Hall (求索楼) strictly aligned to OSM Way 973975666."""
    col = ac.get_or_reset_collection("04A_Qiusuo_Hall")
    x0, x1, y0, y1 = ac.OSM_QIUSUO
    cx = 0.5 * (x0 + x1)

    # Core 5F hollow academic wing with instanced classrooms & north open corridor (real-world 5F towers 1 floor above 4F SW/SE wings!)
    def _qiusuo_room_plan(fi, ri, n_rooms):
        if ri == 0:
            return "restroom"
        if ri == n_rooms - 1:
            return "office"
        return "classroom"

    _, n_cls = ac.build_academic_wing(
        "Qiusuo_Main_Shell", x0 + 2.8, x1 - 2.8, y0, y1, floors=5, col=col, bank=bank,
        orientation="EW", corridor_side="N", wall_mat_key="cream_wall", roof_mat_key="roof_dark",
        rail_style="concrete", window_frame_key="alum_bronze", classroom_bay=8.6,
        populate_classrooms=True, add_ac=True, gable_windows=False, open_west_corridor_end=True,
        skip_west_first_door=True, room_plan=_qiusuo_room_plan,
    )

    # South ceremonial 5-bay deep recessed semicircular-arched open loggia + flush rounded turrets + 1F portico!
    mats = [
        bank["cream_wall"],    # 0
        bank["trim_stone"],    # 1
        bank["charcoal"],      # 2
        bank["glass_clear"],   # 3
        bank["alum_dark"],     # 4
        bank["roof_dark"],     # 5
        bank["tex_qiusuo_qiu"],# 6
        bank["tex_qiusuo_suo"],# 7
        bank["tex_qiusuo_lou"],# 8
        bank["tex_qiusuo_led"],# 9
        bank["int_tile"],      # 10
        bank["plinth_dark"],   # 11
    ]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    z_top = ac.FLOOR_Z[5]  # 19.2m (5F true height!)

    # Photo-verified crisp RECTANGULAR end stairwell bays flanking both ends (ZERO fake cylinders!)
    for bx0, bx1, tx in ((x0 - 0.12, x0 + 3.60, x0 + 1.80), (x1 - 3.60, x1 + 0.12, x1 - 1.80)):
        # Subtle flush rectangular corner pilaster frame + cornice coping
        ac.add_box(bm, bx0, bx1, y0 - 0.18, y0 + 0.12, 0.0, z_top + 0.48, mi=0)
        ac.add_box(bm, bx0 - 0.08, bx1 + 0.08, y0 - 0.26, y1 + 0.08, z_top + 0.48, z_top + 0.64, mi=1)
        for fi in range(1, 5):
            fz = ac.FLOOR_Z[fi]
            ac.add_box(bm, bx0 - 0.06, bx1 + 0.06, y0 - 0.24, y0 + 0.12, fz - 0.12, fz + 0.06, mi=1)
            # Framed stairwell window on south face
            wx0, wx1 = tx - 0.95, tx + 0.95
            wz0, wz1 = fz + 0.85, fz + 2.85
            ac.add_box(bm, wx0 - 0.08, wx1 + 0.08, y0 - 0.24, y0 - 0.16, wz0 - 0.08, wz0, mi=1)
            ac.add_box(bm, wx0, wx1, y0 - 0.21, y0 - 0.17, wz0, wz1, mi=4)
            ac.add_box(bm, wx0 + 0.08, wx1 - 0.08, y0 - 0.22, y0 - 0.18, wz0 + 0.08, wz1 - 0.08, mi=3)
            ac.add_box(bm, tx - 0.03, tx + 0.03, y0 - 0.23, y0 - 0.17, wz0, wz1, mi=4)
        # Internal dog-leg stairs cleanly enclosed inside rectangular end bay
        ac.build_stairwell_core(bm, tx, 0.5 * (y0 + y1), 0.0, 5, 0, 10, 4, 3, w=3.2, d=5.2)

    # South deep arched arcade loggia framing (depth 1.35m proud of main room wall!)
    ya, yb = y0 - 1.35, y0 + 0.05
    bay_centers = [cx - 14.0, cx - 7.0, cx, cx + 7.0, cx + 14.0]
    for fi in range(5):
        fz0 = ac.FLOOR_Z[fi]
        fz1 = ac.FLOOR_Z[fi + 1] - ac.SLAB_T
        ac.add_box(bm, cx - 18.2, cx + 18.2, ya, yb, fz0 - 0.18, fz0 + 0.04, mi=0)
        if fi >= 1:
            ac.add_box(bm, cx - 18.2, cx + 18.2, ya, ya + 0.22, fz0 + 0.04, fz0 + 1.04, mi=0)
            ac.add_box(bm, cx - 18.2, cx + 18.2, ya - 0.04, ya + 0.26, fz0 + 1.04, fz0 + 1.12, mi=1)
    # 6 arcade piers
    for px in [cx - 17.5, cx - 10.5, cx - 3.5, cx + 3.5, cx + 10.5, cx + 17.5]:
        ac.add_box(bm, px - 0.45, px + 0.45, ya, yb, 0.0, z_top + 0.85, mi=0)
    # Semicircular upper arch spandrels on 5F top loggia
    z_arch = ac.FLOOR_Z[4] + 1.45
    r_arch = 3.05
    for bc in bay_centers:
        for k in range(10):
            t0 = math.pi * (k / 10.0)
            t1 = math.pi * ((k + 1) / 10.0)
            x_a, x_b = bc - r_arch * math.cos(t0), bc - r_arch * math.cos(t1)
            z_a, z_b = z_arch + r_arch * math.sin(t0), z_arch + r_arch * math.sin(t1)
            z_cap = z_top + 0.85
            pts = [
                bm.verts.new((x_a, ya, z_a)), bm.verts.new((x_b, ya, z_b)),
                bm.verts.new((x_b, ya, z_cap)), bm.verts.new((x_a, ya, z_cap)),
            ]
            f = bm.faces.new(pts)
            f.material_index = 0
            # Inner thickness rim
            pts_in = [
                bm.verts.new((x_b, ya, z_b)), bm.verts.new((x_a, ya, z_a)),
                bm.verts.new((x_a, yb, z_a)), bm.verts.new((x_b, yb, z_b)),
            ]
            fi2 = bm.faces.new(pts_in)
            fi2.material_index = 1

    # Smooth hollow-framed white triangular pediment crowning the central bay (angled solid beams — NO voxels!)
    pg_w = 10.6
    pg_h = 3.15
    z_p0 = z_top + 0.85
    for side in (-1.0, 1.0):
        xe = cx + side * pg_w * 0.5
        p_out = [(xe, ya - 0.25, z_p0), (cx, ya - 0.25, z_p0 + pg_h), (cx, ya - 0.25, z_p0 + pg_h + 0.45), (xe, ya - 0.25, z_p0 + 0.45)]
        p_in = [(x, ya + 0.65, z) for (x, _, z) in p_out]
        vo = [bm.verts.new(p) for p in p_out]
        vi = [bm.verts.new(p) for p in p_in]
        bm.faces.new(vo).material_index = 0
        bm.faces.new(vi[::-1]).material_index = 0
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([vo[k], vo[kn], vi[kn], vi[k]]).material_index = 1 if k == 2 else 0
    ac.add_box(bm, cx - pg_w * 0.5 - 0.2, cx + pg_w * 0.5 + 0.2, ya - 0.28, ya + 0.68, z_p0 - 0.12, z_p0 + 0.22, mi=1)

    # Vertical "求 / 索 / 楼" bold crisp red characters lifted clear of Confucius statue!
    for pz, p_mi in ((16.6, 6), (12.8, 7), (9.0, 8)):
        ac.add_uv_quad(bm, uv, (cx - 0.78, ya - 0.14, pz - 0.72), (cx + 0.78, ya - 0.14, pz - 0.72), (cx + 0.78, ya - 0.14, pz + 0.72), (cx - 0.78, ya - 0.14, pz + 0.72), mi=p_mi)

    # 1F Flat-roofed ceremonial entrance portico + recessed glazed doors + LED screen ("博学 审问 慎思 明辨 笃行")
    ac.add_box(bm, cx - 8.2, cx + 8.2, y0 - 4.8, y0 + 0.1, 4.05, 4.95, mi=0)
    ac.add_box(bm, cx - 8.35, cx + 8.35, y0 - 4.95, y0 + 0.1, 4.78, 5.05, mi=2)
    for px in (cx - 7.4, cx - 3.0, cx + 3.0, cx + 7.4):
        ac.add_box(bm, px - 0.42, px + 0.42, y0 - 4.5, y0 - 3.7, 0.0, 4.05, mi=0)
        ac.add_box(bm, px - 0.50, px + 0.50, y0 - 4.6, y0 - 3.6, 0.0, 0.55, mi=11)
    # Glazed double entry doors
    ac.add_box(bm, cx - 3.4, cx + 3.4, y0 - 0.12, y0 + 0.08, 0.12, 3.65, mi=3)
    for mx in (-3.4, -1.7, 0.0, 1.7, 3.4):
        ac.add_box(bm, cx + mx - 0.04, cx + mx + 0.04, y0 - 0.16, y0 + 0.10, 0.12, 3.68, mi=4)
    # LED display lintel
    ac.add_uv_quad(bm, uv, (cx - 6.8, y0 - 4.98, 4.18), (cx + 6.8, y0 - 4.98, 4.18), (cx + 6.8, y0 - 4.98, 4.76), (cx - 6.8, y0 - 4.98, 4.76), mi=9)

    # Flush West Corridor Stairwell Bay strictly inside OSM_QIUSUO (parapet X=[x0, x0+2.80], stair flight 3.20m run ~38° slope)
    # Real headroom cutout leaves open shaft above stair flight + dark anti-slip nosings on all 12 grounded concrete steps!
    sw_x0, sw_join = x0, x0 + 2.80
    sw_y0, sw_y1 = y1 - ac.CORRIDOR_W, y1
    st_y0, st_y1 = sw_y0 + 0.04, sw_y1 - 1.02  # Leaves 1.02m north walkthrough bypass!
    for fi in range(5):
        fz0 = ac.FLOOR_Z[fi]
        fz1 = ac.FLOOR_Z[fi + 1]
        if fi == 0:
            # Ground-floor full slab
            ac.add_box(bm, sw_x0, sw_join, sw_y0, sw_y1, fz0 - 0.22, fz0, mi=10)
        else:
            # Upper landing slab ONLY on west landing + north walkthrough bypass (OPEN headroom cutout over stair run!)
            ac.add_box(bm, sw_x0, x0 + 1.25, sw_y0, sw_y1, fz0 - 0.22, fz0, mi=10)
            ac.add_box(bm, x0 + 1.25, sw_join, st_y1, sw_y1, fz0 - 0.22, fz0, mi=10)
            # Matching north parapet wall + coping + top steel handrail & posts flush with Qiusuo_Main_Shell (NO X overlap!)
            ac.add_box(bm, sw_x0, sw_join, sw_y1 - 0.20, sw_y1, fz0, fz0 + ac.PARAPET_H, mi=0)
            ac.add_box(bm, sw_x0 - 0.03, sw_join, sw_y1 - 0.23, sw_y1 + 0.03, fz0 + ac.PARAPET_H, fz0 + ac.PARAPET_H + 0.08, mi=1)
            ry_n = sw_y1 - 0.10
            ac.add_box(bm, sw_x0, sw_join, ry_n - 0.025, ry_n + 0.025, fz0 + ac.PARAPET_H + 0.26, fz0 + ac.PARAPET_H + 0.31, mi=4)
            for hpx in (sw_x0 + 0.15, sw_x0 + 1.40, sw_join - 0.15):
                ac.add_box(bm, hpx - 0.022, hpx + 0.022, ry_n - 0.022, ry_n + 0.022, fz0 + ac.PARAPET_H + 0.04, fz0 + ac.PARAPET_H + 0.28, mi=4)
        # Solid west backing wall with framed vertical stairwell window
        ac.add_punched_wall_segment(
            bm, sw_y0, sw_y1, sw_x0 + 0.24, sw_x0, fz0, fz1,
            [(sw_y0 + 0.38, sw_y1 - 0.38, fz0 + 1.05, fz1 - 0.45, "win")],
            False, 0, 4, 3, mi_sill=1,
        )
        # 12 solid grounded concrete steps (3.10m run -> realistic ~39° slope, clear of classroom door!) + dark anti-slip nosing strips!
        if fi < 4:
            n_st = 12
            xs, xe = x0 + 4.05, x0 + 0.95
            dx_st = (xs - xe) / n_st
            dz_st = (fz1 - fz0) / n_st
            for si in range(n_st):
                xa = xs - (si + 1) * dx_st
                xb = xs - si * dx_st + 0.01
                zt_st = fz0 + (si + 1) * dz_st
                ac.add_box(bm, xa, xb, st_y0, st_y1, fz0, zt_st, mi=10)
                # Crisp dark anti-slip nosing on front edge of every step
                ac.add_box(bm, xb - 0.055, xb + 0.005, st_y0, st_y1, zt_st - 0.015, zt_st + 0.018, mi=4)
            # Continuous sloped handrail + 4 grounded vertical balusters rising straight from tread tops
            y_r = st_y1 - 0.05
            for bi in (0, 3, 7, 11):
                bx_p = xs - (bi + 0.5) * dx_st
                bz_base = fz0 + (bi + 1) * dz_st
                ac.add_box(bm, bx_p - 0.022, bx_p + 0.022, y_r - 0.022, y_r + 0.022, bz_base, bz_base + 0.90, mi=4)
            p_rail0 = Vector((xs - 0.5 * dx_st, y_r, fz0 + dz_st + 0.90))
            p_rail1 = Vector((xe + 0.5 * dx_st, y_r, fz1 + 0.90))
            rv = p_rail1 - p_rail0
            rmid = 0.5 * (p_rail0 + p_rail1)
            ret_r = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.032, radius2=0.032, depth=rv.length)
            bmesh.ops.transform(bm, matrix=Matrix.Translation(rmid) @ rv.to_track_quat("Z", "Y").to_matrix().to_4x4(), verts=ret_r["verts"])
            ac._set_faces_mat(bm, ret_r["verts"], 4, smooth=False)
    # Roof slab cap over stairwell bay at FLOOR_Z[5]
    ac.add_box(bm, sw_x0, sw_join, sw_y0, sw_y1, ac.FLOOR_Z[5] - 0.22, ac.FLOOR_Z[5], mi=5)
    ac.make_mesh_obj(bm, "Qiusuo_Arcade_Portico_Turrets", mats, col, cast_shadow=True)

    # Freestanding 3D red cutout motto letters directly atop flat 5F parapet (100% clear sky above SW/SE drums!)
    cn_font = ac.find_cn_font()
    ac.make_text_obj("Qiusuo_RoofText_Left", "厚德博学", (cx - 10.6, ya - 0.18, z_top + 1.95), 1.60, 0.14, bank["sign_red"], col, font=cn_font, space_char=1.25)
    ac.make_text_obj("Qiusuo_RoofText_Right", "文化天下", (cx + 10.6, ya - 0.18, z_top + 1.95), 1.60, 0.14, bank["sign_red"], col, font=cn_font, space_char=1.25)

    # Warm subtle interior AREA fill lights inside 2F showcase classroom (bay 2), restroom (bay 0) & teacher office (bay 4)
    room_w = ((x1 - 2.8) - (x0 + 2.8)) / 5.0
    cls_cx = (x0 + 2.8) + 2.5 * room_w
    cls_cy = 0.5 * (y0 + (y1 - ac.CORRIDOR_W))
    for lx in (cls_cx - 2.0, cls_cx + 1.6):
        ld = bpy.data.lights.new("Light_Showcase_Classroom", type="AREA")
        ld.energy = 120.0
        ld.shape = "RECTANGLE"
        ld.size = 1.6
        ld.size_y = 2.8
        ld.color = (1.0, 0.98, 0.93)
        lo = bpy.data.objects.new("Light_Showcase_Classroom", ld)
        lo.location = (lx, cls_cy, ac.FLOOR_Z[1] + 3.42)
        col.objects.link(lo)
    for b_idx, l_name, en in ((0, "Light_Showcase_Restroom", 220.0), (4, "Light_Showcase_Office", 220.0)):
        bcx = (x0 + 2.8) + (b_idx + 0.5) * room_w
        ld = bpy.data.lights.new(l_name, type="AREA")
        ld.energy = en
        ld.shape = "RECTANGLE"
        ld.size = 2.8
        ld.size_y = 3.8
        ld.color = (1.0, 0.97, 0.92)
        lo = bpy.data.objects.new(l_name, ld)
        lo.location = (bcx, cls_cy, ac.FLOOR_Z[1] + 3.42)
        col.objects.link(lo)

    return n_cls, (cls_cx, cls_cy, ac.FLOOR_Z[1])


def build_sw_se_wings(bank):
    """Strictly symmetrical 4F open-corridor SW ('行知') & SE ('至善') wings w/ photo-verified RECTANGULAR stepped inner stairheads!"""
    col = ac.get_or_reset_collection("04B_SW_SE_Wings_XingZhi_ZhiShan")
    total_cls = 0

    for label, box, inner_x, motto_key, ch_top, ch_bot in (
        ("SW_Wing_XingZhi", ac.OSM_SW_WING, ac.OSM_SW_WING[1], "tex_motto_sw", "行", "知"),
        ("SE_Wing_ZhiShan", ac.OSM_SE_WING, ac.OSM_SE_WING[0], "tex_motto_se", "至", "善"),
    ):
        x0, x1, y0, y1 = box
        is_sw = label.startswith("SW_")
        def _wing_plan(fi, ri, n_rooms, _sw=is_sw):
            if _sw:
                return "restroom" if ri == n_rooms - 1 else ("office" if ri == 0 else "classroom")
            return "restroom" if ri == 0 else ("office" if ri == n_rooms - 1 else "classroom")
        _, n = ac.build_academic_wing(
            label, x0, x1, y0, y1, floors=4, col=col, bank=bank,
            orientation="EW", corridor_side="S", wall_mat_key="cream_wall", roof_mat_key="roof_dark",
            rail_style="concrete", window_frame_key="alum_bronze", classroom_bay=8.9,
            populate_classrooms=True, add_ac=True, gable_windows=True,
            room_plan=_wing_plan,
        )
        total_cls += n

        # Photo-verified RECTANGULAR stepped inner stairhead pavilion facing central Confucius axis (ZERO fake cylinders!)
        mats = [
            bank["cream_wall"],   # 0
            bank["trim_stone"],   # 1
            bank["alum_dark"],    # 2
            bank["int_tile"],     # 3
            bank[motto_key],      # 4
            bank["glass_clear"],  # 5
            bank["roof_dark"],    # 6
        ]
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        cy_h = 0.5 * (y0 + y1)
        z_top = ac.FLOOR_Z[4]
        # Rectangular stairhead bay projecting 3.4m toward central plaza, matching real drone/ground photos
        if is_sw:
            hx0, hx1 = inner_x - 0.15, inner_x + 3.40
            inner_face_x = hx1
            face_dir = 1.0
        else:
            hx0, hx1 = inner_x - 3.40, inner_x + 0.15
            inner_face_x = hx0
            face_dir = -1.0
        hcx = 0.5 * (hx0 + hx1)
        hy0, hy1 = y0 - 0.35, y1 + 0.15
        # Main rectangular stucco volume + stepped stairhead roof parapet + dark roof slab
        ac.add_box(bm, hx0, hx1, hy0, hy1, 0.0, z_top + 1.25, mi=0)
        ac.add_box(bm, hx0 - 0.12, hx1 + 0.12, hy0 - 0.12, hy1 + 0.12, z_top + 1.25, z_top + 1.44, mi=1)
        ac.add_box(bm, hx0 + 0.25, hx1 - 0.25, hy0 + 0.25, hy1 - 0.25, z_top + 0.95, z_top + 1.12, mi=6)
        # Crisp horizontal floor band cornices wrapping the rectangular end bay
        for fi in range(1, 4):
            fz = ac.FLOOR_Z[fi]
            ac.add_box(bm, hx0 - 0.08, hx1 + 0.08, hy0 - 0.08, hy1 + 0.08, fz - 0.14, fz + 0.06, mi=1)
        # Recessed framed stairwell windows on the inner plaza-facing gable (facing central axis) at 1F-4F
        for fi in range(4):
            fz = ac.FLOOR_Z[fi]
            wz0 = fz + (1.05 if fi == 0 else 0.90)
            wz1 = fz + (3.10 if fi == 0 else 2.85)
            wy0, wy1 = cy_h - 1.55, cy_h + 1.55
            fx_out = inner_face_x + face_dir * 0.05
            fx_in = inner_face_x - face_dir * 0.03
            xa, xb = min(fx_in, fx_out), max(fx_in, fx_out)
            ac.add_box(bm, xa, xb + (0.04 if face_dir > 0 else 0.0), wy0 - 0.10, wy1 + 0.10, wz0 - 0.10, wz0, mi=1)
            ac.add_box(bm, xa, xb, wy0, wy1, wz0, wz1, mi=2)
            ac.add_box(bm, xa, xb + (0.01 if face_dir > 0 else 0.0), wy0 + 0.08, wy1 - 0.08, wz0 + 0.08, wz1 - 0.08, mi=5)
            for my_m in (cy_h - 0.52, cy_h + 0.52):
                ac.add_box(bm, xa - 0.01, xb + 0.01, my_m - 0.03, my_m + 0.03, wz0, wz1, mi=2)
        # Ground-floor stairwell entrance portal on south face
        ac.add_box(bm, hcx - 1.05, hcx + 1.05, hy0 - 0.06, hy0 + 0.08, 0.06, 2.55, mi=2)
        ac.add_box(bm, hcx - 0.95, hcx + 0.95, hy0 - 0.04, hy0 + 0.06, 0.10, 2.45, mi=5)
        # Internal stairwell cleanly enclosed inside rectangular stairhead
        ac.build_stairwell_core(bm, hcx, cy_h, 0.0, 4, 0, 3, 2, 2, w=3.1, d=6.2)

        # Direct dark-crimson calligraphy mounted cleanly on cream 2F & 3F parapet fascia (NO red billboards!)
        mx0 = x0 + 4.0
        mx1 = x1 - 4.0
        mz0 = ac.FLOOR_Z[2] + 0.12
        mz1 = ac.FLOOR_Z[2] + ac.PARAPET_H - 0.04
        ac.add_uv_quad(bm, uv, (mx0, y0 - 0.04, mz0), (mx1, y0 - 0.04, mz0), (mx1, y0 - 0.04, mz1), (mx0, y0 - 0.04, mz1), mi=4)
        ac.make_mesh_obj(bm, f"{label}_Head_And_Motto", mats, col, cast_shadow=True)

        # Flush red building-name characters mounted cleanly on the FLAT south wall of the rectangular stairhead
        cn_font = ac.find_cn_font()
        sign_y = hy0 - 0.06
        ac.make_text_obj(f"{label}_Char_{ch_top}", ch_top, (hcx, sign_y, ac.FLOOR_Z[3] + 1.85), 2.10, 0.08, bank["sign_red"], col, font=cn_font)
        ac.make_text_obj(f"{label}_Char_{ch_bot}", ch_bot, (hcx, sign_y, ac.FLOOR_Z[2] + 1.85), 2.10, 0.08, bank["sign_red"], col, font=cn_font)

    # P0 Division Sign: 初中部 plaque & 3D header mounted on SE Wing (至善楼) south entrance
    se_x0, se_x1, se_y0, _ = ac.OSM_SE_WING
    se_cx = 0.5 * (se_x0 + se_x1)
    bm_div = bmesh.new()
    uv_div = bm_div.loops.layers.uv.new("UVMap")
    ac.add_box(bm_div, se_cx - 2.35, se_cx + 2.35, se_y0 - 0.22, se_y0 - 0.02, 3.85, 5.15, mi=0)
    ac.add_uv_quad(bm_div, uv_div, (se_cx - 2.25, se_y0 - 0.24, 3.92), (se_cx + 2.25, se_y0 - 0.24, 3.92), (se_cx + 2.25, se_y0 - 0.24, 5.08), (se_cx - 2.25, se_y0 - 0.24, 5.08), mi=1)
    ac.make_mesh_obj(bm_div, "Division_Sign_JuniorHigh", [bank["trim_stone"], bank["tex_div_junior"]], col, cast_shadow=True)

    return total_cls


def build_twin_cloister_connector_shangde(bank):
    """Two separated student dormitories + stepped 3F Elementary School + L-shaped blue steel Badminton Hall + Shangde Hall."""
    col = ac.get_or_reset_collection("04C_Dorms_Elementary_Badminton_Shangde")
    total_cls = 0
    total_dorms = 0

    # 1. Two STRICTLY SEPARATED 4F Student Dormitories (OSM 973975671 & 973975670 — ZERO fake skybridges!)
    cn_font = ac.find_cn_font()
    for label, box, d_title in (
        ("Dormitory_West_4F", ac.OSM_TWIN_W, "1号宿舍楼"),
        ("Dormitory_East_4F", ac.OSM_TWIN_E, "2号宿舍楼"),
    ):
        _, nd = ac.build_dormitory_wing(
            label, box[0], box[1], box[2], box[3], floors=4, col=col, bank=bank,
            wall_mat_key="cream_wall", roof_mat_key="roof_dark", dorm_bay=4.73,
        )
        ac.make_text_obj(
            f"{label}_Sign", d_title, (0.5 * (box[0] + box[1]), box[2] - 1.50, 4.02),
            0.55, 0.04, bank["sign_gold"], col, font=cn_font, space_char=1.18,
        )
        total_dorms += nd

    # 2. Stepped 3F Elementary School (3 seamlessly connected segments + restrooms & teacher offices!)
    for label, box, bay, ow_g, oe_g, oc_e, rplan in (
        ("Elementary_WestWing_3F", ac.ELEM_WEST, 10.5, False, True,  False, lambda fi, ri, nr: "office" if ri == 0 else "classroom"),
        ("Elementary_MidWing_3F",  ac.ELEM_MID,   9.0, True,  True,  True,  lambda fi, ri, nr: "restroom" if ri == 0 else ("office" if ri == nr - 1 else "classroom")),
        ("Elementary_EastWing_3F", ac.ELEM_EAST,  9.0, True,  False, False, lambda fi, ri, nr: "restroom" if ri == nr - 1 else "classroom"),
    ):
        _, n = ac.build_academic_wing(
            label, box[0], box[1], box[2], box[3], floors=3, col=col, bank=bank,
            orientation="EW", corridor_side="S", wall_mat_key="cream_wall", roof_mat_key="roof_cream",
            rail_style="concrete", window_frame_key="alum_bronze", classroom_bay=bay,
            populate_classrooms=True, add_ac=True, gable_windows=False,
            open_west_gable=ow_g, open_east_gable=oe_g, open_corridor_ends=oc_e, room_plan=rplan,
        )
        total_cls += n

    # Matching 3-segment stepped bright-cream low-gable roof cleanly capping all Elementary School wings!
    bm_cr = bmesh.new()
    zt = ac.FLOOR_Z[3] + 0.24
    for box, pk_h in ((ac.ELEM_WEST, 2.05), (ac.ELEM_MID, 1.85), (ac.ELEM_EAST, 2.05)):
        bx0, bx1, by0, by1 = box
        ym = 0.5 * (by0 + by1)
        p0, p1 = bm_cr.verts.new((bx0 - 0.12, by0 - 0.10, zt)), bm_cr.verts.new((bx1 + 0.12, by0 - 0.10, zt))
        p2, p3 = bm_cr.verts.new((bx1 + 0.12, ym, zt + pk_h)), bm_cr.verts.new((bx0 - 0.12, ym, zt + pk_h))
        p4, p5 = bm_cr.verts.new((bx1 + 0.12, by1 + 0.10, zt)), bm_cr.verts.new((bx0 - 0.12, by1 + 0.10, zt))
        bm_cr.faces.new([p0, p1, p2, p3]).material_index = 0
        bm_cr.faces.new([p3, p2, p4, p5]).material_index = 0
        bm_cr.faces.new([p0, p3, p5]).material_index = 1
        bm_cr.faces.new([p1, p4, p2]).material_index = 1
        ac.add_box(bm_cr, bx0 - 0.12, bx1 + 0.12, ym - 0.16, ym + 0.16, zt + pk_h - 0.04, zt + pk_h + 0.14, mi=1)
    ac.make_mesh_obj(bm_cr, "Elementary_Stepped_CreamRoof", [bank["roof_cream"], bank["trim_stone"]], col, cast_shadow=True)

    # P0 Division Sign: 小学部 plaque + 3D roof lettering on Elementary_MidWing_3F south facade
    el_cx = 0.5 * (ac.ELEM_MID[0] + ac.ELEM_MID[1])
    el_y0 = ac.ELEM_MID[2]
    bm_el_div = bmesh.new()
    uv_el_div = bm_el_div.loops.layers.uv.new("UVMap")
    ac.add_box(bm_el_div, el_cx - 2.45, el_cx + 2.45, el_y0 - 0.22, el_y0 - 0.02, 3.85, 5.18, mi=0)
    ac.add_uv_quad(bm_el_div, uv_el_div, (el_cx - 2.35, el_y0 - 0.24, 3.92), (el_cx + 2.35, el_y0 - 0.24, 3.92), (el_cx + 2.35, el_y0 - 0.24, 5.11), (el_cx - 2.35, el_y0 - 0.24, 5.11), mi=1)
    ac.make_mesh_obj(bm_el_div, "Division_Sign_PrimarySchool", [bank["trim_stone"], bank["tex_div_primary"]], col, cast_shadow=True)
    ac.make_text_obj("Elementary_Division_Title", "小学部", (el_cx, el_y0 - 0.18, ac.FLOOR_Z[3] + 1.35), 1.45, 0.10, bank["sign_red"], col, font=cn_font, space_char=1.35)

    # 3. L-Shaped Corrugated-Steel Factory Badminton Hall (OSM Way 973975663 — replaces CE_Connector_4F, ZERO classrooms!)
    sx0, sx1, sy0, sy1 = ac.BADM_SOUTH
    nx0, nx1, ny0, ny1 = ac.BADM_NORTH
    scx = 0.5 * (sx0 + sx1)
    ncx = 0.5 * (nx0 + nx1)
    eave_s, ridge_s = 7.8, 10.1
    eave_n, ridge_n = 7.2, 8.9
    wt = 0.26
    badm_mats = [
        bank["steel_sheet_wall"], # 0: corrugated cool-grey steel wall
        bank["roof_blue_metal"],  # 1: bright cerulean blue metal roof & trim
        bank["trim_stone"],       # 2: concrete dwarf base wall / apron
        bank["alum_dark"],        # 3: structural steel portal columns & trusses
        bank["glass_clear"],      # 4: clerestory translucent windows & entry glass
        bank["badminton_green"],  # 5: indoor green rubberized court
        bank["badminton_line"],   # 6: crisp white court lines
        bank["int_led"],          # 7: high-bay LED fixtures
        bank["concrete_plaza"],   # 8: indoor concrete floor
    ]
    bm_b = bmesh.new()

    def _add_badm_arm_walls_and_roof(bx0, bx1, by0, by1, eave_z, ridge_z, skip_n_xrange=None, skip_s_xrange=None, south_entrance=False):
        cx_a = 0.5 * (bx0 + bx1)
        # Concrete floor slab & base dwarf wall (0..1.1m)
        ac.add_box(bm_b, bx0, bx1, by0, by1, -0.10, 0.14, mi=8)
        # West & East factory walls
        for wx_out, wx_in in ((bx0, bx0 + wt), (bx1 - wt, bx1)):
            ac.add_box(bm_b, wx_out, wx_in, by0, by1, 0.14, 1.15, mi=2)
            ac.add_box(bm_b, wx_out, wx_in, by0, by1, 1.15, eave_z - 1.55, mi=0)
            # Clerestory translucent daylight strip
            ac.add_punched_wall_segment(
                bm_b, by0 + 0.4, by1 - 0.4, wx_in, wx_out, eave_z - 1.55, eave_z - 0.35,
                [(by0 + 1.2 + k * 5.2, min(by1 - 0.9, by0 + 5.6 + k * 5.2), eave_z - 1.45, eave_z - 0.45, "win")
                 for k in range(max(1, int((by1 - by0 - 1.0) / 5.2)))],
                False, 0, 3, 4,
            )
            # Exterior-only blue eave fascia trim (flush to exterior so ZERO blue strip peeks inside!)
            if wx_out == bx0:
                ac.add_box(bm_b, bx0 - 0.06, bx0 + 0.04, by0, by1, eave_z - 0.35, eave_z + 0.08, mi=1)
            else:
                ac.add_box(bm_b, bx1 - 0.04, bx1 + 0.06, by0, by1, eave_z - 0.35, eave_z + 0.08, mi=1)
            # Clerestory wall backing above interior lintel so roof junction is clean
            ac.add_box(bm_b, wx_out, wx_in, by0, by1, eave_z - 0.35, eave_z + 0.02, mi=0)
            # Vertical corrugated ribs + exterior dark steel columns
            rx = bx0 - 0.04 if wx_out == bx0 else bx1
            y_cur = by0 + 0.6
            while y_cur < by1 - 0.3:
                ac.add_box(bm_b, rx, rx + 0.04, y_cur - 0.04, y_cur + 0.04, 1.15, eave_z - 1.55, mi=0)
                y_cur += 1.2
            n_cols = max(2, int(round((by1 - by0) / 5.2)))
            for ci in range(n_cols + 1):
                py = by0 + (by1 - by0) * (ci / n_cols)
                ac.add_box(bm_b, wx_out - 0.12, wx_in + 0.12, py - 0.16, py + 0.16, 0.14, eave_z, mi=3)
                if 0 < ci < n_cols:
                    # Interior portal roof truss tie beam & sloped rafters
                    ac.add_box(bm_b, bx0 + wt, bx1 - wt, py - 0.09, py + 0.09, eave_z - 0.42, eave_z - 0.18, mi=3)
                    for side in (-1.0, 1.0):
                        p_e = Vector((bx0 + wt if side < 0 else bx1 - wt, py, eave_z - 0.18))
                        p_r = Vector((cx_a, py, ridge_z - 0.25))
                        rv = p_r - p_e
                        ret = bmesh.ops.create_cube(bm_b, size=1.0)
                        mat = Matrix.Translation(0.5 * (p_e + p_r)) @ rv.to_track_quat("X", "Z").to_matrix().to_4x4() @ Matrix.Diagonal((rv.length, 0.14, 0.20, 1.0))
                        bmesh.ops.transform(bm_b, matrix=mat, verts=ret["verts"])
                        ac._set_faces_mat(bm_b, ret["verts"], 3)

        # South gable wall
        s_ops = [(scx - 2.75, scx + 2.75, 0.14, 3.35, "door")] if south_entrance else []
        if skip_s_xrange is None:
            ac.add_punched_wall_segment(bm_b, bx0, bx1, by0 + wt, by0, 0.14, eave_z, s_ops, True, 0, 3, 4, mi_sill=3)
            ac.add_box(bm_b, bx0, bx1, by0 - 0.04, by0 + wt + 0.04, 0.14, 1.15, mi=2) if not south_entrance else (
                ac.add_box(bm_b, bx0, scx - 2.75, by0 - 0.04, by0 + wt + 0.04, 0.14, 1.15, mi=2),
                ac.add_box(bm_b, scx + 2.75, bx1, by0 - 0.04, by0 + wt + 0.04, 0.14, 1.15, mi=2),
            )
            # Vertical corrugated ribs on south gable front wall (skipping doorway X range!)
            rx_cur = bx0 + 0.6
            while rx_cur < bx1 - 0.3:
                if south_entrance and (scx - 2.90) < rx_cur < (scx + 2.90):
                    ac.add_box(bm_b, rx_cur - 0.04, rx_cur + 0.04, by0 - 0.04, by0, 3.45, eave_z, mi=0)
                else:
                    ac.add_box(bm_b, rx_cur - 0.04, rx_cur + 0.04, by0 - 0.04, by0, 1.15, eave_z, mi=0)
                rx_cur += 1.2
            # Solid triangular south gable infill (interior face uses steel wall, outer sloped caps blue)
            vf0 = bm_b.verts.new((bx0, by0, eave_z))
            vf1 = bm_b.verts.new((bx1, by0, eave_z))
            vf2 = bm_b.verts.new((cx_a, by0, ridge_z))
            vb0 = bm_b.verts.new((bx0, by0 + wt, eave_z))
            vb1 = bm_b.verts.new((bx1, by0 + wt, eave_z))
            vb2 = bm_b.verts.new((cx_a, by0 + wt, ridge_z))
            bm_b.faces.new([vf0, vf1, vf2]).material_index = 0
            bm_b.faces.new([vb1, vb0, vb2]).material_index = 0
            bm_b.faces.new([vf0, vf2, vb2, vb0]).material_index = 1
            bm_b.faces.new([vf1, vb1, vb2, vf2]).material_index = 1
        elif skip_s_xrange[0] > bx0 + 0.1:
            ac.add_box(bm_b, bx0, skip_s_xrange[0], by0, by0 + wt, 0.14, eave_z, mi=0)

        # North gable / shoulder transition wall
        if skip_n_xrange is None:
            ac.add_box(bm_b, bx0, bx1, by1 - wt, by1, 0.14, 1.15, mi=2)
            ac.add_box(bm_b, bx0, bx1, by1 - wt, by1, 1.15, eave_z, mi=0)
            vf0 = bm_b.verts.new((bx0, by1, eave_z))
            vf1 = bm_b.verts.new((bx1, by1, eave_z))
            vf2 = bm_b.verts.new((cx_a, by1, ridge_z))
            vb0 = bm_b.verts.new((bx0, by1 - wt, eave_z))
            vb1 = bm_b.verts.new((bx1, by1 - wt, eave_z))
            vb2 = bm_b.verts.new((cx_a, by1 - wt, ridge_z))
            bm_b.faces.new([vf1, vf0, vf2]).material_index = 0
            bm_b.faces.new([vb0, vb1, vb2]).material_index = 0
            bm_b.faces.new([vf0, vb0, vb2, vf2]).material_index = 1
            bm_b.faces.new([vf1, vf2, vb2, vb1]).material_index = 1
        else:
            # Close east shoulder wall (X=18.83..24.38) + seal upper gable above BADM_NORTH ridge!
            ac.add_box(bm_b, skip_n_xrange[1], bx1, by1 - wt, by1, 0.14, eave_z, mi=0)
            ac.add_box(bm_b, skip_n_xrange[1], bx1, by1 - wt - 0.04, by1 + 0.04, 0.14, 1.15, mi=2)
            # Upper north gable triangle on BADM_SOUTH sealing above BADM_NORTH
            vf0 = bm_b.verts.new((bx0, by1, eave_z))
            vf1 = bm_b.verts.new((bx1, by1, eave_z))
            vf2 = bm_b.verts.new((cx_a, by1, ridge_z))
            vb0 = bm_b.verts.new((bx0, by1 - wt, eave_z))
            vb1 = bm_b.verts.new((bx1, by1 - wt, eave_z))
            vb2 = bm_b.verts.new((cx_a, by1 - wt, ridge_z))
            bm_b.faces.new([vf1, vf0, vf2]).material_index = 0
            bm_b.faces.new([vb0, vb1, vb2]).material_index = 0
            bm_b.faces.new([vf0, vb0, vb2, vf2]).material_index = 1
            bm_b.faces.new([vf1, vf2, vb2, vb1]).material_index = 1

        # Cerulean-blue corrugated pitched gable roof slabs (0.16m thick, no overhang poking into adjoining hall!)
        oh_x = 0.35
        oh_y_s = 0.35 if skip_s_xrange is None else 0.0
        oh_y_n = 0.35 if skip_n_xrange is None else 0.0
        for side in (-1.0, 1.0):
            xe = (bx0 - oh_x) if side < 0 else (bx1 + oh_x)
            ze = eave_z - 0.12
            p0 = (xe, by0 - oh_y_s, ze)
            p1 = (xe, by1 + oh_y_n, ze)
            p2 = (cx_a, by1 + oh_y_n, ridge_z)
            p3 = (cx_a, by0 - oh_y_s, ridge_z)
            vt = [bm_b.verts.new(p) for p in (p0, p1, p2, p3)]
            vb = [bm_b.verts.new((p[0], p[1], p[2] - 0.16)) for p in (p0, p1, p2, p3)]
            bm_b.faces.new(vt if side < 0 else vt[::-1]).material_index = 1
            bm_b.faces.new(vb[::-1] if side < 0 else vb).material_index = 0
            for k in range(4):
                kn = (k + 1) % 4
                bm_b.faces.new([vt[k], vt[kn], vb[kn], vb[k]]).material_index = 1
            # Standing-seam roof ribs along Y
            y_rib = by0 - (0.1 if oh_y_s > 0 else -0.15)
            y_end = by1 + (0.1 if oh_y_n > 0 else -0.15)
            while y_rib <= y_end:
                pe = Vector((xe, y_rib, ze + 0.03))
                pr = Vector((cx_a, y_rib, ridge_z + 0.03))
                rv = pr - pe
                ret = bmesh.ops.create_cube(bm_b, size=1.0)
                mat = Matrix.Translation(0.5 * (pe + pr)) @ rv.to_track_quat("X", "Z").to_matrix().to_4x4() @ Matrix.Diagonal((rv.length, 0.07, 0.07, 1.0))
                bmesh.ops.transform(bm_b, matrix=mat, verts=ret["verts"])
                ac._set_faces_mat(bm_b, ret["verts"], 1)
                y_rib += 1.4
        ac.add_box(bm_b, cx_a - 0.16, cx_a + 0.16, by0 - oh_y_s, by1 + oh_y_n, ridge_z - 0.06, ridge_z + 0.12, mi=1)

        # High-bay suspended LED lights inside hall
        for ly in (by0 + (by1 - by0) * 0.25, by0 + (by1 - by0) * 0.50, by0 + (by1 - by0) * 0.75):
            for ox_l in (-2.6, 2.6):
                ac.add_box(bm_b, cx_a + ox_l - 0.55, cx_a + ox_l + 0.55, ly - 0.28, ly + 0.28, eave_z - 0.52, eave_z - 0.42, mi=7)

    _add_badm_arm_walls_and_roof(sx0, sx1, sy0, sy1, eave_s, ridge_s, skip_n_xrange=(nx0, nx1), south_entrance=True)
    _add_badm_arm_walls_and_roof(nx0, nx1, ny0, ny1, eave_n, ridge_n, skip_s_xrange=(nx0, nx1), south_entrance=False)

    # South main entrance rain awning + steel support columns + concrete entry apron ("出入口在照片下方")
    ac.add_box(bm_b, 12.4, 20.3, -29.2, -26.09, 0.0, 0.16, mi=2)
    ac.add_box(bm_b, 12.4, 20.3, -28.9, -26.09, 3.65, 3.92, mi=1)
    ac.add_box(bm_b, 12.35, 20.35, -28.96, -26.09, 3.92, 4.04, mi=3)
    for col_x in (12.85, 19.85):
        ac.add_box(bm_b, col_x - 0.10, col_x + 0.10, -28.65, -28.45, 0.16, 3.65, mi=3)

    # 4 Regulation Indoor Green Badminton Courts (6.1m x 13.4m) + Crisp White Lines + Steel Net Posts
    bm_nets = bmesh.new()

    def _add_badm_court(ccx, ccy, east_west=True):
        hw, hl = (6.70, 3.05) if east_west else (3.05, 6.70)
        ac.add_box(bm_b, ccx - hw, ccx + hw, ccy - hl, ccy + hl, 0.14, 0.162, mi=5)
        lw = 0.055
        # Perimeter + center net line
        for p0, p1 in (
            ((ccx - hw, ccy - hl), (ccx + hw, ccy - hl)),
            ((ccx - hw, ccy + hl), (ccx + hw, ccy + hl)),
            ((ccx - hw, ccy - hl), (ccx - hw, ccy + hl)),
            ((ccx + hw, ccy - hl), (ccx + hw, ccy + hl)),
        ):
            ac.add_strip(bm_b, p0, p1, lw, 0.162, 0.175, mi=6)
        if east_west:
            # Singles sidelines, short service lines & center lines
            for dy in (-2.59, 2.59):
                ac.add_strip(bm_b, (ccx - hw, ccy + dy), (ccx + hw, ccy + dy), lw, 0.162, 0.175, mi=6)
            for dx in (-1.98, 1.98, -5.94, 5.94):
                ac.add_strip(bm_b, (ccx + dx, ccy - hl), (ccx + dx, ccy + hl), lw, 0.162, 0.175, mi=6)
            ac.add_strip(bm_b, (ccx - hw, ccy), (ccx - 1.98, ccy), lw, 0.162, 0.175, mi=6)
            ac.add_strip(bm_b, (ccx + 1.98, ccy), (ccx + hw, ccy), lw, 0.162, 0.175, mi=6)
            # Net posts & translucent net
            for sy in (-3.05, 3.05):
                ac.add_cyl(bm_b, ccx, ccy + sy, 0.16, 1.56, 0.035, 0.035, segs=8, mi=3)
            ac.add_box(bm_nets, ccx - 0.015, ccx + 0.015, ccy - 3.05, ccy + 3.05, 0.78, 1.54, mi=0)
            ac.add_box(bm_b, ccx - 0.02, ccx + 0.02, ccy - 3.05, ccy + 3.05, 1.52, 1.56, mi=6)
        else:
            for dx in (-2.59, 2.59):
                ac.add_strip(bm_b, (ccx + dx, ccy - hl), (ccx + dx, ccy + hl), lw, 0.162, 0.175, mi=6)
            for dy in (-1.98, 1.98, -5.94, 5.94):
                ac.add_strip(bm_b, (ccx - hw, ccy + dy), (ccx + hw, ccy + dy), lw, 0.162, 0.175, mi=6)
            ac.add_strip(bm_b, (ccx, ccy - hl), (ccx, ccy - 1.98), lw, 0.162, 0.175, mi=6)
            ac.add_strip(bm_b, (ccx, ccy + 1.98), (ccx, ccy + hl), lw, 0.162, 0.175, mi=6)
            for sx in (-3.05, 3.05):
                ac.add_cyl(bm_b, ccx + sx, ccy, 0.16, 1.56, 0.035, 0.035, segs=8, mi=3)
            ac.add_box(bm_nets, ccx - 3.05, ccx + 3.05, ccy - 0.015, ccy + 0.015, 0.78, 1.54, mi=0)
            ac.add_box(bm_b, ccx - 3.05, ccx + 3.05, ccy - 0.02, ccy + 0.02, 1.52, 1.56, mi=6)

    for ccy in (-21.0, -13.2, -5.4):
        _add_badm_court(scx, ccy, east_west=True)
    _add_badm_court(ncx, 9.5, east_west=False)

    ac.make_mesh_obj(bm_b, "Badminton_Hall_SteelFactory", badm_mats, col, cast_shadow=True)
    ac.make_mesh_obj(bm_nets, "Badminton_Hall_Nets", [bank["badminton_net"]], col, cast_shadow=False)
    ac.make_text_obj("Badminton_Hall_Sign", "羽毛球馆", (scx, sy0 - 0.16, 4.95), 1.35, 0.08, bank["roof_blue_metal"], col, font=ac.find_cn_font(), space_char=1.32)

    # Interior AREA lights (use_shadow=False prevents EEVEE shadow buffer overflow!)
    for lx, ly, lz, en in ((scx, -18.5, 6.8, 140.0), (scx, -7.8, 6.8, 140.0), (ncx, 9.5, 6.3, 120.0)):
        ld = bpy.data.lights.new("Light_Badminton_Interior", type="AREA")
        ld.energy = en
        ld.use_shadow = False
        ld.shape = "RECTANGLE"
        ld.size = 3.2
        ld.size_y = 4.6
        ld.color = (1.0, 0.99, 0.96)
        lo = bpy.data.objects.new("Light_Badminton_Interior", ld)
        lo.location = (lx, ly, lz)
        col.objects.link(lo)

    # 4. Shangde Building (尚德楼 — OSM Way 973975649, keeping verified photo real_13 4F hall + flagpole & cyan canopy!)
    sx0, sx1, sy0, sy1 = ac.OSM_SHANGDE
    _, n = ac.build_academic_wing(
        "Shangde_Hall_4F", sx0, sx1, sy0, sy1, floors=4, col=col, bank=bank,
        orientation="NS", corridor_side="E", wall_mat_key="east_white", roof_mat_key="roof_dark",
        rail_style="picket", window_frame_key="alum_dark", classroom_bay=9.1,
        populate_classrooms=True, add_ac=True,
        room_plan=lambda fi, ri, nr: "restroom" if ri == nr - 1 else ("office" if (ri == 0 and fi < 2) else "classroom"),
    )
    total_cls += n
    bm_sd = bmesh.new()
    scx_sd = 0.5 * (sx0 + sx1)
    # Granite entry steps + cyan-teal glass canopy on south facade facing basketball courts
    ac.add_box(bm_sd, scx_sd - 4.8, scx_sd + 4.8, sy0 - 2.6, sy0, 0.0, 0.24, mi=1)
    ac.add_box(bm_sd, scx_sd - 4.4, scx_sd + 4.4, sy0 - 1.9, sy0, 0.24, 0.44, mi=1)
    ac.add_box(bm_sd, scx_sd - 4.6, scx_sd + 4.6, sy0 - 2.4, sy0, 4.15, 4.35, mi=2)
    ac.add_box(bm_sd, scx_sd - 4.7, scx_sd + 4.7, sy0 - 2.5, sy0, 4.35, 4.48, mi=3)
    # Freestanding steel flagpole (replaces flat red wall sticker!)
    ac.add_cyl(bm_sd, scx_sd + 6.2, sy0 - 4.5, 0.0, 12.2, 0.09, 0.05, segs=10, mi=4)
    ac.add_box(bm_sd, scx_sd + 6.25, scx_sd + 8.4, sy0 - 4.53, sy0 - 4.47, 10.6, 11.95, mi=5)
    ac.make_mesh_obj(bm_sd, "Shangde_Portico_And_Flagpole", [bank["east_white"], bank["trim_stone"], bank["glass_teal"], bank["alum_dark"], bank["steel_silver"], bank["sign_red"]], col, cast_shadow=True)
    ac.make_text_obj("Shangde_Roof_Title", "尚德楼", (scx_sd + 3.2, sy0 - 0.12, ac.FLOOR_Z[4] + 1.5), 1.45, 0.08, bank["sign_gold"], col, font=ac.find_cn_font())

    return total_cls, total_dorms


def build_west_gymnasium(bank):
    """Authentic clear-span indoor sports hall (OSM Way 973975669): white/silver smooth standing-seam arch roof + maple court + steel trusses!"""
    col = ac.get_or_reset_collection("04D_West_Gymnasium")
    x0, x1, y0, y1 = ac.OSM_WEST_GYM
    z_parapet = 11.4
    arch_h = 3.8
    mats = [
        bank["cream_wall"],      # 0
        bank["trim_stone"],      # 1
        bank["roof_gym_silver"], # 2
        bank["glass_clear"],     # 3
        bank["alum_dark"],       # 4
        bank["int_maple"],       # 5
        bank["plinth_dark"],     # 6
        bank["steel_silver"],    # 7
        bank["sign_gold"],       # 8
    ]
    bm = bmesh.new()

    # Floor slab (indoor polished maple court inside!)
    ac.add_box(bm, x0, x1, y0, y1, -0.1, 0.16, mi=6)
    ac.add_box(bm, x0 + 0.6, x1 - 0.6, y0 + 0.6, y1 - 0.6, 0.16, 0.20, mi=5)

    # Solid impact-resistant lower walls (0..6.4m) + dark granite plinth + rhythmic pilasters + high clerestory glazing!
    wt = 0.36
    for side, wy, is_ns in (("S", y0, True), ("N", y1 - wt, True), ("W", x0, False), ("E", x1 - wt, False)):
        u0, u1 = (x0, x1) if is_ns else (y0, y1)
        ops = []
        if side in ("E", "S"):
            # Recessed glazed double entrance doors on East (courtyard) & South faces
            ops.append((0.5 * (u0 + u1) - 3.0, 0.5 * (u0 + u1) + 3.0, 0.2, 3.4, "door"))
        ac.add_punched_wall_segment(bm, u0, u1, wy, wy + wt, 0.0, 6.4, ops, is_ns, 0, 4, 3, mi_sill=1)
        # Base dark granite plinth strip
        if is_ns:
            ac.add_box(bm, u0, u1, wy - 0.08, wy + wt + 0.08, 0.0, 0.72, mi=6)
        else:
            ac.add_box(bm, wy - 0.08, wy + wt + 0.08, u0, u1, 0.0, 0.72, mi=6)
        # Upper clerestory translucent band (real window bays between columns!)
        n_b = 5
        bw = (u1 - u0) / n_b
        c_ops = [(u0 + i * bw + 0.55, u0 + (i + 1) * bw - 0.55, 6.7, 10.1, "win") for i in range(n_b)]
        ac.add_punched_wall_segment(bm, u0, u1, wy, wy + wt, 6.4, z_parapet, c_ops, is_ns, 0, 4, 3, mi_sill=1)
        # Structural exterior pilasters (stop cleanly flush under eave!)
        for i in range(n_b + 1):
            pu = u0 + i * bw
            if is_ns:
                ac.add_box(bm, pu - 0.32, pu + 0.32, wy - 0.22, wy + wt + 0.22, 0.0, z_parapet, mi=1)
            else:
                ac.add_box(bm, wy - 0.22, wy + wt + 0.22, pu - 0.32, pu + 0.32, 0.0, z_parapet, mi=1)

    # Flat East entrance lobby canopy
    cy_g = 0.5 * (y0 + y1)
    ac.add_box(bm, x1, x1 + 3.2, cy_g - 5.2, cy_g + 5.2, 4.15, 4.65, mi=0)
    ac.add_box(bm, x1, x1 + 3.3, cy_g - 5.3, cy_g + 5.3, 4.65, 4.82, mi=4)
    ac.add_box(bm, x1 + 2.5, x1 + 3.0, cy_g - 4.8, cy_g - 4.3, 0.0, 4.15, mi=1)
    ac.add_box(bm, x1 + 2.5, x1 + 3.0, cy_g + 4.3, cy_g + 4.8, 0.0, 4.15, mi=1)

    # Smooth 32-segment white/silver standing-seam arched barrel-vault roof w/ closed curved fascia rims (ZERO double-line notch!)
    segs = 32
    prev = None
    for i in range(segs + 1):
        t = i / segs
        yy = (y0 - 0.30) + t * ((y1 - y0) + 0.60)
        zz = (z_parapet + 0.16) + arch_h * math.sin(math.pi * t)
        v_w = bm.verts.new((x0 - 0.45, yy, zz))
        v_e = bm.verts.new((x1 + 0.45, yy, zz))
        v_wb = bm.verts.new((x0 - 0.45, yy, zz - 0.32))
        v_eb = bm.verts.new((x1 + 0.45, yy, zz - 0.32))
        if prev is not None:
            f_top = bm.faces.new([prev[0], prev[1], v_e, v_w])
            f_top.material_index = 2
            f_top.smooth = True
            f_bot = bm.faces.new([v_wb, v_eb, prev[3], prev[2]])
            f_bot.material_index = 7
            f_bot.smooth = True
            # Solid W & E curved fascia edge caps so roof shell reads watertight from oblique angles!
            f_fw = bm.faces.new([prev[2], v_wb, v_w, prev[0]])
            f_fw.material_index = 2
            f_fe = bm.faces.new([v_eb, prev[3], prev[1], v_e])
            f_fe.material_index = 2
        if i == 0:
            bm.faces.new([v_w, v_wb, v_eb, v_e]).material_index = 2
        elif i == segs:
            bm.faces.new([v_e, v_eb, v_wb, v_w]).material_index = 2
        prev = (v_w, v_e, v_wb, v_eb)
        # Seal W & E lunette ends cleanly with SOLID 0.36m thick gable walls flush up into roof shell!
        if i < segs:
            t_n = (i + 1) / segs
            yn = y0 + t_n * (y1 - y0)
            zn = (z_parapet + 0.16) + arch_h * math.sin(math.pi * t_n)
            ya_l = y0 + t * (y1 - y0)
            za_l = (z_parapet + 0.16) + arch_h * math.sin(math.pi * t)
            for gx0, gx1 in ((x0, x0 + 0.36), (x1 - 0.36, x1)):
                ac.add_box(bm, gx0, gx1, ya_l, yn, z_parapet - 0.08, max(z_parapet + 0.04, 0.5 * (za_l + zn) - 0.18), mi=0)

    # Exposed interior arched steel roof trusses (5 bays)
    for ti in range(1, 5):
        tx = x0 + (x1 - x0) * (ti / 5.0)
        ac.add_box(bm, tx - 0.14, tx + 0.14, y0 + 0.4, y1 - 0.4, z_parapet - 0.45, z_parapet - 0.15, mi=7)

    # Indoor basketball court hoops
    cx_g = 0.5 * (x0 + x1)
    for sgn in (-1.0, 1.0):
        hy = cy_g + sgn * 9.8
        ac.add_box(bm, cx_g - 0.12, cx_g + 0.12, hy - 0.12, hy + 0.12, 0.2, 3.3, mi=4)
        ac.add_box(bm, cx_g - 0.9, cx_g + 0.9, hy - sgn * 0.72, hy - sgn * 0.64, 2.9, 3.9, mi=3)

    ac.make_mesh_obj(bm, "West_Gymnasium_ClearSpan", mats, col, cast_shadow=True)


def main():
    bpy.ops.wm.open_mainfile(filepath=ac.BLEND_PATH)
    bank = ac.get_material_bank()
    n_q, showcase_cls = build_qiusuo_hall(bank)
    n_swse = build_sw_se_wings(bank)
    n_tc, n_dorms = build_twin_cloister_connector_shangde(bank)
    build_west_gymnasium(bank)
    bpy.ops.wm.save_as_mainfile(filepath=ac.BLEND_PATH, compress=True)
    print(f"REBUILD_02_DONE | classrooms={n_q + n_swse + n_tc} | dorms={n_dorms} | showcase_cls={showcase_cls}")


if __name__ == "__main__":
    main()
