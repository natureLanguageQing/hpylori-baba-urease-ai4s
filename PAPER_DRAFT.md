# Dual-Track AI4S Discovery Against *Helicobacter pylori*: Physics-Gated Bi-Nickel Urease Inhibitors and Clinical Escape-Aware BabA/UreB Multi-Epitope Vaccine Design

> **Affiliation**: 贝能达医养康研究院 (Beinengda Institute of Medicine, Health & Wellness Research)
> **Code & Reproducibility**: https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s (MIT License; all computational experiments executed reproducibly on GitHub Actions)
> **Target Journals**: *Journal of Chemical Information and Modeling (JCIM)* / *Briefings in Bioinformatics*

---

## Abstract

**Background**: Rising clarithromycin and levofloxacin resistance in *Helicobacter pylori* necessitates non-antibiotic interventions targeting essential colonization and virulence factors. Two orthogonal targets stand out: the cytoplasmic bi-nickel metalloenzyme **Urease** (anchored by the September 2026 1.95 Å co-crystal structure `9S33`) and the blood group antigen-binding adhesin **BabA** (recently validated by companion *Science Translational Medicine* 2026 studies showing attachment-blocking antibodies and stabilized BabA vaccines prevent gastric cancer in preclinical models).

**Methods**: We built an end-to-end, cloud-reproducible AI4S pipeline across two tracks. For **Urease**, we curated a strictly species-specific dataset (`CHEMBL3885651` + `CHEMBL5325`, $n = 384$ unique compounds, strictly isolated from Jack bean `CHEMBL4161`), benchmarked six ML/DL architectures across 5-seed random vs. Bemis–Murcko scaffold splits with MoleculeACE-style activity-cliff evaluation and SHAP attribution, performed bi-nickel docking into `9S33` (`KCX219` retained, `Ni²⁺→Zn` surrogate), verified an SE(3)-equivariant `NiAwareEGNN`, and ran PAINS/Brenk/gastric-acid ADMET triage alongside whole-cell MIC (`CHEMBL612600`) translation. For **BabA + UreB**, we mapped 4.5 Å structural contacts across `4ZH7` (Lewis b), `5F7K` (`Nb-ER19`), and `7ZQT` (human neutralizing IgG `AbBA`, explicitly filtering out crystallization chaperone `NB19`), aligned 162 clinical BabA isolates (NCBI + UniProt), computed `ESM-2 650M` zero-shot mutational constraints, measured dual-strain Shrake–Rupley 3D surface accessibility (`4ZH7` & `8R4P`), and optimized East Asian HLA-I/II coverage via live IEDB `NetMHCpan 4.1` / `NetMHCIIpan 4.1` greedy set-cover with human-proteome 7-mer off-target screening.

**Results**:
1. **Urease Small-Molecule Track**: In 5-seed scaffold splits (`mean_test_max_Tanimoto = 0.394`), `RF_ECFP4_Phys` (Spearman $0.542$, ROC-AUC $0.768$, $\text{RMSE}_{\text{cliff}} = 0.753$) outperformed end-to-end `PyTorch_MPNN_2D` ($R^2 = -0.186$) and `ResMLP` ($R^2 = -0.172$) on $n=384$ molecules containing 81 activity-cliff pairs. SHAP identified `QED` as the top negative driver (`-0.154`), and ADMET triage confirmed **0/116** hydroxamic acids achieved `Tier-1 (Clean)` status. Unconstrained AutoDock Vina failed (`FIA` redock RMSD $4.32\text{ Å}$; Spearman $-0.152$, AUC $0.339$) due to 5.1–5.6 Å peripheral hydrophobic false positives. Introducing a physics-guided Ni²⁺ distance penalty jumped rescoring to **Spearman $+0.421$ / AUC $0.770$** (pure $-d_{\text{Ni}}$: **Spearman $+0.547$ / AUC $0.855$**), isolating two `Tier-1 (Clean)` non-hydroxamic leads: **`CHEMBL5593736`** ($\mathrm{pIC}_{50}=6.27$, QED $0.719$, $d_{\text{Ni}}=2.504\text{ Å}$) and **`CHEMBL5591821`** ($\mathrm{pIC}_{50}=5.085$, QED $0.926$, $d_{\text{Ni}}=2.422\text{ Å}$). `NiAwareEGNN` passed SE(3) invariance ($|\Delta| = 1.49 \times 10^{-8}$).
2. **BabA/UreB Anti-Escape Vaccine Track**: Removing chaperone `NB19` (`B/F` chains) from `7ZQT` revealed **90% (9/10)** direct overlap between human neutralizing IgG `AbBA` and the `4ZH7` Lewis b site (`191, 231, 233, 234, 242–246`). Across 162 clinical isolates, `G191` and `V243–T246` were **100.0% invariant**, whereas `G242` was a hyper-polymorphic escape hotspot (**42.3%** major allele). `ESM-2 650M` constraint was orthogonal to clinical conservation (Spearman $0.244$), jointly prioritizing **`243–257 VSYTEITNKLEGVPD`** (dodging `G242`, zero liabilities, human 7-mer safe) and **`184–198 TYTYTCSGDGNNNCS`** (max `ESM-2` $+1.592$). Greedy set-cover adding one experimentally verified UreB HTL epitope (**`KRYLSKYTINPAIAHGIS`**) boosted East Asian `HLA-DRB1` coverage from **46.3% (4/8) → 75.1% (8/8 alleles)** alongside **85.1% (9/10)** HLA-I coverage (**96.3%** combined class I+II), with 100% junctional human-proteome safety.

