# Stage-2 进展与实验结果报告（2026-12-29）

工作目录：`/Users/yanguangqing/.gemini/antigravity/scratch/hpylori-baba-urease-ai4s`

本阶段完成了 **全量公开数据清洗、多随机种子骨架划分与活性悬崖基准、2026 新共晶 `9S33` 双镍口袋图构建、BabA 三结构（`4ZH7`/`5F7K`/`7ZQT`）阻断热区与跨菌株保守性映射、以及 IEDB 三菌株全量表位合并排序**。全部 5 项单元测试通过（`5/5 OK`），总数据体积仅 **~16 MB**（主要是 5 个轻量 PDB 文件，未下载任何大型模型权重）。

---

## 1. Stage-2 全量数据固化结果

| 数据资产 | 来源与范围 | 落地文件 | 核实规模 |
| :--- | :--- | :--- | :--- |
| *H. pylori* Urease 小分子 | `CHEMBL3885651` (493) + `CHEMBL5325` (34) 精确 `=` IC50/Ki/Kd | `data/curated/chembl_hp_urease_curated_unique.csv` | **527 原始行 → 384 去重唯一分子**（超过 PanURA 351 基准） |
| 刀豆 Urease 跨物种对照 | `CHEMBL4161` 精确记录（严格隔离） | `data/curated/chembl_jackbean_urease_ref_raw.csv` | 471 原始行；与 *H. pylori* 仅 **2 个共享分子**（化学空间几乎不重叠） |
| IEDB *H. pylori* 全量表位 | `NCBITaxon:210` + `85962` (26695) + `85963` (J99) | `data/curated/iedb_hp_{bcell,tcell}_full.csv` | **1,134 B-cell + 418 T-cell = 1,552 条实验记录** → **253 阳性线性表位**（人宿主 151，Urease 77） |
| 代表性晶体结构 | RCSB PDB 轻量下载 | `data/structures/{9S33,4ZH7,5F7K,7ZQT,8R4P}.pdb` | 5 个 PDB 文件共 14.3 MB |
| BabA 跨菌株序列 | UniProt `organism_id:210` (650–800 aa) | `data/curated/uniprot_hp_baba_strains.fasta` | **16 条全长/近全长 BabA 序列**（全部成功比对至 `4ZH7` 参考框架） |

---

## 2. 子赛道 A：Urease 小分子全量基准（384 唯一分子）

### 2.1 5-Seed Random vs Scaffold Split 对比与 Y-Randomization 校验

| 划分模式 (`mean_test_max_Tan`) | 模型 | RMSE (↓) | $R^2$ (↑) | Spearman (↑) | $\text{RMSE}_{\text{cliff}}$ (↓) | ROC-AUC (↑) | 校准 MCC (↑) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Random 5-seed (`0.6998`) | `RF_ECFP4_Phys` | **0.6169 ± 0.0445** | **0.5859 ± 0.0448** | **0.7667 ± 0.0354** | 0.7697 ± 0.2324 | **0.9232 ± 0.0466** | **0.7197 ± 0.1031** |
| Random 5-seed (`0.6998`) | `Ridge_ECFP4_Phys` | 0.6280 ± 0.0636 | 0.5691 ± 0.0768 | 0.7633 ± 0.0655 | 0.7852 ± 0.1638 | 0.9106 ± 0.0444 | 0.6764 ± 0.1104 |
| Scaffold 5-seed (`0.3935`) | **`RF_ECFP4_Phys`** | **0.8879 ± 0.1806** | **0.3188 ± 0.0689** | **0.5423 ± 0.0377** | **0.7529 ± 0.0036** | **0.7677 ± 0.0107** | **0.4697 ± 0.0037** |
| Scaffold 5-seed (`0.3935`) | `Ridge` / `SVR_RBF` | 1.1176 / 0.8325 | -0.013 / -0.048 | 0.060 / 0.081 | 0.883 / 0.881 | 0.490 / 0.567 | -0.057 / 0.225 |
| Strict Det Scaffold (`0.3826`) | `RF_ECFP4_Phys` | 1.1410 | -0.1716 | 0.4287 | 0.8910 | 0.7388 | -0.0049 |
| **Y-Randomization** (Scaffold) | `RF_ECFP4_Phys` | 1.3379 | **-0.6111** | **-0.1391** | 0.8043 | 0.5164 | -0.0611 |

**核心结论**：
1. **骨架外推断崖式下降**：最近邻相似度由 `0.6998` 降至 `0.3826–0.3935`，线性/核方法（Ridge/SVR）在陌生骨架上完全失灵（$R^2 < 0$），仅非线性树集成（RF）保持有效排序（Spearman `0.542`，ROC-AUC `0.768`）；说明 **纯 2D 指纹难以完成陌生骨架绝对定量外推，必须引入 3D 口袋几何（EGNN）与结构对接/MD**。
2. **活性悬崖比例高**：全集检出 **76 个悬崖分子、81 对悬崖（近 20% 数据）**；Random 划分下 `RMSE_cliff (0.770)` 显著高于 `RMSE_non_cliff (0.566)`（+0.203 误差惩罚）。典型金属配位链长悬崖示例：
   - `CHEMBL4172924`（`O=C(CCNc1ccc(Cl)cc1Cl)NO`, $\mathrm{pIC}_{50}=7.30$） vs `CHEMBL4166733`（`O=C(CNc1ccc(Cl)cc1Cl)NO`, $\mathrm{pIC}_{50}=4.18$）：**仅相差 1 个 `-CH2-` 碳原子，活性剧变 3.12 个对数级（>1,300 倍！）**，Tanimoto = `0.714`。
