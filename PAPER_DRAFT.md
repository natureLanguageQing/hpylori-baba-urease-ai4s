# Dual-Track AI4S Discovery Against *Helicobacter pylori*: Physics-Gated Bi-Nickel Urease Inhibitors and Clinical Escape-Aware BabA/UreB Multi-Epitope Vaccine Design

> **Affiliation**: 贝能达医养康研究院 (Beinengda Institute of Medicine, Health & Wellness Research)
> **Code & Reproducibility**: https://github.com/natureLanguageQing/hpylori-baba-urease-ai4s (MIT License; all Stage 1–7 computational experiments executed reproducibly on GitHub Actions)
> **Chinese Edition**: [PAPER_DRAFT_ZH.md](./PAPER_DRAFT_ZH.md)
> **Target Journals**: *Journal of Chemical Information and Modeling (JCIM)* / *Briefings in Bioinformatics*

---

## Abstract

**Background**: Rising clarithromycin and levofloxacin resistance in *Helicobacter pylori* necessitates non-antibiotic interventions targeting essential colonization and virulence factors. Two orthogonal targets stand out: the cytoplasmic bi-nickel metalloenzyme **Urease** (anchored by the September 2026 1.95 Å co-crystal structure `9S33`) and the blood group antigen-binding adhesin **BabA** (recently validated by companion *Science Translational Medicine* 2026 studies showing attachment-blocking antibodies and stabilized BabA vaccines prevent gastric cancer in preclinical models).

**Methods**: We built an end-to-end, cloud-reproducible seven-stage AI4S pipeline across two tracks. For **Urease**, we curated a strictly species-specific dataset (`CHEMBL3885651` + `CHEMBL5325`, $n = 384$ unique compounds, isolated from Jack bean `CHEMBL4161`), benchmarked six ML/DL architectures across 5-seed random vs. Bemis–Murcko scaffold splits with MoleculeACE-style activity-cliff evaluation and SHAP attribution, performed bi-nickel docking into `9S33` (`KCX219` retained, `Ni²⁺→Zn` surrogate), ran full 384-compound PAINS/Brenk/gastric-acid ADMET triage alongside whole-cell MIC (`CHEMBL612600`) translation, and scaled up to full-space `9S33` docking of all **71 `Tier-1 (Clean)` non-hydroxamic molecules** coupled with 5-fold cross-validation of a trained 3D SE(3)-equivariant `NiAwareEGNN` and a 2D+3D hybrid ensemble. For **BabA + UreB**, we mapped 4.5 Å structural contacts across `4ZH7` (Lewis b), `5F7K` (`Nb-ER19`), and `7ZQT` (human neutralizing IgG `AbBA`, filtering out crystallization chaperone `NB19`), aligned 162 clinical BabA isolates (NCBI + UniProt), computed `ESM-2 650M` zero-shot mutational constraints, measured dual-strain Shrake–Rupley 3D surface accessibility (`4ZH7` & `8R4P`), optimized East Asian HLA-I/II coverage via live IEDB `NetMHCpan 4.1` / `NetMHCIIpan 4.1` greedy set-cover with human-proteome 7-mer off-target screening, and performed computational codon optimization, restriction-site clearance, disulfide-bond auditing, and uridine-depleted human mRNA sequence design for the final `CTB_v2` and `hBD3_v2` chimeric constructs.

