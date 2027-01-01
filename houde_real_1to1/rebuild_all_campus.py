"""
Master runner for the architect-grade 1:1 rebuild of
江西省赣州市厚德外国语学校（兴国路校区，兴国路 8 号）.

Usage:
  blender --background --python houde_real_1to1/rebuild_all_campus.py
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import rebuild_01_site_gate_plaza_sports as r1
import rebuild_02_historic_academic_and_gym as r2
import rebuild_03_east_modern_complex_and_foliage as r3


def main():
    # Ensure all local signage, P0 identity & P2 seamless PBR/leaf textures exist before building
    gen_path = os.path.join(HERE, "generate_campus_textures.py")
    if os.path.exists(gen_path):
        import generate_campus_textures as gct
        gct.main()
    pbr_path = os.path.join(HERE, "generate_pbr_textures.py")
    if os.path.exists(pbr_path):
        import generate_pbr_textures as gpt
        gpt.main()
    r1.main()
    r2.main()
    r3.main()
    print("ALL_3_REBUILD_STAGES_COMPLETE")
    # Also run upstream photo-match upgrades when present
    for mod_name in ("upgrade_photo_match_cinematic_v2", "upgrade_east3_entrance_photo_match"):
        mod_path = os.path.join(HERE, mod_name + ".py")
        if os.path.exists(mod_path):
            mod = __import__(mod_name)
            mod.main()
    print("UNIFIED_REBUILD_COMPLETE")


if __name__ == "__main__":
    main()
