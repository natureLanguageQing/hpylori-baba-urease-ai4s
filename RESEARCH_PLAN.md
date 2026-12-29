# 研究方案：幽门螺杆菌方向 4 — 靶向 BabA 黏附素 / Urease 脲酶的小分子抑制剂筛选与 AI 多表位疫苗设计

> **研究机构**：**贝能达医养康研究院**
> 版本：v0.1（Stage-1 前期筹备完成版，2026-12-29）
> 工作目录：`/Users/yanguangqing/.gemini/antigravity/scratch/hpylori-baba-urease-ai4s`

---

## 1. 背景与立项依据

幽门螺杆菌（*Helicobacter pylori*）长期感染是消化性溃疡与胃癌的首要可控风险因素。随着克拉霉素/左氧氟沙星等耐药率上升，非抗生素干预路线价值凸显：

1. **子赛道 A — Urease（脲酶）小分子抑制剂**：双镍（Ni²⁺）金属酶，是 *H. pylori* 在强酸胃液中定植存活的必需因子；公开小分子构效关系（SAR）和高分辨率共晶数据充足，适合构建严格的 AI4S 活性悬崖与金属酶结合预测管线。
2. **子赛道 B — BabA（血型抗原结合黏附素）抗逃逸表位与多表位疫苗 / 阻断抗体设计**：**2026 年 12 月 *Science Translational Medicine*（Vol. 18, Issue 881）两篇背靠背研究**（Bugaytsova et al.）直接验证了靶向 BabA 的临床转化前景：
   - *Attachment-blocking antibodies protect against gastric disease caused by Helicobacter pylori*（DOI: [`10.1126/scitranslmed.adx0302`](https://doi.org/10.1126/scitranslmed.adx0302)）：发现天然人源 BabA 阻断型 IgG 抗体（个体滴度差异可达 100 倍），低水平者溃疡与胃癌风险显著升高；被动输注可逆转慢性胃炎并干扰 CagA 递送。
   - *Therapeutic vaccination with Helicobacter pylori attachment protein protects against gastric cancer in preclinical models*（DOI: [`10.1126/scitranslmed.adx1148`](https://doi.org/10.1126/scitranslmed.adx1148)）：结构稳定化 BabA 治疗性疫苗在表达人 Lewis b 的小鼠及恒河猴模型中诱导出高滴度阻断抗体，减轻胃黏膜炎症并完全预防实验性胃癌。

这为 AI 计算设计提供了极其清晰的锚点：**不再停留在传统纯序列打分的“泛多表位疫苗”套路，而是以 `7ZQT`/`5F7K`/`4ZH7`/`8R4P` 等真实结构为核心，做“面向黏附阻断与跨菌株抗逃逸”的 BabA + UreB 协同表位/抗体接口计算设计。**

---

## 2. 已核实公开数据库资产与“避坑清单”

全部数据规模均已于 **2026-12-29** 通过轻量 REST API 实时核实（本地元数据见 `data/metadata/`）。

### 2.1 ChEMBL（小分子活性库）

| Target ID | 物种 / 名称 / 类型 | 总记录数 | IC50 | Ki | Kd | MIC | Inhibition | 角色与避坑提示 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`CHEMBL3885651`** | *H. pylori* 26695 Urease α/β (`PROTEIN COMPLEX`) | **811** | **617** | **29** | 1 | — | 96 | **主数据源**（远高于单蛋白条目） |
| `CHEMBL5325` | *H. pylori* Urease (`SINGLE PROTEIN`) | 48 | 35 | — | — | — | 13 | 遗留条目；仅用此 ID 会**漏掉 94% 数据** |
| `CHEMBL2364683` | Bacterial urease (`PROTEIN COMPLEX`) | 33 | 32 | — | — | — | — | 可作迁移/外部泛化参考 |
| `CHEMBL4161` | 刀豆 *Canavalia ensiformis* Urease | 750 | 424 | 67 | — | — | 228 | **严禁直接混入训练！**跨物种序列与入口环构象差异大，仅可作迁移学习预训练对照 |
| `CHEMBL612600` | *H. pylori* (`ORGANISM`) | 3,856 | 30 | — | — | 1,922 | 57 | 整菌表型库，用于“酶活→细胞膜穿透/抗耐药”联合筛选 |
| BabA 检索 | BabA / blood group antigen-binding adhesin | **0** | — | — | — | — | — | 缺乏小分子公开数据，印证 BabA 应主攻抗体/疫苗 |

> 其余 *H. pylori* ChEMBL 靶点共 13 个（含碳酸酐酶 `CHEMBL4211`、黄素氧还蛋白 `CHEMBL4523947`、谷氨酸消旋酶 `CHEMBL5185`/`CHEMBL6078`、莽草酸激酶 `CHEMBL1075089` 等），可作备选多靶点/毒性对照。

### 2.2 RCSB PDB（结构数据）

- ***H. pylori* Urease**：共 **44 个条目**。
- ***H. pylori* BabA**：`"BabA"` 命中 **16 个条目**；全称 `"blood group antigen-binding adhesin"` 命中 **18 个条目**（多出 `6GBH`、`6GBG`）。

| 靶点 | PDB ID | 方法 | 分辨率 (Å) | 发布日期 | 配体 / 结合对象 | 推荐用途 |
| :--- | :---: | :---: | :---: | :---: | :--- | :--- |
| Urease | **`9S33`** | X-ray | **1.95** | **2026-09-09** | `NI` + **`FIA`**（三唑-异羟肟酸抑制剂） | **首选小分子对接/EGNN 主结构**（最新且分辨率最高） |
| Urease | **`6ZJA`** | Cryo-EM | 2.00 | 2020-12-23 | `NI` + `DJM`（咪唑-异羟肟酸抑制剂） | 交叉对接验证与十二聚体环境对照 |
| Urease | `6QSU` | Cryo-EM | 2.40 | 2021-01-20 | `NI` + `BME`（β-巯基乙醇） | 共价/弱配体口袋构象对比 |
| Urease | `8HC1` | Cryo-EM | 2.30 | 2023-05-03 | UreFD/Urease 成熟激活复合物 | 非活性位点变构/PPI 阻断参考 |
| Urease | `1E9Y` / `1E9Z` | X-ray | 3.00 | 2001-11-01 | `HAE`（AHA）/ Apo + `NI` | 经典历史基准与开源文献对齐 |
| BabA | **`4ZH0`** | X-ray | **1.91** | 2015-08-19 | Apo（J99, SeMet SAD） | 高分辨率抗原单体与 DiscoTope/ESM 基准 |
| BabA | **`8R4P`** | X-ray | **2.00** | **2024-11-20** | 17875 株（含 `CD`） | 最新高分辨率参考结构 |
| BabA | **`4ZH7`** / `5F7N` / `5F7M` | X-ray | 2.12 / 2.28 / 2.72 | 2015–2016 | Lewis b / A-Le^b / H-Le^b 糖链（注：RCSB 中以 branched polymer entity 建模，非 `nonpolymer_entity`） | 糖链竞争结合表位（决定“阻断 vs 非阻断”） |
| BabA | **`5F7K`** | X-ray | 2.17 | 2016-01-20 | 纳米抗体 `Nb-ER19` | 纳米抗体/VHH 接口基准（WALLE/EGNN） |
| BabA | **`7ZQT`** | X-ray | **2.70** | 2023-05-17 | **人源中和抗体** | **直接对齐 STM 2026 阻断抗体表位的关键锚点** |

### 2.3 IEDB（实验验证免疫表位，PostgREST `query-api.iedb.org`）

| 筛选维度 | Epitope | B-cell Assay | T-cell Assay | MHC Assay | 关键洞察 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `NCBITaxon:210`（种级精确） | 433 | 554（阳性 248 / 阴性 306） | 177（阳性 154 / 阴性 23） | 9 | 人宿主占比：B-cell 371、T-cell 103、MHC 5 |
| `NCBITaxon:85962`（26695 株） | — | **580**（urease 565） | **114**（urease 114） | — | 菌株级记录单独挂载，全量拉取须合并 |
| `NCBITaxon:85963`（J99 株） | — | 0 | **127**（outer membrane 16, urease 5） | — | J99 贡献大量外膜蛋白 T 细胞表位 |
| `210` 中 Urease 抗原 | — | 299（阳性 81） | 阳性 50 | — | UreA (`P14916`) / UreB (`P69996`) 实验证据最丰富 |
| 全局 `antigen_search` `*BabA*` | — | **0** | **0** | — | **关键结论**：BabA 几乎无公开已标注表位条目，必须结合 `7ZQT`/`5F7K`/`4ZH7` + PLM/结构模型从头挖掘 |

> 工程避坑：`query-api.iedb.org` 上 `source_organism_iri_search=cs.{NCBITaxon:210}` 对全库精确计数容易触发读超时（>25s）；本仓库 `fetch_iedb.py` 已改为索引字段 `eq.` 分菌株查询并自带容错。

---

## 3. 近两年 Baseline 与 SOTA 基准指标及核心痛点（2024–2026）

### 3.1 子赛道 A：Urease 抑制剂（QSAR / GNN / 活性悬崖 / 结构预测）

| 代表基准 / 方法 | 数据规模 / 任务 | 代表指标 | 主要局限与痛点 |
| :--- | :--- | :--- | :--- |
| **PanURA**（2025/2026, Species-specific *H. pylori* Urease QSAR） | 351 化合物（133 活 / 218 非活），PubChem 指纹 + LightGBM + SHAP | 5-fold $Q^2_{\text{CV}}=0.525$；独立测试集 $R^2=0.782$ | 仅基于 2D 指纹，样本量仍偏小；未显式处理活性悬崖与 Ni²⁺ 配位 |
| **MoleculeACE 基准**（30 靶点汇总，衡量活性悬崖） | ChEMBL 活性悬崖对（低值更优 ↓） | **`GraphCliff`**: RMSE **0.665**, $\text{RMSE}_{\text{cliff}}$ **0.757** <br> **`SVM (ECFP)`**: RMSE 0.671, $\text{RMSE}_{\text{cliff}}$ **0.751** <br> **`Chemprop (D-MPNN)`**: RMSE 0.730, $\text{RMSE}_{\text{cliff}}$ 0.816 <br> `GCN`/`GAT`: RMSE 0.914–0.947, $\text{RMSE}_{\text{cliff}}$ 0.974–1.005 | 标准 GNN 存在过平滑，**经常输给传统 ECFP+SVM/LightGBM**；需引入短-长程门控或局域结构感知 |
| **本仓库 Stage-1 冒烟 Baseline**（86 去重 `CHEMBL3885651` 分子） | Random vs Bemis-Murcko Scaffold 划分 | Random `RF`: RMSE 0.4984 / $R^2$ 0.6231 / max-Tan **0.5757** <br> Scaffold `RF`: RMSE **0.7545** / $R^2$ **0.4777** / max-Tan **0.2912** | 验证了随机划分严重高估外推能力（ΔRMSE ≈ +0.26）；小样本硬阈值分类校准差 |

**核心痛点**：
1. **双镍金属中心打分失真**：通用刚性对接力场（如未经参数修正的 AutoDock Vina）难以准确描述异羟肟酸/硫脲/巯基与两个 Ni²⁺ 离子及氨甲酰化赖氨酸（KCX219）的配位几何与电荷转移。
2. **跨物种数据污染**：历史文献常混用刀豆（`CHEMBL4161`）与 *H. pylori*（`CHEMBL3885651`）数据，但二者活性口环（flap）与残基差异导致抑制剂排序不一致。
3. **成药性与毒性瓶颈**：强螯合弹头（如羟肟酸）常伴随致突变/金属离子非特异螯合毒性，且抑制剂须耐受胃酸（pH 2–4）并穿透细菌膜/周质空间（酶活 IC50 → 整菌 MIC 鸿沟）。

### 3.2 子赛道 B：BabA 阻断抗体 / 抗逃逸多表位疫苗（PLM + EGNN + 免疫信息学）

| 代表基准 / 方法 | 年份 / 场所 | 核心指标 | 对本课题的直接启示 |
| :--- | :--- | :--- | :--- |
| **`DiscoTope-3.0`**（逆折叠表征 + PU 学习） | *Front. Immunol.* 2024 | 外部测试集（≤20% 同源性）：<br>AF 预测结构 **AUC-PR `0.232±0.020`** / AUC-ROC **`0.783±0.010`**；<br>实验结构 AUC-PR `0.223±0.018` / AUC-ROC **`0.795±0.010`** | 明显优于 `BepiPred-3.0`（`0.177 / 0.759`）、`ScanNet`（AF `0.127 / 0.700`；实验 `0.157 / 0.772`）、`SEMA`（AUC-ROC `0.719 / 0.734`）与朴素 RSA（`0.108 / 0.681`）；可稳健处理不同株系的预测结构 |
| **`AsEP / WALLE`**（抗体-抗原二分图链路预测） | NeurIPS 2024 | 1,723 Ab-Ag 复合物：<br>`GCN + AntiBERTy + ESM2-650M`: **MCC `0.305`**, AUC-ROC **`0.695`**, F1 **`0.357`**；<br>`GraphSAGE + AntiBERTy + ESM2-35M`: MCC `0.288`, F1 `0.350` | 通用表位工具不区分具体抗体；WALLE 范式可直接用于 `7ZQT`/`5F7K` 阻断抗体-BabA 特异性接触矩阵预测，但绝对 MCC 仍不高（0.26–0.31），须配合结构与进化约束 |
| **`FLAb2`**（抗体可开发性大基准） | *Patterns* 2026-11 | >400 万抗体、32 数据集、30 个 AI/生物物理模型：**约 80% 数据集上零样本 Spearman 无显著相关性**；仅 ≥$10^2$–$10^3$ 条微调后稳定提升（且数据充足时 One-hot 可追平十亿参数 PLM） | **警示**：绝不能盲信 ESM-2/3 或 IgLM 的零样本打分替代真实实验筛选；多目标计算评估必须做保守性、生物物理及多模型共识校准 |

**核心痛点**：
1. **BabA 极高多态性与酸响应构象逃逸**：临床菌株 BabA 结合域（crown/loop）序列变异剧烈，且存在 pH 5→2 酸响应可逆失活/重结合机制（Bugaytsova et al.）；只挑保守内部残基无法阻断黏附，只挑表面高变区易被逃逸。
2. **模拟宿主血型抗原 / 自身免疫风险**：STM 2026 指出部分天然阻断抗体可能模拟 Lewis b 糖基识别特征，候选表位/抗体须进行人蛋白质组同源性与多反应性排除。
3. **黏膜免疫与无湿实验验证鸿沟**：传统多表位疫苗文献大量堆砌 VaxiJen + AllerTOP + C-ImmSim，但 **C-ImmSim 仅反映理想化代理免疫动力学**，无法直接证明胃黏膜局部 sIgA/IgG 到达率与真实中和效力；必须引入正交结构证据（如是否空间位阻重叠 `4ZH7`/`5F7N` Lewis b 口袋）。

---

## 4. 两个子赛道性价比对比与推荐策略

| 评估维度 | 子赛道 A：Urease 小分子抑制剂 | 子赛道 B：BabA 抗逃逸表位 / 阻断设计（+ UreB 协同） |
| :--- | :--- | :--- |
| **公开监督数据完备度** | ⭐⭐⭐⭐⭐（`CHEMBL3885651` 811 条 + `9S33`/`6ZJA` 高分辨共晶 + `612600` 整菌 MIC） | ⭐⭐⭐（BabA 结构极佳 `7ZQT`/`5F7K`/`4ZH7`，但 IEDB 中 BabA=0；UreA/B 补强证据） |
| **无湿实验计算可信度** | ⭐⭐⭐⭐（Scaffold split + 活性悬崖 + 金属约束对接 + MD/MM-GBSA/FEP 评估体系成熟） | ⭐⭐⭐（结构重叠/ESM 突变约束较可信，但疫苗体内效力与免疫模拟存在天然外推风险） |
| **领域热度与差异化空间** | ⭐⭐⭐（传统 QSAR 较拥挤，需靠“**2026 新共晶 `9S33` + 活性悬崖 + 双镍 EGNN + 酶活/整菌迁移**”差异化） | ⭐⭐⭐⭐⭐（乘 **2026-12 *Sci. Transl. Med.* BabA 两连发**东风，做“**结构锚定阻断表位 + 跨株抗逃逸 Pareto 优化**”创新性极强） |
| **算力门槛** | 低–中（本地 M1 Pro 可跑通全部 QSAR/D-MPNN/小规模对接；MD 需单卡 GPU） | 中（ESM-2 650M/DiscoTope-3.0 推理轻量；AF3/Chai-1 复合物折叠与抗体全原子 MD 需 GPU） |
| **后续湿实验验证成本** | 低（商业化合物购买/合成 + 体外脲酶比色法 IC50，几百至数千元即可快速验证） | 中–高（多肽/重组蛋白/VHH 表达纯化 + ELISA/SPR/组织切片黏附阻断实验） |
| **主要失败风险** | 骨架创新难、假阳性螯合剂（PAINS/毒理） | 构象表位折叠失真、缺乏湿实验佐证导致审稿质疑 |

**推荐推进组合（双轨并进、主次分明）**：
- **第 1 优先级（保底快出数）：子赛道 A**。先用 `CHEMBL3885651`（617 IC50 + 29 Ki）+ `9S33`（1.95 Å）建立可复现、可量化、严于 PanURA 的 **Scaffold + Activity Cliff + Ni²⁺-aware 筛选基准**，2–3 周即可产出一组带 ADMET/整菌渗透性预测的 Top-20 候选小分子与完整消融实验表。
- **第 2 优先级（高影响差异化）：子赛道 B**。直接复用 A 赛道的 **UreA/UreB 高证据表位**，重点围绕 `7ZQT`（人源中和抗体）与 `4ZH7`/`5F7N`（Lewis b 结合面）交集定义“**功能阻断热点补丁（Blocking Patch）**”，叠加临床菌株 MSA 保守性 + ESM-2 零样本突变约束 + pH 2/5/7 MD 构象稳定性，设计 **BabA 抗逃逸表位骨架 / 纳米抗体候选界面**，避免陷入同质化纯序列免疫信息学套路。

---

## 5. 无湿实验条件下的计算验证闭环

### 5.1 子赛道 A（Urease 小分子）闭环

```mermaid
flowchart LR
  D["ChEMBL CHEMBL3885651\n(617 IC50 / 29 Ki) + 去重标准化"] --> Q["Scaffold Split + 活性悬崖\n(ECFP4+LightGBM/SVM vs Chemprop/GraphCliff)"]
  Q --> F["PAINS/致突变/胃酸稳定性/整菌MIC\n迁移模型过滤 (CHEMBL612600)"]
  F --> K["双镍感知对接 & 复核\n(9S33 1.95A + 6ZJA 2.0A 交叉对接)"]
  K --> M["显式水 MD (100-200 ns × 3 重复)\nNi2+ 参数化 + pH 7.4/3.0 对照"]
  M --> E["MM-GBSA / MM-PBSA 结合自由能\n(+ FEP/TI 针对 Top-5 悬崖对)"]
```

- **定量验证门禁**：
  1. **回顾性红线**：`9S33` 共晶配体 `FIA`、`6ZJA` 配体 `DJM` 重对接 RMSD < **2.0 Å**；活性 vs 诱饵（DUD-E/DEKOIS 风格）EF1% > 10。
  2. **活性悬崖消融**：对比 `RMSE_cliff` 与 `RMSE_non_cliff`，确保深度学习模型真正超越 `Ridge/SVM/LightGBM` 强基线后再用于虚拟筛选。
  3. **动力学稳定性**：复合物主链 RMSD < 2.5 Å，配体与双 Ni²⁺ 离子及关键残基（如 KCX219/His221/His248/His274/Asp362/CME322 周边 flap）维持稳定配位距离（2.0–2.4 Å）且无离解。

### 5.2 子赛道 B（BabA 阻断表位 / 多表位疫苗）闭环

```mermaid
flowchart LR
  S["结构锚定: 7ZQT (人源中和Ab)\n5F7K (Nb-ER19) + 4ZH7/5F7N (Le^b)"] --> B["定义 Lewis b 重叠功能阻断区\n+ 跨菌株 MSA 保守性分析"]
  B --> P["AI 表位与逃逸约束\nDiscoTope-3.0 + ESM-2 ΔLL + WALLE"]
  P --> X["安全与可开发性过滤\n人蛋白组去相似性 + 化学不稳定基序"]
  X --> C["多表位/稳态支架组装\n(BabA 阻断环 + UreA/B 保守 B/T 表位)"]
  C --> V["正交计算验证:\nAF3/Chai-1 折叠 + TLR4 对接 + pH 2/5/7 MD\n+ HLA 覆盖度 + C-ImmSim 定性模拟"]
```

- **严谨性声明（防审稿攻击）**：
  - 将 `C-ImmSim`、理化亲水性、VaxiJen 等**明确限定为假说生成与淘汰明显劣质候选的粗筛工具**，绝不宣称替代湿实验中和效力。
  - 核心亮点放在**结构反证**：证明所选 BabA 表位空间上覆盖 `4ZH7`/`5F7N` Lewis b 结合面且与 `7ZQT`/`5F7K` 已知阻断表位重合、跨东亚/西方代表株突变容忍度（ESM-2 ΔLL + 实际多态性位点）显著低于随机表面补丁、并在胃酸 pH 2→7 质子化状态切换 MD 中保持构象完整（低 RMSF）。

---

## 6. 算力与存储评估

基于本机实时探测硬件：**Apple M1 Pro（8 核 CPU，16 GB 统一内存，PyTorch 2.6.0 支持 MPS）**。

| 任务模块 | 推荐运行环境 | 估算耗时 | 内存 / 显存 | 磁盘增量 | 备注 |
| :--- | :--- | :---: | :---: | :---: | :--- |
| ChEMBL / PDB / IEDB 数据审计与全量拉取 | 本机 M1 Pro | 2–5 min | < 1 GB | < 50 MB | 轻量 REST CSV/JSON |
| Scaffold QSAR + LightGBM/SVM/SHAP + 悬崖分析 | 本机 M1 Pro | 5–15 min | 2–4 GB | < 100 MB | CPU 完全足够 |
| Chemprop v2 D-MPNN / 小型 EGNN 训练（~800 分子） | 本机 M1 Pro (MPS) | 10–40 min | 4–8 GB | < 500 MB | 数据量小，无需多卡 |
| 10,000–50,000 分子结构对接（AutoDock Vina/smina） | 本机 / 局域网 Mac mini（12 核） | 2–12 h | 4–8 GB | 1–5 GB | 可按批并行切分 |
| ESM-2 650M 单链/百条菌株突变打分（推理） | 本机 MPS 或云端 T4/L4 (24 GB) | 5–20 min | 4–6 GB VRAM | ~2.5 GB 权重 | Stage-2 再按需下载权重 |
| DiscoTope-3.0 / WALLE / Chai-1 / Boltz-2 复合物折叠 | 云端单卡 GPU（L4/4090/A100） | 0.5–3 h | 16–24 GB VRAM | 10–30 GB | 按量租用成本约 ¥10–80 |
| 显式水全原子 MD（OpenMM/GROMACS, 100 ns × 3 重复） | 云端单卡 RTX 4090 / A100 | 每复合物 1–4 h | 8–16 GB VRAM | 5–20 GB/体系 | 建议仅对 Top-5–10 候选运行 |
| 轻量免疫模拟（C-ImmSim Web / NetMHCpan Web） | 在线免费学术服务器 | 数分钟–1 h | 0 | < 50 MB | 注意队列与学术许可 |

> **Stage-1 约束遵守情况**：当前未下载任何大权重或海量分子库，全部代码与数据目录体积 < 1 MB。

---

## 7. 分阶段里程碑与 Go/No-Go 决策门

- **Stage-1（已完成，当前）**：三大数据库实时接口与规模核实、文献与 SOTA 对标、目录与 Baseline 骨架搭建、冒烟验证与本方案文档。
- **Stage-2（Week 1–2，全量数据清洗与强 Baseline）**：拉取 `CHEMBL3885651` 全量 811 条 + `CHEMBL5325` 去重合并 + `CHEMBL612600` MIC 对照，固定多随机种子 Bemis-Murcko 划分与活性悬崖集；合并 IEDB `210` + `85962` + `85963` 全量表位，并下载 `9S33`/`6ZJA`/`4ZH0`/`4ZH7`/`5F7K`/`5F7N`/`7ZQT` 少量 PDB 文件（均仅数 MB）及 UniProt 代表株序列做 MSA。
- **Stage-3（Week 3–4，核心模型与结构对接）**：A 赛道上线 LightGBM+SHAP、Chemprop v2、3D EGNN（基于 `9S33`）消融与重对接 RMSD < 2.0 Å 检验；B 赛道按需拉取 ESM-2 权重完成 BabA 阻断热区突变约束评分与 DiscoTope-3.0 校验。
  - **Go/No-Go 门禁**：若 A 赛道深度学习模型在 Scaffold 划分 `RMSE` 和 `RMSE_cliff` 上未显著优于 `ECFP+LightGBM/SVM`，则回退诊断过平滑与数据噪声，绝不强行堆砌复杂度；若 B 赛道无兼具“阻断重叠 + 低多态性 + 低宿主同源”的表位，则扩展为 **BabA + SabA/HpaA + UreB** 复合方案或转向 **VHH 纳米抗体（基于 `5F7K`）CDR 优化**。
- **Stage-4（Week 5–8，正交 MD 验证与论文/申报材料输出）**：对 Top-5–10 小分子和疫苗/抗体构象执行显式水 MD + 结合自由能/pH 稳定性分析、ADMET 与人群 HLA 覆盖评估，形成可投稿初稿与可复现 GitHub 仓库。

---

## 参考关键文献与资源

1. Bugaytsova J. A. et al. *Attachment-blocking antibodies protect against gastric disease caused by Helicobacter pylori*. **Science Translational Medicine**, 2026, 18(881). DOI: `10.1126/scitranslmed.adx0302`.
2. Bugaytsova J. A. et al. *Therapeutic vaccination with Helicobacter pylori attachment protein protects against gastric cancer in preclinical models*. **Science Translational Medicine**, 2026, 18(881). DOI: `10.1126/scitranslmed.adx1148`.
3. Høie M. H. et al. *DiscoTope-3.0: improved B-cell epitope prediction using inverse folding latent representations*. **Frontiers in Immunology**, 2024.
4. Liu C. et al. *AsEP: Benchmarking Deep Learning Methods for Antibody-specific Epitope Prediction*. **NeurIPS**, 2024 (Datasets & Benchmarks Track).
5. Chungyoun M. & Gray J. J. *FLAb2: Benchmarking reveals that protein AI models cannot yet consistently predict developability properties*. **Patterns**, Nov 2026.
6. *PanURA*: Species-specific interpretable QSAR (LightGBM + PubChem FP + SHAP) for *H. pylori* urease inhibitors (351 compounds).
7. *MoleculeACE* & *GraphCliff*: Activity cliff benchmark framework across 30 ChEMBL targets.