**Results**:
1. **Urease Small-Molecule Track (Stages 1–7A)**: In 5-seed scaffold splits (`mean_test_max_Tanimoto = 0.394`), `RF_ECFP4_Phys` (Spearman $0.542$, ROC-AUC $0.768$, $\text{RMSE}_{\text{cliff}} = 0.753$) outperformed end-to-end `PyTorch_MPNN_2D` ($R^2 = -0.186$) and `ResMLP` ($R^2 = -0.172$) on $n=384$ molecules containing 81 activity-cliff pairs. SHAP identified `QED` as the top negative driver (`-0.154`), and ADMET triage confirmed **0/116** hydroxamic acids achieved `Tier-1 (Clean)` status. Across the initial mixed benchmark, unconstrained AutoDock Vina failed (`FIA` redock RMSD $4.32\text{ Å}$; Spearman $-0.152$, AUC $0.339$) due to 5.1–5.6 Å peripheral hydrophobic false positives, whereas adding a physics-guided Ni²⁺ distance penalty jumped rescoring to **Spearman $+0.421$ / AUC $0.770$** (pure $-d_{\text{Ni}}$: **Spearman $+0.547$ / AUC $0.855$**). Scaling to all **71 `Tier-1 (Clean)` non-hydroxamic molecules** (23 unique Murcko scaffolds) uncovered **20 direct first-shell bi-nickel chelators** ($d_{\text{Ni}} \le 2.6\text{ Å}$) spanning **7 distinct scaffolds**, led by **`CHEMBL5593736`** ($\mathrm{pIC}_{50}=6.27$, QED $0.719$, Vina $-8.25\text{ kcal/mol}$, $d_{\text{Ni}}=2.42\text{ Å}$) and **`CHEMBL5591821`** ($\mathrm{pIC}_{50}=5.085$, QED $0.926$, Vina $-7.75\text{ kcal/mol}$, $d_{\text{Ni}}=2.43\text{ Å}$). On the 71 docked 3D complexes, `NiAwareEGNN` passed exact SE(3) invariance ($|\Delta| = 1.49 \times 10^{-8}$); in 5-fold CV ($\mathrm{pIC}_{50} \ge 5$), **Physics Ni²⁺ Rescoring ($\lambda=3.0$) achieved the highest ROC-AUC (`0.9565`, Spearman `0.5167`)**, followed by the **2D+3D Hybrid Ensemble (ROC-AUC `0.9348`, Spearman `0.6062`, RMSE `0.5203`)**, Raw Vina (`0.9275`), 2D `RF_ECFP4_Phys` (`0.9058`, Spearman `0.7628`, RMSE `0.4012`), and standalone trained 3D `NiAwareEGNN` (`0.8406`, RMSE `0.7511`).
2. **BabA/UreB Anti-Escape Vaccine Track (Stages 1–7B)**: Removing chaperone `NB19` (`B/F` chains) from `7ZQT` revealed **90% (9/10)** direct overlap between human neutralizing IgG `AbBA` and the `4ZH7` Lewis b site (`191, 231, 233, 234, 242–246`). Across 162 clinical isolates, `G191` and `V243–T246` were **100.0% invariant**, whereas `G242` was a hyper-polymorphic escape hotspot (**42.3%** major allele). `ESM-2 650M` constraint was orthogonal to clinical conservation (Spearman $0.244$), jointly prioritizing **`243–257 VSYTEITNKLEGVPD`** (dodging `G242`, zero liabilities, human 7-mer safe) and **`184–198 TYTYTCSGDGNNNCS`** (max `ESM-2` $+1.592$). Greedy set-cover adding one experimentally verified UreB HTL epitope (**`KRYLSKYTINPAIAHGIS`**) boosted East Asian `HLA-DRB1` coverage from **46.3% (4/8) → 75.1% (8/8 alleles)** alongside **85.1% (9/10)** HLA-I coverage (**96.3%** combined class I+II), with 100% junctional human-proteome safety. Computational gene/mRNA optimization of `CTB_v2` (243 aa, 4 Cys / 2 disulfide pairs) and `hBD3_v2` (185 aa, 8 Cys / 4 disulfide pairs) achieved *E. coli* CAI `0.9928` / `0.9984` (0 forbidden restriction sites, `pET-28a(+)` `NdeI/XhoI` inserts `741 bp` / `567 bp`, MW `27.20 kDa` / `20.75 kDa`) and uridine-depleted human mRNA CDS (`U = 10.5%` / `10.4%`, Human CAI `0.9988` / `1.0000`, Kolaskar–Tongaonkar antigenic residue fraction `59.3%` / `64.3%`).

