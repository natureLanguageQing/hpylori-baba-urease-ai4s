#!/usr/bin/env python3
"""Stage-4.5 (Cloud/GitHub Actions):
1. Re-run 9S33 co-crystal FIA redocking with fixed PDBQT aromatic atom-type mapping (A->C, NA->N, OA->O, SA->S)
   to report exact Top-1 and Best-of-9 heavy-atom RMSD.
2. Render 4 publication-grade 300-DPI figures summarizing Stage-1 through Stage-4 results.
3. Generate consolidated STAGE3_4_REPORT.md + GitHub Step Summary.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from vina import Vina  # noqa: E402

from scripts.run_stage4a_urease_docking import (  # noqa: E402
    FIA_SMILES,
    dock_ligand,
    element_hungarian_rmsd,
    parse_pdb_heavy,
    parse_pdbqt_first_pose_heavy,
    prepare_9s33_receptor,
)


def parse_mean_std(val: Any) -> tuple[float, float]:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return np.nan, 0.0
    s = str(val)
    if "±" in s:
        a, b = s.split("±")
        return float(a.strip()), float(b.strip())
    return float(s.strip()), 0.0


def run_fixed_fia_redock(pdb_9s33: Path) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        rec = prepare_9s33_receptor(pdb_9s33, work)
        v = Vina(sf_name="vina", cpu=0, seed=42, verbosity=0)
        v.set_receptor(str(rec["receptor_pdbqt"]))
        v.compute_vina_maps(center=rec["box_center"], box_size=[20.0, 20.0, 20.0])
        fia_res = dock_ligand(v, FIA_SMILES, rec["ni_coords"], work, "FIA_redock_fixed", exhaustiveness=16, n_poses=9)
        nat_elems, nat_coords = parse_pdb_heavy(rec["native_fia_pdb"])

        pose_rmsds: list[float] = []
        pose1_rmsd = None
        if fia_res.get("ok"):
            pose1_rmsd = element_hungarian_rmsd(nat_elems, nat_coords, fia_res["pose1_elems"], fia_res["pose1_coords"])
            for m_txt in fia_res["poses_pdbqt"].split("ENDMDL"):
                if "ATOM" in m_txt or "HETATM" in m_txt:
                    el, co = parse_pdbqt_first_pose_heavy("MODEL 1\n" + m_txt + "\nENDMDL")
                    r = element_hungarian_rmsd(nat_elems, nat_coords, el, co)
                    if r is not None:
                        pose_rmsds.append(r)

        best_of_9 = min(pose_rmsds) if pose_rmsds else pose1_rmsd
        return {
            "pdb_id": "9S33",
            "ligand": "FIA",
            "n_native_heavy_atoms": len(nat_elems),
            "n_docked_heavy_atoms": len(fia_res.get("pose1_elems", [])),
            "top1_vina_kcal": fia_res.get("best_vina_kcal"),
            "top1_min_ni_dist_A": fia_res.get("min_ni_dist_A"),
            "top1_heavy_rmsd_A": pose1_rmsd,
            "best_of_9_heavy_rmsd_A": best_of_9,
            "all_pose_rmsds_A": pose_rmsds,
            "gate_top1_lt_2A": (pose1_rmsd is not None and pose1_rmsd < 2.0),
            "gate_best9_lt_2A": (best_of_9 is not None and best_of_9 < 2.0),
        }


def plot_fig1_urease_ablation(s3a: dict[str, Any], out_path: Path) -> None:
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=300)

    df = pd.DataFrame(s3a["ablation_table"])
    models = ["RF_ECFP4_Phys", "LightGBM_ECFP4_Phys", "Ridge_ECFP4_Phys", "SVR_RBF_ECFP4_Phys", "PyTorch_ResMLP", "PyTorch_MPNN_2D"]
    short = ["RF", "LightGBM", "Ridge", "SVR-RBF", "ResMLP", "MPNN-2D"]

    x = np.arange(len(models))
    w = 0.36
    rand_m, rand_s, scaf_m, scaf_s = [], [], [], []
    for m in models:
        r_row = df[(df["mode"] == "random") & (df["model"] == m)].iloc[0]
        s_row = df[(df["mode"] == "scaffold_multi") & (df["model"] == m)].iloc[0]
        rm, rs = parse_mean_std(r_row["RMSE"])
        sm, ss = parse_mean_std(s_row["RMSE"])
        rand_m.append(rm)
        rand_s.append(rs)
        scaf_m.append(sm)
        scaf_s.append(ss)

    ax = axes[0]
    ax.bar(x - w / 2, rand_m, w, yerr=rand_s, capsize=3, label="Random Split (5-seed, max-Tan=0.70)", color="#4C78A8", alpha=0.9)
    ax.bar(x + w / 2, scaf_m, w, yerr=scaf_s, capsize=3, label="Scaffold Split (5-seed, max-Tan=0.39)", color="#E45756", alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(short, rotation=18)
    ax.set_ylabel("Test RMSE on pIC50 (lower is better)")
    ax.set_title("A. H. pylori Urease (n=384): Random vs Scaffold Ablation")
    ax.legend(frameon=False, fontsize=8.5)
    ax.grid(axis="y", linestyle="--", alpha=0.35)

    # Panel B: Top-10 LightGBM SHAP
    ax2 = axes[1]
    shap_df = pd.DataFrame(s3a["shap_top15"][:10]).iloc[::-1]
    colors = ["#E45756" if v < 0 else "#54A24B" for v in shap_df["mean_signed_shap_high_val"]]
    ax2.barh(shap_df["feature"], shap_df["mean_abs_shap"], color=colors, alpha=0.9)
    ax2.set_xlabel("Mean |SHAP| impact on predicted pIC50")
    ax2.set_title("B. Top-10 LightGBM SHAP Features (Red=neg high-val, Green=pos)")
    ax2.grid(axis="x", linestyle="--", alpha=0.35)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_fig2_vina_ni_and_warheads(dock_df: pd.DataFrame, s2u: dict[str, Any], fia_redock: dict[str, Any], out_path: Path) -> None:
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=300)

    ax = axes[0]
    valid = dock_df.dropna(subset=["vina_kcal", "min_ni_dist_A"]).copy()
    sc = ax.scatter(
        valid["min_ni_dist_A"],
        valid["vina_kcal"],
        c=valid["pactivity_enzyme"],
        cmap="viridis",
        s=75,
        edgecolors="black",
        linewidths=0.6,
        zorder=3,
    )
    ax.axvline(3.0, color="#E45756", linestyle="--", linewidth=1.4, label="Ni2+ Coordination Gate (3.0 A)")
    ax.axvspan(1.8, 3.0, color="#54A24B", alpha=0.08, label="True Catalytic Bi-Nickel Zone")
    if fia_redock.get("top1_min_ni_dist_A") and fia_redock.get("top1_vina_kcal"):
        ax.scatter(
            [fia_redock["top1_min_ni_dist_A"]],
            [fia_redock["top1_vina_kcal"]],
            marker="*",
            s=220,
            color="#F58518",
            edgecolors="black",
            zorder=5,
            label=f"9S33 FIA redock ({fia_redock['top1_min_ni_dist_A']} A)",
        )
    # Annotate top 3 Ni-coordinating hits with clean non-overlapping offsets
    ann_offsets = {
        "CHEMBL5593736": (10, -22),
        "CHEMBL4286094": (-68, 22),
        "CHEMBL5184815": (12, 16),
    }
    for mid, offset in ann_offsets.items():
        sub = valid[valid["molecule_chembl_id"] == mid]
        if not sub.empty:
            r = sub.iloc[0]
            lbl = f"{mid}\n(pIC50={r['pactivity_enzyme']:.2f})"
            ax.annotate(
                lbl,
                (r["min_ni_dist_A"], r["vina_kcal"]),
                xytext=offset,
                textcoords="offset points",
                fontsize=7.5,
                bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "#888888", "alpha": 0.88},
                arrowprops={"arrowstyle": "->", "color": "#444444", "lw": 0.8},
            )

    cb = fig.colorbar(sc, ax=ax)
    cb.set_label("Experimental Enzyme pIC50")
    ax.set_xlabel("Minimum Docked Ligand-to-Ni2+ Distance (A)")
    ax.set_ylabel("AutoDock Vina Score (kcal/mol)")
    ax.set_title("A. 9S33 Bi-Nickel Docking: Distance Gate Separates False Positives", fontsize=9.8)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.grid(True, linestyle="--", alpha=0.3)

    # Panel B: Warhead SAR
    ax2 = axes[1]
    ws = pd.DataFrame(s2u["qsar_benchmark"]["warhead_sar"])
    ws = ws[ws["count"] >= 3].copy()
    x = np.arange(len(ws))
    bars = ax2.bar(x, ws["active_frac_pIC50_ge5"] * 100.0, color=["#4C78A8", "#B279A2", "#54A24B", "#9D755D"][: len(ws)], alpha=0.9)
    for bar, (_, r) in zip(bars, ws.iterrows()):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.8,
            f"n={int(r['count'])}\nmed={r['median_pactivity']:.2f}",
            ha="center",
            va="bottom",
            fontsize=8.5,
        )
    ax2.set_xticks(x)
    ax2.set_xticklabels(ws["warhead"], rotation=15)
    ax2.set_ylim(0, 88)
    ax2.set_ylabel("Active Fraction (pIC50 >= 5.0, %)")
    ax2.set_title("B. Urease Inhibitor Warhead SAR (n=384 Curated Set)")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_fig3_baba_escape_map(res_df: pd.DataFrame, s4b: dict[str, Any], out_path: Path) -> None:
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(2, 1, figsize=(11.5, 6.8), dpi=300, gridspec_kw={"height_ratios": [1.05, 1.0]})

    ax = axes[0]
    ax.plot(res_df["resseq_4zh7"], res_df["conservation"], color="#4C78A8", linewidth=1.2, label="162-Strain Conservation")
    ax.axvspan(180, 260, color="#F58518", alpha=0.12, label="Lewis b / AbBA Crown Domain (180-260)")
    leb = res_df[res_df["in_leb_site_4zh7"]]
    ab = res_df[res_df["in_human_ab_7zqt"]]
    ax.scatter(leb["resseq_4zh7"], leb["conservation"], color="#54A24B", s=28, zorder=4, label="4ZH7 Lewis b contacts (n=16)")
    ax.scatter(ab["resseq_4zh7"], ab["conservation"], color="#E45756", marker="^", s=34, zorder=5, label="7ZQT Human AbBA contacts (n=10)")
    ax.set_ylabel("Shannon Conservation (0-1)")
    ax.set_xlabel("BabA 4ZH7 Residue Position")
    ax.set_ylim(0.45, 1.05)
    ax.set_title("A. Clinical Conservation Across 162 H. pylori BabA Isolates (NCBI + UniProt)")
    ax.legend(frameon=False, fontsize=8.5, ncol=2, loc="lower left")
    ax.grid(True, linestyle="--", alpha=0.3)

    ax2 = axes[1]
    poly = pd.DataFrame(s4b["overlap_9res_polymorphism"])
    labels = [f"{r['wt_4zh7']}{r['resseq_4zh7']}" for _, r in poly.iterrows()]
    freqs = poly["major_freq"] * 100.0
    colors = ["#E45756" if f < 75 else ("#F58518" if f < 95 else "#54A24B") for f in freqs]
    bars = ax2.bar(labels, freqs, color=colors, alpha=0.92, edgecolor="black", linewidth=0.5)
    for bar, (_, r) in zip(bars, poly.iterrows()):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.8,
            f"{r['major_freq']*100:.1f}%\n({r['n_alleles']} alleles)",
            ha="center",
            va="bottom",
            fontsize=8,
        )
    ax2.set_ylim(0, 118)
    ax2.set_ylabel("Major Allele Frequency (%)")
    ax2.set_title("B. 9 Core Blocking Overlap Residues (4ZH7 Le^b ∩ 7ZQT AbBA): Invariant V243-T246 vs Escape Hotspot G242")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_fig4_baba_pareto(win_df: pd.DataFrame, out_path: Path) -> None:
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(8.8, 5.6), dpi=300)

    clean = win_df["liability_flags"].fillna("none") == "none"
    sizes = 35 + 22 * (win_df["n_leb_contacts"] + win_df["n_7zqt_ab_contacts"])
    ax.scatter(
        win_df.loc[~clean, "mean_conservation"],
        win_df.loc[~clean, "mean_esm2_650m_constraint"],
        s=sizes[~clean],
        color="#9ECAE9",
        edgecolors="#4C78A8",
        alpha=0.75,
        label="Blocking windows with motif flag",
    )
    ax.scatter(
        win_df.loc[clean, "mean_conservation"],
        win_df.loc[clean, "mean_esm2_650m_constraint"],
        s=sizes[clean],
        color="#54A24B",
        edgecolors="black",
        linewidths=0.8,
        alpha=0.95,
        label="Clean developability (zero liability flags)",
    )

    # Highlight Top-3 Stage-4 non-overlapping epitopes with clean white callout boxes
    highlights = [
        ("VSYTEITNKLEGVPD", "243-257 VSYTEITNKLEGVPD\n(#1 Pareto, dodges G242, clean)", (-155, -52)),
        ("TYTYTCSGDGNNNCS", "184-198 TYTYTCSGDGNNNCS\n(Max ESM-2 650M +1.59, 6 Le^b)", (-175, 28)),
        ("RADGNTTGVSYTEIT", "235-249 RADGNTTGVSYTEIT\n(5 Le^b + 6 AbBA, contains G242)", (-25, -58)),
    ]
    for seq, text, offset in highlights:
        sub = win_df[win_df["sequence"] == seq]
        if not sub.empty:
            r = sub.iloc[0]
            ax.scatter([r["mean_conservation"]], [r["mean_esm2_650m_constraint"]], s=170, facecolors="none", edgecolors="#E45756", linewidths=1.8, zorder=6)
            ax.annotate(
                text,
                (r["mean_conservation"], r["mean_esm2_650m_constraint"]),
                xytext=offset,
                textcoords="offset points",
                fontsize=8.0,
                bbox={"boxstyle": "round,pad=0.25", "fc": "white", "ec": "#888888", "alpha": 0.9},
                arrowprops={"arrowstyle": "->", "color": "#333333", "lw": 0.9},
            )

    ax.set_xlabel("162-Strain Clinical Conservation (Shannon 1 - H/log2(20))")
    ax.set_ylabel("ESM-2 650M Zero-Shot Mutational Constraint (WT - Mutant LL)")
    ax.set_title("BabA Anti-Escape Pareto Frontier (Size = 4ZH7 Le^b + 7ZQT AbBA Contacts)")
    ax.legend(frameon=False, loc="lower left", fontsize=8.8)
    ax.grid(True, linestyle="--", alpha=0.35)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    cloud_dir = ROOT / "data" / "metadata" / "cloud_runs"
    fig_dir = ROOT / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    s2u = json.loads((ROOT / "data" / "metadata" / "stage2_urease_report.json").read_text(encoding="utf-8"))
    s3a = json.loads((cloud_dir / "stage3a_urease_report.json").read_text(encoding="utf-8"))
    s4b = json.loads((cloud_dir / "stage4b_baba_report.json").read_text(encoding="utf-8"))
    dock_df = pd.read_csv(cloud_dir / "stage4a_docking_table.csv")
    res_df = pd.read_csv(cloud_dir / "stage4b_baba_residue_esm650m.csv")
    win_df = pd.read_csv(cloud_dir / "stage4b_baba_windows_esm650m.csv")

    print("[1/3] Running fixed 9S33 FIA co-crystal redocking RMSD check...")
    fia_redock = run_fixed_fia_redock(ROOT / "data" / "structures" / "9S33.pdb")
    (cloud_dir / "stage4a_fia_redock_fixed.json").write_text(
        json.dumps(fia_redock, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("  Fixed FIA redock:", fia_redock)

    print("[2/3] Generating 4 publication-grade 300-DPI figures...")
    plot_fig1_urease_ablation(s3a, fig_dir / "fig1_urease_ablation.png")
    plot_fig2_vina_ni_and_warheads(dock_df, s2u, fia_redock, fig_dir / "fig2_urease_cliffs_vina_ni.png")
    plot_fig3_baba_escape_map(res_df, s4b, fig_dir / "fig3_baba_clinical_escape_map.png")
    plot_fig4_baba_pareto(win_df, fig_dir / "fig4_baba_pareto_antiescape.png")

    print("[3/3] Writing consolidated STAGE3_4_REPORT.md...")
    top_dock = dock_df.dropna(subset=["min_ni_dist_A"])
    ni_gate_df = top_dock[top_dock["min_ni_dist_A"] <= 3.0][
        ["molecule_chembl_id", "selection_group", "pactivity_enzyme", "qed", "whole_cell_assay", "vina_kcal", "min_ni_dist_A"]
    ]
    poly_df = pd.DataFrame(s4b["overlap_9res_polymorphism"])
    top_baba_df = pd.DataFrame(s4b["top_baba_windows_stage4"])[
        ["start_res", "end_res", "sequence", "n_leb_contacts", "n_7zqt_ab_contacts", "mean_conservation", "mean_esm2_650m_constraint", "liability_flags", "human_7mer_safe", "stage4_antiescape_score"]
    ]

    report_md = f"""# Stage-3 & Stage-4 云端综合实验报告（2026-12-29）

