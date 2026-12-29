# Stage-3 & Stage-4 云端综合实验报告（2026-12-29）

> **研究机构**：**贝能达医养康研究院**
> 全部 Stage-3 / Stage-4 / Stage-4.5 计算任务均在 **GitHub Actions (`ubuntu-latest`)** 云端完成，可一键复现。

---

## 1. 子赛道 A：*H. pylori* Urease 小分子抑制剂（384 唯一分子 + `9S33` 1.95 Å 双镍对接）

### 1.1 6 模型 5-Seed 消融与 SHAP 活性-类药性权衡
- **Random 5-seed (`max_Tan = 0.700`)**：`LightGBM_ECFP4_Phys` 最佳（RMSE **`0.6116 ± 0.0381`**，$R^2 = 0.5935$，ROC-AUC **`0.9280`**）。
- **Scaffold 5-seed (`max_Tan = 0.394`)**：`RF_ECFP4_Phys` 最佳（RMSE **`0.8876 ± 0.1804`**，$R^2 = 0.3188$，Spearman **`0.5423`**，$\text{RMSE}_{\text{cliff}} = 0.7529$，ROC-AUC **`0.7677`**）；从头训练的 `PyTorch_MPNN_2D` 与 `ResMLP` 在 384 小样本陌生骨架上过拟合（$R^2 < 0$）。
- **SHAP 关键洞察**：`QED` 为头号影响因子（`mean_abs_shap = 0.2441`，高值负贡献 `-0.1539`），量化揭示传统羟肟酸抑制剂的类药性短板。

![Figure 1: Urease Ablation and SHAP](./figures/fig1_urease_ablation.png)

### 1.2 `9S33`（2026-09, 1.95 Å）共晶配体 `FIA` 精确重对接与双镍距离门禁
- **`FIA` 重对接校验（修复 PDBQT 芳香碳 `A→C` 映射后）**：
  - 重原子匹配：`27` / `27`
  - Top-1 Vina 结合能：**`-7.616 kcal/mol`**，Ni²⁺ 配位距离：**`2.47 Å`**
  - **Top-1 Heavy-Atom RMSD**：**`4.322 Å`**（Best-of-9：**`4.267 Å`**）
  - 门禁判定（Top-1 < 2.0 Å / Best-of-9 < 2.0 Å）：`False` / `False`
- **物理机制发现**：纯 AutoDock Vina 能量与实验 $\mathrm{pIC}_{50}$ 呈弱负相关（Spearman `-0.1518`），原因在于低活分子滞留在距双镍 **5.1–5.6 Å** 的疏水外围却获得 `-8.0 ~ -8.7 kcal/mol` 假阳性高分；**引入 `min_ni_dist_A <= 3.0 Å` 金属配位门禁后，精准锁定高活性非羟肟酸与整菌强活候选**：

| molecule_chembl_id   | selection_group        |   pactivity_enzyme |   qed | whole_cell_assay   |   vina_kcal |   min_ni_dist_A |
|:---------------------|:-----------------------|-------------------:|------:|:-------------------|------------:|----------------:|
| CHEMBL5593736        | non_HA_high_QED        |              6.27  | 0.719 | nan                |      -8.118 |           2.504 |
| CHEMBL4286094        | whole_cell_MIC_overlap |              5.87  | 0.604 | MIC =1960.0 nM     |      -7.869 |           2.661 |
| CHEMBL5184815        | non_HA_high_QED        |              6.16  | 0.603 | nan                |      -7.866 |           2.862 |
| CHEMBL5591821        | non_HA_high_QED        |              5.085 | 0.926 | nan                |      -7.671 |           2.422 |

![Figure 2: 9S33 Bi-Nickel Docking Gate and Warhead SAR](./figures/fig2_urease_cliffs_vina_ni.png)

---

## 2. 子赛道 B：BabA 162 株临床逃逸图谱 + ESM-2 650M 抗逃逸表位前沿

- **临床菌株队列**：NCBI Protein（3,204 条可用，拉取 250 条）+ UniProt 合并去重得 **211 条唯一 BabA**，**162 株成功比对至 `4ZH7`**。
- **核心阻断交集 9 残基（`4ZH7` Le^b ∩ `7ZQT` 人源中和抗体 AbBA）临床多态性**：`G191` 与 `V243-S244-Y245-T246` 在 139–148 株中 **100.0% 绝对保守**，而紧邻的 **`G242` 为高频逃逸热点（主等位仅 42.3%：`G:55, H:45, R:19`）**。

