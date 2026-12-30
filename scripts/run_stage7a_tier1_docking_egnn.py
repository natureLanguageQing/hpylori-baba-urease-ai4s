#!/usr/bin/env python3
"""Stage-7A (Cloud/GitHub Actions):
1. Identify all 71 Tier-1 (Clean) non-hydroxamic H. pylori Urease inhibitors from curated ChEMBL dataset.
2. Batch-dock all 71 Tier-1 compounds into 9S33 bi-nickel active site (Chain B + KCX219 + 2x Ni2+->Zn).
3. Build real 3D PocketComplexGraphs from docked poses and run 5-fold CV comparing:
   - Raw AutoDock Vina
   - Physics-Guided Ni2+ Rescoring (lambda=3.0)
   - Trained 3D SE(3)-Invariant NiAwareEGNN (PyTorch CPU)
   - 2D RF_ECFP4_Phys
   - 2D+3D Hybrid Ensemble (RF + NiAwareEGNN + Physics Ni-Rescore)
4. Profile Murcko scaffolds & top Tier-1 non-hydroxamic bi-nickel leads (d_Ni <= 2.6 A, QED >= 0.65).
5. Render publication figure fig8_stage7a_tier1_egnn_screening.png (White + Crimson Red theme).
"""

from __future__ import annotations

import json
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
import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
from rdkit import Chem  # noqa: E402
from rdkit.Chem.Scaffolds import MurckoScaffold  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402
from sklearn.ensemble import RandomForestRegressor  # noqa: E402
from sklearn.metrics import mean_squared_error, roc_auc_score  # noqa: E402
from sklearn.model_selection import KFold  # noqa: E402
from vina import Vina  # noqa: E402

from scripts.run_stage4a_urease_docking import dock_ligand, prepare_9s33_receptor  # noqa: E402
from scripts.run_stage5a_egnn_admet import profile_admet  # noqa: E402
from src.urease_qsar.egnn import NiAwareEGNN, verify_se3_invariance  # noqa: E402
from src.urease_qsar.features import UREASE_WARHEAD_SMARTS, featurize_morgan_plus_physchem  # noqa: E402
from src.urease_qsar.interfaces import PocketComplexGraph  # noqa: E402

ELEM_MAP = {"C": 6, "N": 7, "O": 8, "S": 16, "F": 9, "P": 15, "CL": 17, "BR": 35, "I": 53, "NI": 28}