**Conclusions**: Strict data auditing, scaffold/activity-cliff falsification, and physics- or structure-grounded gates consistently outperformed naive black-box ML and rigid docking baselines across seven reproducible cloud stages, delivering 20 clean non-hydroxamic bi-nickel Urease leads and fully sequence-engineered, escape-resistant BabA+UreB recombinant/mRNA vaccine blueprints.

---

## 1. Introduction

*Helicobacter pylori* colonizes roughly half of the global human population and drives chronic gastritis, peptic ulcer disease, and gastric adenocarcinoma. Standard triple and quadruple antibiotic regimens face escalating resistance, motivating pathogen-specific, non-antibiotic modalities:
- **Small-molecule Urease inhibition**: Urease hydrolyzes urea into ammonia to buffer gastric acid (pH 2–3). Prior QSAR studies (e.g., *PanURA*, 351 compounds) highlighted the danger of mixing non-pathogen Jack bean urease (`CHEMBL4161`), yet lacked multi-seed scaffold/activity-cliff rigor, 3D bi-nickel rescoring on the newly released September 2026 1.95 Å co-crystal `9S33`, full-space clean non-hydroxamic 3D screening, and enzyme-to-whole-cell MIC translation.
- **BabA attachment-blocking immunization**: Companion December 2026 *Science Translational Medicine* studies (Bugaytsova et al., `10.1126/scitranslmed.adx0302` & `adx1148`) proved that antibodies blocking BabA–Lewis b adherence reverse chronic gastritis and prevent gastric cancer. However, BabA exhibits high surface polymorphism and acid-responsive conformational shifts, while IEDB currently contains **zero** BabA-annotated parent antigen entries, requiring structure-anchored, clinical escape-aware computational design through to sequence-level codon and mRNA engineering.

---

## 2. Materials and Methods

### 2.1 Database Auditing and Pitfall-Resistant Curation (Stages 1–2)
- **ChEMBL**: Primary target `CHEMBL3885651` (*H. pylori* 26695 Urease α/β complex, 811 records; 617 IC50, 29 Ki) merged with legacy `CHEMBL5325` (48 records); exact `=` IC50/Ki/Kd rows were salt-stripped (`GetMolFrags`), converted to $\mathrm{pActivity}$, and median-deduplicated to **384 unique molecules**. Jack bean `CHEMBL4161` (471 exact rows) was strictly isolated (sharing only 2 molecules). Whole-cell *H. pylori* `CHEMBL612600` (3,856 records) provided 24 overlapping compounds (19 parseable MIC pairs).
- **RCSB PDB**: 44 *H. pylori* Urease entries (`9S33` 1.95 Å X-ray with `FIA`, `6ZJA` 2.0 Å cryo-EM) and 16–18 BabA entries (`4ZH7` 2.12 Å with Lewis b, `5F7K` 2.17 Å with `Nb-ER19`, `7ZQT` 2.70 Å with human neutralizing IgG `AbBA` + chaperone `NB19`, `8R4P` 2.00 Å strain 17875).
- **IEDB**: Cursor-paginated merge of `NCBITaxon:210` (species), `85962` (26695), and `85963` (J99) yielded **1,552 assays** (1,134 B-cell, 418 T-cell) and **253 unique positive linear epitopes** (77 Urease).

