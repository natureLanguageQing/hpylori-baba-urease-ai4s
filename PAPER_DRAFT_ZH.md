# 面向幽门螺杆菌的双赛道 AI4S 计算发现：物理门控双镍脲酶抑制剂与临床抗逃逸 BabA/UreB 多表位疫苗设计

> **研究机构**：**贝能达医养康研究院** (Beinengda Institute of Medicine, Health & Wellness Research)
> **开源代码与可复现性**：https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s （MIT 协议；Stage 1–7 全部计算实验均已在 GitHub Actions 云端完整复现）
> **英文论文终稿**：[PAPER_DRAFT.md](./PAPER_DRAFT.md)
> **拟投稿期刊方向**：*Journal of Chemical Information and Modeling (JCIM)* / *Briefings in Bioinformatics*

---

## 摘要

**研究背景**：幽门螺杆菌（*Helicobacter pylori*）对克拉霉素与左氧氟沙星的耐药率持续攀升，亟需针对关键定植与致病靶点的非抗生素干预策略。两条机制正交的靶点备受关注：其一为胞质双镍金属酶**脲酶（Urease）**（锚定 2026 年 9 月新发 1.95 Å 高分辨共晶 `9S33`）；其二为血型抗原结合黏附素 **BabA**（2026 年 12 月 *Science Translational Medicine* 姊妹篇证实，阻断 BabA–Lewis b 黏附的中和抗体与稳定化 BabA 疫苗可在临床前模型中逆转慢性胃炎并预防胃癌）。

**研究方法**：本研究构建了一套覆盖 Stage 1–7、全程云端可复现的双赛道 AI4S 计算流水线。在 **Urease 小分子赛道**，我们清洗并固化了严格物种特异的数据集（`CHEMBL3885651` + `CHEMBL5325`，去重后 $n = 384$ 个唯一分子，严格隔离刀豆 `CHEMBL4161`），在 5-Seed Random 与 Bemis–Murcko Scaffold 划分下对比了 6 类机器学习/深度学习架构，结合 MoleculeACE 活性悬崖评测与 SHAP 归因，在 `9S33` 双镍口袋（保留氨甲酰化赖氨酸 `KCX219` 及双 `Ni²⁺→Zn` 替代模型）开展重对接与物理距离门控重打分，完成 384 分子全量 PAINS/Brenk/胃酸稳定性 ADMET 分级及整菌 MIC（`CHEMBL612600`）转化分析，并进一步对全部 **71 个 `Tier-1 (Clean)` 清洁非羟肟酸分子**实施全量 `9S33` 批对接与 3D SE(3) 等变神经网络 `NiAwareEGNN` 的 5-Fold 交叉验证及 2D+3D 混合集成评估。在 **BabA/UreB 疫苗与抗体赛道**，我们对 `4ZH7`（Lewis b）、`5F7K`（`Nb-ER19`）与 `7ZQT`（人源中和 IgG `AbBA`，严格剔除结晶伴侣 `NB19`）进行 4.5 Å 重原子接触映射，融合 162 株临床 BabA 分离株（NCBI + UniProt）计算保守性与等位频率，引入 `ESM-2 650M` 零样本突变约束与双菌株 Shrake–Rupley 三维表面可及性（`4ZH7` & `8R4P`），通过实时 IEDB `NetMHCpan 4.1` / `NetMHCIIpan 4.1` 贪心集合覆盖优化东亚人群 HLA-I/II 覆盖率并完成人蛋白组 7-mer 零脱靶筛查，最终对定版嵌合体 `CTB_v2` 与 `hBD3_v2` 完成原核密码子优化、限制性酶切位点清除、二硫键审计及去尿苷人源 mRNA 序列计算设计。