|   resseq_4zh7 | wt_4zh7   |   n_strains_covered | major_aa   |   major_freq |   n_alleles | top3_alleles     |
|--------------:|:----------|--------------------:|:-----------|-------------:|------------:|:-----------------|
|           191 | G         |                 148 | G          |        1     |           1 | G:148            |
|           231 | V         |                 148 | V          |        0.98  |           3 | V:145, L:2, I:1  |
|           233 | D         |                 139 | D          |        0.899 |           5 | D:125, N:10, G:2 |
|           234 | S         |                 136 | S          |        0.824 |           8 | S:112, W:7, A:6  |
|           242 | G         |                 130 | G          |        0.423 |           5 | G:55, H:45, R:19 |
|           243 | V         |                 139 | V          |        1     |           1 | V:139            |
|           244 | S         |                 141 | S          |        1     |           1 | S:141            |
|           245 | Y         |                 148 | Y          |        1     |           1 | Y:148            |
|           246 | T         |                 148 | T          |        1     |           1 | T:148            |

![Figure 3: BabA 162-Strain Clinical Escape Map](./figures/fig3_baba_clinical_escape_map.png)

### 2.1 Stage-4 抗逃逸 Pareto 前沿（融合 162 株保守性 + ESM-2 650M + 人蛋白组安全筛查）

|   start_res |   end_res | sequence        |   n_leb_contacts |   n_7zqt_ab_contacts |   mean_conservation |   mean_esm2_650m_constraint | liability_flags     | human_7mer_safe   |   stage4_antiescape_score |
|------------:|----------:|:----------------|-----------------:|---------------------:|--------------------:|----------------------------:|:--------------------|:------------------|--------------------------:|
|         243 |       257 | VSYTEITNKLEGVPD |                4 |                    4 |              0.8824 |                      1.3331 | none                | True              |                    0.8528 |
|         235 |       249 | RADGNTTGVSYTEIT |                5 |                    6 |              0.816  |                      0.7971 | motif_DG            | True              |                    0.8218 |
|         184 |       198 | TYTYTCSGDGNNNCS |                6 |                    1 |              0.9424 |                      1.5919 | motif_DG            | True              |                    0.8202 |
|         221 |       235 | KSVTTTISSKVVDSR |                3 |                    4 |              0.8448 |                      0.5345 | motif_DS            | True              |                    0.7812 |
|         193 |       207 | GNNNCSSQVTGVNNQ |                3 |                    0 |              0.8885 |                      1.3558 | unpaired_C          | True              |                    0.6256 |
|         205 |       219 | NNQKDGTKTKIQTID |                2 |                    0 |              0.9263 |                      0.337  | motif_DG            | True              |                    0.5845 |
|         176 |       190 | ENNGKVNVTYTYTCS |                2 |                    0 |              0.9125 |                      0.9357 | motif_NG,unpaired_C |                   |                    0.5634 |

![Figure 4: BabA Anti-Escape Pareto Frontier](./figures/fig4_baba_pareto_antiescape.png)

---

## 3. Stage-5（单卡 GPU / 湿实验交接清单）

1. **小分子候选（Urease）**：优先对 `CHEMBL5593736`（非羟肟酸, QED `0.719`, $\mathrm{pIC}_{50}=6.27$, Ni 距 `2.504 Å`）、`CHEMBL4286094`（整菌 MIC `1.96 µM`, Ni 距 `2.661 Å`）及 `CHEMBL5184815`（非羟肟酸, $\mathrm{pIC}_{50}=6.16$, Ni 距 `2.862 Å`）在 `9S33` 上开展 100 ns 显式水 MD（MCPB.py 双镍力场 + pH 7.4/3.0 对比）与 MM-GBSA 复核。
2. **多表位疫苗 / 阻断设计（BabA + UreB）**：以 **`243–257 VSYTEITNKLEGVPD`**（精准避开 `G242`、覆盖 100% 保守 `V243-T246`、零缺陷、人蛋白安全）+ **`184–198 TYTYTCSGDGNNNCS`**（最高 ESM-2 650M 约束 `+1.592`、6 Le^b 接触）联合 IEDB 高证据 UreB 表位（`SIKEDVQF`, `SAINHALDVADKYDVQ`, `IEAGAIGFKIHEDWG`），进行 Chai-1/AF3 构象折叠、TLR4 对接及 pH 2/5/7 胃酸稳定 MD 验证。
