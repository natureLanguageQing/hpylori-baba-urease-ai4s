# Stage-5 云端进阶实验报告（2026-12-30）

> **研究机构**：**贝能达医养康研究院**
> 全部 Stage-5A 与 Stage-5B 实验均在 **GitHub Actions (`ubuntu-latest`)** 云端完成。

---

# Stage-5A: SE(3) EGNN Verification, Ni2+ Hybrid Rescoring, ADMET Triage & Whole-Cell MIC Translation
- **SE(3) Equivariant `NiAwareEGNN` Verification (`9S33` 199 nodes / 2,784 edges)**: `|score(x) - score(Rx+t)| = 1.49e-08` (`PASS = True`)
- **Ni2+ Physics-Guided Rescoring**: Raw Vina Spearman = `-0.1518` (AUC `0.3394`) → Best Hybrid (`λ=3.0`) Spearman = **`0.4209`** (AUC **`0.7697`**); Pure `-d_Ni` Spearman = **`0.5468`** (AUC **`0.8545`**)
- **Enzyme pIC50 → Whole-Cell pMIC (`n=19`)**: Spearman = **`1.0`**, median gap = `0.213` log units
- **384-Compound ADMET Triage**: Tier-1 Clean = **71**, PAINS = 70, Brenk = 297, Acid-labile hydrazone = 22

## Priority Bi-Nickel Coordinating Candidates (min_ni_dist <= 3.0 A) with Full ADMET
| molecule_chembl_id   |   pactivity_enzyme | whole_cell_assay   |   vina_kcal |   min_ni_dist_A |   QED | PAINS_alert   | Brenk_alert   | acid_labile_hydrazone   | admet_tier          |
|:---------------------|-------------------:|:-------------------|------------:|----------------:|------:|:--------------|:--------------|:------------------------|:--------------------|
| CHEMBL5593736        |              6.27  | nan                |      -8.118 |           2.504 | 0.719 | False         | False         | False                   | Tier-1 (Clean)      |
| CHEMBL5184815        |              6.16  | nan                |      -7.866 |           2.862 | 0.603 | False         | True          | False                   | Tier-2 (Acceptable) |
| CHEMBL4286094        |              5.87  | MIC =1960.0 nM     |      -7.869 |           2.661 | 0.604 | True          | True          | True                    | Tier-3 (Alert)      |
| CHEMBL5591821        |              5.085 | nan                |      -7.671 |           2.422 | 0.926 | False         | False         | False                   | Tier-1 (Clean)      |

![Figure 5: Stage-5A Ni2+ Rescoring, Enzyme->MIC & ADMET](./figures/fig5_stage5_egnn_admet_mic.png)

---

# Stage-5B: Dual-Strain 3D Surface Accessibility (RSA), Live NetMHCpan/IIpan HLA Coverage & Chimeric Construct Benchmark

## 1. Dual-Strain 3D Surface Accessibility (Shrake-Rupley RSA on 4ZH7 J99 & 8R4P 17875)
| label       | sequence        |   rsa_4zh7_J99 |   rsa_8r4p_17875 |
|:------------|:----------------|---------------:|-----------------:|
| 243-257     | VSYTEITNKLEGVPD |         0.1551 |           0.1732 |
| (#1 Pareto) |                 |                |                  |
| 184-198     | TYTYTCSGDGNNNCS |         0.2102 |           0.1838 |
| (Max ESM-2) |                 |                |                  |
| 221-235     | KSVTTTISSKVVDSR |         0.2766 |           0.2569 |
| (Crown)     |                 |                |                  |
| Whole BabA  |                 |         0.2476 |           0.2318 |
| (Baseline)  |                 |                |                  |

## 2. Live IEDB NetMHCpan 4.1 / NetMHCIIpan 4.1 East Asian HLA Population Coverage
- **HLA-I (`NetMHCpan 4.1`, rank <= 2.0%)**: Covered **9/10** alleles (`13` binders) → Est. East Asian / Chinese Coverage = **`85.1%`**
- **HLA-II (`NetMHCIIpan 4.1`, rank <= 10.0%)**: Covered **0/0** alleles (`0` binders) → Est. East Asian / Chinese Coverage = **`None%`**

## 3. 3-Adjuvant Chimeric Multi-Epitope Vaccine Constructs (BabA 2x + UreB/UreA 4x)
| construct                           |   length_aa |   MW_kDa |   theoretical_pI |   aliphatic_index |   GRAVY |   charge_pH2 |   charge_pH5 |   charge_pH7_4 | junction_safety_pass   |
|:------------------------------------|------------:|---------:|-----------------:|------------------:|--------:|-------------:|-------------:|---------------:|:-----------------------|
| CTB_CholeraToxinB_BabA2_UreB3       |         220 |    23.62 |             5.37 |                75 |  -0.41  |        27.65 |         1.99 |          -6.43 | True                   |
| L7L12_50S_Ribosomal_BabA2_UreB3     |         247 |    25.46 |             4.31 |                87 |  -0.107 |        27.53 |       -10.24 |         -16.36 | True                   |
| hBD3_HumanBetaDefensin3_BabA2_UreB3 |         162 |    17.18 |             8.15 |                68 |  -0.502 |        24.74 |         7.49 |           2.97 | True                   |

![Figure 6: Stage-5B Dual-Strain RSA, Live HLA Coverage & Chimeric Constructs](./figures/fig6_stage5_baba_rsa_hla_construct.png)
