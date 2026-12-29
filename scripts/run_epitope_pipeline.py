#!/usr/bin/env python3
"""Run multi-objective epitope screening pipeline skeleton on IEDB H. pylori samples."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from src.baba_epitope.scoring import MultiEpitopeConstruct, score_epitope_candidates  # noqa: E402


def main() -> None:
    sample_dir = ROOT / "data" / "samples"
    frames = []
    for name, etype in [("iedb_hp_bcell_sample.csv", "B-cell"), ("iedb_hp_tcell_sample.csv", "T-cell")]:
        p = sample_dir / name
        if p.exists():
            sub = pd.read_csv(p)
            sub["epitope_type"] = etype
            frames.append(sub)
    if not frames:
        raise FileNotFoundError("Run scripts/run_data_audit.py first to pull IEDB samples.")

    combined = pd.concat(frames, ignore_index=True)
    ranked = score_epitope_candidates(combined)
    out_csv = ROOT / "data" / "metadata" / "epitope_ranked_sample.csv"
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    ranked.to_csv(out_csv, index=False)

    top_seqs = ranked["sequence"].head(5).tolist()
    construct = MultiEpitopeConstruct(
        adjuvant="CTB_PLACEHOLDER",
        epitopes=top_seqs,
    )
    summary = {
        "n_raw_rows": len(combined),
        "n_unique_linear_candidates": len(ranked),
        "top5_sequences": top_seqs,
        "assembled_preview_len": len(construct.assemble()),
    }
    (ROOT / "data" / "metadata" / "epitope_pipeline_smoke.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Ranked {len(ranked)} unique linear epitopes from {len(combined)} IEDB rows:")
    cols = [
        "sequence",
        "length",
        "antigen",
        "n_positive_assays",
        "gravy",
        "charge_shift_pH2_to_pH7",
        "liability_flags",
        "composite_score",
    ]
    print(ranked[cols].head(10).to_string(index=False))
    print(f"\nSaved ranked table -> {out_csv}")


if __name__ == "__main__":
    main()