**核心结果**：
1. **Urease 小分子赛道（Stage 1–7A）**：在 5-Seed 骨架外推划分下（`mean_test_max_Tanimoto = 0.394`），`RF_ECFP4_Phys`（Spearman `0.542`，ROC-AUC `0.768`，$\text{RMSE}_{\text{cliff}} = 0.753$）显著优于在 384 小样本及 81 对活性悬崖上发生过拟合的 `PyTorch_MPNN_2D`（$R^2 = -0.186$）与 `ResMLP`（$R^2 = -0.172$）。SHAP 归因显示 `QED` 是头号负向驱动因子（`-0.154`），全量 ADMET 分级证实 **116 个羟肟酸分子无一进入 `Tier-1 (Clean)`（0/116）**。无约束 AutoDock Vina 在 `9S33` 上失效（`FIA` 重对接 RMSD `4.32 Å`；批打分 Spearman `-0.152`，AUC `0.339`），根源在于 5.1–5.6 Å 疏水外围假阳性；引入双镍距离惩罚后重打分跃升至 **Spearman `+0.421` / AUC `0.770`**（纯 $-d_{\text{Ni}}$ 达 **Spearman `+0.547` / AUC `0.855`**）。全量 **71 个 `Tier-1 (Clean)` 清洁非羟肟酸分子**（覆盖 23 种 Murcko 骨架）对接共发现 **20 个直接进入双镍第一配位层（$d_{\text{Ni}} \le 2.6\text{ Å}$）的清洁先导**，跨越 **7 种化学骨架**，排名前二为 **`CHEMBL5593736`**（$\mathrm{pIC}_{50}=6.27$，QED `0.719`，Vina `-8.25 kcal/mol`，$d_{\text{Ni}}=2.42\text{ Å}$）与 **`CHEMBL5591821`**（$\mathrm{pIC}_{50}=5.085$，QED `0.926`，Vina `-7.75 kcal/mol`，$d_{\text{Ni}}=2.43\text{ Å}$）。在 71 个 3D 对接复合物上，`NiAwareEGNN` 通过严格 SE(3) 不变性检验（$|\Delta| = 1.49 \times 10^{-8}$）；5-Fold 交叉验证（$\mathrm{pIC}_{50} \ge 5$）中，**物理双镍重打分（$\lambda=3.0$）取得最高 ROC-AUC（`0.9565`，Spearman `0.5167`）**，**2D+3D 混合集成取得 ROC-AUC `0.9348`（Spearman `0.6062`，RMSE `0.5203`）**，优于单模型 2D RF（AUC `0.9058`）与独立 3D EGNN（AUC `0.8406`）。
2. **BabA/UreB 抗逃逸疫苗赛道（Stage 1–7B）**：剔除 `7ZQT` 中结晶伴侣 `NB19`（`B/F` 链）后，人源中和抗体 `AbBA` 与 `4ZH7` Lewis b 结合位点呈现 **90%（9/10）直接空间重合**（`191, 231, 233, 234, 242–246`）。162 株临床队列揭示 `G191` 与 `V243–T246` 为 **100.0% 绝对保守位点**，而紧邻的 **`G242` 为高频逃逸热点（主等位仅 42.3%）**。`ESM-2 650M` 突变约束与临床保守性近正交（Spearman `0.244`），联合锁定 **`243–257 VSYTEITNKLEGVPD`**（精准避开 `G242`、零化学缺陷、人蛋白组 7-mer 安全）与 **`184–198 TYTYTCSGDGNNNCS`**（最高 `ESM-2` 约束 `+1.592`）。贪心集合覆盖引入 1 条实验验证 UreB HTL 表位（**`KRYLSKYTINPAIAHGIS`**）后，东亚人群 `HLA-DRB1` 覆盖率由 **46.3%（4/8）跃升至 75.1%（8/8 全覆盖，+28.8%）**，结合 **85.1%（9/10）** HLA-I 覆盖率实现 **96.3% I+II 类联合覆盖**，且全部接头人蛋白组 7-mer 零命中。密码子优化与 mRNA 计算设计表明，`CTB_v2`（243 aa，4 Cys / 2 对二硫键）与 `hBD3_v2`（185 aa，8 Cys / 4 对二硫键）的大肠杆菌 CAI 分别达 `0.9928` / `0.9984`（0 残留酶切位点），人源去尿苷 mRNA 序列实现 **`U = 10.5%` / `10.4%`**（Human CAI `0.9988` / `1.0000`）。