3. **弹头 SAR 分布**：`hydroxamic_acid`（116 个，中位 5.182，活性率 60.3%）占绝对主导；`catechol`（56 个，活性率仅 16.1%）；**`sulfonamide`（13 个，中位 5.160，活性率 69.2%）** 是高潜力非羟肟酸替代弹头方向。

### 2.2 `9S33`（2026-09, 1.95 Å）双镍活性口袋图构建

自动解析 `9S33.pdb` B 链成功还原完整教科书级双镍配位壳层，并生成可直接输入 Stage-3 EGNN 的 `PocketComplexGraph`：
- **双 Ni²⁺ 间距**：**`3.490 Å`**
- **蛋白配位原子（≤ 2.6 Å）**：`KCX219.OQ1 (1.98 Å)`、`KCX219.OQ2 (2.04 Å)`（氨甲酰化赖氨酸桥联双镍）、`HIS136.NE2 (1.99 Å)`、`HIS138.NE2 (2.00 Å)`、`HIS248.ND1 (2.08 Å)`、`HIS274.NE2 (2.11 Å)`、`ASP362.OD1 (2.14 Å)`
- **配体 `FIA` 配位**：`O01(O) -> 2.19 Å` 直接螯合 Ni²⁺（27 个重原子）
- **图规模**：35 个口袋残基（6 Å 内），**199 个重原子节点**，**2,784 条边（≤ 4.5 Å）**

---

## 3. 子赛道 B：BabA 阻断热区结构映射与 IEDB 全量表位排序

### 3.1 关键结构纠错与 `4ZH7` / `7ZQT` / `5F7K` 空间交集发现

检查 `7ZQT.pdb` `COMPND` 记录发现其包含 **4 类蛋白链**：BabA（`A, E`）、结晶伴侣纳米抗体 **NB19**（`B, F`）、以及真正的**人源中和 IgG 抗体 AbBA**（VH `C, G` + VL `D, H`）。剔除伴侣纳米抗体 `B, F` 链后的纯化空间映射结果：

- **`4ZH7` Lewis b 结合位点**：16 个接触残基，16 株 UniProt BabA 平均保守性 **`0.8622`**（显著低于全蛋白均值 **`0.9446`**，量化验证了结合冠面临宿主免疫逃逸选择压）。
- **人源中和抗体 `AbBA` (`7ZQT` C/D/G/H)**：映射至 `4ZH7` 的 10 个接触残基中，**9 个直接与 Lewis b 结合位点重合（90% 重合！）**：`[191, 231, 233, 234, 242, 243, 244, 245, 246]`，平均保守性 **`0.8767`**。
- **纳米抗体 `Nb-ER19` (`5F7K`)**：结合在远端茎干区（19 个映射残基），与 Lewis b 及 `AbBA` **零重叠（`[]`）**，仅作结晶伴侣/非竞争参考。

### 3.2 Top BabA 抗逃逸阻断表位窗口 & 全量 IEDB Urease 协同候选

| 来源 | 区间 / 抗原 | 序列 | 关键证据 / 接触数 | 保守性 | 化学缺陷标志 | 综合评分 |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: |
| **BabA #1** | `4ZH7` **238–252** | **`GNTTGVSYTEITNKL`** | **5 Le^b + 5 人源 AbBA** | **0.9290** | `none` | **0.9335** |
| BabA #2 | `4ZH7` 228–242 | `SSKVVDSRADGNTTG` | 4 Le^b + 5 人源 AbBA | 0.8399 | `motif_DG,motif_DS` | 0.8822 |
| **BabA #3** | `4ZH7` **185–199** | **`YTYTCSGDGNNNCSS`** | **6 Le^b + 1 人源 AbBA**（二硫键冠环） | **0.9324** | `motif_DG` | 0.8650 |
| BabA #4 | `4ZH7` 220–234 | `GKSVTTTISSKVVDS` | 3 Le^b + 3 人源 AbBA | 0.9194 | `motif_DS` | 0.7972 |
| **UreB #1** | IEDB `P69996` | **`SIKEDVQF`** | **8 次实验阳性** | — | `none` | **0.7346** |
| **UreB #2** | IEDB `P69996` | **`SAINHALDVADKYDVQ`** | 5 次实验阳性 | — | `none` | **0.7332** |
| **UreB #6** | IEDB `P69996` | **`IEAGAIGFKIHEDWG`** | **9 次实验阳性** | — | `none` | 0.7250 |
| **UreA #8** | IEDB `P14916` | **`SVELIDIGGNRRIFGFNALVD`** | **18 次实验阳性** | — | `none` | 0.7214 |

> 已在 `data/metadata/stage2_baba_epitope_report.json` 中自动组装出首个 **BabA 阻断冠区（Top-3）+ UreB 保守实验表位（Top-4）** 协同多表位原型（不含佐剂净长 129 aa）。

---

## 4. 下一步进入 Stage-3 的清晰动作

1. **子赛道 A（本机可直接推进）**：安装轻量 `lightgbm` + `shap`，在 384 分子全集上补齐 LightGBM/SHAP 与 PyTorch/Chemprop D-MPNN 消融，并以 `9S33.pdb` 为受体做共晶配体 `FIA` 的重对接 RMSD < 2.0 Å 校验。
2. **子赛道 B（轻量云端 GPU 或本地 MPS）**：扩充临床东亚/西方 BabA 菌株序列（NCBI/BV-BRC 100+ 株）精化保守性，对 Top BabA 阻断表位（尤其 `238–252 GNTTGVSYTEITNKL` 与 `185–199` 构象环）接入 ESM-2 零样本突变约束 + DiscoTope-3.0 + 人蛋白质组 BLAST 脱靶筛查。
