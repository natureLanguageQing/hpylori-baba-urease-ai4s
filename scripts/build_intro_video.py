#!/usr/bin/env python3
"""Generate a 1080p Full-HD Chinese narrated introduction video on GitHub Actions:
Covers Research Background, Research Objectives, and Stage 1-4.5 Research Progress
with embedded real 300-DPI figures and 贝能达医养康研究院 branding.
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

# Color palette (deep biotech navy + emerald accent)
BG = (11, 19, 43)          # #0B132B
CARD = (22, 35, 68)        # #162344
CARD_BORDER = (46, 72, 122)
ACCENT = (46, 196, 182)    # #2EC4B6
AMBER = (245, 166, 35)     # #F5A623
CORAL = (231, 111, 81)     # #E76F51
TEXT = (244, 247, 252)
MUTED = (176, 192, 218)
WHITE = (255, 255, 255)


def find_cjk_font(bold: bool = False) -> str:
    candidates = (
        [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for p in candidates:
        if Path(p).exists():
            return p
    # Fallback search
    for root in ("/usr/share/fonts", "/System/Library/Fonts"):
        rp = Path(root)
        if rp.exists():
            for f in rp.rglob("*CJK*.tt*"):
                return str(f)
    return "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


FONT_BOLD_PATH = find_cjk_font(bold=True)
FONT_REG_PATH = find_cjk_font(bold=False)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD_PATH if bold else FONT_REG_PATH, size=size)


def wrap_text(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    lines: list[str] = []
    for para in text.split("\n"):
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
    line_gap: int = 10,
) -> int:
    lines = wrap_text(draw, text, fnt, max_w)
    cur_y = y
    for ln in lines:
        draw.text((x, cur_y), ln, font=fnt, fill=fill)
        bbox = draw.textbbox((x, cur_y), ln, font=fnt)
        cur_y = bbox[3] + line_gap
    return cur_y


def new_canvas(slide_idx: int, total_slides: int, section_tag: str, subtitle: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Top progress bar
    prog_w = int(W * (slide_idx / total_slides))
    draw.rectangle([0, 0, W, 6], fill=(26, 40, 74))
    draw.rectangle([0, 0, prog_w, 6], fill=ACCENT)

    # Top header bar (skip on cover)
    if slide_idx > 1:
        draw.rounded_rectangle([64, 34, 64 + 260, 76], radius=8, fill=(24, 58, 78))
        draw.text((84, 42), section_tag, font=font(22, bold=True), fill=ACCENT)
        org_txt = "贝能达医养康研究院 · H. pylori AI4S 方向 4"
        ow = draw.textlength(org_txt, font=font(20))
        draw.text((W - 64 - ow, 44), org_txt, font=font(20), fill=MUTED)

    # Bottom subtitle ribbon
    draw.rectangle([0, H - 102, W, H], fill=(7, 13, 30))
    draw.line([(0, H - 102), (W, H - 102)], fill=CARD_BORDER, width=2)
    sub_fnt = font(24)
    sub_lines = wrap_text(draw, subtitle, sub_fnt, W - 200)[:2]
    sy = H - 86 if len(sub_lines) == 2 else H - 68
    for ln in sub_lines:
        lw = draw.textlength(ln, font=sub_fnt)
        draw.text(((W - lw) / 2, sy), ln, font=sub_fnt, fill=TEXT)
        sy += 34

    # Page counter
    pg = f"{slide_idx:02d} / {total_slides:02d}"
    draw.text((W - 110, H - 64), pg, font=font(20), fill=MUTED)
    return img, draw


def paste_figure_in_card(img: Image.Image, draw: ImageDraw.ImageDraw, fig_path: Path, box: tuple[int, int, int, int]) -> None:
    x1, y1, x2, y2 = box
    draw.rounded_rectangle([x1, y1, x2, y2], radius=14, fill=WHITE, outline=CARD_BORDER, width=3)
    if not fig_path.exists():
        return
    fig = Image.open(fig_path).convert("RGB")
    pad = 14
    avail_w = (x2 - x1) - 2 * pad
    avail_h = (y2 - y1) - 2 * pad
    scale = min(avail_w / fig.width, avail_h / fig.height)
    nw, nh = int(fig.width * scale), int(fig.height * scale)
    fig_r = fig.resize((nw, nh), Image.Resampling.LANCZOS)
    ox = x1 + pad + (avail_w - nw) // 2
    oy = y1 + pad + (avail_h - nh) // 2
    img.paste(fig_r, (ox, oy))


def build_slides(out_dir: Path) -> list[dict[str, str]]:
    slides_spec = [
        {
            "id": "01_cover",
            "tag": "项目总览",
            "narration": "欢迎了解贝能达医养康研究院幽门螺杆菌方向四研究进展。本项目聚焦脲酶小分子抑制剂筛选与BabA黏附素抗逃逸多表位疫苗的AI4S计算设计，并已实现全流程开源与云端复现。",
            "subtitle": "贝能达医养康研究院 · 幽门螺杆菌方向 4：靶向 BabA 黏附素与 Urease 脲酶的 AI4S 药物与疫苗设计",
        },
        {
            "id": "02_background",
            "tag": "01 研究背景",
            "narration": "幽门螺杆菌感染是消化性溃疡与胃癌的首要可控诱因，随着抗生素耐药率持续攀升，非抗生素精准干预势在必行。脲酶是细菌中和胃酸定植的核心双镍金属酶，2026年9月新发布的1.95埃共晶结构9S33提供了高分辨锚点。同时，2026年12月《科学·转化医学》两篇背靠背研究证实，靶向BabA黏附素的阻断抗体与稳定化疫苗能够有效阻断定植并预防实验性胃癌。",
            "subtitle": "研究背景：耐药挑战下，Urease（1.95 Å 新共晶 9S33）与 BabA（Sci. Transl. Med. 2026 阻断路线）双靶点价值凸显",
        },
        {
            "id": "03_objectives",
            "tag": "02 研究目标",
            "narration": "围绕上述临床痛点，我们确立双轨并行目标。子赛道A面向脲酶小分子抑制剂，建立物种特异数据集与严格骨架外推、活性悬崖评估基准，突破双镍金属中心打分失真难题，筛选高类药性非羟肟酸与整菌有效候选。子赛道B面向BabA与UreB协同疫苗，以人源中和抗体7ZQT与血型糖链4ZH7的结构交集为锚点，结合临床菌株保守性与ESM-2突变约束，设计抗逃逸、零脱靶的阻断表位。",
            "subtitle": "研究目标：子赛道 A（Urease 双镍小分子筛选）与子赛道 B（BabA + UreB 抗逃逸阻断表位设计）双轨并进",
        },
        {
            "id": "04_data_audit",
            "tag": "03 进展 · 数据底座",
            "narration": "在数据与结构底座建设阶段，我们对三大公开库完成了全量实时核实与避坑清洗。ChEMBL确认主靶点CHEMBL3885651共811条记录，避免使用旧单蛋白编号漏掉94%数据，去重获得384个唯一分子并检出81对活性悬崖，同时严格隔离刀豆跨物种数据。结构方面，获取9S33完整双镍配位口袋图，并纠错剔除7ZQT中的伴侣纳米抗体NB19，精准提取人源中和抗体AbBA接触界面。IEDB合并三大菌株共1552条实验记录，筛选出253个阳性线性表位。",
            "subtitle": "研究进展①：三大公开库全量核实固化（384 唯一 Urease 分子 / 9S33 双镍口袋图 / 7ZQT 链纠错 / 1,552 条 IEDB）",
        },
        {
            "id": "05_urease_ablation",
            "tag": "03 进展 · 小分子消融",
            "narration": "子赛道A在GitHub Actions云端完成了6类模型五随机种子消融实验。随机划分下LightGBM表现最优，但切换至陌生骨架划分后，纯二维图网络与多层感知机明显过拟合，随机森林保持最佳泛化排序。SHAP可解释性分析进一步揭示，QED类药性是头号负向权衡因子，量化说明传统羟肟酸抑制剂普遍存在类药性偏低的瓶颈。",
            "subtitle": "研究进展②：6 模型 5-Seed 消融证实小样本 2D GNN 骨架过拟合，SHAP 量化羟肟酸“活性-类药性”权衡",
        },
        {
            "id": "06_urease_docking",
            "tag": "03 进展 · 9S33 双镍对接",
            "narration": "针对双镍金属中心，我们在云端对9S33开展了重对接与批量对接验证。共晶配体FIA重对接RMSD为4.32埃，且纯Vina打分与实验活性呈弱负相关，直接印证通用力场在金属酶上的局限。然而引入3.0埃双镍配位距离门禁后，能够清晰剔除5埃外围疏水假阳性，精准锁定高类药性非羟肟酸候选CHEMBL5593736，以及整菌MIC低至1.96微摩尔的CHEMBL4286094。",
            "subtitle": "研究进展③：9S33 对接实证 3.0 Å 金属配位门禁，精准筛选非羟肟酸高 QED 与整菌强活候选分子",
        },
        {
            "id": "07_baba_antiescape",
            "tag": "03 进展 · BabA 抗逃逸",
            "narration": "子赛道B在云端整合NCBI与UniProt共162株临床BabA序列，并升级ESM-2 650M大模型完成零样本突变约束计算。结果显示，人源中和抗体AbBA与Lewis b结合面重合度高达90%，其中G191与V243至T246在临床株中100%绝对保守，而紧邻的G242则是主等位频率仅42.3%的高变逃逸热点。基于多目标前沿排序，头号表位243至257精准避开G242、完整保留四个绝对保守残基，且通过人蛋白组7-mer零脱靶安全筛查。",
            "subtitle": "研究进展④：162 株临床 BabA 揭示 G242 逃逸热点与 V243-T246 绝对保守核心，ESM-2 650M 锁定头号抗逃逸表位",
        },
        {
            "id": "08_outlook",
            "tag": "04 总结与展望",
            "narration": "目前本项目已完成Stage1至Stage4.5全流程云端计算、4张发表级图表与综合报告输出，并在GitHub以MIT协议全面开源。下一阶段Stage5将进入单卡GPU深度验证，对优选非羟肟酸小分子开展百纳秒金属力场分子动力学模拟，并对BabA与UreB协同多表位进行复合物折叠与胃酸pH稳定性验证，加速向湿实验转化。感谢关注贝能达医养康研究院！",
            "subtitle": "总结与展望：Stage 1–4.5 全云端开源闭环已完成，Stage-5 将推进金属力场 MD 与胃酸 pH 稳定性验证",
        },
    ]

    total = len(slides_spec)
    out_dir.mkdir(parents=True, exist_ok=True)

    # --- Slide 1: Cover ---
    s = slides_spec[0]
    img, draw = new_canvas(1, total, s["tag"], s["subtitle"])
    draw.rounded_rectangle([120, 140, 560, 196], radius=10, fill=(24, 58, 78), outline=ACCENT, width=2)
    draw.text((148, 154), "贝能达医养康研究院 · AI4S 开源研究", font=font(24, bold=True), fill=ACCENT)
    draw_wrapped(draw, 120, 232, "幽门螺杆菌方向 4\n靶向 BabA 黏附素 / Urease 脲酶的\n小分子抑制剂与 AI 多表位疫苗设计", font(62, bold=True), TEXT, 1680, line_gap=18)
    y = 485
    draw.line([(120, y), (620, y)], fill=ACCENT, width=5)
    draw.text((120, y + 36), "研究背景  ·  研究目标  ·  Stage 1–4.5 云端研究进展", font=font(34, bold=True), fill=AMBER)

    # Three summary pills
    pills = [
        ("双靶点协同", "Urease 双镍脲酶 (9S33 1.95 Å)\nBabA 血型黏附素 (7ZQT / 4ZH7)"),
        ("全云端可复现", "GitHub Actions 自动化消融\nVina 对接 + ESM-2 650M"),
        ("开源共享 (MIT)", "github.com/natureLanguageQing/\nhpylori-baba-urease-ai4s"),
    ]
    for i, (pt, pd_txt) in enumerate(pills):
        px = 120 + i * 565
        draw.rounded_rectangle([px, 640, px + 530, 860], radius=16, fill=CARD, outline=CARD_BORDER, width=2)
        draw.text((px + 30, 668), pt, font=font(28, bold=True), fill=ACCENT)
        draw_wrapped(draw, px + 30, 725, pd_txt, font(23), MUTED, 470, line_gap=10)
    img.save(out_dir / f"{s['id']}.png")

    # --- Slide 2: Background ---
    s = slides_spec[1]
    img, draw = new_canvas(2, total, s["tag"], s["subtitle"])
    draw.text((64, 108), "研究背景：突破抗生素耐药，聚焦 Urease 与 BabA 双关键靶点", font=font(44, bold=True), fill=TEXT)
    cards = [
        (
            "临床痛点：耐药攀升与胃癌防控",
            CORAL,
            "• 幽门螺杆菌长期感染是消化性溃疡与胃癌的首要可控致病因素\n\n"
            "• 克拉霉素、左氧氟沙星等一线抗生素耐药率持续走高，根除失败率上升\n\n"
            "• 亟需不依赖广谱抗生素的精准小分子抑制剂与阻断型免疫干预方案",
        ),
        (
            "靶点 1：Urease 双镍脲酶（生存必需）",
            ACCENT,
            "• 水解尿素中和强胃酸，是细菌定植存活的绝对必需金属酶\n\n"
            "• 2026 年 9 月新发布 1.95 Å 高分辨共晶结构 9S33（配体 FIA + 2×Ni²⁺）\n\n"
            "• 痛点：传统羟肟酸类药性差、活性悬崖频发、通用对接力场难以刻画双镍配位",
        ),
        (
            "靶点 2：BabA 黏附素（STM 2026 突破）",
            AMBER,
            "• 识别胃黏膜 ABO/Lewis b 血型抗原，介导紧致黏附与 CagA 致癌蛋白递送\n\n"
            "• 2026-12 Science Translational Medicine 背靠背两篇研究证实：阻断抗体与稳定化 BabA 疫苗可逆转胃炎并完全预防实验性胃癌\n\n"
            "• 痛点：临床菌株表面多态性高，亟需抗免疫逃逸精准表位设计",
        ),
    ]
    for i, (ct, col, body) in enumerate(cards):
        cx = 64 + i * 604
        draw.rounded_rectangle([cx, 200, cx + 576, 910], radius=18, fill=CARD, outline=col, width=3)
        draw.rectangle([cx, 200, cx + 576, 214], fill=col)
        draw_wrapped(draw, cx + 28, 240, ct, font(28, bold=True), col, 520, line_gap=8)
        draw_wrapped(draw, cx + 28, 336, body, font(23), TEXT, 520, line_gap=14)
    img.save(out_dir / f"{s['id']}.png")

    # --- Slide 3: Objectives ---
    s = slides_spec[2]
    img, draw = new_canvas(3, total, s["tag"], s["subtitle"])
    draw.text((64, 108), "研究目标：双轨并行构建无湿实验 AI4S 计算验证闭环", font=font(44, bold=True), fill=TEXT)

    # Left Track A
    draw.rounded_rectangle([64, 200, 934, 800], radius=18, fill=CARD, outline=ACCENT, width=3)
    draw.text((96, 230), "子赛道 A · Urease 小分子抑制剂筛选", font=font(32, bold=True), fill=ACCENT)
    draw_wrapped(
        draw,
        96,
        296,
        "1. 物种特异高质量基准：仅合并 H. pylori 精确酶活记录，严格隔离刀豆跨物种污染，固定多随机种子 Bemis-Murcko 骨架划分\n\n"
        "2. 活性悬崖与可解释 SAR：引入 MoleculeACE 风格 RMSE_cliff 评估与 SHAP 归因，破解“高活性 vs 低 QED”权衡\n\n"
        "3. 3D 物理门禁与整菌转化：基于 9S33 双镍口袋验证金属配位约束，桥接 CHEMBL612600 整菌 MIC，锁定非羟肟酸优选苗头",
        font(24),
        TEXT,
        800,
        line_gap=14,
    )

    # Right Track B
    draw.rounded_rectangle([986, 200, 1856, 800], radius=18, fill=CARD, outline=AMBER, width=3)
    draw.text((1018, 230), "子赛道 B · BabA + UreB 抗逃逸表位设计", font=font(32, bold=True), fill=AMBER)
    draw_wrapped(
        draw,
        1018,
        296,
        "1. 功能阻断结构锚定：以人源中和抗体 7ZQT (AbBA) 与 Lewis b 糖复合物 4ZH7 空间交集定义“功能阻断热区”\n\n"
        "2. 双重抗逃逸约束：融合 162 株临床 BabA 序列多态性 + ESM-2 650M 零样本突变约束，避开高频逃逸位点\n\n"
        "3. 安全与协同组装：完成人蛋白组精确 7-mer 脱靶筛查与化学缺陷过滤，联用 IEDB 高证据 UreB 保守表位构建协同候选",
        font(24),
        TEXT,
        800,
        line_gap=14,
    )

    # Bottom banner
    draw.rounded_rectangle([64, 830, 1856, 932], radius=14, fill=(18, 45, 72), outline=CARD_BORDER, width=2)
    draw.text((100, 862), "工程目标：全部训练、对接、ESM-2 推理与 300-DPI 出图均通过 GitHub Actions 云端一键复现，MIT 协议开源", font=font(25, bold=True), fill=TEXT)
    img.save(out_dir / f"{s['id']}.png")

    # --- Slide 4: Data Audit ---
    s = slides_spec[3]
    img, draw = new_canvas(4, total, s["tag"], s["subtitle"])
    draw.text((64, 108), "研究进展①：三大公开数据库全量核实、去坑与结构固化", font=font(44, bold=True), fill=TEXT)
    kpis = [
        ("384 唯一分子", "ChEMBL 主靶点 CHEMBL3885651 (811 条)\n避免旧 ID CHEMBL5325 漏掉 94% 数据\n检出 76 悬崖分子 / 81 对活性悬崖", ACCENT),
        ("24 整菌重叠", "桥接 CHEMBL612600 整菌 MIC (3,856 条)\n严格隔离刀豆 CHEMBL4161 (仅 2 分子重叠)\n避免跨物种构效污染", ACCENT),
        ("9S33 1.95 Å", "2026-09 新发 Urease 共晶 (配体 FIA)\n自动还原 KCX219 + 双 Ni²⁺ (3.49 Å)\n构建 199 节点 / 2,784 边 3D 口袋图", AMBER),
        ("7ZQT 链纠错", "剔除结晶伴侣纳米抗体 NB19 (B/F 链)\n纯化人源中和抗体 AbBA (C/D/G/H 链)\n证实与 Lewis b 结合面 90% 重合 (9/10)", AMBER),
        ("1,552 实验记录", "合并 IEDB 种级 210 + 26695 + J99\n1,134 B-cell + 418 T-cell 实验记录\n清洗 253 阳性线性表位 (Urease 77)", CORAL),
        ("162 临床 BabA", "NCBI (3,204 可用) + UniProt 合并 211 唯一\n162 株成功比对至 4ZH7 框架\n打破 IEDB 中 BabA=0 的数据空白", CORAL),
    ]
    for idx, (big, desc, col) in enumerate(kpis):
        r, c = divmod(idx, 3)
        x = 64 + c * 604
        y = 205 + r * 365
        draw.rounded_rectangle([x, y, x + 576, y + 330], radius=16, fill=CARD, outline=col, width=2)
        draw.text((x + 28, y + 26), big, font=font(42, bold=True), fill=col)
        draw_wrapped(draw, x + 28, y + 105, desc, font(23), TEXT, 520, line_gap=12)
    img.save(out_dir / f"{s['id']}.png")

    # --- Slide 5: Fig 1 Urease Ablation ---
    s = slides_spec[4]
    img, draw = new_canvas(5, total, s["tag"], s["subtitle"])
    draw.text((64, 108), "研究进展②：Urease 6 模型 5-Seed 骨架消融与 SHAP 解释", font=font(42, bold=True), fill=TEXT)
    paste_figure_in_card(img, draw, ROOT / "figures" / "fig1_urease_ablation.png", (64, 185, 1856, 755))
    bullets = [
        ("Random 5-seed", "LightGBM 最优（RMSE 0.612, ROC-AUC 0.928）", ACCENT),
        ("Scaffold 5-seed", "RF 最优（RMSE 0.888, Spearman 0.542），纯 2D MPNN/MLP 过拟合", CORAL),
        ("SHAP 核心洞察", "QED 为头号负向因子（-0.154），量化传统羟肟酸类药性短板", AMBER),
    ]
    for i, (bt, bd, col) in enumerate(bullets):
        bx = 64 + i * 604
        draw.rounded_rectangle([bx, 780, bx + 576, 940], radius=14, fill=CARD, outline=col, width=2)
        draw.text((bx + 22, 798), bt, font=font(24, bold=True), fill=col)
        draw_wrapped(draw, bx + 22, 838, bd, font(21), TEXT, 532, line_gap=8)
    img.save(out_dir / f"{s['id']}.png")

    # --- Slide 6: Fig 2 Docking Gate ---
    s = slides_spec[5]
    img, draw = new_canvas(6, total, s["tag"], s["subtitle"])
    draw.text((64, 108), "研究进展③：9S33 双镍对接实证 3.0 Å 金属配位距离门禁", font=font(42, bold=True), fill=TEXT)
    paste_figure_in_card(img, draw, ROOT / "figures" / "fig2_urease_cliffs_vina_ni.png", (64, 185, 1856, 755))
    bullets6 = [
        ("通用力场瓶颈实证", "FIA 重对接 RMSD 4.32 Å，纯 Vina 排序 Spearman = -0.15", CORAL),
        ("3.0 Å 双镍门禁破局", "精准剔除 5.1–5.6 Å 疏水外围假阳性，保留催化核心配位分子", ACCENT),
        ("Top 优先苗头候选", "CHEMBL5593736 (非羟肟酸, pIC50 6.27, QED 0.72)\nCHEMBL4286094 (整菌 MIC 1.96 µM, Ni 2.66 Å)", AMBER),
    ]
    for i, (bt, bd, col) in enumerate(bullets6):
        bx = 64 + i * 604
        draw.rounded_rectangle([bx, 780, bx + 576, 940], radius=14, fill=CARD, outline=col, width=2)
        draw.text((bx + 22, 796), bt, font=font(23, bold=True), fill=col)
        draw_wrapped(draw, bx + 22, 834, bd, font(20), TEXT, 532, line_gap=7)
    img.save(out_dir / f"{s['id']}.png")

    # --- Slide 7: Fig 3 + Fig 4 BabA Anti-Escape ---
    s = slides_spec[6]
    img, draw = new_canvas(7, total, s["tag"], s["subtitle"])
    draw.text((64, 108), "研究进展④：162 株 BabA 逃逸图谱 + ESM-2 650M 抗逃逸前沿", font=font(42, bold=True), fill=TEXT)
    paste_figure_in_card(img, draw, ROOT / "figures" / "fig3_baba_clinical_escape_map.png", (64, 185, 950, 755))
    paste_figure_in_card(img, draw, ROOT / "figures" / "fig4_baba_pareto_antiescape.png", (970, 185, 1856, 755))
    bullets7 = [
        ("临床逃逸热点定位", "G191 与 V243-T246 100% 绝对保守；G242 主等位仅 42.3%（必须避开）", CORAL),
        ("#1 抗逃逸表位 (0.853)", "243–257 VSYTEITNKLEGVPD：精准避开 G242、ESM-2 +1.33、零缺陷、安全通过", ACCENT),
        ("#3 冠环 + UreB 协同", "184–198 TYTYTCSGDGNNNCS (ESM-2 +1.59) 联用 UreB 高证据表位 (零人蛋白脱靶)", AMBER),
    ]
    for i, (bt, bd, col) in enumerate(bullets7):
        bx = 64 + i * 604
        draw.rounded_rectangle([bx, 780, bx + 576, 940], radius=14, fill=CARD, outline=col, width=2)
        draw.text((bx + 22, 796), bt, font=font(23, bold=True), fill=col)
        draw_wrapped(draw, bx + 22, 834, bd, font(20), TEXT, 532, line_gap=7)
    img.save(out_dir / f"{s['id']}.png")

    # --- Slide 8: Summary & Stage-5 Outlook ---
    s = slides_spec[7]
    img, draw = new_canvas(8, total, s["tag"], s["subtitle"])
    draw.text((64, 108), "阶段总结与 Stage-5 下一步计划", font=font(44, bold=True), fill=TEXT)

    draw.rounded_rectangle([64, 200, 934, 790], radius=18, fill=CARD, outline=ACCENT, width=3)
    draw.text((96, 232), "已完成成果（Stage 1 – Stage 4.5）", font=font(32, bold=True), fill=ACCENT)
    draw_wrapped(
        draw,
        96,
        300,
        "✓ 三大公开库实时核实与全量清洗固化\n\n"
        "✓ Urease 384 分子 6 模型消融、SHAP 解释与 9S33 双镍对接门禁\n\n"
        "✓ BabA 162 临床株逃逸图谱、7ZQT 链纠错、ESM-2 650M 与人蛋白脱靶筛查\n\n"
        "✓ 4 张 300-DPI 发表级图表、全阶段报告与 MIT 开源仓库上线",
        font(24),
        TEXT,
        800,
        line_gap=14,
    )

    draw.rounded_rectangle([986, 200, 1856, 790], radius=18, fill=CARD, outline=AMBER, width=3)
    draw.text((1018, 232), "下一步 Stage-5（单卡 GPU / 湿实验交接）", font=font(32, bold=True), fill=AMBER)
    draw_wrapped(
        draw,
        1018,
        300,
        "→ 小分子赛道：对 CHEMBL5593736 / CHEMBL4286094 / CHEMBL5184815 执行 100 ns 显式水 MD（MCPB.py 双镍力场 + pH 7.4/3.0）与 MM-GBSA\n\n"
        "→ 疫苗/抗体赛道：对 BabA (243–257, 184–198) + UreB 协同构象执行 Chai-1/AF3 折叠、TLR4 对接与胃酸 pH 2/5/7 稳定性 MD\n\n"
        "→ 成果转化：推进湿实验酶活/黏附阻断验证与学术论文撰写",
        font(24),
        TEXT,
        800,
        line_gap=14,
    )

    draw.rounded_rectangle([64, 822, 1856, 936], radius=14, fill=(18, 45, 72), outline=ACCENT, width=2)
    draw.text((100, 845), "贝能达医养康研究院  ·  AI4S 药物发现与计算免疫学", font=font(28, bold=True), fill=ACCENT)
    draw.text((100, 888), "开源仓库：https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s  (MIT License)", font=font(22), fill=TEXT)
    img.save(out_dir / f"{s['id']}.png")

    return slides_spec


async def synthesize_voice(text: str, out_mp3: Path, voice: str = "zh-CN-YunxiNeural") -> None:
    try:
        import edge_tts  # type: ignore

        comm = edge_tts.Communicate(text, voice=voice, rate="+4%")
        await comm.save(str(out_mp3))
        if out_mp3.exists() and out_mp3.stat().st_size > 1000:
            return
    except Exception as exc:
        print(f"  [warn] edge-tts failed ({exc}), falling back to gTTS...")
    from gtts import gTTS  # type: ignore

    gTTS(text=text, lang="zh-CN").save(str(out_mp3))


def probe_duration(media_path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        text=True,
    ).strip()
    return float(out)


def main() -> None:
    video_dir = ROOT / "video"
    video_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = video_dir / "hpylori_direction4_intro.mp4"

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        print("[1/3] Rendering 8 Full-HD 1080p presentation slides...")
        slides = build_slides(work)

        print("[2/3] Synthesizing Chinese neural voiceover for each slide...")
        seg_paths: list[Path] = []
        meta_slides = []

        for s in slides:
            img_p = work / f"{s['id']}.png"
            mp3_p = work / f"{s['id']}.mp3"
            seg_p = work / f"{s['id']}.mp4"
            asyncio.run(synthesize_voice(s["narration"], mp3_p))
            dur = probe_duration(mp3_p)
            pad_dur = round(dur + 0.7, 2)
            print(f"  {s['id']}: audio={dur:.2f}s -> clip={pad_dur:.2f}s")

            # Build crisp 1080p 30fps segment with 0.35s fade-in/out & padded audio tail
            cmd = [
                "ffmpeg",
                "-y",
                "-loop",
                "1",
                "-i",
                str(img_p),
                "-i",
                str(mp3_p),
                "-filter_complex",
                f"[0:v]scale=1920:1080,fade=t=in:st=0:d=0.35,fade=t=out:st={pad_dur - 0.35:.2f}:d=0.35[v];"
                f"[1:a]apad=pad_dur=0.7,atrim=0:{pad_dur:.2f}[a]",
                "-map",
                "[v]",
                "-map",
                "[a]",
                "-t",
                f"{pad_dur:.2f}",
                "-r",
                "30",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-preset",
                "medium",
                "-crf",
                "20",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                "44100",
                str(seg_p),
            ]
            subprocess.run(cmd, check=True, capture_output=True)
            seg_paths.append(seg_p)
            meta_slides.append({"id": s["id"], "tag": s["tag"], "duration_s": pad_dur})

        print("[3/3] Concatenating segments into final Full-HD MP4...")
        concat_txt = work / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{p}'" for p in seg_paths) + "\n", encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(out_mp4)],
            check=True,
            capture_output=True,
        )

    total_dur = probe_duration(out_mp4)
    size_mb = round(out_mp4.stat().st_size / (1024 * 1024), 2)
    info = {
        "video_file": str(out_mp4.relative_to(ROOT)),
        "resolution": "1920x1080",
        "fps": 30,
        "duration_s": round(total_dur, 2),
        "size_mb": size_mb,
        "slides": meta_slides,
    }
    (video_dir / "video_manifest.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Video generated: {out_mp4} ({size_mb} MB, {total_dur:.1f}s)")


if __name__ == "__main__":
    main()