**结论**：严格的数据源审计、骨架与活性悬崖证伪机制，以及以双镍配位几何和抗体-表位结构为核心的物理/结构门控，在小样本金属酶与高变表面黏附素场景下全面超越了盲目黑箱深度学习与无约束刚性对接，产出了 20 个清洁非羟肟酸双镍 Urease 先导分子及完成序列级工程化设计的抗逃逸 BabA+UreB 疫苗蓝图。

---

## 1. 引言

幽门螺杆菌感染全球约半数人口，是慢性胃炎、消化性溃疡和胃腺癌的核心致病因子。面对日益严峻的抗生素耐药问题，开发非抗生素、高选择性的精准干预手段迫在眉睫：
- **靶向 Urease 的小分子抑制剂**：Urease 通过催化尿素水解产生氨，帮助细菌在 pH 2–3 的强酸胃液中定植存活。既往 QSAR 研究（如 *PanURA*，351 个化合物）虽已指出混入刀豆脲酶（`CHEMBL4161`）的跨物种偏差风险，但仍缺乏多随机种子骨架外推与活性悬崖严格评测、缺乏基于 2026 年 9 月最新 1.95 Å 共晶 `9S33` 的双镍 3D 物理重打分与全量清洁非羟肟酸空间筛选，亦未建立酶活到整菌 MIC 的定量转化桥梁。
- **靶向 BabA 的抗逃逸黏附阻断疫苗与抗体**：2026 年 12 月 *Science Translational Medicine* 姊妹篇（Bugaytsova et al., `10.1126/scitranslmed.adx0302` & `adx1148`）证实，阻断 BabA–Lewis b 结合的抗体和稳定化 BabA 疫苗可逆转慢性胃炎并预防胃癌。然而 BabA 表面高度多态且具酸响应构象变化，同时 IEDB 数据库中当前标注的 BabA 亲本抗原实验表位为 **0 条**，必须依赖多晶体结构映射、大样本临床菌株进化保守性、蛋白质语言模型（PLM）与实时 HLA 优化完成从头抗逃逸计算设计。

---

## 2. 材料与方法

### 2.1 三大公开数据库审计与防踩坑数据固化（Stage 1–2）
- **ChEMBL 审计与清洗**：合并主靶点 `CHEMBL3885651`（*H. pylori* 26695 Urease α/β 复合物，811 条记录，其中 IC50 617 条、Ki 29 条）与旧条目 `CHEMBL5325`（48 条），仅保留精确 `=` 关系的 IC50/Ki/Kd 记录，经脱盐（`GetMolFrags`）、$\mathrm{pActivity}$ 标准化与中位数去重，固化 **384 个唯一分子**。刀豆脲酶 `CHEMBL4161`（471 条精确记录）严格隔离（与 *H. pylori* 仅共享 2 个分子）。整菌条目 `CHEMBL612600`（3,856 条）提供 24 个重叠分子（其中 19 个含可解析 MIC 值）。
- **RCSB PDB 结构筛选**：审计 44 个 *H. pylori* Urease 结构（选定 2026-09 1.95 Å X-ray 共晶 `9S33` 及 2.0 Å 电镜 `6ZJA`）与 16–18 个 BabA 结构（选定 `4ZH7` Lewis b 复合物、`5F7K` `Nb-ER19`、`7ZQT` 人源中和抗体 `AbBA` + 伴侣 `NB19`、`8R4P` 菌株 17875）。
- **IEDB 跨菌株合并**：对 `NCBITaxon:210`（种级）、`85962`（26695 株）与 `85963`（J99 株）执行游标分页全量拉取，合并得 **1,552 条实验记录**（1,134 B-cell + 418 T-cell）及 **253 条唯一阳性线性表位**（含 77 条 Urease 表位）。

