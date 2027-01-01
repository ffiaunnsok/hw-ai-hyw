"""
Generate all campus signage, facade, classroom, and P0 identity textures
into local relative directory `textures_photo_match/`.

Idempotent and self-contained (requires Pillow). Automatically invoked by
`rebuild_all_campus.py` so local rebuilds never fall back to flat colors.
"""

import math
import os
import random
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.environ.get("HOUDE_TEX_DIR", os.path.join(HERE, "textures_photo_match"))
os.makedirs(TEX_DIR, exist_ok=True)


def find_cn_font(bold=True):
    candidates = (
        [
            r"C:\Windows\Fonts\msyhbd.ttc",
            r"C:\Windows\Fonts\simhei.ttf",
            r"C:\Windows\Fonts\STZHONGS.TTF",
            r"C:\Windows\Fonts\msyh.ttc",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\STZHONGS.TTF",
            r"C:\Windows\Fonts\simkai.ttf",
            r"C:\Windows\Fonts\msyh.ttc",
            r"C:\Windows\Fonts\simsun.ttc",
        ]
    )
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


def load_font(size, bold=True):
    fp = find_cn_font(bold=bold)
    if fp:
        try:
            return ImageFont.truetype(fp, size)
        except Exception:
            pass
    return ImageFont.load_default()


def draw_centered_text(draw, box, text, font, fill, letter_spacing=0):
    x0, y0, x1, y1 = box
    if letter_spacing == 0:
        bbox = draw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = x0 + (x1 - x0 - tw) * 0.5 - bbox[0]
        ty = y0 + (y1 - y0 - th) * 0.5 - bbox[1]
        draw.text((tx, ty), text, font=font, fill=fill)
        return
    widths = []
    max_h = 0
    for ch in text:
        bb = draw.textbbox((0, 0), ch, font=font)
        widths.append((bb[2] - bb[0], bb[0], bb[1], bb[3] - bb[1]))
        max_h = max(max_h, bb[3] - bb[1])
    total_w = sum(w[0] for w in widths) + letter_spacing * max(0, len(text) - 1)
    cx = x0 + (x1 - x0 - total_w) * 0.5
    cy = y0 + (y1 - y0 - max_h) * 0.5
    for ch, (cw, bx0, by0, ch_h) in zip(text, widths):
        draw.text((cx - bx0, cy - by0), ch, font=font, fill=fill)
        cx += cw + letter_spacing


def draw_vertical_text(draw, cx, y0, y1, text, font, fill):
    n = len(text)
    if n == 0:
        return
    step = (y1 - y0) / float(n)
    for i, ch in enumerate(text):
        cy0 = y0 + i * step
        draw_centered_text(draw, (cx - 100, cy0, cx + 100, cy0 + step), ch, font, fill)


def save_img(img, filename):
    path = os.path.join(TEX_DIR, filename)
    img.save(path, "PNG")
    return path


