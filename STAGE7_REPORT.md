# Stage-7 云端进阶实验报告（2026-12-30）

> **研究机构**：**贝能达医养康研究院**
> 全部 Stage-7A（71 个 Tier-1 清洁分子全量 `9S33` 对接 + 3D `NiAwareEGNN` 实训 5-Fold CV）与 Stage-7B（`CTB_v2`/`hBD3_v2` `pET-28a(+)` 克隆与去尿苷 mRNA 蓝图）均在 **GitHub Actions (`ubuntu-latest`)** 云端并行完成。

---

## Stage-7A：全量 71 个 Tier-1 (Clean) 非羟肟酸 Urease 抑制剂 `9S33` 批对接 + 3D `NiAwareEGNN` 实训 5-Fold CV

- **全量清洁空间批对接**：对全部 **71** 个 `Tier-1 (Clean)` 非羟肟酸分子完成 `9S33` 双镍活性口袋对接（成功 **71** 个，覆盖 **23** 种独特 Murcko 骨架）。
- **直接双镍螯合发现**：共筛选出 **20** 个直接进入双镍第一配位层（$d_{\text{Ni}} \le 2.6\text{ Å}$）的清洁非羟肟酸分子，跨越 **7** 个不同化学骨架！
- **Docked Complex SE(3) 等变/不变性验证**：`|Δ| = 1.49e-08`（PASS = `True`）。

### 5-Fold CV 基准对比（n = 71 个 3D 对接复合物）

| 方法 | 5-Fold Spearman ρ | 5-Fold ROC-AUC (pIC50≥5) | 5-Fold RMSE |
| :--- | :---: | :---: | :---: |
| Raw AutoDock Vina (`-vina`) | `0.3144` | `0.9275` | — |
| Physics Ni²⁺ Rescore (`λ=3.0`) | `0.5167` | `0.9565` | — |
| **Trained 3D `NiAwareEGNN`** | **`-0.0446`** | **`0.8406`** | `0.7511` |
| 2D `RF_ECFP4_Phys` | `0.7628` | `0.9058` | `0.4012` |
| **2D+3D Hybrid Ensemble** | **`0.6062`** | **`0.9348`** | **`0.5203`** |

### Top-10 `Tier-1 (Clean)` 非羟肟酸优先先导化合物（按活性 × QED × 双镍配位综合优先级排序）

| 排名 | ChEMBL ID | pIC50 | QED | Vina (kcal/mol) | d_Ni (Å) | 3D EGNN 预测 | 骨架类型 |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | `CHEMBL5593736` | `6.27` | `0.719` | `-8.25` | `2.42` | `4.04` | `carboxylate` |
| 2 | `CHEMBL5591821` | `5.08` | `0.926` | `-7.75` | `2.43` | `4.04` | `carboxylate` |
| 3 | `CHEMBL5575028` | `4.66` | `0.921` | `-7.71` | `2.21` | `3.92` | `carboxylate` |
| 4 | `CHEMBL5570261` | `4.61` | `0.934` | `-7.92` | `2.23` | `4.04` | `carboxylate` |
| 5 | `CHEMBL5575404` | `4.51` | `0.910` | `-7.78` | `2.27` | `3.99` | `carboxylate` |
| 6 | `CHEMBL5575958` | `4.34` | `0.921` | `-7.16` | `2.31` | `3.91` | `carboxylate` |
| 7 | `CHEMBL3601616` | `4.98` | `0.875` | `-6.72` | `4.14` | `3.88` | `carboxylate` |
| 8 | `CHEMBL5572576` | `4.21` | `0.895` | `-7.35` | `2.19` | `4.10` | `carboxylate` |
| 9 | `CHEMBL5568856` | `4.19` | `0.887` | `-7.44` | `2.31` | `3.99` | `carboxylate` |
| 10 | `CHEMBL2377270` | `4.48` | `0.804` | `-6.73` | `2.54` | `3.94` | `other_scaffold` |

![Figure 8: Stage-7A Full Tier-1 Docking & Trained 3D NiAwareEGNN](./figures/fig8_stage7a_tier1_egnn_screening.png)

---

## Stage-7B：Final v2 多表位疫苗 (`CTB_v2` / `hBD3_v2`) 湿实验克隆、密码子优化与 mRNA 蓝图

### 1. 重组蛋白表达（`pET-28a(+)` `NdeI/XhoI` 克隆，C 端 `LEHHHHHH*` 标签）

| 构建体 | 插入片段 (bp) | E. coli CAI | GC% (50bp 窗) | 内切酶位点清理 | 重组 MW (kDa) | 理论 pI | Cys 数量 | 推荐表达宿主 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`CTB_v2`** | `741 bp` | `0.9928` | `54.0%` (`38.0–72.0%`) | PASS (0 残留) | **`27.2 kDa`** | `6.37` | `4` (2 对二硫键) | `E. coli SHuffle T7 Express or Origami 2(DE3) (disulfide-competent cytoplasm)` |
| **`hBD3_v2`** | `567 bp` | `0.9984` | `56.8%` (`40.0–72.0%`) | PASS (0 残留) | **`20.75 kDa`** | `8.66` | `8` (4 对二硫键) | `E. coli SHuffle T7 Express or Origami 2(DE3) (disulfide-competent cytoplasm)` |

### 2. 人源 mRNA / saRNA 疫苗蓝图（去尿苷优化，降低 TLR7/8 先天免疫副反应）

| 构建体 | IVT 模板全长 (不含 polyA) | Human CAI | CDS GC% | **CDS U% (去尿苷)** | 抗原性残基占比 (KT≥1.0) | 二级结构有序占比 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`CTB_v2`** | `914 nt` | `0.9988` | `64.6%` | **`10.5%`** | `59.3%` | `68.3%` |
| **`hBD3_v2`** | `740 nt` | `1.0000` | `66.3%` | **`10.4%`** | `64.3%` | `61.1%` |

> **关键湿实验工艺提示（二硫键审计）**：
> - **`CTB_v2`** 含 **4 个 Cys**（位置 `[9, 86, 134, 142]`：CTB 天然二硫键 `C9–C86` + 嫁接 BabA 抗逃逸环 `C189–C197`），强烈推荐使用氧化型胞质菌株 **`E. coli SHuffle T7 Express`**（16°C 低温诱导），避免常规 `BL21(DE3)` 形成错配包涵体。
> - **`hBD3_v2`** 含 **8 个 Cys**（β-防御素-3 三对天然二硫键 + BabA 环一对），重组表达难度较高，**更适合优先走 mRNA-LNP 递送路线**（哺乳动物内质网 PDI 酶系天然折叠二硫键，且去尿苷 `U = 10.4%`）。
> - 可直接下单基因合成的 4 条完整 DNA 序列已导出至 `data/metadata/cloud_runs/stage7b_dna_constructs.fasta`。

![Figure 9: Stage-7B Vaccine Codon Optimization, pET-28a(+) Cloning & mRNA Blueprint](./figures/fig9_stage7b_cloning_mrna_profile.png)