def extract_9s33_pocket_template(pdb_path: Path, cutoff_A: float = 6.0) -> tuple[np.ndarray, list[str], np.ndarray]:
    """Extract Chain B active-site 2x Ni2+ coords and protein heavy atoms within cutoff_A of FIA/Ni."""
    atoms = []
    with pdb_path.open("r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            rec = line[:6].strip()
            if rec not in ("ATOM", "HETATM"):
                continue
            chain = line[21].strip()
            if chain != "B":
                continue
            resname = line[17:20].strip()
            atom_name = line[12:16].strip()
            elem = (line[76:78].strip() or atom_name[0]).upper()
            if elem == "H":
                continue
            coord = np.array([float(line[30:38]), float(line[38:46]), float(line[46:54])], dtype=np.float32)
            atoms.append((rec, resname, elem, coord))

    fia_coords = np.vstack([a[3] for a in atoms if a[1] == "FIA"])
    ni_coords = np.vstack(
        [a[3] for a in atoms if a[1] == "NI" and float(np.min(np.linalg.norm(fia_coords - a[3], axis=1))) < 8.0]
    )
    anchor = np.vstack([fia_coords, ni_coords])
    pocket_coords, pocket_elems = [], []
    for rec, resname, elem, coord in atoms:
        if rec != "ATOM" and resname != "KCX":
            continue
        if float(np.min(np.linalg.norm(anchor - coord, axis=1))) <= cutoff_A:
            pocket_coords.append(coord)
            pocket_elems.append(elem)
    return ni_coords.astype(np.float32), pocket_elems, np.vstack(pocket_coords).astype(np.float32)


def build_docked_pocket_graph(
    lig_elems: list[str],
    lig_coords: np.ndarray,
    ni_coords: np.ndarray,
    pocket_elems: list[str],
    pocket_coords: np.ndarray,
    mol_id: str,
    edge_cutoff: float = 4.5,
) -> PocketComplexGraph:
    """Build SE(3) PocketComplexGraph for a docked ligand pose inside the 9S33 bi-nickel active site."""
    lig_c = lig_coords.astype(np.float32)
    coords = np.vstack([lig_c, ni_coords, pocket_coords]).astype(np.float32)
    n_lig, n_ni, n_pkt = len(lig_elems), len(ni_coords), len(pocket_elems)

    feats = []
    for e in lig_elems:
        feats.append([float(ELEM_MAP.get(e, 6)) / 30.0, 1.0, 0.0, 0.0])
    for _ in range(n_ni):
        feats.append([28.0 / 30.0, 0.0, 1.0, 0.0])
    for e in pocket_elems:
        feats.append([float(ELEM_MAP.get(e, 6)) / 30.0, 0.0, 0.0, 1.0])
    node_feats = np.asarray(feats, dtype=np.float32)

    dmat = np.linalg.norm(coords[:, None, :] - coords[None, :, :], axis=-1)
    src, dst = np.where((dmat > 0.1) & (dmat <= edge_cutoff))
    edge_index = np.vstack([src, dst]).astype(np.int64)
    edge_attr = np.stack(
        [
            dmat[src, dst] / edge_cutoff,
            ((node_feats[src, 2] > 0.5) | (node_feats[dst, 2] > 0.5)).astype(np.float32),
        ],
        axis=-1,
    ).astype(np.float32)
    return PocketComplexGraph(
        coords=coords,
        node_features=node_feats,
        edge_index=edge_index,
        edge_attr=edge_attr,
        meta={"molecule_chembl_id": mol_id, "n_lig": n_lig, "n_ni": n_ni, "n_pkt": n_pkt},
    )


def classify_warhead_class(smiles: str) -> str:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return "Other"
    for wname, smarts in UREASE_WARHEAD_SMARTS.items():
        pat = Chem.MolFromSmarts(smarts)
        if pat is not None and mol.HasSubstructMatch(pat):
            return wname
    if mol.HasSubstructMatch(Chem.MolFromSmarts("c1ccc2[nH]cnc2c1")):
        return "benzimidazole"
    if mol.HasSubstructMatch(Chem.MolFromSmarts("[#6]1:[#7]:[#6]:[#7]:[#6]:1")):
        return "azole_heterocycle"
    if mol.HasSubstructMatch(Chem.MolFromSmarts("C(=O)O")):
        return "carboxylate"
    return "other_scaffold"


def murcko_smiles(smiles: str) -> str:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return ""
    sc = MurckoScaffold.GetScaffoldForMol(mol)
    return Chem.MolToSmiles(sc) if sc is not None else ""


def train_eval_egnn_5fold(
    graphs: list[PocketComplexGraph],
    y: np.ndarray,
    splits: list[tuple[np.ndarray, np.ndarray]],
    epochs: int = 65,
    lr: float = 2e-3,
) -> np.ndarray:
    """5-fold CV training & OOF prediction for pure-PyTorch SE(3)-invariant NiAwareEGNN."""
    oof = np.zeros(len(graphs), dtype=np.float64)
    y_mean, y_std = float(np.mean(y)), float(np.std(y) + 1e-6)

    for fold_idx, (tr_idx, te_idx) in enumerate(splits):
        torch.manual_seed(42 + fold_idx)
        np.random.seed(42 + fold_idx)
        model = NiAwareEGNN(node_dim=4, edge_dim=2, hidden_dim=32, n_layers=2)
        opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-3)
        loss_fn = nn.SmoothL1Loss(beta=0.5)

        model.train()
        for _ in range(epochs):
            perm = np.random.permutation(tr_idx)
            opt.zero_grad()
            batch_loss = torch.tensor(0.0)
            for k, i in enumerate(perm):
                pred = model.forward_graph(graphs[i])
                target = torch.tensor((y[i] - y_mean) / y_std, dtype=torch.float32)
                batch_loss = batch_loss + loss_fn(pred, target)
                if (k + 1) % 8 == 0 or (k + 1) == len(perm):
                    (batch_loss / min(8, (k % 8) + 1)).backward()
                    torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
                    opt.step()
                    opt.zero_grad()
                    batch_loss = torch.tensor(0.0)

        model.eval()
        with torch.no_grad():
            for i in te_idx:
                oof[i] = float(model.forward_graph(graphs[i]).item()) * y_std + y_mean
    return oof


def zscore(arr: np.ndarray) -> np.ndarray:
    return (arr - np.mean(arr)) / (np.std(arr) + 1e-8)


