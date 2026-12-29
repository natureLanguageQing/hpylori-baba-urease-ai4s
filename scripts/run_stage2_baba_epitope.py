#!/usr/bin/env python3
"""Run Stage-2 BabA structural blocking-patch mapping (4ZH7/5F7K/7ZQT) + full IEDB epitope ranking."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from src.baba_epitope.scoring import MultiEpitopeConstruct, score_epitope_candidates  # noqa: E402
from src.baba_epitope.structural_patch import analyze_baba_blocking_patches  # noqa: E402


def main() -> None:
    curated = ROOT / "data" / "curated"
    struct_dir = ROOT / "data" / "structures"
    meta_dir = ROOT / "data" / "metadata"

    print("[1/2] Mapping BabA 4ZH7 (Le^b) / 5F7K (Nb-ER19) / 7ZQT (Human Ab) + UniProt conservation...")
    patch_summary, res_df, win_df = analyze_baba_blocking_patches(
        struct_dir=struct_dir,
        uniprot_fasta=curated / "uniprot_hp_baba_strains.fasta",
    )
    res_df.to_csv(meta_dir / "stage2_baba_residue_map.csv", index=False)
    win_df.to_csv(meta_dir / "stage2_baba_blocking_windows.csv", index=False)

    print("BabA Structural Patch Summary:")
    print(json.dumps(patch_summary, indent=2))
    print("\nTop 10 Non-Redundant BabA Anti-Escape Blocking Windows:")
    # Deduplicate overlapping windows (keep greedily spaced >= 8 residues apart)
    selected_baba = []
    for _, row in win_df.iterrows():
        if all(abs(int(row["start_res"]) - int(s["start_res"])) >= 8 for s in selected_baba):
            selected_baba.append(row.to_dict())
        if len(selected_baba) >= 10:
            break
    sel_baba_df = pd.DataFrame(selected_baba)
    if not sel_baba_df.empty:
        print(
            sel_baba_df[
                [
                    "start_res",
                    "end_res",
                    "sequence",
                    "n_leb_contacts",
                    "n_7zqt_ab_contacts",
                    "n_5f7k_nb_contacts",
                    "mean_conservation",
                    "liability_flags",
                    "pareto_blocking_score",
                ]
            ].to_string(index=False)
        )

    print("\n[2/2] Running Full IEDB H. pylori Epitope Ranking (210 + 26695 + J99)...")
    b_df = pd.read_csv(curated / "iedb_hp_bcell_full.csv", low_memory=False)
    t_df = pd.read_csv(curated / "iedb_hp_tcell_full.csv", low_memory=False)
    iedb_all = pd.concat([b_df, t_df], ignore_index=True)

    # Filter positive assays for vaccine candidate ranking
    pos_mask = iedb_all["qualitative_measure"].astype(str).str.startswith("Positive")
    iedb_pos = iedb_all[pos_mask].copy()
    ranked_all = score_epitope_candidates(iedb_pos)
    ranked_all.to_csv(meta_dir / "stage2_iedb_full_ranked.csv", index=False)

    # Human-host subset
    human_pos = iedb_pos[iedb_pos["host_organism_iri"] == "NCBITaxon:9606"].copy()
    ranked_human = score_epitope_candidates(human_pos)
    ranked_human.to_csv(meta_dir / "stage2_iedb_human_ranked.csv", index=False)

    # Urease-specific subset (UreA / UreB)
    ure_pos = iedb_pos[iedb_pos["parent_source_antigen_name"].astype(str).str.contains("urease", case=False, na=False)].copy()
    ranked_ure = score_epitope_candidates(ure_pos)
    ranked_ure.to_csv(meta_dir / "stage2_iedb_urease_ranked.csv", index=False)

    # Assemble prototype BabA + Urease synergistic multi-epitope construct
    top_baba_seqs = [r["sequence"] for r in selected_baba[:3]]
    top_ure_seqs = ranked_ure["sequence"].head(4).tolist()
    proto = MultiEpitopeConstruct(
        adjuvant="CTB_OR_L7L12_ADJUVANT",
        epitopes=top_baba_seqs + top_ure_seqs,
        metadata={"baba_blocking_epitopes": top_baba_seqs, "urease_iedb_epitopes": top_ure_seqs},
    )

    report = {
        "baba_structural_patch": patch_summary,
        "baba_top_nonoverlapping_windows": selected_baba,
        "iedb_full_stats": {
            "total_bcell_rows": len(b_df),
            "total_tcell_rows": len(t_df),
            "positive_rows_total": len(iedb_pos),
            "unique_positive_linear_epitopes": len(ranked_all),
            "unique_human_host_positive_epitopes": len(ranked_human),
            "unique_urease_positive_epitopes": len(ranked_ure),
        },
        "top5_urease_iedb": ranked_ure.head(5).to_dict(orient="records"),
        "prototype_construct": {
            "baba_epitopes": top_baba_seqs,
            "urease_epitopes": top_ure_seqs,
            "assembled_length_without_adjuvant": len("GPGPG".join(top_baba_seqs + top_ure_seqs)),
            "assembled_preview": proto.assemble(),
        },
    }
    out_json = meta_dir / "stage2_baba_epitope_report.json"
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(
        f"\nIEDB full positive linear epitopes: {len(ranked_all)} "
        f"(human-host: {len(ranked_human)}, Urease: {len(ranked_ure)})"
    )
    print("\nTop 8 Urease Experimental Epitopes (Full IEDB 210+26695+J99):")
    print(
        ranked_ure[
            ["sequence", "length", "antigen", "n_positive_assays", "gravy", "liability_flags", "composite_score"]
        ]
        .head(8)
        .to_string(index=False)
    )
    print(f"\nSaved -> {out_json}")


if __name__ == "__main__":
    main()