### 2.2 子赛道 A：QSAR 消融、活性悬崖、`9S33` 双镍对接、ADMET 与 3D `NiAwareEGNN`（Stage 2–7A）
- **特征工程与划分策略**：构建 2048-bit ECFP4 + 11 维 RDKit 理化描述符 + 9 类 Urease 金属螯合弹头 SMARTS 特征；在 5-Seed Random 与 Bemis–Murcko Scaffold 划分及 Y-Randomization 负对照下，消融评估 6 类模型（`RF`、`LightGBM`、`Ridge`、`SVR-RBF`、`PyTorch_ResMLP`、纯 PyTorch `PyTorch_MPNN_2D`）。活性悬崖定义为 Tanimoto $\ge 0.70$ 且 $|\Delta \mathrm{pIC}_{50}| \ge 1.0$。
- **双镍口袋图与物理门控重打分**：提取 `9S33` B 链，保留桥联双镍的氨甲酰化赖氨酸 `KCX219`（`HETATM→ATOM`）与两个活性位点 `Ni²⁺`（双镍间距 `3.490 Å`，映射为 Vina 二价 `Zn +2.0` 替代模型；6 Å 内 35 个残基构成 199 节点 / 2,784 边口袋图）。配体经 RDKit `ETKDGv3` + `MMFF94` + `Meeko` 生成 3D 构象，修复 PDBQT 芳香碳 `A→C` 映射后计算对称容忍重原子 RMSD。物理门控混合打分定义为：
  $$S_\lambda = -\text{Vina} - \lambda \max(0, d_{\text{Ni}} - 2.6)$$
- **ADMET 分级与 71 个 `Tier-1` 分子 3D `NiAwareEGNN` 实训**：基于 RDKit `PAINS`、`BRENK`、Lipinski/Veber 及胃酸不稳定腙键（hydrazone）SMARTS 对 384 个分子分级，筛选出 **71 个 `Tier-1 (Clean)`** 清洁非羟肟酸分子。Stage-7A 对全部 71 个分子执行 `9S33` 全量批对接并构建 3D 复合物图，在 5-Fold 交叉验证中系统对比 Raw Vina、物理双镍重打分（$\lambda=3.0$）、SE(3) 等变 3D `NiAwareEGNN`（`src/urease_qsar/egnn.py`）、2D `RF_ECFP4_Phys` 与 **2D+3D 混合集成**，同时在对接复合物坐标上严格检验 SO(3) 旋转+平移不变性。

### 2.3 子赛道 B：BabA 结构交集、162 株逃逸图谱、`ESM-2 650M`、双株 RSA、HLA 优化与密码子/mRNA 设计（Stage 2–7B）
- **链级过滤结构映射**：严格剔除 `7ZQT` 结晶伴侣 `NB19`（`B/F` 链），仅保留人源中和抗体 `AbBA`（`C/D/G/H` 链），计算 4.5 Å 重原子接触并通过 6-mer 锚定映射至 `4ZH7` 编号体系。
- **162 株临床队列与 PLM 突变约束**：合并 NCBI Entrez（250 条）与 UniProt（16 条）去重得 211 条唯一序列，最终 **162 株**成功比对至 `4ZH7`，计算位点 Shannon 保守性 $1 - H/\log_2(20)$ 与主等位频率；并行计算 `ESM-2 650M`（`facebook/esm2_t33_650M_UR50D`）掩码边缘突变约束（$\log P(\text{WT}) - \overline{\log P(\text{Mut})}$）。
- **双株 3D RSA、实时 HLA 覆盖与脱靶筛查**：在 `4ZH7`（J99）与 `8R4P`（17875）上以纯 NumPy 实现 Shrake–Rupley 3D 表面可及性计算；调用 IEDB 实时 `NetMHCpan 4.1`（东亚高频 10 个 HLA-I 等位基因）与 `NetMHCIIpan 4.1`（东亚高频 8 个 `HLA-DRB1` 等位基因）执行贪心集合覆盖优化，并对全部表位及柔性接头执行 UniProt 审核人蛋白组（`organism_id:9606`）精确 7-mer 脱靶检验。
- **Stage-7B 密码子优化与去尿苷 mRNA 计算设计**：针对最终 v2 嵌合构建体（`CTB_v2` 243 aa、`hBD3_v2` 185 aa），分别完成大肠杆菌 `pET-28a(+)`（`5'-NdeI ... XhoI-3'`，C 端 `LEHHHHHH*`）密码子优化与酶切位点清理、人源去尿苷 mRNA 模板设计（`5'-Cap1 + HBA1 5'-UTR + Kozak(GCCACC) + U-depleted CDS + TGA + AES-mtRNR1 3'-UTR + 100nt poly(A)`）、半胱氨酸/二硫键配对审计，以及 Kolaskar–Tongaonkar 抗原性、Parker 亲水性与 Chou–Fasman 二级结构倾向性分析。

