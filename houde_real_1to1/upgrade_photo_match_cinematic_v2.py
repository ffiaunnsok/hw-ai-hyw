"""
Cinematic / AAA-grade photo-matched upgrade for 江西省赣州市厚德外国语学校（兴国路校区）
Grounded directly in:
- User reference photo IMG_20260501_191436.jpg (taken from East skybridge railing at twilight)
- User viewport reference image_bdedba.jpg (looking N/NW across badminton hall & courtyard)
- PR #2 (bab82dd) OSM-verified geometry inside houde_real_1to1.blend

What this idempotent script upgrades:
1. Procedural PBR Weathering & Micro-Detail (AO grime, vertical rain streaks, standing-seam blue roof bump,
   wet/asphalt evening specular variation, painted slate-grey balcony railing steel, lush camphor foliage).
2. Collection `05E_PhotoMatch_Cinematic_V2`:
   - 16 lush multi-tier branching subtropical camphor trees in the courtyard & apron (0 clipping)
   - Outdoor badminton court lines & walkway edge markings below the skybridge
   - Dense 3D split AC outdoor condenser units & rainwater downpipes on courtyard-facing 4F facades
   - Procedurally painted campus mural texture (packed into .blend) + rooftop steel penthouse frame
   - Warm 3000K campus streetlamps with soft evening light pools
   - Real-world Ganzhou twilight skyline: 财富广场 (Fortune Plaza) Twin Towers w/ vertical sign,
     amber-lit far-left tower, center stepped glass office tower, golden-crown & red-LED right towers
3. Twilight Sunset Sky World Shader (pink-amber horizon -> steel-blue zenith) + AgX color management.
4. Dual 1600x900 EEVEE verification renders:
   - real_28_skybridge_twilight_photo_match.png (matches IMG_20260501_191436.jpg balcony view)
   - real_29_courtyard_cinematic_overview.png (matches image_bdedba.jpg elevated angle)
"""

import math
import os
import random
import shutil
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.environ.get("HOUDE_BLEND_PATH", os.path.join(HERE, "houde_real_1to1.blend"))
OUT_DIR = os.path.dirname(BLEND_PATH)
BACKUP_PATH = BLEND_PATH + ".bak_before_cinematic_v2"

# Exact coordinate anchors from arch_common.py (PR #2 bab82dd)
FLOOR_Z = [0.0, 4.0, 7.8, 11.6, 15.4, 19.2]
OSM_TWIN_E = (-36.96, 5.66, -18.20, -3.65)
OSM_TWIN_W = (-85.90, -43.29, -18.35, -3.81)
BADM_NORTH = (8.30, 18.83, -0.02, 19.08)
BADM_SOUTH = (8.30, 24.38, -26.09, -0.02)
EAST2_OUTER = (31.20, 77.60, -44.20, -0.60)
SKYBRIDGE_E12 = (34.35, 38.80, -0.60, 24.30)
SKYBRIDGE_E23 = (31.70, 36.55, -70.60, -44.20)
ELEM_EAST = (-19.14, 8.06, 4.33, 18.89)


def get_or_reset_collection(name):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        return col
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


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


def add_cyl(bm, cx, cy, z0, z1, r0, r1=None, segs=12, mi=0, smooth=True):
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
    vb = [bm.verts.new((x, y, z0)) for x, y in pts]
    vt = [bm.verts.new((x, y, z1)) for x, y in pts]
    try:
        bm.faces.new(vt).material_index = mi
        bm.faces.new(vb[::-1]).material_index = mi
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new([vb[i], vb[j], vt[j], vt[i]]).material_index = mi
    except ValueError:
        pass


def add_uv_quad(bm, uv_layer, p00, p10, p11, p01, mi=0):
    v0 = bm.verts.new(p00)
    v1 = bm.verts.new(p10)
    v2 = bm.verts.new(p11)
    v3 = bm.verts.new(p01)
    try:
        f = bm.faces.new([v0, v1, v2, v3])
        f.material_index = mi
        for loop, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
            loop[uv_layer].uv = uv
    except ValueError:
        pass


