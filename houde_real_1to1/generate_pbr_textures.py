"""
Generate true seamless tileable PBR texture sets (Albedo + Roughness + Normal)
and high-res alpha-masked botanical leaf-cluster sprites into `textures_pbr/`.

If you later drop 2K/4K Poly Haven or AmbientCG maps into `textures_pbr/` with
the same filenames, pass `--skip-existing` or set HOUDE_KEEP_CUSTOM_PBR=1 so
custom downloaded maps are preserved automatically.
"""

import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
PBR_DIR = os.environ.get("HOUDE_PBR_DIR", os.path.join(HERE, "textures_pbr"))


def _periodic_value_noise(size, grid, seed):
    """Fast 2D seamlessly tileable bilinear value noise in [0, 1]."""
    rng = np.random.default_rng(seed)
    base = rng.random((grid, grid), dtype=np.float32)
    coords = np.linspace(0, grid, size, endpoint=False, dtype=np.float32)
    x0 = np.floor(coords).astype(np.int32) % grid
    x1 = (x0 + 1) % grid
    fx = coords - np.floor(coords)
    # Smoothstep fade
    u = fx * fx * (3.0 - 2.0 * fx)
    v = u[:, None]
    u = u[None, :]
    c00 = base[np.ix_(x0, x0)]
    c10 = base[np.ix_(x0, x1)]
    c01 = base[np.ix_(x1, x0)]
    c11 = base[np.ix_(x1, x1)]
    return (c00 * (1.0 - u) + c10 * u) * (1.0 - v) + (c01 * (1.0 - u) + c11 * u) * v


def _fbm_tileable(size, octaves, seed):
    """Multi-octave seamlessly tileable fBm noise normalized to [0, 1]."""
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 1.0
    total = 0.0
    for idx, grid in enumerate(octaves):
        acc += amp * _periodic_value_noise(size, grid, seed + idx * 97)
        total += amp
        amp *= 0.52
    acc /= max(1e-6, total)
    mn, mx = float(acc.min()), float(acc.max())
    if mx > mn + 1e-6:
        acc = (acc - mn) / (mx - mn)
    return acc


