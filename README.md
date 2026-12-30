# H. pylori Direction 4: BabA Adhesin / Urease AI4S End-to-End Pipeline

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
![Organization](https://img.shields.io/badge/Organization-%E8%B4%9D%E8%83%BD%E8%BE%BE%E5%8C%BB%E5%85%BB%E5%BA%B7%E7%A0%94%E7%A9%B6%E9%99%A2-C8102E)
![Stages](https://img.shields.io/badge/Pipeline-Stage%201--7%20Complete-C8102E)

> **研究机构**：**贝能达医养康研究院** (Beinengda Institute of Medicine, Health & Wellness Research)

针对**幽门螺杆菌（*Helicobacter pylori*）方向 4**的全流程、云端可复现开源 AI4S 计算研究平台，覆盖两条正交赛道：
1. **子赛道 A**：靶向双镍金属酶 **Urease（脲酶，2026-09 1.95 Å 新共晶 `9S33`）** 的清洁非羟肟酸小分子抑制剂发现（QSAR 骨架/活性悬崖证伪 + 双镍物理门控重打分 + ADMET/整菌 MIC 转化 + 全量 71 分子 3D `NiAwareEGNN` 实训与 2D+3D 混合集成）；
2. **子赛道 B**：靶向血型抗原结合黏附素 **BabA / UreB** 的临床抗逃逸多表位疫苗计算设计（`4ZH7`/`7ZQT`/`5F7K` 链级结构映射 + 162 株临床逃逸图谱 + `ESM-2 650M` 突变约束 + 双株 3D RSA + 实时东亚 HLA-I/II 贪心覆盖优化 + 原核密码子优化与去尿苷人源 mRNA 蓝图）。

---

## 核心论文终稿与科研报告

| 文档类型 | 链接 | 核心内容 |
| :--- | :--- | :--- |
| **英文论文终稿（JCIM / BiB 格式）** | [PAPER_DRAFT.md](./PAPER_DRAFT.md) | 完整整合 Stage 1–7 全部计算成果与 9 张 300-DPI 图表索引 |
| **中文科研报告与论文终稿** | [PAPER_DRAFT_ZH.md](./PAPER_DRAFT_ZH.md) | 学术规范中文终稿，内嵌全套 `fig1`–`fig9` 白红学术风图表 |
| **研究方案与 SOTA 调研** | [RESEARCH_PLAN.md](./RESEARCH_PLAN.md) | 子赛道性价比对比、无湿实验计算验证闭环与算力评估 |
| **Stage-2 全量数据与结构映射报告** | [STAGE2_REPORT.md](./STAGE2_REPORT.md) | 384 唯一 Urease 分子、1,552 条 IEDB 表位、`9S33` 口袋图与 `7ZQT` 纠错 |
| **Stage-3 & 4 云端综合报告** | [STAGE3_4_REPORT.md](./STAGE3_4_REPORT.md) | 6 模型消融、SHAP、162 株临床逃逸图谱与 `ESM-2 650M`（`fig1`–`fig4`） |
| **Stage-5 云端进阶报告** | [STAGE5_REPORT.md](./STAGE5_REPORT.md) | SE(3) EGNN、Ni²⁺ 重打分、ADMET/MIC、双株 RSA 与实时 HLA（`fig5`–`fig6`） |
| **Stage-6 定向优化报告** | [STAGE6_REPORT.md](./STAGE6_REPORT.md) | 东亚 `HLA-DRB1` 贪心补强 `46.3% → 75.1%`（8/8 全覆盖，`fig7`） |
| **Stage-7 终局计算报告** | [STAGE7_REPORT.md](./STAGE7_REPORT.md) | 全量 71 清洁分子 `9S33` 对接 + 3D EGNN 5-Fold CV + 密码子/去尿苷 mRNA（`fig8`–`fig9`） |
| **单卡 GPU 延伸 Notebook** | [stage5_gpu_openmm_md_chai1.ipynb](./notebooks/stage5_gpu_openmm_md_chai1.ipynb) | OpenMM 100 ns MCPB.py 双镍 MD 与 ESMFold/Chai-1 三维折叠交接脚本 |

---

## 全系列科研视频（GitHub Releases 直接下载）

| 版本 | 视频主题 | Release 链接与核心资产 |
| :--- | :--- | :--- |
| **`v0.7.0` (Latest)** | **完整科研实录视频（Stage 1–7 全景复盘，1080p 白红学术风）** | [v0.7.0-full-journey-video](https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s/releases/tag/v0.7.0-full-journey-video) · `hpylori_direction4_full_journey_v070.mp4` + 16:9 / 3:4 封面 |
| **`v0.6.0`** | **科研方法论与算法架构演进深度复盘（方法→问题→现象→推导→优化）** | [v0.6.0-research-deep-dive](https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s/releases/tag/v0.6.0-research-deep-dive) · `hpylori_direction4_research_deep_dive.mp4` + 双封面 |
| **`v0.5.0`** | **手把手复现实战教程（12 页 1080p，含完整命令与代码避坑）** | [v0.5.0-hands-on-tutorial](https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s/releases/tag/v0.5.0-hands-on-tutorial) · `hpylori_direction4_tutorial_hands_on.mp4` |
| **`v0.4.5`** | **项目简介视频（8 页精简版，4 分 29 秒）** | [v0.4.5-intro-video](https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s/releases/tag/v0.4.5-intro-video) · `hpylori_direction4_intro.mp4` + 双封面 |

---

## Stage 1–7 全景计算里程碑

| 阶段 | 核心计算任务 | 关键量化指标与科学发现 | 云端流水线 / 图表 |
| :---: | :--- | :--- | :--- |
| **Stage 1** | 三大公共库实时 API 审计与防踩坑基准 | 核实 `CHEMBL3885651` (811 条) vs `CHEMBL5325` (48 条) 与 `CHEMBL4161` 跨物种隔离；IEDB BabA 亲本抗原为 **0 条** | `scripts/run_data_audit.py` |
| **Stage 2** | 全量数据固化、`9S33` 双镍图与 `7ZQT` 链级纠错 | 固化 **384 唯一 Urease 分子**（81 对活性悬崖）、**1,552 条 IEDB 表位**；`9S33` 双镍间距 `3.490 Å`（199 节点/2,784 边）；剔除 `7ZQT` 伴侣 `NB19` 后 `AbBA` 与 `4ZH7` Lewis b 重合 **90% (9/10)** | `scripts/fetch_stage2_datasets.py` |
| **Stage 3** | 6 模型 5-Seed 消融 + SHAP + BabA 初期抗逃逸 | Scaffold 5-Seed 下 `RF_ECFP4_Phys`（Spearman `0.542`, AUC `0.768`）击败过拟合的 `MPNN_2D` ($R^2=-0.186$)；SHAP 揭示 `QED` 头号负向驱动 (`-0.154`) | [stage3](./.github/workflows/stage3_pipeline.yml) · `fig1` |
| **Stage 4** | `9S33` 共晶对接门禁 + 162 株临床逃逸 + `ESM-2 650M` | 原始 Vina 失效（Spearman `-0.152`, AUC `0.339`）；162 株临床序列定位 `G191`/`V243–T246` **100% 保守**、`G242` **42.3% 逃逸热点**；`ESM-2 650M` 锁定 `243–257` & `184–198` | [stage4](./.github/workflows/stage4_pipeline.yml) · [stage4.5](./.github/workflows/stage4_5_report_figures.yml) · `fig2`–`fig4` |
| **Stage 5** | SE(3) EGNN + Ni²⁺ 重打分 + ADMET/MIC + 双株 RSA + 实时 HLA | 物理 Ni²⁺ 重打分跃升至 Spearman **`+0.421`** / AUC **`0.770`**（纯 $-d_{\text{Ni}}$ AUC `0.855`）；酶活→MIC Spearman **`1.000`**；**0/116** 羟肟酸入 `Tier-1`（71 清洁分子）；东亚 HLA-I **`85.1%`**, HLA-II `46.3%` | [stage5](./.github/workflows/stage5_pipeline.yml) · `fig5`–`fig6` |
| **Stage 6** | 东亚 `HLA-DRB1` 贪心集合覆盖定向补强 | 仅增补 1 条人蛋白组安全 UreB HTL 表位（`KRYLSKYTINPAIAHGIS`），东亚 HLA-II 从 **`46.3% (4/8)` → `75.1% (8/8 全覆盖, +28.8%)`**，I+II 联合覆盖 **`96.3%`**，全接头 7-mer 零脱靶 | [stage6](./.github/workflows/stage6_pipeline.yml) · `fig7` |
| **Stage 7** | **71 个 `Tier-1` 清洁分子全量对接 + 3D `NiAwareEGNN` 实训 + 密码子/去尿苷 mRNA** | 发现 **20 个直连双镍清洁先导**（7 骨架，Top-2：`CHEMBL5593736` / `CHEMBL5591821`）；5-Fold CV：**物理双镍重打分 AUC `0.9565`**、**2D+3D 混合集成 AUC `0.9348`**、SE(3) 不变性 `1.49e-08`；`CTB_v2`/`hBD3_v2` *E. coli* CAI `0.993`/`0.998`、去尿苷 mRNA **`U=10.5%/10.4%`** | [stage7](./.github/workflows/stage7_pipeline.yml) · `fig8`–`fig9` |

---

## 目录结构

```text
hpylori-baba-urease-ai4s/
├── README.md                          # 项目主页与 Stage 1–7 全景索引
├── PAPER_DRAFT.md                     # 英文论文终稿（JCIM / BiB 格式，汇总 fig1–fig9）
├── PAPER_DRAFT_ZH.md                  # 中文科研报告与论文终稿（含全套 9 张图表嵌入）
├── RESEARCH_PLAN.md                   # 子赛道对比与无湿实验计算闭环方案
├── STAGE2_REPORT.md                   # Stage-2 全量数据与结构映射报告
├── STAGE3_4_REPORT.md                 # Stage-3 & 4 云端综合报告
├── STAGE5_REPORT.md                   # Stage-5 SE(3) EGNN / ADMET / RSA / HLA 报告
├── STAGE6_REPORT.md                   # Stage-6 东亚 HLA-DRB1 定向优化报告
├── STAGE7_REPORT.md                   # Stage-7 71 清洁分子全量对接 / EGNN / 密码子与 mRNA 报告
├── .github/workflows/                 # CI 单元测试 + Stage 3–7 云端计算与视频渲染流水线
├── configs/default.yaml               # 靶点 ID、代表性 PDB、IEDB 过滤与超参配置
├── data/
│   ├── curated/                       # Stage-2 固化的 384 Urease 分子、1,552 IEDB 表位与菌株序列
│   ├── metadata/cloud_runs/           # Stage 3–7 全部云端 JSON/CSV 结果与 4 条 DNA/mRNA FASTA
│   └── samples/                       # Stage-1 轻量冒烟样本
├── figures/                           # 全部 9 张 300-DPI 白红学术风科研图表 (fig1–fig9)
├── notebooks/                         # Stage-5 单卡 GPU 延伸 Notebook (OpenMM MD + Chai-1)
├── scripts/                           # Stage 1–7 全流程计算与视频渲染脚本
├── src/
│   ├── data/                          # ChEMBL / RCSB PDB / IEDB API 客户端
│   ├── urease_qsar/                   # 骨架划分、活性悬崖、特征工程、Baseline 与 SE(3) NiAwareEGNN
│   └── baba_epitope/                  # 抗逃逸表位多目标评分与疫苗组装器
└── tests/test_smoke.py                # 离线单元测试（骨架划分、悬崖、图接口与表位评分）
```

---

## 一键复现指南

### 1. 本地轻量验证（CPU，无需 GPU）

```bash
git clone https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s.git
cd hpylori-baba-urease-ai4s
pip install -r requirements.txt

# 1) 离线单元测试（~0.04s，5/5 OK）
python3 -m unittest discover -s tests -v

# 2) Stage-1 实时 API 审计与小样本冒烟（~60s）
python3 scripts/run_data_audit.py
python3 scripts/run_urease_baseline.py
python3 scripts/run_epitope_pipeline.py

# 3) Stage-2 全量数据固化与双赛道完整分析（~60s，下载 5 个轻量 PDB 共 14.3 MB）
python3 scripts/fetch_stage2_datasets.py
python3 scripts/run_stage2_urease.py
python3 scripts/run_stage2_baba_epitope.py
```

### 2. 云端一键复现 Stage 3–7（GitHub Actions）

Fork 本仓库后，可在 GitHub **Actions** 页面通过 `workflow_dispatch` 零本地算力按序一键复现全部云端阶段：
- [Stage-3 Pipeline](./.github/workflows/stage3_pipeline.yml)（6 模型 5-Seed 消融 + SHAP + BabA 抗逃逸）
- [Stage-4 Pipeline](./.github/workflows/stage4_pipeline.yml) & [Stage-4.5 Figures](./.github/workflows/stage4_5_report_figures.yml)（`9S33` 对接 + 162 株临床序列 + `ESM-2 650M` + `fig1`–`fig4`）
- [Stage-5 Pipeline](./.github/workflows/stage5_pipeline.yml)（SE(3) EGNN + Ni²⁺ 重打分 + ADMET/MIC + 双株 RSA + 实时 HLA + `fig5`–`fig6`）
- [Stage-6 Pipeline](./.github/workflows/stage6_pipeline.yml)（东亚 `HLA-DRB1` 贪心补强 + `fig7`）
- [Stage-7 Pipeline](./.github/workflows/stage7_pipeline.yml)（71 个 `Tier-1` 清洁分子全量对接 + 3D `NiAwareEGNN` 5-Fold CV + 密码子/去尿苷 mRNA 蓝图 + `fig8`–`fig9`）

---

## 引用与许可

本项目采用 [MIT License](./LICENSE) 开源发布，由 **贝能达医养康研究院** 维护。如使用本仓库的数据清洗管线、物理双镍重打分方案、`NiAwareEGNN` 实现或 BabA/UreB 抗逃逸设计结果，请引用本仓库与对应中英文论文文档。
