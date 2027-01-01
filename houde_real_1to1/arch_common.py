"""
Shared architectural modeling engine for 江西省赣州市厚德外国语学校（兴国路校区）1:1 rebuild.

Ground-truth anchors:
- OpenStreetMap Way 973982278 (13-vertex campus boundary) & Ways 973975649..973975672
- ESRI World Imagery zoom-18 satellite verification (roof colors, courtyards, viaduct, courts)
- Confirmed official photos (houdeschool.cn) & Douyin gzhdwgy videos (兴国路8号, strictly excluding 香江路校区)
- Verified real classroom photos (classroom_xx_a.png / classroom_xx_b.png: off-white sliding whiteboards,
  centered ~86" interactive smartboard, sky-blue paired desks, linear LED batten lights, bronze window frames)
"""

import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.environ.get("HOUDE_BLEND_PATH", os.path.join(HERE, "houde_real_1to1.blend"))
TEX_DIR = os.environ.get("HOUDE_TEX_DIR", os.path.join(HERE, "textures_photo_match"))
PBR_DIR = os.environ.get("HOUDE_PBR_DIR", os.path.join(HERE, "textures_pbr"))

# ---------------------------------------------------------------------------
# Unified Site Z-Layers & Architectural Floor Datums (GB 50099 K-12 Standards)
# Generous >=3-4cm vertical separation between ground layers -> ZERO Z-fighting!
# ---------------------------------------------------------------------------
Z_WORLD_GROUND = -0.24
Z_CAMPUS_BASE = 0.00
Z_ROADS_PLAZAS = 0.06
Z_ROAD_SURFACE = 0.095
Z_TRACK = 0.13
Z_TURF_COURTS = 0.17
Z_COURT_LINES = 0.205

SLAB_T = 0.22
WALL_EXT = 0.24
WALL_INT = 0.18
CORRIDOR_W = 2.15
PARAPET_H = 1.12

# Shared vertical datum across all connected buildings & skybridges
FLOOR_Z = [0.0, 4.0, 7.8, 11.6, 15.4, 19.2]  # 1F=4.0m, 2F..5F=3.8m

# Exact 13-vertex OSM campus boundary (Way 973982278)
CAMPUS_BOUNDARY = [
    (-102.92, 184.57), (-50.06, 182.91), (-27.90, 187.23),
    (63.74, 53.14),    (72.33, 43.33),   (75.60, 19.07),
    (83.89, -39.13),   (98.15, -118.88), (90.62, -129.80),
    (-95.59, -132.25), (-102.86, -128.07), (-105.01, -122.12),
    (-102.92, 184.57),
]

# Exact OSM inner building footprints (verified within 1-3m of ESRI z18 satellite!)
OSM_QIUSUO = (-66.35, -17.10, -57.43, -43.85)       # 49.25m x 13.58m (4F hero hall w/ 1F portico + central arched loggia)
OSM_SW_WING = (-99.15, -54.35, -80.02, -66.27)      # 44.80m x 13.75m (4F 行知 wing)
OSM_SE_WING = (-27.32, 17.53, -80.35, -67.17)       # 44.85m x 13.18m (4F 至善 wing)
OSM_WEST_GYM = (-99.61, -73.07, -54.75, -30.24)     # 26.54m x 24.51m (Clear-span white/silver arched sports hall)
OSM_TWIN_W = (-85.90, -43.29, -18.35, -3.81)        # 42.61m x 14.54m (4F)
OSM_TWIN_E = (-36.96, 5.66, -18.20, -3.65)          # 42.62m x 14.55m (4F)
OSM_CLOISTER = (-101.77, 8.06, 4.33, 18.89)         # 109.83m x 14.56m (legacy bounding box)
# Exact stepped Elementary School (OSM Way 973975672 + user red outline)
ELEM_WEST = (-101.77, -91.20, 4.33, 18.89)
ELEM_MID = (-91.20, -19.14, 7.51, 18.89)
ELEM_EAST = (-19.14, 8.06, 4.33, 18.89)
OSM_CE_CONN = (8.17, 24.38, -26.09, 19.08)          # 16.21m x 45.17m (legacy bounding box)
# Exact L-shaped Steel-Sheet Badminton Hall (OSM Way 973975663, 0.24m clear of ELEM_EAST)
BADM_NORTH = (8.30, 18.83, -0.02, 19.08)
BADM_SOUTH = (8.30, 24.38, -26.09, -0.02)
OSM_SHANGDE = (-98.23, -83.70, 151.86, 179.37)      # 14.53m x 27.51m (4F NW hall facing basketball courts)

# East Complex (strictly inside exact NE/E OSM campus boundary Way 973982278!)
# East1: North modern wing (X=[3.51, 72.83], Y=[24.26, 46.74], beveled NE stays inside boundary!)
EAST1_WEST = (3.55, 34.40, 28.80, 39.95)
EAST1_MAIN = (34.40, 71.10, 24.30, 39.95)
EAST1_NORTH_LOBE = (47.00, 66.80, 39.95, 46.50)

# East2: Middle courtyard square (shallow matte sandy-beige open courtyard — NO glass skylight per satellite!)
EAST2_OUTER = (31.20, 77.60, -44.20, -0.60)
EAST2_EAST_EXT = (77.60, 81.10, -44.20, -30.60)
EAST2_INNER_COURT = (43.20, 66.40, -32.20, -12.60)

# East3: South modern hollow courtyard ring (OSM Way 973975661 S + Way 973975662 inner court)
EAST3_OUTER = (26.20, 83.40, -113.60, -70.60)
EAST3_INNER_COURT = (37.25, 73.00, -100.60, -83.20)

# Narrow west-edge open breezeways connecting East 1<->2 and East 2<->3 (satellite & banner_202504_a confirmed!)
SKYBRIDGE_E12 = (34.35, 38.80, -0.60, 24.30)
SKYBRIDGE_E23 = (31.70, 36.55, -70.60, -44.20)


# ---------------------------------------------------------------------------
# Basic Collection & Geometry Helpers
# ---------------------------------------------------------------------------
def get_or_reset_collection(name):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        return col
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def find_cn_font():
    for path in (
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\STZHONGS.TTF",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simkai.ttf",
    ):
        if os.path.exists(path):
            try:
                return bpy.data.fonts.load(path, check_existing=True)
            except Exception:
                pass
    return None


def make_text_obj(name, body, loc, size, extrude, mat, col, rot=(math.pi / 2.0, 0.0, 0.0), font=None, space_char=1.15):
    cd = bpy.data.curves.new(name=name + "_Data", type="FONT")
    cd.body = body
    cd.size = size
    cd.extrude = extrude
    cd.bevel_depth = min(0.015, extrude * 0.18)
    cd.align_x = "CENTER"
    cd.align_y = "CENTER"
    cd.space_character = space_char
    if font is not None:
        cd.font = font
    cd.materials.append(mat)
    obj = bpy.data.objects.new(name, cd)
    obj.location = Vector(loc)
    obj.rotation_euler = rot
    col.objects.link(obj)
    return obj


def _set_faces_mat(bm, verts, mi, smooth=False):
    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mi
            f.smooth = smooth


def add_box(bm, x0, x1, y0, y1, z0, z1, mi=0, smooth=False):
    xa, xb = (x0, x1) if x0 <= x1 else (x1, x0)
    ya, yb = (y0, y1) if y0 <= y1 else (y1, y0)
    za, zb = (z0, z1) if z0 <= z1 else (z1, z0)
    sx, sy, sz = xb - xa, yb - ya, zb - za
    if sx < 1e-4 or sy < 1e-4 or sz < 1e-4:
        return
    ret = bmesh.ops.create_cube(bm, size=1.0)
    mat = Matrix.Translation(((xa + xb) * 0.5, (ya + yb) * 0.5, (za + zb) * 0.5)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=ret["verts"])
    _set_faces_mat(bm, ret["verts"], mi, smooth=smooth)


def add_box_rot(bm, cx, cy, cz, sx, sy, sz, rot_z=0.0, mi=0, smooth=False):
    if sx < 1e-4 or sy < 1e-4 or sz < 1e-4:
        return
    ret = bmesh.ops.create_cube(bm, size=1.0)
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=ret["verts"])
    _set_faces_mat(bm, ret["verts"], mi, smooth=smooth)


def add_cyl(bm, cx, cy, z0, z1, r0, r1=None, segs=16, mi=0, smooth=True):
    if r1 is None:
        r1 = r0
    h = z1 - z0
    if abs(h) < 1e-4:
        return
    ret = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=h
    )
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, (z0 + z1) * 0.5)), verts=ret["verts"])
    _set_faces_mat(bm, ret["verts"], mi, smooth=smooth)


def add_poly_prism(bm, pts_2d, z0, z1, mi_side=0, mi_top=0):
    pts = list(pts_2d)
    if len(pts) >= 2 and abs(pts[0][0] - pts[-1][0]) < 1e-3 and abs(pts[0][1] - pts[-1][1]) < 1e-3:
        pts = pts[:-1]
    if len(pts) < 3:
        return
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if area < 0:
        pts.reverse()
    vb = [bm.verts.new((x, y, z0)) for x, y in pts]
    vt = [bm.verts.new((x, y, z1)) for x, y in pts]
    try:
        ft = bm.faces.new(vt)
        ft.material_index = mi_top
    except ValueError:
        pass
    try:
        fb = bm.faces.new(vb[::-1])
        fb.material_index = mi_side
    except ValueError:
        pass
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        try:
            fs = bm.faces.new([vb[i], vb[j], vt[j], vt[i]])
            fs.material_index = mi_side
        except ValueError:
            pass


def add_strip(bm, p0, p1, width, z0, z1, mi=0):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dy)
    if length < 1e-4:
        return
    nx, ny = -dy / length * (width * 0.5), dx / length * (width * 0.5)
    pts = [
        (p0[0] + nx, p0[1] + ny),
        (p1[0] + nx, p1[1] + ny),
        (p1[0] - nx, p1[1] - ny),
        (p0[0] - nx, p0[1] - ny),
    ]
    add_poly_prism(bm, pts, z0, z1, mi_side=mi, mi_top=mi)


def add_uv_quad(bm, uv_layer, p00, p10, p11, p01, mi=0, u_max=1.0, v_max=1.0):
    v0 = bm.verts.new(p00)
    v1 = bm.verts.new(p10)
    v2 = bm.verts.new(p11)
    v3 = bm.verts.new(p01)
    try:
        f = bm.faces.new([v0, v1, v2, v3])
        f.material_index = mi
        for loop, uv in zip(f.loops, [(0.0, 0.0), (u_max, 0.0), (u_max, v_max), (0.0, v_max)]):
            loop[uv_layer].uv = uv
    except ValueError:
        pass


