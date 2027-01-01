"""
East Bldg 3 (东三号楼) West-Facing Main Entrance Portal — Photo-Match Upgrade
Matches user real-world reference photo (image_bde2bc.png) vs flat viewport (image_bde25f.jpg):
  - Idempotent collection: 05F_East3_WestEntrance_PhotoMatch
  - Anchored flush to East3_WestBar west facade (X=26.20, centered Y=-91.90)
  - 2.4m deep recessed 2-story portal (X_FRONT=23.80, X_GLASS=26.10):
      * 1F full-height dark-framed glass curtain wall & double sliding doors + red safety stripe
      * 2F bright cyan-turquoise corrugated/ribbed fascia band + 12 lime-green vertical louver fins + dark rail
      * Vivid sunny-yellow painted ceiling soffit + crisp matte-white inner recess walls
      * Upper 3F+4F matte-white clad facade w/ 6 tall narrow vertical slit windows & tilted awning sashes
      * Flanking wide white piers w/ crisp architectural seam grooves + outer dark-charcoal window ribbons
      * Twin dark-grey modern square column bollard lamps (~2.85m), PIL-generated 无烟学校 & wheelchair signs
      * Low stone planters + 8 lush potted shrubs in terracotta pots flanking the lobby doors
  - Also fixes EEVEE 'Shadow buffer full' warning by disabling shadows on secondary Cine_LampLight_* point lights.
  - Saves houde_real_1to1.blend (compress=True) keeping the twilight world/lighting intact,
    and renders real_30_east3_west_entrance_photo_match.png (1600x900) in crisp daylight for side-by-side comparison.
"""

