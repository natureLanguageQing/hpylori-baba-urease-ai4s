# H. pylori Direction 4: BabA Adhesin / Urease AI4S Baseline Pipeline

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
![Organization](https://img.shields.io/badge/Organization-%E8%B4%9D%E8%83%BD%E8%BE%BE%E5%8C%BB%E5%85%BB%E5%BA%B7%E7%A0%94%E7%A9%B6%E9%99%A2-2E8B57)

> **研究机构**：**贝能达医养康研究院**

针对**幽门螺杆菌（*Helicobacter pylori*）方向 4**的开源 AI4S 研究与可复现计算流水线：**靶向 Urease（脲酶）的小分子抑制剂筛选**与**靶向 BabA（血型抗原结合黏附素）/ UreB 的抗逃逸多表位疫苗及阻断抗体计算设计**。

- **科研方法论与算法架构演进深度复盘视频（方法→问题→现象→推导→架构优化）**：[GitHub Release 直接下载 `hpylori_direction4_research_deep_dive.mp4`](https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s/releases/tag/v0.6.0-research-deep-dive)
- **手把手复现实战教程视频（12 页 1080p，含完整命令与代码避坑）**：[GitHub Release 直接下载 `hpylori_direction4_tutorial_hands_on.mp4`](https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s/releases/tag/v0.5.0-hands-on-tutorial)
- **项目简介视频（8 页精简版，4 分 29 秒）**：[GitHub Release 直接下载 `hpylori_direction4_intro.mp4`](https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s/releases/tag/v0.4.5-intro-video)
- **研究方案**：[RESEARCH_PLAN.md](./RESEARCH_PLAN.md)
- **Stage-2 全量数据与结构映射报告**：[STAGE2_REPORT.md](./STAGE2_REPORT.md)
- **Stage-3 & Stage-4 云端综合报告（含 `fig1`–`fig4`）**：[STAGE3_4_REPORT.md](./STAGE3_4_REPORT.md)
- **Stage-5 进阶实验报告（SE(3) EGNN + Ni²⁺ 重打分 + ADMET/MIC + 双株 RSA + 实时 HLA 覆盖，含 `fig5`–`fig6`）**：[STAGE5_REPORT.md](./STAGE5_REPORT.md)
- **Stage-6 定向优化报告（东亚 `HLA-DRB1` 贪心补强 `46.3% → 75.1%` / 8/8 全覆盖 + `fig7`）**：[STAGE6_REPORT.md](./STAGE6_REPORT.md)
- **投稿级英文论文初稿（JCIM / BiB 格式，汇总 `fig1`–`fig7`）**：[PAPER_DRAFT.md](./PAPER_DRAFT.md)
- **Stage-5 单卡 GPU 交接 Notebook（OpenMM 100 ns MD + ESMFold/Chai-1）**：[stage5_gpu_openmm_md_chai1.ipynb](./notebooks/stage5_gpu_openmm_md_chai1.ipynb)
- **GitHub Actions 云端流水线**：[stage3](./.github/workflows/stage3_pipeline.yml) · [stage4](./.github/workflows/stage4_pipeline.yml) · [stage4.5](./.github/workflows/stage4_5_report_figures.yml) · [stage5](./.github/workflows/stage5_pipeline.yml) · [stage6](./.github/workflows/stage6_pipeline.yml)

---

## 目录结构

```text
hpylori-baba-urease-ai4s/
├── README.md
├── RESEARCH_PLAN.md                   # 子赛道性价比对比、无湿实验计算验证闭环与算力评估
├── pyproject.toml
├── requirements.txt
├── configs/
│   └── default.yaml                   # 靶点 ID、代表性 PDB、IEDB 过滤与超参配置
├── data/
│   ├── metadata/                      # 实时拉取的 API 审计统计与冒烟报告 JSON/CSV
│   │   ├── chembl_summary.json
│   │   ├── pdb_summary.json
│   │   ├── iedb_summary.json
│   │   ├── urease_baseline_smoke_report.json
│   │   ├── epitope_ranked_sample.csv
│   │   └── epitope_pipeline_smoke.json
│   └── samples/                       # 小样本 CSV（接口可用性验证）
│       ├── chembl_hp_urease_3885651_sample.csv   # 120 rows (primary)
│       ├── chembl_hp_urease_5325_sample.csv      # 34 rows (legacy)
│       ├── pdb_representative_entries.csv        # 13 representative entries
│       ├── iedb_hp_bcell_sample.csv              # 40 rows
│       └── iedb_hp_tcell_sample.csv              # 40 rows
├── src/
│   ├── data/
│   │   ├── fetch_chembl.py            # ChEMBL REST API 审计与分批拉取
│   │   ├── fetch_pdb.py               # RCSB PDB Search v2 & Entry 元数据拉取
│   │   └── fetch_iedb.py              # IEDB Query API (PostgREST) 审计与拉取
│   ├── urease_qsar/
│   │   ├── splits.py                  # Bemis-Murcko scaffold split 与活性悬崖检测
│   │   ├── features.py                # ECFP4 + 理化描述符 + Urease 金属螯合弹头 SMARTS + 图构建
│   │   ├── baseline.py                # Random vs Scaffold split QSAR baseline 与全套指标
│   │   └── interfaces.py              # D-MPNN (Chemprop v2) / 3D EGNN 口袋打分扩展接口
│   └── baba_epitope/
│       ├── scoring.py                 # 多目标表位筛选评分管线骨架与疫苗串连组装器
│       └── interfaces.py              # ESM-2/3 抗逃逸、DiscoTope-3.0、WALLE/AsEP 扩展接口
├── scripts/
│   ├── run_data_audit.py              # 一键审计三大公开数据库并落地元数据与小样本
│   ├── run_urease_baseline.py         # 运行 Urease 小分子 QSAR Baseline 冒烟对比
│   └── run_epitope_pipeline.py        # 运行表位筛选评分管线冒烟测试
└── tests/
    └── test_smoke.py                  # 骨架划分、活性悬崖、图接口与表位评分单元测试
```

---

## 已验证公开数据库规模（Stage-1 实时 API 核实，2026-12-29）

| 数据库 | 核心条目 / 筛选条件 | 核实规模 | 关键发现 |
| :--- | :--- | :--- | :--- |
| **ChEMBL** | `CHEMBL3885651` (*H. pylori* 26695 Urease α/β 复合物) | **811 条**（IC50: 617, Ki: 29, Kd: 1, Inhibition: 96） | **主数据源**；若仅查 `CHEMBL5325` 会漏掉 94% 数据 |
| **ChEMBL** | `CHEMBL5325` (*H. pylori* Urease 单蛋白旧条目) | 48 条（IC50: 35, Inhibition: 13） | 仅作去重后补充 |
| **ChEMBL** | `CHEMBL4161` (刀豆 *Canavalia ensiformis* Urease) | 750 条（IC50: 424, Ki: 67, Inhibition: 228） | **严禁**不加区分混入 *H. pylori* 训练集（跨物种偏差） |
| **ChEMBL** | `CHEMBL612600` (*H. pylori* 整菌) | 3,856 条（MIC: 1,922, IC50: 30, Inhibition: 57） | 后续可做酶活→整菌渗透性联合过滤 |
| **ChEMBL** | BabA 靶点检索 | **0 条** | 印证 BabA 缺乏公开小分子构效数据，更适合抗体/疫苗路线 |
| **RCSB PDB** | *H. pylori* Urease | **44 个结构** | 含 **2026-09 新发 1.95 Å 共晶 `9S33`**（配体 `FIA`）、2.0 Å 电镜 `6ZJA`（`DJM`）、`1E9Y`（`HAE`）、`8HC1`（UreFD 成熟复合物） |
| **RCSB PDB** | *H. pylori* BabA | **16–18 个结构** | 含 `4ZH0`（1.91 Å）、`8R4P`（2024, 2.0 Å）、`4ZH7`/`5F7N`/`5F7M`（Lewis b 糖复合物）、`5F7K`（Nb-ER19, 2.17 Å）、**`7ZQT`（人源中和抗体, 2.7 Å）** |
| **IEDB** | `NCBITaxon:210` (*H. pylori* 种级精确匹配) | 433 表位 / **554 B-cell**（248 阳性）/ **177 T-cell**（154 阳性）/ 9 MHC | 人宿主：B-cell 371, T-cell 103；Urease 占主导（B: 299 / T+: 50） |
| **IEDB** | 主要菌株 `26695` (`85962`) / `J99` (`85963`) | 26695: **580 B-cell, 114 T-cell**（urease 565/114）；J99: 0 B-cell, **127 T-cell**（OM 16） | 菌株级记录分散存储；全局 `antigen_search` 中 `*BabA*` 为 **0 条**，印证 BabA 需依赖结构+PLM 从头预测 |

---

## 快速开始

```bash
cd /Users/yanguangqing/.gemini/antigravity/scratch/hpylori-baba-urease-ai4s

# 1. 运行单元测试（离线，~0.03s）
python3 -m unittest discover -s tests -v

# 2. 重新拉取轻量元数据与小样本（联网，~45-90s）
python3 scripts/run_data_audit.py

# 3. 运行 Urease 小分子 QSAR Baseline（random vs scaffold split）
python3 scripts/run_urease_baseline.py

# 4. 运行表位筛选评分管线冒烟测试
python3 scripts/run_epitope_pipeline.py

# 5. Stage-2 全量数据固化与双赛道完整分析（~60s，下载 5 个轻量 PDB 共 14.3 MB）
python3 scripts/fetch_stage2_datasets.py
python3 scripts/run_stage2_urease.py
python3 scripts/run_stage2_baba_epitope.py
```

Stage-2 全量基准（384 唯一 Urease 分子 5-seed Scaffold/悬崖评估、`9S33` 双镍口袋图、`7ZQT` 人源中和抗体 AbBA vs `4ZH7` Lewis b 重合阻断热区与 1,552 条 IEDB 全量表位排序）详见 [STAGE2_REPORT.md](./STAGE2_REPORT.md)。

---

## Stage-1 冒烟验证结果（86 个去重 `CHEMBL3885651` 样本）

| 划分方式 | `mean_test_max_Tanimoto` | 最佳回归模型 | RMSE (↓) | $R^2$ (↑) | Spearman (↑) | ROC-AUC (↑) |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| Random split (60/9/17) | 0.5757 | `RF_ECFP4_Phys` | 0.4984 | 0.6231 | 0.8039 | 0.9375 |
| **Scaffold split (60/9/17)** | **0.2912** | `RF_ECFP4_Phys` | **0.7545** | **0.4777** | 0.7255 | 0.8125 |
| **Scaffold split (60/9/17)** | **0.2912** | `Ridge_ECFP4_Phys` | 0.7683 | 0.4584 | **0.7966** | 0.8750 |

> 注：仅 120 条小样本即已检出 1 对活性悬崖（2 分子，Tanimoto ≥ 0.70, $|\Delta \mathrm{pIC}_{50}| \ge 1.0$），且 Random→Scaffold 划分下最近邻相似度骤降（0.5757 → 0.2912），直观印证骨架外推评估的必要性。小样本中位数为 `4.33`，固定分类阈值 `5.0` 导致硬分类 MCC/F1 为 `0.0`，全量建模时需结合校准与概率阈值优化。

---

## Stage-2 扩展接口

- **小分子赛道**：`src/urease_qsar/interfaces.py` 已预留 `ChempropDMPNNProvider`（Chemprop v2 / GraphCliff 方向）与 `EGNNPocketScorer`（基于 `9S33`/`6ZJA` 双镍活性位点坐标的 SE(3) 等变打分器）。
- **表位/抗体赛道**：`src/baba_epitope/interfaces.py` 已预留 `PLMEscapePredictor`（ESM-2/3 零样本突变约束）、`StructureEpitopePredictor`（DiscoTope-3.0 / EGNN 构象表位）与 `AntibodySpecificEpitopePredictor`（AsEP/WALLE 思路，对接 `7ZQT`/`5F7K` BabA 抗体/纳米抗体复合物）。

完整研究方案、近两年 SOTA 指标对比与算力评估请见 [RESEARCH_PLAN.md](./RESEARCH_PLAN.md)。
