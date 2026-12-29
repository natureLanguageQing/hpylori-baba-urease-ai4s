#!/usr/bin/env python3
"""Run scaffold-split vs random-split QSAR baseline on the verified ChEMBL Urease sample."""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from src.urease_qsar.baseline import run_qsar_baseline, standardize_pactivity  # noqa: E402


def main() -> None:
    sample_path = ROOT / "data" / "samples" / "chembl_hp_urease_3885651_sample.csv"
    if not sample_path.exists():
        raise FileNotFoundError(f"Run scripts/run_data_audit.py first; missing {sample_path}")

    raw = pd.read_csv(sample_path)
    df = standardize_pactivity(raw)
    print(f"Standardized unique molecules: {len(df)} (from {len(raw)} raw rows)")
    print(
        f"pActivity range: [{df['pactivity'].min():.2f}, {df['pactivity'].max():.2f}], "
        f"median={df['pactivity'].median():.2f}"
    )

    reports = {}
    for split_mode in ("random", "scaffold"):
        rep = run_qsar_baseline(df, split_mode=split_mode, seed=42)
        reports[split_mode] = asdict(rep)
        print(
            f"\n=== Split: {split_mode} | sizes={rep.split_sizes} | "
            f"cliffs={rep.n_cliff_molecules} mols ({rep.n_cliff_pairs} pairs) | "
            f"mean_test_max_Tanimoto={rep.mean_test_max_tanimoto} ==="
        )
        print(pd.DataFrame(rep.results).to_string(index=False))

    out_path = ROOT / "data" / "metadata" / "urease_baseline_smoke_report.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(reports, indent=2), encoding="utf-8")
    print(f"\nSaved baseline report -> {out_path}")


if __name__ == "__main__":
    main()