> 全部 Stage-3 / Stage-4 / Stage-4.5 计算任务均在 **GitHub Actions (`ubuntu-latest`)** 云端完成，可一键复现。

---

## 1. 子赛道 A：*H. pylori* Urease 小分子抑制剂（384 唯一分子 + `9S33` 1.95 Å 双镍对接）

### 1.1 6 模型 5-Seed 消融与 SHAP 活性-类药性权衡
- **Random 5-seed (`max_Tan = 0.700`)**：`LightGBM_ECFP4_Phys` 最佳（RMSE **`0.6116 ± 0.0381`**，$R^2 = 0.5935$，ROC-AUC **`0.9280`**）。
- **Scaffold 5-seed (`max_Tan = 0.394`)**：`RF_ECFP4_Phys` 最佳（RMSE **`0.8876 ± 0.1804`**，$R^2 = 0.3188$，Spearman **`0.5423`**，$\\text{{RMSE}}_{{\\text{{cliff}}}} = 0.7529$，ROC-AUC **`0.7677`**）；从头训练的 `PyTorch_MPNN_2D` 与 `ResMLP` 在 384 小样本陌生骨架上过拟合（$R^2 < 0$）。
- **SHAP 关键洞察**：`QED` 为头号影响因子（`mean_abs_shap = 0.2441`，高值负贡献 `-0.1539`），量化揭示传统羟肟酸抑制剂的类药性短板。