def eval_predictions(y_true: np.ndarray, y_score: np.ndarray, is_pactivity_scale: bool = True) -> dict[str, Any]:
    y_bin = (y_true >= 5.0).astype(int)
    sp = float(spearmanr(y_score, y_true).statistic)
    auc = float(roc_auc_score(y_bin, y_score)) if len(np.unique(y_bin)) == 2 else None
    rmse = float(np.sqrt(mean_squared_error(y_true, y_score))) if is_pactivity_scale else None
    return {
        "spearman": round(sp, 4),
        "roc_auc": round(auc, 4) if auc is not None else None,
        "rmse": round(rmse, 4) if rmse is not None else None,
    }


def plot_fig8(dock_df: pd.DataFrame, bench: dict[str, dict[str, Any]], out_path: Path) -> None:
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.facecolor": "#FFFFFF",
            "axes.facecolor": "#FFFFFF",
        }
    )
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 4.9), dpi=300)

    # Panel A: Full Tier-1 Clean Space (d_Ni vs pIC50, colored by QED)
    ax = axes[0]
    ax.axvspan(1.8, 2.6, color="#FEE2E2", alpha=0.75, label="Bi-Ni2+ Chelation Zone (<=2.6 A)")
    ax.axvline(2.6, color="#C8102E", linestyle="--", linewidth=1.3)
    ax.axhline(5.0, color="#64748B", linestyle=":", linewidth=1.1)
    sc = ax.scatter(
        dock_df["min_ni_dist_A"],
        dock_df["pactivity"],
        c=dock_df["QED"],
        cmap="Reds",
        vmin=0.55,
        vmax=0.95,
        s=65,
        edgecolors="#18181B",
        linewidths=0.6,
        zorder=3,
    )
    top_ni = dock_df[dock_df["min_ni_dist_A"] <= 2.65].sort_values("pactivity", ascending=False).head(5)
    for idx, (_, r) in enumerate(top_ni.iterrows()):
        dy = 10 if idx % 2 == 0 else -16
        ax.annotate(
            f"{r['molecule_chembl_id'].replace('CHEMBL', 'C')}\n({r['pactivity']:.2f})",
            (r["min_ni_dist_A"], r["pactivity"]),
            xytext=(12, dy),
            textcoords="offset points",
            fontsize=7.5,
            fontweight="bold",
            color="#991B1B",
            arrowprops={"arrowstyle": "->", "color": "#C8102E", "lw": 0.8},
        )
    cb = fig.colorbar(sc, ax=ax)
    cb.set_label("QED Drug-Likeness")
    ax.set_xlabel("Docked Min Ligand-to-Ni2+ Distance (A)")
    ax.set_ylabel("H. pylori Urease pIC50")
    ax.set_title(f"A. All {len(dock_df)} Tier-1 Clean Non-Hydroxamic Hits")
    ax.legend(frameon=False, fontsize=8, loc="lower left")
    ax.grid(True, linestyle="--", alpha=0.3)

    # Panel B: 5-Fold CV Benchmark on 3D Docked Complexes
    ax2 = axes[1]
    labels = ["Raw\nVina", "Ni2+ Physics\nRescore", "Trained 3D\nNiAwareEGNN", "2D RF\nECFP4+Phys", "2D+3D\nEnsemble"]
    keys = ["raw_vina", "physics_ni_rescore", "trained_3d_egnn", "rf_2d_ecfp4_phys", "hybrid_2d_3d_ensemble"]
    sps = [bench[k]["spearman"] for k in keys]
    aucs = [bench[k]["roc_auc"] or 0.0 for k in keys]
    x = np.arange(len(labels))
    w = 0.36
    b1 = ax2.bar(x - w / 2, sps, w, label="5-Fold Spearman rho", color="#C8102E", alpha=0.92)
    b2 = ax2.bar(x + w / 2, aucs, w, label="5-Fold ROC-AUC (pIC50>=5)", color="#18181B", alpha=0.88)
    ax2.axhline(0.0, color="#64748B", linewidth=0.9)
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            va = "bottom" if h >= 0 else "top"
            off = 0.02 if h >= 0 else -0.04
            ax2.text(bar.get_x() + bar.get_width() / 2, h + off, f"{h:.2f}", ha="center", va=va, fontsize=7.5, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=8)
    ax2.set_ylim(-0.25, 1.05)
    ax2.set_ylabel("5-Fold Out-of-Fold Score")
    ax2.set_title("B. 3D NiAwareEGNN vs Vina & 2D QSAR (5-Fold CV)")
    ax2.legend(frameon=False, fontsize=8, loc="upper left")
    ax2.grid(axis="y", linestyle="--", alpha=0.3)

    # Panel C: Top-10 Tier-1 Bi-Nickel Leads (Ranked by Composite Priority)
    ax3 = axes[2]
    top10 = dock_df.sort_values("lead_priority_score", ascending=False).head(10).iloc[::-1]
    y_pos = np.arange(len(top10))
    colors = ["#C8102E" if d <= 2.6 else "#64748B" for d in top10["min_ni_dist_A"]]
    ax3.barh(y_pos, top10["pactivity"], color=colors, alpha=0.9, height=0.65)
    ax3.set_yticks(y_pos)
    ax3.set_yticklabels(top10["molecule_chembl_id"], fontsize=8)
    for i, (_, r) in enumerate(top10.iterrows()):
        ax3.text(
            r["pactivity"] + 0.08,
            i,
            f"pIC50={r['pactivity']:.2f} | dNi={r['min_ni_dist_A']:.2f}A | QED={r['QED']:.2f}",
            va="center",
            fontsize=7.3,
            color="#18181B",
        )
    ax3.set_xlim(0, max(top10["pactivity"].max() + 2.8, 8.5))
    ax3.set_xlabel("Experimental pIC50 (Red = d_Ni <= 2.6 A)")
    ax3.set_title("C. Top-10 Tier-1 Clean Non-Hydroxamic Leads")
    ax3.grid(axis="x", linestyle="--", alpha=0.3)

    fig.suptitle(
        "Stage-7A: Full Tier-1 Clean Non-Hydroxamic 9S33 Docking & Trained 3D NiAwareEGNN Benchmark (Beinengda Institute)",
        fontsize=11.5,
        fontweight="bold",
        color="#18181B",
        y=1.02,
    )
    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_dir = ROOT / "results"
    fig_dir = ROOT / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)

    hp_df = pd.read_csv(ROOT / "data" / "curated" / "chembl_hp_urease_curated_unique.csv")
    admet_df = profile_admet(hp_df)
    tier1_df = admet_df[(admet_df["admet_tier"] == "Tier-1 (Clean)") & (~admet_df["is_hydroxamic"])].copy()
    tier1_df = tier1_df.reset_index(drop=True)
    print(f"[1/4] Identified {len(tier1_df)} Tier-1 (Clean) non-hydroxamic H. pylori Urease inhibitors.")

    pdb_9s33 = ROOT / "data" / "structures" / "9S33.pdb"
    ni_coords_tpl, pocket_elems, pocket_coords = extract_9s33_pocket_template(pdb_9s33, cutoff_A=6.0)

    print(f"[2/4] Batch-docking all {len(tier1_df)} Tier-1 compounds into 9S33 bi-nickel site (exhaustiveness=8)...")
    rows: list[dict[str, Any]] = []
    graphs: list[PocketComplexGraph] = []

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        rec_info = prepare_9s33_receptor(pdb_9s33, tmp_dir)
        v = Vina(sf_name="vina", cpu=0, seed=42, verbosity=0)
        v.set_receptor(str(rec_info["receptor_pdbqt"]))
        v.compute_vina_maps(center=rec_info["box_center"], box_size=[22, 22, 22])

        for idx, r in tier1_df.iterrows():
            mid = r["molecule_chembl_id"]
            smi = r["clean_smiles"]
            res = dock_ligand(v, smi, rec_info["ni_coords"], tmp_dir, tag=f"t1_{idx}_{mid}", exhaustiveness=8, n_poses=5)
            if not res.get("ok") or res.get("min_ni_dist_A") is None:
                continue
            vina_kcal = float(res["best_vina_kcal"])
            d_ni = float(res["min_ni_dist_A"])
            hybrid = -vina_kcal - 3.0 * max(0.0, d_ni - 2.6)
            g = build_docked_pocket_graph(
                res["pose1_elems"],
                res["pose1_coords"],
                ni_coords_tpl,
                pocket_elems,
                pocket_coords,
                mol_id=mid,
            )
            graphs.append(g)
            rows.append(
                {
                    "molecule_chembl_id": mid,
                    "clean_smiles": smi,
                    "pactivity": float(r["pactivity"]),
                    "QED": float(r["QED"]),
                    "MW": float(r["MW"]),
                    "LogP": float(r["LogP"]),
                    "TPSA": float(r["TPSA"]),
                    "vina_kcal": round(vina_kcal, 3),
                    "min_ni_dist_A": round(d_ni, 3),
                    "hybrid_ni_score": round(hybrid, 3),
                    "warhead_class": classify_warhead_class(smi),
                    "murcko_scaffold": murcko_smiles(smi),
                }
            )

    dock_df = pd.DataFrame(rows)
    print(f"  Successfully docked {len(dock_df)}/{len(tier1_df)} Tier-1 molecules.")

    # Verify SE(3) invariance on a freshly built docked complex graph
    se3_check = verify_se3_invariance(NiAwareEGNN(node_dim=4, edge_dim=2, hidden_dim=32, n_layers=2), graphs[0])
    print("  SE(3) Invariance on Docked Pose Graph:", se3_check)

    print("[3/4] Running 5-Fold CV: Raw Vina vs Physics Ni-Rescore vs Trained 3D NiAwareEGNN vs 2D RF vs 2D+3D Ensemble...")
    y = dock_df["pactivity"].to_numpy(dtype=np.float64)
    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    splits = list(kf.split(np.arange(len(dock_df))))

    # 3D Trained NiAwareEGNN
    oof_egnn = train_eval_egnn_5fold(graphs, y, splits, epochs=65, lr=2e-3)

    # 2D RF_ECFP4_Phys
    X_fp, X_phys, _, _ = featurize_morgan_plus_physchem(dock_df["clean_smiles"].tolist())
    X_2d = np.hstack([X_fp, X_phys])
    oof_rf = np.zeros(len(dock_df), dtype=np.float64)
    for tr_idx, te_idx in splits:
        rf = RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1)
        rf.fit(X_2d[tr_idx], y[tr_idx])
        oof_rf[te_idx] = rf.predict(X_2d[te_idx])

    raw_vina_score = -dock_df["vina_kcal"].to_numpy(dtype=np.float64)
    phys_ni_score = dock_df["hybrid_ni_score"].to_numpy(dtype=np.float64)
    ens_z = 0.50 * zscore(oof_rf) + 0.30 * zscore(oof_egnn) + 0.20 * zscore(phys_ni_score)
    # Rescale ensemble to pIC50 scale for RMSE comparability
    ens_pactivity = ens_z * float(np.std(y)) + float(np.mean(y))

    dock_df["oof_egnn_pred"] = np.round(oof_egnn, 3)
    dock_df["oof_rf_pred"] = np.round(oof_rf, 3)
    dock_df["oof_ensemble_pred"] = np.round(ens_pactivity, 3)
    # Composite medicinal-chemistry priority score for wet-lab selection
    dock_df["lead_priority_score"] = np.round(
        0.45 * zscore(y)
        + 0.25 * zscore(dock_df["QED"].to_numpy(dtype=float))
        + 0.30 * zscore(-dock_df["min_ni_dist_A"].to_numpy(dtype=float)),
        3,
    )

    bench = {
        "raw_vina": eval_predictions(y, raw_vina_score, is_pactivity_scale=False),
        "physics_ni_rescore": eval_predictions(y, phys_ni_score, is_pactivity_scale=False),
        "trained_3d_egnn": eval_predictions(y, oof_egnn, is_pactivity_scale=True),
        "rf_2d_ecfp4_phys": eval_predictions(y, oof_rf, is_pactivity_scale=True),
        "hybrid_2d_3d_ensemble": eval_predictions(y, ens_pactivity, is_pactivity_scale=True),
    }
    print("  5-Fold CV Benchmark:", json.dumps(bench, indent=2))

    # Lead discovery summary
    chelaters = dock_df[dock_df["min_ni_dist_A"] <= 2.6].sort_values("lead_priority_score", ascending=False)
    top10_leads = dock_df.sort_values("lead_priority_score", ascending=False).head(10)
    n_unique_scaffolds = int(dock_df["murcko_scaffold"].nunique())
    n_chelator_scaffolds = int(chelaters["murcko_scaffold"].nunique())

    print("[4/4] Saving tables, JSON report, and Figure 8...")
    dock_df.sort_values("lead_priority_score", ascending=False).to_csv(
        out_dir / "stage7a_tier1_71_docked_egnn.csv", index=False
    )
    plot_fig8(dock_df, bench, fig_dir / "fig8_stage7a_tier1_egnn_screening.png")

    report = {
        "n_tier1_total": len(tier1_df),
        "n_tier1_docked": len(dock_df),
        "n_unique_murcko_scaffolds": n_unique_scaffolds,
        "n_direct_bi_nickel_chelators_le_2_6A": len(chelaters),
        "n_chelator_unique_scaffolds": n_chelator_scaffolds,
        "se3_invariance_check": se3_check,
        "five_fold_cv_benchmark": bench,
        "warhead_distribution": dock_df["warhead_class"].value_counts().to_dict(),
        "top10_tier1_leads": top10_leads[
            ["molecule_chembl_id", "pactivity", "QED", "MW", "LogP", "vina_kcal", "min_ni_dist_A", "hybrid_ni_score", "oof_egnn_pred", "warhead_class", "lead_priority_score"]
        ].to_dict(orient="records"),
    }
    (out_dir / "stage7a_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Write concise markdown summary
    md = [
        "## Stage-7A：全量 71 个 Tier-1 (Clean) 非羟肟酸 Urease 抑制剂 `9S33` 批对接 + 3D `NiAwareEGNN` 实训 5-Fold CV",
        "",
        f"- **全量清洁空间批对接**：对全部 **{len(tier1_df)}** 个 `Tier-1 (Clean)` 非羟肟酸分子完成 `9S33` 双镍活性口袋对接（成功 **{len(dock_df)}** 个，覆盖 **{n_unique_scaffolds}** 种独特 Murcko 骨架）。",
        f"- **直接双镍螯合发现**：共筛选出 **{len(chelaters)}** 个直接进入双镍第一配位层（$d_{{\\text{{Ni}}}} \\le 2.6\\text{{ Å}}$）的清洁非羟肟酸分子，跨越 **{n_chelator_scaffolds}** 个不同化学骨架！",
        f"- **Docked Complex SE(3) 等变/不变性验证**：`|Δ| = {se3_check['abs_diff']}`（PASS = `{se3_check['se3_invariant_pass']}`）。",
        "",
        "### 5-Fold CV 基准对比（n = " + str(len(dock_df)) + " 个 3D 对接复合物）",
        "",
        "| 方法 | 5-Fold Spearman ρ | 5-Fold ROC-AUC (pIC50≥5) | 5-Fold RMSE |",
        "| :--- | :---: | :---: | :---: |",
        f"| Raw AutoDock Vina (`-vina`) | `{bench['raw_vina']['spearman']}` | `{bench['raw_vina']['roc_auc']}` | — |",
        f"| Physics Ni²⁺ Rescore (`λ=3.0`) | `{bench['physics_ni_rescore']['spearman']}` | `{bench['physics_ni_rescore']['roc_auc']}` | — |",
        f"| **Trained 3D `NiAwareEGNN`** | **`{bench['trained_3d_egnn']['spearman']}`** | **`{bench['trained_3d_egnn']['roc_auc']}`** | `{bench['trained_3d_egnn']['rmse']}` |",
        f"| 2D `RF_ECFP4_Phys` | `{bench['rf_2d_ecfp4_phys']['spearman']}` | `{bench['rf_2d_ecfp4_phys']['roc_auc']}` | `{bench['rf_2d_ecfp4_phys']['rmse']}` |",
        f"| **2D+3D Hybrid Ensemble** | **`{bench['hybrid_2d_3d_ensemble']['spearman']}`** | **`{bench['hybrid_2d_3d_ensemble']['roc_auc']}`** | **`{bench['hybrid_2d_3d_ensemble']['rmse']}`** |",
        "",
        "### Top-10 `Tier-1 (Clean)` 非羟肟酸优先先导化合物（按活性 × QED × 双镍配位综合优先级排序）",
        "",
        "| 排名 | ChEMBL ID | pIC50 | QED | Vina (kcal/mol) | d_Ni (Å) | 3D EGNN 预测 | 骨架类型 |",
        "| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for rank, (_, r) in enumerate(top10_leads.iterrows(), start=1):
        md.append(
            f"| {rank} | `{r['molecule_chembl_id']}` | `{r['pactivity']:.2f}` | `{r['QED']:.3f}` | `{r['vina_kcal']:.2f}` | `{r['min_ni_dist_A']:.2f}` | `{r['oof_egnn_pred']:.2f}` | `{r['warhead_class']}` |"
        )
    (out_dir / "stage7a_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("Stage-7A completed successfully.")


if __name__ == "__main__":
    main()
