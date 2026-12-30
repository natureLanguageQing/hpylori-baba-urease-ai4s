#!/usr/bin/env python3
"""Render dedicated 16:9 (4:3 center-safe) and 3:4 (1080x1440) custom covers
in a crisp White + Crimson Red editorial theme for the v0.6.0 AI4S Deep-Dive video.
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]

WHITE = (255, 255, 255)
BG = (252, 252, 253)
RED = (200, 16, 46)         # Academic crimson #C8102E
DEEP_RED = (153, 27, 27)    # Deep burgundy #991B1B
ROSE_BG = (255, 241, 242)   # Soft rose card tint #FFF1F2
ROSE_LIGHT = (254, 226, 226)
BORDER = (248, 180, 188)
INK = (17, 24, 39)          # High-contrast dark ink #111827
MUTED = (75, 85, 99)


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
    f_bold = find_font(True)
    f_reg = find_font(False)

    # === 1. 16:9 Cover (1920x1080, strict 4:3 center-safe zone x in [300, 1620]) ===
    W, H = 1920, 1080
    cx = W // 2
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # Decorative edge accents outside 4:3 safe zone
    d.ellipse([-260, -180, 480, 560], fill=ROSE_BG)
    d.ellipse([1440, 500, 2220, 1260], fill=ROSE_BG)
    d.rectangle([0, 0, W, 18], fill=RED)
    d.rectangle([0, H - 18, W, H], fill=RED)

    # Top solid red institution pill
    fb = ImageFont.truetype(f_bold, 35)
    btxt = "贝能达医养康研究院  ·  AI4S 科研方法论复盘"
    bw = d.textlength(btxt, font=fb)
    d.rounded_rectangle([cx - bw / 2 - 36, 74, cx + bw / 2 + 36, 146], radius=36, fill=RED)
    d.text((cx - bw / 2, 87), btxt, font=fb, fill=WHITE)

    # Main 2-line punchy title (Ink + Crimson Red)
    t1 = "五次证伪驱动架构演进"
    t2 = "幽门螺杆菌 AI4S 深度复盘"
    ft1 = ImageFont.truetype(f_bold, 108)
    ft2 = ImageFont.truetype(f_bold, 88)
    w1, w2 = d.textlength(t1, font=ft1), d.textlength(t2, font=ft2)
    d.text((cx - w1 / 2, 196), t1, font=ft1, fill=INK)
    d.text((cx - w2 / 2, 338), t2, font=ft2, fill=RED)

    # Subtitle
    sub = "方法 → 问题 → 现象 → 推导 → 算法架构优化"
    fsub = ImageFont.truetype(f_bold, 42)
    ws = d.textlength(sub, font=fsub)
    d.text((cx - ws / 2, 476), sub, font=fsub, fill=DEEP_RED)

    # 3 KPI highlight boxes inside 4:3 safe zone
    cards = [
        ("2D GNN 证伪", "Scaffold 过拟合→3D", RED),
        ("3.0Å 门禁", "破 Vina 假阳性反转", DEEP_RED),
        ("G242 逃逸", "162株+ESM-2 650M", RED),
    ]
    pw, gap = 390, 35
    sx = cx - (3 * pw + 2 * gap) // 2
    for i, (k1, k2, col) in enumerate(cards):
        px = sx + i * (pw + gap)
        d.rounded_rectangle([px, 582, px + pw, 808], radius=20, fill=WHITE, outline=col, width=4)
        d.rectangle([px, 582, px + pw, 598], fill=col)
        f1 = ImageFont.truetype(f_bold, 52)
        f2 = ImageFont.truetype(f_reg, 30)
        d.text((px + (pw - d.textlength(k1, font=f1)) / 2, 626), k1, font=f1, fill=col)
        d.text((px + (pw - d.textlength(k2, font=f2)) / 2, 720), k2, font=f2, fill=INK)

    # Footer pill
    foot = "13 分钟硬核复盘  ·  MIT 全云端开源可复现"
    ff = ImageFont.truetype(f_bold, 38)
    wf = d.textlength(foot, font=ff)
    d.rounded_rectangle([cx - wf / 2 - 38, 874, cx + wf / 2 + 38, 956], radius=16, fill=ROSE_BG, outline=RED, width=3)
    d.text((cx - wf / 2, 892), foot, font=ff, fill=DEEP_RED)

    p16 = out_dir / "hpylori_deep_dive_cover_16x9.png"
    img.save(p16)
    print(f"Saved White+Red 16:9 cover -> {p16}")

    # === 2. 3:4 Vertical Cover (1080x1440) ===
    vw, vh = 1080, 1440
    vcx = vw // 2
    vimg = Image.new("RGB", (vw, vh), BG)
    vd = ImageDraw.Draw(vimg)
    vd.ellipse([-200, -140, 420, 480], fill=ROSE_BG)
    vd.ellipse([660, 920, 1340, 1600], fill=ROSE_BG)
    vd.rectangle([0, 0, vw, 18], fill=RED)
    vd.rectangle([0, vh - 18, vw, vh], fill=RED)

    fbv = ImageFont.truetype(f_bold, 34)
    vbt = "贝能达医养康研究院 · 深度复盘"
    vbw = vd.textlength(vbt, font=fbv)
    vd.rounded_rectangle([vcx - vbw / 2 - 34, 90, vcx + vbw / 2 + 34, 162], radius=36, fill=RED)
    vd.text((vcx - vbw / 2, 104), vbt, font=fbv, fill=WHITE)

    ftv1 = ImageFont.truetype(f_bold, 92)
    ftv2 = ImageFont.truetype(f_bold, 76)
    for txt, fnt, y, col in [
        ("五次证伪", ftv1, 214, INK),
        ("驱动架构演进", ftv1, 330, INK),
        ("幽门螺杆菌", ftv2, 466, RED),
        ("AI4S 科研复盘", ftv2, 566, RED),
    ]:
        tw = vd.textlength(txt, font=fnt)
        vd.text((vcx - tw / 2, y), txt, font=fnt, fill=col)

    fsubv = ImageFont.truetype(f_bold, 34)
    for txt, y in [
        ("方法 → 问题 → 现象", 688),
        ("推导 → 算法架构优化", 742),
    ]:
        tw = vd.textlength(txt, font=fsubv)
        vd.text((vcx - tw / 2, y), txt, font=fsubv, fill=DEEP_RED)

    vcards = [
        ("2D 证伪", "Scaffold 过拟合转向 3D", RED),
        ("3.0Å 门禁", "破 Vina 5Å 外围假阳性", DEEP_RED),
        ("G242 逃逸", "162株 + ESM-2 650M 融合", RED),
    ]
    for i, (k1, k2, col) in enumerate(vcards):
        py = 832 + i * 144
        vd.rounded_rectangle([92, py, vw - 92, py + 118], radius=20, fill=WHITE, outline=col, width=4)
        vd.rectangle([92, py, 108, py + 118], fill=col)
        vd.text((134, py + 30), k1, font=ImageFont.truetype(f_bold, 44), fill=col)
        vd.text((395, py + 40), k2, font=ImageFont.truetype(f_reg, 30), fill=INK)

    ffv = ImageFont.truetype(f_bold, 32)
    vf = "13 分钟硬核复盘 · MIT 全云端开源"
    vfw = vd.textlength(vf, font=ffv)
    vd.rounded_rectangle([vcx - vfw / 2 - 34, 1300, vcx + vfw / 2 + 34, 1372], radius=16, fill=ROSE_BG, outline=RED, width=3)
    vd.text((vcx - vfw / 2, 1315), vf, font=ffv, fill=DEEP_RED)

    p34 = out_dir / "hpylori_deep_dive_cover_3x4.png"
    vimg.save(p34)
    print(f"Saved White+Red 3:4 cover -> {p34}")


if __name__ == "__main__":
    main()