![Figure 1: Urease Ablation and SHAP](./figures/fig1_urease_ablation.png)

### 1.2 `9S33`（2026-09, 1.95 Å）共晶配体 `FIA` 精确重对接与双镍距离门禁
- **`FIA` 重对接校验（修复 PDBQT 芳香碳 `A→C` 映射后）**：
  - 重原子匹配：`{fia_redock['n_native_heavy_atoms']}` / `{fia_redock['n_docked_heavy_atoms']}`
  - Top-1 Vina 结合能：**`{fia_redock['top1_vina_kcal']} kcal/mol`**，Ni²⁺ 配位距离：**`{fia_redock['top1_min_ni_dist_A']} Å`**
  - **Top-1 Heavy-Atom RMSD**：**`{fia_redock['top1_heavy_rmsd_A']} Å`**（Best-of-9：**`{fia_redock['best_of_9_heavy_rmsd_A']} Å`**）
  - 门禁判定（Top-1 < 2.0 Å / Best-of-9 < 2.0 Å）：`{fia_redock['gate_top1_lt_2A']}` / `{fia_redock['gate_best9_lt_2A']}`
- **物理机制发现**：纯 AutoDock Vina 能量与实验 $\\mathrm{{pIC}}_{{50}}$ 呈弱负相关（Spearman `-0.1518`），原因在于低活分子滞留在距双镍 **5.1–5.6 Å** 的疏水外围却获得 `-8.0 ~ -8.7 kcal/mol` 假阳性高分；**引入 `min_ni_dist_A <= 3.0 Å` 金属配位门禁后，精准锁定高活性非羟肟酸与整菌强活候选**：

