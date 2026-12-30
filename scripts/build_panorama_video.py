#!/usr/bin/env python3
"""Render an 8-slide 1080p Panoramic Overview Video (White + Academic Crimson Red theme) on GitHub Actions.

Showcases 贝能达医养康研究院's Three-Pillar Open-Source AI4S Research Matrix:
  - Direction A: H. pylori Dual-Track Urease Inhibitor + BabA/UreB Anti-Escape Vaccine (Stage 1-7 Complete)
  - Direction B: MetaCliff-AI4S Few-Shot Metalloprotein Activity Cliff & 90% Conformal UQ (CA-II & HDAC6)
  - Direction C: AMPK / SIRT1 Dual-Target Metabolic & Healthy Aging Natural Product AI4S Platform

Also renders 16:9 (4:3-center-safe) and 3:4 custom covers.
"""

from __future__ import annotations

import asyncio
import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
W, H = 1920, 1080

# White + Academic Crimson Red Palette
BG = (252, 252, 253)          # #FCFCFD
CARD = (255, 255, 255)        # #FFFFFF
CARD_TINT = (255, 244, 245)   # #FFF4F5
BORDER = (235, 196, 202)      # #EBC4CA
ACCENT = (200, 16, 46)        # #C8102E (Academic Crimson Red)
DARK_RED = (153, 27, 27)      # #991B1B
CHARCOAL = (24, 24, 27)       # #18181B
MUTED = (82, 82, 91)          # #52525B
LIGHT_GRAY = (241, 245, 249)  # #F1F5F9
WHITE = (255, 255, 255)