**Conclusions**: Strict data auditing, scaffold/cliff falsification, and physics- or structure-grounded gates consistently outperformed naive black-box ML/docking baselines and yielded wet-lab-ready non-hydroxamic Urease leads and an escape-resistant BabA+UreB chimeric vaccine candidate.

---

## 1. Introduction

*Helicobacter pylori* colonizes roughly half of the global human population and drives chronic gastritis, peptic ulcer disease, and gastric adenocarcinoma. Standard triple and quadruple antibiotic regimens face escalating resistance, motivating pathogen-specific, non-antibiotic modalities:
- **Small-molecule Urease inhibition**: Urease hydrolyzes urea into ammonia to buffer gastric acid (pH 2–3). Prior QSAR studies (e.g., *PanURA*, 351 compounds) highlighted the danger of mixing non-pathogen Jack bean urease (`CHEMBL4161`), yet lacked multi-seed scaffold/activity-cliff rigor, 3D bi-nickel rescoring on the newly released September 2026 1.95 Å co-crystal `9S33`, and enzyme-to-whole-cell MIC translation.
- **BabA attachment-blocking immunization**: Companion December 2026 *Science Translational Medicine* studies (Bugaytsova et al., `10.1126/scitranslmed.adx0302` & `adx1148`) proved that antibodies blocking BabA–Lewis b adherence reverse chronic gastritis and prevent gastric cancer. However, BabA exhibits high surface polymorphism and acid-responsive conformational shifts, while IEDB currently contains **zero** BabA-annotated parent antigen entries, requiring structure-anchored, anti-escape computational design.

---

## 2. Materials and Methods

### 2.1 Database Auditing and Pitfall-Resistant Curation
- **ChEMBL**: Primary target `CHEMBL3885651` (*H. pylori* 26695 Urease α/β complex, 811 records; 617 IC50, 29 Ki) merged with legacy `CHEMBL5325` (48 records); exact `=` IC50/Ki/Kd rows were salt-stripped (`GetMolFrags`), converted to $\mathrm{pActivity}$, and median-deduplicated to **384 unique molecules**. Jack bean `CHEMBL4161` (471 exact rows) was strictly isolated (sharing only 2 molecules). Whole-cell *H. pylori* `CHEMBL612600` (3,856 records) provided 24 overlapping compounds (19 parseable MIC pairs).
- **RCSB PDB**: 44 *H. pylori* Urease entries (`9S33` 1.95 Å X-ray with `FIA`, `6ZJA` 2.0 Å cryo-EM) and 16–18 BabA entries (`4ZH7` 2.12 Å with Lewis b, `5F7K` 2.17 Å with `Nb-ER19`, `7ZQT` 2.70 Å with human neutralizing IgG `AbBA` + chaperone `NB19`, `8R4P` 2.00 Å strain 17875).
- **IEDB**: Cursor-paginated merge of `NCBITaxon:210` (species), `85962` (26695), and `85963` (J99) yielded **1,552 assays** (1,134 B-cell, 418 T-cell) and **253 unique positive linear epitopes** (77 Urease).