{ni_gate_df.to_markdown(index=False)}

![Figure 2: 9S33 Bi-Nickel Docking Gate and Warhead SAR](./figures/fig2_urease_cliffs_vina_ni.png)

---

## 2. 子赛道 B：BabA 162 株临床逃逸图谱 + ESM-2 650M 抗逃逸表位前沿

- **临床菌株队列**：NCBI Protein（3,204 条可用，拉取 250 条）+ UniProt 合并去重得 **211 条唯一 BabA**，**162 株成功比对至 `4ZH7`**。
- **核心阻断交集 9 残基（`4ZH7` Le^b ∩ `7ZQT` 人源中和抗体 AbBA）临床多态性**：`G191` 与 `V243-S244-Y245-T246` 在 139–148 株中 **100.0% 绝对保守**，而紧邻的 **`G242` 为高频逃逸热点（主等位仅 42.3%：`G:55, H:45, R:19`）**。

{poly_df.to_markdown(index=False)}

![Figure 3: BabA 162-Strain Clinical Escape Map](./figures/fig3_baba_clinical_escape_map.png)

### 2.1 Stage-4 抗逃逸 Pareto 前沿（融合 162 株保守性 + ESM-2 650M + 人蛋白组安全筛查）

{top_baba_df.to_markdown(index=False)}

