#!/usr/bin/env python3
"""Stage-3A (Cloud/GitHub Actions): Full Urease QSAR ablation (LightGBM+SHAP, PyTorch MLP & 2D MPNN),
CHEMBL612600 whole-cell MIC overlap check, and 9S33 bi-nickel pocket validation.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
from sklearn.metrics import f1_score, matthews_corrcoef  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

from src.data.fetch_chembl import ChEMBLClient  # noqa: E402
from src.urease_qsar.baseline import _build_models, compute_metrics, standardize_pactivity  # noqa: E402
from src.urease_qsar.features import (  # noqa: E402
    PHYSCHEM_NAMES,
    build_molecular_graph_dict,
    featurize_morgan_plus_physchem,
    max_tanimoto_to_reference,
)
from src.urease_qsar.splits import detect_activity_cliffs, random_split, scaffold_split  # noqa: E402
from src.urease_qsar.stage2_eval import _tune_threshold, extract_9s33_pocket_graph  # noqa: E402


class ResidualMLP(nn.Module):
    def __init__(self, in_dim: int, hidden: int = 256, dropout: float = 0.25) -> None:
        super().__init__()
        self.inp = nn.Sequential(nn.Linear(in_dim, hidden), nn.LayerNorm(hidden), nn.SiLU(), nn.Dropout(dropout))
        self.block = nn.Sequential(nn.Linear(hidden, hidden), nn.LayerNorm(hidden), nn.SiLU(), nn.Dropout(dropout))
        self.head = nn.Linear(hidden, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = self.inp(x)
        h = h + self.block(h)
        return self.head(h).squeeze(-1)


class SimpleMPNN2D(nn.Module):
    """Pure-PyTorch 2D Message Passing Neural Network (no heavy PyG binary dependency)."""

    def __init__(self, node_dim: int = 7, edge_dim: int = 4, hidden: int = 64, steps: int = 3) -> None:
        super().__init__()
        self.steps = steps
        self.node_enc = nn.Sequential(nn.Linear(node_dim, hidden), nn.SiLU())
        self.msg_mlp = nn.Sequential(nn.Linear(hidden * 2 + edge_dim, hidden), nn.SiLU(), nn.Linear(hidden, hidden))
        self.upd_mlp = nn.Sequential(nn.Linear(hidden * 2, hidden), nn.LayerNorm(hidden), nn.SiLU())
        self.readout = nn.Sequential(nn.Linear(hidden * 2, hidden), nn.SiLU(), nn.Dropout(0.15), nn.Linear(hidden, 1))

    def forward_one(self, x: torch.Tensor, edge_index: torch.Tensor, edge_attr: torch.Tensor) -> torch.Tensor:
        h = self.node_enc(x)
        for _ in range(self.steps):
            if edge_index.shape[1] > 0:
                src, dst = edge_index[0], edge_index[1]
                m_in = torch.cat([h[src], h[dst], edge_attr], dim=-1)
                msg = self.msg_mlp(m_in)
                agg = torch.zeros_like(h)
                agg.index_add_(0, dst, msg)
            else:
                agg = torch.zeros_like(h)
            h = h + self.upd_mlp(torch.cat([h, agg], dim=-1))
        g_mean = h.mean(dim=0)
        g_max = h.max(dim=0).values
        return self.readout(torch.cat([g_mean, g_max], dim=-1)).squeeze(-1)


def train_predict_mlp(X_tr: np.ndarray, y_tr: np.ndarray, X_va: np.ndarray, X_te: np.ndarray, seed: int) -> tuple[np.ndarray, np.ndarray]:
    torch.manual_seed(seed)
    scaler = StandardScaler()
    Xtr = torch.tensor(scaler.fit_transform(X_tr), dtype=torch.float32)
    Xva = torch.tensor(scaler.transform(X_va), dtype=torch.float32)
    Xte = torch.tensor(scaler.transform(X_te), dtype=torch.float32)
    ytr = torch.tensor(y_tr, dtype=torch.float32)

    model = ResidualMLP(Xtr.shape[1])
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-2)
    loss_fn = nn.SmoothL1Loss()

    model.train()
    for _ in range(80):
        opt.zero_grad()
        loss = loss_fn(model(Xtr), ytr)
        loss.backward()
        opt.step()

    model.eval()
    with torch.no_grad():
        return model(Xva).numpy(), model(Xte).numpy()


def train_predict_mpnn(graphs: list[dict[str, np.ndarray]], y: np.ndarray, tr: np.ndarray, va: np.ndarray, te: np.ndarray, seed: int) -> tuple[np.ndarray, np.ndarray]:
    torch.manual_seed(seed)
    t_graphs = [
        (
            torch.tensor(g["x"], dtype=torch.float32),
            torch.tensor(g["edge_index"], dtype=torch.long),
            torch.tensor(g["edge_attr"], dtype=torch.float32),
        )
        for g in graphs
    ]
    model = SimpleMPNN2D()
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=1e-3)
    loss_fn = nn.SmoothL1Loss()
    rng = np.random.default_rng(seed)

    model.train()
    for _ in range(35):
        perm = rng.permutation(tr)
        for start in range(0, len(perm), 24):
            batch_idx = perm[start : start + 24]
            opt.zero_grad()
            preds = torch.stack([model.forward_one(*t_graphs[i]) for i in batch_idx])
            targets = torch.tensor(y[batch_idx], dtype=torch.float32)
            loss = loss_fn(preds, targets)
            loss.backward()
            opt.step()

    model.eval()
    with torch.no_grad():
        p_va = np.array([float(model.forward_one(*t_graphs[i]).item()) for i in va], dtype=np.float32)
        p_te = np.array([float(model.forward_one(*t_graphs[i]).item()) for i in te], dtype=np.float32)
    return p_va, p_te


def run_shap_analysis(X: np.ndarray, y: np.ndarray, feat_names: list[str], seed: int = 42) -> list[dict[str, Any]]:
    try:
        import lightgbm as lgb  # type: ignore
        import shap  # type: ignore
    except Exception as exc:
        return [{"note": f"LightGBM/SHAP unavailable: {exc}"}]

    model = lgb.LGBMRegressor(n_estimators=250, learning_rate=0.05, num_leaves=15, random_state=seed, verbose=-1)
    model.fit(X, y)
    explainer = shap.TreeExplainer(model)
    shap_vals = explainer.shap_values(X)
    mean_abs = np.mean(np.abs(shap_vals), axis=0)
    top_idx = np.argsort(mean_abs)[::-1][:15]
    return [
        {
            "feature": feat_names[i],
            "mean_abs_shap": round(float(mean_abs[i]), 4),
            "mean_signed_shap_high_val": round(float(np.mean(shap_vals[X[:, i] > np.median(X[:, i]), i])) if np.any(X[:, i] > np.median(X[:, i])) else 0.0, 4),
        }
        for i in top_idx
    ]


def check_whole_cell_mic_overlap(hp_df: pd.DataFrame) -> dict[str, Any]:
    """Query ChEMBL612600 (H. pylori whole-cell MIC) for molecules overlapping our curated Urease set."""
    client = ChEMBLClient(timeout=30)
    mids = hp_df["molecule_chembl_id"].dropna().unique().tolist()
    hits = []
    # Batch query molecule_chembl_id__in (40 IDs per request -> ~10 fast calls)
    for start in range(0, len(mids), 40):
        chunk = mids[start : start + 40]
        try:
            data = client._get_json(
                "activity.json",
                {
                    "target_chembl_id": "CHEMBL612600",
                    "molecule_chembl_id__in": ",".join(chunk),
                    "standard_type__in": "MIC,IC50",
                    "limit": 200,
                },
            )
            for a in data.get("activities", []):
                hits.append(
                    {
                        "molecule_chembl_id": a.get("molecule_chembl_id"),
                        "standard_type": a.get("standard_type"),
                        "standard_relation": a.get("standard_relation"),
                        "standard_value": a.get("standard_value"),
                        "standard_units": a.get("standard_units"),
                    }
                )
        except Exception:
            continue
    if not hits:
        return {"n_overlap_molecules": 0, "n_records": 0}
    hdf = pd.DataFrame(hits)
    merged = pd.merge(
        hp_df[["molecule_chembl_id", "clean_smiles", "pactivity"]],
        hdf,
        on="molecule_chembl_id",
        how="inner",
    )
    return {
        "n_overlap_molecules": int(hdf["molecule_chembl_id"].nunique()),
        "n_records": len(hdf),
        "sample_overlaps": merged.head(15).to_dict(orient="records"),
    }


def main() -> None:
    curated = ROOT / "data" / "curated" / "chembl_hp_urease_curated_unique.csv"
    out_dir = ROOT / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(curated)
    smiles = df["clean_smiles"].tolist()
    y = df["pactivity"].to_numpy(dtype=np.float32)

    X_fp, X_phys, fps, feat_names = featurize_morgan_plus_physchem(smiles)
    X = np.hstack([X_fp, X_phys])
    graphs = [build_molecular_graph_dict(s) for s in smiles]
    cliff_mask, cliff_pairs = detect_activity_cliffs(smiles, y, tanimoto_threshold=0.70, delta_pactivity=1.0)

    seeds = (42, 101, 202, 303, 404)
    records: list[dict[str, Any]] = []

    for mode, sort_by_size, mode_seeds in [
        ("random", False, seeds),
        ("scaffold_multi", False, seeds),
        ("scaffold_det", True, (42,)),
    ]:
        for seed in mode_seeds:
            if mode == "random":
                tr, va, te = random_split(len(smiles), 0.1, 0.2, seed)
            else:
                tr, va, te = scaffold_split(smiles, 0.1, 0.2, seed, sort_by_size=sort_by_size)

            # 1. Classical & LightGBM baselines
            for mname, model in _build_models(seed).items():
                model.fit(X[tr], y[tr])
                va_p, te_p = model.predict(X[va]), model.predict(X[te])
                m = compute_metrics(y[te], te_p, cliff_mask=cliff_mask[te], active_threshold=5.0)
                cal_t = _tune_threshold(y[va], va_p, 5.0)
                yb = (y[te] >= 5.0).astype(int)
                m["MCC_cal"] = round(float(matthews_corrcoef(yb, (te_p >= cal_t).astype(int))), 4) if len(np.unique(yb)) == 2 else None
                m["F1_cal"] = round(float(f1_score(yb, (te_p >= cal_t).astype(int), zero_division=0)), 4) if len(np.unique(yb)) == 2 else None
                records.append({"mode": mode, "seed": seed, "model": mname, **m})

            # 2. PyTorch Residual MLP
            va_p, te_p = train_predict_mlp(X[tr], y[tr], X[va], X[te], seed)
            m = compute_metrics(y[te], te_p, cliff_mask=cliff_mask[te], active_threshold=5.0)
            cal_t = _tune_threshold(y[va], va_p, 5.0)
            yb = (y[te] >= 5.0).astype(int)
            m["MCC_cal"] = round(float(matthews_corrcoef(yb, (te_p >= cal_t).astype(int))), 4) if len(np.unique(yb)) == 2 else None
            m["F1_cal"] = round(float(f1_score(yb, (te_p >= cal_t).astype(int), zero_division=0)), 4) if len(np.unique(yb)) == 2 else None
            records.append({"mode": mode, "seed": seed, "model": "PyTorch_ResMLP", **m})

            # 3. Pure-PyTorch 2D MPNN
            va_p, te_p = train_predict_mpnn(graphs, y, tr, va, te, seed)
            m = compute_metrics(y[te], te_p, cliff_mask=cliff_mask[te], active_threshold=5.0)
            cal_t = _tune_threshold(y[va], va_p, 5.0)
            yb = (y[te] >= 5.0).astype(int)
            m["MCC_cal"] = round(float(matthews_corrcoef(yb, (te_p >= cal_t).astype(int))), 4) if len(np.unique(yb)) == 2 else None
            m["F1_cal"] = round(float(f1_score(yb, (te_p >= cal_t).astype(int), zero_division=0)), 4) if len(np.unique(yb)) == 2 else None
            records.append({"mode": mode, "seed": seed, "model": "PyTorch_MPNN_2D", **m})

    res_df = pd.DataFrame(records)
    agg_rows = []
    for (mode, mname), grp in res_df.groupby(["mode", "model"]):
        row: dict[str, Any] = {"mode": mode, "model": mname, "n_seeds": len(grp)}
        for col in ("RMSE", "R2", "Spearman", "RMSE_cliff", "ROC_AUC", "MCC_cal"):
            vals = grp[col].dropna()
            row[col] = None if len(vals) == 0 else (f"{vals.iloc[0]:.4f}" if len(vals) == 1 else f"{vals.mean():.4f} ± {vals.std(ddof=1):.4f}")
        agg_rows.append(row)

    print("Running LightGBM SHAP feature analysis...")
    shap_top = run_shap_analysis(X, y, feat_names)

    print("Checking CHEMBL612600 whole-cell H. pylori MIC overlap...")
    mic_overlap = check_whole_cell_mic_overlap(df)

    pdb_9s33 = ROOT / "data" / "structures" / "9S33.pdb"
    pocket_9s33 = extract_9s33_pocket_graph(pdb_9s33)[0] if pdb_9s33.exists() else {"note": "9S33.pdb absent"}

    report = {
        "n_molecules": len(df),
        "n_cliff_molecules": int(cliff_mask.sum()),
        "n_cliff_pairs": len(cliff_pairs),
        "ablation_table": agg_rows,
        "shap_top15": shap_top,
        "whole_cell_mic_overlap": mic_overlap,
        "pocket_9s33": pocket_9s33,
    }
    (out_dir / "stage3a_urease_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Markdown summary for GitHub Step Summary
    agg_df = pd.DataFrame(agg_rows)
    md_lines = [
        "# Stage-3A: H. pylori Urease QSAR Ablation & Whole-Cell MIC Report",
        f"- Curated unique molecules: **{len(df)}** | Activity cliffs: **{int(cliff_mask.sum())} mols ({len(cliff_pairs)} pairs)**",
        f"- Whole-cell `CHEMBL612600` MIC/IC50 overlap: **{mic_overlap.get('n_overlap_molecules', 0)} molecules ({mic_overlap.get('n_records', 0)} records)**",
        "",
        "## Model Ablation Table",
        agg_df.to_markdown(index=False),
        "",
        "## Top 10 LightGBM SHAP Features",
        pd.DataFrame(shap_top[:10]).to_markdown(index=False),
    ]
    md_text = "\n".join(md_lines) + "\n"
    (out_dir / "stage3a_summary.md").write_text(md_text, encoding="utf-8")
    print(md_text)

    gh_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if gh_summary:
        with open(gh_summary, "a", encoding="utf-8") as f:
            f.write(md_text + "\n")


if __name__ == "__main__":
    main()