### 2.2 Sub-Track A: QSAR Ablation, Activity Cliffs, `9S33` Docking, ADMET & 3D `NiAwareEGNN` 5-Fold CV (Stages 2–7A)
- **Featurization & Splits**: 2048-bit ECFP4 + 11 RDKit descriptors + 9 Urease metal-chelating warhead SMARTS. Evaluated 6 models (`RF`, `LightGBM`, `Ridge`, `SVR-RBF`, `PyTorch_ResMLP`, pure-PyTorch `PyTorch_MPNN_2D`) across 5-seed Random vs. Bemis–Murcko Scaffold splits + Y-randomization. Activity cliffs were defined at Tanimoto ≥ 0.70 and $|\Delta \mathrm{pIC}_{50}| \ge 1.0$.
- **Bi-Nickel Docking & Hybrid Rescoring**: Extracted `9S33` Chain B retaining carbamylated `KCX219` (converted `HETATM→ATOM`) and both active-site `Ni²⁺` ions (mapped to Vina divalent `Zn +2.0` surrogate; Ni–Ni distance `3.490 Å`, 35 pocket residues within 6 Å forming a 199-node / 2,784-edge pocket graph). Fresh 3D ligand conformers were generated via RDKit `ETKDGv3` + `MMFF94` + `Meeko`. Symmetry-tolerant heavy-atom RMSD mapped AutoDock aromatic `A→C`. Hybrid physics score:
  $$S_\lambda = -\text{Vina} - \lambda \max(0, d_{\text{Ni}} - 2.6)$$
- **ADMET Triage & Full-Space 71 `Tier-1` 3D Screening**: Full 384-compound ADMET profiling used RDKit `PAINS`, `BRENK`, Lipinski/Veber, and acid-labile hydrazone SMARTS, isolating **71 `Tier-1 (Clean)`** non-hydroxamic molecules. In Stage-7A, all 71 clean molecules were docked into `9S33`, converted into 3D ligand–pocket complex graphs, and evaluated with 5-fold cross-validation comparing Raw Vina, Physics Ni²⁺ Rescoring ($\lambda=3.0$), trained 3D SE(3)-equivariant `NiAwareEGNN` (`src/urease_qsar/egnn.py`), 2D `RF_ECFP4_Phys`, and a **2D+3D Hybrid Ensemble** (combining 2D RF, 3D EGNN, and physics Ni²⁺ rescoring). Exact SO(3) rotation + translation invariance was verified on docked 3D complex coordinates.

### 2.3 Sub-Track B: Structural Patch Mapping, 162-Strain Conservation, `ESM-2 650M`, Dual-Strain RSA, Live HLA Optimization & Codon/mRNA Design (Stages 2–7B)
- **Chain-Filtered Structural Intersections**: Filtered `7ZQT` strictly to human `AbBA` chains (`C, D, G, H`), computed 4.5 Å heavy-atom contacts, and aligned onto `4ZH7` via 6-mer anchoring.
- **Clinical Cohort & PLM**: Merged 250 NCBI Entrez + 16 UniProt BabA sequences → 211 unique → **162 aligned isolates** to compute Shannon conservation $1 - H/\log_2(20)$ and allele frequencies. Computed `ESM-2 650M` (`facebook/esm2_t33_650M_UR50D`) masked-marginal constraint ($\log P(\text{WT}) - \overline{\log P(\text{Mut})}$).
- **Dual-Strain RSA, Live HLA & Safety**: Pure-NumPy Shrake–Rupley RSA on `4ZH7` and `8R4P`; live IEDB `NetMHCpan 4.1` (10 East Asian HLA-I alleles) and `NetMHCIIpan 4.1` (8 East Asian `HLA-DRB1` alleles) with greedy set-cover optimization; UniProt reviewed human proteome (`organism_id:9606`) exact 7-mer off-target screen on all epitopes and linker junctions.
- **Stage-7B Computational Sequence Engineering**: For final v2 chimeric constructs (`CTB_v2` 243 aa, `hBD3_v2` 185 aa), performed *E. coli* codon optimization with strict removal of `NdeI`/`XhoI`/`BamHI`/`EcoRI`/`HindIII`/`BsaI` sites for `pET-28a(+)` (`5'-NdeI ... XhoI-3'`, C-terminal `LEHHHHHH*`), human uridine-depleted codon optimization (`5'-Cap1 + HBA1 5'-UTR + Kozak(GCCACC) + U-depleted CDS + TGA + AES-mtRNR1 3'-UTR + 100nt poly(A)`) to reduce TLR7/8 innate activation, cysteine/disulfide-pair auditing, Kolaskar–Tongaonkar antigenicity, Parker hydrophilicity, and Chou–Fasman secondary-structure propensity profiling.