![Figure 4: BabA Anti-Escape Pareto Frontier](./figures/fig4_baba_pareto_antiescape.png)

---

## 3. Stage-5（单卡 GPU / 湿实验交接清单）

1. **小分子候选（Urease）**：优先对 `CHEMBL5593736`（非羟肟酸, QED `0.719`, $\\mathrm{{pIC}}_{{50}}=6.27$, Ni 距 `2.504 Å`）、`CHEMBL4286094`（整菌 MIC `1.96 µM`, Ni 距 `2.661 Å`）及 `CHEMBL5184815`（非羟肟酸, $\\mathrm{{pIC}}_{{50}}=6.16$, Ni 距 `2.862 Å`）在 `9S33` 上开展 100 ns 显式水 MD（MCPB.py 双镍力场 + pH 7.4/3.0 对比）与 MM-GBSA 复核。
2. **多表位疫苗 / 阻断设计（BabA + UreB）**：以 **`243–257 VSYTEITNKLEGVPD`**（精准避开 `G242`、覆盖 100% 保守 `V243-T246`、零缺陷、人蛋白安全）+ **`184–198 TYTYTCSGDGNNNCS`**（最高 ESM-2 650M 约束 `+1.592`、6 Le^b 接触）联合 IEDB 高证据 UreB 表位（`SIKEDVQF`, `SAINHALDVADKYDVQ`, `IEAGAIGFKIHEDWG`），进行 Chai-1/AF3 构象折叠、TLR4 对接及 pH 2/5/7 胃酸稳定 MD 验证。
"""
    (ROOT / "STAGE3_4_REPORT.md").write_text(report_md, encoding="utf-8")
    print("Wrote STAGE3_4_REPORT.md and 4 figures.")

    gh_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if gh_summary:
        with open(gh_summary, "a", encoding="utf-8") as f:
            f.write(report_md + "\n")


if __name__ == "__main__":
    main()
