"""Stage-2 full Urease QSAR evaluation, cross-species audit, warhead SAR, and 9S33 pocket graph builder."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr
from sklearn.metrics import f1_score, matthews_corrcoef

from .baseline import _build_models, compute_metrics, standardize_pactivity
from .features import (
    PHYSCHEM_NAMES,
    UREASE_WARHEAD_SMARTS,
    featurize_morgan_plus_physchem,
    max_tanimoto_to_reference,
)
from .interfaces import PocketComplexGraph
from .splits import detect_activity_cliffs, random_split, scaffold_split


def _tune_threshold(y_val: np.ndarray, pred_val: np.ndarray, active_threshold: float) -> float:
    """Tune classification threshold on validation predictions to maximize MCC."""
    y_bin = (y_val >= active_threshold).astype(int)
    if len(np.unique(y_bin)) < 2:
        return active_threshold
    best_t, best_mcc = active_threshold, -2.0
    for t in np.linspace(float(np.min(pred_val)), float(np.max(pred_val)), 41):
        mcc = matthews_corrcoef(y_bin, (pred_val >= t).astype(int))
        if mcc > best_mcc:
            best_mcc = mcc
            best_t = float(t)
    return best_t


def evaluate_multiseed_qsar(
    df: pd.DataFrame,
    seeds: tuple[int, ...] = (42, 101, 202, 303, 404),
    active_threshold: float = 5.0,
    cliff_tanimoto: float = 0.70,
    cliff_delta: float = 1.0,
) -> dict[str, Any]:
    """Run 5-seed Random vs Scaffold split + deterministic size-ordered Scaffold split + Y-randomization."""
    smiles = df["clean_smiles"].tolist()
    y = df["pactivity"].to_numpy(dtype=np.float32)

    X_fp, X_phys, fps, feat_names = featurize_morgan_plus_physchem(smiles)
    X = np.hstack([X_fp, X_phys])
    cliff_mask, cliff_pairs = detect_activity_cliffs(
        smiles, y, tanimoto_threshold=cliff_tanimoto, delta_pactivity=cliff_delta
    )

    records: list[dict[str, Any]] = []
    ad_stats: dict[str, list[float]] = {"random": [], "scaffold_multi": [], "scaffold_det": []}

    split_configs = [
        ("random", seeds, False),
        ("scaffold_multi", seeds, False),
        ("scaffold_det", (42,), True),
    ]

    for mode, mode_seeds, sort_by_size in split_configs:
        for seed in mode_seeds:
            if mode == "random":
                tr, va, te = random_split(len(smiles), val_size=0.1, test_size=0.2, seed=seed)
            else:
                tr, va, te = scaffold_split(
                    smiles, val_size=0.1, test_size=0.2, seed=seed, sort_by_size=sort_by_size
                )
            ad_sim = float(np.mean(max_tanimoto_to_reference([fps[i] for i in te], [fps[i] for i in tr])))
            ad_stats[mode].append(ad_sim)

            for mname, model in _build_models(seed).items():
                model.fit(X[tr], y[tr])
                val_pred = model.predict(X[va])
                test_pred = model.predict(X[te])
                m = compute_metrics(
                    y[te], test_pred, cliff_mask=cliff_mask[te], active_threshold=active_threshold
                )
                # Calibrated threshold MCC/F1 from validation set
                cal_t = _tune_threshold(y[va], val_pred, active_threshold)
                y_te_bin = (y[te] >= active_threshold).astype(int)
                if len(np.unique(y_te_bin)) == 2:
                    m["MCC_cal"] = round(float(matthews_corrcoef(y_te_bin, (test_pred >= cal_t).astype(int))), 4)
                    m["F1_cal"] = round(float(f1_score(y_te_bin, (test_pred >= cal_t).astype(int), zero_division=0)), 4)
                else:
                    m["MCC_cal"] = None
                    m["F1_cal"] = None
                records.append({"mode": mode, "seed": seed, "model": mname, **m})

    # Y-randomization sanity check (scaffold_det, RF)
    tr, va, te = scaffold_split(smiles, val_size=0.1, test_size=0.2, seed=42, sort_by_size=True)
    rng = np.random.default_rng(42)
    y_shuf = rng.permutation(y[tr])
    rf_y = _build_models(42)["RF_ECFP4_Phys"]
    rf_y.fit(X[tr], y_shuf)
    y_rand_metrics = compute_metrics(y[te], rf_y.predict(X[te]), cliff_mask=cliff_mask[te], active_threshold=active_threshold)

    res_df = pd.DataFrame(records)
    agg_rows = []
    metric_cols = ["RMSE", "MAE", "R2", "Spearman", "RMSE_cliff", "RMSE_non_cliff", "ROC_AUC", "PR_AUC", "MCC_cal", "F1_cal"]
    for (mode, mname), grp in res_df.groupby(["mode", "model"]):
        row: dict[str, Any] = {"mode": mode, "model": mname, "n_seeds": len(grp)}
        for col in metric_cols:
            vals = grp[col].dropna()
            if len(vals) == 0:
                row[col] = None
            elif len(vals) == 1:
                row[col] = f"{vals.iloc[0]:.4f}"
            else:
                row[col] = f"{vals.mean():.4f} ± {vals.std(ddof=1):.4f}"
        agg_rows.append(row)

    # Warhead SAR summary
    warhead_summary = []
    n_phys_base = len(PHYSCHEM_NAMES) - len(UREASE_WARHEAD_SMARTS)
    for idx, wname in enumerate(UREASE_WARHEAD_SMARTS):
        mask = X_phys[:, n_phys_base + idx] > 0.5
        if mask.any():
            warhead_summary.append(
                {
                    "warhead": wname,
                    "count": int(mask.sum()),
                    "median_pactivity": round(float(np.median(y[mask])), 3),
                    "mean_pactivity": round(float(np.mean(y[mask])), 3),
                    "active_frac_pIC50_ge5": round(float(np.mean(y[mask] >= active_threshold)), 3),
                }
            )
    warhead_summary.sort(key=lambda d: d["count"], reverse=True)

    # Top activity cliff pairs sorted by delta_pactivity * tanimoto
    top_cliffs = sorted(cliff_pairs, key=lambda p: p.delta_pactivity * p.tanimoto, reverse=True)[:15]
    cliff_table = [
        {
            "mol_a": df.iloc[p.idx_a]["molecule_chembl_id"],
            "mol_b": df.iloc[p.idx_b]["molecule_chembl_id"],
            "pactivity_a": round(float(y[p.idx_a]), 3),
            "pactivity_b": round(float(y[p.idx_b]), 3),
            "delta_pactivity": round(p.delta_pactivity, 3),
            "tanimoto": round(p.tanimoto, 3),
            "same_scaffold": p.same_scaffold,
            "smiles_a": smiles[p.idx_a],
            "smiles_b": smiles[p.idx_b],
        }
        for p in top_cliffs
    ]

    return {
        "n_unique_molecules": len(smiles),
        "n_active_pIC50_ge5": int(np.sum(y >= active_threshold)),
        "pactivity_summary": {
            "min": round(float(np.min(y)), 3),
            "median": round(float(np.median(y)), 3),
            "max": round(float(np.max(y)), 3),
        },
        "n_cliff_molecules": int(cliff_mask.sum()),
        "n_cliff_pairs": len(cliff_pairs),
        "mean_test_max_tanimoto": {k: round(float(np.mean(v)), 4) for k, v in ad_stats.items()},
        "summary_table": agg_rows,
        "y_randomization_rf_scaffold": y_rand_metrics,
        "warhead_sar": warhead_summary,
        "top_cliff_pairs": cliff_table,
    }


def compare_cross_species_jackbean(hp_df: pd.DataFrame, jb_raw_df: pd.DataFrame) -> dict[str, Any]:
    """Quantify correlation and discrepancy on molecules tested on BOTH H. pylori & Jack bean urease."""
    jb_df = standardize_pactivity(jb_raw_df)
    merged = pd.merge(
        hp_df[["clean_smiles", "pactivity", "molecule_chembl_id"]],
        jb_df[["clean_smiles", "pactivity"]],
        on="clean_smiles",
        suffixes=("_hp", "_jackbean"),
    )
    if len(merged) < 3:
        return {"n_shared_molecules": len(merged), "note": "Too few shared molecules for correlation"}
    diff = merged["pactivity_hp"] - merged["pactivity_jackbean"]
    return {
        "n_jackbean_unique": len(jb_df),
        "n_shared_molecules": len(merged),
        "pearson_r": round(float(pearsonr(merged["pactivity_hp"], merged["pactivity_jackbean"]).statistic), 4),
        "spearman_rho": round(float(spearmanr(merged["pactivity_hp"], merged["pactivity_jackbean"]).statistic), 4),
        "mae_cross_species": round(float(np.mean(np.abs(diff))), 4),
        "mean_bias_hp_minus_jb": round(float(np.mean(diff)), 4),
        "frac_abs_diff_ge_1log": round(float(np.mean(np.abs(diff) >= 1.0)), 4),
    }


def extract_9s33_pocket_graph(pdb_path: Path, ligand_resname: str = "FIA", cutoff_A: float = 6.0) -> tuple[dict[str, Any], PocketComplexGraph]:
    """Parse 9S33.pdb to verify bi-nickel coordination geometry and build a Stage-2 PocketComplexGraph."""
    atoms = []
    with pdb_path.open("r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            rec = line[:6].strip()
            if rec not in ("ATOM", "HETATM"):
                continue
            atom_name = line[12:16].strip()
            resname = line[17:20].strip()
            chain = line[21].strip()
            resseq = line[22:26].strip()
            x = float(line[30:38])
            y = float(line[38:46])
            z = float(line[46:54])
            elem = (line[76:78].strip() or atom_name[0]).upper()
            if elem == "H":
                continue
            atoms.append((rec, chain, resname, resseq, atom_name, elem, np.array([x, y, z], dtype=np.float32)))

    # Pick first chain carrying ligand FIA
    lig_atoms = [a for a in atoms if a[2] == ligand_resname]
    if not lig_atoms:
        raise ValueError(f"Ligand {ligand_resname} not found in {pdb_path}")
    target_chain = lig_atoms[0][1]
    lig_atoms = [a for a in lig_atoms if a[1] == target_chain]
    lig_coords = np.vstack([a[6] for a in lig_atoms])

    # Find NI ions near this ligand (< 8 A)
    ni_atoms = [
        a for a in atoms
        if a[2] == "NI" and float(np.min(np.linalg.norm(lig_coords - a[6], axis=1))) < 8.0
    ]
    # Find protein pocket atoms within cutoff_A of ligand or NI ions
    anchor_coords = np.vstack([lig_coords] + ([np.vstack([a[6] for a in ni_atoms])] if ni_atoms else []))
    pocket_atoms = []
    pocket_residues = set()
    ni_coord_residues = set()
    ni_coords = np.vstack([a[6] for a in ni_atoms]) if ni_atoms else np.zeros((0, 3), dtype=np.float32)

    for a in atoms:
        if a[0] != "ATOM" and a[2] != "KCX":
            continue
        d_anc = float(np.min(np.linalg.norm(anchor_coords - a[6], axis=1)))
        if d_anc <= cutoff_A:
            pocket_atoms.append(a)
            pocket_residues.add(f"{a[1]}:{a[2]}{a[3]}")
            if len(ni_coords) > 0:
                d_ni = float(np.min(np.linalg.norm(ni_coords - a[6], axis=1)))
                if d_ni <= 2.6:
                    ni_coord_residues.add(f"{a[1]}:{a[2]}{a[3]}.{a[4]}({d_ni:.2f}A)")

    # Ligand atoms coordinating NI
    lig_ni_contacts = []
    if len(ni_coords) > 0:
        for a in lig_atoms:
            dists = np.linalg.norm(ni_coords - a[6], axis=1)
            min_d = float(np.min(dists))
            if min_d <= 2.6:
                lig_ni_contacts.append(f"{a[4]}({a[5]})->{min_d:.2f}A")

    ni_ni_dist = (
        round(float(np.linalg.norm(ni_coords[0] - ni_coords[1])), 3) if len(ni_coords) >= 2 else None
    )

    # Assemble PocketComplexGraph (ligand + NI + pocket protein heavy atoms)
    all_nodes = [(0, a) for a in lig_atoms] + [(1, a) for a in ni_atoms] + [(2, a) for a in pocket_atoms]
    coords = np.vstack([a[6] for _, a in all_nodes]).astype(np.float32)
    elem_map = {"C": 6, "N": 7, "O": 8, "S": 16, "F": 9, "P": 15, "NI": 28}
    node_feats = np.asarray(
        [[float(elem_map.get(a[5], 0)), float(role == 0), float(role == 1), float(role == 2)] for role, a in all_nodes],
        dtype=np.float32,
    )
    # Build radius graph (edges <= 4.5 A)
    dmat = np.linalg.norm(coords[:, None, :] - coords[None, :, :], axis=-1)
    src, dst = np.where((dmat > 0.1) & (dmat <= 4.5))
    edge_index = np.vstack([src, dst]).astype(np.int64)
    edge_attr = np.stack(
        [
            dmat[src, dst],
            ((node_feats[src, 2] > 0.5) | (node_feats[dst, 2] > 0.5)).astype(np.float32),
        ],
        axis=-1,
    ).astype(np.float32)

    graph = PocketComplexGraph(
        coords=coords,
        node_features=node_feats,
        edge_index=edge_index,
        edge_attr=edge_attr,
        meta={"pdb_id": "9S33", "chain": target_chain, "ligand": ligand_resname},
    )
    summary = {
        "pdb_id": "9S33",
        "chain": target_chain,
        "ligand": ligand_resname,
        "n_ligand_heavy_atoms": len(lig_atoms),
        "n_ni_ions": len(ni_atoms),
        "ni_ni_distance_A": ni_ni_dist,
        "ligand_ni_contacts_le_2.6A": lig_ni_contacts,
        "protein_ni_coordinating_atoms_le_2.6A": sorted(ni_coord_residues),
        "n_pocket_residues_6A": len(pocket_residues),
        "pocket_graph_nodes": int(coords.shape[0]),
        "pocket_graph_edges_4.5A": int(edge_index.shape[1]),
    }
    return summary, graph