def find_font(bold: bool = False) -> tuple[str, int]:
    """Return (font_path, ttc_index) preferring Simplified Chinese (SC) face inside NotoSansCJK .ttc."""
    cands = (
        [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/System/Library/Fonts/STHeiti Light.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for p in cands:
        if not Path(p).exists():
            continue
        if p.endswith(".ttc"):
            # Probe TTC sub-faces to pick Simplified Chinese (SC) instead of index 0 (JP)
            for idx in range(6):
                try:
                    f = ImageFont.truetype(p, size=24, index=idx)
                    name = " ".join(f.getname()).upper()
                    if " SC" in name or "SC " in name or name.endswith("SC") or "HANS" in name:
                        return p, idx
                except Exception:
                    break
            return p, 2 if "NotoSansCJK" in p else 0
        return p, 0
    return "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 0


F_BOLD, F_BOLD_IDX = find_font(True)
F_REG, F_REG_IDX = find_font(False)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(F_BOLD if bold else F_REG, size=size, index=F_BOLD_IDX if bold else F_REG_IDX)


def wrap_text(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    lines: list[str] = []
    for para in text.split("\n"):
        if not para:
            lines.append("")
            continue
        cur = ""
        for ch in para:
            test = cur + ch
            if draw.textlength(test, font=fnt) <= max_w:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = ch
        if cur:
            lines.append(cur)
    return lines


def draw_wrapped(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    fnt: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    max_w: int,
    line_gap: int = 9,
) -> int:
    cur_y = y
    for ln in wrap_text(draw, text, fnt, max_w):
        if ln == "":
            cur_y += line_gap + 6
            continue
        draw.text((x, cur_y), ln, font=fnt, fill=fill)
        bbox = draw.textbbox((x, cur_y), ln, font=fnt)
        cur_y = bbox[3] + line_gap
    return cur_y


def paste_figure(img: Image.Image, draw: ImageDraw.ImageDraw, fig_path: Path, box: tuple[int, int, int, int]) -> None:
    x1, y1, x2, y2 = box
    draw.rounded_rectangle([x1, y1, x2, y2], radius=14, fill=WHITE, outline=BORDER, width=3)
    if not fig_path.exists():
        draw.text((x1 + 30, (y1 + y2) // 2), f"Missing: {fig_path.name}", font=font(20), fill=MUTED)
        return
    fig = Image.open(fig_path).convert("RGB")
    pad = 10
    aw, ah = (x2 - x1) - 2 * pad, (y2 - y1) - 2 * pad
    sc = min(aw / fig.width, ah / fig.height)
    nw, nh = int(fig.width * sc), int(fig.height * sc)
    img.paste(fig.resize((nw, nh), Image.Resampling.LANCZOS), (x1 + pad + (aw - nw) // 2, y1 + pad + (ah - nh) // 2))


def new_slide(idx: int, total: int, tag: str, subtitle: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, W, 7], fill=(245, 224, 228))
    draw.rectangle([0, 0, int(W * idx / total), 7], fill=ACCENT)

    if idx > 1:
        tw = int(draw.textlength(tag, font=font(22, True))) + 44
        draw.rounded_rectangle([64, 26, 64 + tw, 68], radius=8, fill=ACCENT)
        draw.text((86, 34), tag, font=font(22, True), fill=WHITE)
        org = "贝能达医养康研究院  ·  AI for Science 三大开源科研全景图（A · B · C）"
        ow = draw.textlength(org, font=font(20, True))
        draw.text((W - 64 - ow, 35), org, font=font(20, True), fill=MUTED)

    draw.rectangle([0, H - 94, W, H], fill=ACCENT)
    draw.line([(0, H - 94), (W, H - 94)], fill=DARK_RED, width=2)
    sf = font(23, True)
    slines = wrap_text(draw, subtitle, sf, W - 220)[:2]
    sy = H - 80 if len(slines) == 2 else H - 62
    for ln in slines:
        lw = draw.textlength(ln, font=sf)
        draw.text(((W - lw) / 2, sy), ln, font=sf, fill=WHITE)
        sy += 34
    draw.text((W - 115, H - 59), f"{idx:02d} / {total:02d}", font=font(20, True), fill=(255, 228, 232))
    return img, draw


def draw_card(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    title: str,
    body: str,
    accent: tuple[int, int, int] = ACCENT,
    tinted: bool = False,
    title_size: int = 24,
    body_size: int = 20,
) -> None:
    x1, y1, x2, y2 = box
    fill = CARD_TINT if tinted else CARD
    draw.rounded_rectangle([x1, y1, x2, y2], radius=14, fill=fill, outline=accent, width=2)
    draw.rectangle([x1, y1 + 14, x1 + 8, y2 - 14], fill=accent)
    draw.text((x1 + 26, y1 + 18), title, font=font(title_size, True), fill=accent)
    draw_wrapped(draw, x1 + 26, y1 + 58, body, font(body_size), CHARCOAL, (x2 - x1) - 48, line_gap=8)


def draw_kpi_pill(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    value: str,
    label: str,
    accent: tuple[int, int, int] = ACCENT,
) -> None:
    x1, y1, x2, y2 = box
    draw.rounded_rectangle([x1, y1, x2, y2], radius=14, fill=CARD_TINT, outline=accent, width=2)
    fv = font(36, True)
    vw = draw.textlength(value, font=fv)
    draw.text((x1 + (x2 - x1 - vw) / 2, y1 + 16), value, font=fv, fill=accent)
    fl = font(18, True)
    lw = draw.textlength(label, font=fl)
    draw.text((x1 + (x2 - x1 - lw) / 2, y1 + 70), label, font=fl, fill=CHARCOAL)


def render_covers(video_dir: Path) -> None:
    """Render 4:3-center-safe 16:9 cover and 3:4 vertical cover in White + Crimson Red."""
    # 16:9 (all key elements centered inside [265..1655] so 4:3 crop has zero clipping)
    c16 = Image.new("RGB", (1920, 1080), BG)
    d = ImageDraw.Draw(c16)
    d.rectangle([0, 0, 1920, 22], fill=ACCENT)
    d.rectangle([0, 1058, 1920, 1080], fill=ACCENT)
    d.rectangle([0, 22, 18, 1058], fill=(245, 224, 228))
    d.rectangle([1902, 22, 1920, 1058], fill=(245, 224, 228))

    sx = 270
    d.rounded_rectangle([sx, 72, sx + 720, 134], radius=10, fill=ACCENT)
    d.text((sx + 28, 86), "贝能达医养康研究院 · AI for Science 科研全景图", font=font(27, True), fill=WHITE)

    d.text((sx, 168), "三大 AI for Science 开源科研矩阵全景", font=font(60, True), fill=CHARCOAL)
    d.text((sx, 258), "幽门螺杆菌双轨 × 金属蛋白活性悬崖 × AMPK/SIRT1 抗衰", font=font(36, True), fill=ACCENT)

    kpis = [
        ("3 大仓库", "MIT 全流程云端开源"),
        ("0.9565", "A: 双镍物理重打分 AUC"),
        ("-12.0%", "B: 悬崖误差直降 + 90% UQ"),
        ("0.940", "C: SIRT1/AMPK 双靶点"),
    ]
    for i, (val, lbl) in enumerate(kpis):
        x1 = sx + i * 352
        draw_kpi_pill(d, (x1, 340, x1 + 324, 466), val, lbl)

    # 3 real cloud figures side by side inside [270..1650]
    paste_figure(c16, d, ROOT / "figures" / "fig8_stage7a_tier1_egnn_screening.png", (sx, 505, sx + 444, 990))
    paste_figure(c16, d, ROOT / "figures" / "panorama" / "b_hdac6_conformal.png", (sx + 468, 505, sx + 912, 990))
    paste_figure(c16, d, ROOT / "figures" / "panorama" / "c_dual_synergy.png", (sx + 936, 505, sx + 1380, 990))
    c16.save(video_dir / "panorama_cover_16x9.png")

    # 3:4 Vertical Cover (1080x1440)
    c34 = Image.new("RGB", (1080, 1440), BG)
    d3 = ImageDraw.Draw(c34)
    d3.rectangle([0, 0, 1080, 24], fill=ACCENT)
    d3.rectangle([0, 1416, 1080, 1440], fill=ACCENT)
    d3.rounded_rectangle([72, 70, 810, 138], radius=10, fill=ACCENT)
    d3.text((100, 86), "贝能达医养康研究院 · AI for Science", font=font(31, True), fill=WHITE)

    end_y = draw_wrapped(d3, 72, 175, "三大 AI for Science\n开源科研矩阵全景图", fnt=font(74, True), fill=CHARCOAL, max_w=940, line_gap=18)
    draw_wrapped(d3, 72, end_y + 20, "感染与免疫 × 金属蛋白算法 × 健康老龄化抗衰", fnt=font(36, True), fill=ACCENT, max_w=940, line_gap=10)

    draw_kpi_pill(d3, (72, 500, 520, 628), "方向 A · 收官", "H. pylori 药物+疫苗 (Stage 1–7)")
    draw_kpi_pill(d3, (560, 500, 1008, 628), "方向 B · 算法", "MetaCliff 悬崖预测 + 90% UQ")
    draw_kpi_pill(d3, (72, 652, 520, 780), "方向 C · 医养康", "AMPK/SIRT1 双靶点 (22,583条)")
    draw_kpi_pill(d3, (560, 652, 1008, 780), "MIT 开源", "全云端 GitHub Actions 可复现")

    paste_figure(c34, d3, ROOT / "figures" / "panorama" / "b_hdac6_conformal.png", (72, 820, 524, 1350))
    paste_figure(c34, d3, ROOT / "figures" / "panorama" / "c_dual_synergy.png", (556, 820, 1008, 1350))
    c34.save(video_dir / "panorama_cover_3x4.png")


def build_slides(work: Path) -> list[dict[str, str]]:
    slides = [
        {
            "id": "01_panorama_cover",
            "tag": "01 · 科研全景总览",
            "subtitle": "贝能达医养康研究院 · 三大 AI for Science 开源科研矩阵全景图（感染免疫 × 底层算法 × 慢病抗衰）",
            "narration": (
                "大家好，欢迎来到贝能达医养康研究院的AI for Science科研全景图专题。"
                "过去一段时间，我们坚持全部实验在GitHub Actions云端可复现运行、全部源码按MIT协议开放的原则，"
                "从单一靶点切入，逐步演化出今天这张覆盖三大独立方向的AI for Science科研矩阵全景图："
                "方向A，聚焦幽门螺杆菌的小分子脲酶抑制剂与抗逃逸多表位疫苗双轨收官；"
                "方向B，将金属酶实战中沉淀的经验抽象为通用算法框架MetaCliff，攻克小样本金属蛋白活性悬崖与保形不确定性量化；"
                "方向C，紧扣研究院医养康定位，正式开启AMPK与SIRT1双靶点健康老龄化与天然产物筛选新赛道。"
                "今天用几分钟，带大家鸟瞰这三线并进的全貌、核心数据与底层方法论。"
            ),
        },
        {
            "id": "02_architecture_map",
            "tag": "02 · 三大战略架构全景图",
            "subtitle": "同一套防泄漏 + 物理先验 + 云端闭环底盘，驱动 A / B / C 三条独立科研管线协同演进",
            "narration": (
                "这张全景架构图，展示了我们三个方向之间严密的内在逻辑。"
                "最底层是贝能达AI for Science统一技术底盘：严苛的Bemis-Murcko零泄漏骨架划分、多数据库实时清洗、PAINS和Brenk成药性门禁，"
                "以及零本地算力占用的GitHub Actions全自动化云端工作流。"
                "在这个统一底盘之上，长出三根支柱："
                "第一根支柱是方向A，解决幽门螺杆菌临床耐药与免疫逃逸痛点，已经走完从Stage 1到Stage 7的全部闭环，并沉淀出中英文论文终稿；"
                "第二根支柱是方向B，把方向A中发现的金属中心配位与活性悬崖难题抽离出来，在人源碳酸酐酶CA-II和HDAC6上验证通用算法；"
                "第三根支柱是方向C，把这套AI for Science引擎直接赋能大健康与抗衰老领域，对两万两千多条AMPK和SIRT1活性数据展开双靶点协同挖掘。"
            ),
        },
        {
            "id": "03_dirA_urease",
            "tag": "03 · 方向 A（上）：双镍脲酶小分子",
            "subtitle": "方向 A 赛道 1：384 分子严苛清洗 → 116 羟肟酸全灭 → 物理双镍重打分 AUC 达 0.9565",
            "narration": (
                "先看方向A的小分子脲酶赛道。我们从ChEMBL精准锁定CHEMBL3885651，严格隔离植物刀豆脲酶，清洗出384个唯一分子。"
                "六模型五种子骨架划分训练与SHAP解剖揭露了一个关键事实：116个传统羟肟酸分子竟然零个通过Tier-1清洁成药性标准，全部71个清洁候选都是非羟肟酸。"
                "在9S33双镍晶体对接中，原生Vina因忽略双镍配位而失效；"
                "我们提出物理引导的双镍配位距离惩罚公式与SE(3)等变图网络NiAwareEGNN，在全部71个清洁分子五折交叉验证中，"
                "物理双镍重打分将ROC-AUC推升至0.9565，2D与3D混合集成达到0.9348，并锁定20个直接螯合双镍的清洁先导，首选CHEMBL5593736和5591821。"
            ),
        },
        {
            "id": "04_dirA_vaccine",
            "tag": "04 · 方向 A（下）：BabA 抗逃逸疫苗",
            "subtitle": "方向 A 赛道 2：162 株 × ESM-2 650M 避开 G242 热点 → 东亚 HLA 96.3% + 4 条 DNA 蓝图",
            "narration": (
                "再看方向A的疫苗赛道。剔除7ZQT晶体伴侣链后，我们证实人源中和抗体AbBA与Lewis b结合位点重叠高达90%。"
                "联合162株临床BabA菌株保守度与ESM-2 650M蛋白语言模型，我们发现两者高度正交，精准识别出第242位甘氨酸42.3%的临床逃逸热点，"
                "从而锁定绕开热点、100%保守的核心表位。"
                "随后通过面向东亚DRB1等位基因的贪心集覆盖算法，仅增补一条人源安全UreB表位，就将东亚HLA-II覆盖率从46.3%拉升至75.1%，I类加II类联合覆盖高达96.3%。"
                "最终完成CTB_v2和hBD3_v2的密码子优化与去尿苷10.4%人源mRNA设计，导出四条可合成DNA序列，并整理完成中英文论文终稿正式收官。"
            ),
        },
        {
            "id": "05_dirB_metacliff",
            "tag": "05 · 方向 B：MetaCliff 通用算法",
            "subtitle": "MetaCliff-AI4S：2D+MBG+3D 三模态融合 + 90% 保形预测，CA-II 悬崖误差直降 12.0%",
            "narration": (
                "方向A做完后，我们把视野放大到更底层的AI for Science算法创新——这就是方向B，MetaCliff开源框架。"
                "金属蛋白是极其重要的一类药物靶点，但在小样本骨架外推时，结构微变常引发活性断崖式跳变，且常规模型给不出可信误差范围。"
                "我们在人源碳酸酐酶CA-II的11050条Ki和HDAC6的8602条IC50基准上，构建了2D指纹、16类金属螯合基团特征与3D螯合咬距的三模态融合架构，"
                "结合悬崖加权异构集成与Split Conformal保形预测。"
                "刚刚完成的GitHub云端消融验证显示：在CA-II上，三模态融合将整体RMSE降到0.501，活性悬崖误差Cliff-RMSE直降12.0%，90%保形区间实测覆盖率达93.2%，悬崖覆盖率100%；"
                "在HDAC6上，2D加MBG模态将悬崖覆盖率提升6.7%至73.3%，整体覆盖率93.4%，严格兑现了有限样本不确定性保障。"
            ),
        },
        {
            "id": "06_dirC_aging",
            "tag": "06 · 方向 C：医养康 AMPK/SIRT1 抗衰",
            "subtitle": "AMPK/SIRT1 双靶点抗衰平台：22,583 条 ChEMBL 库，骨架划分 AUC 0.857 / 0.940",
            "narration": (
                "方向C，直接锚定贝能达医养康研究院的大健康与慢病抗衰使命。"
                "我们聚焦人体能量代谢总开关AMPK与长寿去乙酰化酶SIRT1，实时核实了22583条ChEMBL人源活性记录和8套高分辨共晶结构，包括经典的白藜芦醇复合物5BTR。"
                "在首轮全量云端运行中，严苛骨架划分下的Baseline在AMPK上取得ROC-AUC 0.857，在SIRT1上取得0.940的高精度；"
                "从1754个去重候选分子中，我们筛出840个零PAINS、零Brenk、零Lipinski违背的清洁分子，"
                "锁定了类药性QED高达0.948的CHEMBL4863826等一批高潜力双靶点协同先导；"
                "同时通过天然产物富集分析发现，异喹啉小檗碱类生物碱与苯并咪唑药效团在清洁双靶点队列中的保留率远高于传统多酚。"
            ),
        },
        {
            "id": "07_methodology",
            "tag": "07 · 沉淀出的 4 条 AI for Science 黄金法则",
            "subtitle": "横跨 3 大方向、上万条实测数据与 3 套云端流水线，验证出的 4 条可迁移科研法则",
            "narration": (
                "把A、B、C三个方向放在一起横向复盘，我们提炼出四条经得起实测检验的AI for Science黄金法则："
                "第一，数据洁癖决定上限：严格骨架划分、跨物种隔离与成药性过滤，能从源头避免90%的虚假高分；"
                "第二，物理先验优于盲目堆参数：在小样本金属蛋白与药物筛选中，2D树模型融合显式物理配位与3D几何，稳定超越纯黑盒深度学习；"
                "第三，预测必须自带置信区间：通过Split Conformal保形预测，让AI清楚地告诉药物化学家哪些悬崖区域高风险、哪些区域高把握；"
                "第四，科研代码即实验记录：所有数据拉取、训练、消融与白红学术出图全部托管在GitHub Actions，真正做到一键复现、透明审计。"
            ),
        },
        {
            "id": "08_opensource_roadmap",
            "tag": "08 · 三大开源仓库与未来路线",
            "subtitle": "贝能达医养康研究院 · 三大 MIT 开源仓库已全部上线，欢迎 Star、复现与跨学科合作",
            "narration": (
                "目前，贝能达医养康研究院的三大AI for Science开源仓库已经全部上线GitHub并采用MIT协议开放："
                "方向A，hpylori-baba-urease-ai4s，已完结收官，含中英文论文终稿与九张学术图表；"
                "方向B，metalloprotein-cliff-ai4s，已完成CA-II与HDAC6云端首轮消融，下一步将拓展多构象3D与三种保形模式对比；"
                "方向C，beinengda-metabolic-aging-ai4s，已完成全量双靶点基线，下一步将接入药食同源天然产物库与5ISO、4ZZJ双靶点分子对接。"
                "这里是贝能达医养康研究院，感谢观看本期AI for Science全景图视频，欢迎大家前往GitHub Star、复现和交流合作，我们下期见！"
            ),
        },
    ]

    total = len(slides)

    # --- Slide 01: Panorama Cover ---
    s = slides[0]
    img, draw = new_slide(1, total, s["tag"], s["subtitle"])
    draw.rounded_rectangle([84, 68, 760, 128], radius=10, fill=ACCENT)
    draw.text((114, 81), "贝能达医养康研究院 · AI for Science 科研全景图", font=font(26, True), fill=WHITE)
    draw.text((84, 158), "三大 AI for Science 开源科研矩阵全景图", font=font(60, True), fill=CHARCOAL)
    draw.text((84, 244), "从幽门螺杆菌双轨突破、金属蛋白通用算法到 AMPK/SIRT1 慢病抗衰", font=font(32, True), fill=ACCENT)

    pillars = [
        (
            "方向 A · 感染与免疫（收官）",
            "hpylori-baba-urease-ai4s",
            "• Stage 1–7 完结 + 中英文论文终稿\n• 物理双镍重打分 ROC-AUC 0.9565\n• 162 株+ESM-2 650M 东亚 HLA 96.3%\n• 4 条可合成 DNA + 9 张学术图",
            ACCENT,
            True,
        ),
        (
            "方向 B · 通用算法（云端验证）",
            "metalloprotein-cliff-ai4s",
            "• 人源金属蛋白 CA-II & HDAC6 基准\n• 2D + 16 类 MBG + 3D 咬距三模态\n• CA-II 悬崖误差直降 12.0%\n• 90% Split Conformal 实测 93.2%+",
            DARK_RED,
            False,
        ),
        (
            "方向 C · 医养康抗衰（全量跑通）",
            "beinengda-metabolic-aging-ai4s",
            "• AMPK / SIRT1 共 22,583 条 ChEMBL\n• 骨架划分 AUC 0.857 / 0.940\n• 840 个清洁候选 + 130 天然产物匹配\n• QED 0.948 高类药双靶点先导",
            CHARCOAL,
            True,
        ),
    ]
    for i, (pt, repo, body, col, tint) in enumerate(pillars):
        x1 = 84 + i * 598
        draw_card(draw, (x1, 325, x1 + 566, 775), pt, f"仓库：{repo}\n\n{body}", accent=col, tinted=tint, title_size=25, body_size=21)

    draw.rounded_rectangle([84, 815, 1836, 920], radius=14, fill=LIGHT_GRAY, outline=BORDER, width=2)
    draw.text(
        (124, 850),
        "统一工程规范：100% MIT 开源  ·  100% GitHub Actions 云端可复现  ·  100% 白红学术视觉体系  ·  零本地重算力占用",
        font=font(24, True),
        fill=CHARCOAL,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 02: Vector Architecture Map ---
    s = slides[1]
    img, draw = new_slide(2, total, s["tag"], s["subtitle"])
    draw.text((64, 90), "一张图看懂：贝能达医养康研究院 AI for Science 三大战略架构全景", font=font(40, True), fill=CHARCOAL)

    # Top banner: Vision
    draw.rounded_rectangle([64, 158, 1856, 232], radius=12, fill=ACCENT)
    vt = "顶层科研愿景：以可解释、可验证、全云端可复现的 AI for Science 引擎，贯通「精准抗感染 → 通用药物算法 → 健康老龄化慢病干预」"
    vw = draw.textlength(vt, font=font(23, True))
    draw.text(((W - vw) / 2, 182), vt, font=font(23, True), fill=WHITE)

    # 3 Columns with vertical connectors
    cols = [
        ("支柱 A · 感染与计算免疫", "H. pylori Urease + BabA/UreB", ["ChEMBL 384 分子 + 9S33 双镍", "162 株临床 BabA + ESM-2 650M", "物理双镍惩罚 + 贪心 HLA 覆盖", "成果：中英文论文终稿 & 4 条 DNA"], ACCENT),
        ("支柱 B · 通用 AI for Science", "MetaCliff 跨靶点悬崖外推", ["CA-II (11,050) + HDAC6 (8,602)", "2D + 16 类 MBG + 3D 螯合咬距", "悬崖加权异构集成 + Split Conformal", "成果：悬崖误差 -12% & 93.4% 覆盖"], DARK_RED),
        ("支柱 C · 医养康与抗衰老", "AMPK + SIRT1 双靶点协同", ["ChEMBL 22,583 条 + 8 套 PDB", "QED / SA / PAINS / Brenk 门禁", "双靶点协同打分 + 天然产物富集", "成果：840 清洁候选 & 5ISO/5BTR 蓝图"], CHARCOAL),
    ]
    for i, (ct, sub, bullets, col) in enumerate(cols):
        x1 = 64 + i * 608
        x2 = x1 + 576
        # Connector line from top banner
        cx = (x1 + x2) // 2
        draw.line([(cx, 232), (cx, 268)], fill=col, width=4)
        draw.polygon([(cx - 8, 262), (cx + 8, 262), (cx, 274)], fill=col)

        draw.rounded_rectangle([x1, 274, x2, 742], radius=16, fill=CARD, outline=col, width=3)
        draw.rounded_rectangle([x1, 274, x2, 344], radius=16, fill=col)
        draw.rectangle([x1, 326, x2, 344], fill=col)
        draw.text((x1 + 24, 292), ct, font=font(26, True), fill=WHITE)
        draw.text((x1 + 24, 360), sub, font=font(22, True), fill=col)

        by = 412
        for b in bullets:
            draw.rounded_rectangle([x1 + 22, by, x2 - 22, by + 64], radius=10, fill=CARD_TINT if i != 2 else LIGHT_GRAY, outline=BORDER, width=1)
            draw.text((x1 + 38, by + 18), "• " + b, font=font(20, True), fill=CHARCOAL)
            by += 78

        # Connector line to bottom foundation
        draw.line([(cx, 742), (cx, 782)], fill=col, width=4)
        draw.polygon([(cx - 8, 750), (cx + 8, 750), (cx, 738)], fill=col)

    # Bottom foundation bar
    draw.rounded_rectangle([64, 782, 1856, 940], radius=16, fill=CARD_TINT, outline=ACCENT, width=3)
    draw.text((96, 800), "统一底层工程与算法基座（Beinengda AI for Science Core Platform）", font=font(26, True), fill=ACCENT)
    mods = ["零泄漏 Murcko 骨架划分", "PAINS / Brenk / QED 洁净门禁", "物理几何先验 + 异构集成", "GitHub Actions 云端 CI/CD"]
    for i, m in enumerate(mods):
        mx1 = 96 + i * 438
        draw.rounded_rectangle([mx1, 852, mx1 + 414, 914], radius=10, fill=WHITE, outline=ACCENT, width=2)
        mw = draw.textlength(m, font=font(20, True))
        draw.text((mx1 + (414 - mw) / 2, 870), m, font=font(20, True), fill=CHARCOAL)
    img.save(work / f"{s['id']}.png")

    # --- Slide 03: Direction A (Urease) ---
    s = slides[2]
    img, draw = new_slide(3, total, s["tag"], s["subtitle"])
    draw.text((64, 90), "方向 A（上）：幽门螺杆菌双镍脲酶小分子抑制剂闭环突破", font=font(40, True), fill=CHARCOAL)
    paste_figure(img, draw, ROOT / "figures" / "fig8_stage7a_tier1_egnn_screening.png", (64, 155, 1856, 615))
    draw_card(
        draw, (64, 640, 635, 945),
        "数据清洗与成药性解剖",
        "• 锁定 CHEMBL3885651（384 唯一分子），\n  严格隔离植物刀豆脲酶（防跨物种污染）。\n"
        "• SHAP 揭露 QED 为首要负驱动特征：\n  116 个羟肟酸 0/116 通过 Tier-1 Clean！\n"
        "• 全部 71 个清洁候选均为非羟肟酸结构。",
        accent=ACCENT, tinted=True, body_size=19,
    )
    draw_card(
        draw, (670, 640, 1245, 945),
        "物理双镍重打分 + 3D EGNN 验证",
        "• 全量 71 个清洁分子 9S33 对接 + 5-Fold CV：\n"
        "  Raw Vina AUC 0.9275 → 物理双镍惩罚\n  (λ=3.0) 飙升至 0.9565（最高）！\n"
        "• SE(3) NiAwareEGNN 误差 1.49e-08；\n  2D+3D 混合集成 AUC 0.9348 超越纯 2D。",
        accent=DARK_RED, tinted=False, body_size=19,
    )
    draw_card(
        draw, (1280, 640, 1856, 945),
        "锁定 20 个清洁双镍螯合先导",
        "• 20 个分子直入双镍第一配位层 (≤2.6 Å)，\n  跨越 7 种不同化学骨架。\n"
        "• #1 CHEMBL5593736：pIC50=6.27, dNi=2.42 Å\n"
        "• #2 CHEMBL5591821：QED=0.926, dNi=2.43 Å\n"
        "• 酶活 → 全细胞 MIC 转化 Spearman = 1.000。",
        accent=CHARCOAL, tinted=True, body_size=19,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 04: Direction A (Vaccine) ---
    s = slides[3]
    img, draw = new_slide(4, total, s["tag"], s["subtitle"])
    draw.text((64, 90), "方向 A（下）：BabA+UreB 抗逃逸多表位疫苗与工程化收官", font=font(40, True), fill=CHARCOAL)
    paste_figure(img, draw, ROOT / "figures" / "fig7_stage6_htl_opt_esmfold.png", (64, 155, 945, 600))
    paste_figure(img, draw, ROOT / "figures" / "fig9_stage7b_cloning_mrna_profile.png", (975, 155, 1856, 600))
    draw_card(
        draw, (64, 625, 945, 945),
        "抗逃逸定位与东亚 HLA 96.3% 覆盖",
        "• 剔除 7ZQT 结晶伴侣链，证实中和抗体 AbBA 与 Le^b 重叠 90%。\n"
        "• 162 株临床保守度 × ESM-2 650M 正交锁定 G242 (42.3%) 逃逸热点，\n  优选 100% 保守表位 243–257 与 184–198。\n"
        "• 贪心集覆盖仅增补 1 条人源安全 UreB 表位（KRYLSKYTINPAIAHGIS），\n  东亚 HLA-II 从 46.3% → 75.1%（8/8 DRB1），联合覆盖 96.3%！",
        accent=ACCENT, tinted=True, body_size=19,
    )
    draw_card(
        draw, (975, 625, 1856, 945),
        "表达优化、去尿苷 mRNA 与中英文论文收官",
        "• CTB_v2 (243 aa, 27.2 kDa, 4 Cys) 与 hBD3_v2 (185 aa, 8 Cys)：\n  E. coli 密码子 CAI 0.993–0.998，0 禁用内切酶残留。\n"
        "• 人源 mRNA 去尿苷优化：Human CAI 0.999–1.000，CDS U 仅 10.4%–10.5%。\n"
        "• 4 条完整 DNA FASTA + 英文终稿 PAPER_DRAFT.md + 中文终稿\n  PAPER_DRAFT_ZH.md 已全部同步至 GitHub 正式收官！",
        accent=CHARCOAL, tinted=False, body_size=19,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 05: Direction B (MetaCliff-AI4S) ---
    s = slides[4]
    img, draw = new_slide(5, total, s["tag"], s["subtitle"])
    draw.text((64, 90), "方向 B：MetaCliff-AI4S 金属蛋白活性悬崖通用算法与保形 UQ", font=font(40, True), fill=CHARCOAL)
    paste_figure(img, draw, ROOT / "figures" / "panorama" / "b_ca2_ablation_rmse.png", (64, 155, 945, 615))
    paste_figure(img, draw, ROOT / "figures" / "panorama" / "b_hdac6_conformal.png", (975, 155, 1856, 615))
    draw_card(
        draw, (64, 640, 945, 945),
        "核心算法创新：三模态融合 + 悬崖加权异构集成",
        "• 2D 指纹（ECFP4 + MACCS + 理化）+ 16 类金属螯合基团（MBG/ZBG,\n  配位齿数, HSAB 供体比）+ 3D 螯合咬距（2.2–3.4 Å 供体对数与径向伸展）。\n"
        "• CA-II (CHEMBL205, Ki) 云端消融：Full Hybrid 将 RMSE 从 0.529 降至\n  0.501 (R² 0.604)，活性悬崖误差 Cliff-RMSE 从 0.816 降至 0.718 (-12.0%)！",
        accent=ACCENT, tinted=True, body_size=19,
    )
    draw_card(
        draw, (975, 640, 1856, 945),
        "90% Split Conformal 有限样本不确定性保障",
        "• 引入分布无关 Normalized Split Conformal Prediction，利用异构集成\n  成员分歧 σ(x) 自适应缩放区间：平滑区紧致、活性悬崖区自动展宽。\n"
        "• 云端实测（目标名义覆盖 90.0%）：\n  CA-II 实测 PICP = 93.2%（悬崖覆盖 100.0%）\n  HDAC6 (2D+MBG) 实测 PICP = 93.4%（悬崖覆盖 73.3%, +6.7%）！",
        accent=DARK_RED, tinted=False, body_size=19,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 06: Direction C (AMPK/SIRT1 Aging) ---
    s = slides[5]
    img, draw = new_slide(6, total, s["tag"], s["subtitle"])
    draw.text((64, 90), "方向 C：贝能达医养康 AMPK / SIRT1 双靶点抗衰与天然产物平台", font=font(40, True), fill=CHARCOAL)
    paste_figure(img, draw, ROOT / "figures" / "panorama" / "c_dual_synergy.png", (64, 155, 945, 615))
    paste_figure(img, draw, ROOT / "figures" / "panorama" / "c_np_enrichment.png", (975, 155, 1856, 615))
    draw_card(
        draw, (64, 640, 945, 945),
        "全量 ChEMBL 云端基线（22,583 条原始活性记录）",
        "• 核实人源 AMPK 4 个主力靶点（18,899 条）+ SIRT1（3,684 条）及\n  8 套高分辨 PDB 结构（5ISO / 6B1U / 4ZZJ / 5BTR 白藜芦醇共晶）。\n"
        "• 严格 Murcko 骨架划分首轮云端实测：\n  AMPK (n=965)：ROC-AUC = 0.8566 | PR-AUC = 0.8770\n  SIRT1 (n=790)：ROC-AUC = 0.9401 | PR-AUC = 0.8154！",
        accent=ACCENT, tinted=True, body_size=19,
    )
    draw_card(
        draw, (975, 640, 1856, 945),
        "840 个清洁双靶点候选与天然产物骨架规律",
        "• 1,754 个唯一分子 → 840 个零 PAINS / 零 Brenk / 零 Lipinski 违背清洁\n  分子（47.9%）→ 130 个匹配健康老龄化天然产物骨架。\n"
        "• Top 清洁高类药先导：CHEMBL4863826 (QED 0.948, SA 2.52, 协同 0.717)、\n  CHEMBL4855963 (QED 0.936) 与 CHEMBL3427768。\n"
        "• 富集洞察：异喹啉/小檗碱与苯并咪唑骨架较传统多酚更具清洁双靶优势。",
        accent=CHARCOAL, tinted=False, body_size=19,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 07: 4 Golden Rules ---
    s = slides[6]
    img, draw = new_slide(7, total, s["tag"], s["subtitle"])
    draw.text((64, 90), "三线复盘：我们沉淀出的 4 条可迁移 AI for Science 科研黄金法则", font=font(40, True), fill=CHARCOAL)

    rules = [
        (
            "法则 1 · 数据洁癖决定模型上限",
            "• 严格 Bemis-Murcko 零泄漏骨架划分，拒绝随机划分虚高指标。\n"
            "• 跨物种严格隔离（H. pylori vs 刀豆）+ 晶体伴侣链精准剔除。\n"
            "• 前置 PAINS / Brenk / QED 成药性门禁，避免在不可成药骨架上空转。",
            ACCENT,
            True,
        ),
        (
            "法则 2 · 物理先验胜过盲目堆参数",
            "• 小样本金属蛋白中，2D 树模型 + 显式物理双镍惩罚 / MBG+3D 咬距\n  稳定超越纯端到端黑盒深度图网络。\n"
            "• 领域结构先验（9S33 2.6 Å 螯合层、162 株 × ESM-2 正交）是最强杠杆。",
            DARK_RED,
            False,
        ),
        (
            "法则 3 · AI 预测必须自带可信区间",
            "• 活性悬崖区不能只给单点预测；引入 Split Conformal Prediction 后，\n  以严格数学保证实现 ≥90% 实测覆盖率（CA-II 93.2% / HDAC6 93.4%）。\n"
            "• 帮药物化学家区分「高把握先导」与「高风险悬崖」。",
            CHARCOAL,
            False,
        ),
        (
            "法则 4 · 科研代码即云端实验记录",
            "• 所有数据拉取、训练、消融、对接与白红学术出图全部在 GitHub Actions\n  自动执行并产出 Artifact 报告，零本地算力负担。\n"
            "• 每一次结论都可一键复现、透明审计、平滑迁移至新靶点。",
            ACCENT,
            True,
        ),
    ]
    for i, (rt, rb, col, tint) in enumerate(rules):
        cx = i % 2
        ry = i // 2
        x1 = 64 + cx * 916
        y1 = 175 + ry * 380
        draw_card(draw, (x1, y1, x1 + 876, y1 + 345), rt, rb, accent=col, tinted=tint, title_size=26, body_size=21)
    img.save(work / f"{s['id']}.png")

    # --- Slide 08: Open Source & Roadmap ---
    s = slides[7]
    img, draw = new_slide(8, total, s["tag"], s["subtitle"])
    draw.text((64, 90), "三大 MIT 开源仓库全景入口与下一步演进路线", font=font(42, True), fill=CHARCOAL)

    repos = [
        (
            "方向 A · 幽门螺杆菌双轨药物与疫苗（已收官）",
            "https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s",
            "交付：Stage 1–7 完整报告 · 中英文论文终稿 · 9 张 300-DPI 学术图 · 4 条 DNA FASTA · 4 期开源视频",
            ACCENT,
        ),
        (
            "方向 B · 金属蛋白活性悬崖通用算法（MetaCliff-AI4S）",
            "https://github.com/natureLanguageQing/metalloprotein-cliff-ai4s",
            "已完：CA-II & HDAC6 云端首轮消融与 90% 保形报告  |  下一步：3 种保形模式对比 + 多构象 3D 升级",
            DARK_RED,
        ),
        (
            "方向 C · 医养康 AMPK/SIRT1 慢病与抗衰平台",
            "https://github.com/natureLanguageQing/beinengda-metabolic-aging-ai4s",
            "已完：22,583 条 ChEMBL 全量基线与 840 清洁先导  |  下一步：药食同源天然产物库 + 5ISO/4ZZJ 双靶点对接",
            CHARCOAL,
        ),
    ]
    for i, (rt, url, desc, col) in enumerate(repos):
        y1 = 165 + i * 182
        draw.rounded_rectangle([64, y1, 1856, y1 + 158], radius=14, fill=CARD_TINT if i == 0 else CARD, outline=col, width=2)
        draw.rectangle([64, y1 + 14, 74, y1 + 144], fill=col)
        draw.text((98, y1 + 18), rt, font=font(26, True), fill=col)
        draw.text((98, y1 + 60), url, font=font(22, True), fill=CHARCOAL)
        draw.text((98, y1 + 102), desc, font=font(20), fill=MUTED)

    draw.rounded_rectangle([64, 735, 1856, 930], radius=18, fill=ACCENT)
    draw.text((112, 768), "贝能达医养康研究院  ·  AI for Science 药物发现与计算免疫学团队", font=font(34, True), fill=WHITE)
    draw.text((112, 832), "全部三大项目均以 MIT License 开源 · 欢迎学术界与产业界同行 Star / Fork / 复现 / 联合推进！", font=font(25, True), fill=(255, 228, 232))
    img.save(work / f"{s['id']}.png")

    return slides


async def synthesize_voice(text: str, out_mp3: Path, voice: str = "zh-CN-YunxiNeural") -> None:
    try:
        import edge_tts  # type: ignore

        comm = edge_tts.Communicate(text, voice=voice, rate="+5%")
        await comm.save(str(out_mp3))
        if out_mp3.exists() and out_mp3.stat().st_size > 1000:
            return
    except Exception as exc:
        print(f"  [warn] edge-tts failed ({exc}), falling back to gTTS...")
    from gtts import gTTS  # type: ignore

    gTTS(text=text, lang="zh-CN").save(str(out_mp3))


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return float(out)


def main() -> None:
    video_dir = ROOT / "video"
    video_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = video_dir / "beinengda_ai4s_panorama_v100.mp4"

    print("[1/4] Rendering 16:9 (4:3-safe) and 3:4 White+Red custom panorama covers...")
    render_covers(video_dir)

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        print("[2/4] Rendering 8 Full-HD 1080p Panorama slides...")
        slides = build_slides(work)

        print("[3/4] Synthesizing Chinese neural voiceover...")
        segs: list[Path] = []
        manifest_slides = []
        for s in slides:
            img_p = work / f"{s['id']}.png"
            mp3_p = work / f"{s['id']}.mp3"
            seg_p = work / f"{s['id']}.mp4"
            asyncio.run(synthesize_voice(s["narration"], mp3_p))
            dur = probe_duration(mp3_p)
            pad_dur = round(dur + 0.7, 2)
            print(f"  {s['id']}: audio={dur:.2f}s -> clip={pad_dur:.2f}s")
            cmd = [
                "ffmpeg", "-y", "-loop", "1", "-i", str(img_p), "-i", str(mp3_p),
                "-filter_complex",
                f"[0:v]scale=1920:1080,fade=t=in:st=0:d=0.35,fade=t=out:st={pad_dur - 0.35:.2f}:d=0.35[v];"
                f"[1:a]apad=pad_dur=0.7,atrim=0:{pad_dur:.2f}[a]",
                "-map", "[v]", "-map", "[a]", "-t", f"{pad_dur:.2f}",
                "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "20",
                "-c:a", "aac", "-b:a", "192k", "-ar", "44100", str(seg_p),
            ]
            subprocess.run(cmd, check=True, capture_output=True)
            segs.append(seg_p)
            manifest_slides.append({"id": s["id"], "tag": s["tag"], "duration_s": pad_dur})

        print("[4/4] Concatenating 8 segments into final Full-HD Panorama MP4...")
        concat_txt = work / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{p}'" for p in segs) + "\n", encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(out_mp4)],
            check=True,
            capture_output=True,
        )

    total_dur = probe_duration(out_mp4)
    size_mb = round(out_mp4.stat().st_size / (1024 * 1024), 2)
    manifest = {
        "video_file": str(out_mp4.relative_to(ROOT)),
        "cover_16x9": "video/panorama_cover_16x9.png",
        "cover_3x4": "video/panorama_cover_3x4.png",
        "resolution": "1920x1080",
        "fps": 30,
        "duration_s": round(total_dur, 2),
        "size_mb": size_mb,
        "slides": manifest_slides,
    }
    (video_dir / "panorama_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Panorama video generated: {out_mp4} ({size_mb} MB, {total_dur:.1f}s)")


if __name__ == "__main__":
    main()