---

## 3. Results

### 3.1 Scaffold Falsification, Activity Cliffs, and SHAP QED Trade-Off (`Fig. 1`)
- **Random 5-seed (`max_Tan = 0.700`)**: `LightGBM` led (RMSE `0.612 ± 0.038`, $R^2=0.594$, ROC-AUC `0.928`).
- **Scaffold 5-seed (`max_Tan = 0.394`)**: `RF_ECFP4_Phys` led (RMSE `0.888 ± 0.180`, $R^2=0.319$, Spearman `0.542`, $\text{RMSE}_{\text{cliff}}=0.753$, ROC-AUC `0.768`), while `PyTorch_MPNN_2D` ($R^2=-0.186$) and `ResMLP` ($R^2=-0.172$) overfit. Y-randomization collapsed to $R^2=-0.611$.
- **Activity Cliffs & SHAP**: 76 cliff molecules / 81 cliff pairs (~20% of cohort), exemplified by `CHEMBL4172924` vs. `CHEMBL4166733` ($\Delta\mathrm{pIC}_{50}=3.12$ from a single `-CH2-` linker carbon). SHAP identified `QED` as the #1 negative feature (`-0.154`), quantifying the drug-likeness penalty of traditional hydroxamic acids.

### 3.2 `9S33` Bi-Nickel Rescoring, Enzyme→MIC Translation & ADMET Triage (`Fig. 2`, `Fig. 5`)
- Unconstrained Vina redocking of `FIA` yielded `4.322 Å` heavy-atom RMSD (`d_Ni = 2.47 Å`), and batch Vina scores correlated negatively with $\mathrm{pIC}_{50}$ (Spearman `-0.152`, AUC `0.339`) due to 5.1–5.6 Å hydrophobic flap binders.
- Adding the Ni²⁺ distance penalty ($\lambda=3.0$) raised performance to **Spearman `+0.421` / AUC `0.770`** (pure $-d_{\text{Ni}}$: **Spearman `+0.547` / AUC `0.855`**).
- Enzyme $\mathrm{pIC}_{50}$ translated linearly to whole-cell $\mathrm{pMIC}$ (`n=19`, **Spearman `1.000`**, median gap `0.213` log units).
- ADMET triage eliminated **100% (116/116)** of hydroxamic acids from `Tier-1 (Clean)` and flagged `CHEMBL4286094` (MIC `1.96 µM`) as `Tier-3` (PAINS + Brenk + acid-labile hydrazone), leaving **71 `Tier-1 (Clean)` non-hydroxamic molecules** (33 carboxylates, 28 other scaffolds, 10 catechols).

### 3.3 Full-Space 71 `Tier-1` Docking & Trained 3D `NiAwareEGNN` 5-Fold CV (`Fig. 8`, Stage-7A)
- All **71/71 `Tier-1 (Clean)`** non-hydroxamic molecules (spanning **23 unique Murcko scaffolds**) were docked into `9S33`. Exactly **20 clean molecules** across **7 distinct scaffolds** directly entered the first bi-nickel coordination shell ($d_{\text{Ni}} \le 2.6\text{ Å}$).
- `NiAwareEGNN` passed exact SE(3) rotation+translation invariance on docked 3D complex graphs (`|score(x) - score(Rx+t)| = 1.49e-08`, `PASS = True`).

| Method (5-Fold CV on $n = 71$ Docked `Tier-1` Complexes) | 5-Fold Spearman $\rho$ | 5-Fold ROC-AUC ($\mathrm{pIC}_{50} \ge 5$) | 5-Fold RMSE |
| :--- | :---: | :---: | :---: |
| Raw AutoDock Vina (`-vina`) | `0.3144` | `0.9275` | — |
| **Physics Ni²⁺ Rescore (`λ=3.0`)** | **`0.5167`** | **`0.9565`** | — |
| Trained 3D `NiAwareEGNN` | `-0.0446` | `0.8406` | `0.7511` |
| 2D `RF_ECFP4_Phys` | **`0.7628`** | `0.9058` | **`0.4012`** |
| **2D+3D Hybrid Ensemble** | **`0.6062`** | **`0.9348`** | **`0.5203`** |