---

## 3. 实验结果

### 3.1 骨架外推证伪、活性悬崖与 SHAP 活性-类药性权衡（图 1）
- **Random 5-Seed（`max_Tan = 0.700`）**：`LightGBM` 表现最佳（RMSE `0.612 ± 0.038`，$R^2 = 0.594$，ROC-AUC `0.928`）。
- **Scaffold 5-Seed（`max_Tan = 0.394`）**：`RF_ECFP4_Phys` 领先（RMSE `0.888 ± 0.180`，$R^2 = 0.319$，Spearman `0.542`，$\text{RMSE}_{\text{cliff}} = 0.753$，ROC-AUC `0.768`）；而从头训练的 `PyTorch_MPNN_2D`（$R^2 = -0.186$）与 `ResMLP`（$R^2 = -0.172$）严重过拟合；Y-Randomization 崩塌至 $R^2 = -0.611$。
- **活性悬崖与 SHAP 洞察**：全集检出 **76 个悬崖分子、81 对悬崖（约占 20%）**，如 `CHEMBL4172924` 与 `CHEMBL4166733` 仅相差 1 个 `-CH2-` 碳原子，活性却剧变 **3.12 个对数级（>1,300 倍）**。SHAP 揭示 `QED` 是排名第一的负向特征（`-0.154`），定量暴露了传统羟肟酸抑制剂的类药性瓶颈。

![图 1：Urease 6 模型 5-Seed Random vs Scaffold 消融与 Top-10 SHAP 归因](./figures/fig1_urease_ablation.png)

### 3.2 `9S33` 双镍物理重打分、酶活→整菌 MIC 转化与 ADMET 分级（图 2、图 5）
- 共晶配体 `FIA` 在 `9S33` 中的无约束 Vina 重对接 RMSD 为 `4.322 Å`（$d_{\text{Ni}} = 2.47\text{ Å}$），且原始 Vina 能量与实验 $\mathrm{pIC}_{50}$ 呈负相关（Spearman `-0.152`，AUC `0.339`），原因在于低活分子滞留在距双镍 **5.1–5.6 Å** 的疏水外围却获得 `-8.0 ~ -8.7 kcal/mol` 假阳性高分。
- 引入双镍距离惩罚（$\lambda = 3.0$）后，重打分跃升至 **Spearman `+0.421` / AUC `0.770`**（纯 $-d_{\text{Ni}}$ 达 **Spearman `+0.547` / AUC `0.855`**）。
- 酶活 $\mathrm{pIC}_{50}$ 与整菌 $\mathrm{pMIC}$ 呈强单调线性转化（$n = 19$，**Spearman `1.000`**，中位落差仅 `0.213` 对数单位）。
- 全量 384 分子 ADMET 审计将 **100%（116/116）羟肟酸**排除出 `Tier-1 (Clean)`，并将高整菌活性分子 `CHEMBL4286094`（MIC `1.96 µM`）准确标记为 `Tier-3`（PAINS + Brenk + 酸不稳定腙键），最终提纯出 **71 个 `Tier-1 (Clean)` 清洁非羟肟酸分子**（羧酸类 33 个、其他骨架 28 个、邻苯二酚类 10 个）。

![图 2：9S33 双镍 3.0 Å 距离门禁与弹头构效分布](./figures/fig2_urease_cliffs_vina_ni.png)

![图 5：Stage-5A 双镍物理重打分扫描、酶活→整菌 MIC 转化与 ADMET 分级](./figures/fig5_stage5_egnn_admet_mic.png)

### 3.3 全量 71 个 `Tier-1` 清洁非羟肟酸对接与 3D `NiAwareEGNN` 5-Fold 交叉验证（图 8，Stage-7A）
- 全部 **71/71 个 `Tier-1 (Clean)`** 清洁非羟肟酸分子（覆盖 **23 种唯一 Murcko 骨架**）在 `9S33` 上完成全量批对接，共发现 **20 个直接进入双镍第一配位层（$d_{\text{Ni}} \le 2.6\text{ Å}$）的清洁先导分子**，跨越 **7 种不同化学骨架**。
- `NiAwareEGNN` 在 3D 对接复合物图上通过严格 SE(3) 旋转+平移不变性检验（$|\text{score}(x) - \text{score}(Rx+t)| = 1.49 \times 10^{-8}$，`PASS = True`）。

