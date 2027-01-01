"""
P2 Dual-Pipeline Final Showcase Renderer (Cycles GPU + OpenImageDenoise + Physical Nishita Sky).

Workflow:
  - Daily interactive editing stays on fast EEVEE in `houde_real_1to1.blend`.
  - Run this script to produce photorealistic Cycles final renders (true glass reflections,
    multi-bounce GI, crisp botanical leaf shadows, zero shadow-pool limits) into `renders_cycles/`.

Usage:
  blender --background --python houde_real_1to1/render_cycles_showcase.py
"""

import math
import os
import sys
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import arch_common as ac

OUT_DIR = os.path.join(HERE, "renders_cycles")


def configure_cycles_gpu(scene, samples=96, res_x=1920, res_y=1080):
    """Enable Cycles with automatic OPTIX/CUDA/HIP GPU detection and safe CPU fallback + OIDN denoising."""
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 12  # Crisp multi-layer alpha leaf-cards!

    # Auto-detect GPU backend (OPTIX -> CUDA -> HIP -> METAL -> CPU)
    device_set = "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for backend in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
            try:
                prefs.compute_device_type = backend
                prefs.get_devices()
                enabled = False
                for dev in prefs.devices:
                    if dev.type != "CPU":
                        dev.use = True
                        enabled = True
                    else:
                        dev.use = False
                if enabled:
                    scene.cycles.device = "GPU"
                    device_set = f"GPU ({backend})"
                    break
            except Exception:
                continue
    except Exception:
        pass
    if device_set == "CPU":
        scene.cycles.device = "CPU"

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    print(f"CYCLES_CONFIG: device={device_set} | samples={samples} | res={res_x}x{res_y} | OIDN=ON")


def set_physical_sky(scene, mode="daylight"):
    """Configure physical Nishita Sky texture (sunny afternoon or golden-hour twilight)."""
    world = scene.world or bpy.data.worlds.new("World_Cycles_Physical")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    try:
        sky.sky_type = "NISHITA"
    except Exception:
        sky.sky_type = "MULTIPLE_SCATTERING"
    if hasattr(sky, "sun_disc"):
        sky.sun_disc = True
    if mode == "twilight":
        if hasattr(sky, "sun_elevation"):
            sky.sun_elevation = math.radians(11.5)
        if hasattr(sky, "sun_rotation"):
            sky.sun_rotation = math.radians(118.0)
        if hasattr(sky, "air_density"):
            sky.air_density = 1.65
        if hasattr(sky, "aerosol_density"):
            sky.aerosol_density = 1.85
        elif hasattr(sky, "dust_density"):
            sky.dust_density = 1.85
        bg.inputs["Strength"].default_value = 0.85
        scene.view_settings.exposure = -0.35
    else:
        if hasattr(sky, "sun_elevation"):
            sky.sun_elevation = math.radians(34.0)
        if hasattr(sky, "sun_rotation"):
            sky.sun_rotation = math.radians(142.0)
        if hasattr(sky, "air_density"):
            sky.air_density = 1.25
        if hasattr(sky, "aerosol_density"):
            sky.aerosol_density = 1.15
        elif hasattr(sky, "dust_density"):
            sky.dust_density = 1.15
        bg.inputs["Strength"].default_value = 0.90
        scene.view_settings.exposure = -0.55
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Disable redundant SUN lamps since Nishita Sky includes a physically accurate sun disc
    for obj in bpy.data.objects:
        if obj.type == "LIGHT" and obj.data.type == "SUN":
            obj.hide_render = True


def render_shot(scene, cam, filename, loc, target, lens=28.0, mode="daylight"):
    set_physical_sky(scene, mode=mode)
    cam.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.clip_start = 0.5
    cam.data.clip_end = 1800.0
    out_path = os.path.join(OUT_DIR, filename)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"CYCLES_RENDERED: {out_path}")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=ac.BLEND_PATH)
    scene = bpy.context.scene
    configure_cycles_gpu(scene, samples=96, res_x=1920, res_y=1080)

    cam = scene.camera
    if cam is None:
        cd = bpy.data.cameras.new("Cam_Cycles_Showcase")
        cam = bpy.data.objects.new("Cam_Cycles_Showcase", cd)
        scene.collection.objects.link(cam)
        scene.camera = cam

    shots = [
        ("cycles_01_aerial_campus.png", (118.0, -185.0, 128.0), (-14.0, -24.0, 8.0), 26.0, "daylight"),
        ("cycles_02_south_gate_axis.png", (-41.7, -158.0, 5.2), (-41.7, -68.0, 7.0), 28.0, "daylight"),
        ("cycles_03_east3_portal_road.png", (12.0, -96.0, 4.2), (34.0, -90.0, 6.2), 30.0, "daylight"),
        ("cycles_04_east_skybridge_twilight.png", (28.0, -68.0, 6.5), (42.0, -6.0, 8.5), 26.0, "twilight"),
    ]
    for fname, loc, tgt, lens, mode in shots:
        render_shot(scene, cam, fname, loc, tgt, lens=lens, mode=mode)

    print("CYCLES_SHOWCASE_COMPLETE")


if __name__ == "__main__":
    main()
