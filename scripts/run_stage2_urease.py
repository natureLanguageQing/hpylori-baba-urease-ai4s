#!/usr/bin/env python3
"""Run Stage-2 full Urease QSAR benchmark (5-seed random/scaffold, cliffs, Jack bean bias, 9S33 pocket)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from src.urease_qsar.baseline import standardize_pactivity  # noqa: E402
from src.urease_qsar.stage2_eval import (  # noqa: E402
    compare_cross_species_jackbean,
    evaluate_multiseed_qsar,
    extract_9s33_pocket_graph,
)


def main() -> None:
    curated = ROOT / "data" / "curated"
    meta_dir = ROOT / "data" / "metadata"
    struct_dir = ROOT / "data" / "structures"

    hp_raw = pd.read_csv(curated / "chembl_hp_urease_full_raw.csv")
    hp_df = standardize_pactivity(hp_raw)
    hp_df.to_csv(curated / "chembl_hp_urease_curated_unique.csv", index=False)
    print(f"Curated unique H. pylori Urease molecules: {len(hp_df)} (from {len(hp_raw)} raw rows)")

    print("Running 5-seed Random vs Scaffold split + Activity Cliff + Y-randomization...")
    eval_report = evaluate_multiseed_qsar(hp_df)

    jb_raw = pd.read_csv(curated / "chembl_jackbean_urease_ref_raw.csv")
    cross_species = compare_cross_species_jackbean(hp_df, jb_raw)

    pdb_9s33 = struct_dir / "9S33.pdb"
    pocket_summary = None
    if pdb_9s33.exists():
        pocket_summary, _ = extract_9s33_pocket_graph(pdb_9s33)
    else:
        pocket_summary = {"note": "9S33.pdb not found (check mmCIF fallback)"}

    full_report = {
        "qsar_benchmark": eval_report,
        "cross_species_jackbean_vs_hp": cross_species,
        "pocket_9s33": pocket_summary,
    }
    out_json = meta_dir / "stage2_urease_report.json"
    out_json.write_text(json.dumps(full_report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n=== Stage-2 Multi-Seed QSAR Summary ===")
    print(pd.DataFrame(eval_report["summary_table"]).to_string(index=False))
    print("\n=== Mean Test Max Tanimoto (Applicability Domain) ===")
    print(eval_report["mean_test_max_tanimoto"])
    print("\n=== Activity Cliffs ===")
    print(f"Cliff molecules: {eval_report['n_cliff_molecules']} | Cliff pairs: {eval_report['n_cliff_pairs']}")
    print("\n=== Y-Randomization (RF Scaffold) ===")
    print(eval_report["y_randomization_rf_scaffold"])
    print("\n=== Warhead SAR ===")
    print(pd.DataFrame(eval_report["warhead_sar"]).to_string(index=False))
    print("\n=== Cross-Species (H. pylori vs Jack Bean CHEMBL4161) ===")
    print(cross_species)
    print("\n=== 9S33 Bi-Nickel Active-Site Pocket ===")
    print(pocket_summary)
    print(f"\nSaved -> {out_json}")


if __name__ == "__main__":
    main()