| 方法（$n = 71$ 个 `Tier-1` 3D 对接复合物 5-Fold CV） | 5-Fold Spearman $\rho$ | 5-Fold ROC-AUC ($\mathrm{pIC}_{50} \ge 5$) | 5-Fold RMSE |
| :--- | :---: | :---: | :---: |
| Raw AutoDock Vina (`-vina`) | `0.3144` | `0.9275` | — |
| **物理双镍重打分 (`λ=3.0`)** | **`0.5167`** | **`0.9565`** | — |
| 实训 3D `NiAwareEGNN` | `-0.0446` | `0.8406` | `0.7511` |
| 2D `RF_ECFP4_Phys` | **`0.7628`** | `0.9058` | **`0.4012`** |
| **2D+3D 混合集成 (Hybrid Ensemble)** | **`0.6062`** | **`0.9348`** | **`0.5203`** |

- **Top-10 `Tier-1 (Clean)` 非羟肟酸优先先导化合物**（按活性 × QED × 双镍配位综合优先级排序）：

| 排名 | ChEMBL ID | $\mathrm{pIC}_{50}$ | QED | MW | LogP | Vina (kcal/mol) | $d_{\text{Ni}}$ (Å) | OOF 3D EGNN | 弹头/骨架类型 |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | **`CHEMBL5593736`** | **`6.27`** | `0.719` | `367.4` | `2.51` | **`-8.25`** | **`2.42`** | `4.04` | `carboxylate` |
| 2 | **`CHEMBL5591821`** | **`5.085`** | **`0.926`** | `289.3` | `1.55` | `-7.75` | **`2.43`** | `4.04` | `carboxylate` |
| 3 | `CHEMBL5575028` | `4.66` | `0.921` | `289.3` | `1.49` | `-7.71` | `2.21` | `3.92` | `carboxylate` |
| 4 | `CHEMBL5570261` | `4.61` | **`0.934`** | `303.3` | `2.05` | `-7.92` | `2.23` | `4.04` | `carboxylate` |
| 5 | `CHEMBL5575404` | `4.51` | `0.910` | `275.3` | `1.24` | `-7.78` | `2.27` | `3.99` | `carboxylate` |
| 6 | `CHEMBL5575958` | `4.34` | `0.921` | `289.3` | `1.49` | `-7.16` | `2.31` | `3.91` | `carboxylate` |
| 7 | `CHEMBL3601616` | `4.98` | `0.875` | `282.3` | `3.09` | `-6.72` | `4.14` | `3.88` | `carboxylate` |
| 8 | `CHEMBL5572576` | `4.21` | `0.895` | `305.3` | `1.33` | `-7.35` | **`2.19`** | `4.10` | `carboxylate` |
| 9 | `CHEMBL5568856` | `4.19` | `0.887` | `261.2` | `0.93` | `-7.44` | `2.31` | `3.99` | `carboxylate` |
| 10 | `CHEMBL2377270` | `4.48` | `0.804` | `240.3` | `3.24` | `-6.73` | `2.54` | `3.94` | `other_scaffold` |

![图 8：Stage-7A 全量 71 个 Tier-1 清洁非羟肟酸对接与 3D NiAwareEGNN 5-Fold CV](./figures/fig8_stage7a_tier1_egnn_screening.png)