def make_mesh_obj(bm, name, mats, col, cast_shadow=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = cast_shadow
    col.objects.link(obj)
    return obj


def find_cn_font():
    for path in (
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\STZHONGS.TTF",
        r"C:\Windows\Fonts\simhei.ttf",
    ):
        if os.path.exists(path):
            try:
                return bpy.data.fonts.load(path, check_existing=True)
            except Exception:
                pass
    return None


def make_text_obj(name, body, loc, size, extrude, mat, col, rot=(math.pi / 2.0, 0.0, 0.0), space_char=1.12):
    cd = bpy.data.curves.new(name=name + "_Data", type="FONT")
    cd.body = body
    cd.size = size
    cd.extrude = extrude
    cd.bevel_depth = min(0.015, extrude * 0.15)
    cd.align_x = "CENTER"
    cd.align_y = "CENTER"
    cd.space_character = space_char
    font = find_cn_font()
    if font is not None:
        cd.font = font
    cd.materials.append(mat)
    obj = bpy.data.objects.new(name, cd)
    obj.location = Vector(loc)
    obj.rotation_euler = rot
    col.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# 1. Procedural PBR Weathering & Material Upgrades (Blender 5.2 Clean)
# ---------------------------------------------------------------------------
def _find_principled(mat):
    if not mat or not mat.use_nodes:
        return None
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            return n
    return None


def add_ao_and_rain_streaks(mat, base_a, base_b, grime_col=(0.40, 0.41, 0.39), rough_min=0.52, rough_max=0.84, bump_str=0.22):
    bsdf = _find_principled(mat)
    if not bsdf:
        return
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Macro plaster/stucco variation
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.28
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    r_wall = nt.nodes.new("ShaderNodeValToRGB")
    r_wall.color_ramp.elements[0].position = 0.25
    r_wall.color_ramp.elements[0].color = (*base_a, 1.0)
    r_wall.color_ramp.elements[1].position = 0.78
    r_wall.color_ramp.elements[1].color = (*base_b, 1.0)
    nt.links.new(n_macro.outputs["Fac"], r_wall.inputs["Fac"])

    # Vertical rain-streak grime (stretched along X/Y, compressed along Z)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.8, 1.8, 0.14)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    n_streak = nt.nodes.new("ShaderNodeTexNoise")
    n_streak.inputs["Scale"].default_value = 1.6
    n_streak.inputs["Detail"].default_value = 5.0
    nt.links.new(mp.outputs["Vector"], n_streak.inputs["Vector"])

    r_streak = nt.nodes.new("ShaderNodeValToRGB")
    r_streak.color_ramp.elements[0].position = 0.56
    r_streak.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    r_streak.color_ramp.elements[1].position = 0.86
    r_streak.color_ramp.elements[1].color = (0.28, 0.28, 0.28, 1.0)
    nt.links.new(n_streak.outputs["Fac"], r_streak.inputs["Fac"])

    mix_streak = nt.nodes.new("ShaderNodeMix")
    mix_streak.data_type = "RGBA"
    mix_streak.blend_type = "MIX"
    mix_streak.inputs["B"].default_value = (*grime_col, 1.0)
    nt.links.new(r_streak.outputs["Color"], mix_streak.inputs["Factor"])
    nt.links.new(r_wall.outputs["Color"], mix_streak.inputs["A"])

    # Ambient Occlusion crevice darkening
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 2.4
    nt.links.new(mix_streak.outputs["Result"], ao.inputs["Color"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.42
    nt.links.new(mix_streak.outputs["Result"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    # Roughness variation
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = rough_min
    mr.inputs["To Max"].default_value = rough_max
    nt.links.new(n_macro.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    # Fine stucco bump
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(n_macro.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _has_image_tex(mat):
    return mat and mat.use_nodes and any(n.type == "TEX_IMAGE" for n in mat.node_tree.nodes)


def upgrade_existing_materials():
    # Preserve P2 seamless PBR image-textured walls when present; fallback to procedural AO/rain streaks
    if "Arch_Historic_CreamStucco" in bpy.data.materials and not _has_image_tex(bpy.data.materials["Arch_Historic_CreamStucco"]):
        add_ao_and_rain_streaks(
            bpy.data.materials["Arch_Historic_CreamStucco"],
            (0.76, 0.74, 0.69), (0.86, 0.84, 0.79), grime_col=(0.33, 0.34, 0.32),
            rough_min=0.58, rough_max=0.88, bump_str=0.26,
        )
    if "Arch_East_WhiteStonePaint" in bpy.data.materials and not _has_image_tex(bpy.data.materials["Arch_East_WhiteStonePaint"]):
        add_ao_and_rain_streaks(
            bpy.data.materials["Arch_East_WhiteStonePaint"],
            (0.83, 0.84, 0.83), (0.91, 0.91, 0.90), grime_col=(0.42, 0.43, 0.42),
            rough_min=0.46, rough_max=0.76, bump_str=0.20,
        )

    # Painted cool slate-grey steel railing matching IMG_20260501_191436.jpg foreground
    if "Arch_Metal_DarkRail" in bpy.data.materials:
        bsdf = _find_principled(bpy.data.materials["Arch_Metal_DarkRail"])
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.28, 0.31, 0.34, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.52
            bsdf.inputs["Roughness"].default_value = 0.34
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.25

    # Standing-seam blue metal roof with crisp procedural seam ribs
    if "Arch_Roof_CeruleanMetal" in bpy.data.materials:
        mat = bpy.data.materials["Arch_Roof_CeruleanMetal"]
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.12, 0.39, 0.68, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.62
        bsdf.inputs["Roughness"].default_value = 0.30
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.30
        tc = nt.nodes.new("ShaderNodeTexCoord")
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type = "BANDS"
        wv.bands_direction = "Y"
        wv.inputs["Scale"].default_value = 2.6
        wv.inputs["Distortion"].default_value = 0.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.45
        bump.inputs["Distance"].default_value = 0.03
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
        nt.links.new(wv.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Evening courtyard asphalt / concrete sheen (preserve P2 seamless PBR maps when already loaded!)
    for gname in ("Arch_Ground_ConcretePlaza", "Arch_Ground_LightGranite"):
        if gname in bpy.data.materials and not _has_image_tex(bpy.data.materials[gname]):
            mat = bpy.data.materials[gname]
            nt = mat.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            tc = nt.nodes.new("ShaderNodeTexCoord")
            n = nt.nodes.new("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value = 0.45
            n.inputs["Detail"].default_value = 6.0
            n.inputs["Roughness"].default_value = 0.68
            r_col = nt.nodes.new("ShaderNodeValToRGB")
            r_col.color_ramp.elements[0].position = 0.25
            r_col.color_ramp.elements[0].color = (0.19, 0.20, 0.22, 1.0) if "Concrete" in gname else (0.34, 0.35, 0.36, 1.0)
            r_col.color_ramp.elements[1].position = 0.78
            r_col.color_ramp.elements[1].color = (0.31, 0.32, 0.34, 1.0) if "Concrete" in gname else (0.48, 0.49, 0.50, 1.0)
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["To Min"].default_value = 0.26
            mr.inputs["To Max"].default_value = 0.68
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.22
            bump.inputs["Distance"].default_value = 0.012
            nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
            nt.links.new(n.outputs["Fac"], r_col.inputs["Fac"])
            nt.links.new(r_col.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(n.outputs["Fac"], mr.inputs["Value"])
            nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
            nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Rich subtropical camphor leaves
    for lname, c0, c1 in (
        ("Arch_Tree_LeafDark", (0.04, 0.14, 0.04), (0.09, 0.25, 0.07)),
        ("Arch_Tree_LeafBright", (0.07, 0.22, 0.05), (0.15, 0.36, 0.09)),
    ):
        if lname in bpy.data.materials:
            mat = bpy.data.materials[lname]
            nt = mat.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            tc = nt.nodes.new("ShaderNodeTexCoord")
            n = nt.nodes.new("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value = 4.2
            n.inputs["Detail"].default_value = 6.0
            r = nt.nodes.new("ShaderNodeValToRGB")
            r.color_ramp.elements[0].position = 0.25
            r.color_ramp.elements[0].color = (*c0, 1.0)
            r.color_ramp.elements[1].position = 0.78
            r.color_ramp.elements[1].color = (*c1, 1.0)
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.42
            bump.inputs["Distance"].default_value = 0.025
            bsdf.inputs["Roughness"].default_value = 0.56
            if "Subsurface Weight" in bsdf.inputs:
                bsdf.inputs["Subsurface Weight"].default_value = 0.18
            nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
            nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
            nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def make_pbr_mat(name, color, rough=0.5, metallic=0.0, emit_col=None, emit_str=0.0):
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if emit_col is not None and emit_str > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emit_col, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_mural_texture_mat():
    """Loads high-res PIL campus mural texture from textures_photo_match/ (falls back to procedural if missing)."""
    name = "Cine_EastWall_CampusMural"
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    img_name = "tex_eastwall_mural_cine.png"
    mural_path = os.path.join(HERE, "textures_photo_match", img_name)
    if os.path.exists(mural_path):
        img = bpy.data.images.load(mural_path, check_existing=True)
        try:
            img.pack()
        except Exception:
            pass
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.72
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat

    w, h = 512, 256
    if img_name in bpy.data.images:
        img = bpy.data.images[img_name]
    else:
        img = bpy.data.images.new(img_name, width=w, height=h, alpha=False)

    pixels = [0.0] * (w * h * 4)
    for y in range(h):
        ny = y / float(h)
        for x in range(w):
            nx = x / float(w)
            # Soft pale blue-white background
            r, g, b = 0.80, 0.84, 0.86
            # Subtle bottom green hills curve
            hill1 = 0.16 + 0.10 * math.sin(nx * math.pi * 2.2 + 0.4)
            hill2 = 0.11 + 0.07 * math.cos(nx * math.pi * 3.1)
            if ny < hill2:
                r, g, b = 0.24, 0.48, 0.24
            elif ny < hill1:
                r, g, b = 0.36, 0.60, 0.34
            # Painted leafy tree silhouette on right side
            dx_t = (nx - 0.84) * 1.9
            dy_t = ny - 0.48
            if abs(nx - 0.84) < 0.025 and 0.10 < ny < 0.46:
                r, g, b = 0.28, 0.24, 0.20
            elif (dx_t * dx_t + dy_t * dy_t) < 0.13 + 0.03 * math.sin(nx * 28.0) * math.cos(ny * 22.0):
                r, g, b = 0.20, 0.46, 0.20
            # Decorative painted text-banner blocks on left-center matching photo proportions
            if 0.18 < nx < 0.68 and 0.56 < ny < 0.72:
                if (int(nx * 46) % 3) != 0 and (int(ny * 24) % 2) == 0:
                    r, g, b = 0.16, 0.26, 0.38
            if 0.18 < nx < 0.62 and 0.38 < ny < 0.50:
                if (int(nx * 42) % 3) != 1 and (int(ny * 26) % 2) == 0:
                    r, g, b = 0.18, 0.36, 0.26

            idx = (y * w + x) * 4
            pixels[idx] = r
            pixels[idx + 1] = g
            pixels[idx + 2] = b
            pixels[idx + 3] = 1.0

    img.pixels.foreach_set(pixels)
    try:
        img.pack()
    except Exception:
        pass

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.72
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_lush_camphor_mesh(mat_bark, mat_leaf_d, mat_leaf_b):
    """Multi-tier branching subtropical camphor tree — rich layered organic silhouette, zero lollipop look."""
    name = "Cine_LushCamphor_Mesh"
    if name in bpy.data.meshes:
        return bpy.data.meshes[name]

    bm = bmesh.new()
    rng = random.Random(20260501)
    # Tapered organic trunk
    add_cyl(bm, 0.0, 0.0, 0.0, 2.2, 0.30, 0.22, segs=10, mi=0, smooth=True)
    add_cyl(bm, 0.0, 0.0, 2.0, 4.4, 0.22, 0.13, segs=8, mi=0, smooth=True)

    # 5 primary spreading limbs
    branch_tips = []
    for k in range(5):
        ang = k * (2.0 * math.pi / 5.0) + rng.uniform(-0.22, 0.22)
        dist = rng.uniform(1.8, 2.7)
        tx, ty = math.cos(ang) * dist, math.sin(ang) * dist
        tz = rng.uniform(4.8, 6.2)
        branch_tips.append((tx, ty, tz, rng.uniform(1.6, 2.2)))
        # Angled branch cylinder
        p0 = Vector((0.0, 0.0, 2.8))
        p1 = Vector((tx, ty, tz - 0.6))
        v = p1 - p0
        mid = 0.5 * (p0 + p1)
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=7, radius1=0.14, radius2=0.06, depth=v.length)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ v.to_track_quat("Z", "Y").to_matrix().to_4x4(), verts=ret["verts"])
        _set_faces_mat(bm, ret["verts"], 0, smooth=True)

    # Dense layered foliage sub-clusters around limbs & upper crown
    branch_tips.append((0.0, 0.0, 7.0, 2.5))
    branch_tips.append((0.5, -0.4, 6.3, 2.1))
    branch_tips.append((-0.7, 0.5, 6.0, 2.0))

    for i, (cx, cy, cz, rad) in enumerate(branch_tips):
        for j in range(3):
            ox = cx + rng.uniform(-0.9, 0.9)
            oy = cy + rng.uniform(-0.9, 0.9)
            oz = cz + rng.uniform(-0.5, 0.7)
            r_sub = rad * rng.uniform(0.55, 0.82)
            ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r_sub)
            for v in ret["verts"]:
                n = 0.86 + 0.24 * math.sin(v.co.x * 2.3 + i) * math.cos(v.co.y * 2.7 + j)
                v.co.x *= n * 1.18
                v.co.y *= n * 1.12
                v.co.z *= n * 0.72
                v.co += Vector((ox, oy, oz))
            mi = 1 if (i + j) % 2 == 0 else 2
            _set_faces_mat(bm, ret["verts"], mi, smooth=True)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_bark)
    mesh.materials.append(mat_leaf_d)
    mesh.materials.append(mat_leaf_b)
    return mesh


# ---------------------------------------------------------------------------
# 2. Build Photo-Matched Courtyard, Trees, AC Grid, Mural, Lamps & Skyline
# ---------------------------------------------------------------------------
def build_cinematic_upgrades():
    col = get_or_reset_collection("05E_PhotoMatch_Cinematic_V2")

    mat_bark = bpy.data.materials.get("Arch_Tree_Bark") or make_pbr_mat("Cine_Bark", (0.16, 0.12, 0.08), 0.90)
    mat_leaf_d = bpy.data.materials.get("Arch_Tree_LeafDark") or make_pbr_mat("Cine_LeafD", (0.04, 0.14, 0.04), 0.58)
    mat_leaf_b = bpy.data.materials.get("Arch_Tree_LeafBright") or make_pbr_mat("Cine_LeafB", (0.08, 0.24, 0.06), 0.56)
    mat_ac = make_pbr_mat("Cine_AC_Unit", (0.80, 0.81, 0.79), rough=0.45, metallic=0.10)
    mat_fan = make_pbr_mat("Cine_AC_FanGrille", (0.07, 0.08, 0.09), rough=0.65, metallic=0.35)
    mat_pipe = make_pbr_mat("Cine_RainPipe", (0.62, 0.64, 0.66), rough=0.42, metallic=0.25)
    mat_pole = make_pbr_mat("Cine_LampPole", (0.14, 0.16, 0.18), rough=0.35, metallic=0.80)
    mat_lamp_glow = make_pbr_mat("Cine_LampGlow_3000K", (1.0, 0.82, 0.45), rough=0.2, emit_col=(1.0, 0.78, 0.36), emit_str=14.0)
    mat_line = make_pbr_mat("Cine_CourtWhiteLine", (0.88, 0.89, 0.90), rough=0.55)
    mat_mural = create_mural_texture_mat()
    mat_win_warm = make_pbr_mat("Cine_WindowGlowWarm", (1.0, 0.85, 0.55), rough=0.15, emit_col=(1.0, 0.78, 0.42), emit_str=3.5)

    # A. Lush Camphor Trees filling courtyard view matching IMG_20260501_191436.jpg
    tree_mesh = create_lush_camphor_mesh(mat_bark, mat_leaf_d, mat_leaf_b)
    # Mathematically clear of buildings (Twin Wing E, Badminton Hall, Xingyao Hall, East 3)
    tree_positions = [
        # Right-midground lush canopy between Badminton Hall & Xingyao/East3
        (26.8, -32.0, 1.05), (27.4, -40.0, 1.15), (26.5, -48.5, 1.18), (22.0, -54.0, 1.08),
        (16.0, -55.0, 1.12), (10.5, -55.5, 1.18), (17.8, -46.0, 1.10), (-11.2, -41.0, 1.12),
        (-9.0, -34.0, 1.08), (-15.0, -28.0, 1.12), (-23.0, -26.0, 1.05),
        # Courtyard left edges (clear of badminton & volleyball courts)
        (11.0, -31.5, 0.92), (4.5, -24.5, 0.98), (-3.0, -23.0, 0.95),
        (18.5, -63.0, 1.06), (27.0, -61.0, 1.14),
    ]
    for i, (tx, ty, sc) in enumerate(tree_positions):
        o = bpy.data.objects.new(f"Cine_Camphor_{i:02d}", tree_mesh)
        o.location = (tx, ty, 0.05)
        o.rotation_euler = (0.0, 0.0, i * 1.37)
        o.scale = (sc, sc, sc * (0.94 + 0.12 * (i % 3)))
        o.visible_shadow = False
        col.objects.link(o)

    # B. Courtyard outdoor badminton court lines (shifted south clear of user-confirmed volleyball court!)
    bm_lines = bmesh.new()
    for cx, cy in ((13.5, -60.5),):
        hw, hl = 6.7, 3.05
        z0, z1 = 0.06, 0.085
        for p0, p1 in [
            ((cx - hw, cy - hl), (cx + hw, cy - hl)),
            ((cx - hw, cy + hl), (cx + hw, cy + hl)),
            ((cx - hw, cy - hl), (cx - hw, cy + hl)),
            ((cx + hw, cy - hl), (cx + hw, cy + hl)),
            ((cx, cy - hl), (cx, cy + hl)),
            ((cx - 1.98, cy - hl), (cx - 1.98, cy + hl)),
            ((cx + 1.98, cy - hl), (cx + 1.98, cy + hl)),
            ((cx - hw, cy - hl + 0.46), (cx + hw, cy - hl + 0.46)),
            ((cx - hw, cy + hl - 0.46), (cx + hw, cy + hl - 0.46)),
        ]:
            add_strip(bm_lines, p0, p1, 0.065, z0, z1, mi=0)
    make_mesh_obj(bm_lines, "Cine_Courtyard_BadmintonLines", [mat_line], col, cast_shadow=False)

    # C. Dense split AC outdoor units + rainwater downpipes + campus mural + penthouse frame on Twin Wing East
    bm_det = bmesh.new()
    uv = bm_det.loops.layers.uv.new("UVMap")
    tx0, tx1, ty0, ty1 = OSM_TWIN_E

    # Campus mural painted onto east end wall of Twin Wing East (facing skybridge!)
    add_uv_quad(
        bm_det, uv,
        (tx1 + 0.06, ty0 + 1.4, 2.2), (tx1 + 0.06, ty1 - 1.4, 2.2),
        (tx1 + 0.06, ty1 - 1.4, 7.6), (tx1 + 0.06, ty0 + 1.4, 7.6),
        mi=3,
    )
    # Metal rooftop signage frame on Twin Wing East stairwell penthouse (visible silhouette in photo)
    px0, px1 = tx1 - 6.0, tx1 - 0.4
    py0, py1 = ty0 + 1.0, ty0 + 9.2
    add_box(bm_det, px0, px1, py0, py1, FLOOR_Z[4], FLOOR_Z[4] + 3.2, mi=0)
    for rx in (px0 + 0.4, px1 - 0.4):
        add_box(bm_det, rx - 0.08, rx + 0.08, py0 + 0.8, py0 + 0.96, FLOOR_Z[4] + 3.2, FLOOR_Z[4] + 5.2, mi=2)
    add_box(bm_det, px0 + 0.4, px1 - 0.4, py0 + 0.8, py0 + 0.96, FLOOR_Z[4] + 4.9, FLOOR_Z[4] + 5.1, mi=2)
    add_box(bm_det, px0 + 0.4, px1 - 0.4, py0 + 0.8, py0 + 0.96, FLOOR_Z[4] + 4.1, FLOOR_Z[4] + 4.25, mi=2)

    # Dense AC outdoor units + protective mesh cages (空调外机防护网) along south face of Twin Wing East & Elementary East
    def _add_ac_cage_s(ax_c, wy_s, fz_c):
        add_box(bm_det, ax_c - 0.42, ax_c + 0.42, wy_s - 0.42, wy_s - 0.04, fz_c, fz_c + 0.62, mi=0)
        add_cyl(bm_det, ax_c - 0.14, wy_s - 0.44, fz_c + 0.12, fz_c + 0.50, 0.20, 0.20, segs=10, mi=1)
        cx0, cx1 = ax_c - 0.47, ax_c + 0.47
        cy0, cy1 = wy_s - 0.47, wy_s - 0.02
        cz0, cz1 = fz_c - 0.03, fz_c + 0.66
        t = 0.022
        for px in (cx0, cx1 - t):
            for py in (cy0, cy1 - t):
                add_box(bm_det, px, px + t, py, py + t, cz0, cz1, mi=1)
        for pz in (cz0, cz1 - t):
            add_box(bm_det, cx0, cx1, cy0, cy0 + t, pz, pz + t, mi=1)
        for k in range(1, 5):
            sz = cz0 + (cz1 - cz0) * (k / 5.0)
            add_box(bm_det, cx0, cx1, cy0, cy0 + t, sz - 0.01, sz + 0.01, mi=1)

    for fi in range(1, 4):
        fz = FLOOR_Z[fi] + 0.95
        for ax in range(int(tx0 + 2.5), int(tx1 - 1.5), 4):
            _add_ac_cage_s(ax, ty0, fz)
        # Also on Elementary East south face
        ex0, ex1, ey0, _ = ELEM_EAST
        for ax in range(int(ex0 + 2.0), int(ex1 - 1.0), 4):
            _add_ac_cage_s(ax, ey0, fz)

    # Vertical rainwater downpipes
    for rx in (tx0 + 0.12, tx1 - 0.12):
        add_cyl(bm_det, rx, ty0 - 0.08, 0.05, FLOOR_Z[4] + 0.8, 0.06, 0.06, segs=8, mi=2)
    make_mesh_obj(bm_det, "Cine_ACGrid_Mural_Pipes", [mat_ac, mat_fan, mat_pipe, mat_mural], col, cast_shadow=True)

    # D. Warm 3000K Campus Streetlamps + subtle light pools illuminating the courtyard
    bm_lamp = bmesh.new()
    lamp_pts = [
        (25.0, -34.0), (25.0, -50.0), (14.5, -52.5), (3.0, -40.5),
        (-8.0, -28.0), (6.0, -22.5),
    ]
    for i, (lx, ly) in enumerate(lamp_pts):
        add_cyl(bm_lamp, lx, ly, 0.05, 5.4, 0.08, 0.055, segs=10, mi=0)
        add_box(bm_lamp, lx - 0.45, lx + 0.05, ly - 0.12, ly + 0.12, 5.35, 5.55, mi=0)
        add_box(bm_lamp, lx - 0.48, lx - 0.12, ly - 0.14, ly + 0.14, 5.28, 5.36, mi=1)
        # Warm point light
        ld = bpy.data.lights.new(f"Cine_LampLight_{i:02d}", type="POINT")
        ld.energy = 1100.0
        ld.color = (1.0, 0.72, 0.34)
        ld.shadow_soft_size = 0.65
        lo = bpy.data.objects.new(f"Cine_LampLight_{i:02d}", ld)
        lo.location = (lx - 0.30, ly, 5.05)
        col.objects.link(lo)
    make_mesh_obj(bm_lamp, "Cine_Campus_Streetlamps", [mat_pole, mat_lamp_glow], col, cast_shadow=False)

    # Subtle warm ground-floor window glow strips along Twin Wing East bottom floor
    bm_glow = bmesh.new()
    add_box(bm_glow, tx1 - 0.08, tx1 + 0.04, ty0 + 2.0, ty0 + 5.8, 0.9, 2.5, mi=0)
    make_mesh_obj(bm_glow, "Cine_GroundFloor_WarmGlow", [mat_win_warm], col, cast_shadow=False)

    # E. Real-world Ganzhou Twilight Skyline (strictly OUTSIDE campus, visible looking W/NW from skybridge!)
    mat_tower_beige = make_pbr_mat("Cine_Skyline_FortuneBeige", (0.58, 0.54, 0.48), rough=0.58)
    mat_tower_slot = make_pbr_mat("Cine_Skyline_DarkGlass", (0.09, 0.12, 0.16), rough=0.14, metallic=0.55)
    mat_tower_blue = make_pbr_mat("Cine_Skyline_SteppedBlue", (0.18, 0.24, 0.31), rough=0.22, metallic=0.45)
    mat_led_amber = make_pbr_mat("Cine_Skyline_AmberLED", (1.0, 0.68, 0.24), rough=0.2, emit_col=(1.0, 0.66, 0.22), emit_str=4.5)
    mat_led_gold = make_pbr_mat("Cine_Skyline_GoldCrown", (1.0, 0.80, 0.32), rough=0.2, emit_col=(1.0, 0.78, 0.28), emit_str=5.2)
    mat_led_red = make_pbr_mat("Cine_Skyline_RedSign", (1.0, 0.12, 0.12), rough=0.2, emit_col=(1.0, 0.10, 0.10), emit_str=5.5)
    mat_sign_dark = make_pbr_mat("Cine_Skyline_FortuneSign", (0.14, 0.10, 0.08), rough=0.4)

    bm_sky = bmesh.new()
    # 1. 财富广场 Twin Towers (Fortune Plaza) at distant W-SW relative to skybridge
    for cx, cy, h in ((-148.0, -78.0, 96.0), (-152.0, -56.0, 82.0)):
        add_box(bm_sky, cx - 10.0, cx + 10.0, cy - 8.5, cy + 8.5, -1.0, h, mi=0)
        # Vertical dark window slots facing east toward campus
        for sy in (-5.8, -2.0, 1.8, 5.6):
            add_box(bm_sky, cx + 9.9, cx + 10.35, cy + sy - 0.9, cy + sy + 0.9, 10.0, h - 8.0, mi=1)
        # Roof crown cap
        add_box(bm_sky, cx - 9.4, cx + 9.4, cy - 7.9, cy + 7.9, h, h + 3.2, mi=0)

    # 2. Far-left high-rise with vertical warm amber LED edge accent
    add_box(bm_sky, -138.0, -118.0, -108.0, -90.0, -1.0, 84.0, mi=1)
    add_box(bm_sky, -118.0, -117.3, -90.6, -89.8, 6.0, 82.0, mi=3)

    # 3. Center stepped modern glass office tower rising behind blue gym roof
    add_box(bm_sky, -142.0, -122.0, -14.0, 6.0, -1.0, 56.0, mi=2)
    add_box(bm_sky, -139.0, -125.0, -10.0, 2.0, 56.0, 66.0, mi=2)
    for hz in range(12, 56, 4):
        add_box(bm_sky, -122.0, -121.6, -13.5, 5.5, hz, hz + 1.1, mi=1)

    # 4. Right golden-crown tower + red rooftop LED sign tower
    add_box(bm_sky, -162.0, -146.0, 32.0, 48.0, -1.0, 74.0, mi=1)
    add_box(bm_sky, -162.2, -145.8, 31.8, 48.2, 66.0, 74.5, mi=4)
    add_box(bm_sky, -158.0, -144.0, 72.0, 86.0, -1.0, 68.0, mi=2)
    add_box(bm_sky, -144.2, -143.3, 75.5, 82.5, 68.0, 73.5, mi=5)

    make_mesh_obj(
        bm_sky, "Cine_Ganzhou_Skyline_FortunePlaza",
        [mat_tower_beige, mat_tower_slot, mat_tower_blue, mat_led_amber, mat_led_gold, mat_led_red],
        col, cast_shadow=False,
    )
    # Vertical 财富广场 sign on the taller twin tower
    make_text_obj(
        "Cine_FortunePlaza_Sign", "财\n富\n广\n场",
        (-137.4, -78.0, 82.0), 4.6, 0.25, mat_sign_dark, col,
        rot=(math.pi * 0.5, 0.0, math.pi * 0.5), space_char=1.05,
    )


# ---------------------------------------------------------------------------
# 3. Twilight Sunset Sky Shader & Render Verification Cameras
# ---------------------------------------------------------------------------
def setup_twilight_world():
    scene = bpy.context.scene
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("World")
        scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.72

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position = 0.00
    els[0].color = (0.85, 0.42, 0.34, 1.0)   # Warm sunset peach-pink horizon
    els[1].position = 0.48
    els[1].color = (0.14, 0.26, 0.46, 1.0)   # Cool twilight steel-blue zenith
    e_mid = ramp.color_ramp.elements.new(0.11)
    e_mid.color = (0.94, 0.56, 0.46, 1.0)    # Glowing pink-amber band
    e_mid2 = ramp.color_ramp.elements.new(0.24)
    e_mid2.color = (0.48, 0.52, 0.62, 1.0)   # Soft dusty blue-violet transition

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Soft low-angle sunset key light from west-northwest
    for o in list(bpy.data.objects):
        if o.type == "LIGHT" and o.data.type == "SUN":
            o.data.energy = 1.6
            o.data.color = (1.0, 0.78, 0.62)
            o.rotation_euler = (math.radians(78.0), 0.0, math.radians(-108.0))
            o.data.angle = math.radians(4.5)

    # AgX cinematic tone mapping
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -0.30


def make_camera(name, loc, target, lens=28.0, col=None):
    if name in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    cd = bpy.data.cameras.new(name + "_Data")
    cd.lens = lens
    cd.clip_end = 1500.0
    co = bpy.data.objects.new(name, cd)
    co.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    co.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    (col or bpy.context.scene.collection).objects.link(co)
    return co


def render_verification_views():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 48

    col = bpy.data.collections.get("05E_PhotoMatch_Cinematic_V2") or scene.collection

    # 1. Exact balcony skybridge photo-match camera (behind East 2<->3 west railing looking WNW)
    cam_balcony = make_camera(
        "Cam_Real28_Skybridge_PhotoMatch",
        loc=(32.95, -52.5, 13.05),
        target=(-28.0, -24.0, 11.2),
        lens=26.0,
        col=col,
    )
    scene.camera = cam_balcony
    out28 = os.path.join(OUT_DIR, "real_28_skybridge_twilight_photo_match.png")
    scene.render.filepath = out28
    bpy.ops.render.render(write_still=True)

    # 2. Elevated courtyard overview matching image_bdedba.jpg angle for direct before/after comparison
    cam_overview = make_camera(
        "Cam_Real29_Courtyard_Overview",
        loc=(24.0, -68.0, 29.0),
        target=(4.0, -10.0, 6.0),
        lens=28.0,
        col=col,
    )
    scene.camera = cam_overview
    out29 = os.path.join(OUT_DIR, "real_29_courtyard_cinematic_overview.png")
    scene.render.filepath = out29
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED: {out28}\nRENDERED: {out29}")


def main():
    if os.path.exists(BLEND_PATH) and not os.path.exists(BACKUP_PATH):
        shutil.copy2(BLEND_PATH, BACKUP_PATH)
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    upgrade_existing_materials()
    build_cinematic_upgrades()
    setup_twilight_world()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
    render_verification_views()
    print("CINEMATIC_V2_DONE")


if __name__ == "__main__":
    main()
