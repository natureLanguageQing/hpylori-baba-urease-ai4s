#!/usr/bin/env python3
"""Render a 1920x1080 (16:9) custom video cover with strict 4:3 center-safe typography
(all text & badges inside x in [280, 1640] so Bilibili 16:9 & 4:3 previews never crop text).
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
W, H = 1920, 1080


def find_font(bold: bool = True) -> str:
    cands = (
        [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        ]
        if bold
        else [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        ]
    )
    for p in cands:
        if Path(p).exists():
            return p
    return "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def main() -> None:
    out_dir = ROOT / "video"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_png = out_dir / "hpylori_direction4_cover_16x9.png"

    f_bold = find_font(True)
    f_reg = find_font(False)

    img = Image.new("RGB", (W, H), (9, 17, 38))
    draw = ImageDraw.Draw(img)

    # Subtle radial-like layered accent geometry on edges (purely decorative outside 4:3 zone)
    draw.ellipse([-260, -180, 520, 620], fill=(17, 38, 72))
    draw.ellipse([1420, 460, 2220, 1260], fill=(16, 48, 78))
    draw.rectangle([0, 0, W, 14], fill=(46, 196, 182))
    draw.rectangle([0, H - 14, W, H], fill=(245, 166, 35))

    # Central 4:3 safe zone: x in [240, 1680], keep all text inside [300, 1620]
    cx = W // 2

    # Top institution badge
    badge_txt = "贝能达医养康研究院  ·  AI4S 开源研究"
    f_badge = ImageFont.truetype(f_bold, 36)
    bw = draw.textlength(badge_txt, font=f_badge)
    draw.rounded_rectangle(
        [cx - bw / 2 - 34, 82, cx + bw / 2 + 34, 152],
        radius=35,
        fill=(18, 52, 74),
        outline=(46, 196, 182),
        width=3,
    )
    draw.text((cx - bw / 2, 95), badge_txt, font=f_badge, fill=(46, 196, 182))

    # Main giant punchy title (2 lines, high contrast)
    t1 = "AI 攻克幽门螺杆菌"
    t2 = "双靶点药物与抗逃逸疫苗"
    f_t1 = ImageFont.truetype(f_bold, 118)
    f_t2 = ImageFont.truetype(f_bold, 92)
    w1 = draw.textlength(t1, font=f_t1)
    w2 = draw.textlength(t2, font=f_t2)
    # Shadow + main text
    draw.text((cx - w1 / 2 + 4, 210 + 4), t1, font=f_t1, fill=(4, 8, 20))
    draw.text((cx - w1 / 2, 210), t1, font=f_t1, fill=(255, 255, 255))
    draw.text((cx - w2 / 2 + 4, 362 + 4), t2, font=f_t2, fill=(4, 8, 20))
    draw.text((cx - w2 / 2, 362), t2, font=f_t2, fill=(245, 190, 55))

    # Subtitle line
    sub = "Urease 1.95Å 双镍对接  ×  BabA 162株 ESM-2 650M"
    f_sub = ImageFont.truetype(f_bold, 42)
    ws = draw.textlength(sub, font=f_sub)
    draw.text((cx - ws / 2, 505), sub, font=f_sub, fill=(195, 224, 240))

    # 3 KPI highlight pills inside 4:3 safe zone (total width = 1240, x in [340, 1580])
    pills = [
        ("384 分子", "6模型消融 + 3Å门禁", (46, 196, 182)),
        ("162 临床株", "精准避开G242逃逸", (245, 166, 35)),
        ("MIT 开源", "全云端一键复现", (231, 111, 81)),
    ]
    pw = 390
    gap = 35
    start_x = cx - (3 * pw + 2 * gap) // 2
    for i, (k_big, k_sub, col) in enumerate(pills):
        px = start_x + i * (pw + gap)
        draw.rounded_rectangle([px, 608, px + pw, 828], radius=20, fill=(20, 34, 66), outline=col, width=4)
        fb = ImageFont.truetype(f_bold, 58)
        fs = ImageFont.truetype(f_reg, 30)
        wb = draw.textlength(k_big, font=fb)
        ws2 = draw.textlength(k_sub, font=fs)
        draw.text((px + (pw - wb) / 2, 642), k_big, font=fb, fill=col)
        draw.text((px + (pw - ws2) / 2, 742), k_sub, font=fs, fill=(235, 242, 250))

    # Bottom bar inside 4:3 safe zone
    foot = "研究背景  ·  研究目标  ·  Stage 1–4.5 全流程进展"
    f_foot = ImageFont.truetype(f_bold, 38)
    wf = draw.textlength(foot, font=f_foot)
    draw.rounded_rectangle([cx - wf / 2 - 40, 888, cx + wf / 2 + 40, 968], radius=16, fill=(16, 40, 68), outline=(72, 108, 160), width=2)
    draw.text((cx - wf / 2, 904), foot, font=f_foot, fill=(244, 247, 252))

    img.save(out_png)
    print(f"Saved 16:9 (4:3 center-safe) cover -> {out_png} ({out_png.stat().st_size} bytes)")

    # Also render dedicated 3:4 vertical cover (1080x1440) for Douyin/Kuaishou 竖封面3:4 slot
    vw, vh = 1080, 1440
    vcx = vw // 2
    vimg = Image.new("RGB", (vw, vh), (9, 17, 38))
    vd = ImageDraw.Draw(vimg)
    vd.ellipse([-200, -140, 420, 480], fill=(17, 38, 72))
    vd.ellipse([660, 920, 1340, 1600], fill=(16, 48, 78))
    vd.rectangle([0, 0, vw, 16], fill=(46, 196, 182))
    vd.rectangle([0, vh - 16, vw, vh], fill=(245, 166, 35))

    # Top badge (wide padding inside [90, 990])
    fb_v = ImageFont.truetype(f_bold, 34)
    vb_txt = "贝能达医养康研究院 · AI4S"
    vbw = vd.textlength(vb_txt, font=fb_v)
    vd.rounded_rectangle([vcx - vbw / 2 - 34, 96, vcx + vbw / 2 + 34, 166], radius=35, fill=(18, 52, 74), outline=(46, 196, 182), width=3)
    vd.text((vcx - vbw / 2, 108), vb_txt, font=fb_v, fill=(46, 196, 182))

    # Big stacked headline (fits comfortably inside 1080 width)
    ft1 = ImageFont.truetype(f_bold, 96)
    ft2 = ImageFont.truetype(f_bold, 80)
    ft3 = ImageFont.truetype(f_bold, 80)
    for txt, fnt, y, col in [
        ("AI 攻克", ft1, 224, (255, 255, 255)),
        ("幽门螺杆菌", ft1, 344, (255, 255, 255)),
        ("双靶点药物与", ft2, 486, (245, 190, 55)),
        ("抗逃逸疫苗", ft3, 588, (245, 190, 55)),
    ]:
        tw = vd.textlength(txt, font=fnt)
        vd.text((vcx - tw / 2 + 3, y + 3), txt, font=fnt, fill=(4, 8, 20))
        vd.text((vcx - tw / 2, y), txt, font=fnt, fill=col)

    # Subtitle
    fsub_v = ImageFont.truetype(f_bold, 34)
    for txt, y in [
        ("Urease 1.95Å 双镍对接", 714),
        ("BabA 162株 ESM-2 650M", 768),
    ]:
        tw = vd.textlength(txt, font=fsub_v)
        vd.text((vcx - tw / 2, y), txt, font=fsub_v, fill=(195, 224, 240))

    # 3 stacked KPI cards
    vpills = [
        ("384 分子", "6 模型消融 + 3.0Å 双镍门禁", (46, 196, 182)),
        ("162 临床株", "精准避开 G242 免疫逃逸热点", (245, 166, 35)),
        ("MIT 开源", "GitHub Actions 全云端复现", (231, 111, 81)),
    ]
    for i, (kb, ks, col) in enumerate(vpills):
        py = 856 + i * 144
        vd.rounded_rectangle([96, py, vw - 96, py + 118], radius=20, fill=(20, 34, 66), outline=col, width=4)
        fkb = ImageFont.truetype(f_bold, 46)
        fks = ImageFont.truetype(f_reg, 30)
        vd.text((134, py + 30), kb, font=fkb, fill=col)
        vd.text((400, py + 40), ks, font=fks, fill=(235, 242, 250))

    # Bottom footer pill
    ff_v = ImageFont.truetype(f_bold, 32)
    vfoot = "研究背景 · 研究目标 · Stage 1–4.5 进展"
    vfw = vd.textlength(vfoot, font=ff_v)
    vd.rounded_rectangle([vcx - vfw / 2 - 34, 1308, vcx + vfw / 2 + 34, 1378], radius=16, fill=(16, 40, 68), outline=(72, 108, 160), width=2)
    vd.text((vcx - vfw / 2, 1322), vfoot, font=ff_v, fill=(244, 247, 252))

    out_3x4 = out_dir / "hpylori_direction4_cover_3x4.png"
    vimg.save(out_3x4)
    print(f"Saved 3:4 vertical cover -> {out_3x4} ({out_3x4.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