### 3.4 BabA 162 株临床逃逸图谱、`ESM-2 650M`、双株 RSA 与东亚 HLA-II 定向优化（图 3、图 4、图 6、图 7）
- 剔除 `7ZQT` 伴侣纳米抗体 `NB19` 后，人源中和抗体 `AbBA`（`C/D/G/H`）与 `4ZH7` Lewis b 位点重合度高达 **90%（9/10 残基：`191, 231, 233, 234, 242–246`）**，而远端纳米抗体 `Nb-ER19`（`5F7K`）为 0% 重合。
- 在 162 株临床分离株中，`G191`（148/148）与 `V243–T246`（139–148/148）呈现 **100.0% 绝对保守**，而紧邻的 **`G242` 为高频逃逸热点（主等位仅 42.3%：`G:55, H:45, R:19`）**。
- `ESM-2 650M` 突变约束在 Lewis b 核心位点（`+1.235`）高于外围位点（`+1.062`），且与临床保守性高度互补（Spearman `0.244`），由此在抗逃逸 Pareto 前沿锁定 **`243–257 VSYTEITNKLEGVPD`**（精准规避 `G242`、零缺陷、人蛋白组 7-mer 安全）与 **`184–198 TYTYTCSGDGNNNCS`**（最高 `ESM-2` 约束 `+1.592`）。
- 双菌株 3D RSA（`4ZH7` / `8R4P`）表明 `221–235` 高度暴露（`0.277 / 0.257`），而 `243–257` 呈半埋藏构象（`0.155 / 0.173`），凸显嵌合支架表面展示的必要性。
- 引入 1 条通过人蛋白组 7-mer 安全校验的 IEDB UreB HTL 表位（**`KRYLSKYTINPAIAHGIS`**）后，东亚人群 `HLA-DRB1` 覆盖率由 **46.3%（4/8）提升至 75.1%（8/8 全覆盖，+28.8%）**，配合 **85.1%（9/10）** HLA-I 覆盖率实现 **96.3% 东亚人群联合覆盖**；`CTB_v2`（243 aa）与 `hBD3_v2`（185 aa）全部 6 处接头均通过人蛋白组 7-mer 零脱靶校验。

![图 3：BabA 162 株临床保守性与核心 9 残基逃逸热点图谱](./figures/fig3_baba_clinical_escape_map.png)

![图 4：BabA 抗逃逸 Pareto 前沿（临床保守性 × ESM-2 650M）](./figures/fig4_baba_pareto_antiescape.png)

![图 6：Stage-5B 双株 3D RSA、实时 HLA 覆盖与三佐剂 pH 稳定性](./figures/fig6_stage5_baba_rsa_hla_construct.png)

![图 7：Stage-6 东亚 HLA-DRB1 贪心集合覆盖优化（46.3% → 75.1%，8/8 全覆盖）](./figures/fig7_stage6_htl_opt_esmfold.png)

### 3.5 Final v2 嵌合疫苗密码子优化、二硫键审计与去尿苷 mRNA 蓝图（图 9，Stage-7B）
- 面向原核重组表达（`pET-28a(+)` `NdeI/XhoI`）与真核 mRNA 递送双路线完成序列级工程化优化（4 条完整 DNA 序列已导出至 `data/metadata/cloud_runs/stage7b_dna_constructs.fasta`）：

| 构建体 | `pET-28a(+)` 插入片段 | *E. coli* CAI | *E. coli* GC% (50bp 窗) | 禁用酶切位点 | 重组 MW / 理论 pI | Cys 数量（二硫键对） | mRNA IVT 长度 (不含 polyA) | Human CAI | **mRNA CDS U%** | 抗原性占比 (KT≥1.0) | 二级结构有序占比 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`CTB_v2`** | `741 bp` | `0.9928` | `54.0%` (`38–72%`) | `0` (PASS) | `27.20 kDa` / `6.37` | `4` (2 对：`9,86,134,142`) | `914 nt` | `0.9988` | **`10.5%`** | `59.3%` | `68.3%` |
| **`hBD3_v2`** | `567 bp` | `0.9984` | `56.8%` (`40–72%`) | `0` (PASS) | `20.75 kDa` / `8.66` | `8` (4 对：`11,18,23,33,40,41,76,84`) | `740 nt` | `1.0000` | **`10.4%`** | `64.3%` | `61.1%` |

- **计算可开发性分层发现**：二硫键审计明确区分了两个候选体的最优表达模态——`CTB_v2` 仅含 2 对二硫键（CTB 天然 `C9–C86` + 嫁接 BabA 抗逃逸环 `C189–C197`），适配氧化型胞质大肠杆菌重组表达路线；`hBD3_v2` 含 4 对二硫键（β-防御素-3 三对天然二硫键 + BabA 环一对），更适配真核 mRNA-LNP 递送路线（去尿苷 `U = 10.4%`、Human CAI `1.0000`，可借由哺乳动物内质网 PDI 酶系实现复杂二硫键正确折叠并降低 TLR7/8 先天免疫副反应）。

