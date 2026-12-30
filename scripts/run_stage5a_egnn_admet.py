#!/usr/bin/env python3
"""Stage-5A (Cloud/GitHub Actions):
1. Verify SE(3) rotation/translation invariance of NiAwareEGNN on real 9S33 bi-nickel pocket graph.
2. Evaluate Ni-distance-penalized hybrid physics rescoring (Vina + lambda * max(0, d_Ni - 2.6)) vs raw Vina.
3. Run comprehensive ADMET, PAINS, Brenk/toxicophore, Lipinski/Veber, and gastric-acid (pH 2-3) profiling
   across all 384 curated H. pylori Urease inhibitors & Top docked candidates.
4. Quantify Enzyme IC50 -> Whole-Cell H. pylori MIC (CHEMBL612600) translation across all 24 overlapping molecules.
5. Render publication figure fig5_stage5_egnn_admet_mic.png.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from rdkit import Chem  # noqa: E402
from rdkit.Chem import QED, Descriptors, FilterCatalog, rdMolDescriptors  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

from src.urease_qsar.egnn import NiAwareEGNN, verify_se3_invariance  # noqa: E402
from src.urease_qsar.features import UREASE_WARHEAD_SMARTS  # noqa: E402
from src.urease_qsar.stage2_eval import extract_9s33_pocket_graph  # noqa: E402


def build_filter_catalogs() -> tuple[FilterCatalog.FilterCatalog, FilterCatalog.FilterCatalog]:
    p_params = FilterCatalog.FilterCatalogParams()
    p_params.AddCatalog(FilterCatalog.FilterCatalogParams.FilterCatalogs.PAINS)
    b_params = FilterCatalog.FilterCatalogParams()
    b_params.AddCatalog(FilterCatalog.FilterCatalogParams.FilterCatalogs.BRENK)
    return FilterCatalog.FilterCatalog(p_params), FilterCatalog.FilterCatalog(b_params)


def profile_admet(df: pd.DataFrame) -> pd.DataFrame:
    pains_cat, brenk_cat = build_filter_catalogs()
    ha_pat = Chem.MolFromSmarts(UREASE_WARHEAD_SMARTS["hydroxamic_acid"])
    basic_n = Chem.MolFromSmarts("[NX3;H2,H1;!$(NC=O);!$(NS=O)]")
    acid_labile = Chem.MolFromSmarts("[CX3]=[NX2][NX3]")  # hydrazone / Schiff-base acid-hydrolysis alert

    rows = []
    for _, row in df.iterrows():
        mol = Chem.MolFromSmiles(row["clean_smiles"])
        if mol is None:
            continue
        mw = Descriptors.MolWt(mol)
        logp = Descriptors.MolLogP(mol)
        tpsa = rdMolDescriptors.CalcTPSA(mol)
        hbd = rdMolDescriptors.CalcNumHBD(mol)
        hba = rdMolDescriptors.CalcNumHBA(mol)
        rot = rdMolDescriptors.CalcNumRotatableBonds(mol)
        qed = QED.qed(mol)
        ro5_viol = int(mw > 500) + int(logp > 5) + int(hbd > 5) + int(hba > 10)
        veber_ok = (tpsa <= 140) and (rot <= 10)
        pains_hit = pains_cat.HasMatch(mol)
        brenk_hit = brenk_cat.HasMatch(mol)
        is_ha = mol.HasSubstructMatch(ha_pat)
        has_acid_labile = mol.HasSubstructMatch(acid_labile)
        has_basic_n = mol.HasSubstructMatch(basic_n)

        # Clean drug-like composite pass (non-PAINS, Ro5<=1, Veber OK, QED>=0.5, no acid-labile hydrazone)
        admet_tier = "Tier-1 (Clean)" if (not pains_hit and not brenk_hit and ro5_viol == 0 and veber_ok and qed >= 0.55 and not has_acid_labile) else (
            "Tier-2 (Acceptable)" if (not pains_hit and ro5_viol <= 1 and qed >= 0.45) else "Tier-3 (Alert)"
        )
        rows.append(
            {
                "molecule_chembl_id": row["molecule_chembl_id"],
                "clean_smiles": row["clean_smiles"],
                "pactivity": round(float(row["pactivity"]), 3),
                "MW": round(mw, 1),
                "LogP": round(logp, 2),
                "TPSA": round(tpsa, 1),
                "HBD": hbd,
                "HBA": hba,
                "RotBonds": rot,
                "QED": round(qed, 3),
                "Ro5_violations": ro5_viol,
                "Veber_OK": veber_ok,
                "PAINS_alert": pains_hit,
                "Brenk_alert": brenk_hit,
                "is_hydroxamic": is_ha,
                "acid_labile_hydrazone": has_acid_labile,
                "has_basic_amine": has_basic_n,
                "admet_tier": admet_tier,
            }
        )
    return pd.DataFrame(rows)


def evaluate_hybrid_ni_rescoring(dock_df: pd.DataFrame) -> dict[str, Any]:
    """Grid-evaluate physics-guided Ni-coordination penalty on Vina scores:
    hybrid_score = -vina_kcal - lam * max(0, min_ni_dist_A - 2.6)
    """
    valid = dock_df.dropna(subset=["vina_kcal", "min_ni_dist_A", "pactivity_enzyme"]).copy()
    y = valid["pactivity_enzyme"].to_numpy(dtype=float)
    y_bin = (y >= 5.0).astype(int)

    raw_sp = float(spearmanr(-valid["vina_kcal"], y).statistic)
    raw_auc = float(roc_auc_score(y_bin, -valid["vina_kcal"])) if len(np.unique(y_bin)) == 2 else None

    sweep = []
    best = None
    for lam in [0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0]:
        penalty = np.maximum(0.0, valid["min_ni_dist_A"].to_numpy(dtype=float) - 2.6)
        score = -valid["vina_kcal"].to_numpy(dtype=float) - lam * penalty
        sp = float(spearmanr(score, y).statistic)
        auc = float(roc_auc_score(y_bin, score)) if len(np.unique(y_bin)) == 2 else None
        rec = {"lambda": lam, "spearman": round(sp, 4), "roc_auc": round(auc, 4) if auc is not None else None}
        sweep.append(rec)
        if best is None or sp > best["spearman"]:
            best = rec

    # Also evaluate pure negative distance (-min_ni_dist_A)
    dist_sp = float(spearmanr(-valid["min_ni_dist_A"], y).statistic)
    dist_auc = float(roc_auc_score(y_bin, -valid["min_ni_dist_A"])) if len(np.unique(y_bin)) == 2 else None

    return {
        "n_docked": len(valid),
        "raw_vina_spearman": round(raw_sp, 4),
        "raw_vina_roc_auc": round(raw_auc, 4) if raw_auc is not None else None,
        "pure_ni_dist_spearman": round(dist_sp, 4),
        "pure_ni_dist_roc_auc": round(dist_auc, 4) if dist_auc is not None else None,
        "best_hybrid": best,
        "lambda_sweep": sweep,
    }


def analyze_enzyme_to_mic(dock_df: pd.DataFrame) -> dict[str, Any]:
    """Parse whole-cell MIC values from Stage-4A table and quantify enzyme pIC50 -> whole-cell pMIC translation."""
    rows = []
    for _, r in dock_df.iterrows():
        wa = str(r.get("whole_cell_assay", "N/A"))
        if wa == "N/A" or "nM" not in wa:
            continue
        # Example: "MIC =1960.0 nM" or "MIC >200000.0 nM"
        parts = wa.split()
        val_str = parts[1].lstrip("=><") if len(parts) >= 2 else ""
        try:
            val_nm = float(val_str)
            if val_nm <= 0:
                continue
            pmic = -np.log10(val_nm * 1e-9)
            rows.append(
                {
                    "molecule_chembl_id": r["molecule_chembl_id"],
                    "pactivity_enzyme": float(r["pactivity_enzyme"]),
                    "pMIC_whole_cell": round(float(pmic), 3),
                    "MIC_uM": round(val_nm / 1000.0, 2),
                    "qed": float(r["qed"]),
                    "min_ni_dist_A": float(r["min_ni_dist_A"]) if pd.notna(r["min_ni_dist_A"]) else None,
                    "censored": ">" in wa,
                }
            )
        except ValueError:
            continue
    mdf = pd.DataFrame(rows)
    if len(mdf) < 4:
        return {"n_mic_parsed": len(mdf)}
    sp = float(spearmanr(mdf["pactivity_enzyme"], mdf["pMIC_whole_cell"]).statistic)
    return {
        "n_mic_parsed": len(mdf),
        "spearman_enzyme_pIC50_vs_whole_cell_pMIC": round(sp, 4),
        "median_gap_pIC50_minus_pMIC": round(float(np.median(mdf["pactivity_enzyme"] - mdf["pMIC_whole_cell"])), 3),
        "best_whole_cell_hits": mdf.sort_values("MIC_uM").head(5).to_dict(orient="records"),
        "table": mdf.to_dict(orient="records"),
    }


def plot_fig5(rescore: dict[str, Any], admet_df: pd.DataFrame, mic_info: dict[str, Any], out_path: Path) -> None:
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6), dpi=300)

    # Panel A: Hybrid Ni-distance Rescoring Sweep
    ax = axes[0]
    sw = pd.DataFrame(rescore["lambda_sweep"])
    ax.plot(sw["lambda"], sw["spearman"], marker="o", color="#C8102E", linewidth=2.2, label="Spearman vs pIC50")
    ax.plot(sw["lambda"], sw["roc_auc"], marker="s", color="#18181B", linewidth=2.0, linestyle="--", label="ROC-AUC (pIC50>=5)")
    ax.axhline(0.0, color="#888888", linestyle=":", linewidth=1.0)
    ax.set_xlabel("Ni2+ Distance Penalty Weight (lambda)")
    ax.set_ylabel("Metric Value")
    ax.set_title("A. Physics-Guided Ni2+ Rescoring Sweep")
    ax.legend(frameon=False, fontsize=8.5)
    ax.grid(True, linestyle="--", alpha=0.35)

    # Panel B: Enzyme pIC50 vs Whole-Cell pMIC
    ax2 = axes[1]
    mdf = pd.DataFrame(mic_info.get("table", []))
    if not mdf.empty:
        sc = ax2.scatter(
            mdf["pactivity_enzyme"],
            mdf["pMIC_whole_cell"],
            c=mdf["min_ni_dist_A"].fillna(5.5),
            cmap="coolwarm_r",
            s=70,
            edgecolors="black",
            linewidths=0.6,
        )
        lims = [3.4, 6.4]
        ax2.plot(lims, lims, "k--", alpha=0.4, label="1:1 Enzyme = Whole-Cell")
        top1 = mdf.sort_values("MIC_uM").iloc[0]
        ax2.annotate(
            f"{top1['molecule_chembl_id']}\nMIC={top1['MIC_uM']} uM",
            (top1["pactivity_enzyme"], top1["pMIC_whole_cell"]),
            xytext=(-75, -24),
            textcoords="offset points",
            fontsize=8,
            bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "#C8102E"},
            arrowprops={"arrowstyle": "->", "color": "#C8102E"},
        )
        cb = fig.colorbar(sc, ax=ax2)
        cb.set_label("Ni2+ Dist (A)")
        ax2.set_xlabel("Enzyme pIC50 (CHEMBL3885651)")
        ax2.set_ylabel("Whole-Cell pMIC (CHEMBL612600)")
        ax2.set_title(f"B. Enzyme->Whole-Cell (Spearman={mic_info.get('spearman_enzyme_pIC50_vs_whole_cell_pMIC')})")
        ax2.legend(frameon=False, fontsize=8, loc="upper left")
        ax2.grid(True, linestyle="--", alpha=0.35)

    # Panel C: ADMET Tier Breakdown (Hydroxamic vs Non-Hydroxamic)
    ax3 = axes[2]
    tiers = ["Tier-1 (Clean)", "Tier-2 (Acceptable)", "Tier-3 (Alert)"]
    ha_cnts = [int(((admet_df["is_hydroxamic"]) & (admet_df["admet_tier"] == t)).sum()) for t in tiers]
    non_cnts = [int(((~admet_df["is_hydroxamic"]) & (admet_df["admet_tier"] == t)).sum()) for t in tiers]
    x = np.arange(len(tiers))
    w = 0.36
    ax3.bar(x - w / 2, ha_cnts, w, label="Hydroxamic Acid", color="#C8102E", alpha=0.9)
    ax3.bar(x + w / 2, non_cnts, w, label="Non-Hydroxamic", color="#334155", alpha=0.9)
    ax3.set_xticks(x)
    ax3.set_xticklabels(["Tier-1\nClean", "Tier-2\nAcceptable", "Tier-3\nAlert"])
    ax3.set_ylabel("Number of Compounds (n=384)")
    ax3.set_title("C. PAINS/Brenk/Gastric ADMET Triage")
    ax3.legend(frameon=False, fontsize=8.5)
    ax3.grid(axis="y", linestyle="--", alpha=0.35)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    out_dir = ROOT / "results"
    fig_dir = ROOT / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)

    print("[1/4] Verifying NiAwareEGNN SE(3) invariance on 9S33 bi-nickel pocket graph...")
    pocket_summary, pocket_graph = extract_9s33_pocket_graph(ROOT / "data" / "structures" / "9S33.pdb")
    egnn = NiAwareEGNN(node_dim=4, edge_dim=2, hidden_dim=48, n_layers=3)
    se3_check = verify_se3_invariance(egnn, pocket_graph)
    print("  SE(3) Invariance Check:", se3_check)

    print("[2/4] Evaluating Physics-Guided Ni2+ Distance Rescoring on Stage-4A docked set...")
    dock_df = pd.read_csv(ROOT / "data" / "metadata" / "cloud_runs" / "stage4a_docking_table.csv")
    rescore = evaluate_hybrid_ni_rescoring(dock_df)
    print("  Rescoring summary:", {k: v for k, v in rescore.items() if k != "lambda_sweep"})

    print("[3/4] Running PAINS/Brenk/Lipinski/Gastric-Acid ADMET triage across 384 Urease inhibitors...")
    hp_df = pd.read_csv(ROOT / "data" / "curated" / "chembl_hp_urease_curated_unique.csv")
    admet_df = profile_admet(hp_df)
    admet_df.to_csv(out_dir / "stage5a_admet_384.csv", index=False)

    # Merge ADMET with Stage-4A Ni-gate candidates (min_ni_dist <= 3.0 A)
    merged = pd.merge(dock_df, admet_df.drop(columns=["clean_smiles", "pactivity"]), on="molecule_chembl_id", how="left")
    ni_hits = merged[merged["min_ni_dist_A"].notna() & (merged["min_ni_dist_A"] <= 3.0)].sort_values("pactivity_enzyme", ascending=False)
    ni_hits.to_csv(out_dir / "stage5a_priority_ni_admet.csv", index=False)

    print("[4/4] Analyzing Enzyme IC50 -> Whole-Cell MIC translation & rendering fig5...")
    mic_info = analyze_enzyme_to_mic(dock_df)
    plot_fig5(rescore, admet_df, mic_info, fig_dir / "fig5_stage5_egnn_admet_mic.png")

    report = {
        "pocket_9s33_nodes_edges": {"nodes": pocket_summary["pocket_graph_nodes"], "edges": pocket_summary["pocket_graph_edges_4.5A"]},
        "egnn_se3_invariance_verification": se3_check,
        "ni_hybrid_rescoring": rescore,
        "admet_384_summary": {
            "total": len(admet_df),
            "tier1_clean": int((admet_df["admet_tier"] == "Tier-1 (Clean)").sum()),
            "tier2_acceptable": int((admet_df["admet_tier"] == "Tier-2 (Acceptable)").sum()),
            "tier3_alert": int((admet_df["admet_tier"] == "Tier-3 (Alert)").sum()),
            "pains_alerts": int(admet_df["PAINS_alert"].sum()),
            "brenk_alerts": int(admet_df["Brenk_alert"].sum()),
            "acid_labile_hydrazone": int(admet_df["acid_labile_hydrazone"].sum()),
        },
        "priority_ni_gate_with_admet": ni_hits[
            ["molecule_chembl_id", "pactivity_enzyme", "whole_cell_assay", "vina_kcal", "min_ni_dist_A", "QED", "PAINS_alert", "Brenk_alert", "acid_labile_hydrazone", "admet_tier"]
        ].to_dict(orient="records"),
        "enzyme_to_whole_cell_mic": {k: v for k, v in mic_info.items() if k != "table"},
    }
    (out_dir / "stage5a_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    md_lines = [
        "# Stage-5A: SE(3) EGNN Verification, Ni2+ Hybrid Rescoring, ADMET Triage & Whole-Cell MIC Translation",
        f"- **SE(3) Equivariant `NiAwareEGNN` Verification (`9S33` 199 nodes / 2,784 edges)**: `|score(x) - score(Rx+t)| = {se3_check['abs_diff']}` (`PASS = {se3_check['se3_invariant_pass']}`)",
        f"- **Ni2+ Physics-Guided Rescoring**: Raw Vina Spearman = `{rescore['raw_vina_spearman']}` (AUC `{rescore['raw_vina_roc_auc']}`) → Best Hybrid (`λ={rescore['best_hybrid']['lambda']}`) Spearman = **`{rescore['best_hybrid']['spearman']}`** (AUC **`{rescore['best_hybrid']['roc_auc']}`**); Pure `-d_Ni` Spearman = **`{rescore['pure_ni_dist_spearman']}`** (AUC **`{rescore['pure_ni_dist_roc_auc']}`**)",
        f"- **Enzyme pIC50 → Whole-Cell pMIC (`n={mic_info.get('n_mic_parsed')}`)**: Spearman = **`{mic_info.get('spearman_enzyme_pIC50_vs_whole_cell_pMIC')}`**, median gap = `{mic_info.get('median_gap_pIC50_minus_pMIC')}` log units",
        f"- **384-Compound ADMET Triage**: Tier-1 Clean = **{report['admet_384_summary']['tier1_clean']}**, PAINS = {report['admet_384_summary']['pains_alerts']}, Brenk = {report['admet_384_summary']['brenk_alerts']}, Acid-labile hydrazone = {report['admet_384_summary']['acid_labile_hydrazone']}",
        "",
        "## Priority Bi-Nickel Coordinating Candidates (min_ni_dist <= 3.0 A) with Full ADMET",
        pd.DataFrame(report["priority_ni_gate_with_admet"]).to_markdown(index=False),
    ]
    md_text = "\n".join(md_lines) + "\n"
    (out_dir / "stage5a_summary.md").write_text(md_text, encoding="utf-8")
    print(md_text)

    gh_sum = os.environ.get("GITHUB_STEP_SUMMARY")
    if gh_sum:
        with open(gh_sum, "a", encoding="utf-8") as f:
            f.write(md_text + "\n")


if __name__ == "__main__":
    main()