def gen_slate_paving():
    w, h = 512, 512
    rng = random.Random(42)
    img = Image.new("RGB", (w, h), (70, 77, 86))
    d = ImageDraw.Draw(img)
    rows, cols = 8, 4
    rh, cw = h // rows, w // cols
    for r in range(rows):
        off = (cw // 2) if (r % 2 == 1) else 0
        for c in range(-1, cols + 1):
            x0 = c * cw + off
            y0 = r * rh
            v = rng.randint(-12, 12)
            col = (max(40, min(110, 72 + v)), max(44, min(115, 80 + v)), max(50, min(125, 90 + v)))
            d.rectangle([x0 + 2, y0 + 2, x0 + cw - 2, y0 + rh - 2], fill=col, outline=(46, 50, 56), width=2)
    save_img(img, "tex_blue_slate_paving.png")


def gen_tower_facade(filename, base_rgb, win_rgb, trim_rgb):
    w, h = 512, 1024
    img = Image.new("RGB", (w, h), base_rgb)
    d = ImageDraw.Draw(img)
    rng = random.Random(hash(filename) & 0xFFFF)
    floors = 16
    bays = 6
    fh = h // floors
    bw = w // bays
    for f in range(floors):
        y0 = f * fh
        d.rectangle([0, y0, w, y0 + 4], fill=trim_rgb)
        for b in range(bays):
            x0 = b * bw
            lit = rng.random() < 0.22
            wcol = (225, 200, 150) if lit else win_rgb
            d.rectangle([x0 + 10, y0 + 12, x0 + bw - 10, y0 + fh - 12], fill=wcol, outline=(52, 56, 62), width=2)
            d.line([x0 + bw // 2, y0 + 12, x0 + bw // 2, y0 + fh - 12], fill=(64, 68, 74), width=2)
    save_img(img, filename)


def gen_classroom_textures():
    # Smartboard
    img = Image.new("RGB", (1024, 576), (26, 76, 138))
    d = ImageDraw.Draw(img)
    d.rectangle([16, 16, 1008, 560], outline=(195, 220, 245), width=4)
    d.rectangle([16, 16, 1008, 92], fill=(18, 56, 108))
    draw_centered_text(d, (40, 20, 984, 88), "赣州市厚德外国语学校 · 智慧课堂", load_font(36, True), (245, 248, 252))
    draw_centered_text(d, (80, 170, 944, 290), "厚德  乐学  健康  阳光", load_font(56, True), (255, 232, 148))
    draw_centered_text(d, (100, 340, 924, 430), "Unit 4  Global Vision & Critical Thinking", load_font(32, False), (220, 236, 252))
    save_img(img, "tex_classroom_smartboard.png")

    # Rear bulletin board
    img = Image.new("RGB", (1024, 512), (34, 72, 52))
    d = ImageDraw.Draw(img)
    d.rectangle([14, 14, 1010, 498], outline=(218, 194, 128), width=6)
    draw_centered_text(d, (40, 28, 984, 110), "班级黑板报 · 书香致远 逐梦前行", load_font(44, True), (252, 236, 164))
    cards = [
        (48, 135, 340, 455, (236, 244, 232), "学习园地"),
        (366, 135, 658, 455, (246, 242, 226), "光荣榜"),
        (684, 135, 976, 455, (232, 240, 248), "班级公约"),
    ]
    for x0, y0, x1, y1, col, title in cards:
        d.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=col, outline=(180, 190, 180), width=3)
        draw_centered_text(d, (x0, y0 + 12, x1, y0 + 68), title, load_font(30, True), (32, 74, 52))
        for ly in range(y0 + 95, y1 - 24, 28):
            d.line([x0 + 24, ly, x1 - 24, ly], fill=(130, 148, 138), width=3)
    save_img(img, "tex_classroom_rear_board.png")

    # Classroom front motto
    img = Image.new("RGB", (1024, 220), (242, 239, 231))
    d = ImageDraw.Draw(img)
    d.rectangle([8, 8, 1016, 212], outline=(168, 42, 38), width=6)
    draw_centered_text(d, (24, 20, 1000, 200), "博学而不穷  笃行而不倦", load_font(68, True), (156, 24, 24), letter_spacing=6)
    save_img(img, "tex_classroom_motto.png")

    # Class doorplate
    img = Image.new("RGB", (512, 256), (24, 82, 146))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([12, 12, 500, 244], radius=22, outline=(238, 212, 132), width=6)
    draw_centered_text(d, (20, 34, 492, 138), "厚德外国语学校", load_font(36, True), (242, 224, 152))
    draw_centered_text(d, (20, 130, 492, 220), "高一 (1) 班", load_font(48, True), (252, 252, 252))
    save_img(img, "tex_class_doorplate.png")

    # Class culture wall (P0 NEW!)
    img = Image.new("RGB", (1024, 640), (246, 247, 244))
    d = ImageDraw.Draw(img)
    d.rectangle([10, 10, 1014, 630], outline=(38, 106, 168), width=8)
    d.rectangle([10, 10, 1014, 118], fill=(32, 98, 162))
    draw_centered_text(d, (30, 18, 994, 110), "班级文化墙 · 厚德 乐学 健康 阳光", load_font(44, True), (255, 255, 255))
    panels = [
        (36, 145, 340, 595, (230, 242, 252), (32, 98, 162), "班级风采"),
        (362, 145, 662, 595, (254, 244, 222), (196, 112, 22), "学习之星"),
        (684, 145, 988, 595, (232, 248, 236), (34, 128, 66), "值日与公约"),
    ]
    for x0, y0, x1, y1, bg, accent, title in panels:
        d.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=bg, outline=accent, width=4)
        d.rounded_rectangle([x0 + 16, y0 + 16, x1 - 16, y0 + 74], radius=10, fill=accent)
        draw_centered_text(d, (x0 + 16, y0 + 16, x1 - 16, y0 + 74), title, load_font(30, True), (255, 255, 255))
        # Simulated photo cards & text lines
        d.rectangle([x0 + 24, y0 + 96, x1 - 24, y0 + 235], fill=(255, 255, 255), outline=accent, width=2)
        d.rectangle([x0 + 36, y0 + 108, x1 - 36, y0 + 223], fill=(185, 212, 232))
        for ly in range(y0 + 265, y1 - 26, 30):
            d.line([x0 + 28, ly, x1 - 28, ly], fill=(120, 132, 142), width=4)
    save_img(img, "tex_class_culture_wall.png")


def gen_gate_and_qiusuo_textures():
    # South gate main vertical school name pylon
    img = Image.new("RGB", (512, 1024), (235, 230, 218))
    d = ImageDraw.Draw(img)
    d.rectangle([16, 16, 496, 1008], outline=(168, 156, 136), width=8)
    draw_vertical_text(d, 256, 56, 968, "赣州市厚德外国语学校", load_font(78, True), (156, 22, 22))
    save_img(img, "tex_south_gate_name_sign.png")

    # Gate couplets (Left / Right)
    for fn, txt in (
        ("tex_gate_couplet_left.png", "厚德博学育英才"),
        ("tex_gate_couplet_right.png", "文化天下谱新篇"),
    ):
        img = Image.new("RGB", (256, 768), (152, 22, 24))
        d = ImageDraw.Draw(img)
        d.rectangle([12, 12, 244, 756], outline=(236, 198, 92), width=6)
        draw_vertical_text(d, 128, 42, 726, txt, load_font(78, True), (244, 210, 104))
        save_img(img, fn)

    # 兴国路 8 plaque
    img = Image.new("RGB", (512, 256), (18, 72, 152))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([10, 10, 502, 246], radius=18, outline=(245, 248, 252), width=8)
    draw_centered_text(d, (20, 24, 492, 128), "兴 国 路", load_font(56, True), (252, 252, 252))
    draw_centered_text(d, (20, 126, 492, 230), "8 号", load_font(66, True), (255, 226, 120))
    save_img(img, "tex_xingguo_8_plaque.png")

    # Qiusuo Hall vertical plaques 求 / 索 / 楼
    for fn, ch in (("tex_qiusuo_qiu.png", "求"), ("tex_qiusuo_suo.png", "索"), ("tex_qiusuo_lou.png", "楼")):
        img = Image.new("RGB", (512, 512), (232, 226, 214))
        d = ImageDraw.Draw(img)
        d.rectangle([14, 14, 498, 498], outline=(186, 178, 162), width=6)
        draw_centered_text(d, (20, 20, 492, 492), ch, load_font(340, True), (158, 20, 20))
        save_img(img, fn)

    # Qiusuo LED screen
    img = Image.new("RGB", (1024, 160), (24, 6, 6))
    d = ImageDraw.Draw(img)
    d.rectangle([4, 4, 1020, 156], outline=(90, 20, 20), width=4)
    draw_centered_text(d, (20, 16, 1004, 144), "博学  审问  慎思  明辨  笃行", load_font(64, True), (255, 62, 44), letter_spacing=6)
    save_img(img, "tex_qiusuo_led.png")

    # SW / SE wing parapet mottos
    for fn, txt in (
        ("tex_motto_sw.png", "知行合一  格物致知  明德修身"),
        ("tex_motto_se.png", "止于至善  勤学笃行  阳光成长"),
    ):
        img = Image.new("RGB", (1536, 220), (232, 226, 214))
        d = ImageDraw.Draw(img)
        draw_centered_text(d, (24, 16, 1512, 204), txt, load_font(84, True), (154, 22, 22), letter_spacing=10)
        save_img(img, fn)


def gen_east_and_sports_banners():
    # East 1 culture wall
    img = Image.new("RGB", (1536, 512), (238, 235, 228))
    d = ImageDraw.Draw(img)
    d.rectangle([16, 16, 1520, 496], outline=(176, 36, 32), width=8)
    d.rectangle([16, 16, 1520, 136], fill=(166, 28, 26))
    draw_centered_text(d, (40, 24, 1496, 128), "厚德教育集团文化核心理念", load_font(56, True), (252, 234, 168), letter_spacing=8)
    draw_centered_text(d, (60, 168, 1476, 290), "厚德  乐学  健康  阳光", load_font(78, True), (158, 26, 24), letter_spacing=12)
    draw_centered_text(d, (60, 325, 1476, 440), "为每个孩子一生的幸福奠定优质基础", load_font(52, True), (46, 52, 58), letter_spacing=6)
    save_img(img, "tex_east1_culture_wall.png")

    # Campus boards (Green & Yellow)
    for fn, bg, hdr, title in (
        ("tex_board_green.png", (236, 246, 238), (34, 128, 66), "校园之窗 · 德育风采"),
        ("tex_board_yellow.png", (252, 246, 228), (206, 142, 20), "厚外榜样 · 卓越学子"),
    ):
        img = Image.new("RGB", (1024, 512), bg)
        d = ImageDraw.Draw(img)
        d.rectangle([10, 10, 1014, 502], outline=hdr, width=8)
        d.rectangle([10, 10, 1014, 104], fill=hdr)
        draw_centered_text(d, (24, 16, 1000, 98), title, load_font(44, True), (255, 255, 255))
        for i in range(3):
            x0 = 42 + i * 322
            d.rounded_rectangle([x0, 136, x0 + 296, 466], radius=12, fill=(255, 255, 255), outline=hdr, width=3)
            d.rectangle([x0 + 18, 156, x0 + 278, 308], fill=(196, 218, 208))
            for ly in range(334, 446, 28):
                d.line([x0 + 22, ly, x0 + 274, ly], fill=(130, 140, 136), width=3)
        save_img(img, fn)

    # Track & Rostrum banners
    for fn, txt in (
        ("tex_track_fence_banner.png", "每天锻炼一小时  健康工作五十年  幸福生活一辈子"),
        ("tex_rostrum_banner.png", "发展体育运动  增强人民体质  厚德外国语学校"),
    ):
        img = Image.new("RGB", (1536, 220), (176, 24, 24))
        d = ImageDraw.Draw(img)
        d.rectangle([8, 8, 1528, 212], outline=(244, 206, 98), width=6)
        draw_centered_text(d, (24, 18, 1512, 202), txt, load_font(62, True), (255, 232, 136), letter_spacing=6)
        save_img(img, fn)


def gen_p0_identity_textures():
    # 1. 校训墙 "厚德 乐学 健康 阳光"
    img = Image.new("RGB", (1536, 512), (236, 230, 218))
    d = ImageDraw.Draw(img)
    d.rectangle([18, 18, 1518, 494], outline=(168, 36, 30), width=10)
    d.rectangle([34, 34, 1502, 478], outline=(204, 168, 88), width=4)
    draw_centered_text(d, (60, 58, 1476, 148), "赣 州 市 厚 德 外 国 语 学 校  ·  校 训", load_font(38, True), (112, 92, 68))
    draw_centered_text(d, (60, 158, 1476, 378), "厚德  乐学  健康  阳光", load_font(118, True), (162, 22, 22), letter_spacing=18)
    draw_centered_text(d, (60, 386, 1476, 456), "VIRTUE  ·  JOYFUL LEARNING  ·  HEALTH  ·  SUNSHINE", load_font(28, False), (120, 108, 92))
    save_img(img, "tex_motto_wall_main.png")

    # 2. 入口标语 1: "做一个有良知 有梦想 积极进取的公民"
    img = Image.new("RGB", (1536, 320), (158, 24, 26))
    d = ImageDraw.Draw(img)
    d.rectangle([12, 12, 1524, 308], outline=(242, 206, 104), width=8)
    draw_centered_text(d, (36, 40, 1500, 218), "做一个有良知 有梦想 积极进取的公民", load_font(76, True), (255, 232, 142), letter_spacing=6)
    draw_centered_text(d, (36, 214, 1500, 286), "厚德外国语学校育人目标", load_font(32, False), (242, 212, 178), letter_spacing=8)
    save_img(img, "tex_slogan_citizen.png")

    # 3. 入口标语 2: "为每个孩子一生的幸福奠定优质基础"
    img = Image.new("RGB", (1536, 320), (20, 74, 138))
    d = ImageDraw.Draw(img)
    d.rectangle([12, 12, 1524, 308], outline=(242, 206, 104), width=8)
    draw_centered_text(d, (36, 40, 1500, 218), "为每个孩子一生的幸福奠定优质基础", load_font(76, True), (255, 246, 210), letter_spacing=6)
    draw_centered_text(d, (36, 214, 1500, 286), "厚德外国语学校办学理念", load_font(32, False), (192, 220, 248), letter_spacing=8)
    save_img(img, "tex_slogan_happiness.png")

    # 4. 四大学部标识牌（高中部 / 国际部 / 小学部 / 初中部）
    divisions = [
        ("tex_div_highschool.png", "高 中 部", "HIGH SCHOOL DIVISION", (162, 26, 26), (255, 228, 134)),
        ("tex_div_international.png", "国 际 部", "INTERNATIONAL DIVISION", (20, 78, 142), (252, 244, 210)),
        ("tex_div_primary.png", "小 学 部", "PRIMARY SCHOOL DIVISION", (32, 124, 68), (255, 244, 186)),
        ("tex_div_junior.png", "初 中 部", "JUNIOR HIGH DIVISION", (184, 114, 18), (255, 250, 232)),
    ]
    for fn, cn, en, bg, fg in divisions:
        img = Image.new("RGB", (768, 256), bg)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([12, 12, 756, 244], radius=20, outline=(242, 214, 126), width=7)
        draw_centered_text(d, (24, 28, 744, 156), cn, load_font(86, True), fg, letter_spacing=10)
        draw_centered_text(d, (24, 162, 744, 226), en, load_font(28, False), (242, 244, 246), letter_spacing=2)
        save_img(img, fn)

    # 5. High-res East Wall Campus Cultural Mural (replaces sin/cos pixel doodle)
    w, h = 1024, 512
    img = Image.new("RGB", (w, h), (222, 232, 238))
    d = ImageDraw.Draw(img)
    # Soft gradient sky
    for y in range(h):
        t = y / float(h)
        r = int(206 + 34 * t)
        g = int(222 + 22 * t)
        b = int(234 + 12 * t)
        d.line([0, y, w, y], fill=(r, g, b))
    # Layered rolling green hills
    pts1 = [(0, h)] + [(x, int(h * (0.76 - 0.11 * math.sin(x / 190.0 + 0.3)))) for x in range(0, w + 16, 16)] + [(w, h)]
    pts2 = [(0, h)] + [(x, int(h * (0.85 - 0.08 * math.cos(x / 150.0)))) for x in range(0, w + 16, 16)] + [(w, h)]
    d.polygon(pts1, fill=(102, 158, 96))
    d.polygon(pts2, fill=(68, 128, 68))
    # Stylized camphor tree on right
    d.rectangle([828, 250, 862, 435], fill=(82, 62, 46))
    for cx, cy, rx, ry, col in (
        (845, 200, 120, 88, (54, 118, 56)),
        (785, 230, 82, 64, (74, 142, 68)),
        (900, 232, 78, 60, (62, 128, 60)),
        (845, 160, 86, 62, (88, 156, 76)),
    ):
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col)
    # Crisp campus motto calligraphy on mural
    draw_centered_text(d, (46, 92, 690, 210), "厚德  乐学  健康  阳光", load_font(66, True), (32, 76, 112), letter_spacing=6)
    draw_centered_text(d, (46, 218, 690, 294), "做一个有良知 有梦想 积极进取的公民", load_font(36, True), (44, 96, 68), letter_spacing=2)
    draw_centered_text(d, (46, 304, 690, 360), "赣州市厚德外国语学校", load_font(28, False), (78, 92, 102), letter_spacing=6)
    save_img(img, "tex_eastwall_mural_cine.png")


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_slate_paving()
    gen_tower_facade("tex_tower_cream.png", (212, 200, 182), (76, 94, 112), (186, 174, 158))
    gen_tower_facade("tex_tower_grey.png", (184, 188, 194), (66, 84, 102), (156, 160, 166))
    gen_tower_facade("tex_tower_warm.png", (206, 182, 158), (78, 92, 108), (178, 156, 134))
    gen_classroom_textures()
    gen_gate_and_qiusuo_textures()
    gen_east_and_sports_banners()
    gen_p0_identity_textures()
    count = len([f for f in os.listdir(TEX_DIR) if f.lower().endswith(".png")])
    print(f"GENERATED_CAMPUS_TEXTURES: {count} PNGs in {TEX_DIR}")


if __name__ == "__main__":
    main()
