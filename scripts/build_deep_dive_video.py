#!/usr/bin/env python3
"""Render a 10-slide 1080p AI4S Research Methodology Deep-Dive Video on GitHub Actions.

Structured strictly around the 5-part scientific inquiry arc requested by the user:
  用了什么方法 -> 遇到了什么问题 -> 发现了什么现象 -> 推导出了什么 -> 优化了什么算法架构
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

BG = (252, 252, 253)          # Crisp warm white #FCFCFD
CARD = (255, 255, 255)        # Pure white card
CARD_DARK = (255, 244, 245)   # Soft rose-tinted highlight card #FFF4F5
BORDER = (235, 196, 202)      # Subtle rose-gray border
ACCENT = (200, 16, 46)        # Primary Crimson Red #C8102E
CORAL = (185, 28, 28)         # Problem: Deep Crimson #B91C1C
AMBER = (153, 27, 27)         # Phenomenon: Burgundy Red #991B1B
BLUE = (127, 29, 29)          # Deduction: Wine Red #7F1D1D
GREEN = (200, 16, 46)         # Optimization: Primary Crimson Red #C8102E
TEXT = (24, 24, 27)           # High-contrast dark charcoal #18181B
MUTED = (82, 82, 91)          # Neutral slate #52525B
WHITE = (255, 255, 255)


def find_font(bold: bool = False) -> str:
    cands = (
        [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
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
    draw.rectangle([0, 0, W, 6], fill=(245, 224, 228))
    draw.rectangle([0, 0, int(W * idx / total), 6], fill=ACCENT)

    if idx > 1:
        tw = int(draw.textlength(tag, font=font(22, True))) + 40
        draw.rounded_rectangle([64, 26, 64 + tw, 68], radius=8, fill=ACCENT)
        draw.text((84, 34), tag, font=font(22, True), fill=WHITE)
        org = "贝能达医养康研究院 · AI4S 科研方法论与架构演进复盘"
        ow = draw.textlength(org, font=font(20))
        draw.text((W - 64 - ow, 36), org, font=font(20), fill=MUTED)

    draw.rectangle([0, H - 96, W, H], fill=ACCENT)
    draw.line([(0, H - 96), (W, H - 96)], fill=(153, 27, 27), width=2)
    sf = font(23, True)
    slines = wrap_text(draw, subtitle, sf, W - 220)[:2]
    sy = H - 82 if len(slines) == 2 else H - 64
    for ln in slines:
        lw = draw.textlength(ln, font=sf)
        draw.text(((W - lw) / 2, sy), ln, font=sf, fill=WHITE)
        sy += 34
    draw.text((W - 115, H - 60), f"{idx:02d} / {total:02d}", font=font(20, True), fill=(255, 228, 232))
    return img, draw


def draw_5stage_stack(
    draw: ImageDraw.ImageDraw,
    x1: int,
    x2: int,
    y_start: int,
    y_end: int,
    items: list[tuple[str, tuple[int, int, int], str]],
) -> None:
    """Draw the 5-stage vertical logic stack: 方法 -> 问题 -> 现象 -> 推导 -> 架构优化."""
    n = len(items)
    gap = 12
    card_h = (y_end - y_start - gap * (n - 1)) // n
    label_w = 158
    for i, (lbl, col, body) in enumerate(items):
        y1 = y_start + i * (card_h + gap)
        y2 = y1 + card_h
        draw.rounded_rectangle([x1, y1, x2, y2], radius=12, fill=CARD, outline=col, width=2)
        draw.rounded_rectangle([x1, y1, x1 + label_w, y2], radius=12, fill=CARD_DARK)
        draw.rectangle([x1 + label_w - 12, y1, x1 + label_w, y2], fill=CARD_DARK)
        draw.rectangle([x1, y1, x1 + 8, y2], fill=col)
        fl = font(22, True)
        lw = draw.textlength(lbl, font=fl)
        draw.text((x1 + 8 + (label_w - 8 - lw) / 2, y1 + (card_h - 28) / 2), lbl, font=fl, fill=col)
        draw_wrapped(draw, x1 + label_w + 18, y1 + 14, body, font(20), TEXT, (x2 - x1) - label_w - 34, line_gap=7)


def build_slides(work: Path) -> list[dict[str, str]]:
    slides = [
        {
            "id": "01_cover",
            "tag": "科研方法论复盘",
            "subtitle": "贝能达医养康研究院 · AI4S 深度复盘：用了什么方法、遇到什么问题、发现什么现象、推导出什么、优化了什么架构",
            "narration": (
                "大家好，欢迎来到贝能达医养康研究院的AI4S科研深度复盘。"
                "很多AI制药与计算免疫项目，往往只展示最终漂亮的指标，却很少讲清楚背后的科研逻辑。"
                "今天这期视频，我们不念流水账，而是把幽门螺杆菌双靶点项目从Stage1到Stage4.5的五次关键科研转折完整摊开："
                "每一步我们用了什么方法、遇到了什么棘手问题、观测到了什么反直觉现象、由此推导出了什么科学机理，以及最终如何倒逼我们优化算法与系统架构。"
            ),
        },
        {
            "id": "02_arc",
            "tag": "全局主线 · 问题驱动演进",
            "subtitle": "核心范式：不盲目堆砌大模型，而是用“方法 → 问题 → 现象 → 推导 → 架构优化”五步闭环驱动五次架构升级",
            "narration": (
                "先看全局主线。面对幽门螺杆菌脲酶小分子和BabA黏附素疫苗这两个方向，我们没有上来就盲目堆砌最重的深度学习模型，"
                "而是坚持以证伪和问题驱动架构演进。整个项目经历了五次清晰的科研转折："
                "第一轮在数据与结构底座层，揪出了跨物种污染、菌株分散和结晶伴侣抗体混入三大隐蔽陷阱；"
                "第二轮在二维构效模型层，用严格骨架划分证伪了小样本二维图网络的过拟合；"
                "第三轮在三维双镍对接层，发现通用力场失效的物理根源并发明了3.0埃金属配位门禁；"
                "第四轮在BabA结构锚定层，完成了人源中和抗体与糖链结合面90%重合的精准纠偏；"
                "第五轮在临床多态性与大模型层，揪出了G242逃逸热点并融合ESM-2 650M构建五维抗逃逸架构。下面逐一拆解。"
            ),
        },
        {
            "id": "03_turn1_data",
            "tag": "转折点 ① · 数据与结构底座纠偏",
            "subtitle": "发现单蛋白旧ID漏94%数据、刀豆跨物种几乎零重叠、7ZQT混入伴侣纳米抗体NB19 → 重构物种隔离与链过滤管道",
            "narration": (
                "先看第一个转折点：公开数据库里的隐蔽陷阱。一开始我们采用常规方法，通过ChEMBL、IEDB和RCSB PDB的REST API拉取数据。"
                "但很快遇到三个棘手问题：ChEMBL单蛋白条目CHEMBL5325只有48条记录；IEDB做全文模糊查询频繁超时，而且BabA表位检索为零；BabA抗体复合物7ZQT里同时有四类蛋白链。"
                "深入排查后，我们发现了三个关键现象：第一，真正的幽门螺杆菌脲酶主数据集藏在复合物编号CHEMBL3885651下，高达811条，而且它与文献常用的刀豆脲酶CHEMBL4161仅共享2个分子，化学空间几乎完全割裂！"
                "第二，IEDB把26695和J99等菌株的记录单独挂载，单26695一株就有580条B细胞记录，比种级还多。"
                "第三，核查7ZQT的COMPND头信息发现，B链和F链根本不是人源中和抗体，而是用来辅助结晶的纳米抗体NB19！"
                "由此我们推导出一个核心结论：如果不在数据层做物种隔离和链身份纠偏，下游再强的算法学的也是跨物种噪声和伴侣抗体伪表位。"
                "于是我们第一时间优化了数据架构：建立严格隔离刀豆的384分子清洗管道、基于主键游标分页的IEDB三菌株合并引擎，以及7ZQT链身份硬过滤层。"
            ),
        },
        {
            "id": "04_turn2_qsar",
            "tag": "转折点 ② · 骨架外推与活性悬崖证伪",
            "subtitle": "Random划分虚高掩盖过拟合 → Scaffold下2D MPNN R²<0且SHAP暴露QED负权衡 → 触发Go/No-Go转向3D双镍口袋",
            "narration": (
                "第二个转折点发生在子赛道A的机器学习建模层。我们的方法是用2048维ECFP4指纹叠加11项理化描述符和9类脲酶金属螯合弹头SMARTS，"
                "并在GitHub Actions云端对随机森林、LightGBM、岭回归、SVR、PyTorch残差MLP和二维消息传递图网络MPNN六类模型跑了五随机种子消融。"
                "很快问题暴露了：在随机划分下，LightGBM的RMSE低至0.612、ROC-AUC高达0.928，看起来很美；但一切换到按母核分组的Bemis-Murcko骨架划分，二维MPNN、ResMLP和线性核模型的R方全部跌破零，只有随机森林保持了0.542的排序相关性。"
                "为什么会这样？我们进一步检查发现了两个深层现象：一是测试集到训练集的最大Tanimoto相似度从0.70骤降到0.394，说明随机划分存在严重近邻记忆；"
                "二是全集竟然有76个分子、81对活性悬崖，占了近两成数据！比如CHEMBL4172924和4166733仅仅相差一个亚甲基碳原子，活性却暴差3.12个对数级，超过1300倍！"
                "同时SHAP可解释性分析显示，QED类药性高值呈头号负向贡献，说明传统高活性羟肟酸普遍类药性差。"
                "由此我们推导出：384分子小样本加上金属配位链长悬崖，纯二维图网络缺乏三维空间配位先验，必然过拟合。"
                "因此我们果断触发Go/No-Go门禁，优化算法架构：停止盲目堆叠二维GNN，保留RF作为快速初筛，将主干架构升级为基于2026新共晶9S33的三维双镍口袋图与物理对接，并引入CHEMBL612600的24个整菌MIC重叠分子做穿膜转化。"
            ),
        },
        {
            "id": "05_turn3_docking",
            "tag": "转折点 ③ · 双镍力场失效与 3.0 Å 物理门禁",
            "subtitle": "Vina重对接FIA高达4.32Å且与pIC50负相关 → 发现5Å外围疏水假阳性机制 → 构建“ML类药性+3.0Å配位门禁”混合架构",
            "narration": (
                "第三个转折点是最具物理洞察力的一次突破。进入9S33双镍对接后，我们接连踩中了三个工程与物理问题："
                "先是OpenBabel默认把桥联双镍的氨甲酰赖氨酸KCX219删掉了，接着AutoDock Vina报错不认识镍元素，算RMSD时又因PDBQT芳香碳标记为A导致原子失配。"
                "逐一修复这些问题并完成全量对接后，我们观测到了一个极其反直觉的现象：即使是1.95埃共晶配体FIA自己从头重对接，RMSD也高达4.32埃，而且26个优先分子的纯Vina能量与实验pIC50呈负0.15的弱负相关！"
                "把配体到双镍的最短距离画成横轴后，真相瞬间大白：所有低活性弱分子虽然被Vina误打了负8点几的高分，但它们全卡在距双镍5.1到5.6埃的疏水口环外围；而所有高活性非羟肟酸与整菌强活分子，全部精准配位在2.50到2.86埃的催化核心！"
                "由此我们推导出核心物理机理：通用Vina力场严重低估双镍配位方向性，却过度奖励大体积分子的外围疏水接触，导致打分排序反转。"
                "基于这一推导，我们将单一打分架构升级为“ML类药性初筛叠加3.0埃双镍配位距离门禁”的双阶段混合架构，瞬间剔除八成以上假阳性，精准锁定了高QED非羟肟酸CHEMBL5593736和整菌MIC低至1.96微摩尔的CHEMBL4286094，同时为Stage5预留了显式编码Ni2+边特征的SE3等变EGNN架构。"
            ),
        },
        {
            "id": "06_turn4_baba_struct",
            "tag": "转折点 ④ · BabA 伴侣抗体纠偏与结构交集锚定",
            "subtitle": "初版最高分竟落在远端茎干区 → 剔除7ZQT伴侣纳米抗体NB19后发现AbBA与Lewis b 90%重合 → 重构结构交集硬约束架构",
            "narration": (
                "第四个转折点来到子赛道B的BabA疫苗设计。在传统免疫信息学里，大家习惯直接用纯序列工具打分，但我们一开始就尝试用4ZH7、5F7K和7ZQT三套真实晶体结构做空间接触映射。"
                "第一版跑完我们却遇到了一个离谱的问题：系统排出的头号候选区竟然在BabA的441到455位茎干区，根本远离糖结合冠区！"
                "回头排查结构链定义后，我们发现了惊人的现象：7ZQT里存在辅助结晶的纳米抗体NB19，正是它在茎干区产生了大量假接触；一旦在代码里显式过滤，只保留C、D、G、H四条真正的人源中和抗体AbBA链，"
                "结果彻底反转——AbBA映射到4ZH7的10个接触残基中，有9个直接与Lewis b血型糖结合位点重合，重合率高达90%，而5F7K的纳米抗体重合率为零！"
                "由此我们推导出：2026年《科学·转化医学》验证的黏附阻断机制，本质上是抗体在空间上直接竞争占据Lewis b糖结合冠区；任何脱离这个结构交集的线性高分表位，都难以诱导真正的中和阻断抗体。"
                "于是我们将表位筛选架构重构为“4.5埃双结构交集硬约束叠加6-mer跨株坐标统一引擎”，并与IEDB的77个高证据脲酶表位协同组装。"
            ),
        },
        {
            "id": "07_turn5_baba_esm",
            "tag": "转折点 ⑤ · 162 株逃逸热点 G242 与 ESM-2 正交融合",
            "subtitle": "UniProt 16株低估变异 → 扩至162株发现G242仅42.3%而V243-T246 100%保守，与ESM-2 650M正交互补 → 升级五维抗逃逸Pareto架构",
            "narration": (
                "第五个转折点解决的是幽门螺杆菌最棘手的免疫逃逸问题。我们在Stage3先用UniProt的16株序列配合35M小版ESM-2跑通了流程，但马上意识到两个问题："
                "第一，16株样本量太小，远不足以代表全球临床变异；第二，2026年11月发表在Patterns上的FLAb2大基准警示，单一零样本蛋白语言模型在约80%可开发性任务上不够稳健，绝不能迷信单一模型。"
                "于是我们在Stage4用NCBI Entrez扩充到211条唯一BabA、162株成功比对，并把大模型升级到6.5亿参数的ESM-2 650M逐位掩码计算突变约束。"
                "结果发现了两个极有价值的科学现象：第一，9个核心阻断残基呈现出极端两极分化——G191和V243到T246在近150株临床菌中100%绝对保守，而紧挨着的G242却是高频逃逸热点，主等位频率只有42.3%！"
                "第二，ESM-2 650M的进化约束与临床保守性的Spearman相关性只有0.244，说明两者并非冗余，而是高度正交：临床多态性记录了细菌已经发生的历史逃逸，ESM-2捕捉了底层的三维折叠进化限制。"
                "由此我们推导出多目标联合约束原则，将打分架构升级为“结构阻断密度、162株临床保守性、ESM-2 650M约束、胃酸pH2到7电荷稳定性、以及化学缺陷与人类7-mer零脱靶门禁”的五维Pareto架构。"
                "这套新架构自动把243到257位推上榜首：它恰好从V243起跳，精准绕开G242逃逸热点，囊括四个绝对保守残基，且零人蛋白脱靶！"
            ),
        },
        {
            "id": "08_arch_evolution",
            "tag": "架构演进全景 · 五轮升级对照表",
            "subtitle": "每一次算法与工程架构的升级，均直接对应一项被实验数据证伪的瓶颈与可量化收益",
            "narration": (
                "把这五轮演进放在一张总表里复盘，你会发现每一次架构升级都不是拍脑袋决定的，而是被实验现象倒逼出来的。"
                "数据层，从单一ID与模糊查询升级为复合物主库加物种隔离加游标分株合并，样本覆盖提升十倍且彻底杜绝跨物种污染；"
                "小分子建模层，从盲目堆叠二维GNN升级为RF骨架基线叠加SHAP类药性诊断，避免了小样本过拟合；"
                "三维对接层，从纯Vina能量排序升级为保留KCX219加3.0埃双镍配位门禁，把假阳性率大幅压低并筛出微摩尔级整菌苗头；"
                "BabA结构层，从泛序列打分升级为剔除伴侣链后的90%阻断交集硬约束；"
                "抗逃逸层，从16株加35M模型升级为162临床株加ESM-2 650M加人类7-mer脱靶的五维Pareto前沿；"
                "工程层，全部计算迁移至GitHub Actions免费云端流水线，实现零本地算力消耗与一键复现。"
            ),
        },
        {
            "id": "09_next_arch",
            "tag": "下一代架构 · 面向 Stage-5 的物理与大模型融合",
            "subtitle": "针对当前边界（Vina金属力场4.32Å误差、静态表位构象），Stage-5 预留 EGNN + MCPB.py MD + Chai-1/WALLE 接口",
            "narration": (
                "坦诚面对当前架构的边界，才能设计出下一代更好的算法。目前我们依然清楚地看到两个物理天花板："
                "在子赛道A，Vina即使用Zn替代与3.0埃门禁，重对接RMSD仍有4.32埃，无法精确刻画双镍配位键的电子云重排与胃酸质子化效应；"
                "因此我们在src/urease_qsar/interfaces.py里已经把199节点、2784边的9S33双镍口袋图抽象为PocketComplexGraph，下一步接入单卡GPU即可直接训练显式编码Ni2+配位边的SE3等变EGNN，并对Top3候选做MCPB.py参数化的百纳秒显式水分子动力学与MM-GBSA。"
                "在子赛道B，目前的15肽滑动窗口仍是静态线性近似，下一步将通过src/baba_epitope/interfaces.py接入DiscoTope3.0构象表位、AsEP/WALLE抗体特异二分图，并用Chai-1或AlphaFold3验证BabA与UreB协同多表位在胃酸pH2、5、7下的三维构象稳定性。"
            ),
        },
        {
            "id": "10_outro",
            "tag": "结语 · 让每一次架构升级都有现象支撑",
            "subtitle": "贝能达医养康研究院 · 完整代码、实验数据、4 张高清图与云端工作流均已 MIT 协议开源",
            "narration": (
                "回顾整个幽门螺杆菌方向四的推进过程，我们最大的体会是：优秀的AI4S研究，绝不是盲目套用最火的大模型，而是用严格的骨架划分、物理几何检验和真实临床数据去不断证伪初始假设，"
                "从反直觉的实验现象中推导底层机理，再用最克制、最精准的算法架构去解决问题。"
                "本项目全部代码、数据避坑脚本、云端GitHub Actions工作流、四张发表级图表以及完整阶段报告，均已由贝能达医养康研究院以MIT协议全面开源。欢迎大家访问仓库交流、复现和共同推进Stage5！"
            ),
        },
    ]

    total = len(slides)
    work.mkdir(parents=True, exist_ok=True)

    # --- Slide 1: Cover ---
    s = slides[0]
    img, draw = new_slide(1, total, s["tag"], s["subtitle"])
    draw.rounded_rectangle([110, 110, 660, 170], radius=10, fill=ACCENT)
    draw.text((138, 125), "贝能达医养康研究院 · AI4S 科研方法论复盘", font=font(24, True), fill=WHITE)
    draw_wrapped(draw, 110, 206, "从问题发现到架构演进：\n幽门螺杆菌双靶点药物与抗逃逸疫苗 AI4S 深度复盘", font(52, True), TEXT, 1700, line_gap=18)
    draw.line([(110, 386), (780, 386)], fill=ACCENT, width=5)

    # 5-pillar badges
    pillars = [
        ("01 用了什么方法", ACCENT, "ChEMBL/PDB/IEDB\n6模型消融 · 9S33对接\n162株 · ESM-2 650M"),
        ("02 遇到什么问题", CORAL, "旧ID漏94% · 2D过拟合\nVina负相关 · NB19混淆\n16株低估临床变异"),
        ("03 发现什么现象", AMBER, "81对悬崖 · QED负权衡\n5Å假阳性 · AbBA 90%重合\nG242(42%) vs V243-T246"),
        ("04 推导出什么", BLUE, "小样本缺3D配位先验\n力场高估外围疏水\n进化约束与临床正交"),
        ("05 优化什么架构", GREEN, "物种隔离+链过滤管道\nML+3.0Å金属配位门禁\n五维抗逃逸Pareto前沿"),
    ]
    pw = 324
    gap = 20
    for i, (pt, col, pb) in enumerate(pillars):
        x = 110 + i * (pw + gap)
        draw.rounded_rectangle([x, 455, x + pw, 815], radius=16, fill=CARD, outline=col, width=3)
        draw.rectangle([x, 455, x + pw, 469], fill=col)
        draw.text((x + 22, 492), pt, font=font(25, True), fill=col)
        draw_wrapped(draw, x + 22, 552, pb, font(21), TEXT, pw - 44, line_gap=14)

    draw.text((110, 868), "MIT 开源仓库：https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s", font=font(25, True), fill=ACCENT)
    img.save(work / f"{s['id']}.png")

    # --- Slide 2: Global Arc ---
    s = slides[1]
    img, draw = new_slide(2, total, s["tag"], s["subtitle"])
    draw.text((64, 92), "全局科研主线：五次“证伪 → 推导 → 架构升级”闭环", font=font(42, True), fill=TEXT)

    turns = [
        ("转折 ① 数据与结构层", ACCENT, "旧 ID 漏 94% / 刀豆零重叠 / 7ZQT 混入 NB19", "物种隔离清洗 + IEDB 游标分株 + 7ZQT 链过滤"),
        ("转折 ② 2D 建模层", CORAL, "Scaffold 下 2D MPNN/MLP R²<0，SHAP 暴露 QED 负权衡", "触发 Go/No-Go：RF 初筛 + 转向 9S33 3D 口袋与 MIC"),
        ("转折 ③ 3D 金属对接层", AMBER, "FIA 重对接 4.32 Å，纯 Vina 排序 Spearman = -0.15", "发现 5 Å 外围假阳性 → ML + 3.0 Å 双镍配位门禁"),
        ("转折 ④ BabA 结构层", BLUE, "初版最高分落茎干区（无法阻断黏附）", "剔除 NB19 发现 90% 重合 → 双结构交集硬约束架构"),
        ("转折 ⑤ 抗逃逸大模型层", GREEN, "16 株低估变异，单一零样本 PLM 不稳健", "162 株定位 G242 热点 + ESM-2 650M 五维 Pareto 架构"),
    ]
    for i, (t_lbl, col, prob, opt) in enumerate(turns):
        y = 175 + i * 150
        draw.rounded_rectangle([64, y, 1856, y + 128], radius=14, fill=CARD, outline=col, width=2)
        draw.rounded_rectangle([64, y, 420, y + 128], radius=14, fill=CARD_DARK)
        draw.rectangle([64, y, 76, y + 128], fill=col)
        draw.text((94, y + 46), t_lbl, font=font(26, True), fill=col)
        draw.text((452, y + 22), "暴露问题 / 关键现象：", font=font(21, True), fill=CORAL)
        draw.text((675, y + 22), prob, font=font(22), fill=TEXT)
        draw.text((452, y + 72), "倒逼架构优化：", font=font(21, True), fill=GREEN)
        draw.text((612, y + 72), opt, font=font(22, True), fill=ACCENT)
    img.save(work / f"{s['id']}.png")

    # --- Slide 3: Turn 1 Data ---
    s = slides[2]
    img, draw = new_slide(3, total, s["tag"], s["subtitle"])
    draw.text((64, 92), "转折点 ① · 数据与结构底座：揪出三大隐蔽陷阱并重构清洗架构", font=font(40, True), fill=TEXT)
    draw_5stage_stack(
        draw,
        64,
        1250,
        170,
        940,
        [
            ("用了什么方法", ACCENT, "ChEMBL REST API + RCSB Search v2 + IEDB PostgREST 自动化核实与全量拉取。"),
            ("遇到什么问题", CORAL, "① 单蛋白 CHEMBL5325 仅 48 条；② IEDB ilike 超时且全局 BabA=0；③ 7ZQT 含 4 类蛋白链易误读。"),
            ("发现什么现象", AMBER, "主库在复合物 CHEMBL3885651（811 条），与刀豆仅共享 2 分子；IEDB 26695 单株 B-cell 580 条；7ZQT B/F 链是伴侣纳米抗体 NB19！"),
            ("推导出了什么", BLUE, "不先做物种隔离与链身份纠偏，下游模型学的就是“跨物种噪声”与“伴侣抗体伪表位”，后续所有指标都会失真。"),
            ("优化什么架构", GREEN, "构建【物种隔离去重管道（384 唯一分子）+ IEDB 主键游标三菌株合并引擎（1,552 条）+ 7ZQT COMPND 链硬过滤层】。"),
        ],
    )
    # Right KPI summary card
    draw.rounded_rectangle([1285, 170, 1856, 940], radius=16, fill=CARD_DARK, outline=BORDER, width=2)
    draw.text((1315, 200), "数据纠偏前后量化对比", font=font(28, True), fill=ACCENT)
    metrics_t1 = [
        ("Urease 酶活样本", "48 条 (5325)  →  811 条 (3885651)\n清洗去重得 384 唯一分子 (+700%)", ACCENT),
        ("跨物种污染隔离", "刀豆 CHEMBL4161 (471 条) 严格隔离\n实测仅 2 分子重叠，杜绝混训偏差", CORAL),
        ("IEDB 菌株补全", "种级 731 条  →  合并三株 1,552 条\n产 253 阳性线性表位 (Urease 77)", AMBER),
        ("7ZQT 抗体纯化", "48 混杂残基  →  10 精确 AbBA 残基\n彻底清除茎干区 NB19 伴侣伪信号", GREEN),
    ]
    for i, (mt, mb, col) in enumerate(metrics_t1):
        my = 266 + i * 162
        draw.rounded_rectangle([1315, my, 1826, my + 140], radius=12, fill=CARD, outline=col, width=2)
        draw.text((1338, my + 18), mt, font=font(23, True), fill=col)
        draw_wrapped(draw, 1338, my + 58, mb, font(20), TEXT, 465, line_gap=8)
    img.save(work / f"{s['id']}.png")

    # --- Slide 4: Turn 2 QSAR + Fig 1 ---
    s = slides[3]
    img, draw = new_slide(4, total, s["tag"], s["subtitle"])
    draw.text((64, 92), "转折点 ② · 小分子建模：严格骨架划分证伪 2D GNN 过拟合与 QED 权衡", font=font(40, True), fill=TEXT)
    paste_figure(img, draw, ROOT / "figures" / "fig1_urease_ablation.png", (64, 168, 1020, 625))
    draw.rounded_rectangle([64, 650, 1020, 940], radius=14, fill=CARD_DARK, outline=AMBER, width=2)
    draw.text((92, 672), "实测核心证据（384 唯一分子 · 5-Seed + Y-Randomization）", font=font(24, True), fill=AMBER)
    draw_wrapped(
        draw,
        92,
        716,
        "• Random (max-Tan 0.700)：LightGBM RMSE 0.612, R² 0.594, ROC-AUC 0.928\n"
        "• Scaffold (max-Tan 0.394)：RF 最优 (RMSE 0.888, Spearman 0.542)；PyTorch MPNN-2D (R² -0.186) 与 ResMLP (R² -0.172) 均严重过拟合\n"
        "• 活性悬崖：76 分子 / 81 对（如 4172924 vs 4166733 差 1 个 -CH2- 活性差 3.12 对数级）\n"
        "• Y-Randomization 置乱：R² = -0.611，确认零数据泄露",
        font(20),
        TEXT,
        900,
        line_gap=10,
    )
    draw_5stage_stack(
        draw,
        1050,
        1856,
        168,
        940,
        [
            ("用了什么方法", ACCENT, "ECFP4 + 11 理化 + 9 类弹头 SMARTS，6 模型 5-Seed Random/Scaffold 消融 + SHAP + Y-Randomization。"),
            ("遇到什么问题", CORAL, "Random 划分看似优异，但切到陌生骨架后 2D MPNN、ResMLP 与线性模型 R² 全部跌破 0。"),
            ("发现什么现象", AMBER, "近 20% 分子处于金属配位链长活性悬崖；SHAP 显示 QED 为头号负向因子（-0.154），传统羟肟酸类药性差。"),
            ("推导出了什么", BLUE, "小样本（n=384）+ 金属螯合悬崖下，2D 拓扑平滑 GNN 缺乏 3D 空间配位先验，靠加深网络无法泛化。"),
            ("优化什么架构", GREEN, "触发 Go/No-Go 门禁：保留 RF 作初筛，主干升级为 9S33 (1.95 Å) 3D 双镍口袋图 + 物理对接 + 24 整菌 MIC 桥接。"),
        ],
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 5: Turn 3 Docking + Fig 2 ---
    s = slides[4]
    img, draw = new_slide(5, total, s["tag"], s["subtitle"])
    draw.text((64, 92), "转折点 ③ · 9S33 双镍对接：通用力场排序反转 → 发明 3.0 Å 金属配位门禁", font=font(40, True), fill=TEXT)
    paste_figure(img, draw, ROOT / "figures" / "fig2_urease_cliffs_vina_ni.png", (64, 168, 1020, 635))
    draw.rounded_rectangle([64, 660, 1020, 940], radius=14, fill=CARD_DARK, outline=GREEN, width=2)
    draw.text((92, 682), "3.0 Å 金属配位门禁筛出的 Top 3 非羟肟酸 / 整菌强活苗头", font=font(24, True), fill=GREEN)
    draw_wrapped(
        draw,
        92,
        726,
        "• CHEMBL5593736（非羟肟酸）：pIC50 = 6.27 | QED = 0.719 | Vina = -8.12 | Ni 距 = 2.504 Å\n"
        "• CHEMBL4286094（整菌穿透）：pIC50 = 5.87 | MIC = 1.96 µM | Vina = -7.87 | Ni 距 = 2.661 Å\n"
        "• CHEMBL5184815（非羟肟酸）：pIC50 = 6.16 | QED = 0.603 | Vina = -7.87 | Ni 距 = 2.862 Å\n"
        "（对比：外围 5.1–5.6 Å 假阳性分子 Vina 达 -8.76，但 pIC50 仅 3.8–4.6、MIC > 70 µM）",
        font(20),
        TEXT,
        900,
        line_gap=11,
    )
    draw_5stage_stack(
        draw,
        1050,
        1856,
        168,
        940,
        [
            ("用了什么方法", ACCENT, "9S33 B 链保留 KCX219 + 双 Ni²⁺ (Zn +2.0 替代)，ETKDGv3 从头折叠配体，FIA 重对接 + 26 优先分子批量对接。"),
            ("遇到什么问题", CORAL, "KCX219 被 obabel 丢弃、Vina 不认 Ni、PDBQT 芳香碳 A 失配；修完后 FIA RMSD 仍 4.32 Å，纯 Vina Spearman = -0.15！"),
            ("发现什么现象", AMBER, "低活分子全卡在距双镍 5.1–5.6 Å 疏水外围却拿 -8.7 假高分；高活/整菌强活分子全落在 2.50–2.86 Å 核心区！"),
            ("推导出了什么", BLUE, "通用 Vina 力场低估双镍方向性配位、过度奖励外围疏水面积，单一结合能无法排序金属酶抑制剂。"),
            ("优化什么架构", GREEN, "升级为【ML 类药性初筛 + min_ni_dist ≤ 3.0 Å 物理配位门禁】混合架构，并预留 Ni²⁺ 边感知 SE(3) EGNN 接口。"),
        ],
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 6: Turn 4 BabA Struct ---
    s = slides[5]
    img, draw = new_slide(6, total, s["tag"], s["subtitle"])
    draw.text((64, 92), "转折点 ④ · BabA 结构锚定：纠偏伴侣抗体伪表位，确立 90% 阻断交集硬约束", font=font(40, True), fill=TEXT)
    draw_5stage_stack(
        draw,
        64,
        1210,
        170,
        940,
        [
            ("用了什么方法", ACCENT, "纯 Python 解析 4ZH7 (Lewis b)、5F7K (Nb-ER19)、7ZQT (人源中和抗体 AbBA)，4.5 Å 接触计算 + 6-mer 跨株对齐。"),
            ("遇到什么问题", CORAL, "IEDB 全局 BabA 表位为 0；初版未拆分 7ZQT 链时，排名 #1 的竟是远端茎干区 441–455（无法阻断黏附）。"),
            ("发现什么现象", AMBER, "剔除 7ZQT 伴侣纳米抗体 NB19 (B/F 链) 后，人源中和抗体 AbBA (C/D/G/H) 与 Lewis b 结合面 90% 重合（9/10 残基），5F7K 重合 0%！"),
            ("推导出了什么", BLUE, "STM 2026 阻断抗体的核心机理是空间竞争占据 Lewis b 口袋；脱离该结构交集的纯序列高分表位缺乏中和阻断力。"),
            ("优化什么架构", GREEN, "从“泛序列免疫打分”重构为【4ZH7 Le^b ∩ 7ZQT AbBA 结构交集硬约束 + IEDB UreB 保守表位协同架构】。"),
        ],
    )
    # Right visual structural comparison card
    draw.rounded_rectangle([1245, 170, 1856, 940], radius=16, fill=CARD_DARK, outline=BORDER, width=2)
    draw.text((1275, 200), "7ZQT 链纠偏前后对比", font=font(28, True), fill=AMBER)

    draw.rounded_rectangle([1275, 260, 1826, 485], radius=14, fill=CARD, outline=CORAL, width=2)
    draw.text((1300, 282), "纠偏前（混入伴侣纳米抗体 NB19）", font=font(23, True), fill=CORAL)
    draw_wrapped(
        draw,
        1300,
        324,
        "• 误把 B/F 链 (NB19) 当人源抗体\n"
        "• 接触残基虚增至 30 个，18 个与 5F7K 重叠\n"
        "• 误排 #1：441–455 茎干区（0 Le^b 接触！）",
        font(21),
        TEXT,
        500,
        line_gap=10,
    )

    draw.rounded_rectangle([1275, 515, 1826, 770], radius=14, fill=CARD, outline=GREEN, width=3)
    draw.text((1300, 537), "纠偏后（仅取人源中和 IgG AbBA）", font=font(23, True), fill=GREEN)
    draw_wrapped(
        draw,
        1300,
        579,
        "• 仅保留 C/D/G/H 链，精确映射 10 残基\n"
        "• 9/10（90%）直接重叠 4ZH7 Lewis b 位点：\n"
        "  [191, 231, 233, 234, 242, 243, 244, 245, 246]\n"
        "• 与 5F7K 茎干纳米抗体零重叠（[]）",
        font(21),
        TEXT,
        500,
        line_gap=10,
    )

    draw.rounded_rectangle([1275, 800, 1826, 916], radius=12, fill=CARD_DARK, outline=ACCENT, width=2)
    draw_wrapped(draw, 1300, 818, "科研教训：解析 PDB 复合物必须先读 COMPND 核实链生物身份，切忌盲目按“非抗原链”一刀切！", font(20), ACCENT, 500, line_gap=8)
    img.save(work / f"{s['id']}.png")

    # --- Slide 7: Turn 5 BabA ESM-2 + Fig 3 & Fig 4 ---
    s = slides[6]
    img, draw = new_slide(7, total, s["tag"], s["subtitle"])
    draw.text((64, 92), "转折点 ⑤ · 162 株逃逸热点 G242 与 ESM-2 650M 正交融合架构", font=font(40, True), fill=TEXT)
    paste_figure(img, draw, ROOT / "figures" / "fig3_baba_clinical_escape_map.png", (64, 168, 980, 540))
    paste_figure(img, draw, ROOT / "figures" / "fig4_baba_pareto_antiescape.png", (64, 560, 980, 940))
    draw_5stage_stack(
        draw,
        1010,
        1856,
        168,
        940,
        [
            ("用了什么方法", ACCENT, "NCBI Entrez 250 株 + UniProt 合并（162 株比对）+ ESM-2 650M 逐位掩码约束 + 人类蛋白组 7-mer 精确脱靶筛查。"),
            ("遇到什么问题", CORAL, "早期 UniProt 仅 16 株严重低估临床变异；FLAb2 (Patterns 2026) 亦警示约 80% 任务上单一零样本 PLM 不稳健。"),
            ("发现什么现象", AMBER, "G191 与 V243-T246 100% 绝对保守，紧邻 G242 主等位仅 42.3%（逃逸热点）！ESM-2 650M 与临床保守性 Spearman 仅 0.244（正交互补）。"),
            ("推导出了什么", BLUE, "临床多态性刻画“已发生的历史逃逸”，ESM-2 刻画“潜在结构进化约束”；必须双信号正交融合并精准避开 G242。"),
            ("优化什么架构", GREEN, "升级为【五维抗逃逸 Pareto 架构】，自动锁定 #1 243–257 VSYTEITNKLEGVPD（避开 G242、零缺陷、人蛋白安全）+ #3 184–198。"),
        ],
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 8: Full Architecture Evolution Matrix ---
    s = slides[7]
    img, draw = new_slide(8, total, s["tag"], s["subtitle"])
    draw.text((64, 92), "算法与系统架构演进全景（Stage 1 → Stage 4.5 五轮升级）", font=font(42, True), fill=TEXT)

    headers = ["演进层级", "初始方案 (Baseline)", "实验暴露的核心问题", "优化后的新架构", "可量化收益 / 结论"]
    col_x = [64, 290, 620, 1020, 1450, 1856]
    # Header bar
    draw.rounded_rectangle([64, 172, 1856, 228], radius=10, fill=ACCENT)
    for i, htxt in enumerate(headers):
        draw.text((col_x[i] + 14, 186), htxt, font=font(22, True), fill=WHITE)

    rows = [
        ("1. 数据层", "单蛋白 5325 / 种级 IEDB / 全链 7ZQT", "漏 94% 数据、刀豆混杂、NB19 伪表位", "复合物 3885651 + 游标分株 + 链过滤", "384 唯一分子 / 1,552 表位 / 90% 重合"),
        ("2. QSAR 层", "Random 划分 + 从头训练 2D MPNN", "Scaffold R²<0 过拟合；QED 负权衡", "Bemis-Murcko 5-Seed + RF + SHAP 门禁", "RF 保持 Spearman 0.542，杜绝虚高"),
        ("3. 3D 对接层", "标准 Vina 能量排序（无金属处理）", "KCX 丢失、FIA 4.32 Å、Spearman -0.15", "保留 KCX219 + Zn 替代 + 3.0 Å 门禁", "剔除 5 Å 假阳性，锁定 3 非羟肟酸苗头"),
        ("4. 抗逃逸层", "16 株 UniProt + ESM-2 35M", "低估临床逃逸；单一 PLM 不稳健", "162 株 NCBI + ESM-2 650M + 7-mer 安全", "揪出 G242(42%)，锁定 243–257 零脱靶"),
        ("5. 工程层", "本地单机手动运行脚本", "耗本地算力、环境难复现、无产物沉淀", "GitHub Actions 全云端 CI + 自动出图", "零本机算力，MIT 开源一键全复现"),
    ]
    for idx, rvals in enumerate(rows):
        y = 246 + idx * 138
        fill = CARD if idx % 2 == 0 else CARD_DARK
        draw.rounded_rectangle([64, y, 1856, y + 122], radius=12, fill=fill, outline=BORDER, width=2)
        cols = [AMBER, MUTED, CORAL, ACCENT, GREEN]
        for ci, val in enumerate(rvals):
            maxw = (col_x[ci + 1] - col_x[ci]) - 24
            draw_wrapped(draw, col_x[ci] + 12, y + 18, val, font(20, ci in (0, 3)), cols[ci], maxw, line_gap=8)
    img.save(work / f"{s['id']}.png")

    # --- Slide 9: Next-Gen Stage-5 Architecture ---
    s = slides[8]
    img, draw = new_slide(9, total, s["tag"], s["subtitle"])
    draw.text((64, 92), "直面当前物理天花板 → 面向 Stage-5 的下一代融合架构", font=font(42, True), fill=TEXT)

    draw.rounded_rectangle([64, 185, 935, 930], radius=18, fill=CARD, outline=ACCENT, width=3)
    draw.text((96, 218), "子赛道 A · 从“3.0 Å 门禁”走向金属感知 3D EGNN + MD", font=font(28, True), fill=ACCENT)
    draw_wrapped(
        draw,
        96,
        282,
        "• 当前物理瓶颈：\n"
        "  Vina 重对接 FIA 仍有 4.32 Å 误差，难以刻画双镍配位键电荷转移与胃酸质子化状态。\n\n"
        "• 已落地的架构接口（src/urease_qsar/interfaces.py）：\n"
        "  已从 9S33 自动抽出 199 节点 / 2,784 边 PocketComplexGraph，显式标记 Ni²⁺ 配位边。\n\n"
        "• Stage-5 升级路线（单卡 GPU）：\n"
        "  1. 训练 SE(3) 等变 EGNN 口袋打分器（融合 Ni²⁺ 几何先验）\n"
        "  2. 对 Top-3 苗头（CHEMBL5593736 / 4286094 / 5184815）执行 MCPB.py 金属力场 100 ns 显式水 MD（pH 7.4 vs 3.0）与 MM-GBSA。",
        font(22),
        TEXT,
        805,
        line_gap=13,
    )

    draw.rounded_rectangle([985, 185, 1856, 930], radius=18, fill=CARD, outline=AMBER, width=3)
    draw.text((1017, 218), "子赛道 B · 从“线性窗口”走向构象表位与抗体协同设计", font=font(28, True), fill=AMBER)
    draw_wrapped(
        draw,
        1017,
        282,
        "• 当前物理瓶颈：\n"
        "  15 肽滑动窗口仍是线性近似，尚需验证多表位串联后的真实三维折叠、TLR4 结合与胃酸稳定性。\n\n"
        "• 已落地的架构接口（src/baba_epitope/interfaces.py）：\n"
        "  已预留 PLMEscapePredictor、StructureEpitopePredictor (DiscoTope-3.0) 与 AntibodySpecificEpitopePredictor (AsEP/WALLE)。\n\n"
        "• Stage-5 升级路线（单卡 GPU）：\n"
        "  1. 用 DiscoTope-3.0 + WALLE 对 7ZQT AbBA 接口做抗体特异精修\n"
        "  2. 用 Chai-1 / AlphaFold3 预测 BabA (243–257, 184–198) + UreB 协同构象，执行胃酸 pH 2/5/7 显式水 MD 校验。",
        font(22),
        TEXT,
        805,
        line_gap=13,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 10: Outro ---
    s = slides[9]
    img, draw = new_slide(10, total, s["tag"], s["subtitle"])
    draw.rounded_rectangle([120, 145, 1800, 620], radius=22, fill=CARD, outline=ACCENT, width=3)
    draw.text((170, 190), "AI4S 科研方法论核心结语", font=font(38, True), fill=ACCENT)
    draw_wrapped(
        draw,
        170,
        268,
        "优秀的 AI4S 研究，从来不是盲目套用参数量最大的模型，\n"
        "而是用严格的骨架划分、物理几何检验与真实临床数据不断证伪初始假设：\n\n"
        "• 从“反直觉现象”中推导底层物理与生物机理（5 Å 假阳性、G242 逃逸、NB19 伴侣链）\n"
        "• 用最克制、最精准的算法架构升级解决问题（3.0 Å 配位门禁、五维抗逃逸 Pareto 前沿）\n"
        "• 让每一次代码迭代与每一张实验图表都在云端完全可复现、可审计、可迁移！",
        font(28),
        TEXT,
        1580,
        line_gap=16,
    )

    draw.rounded_rectangle([120, 675, 1800, 910], radius=20, fill=ACCENT)
    draw.text((170, 712), "贝能达医养康研究院  ·  AI4S 药物发现与计算免疫学", font=font(34, True), fill=WHITE)
    draw.text((170, 774), "开源仓库（MIT License）：https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s", font=font(26, True), fill=WHITE)
    draw.text((170, 830), "含全部源码 · Stage 1–4.5 报告 · 4 张 300-DPI 图表 · 云端 GitHub Actions 工作流 · 欢迎 Star / Fork / 交流", font=font(22), fill=(255, 228, 232))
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
    out_mp4 = video_dir / "hpylori_direction4_research_deep_dive.mp4"

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        print("[1/3] Rendering 10 Full-HD 1080p Research Deep-Dive slides...")
        slides = build_slides(work)

        print("[2/3] Synthesizing Chinese neural voiceover...")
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

        print("[3/3] Concatenating 10 segments into final Full-HD MP4...")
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
        "resolution": "1920x1080",
        "fps": 30,
        "duration_s": round(total_dur, 2),
        "size_mb": size_mb,
        "slides": manifest_slides,
    }
    (video_dir / "deep_dive_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Deep-dive video generated: {out_mp4} ({size_mb} MB, {total_dur:.1f}s)")


if __name__ == "__main__":
    main()
