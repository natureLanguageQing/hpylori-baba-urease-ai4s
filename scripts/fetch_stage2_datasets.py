#!/usr/bin/env python3
"""Stage-2 lightweight full-dataset curation:
1. Full H. pylori Urease ChEMBL dataset (CHEMBL3885651 + CHEMBL5325) + cross-species (CHEMBL4161) & MIC (CHEMBL612600) overlap.
2. Full IEDB H. pylori B-cell & T-cell records across NCBITaxon 210, 85962 (26695), 85963 (J99).
3. Lightweight PDB/mmCIF files for 9S33 (Urease), 4ZH7, 5F7K, 7ZQT, 8R4P (BabA).
4. UniProt H. pylori BabA (HopS) sequences for cross-strain conservation analysis.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import requests  # noqa: E402

from src.data.fetch_chembl import ChEMBLClient  # noqa: E402
from src.data.fetch_iedb import IEDBClient  # noqa: E402


def fetch_chembl_full(out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    hp_csv = out_dir / "chembl_hp_urease_full_raw.csv"
    jb_csv = out_dir / "chembl_jackbean_urease_ref_raw.csv"
    if hp_csv.exists() and jb_csv.exists():
        df_hp = pd.read_csv(hp_csv)
        df_jb = pd.read_csv(jb_csv)
        return {
            "CHEMBL3885651_exact_rows": int((df_hp["target_chembl_id"] == "CHEMBL3885651").sum()),
            "CHEMBL5325_exact_rows": int((df_hp["target_chembl_id"] == "CHEMBL5325").sum()),
            "combined_hp_raw_rows": len(df_hp),
            "CHEMBL4161_jackbean_ref_rows": len(df_jb),
            "cached": True,
        }
    client = ChEMBLClient(timeout=30)

    df_388 = client.fetch_activities("CHEMBL3885651", ("IC50", "Ki", "Kd"), limit=1000, exact_only=True)
    df_5325 = client.fetch_activities("CHEMBL5325", ("IC50", "Ki", "Kd"), limit=200, exact_only=True)
    df_hp = pd.concat([df_388, df_5325], ignore_index=True)
    df_hp.to_csv(hp_csv, index=False)

    # Also fetch Jack bean (CHEMBL4161) strictly in a separate file for cross-species comparison ONLY
    df_jb = client.fetch_activities("CHEMBL4161", ("IC50", "Ki", "Kd"), limit=600, exact_only=True)
    df_jb.to_csv(jb_csv, index=False)

    return {
        "CHEMBL3885651_exact_rows": len(df_388),
        "CHEMBL5325_exact_rows": len(df_5325),
        "combined_hp_raw_rows": len(df_hp),
        "CHEMBL4161_jackbean_ref_rows": len(df_jb),
    }


def fetch_iedb_full(out_dir: Path) -> dict:
    client = IEDBClient(timeout=30)
    out_dir.mkdir(parents=True, exist_ok=True)

    strains = [
        ("NCBITaxon:210", "H_pylori_species"),
        ("NCBITaxon:85962", "H_pylori_26695"),
        ("NCBITaxon:85963", "H_pylori_J99"),
    ]
    b_frames, t_frames = [], []
    counts = {}

    for iri, label in strains:
        for ep, id_col, bucket in [
            ("bcell_search", "bcell_id", b_frames),
            ("tcell_search", "tcell_id", t_frames),
        ]:
            # Fetch compact relevant columns using cursor pagination (id_col=gt.last_id)
            select_cols = (
                f"{id_col},structure_id,linear_sequence,linear_sequence_length,"
                "qualitative_measure,parent_source_antigen_name,parent_source_antigen_iri,"
                "source_organism_iri,source_organism_name,host_organism_iri,host_organism_name,"
                "mhc_class,mhc_allele_name,assay_names,pubmed_id,pdb_id"
            )
            last_id = 0
            ep_rows = []
            while True:
                q = {
                    "source_organism_iri": f"eq.{iri}",
                    id_col: f"gt.{last_id}",
                    "order": f"{id_col}.asc",
                    "select": select_cols,
                    "limit": 200,
                }
                r = client.session.get(f"{client.base_url}/{ep}", params=q, timeout=30)
                r.raise_for_status()
                batch = r.json()
                if not batch:
                    break
                ep_rows.extend(batch)
                last_id = batch[-1][id_col]
                if len(batch) < 200:
                    break
            if ep_rows:
                df_part = pd.DataFrame(ep_rows)
                df_part["query_taxon_iri"] = iri
                df_part["query_strain_label"] = label
                df_part["assay_category"] = "B-cell" if ep == "bcell_search" else "T-cell"
                bucket.append(df_part)
            counts[f"{label}_{ep}"] = len(ep_rows)

    df_b = pd.concat(b_frames, ignore_index=True) if b_frames else pd.DataFrame()
    df_t = pd.concat(t_frames, ignore_index=True) if t_frames else pd.DataFrame()
    df_b.to_csv(out_dir / "iedb_hp_bcell_full.csv", index=False)
    df_t.to_csv(out_dir / "iedb_hp_tcell_full.csv", index=False)
    counts["total_bcell_rows"] = len(df_b)
    counts["total_tcell_rows"] = len(df_t)
    return counts


def fetch_structures(out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": "hpylori-baba-urease-ai4s/0.2"})
    # Download compact PDB files (or mmCIF if PDB unavailable)
    pdb_ids = ["9S33", "4ZH7", "5F7K", "7ZQT", "8R4P"]
    info = {}
    for pid in pdb_ids:
        pdb_path = out_dir / f"{pid}.pdb"
        cif_path = out_dir / f"{pid}.cif"
        if pdb_path.exists() or cif_path.exists():
            p = pdb_path if pdb_path.exists() else cif_path
            info[pid] = {"file": p.name, "bytes": p.stat().st_size}
            continue
        r = session.get(f"https://files.rcsb.org/download/{pid}.pdb", timeout=30)
        if r.status_code == 200 and len(r.content) > 1000:
            pdb_path.write_bytes(r.content)
            info[pid] = {"file": pdb_path.name, "bytes": len(r.content)}
        else:
            rc = session.get(f"https://files.rcsb.org/download/{pid}.cif", timeout=30)
            rc.raise_for_status()
            cif_path.write_bytes(rc.content)
            info[pid] = {"file": cif_path.name, "bytes": len(rc.content)}
    return info


def fetch_uniprot_baba_sequences(out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": "hpylori-baba-urease-ai4s/0.2"})
    # Query UniProt REST API for Helicobacter pylori BabA (blood group antigen-binding adhesin) sequences
    url = "https://rest.uniprot.org/uniprotkb/search"
    params = {
        "query": '(organism_id:210) AND (gene:babA OR protein_name:"Blood group antigen-binding adhesin") AND length:[650 TO 800]',
        "format": "fasta",
        "size": 100,
    }
    r = session.get(url, params=params, timeout=30)
    r.raise_for_status()
    fasta_text = r.text
    fasta_path = out_dir / "uniprot_hp_baba_strains.fasta"
    fasta_path.write_text(fasta_text, encoding="utf-8")
    n_seqs = sum(1 for line in fasta_text.splitlines() if line.startswith(">"))
    return {"fasta_file": fasta_path.name, "n_sequences": n_seqs, "bytes": len(fasta_text.encode("utf-8"))}


def main() -> None:
    curated_dir = ROOT / "data" / "curated"
    struct_dir = ROOT / "data" / "structures"
    meta_dir = ROOT / "data" / "metadata"

    print("[1/4] Fetching full ChEMBL H. pylori Urease + Jack bean ref...")
    chembl_stats = fetch_chembl_full(curated_dir)
    print(" ", chembl_stats)

    print("[2/4] Fetching full IEDB H. pylori B/T-cell datasets (210 + 26695 + J99)...")
    iedb_stats = fetch_iedb_full(curated_dir)
    print(" ", iedb_stats)

    print("[3/4] Downloading 5 lightweight representative structures (9S33, 4ZH7, 5F7K, 7ZQT, 8R4P)...")
    struct_stats = fetch_structures(struct_dir)
    print(" ", struct_stats)

    print("[4/4] Fetching UniProt H. pylori BabA sequences across strains...")
    uniprot_stats = fetch_uniprot_baba_sequences(curated_dir)
    print(" ", uniprot_stats)

    summary = {
        "chembl": chembl_stats,
        "iedb": iedb_stats,
        "structures": struct_stats,
        "uniprot_baba": uniprot_stats,
    }
    (meta_dir / "stage2_fetch_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("Stage-2 data curation complete.")


if __name__ == "__main__":
    main()