### 2.2 Sub-Track A: QSAR Ablation, Activity Cliffs, `9S33` Docking, SE(3) EGNN & ADMET
- **Featurization & Splits**: 2048-bit ECFP4 + 11 RDKit descriptors + 9 Urease metal-chelating warhead SMARTS. Evaluated 6 models (`RF`, `LightGBM`, `Ridge`, `SVR-RBF`, `PyTorch_ResMLP`, pure-PyTorch `PyTorch_MPNN_2D`) across 5-seed Random vs. Bemis–Murcko Scaffold splits + Y-randomization. Activity cliffs defined at Tanimoto ≥ 0.70 and $|\Delta \mathrm{pIC}_{50}| \ge 1.0$.
- **Bi-Nickel Docking & Hybrid Rescoring**: Extracted `9S33` Chain B retaining carbamylated `KCX219` (converted `HETATM→ATOM`) and both active-site `Ni²⁺` ions (mapped to Vina divalent `Zn +2.0` surrogate). Fresh 3D ligand conformers were generated via RDKit `ETKDGv3` + `MMFF94` + `Meeko`. Symmetry-tolerant heavy-atom RMSD mapped AutoDock aromatic `A→C`. Hybrid score: $S_\lambda = -\text{Vina} - \lambda \max(0, d_{\text{Ni}} - 2.6)$.
- **SE(3) EGNN & ADMET**: Implemented `NiAwareEGNN` (`src/urease_qsar/egnn.py`) on the 199-node / 2,784-edge `9S33` pocket graph and verified SO(3)+translation invariance. Full 384-compound ADMET profiling used RDKit `PAINS`, `BRENK`, Lipinski/Veber, and acid-labile hydrazone SMARTS.

### 2.3 Sub-Track B: Structural Patch Mapping, 162-Strain Conservation, `ESM-2 650M`, Dual-Strain RSA & Live HLA Optimization
- **Chain-Filtered Structural Intersections**: Filtered `7ZQT` strictly to human `AbBA` chains (`C, D, G, H`), computed 4.5 Å heavy-atom contacts, and aligned onto `4ZH7` via 6-mer anchoring.
- **Clinical Cohort & PLM**: Merged 250 NCBI Entrez + 16 UniProt BabA sequences → 211 unique → **162 aligned isolates** to compute Shannon conservation $1 - H/\log_2(20)$ and allele frequencies. Computed `ESM-2 650M` (`facebook/esm2_t33_650M_UR50D`) masked-marginal constraint ($\log P(\text{WT}) - \overline{\log P(\text{Mut})}$).
- **Dual-Strain RSA, Live HLA & Safety**: Pure-NumPy Shrake–Rupley RSA on `4ZH7` and `8R4P`; live IEDB `NetMHCpan 4.1` (10 East Asian HLA-I alleles) and `NetMHCIIpan 4.1` (8 East Asian `HLA-DRB1` alleles) with greedy set-cover optimization; UniProt reviewed human proteome (`organism_id:9606`) exact 7-mer off-target screen on all epitopes and linker junctions.

---

## 3. Results

### 3.1 Scaffold Falsification, Activity Cliffs, and SHAP QED Trade-Off (`Fig. 1`)
- Random 5-seed (`max_Tan = 0.700`): `LightGBM` led (RMSE `0.612 ± 0.038`, $R^2=0.594$, ROC-AUC `0.928`).
- Scaffold 5-seed (`max_Tan = 0.394`): `RF_ECFP4_Phys` led (RMSE `0.888 ± 0.180`, $R^2=0.319$, Spearman `0.542`, $\text{RMSE}_{\text{cliff}}=0.753$, ROC-AUC `0.768`), while `PyTorch_MPNN_2D` ($R^2=-0.186$) and `ResMLP` ($R^2=-0.172$) overfit. Y-randomization collapsed to $R^2=-0.611$.
- 76 cliff molecules / 81 cliff pairs (~20% of cohort), exemplified by `CHEMBL4172924` vs. `CHEMBL4166733` ($\Delta\mathrm{pIC}_{50}=3.12$ from a single `-CH2-` linker carbon). SHAP identified `QED` as the #1 negative feature (`-0.154`).

### 3.2 `9S33` Bi-Nickel Rescoring, SE(3) EGNN, ADMET Triage & Whole-Cell MIC (`Fig. 2`, `Fig. 5`)
- Unconstrained Vina redocking of `FIA` yielded `4.322 Å` heavy-atom RMSD (`d_Ni = 2.47 Å`), and batch Vina scores correlated negatively with $\mathrm{pIC}_{50}$ (Spearman `-0.152`, AUC `0.339`) due to 5.1–5.6 Å hydrophobic flap binders.
- Adding the Ni²⁺ distance penalty ($\lambda=3.0$) raised performance to **Spearman `+0.421` / AUC `0.770`** (pure $-d_{\text{Ni}}$: **Spearman `+0.547` / AUC `0.855`**).
- Enzyme $\mathrm{pIC}_{50}$ translated linearly to whole-cell $\mathrm{pMIC}$ (`n=19`, **Spearman `1.000`**, median gap `0.213` log units).
- ADMET triage eliminated **100% (116/116)** of hydroxamic acids from `Tier-1 (Clean)` and flagged `CHEMBL4286094` (MIC `1.96 µM`) as `Tier-3` (PAINS + Brenk + acid-labile hydrazone), isolating two `Tier-1 (Clean)` non-hydroxamic bi-nickel leads: **`CHEMBL5593736`** ($\mathrm{pIC}_{50}=6.27$, QED `0.719`, $d_{\text{Ni}}=2.504\text{ Å}$) and **`CHEMBL5591821`** ($\mathrm{pIC}_{50}=5.085$, QED `0.926`, $d_{\text{Ni}}=2.422\text{ Å}$). `NiAwareEGNN` verified exact SE(3) invariance (`1.49e-08`).

