#!/usr/bin/env python3
"""Run lightweight metadata & small-sample audit across ChEMBL, RCSB PDB, and IEDB."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from src.data.fetch_chembl import ChEMBLClient  # noqa: E402
from src.data.fetch_iedb import HP_TAXON_IRI, IEDBClient  # noqa: E402
from src.data.fetch_pdb import RCSBPDBClient  # noqa: E402


def main() -> None:
    meta_dir = ROOT / "data" / "metadata"
    sample_dir = ROOT / "data" / "samples"
    meta_dir.mkdir(parents=True, exist_ok=True)
    sample_dir.mkdir(parents=True, exist_ok=True)

    print("[1/3] Auditing ChEMBL...")
    chembl = ChEMBLClient()
    chembl_summary = chembl.summarize_targets()
    chembl_summary["organism_targets"] = chembl.list_organism_targets()
    (meta_dir / "chembl_summary.json").write_text(
        json.dumps(chembl_summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    # Fetch a compact sample from CHEMBL3885651 (primary) and CHEMBL5325 (legacy)
    df_primary = chembl.fetch_activities("CHEMBL3885651", ("IC50", "Ki"), limit=120, exact_only=True)
    df_legacy = chembl.fetch_activities("CHEMBL5325", ("IC50", "Ki"), limit=50, exact_only=True)
    df_primary.to_csv(sample_dir / "chembl_hp_urease_3885651_sample.csv", index=False)
    df_legacy.to_csv(sample_dir / "chembl_hp_urease_5325_sample.csv", index=False)
    print(f"  CHEMBL3885651 sample rows: {len(df_primary)} | CHEMBL5325 sample rows: {len(df_legacy)}")

    print("[2/3] Auditing RCSB PDB...")
    pdb = RCSBPDBClient()
    urease_q = pdb.search_entries("urease", rows=50)
    baba_q = pdb.search_entries("BabA", rows=50)
    baba_full = pdb.search_entries("blood group antigen-binding adhesin", rows=50)
    rep_ids = ["6ZJA", "1E9Y", "1E9Z", "6QSU", "8HC1", "9S33", "4ZH0", "4ZH7", "5F7K", "5F7M", "5F7N", "8R4P", "7ZQT"]
    pdb_rows = [pdb.fetch_entry_metadata(pid) for pid in rep_ids]
    pd.DataFrame(pdb_rows).to_csv(sample_dir / "pdb_representative_entries.csv", index=False)
    (meta_dir / "pdb_summary.json").write_text(
        json.dumps(
            {
                "urease_search": urease_q,
                "baba_search": baba_q,
                "baba_full_name_search": baba_full,
                "representative_entries": pdb_rows,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"  Urease PDB hits: {urease_q['total_count']} | BabA hits: {baba_q['total_count']} / {baba_full['total_count']}")

    print("[3/3] Auditing IEDB...")
    iedb = IEDBClient()
    iedb_summary = iedb.audit_hpylori()
    (meta_dir / "iedb_summary.json").write_text(
        json.dumps(iedb_summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    bcell_df = iedb.fetch(
        "bcell_search",
        {"source_organism_iri": f"eq.{HP_TAXON_IRI}", "qualitative_measure": "like.Positive*"},
        limit=40,
    )
    tcell_df = iedb.fetch(
        "tcell_search",
        {"source_organism_iri": f"eq.{HP_TAXON_IRI}", "qualitative_measure": "like.Positive*"},
        limit=40,
    )
    bcell_df.to_csv(sample_dir / "iedb_hp_bcell_sample.csv", index=False)
    tcell_df.to_csv(sample_dir / "iedb_hp_tcell_sample.csv", index=False)
    print(f"  IEDB B-cell sample: {len(bcell_df)} | T-cell sample: {len(tcell_df)}")
    print("Audit complete.")


if __name__ == "__main__":
    main()