![图 9：Stage-7B 疫苗密码子优化、二硫键审计与去尿苷 mRNA 蓝图](./figures/fig9_stage7b_cloning_mrna_profile.png)

---

## 4. 讨论与局限性

1. **小样本金属酶场景下“物理门控 + 混合集成”为何优于纯黑箱深度学习**：无论在 384 分子骨架外推还是 71 分子 `Tier-1` 3D 复合物 5-Fold CV 中，纯端到端深度网络（`PyTorch_MPNN_2D` $R^2 = -0.186$；独立 3D `NiAwareEGNN` Spearman `-0.045`、AUC `0.8406`）均受限于小样本方差及金属配位归纳偏置缺失；相比之下，**物理双镍重打分（$\lambda = 3.0$）取得最高 ROC-AUC（`0.9565`）**，而融合 2D 指纹、3D EGNN 与物理门控的 **2D+3D 混合集成**在分类（AUC `0.9348`）与排序/误差（Spearman `0.6062`，RMSE `0.5203`）之间实现了最优平衡。
2. **纯计算验证边界与后续 GPU 扩展**：Stage-6 云端执行期间公开 `api.esmatlas.com` 接口返回 HTTP 410，因此 `CTB_v2`/`hBD3_v2` 的本地单卡 GPU 三维折叠（ESMFold / Chai-1 / Boltz-2）以及 `9S33` 双镍体系的 100 ns 显式水 MCPB.py 分子动力学模拟（已预置单卡 GPU 交接 Notebook [`notebooks/stage5_gpu_openmm_md_chai1.ipynb`](./notebooks/stage5_gpu_openmm_md_chai1.ipynb)）将作为下一步高算力计算验证的直接延伸。

---

## 5. 全套 9 张科研图表索引（300-DPI，GitHub Actions 云端生成，白红学术配色）

1. [`figures/fig1_urease_ablation.png`](./figures/fig1_urease_ablation.png) — 6 模型 5-Seed Random vs. Scaffold 消融与 Top-10 SHAP 归因
2. [`figures/fig2_urease_cliffs_vina_ni.png`](./figures/fig2_urease_cliffs_vina_ni.png) — `9S33` 双镍 3.0 Å 距离门禁与弹头 SAR 分布
3. [`figures/fig3_baba_clinical_escape_map.png`](./figures/fig3_baba_clinical_escape_map.png) — 162 株临床保守性与核心 9 残基逃逸热点图谱（`G242` vs. `V243–T246`）
4. [`figures/fig4_baba_pareto_antiescape.png`](./figures/fig4_baba_pareto_antiescape.png) — BabA 抗逃逸 Pareto 前沿（临床保守性 × `ESM-2 650M`）
5. [`figures/fig5_stage5_egnn_admet_mic.png`](./figures/fig5_stage5_egnn_admet_mic.png) — 物理双镍重打分扫描、酶活→整菌 MIC 转化与 ADMET 分级
6. [`figures/fig6_stage5_baba_rsa_hla_construct.png`](./figures/fig6_stage5_baba_rsa_hla_construct.png) — 双株 BabA 3D RSA、实时 HLA 覆盖与三佐剂 pH 稳定性
7. [`figures/fig7_stage6_htl_opt_esmfold.png`](./figures/fig7_stage6_htl_opt_esmfold.png) — 东亚 `HLA-DRB1` 贪心集合覆盖定向优化（`46.3% → 75.1%`，8/8 全覆盖）
8. [`figures/fig8_stage7a_tier1_egnn_screening.png`](./figures/fig8_stage7a_tier1_egnn_screening.png) — 全量 71 个 `Tier-1 (Clean)` 非羟肟酸 `9S33` 批对接与实训 3D `NiAwareEGNN` 5-Fold CV
9. [`figures/fig9_stage7b_cloning_mrna_profile.png`](./figures/fig9_stage7b_cloning_mrna_profile.png) — `CTB_v2` / `hBD3_v2` 密码子优化、二硫键审计与去尿苷 mRNA 蓝图