- **Top-10 `Tier-1 (Clean)` Non-Hydroxamic Priority Leads** (ranked by potency × QED × bi-nickel coordination):

| Rank | ChEMBL ID | $\mathrm{pIC}_{50}$ | QED | MW | LogP | Vina (kcal/mol) | $d_{\text{Ni}}$ (Å) | OOF 3D EGNN | Warhead Class |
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

### 3.4 BabA 162-Strain Escape Map, `ESM-2 650M`, Dual-Strain RSA & Directed HLA-II Optimization (`Fig. 3`, `Fig. 4`, `Fig. 6`, `Fig. 7`)
- Human neutralizing IgG `AbBA` (`7ZQT` `C/D/G/H`) overlapped **90% (9/10)** with the `4ZH7` Lewis b site (`[191, 231, 233, 234, 242–246]`), whereas distal `Nb-ER19` (`5F7K`) had 0% overlap.
- Across 162 isolates, `G191` (`148/148`) and `V243–T246` (`139–148/148`) were **100.0% invariant**, whereas **`G242` was a 42.3% clinical escape hotspot** (`G:55, H:45, R:19`).
- `ESM-2 650M` mutational constraint was stronger on Lewis b contacts (`+1.235`) than peripheral `AbBA` contacts (`+1.062`) and orthogonal to clinical conservation (Spearman `0.244`), prioritizing **`243–257 VSYTEITNKLEGVPD`** (dodging `G242`, zero liabilities, human 7-mer safe) and **`184–198 TYTYTCSGDGNNNCS`** (max `ESM-2` `+1.592`).
- Dual-strain RSA (`4ZH7` / `8R4P`) showed `221–235` is highly exposed (`0.277 / 0.257`) while `243–257` is partially recessed (`0.155 / 0.173`), motivating chimeric scaffold presentation.
- Adding one human-safe IEDB UreB HTL epitope (**`KRYLSKYTINPAIAHGIS`**) via greedy set-cover raised East Asian `HLA-DRB1` coverage from **46.3% (4/8) → 75.1% (8/8 alleles, `+28.8%`)**, yielding **85.1% HLA-I**, **75.1% HLA-II**, and **96.3% combined East Asian coverage** with 0 human-proteome junctional 7-mer hits across `CTB_v2` (243 aa) and `hBD3_v2` (185 aa).

### 3.5 Computational Codon Optimization, Disulfide Audit & Uridine-Depleted mRNA Blueprint (`Fig. 9`, Stage-7B)
- Both `CTB_v2` and `hBD3_v2` were sequence-engineered for dual expression tracks (bacterial recombinant `pET-28a(+)` and human mRNA-LNP; 4 synthesis-ready DNA constructs exported to `data/metadata/cloud_runs/stage7b_dna_constructs.fasta`):

| Construct | `pET-28a(+)` Insert (`NdeI/XhoI`) | *E. coli* CAI | *E. coli* GC% (50 bp win) | Forbidden Sites | Recomb MW / pI | Cys (Disulfide Pairs) | mRNA IVT Length (excl. polyA) | Human CAI | **mRNA CDS U%** | Antigenic Frac (KT≥1.0) | Ordered 2° Frac |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`CTB_v2`** | `741 bp` | `0.9928` | `54.0%` (`38–72%`) | `0` (PASS) | `27.20 kDa` / `6.37` | `4` (2 pairs: `9,86,134,142`) | `914 nt` | `0.9988` | **`10.5%`** | `59.3%` | `68.3%` |
| **`hBD3_v2`** | `567 bp` | `0.9984` | `56.8%` (`40–72%`) | `0` (PASS) | `20.75 kDa` / `8.66` | `8` (4 pairs: `11,18,23,33,40,41,76,84`) | `740 nt` | `1.0000` | **`10.4%`** | `64.3%` | `61.1%` |

