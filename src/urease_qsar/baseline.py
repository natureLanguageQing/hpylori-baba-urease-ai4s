"""Scaffold-split QSAR baseline trainer & evaluator for H. pylori Urease inhibitors."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    matthews_corrcoef,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR

from .features import featurize_morgan_plus_physchem, max_tanimoto_to_reference
from .splits import detect_activity_cliffs, largest_fragment_smiles, random_split, scaffold_split


def standardize_pactivity(df: pd.DataFrame) -> pd.DataFrame:
    """Convert raw ChEMBL IC50/Ki rows to clean unique-molecule table with `pactivity`."""
    work = df.copy()
    work["clean_smiles"] = work["canonical_smiles"].map(largest_fragment_smiles)
    work = work.dropna(subset=["clean_smiles"]).copy()

    def _to_pactivity(row: pd.Series) -> float | None:
        pch = pd.to_numeric(row.get("pchembl_value"), errors="coerce")
        if pd.notna(pch):
            return float(pch)
        val = pd.to_numeric(row.get("standard_value"), errors="coerce")
        unit = str(row.get("standard_units", "")).strip()
        if pd.isna(val) or val <= 0:
            return None
        scale = {"nM": 1e-9, "uM": 1e-6, "µM": 1e-6, "mM": 1e-3, "M": 1.0}.get(unit)
        if scale is None:
            return None
        return float(-np.log10(val * scale))

    work["pactivity"] = work.apply(_to_pactivity, axis=1)
    work = work.dropna(subset=["pactivity"]).copy()
    # Deduplicate by taking median pactivity across repeated measurements of the same molecule
    agg = (
        work.groupby("clean_smiles", as_index=False)
        .agg(
            pactivity=("pactivity", "median"),
            n_measurements=("pactivity", "count"),
            molecule_chembl_id=("molecule_chembl_id", "first"),
        )
        .reset_index(drop=True)
    )
    return agg


def compute_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    cliff_mask: np.ndarray | None = None,
    active_threshold: float = 5.0,
) -> dict[str, float | None]:
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mae = float(mean_absolute_error(y_true, y_pred))
    r2 = float(r2_score(y_true, y_pred)) if len(y_true) >= 2 and np.std(y_true) > 0 else None
    sp = float(spearmanr(y_true, y_pred).statistic) if len(y_true) >= 3 and np.std(y_pred) > 0 and np.std(y_true) > 0 else None
    pr = float(pearsonr(y_true, y_pred).statistic) if len(y_true) >= 3 and np.std(y_pred) > 0 and np.std(y_true) > 0 else None

    rmse_cliff = None
    rmse_non_cliff = None
    if cliff_mask is not None and len(cliff_mask) == len(y_true):
        if cliff_mask.any():
            rmse_cliff = float(np.sqrt(mean_squared_error(y_true[cliff_mask], y_pred[cliff_mask])))
        if (~cliff_mask).any():
            rmse_non_cliff = float(np.sqrt(mean_squared_error(y_true[~cliff_mask], y_pred[~cliff_mask])))

    y_bin = (y_true >= active_threshold).astype(int)
    pred_bin = (y_pred >= active_threshold).astype(int)
    roc_auc = pr_auc = mcc = f1 = None
    if len(np.unique(y_bin)) == 2:
        roc_auc = float(roc_auc_score(y_bin, y_pred))
        pr_auc = float(average_precision_score(y_bin, y_pred))
        mcc = float(matthews_corrcoef(y_bin, pred_bin))
        f1 = float(f1_score(y_bin, pred_bin, zero_division=0))

    return {
        "RMSE": round(rmse, 4),
        "MAE": round(mae, 4),
        "R2": round(r2, 4) if r2 is not None else None,
        "Spearman": round(sp, 4) if sp is not None else None,
        "Pearson": round(pr, 4) if pr is not None else None,
        "RMSE_cliff": round(rmse_cliff, 4) if rmse_cliff is not None else None,
        "RMSE_non_cliff": round(rmse_non_cliff, 4) if rmse_non_cliff is not None else None,
        "ROC_AUC": round(roc_auc, 4) if roc_auc is not None else None,
        "PR_AUC": round(pr_auc, 4) if pr_auc is not None else None,
        "MCC": round(mcc, 4) if mcc is not None else None,
        "F1": round(f1, 4) if f1 is not None else None,
    }


def _build_models(seed: int) -> dict[str, Any]:
    models: dict[str, Any] = {
        "Ridge_ECFP4_Phys": Pipeline(
            [("scaler", StandardScaler()), ("reg", Ridge(alpha=100.0))]
        ),
        "SVR_RBF_ECFP4_Phys": Pipeline(
            [("scaler", StandardScaler()), ("reg", SVR(C=2.0, epsilon=0.1))]
        ),
        "RF_ECFP4_Phys": RandomForestRegressor(
            n_estimators=200, max_depth=None, random_state=seed, n_jobs=-1
        ),
    }
    try:
        import lightgbm as lgb  # type: ignore

        models["LightGBM_ECFP4_Phys"] = lgb.LGBMRegressor(
            n_estimators=200, learning_rate=0.05, num_leaves=15, random_state=seed, verbose=-1
        )
    except Exception:
        pass
    return models


@dataclass
class BaselineReport:
    n_molecules: int
    n_cliff_molecules: int
    n_cliff_pairs: int
    split_mode: str
    split_sizes: dict[str, int]
    mean_test_max_tanimoto: float
    results: list[dict[str, Any]]


def run_qsar_baseline(
    df: pd.DataFrame,
    split_mode: str = "scaffold",
    val_size: float = 0.1,
    test_size: float = 0.2,
    seed: int = 42,
    radius: int = 2,
    nbits: int = 2048,
    cliff_tanimoto: float = 0.70,
    cliff_delta: float = 1.0,
    active_threshold: float = 5.0,
) -> BaselineReport:
    smiles = df["clean_smiles"].tolist()
    y = df["pactivity"].to_numpy(dtype=np.float32)

    X_fp, X_phys, fps, _ = featurize_morgan_plus_physchem(smiles, radius=radius, nbits=nbits)
    X = np.hstack([X_fp, X_phys])

    cliff_mask, cliff_pairs = detect_activity_cliffs(
        smiles, y, tanimoto_threshold=cliff_tanimoto, delta_pactivity=cliff_delta, radius=radius, nbits=nbits
    )

    if split_mode == "scaffold":
        train_idx, val_idx, test_idx = scaffold_split(smiles, val_size=val_size, test_size=test_size, seed=seed)
    elif split_mode == "random":
        train_idx, val_idx, test_idx = random_split(len(smiles), val_size=val_size, test_size=test_size, seed=seed)
    else:
        raise ValueError(f"Unsupported split_mode: {split_mode}")

    # Applicability domain: max Tanimoto similarity of each test molecule to training set
    train_fps = [fps[i] for i in train_idx]
    test_fps = [fps[i] for i in test_idx]
    ad_sims = max_tanimoto_to_reference(test_fps, train_fps)

    # Fit on train (+val when dataset is very small in smoke runs)
    fit_idx = np.concatenate([train_idx, val_idx]) if len(train_idx) < 40 else train_idx
    X_fit, y_fit = X[fit_idx], y[fit_idx]
    X_test, y_test = X[test_idx], y[test_idx]
    test_cliff_mask = cliff_mask[test_idx]

    results = []
    for name, model in _build_models(seed).items():
        model.fit(X_fit, y_fit)
        pred = model.predict(X_test)
        metrics = compute_metrics(y_test, pred, cliff_mask=test_cliff_mask, active_threshold=active_threshold)
        results.append({"model": name, "split": split_mode, **metrics})

    return BaselineReport(
        n_molecules=len(smiles),
        n_cliff_molecules=int(cliff_mask.sum()),
        n_cliff_pairs=len(cliff_pairs),
        split_mode=split_mode,
        split_sizes={"train": len(train_idx), "val": len(val_idx), "test": len(test_idx)},
        mean_test_max_tanimoto=round(float(np.mean(ad_sims)), 4),
        results=results,
    )