import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.environ.get("HOUDE_BLEND_PATH", os.path.join(HERE, "houde_real_1to1.blend"))
TEX_DIR = os.path.join(HERE, "textures_photo_match")
OUT_RENDER = os.path.join(HERE, "real_30_east3_west_entrance_photo_match.png")
os.makedirs(TEX_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Coordinate Anchors (East3_WestBar west face)
# ---------------------------------------------------------------------------
X_WALL_BASE = 26.20       # Existing East3_WestBar west face
X_GLASS = 26.02           # Recessed 1F curtain wall & 2F balcony back plane
X_BACK_BOX = 26.12        # Opaque dark lobby backdrop to eliminate flat-window bleed
X_FRONT = 23.80           # Proud architectural front face (2.40m portal depth)

Y_CENTER = -91.90
PORTAL_HALF_W = 4.80      # Central portal spans 9.60m (-96.70 .. -87.10)
PIER_W = 2.85             # Flanking matte-white piers
RIBBON_W = 2.75           # Outer dark-charcoal vertical window ribbon strips
OUTER_RETURN_W = 0.85     # Crisp white outer edge returns

Y_P0 = Y_CENTER - PORTAL_HALF_W
Y_P1 = Y_CENTER + PORTAL_HALF_W
Y_PIER_L0 = Y_P0 - PIER_W
Y_PIER_R1 = Y_P1 + PIER_W
Y_RIB_L0 = Y_PIER_L0 - RIBBON_W
Y_RIB_R1 = Y_PIER_R1 + RIBBON_W
Y_ALL_0 = Y_RIB_L0 - OUTER_RETURN_W
Y_ALL_1 = Y_RIB_R1 + OUTER_RETURN_W

Z_STEP_TOP = 0.34
Z_1F_TOP = 3.92
Z_FASCIA_TOP = 4.98
Z_SOFFIT_BOT = 7.56
Z_2F_TOP = 7.82
Z_3F_TOP = 11.62
Z_4F_TOP = 15.42
Z_PARAPET_TOP = 16.50


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def get_or_reset_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    else:
        for obj in list(col.objects):
            data = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if data and data.users == 0:
                if isinstance(data, bpy.types.Mesh):
                    bpy.data.meshes.remove(data)
                elif isinstance(data, bpy.types.Camera):
                    bpy.data.cameras.remove(data)
                elif isinstance(data, bpy.types.Light):
                    bpy.data.lights.remove(data)
    return col


def add_box(bm, x0, x1, y0, y1, z0, z1, mi=0):
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    if z1 < z0:
        z0, z1 = z1, z0
    v = [
        bm.verts.new((x0, y0, z0)),
        bm.verts.new((x1, y0, z0)),
        bm.verts.new((x1, y1, z0)),
        bm.verts.new((x0, y1, z0)),
        bm.verts.new((x0, y0, z1)),
        bm.verts.new((x1, y0, z1)),
        bm.verts.new((x1, y1, z1)),
        bm.verts.new((x0, y1, z1)),
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    for fidx in faces:
        f = bm.faces.new([v[i] for i in fidx])
        f.material_index = mi


def add_tilted_awning_sash(bm, x_hinge, y0, y1, z_top, sash_h, frame_t, angle_deg, frame_mi, glass_mi):
    """Adds a realistic top-hung awning window sash tilted outward toward -X."""
    rad = math.radians(angle_deg)
    dx = -sash_h * math.sin(rad)
    dz = -sash_h * math.cos(rad)
    # Build frame + glass in local coords then place
    # Top rail
    add_box(bm, x_hinge - frame_t * 0.6, x_hinge + frame_t * 0.6, y0, y1, z_top - frame_t, z_top, mi=frame_mi)
    # Tilted bottom rail
    xb = x_hinge + dx
    zb = z_top + dz
    add_box(bm, xb - frame_t * 0.6, xb + frame_t * 0.6, y0, y1, zb, zb + frame_t, mi=frame_mi)

    # Sloped stiles (left & right) and glass quad
    pts = [
        (x_hinge, y0, z_top),
        (x_hinge, y1, z_top),
        (xb, y1, zb),
        (xb, y0, zb),
    ]
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    f.material_index = glass_mi
    # Thin outer rim thickness on the two side stiles
    for yy0, yy1 in ((y0, y0 + frame_t), (y1 - frame_t, y1)):
        p_a = (x_hinge - 0.02, yy0, z_top)
        p_b = (x_hinge - 0.02, yy1, z_top)
        p_c = (xb - 0.02, yy1, zb)
        p_d = (xb - 0.02, yy0, zb)
        p_a2 = (x_hinge + 0.03, yy0, z_top)
        p_b2 = (x_hinge + 0.03, yy1, z_top)
        p_c2 = (xb + 0.03, yy1, zb)
        p_d2 = (xb + 0.03, yy0, zb)
        v8 = [bm.verts.new(p) for p in (p_a, p_b, p_c, p_d, p_a2, p_b2, p_c2, p_d2)]
        for fidx in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            ff = bm.faces.new([v8[i] for i in fidx])
            ff.material_index = frame_mi


def add_uv_quad(bm, uv_layer, p0, p1, p2, p3, mi=0):
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    f.material_index = mi
    coords = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
    for loop, c in zip(f.loops, coords):
        loop[uv_layer].uv = c


def add_cyl(bm, cx, cy, z0, z1, r0, r1, segs=16, mi=0):
    bot = [bm.verts.new((cx + r0 * math.cos(2 * math.pi * i / segs), cy + r0 * math.sin(2 * math.pi * i / segs), z0)) for i in range(segs)]
    top = [bm.verts.new((cx + r1 * math.cos(2 * math.pi * i / segs), cy + r1 * math.sin(2 * math.pi * i / segs), z1)) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((bot[i], bot[j], top[j], top[i]))
        f.material_index = mi
    fb = bm.faces.new(list(reversed(bot)))
    fb.material_index = mi
    ft = bm.faces.new(top)
    ft.material_index = mi


def add_icosphere_cluster(bm, center, radius, scale_xyz=(1.0, 1.0, 1.0), subdiv=2, mi=0, jitter=0.14, seed=1):
    rng = random.Random(seed)
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    verts = res["verts"]
    for v in verts:
        n = rng.uniform(1.0 - jitter, 1.0 + jitter)
        v.co.x = center[0] + v.co.x * scale_xyz[0] * n
        v.co.y = center[1] + v.co.y * scale_xyz[1] * n
        v.co.z = center[2] + v.co.z * scale_xyz[2] * n
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mi


def make_mesh_obj(bm, name, mats, col, cast_shadow=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = cast_shadow
    col.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Procedural Signage Textures (PIL)
# ---------------------------------------------------------------------------
def find_cn_font_path():
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


def generate_sign_textures():
    """Generates crisp 无烟学校 vertical board and blue wheelchair accessibility plaque."""
    nosmoke_path = os.path.join(TEX_DIR, "sign_no_smoking_school.png")
    wc_path = os.path.join(TEX_DIR, "sign_wheelchair_blue.png")
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None, None

    # 1. 无烟学校 vertical white signboard
    img = Image.new("RGBA", (512, 1024), (246, 247, 245, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([10, 10, 502, 1014], outline=(215, 218, 220, 255), width=6)
    # Red no-smoking circle icon
    cx, cy, r = 256, 270, 118
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(210, 38, 36, 255), width=26)
    # Cigarette graphic inside
    d.rectangle([cx - 64, cy + 4, cx + 44, cy + 32], fill=(232, 232, 232, 255), outline=(90, 90, 90, 255), width=2)
    d.rectangle([cx - 64, cy + 4, cx - 22, cy + 32], fill=(216, 130, 52, 255))
    d.line([cx - 86, cy - 86, cx + 86, cy + 86], fill=(210, 38, 36, 255), width=24)
    # Smoke wisps
    d.arc([cx + 42, cy - 58, cx + 76, cy - 10], 200, 340, fill=(130, 130, 130, 255), width=5)

    fp = find_cn_font_path()
    if fp:
        f_big = ImageFont.truetype(fp, 86)
        f_sm = ImageFont.truetype(fp, 44)
        f_xs = ImageFont.truetype(fp, 30)
        d.text((84, 455), "无烟学校", fill=(208, 36, 36, 255), font=f_big)
        d.rectangle([72, 575, 440, 588], fill=(216, 80, 42, 255))
        d.text((78, 630), "为了您和他人健康", fill=(65, 70, 74, 255), font=f_sm)
        d.text((100, 705), "校园内禁止吸烟", fill=(65, 70, 74, 255), font=f_sm)
        d.text((112, 820), "SMOKE-FREE SCHOOL", fill=(120, 125, 130, 255), font=f_xs)
    img.save(nosmoke_path)

    # 2. Blue wheelchair accessibility plaque
    img2 = Image.new("RGBA", (512, 512), (24, 88, 168, 255))
    d2 = ImageDraw.Draw(img2)
    d2.rounded_rectangle([18, 18, 494, 494], radius=40, outline=(245, 248, 252, 255), width=18)
    # Stylized white wheelchair symbol
    d2.ellipse([204, 108, 268, 172], fill=(248, 250, 252, 255))
    d2.line([236, 172, 236, 290], fill=(248, 250, 252, 255), width=32)
    d2.line([236, 222, 314, 222], fill=(248, 250, 252, 255), width=26)
    d2.line([236, 290, 332, 290], fill=(248, 250, 252, 255), width=32)
    d2.line([332, 290, 366, 392], fill=(248, 250, 252, 255), width=28)
    d2.line([366, 392, 404, 382], fill=(248, 250, 252, 255), width=24)
    d2.arc([132, 226, 306, 400], 115, 355, fill=(248, 250, 252, 255), width=30)
    img2.save(wc_path)

    return nosmoke_path, wc_path


# ---------------------------------------------------------------------------
# PBR Material Builders
# ---------------------------------------------------------------------------
def make_pbr_mat(name, color, roughness=0.45, metallic=0.0, coat=0.0, noise_scale=18.0, bump_strength=0.04, emission=None, emission_strength=0.0, alpha=1.0, transmission=0.0, ior=1.45):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = ior
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if "Transmission Weight" in bsdf.inputs and transmission > 0.0:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    # Subtle micro-noise roughness & bump variation for photoreal architectural cladding
    if bump_strength > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.62
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.015
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # AO node subtly multiplying base color into crevices
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.65
    ao.inputs["Color"].default_value = (*color, 1.0)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.28
    mix.inputs["A"].default_value = (*color, 1.0)
    nt.links.new(ao.outputs["AO"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_image_sign_mat(name, img_path, fallback_color=(0.9, 0.9, 0.9)):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.28
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35
    if img_path and os.path.exists(img_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(img_path, check_existing=True)
        img.pack()
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*fallback_color, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_materials():
    nosmoke_path, wc_path = generate_sign_textures()
    return {
        "white_clad": make_pbr_mat("E3_WhiteClad_PBR", (0.88, 0.89, 0.88), roughness=0.46, noise_scale=12.0, bump_strength=0.03),
        "seam_groove": make_pbr_mat("E3_SeamGroove_PBR", (0.58, 0.60, 0.61), roughness=0.72, noise_scale=20.0, bump_strength=0.05),
        "charcoal": make_pbr_mat("E3_CharcoalRibbon_PBR", (0.19, 0.21, 0.23), roughness=0.52, noise_scale=16.0, bump_strength=0.04),
        "alum_dark": make_pbr_mat("E3_AlumDark_PBR", (0.09, 0.10, 0.11), roughness=0.34, metallic=0.78, noise_scale=30.0, bump_strength=0.02),
        "yellow_soffit": make_pbr_mat("E3_YellowSoffit_PBR", (0.94, 0.68, 0.04), roughness=0.40, noise_scale=18.0, bump_strength=0.03),
        # P0 Real-world fix: East Bldg 3 canopy is sunny yellow (黄色雨篷), NOT cyan!
        "cyan_fascia": make_pbr_mat("E3_YellowCanopy_PBR", (0.92, 0.70, 0.08), roughness=0.36, metallic=0.26, coat=0.28, noise_scale=24.0, bump_strength=0.025),
        "lime_louver": make_pbr_mat("E3_WarmGoldLouver_PBR", (0.86, 0.64, 0.10), roughness=0.38, metallic=0.24, noise_scale=22.0, bump_strength=0.02),
        "glass_sky": make_pbr_mat("E3_GlassSky_PBR", (0.18, 0.34, 0.44), roughness=0.05, metallic=0.12, coat=0.9, bump_strength=0.0, transmission=0.22, ior=1.52),
        "glass_lobby": make_pbr_mat("E3_GlassLobby_PBR", (0.12, 0.16, 0.19), roughness=0.06, metallic=0.08, coat=0.85, bump_strength=0.0, alpha=0.58, transmission=0.65, ior=1.52),
        "lobby_dark": make_pbr_mat("E3_LobbyInterior_Dark", (0.14, 0.15, 0.16), roughness=0.80, noise_scale=10.0, bump_strength=0.04),
        "lobby_glow": make_pbr_mat("E3_LobbyCeiling_Glow", (0.98, 0.94, 0.84), roughness=0.25, bump_strength=0.0, emission=(1.0, 0.95, 0.86), emission_strength=3.2),
        "red_stripe": make_pbr_mat("E3_RedSafetyStripe_PBR", (0.78, 0.11, 0.11), roughness=0.26, coat=0.4, bump_strength=0.0),
        "steel_silver": make_pbr_mat("E3_SteelSilver_PBR", (0.76, 0.78, 0.80), roughness=0.22, metallic=0.95, bump_strength=0.01),
        "stone_step": make_pbr_mat("E3_StoneStep_PBR", (0.66, 0.65, 0.63), roughness=0.68, noise_scale=22.0, bump_strength=0.08),
        "lamp_body": make_pbr_mat("E3_LampBody_PBR", (0.13, 0.14, 0.15), roughness=0.38, metallic=0.65, bump_strength=0.02),
        "lamp_glow": make_pbr_mat("E3_LampGlow_PBR", (0.98, 0.96, 0.90), roughness=0.18, bump_strength=0.0, emission=(1.0, 0.92, 0.76), emission_strength=2.6),
        "pot_terracotta": make_pbr_mat("E3_PotTerracotta_PBR", (0.58, 0.25, 0.15), roughness=0.78, noise_scale=28.0, bump_strength=0.10),
        "soil_dark": make_pbr_mat("E3_SoilDark_PBR", (0.14, 0.10, 0.07), roughness=0.95, noise_scale=35.0, bump_strength=0.16),
        "shrub_leaf": make_pbr_mat("E3_ShrubLeaf_PBR", (0.14, 0.34, 0.10), roughness=0.52, noise_scale=28.0, bump_strength=0.12),
        "shrub_leaf_hi": make_pbr_mat("E3_ShrubLeafHi_PBR", (0.24, 0.46, 0.12), roughness=0.48, noise_scale=28.0, bump_strength=0.10),
        "sign_nosmoke": make_image_sign_mat("E3_Sign_NoSmoke", nosmoke_path, (0.95, 0.95, 0.94)),
        "sign_wc": make_image_sign_mat("E3_Sign_Wheelchair", wc_path, (0.09, 0.35, 0.66)),
    }


# ---------------------------------------------------------------------------
# Portal Geometry Builder
# ---------------------------------------------------------------------------
def build_east3_entrance_portal(col, m):
    mats = [
        m["white_clad"],     # 0
        m["seam_groove"],    # 1
        m["charcoal"],       # 2
        m["alum_dark"],      # 3
        m["yellow_soffit"],  # 4
        m["cyan_fascia"],    # 5
        m["lime_louver"],    # 6
        m["glass_sky"],      # 7
        m["glass_lobby"],    # 8
        m["lobby_dark"],     # 9
        m["lobby_glow"],     # 10
        m["red_stripe"],     # 11
        m["steel_silver"],   # 12
        m["stone_step"],     # 13
        m["lamp_body"],      # 14
        m["lamp_glow"],      # 15
        m["pot_terracotta"], # 16
        m["soil_dark"],      # 17
        m["shrub_leaf"],     # 18
        m["shrub_leaf_hi"],  # 19
        m["sign_nosmoke"],   # 20
        m["sign_wc"],        # 21
    ]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # 1. Stepped light-stone entrance landing (flush on Z=0)
    add_box(bm, X_FRONT - 0.85, X_BACK_BOX + 0.08, Y_P0 - 0.40, Y_P1 + 0.40, 0.0, 0.16, mi=13)
    add_box(bm, X_FRONT - 0.35, X_BACK_BOX + 0.08, Y_P0 - 0.15, Y_P1 + 0.15, 0.16, Z_STEP_TOP, mi=13)

    # 2. Opaque backing wall inside recessed portal so old East3 flat windows don't bleed through
    add_box(bm, X_BACK_BOX, X_WALL_BASE + 0.05, Y_ALL_0, Y_ALL_1, 0.0, Z_PARAPET_TOP, mi=9)

    # 3. Recessed white inner side walls & vivid sunny-yellow ceiling soffit
    add_box(bm, X_FRONT, X_BACK_BOX, Y_P0 - 0.18, Y_P0, 0.0, Z_SOFFIT_BOT, mi=0)
    add_box(bm, X_FRONT, X_BACK_BOX, Y_P1, Y_P1 + 0.18, 0.0, Z_SOFFIT_BOT, mi=0)
    # Vivid sunny-yellow ceiling soffit slab (Z=7.56..7.82)
    add_box(bm, X_FRONT + 0.02, X_BACK_BOX, Y_P0, Y_P1, Z_SOFFIT_BOT, Z_2F_TOP, mi=4)
    # Yellow crisp front chamfer lip strip
    add_box(bm, X_FRONT - 0.04, X_FRONT + 0.08, Y_P0, Y_P1, Z_SOFFIT_BOT, Z_SOFFIT_BOT + 0.14, mi=4)

    # 4. 1F Full-height glass curtain wall & double sliding doors + red safety stripe
    # Subtle warm interior lobby ceiling light strips inside recessed lobby
    for ly in (Y_CENTER - 2.6, Y_CENTER, Y_CENTER + 2.6):
        add_box(bm, X_GLASS + 0.02, X_GLASS + 0.09, ly - 0.9, ly + 0.9, Z_1F_TOP - 0.25, Z_1F_TOP - 0.10, mi=10)
    # Glass sheet
    add_box(bm, X_GLASS - 0.02, X_GLASS + 0.02, Y_P0 + 0.08, Y_P1 - 0.08, Z_STEP_TOP, Z_1F_TOP - 0.10, mi=8)
    # Dark aluminum mullions (7 vertical posts -> 6 bays)
    for i in range(7):
        yy = Y_P0 + i * (2.0 * PORTAL_HALF_W / 6.0)
        add_box(bm, X_GLASS - 0.08, X_GLASS + 0.08, yy - 0.045, yy + 0.045, Z_STEP_TOP, Z_1F_TOP - 0.04, mi=3)
    # Horizontal transoms
    for zz in (Z_STEP_TOP + 0.04, 2.55, Z_1F_TOP - 0.12):
        add_box(bm, X_GLASS - 0.08, X_GLASS + 0.08, Y_P0, Y_P1, zz - 0.045, zz + 0.045, mi=3)
    # Center sliding door vertical stainless handles
    for hy in (Y_CENTER - 0.14, Y_CENTER + 0.14):
        add_box(bm, X_GLASS - 0.11, X_GLASS - 0.06, hy - 0.02, hy + 0.02, 1.05, 1.65, mi=12)
    # Horizontal vivid red safety stripe across glass curtain wall (~1.12m above step)
    add_box(bm, X_GLASS - 0.035, X_GLASS - 0.022, Y_P0 + 0.12, Y_P1 - 0.12, Z_STEP_TOP + 1.02, Z_STEP_TOP + 1.15, mi=11)

    # 5. 2F Balcony slab + Bright Cyan-Turquoise Ribbed/Corrugated Fascia + 12 Lime-Green Vertical Louver Fins
    # Recessed balcony slab behind fascia
    add_box(bm, X_FRONT + 0.16, X_BACK_BOX, Y_P0, Y_P1, Z_1F_TOP - 0.18, Z_1F_TOP + 0.12, mi=0)
    # Fascia backing plate
    add_box(bm, X_FRONT + 0.08, X_FRONT + 0.28, Y_P0, Y_P1, Z_1F_TOP - 0.04, Z_FASCIA_TOP, mi=5)
    # Vertical corrugated cyan ribs across the fascia band
    n_ribs = 38
    rib_step = (2.0 * PORTAL_HALF_W) / n_ribs
    for i in range(n_ribs):
        ry = Y_P0 + (i + 0.5) * rib_step
        add_box(bm, X_FRONT - 0.02, X_FRONT + 0.10, ry - 0.055, ry + 0.055, Z_1F_TOP - 0.04, Z_FASCIA_TOP, mi=5)
    # Dark-charcoal railing behind the lime-green louvers
    add_box(bm, X_FRONT + 0.52, X_FRONT + 0.58, Y_P0, Y_P1, Z_FASCIA_TOP + 0.92, Z_FASCIA_TOP + 0.98, mi=3)
    for i in range(25):
        py = Y_P0 + 0.2 + i * ((2.0 * PORTAL_HALF_W - 0.4) / 24.0)
        add_box(bm, X_FRONT + 0.53, X_FRONT + 0.57, py - 0.02, py + 0.02, Z_FASCIA_TOP, Z_FASCIA_TOP + 0.94, mi=3)
    # 12 slender vertical lime-green louver fins running Z=4.98..7.56 right at the portal front!
    n_fins = 12
    fin_step = (2.0 * PORTAL_HALF_W - 0.80) / (n_fins - 1)
    for i in range(n_fins):
        fy = Y_P0 + 0.40 + i * fin_step
        add_box(bm, X_FRONT + 0.02, X_FRONT + 0.34, fy - 0.042, fy + 0.042, Z_FASCIA_TOP - 0.02, Z_SOFFIT_BOT + 0.02, mi=6)
    # Subtle rear window wall on 2F balcony
    add_box(bm, X_GLASS - 0.02, X_GLASS + 0.02, Y_P0, Y_P1, Z_1F_TOP + 0.12, Z_SOFFIT_BOT, mi=7)
    for i in range(7):
        yy = Y_P0 + i * (2.0 * PORTAL_HALF_W / 6.0)
        add_box(bm, X_GLASS - 0.08, X_GLASS + 0.06, yy - 0.045, yy + 0.045, Z_1F_TOP + 0.12, Z_SOFFIT_BOT, mi=3)

    # 6. Upper 3F + 4F Central Matte-White Wall w/ 6 Tall Narrow Vertical Slit Windows & Tilted Awning Sashes
    # Solid white parapet/wall header spanning full central bay
    add_box(bm, X_FRONT, X_WALL_BASE + 0.04, Y_P0, Y_P1, Z_2F_TOP, Z_PARAPET_TOP, mi=0)
    # Top parapet coping cap
    add_box(bm, X_FRONT - 0.06, X_WALL_BASE + 0.06, Y_ALL_0 - 0.06, Y_ALL_1 + 0.06, Z_PARAPET_TOP - 0.16, Z_PARAPET_TOP + 0.08, mi=1)

    # 6 tall narrow vertical slit windows across Y_P0..Y_P1
    slit_w = 0.64
    n_slits = 6
    slit_pitch = (2.0 * PORTAL_HALF_W - 1.50) / (n_slits - 1)
    for i in range(n_slits):
        sy = Y_P0 + 0.75 + i * slit_pitch
        # Dark recessed frame surround
        add_box(bm, X_FRONT - 0.06, X_FRONT + 0.02, sy - slit_w * 0.5 - 0.05, sy + slit_w * 0.5 + 0.05, 8.95, 14.55, mi=3)
        # 3F window glass
        add_box(bm, X_FRONT - 0.04, X_FRONT + 0.01, sy - slit_w * 0.5, sy + slit_w * 0.5, 9.00, 11.45, mi=7)
        # Charcoal spandrel band between 3F & 4F
        add_box(bm, X_FRONT - 0.05, X_FRONT + 0.01, sy - slit_w * 0.5, sy + slit_w * 0.5, 11.45, 12.60, mi=2)
        # 4F window glass
        add_box(bm, X_FRONT - 0.04, X_FRONT + 0.01, sy - slit_w * 0.5, sy + slit_w * 0.5, 12.60, 14.50, mi=7)
        # Tilted-open awning sashes (matching lived-in look in image_bde2bc.png!)
        if i in (0, 2, 3, 5):
            add_tilted_awning_sash(bm, X_FRONT - 0.05, sy - slit_w * 0.46, sy + slit_w * 0.46, 10.60, 0.92, 0.045, 24.0 + (i % 2) * 5.0, 3, 7)
        if i in (1, 3, 4):
            add_tilted_awning_sash(bm, X_FRONT - 0.05, sy - slit_w * 0.46, sy + slit_w * 0.46, 14.20, 0.92, 0.045, 22.0 + (i % 2) * 4.0, 3, 7)

    # 7. Flanking Wide Matte-White Piers + Outer Charcoal Vertical Window Ribbons + Outer White Corner Returns
    for (ya, yb) in ((Y_PIER_L0, Y_P0), (Y_P1, Y_PIER_R1)):
        add_box(bm, X_FRONT, X_WALL_BASE + 0.04, ya, yb, 0.0, Z_PARAPET_TOP, mi=0)
        # Subtle crisp architectural panel horizontal seam lines
        for zs in (3.92, 7.82, 11.62):
            add_box(bm, X_FRONT - 0.018, X_FRONT + 0.01, ya, yb, zs - 0.028, zs + 0.028, mi=1)
        # Small square dark ventilation louvers near top of 3F & 4F on the inner edge of piers
        vy = (yb - 0.48) if yb == Y_P0 else (ya + 0.48)
        for vz in (10.55, 14.35):
            add_box(bm, X_FRONT - 0.03, X_FRONT + 0.01, vy - 0.16, vy + 0.16, vz - 0.16, vz + 0.16, mi=2)

    for idx_side, (ya, yb) in enumerate(((Y_RIB_L0, Y_PIER_L0), (Y_PIER_R1, Y_RIB_R1))):
        # Continuous charcoal vertical ribbon cladding backing
        add_box(bm, X_FRONT + 0.04, X_WALL_BASE + 0.04, ya, yb, 0.0, Z_PARAPET_TOP, mi=2)
        # Multi-floor recessed dark-framed windows inside the charcoal ribbon
        for fz0, fz1 in ((1.0, 3.3), (4.85, 7.05), (8.65, 10.85), (12.45, 14.65)):
            add_box(bm, X_FRONT - 0.02, X_FRONT + 0.05, ya + 0.25, yb - 0.25, fz0, fz1, mi=7)
            # Outer frame & cross mullions
            add_box(bm, X_FRONT - 0.04, X_FRONT + 0.06, ya + 0.20, yb - 0.20, fz0 - 0.05, fz0 + 0.03, mi=3)
            add_box(bm, X_FRONT - 0.04, X_FRONT + 0.06, ya + 0.20, yb - 0.20, fz1 - 0.03, fz1 + 0.05, mi=3)
            ym = 0.5 * (ya + yb)
            add_box(bm, X_FRONT - 0.04, X_FRONT + 0.06, ym - 0.035, ym + 0.035, fz0, fz1, mi=3)
            add_box(bm, X_FRONT - 0.04, X_FRONT + 0.06, ya + 0.22, yb - 0.22, fz0 + 0.65, fz0 + 0.72, mi=3)
            # Tilted-out awning sashes on upper floors matching photo
            if fz0 > 4.0:
                add_tilted_awning_sash(bm, X_FRONT - 0.04, ya + 0.30, ym - 0.08, fz1 - 0.05, 0.85, 0.045, 25.0, 3, 7)
                if (idx_side == 1 and fz0 < 12.0) or (idx_side == 0 and fz0 > 8.0):
                    add_tilted_awning_sash(bm, X_FRONT - 0.04, ym + 0.08, yb - 0.30, fz1 - 0.05, 0.85, 0.045, 21.0, 3, 7)

    # Outer white edge returns blending neatly back to X_WALL_BASE
    for (ya, yb) in ((Y_ALL_0, Y_RIB_L0), (Y_RIB_R1, Y_ALL_1)):
        add_box(bm, X_FRONT, X_WALL_BASE + 0.04, ya, yb, 0.0, Z_PARAPET_TOP, mi=0)

    # P0 AC Outdoor Units + Protective Mesh Cages (空调外机防护网) on 2F-4F flanking piers
    for ac_y in (Y_PIER_L0 + 1.42, Y_PIER_R1 - 1.42):
        for fz_ac in (4.35, 8.15, 11.95):
            # White condenser unit
            add_box(bm, X_FRONT - 0.36, X_FRONT - 0.02, ac_y - 0.42, ac_y + 0.42, fz_ac, fz_ac + 0.58, mi=0)
            # Dark louvered protective mesh cage wrapping the condenser
            cx0, cx1 = X_FRONT - 0.41, X_FRONT + 0.01
            cy0, cy1 = ac_y - 0.47, ac_y + 0.47
            cz0, cz1 = fz_ac - 0.03, fz_ac + 0.62
            t = 0.022
            for px in (cx0, cx1 - t):
                for py in (cy0, cy1 - t):
                    add_box(bm, px, px + t, py, py + t, cz0, cz1, mi=3)
            for pz in (cz0, cz1 - t):
                add_box(bm, cx0, cx1, cy0, cy1, pz, pz + t, mi=3)
            # Horizontal & vertical protective grille bars on front (-X) face
            for k in range(1, 6):
                sz = cz0 + (cz1 - cz0) * (k / 6.0)
                add_box(bm, cx0, cx0 + t, cy0, cy1, sz - 0.01, sz + 0.01, mi=3)
            for frac in (0.25, 0.50, 0.75):
                by = cy0 + (cy1 - cy0) * frac
                add_box(bm, cx0, cx0 + t, by - 0.01, by + 0.01, cz0, cz1, mi=3)

    # 8. Twin Modern Dark-Grey Square Column Bollard Lamps (~2.85m tall) flanking the entrance
    for ly in (Y_P0 - 2.05, Y_P1 + 2.05):
        lx = X_FRONT - 0.95
        # Low plinth
        add_box(bm, lx - 0.24, lx + 0.24, ly - 0.24, ly + 0.24, 0.0, 0.14, mi=13)
        # Tapered/clean dark charcoal shaft
        add_box(bm, lx - 0.13, lx + 0.13, ly - 0.13, ly + 0.13, 0.14, 2.38, mi=14)
        # Frosted glowing lantern head band
        add_box(bm, lx - 0.11, lx + 0.11, ly - 0.11, ly + 0.11, 2.38, 2.86, mi=15)
        # Slim frame ribs & flat cap
        for sx in (-0.125, 0.125):
            for sy in (-0.125, 0.125):
                add_box(bm, lx + sx - 0.022, lx + sx + 0.022, ly + sy - 0.022, ly + sy + 0.022, 2.36, 2.90, mi=14)
        add_box(bm, lx - 0.16, lx + 0.16, ly - 0.16, ly + 0.16, 2.88, 2.96, mi=14)

    # 9. SignageBoards (PIL textures: 无烟学校 on both white piers + blue wheelchair plaque on right inner recess wall)
    # Right outer white pier main sign (faces -X)
    add_box(bm, X_FRONT - 0.08, X_FRONT + 0.01, Y_P1 + 0.95, Y_P1 + 1.85, 0.72, 2.52, mi=0)
    add_uv_quad(
        bm, uv,
        (X_FRONT - 0.085, Y_P1 + 0.98, 0.76),
        (X_FRONT - 0.085, Y_P1 + 1.82, 0.76),
        (X_FRONT - 0.085, Y_P1 + 1.82, 2.48),
        (X_FRONT - 0.085, Y_P1 + 0.98, 2.48),
        mi=20,
    )
    # Left outer white pier sign (faces -X)
    add_box(bm, X_FRONT - 0.08, X_FRONT + 0.01, Y_P0 - 1.75, Y_P0 - 1.05, 1.05, 2.45, mi=0)
    add_uv_quad(
        bm, uv,
        (X_FRONT - 0.085, Y_P0 - 1.72, 1.08),
        (X_FRONT - 0.085, Y_P0 - 1.08, 1.08),
        (X_FRONT - 0.085, Y_P0 - 1.08, 2.42),
        (X_FRONT - 0.085, Y_P0 - 1.72, 2.42),
        mi=20,
    )
    # Blue wheelchair accessibility sign on right inner recess wall (Y=Y_P1, faces -Y toward portal)
    add_box(bm, X_FRONT + 0.55, X_FRONT + 1.05, Y_P1 - 0.04, Y_P1 + 0.02, 1.35, 1.95, mi=21)
    add_uv_quad(
        bm, uv,
        (X_FRONT + 1.05, Y_P1 - 0.045, 1.35),
        (X_FRONT + 0.55, Y_P1 - 0.045, 1.35),
        (X_FRONT + 0.55, Y_P1 - 0.045, 1.95),
        (X_FRONT + 1.05, Y_P1 - 0.045, 1.95),
        mi=21,
    )

    # 10. Low Stone Planters on Far Left & Right + 8 Terracotta Potted Lush Shrubs Flanking the Doors
    for (ya, yb) in ((Y_PIER_L0 - 0.2, Y_P0 - 0.35), (Y_P1 + 0.35, Y_PIER_R1 + 0.2)):
        add_box(bm, X_FRONT - 0.90, X_FRONT - 0.02, ya, yb, 0.0, 0.42, mi=13)
        add_box(bm, X_FRONT - 0.80, X_FRONT - 0.12, ya + 0.10, yb - 0.10, 0.34, 0.44, mi=17)
        # Lush low hedge shrubs inside stone planter
        n_sh = 5
        for k in range(n_sh):
            ky = ya + 0.35 + k * ((yb - ya - 0.70) / (n_sh - 1))
            add_icosphere_cluster(bm, (X_FRONT - 0.46, ky, 0.62), 0.28, (0.95, 1.05, 0.72), subdiv=2, mi=18 if k % 2 == 0 else 19, jitter=0.18, seed=100 + k)

    # 4 terracotta pots on each side flanking the sliding glass doors (stepping neatly along portal edge)
    pot_positions = [
        (X_FRONT + 0.25, Y_P0 + 0.55, Z_STEP_TOP),
        (X_FRONT + 0.80, Y_P0 + 0.75, Z_STEP_TOP),
        (X_FRONT + 1.35, Y_P0 + 1.05, Z_STEP_TOP),
        (X_FRONT + 1.75, Y_P0 + 1.55, Z_STEP_TOP),
        (X_FRONT + 0.25, Y_P1 - 0.55, Z_STEP_TOP),
        (X_FRONT + 0.80, Y_P1 - 0.75, Z_STEP_TOP),
        (X_FRONT + 1.35, Y_P1 - 1.05, Z_STEP_TOP),
        (X_FRONT + 1.75, Y_P1 - 1.55, Z_STEP_TOP),
    ]
    for idx, (px, py, pz) in enumerate(pot_positions):
        add_cyl(bm, px, py, pz, pz + 0.42, 0.17, 0.24, segs=14, mi=16)
        add_cyl(bm, px, py, pz + 0.39, pz + 0.43, 0.23, 0.23, segs=14, mi=17)
        # Multi-lobe lush green shrub crown
        add_icosphere_cluster(bm, (px, py, pz + 0.72), 0.34, (0.95, 0.95, 1.12), subdiv=2, mi=18, jitter=0.18, seed=200 + idx)
        add_icosphere_cluster(bm, (px + 0.08, py - 0.06, pz + 0.88), 0.24, (1.0, 0.92, 0.95), subdiv=2, mi=19, jitter=0.20, seed=300 + idx)

    obj = make_mesh_obj(bm, "East3_WestEntrance_Portal_PhotoMatch", mats, col, cast_shadow=True)
    return obj


# ---------------------------------------------------------------------------
# EEVEE Shadow Buffer Fix (secondary Cine_LampLight_* point lights)
# ---------------------------------------------------------------------------
def fix_eevee_shadow_buffer():
    disabled = 0
    for obj in bpy.data.objects:
        if obj.type == "LIGHT" and obj.name.startswith("Cine_LampLight_"):
            if obj.data.use_shadow:
                obj.data.use_shadow = False
                disabled += 1
    print(f"SHADOW_FIX: disabled shadows on {disabled} secondary Cine_LampLight_* lights")


# ---------------------------------------------------------------------------
# Camera & Daytime Photo-Match Verification Render (without overwriting twilight world)
# ---------------------------------------------------------------------------
def look_at(obj, target):
    direction = Vector(target) - obj.location
    rot_quat = direction.to_track_quat("-Z", "Y")
    obj.rotation_euler = rot_quat.to_euler()


def render_east3_photo_match(col):
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam_East3_WestEntrance_PhotoMatch")
    cam_data.lens = 24.0
    cam_data.clip_end = 1000.0
    cam_obj = bpy.data.objects.new("Cam_East3_WestEntrance_PhotoMatch", cam_data)
    col.objects.link(cam_obj)
    # Frontal slightly low-angle wide shot matching image_bde2bc.png
    cam_obj.location = (8.8, Y_CENTER - 0.15, 1.95)
    look_at(cam_obj, (X_FRONT + 0.6, Y_CENTER, 6.25))

    prev_cam = scene.camera
    prev_res = (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage)
    prev_path = scene.render.filepath

    # Temporarily create bright crisp daylight sun + soft sky fill ONLY for real_30 photo-match render
    temp_sun_data = bpy.data.lights.new("Temp_DaySun_E3", type="SUN")
    temp_sun_data.energy = 3.8
    temp_sun_data.angle = math.radians(1.6)
    temp_sun_data.color = (1.0, 0.97, 0.92)
    temp_sun = bpy.data.objects.new("Temp_DaySun_E3", temp_sun_data)
    bpy.context.scene.collection.objects.link(temp_sun)
    temp_sun.location = (0.0, 0.0, 40.0)
    temp_sun.rotation_euler = (math.radians(52.0), math.radians(8.0), math.radians(-118.0))

    world = scene.world
    saved_bg_nodes = []
    if world and world.use_nodes:
        nt = world.node_tree
        for n in nt.nodes:
            if n.type == "BACKGROUND":
                saved_bg_nodes.append((n, n.inputs["Color"].default_value[:], n.inputs["Strength"].default_value))
                # Clear bright daytime blue sky backdrop for photo comparison
                if not n.inputs["Color"].is_linked:
                    n.inputs["Color"].default_value = (0.58, 0.72, 0.88, 1.0)
                n.inputs["Strength"].default_value = 1.65

    scene.camera = cam_obj
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = OUT_RENDER
    bpy.ops.render.render(write_still=True)

    # Restore twilight world & camera before saving .blend
    for n, col_val, st in saved_bg_nodes:
        if not n.inputs["Color"].is_linked:
            n.inputs["Color"].default_value = col_val
        n.inputs["Strength"].default_value = st
    bpy.data.objects.remove(temp_sun, do_unlink=True)
    bpy.data.lights.remove(temp_sun_data)

    scene.camera = prev_cam
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = prev_res
    scene.render.filepath = prev_path
    print(f"RENDER_SAVED: {OUT_RENDER}")


def main():
    if not os.path.exists(BLEND_PATH):
        raise FileNotFoundError(f"Blend file not found: {BLEND_PATH}")
    print(f"OPENING: {BLEND_PATH}")
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)

    col = get_or_reset_collection("05F_East3_WestEntrance_PhotoMatch")
    mats = build_materials()
    build_east3_entrance_portal(col, mats)
    fix_eevee_shadow_buffer()

    render_east3_photo_match(col)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
    print(f"EAST3_PORTAL_DONE: saved {BLEND_PATH}")


if __name__ == "__main__":
    main()
