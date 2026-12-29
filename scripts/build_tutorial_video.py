#!/usr/bin/env python3
"""Render a comprehensive 12-slide 1080p Hands-On Tutorial Video on GitHub Actions.

Designed so viewers can directly reproduce every experiment step-by-step (either via
free GitHub Actions cloud runners or locally on Python 3.10+), complete with real CLI
commands, code snippets, data-pitfall explanations, and all 4 real 300-DPI figures.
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

BG = (10, 17, 36)
CARD = (20, 32, 62)
CODE_BG = (13, 21, 42)
CARD_BORDER = (46, 74, 126)
ACCENT = (46, 196, 182)
AMBER = (245, 166, 35)
CORAL = (231, 111, 81)
GREEN = (84, 180, 110)
TEXT = (244, 247, 252)
MUTED = (176, 194, 220)
CODE_TXT = (158, 232, 220)
WHITE = (255, 255, 255)


def find_font(kind: str = "reg") -> str:
    if kind == "mono":
        cands = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        ]
    elif kind == "bold":
        cands = [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    else:
        cands = [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    for p in cands:
        if Path(p).exists():
            return p
    return "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


F_BOLD = find_font("bold")
F_REG = find_font("reg")
F_MONO = find_font("mono")


def font(size: int, kind: str = "reg") -> ImageFont.FreeTypeFont:
    path = F_BOLD if kind == "bold" else (F_MONO if kind == "mono" else F_REG)
    return ImageFont.truetype(path, size=size)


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
    line_gap: int = 10,
) -> int:
    cur_y = y
    for ln in wrap_text(draw, text, fnt, max_w):
        if ln == "":
            cur_y += line_gap + 8
            continue
        draw.text((x, cur_y), ln, font=fnt, fill=fill)
        bbox = draw.textbbox((x, cur_y), ln, font=fnt)
        cur_y = bbox[3] + line_gap
    return cur_y


def draw_code_box(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], title: str, code: str, title_col=ACCENT) -> None:
    x1, y1, x2, y2 = box
    draw.rounded_rectangle([x1, y1, x2, y2], radius=14, fill=CODE_BG, outline=CARD_BORDER, width=2)
    draw.rectangle([x1, y1, x2, y1 + 42], fill=(24, 40, 76))
    draw.text((x1 + 20, y1 + 9), title, font=font(21, "bold"), fill=title_col)
    # Render code lines with CJK-capable font for comments mixed with commands
    f_code = font(21, "reg")
    cur_y = y1 + 56
    for raw_ln in code.strip().splitlines():
        if cur_y > y2 - 26:
            break
        col = MUTED if raw_ln.strip().startswith("#") else CODE_TXT
        draw.text((x1 + 20, cur_y), raw_ln, font=f_code, fill=col)
        cur_y += 30


def paste_figure(img: Image.Image, draw: ImageDraw.ImageDraw, fig_path: Path, box: tuple[int, int, int, int]) -> None:
    x1, y1, x2, y2 = box
    draw.rounded_rectangle([x1, y1, x2, y2], radius=14, fill=WHITE, outline=CARD_BORDER, width=3)
    if not fig_path.exists():
        return
    fig = Image.open(fig_path).convert("RGB")
    pad = 12
    aw, ah = (x2 - x1) - 2 * pad, (y2 - y1) - 2 * pad
    sc = min(aw / fig.width, ah / fig.height)
    nw, nh = int(fig.width * sc), int(fig.height * sc)
    img.paste(fig.resize((nw, nh), Image.Resampling.LANCZOS), (x1 + pad + (aw - nw) // 2, y1 + pad + (ah - nh) // 2))


def new_slide(idx: int, total: int, tag: str, subtitle: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    # Top progress bar
    draw.rectangle([0, 0, W, 6], fill=(24, 38, 72))
    draw.rectangle([0, 0, int(W * idx / total), 6], fill=ACCENT)

    if idx > 1:
        tw = int(draw.textlength(tag, font=font(22, "bold"))) + 40
        draw.rounded_rectangle([64, 28, 64 + tw, 70], radius=8, fill=(22, 56, 78))
        draw.text((84, 36), tag, font=font(22, "bold"), fill=ACCENT)
        org = "贝能达医养康研究院 · 手把手复现指南 (MIT 开源)"
        ow = draw.textlength(org, font=font(20))
        draw.text((W - 64 - ow, 38), org, font=font(20), fill=MUTED)

    # Bottom subtitle bar
    draw.rectangle([0, H - 98, W, H], fill=(6, 11, 26))
    draw.line([(0, H - 98), (W, H - 98)], fill=CARD_BORDER, width=2)
    sf = font(23)
    slines = wrap_text(draw, subtitle, sf, W - 220)[:2]
    sy = H - 84 if len(slines) == 2 else H - 66
    for ln in slines:
        lw = draw.textlength(ln, font=sf)
        draw.text(((W - lw) / 2, sy), ln, font=sf, fill=TEXT)
        sy += 34

    draw.text((W - 115, H - 62), f"{idx:02d} / {total:02d}", font=font(20), fill=MUTED)
    return img, draw


def build_tutorial_slides(work: Path) -> list[dict[str, str]]:
    slides = [
        {
            "id": "01_cover",
            "tag": "实战教程总览",
            "subtitle": "贝能达医养康研究院 · 手把手复现：幽门螺杆菌双靶点小分子筛选与抗逃逸多表位疫苗（全云端可跑）",
            "narration": (
                "大家好，欢迎来到贝能达医养康研究院的AI4S开源实战教程。上一期不少朋友反馈讲得太精简，希望看完就能自己亲手把实验跑通。"
                "今天这期完整实操教程，我会从环境搭建、公开数据库拉取与避坑、代码模块拆解，一直讲到6模型消融、9S33双镍分子对接和ESM-2 650M抗逃逸表位设计，"
                "并且教你如何不用本地显卡，直接利用GitHub Actions免费云端算力一键复现全部结果。"
            ),
        },
        {
            "id": "02_setup",
            "tag": "STEP 01 · 环境与一键复现",
            "subtitle": "两种零门槛复现路径：GitHub Actions 云端一键运行（零显卡）或本地 Python 3.10+ 直接运行",
            "narration": (
                "第一步是准备环境。我们为你准备了两条零门槛复现路线。如果你电脑没有显卡，或者不想折腾本地依赖，强烈推荐路线A：直接打开我们的GitHub开源仓库，"
                "点击右上角Fork到自己账号下，进入Actions标签页，选中Stage3或Stage4流水线，点Run workflow，几分钟内就能在云端跑完并下载全部JSON报告和高清图表。"
                "如果你想在本地二次开发，按路线B执行四条命令：git clone克隆仓库，pip安装RDKit和scikit-learn等轻量核心包，然后运行python3 -m unittest，"
                "五项单元测试在零点零五秒内全部通过，就说明你的本地环境已经就绪。整个仓库结构非常清晰，src下按数据拉取、脲酶小分子和BabA表位分为三大模块，scripts下是开箱即用的执行脚本。"
            ),
        },
        {
            "id": "03_data_pitfalls",
            "tag": "STEP 02 · 数据拉取与三大避坑",
            "subtitle": "运行 fetch_stage2_datasets.py 自动拉取三大公开库，手把手拆解 ChEMBL / IEDB / PDB 三个致命数据坑",
            "narration": (
                "第二步是拉取并清洗公开数据，只需运行scripts下的fetch_stage2_datasets.py。但动手做科研，最值钱的往往是避坑经验，这里有三个新手最容易踩的致命坑。"
                "第一，ChEMBL数据库里，如果你按习惯去搜单蛋白CHEMBL5325，只能拿到48条记录，漏掉94%的数据！真正的主数据集是复合物编号CHEMBL3885651，有811条记录。"
                "同时千万不能把刀豆脲酶CHEMBL4161混进训练集，我们核实二者仅共享两个分子，跨物种混训会严重污染构效关系。"
                "第二，IEDB免疫表位库把不同菌株的记录拆开存放，只查种级NCBITaxon 210会丢掉一半以上数据；脚本里采用游标分页自动合并210、26695和J99三大菌株，完整拉出1552条实验记录。"
                "第三，下载PDB结构时，务必选用2026年9月新发布的1.95埃高分辨脲酶共晶9S33；而BabA抗体复合物7ZQT里混有结晶伴侣纳米抗体NB19，写代码解析时必须只保留C、D、G、H四条人源中和抗体链。"
            ),
        },
        {
            "id": "04_qsar_prep",
            "tag": "STEP 03 · 骨架划分与活性悬崖",
            "subtitle": "子赛道 A 实操：盐剥离标准化 → ECFP4+理化+9类金属螯合弹头 → Bemis-Murcko 骨架划分与悬崖检测",
            "narration": (
                "第三步进入子赛道A，构建脲酶小分子抑制剂基准。打开src/urease_qsar目录下的splits.py和features.py，标准处理分四步走。"
                "首先做分子清洗：用RDKit的GetMolFrags剥离盐离子保留最大片段，把IC50和Ki统一换算成pIC50，对同一分子的重复测定取中位数，527条精确记录去重得到384个唯一分子。"
                "第二步构造领域特征：除了2048维ECFP4指纹和11项理化性质，我们还用SMARTS专门编码了9类脲酶金属螯合弹头，比如异羟肟酸、磺胺、儿茶酚和苯并咪唑。"
                "第三步严防数据泄露：绝对不要只做随机划分，必须调用MurckoScaffold按分子母核做Bemis-Murcko骨架划分，测试集与训练集最大Tanimoto相似度会从0.70骤降到0.39，真正考验陌生骨架外推能力。"
                "第四步按MoleculeACE标准检测活性悬崖，只要两分子相似度大于等于0.70且活性差大于等于1个对数级就标为悬崖，全集共检出81对悬崖。比如CHEMBL4172924和CHEMBL4166733仅仅相差一个亚甲基碳原子，活性却暴差1300多倍！"
            ),
        },
        {
            "id": "05_urease_ablation",
            "tag": "STEP 04 · 6 模型消融与 SHAP 归因",
            "subtitle": "云端运行 stage3_pipeline.yml：对比 6 模型 5-Seed 表现、Y-Randomization 验真与 SHAP 特征解读",
            "narration": (
                "第四步，在GitHub Actions触发stage3_pipeline，或者本地运行run_stage3_urease_ablation.py，一键对比随机森林、LightGBM、岭回归、SVR、PyTorch残差MLP和二维图神经网络MPNN六类模型。"
                "跑完后怎么看这张图来指导科研决策？看左图，随机划分下LightGBM最优，RMSE为0.612，ROC-AUC达到0.928；但一换到陌生骨架划分，从头训练的二维图网络和MLP明显过拟合，R方跌破零，反而是随机森林保持最佳泛化排序。"
                "同时别忘了看Y-Randomization置乱检验，打乱标签后R方掉到负0.61，证明管线零泄露。这一步触发了我们的Go/No-Go决策门：在384分子的小样本量下，不要盲目加深二维图网络，必须转向三维物理对接。"
                "再看右图SHAP可解释性分析，排第一的特征居然是QED类药性，且高值呈负向贡献，这直接告诉我们下一步虚拟筛选的突破口：寻找高QED的非羟肟酸替代骨架，并结合CHEMBL612600里的24个整菌MIC重叠分子评估穿膜能力。"
            ),
        },
        {
            "id": "06_docking_howto",
            "tag": "STEP 05 · 9S33 双镍对接实操避坑",
            "subtitle": "子赛道 A 实操：保留 KCX219 氨甲酰赖氨酸 + Ni²⁺→Zn 替代映射 + RDKit ETKDGv3 从头构象对接",
            "narration": (
                "第五步是整套流程里最具工程含金量的环节：对双镍金属酶9S33做分子对接。很多人直接拿PDB丢进AutoDock Vina一定会报错或者算歪，按我们stage4a脚本的四步细节就能一次跑通。"
                "第一，提取9S33的B链蛋白时，活性位点桥联两个镍离子的氨甲酰化赖氨酸KCX219在PDB里是HETATM，必须把行首改成ATOM再喂给OpenBabel转PDBQT，否则会被当成杂原子删掉。"
                "第二，AutoDock Vina 1.2内置力场表里没有镍元素，直接写Ni会报Unknown atom type；标准做法是在晶体坐标处手动追加两行金属原子，将类型映射为二价过渡金属Zn并赋正二电荷，同时在报告中透明标注。"
                "第三，配体制备绝不能直接拿共晶三维坐标重对接，而是从SMILES出发，用RDKit的ETKDGv3生成全新三维构象、MMFF94力场优化，再经Meeko转成PDBQT，以FIA质心开20埃立方盒子对接。"
                "第四，自己写RMSD脚本时一定要注意，PDBQT里芳香碳的原子类型叫A而不是C，必须先把A、NA、OA、SA还原成标准元素符号再做匈牙利最小匹配。"
            ),
        },
        {
            "id": "07_docking_gate",
            "tag": "STEP 06 · 3.0 Å 金属配位门禁筛选",
            "subtitle": "如何诊断通用力场假阳性并用 min_ni_dist ≤ 3.0 Å 精准锁定高 QED 非羟肟酸与整菌强活苗头",
            "narration": (
                "第六步来看对接结果怎么解读和筛选。运行stage4a后你会看到一个非常反直觉的现象：共晶配体FIA重对接RMSD高达4.32埃，26个优先分子的纯Vina打分与实验pIC50相关性甚至是负0.15。"
                "千万别以为实验失败了，看左图横轴的配体到镍离子最短距离，真相一目了然：几乎所有弱活性分子虽然被Vina误打了负8点几的高分，但它们全卡在距双镍5.1到5.6埃的疏水外围，根本没碰到催化中心！"
                "而只要加上一条极其简单的物理门禁，筛选min_ni_dist小于等于3.0埃且QED大于0.60，左侧绿色催化区瞬间浮现出三个极佳的非羟肟酸苗头：CHEMBL5593736酶活pIC50高达6.27、类药性0.72；"
                "CHEMBL4286094不仅酶活优秀，整菌MIC更是低至1.96微摩尔；还有pIC50达到6.16的CHEMBL5184815。这就是“机器学习初筛加三维物理门禁”的威力。"
            ),
        },
        {
            "id": "08_baba_struct",
            "tag": "STEP 07 · BabA 阻断热区结构映射",
            "subtitle": "子赛道 B 实操：4ZH7 (Lewis b) ∩ 7ZQT (人源中和抗体 AbBA) 4.5 Å 接触计算与链纠错代码逻辑",
            "narration": (
                "第七步切换到子赛道B，做BabA抗逃逸表位设计。传统多表位疫苗教程往往只拿一条蛋白序列去网页乱打分，我们教你如何用真实晶体结构做精准功能锚定。"
                "打开src/baba_epitope/structural_patch.py，代码不依赖重型生物信息包，纯Python加NumPy即可运行。首先解析4ZH7，计算BabA与Lewis b血型糖链4.5埃内的重原子接触，定位出16个糖结合位点。"
                "接着解析7ZQT，关键纠错就在这几行代码：明确只选取C、D、G、H四条人源中和抗体AbBA链，剔除B、F两条伴侣纳米抗体NB19链。"
                "由于不同晶体结构来自不同菌株，残基编号有偏移，我们写了一个6-mer锚定对齐函数，把7ZQT和5F7K的接触残基全部映射到4ZH7坐标系。结果令人振奋：人源中和抗体AbBA的10个映射残基中，有9个直接与Lewis b位点重合，重合率高达90%！"
            ),
        },
        {
            "id": "09_baba_strains",
            "tag": "STEP 08 · 162 株临床多态性逃逸分析",
            "subtitle": "云端调用 NCBI Entrez 拉取 250 株临床 BabA，逐残基计算香农保守性与主等位频率，锁定逃逸热点",
            "narration": (
                "第八步，解决疫苗设计最头疼的免疫逃逸问题。因为UniProt只收录了16条BabA序列，样本太少，我们在stage4b脚本里直接调用NCBI Entrez接口，检索幽门螺杆菌BabA全长蛋白，"
                "自动分批拉取250条临床序列并与UniProt合并去重，最终成功把162株临床菌株比对到4ZH7框架上，逐残基计算香农保守性与等位基因分布。"
                "看下半部分柱状图，这9个核心阻断交集残基呈现出惊人的两极分化：G191以及V243、S244、Y245、T246在139到148株临床菌中100%绝对保守，一个突变都没有；"
                "而紧挨着的G242却是剧烈变异的逃逸热点，主等位频率只有42.3%，甘氨酸、组氨酸、精氨酸轮番替换。你亲手画出这张图后，就知道设计表位时必须精准避开242位！"
            ),
        },
        {
            "id": "10_baba_esm2",
            "tag": "STEP 09 · ESM-2 650M 与人蛋白脱靶筛查",
            "subtitle": "逐位 Mask 计算 ESM-2 650M 突变约束 + UniProt 人类蛋白组 7-mer 零命中筛查 + 多表位组装",
            "narration": (
                "第九步，引入蛋白语言大模型和安全性验证。在GitHub Actions云端加载6.5亿参数的ESM-2模型，对每个阻断残基做逐位掩码，用野生型对数概率减去其余19种突变氨基酸的平均对数概率，得到进化突变约束分。"
                "数值越高说明细菌越不敢在这里突变。结果显示糖结合位点平均约束达到正1.235，且与临床保守性互补。同时脚本自动把所有候选窗口切成7肽，调用UniProt人类已审核蛋白组API做精确检索，剔除任何可能引发自身免疫交叉反应的序列。"
                "看这张Pareto前沿图，横轴是162株临床保守性，纵轴是ESM-2 650M突变约束，绿色大圆点代表无化学不稳定基序且接触数最多。头号表位243到257恰好从V243起跳，精准避开G242逃逸位点，囊括四个绝对保守残基，ESM-2约束正1.33，人蛋白零脱靶！"
                "再搭配最高约束正1.59的184到198冠环，以及IEDB高证据UreB保守表位，用EAAAK和GPGPG连接子就能组装出协同多表位原型。"
            ),
        },
        {
            "id": "11_reproduce_extend",
            "tag": "STEP 10 · 一键出图与迁移到你的靶点",
            "subtitle": "运行 stage4_5_report_figures.yml 自动产出 4 张 300-DPI 图表，3 步即可把整套管线迁移到任意新课题",
            "narration": (
                "第十步是自动化汇总与举一反三。触发stage4_5_report_figures流水线，GitHub Actions会在两分钟内自动重算FIA重对接RMSD、渲染这4张300DPI发表级图表，并把完整Markdown实验报告自动提交回主分支。"
                "更重要的是，你可以用三步把这套开源框架迁移到自己的课题：第一步，修改configs下的default.yaml，换成你关心的ChEMBL靶点编号、PDB编号和物种Taxon编号；"
                "第二步，按你的靶点特点微调金属配位门禁或抗体复合物链编号；第三步，push到你自己的GitHub仓库，点一下Actions就能全云端跑出消融表、对接图、ESM-2逃逸图谱和实验报告。"
            ),
        },
        {
            "id": "12_outro",
            "tag": "总结与 Stage-5 进阶路线",
            "subtitle": "贝能达医养康研究院 · 欢迎 Fork / Star 仓库动手复现，Stage-5 预留 EGNN / 100 ns MD / Chai-1 扩展接口",
            "narration": (
                "总结一下，从数据避坑清洗、骨架划分与活性悬崖、9S33双镍对接门禁，到162株BabA逃逸图谱与ESM-2 650M抗逃逸设计，全部代码、脚本、工作流与实验报告均已在GitHub以MIT协议完全开源。"
                "我们在代码里也已经预留好了Stage5的EGNN三维口袋打分和DiscoTope、WALLE扩展接口，下一步接入单卡GPU即可推进百纳秒金属力场分子动力学和Chai-1复合物折叠。"
                "赶紧去仓库Fork一份亲手跑一遍吧，遇到任何复现问题欢迎在GitHub提Issue交流！感谢关注贝能达医养康研究院，我们下期见！"
            ),
        },
    ]

    total = len(slides)
    work.mkdir(parents=True, exist_ok=True)

    # --- Slide 1: Cover ---
    s = slides[0]
    img, draw = new_slide(1, total, s["tag"], s["subtitle"])
    draw.rounded_rectangle([110, 115, 650, 175], radius=10, fill=(22, 56, 78), outline=ACCENT, width=2)
    draw.text((138, 130), "贝能达医养康研究院 · AI4S 开源实战教程", font=font(24, "bold"), fill=ACCENT)
    draw_wrapped(draw, 110, 210, "手把手复现：幽门螺杆菌 AI4S 实验全流程\n（零本地显卡 · GitHub Actions 云端一键跑通）", font(54, "bold"), TEXT, 1700, line_gap=18)
    draw.line([(110, 392), (760, 392)], fill=ACCENT, width=5)
    draw.text((110, 420), "10 个实操步骤  ·  真实命令与避坑代码  ·  4 张 300-DPI 论文图表", font=font(32, "bold"), fill=AMBER)

    roadmap = [
        ("STEP 01–02", "环境与数据去坑", "Fork 云端一键跑 / 本地 5 秒单测\n避开 ChEMBL/IEDB/PDB 3 大坑", ACCENT),
        ("STEP 03–06", "Urease 双镍小分子", "384 分子 6 模型消融 + SHAP\n9S33 KCX219 + 3.0Å 金属门禁", AMBER),
        ("STEP 07–10", "BabA 抗逃逸表位", "7ZQT 链纠错 + 162 株逃逸图谱\nESM-2 650M + 3 步迁移新靶点", CORAL),
    ]
    for i, (st, tt, dd, col) in enumerate(roadmap):
        x = 110 + i * 575
        draw.rounded_rectangle([x, 520, x + 545, 835], radius=16, fill=CARD, outline=col, width=3)
        draw.text((x + 28, 548), st, font=font(24, "bold"), fill=col)
        draw.text((x + 28, 592), tt, font=font(32, "bold"), fill=TEXT)
        draw_wrapped(draw, x + 28, 656, dd, font(23), MUTED, 490, line_gap=14)
    draw.text((110, 882), "开源仓库（MIT）：https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s", font=font(25, "bold"), fill=ACCENT)
    img.save(work / f"{s['id']}.png")

    # --- Slide 2: Step 1 Setup ---
    s = slides[1]
    img, draw = new_slide(2, total, s["tag"], s["subtitle"])
    draw.text((64, 96), "STEP 01 · 两种零门槛复现路径与仓库代码结构", font=font(42, "bold"), fill=TEXT)

    draw_code_box(
        draw,
        (64, 175, 935, 515),
        "路线 A：零本地算力（GitHub Actions 免费云端运行，推荐）",
        "# 1. 打开仓库并点击右上角 Fork\n"
        "https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s\n\n"
        "# 2. 进入 Actions 页面，手动触发任意阶段流水线：\n"
        "gh workflow run stage3_pipeline.yml -f track=both\n"
        "gh workflow run stage4_pipeline.yml -f track=both\n"
        "gh workflow run stage4_5_report_figures.yml\n\n"
        "# 3. 一键下载云端 JSON / CSV / 300-DPI PNG 产物\n"
        "gh run download <RUN_ID> -D results/",
        ACCENT,
    )
    draw_code_box(
        draw,
        (64, 545, 935, 935),
        "路线 B：本地 Python 3.10+ 运行与冒烟验证",
        "git clone https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s.git\n"
        "cd hpylori-baba-urease-ai4s\n"
        "pip install requests numpy pandas scipy scikit-learn pyyaml rdkit\n\n"
        "# 0.05s 离线跑通全部 5 项单元测试\n"
        "python3 -m unittest discover -s tests -v\n\n"
        "# 轻量 API 核实 + Baseline 冒烟\n"
        "python3 scripts/run_data_audit.py\n"
        "python3 scripts/run_urease_baseline.py\n"
        "python3 scripts/run_epitope_pipeline.py",
        AMBER,
    )
    draw_code_box(
        draw,
        (975, 175, 1856, 935),
        "仓库核心模块导航（可直接按模块二次开发）",
        "hpylori-baba-urease-ai4s/\n"
        "├── configs/default.yaml              # 靶点 ID / PDB / 超参配置\n"
        "├── src/\n"
        "│   ├── data/\n"
        "│   │   ├── fetch_chembl.py           # ChEMBL REST 审计与分批拉取\n"
        "│   │   ├── fetch_pdb.py              # RCSB Search v2 元数据拉取\n"
        "│   │   └── fetch_iedb.py             # IEDB PostgREST 游标分页\n"
        "│   ├── urease_qsar/\n"
        "│   │   ├── splits.py                 # Bemis-Murcko 骨架 + 活性悬崖\n"
        "│   │   ├── features.py               # ECFP4 + 理化 + 9 弹头 + 图构建\n"
        "│   │   ├── stage2_eval.py            # 5-Seed 消融 + 9S33 口袋图\n"
        "│   │   └── interfaces.py             # Chemprop / 3D EGNN 扩展接口\n"
        "│   └── baba_epitope/\n"
        "│       ├── structural_patch.py       # 4ZH7/7ZQT/5F7K 交集 + 保守性\n"
        "│       └── scoring.py                # 胃酸 pH 电荷 + 缺陷 + 组装器\n"
        "├── scripts/\n"
        "│   ├── fetch_stage2_datasets.py      # 全量数据拉取（一键固化）\n"
        "│   ├── run_stage3_urease_ablation.py # 6 模型消融 + SHAP + MIC\n"
        "│   ├── run_stage4a_urease_docking.py # 9S33 Vina 双镍对接\n"
        "│   ├── run_stage4b_baba_ncbi_esm650m.py # 162 株 + ESM-2 650M\n"
        "│   └── run_stage4_5_figures_and_report.py # 4 张图 + 总报告\n"
        "└── .github/workflows/                # 全部云端自动化 YAML",
        GREEN,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 3: Step 2 Data Pitfalls ---
    s = slides[2]
    img, draw = new_slide(3, total, s["tag"], s["subtitle"])
    draw.text((64, 96), "STEP 02 · 全量数据拉取与科研新手必避的 3 个致命坑", font=font(42, "bold"), fill=TEXT)
    draw_code_box(draw, (64, 172, 1856, 290), "执行命令（~60 秒自动固化 384 分子 + 1,552 条 IEDB + 5 个 PDB + UniProt BabA）", "python3 scripts/fetch_stage2_datasets.py", ACCENT)

    pitfalls = [
        (
            "避坑 1 · ChEMBL 靶点与跨物种污染",
            CORAL,
            "× 常见错误：只查单蛋白 CHEMBL5325（仅 48 条），直接漏掉 94% 数据！或把刀豆 CHEMBL4161 混进训练。\n\n"
            "✓ 正确做法：主库选复合物 CHEMBL3885651（811 条：617 IC50, 29 Ki），合并 5325 后去重得 384 唯一分子；严格隔离刀豆（仅 2 分子重叠）。",
        ),
        (
            "避坑 2 · IEDB 菌株分散与查询超时",
            AMBER,
            "× 常见错误：只查种级 NCBITaxon:210，或在 PostgREST 用未索引 ilike 触发 25 秒读超时。\n\n"
            "✓ 正确做法：用索引字段 eq. 配合游标分页（bcell_id=gt.{last_id}），合并 210 + 26695 (85962) + J99 (85963)，一次拉全 1,552 条记录 → 253 阳性线性表位。",
        ),
        (
            "避坑 3 · PDB 版本滞后与抗体链混淆",
            ACCENT,
            "× 常见错误：仍用 2001 年 3.0 Å 老结构 1E9Y；直接把 7ZQT 所有非 BabA 链当人源中和抗体。\n\n"
            "✓ 正确做法：Urease 换 2026-09 新发 1.95 Å 共晶 9S33；检查 7ZQT COMPND 剔除伴侣纳米抗体 NB19（B/F 链），仅保留人源 AbBA（C/D/G/H 链）。",
        ),
    ]
    for i, (pt, col, body) in enumerate(pitfalls):
        x = 64 + i * 604
        draw.rounded_rectangle([x, 320, x + 576, 935], radius=16, fill=CARD, outline=col, width=3)
        draw.rectangle([x, 320, x + 576, 334], fill=col)
        draw_wrapped(draw, x + 26, 358, pt, font(27, "bold"), col, 524, line_gap=8)
        draw_wrapped(draw, x + 26, 448, body, font(23), TEXT, 524, line_gap=14)
    img.save(work / f"{s['id']}.png")

    # --- Slide 4: Step 3 QSAR Prep ---
    s = slides[3]
    img, draw = new_slide(4, total, s["tag"], s["subtitle"])
    draw.text((64, 96), "STEP 03 · 分子标准化、骨架划分与活性悬崖检测（代码拆解）", font=font(42, "bold"), fill=TEXT)

    draw_code_box(
        draw,
        (64, 175, 960, 935),
        "核心实现：src/urease_qsar/splits.py & features.py",
        "# 1. 盐剥离 + 单位统一 pIC50 + 重复测定取中位数 (527 -> 384)\n"
        "df = standardize_pactivity(raw_df)\n\n"
        "# 2. 领域特征：2048-bit ECFP4 + 11 理化 + 9 类金属螯合弹头 SMARTS\n"
        "UREASE_WARHEAD_SMARTS = {\n"
        "  'hydroxamic_acid': '[CX3](=O)[NX3H1][OX2H1]',  # n=116, 60.3% 活\n"
        "  'sulfonamide':     '[SX4](=O)(=O)[NX3]',       # n=13,  69.2% 活\n"
        "  'catechol':        'c1c(O)c(O)ccc1',           # n=56,  16.1% 活\n"
        "}\n"
        "X_fp, X_phys, fps, names = featurize_morgan_plus_physchem(smiles)\n\n"
        "# 3. Bemis-Murcko 骨架划分 (严防近邻泄露)\n"
        "tr, va, te = scaffold_split(smiles, val_size=0.1, test_size=0.2)\n\n"
        "# 4. MoleculeACE 风格活性悬崖检测\n"
        "cliff_mask, pairs = detect_activity_cliffs(\n"
        "    smiles, y, tanimoto_threshold=0.70, delta_pactivity=1.0\n"
        ")\n"
        "# 运行命令：python3 scripts/run_stage2_urease.py",
        ACCENT,
    )

    # Right explanation cards
    draw.rounded_rectangle([996, 175, 1856, 435], radius=16, fill=CARD, outline=AMBER, width=2)
    draw.text((1026, 200), "为什么要同时检查 Random vs Scaffold？", font=font(28, "bold"), fill=AMBER)
    draw_wrapped(
        draw,
        1026,
        252,
        "• Random 划分：测试集到训练集平均最大相似度 = 0.6998（大量同系物记忆，虚高 R²）\n"
        "• Scaffold 划分：最大相似度骤降至 0.3935（真正检验陌生骨架外推）\n"
        "• Y-Randomization 置乱：打乱 y_train 后 R² = -0.6111，确认零泄露",
        font(22),
        TEXT,
        800,
        line_gap=12,
    )

    draw.rounded_rectangle([996, 465, 1856, 725], radius=16, fill=CARD, outline=CORAL, width=2)
    draw.text((1026, 490), "全集检出 76 个悬崖分子 / 81 对活性悬崖（近 20%）", font=font(28, "bold"), fill=CORAL)
    draw_wrapped(
        draw,
        1026,
        542,
        "头号悬崖对（金属配位链长悬崖，Tanimoto = 0.714，同骨架）：\n"
        "• CHEMBL4172924：O=C(CCNc1ccc(Cl)cc1Cl)NO → pIC50 = 7.30\n"
        "• CHEMBL4166733：O=C(CNc1ccc(Cl)cc1Cl)NO  → pIC50 = 4.18\n"
        "仅差 1 个 -CH2- 碳原子，活性相差 3.12 对数级（>1,300 倍）！",
        font(22),
        TEXT,
        800,
        line_gap=12,
    )

    draw.rounded_rectangle([996, 755, 1856, 935], radius=16, fill=CARD, outline=GREEN, width=2)
    draw.text((1026, 780), "自动提取 9S33（1.95 Å）3D 双镍口袋图", font=font(26, "bold"), fill=GREEN)
    draw_wrapped(
        draw,
        1026,
        826,
        "双 Ni²⁺ 间距 3.49 Å，自动捕获 KCX219.OQ1/OQ2 + HIS136/138/248/274 + ASP362 配位壳层，输出 199 节点 / 2,784 边 PocketComplexGraph。",
        font(21),
        TEXT,
        800,
        line_gap=10,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 5: Step 4 Ablation + Fig 1 ---
    s = slides[4]
    img, draw = new_slide(5, total, s["tag"], s["subtitle"])
    draw.text((64, 96), "STEP 04 · 6 模型 5-Seed 消融、SHAP 解读与 Go/No-Go 决策", font=font(42, "bold"), fill=TEXT)
    paste_figure(img, draw, ROOT / "figures" / "fig1_urease_ablation.png", (64, 170, 1856, 705))
    draw_code_box(
        draw,
        (64, 730, 880, 940),
        "一键云端/本地运行命令",
        "# 云端 GitHub Actions（自动装 LightGBM/SHAP/PyTorch）\n"
        "gh workflow run stage3_pipeline.yml -f track=stage3a_urease\n"
        "# 或本地：python3 scripts/run_stage3_urease_ablation.py",
        ACCENT,
    )
    draw.rounded_rectangle([910, 730, 1856, 940], radius=14, fill=CARD, outline=AMBER, width=2)
    draw.text((936, 748), "实验结论 → 如何指导下一步（Go/No-Go 门禁）", font=font(24, "bold"), fill=AMBER)
    draw_wrapped(
        draw,
        936,
        788,
        "1. 384 小样本下 2D MPNN/ResMLP 在 Scaffold 划分过拟合（R²<0），输给 RF（Spearman 0.542）→ 停止堆 2D GNN，转向 9S33 3D 物理对接！\n"
        "2. SHAP 头号因子 QED 呈负向贡献（-0.154）→ 明确锁定“高 QED 非羟肟酸 + 24 个整菌 MIC 重叠分子”进入对接。",
        font(21),
        TEXT,
        895,
        line_gap=10,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 6: Step 5 9S33 Docking How-To ---
    s = slides[5]
    img, draw = new_slide(6, total, s["tag"], s["subtitle"])
    draw.text((64, 96), "STEP 05 · 9S33 双镍受体制备与 Vina 对接 4 个关键代码细节", font=font(42, "bold"), fill=TEXT)

    draw_code_box(
        draw,
        (64, 175, 1140, 935),
        "scripts/run_stage4a_urease_docking.py 核心实操代码",
        "# 细节 1：把桥联双镍的 KCX219 从 HETATM 改为 ATOM，防止 obabel 丢弃\n"
        "elif rec == 'HETATM' and resname == 'KCX':\n"
        "    prot_lines.append('ATOM  ' + line[6:])\n\n"
        "# 细节 2：OpenBabel 刚性受体加极性氢并赋 Gasteiger 电荷\n"
        "obabel receptor_9s33_B.pdb -O receptor_9s33_B.pdbqt \\\n"
        "       -xr -xh --partialcharge gasteiger\n\n"
        "# 细节 3：Vina 1.2 不含 Ni 原子表 -> 在晶体坐标追加 Zn (+2.0) 替代类型\n"
        "HETATM90001 NI  NI B 901  -124.22  227.38  221.30 1.00 0.00 +2.000 Zn\n\n"
        "# 细节 4：从 SMILES 用 ETKDGv3+MMFF94 从头生成配体（零坐标泄露）\n"
        "AllChem.EmbedMolecule(mol, AllChem.ETKDGv3())\n"
        "AllChem.MMFFOptimizeMolecule(mol, maxIters=300)\n"
        "# Meeko 转 PDBQT，以 FIA 质心开 20x20x20 A 盒子对接\n"
        "v = Vina(sf_name='vina', seed=42)\n"
        "v.compute_vina_maps(center=box_center, box_size=[20, 20, 20])\n"
        "v.dock(exhaustiveness=16, n_poses=9)\n\n"
        "# 细节 5：算重对接 RMSD 时必须把 PDBQT 芳香碳 A -> C 映射还原！\n"
        "ad_to_elem = {'A':'C', 'NA':'N', 'OA':'O', 'SA':'S', 'HD':'H'}",
        ACCENT,
    )

    steps_r = [
        ("为什么不能直接用晶体配体坐标？", CORAL, "直接用晶体 3D 构象重对接属于信息泄露；必须从 2D SMILES 用 ETKDGv3 从头折叠，才能真实检验构象搜索能力。"),
        ("为什么 Vina 需要 Ni²⁺ → Zn 替代？", AMBER, "AutoDock Vina 内置原子类型含 Zn/Fe/Mg/Mn/Ca 而不含 Ni，用二价 Zn 保留静电与空间配位并在报告透明说明。"),
        ("一键云端跑通全套 9S33 对接", GREEN, "gh workflow run stage4_pipeline.yml -f track=stage4a_docking\n约 10 分钟在免费 ubuntu-latest 跑完 FIA 重对接 + 26 个优先分子批量对接。"),
    ]
    for i, (rt, col, rb) in enumerate(steps_r):
        y = 175 + i * 260
        draw.rounded_rectangle([1175, y, 1856, y + 235], radius=16, fill=CARD, outline=col, width=2)
        draw.text((1205, y + 24), rt, font=font(25, "bold"), fill=col)
        draw_wrapped(draw, 1205, y + 74, rb, font(21), TEXT, 625, line_gap=12)
    img.save(work / f"{s['id']}.png")

    # --- Slide 7: Step 6 Docking Gate + Fig 2 ---
    s = slides[6]
    img, draw = new_slide(7, total, s["tag"], s["subtitle"])
    draw.text((64, 96), "STEP 06 · 诊断 Vina 假阳性与 3.0 Å 金属配位门禁筛选结果", font=font(42, "bold"), fill=TEXT)
    paste_figure(img, draw, ROOT / "figures" / "fig2_urease_cliffs_vina_ni.png", (64, 170, 1856, 705))

    cards7 = [
        ("1. 反直觉物理诊断", CORAL, "FIA 重对接 RMSD = 4.32 Å；纯 Vina 打分 Spearman = -0.15（弱分子卡在 5.1–5.6 Å 疏水外围却拿 -8.7 假高分）。"),
        ("2. 实操过滤规则", ACCENT, "df[(df['min_ni_dist_A'] <= 3.0) & (df['qed'] >= 0.60)]\n一条物理门禁直接剔除 80%+ 外围疏水假阳性。"),
        ("3. 锁定 3 个非羟肟酸优先苗头", AMBER, "• CHEMBL5593736：pIC50 6.27, QED 0.72, Ni 2.50 Å\n• CHEMBL4286094：整菌 MIC 1.96 µM, Ni 2.66 Å\n• CHEMBL5184815：pIC50 6.16, QED 0.60, Ni 2.86 Å"),
    ]
    for i, (ct, col, cb) in enumerate(cards7):
        x = 64 + i * 604
        draw.rounded_rectangle([x, 730, x + 576, 940], radius=14, fill=CARD, outline=col, width=2)
        draw.text((x + 22, 748), ct, font=font(23, "bold"), fill=col)
        draw_wrapped(draw, x + 22, 786, cb, font(20), TEXT, 532, line_gap=8)
    img.save(work / f"{s['id']}.png")

    # --- Slide 8: Step 7 BabA Structural Patch ---
    s = slides[7]
    img, draw = new_slide(8, total, s["tag"], s["subtitle"])
    draw.text((64, 96), "STEP 07 · BabA 三结构阻断交集映射与 7ZQT 链纠错实操", font=font(42, "bold"), fill=TEXT)

    draw_code_box(
        draw,
        (64, 175, 1110, 935),
        "src/baba_epitope/structural_patch.py 核心代码逻辑（零重型依赖）",
        "# 1. 解析 4ZH7 (BabA + Lewis b 糖链) 计算 4.5 A 重原子接触 -> 16 残基\n"
        "c_4zh7, g_4zh7 = parse_pdb_chains(struct_dir / '4ZH7.pdb')\n"
        "leb_res = find_interface_residues(c_4zh7['A'], gly_coords, cutoff_A=4.5)\n\n"
        "# 2. 关键排坑：核查 7ZQT.pdb COMPND 记录！\n"
        "#   Chain A, E -> BabA\n"
        "#   Chain B, F -> NANOBODY NB19 (结晶伴侣，必须剔除！)\n"
        "#   Chain C, D, G, H -> HUMAN IGG ANTIBODY ABBA (真正中和抗体！)\n"
        "human_ab_chains = [c for c in ('C','D','G','H') if c in c_7zqt]\n"
        "ab_res_7zqt = find_interface_residues(c_7zqt['A'], ab_coords, 4.5)\n\n"
        "# 3. 6-mer 锚定对齐跨菌株残基编号，求 Lewis b ∩ AbBA 交集\n"
        "map_7zqt = _align_index_map(seq_4zh7, seq_7zqt, k=6)\n"
        "overlap = sorted(leb_res_4zh7 & ab_mapped_4zh7)\n"
        "# 实测输出：[191, 231, 233, 234, 242, 243, 244, 245, 246] (9/10 = 90%!)\n\n"
        "# 运行命令：python3 scripts/run_stage2_baba_epitope.py",
        AMBER,
    )

    draw.rounded_rectangle([1145, 175, 1856, 540], radius=16, fill=CARD, outline=ACCENT, width=3)
    draw.text((1175, 204), "为什么比传统“纯序列疫苗打分”强？", font=font(27, "bold"), fill=ACCENT)
    draw_wrapped(
        draw,
        1175,
        258,
        "• 传统套路只挑抗原性高分片段，但诱导的抗体未必能挡住细菌黏附。\n\n"
        "• 我们的结构交集实测：5F7K 纳米抗体 Nb-ER19 结合在远端茎干区（与 Lewis b 0% 重合），而 7ZQT 人源中和抗体 AbBA 与 Lewis b 结合面 90% 重合（9/10 残基）！\n\n"
        "• 精准锚定这 9 个残基，直接对齐 2026 年 Science Translational Medicine 的黏附阻断机制。",
        font(22),
        TEXT,
        650,
        line_gap=12,
    )

    draw.rounded_rectangle([1145, 570, 1856, 935], radius=16, fill=CARD, outline=CORAL, width=2)
    draw.text((1175, 598), "同步融合 IEDB 1,552 条实验表位", font=font(27, "bold"), fill=CORAL)
    draw_wrapped(
        draw,
        1175,
        650,
        "• 由于 IEDB 全局检索 BabA = 0 条，必须用上述结构法从头挖掘 BabA 阻断表位；\n\n"
        "• 同时直接复用 IEDB 高实验证据 UreB / UreA 表位（如 SIKEDVQF 8 次阳性、IEAGAIGFKIHEDWG 9 次阳性、SVELIDIGGNRRIFGFNALVD 18 次阳性），形成“阻断黏附 + 抑制产氨”双靶点协同疫苗。",
        font(22),
        TEXT,
        650,
        line_gap=12,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 9: Step 8 Clinical Strains + Fig 3 ---
    s = slides[8]
    img, draw = new_slide(9, total, s["tag"], s["subtitle"])
    draw.text((64, 96), "STEP 08 · 拉取 162 株临床 BabA 定位免疫逃逸热点（NCBI API）", font=font(42, "bold"), fill=TEXT)
    paste_figure(img, draw, ROOT / "figures" / "fig3_baba_clinical_escape_map.png", (64, 170, 1260, 940))

    draw_code_box(
        draw,
        (1290, 170, 1856, 520),
        "NCBI Entrez 自动化拉取（stage4b）",
        "# 云端一键触发（含 ESM-2 650M）\n"
        "gh workflow run stage4_pipeline.yml \\\n"
        "  -f track=stage4b_baba_650m\n\n"
        "# 核心检索式（3,204 条可用，拉 250）：\n"
        '"Helicobacter pylori"[Organism]\n'
        'AND ("BabA" OR "blood group\n'
        '     antigen-binding adhesin")\n'
        'AND 600:850[SLEN]\n\n'
        "# 合并 UniProt -> 211 唯一 -> 162 比对",
        ACCENT,
    )
    draw.rounded_rectangle([1290, 548, 1856, 940], radius=16, fill=CARD, outline=CORAL, width=2)
    draw.text((1318, 572), "如何读图做表位窗口决策？", font=font(26, "bold"), fill=CORAL)
    draw_wrapped(
        draw,
        1318,
        618,
        "• 全长平均保守性 0.941，但 7ZQT 抗体接触面降至 0.849（免疫选择压）。\n\n"
        "• 5 个 100% 绝对保守锚点：\n"
        "  G191 (148/148)\n"
        "  V243-S244-Y245-T246 (139–148 株全保守)\n\n"
        "• 致命逃逸位点 G242：\n"
        "  仅 42.3%（G:55, H:45, R:19）\n"
        "  → 窗口切分必须精准避开 242 位！",
        font(21),
        TEXT,
        515,
        line_gap=10,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 10: Step 9 ESM-2 650M + Fig 4 ---
    s = slides[9]
    img, draw = new_slide(10, total, s["tag"], s["subtitle"])
    draw.text((64, 96), "STEP 09 · ESM-2 650M 突变约束、人蛋白脱靶筛查与表位组装", font=font(42, "bold"), fill=TEXT)
    paste_figure(img, draw, ROOT / "figures" / "fig4_baba_pareto_antiescape.png", (64, 170, 1180, 940))

    draw_code_box(
        draw,
        (1210, 170, 1856, 540),
        "ESM-2 650M + 人蛋白 7-mer 脱靶代码要点",
        "# 1. ESM-2 650M 逐位掩码进化约束\n"
        "model = AutoModelForMaskedLM.from_pretrained(\n"
        "    'facebook/esm2_t33_650M_UR50D')\n"
        "masked[0, tok_idx] = tokenizer.mask_token_id\n"
        "constraint = wt_logp - mean(mutant_19_logp)\n\n"
        "# 2. 人蛋白组（reviewed:true）精确 7-mer 筛查\n"
        "query = '(organism_id:9606) AND (reviewed:true)'\n"
        "        f' AND (seq:{kmer7})'\n"
        "# Top 候选全部 0 命中（safety_pass=True）",
        AMBER,
    )
    draw.rounded_rectangle([1210, 566, 1856, 940], radius=16, fill=CARD, outline=GREEN, width=2)
    draw.text((1238, 590), "最终优选协同多表位原型", font=font(26, "bold"), fill=GREEN)
    draw_wrapped(
        draw,
        1238,
        636,
        "• BabA #1（243–257）：VSYTEITNKLEGVPD\n"
        "  精准避开 G242、含 V243-T246 全保守核心、ESM-2 +1.33、零化学缺陷、人蛋白安全\n\n"
        "• BabA #3（184–198）：TYTYTCSGDGNNNCS\n"
        "  最高 ESM-2 650M 约束（+1.592）、6 个 Le^b 接触、含绝对保守 G191\n\n"
        "• 联用 UreB 保守表位（SIKEDVQF 等），用 EAAAK / GPGPG 连接子组装。",
        font(21),
        TEXT,
        595,
        line_gap=10,
    )
    img.save(work / f"{s['id']}.png")

    # --- Slide 11: Step 10 Repro + Extend ---
    s = slides[10]
    img, draw = new_slide(11, total, s["tag"], s["subtitle"])
    draw.text((64, 96), "STEP 10 · 一键出图回写仓库 & 3 步迁移到你自己的新靶点", font=font(42, "bold"), fill=TEXT)

    draw_code_box(
        draw,
        (64, 175, 1856, 365),
        "一键云端生成 4 张 300-DPI 发表级图表与 STAGE3_4_REPORT.md（约 90 秒）",
        "gh workflow run stage4_5_report_figures.yml\n"
        "# 云端自动完成：FIA RMSD 精确复核 -> 渲染 fig1~fig4.png -> 写入 STAGE3_4_REPORT.md -> git push 回 main 分支",
        ACCENT,
    )

    migrate = [
        (
            "迁移第 1 步 · 改配置",
            ACCENT,
            "打开 configs/default.yaml：\n"
            "• 替换 ChEMBL Target ID\n"
            "• 替换 RCSB PDB 编号\n"
            "• 替换 IEDB NCBITaxon ID\n"
            "• 按需更新弹头 SMARTS 列表",
        ),
        (
            "迁移第 2 步 · 改物理门禁",
            AMBER,
            "按你的靶点机制微调：\n"
            "• 金属酶/共价抑制剂：修改配位原子距离阈值（如 Zn/Fe/Cys 距离）\n"
            "• 抗原/抗体表位：修改 PDB 抗体链 ID 与 NCBI 临床株检索词",
        ),
        (
            "迁移第 3 步 · 云端一键跑",
            CORAL,
            "git push 到你自己的 GitHub：\n"
            "• 自动跑 CI 单元测试\n"
            "• 点 Actions 依次运行 Stage-3 / Stage-4 / Stage-4.5\n"
            "• 15 分钟内产出整套可投稿图表与基线报告！",
        ),
    ]
    for i, (mt, col, mb) in enumerate(migrate):
        x = 64 + i * 604
        draw.rounded_rectangle([x, 398, x + 576, 935], radius=16, fill=CARD, outline=col, width=3)
        draw.text((x + 28, 430), mt, font=font(30, "bold"), fill=col)
        draw_wrapped(draw, x + 28, 496, mb, font(24), TEXT, 520, line_gap=16)
    img.save(work / f"{s['id']}.png")

    # --- Slide 12: Outro ---
    s = slides[11]
    img, draw = new_slide(12, total, s["tag"], s["subtitle"])
    draw.text((64, 100), "总结与 Stage-5 进阶扩展（欢迎 Fork 亲手复现）", font=font(44, "bold"), fill=TEXT)

    draw.rounded_rectangle([64, 195, 935, 760], radius=18, fill=CARD, outline=ACCENT, width=3)
    draw.text((96, 228), "已预留 Stage-5 GPU 扩展接口", font=font(32, "bold"), fill=ACCENT)
    draw_wrapped(
        draw,
        96,
        296,
        "• src/urease_qsar/interfaces.py：\n"
        "  已定义 PocketComplexGraph 与 EGNNPocketScorer 接口，直接对接 9S33 199 节点双镍口袋图\n\n"
        "• src/baba_epitope/interfaces.py：\n"
        "  已预留 PLMEscapePredictor、DiscoTope-3.0 与 AsEP/WALLE 抗体特异接口\n\n"
        "• Stage-5 计划：MCPB.py 100 ns 双镍显式水 MD + Chai-1/AF3 多表位折叠与胃酸 pH 2/5/7 稳定性验证",
        font(23),
        TEXT,
        800,
        line_gap=13,
    )

    draw.rounded_rectangle([985, 195, 1856, 760], radius=18, fill=CARD, outline=AMBER, width=3)
    draw.text((1017, 228), "立即动手复现与交流", font=font(32, "bold"), fill=AMBER)
    draw_wrapped(
        draw,
        1017,
        296,
        "1. 全部代码、数据清洗脚本、工作流 YAML、4 张高清图表与研究报告均已 MIT 协议开源\n\n"
        "2. 无需高配电脑，Fork 后在 GitHub Actions 即可免费复现 Stage-3 / Stage-4 / Stage-4.5 全流程\n\n"
        "3. 欢迎在仓库 Star、Fork 并提交 Issue 讨论 AI4S 药物发现与计算免疫学实践！",
        font(24),
        TEXT,
        800,
        line_gap=16,
    )

    draw.rounded_rectangle([64, 795, 1856, 936], radius=16, fill=(18, 45, 72), outline=ACCENT, width=2)
    draw.text((104, 822), "贝能达医养康研究院  ·  AI4S 药物发现与计算免疫学", font=font(30, "bold"), fill=ACCENT)
    draw.text((104, 872), "GitHub 开源仓库：https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s", font=font(25), fill=TEXT)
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
    out_mp4 = video_dir / "hpylori_direction4_tutorial_hands_on.mp4"

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        print("[1/3] Rendering 12 Full-HD 1080p hands-on tutorial slides...")
        slides = build_tutorial_slides(work)

        print("[2/3] Synthesizing detailed Chinese neural voiceover...")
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

        print("[3/3] Concatenating 12 segments into final Full-HD tutorial MP4...")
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
    (video_dir / "tutorial_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Tutorial video generated: {out_mp4} ({size_mb} MB, {total_dur:.1f}s)")


if __name__ == "__main__":
    main()