### 3.3 BabA 162-Strain Escape Map, `ESM-2 650M`, Dual-Strain RSA & Directed HLA-II Optimization (`Fig. 3`, `Fig. 4`, `Fig. 6`, `Fig. 7`)
- Human neutralizing IgG `AbBA` (`7ZQT` `C/D/G/H`) overlapped **90% (9/10)** with the `4ZH7` Lewis b site (`[191, 231, 233, 234, 242–246]`), whereas distal `Nb-ER19` (`5F7K`) had 0% overlap.
- Across 162 isolates, `G191` (`148/148`) and `V243–T246` (`139–148/148`) were **100.0% invariant**, whereas **`G242` was a 42.3% clinical escape hotspot** (`G:55, H:45, R:19`).
- `ESM-2 650M` mutational constraint was stronger on Lewis b contacts (`+1.235`) than peripheral `AbBA` contacts (`+1.062`) and orthogonal to clinical conservation (Spearman `0.244`), prioritizing **`243–257 VSYTEITNKLEGVPD`** (dodging `G242`, zero liabilities, human 7-mer safe) and **`184–198 TYTYTCSGDGNNNCS`** (max `ESM-2` `+1.592`).
- Dual-strain RSA (`4ZH7` / `8R4P`) showed `221–235` is highly exposed (`0.277 / 0.257`) while `243–257` is partially recessed (`0.155 / 0.173`), motivating chimeric scaffold presentation.
- Adding one human-safe IEDB UreB HTL epitope (**`KRYLSKYTINPAIAHGIS`**) via greedy set-cover raised East Asian `HLA-DRB1` coverage from **46.3% (4/8) → 75.1% (8/8 alleles, `+28.8%`)**, yielding **85.1% HLA-I**, **75.1% HLA-II**, and **96.3% combined East Asian coverage** with 0 human-proteome junctional 7-mer hits across `CTB_v2` (243 aa) and `hBD3_v2` (185 aa).

---

## 4. Discussion and Limitations

1. **Why Physics Gates Beat Naive Deep Learning in Low-Data Metalloenzyme Regimes**: With $n=384$ compounds and 20% activity cliffs, 2D GNNs lack metal-coordination inductive bias, while rigid Vina over-rewards hydrophobic surface area. Coupling tree-ensemble QSAR + `3.0 Å` Ni²⁺ distance gating + strict PAINS/acid-stability triage bridges this gap cleanly, while `NiAwareEGNN` and our GPU OpenMM notebook (`notebooks/stage5_gpu_openmm_md_chai1.ipynb`) provide the direct path to 100 ns MCPB.py MD and FEP+.
2. **Wet-Lab Verification Boundaries**: Public `api.esmatlas.com` was unavailable during Stage-6 CI execution, so 3D folding of `CTB_v2`/`hBD3_v2` and mucosal IgA/IgG neutralization assays remain essential Stage-7 GPU/wet-lab milestones.

---

## 5. Figures Index (All 300-DPI, Cloud-Generated)

1. `figures/fig1_urease_ablation.png` — 6-Model 5-Seed Random vs. Scaffold Ablation & Top-10 SHAP
2. `figures/fig2_urease_cliffs_vina_ni.png` — `9S33` Bi-Nickel 3.0 Å Distance Gate & Warhead SAR
3. `figures/fig3_baba_clinical_escape_map.png` — 162-Strain Clinical Conservation & 9-Residue Escape Map (`G242` vs. `V243–T246`)
4. `figures/fig4_baba_pareto_antiescape.png` — BabA Anti-Escape Pareto Frontier (Conservation × `ESM-2 650M`)
5. `figures/fig5_stage5_egnn_admet_mic.png` — Physics-Guided Ni²⁺ Rescoring Sweep, Enzyme→MIC Translation & ADMET Triage
6. `figures/fig6_stage5_baba_rsa_hla_construct.png` — Dual-Strain BabA 3D RSA, Live HLA Coverage & 3-Adjuvant pH Stability
7. `figures/fig7_stage6_htl_opt_esmfold.png` — Directed DRB1 Set-Cover Optimization (`46.3% → 75.1%`, 8/8 alleles)