def make_mesh_obj(bm, name, mats, col, cast_shadow=True, auto_smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if not auto_smooth:
        pass  # Keep per-face smooth flags written by add_cyl/add_box
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = cast_shadow
    col.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Dual PBR Material Library (Blender 5.2 Clean — No Legacy Warnings)
# ---------------------------------------------------------------------------
def pbr_mat(name, col_a, col_b=None, rough=0.58, metallic=0.0, coat=0.0, bump=0.006, noise_scale=18.0, emit_col=None, emit_str=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs and coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emit_col is not None and emit_str > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emit_col, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str

    if col_b is not None:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = noise_scale
        n.inputs["Detail"].default_value = 5.0
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position = 0.25
        r.color_ramp.elements[0].color = (*col_a, 1.0)
        r.color_ramp.elements[1].position = 0.78
        r.color_ramp.elements[1].color = (*col_b, 1.0)
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
        nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
        if bump > 0.0:
            b = nt.nodes.new("ShaderNodeBump")
            b.inputs["Strength"].default_value = 0.16
            b.inputs["Distance"].default_value = bump
            nt.links.new(n.outputs["Fac"], b.inputs["Height"])
            nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = (*col_a, 1.0)
    return mat


def glass_mat(name, tint=(0.68, 0.80, 0.88), alpha=0.26, rough=0.06, coat=0.85):
    """True transparent EEVEE 5.2 BLENDED architectural glass so interiors are visible inside."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = alpha
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = 0.10
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def image_mat(name, img_filename, fallback_col=(0.82, 0.82, 0.80), rough=0.48, repeat_scale=None, emit_str=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex_path = os.path.join(TEX_DIR, img_filename)
    if os.path.exists(tex_path):
        img = bpy.data.images.load(tex_path, check_existing=True)
        try:
            img.pack()
        except Exception:
            pass
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        if repeat_scale is not None:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (repeat_scale[0], repeat_scale[1], 1.0)
            nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
            nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if emit_str > 0.0 and "Emission Color" in bsdf.inputs:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emit_str
    else:
        bsdf.inputs["Base Color"].default_value = (*fallback_col, 1.0)
    return mat


def pbr_tex_mat(name, prefix, tint=(1.0, 1.0, 1.0), scale=0.22, rough_bias=0.0, normal_strength=0.65, macro_dirt=0.22, macro_scale=0.035, fallback_a=(0.75, 0.75, 0.74), fallback_b=(0.82, 0.82, 0.80), fallback_rough=0.65):
    """True seamless PBR material (Albedo + Roughness + Normal) via Object Box Projection
    + Object-space macro Noise dirt/weathering overlay to eliminate tiling repetition."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    p_alb = os.path.join(PBR_DIR, f"{prefix}_albedo.png")
    p_rgh = os.path.join(PBR_DIR, f"{prefix}_rough.png")
    p_nrm = os.path.join(PBR_DIR, f"{prefix}_normal.png")
    if not os.path.exists(p_alb):
        return pbr_mat(name, fallback_a, fallback_b, rough=fallback_rough)

    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    def _load_tex(path, colorspace="sRGB"):
        img = bpy.data.images.load(path, check_existing=True)
        try:
            img.colorspace_settings.name = colorspace
        except Exception:
            pass
        try:
            img.pack()
        except Exception:
            pass
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        t.projection = "BOX"
        t.projection_blend = 0.22
        t.extension = "REPEAT"
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t

    t_alb = _load_tex(p_alb, "sRGB")
    # Tint multiplier so one PBR base set can serve cream stucco / off-white / dark roof cleanly
    mix_tint = nt.nodes.new("ShaderNodeMix")
    mix_tint.data_type = "RGBA"
    mix_tint.blend_type = "MULTIPLY"
    mix_tint.inputs["Factor"].default_value = 1.0
    mix_tint.inputs["B"].default_value = (*tint, 1.0)
    nt.links.new(t_alb.outputs["Color"], mix_tint.inputs["A"])

    # Object-space macro weathering/dirt overlay (breaks all aerial tile repetition!)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = macro_scale
    n_macro.inputs["Detail"].default_value = 5.0
    n_macro.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    ramp_m = nt.nodes.new("ShaderNodeValToRGB")
    ramp_m.color_ramp.elements[0].position = 0.28
    ramp_m.color_ramp.elements[0].color = (0.74, 0.73, 0.70, 1.0)
    ramp_m.color_ramp.elements[1].position = 0.76
    ramp_m.color_ramp.elements[1].color = (1.04, 1.03, 1.01, 1.0)
    nt.links.new(n_macro.outputs["Fac"], ramp_m.inputs["Fac"])

    mix_macro = nt.nodes.new("ShaderNodeMix")
    mix_macro.data_type = "RGBA"
    mix_macro.blend_type = "MULTIPLY"
    mix_macro.inputs["Factor"].default_value = macro_dirt
    nt.links.new(mix_tint.outputs["Result"], mix_macro.inputs["A"])
    nt.links.new(ramp_m.outputs["Color"], mix_macro.inputs["B"])
    nt.links.new(mix_macro.outputs["Result"], bsdf.inputs["Base Color"])

    if os.path.exists(p_rgh):
        t_rgh = _load_tex(p_rgh, "Non-Color")
        if abs(rough_bias) > 1e-4:
            m_add = nt.nodes.new("ShaderNodeMath")
            m_add.operation = "ADD"
            m_add.use_clamp = True
            m_add.inputs[1].default_value = rough_bias
            nt.links.new(t_rgh.outputs["Color"], m_add.inputs[0])
            nt.links.new(m_add.outputs["Value"], bsdf.inputs["Roughness"])
        else:
            nt.links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = fallback_rough

    if os.path.exists(p_nrm) and normal_strength > 0.0:
        t_nrm = _load_tex(p_nrm, "Non-Color")
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(t_nrm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def leaf_card_mat(name, filename, tint=(1.0, 1.0, 1.0), rough=0.58, fallback_col=(0.12, 0.32, 0.09)):
    """Alpha-masked botanical leaf-card shader (DITHERED cutout in EEVEE 5.2 + crisp alpha in Cycles)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.12
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex_path = os.path.join(PBR_DIR, filename)
    if os.path.exists(tex_path):
        img = bpy.data.images.load(tex_path, check_existing=True)
        try:
            img.pack()
        except Exception:
            pass
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.extension = "CLIP"
        mix_t = nt.nodes.new("ShaderNodeMix")
        mix_t.data_type = "RGBA"
        mix_t.blend_type = "MULTIPLY"
        mix_t.inputs["Factor"].default_value = 1.0
        mix_t.inputs["B"].default_value = (*tint, 1.0)
        nt.links.new(tex.outputs["Color"], mix_t.inputs["A"])
        nt.links.new(mix_t.outputs["Result"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    else:
        bsdf.inputs["Base Color"].default_value = (*fallback_col, 1.0)
    return mat


def get_material_bank():
    """Returns a cached dict of all dual-era exterior, roof, interior, glass & seamless PBR materials."""
    return {
        # Historic Cream Stucco Zone (Qiusuo, SW/SE Wings, Twin Wings) - Seamless PBR
        "cream_wall": pbr_tex_mat("Arch_Historic_CreamStucco", "stucco_stone", tint=(1.02, 0.99, 0.91), scale=0.26, rough_bias=0.04, normal_strength=0.55, macro_dirt=0.24, fallback_a=(0.86, 0.84, 0.78), fallback_b=(0.92, 0.90, 0.84), fallback_rough=0.66),
        "trim_stone": pbr_tex_mat("Arch_Trim_WarmStone", "granite_paver", tint=(0.92, 0.90, 0.86), scale=0.35, rough_bias=-0.04, normal_strength=0.45, macro_dirt=0.16, fallback_a=(0.64, 0.62, 0.58), fallback_b=(0.74, 0.72, 0.68), fallback_rough=0.58),
        "plinth_dark": pbr_mat("Arch_Plinth_DarkGranite", (0.18, 0.16, 0.17), (0.26, 0.23, 0.24), rough=0.62),
        "tan_masonry": pbr_mat("Arch_Planter_TanStone", (0.58, 0.50, 0.40), (0.69, 0.60, 0.49), rough=0.78, noise_scale=28.0),
        # Modern East Off-White Stone-Paint Zone (East 1/2/3, Shangde) - Seamless PBR
        "east_white": pbr_tex_mat("Arch_East_WhiteStonePaint", "stucco_stone", tint=(1.06, 1.07, 1.06), scale=0.30, rough_bias=-0.06, normal_strength=0.45, macro_dirt=0.18, fallback_a=(0.90, 0.91, 0.90), fallback_b=(0.95, 0.95, 0.94), fallback_rough=0.52),
        "charcoal": pbr_mat("Arch_DarkCharcoal_Spandrel", (0.15, 0.16, 0.18), (0.20, 0.22, 0.24), rough=0.45, metallic=0.25),
        "alum_bronze": pbr_mat("Arch_WindowFrame_Bronze", (0.22, 0.17, 0.13), None, rough=0.35, metallic=0.78),
        "alum_dark": pbr_mat("Arch_Metal_DarkRail", (0.12, 0.13, 0.15), None, rough=0.34, metallic=0.82),
        "steel_silver": pbr_mat("Arch_Metal_Stainless", (0.74, 0.76, 0.79), None, rough=0.22, metallic=0.92),
        # Transparent Glazing (BLENDED so classroom & corridor interiors are clearly visible!)
        "glass_clear": glass_mat("Arch_Glass_ClearWindow", tint=(0.62, 0.76, 0.84), alpha=0.16, rough=0.05),
        "glass_dark": glass_mat("Arch_Glass_TintedPenthouse", tint=(0.20, 0.30, 0.38), alpha=0.48, rough=0.06),
        "glass_red": glass_mat("Arch_Glass_RainbowRed", tint=(0.86, 0.10, 0.10), alpha=0.78, rough=0.14),
        "glass_yellow": glass_mat("Arch_Glass_RainbowYellow", tint=(0.98, 0.72, 0.06), alpha=0.78, rough=0.14),
        "glass_green": glass_mat("Arch_Glass_RainbowGreen", tint=(0.14, 0.76, 0.20), alpha=0.78, rough=0.14),
        "glass_teal": glass_mat("Arch_Glass_RainbowTeal", tint=(0.06, 0.62, 0.72), alpha=0.78, rough=0.14),
        # Satellite-Verified Roof Palette
        "roof_dark": pbr_tex_mat("Arch_Roof_WeatheredConcrete", "roof_concrete", tint=(0.54, 0.52, 0.50), scale=0.14, rough_bias=0.06, normal_strength=0.60, macro_dirt=0.30, fallback_a=(0.29, 0.27, 0.25), fallback_b=(0.37, 0.35, 0.33), fallback_rough=0.82),
        "roof_cream": pbr_tex_mat("Arch_Roof_CloisterCream", "roof_concrete", tint=(1.18, 1.13, 1.02), scale=0.16, rough_bias=-0.04, normal_strength=0.45, macro_dirt=0.22, fallback_a=(0.82, 0.78, 0.68), fallback_b=(0.88, 0.84, 0.75), fallback_rough=0.68),
        "roof_beige": pbr_tex_mat("Arch_Roof_EastBeige", "roof_concrete", tint=(1.04, 0.94, 0.78), scale=0.14, rough_bias=0.02, normal_strength=0.55, macro_dirt=0.26, fallback_a=(0.64, 0.56, 0.44), fallback_b=(0.74, 0.66, 0.52), fallback_rough=0.78),
        "roof_blue_metal": pbr_mat("Arch_Roof_CeruleanMetal", (0.14, 0.45, 0.78), (0.20, 0.54, 0.86), rough=0.38, metallic=0.45, noise_scale=22.0),
        "roof_gym_silver": pbr_mat("Arch_Roof_GymSilverWhite", (0.76, 0.79, 0.82), (0.86, 0.88, 0.90), rough=0.34, metallic=0.52, noise_scale=20.0),
        # Accent Architectural Fins & Signage Solids
        "fin_lime": pbr_mat("Arch_Fin_LimeGreen", (0.24, 0.68, 0.22), None, rough=0.34, coat=0.35),
        "fin_yellow": pbr_mat("Arch_Fin_SunYellow", (0.94, 0.74, 0.14), None, rough=0.34, coat=0.35),
        "fin_red": pbr_mat("Arch_Fin_CrimsonRed", (0.78, 0.14, 0.13), None, rough=0.34, coat=0.35),
        "fin_cyan": pbr_mat("Arch_Fin_CyanTeal", (0.12, 0.58, 0.72), None, rough=0.34, coat=0.35),
        "sign_red": pbr_mat("Arch_Sign_Red3D", (0.62, 0.05, 0.05), None, rough=0.34, metallic=0.10),
        "sign_gold": pbr_mat("Arch_Sign_Gold3D", (0.86, 0.68, 0.20), None, rough=0.25, metallic=0.86),
        "ac_white": pbr_mat("Arch_AC_CondenserWhite", (0.86, 0.86, 0.85), None, rough=0.44),
        # Ground & Courtyard Materials - Seamless PBR + Macro Weathering
        "granite_light": pbr_tex_mat("Arch_Ground_LightGranite", "granite_paver", tint=(0.94, 0.95, 0.96), scale=0.28, rough_bias=0.0, normal_strength=0.68, macro_dirt=0.24, macro_scale=0.025, fallback_a=(0.62, 0.63, 0.64), fallback_b=(0.71, 0.72, 0.73), fallback_rough=0.58),
        "concrete_plaza": pbr_tex_mat("Arch_Ground_ConcretePlaza", "roof_concrete", tint=(0.86, 0.87, 0.89), scale=0.16, rough_bias=0.02, normal_strength=0.52, macro_dirt=0.28, macro_scale=0.022, fallback_a=(0.52, 0.53, 0.54), fallback_b=(0.61, 0.62, 0.63), fallback_rough=0.72),
        "asphalt_pbr": pbr_tex_mat("Arch_Road_AsphaltPBR", "asphalt", tint=(1.0, 1.0, 1.0), scale=0.26, rough_bias=0.0, normal_strength=0.75, macro_dirt=0.26, macro_scale=0.03, fallback_a=(0.14, 0.145, 0.155), fallback_b=(0.20, 0.205, 0.215), fallback_rough=0.76),
        "track_pbr": pbr_tex_mat("Arch_Track_RubberPBR", "rubber_track", tint=(1.0, 1.0, 1.0), scale=0.32, rough_bias=0.0, normal_strength=0.65, macro_dirt=0.18, macro_scale=0.025, fallback_a=(0.45, 0.16, 0.11), fallback_b=(0.52, 0.20, 0.14), fallback_rough=0.80),
        "slate_paving": image_mat("Arch_Plaza_BlueSlateTex", "tex_blue_slate_paving.png", fallback_col=(0.28, 0.31, 0.35), rough=0.46),
        "lawn": pbr_tex_mat("Arch_Ground_Lawn", "grass_turf", tint=(1.0, 1.0, 1.0), scale=0.22, rough_bias=0.02, normal_strength=0.65, macro_dirt=0.26, macro_scale=0.025, fallback_a=(0.14, 0.34, 0.11), fallback_b=(0.22, 0.44, 0.15), fallback_rough=0.88),
        "brick_dark": pbr_mat("Arch_Planter_DarkBrick", (0.24, 0.23, 0.24), (0.31, 0.30, 0.31), rough=0.78, noise_scale=30.0),
        # Interior Classroom & Corridor Materials (calibrated to classroom_xx_a.png & xx_b.png!)
        "int_tile": pbr_mat("Arch_Int_IvoryTile", (0.78, 0.74, 0.67), (0.85, 0.81, 0.74), rough=0.28, coat=0.45, noise_scale=28.0),
        "int_wall": pbr_mat("Arch_Int_WhiteWall", (0.91, 0.90, 0.88), (0.94, 0.93, 0.91), rough=0.72),
        "int_ceiling": pbr_mat("Arch_Int_CeilingWhite", (0.94, 0.94, 0.93), None, rough=0.80),
        "int_led": pbr_mat("Arch_Int_LEDTube", (1.0, 0.99, 0.96), None, rough=0.18, emit_col=(1.0, 0.97, 0.90), emit_str=4.8),
        "int_whiteboard": pbr_mat("Arch_Int_SlidingWhiteboard", (0.92, 0.92, 0.89), None, rough=0.22, coat=0.35),
        "int_board_frame": pbr_mat("Arch_Int_AlumFrame", (0.76, 0.74, 0.70), None, rough=0.28, metallic=0.82),
        "int_desk_blue": pbr_mat("Arch_Int_DeskSkyBlue", (0.22, 0.56, 0.82), None, rough=0.36, coat=0.20),
        "int_desk_frame": pbr_mat("Arch_Int_DeskSilverFrame", (0.64, 0.66, 0.69), None, rough=0.38, metallic=0.78),
        "int_wood_door": pbr_mat("Arch_Int_WarmWood", (0.48, 0.30, 0.16), (0.56, 0.36, 0.20), rough=0.50, noise_scale=20.0),
        "int_maple": pbr_mat("Arch_Int_GymMaple", (0.72, 0.52, 0.28), (0.80, 0.60, 0.34), rough=0.32, coat=0.55, noise_scale=16.0),
        "int_curtain": pbr_mat("Arch_Int_TaupeCurtain", (0.66, 0.64, 0.60), None, rough=0.88),
        "int_smartboard": image_mat("Arch_Int_SmartboardTex", "tex_classroom_smartboard.png", fallback_col=(0.14, 0.36, 0.62), rough=0.18, emit_str=0.85),
        "int_rear_board": image_mat("Arch_Int_RearBoardTex", "tex_classroom_rear_board.png", fallback_col=(0.16, 0.30, 0.22), rough=0.68),
        "int_motto": image_mat("Arch_Int_ClassroomMottoTex", "tex_classroom_motto.png", fallback_col=(0.94, 0.93, 0.91), rough=0.62),
        "int_doorplate": image_mat("Arch_Int_DoorplateTex", "tex_class_doorplate.png", fallback_col=(0.10, 0.34, 0.58), rough=0.36),
        # Exterior Signage Textures
        "tex_motto_sw": image_mat("Arch_Tex_MottoSW", "tex_motto_sw.png", fallback_col=(0.90, 0.88, 0.83), rough=0.58),
        "tex_motto_se": image_mat("Arch_Tex_MottoSE", "tex_motto_se.png", fallback_col=(0.90, 0.88, 0.83), rough=0.58),
        "tex_qiusuo_qiu": image_mat("Arch_Tex_Qiu", "tex_qiusuo_qiu.png", fallback_col=(0.90, 0.88, 0.83), rough=0.56),
        "tex_qiusuo_suo": image_mat("Arch_Tex_Suo", "tex_qiusuo_suo.png", fallback_col=(0.90, 0.88, 0.83), rough=0.56),
        "tex_qiusuo_lou": image_mat("Arch_Tex_Lou", "tex_qiusuo_lou.png", fallback_col=(0.90, 0.88, 0.83), rough=0.56),
        "tex_qiusuo_led": image_mat("Arch_Tex_QiusuoLED", "tex_qiusuo_led.png", fallback_col=(0.18, 0.04, 0.04), rough=0.25, emit_str=1.6),
        "tex_culture_wall": image_mat("Arch_Tex_EastCultureWall", "tex_east1_culture_wall.png", fallback_col=(0.90, 0.88, 0.84), rough=0.46),
        "tex_board_green": image_mat("Arch_Tex_BoardGreen", "tex_board_green.png", fallback_col=(0.20, 0.54, 0.28), rough=0.46),
        "tex_board_yellow": image_mat("Arch_Tex_BoardYellow", "tex_board_yellow.png", fallback_col=(0.88, 0.66, 0.16), rough=0.46),
        # P0 Campus Identity & Micro-Prop Signage Textures
        "tex_motto_wall_main": image_mat("Arch_Tex_MottoWallMain", "tex_motto_wall_main.png", fallback_col=(0.92, 0.90, 0.85), rough=0.48),
        "tex_slogan_citizen": image_mat("Arch_Tex_SloganCitizen", "tex_slogan_citizen.png", fallback_col=(0.62, 0.09, 0.10), rough=0.44),
        "tex_slogan_happiness": image_mat("Arch_Tex_SloganHappiness", "tex_slogan_happiness.png", fallback_col=(0.08, 0.29, 0.54), rough=0.44),
        "tex_class_culture_wall": image_mat("Arch_Tex_ClassCultureWall", "tex_class_culture_wall.png", fallback_col=(0.94, 0.95, 0.93), rough=0.46),
        "tex_div_highschool": image_mat("Arch_Tex_DivHighSchool", "tex_div_highschool.png", fallback_col=(0.64, 0.10, 0.10), rough=0.38),
        "tex_div_international": image_mat("Arch_Tex_DivInternational", "tex_div_international.png", fallback_col=(0.08, 0.30, 0.56), rough=0.38),
        "tex_div_primary": image_mat("Arch_Tex_DivPrimary", "tex_div_primary.png", fallback_col=(0.12, 0.48, 0.26), rough=0.38),
        "tex_div_junior": image_mat("Arch_Tex_DivJunior", "tex_div_junior.png", fallback_col=(0.72, 0.44, 0.08), rough=0.38),
        # P0 Courtyard Blue Dado & Classroom Micro-Prop Solids
        "courtyard_blue_dado": pbr_mat("Arch_Courtyard_BlueDado", (0.14, 0.36, 0.64), (0.18, 0.42, 0.70), rough=0.42, coat=0.25),
        "bin_green": pbr_mat("Arch_Prop_TrashBinGreen", (0.14, 0.48, 0.24), None, rough=0.44),
        "bin_grey": pbr_mat("Arch_Prop_TrashBinGrey", (0.34, 0.36, 0.38), None, rough=0.46),
        "pot_terracotta": pbr_mat("Arch_Prop_PotTerracotta", (0.60, 0.28, 0.16), None, rough=0.74),
        "soil_dark": pbr_mat("Arch_Prop_SoilDark", (0.14, 0.10, 0.07), None, rough=0.92),
        # Foliage & Props - Seamless Bark PBR + Alpha-Cutout Botanical Leaf Cards
        "bark": pbr_tex_mat("Arch_Tree_Bark", "bark_camphor", tint=(1.0, 1.0, 1.0), scale=0.65, rough_bias=0.02, normal_strength=0.85, macro_dirt=0.18, fallback_a=(0.20, 0.15, 0.10), fallback_b=(0.30, 0.22, 0.15), fallback_rough=0.88),
        "leaf_dark": pbr_mat("Arch_Tree_LeafDark", (0.08, 0.25, 0.07), (0.15, 0.36, 0.11), rough=0.74, bump=0.014),
        "leaf_bright": pbr_mat("Arch_Tree_LeafBright", (0.15, 0.38, 0.11), (0.26, 0.50, 0.16), rough=0.70, bump=0.014),
        "photinia": pbr_mat("Arch_Shrub_Photinia", (0.38, 0.11, 0.13), (0.50, 0.16, 0.17), rough=0.78, bump=0.014),
        "leaf_card_camphor": leaf_card_mat("Arch_Tree_LeafCardCamphor", "leaf_camphor_rgba.png", tint=(0.90, 0.96, 0.88), rough=0.58, fallback_col=(0.09, 0.27, 0.08)),
        "leaf_card_bright": leaf_card_mat("Arch_Tree_LeafCardBright", "leaf_camphor_rgba.png", tint=(1.12, 1.16, 0.96), rough=0.54, fallback_col=(0.15, 0.38, 0.11)),
        "leaf_card_photinia": leaf_card_mat("Arch_Shrub_LeafCardPhotinia", "leaf_photinia_rgba.png", tint=(1.02, 0.96, 0.94), rough=0.58, fallback_col=(0.40, 0.12, 0.13)),
        "bench_wood": pbr_mat("Arch_Prop_BenchWood", (0.44, 0.26, 0.13), None, rough=0.52),
        "bench_blue": pbr_mat("Arch_Prop_BenchBlue", (0.10, 0.34, 0.72), None, rough=0.40),
        "bus_yellow": pbr_mat("Arch_Prop_SchoolBusYellow", (0.94, 0.72, 0.10), None, rough=0.30, coat=0.55),
        "tt_blue": pbr_mat("Arch_Prop_PingPongBlue", (0.09, 0.34, 0.66), None, rough=0.36),
        "tt_orange": pbr_mat("Arch_Prop_PingPongOrange", (0.88, 0.44, 0.12), None, rough=0.40),
        # Factory Steel Badminton Hall & Student Dormitory Materials
        "steel_sheet_wall": pbr_mat("Arch_Factory_SteelWall", (0.78, 0.81, 0.85), (0.85, 0.87, 0.90), rough=0.40, metallic=0.45, noise_scale=30.0),
        "badminton_green": pbr_mat("Arch_Sport_BadmintonGreen", (0.09, 0.44, 0.28), (0.12, 0.50, 0.33), rough=0.48, noise_scale=20.0),
        "badminton_line": pbr_mat("Arch_Sport_BadmintonLine", (0.94, 0.94, 0.92), None, rough=0.45),
        "badminton_net": glass_mat("Arch_Sport_BadmintonNet", tint=(0.90, 0.92, 0.94), alpha=0.22, rough=0.60, coat=0.0),
        "dorm_bed_white": pbr_mat("Arch_Dorm_BedWhite", (0.93, 0.92, 0.90), None, rough=0.82),
        "dorm_bed_blue": pbr_mat("Arch_Dorm_QuiltBlue", (0.26, 0.48, 0.76), None, rough=0.84),
        # Interior Restroom, Teacher Office, Cafeteria & Gate Materials
        "ceramic_white": pbr_mat("Arch_Int_CeramicWhite", (0.95, 0.96, 0.97), None, rough=0.14, coat=0.75),
        "restroom_tile": pbr_mat("Arch_Int_RestroomTile", (0.68, 0.70, 0.72), (0.76, 0.78, 0.80), rough=0.42, noise_scale=32.0),
        "stall_blue": pbr_mat("Arch_Int_StallBlue", (0.44, 0.60, 0.74), None, rough=0.35),
        "mirror_glass": pbr_mat("Arch_Int_Mirror", (0.86, 0.90, 0.93), None, rough=0.04, metallic=0.96),
        "office_desk": pbr_mat("Arch_Int_OfficeDesk", (0.76, 0.64, 0.48), None, rough=0.38),
        "office_cabinet": pbr_mat("Arch_Int_FileCabinet", (0.74, 0.76, 0.78), None, rough=0.36, metallic=0.42),
        "sofa_fabric": pbr_mat("Arch_Int_SofaNavy", (0.18, 0.24, 0.34), None, rough=0.88),
        "water_blue": glass_mat("Arch_Int_WaterJugBlue", tint=(0.18, 0.56, 0.92), alpha=0.52, rough=0.12),
        "sign_pink": pbr_mat("Arch_Sign_Pink", (0.84, 0.28, 0.48), None, rough=0.36),
        "caf_counter_orange": pbr_mat("Arch_Caf_Orange", (0.90, 0.48, 0.14), None, rough=0.34),
        "caf_sneeze_glass": glass_mat("Arch_Caf_SneezeGlass", tint=(0.82, 0.90, 0.94), alpha=0.18, rough=0.05),
        "barrier_yellow": pbr_mat("Arch_Gate_Yellow", (0.94, 0.74, 0.08), None, rough=0.38),
    }


# ---------------------------------------------------------------------------
# True Punched-Wall Architectural Segment Helpers
# ---------------------------------------------------------------------------
def add_punched_wall_segment(bm, u0, u1, c_in, c_out, z0, z1, openings, is_ns, mi_wall, mi_frame, mi_glass, mi_sill=None, add_curtain_mi=None, uv_layer=None):
    """
    Build a real-thickness wall (c_in..c_out) along axis u (X if is_ns else Y)
    with ACTUAL through-openings for windows/doors — never flat stickers!
    openings: list of (oa, ob, oz0, oz1, kind) where kind in ('win', 'door', 'open').
    """
    def box_uv(ua, ub, za, zb, ca=c_in, cb=c_out, mi=mi_wall):
        if is_ns:
            add_box(bm, ua, ub, ca, cb, za, zb, mi=mi)
        else:
            add_box(bm, ca, cb, ua, ub, za, zb, mi=mi)

    # Sort openings non-overlapping along u
    ops = sorted(openings, key=lambda t: t[0])
    cursor = u0
    cm = 0.5 * (c_in + c_out)
    for oa, ob, oz0, oz1, kind in ops:
        oa = max(u0, oa)
        ob = min(u1, ob)
        if ob <= oa + 0.05:
            continue
        if oa > cursor + 0.02:
            box_uv(cursor, oa, z0, z1)
        # Solid wall below opening (spandrel)
        if oz0 > z0 + 0.02:
            box_uv(oa, ob, z0, oz0)
        # Solid wall above opening (lintel)
        if oz1 < z1 - 0.02:
            box_uv(oa, ob, oz1, z1)

        if kind == "win":
            # Sill & drip ledge
            if mi_sill is not None:
                box_uv(oa - 0.04, ob + 0.04, oz0 - 0.06, oz0 + 0.03, min(c_in, c_out) - 0.03, max(c_in, c_out) + 0.03, mi=mi_sill)
            # Outer perimeter bronze/dark frame
            box_uv(oa, oa + 0.06, oz0, oz1, cm - 0.05, cm + 0.05, mi=mi_frame)
            box_uv(ob - 0.06, ob, oz0, oz1, cm - 0.05, cm + 0.05, mi=mi_frame)
            box_uv(oa, ob, oz0, oz0 + 0.06, cm - 0.05, cm + 0.05, mi=mi_frame)
            box_uv(oa, ob, oz1 - 0.06, oz1, cm - 0.05, cm + 0.05, mi=mi_frame)
            # Transom bar (upper 28%) + vertical mullions
            zt = oz0 + (oz1 - oz0) * 0.72
            box_uv(oa, ob, zt - 0.03, zt + 0.03, cm - 0.045, cm + 0.045, mi=mi_frame)
            span = ob - oa
            n_panes = 3 if span >= 2.2 else 2
            for k in range(1, n_panes):
                xm = oa + span * (k / n_panes)
                box_uv(xm - 0.028, xm + 0.028, oz0, oz1, cm - 0.045, cm + 0.045, mi=mi_frame)
            # Thin transparent BLENDED glass sheet in center of opening!
            box_uv(oa + 0.04, ob - 0.04, oz0 + 0.04, oz1 - 0.04, cm - 0.012, cm + 0.012, mi=mi_glass)
            # Subtle indoor taupe curtain drapes flanking window edges
            if add_curtain_mi is not None and span >= 1.6:
                cw = min(0.28, span * 0.12)
                c_side = c_in + (0.09 if c_out > c_in else -0.09)
                ca0, ca1 = min(c_in, c_side), max(c_in, c_side)
                box_uv(oa + 0.04, oa + 0.04 + cw, oz0 + 0.02, oz1 - 0.04, ca0, ca1, mi=add_curtain_mi)
                box_uv(ob - 0.04 - cw, ob - 0.04, oz0 + 0.02, oz1 - 0.04, ca0, ca1, mi=add_curtain_mi)

        elif kind == "door":
            # Frame + wood door leaf + glazed upper transom window
            z_leaf = min(oz1 - 0.45, oz0 + 2.15)
            box_uv(oa, oa + 0.06, oz0, oz1, cm - 0.06, cm + 0.06, mi=mi_frame)
            box_uv(ob - 0.06, ob, oz0, oz1, cm - 0.06, cm + 0.06, mi=mi_frame)
            box_uv(oa, ob, z_leaf - 0.04, z_leaf + 0.04, cm - 0.06, cm + 0.06, mi=mi_frame)
            box_uv(oa, ob, oz1 - 0.06, oz1, cm - 0.06, cm + 0.06, mi=mi_frame)
            # Solid wood door panel + brushed lever handle + blue class doorplate
            box_uv(oa + 0.05, ob - 0.05, oz0 + 0.02, z_leaf - 0.02, cm - 0.03, cm + 0.03, mi=mi_sill if mi_sill is not None else mi_frame)
            box_uv(ob - 0.18, ob - 0.09, oz0 + 0.96, oz0 + 1.02, min(c_in, c_out) - 0.04, max(c_in, c_out) + 0.04, mi=mi_frame)
            # Transom glass
            if oz1 > z_leaf + 0.12:
                box_uv(oa + 0.05, ob - 0.05, z_leaf + 0.04, oz1 - 0.05, cm - 0.012, cm + 0.012, mi=mi_glass)

        elif kind == "open":
            # True unobstructed floor-to-lintel walk-through archway w/ slim trim jambs/header only!
            box_uv(oa, oa + 0.08, oz0, oz1, min(c_in, c_out) - 0.02, max(c_in, c_out) + 0.02, mi=mi_frame)
            box_uv(ob - 0.08, ob, oz0, oz1, min(c_in, c_out) - 0.02, max(c_in, c_out) + 0.02, mi=mi_frame)
            box_uv(oa, ob, oz1 - 0.08, oz1, min(c_in, c_out) - 0.02, max(c_in, c_out) + 0.02, mi=mi_frame)

        cursor = ob
    if cursor < u1 - 0.02:
        box_uv(cursor, u1, z0, z1)


def add_vertical_picket_railing(bm, p0, p1, z_base, height=1.12, step=0.28, mi=0):
    """Sleek tubular dark-charcoal vertical-picket guardrail matching official_banner_202504_a.jpg."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dy)
    if length < 0.25:
        return
    # Top & bottom horizontal rails
    add_strip(bm, p0, p1, 0.065, z_base + height - 0.055, z_base + height, mi=mi)
    add_strip(bm, p0, p1, 0.050, z_base + 0.10, z_base + 0.145, mi=mi)
    # Pickets
    n = max(2, int(length / step))
    for i in range(n + 1):
        t = i / n
        px, py = p0[0] + dx * t, p0[1] + dy * t
        r = 0.028 if (i == 0 or i == n or i % 10 == 0) else 0.013
        add_box(bm, px - r, px + r, py - r, py + r, z_base + 0.10, z_base + height - 0.03, mi=mi)


def add_ac_unit_with_cage(bm, x0, x1, y0, y1, z0, z1, mi_ac, mi_cage, face_dir="S"):
    """Adds an outdoor split AC condenser wrapped in a realistic louvered steel protective cage (空调外机防护网)."""
    add_box(bm, x0, x1, y0, y1, z0, z1, mi=mi_ac)
    # Outer protective cage frame slightly proud of condenser
    pad = 0.045
    cx0, cx1 = x0 - pad, x1 + pad
    cy0, cy1 = y0 - pad, y1 + pad
    cz0, cz1 = z0 - 0.03, z1 + 0.04
    t = 0.022
    # Corner posts & top/bottom perimeter rails
    for px in (cx0, cx1 - t):
        for py in (cy0, cy1 - t):
            add_box(bm, px, px + t, py, py + t, cz0, cz1, mi=mi_cage)
    for pz in (cz0, cz1 - t):
        add_box(bm, cx0, cx1, cy0, cy0 + t, pz, pz + t, mi=mi_cage)
        add_box(bm, cx0, cx1, cy1 - t, cy1, pz, pz + t, mi=mi_cage)
        add_box(bm, cx0, cx0 + t, cy0, cy1, pz, pz + t, mi=mi_cage)
        add_box(bm, cx1 - t, cx1, cy0, cy1, pz, pz + t, mi=mi_cage)
    # Front & side louver bars (protective mesh grille)
    n_slats = 5
    for k in range(1, n_slats):
        sz = cz0 + (cz1 - cz0) * (k / float(n_slats))
        if face_dir in ("S", "N"):
            fy = cy0 if face_dir == "S" else (cy1 - t)
            add_box(bm, cx0, cx1, fy, fy + t, sz - 0.01, sz + 0.01, mi=mi_cage)
        else:
            fx = cx0 if face_dir == "W" else (cx1 - t)
            add_box(bm, fx, fx + t, cy0, cy1, sz - 0.01, sz + 0.01, mi=mi_cage)
    # Vertical center mesh bars
    if face_dir in ("S", "N"):
        fy = cy0 if face_dir == "S" else (cy1 - t)
        for frac in (0.25, 0.50, 0.75):
            bx = cx0 + (cx1 - cx0) * frac
            add_box(bm, bx - 0.01, bx + 0.01, fy, fy + t, cz0, cz1, mi=mi_cage)
    else:
        fx = cx0 if face_dir == "W" else (cx1 - t)
        for frac in (0.25, 0.50, 0.75):
            by = cy0 + (cy1 - cy0) * frac
            add_box(bm, fx, fx + t, by - 0.01, by + 0.01, cz0, cz1, mi=mi_cage)


# ---------------------------------------------------------------------------
# Instanced Shared-Mesh Classroom Interior Kit (classroom_xx_a.png verified!)
# ---------------------------------------------------------------------------
def get_or_build_classroom_mesh(bank, length_x=8.4, depth_y=6.8, height_z=3.55):
    """
    Create ONE shared reusable classroom interior mesh oriented with:
      - Front teaching wall at x = -length_x/2 (whiteboard + 86" smartboard + motto + podium)
      - Rear bulletin wall at x = +length_x/2 (decorated class bulletin + cubby lockers + trash bins + plants)
      - Exterior window side at y = +depth_y/2, corridor side at y = -depth_y/2
      - Floor at local z = 0.0, ceiling underside at z = height_z
    Instancing this single mesh across 80-165 classrooms adds ~0.3 MB compressed!
    """
    mesh_name = "Arch_Shared_Classroom_Fitout_Mesh"
    if mesh_name in bpy.data.meshes:
        return bpy.data.meshes[mesh_name]

    mats = [
        bank["int_tile"],        # 0
        bank["int_whiteboard"],  # 1
        bank["int_board_frame"], # 2
        bank["int_smartboard"],  # 3
        bank["int_rear_board"],  # 4
        bank["int_motto"],       # 5
        bank["int_desk_blue"],   # 6
        bank["int_desk_frame"],  # 7
        bank["int_wood_door"],   # 8
        bank["int_led"],         # 9
        bank["ac_white"],        # 10
        bank["charcoal"],        # 11
        bank["int_curtain"],     # 12
        bank["bin_green"],       # 13: recyclable trash bin
        bank["bin_grey"],        # 14: general trash bin
        bank["pot_terracotta"],  # 15: plant pots
        bank["leaf_bright"],     # 16: classroom potted plants
        bank["office_cabinet"],  # 17: student locker doors
    ]

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    hx, hy = length_x * 0.5, depth_y * 0.5
    xf = -hx + 0.04  # Front wall inside surface
    xr = hx - 0.04   # Rear wall inside surface

    # 1. Subtle raised teacher podium (0.12m high, 1.35m deep x 4.6m wide)
    add_box(bm, xf, xf + 1.30, -2.30, 2.30, 0.00, 0.12, mi=8)
    # Compact modern teacher side-desk/lectern
    add_box(bm, xf + 0.55, xf + 1.15, -1.60, -0.85, 0.12, 0.90, mi=8)
    add_box(bm, xf + 0.52, xf + 1.18, -1.64, -0.81, 0.90, 0.95, mi=2)

    # 2. Front Sliding Pale Off-White Whiteboard + Centered ~86" Interactive LCD Smartboard
    bw_y = min(4.2, depth_y - 1.6)
    add_box(bm, xf, xf + 0.06, -bw_y * 0.5, bw_y * 0.5, 0.95, 2.28, mi=1)
    # Brushed aluminum frame & chalk tray
    add_box(bm, xf, xf + 0.10, -bw_y * 0.5 - 0.04, bw_y * 0.5 + 0.04, 0.91, 0.96, mi=2)
    add_box(bm, xf, xf + 0.10, -bw_y * 0.5 - 0.04, bw_y * 0.5 + 0.04, 2.27, 2.32, mi=2)
    add_box(bm, xf, xf + 0.10, -bw_y * 0.5 - 0.04, -bw_y * 0.5, 0.91, 2.32, mi=2)
    add_box(bm, xf, xf + 0.10, bw_y * 0.5, bw_y * 0.5 + 0.04, 0.91, 2.32, mi=2)
    # Smartboard LCD panel centered inside whiteboard (1.92m x 1.08m)
    add_box(bm, xf + 0.055, xf + 0.095, -0.98, 0.98, 1.06, 2.16, mi=11)
    add_uv_quad(bm, uv, (xf + 0.098, -0.95, 1.09), (xf + 0.098, 0.95, 1.09), (xf + 0.098, 0.95, 2.13), (xf + 0.098, -0.95, 2.13), mi=3)
    # Above-board calligraphy motto ("博学而不穷 笃行而不倦") with OPAQUE backing plate so it NEVER reads backwards outside!
    add_box(bm, xf, xf + 0.035, -1.80, 1.80, 2.44, 2.98, mi=1)
    add_uv_quad(bm, uv, (xf + 0.04, -1.75, 2.48), (xf + 0.04, 1.75, 2.48), (xf + 0.04, 1.75, 2.94), (xf + 0.04, -1.75, 2.94), mi=5)
    # Standing floor AC cabinet in front corner near window wall
    add_box(bm, xf + 0.08, xf + 0.52, hy - 0.72, hy - 0.16, 0.0, 1.82, mi=10)
    add_box(bm, xf + 0.51, xf + 0.54, hy - 0.66, hy - 0.22, 1.25, 1.66, mi=11)
    # Soft pleated warm-taupe window curtains & brushed curtain rod flanking exterior window (+hy)
    add_box(bm, -3.75, 3.75, hy - 0.14, hy - 0.10, height_z - 0.34, height_z - 0.29, mi=2)
    for cx_b in (-3.55, -3.32, -3.09, 3.09, 3.32, 3.55):
        add_box(bm, cx_b - 0.09, cx_b + 0.09, hy - 0.20, hy - 0.08, 0.88, height_z - 0.32, mi=12)
    # AC louver slats so standing unit reads crisp
    for az in (1.30, 1.38, 1.46, 1.54, 1.62):
        add_box(bm, xf + 0.52, xf + 0.55, hy - 0.65, hy - 0.23, az, az + 0.03, mi=10)
    # Small neat textbook stacks on several front/mid student desks for lived-in realism
    for bx, by in ((xf + 2.15, -1.64), (xf + 3.27, 0.31), (xf + 3.27, 1.64), (xf + 4.39, -0.31), (xf + 5.51, 1.95)):
        add_box(bm, bx - 0.11, bx + 0.11, by - 0.14, by + 0.14, 0.74, 0.80, mi=4)

    # 3. Rear Wall Decorated Bulletin Board + Multi-Compartment Student Lockers + Trash Bins + Potted Plants (P0!)
    rb_w = min(3.6, depth_y - 2.0)
    add_box(bm, xr - 0.05, xr, -rb_w * 0.5, rb_w * 0.5, 1.04, 2.30, mi=2)
    add_uv_quad(bm, uv, (xr - 0.056, rb_w * 0.5 - 0.04, 1.08), (xr - 0.056, -rb_w * 0.5 + 0.04, 1.08), (xr - 0.056, -rb_w * 0.5 + 0.04, 2.26), (xr - 0.056, rb_w * 0.5 - 0.04, 2.26), mi=4)
    # Multi-compartment student storage lockers along rear wall (8 columns x 2 tiers + handles)
    add_box(bm, xr - 0.42, xr, -2.40, 2.40, 0.0, 0.96, mi=8)
    for ci in range(8):
        cy0 = -2.34 + ci * 0.585
        cy1 = cy0 + 0.545
        for rz0, rz1 in ((0.06, 0.46), (0.50, 0.90)):
            add_box(bm, xr - 0.44, xr - 0.41, cy0, cy1, rz0, rz1, mi=17)
            add_box(bm, xr - 0.46, xr - 0.44, cy0 + 0.05, cy0 + 0.11, 0.5 * (rz0 + rz1) - 0.04, 0.5 * (rz0 + rz1) + 0.04, mi=2)
    # Dual sorting classroom trash bins (front-corridor corner + rear-corridor corner)
    for tx, ty, b_mi in ((xf + 0.34, -hy + 0.42, 13), (xf + 0.34, -hy + 0.80, 14), (xr - 0.32, -hy + 0.42, 14)):
        add_box(bm, tx - 0.14, tx + 0.14, ty - 0.14, ty + 0.14, 0.0, 0.48, mi=b_mi)
        add_box(bm, tx - 0.15, tx + 0.15, ty - 0.15, ty + 0.15, 0.48, 0.52, mi=11)
    # Windowsill & rear-locker potted green plants (绿植)
    plant_pts = [
        (-2.20, hy - 0.24, 0.92),
        (0.00, hy - 0.24, 0.92),
        (2.20, hy - 0.24, 0.92),
        (xr - 0.22, -1.70, 0.96),
        (xr - 0.22, 1.70, 0.96),
    ]
    for px, py, pz in plant_pts:
        add_cyl(bm, px, py, pz, pz + 0.16, 0.075, 0.095, segs=10, mi=15, smooth=True)
        for ang_deg in (0, 60, 120, 180, 240, 300):
            rad = math.radians(ang_deg)
            lx = px + 0.065 * math.cos(rad)
            ly = py + 0.065 * math.sin(rad)
            add_box_rot(bm, lx, ly, pz + 0.25, 0.11, 0.04, 0.15, rot_z=rad, mi=16)

    # 4. Paired Double-Column Sky-Blue Student Desks & Chairs (verified from classroom_xx_a.png!)
    # 3 paired columns (6 students across) x 5 rows = 30 seats with wide aisles
    row_xs = [xf + 2.15 + r * 1.12 for r in range(5) if xf + 2.15 + r * 1.12 < xr - 0.95]
    pair_ys = [-1.95, 0.0, 1.95]
    for rx in row_xs:
        for py in pair_ys:
            for dy in (-0.31, 0.31):
                cy = py + dy
                # Desk top (sky-blue rounded laminate, 0.44m deep x 0.60m wide at z=0.73m)
                add_box(bm, rx - 0.22, rx + 0.22, cy - 0.29, cy + 0.29, 0.70, 0.74, mi=6)
                # Under-desk bookbox
                add_box(bm, rx - 0.19, rx + 0.18, cy - 0.25, cy + 0.25, 0.55, 0.70, mi=7)
                # Desk legs (pair of side steel frames)
                for ly in (cy - 0.26, cy + 0.26):
                    add_box(bm, rx - 0.18, rx - 0.14, ly - 0.02, ly + 0.02, 0.0, 0.70, mi=7)
                    add_box(bm, rx + 0.14, rx + 0.18, ly - 0.02, ly + 0.02, 0.0, 0.70, mi=7)
                    add_box(bm, rx - 0.19, rx + 0.19, ly - 0.02, ly + 0.02, 0.0, 0.04, mi=7)
                # Chair seat & sky-blue curved backrest behind desk (+X side facing -X front board)
                cx_ch = rx + 0.44
                add_box(bm, cx_ch - 0.17, cx_ch + 0.17, cy - 0.19, cy + 0.19, 0.40, 0.44, mi=6)
                add_box(bm, cx_ch + 0.14, cx_ch + 0.19, cy - 0.19, cy + 0.19, 0.56, 0.78, mi=6)
                add_box(bm, cx_ch + 0.14, cx_ch + 0.18, cy - 0.13, cy - 0.09, 0.0, 0.58, mi=7)
                add_box(bm, cx_ch + 0.14, cx_ch + 0.18, cy + 0.09, cy + 0.13, 0.0, 0.58, mi=7)
                add_box(bm, cx_ch - 0.15, cx_ch - 0.11, cy - 0.13, cy - 0.09, 0.0, 0.41, mi=7)
                add_box(bm, cx_ch - 0.15, cx_ch - 0.11, cy + 0.09, cy + 0.13, 0.0, 0.41, mi=7)

    # 5. Linear White LED Batten Ceiling Lights (NO ceiling fans per classroom_xx_a.png!)
    lz = height_z - 0.06
    for ly in (-1.65, 0.0, 1.65):
        for lx in (-2.0, 1.4):
            add_box(bm, lx - 0.72, lx + 0.72, ly - 0.06, ly + 0.06, lz - 0.04, lz, mi=9)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(mesh_name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    return mesh


def place_classroom_instance(shared_mesh, name, center_xyz, rot_z, col, scale_xyz=(1.0, 1.0, 1.0)):
    obj = bpy.data.objects.new(name, shared_mesh)
    obj.location = Vector(center_xyz)
    obj.rotation_euler = (0.0, 0.0, rot_z)
    obj.scale = Vector(scale_xyz)
    obj.visible_shadow = False  # Keep EEVEE shadow buffer lean and crisp!
    col.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Instanced Shared-Mesh Student Dormitory Room Kit & Wing Builder
# ---------------------------------------------------------------------------
def get_or_build_dorm_mesh(bank, width_x=4.35, depth_y=5.2, height_z=3.55):
    """
    Create ONE shared reusable student dormitory room mesh with:
      - 2 steel bunk beds (上下铺) along west & east side walls (white mattress + blue quilt + ladders + safety rails)
      - Paired study desks & student wardrobes/lockers along inner side
      - Ceiling linear LED tube
    """
    mesh_name = "Arch_Shared_DormRoom_Mesh"
    if mesh_name in bpy.data.meshes:
        return bpy.data.meshes[mesh_name]

    mats = [
        bank["int_tile"],        # 0
        bank["int_desk_frame"],  # 1 (steel bunk frame)
        bank["dorm_bed_white"],  # 2 (mattress & pillow)
        bank["dorm_bed_blue"],   # 3 (folded quilt)
        bank["int_wood_door"],   # 4 (study desks & lockers)
        bank["int_led"],         # 5 (ceiling light)
    ]
    bm = bmesh.new()
    hx, hy = width_x * 0.5, depth_y * 0.5

    def add_bunk(bx0, bx1, by0, by1):
        # 4 steel corner posts
        for px in (bx0 + 0.03, bx1 - 0.03):
            for py in (by0 + 0.03, by1 - 0.03):
                add_box(bm, px - 0.025, px + 0.025, py - 0.025, py + 0.025, 0.0, 2.22, mi=1)
        # Lower & upper bed frames, mattresses, pillows & folded quilts
        for zb in (0.45, 1.78):
            add_box(bm, bx0, bx1, by0, by1, zb - 0.05, zb, mi=1)
            add_box(bm, bx0 + 0.04, bx1 - 0.04, by0 + 0.04, by1 - 0.04, zb, zb + 0.11, mi=2)
            # Pillow toward balcony/window side (-Y)
            add_box(bm, bx0 + 0.14, bx1 - 0.14, by0 + 0.09, by0 + 0.42, zb + 0.11, zb + 0.21, mi=2)
            # Folded sky-blue quilt toward hallway end (+Y)
            add_box(bm, bx0 + 0.08, bx1 - 0.08, by1 - 0.85, by1 - 0.12, zb + 0.11, zb + 0.24, mi=3)
        # Upper bunk safety rail on aisle side
        ax = bx1 - 0.03 if bx0 < 0.0 else bx0 + 0.03
        add_box(bm, ax - 0.02, ax + 0.02, by0 + 0.05, by1 - 0.05, 2.18, 2.23, mi=1)
        add_box(bm, ax - 0.02, ax + 0.02, by0 + 0.05, by1 - 0.05, 2.00, 2.04, mi=1)
        # Vertical steel ladder rungs at inner end
        ly0, ly1 = by1 - 0.48, by1 - 0.10
        for ly in (ly0, ly1):
            add_box(bm, ax - 0.02, ax + 0.02, ly - 0.015, ly + 0.015, 0.0, 1.85, mi=1)
        for rz in (0.35, 0.70, 1.05, 1.40, 1.72):
            add_box(bm, ax - 0.018, ax + 0.018, ly0, ly1, rz, rz + 0.03, mi=1)

    # Two bunk beds along West & East walls (balcony/window side = -Y, corridor = +Y)
    add_bunk(-hx + 0.12, -hx + 1.06, -hy + 0.55, -hy + 2.50)
    add_bunk(hx - 1.06, hx - 0.12, -hy + 0.55, -hy + 2.50)

    # Paired wooden study desks + tall student wardrobes along inner (+Y) side of room
    for sx0, sx1 in ((-hx + 0.14, -hx + 1.08), (hx - 1.08, hx - 0.14)):
        add_box(bm, sx0, sx1, hy - 1.85, hy - 1.20, 0.0, 0.74, mi=4)   # Study desk
        add_box(bm, sx0, sx1, hy - 1.15, hy - 0.55, 0.0, 1.92, mi=4)   # Tall locker/wardrobe

    # Ceiling linear LED tube
    add_box(bm, -0.65, 0.65, -0.07, 0.07, height_z - 0.08, height_z - 0.03, mi=5)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(mesh_name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    return mesh


def place_dorm_instance(shared_mesh, name, center_xyz, rot_z, col, scale_xyz=(1.0, 1.0, 1.0)):
    obj = bpy.data.objects.new(name, shared_mesh)
    obj.location = Vector(center_xyz)
    obj.rotation_euler = (0.0, 0.0, rot_z)
    obj.scale = Vector(scale_xyz)
    obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def build_dormitory_wing(
    name, x0, x1, y0, y1, floors, col, bank,
    wall_mat_key="cream_wall",
    roof_mat_key="roof_dark",
    dorm_bay=4.73,
):
    """
    Build a 4F boarding student dormitory with:
    - Recessed south residential drying balconies (party dividers, lower parapet + steel rail, AC units)
    - Sliding glazed balcony doors into south dorm rooms
    - Central 2.0m hallway & north dorm rooms with punched residential windows
    - Rooftop solar water-heater rack rows + central stairwell penthouse bulkhead
    - Instanced bunk-bed dorm room interiors on every floor!
    """
    mats = [
        bank[wall_mat_key],     # 0: cream exterior
        bank["trim_stone"],     # 1: coping/trim/sill
        bank["alum_bronze"],    # 2: window/door frames
        bank["glass_clear"],    # 3: transparent glass
        bank["int_tile"],       # 4: floor tile
        bank["int_wall"],       # 5: interior partitions
        bank[roof_mat_key],     # 6: dark weathered flat concrete roof
        bank["alum_dark"],      # 7: railings / solar frame
        bank["ac_white"],       # 8: AC condensers
        bank["int_wood_door"],  # 9: room doors
        bank["int_curtain"],    # 10: curtains
        bank["int_ceiling"],    # 11: ceiling soffit
        bank["plinth_dark"],    # 12: dark plinth
        bank["glass_dark"],     # 13: solar collector panels
        bank["steel_silver"],   # 14: solar water tanks
    ]
    bm = bmesh.new()
    dorm_mesh = get_or_build_dorm_mesh(bank)
    placed_dorms = 0

    span_x = x1 - x0
    n_bays = max(2, int(round(span_x / dorm_bay)))
    bw = span_x / n_bays
    mid_bay = n_bays // 2

    balc_d = 1.35
    hall_w = 2.00
    s_room_y0 = y0 + balc_d
    room_d = ((y1 - y0) - balc_d - hall_w) * 0.5
    s_room_y1 = s_room_y0 + room_d
    n_room_y0 = s_room_y1 + hall_w
    n_room_y1 = y1
    z_top = FLOOR_Z[floors]

    # Floor & roof slabs + ceiling soffits
    for fi in range(floors + 1):
        fz = FLOOR_Z[fi]
        is_roof = (fi == floors)
        if fi == 0:
            add_box(bm, x0, x1, y0, y1, fz - 0.15, fz + 0.10, mi=12)
            add_box(bm, x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, fz + 0.10, fz + 0.12, mi=4)
        else:
            add_box(bm, x0, x1, y0, y1, fz - SLAB_T, fz, mi=6 if is_roof else 4)
            add_box(bm, x0 + 0.04, x1 - 0.04, y0 + 0.04, y1 - 0.04, fz - SLAB_T - 0.02, fz - SLAB_T, mi=11)

    # Roof parapet + coping
    ph, t_par = 0.92, 0.24
    add_box(bm, x0, x1, y0, y0 + t_par, z_top, z_top + ph, mi=0)
    add_box(bm, x0, x1, y1 - t_par, y1, z_top, z_top + ph, mi=0)
    add_box(bm, x0, x0 + t_par, y0, y1, z_top, z_top + ph, mi=0)
    add_box(bm, x1 - t_par, x1, y0, y1, z_top, z_top + ph, mi=0)
    add_box(bm, x0 - 0.05, x1 + 0.05, y0 - 0.05, y0 + t_par + 0.05, z_top + ph, z_top + ph + 0.10, mi=1)
    add_box(bm, x0 - 0.05, x1 + 0.05, y1 - t_par - 0.05, y1 + 0.05, z_top + ph, z_top + ph + 0.10, mi=1)
    add_box(bm, x0 - 0.05, x0 + t_par + 0.05, y0 - 0.05, y1 + 0.05, z_top + ph, z_top + ph + 0.10, mi=1)
    add_box(bm, x1 - t_par - 0.05, x1 + 0.05, y0 - 0.05, y1 + 0.05, z_top + ph, z_top + ph + 0.10, mi=1)

    # Central stairwell roof penthouse bulkhead
    pb_x0, pb_x1 = x0 + mid_bay * bw - 0.2, x0 + (mid_bay + 1) * bw + 0.2
    add_box(bm, pb_x0, pb_x1, s_room_y1 - 0.8, n_room_y0 + 0.8, z_top, z_top + 2.85, mi=0)
    add_box(bm, pb_x0 - 0.12, pb_x1 + 0.12, s_room_y1 - 0.92, n_room_y0 + 0.92, z_top + 2.85, z_top + 3.05, mi=1)

    # Rooftop solar water-heater rack rows (typical Chinese student dormitory roof!)
    for ri in range(n_bays):
        if ri == mid_bay:
            continue
        sx = x0 + (ri + 0.5) * bw
        for ry in (y0 + 3.8, y1 - 3.6):
            add_box(bm, sx - 1.5, sx + 1.5, ry - 0.75, ry - 0.65, z_top, z_top + 0.45, mi=7)
            add_box(bm, sx - 1.5, sx + 1.5, ry + 0.55, ry + 0.65, z_top, z_top + 1.10, mi=7)
            add_box(bm, sx - 1.55, sx + 1.55, ry - 0.78, ry + 0.68, z_top + 0.45, z_top + 1.12, mi=13)
            add_cyl(bm, sx - 1.35, ry + 0.60, z_top + 1.12, z_top + 1.52, 0.22, 0.22, segs=10, mi=14)
            add_cyl(bm, sx + 1.35, ry + 0.60, z_top + 1.12, z_top + 1.52, 0.22, 0.22, segs=10, mi=14)

    for fi in range(floors):
        fz0 = FLOOR_Z[fi] + (0.12 if fi == 0 else 0.0)
        fz1 = FLOOR_Z[fi + 1] - SLAB_T
        wz0, wz1 = fz0 + 0.95, fz1 - 0.42
        dz1 = min(fz1 - 0.25, fz0 + 2.38)

        # South recessed balcony facade: divider fins per bay + parapet + steel rail + AC condensers
        for ri in range(n_bays + 1):
            px = x0 + ri * bw
            add_box(bm, max(x0, px - 0.14), min(x1, px + 0.14), y0, s_room_y0 + 0.02, fz0, fz1, mi=0)
        for ri in range(n_bays):
            bx0, bx1 = x0 + ri * bw, x0 + (ri + 1) * bw
            if fi == 0 and ri == mid_bay:
                # 1F Central glazed entry portal canopy
                add_box(bm, bx0 - 0.25, bx1 + 0.25, y0 - 1.45, y0 + 0.08, fz1 - 0.18, fz1 + 0.14, mi=1)
                add_box(bm, bx0 + 0.1, bx0 + 0.35, y0 - 1.25, y0 - 1.0, fz0, fz1 - 0.18, mi=7)
                add_box(bm, bx1 - 0.35, bx1 - 0.1, y0 - 1.25, y0 - 1.0, fz0, fz1 - 0.18, mi=7)
            else:
                # Residential balcony lower wall (0.72m) + steel top guardrail (1.16m)
                add_box(bm, bx0 + 0.12, bx1 - 0.12, y0, y0 + 0.18, fz0, fz0 + 0.72, mi=0)
                add_box(bm, bx0 + 0.10, bx1 - 0.10, y0 - 0.02, y0 + 0.20, fz0 + 0.72, fz0 + 0.78, mi=1)
                add_vertical_picket_railing(bm, (bx0 + 0.16, y0 + 0.10), (bx1 - 0.16, y0 + 0.10), fz0 + 0.78, height=0.46, step=0.26, mi=7)
                if fi >= 1:
                    # Outdoor AC condenser mounted on exterior south balcony w/ protective cage
                    add_ac_unit_with_cage(bm, bx0 + 0.18, bx0 + 0.90, y0 - 0.32, y0 + 0.02, fz0 + 0.28, fz0 + 0.82, mi_ac=8, mi_cage=7, face_dir="S")

        # South dorm wall (wide glazed sliding balcony doors!)
        s_ops = []
        for ri in range(n_bays):
            bx0, bx1 = x0 + ri * bw, x0 + (ri + 1) * bw
            if fi == 0 and ri == mid_bay:
                s_ops.append((bx0 + 0.65, bx1 - 0.65, fz0, min(fz1 - 0.2, fz0 + 2.65), "door"))
            else:
                s_ops.append((bx0 + 0.85, bx1 - 0.85, fz0 + 0.04, dz1, "win"))
        add_punched_wall_segment(bm, x0, x1, s_room_y0 + WALL_EXT, s_room_y0, fz0, fz1, s_ops, True, 0, 2, 3, mi_sill=1, add_curtain_mi=10)

        # North dorm exterior wall (twin residential punched windows per bay)
        n_ops = []
        for ri in range(n_bays):
            bx0, bx1 = x0 + ri * bw, x0 + (ri + 1) * bw
            n_ops.append((bx0 + 0.55, bx0 + bw * 0.45, wz0, wz1, "win"))
            n_ops.append((bx0 + bw * 0.55, bx1 - 0.55, wz0, wz1, "win"))
            if fi >= 1:
                add_ac_unit_with_cage(bm, bx0 + bw * 0.5 - 0.36, bx0 + bw * 0.5 + 0.36, y1 + 0.02, y1 + 0.34, fz0 + 0.25, fz0 + 0.78, mi_ac=8, mi_cage=7, face_dir="N")
        add_punched_wall_segment(bm, x0, x1, n_room_y1 - WALL_EXT, n_room_y1, fz0, fz1, n_ops, True, 0, 2, 3, mi_sill=1, add_curtain_mi=10)

        # Inner hallway walls with wood dorm doors
        sh_ops = [(x0 + ri * bw + 1.15, x0 + ri * bw + 2.10, fz0, min(fz1 - 0.3, fz0 + 2.25), "door") for ri in range(n_bays)]
        nh_ops = [(x0 + ri * bw + bw - 2.10, x0 + ri * bw + bw - 1.15, fz0, min(fz1 - 0.3, fz0 + 2.25), "door") for ri in range(n_bays)]
        add_punched_wall_segment(bm, x0, x1, s_room_y1 - WALL_INT, s_room_y1, fz0, fz1, sh_ops, True, 5, 2, 3, mi_sill=9)
        add_punched_wall_segment(bm, x0, x1, n_room_y0 + WALL_INT, n_room_y0, fz0, fz1, nh_ops, True, 5, 2, 3, mi_sill=9)

        # End gable walls (W & E) with hallway end window
        for gx, c_in, c_out in ((x0, x0 + WALL_EXT, x0), (x1, x1 - WALL_EXT, x1)):
            g_ops = [(s_room_y1 + 0.35, n_room_y0 - 0.35, wz0, wz1, "win")]
            add_punched_wall_segment(bm, s_room_y0, n_room_y1, c_in, c_out, fz0, fz1, g_ops, False, 0, 2, 3, mi_sill=1)

        # Partition walls between dorm bays + instanced bunk-bed dorm interiors!
        for ri in range(1, n_bays):
            px = x0 + ri * bw
            add_box(bm, px - WALL_INT * 0.5, px + WALL_INT * 0.5, s_room_y0 + WALL_EXT, s_room_y1 - WALL_INT, fz0, fz1, mi=5)
            add_box(bm, px - WALL_INT * 0.5, px + WALL_INT * 0.5, n_room_y0 + WALL_INT, n_room_y1 - WALL_EXT, fz0, fz1, mi=5)

        sx_d = max(0.70, (bw - 0.34) / 4.35)
        sy_d = max(0.70, (room_d - 0.38) / 5.20)
        sz_d = max(0.85, (fz1 - fz0) / 3.55)
        for ri in range(n_bays):
            if ri == mid_bay and fi == 0:
                continue  # Leave 1F entry lobby clear
            cx = x0 + (ri + 0.5) * bw
            place_dorm_instance(dorm_mesh, f"{name}_Dorm_F{fi + 1}_S{ri + 1}", (cx, 0.5 * (s_room_y0 + s_room_y1), fz0), 0.0, col, (sx_d, sy_d, sz_d))
            place_dorm_instance(dorm_mesh, f"{name}_Dorm_F{fi + 1}_N{ri + 1}", (cx, 0.5 * (n_room_y0 + n_room_y1), fz0), math.pi, col, (sx_d, sy_d, sz_d))
            placed_dorms += 2

    obj = make_mesh_obj(bm, name, mats, col, cast_shadow=True)
    return obj, placed_dorms


# ---------------------------------------------------------------------------
# Reusable Architectural Academic Wing Builder (True Hollow Shell + Interiors)
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Instanced Shared-Mesh Restroom, Teacher Office & Cafeteria Table Kits
# ---------------------------------------------------------------------------
def get_or_build_restroom_mesh(bank, length_x=8.4, depth_y=6.8, height_z=3.55):
    """Shared Men/Women restroom fit-out: central partition, vanities, mirrors, urinals & 4+4 squat cubicles."""
    mesh_name = "Arch_Shared_Restroom_Mesh"
    if mesh_name in bpy.data.meshes:
        return bpy.data.meshes[mesh_name]
    mats = [
        bank["restroom_tile"],  # 0: anti-slip floor tile
        bank["ceramic_white"],  # 1: basins, urinals, squat pans
        bank["stall_blue"],     # 2: HPL partition stalls
        bank["mirror_glass"],   # 3: vanity wall mirrors
        bank["steel_silver"],   # 4: faucets & hardware
        bank["int_wall"],       # 5: central tiled dividing wall
        bank["int_led"],        # 6: ceiling LED tubes
        bank["trim_stone"],     # 7: vanity countertop
    ]
    bm = bmesh.new()
    hx, hy = length_x * 0.5, depth_y * 0.5
    # Anti-slip grey floor overlay + full-height center Men/Women dividing wall
    add_box(bm, -hx + 0.05, hx - 0.05, -hy + 0.05, hy - 0.05, 0.0, 0.03, mi=0)
    add_box(bm, -0.09, 0.09, -hy + 0.25, hy - 0.05, 0.03, height_z - 0.04, mi=5)
    # Washbasin vanity counter, 3 ceramic sinks, faucets & wall mirror per side (front/corridor side = -Y)
    for sgn in (-1.0, 1.0):
        vx0, vx1 = (0.14, 3.25) if sgn > 0 else (-3.25, -0.14)
        add_box(bm, vx0, vx1, -hy + 0.16, -hy + 0.72, 0.03, 0.76, mi=5)
        add_box(bm, vx0 - 0.02, vx1 + 0.02, -hy + 0.14, -hy + 0.76, 0.76, 0.84, mi=7)
        add_box(bm, vx0 + 0.10, vx1 - 0.10, -hy + 0.12, -hy + 0.16, 1.02, 1.95, mi=3)
        for k in range(3):
            sx = vx0 + (vx1 - vx0) * ((k + 0.5) / 3.0)
            add_box(bm, sx - 0.24, sx + 0.24, -hy + 0.28, -hy + 0.62, 0.84, 0.90, mi=1)
            add_cyl(bm, sx, -hy + 0.24, 0.84, 1.06, 0.022, 0.022, segs=6, mi=4)
        # Rear tiled squat-toilet step platform + 4 HPL blue-grey cubicles (+Y window wall)
        cx_a, cx_b = (0.12, hx - 0.10) if sgn > 0 else (-hx + 0.10, -0.12)
        cw = (cx_b - cx_a) / 4.0
        add_box(bm, cx_a, cx_b, hy - 1.75, hy - 0.06, 0.03, 0.18, mi=0)
        for i in range(4):
            ux0, ux1 = cx_a + i * cw, cx_a + (i + 1) * cw
            um = 0.5 * (ux0 + ux1)
            # Side divider
            if i > 0:
                add_box(bm, ux0 - 0.02, ux0 + 0.02, hy - 1.72, hy - 0.08, 0.22, 1.98, mi=2)
            # Front pilasters + slightly ajar door leaf
            add_box(bm, ux0, ux0 + 0.14, hy - 1.75, hy - 1.70, 0.22, 1.98, mi=2)
            add_box(bm, ux1 - 0.14, ux1, hy - 1.75, hy - 1.70, 0.22, 1.98, mi=2)
            add_box(bm, ux0 + 0.14, ux1 - 0.20, hy - 1.74, hy - 1.70, 0.28, 1.92, mi=2)
            # White ceramic squat pan + flush pipe
            add_box(bm, um - 0.22, um + 0.22, hy - 1.25, hy - 0.58, 0.18, 0.22, mi=1)
            add_cyl(bm, um, hy - 0.20, 0.18, 1.05, 0.03, 0.03, segs=6, mi=4)
    # Men's west wall (-X): 3 ceramic wall-mounted urinals with privacy dividers
    for uy in (-0.95, 0.0, 0.95):
        add_box(bm, -hx + 0.08, -hx + 0.42, uy - 0.19, uy + 0.19, 0.55, 1.28, mi=1)
        add_cyl(bm, -hx + 0.16, uy, 1.28, 1.48, 0.02, 0.02, segs=6, mi=4)
    for py in (-0.48, 0.48):
        add_box(bm, -hx + 0.06, -hx + 0.56, py - 0.02, py + 0.02, 0.48, 1.48, mi=2)
    # Mop sink near east front corner + ceiling LED tubes
    add_box(bm, hx - 0.85, hx - 0.15, -hy + 0.25, -hy + 0.90, 0.03, 0.42, mi=1)
    for lx in (-2.0, 2.0):
        add_box(bm, lx - 0.65, lx + 0.65, -0.06, 0.06, height_z - 0.08, height_z - 0.03, mi=6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(mesh_name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    return mesh


def get_or_build_office_mesh(bank, length_x=8.4, depth_y=6.8, height_z=3.55):
    """Shared teacher office fit-out: 6 workstations w/ LCDs, filing cabinets, sofa, AC, water dispenser & whiteboard."""
    mesh_name = "Arch_Shared_Office_Mesh"
    if mesh_name in bpy.data.meshes:
        return bpy.data.meshes[mesh_name]
    mats = [
        bank["office_desk"],    # 0: warm oak desks
        bank["office_cabinet"], # 1: steel filing cabinets
        bank["stall_blue"],     # 2: desk divider screens
        bank["charcoal"],       # 3: chairs & LCD monitors
        bank["int_desk_frame"], # 4: desk legs
        bank["sofa_fabric"],    # 5: reception sofa
        bank["ac_white"],       # 6: standing AC & water dispenser body
        bank["water_blue"],     # 7: 18L water jug
        bank["int_whiteboard"], # 8: schedule whiteboard
        bank["int_led"],        # 9: ceiling LEDs
        bank["int_wood_door"],  # 10: coffee table / books
    ]
    bm = bmesh.new()
    hx, hy = length_x * 0.5, depth_y * 0.5
    # 6 paired teacher workstations (2 rows x 3 cols)
    for wy in (-0.85, 1.45):
        for wx in (-2.05, 0.0, 2.05):
            add_box(bm, wx - 0.68, wx + 0.68, wy - 0.36, wy + 0.36, 0.72, 0.76, mi=0)
            add_box(bm, wx - 0.66, wx + 0.66, wy + 0.30, wy + 0.35, 0.76, 1.12, mi=2)
            # Desk legs + modesty panel
            for lx in (wx - 0.62, wx + 0.62):
                add_box(bm, lx - 0.03, lx + 0.03, wy - 0.34, wy + 0.34, 0.0, 0.72, mi=4)
            # LCD monitor + slim notebook stack
            add_box(bm, wx - 0.28, wx + 0.28, wy + 0.14, wy + 0.18, 0.88, 1.24, mi=3)
            add_box(bm, wx - 0.06, wx + 0.06, wy + 0.12, wy + 0.20, 0.76, 0.88, mi=3)
            add_box(bm, wx + 0.36, wx + 0.56, wy - 0.10, wy + 0.08, 0.76, 0.81, mi=8)
            add_box(bm, wx + 0.37, wx + 0.55, wy - 0.09, wy + 0.07, 0.81, 0.85, mi=2)
            # Ergonomic dark office chair
            cy_ch = wy - 0.58
            add_box(bm, wx - 0.22, wx + 0.22, cy_ch - 0.22, cy_ch + 0.22, 0.44, 0.49, mi=3)
            add_box(bm, wx - 0.20, wx + 0.20, cy_ch - 0.24, cy_ch - 0.18, 0.49, 0.96, mi=3)
            add_cyl(bm, wx, cy_ch, 0.0, 0.44, 0.04, 0.04, segs=8, mi=4)
            add_cyl(bm, wx, cy_ch, 0.0, 0.06, 0.26, 0.26, segs=8, mi=3)
    # Full rear wall row of 5 tall steel filing cabinets (+X wall)
    for k in range(5):
        cy_f = -2.2 + k * 1.05
        add_box(bm, hx - 0.52, hx - 0.06, cy_f - 0.46, cy_f + 0.46, 0.0, 1.92, mi=1)
        add_box(bm, hx - 0.54, hx - 0.51, cy_f - 0.42, cy_f - 0.04, 0.10, 1.84, mi=4)
        add_box(bm, hx - 0.54, hx - 0.51, cy_f + 0.04, cy_f + 0.42, 0.10, 1.84, mi=4)
    # Front wall (-X): schedule whiteboard + standing AC + water dispenser w/ blue 18L jug
    add_box(bm, -hx + 0.04, -hx + 0.09, -1.35, 1.35, 1.05, 2.22, mi=8)
    add_box(bm, -hx + 0.10, -hx + 0.54, hy - 0.72, hy - 0.18, 0.0, 1.82, mi=6)
    add_box(bm, -hx + 0.12, -hx + 0.48, -hy + 0.24, -hy + 0.60, 0.0, 0.96, mi=6)
    add_cyl(bm, -hx + 0.30, -hy + 0.42, 0.96, 1.44, 0.14, 0.14, segs=12, mi=7)
    # 2-seat navy reception sofa + legit 4-legged low coffee table near front SW corner
    add_box(bm, -hx + 0.85, -hx + 2.45, -hy + 0.28, -hy + 0.98, 0.0, 0.44, mi=5)
    add_box(bm, -hx + 0.85, -hx + 2.45, -hy + 0.22, -hy + 0.42, 0.44, 0.88, mi=5)
    add_box(bm, -hx + 1.15, -hx + 2.15, -hy + 1.20, -hy + 1.72, 0.38, 0.43, mi=10)
    for clx in (-hx + 1.20, -hx + 2.10):
        for cly in (-hy + 1.25, -hy + 1.67):
            add_box(bm, clx - 0.025, clx + 0.025, cly - 0.025, cly + 0.025, 0.0, 0.38, mi=4)
    # Linear ceiling LEDs
    for ly in (-1.55, 0.0, 1.55):
        for lx in (-1.8, 1.6):
            add_box(bm, lx - 0.70, lx + 0.70, ly - 0.06, ly + 0.06, height_z - 0.08, height_z - 0.03, mi=9)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(mesh_name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    return mesh


def get_or_build_cafeteria_table_mesh(bank):
    """Shared 6-seat modern school cafeteria dining table + integrated benches (1.80m x 1.46m footprint)."""
    mesh_name = "Arch_Shared_CafeteriaTable_Mesh"
    if mesh_name in bpy.data.meshes:
        return bpy.data.meshes[mesh_name]
    mats = [bank["office_desk"], bank["alum_dark"], bank["caf_counter_orange"]]
    bm = bmesh.new()
    # Tabletop (Z=0.74)
    add_box(bm, -0.90, 0.90, -0.39, 0.39, 0.71, 0.76, mi=0)
    # 6 integrated round/square fixed seat tops along both sides
    for sx in (-0.58, 0.0, 0.58):
        for sy in (-0.60, 0.60):
            add_box(bm, sx - 0.16, sx + 0.16, sy - 0.14, sy + 0.14, 0.42, 0.46, mi=2)
            add_box(bm, sx - 0.03, sx + 0.03, min(sy, 0.0), max(sy, 0.0), 0.16, 0.21, mi=1)
            add_box(bm, sx - 0.03, sx + 0.03, sy - 0.03, sy + 0.03, 0.16, 0.42, mi=1)
    # Steel central legs & crossbar
    for lx in (-0.62, 0.62):
        add_box(bm, lx - 0.035, lx + 0.035, -0.26, 0.26, 0.0, 0.71, mi=1)
    add_box(bm, -0.62, 0.62, -0.03, 0.03, 0.16, 0.21, mi=1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(mesh_name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    return mesh


def build_academic_wing(
    name, x0, x1, y0, y1, floors, col, bank,
    orientation="EW",       # 'EW' = rooms along X, corridor on corridor_side ('S' or 'N')
    corridor_side="S",      # 'S','N','E','W','NONE','BOTH'
    wall_mat_key="cream_wall",
    roof_mat_key="roof_dark",
    rail_style="concrete",  # 'concrete' (older wings) or 'picket' (modern east)
    window_frame_key="alum_bronze",
    classroom_bay=8.8,
    populate_classrooms=True,
    add_ac=True,
    gable_windows=True,
    floor_start=0,
    open_west_corridor_end=False,
    skip_west_first_door=False,
    room_plan=None,
    ext_wall_openings=None,
    open_west_gable=False,
    open_east_gable=False,
    corridor_trim_u=None,
    open_corridor_ends=False,
    open_1f_corridor_wall=False,
):
    """
    Build a complete, architecturally valid multi-story K-12 teaching wing with:
    - Real 0.22m floor slabs & roof parapet coping
    - Structural column grid & open exterior walkable corridor (2.15m wide)
    - Real 0.24m punched exterior & corridor walls with transparent BLENDED glass & bronze/dark mullions
    - Optional true walk-through portals for skybridges, stepped junctions & courtyard rings
    - Instanced classrooms, restrooms (男女卫生间) & teacher offices (教师办公室)!
    """
    mats = [
        bank[wall_mat_key],      # 0: exterior stucco/stone-paint
        bank["trim_stone"],      # 1: coping/trim/sill
        bank[window_frame_key],  # 2: mullions
        bank["glass_clear"],     # 3: transparent window glazing
        bank["int_tile"],        # 4: floor tile
        bank["int_wall"],        # 5: interior walls
        bank["roof_mat_key"] if "roof_mat_key" in bank else bank[roof_mat_key],  # 6: roof membrane
        bank["alum_dark"],       # 7: picket railings
        bank["ac_white"],        # 8: AC condensers / drinking fountain
        bank["int_wood_door"],   # 9: classroom doors
        bank["int_curtain"],     # 10: curtains
        bank["int_ceiling"],     # 11: soffit/ceiling
        bank["plinth_dark"],     # 12: base plinth
        bank["int_led"],         # 13: corridor LED strip lights
        bank["sign_red"],        # 14: corridor fire hydrant box
        bank["sign_gold"],       # 15: office door plaque
        bank["bench_blue"],      # 16: men's restroom plaque
        bank["sign_pink"],       # 17: women's restroom plaque
        bank["tex_class_culture_wall"], # 18: corridor 班级文化墙
        bank["int_doorplate"],   # 19: classroom doorplate
    ]
    bm = bmesh.new()
    uv_wing = bm.loops.layers.uv.new("UVMap")
    cls_mesh = get_or_build_classroom_mesh(bank) if populate_classrooms else None
    off_mesh = get_or_build_office_mesh(bank) if (populate_classrooms and room_plan is not None) else None
    wc_mesh = get_or_build_restroom_mesh(bank) if (populate_classrooms and room_plan is not None) else None
    placed_cls = 0

    cw = CORRIDOR_W
    if orientation == "EW":
        span_u = x1 - x0
        room_y0 = y0 + (cw if corridor_side in ("S", "BOTH") else 0.0)
        room_y1 = y1 - (cw if corridor_side in ("N", "BOTH") else 0.0)
        room_depth = room_y1 - room_y0
        n_rooms = max(1, int(round(span_u / classroom_bay)))
        rw = span_u / n_rooms
    else:
        span_u = y1 - y0
        room_x0 = x0 + (cw if corridor_side in ("W", "BOTH") else 0.0)
        room_x1 = x1 - (cw if corridor_side in ("E", "BOTH") else 0.0)
        room_depth = room_x1 - room_x0
        n_rooms = max(1, int(round(span_u / classroom_bay)))
        rw = span_u / n_rooms

    z_base = FLOOR_Z[floor_start]
    z_top = FLOOR_Z[floor_start + floors]

    # Floor slabs & Roof slab + parapet coping
    for fi in range(floors + 1):
        fz = FLOOR_Z[floor_start + fi]
        is_roof = (fi == floors)
        mi_top = 6 if is_roof else 4
        if fi == 0:
            add_box(bm, x0, x1, y0, y1, fz - 0.15, fz + 0.10, mi=12)
            add_box(bm, x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, fz + 0.10, fz + 0.12, mi=4)
        else:
            add_box(bm, x0, x1, y0, y1, fz - SLAB_T, fz, mi=mi_top)
            add_box(bm, x0 + 0.04, x1 - 0.04, y0 + 0.04, y1 - 0.04, fz - SLAB_T - 0.02, fz - SLAB_T, mi=11)

    # Low parapet return cap at ends of open corridor unless open_corridor_ends is set
    if orientation == "EW" and not open_corridor_ends:
        for side in ("S", "N"):
            if corridor_side not in (side, "BOTH"):
                continue
            cy_a, cy_b = (y0, room_y0) if side == "S" else (room_y1, y1)
            for fi in range(1, floors):
                fz = FLOOR_Z[floor_start + fi]
                if not open_west_corridor_end:
                    add_box(bm, x0, x0 + 0.20, cy_a, cy_b, fz, fz + PARAPET_H + 0.08, mi=0)
                add_box(bm, x1 - 0.20, x1, cy_a, cy_b, fz, fz + PARAPET_H + 0.08, mi=0)
    ph = 0.85
    t_par = 0.24
    add_box(bm, x0, x1, y0, y0 + t_par, z_top, z_top + ph, mi=0)
    add_box(bm, x0, x1, y1 - t_par, y1, z_top, z_top + ph, mi=0)
    add_box(bm, x0, x0 + t_par, y0, y1, z_top, z_top + ph, mi=0)
    add_box(bm, x1 - t_par, x1, y0, y1, z_top, z_top + ph, mi=0)
    add_box(bm, x0 - 0.06, x1 + 0.06, y0 - 0.06, y0 + t_par + 0.06, z_top + ph, z_top + ph + 0.12, mi=1)
    add_box(bm, x0 - 0.06, x1 + 0.06, y1 - t_par - 0.06, y1 + 0.06, z_top + ph, z_top + ph + 0.12, mi=1)
    add_box(bm, x0 - 0.06, x0 + t_par + 0.06, y0 - 0.06, y1 + 0.06, z_top + ph, z_top + ph + 0.12, mi=1)
    add_box(bm, x1 - t_par - 0.06, x1 + 0.06, y0 - 0.06, y1 + 0.06, z_top + ph, z_top + ph + 0.12, mi=1)

    def _merge_extra_ops(ops, side, fi):
        if not ext_wall_openings or side not in ext_wall_openings:
            return ops
        extras = [(oa, ob, oz0, oz1, k) for (efi, oa, ob, oz0, oz1, k) in ext_wall_openings[side] if efi == fi]
        if not extras:
            return ops
        kept = [o for o in ops if not any(not (o[1] <= e[0] + 0.05 or o[0] >= e[1] - 0.05) for e in extras)]
        return kept + extras

    # Per-floor walls, columns, open-corridor parapets/railings, doors, windows & functional rooms
    for fi in range(floors):
        fz0 = FLOOR_Z[floor_start + fi] + (0.12 if fi == 0 else 0.0)
        fz1 = FLOOR_Z[floor_start + fi + 1] - SLAB_T
        wz0 = fz0 + 0.92
        wz1 = fz1 - 0.36
        dz1 = min(fz1 - 0.25, fz0 + 2.65)

        if orientation == "EW":
            ta, tb = corridor_trim_u if corridor_trim_u is not None else (x0, x1)
            for side in ("S", "N"):
                if corridor_side not in (side, "BOTH"):
                    continue
                cy_edge = y0 + 0.20 if side == "S" else y1 - 0.20
                for ri in range(n_rooms + 1):
                    cx = max(x0 + 0.22, min(x1 - 0.22, x0 + ri * rw))
                    if cx < ta - 0.25 or cx > tb + 0.25:
                        continue
                    add_box(bm, cx - 0.20, cx + 0.20, cy_edge - 0.20, cy_edge + 0.20, fz0, fz1, mi=0)
                if fi >= 1:
                    if rail_style == "concrete":
                        py_a = y0 if side == "S" else y1 - 0.20
                        add_box(bm, ta, tb, py_a, py_a + 0.20, fz0, fz0 + PARAPET_H, mi=0)
                        add_box(bm, ta - 0.03, tb + 0.03, py_a - 0.03, py_a + 0.23, fz0 + PARAPET_H, fz0 + PARAPET_H + 0.08, mi=1)
                        ry_h = py_a + 0.10
                        add_box(bm, ta, tb, ry_h - 0.025, ry_h + 0.025, fz0 + PARAPET_H + 0.26, fz0 + PARAPET_H + 0.31, mi=7)
                        n_hp = max(2, int((tb - ta) / 1.8))
                        for hp_i in range(n_hp + 1):
                            hpx = ta + (tb - ta) * (hp_i / n_hp)
                            add_box(bm, hpx - 0.022, hpx + 0.022, ry_h - 0.022, ry_h + 0.022, fz0 + PARAPET_H + 0.04, fz0 + PARAPET_H + 0.28, mi=7)
                    else:
                        ry = y0 + 0.14 if side == "S" else y1 - 0.14
                        add_box(bm, ta, tb, ry - 0.10, ry + 0.10, fz0, fz0 + 0.14, mi=0)
                        add_vertical_picket_railing(bm, (ta + 0.2, ry), (tb - 0.2, ry), fz0 + 0.14, height=1.02, step=0.30, mi=7)
                cy_led = (y0 + cw * 0.5) if side == "S" else (y1 - cw * 0.5)
                for ri in range(n_rooms):
                    lx = x0 + (ri + 0.5) * rw
                    add_box(bm, lx - 0.65, lx + 0.65, cy_led - 0.08, cy_led + 0.08, fz1 - 0.04, fz1, mi=13)

            # Build South & North punched room walls
            for side, wy in (("S", room_y0), ("N", room_y1)):
                is_cor = corridor_side in (side, "BOTH")
                c_in = wy + WALL_EXT if side == "S" else wy - WALL_EXT
                c_out = wy
                ops = []
                for ri in range(n_rooms):
                    rx0 = x0 + ri * rw
                    rx1 = rx0 + rw
                    r_kind = room_plan(fi, ri, n_rooms) if room_plan is not None else "classroom"
                    if is_cor:
                        if open_1f_corridor_wall and fi == 0:
                            ops.append((rx0 + 0.65, rx1 - 0.65, fz0, fz1 - 0.25, "open"))
                        else:
                            if not (skip_west_first_door and ri == 0):
                                ops.append((rx0 + 0.55, rx0 + 1.55, fz0, dz1, "door"))
                            ops.append((rx1 - 1.55, rx1 - 0.55, fz0, dz1, "door"))
                            ops.append((rx0 + 2.05, rx1 - 2.05, wz0, wz1, "win"))
                            # Corridor wall plaques (restroom blue/pink, office gold) & public fire hydrant / water fountain
                            sy_p = wy - 0.04 if side == "S" else wy + 0.01
                            if r_kind == "restroom":
                                add_box(bm, rx0 + 0.75, rx0 + 1.35, sy_p, sy_p + 0.03, fz0 + 2.28, fz0 + 2.54, mi=16)
                                add_box(bm, rx1 - 1.35, rx1 - 0.75, sy_p, sy_p + 0.03, fz0 + 2.28, fz0 + 2.54, mi=17)
                                # Steel drinking water fountain right beside restroom
                                fy_w = wy - 0.24 if side == "S" else wy + 0.02
                                add_box(bm, rx0 + rw * 0.5 - 0.45, rx0 + rw * 0.5 + 0.45, fy_w, fy_w + 0.22, fz0, fz0 + 0.88, mi=8)
                            elif r_kind == "office":
                                add_box(bm, rx0 + 0.75, rx0 + 1.45, sy_p, sy_p + 0.03, fz0 + 2.28, fz0 + 2.54, mi=15)
                            elif r_kind == "classroom":
                                # Classroom doorplate above front door + 班级文化墙 panel on corridor wall
                                add_box(bm, rx0 + 0.78, rx0 + 1.32, sy_p, sy_p + 0.03, fz0 + 2.28, fz0 + 2.54, mi=19)
                                qy = wy - 0.045 if side == "S" else wy + 0.045
                                if side == "S":
                                    add_uv_quad(bm, uv_wing, (rx0 + 0.78, qy, fz0 + 2.28), (rx0 + 1.32, qy, fz0 + 2.28), (rx0 + 1.32, qy, fz0 + 2.54), (rx0 + 0.78, qy, fz0 + 2.54), mi=19)
                                    if rw >= 7.8:
                                        add_box(bm, rx1 - 2.00, rx1 - 1.58, sy_p, sy_p + 0.03, fz0 + 1.15, fz0 + 1.95, mi=18)
                                        add_uv_quad(bm, uv_wing, (rx1 - 2.00, qy, fz0 + 1.15), (rx1 - 1.58, qy, fz0 + 1.15), (rx1 - 1.58, qy, fz0 + 1.95), (rx1 - 2.00, qy, fz0 + 1.95), mi=18)
                                else:
                                    add_uv_quad(bm, uv_wing, (rx0 + 1.32, qy, fz0 + 2.28), (rx0 + 0.78, qy, fz0 + 2.28), (rx0 + 0.78, qy, fz0 + 2.54), (rx0 + 1.32, qy, fz0 + 2.54), mi=19)
                                    if rw >= 7.8:
                                        add_box(bm, rx1 - 2.00, rx1 - 1.58, sy_p, sy_p + 0.03, fz0 + 1.15, fz0 + 1.95, mi=18)
                                        add_uv_quad(bm, uv_wing, (rx1 - 1.58, qy, fz0 + 1.15), (rx1 - 2.00, qy, fz0 + 1.15), (rx1 - 2.00, qy, fz0 + 1.95), (rx1 - 1.58, qy, fz0 + 1.95), mi=18)
                            if ri % 2 == 1 and r_kind == "classroom":
                                hy_f = wy - 0.14 if side == "S" else wy + 0.01
                                add_box(bm, rx0 + 1.66, rx0 + 1.98, hy_f, hy_f + 0.13, fz0 + 0.90, fz0 + 1.56, mi=14)
                    else:
                        ops.append((rx0 + 0.75, rx0 + rw * 0.46, wz0, wz1, "win"))
                        ops.append((rx0 + rw * 0.54, rx1 - 0.75, wz0, wz1, "win"))
                        if add_ac and fi >= 1:
                            ay = wy - 0.34 if side == "S" else wy + 0.04
                            add_ac_unit_with_cage(bm, rx0 + rw * 0.5 - 0.40, rx0 + rw * 0.5 + 0.40, ay, ay + 0.32, fz0 + 0.25, fz0 + 0.80, mi_ac=8, mi_cage=7, face_dir=side)
                ops = _merge_extra_ops(ops, side, fi)
                add_punched_wall_segment(bm, x0, x1, c_in, c_out, fz0, fz1, ops, True, 0, 2, 3, mi_sill=9 if is_cor else 1, add_curtain_mi=10 if not is_cor else None)

            # End gable walls (W & E) — optionally open wide archways connecting stepped wings!
            for gx, c_in, c_out, is_open in ((x0, x0 + WALL_EXT, x0, open_west_gable), (x1, x1 - WALL_EXT, x1, open_east_gable)):
                if is_open:
                    ops_g = [(room_y0 + 0.8, room_y1 - 0.8, fz0, fz1 - 0.28, "open")]
                else:
                    ops_g = [(room_y0 + 1.4, room_y1 - 1.4, wz0, wz1, "win")] if (gable_windows and room_depth > 4.2) else []
                add_punched_wall_segment(bm, room_y0, room_y1, c_in, c_out, fz0, fz1, ops_g, False, 0, 2, 3, mi_sill=1)

            # Interior dividing walls (skip on open_1f_corridor_wall 1F!) + shared room instances
            if not (open_1f_corridor_wall and fi == 0):
                for ri in range(1, n_rooms):
                    px = x0 + ri * rw
                    add_box(bm, px - WALL_INT * 0.5, px + WALL_INT * 0.5, room_y0 + WALL_EXT, room_y1 - WALL_EXT, fz0, fz1, mi=5)

            if populate_classrooms and room_depth >= 5.2:
                sx = max(0.65, (rw - 0.65) / 8.4)
                sy = max(0.65, (room_depth - 0.70) / 6.8)
                sz = max(0.85, (fz1 - fz0) / 3.55)
                for ri in range(n_rooms):
                    r_kind = room_plan(fi, ri, n_rooms) if room_plan is not None else "classroom"
                    if r_kind == "empty":
                        continue
                    cx = x0 + (ri + 0.5) * rw
                    cy = 0.5 * (room_y0 + room_y1)
                    rot_z = 0.0 if corridor_side == "S" else math.pi
                    if r_kind == "restroom" and wc_mesh is not None:
                        place_classroom_instance(wc_mesh, f"{name}_WC_F{fi + 1}_{ri + 1}", (cx, cy, fz0), rot_z, col, (sx, sy, sz))
                    elif r_kind == "office" and off_mesh is not None:
                        place_classroom_instance(off_mesh, f"{name}_Office_F{fi + 1}_{ri + 1}", (cx, cy, fz0), rot_z, col, (sx, sy, sz))
                    elif cls_mesh is not None:
                        place_classroom_instance(cls_mesh, f"{name}_Cls_F{fi + 1}_{ri + 1}", (cx, cy, fz0), rot_z, col, (sx, sy, sz))
                        placed_cls += 1

        else:  # NS orientation
            ta, tb = corridor_trim_u if corridor_trim_u is not None else (y0, y1)
            for side in ("W", "E"):
                if corridor_side not in (side, "BOTH"):
                    continue
                cx_edge = x0 + 0.20 if side == "W" else x1 - 0.20
                for ri in range(n_rooms + 1):
                    cy = max(y0 + 0.22, min(y1 - 0.22, y0 + ri * rw))
                    if cy < ta - 0.25 or cy > tb + 0.25:
                        continue
                    add_box(bm, cx_edge - 0.20, cx_edge + 0.20, cy - 0.20, cy + 0.20, fz0, fz1, mi=0)
                if fi >= 1:
                    if rail_style == "concrete":
                        px_a = x0 if side == "W" else x1 - 0.20
                        add_box(bm, px_a, px_a + 0.20, ta, tb, fz0, fz0 + PARAPET_H, mi=0)
                        add_box(bm, px_a - 0.03, px_a + 0.23, ta - 0.03, tb + 0.03, fz0 + PARAPET_H, fz0 + PARAPET_H + 0.08, mi=1)
                    else:
                        rx = x0 + 0.14 if side == "W" else x1 - 0.14
                        add_box(bm, rx - 0.10, rx + 0.10, ta, tb, fz0, fz0 + 0.14, mi=0)
                        add_vertical_picket_railing(bm, (rx, ta + 0.2), (rx, tb - 0.2), fz0 + 0.14, height=1.02, step=0.30, mi=7)

            for side, wx in (("W", room_x0), ("E", room_x1)):
                is_cor = corridor_side in (side, "BOTH")
                c_in = wx + WALL_EXT if side == "W" else wx - WALL_EXT
                c_out = wx
                ops = []
                for ri in range(n_rooms):
                    ry0 = y0 + ri * rw
                    ry1 = ry0 + rw
                    r_kind = room_plan(fi, ri, n_rooms) if room_plan is not None else "classroom"
                    if is_cor:
                        if open_1f_corridor_wall and fi == 0:
                            ops.append((ry0 + 0.65, ry1 - 0.65, fz0, fz1 - 0.25, "open"))
                        else:
                            ops.append((ry0 + 0.55, ry0 + 1.55, fz0, dz1, "door"))
                            ops.append((ry1 - 1.55, ry1 - 0.55, fz0, dz1, "door"))
                            ops.append((ry0 + 2.05, ry1 - 2.05, wz0, wz1, "win"))
                            sx_p = wx - 0.04 if side == "W" else wx + 0.01
                            if r_kind == "restroom":
                                add_box(bm, sx_p, sx_p + 0.03, ry0 + 0.75, ry0 + 1.35, fz0 + 2.28, fz0 + 2.54, mi=16)
                                add_box(bm, sx_p, sx_p + 0.03, ry1 - 1.35, ry1 - 0.75, fz0 + 2.28, fz0 + 2.54, mi=17)
                            elif r_kind == "office":
                                add_box(bm, sx_p, sx_p + 0.03, ry0 + 0.75, ry0 + 1.45, fz0 + 2.28, fz0 + 2.54, mi=15)
                            elif r_kind == "classroom":
                                add_box(bm, sx_p, sx_p + 0.03, ry0 + 0.78, ry0 + 1.32, fz0 + 2.28, fz0 + 2.54, mi=19)
                                qx = wx - 0.045 if side == "W" else wx + 0.045
                                if side == "W":
                                    add_uv_quad(bm, uv_wing, (qx, ry0 + 1.32, fz0 + 2.28), (qx, ry0 + 0.78, fz0 + 2.28), (qx, ry0 + 0.78, fz0 + 2.54), (qx, ry0 + 1.32, fz0 + 2.54), mi=19)
                                    if rw >= 7.8:
                                        add_box(bm, sx_p, sx_p + 0.03, ry1 - 2.00, ry1 - 1.58, fz0 + 1.15, fz0 + 1.95, mi=18)
                                        add_uv_quad(bm, uv_wing, (qx, ry1 - 1.58, fz0 + 1.15), (qx, ry1 - 2.00, fz0 + 1.15), (qx, ry1 - 2.00, fz0 + 1.95), (qx, ry1 - 1.58, fz0 + 1.95), mi=18)
                                else:
                                    add_uv_quad(bm, uv_wing, (qx, ry0 + 0.78, fz0 + 2.28), (qx, ry0 + 1.32, fz0 + 2.28), (qx, ry0 + 1.32, fz0 + 2.54), (qx, ry0 + 0.78, fz0 + 2.54), mi=19)
                                    if rw >= 7.8:
                                        add_box(bm, sx_p, sx_p + 0.03, ry1 - 2.00, ry1 - 1.58, fz0 + 1.15, fz0 + 1.95, mi=18)
                                        add_uv_quad(bm, uv_wing, (qx, ry1 - 2.00, fz0 + 1.15), (qx, ry1 - 1.58, fz0 + 1.15), (qx, ry1 - 1.58, fz0 + 1.95), (qx, ry1 - 2.00, fz0 + 1.95), mi=18)
                            if ri % 2 == 1 and r_kind == "classroom":
                                hx_f = wx - 0.14 if side == "W" else wx + 0.01
                                add_box(bm, hx_f, hx_f + 0.13, ry0 + 1.66, ry0 + 1.98, fz0 + 0.90, fz0 + 1.56, mi=14)
                    else:
                        ops.append((ry0 + 0.75, ry0 + rw * 0.46, wz0, wz1, "win"))
                        ops.append((ry0 + rw * 0.54, ry1 - 0.75, wz0, wz1, "win"))
                        if add_ac and fi >= 1:
                            ax = wx - 0.34 if side == "W" else wx + 0.04
                            add_ac_unit_with_cage(bm, ax, ax + 0.32, ry0 + rw * 0.5 - 0.40, ry0 + rw * 0.5 + 0.40, fz0 + 0.25, fz0 + 0.80, mi_ac=8, mi_cage=7, face_dir=side)
                ops = _merge_extra_ops(ops, side, fi)
                add_punched_wall_segment(bm, y0, y1, c_in, c_out, fz0, fz1, ops, False, 0, 2, 3, mi_sill=9 if is_cor else 1, add_curtain_mi=10 if not is_cor else None)

            for gy, c_in, c_out, is_open in ((y0, y0 + WALL_EXT, y0, open_west_gable), (y1, y1 - WALL_EXT, y1, open_east_gable)):
                if is_open:
                    ops_g = [(room_x0 + 0.8, room_x1 - 0.8, fz0, fz1 - 0.28, "open")]
                else:
                    ops_g = [(room_x0 + 1.4, room_x1 - 1.4, wz0, wz1, "win")] if (gable_windows and room_depth > 4.2) else []
                add_punched_wall_segment(bm, room_x0, room_x1, c_in, c_out, fz0, fz1, ops_g, True, 0, 2, 3, mi_sill=1)

            if not (open_1f_corridor_wall and fi == 0):
                for ri in range(1, n_rooms):
                    py = y0 + ri * rw
                    add_box(bm, room_x0 + WALL_EXT, room_x1 - WALL_EXT, py - WALL_INT * 0.5, py + WALL_INT * 0.5, fz0, fz1, mi=5)

            if populate_classrooms and room_depth >= 5.2:
                sx = max(0.65, (rw - 0.65) / 8.4)
                sy = max(0.65, (room_depth - 0.70) / 6.8)
                sz = max(0.85, (fz1 - fz0) / 3.55)
                for ri in range(n_rooms):
                    r_kind = room_plan(fi, ri, n_rooms) if room_plan is not None else "classroom"
                    if r_kind == "empty":
                        continue
                    cx = 0.5 * (room_x0 + room_x1)
                    cy = y0 + (ri + 0.5) * rw
                    rot_z = math.pi * 0.5 if corridor_side == "E" else -math.pi * 0.5
                    if r_kind == "restroom" and wc_mesh is not None:
                        place_classroom_instance(wc_mesh, f"{name}_WC_F{fi + 1}_{ri + 1}", (cx, cy, fz0), rot_z, col, (sx, sy, sz))
                    elif r_kind == "office" and off_mesh is not None:
                        place_classroom_instance(off_mesh, f"{name}_Office_F{fi + 1}_{ri + 1}", (cx, cy, fz0), rot_z, col, (sx, sy, sz))
                    elif cls_mesh is not None:
                        place_classroom_instance(cls_mesh, f"{name}_Cls_F{fi + 1}_{ri + 1}", (cx, cy, fz0), rot_z, col, (sx, sy, sz))
                        placed_cls += 1

    obj = make_mesh_obj(bm, name, mats, col, cast_shadow=True)
    return obj, placed_cls


def build_stairwell_core(bm, cx, cy, z0, floors, mi_wall, mi_step, mi_rail, mi_glass, w=4.2, d=6.8, floor_start=0):
    """Real multi-flight dog-leg concrete staircase with half-landings & tubular handrails."""
    hw, hd = w * 0.5, d * 0.5
    flight_w = (w - 0.45) * 0.5
    for fi in range(floors):
        fz0 = FLOOR_Z[floor_start + fi]
        fz1 = FLOOR_Z[floor_start + fi + 1]
        fm = 0.5 * (fz0 + fz1)
        # Solid bottom & intermediate landing slabs
        add_box(bm, cx - hw + 0.15, cx + hw - 0.15, cy - hd + 0.15, cy - hd + 1.52, fz0 - 0.16, fz0 + 0.02, mi=mi_step)
        add_box(bm, cx - hw + 0.15, cx + hw - 0.15, cy + hd - 1.52, cy + hd - 0.15, fm - 0.16, fm + 0.02, mi=mi_step)
        # Solid exterior west backing wall ONLY (east corridor-entry side stays OPEN so corridor walks into stairs!)
        add_box(bm, cx - hw + 0.08, cx - hw + 0.24, cy - hd + 0.15, cy + hd - 0.15, fz0, fz1, mi=mi_wall)
        # Thin horizontal safety rail on open east edge at intermediate landing only
        add_box(bm, cx + hw - 0.14, cx + hw - 0.08, cy + hd - 1.52, cy + hd - 0.15, fm + 0.98, fm + 1.04, mi=mi_rail)
        add_box(bm, cx + hw - 0.14, cx + hw - 0.08, cy + hd - 1.48, cy + hd - 1.42, fm, fm + 1.02, mi=mi_rail)
        add_box(bm, cx + hw - 0.14, cx + hw - 0.08, cy + hd - 0.24, cy + hd - 0.18, fm, fm + 1.02, mi=mi_rail)
        # 8 steps up west flight, 8 steps up east flight (full-height solid stepped risers down to slab!)
        n_steps = 8
        dy = (d - 3.0) / n_steps
        dz = (fm - fz0) / n_steps
        for s in range(n_steps):
            sy = cy - hd + 1.5 + s * dy
            add_box(bm, cx - hw + 0.22, cx - 0.18, sy, sy + dy + 0.02, fz0, fz0 + (s + 1) * dz, mi=mi_step)
            add_box(bm, cx + 0.18, cx + hw - 0.22, sy, sy + dy + 0.02, fm, fm + (n_steps - s) * dz, mi=mi_step)
        # Central guardrail posts & continuous top rail
        add_box(bm, cx - 0.04, cx + 0.04, cy - hd + 1.5, cy + hd - 1.5, fm + 0.85, fm + 0.92, mi=mi_rail)
        add_box(bm, cx - 0.04, cx + 0.04, cy - hd + 1.5, cy + hd - 1.5, fz0 + 1.05, fz0 + 1.12, mi=mi_rail)
        for py in (cy - hd + 1.6, cy, cy + hd - 1.6):
            add_box(bm, cx - 0.03, cx + 0.03, py - 0.03, py + 0.03, fz0, fm + 0.90, mi=mi_rail)


# ---------------------------------------------------------------------------
# Instanced Multi-Branch Botanical Tree Factory (NO Faceted Lollipops!)
# ---------------------------------------------------------------------------
def get_or_build_tree_mesh(variant, bank):
    """Build realistic multi-branch botanical trees/shrubs using alpha-masked leaf cards (ZERO blobby icospheres!)."""
    name = f"Arch_Shared_Tree_{variant}_Mesh"
    if name in bpy.data.meshes:
        return bpy.data.meshes[name]

    mats = [bank["bark"], bank["leaf_card_camphor"], bank["leaf_card_bright"], bank["leaf_card_photinia"]]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    rng = random.Random({"camphor": 101, "courtyard": 202, "shrub_green": 303, "shrub_red": 404}[variant])

    def _add_limb(p0, p1, r0, r1, segs=7):
        v_dir = p1 - p0
        if v_dir.length < 0.08:
            return
        mid = (p0 + p1) * 0.5
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=v_dir.length)
        quat = v_dir.to_track_quat("Z", "Y")
        bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ quat.to_matrix().to_4x4(), verts=ret["verts"])
        _set_faces_mat(bm, ret["verts"], 0, smooth=True)

    def _add_leaf_card_cluster(center, size, mi, n_cards=2):
        """Adds crossed organically tilted UV-mapped botanical leaf-card quads."""
        cx, cy, cz = center
        hs = size * 0.5
        for k in range(n_cards):
            yaw = rng.uniform(0.0, math.pi * 2.0) + k * (math.pi / max(1, n_cards))
            pitch = rng.uniform(-0.55, 0.55)
            roll = rng.uniform(-0.45, 0.45)
            rot = Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(pitch, 4, "X") @ Matrix.Rotation(roll, 4, "Y")
            tr = Matrix.Translation((cx, cy, cz)) @ rot
            pts = [
                tr @ Vector((-hs, 0.0, -hs)),
                tr @ Vector((hs, 0.0, -hs)),
                tr @ Vector((hs, 0.0, hs)),
                tr @ Vector((-hs, 0.0, hs)),
            ]
            add_uv_quad(bm, uv, pts[0], pts[1], pts[2], pts[3], mi=mi)

    if variant == "camphor":
        # Mature camphor (香樟) with flared root collar, forked primary/secondary limbs & 220 botanical leaf cards
        add_cyl(bm, 0.0, 0.0, 0.0, 0.65, 0.42, 0.32, segs=10, mi=0)
        add_cyl(bm, 0.0, 0.0, 0.60, 3.45, 0.32, 0.21, segs=10, mi=0)
        primary = [
            (Vector((0.0, 0.0, 3.0)), Vector((1.55, 1.05, 5.15))),
            (Vector((0.0, 0.0, 2.9)), Vector((-1.45, 0.92, 4.95))),
            (Vector((0.0, 0.0, 3.1)), Vector((0.30, -1.60, 5.10))),
            (Vector((0.0, 0.0, 3.2)), Vector((-0.95, -1.10, 5.45))),
            (Vector((0.0, 0.0, 3.3)), Vector((1.10, -0.75, 5.55))),
            (Vector((0.0, 0.0, 3.4)), Vector((0.05, 0.15, 6.25))),
        ]
        canopy_anchors = []
        for p0, p1 in primary:
            _add_limb(p0, p1, 0.15, 0.075, segs=7)
            canopy_anchors.append(p1)
            # 2 secondary sub-branches per primary limb
            for sb in range(2):
                ang = rng.uniform(0.0, math.pi * 2.0)
                p2 = p1 + Vector((math.cos(ang) * rng.uniform(0.9, 1.45), math.sin(ang) * rng.uniform(0.9, 1.45), rng.uniform(0.45, 1.15)))
                _add_limb(p1, p2, 0.072, 0.032, segs=5)
                canopy_anchors.append(p2)
        # Populate 110 crossed leaf-card pairs (220 botanical cards) around branch tips
        for i in range(110):
            anch = canopy_anchors[i % len(canopy_anchors)]
            pos = anch + Vector((rng.uniform(-1.35, 1.35), rng.uniform(-1.35, 1.35), rng.uniform(-0.75, 1.15)))
            pos.z = max(3.6, pos.z)
            sz = rng.uniform(1.15, 1.85)
            mi = 2 if (pos.z > 6.1 or rng.random() > 0.58) else 1
            _add_leaf_card_cluster(pos, sz, mi, n_cards=2)

    elif variant == "courtyard":
        # Slender airy courtyard deciduous tree (official_banner_202504_a.jpg) w/ 140 botanical leaf cards
        add_cyl(bm, 0.0, 0.0, 0.0, 3.5, 0.21, 0.11, segs=9, mi=0)
        tips = []
        for k in range(5):
            ang = k * (2.0 * math.pi / 5.0) + rng.uniform(-0.2, 0.2)
            p0 = Vector((0.0, 0.0, 3.1 + k * 0.08))
            p1 = Vector((math.cos(ang) * 1.15, math.sin(ang) * 1.15, rng.uniform(4.7, 5.7)))
            _add_limb(p0, p1, 0.095, 0.04, segs=6)
            tips.append(p1)
        tips.append(Vector((0.0, 0.0, 5.9)))
        for i in range(70):
            anch = tips[i % len(tips)]
            pos = anch + Vector((rng.uniform(-1.05, 1.05), rng.uniform(-1.05, 1.05), rng.uniform(-0.65, 0.95)))
            pos.z = max(3.7, pos.z)
            sz = rng.uniform(0.95, 1.50)
            mi = 2 if (pos.z > 5.4 or i % 2 == 0) else 1
            _add_leaf_card_cluster(pos, sz, mi, n_cards=2)

    else:
        # Lush ornamental shrub (green or burgundy red-tip photinia) w/ 48 crossed botanical leaf cards
        mi_leaf = 3 if variant == "shrub_red" else 1
        for i in range(24):
            ang = i * 2.399
            rad = rng.uniform(0.05, 0.56)
            pos = Vector((math.cos(ang) * rad, math.sin(ang) * rad, rng.uniform(0.24, 0.72) - rad * 0.18))
            _add_leaf_card_cluster(pos, rng.uniform(0.56, 0.86), mi_leaf, n_cards=2)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    return mesh