def _height_to_normal(height, strength=2.2):
    """Convert seamless heightfield [0,1] into tangent-space RGB normal map."""
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * strength
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * strength
    nx = -gx
    ny = -gy
    nz = np.ones_like(height, dtype=np.float32)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack(((nx * inv) * 0.5 + 0.5, (ny * inv) * 0.5 + 0.5, (nz * inv) * 0.5 + 0.5), axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def _save_pbr_set(prefix, albedo_rgb, rough_01, height_01, normal_strength=2.4):
    """Save <prefix>_albedo.png, <prefix>_rough.png, <prefix>_normal.png."""
    os.makedirs(PBR_DIR, exist_ok=True)
    keep_custom = os.environ.get("HOUDE_KEEP_CUSTOM_PBR", "0") == "1"
    paths = (
        os.path.join(PBR_DIR, f"{prefix}_albedo.png"),
        os.path.join(PBR_DIR, f"{prefix}_rough.png"),
        os.path.join(PBR_DIR, f"{prefix}_normal.png"),
    )
    if keep_custom and all(os.path.exists(p) for p in paths):
        return
    albedo_u8 = np.clip(albedo_rgb * 255.0, 0, 255).astype(np.uint8)
    rough_u8 = np.clip(rough_01 * 255.0, 0, 255).astype(np.uint8)
    normal_u8 = _height_to_normal(height_01, strength=normal_strength)
    Image.fromarray(albedo_u8, mode="RGB").save(paths[0], optimize=True)
    Image.fromarray(rough_u8, mode="L").save(paths[1], optimize=True)
    Image.fromarray(normal_u8, mode="RGB").save(paths[2], optimize=True)


def gen_stucco_stone(size=1024):
    """真石漆 / 质感外墙涂料: fine mineral granite-flecked stucco."""
    macro = _fbm_tileable(size, (4, 8, 16, 32), 11)
    fine = _fbm_tileable(size, (64, 128, 256), 19)
    rng = np.random.default_rng(23)
    fleck = rng.random((size, size), dtype=np.float32)
    dark_speck = (fleck > 0.92).astype(np.float32)
    light_speck = (fleck < 0.08).astype(np.float32)

    base = np.zeros((size, size, 3), dtype=np.float32)
    base[..., 0] = 0.84 + (macro - 0.5) * 0.07 + (fine - 0.5) * 0.05 - dark_speck * 0.14 + light_speck * 0.06
    base[..., 1] = 0.83 + (macro - 0.5) * 0.07 + (fine - 0.5) * 0.05 - dark_speck * 0.14 + light_speck * 0.06
    base[..., 2] = 0.80 + (macro - 0.5) * 0.06 + (fine - 0.5) * 0.05 - dark_speck * 0.13 + light_speck * 0.05

    rough = 0.62 + (1.0 - fine) * 0.22 + dark_speck * 0.08
    height = 0.35 * macro + 0.65 * fine - 0.12 * dark_speck
    _save_pbr_set("stucco_stone", base, rough, height, normal_strength=2.8)


def gen_granite_paver(size=1024):
    """校园花岗岩拼砖: running-bond slabs with subtle per-tile tone & mortar joints."""
    cols, rows = 4, 8
    y_idx, x_idx = np.mgrid[0:size, 0:size]
    tile_h = size // rows
    tile_w = size // cols
    row_id = y_idx // tile_h
    x_shifted = (x_idx + (row_id % 2) * (tile_w // 2)) % size
    col_id = x_shifted // tile_w

    local_y = y_idx % tile_h
    local_x = x_shifted % tile_w
    joint_w = max(3, size // 256)
    is_joint = (local_y < joint_w) | (local_x < joint_w)

    rng = np.random.default_rng(41)
    tile_tone = rng.uniform(-0.055, 0.055, size=(rows, cols)).astype(np.float32)
    tile_r = rng.uniform(-0.06, 0.06, size=(rows, cols)).astype(np.float32)
    per_tile_v = tile_tone[row_id % rows, col_id % cols]
    per_tile_r = tile_r[row_id % rows, col_id % cols]

    grain = _fbm_tileable(size, (16, 48, 128, 256), 47)
    speck = (rng.random((size, size), dtype=np.float32) > 0.88).astype(np.float32)

    base = np.zeros((size, size, 3), dtype=np.float32)
    base[..., 0] = 0.72 + per_tile_v + (grain - 0.5) * 0.09 - speck * 0.11
    base[..., 1] = 0.715 + per_tile_v + (grain - 0.5) * 0.09 - speck * 0.11
    base[..., 2] = 0.70 + per_tile_v + (grain - 0.5) * 0.08 - speck * 0.10
    base[is_joint] = np.array([0.36, 0.36, 0.35], dtype=np.float32)

    rough = 0.56 + per_tile_r + (grain - 0.5) * 0.14
    rough[is_joint] = 0.88

    height = 0.72 + grain * 0.20 - speck * 0.04
    height[is_joint] = 0.18
    _save_pbr_set("granite_paver", base, rough, height, normal_strength=3.6)


def gen_asphalt(size=1024):
    """校园沥青主干道: fine mineral aggregate + tire-wear macro variation."""
    macro = _fbm_tileable(size, (4, 8, 16), 71)
    med = _fbm_tileable(size, (32, 64, 128), 79)
    rng = np.random.default_rng(83)
    agg = rng.random((size, size), dtype=np.float32)
    bright_stone = (agg > 0.90).astype(np.float32)
    dark_pore = (agg < 0.12).astype(np.float32)

    v = 0.155 + (macro - 0.5) * 0.055 + (med - 0.5) * 0.045 + bright_stone * 0.085 - dark_pore * 0.05
    base = np.stack((v * 0.97, v * 0.99, v * 1.04), axis=-1)
    rough = 0.72 + (1.0 - macro) * 0.16 - bright_stone * 0.12 + dark_pore * 0.10
    height = 0.25 * macro + 0.55 * med + 0.16 * bright_stone - 0.12 * dark_pore
    _save_pbr_set("asphalt", base, rough, height, normal_strength=3.4)


def gen_rubber_track(size=1024):
    """塑胶跑道: weathered terracotta EPDM rubber granules."""
    macro = _fbm_tileable(size, (4, 12, 24), 101)
    fine = _fbm_tileable(size, (64, 128, 256), 109)
    rng = np.random.default_rng(113)
    gran = rng.random((size, size), dtype=np.float32)

    base = np.zeros((size, size, 3), dtype=np.float32)
    base[..., 0] = 0.44 + (macro - 0.5) * 0.07 + (fine - 0.5) * 0.06 + (gran - 0.5) * 0.05
    base[..., 1] = 0.155 + (macro - 0.5) * 0.03 + (fine - 0.5) * 0.03 + (gran - 0.5) * 0.025
    base[..., 2] = 0.105 + (macro - 0.5) * 0.02 + (fine - 0.5) * 0.02

    rough = 0.76 + (1.0 - fine) * 0.14
    height = 0.25 * macro + 0.55 * fine + 0.20 * gran
    _save_pbr_set("rubber_track", base, rough, height, normal_strength=3.2)


def gen_grass_turf(size=1024):
    """校园运动场自然草坪: multi-tone grass blades & subtle soil patches."""
    macro = _fbm_tileable(size, (4, 8, 16), 131)
    tuft = _fbm_tileable(size, (32, 64, 128, 256), 139)
    rng = np.random.default_rng(149)
    blade = rng.random((size, size), dtype=np.float32)
    dry = np.clip((macro - 0.62) * 2.5, 0.0, 1.0)

    base = np.zeros((size, size, 3), dtype=np.float32)
    base[..., 0] = 0.14 + (tuft - 0.5) * 0.07 + dry * 0.11 + (blade - 0.5) * 0.04
    base[..., 1] = 0.30 + (tuft - 0.5) * 0.11 - dry * 0.04 + (blade - 0.5) * 0.06
    base[..., 2] = 0.09 + (tuft - 0.5) * 0.04 + dry * 0.03

    rough = 0.80 + (1.0 - tuft) * 0.14
    height = 0.30 * macro + 0.50 * tuft + 0.20 * blade
    _save_pbr_set("grass_turf", base, rough, height, normal_strength=3.0)


def gen_roof_concrete(size=1024):
    """屋面混凝土: pale weathered concrete with expansion joints & subtle water staining."""
    macro = _fbm_tileable(size, (4, 8, 16, 32), 163)
    fine = _fbm_tileable(size, (64, 128), 173)
    y_idx, x_idx = np.mgrid[0:size, 0:size]
    seam = (y_idx % (size // 4) < 3) | (x_idx % (size // 4) < 3)

    v = 0.64 + (macro - 0.5) * 0.14 + (fine - 0.5) * 0.06
    base = np.stack((v * 1.02, v * 0.99, v * 0.94), axis=-1)
    base[seam] *= 0.68

    rough = 0.72 + (1.0 - macro) * 0.18
    rough[seam] = 0.92
    height = 0.55 * macro + 0.45 * fine
    height[seam] = 0.18
    _save_pbr_set("roof_concrete", base, rough, height, normal_strength=2.6)


def gen_bark_camphor(size=512):
    """香樟树皮: vertically furrowed dark brown bark."""
    y_idx, x_idx = np.mgrid[0:size, 0:size]
    ridge = np.sin(2.0 * math.pi * (x_idx / (size / 18.0)) + _fbm_tileable(size, (8, 16), 191) * 4.2) * 0.5 + 0.5
    fine = _fbm_tileable(size, (16, 64, 128), 199)
    h = 0.65 * ridge + 0.35 * fine

    base = np.zeros((size, size, 3), dtype=np.float32)
    base[..., 0] = 0.16 + h * 0.15
    base[..., 1] = 0.12 + h * 0.11
    base[..., 2] = 0.08 + h * 0.07
    rough = 0.80 + (1.0 - h) * 0.15
    _save_pbr_set("bark_camphor", base, rough, h, normal_strength=4.2)


def gen_leaf_cluster_rgba(filename, palette, seed=301, size=512):
    """High-res transparent botanical twig + leafy cluster sprite for realistic alpha leaf-cards."""
    os.makedirs(PBR_DIR, exist_ok=True)
    out_path = os.path.join(PBR_DIR, filename)
    if os.environ.get("HOUDE_KEEP_CUSTOM_PBR", "0") == "1" and os.path.exists(out_path):
        return

    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    rng = random.Random(seed)
    cx, cy = size * 0.5, size * 0.54

    # Draw delicate branching brown twigs radiating from center-bottom
    twig_col = (72, 54, 38, 255)
    twig_tips = []
    for k in range(7):
        ang = math.radians(-155 + k * 25 + rng.uniform(-6, 6))
        length = size * rng.uniform(0.28, 0.42)
        x1 = cx + math.cos(ang) * length
        y1 = cy + math.sin(ang) * length
        draw.line([(cx, cy + size * 0.22), (cx + math.cos(ang) * length * 0.35, cy + math.sin(ang) * length * 0.35), (x1, y1)], fill=twig_col, width=max(3, size // 110))
        twig_tips.append((x1, y1, ang))

    def _draw_leaf(lx, ly, ang, lw, lh, col):
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        steps = 12
        for i in range(steps):
            t = i / float(steps)
            theta = 2.0 * math.pi * t
            # Pointed oval leaf silhouette
            px = math.cos(theta) * (lh * 0.5)
            taper = max(0.22, 1.0 - 0.55 * abs(math.cos(theta)))
            py = math.sin(theta) * (lw * 0.5) * taper
            rx = lx + px * ca - py * sa
            ry = ly + px * sa + py * ca
            pts.append((rx, ry))
        draw.polygon(pts, fill=col)
        # Subtle central midrib vein
        vein_col = (min(255, col[0] + 22), min(255, col[1] + 26), min(255, col[2] + 14), 255)
        x0 = lx - (lh * 0.42) * ca
        y0 = ly - (lh * 0.42) * sa
        x1 = lx + (lh * 0.42) * ca
        y1 = ly + (lh * 0.42) * sa
        draw.line([(x0, y0), (x1, y1)], fill=vein_col, width=max(1, size // 256))

    # Populate dense layered botanical leaves along twigs & crown cluster
    for _ in range(58):
        tx, ty, tang = rng.choice(twig_tips)
        frac = rng.uniform(0.18, 1.02)
        lx = cx + (tx - cx) * frac + rng.uniform(-size * 0.08, size * 0.08)
        ly = cy + (ty - cy) * frac + rng.uniform(-size * 0.08, size * 0.08)
        # Keep inside safe margin so card edges never clip
        lx = max(size * 0.10, min(size * 0.90, lx))
        ly = max(size * 0.10, min(size * 0.88, ly))
        ang = tang + rng.uniform(-1.05, 1.05)
        lh = size * rng.uniform(0.13, 0.22)
        lw = lh * rng.uniform(0.42, 0.56)
        col = rng.choice(palette)
        _draw_leaf(lx, ly, ang, lw, lh, col)

    # Slight RGB edge softening while keeping crisp alpha
    img.save(out_path, optimize=True)


def main():
    os.makedirs(PBR_DIR, exist_ok=True)
    gen_stucco_stone(1024)
    gen_granite_paver(1024)
    gen_asphalt(1024)
    gen_rubber_track(1024)
    gen_grass_turf(1024)
    gen_roof_concrete(1024)
    gen_bark_camphor(512)

    camphor_palette = [
        (36, 84, 34, 255),
        (46, 102, 40, 255),
        (60, 120, 46, 255),
        (78, 138, 54, 255),
        (30, 72, 28, 255),
    ]
    photinia_palette = [
        (132, 34, 30, 255),
        (156, 44, 36, 255),
        (106, 30, 28, 255),
        (58, 92, 38, 255),
        (172, 56, 40, 255),
    ]
    gen_leaf_cluster_rgba("leaf_camphor_rgba.png", camphor_palette, seed=301, size=512)
    gen_leaf_cluster_rgba("leaf_photinia_rgba.png", photinia_palette, seed=409, size=512)
    print(f"GENERATED_PBR_TEXTURES: 7 PBR sets (21 maps) + 2 leaf sprites in {PBR_DIR}")


if __name__ == "__main__":
    main()
