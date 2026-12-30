#!/usr/bin/env python3
"""Render a 9-slide 1080p Full Research Journey Video (White + Academic Crimson Red theme) on GitHub Actions.

Narrative arc tailored for 贝能达医养康研究院:
  1. 我们是谁 × 研究什么课题
  2. 调研前沿期刊论文 × 复现基线方法
  3. 检索、清洗并重构课题数据集
  4. 训练记录（Urease 6模型×5种子消融与成药性解剖）
  5. 提出算法架构提升方向（物理双镍约束 + SE(3) NiAwareEGNN）
  6. 验证架构提升（全量71个Tier-1分子5-Fold CV与先导发现）
  7. 提出并验证疫苗抗逃逸架构（162株+ESM-2 650M+东亚HLA 96.3%）
  8. 湿实验转化蓝图（pET-28a(+)克隆 + 去尿苷mRNA DNA序列）
  9. 核心结论与MIT全流程开源

Also renders 16:9 (1920x1080) and 3:4 (1080x1440) custom covers in the same White + Crimson Red style.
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


def find_font(bold: bool = False) -> str:
    cands = (
        [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/System/Library/Fonts/STHeiti Light.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for p in cands:
        if Path(p).exists():
            return p
    return "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


F_BOLD = find_font(True)
F_REG = find_font(False)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(F_BOLD if bold else F_REG, size=size)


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
        draw.text((x1 + 40, (y1 + y2) // 2), f"Missing: {fig_path.name}", font=font(22), fill=MUTED)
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
    # Top progress bar
    draw.rectangle([0, 0, W, 7], fill=(245, 224, 228))
    draw.rectangle([0, 0, int(W * idx / total), 7], fill=ACCENT)

    if idx > 1:
        tw = int(draw.textlength(tag, font=font(22, True))) + 44
        draw.rounded_rectangle([64, 26, 64 + tw, 68], radius=8, fill=ACCENT)
        draw.text((86, 34), tag, font=font(22, True), fill=WHITE)
        org = "贝能达医养康研究院  ·  幽门螺杆菌 AI4S 完整科研闭环（Stage 1–7）"
        ow = draw.textlength(org, font=font(20, True))
        draw.text((W - 64 - ow, 35), org, font=font(20, True), fill=MUTED)

    # Bottom subtitle bar (Crimson Red)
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
    fv = font(38, True)
    vw = draw.textlength(value, font=fv)
    draw.text((x1 + (x2 - x1 - vw) / 2, y1 + 18), value, font=fv, fill=accent)
    fl = font(18, True)
    lw = draw.textlength(label, font=fl)
    draw.text((x1 + (x2 - x1 - lw) / 2, y1 + 74), label, font=fl, fill=CHARCOAL)


def render_covers(video_dir: Path) -> None:
    """Render both 16:9 (4:3-center-safe for Bilibili/YouTube) and 3:4 (Douyin/Kuaishou) custom White+Red covers."""
    # 16:9 Cover (1920x1080) with all text & content inside center 4:3 safe zone [x=265..1655] (width=1390 <= 1440)
    c16 = Image.new("RGB", (1920, 1080), BG)
    d = ImageDraw.Draw(c16)
    d.rectangle([0, 0, 1920, 22], fill=ACCENT)
    d.rectangle([0, 1058, 1920, 1080], fill=ACCENT)
    # Subtle side accent bars outside 4:3 zone so 16:9 looks balanced and 4:3 crop is 100% clean
    d.rectangle([0, 22, 18, 1058], fill=(245, 224, 228))
    d.rectangle([1902, 22, 1920, 1058], fill=(245, 224, 228))

    sx = 270
    d.rounded_rectangle([sx, 78, sx + 540, 140], radius=10, fill=ACCENT)
    d.text((sx + 28, 92), "贝能达医养康研究院 · AI4S 科研实录", font=font(27, True), fill=WHITE)

    d.text((sx, 178), "幽门螺杆菌双轨 AI 药物与疫苗设计", font=font(64, True), fill=CHARCOAL)
    d.text((sx, 266), "从期刊复现、数据集构建到算法架构突破与验证", font=font(40, True), fill=ACCENT)

    # 4 KPI cards inside [270..1650] (width 1380 -> 4 cards of 324 + 3 gaps of 28)
    kpis = [
        ("0.9565", "物理双镍重打分 AUC"),
        ("96.3%", "东亚 HLA 联合覆盖"),
        ("71 / 20", "清洁非羟肟酸先导"),
        ("Stage 1–7", "全流程 MIT 开源"),
    ]
    for i, (val, lbl) in enumerate(kpis):
        x1 = sx + i * 352
        draw_kpi_pill(d, (x1, 360, x1 + 324, 488), val, lbl)

    # Embed 2 thumbnail figures inside [270..1650]
    paste_figure(c16, d, ROOT / "figures" / "fig8_stage7a_tier1_egnn_screening.png", (sx, 535, sx + 676, 990))
    paste_figure(c16, d, ROOT / "figures" / "fig9_stage7b_cloning_mrna_profile.png", (sx + 704, 535, sx + 1380, 990))
    c16.save(video_dir / "full_journey_cover_16x9.png")

    # 3:4 Vertical Cover (1080x1440) for Douyin/Kuaishou
    c34 = Image.new("RGB", (1080, 1440), BG)
    d3 = ImageDraw.Draw(c34)
    d3.rectangle([0, 0, 1080, 24], fill=ACCENT)
    d3.rectangle([0, 1416, 1080, 1440], fill=ACCENT)
    d3.rounded_rectangle([72, 74, 650, 142], radius=10, fill=ACCENT)
    d3.text((100, 90), "贝能达医养康研究院 · AI4S", font=font(32, True), fill=WHITE)

    end_y = draw_wrapped(d3, 72, 178, "幽门螺杆菌\n双轨 AI 药物\n与疫苗设计", fnt=font(78, True), fill=CHARCOAL, max_w=940, line_gap=16)
    draw_wrapped(d3, 72, end_y + 22, "期刊复现 → 数据集构建 → 架构升级 → 闭环验证", fnt=font(36, True), fill=ACCENT, max_w=940, line_gap=10)

    draw_kpi_pill(d3, (72, 625, 520, 755), "0.9565", "物理双镍重打分 ROC-AUC")
    draw_kpi_pill(d3, (560, 625, 1008, 755), "96.3%", "东亚 HLA I+II 联合覆盖")
    draw_kpi_pill(d3, (72, 782, 520, 912), "71 清洁分子", "全量 9S33 对接 + 3D EGNN")
    draw_kpi_pill(d3, (560, 782, 1008, 912), "4 条 DNA", "pET-28a(+) & 去尿苷 mRNA")

    paste_figure(c34, d3, ROOT / "figures" / "fig8_stage7a_tier1_egnn_screening.png", (72, 955, 1008, 1345))
    c34.save(video_dir / "full_journey_cover_3x4.png")


def build_slides(work: Path) -> list[dict[str, str]]:
    slides = [
        {
            "id": "01_who_and_topic",
            "tag": "01 · 机构与课题",
            "subtitle": "贝能达医养康研究院 · 幽门螺杆菌方向 4：靶向 Urease 脲酶小分子抑制剂 + BabA 黏附素抗逃逸疫苗",
            "narration": (
                "大家好，我们是贝能达医养康研究院的AI4S药物发现与计算免疫团队。"
                "今天用一期完整的科研实录，向大家汇报我们最新推进的幽门螺杆菌方向四课题："
                "靶向脲酶Urease的小分子抑制剂筛选，与靶向BabA黏附素的抗逃逸多表位疫苗双轨设计。"
                "为什么同时做这两条线？因为幽门螺杆菌靠脲酶分解尿素中和胃酸，在强酸环境存活；"
                "又靠表面黏附素BabA紧紧结合胃上皮的Lewis b血型抗原实现长期定植。"
                "临床抗生素耐药率不断攀升，单靠杀菌又无法预防再次感染。"
                "因此我们希望用AI4S计算闭环，同时找到非羟肟酸的清洁脲酶抑制剂，和能诱导黏膜阻断抗体的抗逃逸疫苗。"
            ),
        },
        {
            "id": "02_literature_and_repro",
            "tag": "02 · 论文调研与基线复现",
            "subtitle": "调研 Science Transl. Med. (2026) 等前沿文献，完整复现 QSAR / Vina / ESM-2 / NetMHCpan 基线",
            "narration": (
                "做科研的第一步，是系统调研前沿期刊论文并亲手复现前人方法。"
                "在疫苗端，我们重点研读了2026年12月发表在Science Translational Medicine上的两篇姊妹论文，"
                "它们从湿实验层面证实：阻断BabA与Lewis b的结合，能直接驱动治疗性免疫清除；"
                "同时我们调取了4ZH7、7ZQT、8R4P等高分辨共晶结构，以及2026年最新解析的1.95埃双镍脲酶晶体9S33。"
                "接着我们把领域里最经典的基线全部复现了一遍：包括随机森林、LightGBM、2D图神经网络MPNN、AutoDock Vina分子对接、"
                "ESM-2蛋白语言模型和IEDB的HLA表位预测。"
                "结果刚一复现，就立刻暴露出四个痛点：随机划分虚高、Vina在双镍金属酶上失效、7ZQT伴侣纳米抗体误导结合位点，以及公共API频繁超时。"
            ),
        },
        {
            "id": "03_dataset_construction",
            "tag": "03 · 数据集构建与质控",
            "subtitle": "严苛数据清洗：384 个 H. pylori 脲酶抑制剂 + 162 株临床 BabA 菌株 + 1,552 条 IEDB 表位",
            "narration": (
                "发现基线问题后，我们立刻回到源头，自己构建干净、无泄漏的课题数据集。"
                "在小分子脲酶端，我们核查ChEMBL后发现：常见检索靶点CHEMBL5325只有48条记录，漏掉了94%的数据；"
                "真正完整的幽门螺杆菌脲酶复合物靶点是CHEMBL3885651，共811条活性记录。"
                "经过盐去除、标准单位换算与去重，我们构建出384个唯一分子的核心数据集，并精准标定出76个活性悬崖分子；"
                "同时严格隔离了植物刀豆脲酶CHEMBL4161，避免跨物种噪声污染，并关联出24个拥有全细胞抑菌MIC数据的重叠分子。"
                "在疫苗端，我们通过游标分页拉取了1552条经实验验证的IEDB表位，并从NCBI与UniProt整合比对出162株全球临床BabA菌株序列，"
                "配合人源蛋白组7-mer脱靶库，搭建起两套高可信度的基准数据集。"
            ),
        },
        {
            "id": "04_training_records_urease",
            "tag": "04 · 训练记录：小分子消融",
            "subtitle": "6 模型 × 5 种子骨架划分训练记录：RF 领先 2D MPNN，SHAP 揭露 116 个羟肟酸全军覆没",
            "narration": (
                "数据集建好后，我们在GitHub Actions云端完成了六种模型、五个随机种子的严格骨架划分训练记录。"
                "结果非常耐人寻味：在训练集与测试集最大相似度仅0.394的严苛骨架划分下，"
                "传统的随机森林结合ECFP4指纹与理化特征，取得了RMSE 0.888、Spearman 0.542和ROC-AUC 0.768的最佳成绩；"
                "而端到端2D图神经网络MPNN和ResMLP反而出现负R方。"
                "更有意思的是LightGBM的SHAP可解释性分析：类药性指标QED竟然是第一大负向驱动特征！"
                "顺着这个异常信号，我们对384个分子做了全量PAINS、Brenk与胃酸稳定性审计，结果令人震撼："
                "116个传统羟肟酸分子竟然零个通过Tier-1清洁标准，全部71个高质量清洁候选分子，都是非羟肟酸结构！"
            ),
        },
        {
            "id": "05_arch_upgrade_urease",
            "tag": "05 · 架构提升方向（小分子）",
            "subtitle": "从 Vina 失效到物理引导升级：双镍配位距离惩罚（λ=3.0）+ SE(3) 等变 NiAwareEGNN",
            "narration": (
                "为什么常规分子对接Vina在9S33双镍脲酶上也会彻底失效？"
                "我们在复现阶段测出，无约束Vina的Spearman相关性低至负0.152，ROC-AUC只有0.339。"
                "拆开对接构象后我们看清了真相：常规力场忽略了活性中心两个镍离子的配位键，把大量疏水大分子推到了距双镍5.1到5.6埃的外围假阳性口袋里。"
                "基于这一物理机制，我们提出了三层算法架构升级方向："
                "第一，修复受体预处理，保留氨甲酰化赖氨酸KCX219，并以二价金属替代参数锚定两个催化镍离子；"
                "第二，提出物理引导的双镍配位距离惩罚重打分公式，当配体距镍离子超过2.6埃时按权重lambda施加线性罚分；"
                "第三，基于纯PyTorch从零编写了SE(3)旋转平移等变图神经网络NiAwareEGNN，并将2D树模型与3D物理几何融合为混合集成架构。"
            ),
        },
        {
            "id": "06_validation_urease",
            "tag": "06 · 架构验证（小分子闭环）",
            "subtitle": "全量 71 个 Tier-1 清洁分子实测验证：物理双镍重打分 AUC 达 0.9565，锁定 20 个双镍先导",
            "narration": (
                "提出方向后，我们在第七阶段对全部71个Tier-1清洁非羟肟酸分子进行了全量9S33批对接，并做了严格的五折交叉验证。"
                "首先，NiAwareEGNN在真实对接复合物上的SE(3)三维旋转平移不变性误差低至1.49乘10的负8次方，数学性质完全达标。"
                "其次，五折交叉验证结果清晰验证了我们的架构假设："
                "加入双镍配位惩罚后，Vina的ROC-AUC从0.9275直接跃升至0.9565，Spearman从0.3144大幅提升到0.5167；"
                "2D与3D混合集成也将纯2D随机森林的AUC从0.9058提升到了0.9348；"
                "同时，我们在19个全细胞数据上验证了酶活到抑菌MIC的转化Spearman高达1.000。"
                "最终，我们从71个清洁分子中精准锁定了20个直接螯合双镍的非羟肟酸先导，头号候选CHEMBL5593736 pIC50达6.27，二号CHEMBL5591821类药性QED高达0.926。"
            ),
        },
        {
            "id": "07_arch_and_val_baba",
            "tag": "07 · 架构升级与验证（疫苗）",
            "subtitle": "BabA 162 株 + ESM-2 650M 抗逃逸 Pareto + 贪心集覆盖：东亚 HLA 联合覆盖率飙升至 96.3%",
            "narration": (
                "在第二条赛道——多表位疫苗设计上，我们同样走了提出架构、严格验证的闭环。"
                "先纠偏：剔除7ZQT中起结晶伴侣作用的纳米抗体链后，人源中和抗体AbBA与Lewis b结合位点的真实重叠率高达90%。"
                "接着我们把162株临床BabA保守度与ESM-2 650M蛋白语言模型进化约束做相关性检验，发现两者Spearman仅有0.244，证明它们高度正交、必须联合建模！"
                "由此我们在第242位甘氨酸发现了突变率高达42.3%的临床逃逸热点，并避开该热点锁定了100%保守的BabA 243到257和184到198核心表位。"
                "针对第五阶段暴露出的东亚HLA-II覆盖率偏低、仅46.3%的短板，我们设计了面向DRB1等位基因的贪心集覆盖算法，"
                "仅增补了一条人源安全UreB表位KRYLSKYTINPAIAHGIS，就将东亚HLA-II覆盖率从46.3%拉升至75.1%，8个主干DRB1等位基因全覆盖，"
                "I类加II类联合覆盖率高达96.3%，且全部拼接位点零人源脱靶风险。"
            ),
        },
        {
            "id": "08_wetlab_readiness",
            "tag": "08 · 湿实验转化与合成蓝图",
            "subtitle": "CTB_v2 / hBD3_v2 完成 pET-28a(+) 克隆设计与去尿苷 mRNA 优化，4 条 DNA 可直接合成",
            "narration": (
                "为了让计算成果真正走出屏幕、对接湿实验，我们在Stage-7B完成了最终v2版嵌合疫苗CTB_v2和hBD3_v2的表达与核酸工程化设计。"
                "对于大肠杆菌重组蛋白路线，我们完成了pET-28a(+) NdeI到XhoI的无缝克隆与密码子优化，CAI均在0.993以上，GC比例均衡，零禁用内切酶位点残留。"
                "更重要的是通过半胱氨酸二硫键审计，我们给出了精准的工艺分流建议："
                "CTB_v2含4个半胱氨酸、形成两对二硫键，重组分子量27.2千道尔顿，强烈推荐使用氧化型胞质菌株SHuffle T7 Express低温诱导表达；"
                "而hBD3_v2含8个半胱氨酸、四对二硫键，更适合优先走人源mRNA-LNP递送路线，我们已将其编码区尿苷比例压低至10.4%，显著降低先天免疫副反应。"
                "四条可直接下单基因合成的完整DNA序列，已全部导出并开源在仓库中。"
            ),
        },
        {
            "id": "09_conclusions_and_opensource",
            "tag": "09 · 核心结论与开源复现",
            "subtitle": "贝能达医养康研究院 · MIT 全流程开源，欢迎同行复现、交流与湿实验合作",
            "narration": (
                "总结一下我们这一轮完整科研闭环得到的四条核心结论："
                "第一，小分子药物端，非羟肟酸羧酸类双镍螯合骨架彻底绕开了传统羟肟酸的成药性与毒性陷阱，CHEMBL5593736与5591821是最具价值的清洁先导；"
                "第二，算法架构端，在小样本金属酶体系里，2D树模型结合显式物理配位约束与3D集成，比纯黑盒端到端深度学习更稳健、可解释性更强；"
                "第三，疫苗设计端，临床进化保守度、ESM-2 650M结构约束与HLA贪心集覆盖联用，成功避开G242逃逸热点并实现96.3%的东亚人群覆盖；"
                "第四，工程落地端，所有七个阶段的代码、数据、九张学术图表和可直接合成的DNA序列已按MIT协议全部开源在GitHub。"
                "这里是贝能达医养康研究院，欢迎各位同行Star、复现，也欢迎湿实验团队与我们开展联合验证，下期见！"
            ),
        },
    ]

    total = len(slides)

    # --- Slide 01: Cover / Who & Topic ---
    s = slides[0]
    img, draw = new_slide(1, total, s["tag"], s["subtitle"])
    draw.rounded_rectangle([84, 70, 560, 128], radius=10, fill=ACCENT)
    draw.text((112, 83), "贝能达医养康研究院 · AI4S 科研全流程实录", font=font(24, True), fill=WHITE)
    draw.text((84, 162), "幽门螺杆菌方向 4：双轨 AI 药物与疫苗设计", font=font(60, True), fill=CHARCOAL)
    draw.text((84, 244), "从前沿期刊调研、数据集重构、训练记录到算法架构突破与验证", font=font(32, True), fill=ACCENT)

    draw_card(
        draw,
        (84, 325, 930, 665),
        "子赛道 A · 靶向 Urease（脲酶）小分子抑制剂",
        "• 生物学作用：中和胃酸，保障 H. pylori 在强酸胃内定植\n"
        "• 临床痛点：传统羟肟酸类抑制剂存在致突变与胃酸不稳定隐患\n"
        "• 本课题目标：构建严苛骨架划分 QSAR + 9S33 双镍活性中心\n"
        "  3D 物理约束筛选，发现高 QED、非羟肟酸清洁双镍先导分子",
        accent=ACCENT,
        tinted=True,
        title_size=26,
        body_size=22,
    )
    draw_card(
        draw,
        (990, 325, 1836, 665),
        "子赛道 B · 靶向 BabA 黏附素抗逃逸多表位疫苗",
        "• 生物学作用：结合胃上皮 Lewis b 血型抗原，介导长期黏附\n"
        "• 临床痛点：BabA 临床株高变易逃逸，单一表位人群覆盖率低\n"
        "• 本课题目标：融合 162 株临床保守度 × ESM-2 650M × 东亚\n"
        "  HLA-I/II 优化，输出可直接合成的 pET-28a(+) / mRNA 蓝图",
        accent=DARK_RED,
        tinted=False,
        title_size=26,
        body_size=22,
    )

    # 6-step roadmap ribbon
    steps = ["1. 期刊调研复现", "2. 数据集构建", "3. 训练记录解剖", "4. 算法架构升级", "5. 闭环实验验证", "6. 湿实验蓝图"]
    for i, st in enumerate(steps):
        x1 = 84 + i * 294
        fill = ACCENT if i in (0, 3, 4) else CARD
        tc = WHITE if i in (0, 3, 4) else CHARCOAL
        draw.rounded_rectangle([x1, 725, x1 + 272, 815], radius=12, fill=fill, outline=ACCENT, width=2)
        tw = draw.textlength(st, font=font(24, True))
        draw.text((x1 + (272 - tw) / 2, 755), st, font=font(24, True), fill=tc)
    draw.text((84, 860), "全流程计算均在 GitHub Actions 云端可复现执行（Stage 1–7） · MIT License 全面开源", font=font(24, True), fill=MUTED)
    img.save(work / f"{s['id']}.png")

    # --- Slide 02: Literature & Baseline Reproduction ---
    s = slides[1]
    img, draw = new_slide(2, total, s["tag"], s["subtitle"])
    draw.text((64, 90), "调研前沿期刊论文，并完整复现领域主流基线方法", font=font(42, True), fill=CHARCOAL)

    draw_card(
        draw,
        (64, 165, 935, 535),
        "核心期刊与晶体结构调研（2025–2026）",
        "1. Science Translational Medicine (2026-12)\n"
        "   • adx0302 & adx1148：湿实验证实 BabA 阻断抗体与治疗性疫苗\n"
        "     可直接瓦解 H. pylori 黏附并驱动黏膜清除\n"
        "2. 高分辨结构基石（RCSB PDB）\n"
        "   • 9S33 (1.95 Å)：H. pylori Urease 双镍 + KCX219 + 共晶配体 FIA\n"
        "   • 4ZH7 / 8R4P (J99 & 17875 BabA-Le^b) + 7ZQT (人源中和抗体 AbBA)",
        accent=ACCENT,
        tinted=True,
    )
    draw_card(
        draw,
        (985, 165, 1856, 535),
        "已复现的 4 类领域标准基线（Baseline）",
        "• 2D 活性预测：RF / LightGBM / Ridge / SVR / ResMLP / PyTorch 2D MPNN\n"
        "• 3D 分子对接：AutoDock Vina 1.2 标准对接（FIA 重对接 + 批对接）\n"
        "• 蛋白语言模型：Meta ESM-2（35M → 650M）零样本进化约束打分\n"
        "• 计算免疫预测：IEDB NetMHCpan 4.1 (HLA-I) & NetMHCIIpan 4.1 (HLA-II)",
        accent=CHARCOAL,
    )
    draw_card(
        draw,
        (64, 575, 1856, 945),
        "复现阶段立刻暴露的 4 个真实痛点（直接驱动后续重构与创新）",
        "① 数据泄漏与跨物种混杂：随机划分虚高指标；常规 ChEMBL 检索遗漏 94% 样本，或混入植物刀豆脲酶造成严重偏差。\n"
        "② 金属酶分子对接失效：无约束 Vina 丢失 KCX219 与双 Ni²⁺ 配位作用，9S33 批对接 Spearman = -0.152、AUC = 0.339。\n"
        "③ 晶体伴侣链误导位点：7ZQT 包含结晶伴侣纳米抗体 NB19（B/F 链），若不过滤会误把远端茎部 441–455 当成阻断表位。\n"
        "④ 公共免疫接口与人群盲区：IEDB 接口易超时，且初始表位组合对东亚高频 HLA-DRB1 覆盖率仅 46.3%（仅覆盖 4/8 等位基因）。",
        accent=DARK_RED,
        tinted=True,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 03: Dataset Construction ---
    s = slides[2]
    img, draw = new_slide(3, total, s["tag"], s["subtitle"])
    draw.text((64, 90), "回到源头：严苛清洗、隔离噪声，构建双轨高可信基准数据集", font=font(42, True), fill=CHARCOAL)

    draw_kpi_pill(draw, (64, 165, 480, 295), "384 分子", "H. pylori Urease 唯一集合")
    draw_kpi_pill(draw, (516, 165, 932, 295), "76 悬崖", "81 对活性悬崖（Δ≥1.0）")
    draw_kpi_pill(draw, (968, 165, 1384, 295), "162 菌株", "全球临床 BabA 对齐库")
    draw_kpi_pill(draw, (1420, 165, 1856, 295), "1,552 条", "IEDB 经验证免疫表位")

    draw_card(
        draw,
        (64, 335, 935, 940),
        "数据集 A · Urease 小分子库构建与防泄漏质控",
        "• 精准靶点锚定：锁定 CHEMBL3885651（H. pylori 26695 α/β 复合物，\n"
        "  811 条记录），纠正 CHEMBL5325 仅 48 条（遗漏 94%）的常见错误。\n"
        "• 严格跨物种隔离：核查植物刀豆脲酶 CHEMBL4161，发现与 H. pylori\n"
        "  仅共享 2 个分子，严禁混训以免引入跨物种活性偏差。\n"
        "• 标准化与去重：RDKit 盐去除 + pIC50/pKi 统一换算 + 中位数聚合\n"
        "  → 384 个唯一分子（覆盖 116 个羟肟酸 + 268 个非羟肟酸）。\n"
        "• 全细胞表型关联：打通 CHEMBL612600 幽门螺杆菌全细胞抑菌库，\n"
        "  匹配出 24 个同时具备酶活 IC50 与全细胞 MIC 的转化验证分子。\n"
        "• 严苛划分协议：Bemis-Murcko 5 种子骨架划分（最大 Tanimoto=0.394）。",
        accent=ACCENT,
        tinted=True,
        body_size=20,
    )
    draw_card(
        draw,
        (985, 335, 1856, 940),
        "数据集 B · BabA + UreB 抗逃逸免疫库构建",
        "• 5 套高分辨晶体结构：4ZH7 (J99)、8R4P (17875)、7ZQT (AbBA)、\n"
        "  5F7K (Nb-ER19)、9S33 (Urease)，全部自动解析并结构质控。\n"
        "• 7ZQT 精确过滤：仅保留人源中和 IgG 链 C/D/G/H，剔除伴侣纳米抗体\n"
        "  NB19，证实 AbBA 与 Lewis b 结合界面真实重叠率高达 90% (9/10)。\n"
        "• 临床多菌株逃逸库：联合 NCBI Entrez (250) + UniProt (16) → 211 条\n"
        "  非冗余序列 → 精准比对筛选出 162 株完整临床 BabA 菌株。\n"
        "• IEDB 全量表位拉取：改用索引化 NCBITaxon:{210,85962,85963} + 游标\n"
        "  分页，零超时稳定拉取 1,552 条经实验验证的 B/T 细胞表位。\n"
        "• 人源安全底库：对接 UniProt Reviewed 人源蛋白组做 7-mer 脱靶筛查。",
        accent=CHARCOAL,
        tinted=False,
        body_size=20,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 04: Training Records (Urease) ---
    s = slides[3]
    img, draw = new_slide(4, total, s["tag"], s["subtitle"])
    draw.text((64, 90), "训练记录（一）：6 模型 × 5 种子消融与 SHAP 成药性解剖", font=font(40, True), fill=CHARCOAL)
    paste_figure(img, draw, ROOT / "figures" / "fig1_urease_ablation.png", (64, 155, 1135, 945))
    draw_card(
        draw,
        (1170, 155, 1856, 430),
        "核心训练记录（5-Seed Scaffold Split）",
        "• RF_ECFP4_Phys 夺冠：\n"
        "  RMSE = 0.888 | Spearman = 0.542 | AUC = 0.768\n"
        "• 深度图模型过拟合（n=384 小样本）：\n"
        "  PyTorch_MPNN_2D R² = -0.186\n"
        "  PyTorch_ResMLP  R² = -0.172\n"
        "• 结论：小样本活性悬崖下，领域指纹+树模型显著稳健。",
        accent=ACCENT,
        tinted=True,
        body_size=19,
    )
    draw_card(
        draw,
        (1170, 460, 1856, 945),
        "SHAP 异常发现 → 颠覆性成药性结论",
        "• LightGBM SHAP 归因：QED（类药性）竟是排名第一\n"
        "  的负向特征（均值 -0.154）！\n"
        "• 顺藤摸瓜审计 384 个分子的 PAINS / Brenk / Lipinski\n"
        "  及胃酸腙键稳定性：\n"
        "  → 116 个传统羟肟酸：0 / 116 通过 Tier-1 (Clean)！\n"
        "  → 全部 71 个 Tier-1 清洁分子均为【非羟肟酸】！\n"
        "• 甚至高活性的全细胞苗头 CHEMBL4286094 (MIC\n"
        "  1.96 µM) 也因 PAINS+酸不稳定腙键落入 Tier-3。\n"
        "• 战略转向：果断放弃羟肟酸，全面聚焦 71 个清洁空间。",
        accent=DARK_RED,
        tinted=False,
        body_size=19,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 05: Architecture Upgrade (Urease) ---
    s = slides[4]
    img, draw = new_slide(5, total, s["tag"], s["subtitle"])
    draw.text((64, 90), "提出算法架构提升方向：从 Vina 失效到物理先验 + SE(3) EGNN", font=font(40, True), fill=CHARCOAL)
    paste_figure(img, draw, ROOT / "figures" / "fig2_urease_cliffs_vina_ni.png", (64, 155, 1135, 945))
    draw_card(
        draw,
        (1170, 155, 1856, 375),
        "诊断 Vina 失效根因（Spearman = -0.152）",
        "• 原生 Vina 忽略双 Ni²⁺ 配位键，FIA 重对接 RMSD\n"
        "  达 4.322 Å，把非螯合疏水分子塞进 5.1–5.6 Å 外围\n"
        "  口袋并打出虚假高分（ROC-AUC 仅 0.339）。",
        accent=DARK_RED,
        tinted=True,
        body_size=19,
    )
    draw_card(
        draw,
        (1170, 400, 1856, 945),
        "提出 3 层算法架构升级方案",
        "1. 金属活性中心受体修复\n"
        "   将 HETATM KCX219 转为 ATOM 保留，2×Ni²⁺ 锚定\n"
        "   为二价金属代理（+2.0 电荷），恢复催化中心几何。\n\n"
        "2. 物理引导双镍配位距离惩罚（Hybrid Rescoring）\n"
        "   Score = -Vina - λ · max(0, d_Ni - 2.6 Å)\n"
        "   强迫打分函数惩罚无法进入 2.6 Å 第一配位层的假阳性。\n\n"
        "3. 纯 PyTorch SE(3) 等变 3D NiAwareEGNN + 混合集成\n"
        "   在 9S33 199 节点/2,784 边口袋图上显式编码金属边，\n"
        "   构建「2D RF + 3D EGNN + 物理双镍惩罚」三路集成。",
        accent=ACCENT,
        tinted=False,
        body_size=19,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 06: Validation (Urease Stage-7A) ---
    s = slides[5]
    img, draw = new_slide(6, total, s["tag"], s["subtitle"])
    draw.text((64, 90), "验证架构提升（一）：全量 71 个 Tier-1 清洁分子 5-Fold CV 实测", font=font(40, True), fill=CHARCOAL)
    paste_figure(img, draw, ROOT / "figures" / "fig8_stage7a_tier1_egnn_screening.png", (64, 155, 1856, 610))

    draw_card(
        draw,
        (64, 635, 635, 945),
        "5-Fold CV 实测对比（n = 71）",
        "• Raw Vina：ρ = 0.314 | AUC = 0.9275\n"
        "• Physics Ni²⁺ (λ=3.0)：ρ = 0.517 | AUC = 0.9565★\n"
        "• 3D NiAwareEGNN：SE(3) |Δ|=1.49e-8 | AUC = 0.8406\n"
        "• 2D RF_ECFP4_Phys：ρ = 0.763 | AUC = 0.9058\n"
        "• 2D+3D Hybrid Ensemble：AUC = 0.9348（超越纯2D）",
        accent=ACCENT,
        tinted=True,
        body_size=18,
    )
    draw_card(
        draw,
        (670, 635, 1245, 945),
        "架构洞察与表型转化验证",
        "• 小样本 3D 深度学习在连续回归上易均值坍缩，\n"
        "  但「显式双镍物理惩罚 + 2D 树模型」展现出最\n"
        "  强泛化与最高富集能力（AUC 0.9565）。\n"
        "• 酶活 pIC50 → 全细胞 pMIC（n=19）实测\n"
        "  Spearman = 1.000（中位落差仅 0.213 log）。",
        accent=CHARCOAL,
        tinted=False,
        body_size=18,
    )
    draw_card(
        draw,
        (1280, 635, 1856, 945),
        "锁定 20 个清洁双镍先导（7 种骨架）",
        "• #1 CHEMBL5593736（羧酸双镍螯合）：\n"
        "  pIC50 = 6.27 | QED = 0.719 | d_Ni = 2.42 Å\n"
        "• #2 CHEMBL5591821（高类药性）：\n"
        "  pIC50 = 5.08 | QED = 0.926 | d_Ni = 2.43 Å\n"
        "• 非羧酸新骨架：CHEMBL2377270 (d_Ni=2.54 Å)",
        accent=DARK_RED,
        tinted=True,
        body_size=18,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 07: Vaccine Architecture & Validation ---
    s = slides[6]
    img, draw = new_slide(7, total, s["tag"], s["subtitle"])
    draw.text((64, 90), "架构升级与验证（二）：BabA 五维抗逃逸 Pareto + 东亚 HLA 96.3%", font=font(40, True), fill=CHARCOAL)
    paste_figure(img, draw, ROOT / "figures" / "fig3_baba_clinical_escape_map.png", (64, 155, 935, 600))
    paste_figure(img, draw, ROOT / "figures" / "fig7_stage6_htl_opt_esmfold.png", (975, 155, 1856, 600))

    draw_card(
        draw,
        (64, 625, 935, 945),
        "关键发现：正交双信号锁定 G242 逃逸热点",
        "• 162 株临床保守度与 ESM-2 650M 约束 Spearman 仅 0.244（高度正交）。\n"
        "• 精准揪出 Le^b 结合关键位点 G242 为 42.3% 逃逸热点（G:55, H:45, R:19）。\n"
        "• 优选绕开热点的 100% 保守核心表位：BabA 243–257 (VSYTEITNKLEGVPD)\n"
        "  与最高 ESM-2 约束表位 184–198 (TYTYTCSGDGNNNCS)，配合双菌株 RSA\n"
        "  审计证实 243–257 天然凹陷（RSA 0.155），需通过嵌合支架外露呈递。",
        accent=ACCENT,
        tinted=True,
        body_size=19,
    )
    draw_card(
        draw,
        (975, 625, 1856, 945),
        "架构验证：贪心集覆盖将东亚 HLA 覆盖推至 96.3%",
        "• 针对 Stage-5 东亚 HLA-II 仅 46.3% (4/8 DRB1) 的瓶颈，对 36 条候选\n"
        "  UreB 表位运行实时 IEDB NetMHCIIpan 4.1 + 贪心集覆盖优化。\n"
        "• 仅增补 1 条人源安全表位 KRYLSKYTINPAIAHGIS（覆盖 7/8 DRB1），即实现：\n"
        "  → HLA-II：46.3% → 75.1%（8/8 主干 DRB1 全覆盖，+28.8%）\n"
        "  → HLA-I (85.1%) + HLA-II (75.1%) 联合覆盖 96.3% | 6 处接头零人源脱靶！",
        accent=DARK_RED,
        tinted=False,
        body_size=19,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 08: Wet-Lab Cloning & mRNA Blueprint ---
    s = slides[7]
    img, draw = new_slide(8, total, s["tag"], s["subtitle"])
    draw.text((64, 90), "湿实验转化落地：pET-28a(+) 克隆设计与去尿苷 mRNA 蓝图", font=font(40, True), fill=CHARCOAL)
    paste_figure(img, draw, ROOT / "figures" / "fig9_stage7b_cloning_mrna_profile.png", (64, 155, 1856, 615))

    draw_card(
        draw,
        (64, 640, 935, 945),
        "重组蛋白表达路线 · CTB_v2（首选 pET-28a(+)）",
        "• NdeI / XhoI 无缝插入 741 bp，C 端带 LEHHHHHH* 纯化标签。\n"
        "• E. coli CAI = 0.9928 | GC = 54.0% | 0 禁用内切酶残留。\n"
        "• 重组 MW = 27.2 kDa (pI = 6.37)，含 4 个 Cys（CTB C9–C86 +\n"
        "  BabA 环 C189–C197 两对二硫键）→ 推荐 SHuffle T7 Express 16°C 诱导。",
        accent=ACCENT,
        tinted=True,
        body_size=19,
    )
    draw_card(
        draw,
        (985, 640, 1856, 945),
        "人源 mRNA-LNP 路线 · hBD3_v2 & CTB_v2（去尿苷优化）",
        "• 架构：5'-Cap1 + HBA1 5'-UTR + Kozak + 去尿苷 CDS + AES-mtRNR1 3'-UTR。\n"
        "• Human CAI = 0.9988–1.0000 | CDS U 含量压低至 10.4%–10.5%！\n"
        "• 二硫键审计：hBD3_v2 含 8 Cys（4 对二硫键），优先走 mRNA-LNP 路线\n"
        "  借助哺乳动物内质网 PDI 天然折叠；4 条可合成 DNA FASTA 已开源。",
        accent=CHARCOAL,
        tinted=False,
        body_size=19,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 09: Conclusions & Open Source ---
    s = slides[8]
    img, draw = new_slide(9, total, s["tag"], s["subtitle"])
    draw.text((64, 90), "核心科研结论与全流程 MIT 开源复现", font=font(44, True), fill=CHARCOAL)

    conclusions = [
        (
            "结论 1 · 小分子先导突破",
            "116 个羟肟酸 0 通过清洁 ADMET；全量 71 个非羟肟酸清洁空间筛出 20 个双镍螯合先导，首选 CHEMBL5593736 (pIC50=6.27) 与 CHEMBL5591821 (QED=0.926)。",
            ACCENT,
        ),
        (
            "结论 2 · 算法架构范式验证",
            "小样本金属酶中，物理双镍距离惩罚（λ=3.0）将 Vina ROC-AUC 推升至 0.9565；2D RF + 3D EGNN + 物理先验的混合集成（AUC 0.9348）显著优于纯黑盒深度模型。",
            DARK_RED,
        ),
        (
            "结论 3 · 抗逃逸疫苗与人群覆盖",
            "162 株临床保守度与 ESM-2 650M 正交融合，绕开 G242 (42.3%) 逃逸热点；贪心集覆盖仅增补 1 条 UreB 表位即实现 96.3% 东亚 HLA I+II 联合覆盖（8/8 DRB1）。",
            ACCENT,
        ),
        (
            "结论 4 · 湿实验工程就绪",
            "CTB_v2 (SHuffle T7 重组表达) 与 hBD3_v2 (去尿苷 10.4% mRNA-LNP) 已输出可直接下单基因合成的 4 条完整 DNA 序列与 GPU OpenMM/Chai-1 Colab 验证本。",
            CHARCOAL,
        ),
    ]
    for i, (ct, cb, col) in enumerate(conclusions):
        col_idx = i % 2
        row_idx = i // 2
        x1 = 64 + col_idx * 916
        y1 = 170 + row_idx * 240
        draw_card(draw, (x1, y1, x1 + 876, y1 + 215), ct, cb, accent=col, tinted=(i in (0, 2)), title_size=24, body_size=20)

    draw.rounded_rectangle([64, 675, 1856, 925], radius=18, fill=ACCENT)
    draw.text((112, 712), "贝能达医养康研究院  ·  AI4S 药物发现与计算免疫学", font=font(36, True), fill=WHITE)
    draw.text((112, 778), "开源仓库（MIT License）：https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s", font=font(27, True), fill=WHITE)
    draw.text(
        (112, 838),
        "含 Stage 1–7 全部源码 · 7 份云端实验报告 · 9 张 300-DPI 学术图表 · 4 条可合成 DNA FASTA · 欢迎 Star / 复现 / 湿实验合作",
        font=font(22),
        fill=(255, 228, 232),
    )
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
    out_mp4 = video_dir / "hpylori_direction4_full_journey_v070.mp4"

    print("[1/4] Rendering 16:9 and 3:4 White+Red custom covers...")
    render_covers(video_dir)

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        print("[2/4] Rendering 9 Full-HD 1080p Full Research Journey slides...")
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

        print("[4/4] Concatenating 9 segments into final Full-HD MP4...")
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
        "cover_16x9": "video/full_journey_cover_16x9.png",
        "cover_3x4": "video/full_journey_cover_3x4.png",
        "resolution": "1920x1080",
        "fps": 30,
        "duration_s": round(total_dur, 2),
        "size_mb": size_mb,
        "slides": manifest_slides,
    }
    (video_dir / "full_journey_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Full journey video generated: {out_mp4} ({size_mb} MB, {total_dur:.1f}s)")


if __name__ == "__main__":
    main()