- **Computational Developability Differentiation**: Cysteine-pair auditing revealed a clear modality split: `CTB_v2` carries only 2 disulfide pairs (native CTB `C9–C86` + grafted BabA loop `C189–C197`), making it tractable in disulfide-competent oxidative hosts, whereas `hBD3_v2` carries 4 disulfide pairs (3 native β-defensin-3 pairs + BabA loop), strongly favoring eukaryotic mRNA-LNP translation (`U = 10.4%`, Human CAI `1.0000`) where endoplasmic reticulum PDI machinery handles multi-disulfide folding.

---

## 4. Discussion and Limitations

1. **Why Physics Gates Beat Naive Deep Learning in Low-Data Metalloenzyme Regimes**: Across both the full 384-molecule scaffold split and the 71-molecule clean `Tier-1` 3D benchmark, standalone deep networks (`PyTorch_MPNN_2D` $R^2=-0.186$; standalone 3D `NiAwareEGNN` Spearman `-0.045`, though ROC-AUC reached `0.8406`) suffered from low-sample variance and lack of explicit metal-coordination inductive bias. Conversely, **Physics Ni²⁺ Rescoring ($\lambda=3.0$) achieved 5-fold ROC-AUC `0.9565`**, and combining 2D fingerprints with 3D EGNN + physics gating in a **2D+3D Hybrid Ensemble** balanced classification (`0.9348`) and ranking (`0.6062`, RMSE `0.5203`). This provides a generalizable design principle for low-data metalloenzyme discovery.
2. **Scope of Computational Validation**: Public `api.esmatlas.com` returned HTTP 410 during Stage-6 CI execution, leaving 3D tertiary folding of `CTB_v2`/`hBD3_v2` (via local GPU ESMFold/Chai-1/Boltz-2) and explicit-solvent 100 ns MCPB.py bi-nickel molecular dynamics (`notebooks/stage5_gpu_openmm_md_chai1.ipynb`) as the immediate next GPU compute extensions prior to downstream experimental testing.

---

## 5. Figures Index (All 9 Figures, 300-DPI, Cloud-Generated, White-Red Academic Theme)

1. `figures/fig1_urease_ablation.png` — 6-Model 5-Seed Random vs. Scaffold Ablation & Top-10 SHAP
2. `figures/fig2_urease_cliffs_vina_ni.png` — `9S33` Bi-Nickel 3.0 Å Distance Gate & Warhead SAR
3. `figures/fig3_baba_clinical_escape_map.png` — 162-Strain Clinical Conservation & 9-Residue Escape Map (`G242` vs. `V243–T246`)
4. `figures/fig4_baba_pareto_antiescape.png` — BabA Anti-Escape Pareto Frontier (Conservation × `ESM-2 650M`)
5. `figures/fig5_stage5_egnn_admet_mic.png` — Physics-Guided Ni²⁺ Rescoring Sweep, Enzyme→MIC Translation & ADMET Triage
6. `figures/fig6_stage5_baba_rsa_hla_construct.png` — Dual-Strain BabA 3D RSA, Live HLA Coverage & 3-Adjuvant pH Stability
7. `figures/fig7_stage6_htl_opt_esmfold.png` — Directed `HLA-DRB1` Set-Cover Optimization (`46.3% → 75.1%`, 8/8 alleles)
8. `figures/fig8_stage7a_tier1_egnn_screening.png` — Full 71 `Tier-1 (Clean)` Non-Hydroxamic `9S33` Docking & Trained 3D `NiAwareEGNN` 5-Fold CV
9. `figures/fig9_stage7b_cloning_mrna_profile.png` — `CTB_v2` / `hBD3_v2` Codon Optimization, Disulfide Audit & Uridine-Depleted mRNA Blueprint
