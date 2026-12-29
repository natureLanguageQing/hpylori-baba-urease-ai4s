"""Lightweight RCSB PDB metadata client for H. pylori Urease and BabA structures."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd
import requests

SEARCH_URL = "https://search.rcsb.org/rcsbsearch/v2/query"
ENTRY_URL = "https://data.rcsb.org/rest/v1/core/entry"
NONPOLY_URL = "https://data.rcsb.org/rest/v1/core/nonpolymer_entity"


class RCSBPDBClient:
    """Query RCSB Search v2 and Core REST v1 for metadata without downloading large mmCIF/PDB files."""

    def __init__(self, timeout: int = 20) -> None:
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "hpylori-baba-urease-ai4s/0.1"})

    def search_entries(self, text_query: str, organism: str = "Helicobacter pylori", rows: int = 25) -> dict[str, Any]:
        payload = {
            "query": {
                "type": "group",
                "logical_operator": "and",
                "nodes": [
                    {
                        "type": "terminal",
                        "service": "full_text",
                        "parameters": {"value": text_query},
                    },
                    {
                        "type": "terminal",
                        "service": "text",
                        "parameters": {
                            "attribute": "rcsb_entity_source_organism.taxonomy_lineage.name",
                            "operator": "exact_match",
                            "value": organism,
                        },
                    },
                ],
            },
            "return_type": "entry",
            "request_options": {
                "paginate": {"start": 0, "rows": rows},
                "sort": [{"sort_by": "rcsb_entry_info.resolution_combined", "direction": "asc"}],
            },
        }
        resp = self.session.post(SEARCH_URL, json=payload, timeout=self.timeout)
        if resp.status_code == 204:
            return {"total_count": 0, "pdb_ids": []}
        resp.raise_for_status()
        data = resp.json()
        return {
            "total_count": data.get("total_count", 0),
            "pdb_ids": [item["identifier"] for item in data.get("result_set", [])],
        }

    def fetch_entry_metadata(self, pdb_id: str) -> dict[str, Any]:
        pdb_id = pdb_id.upper()
        resp = self.session.get(f"{ENTRY_URL}/{pdb_id}", timeout=self.timeout)
        resp.raise_for_status()
        d = resp.json()
        info = d.get("rcsb_entry_info", {})
        res_list = info.get("resolution_combined") or []
        nonpoly_ids = d.get("rcsb_entry_container_identifiers", {}).get("non_polymer_entity_ids") or []

        ligands: list[str] = []
        for eid in nonpoly_ids[:10]:
            try:
                lr = self.session.get(f"{NONPOLY_URL}/{pdb_id}/{eid}", timeout=self.timeout)
                if lr.status_code == 200:
                    ld = lr.json()
                    comp = ld.get("pdbx_entity_nonpoly", {})
                    cid = comp.get("comp_id", "")
                    name = comp.get("name", "")
                    ligands.append(f"{cid}:{name}")
            except Exception:
                continue

        return {
            "pdb_id": pdb_id,
            "title": (d.get("struct") or {}).get("title", ""),
            "method": info.get("experimental_method", ""),
            "resolution_A": res_list[0] if res_list else None,
            "release_date": (d.get("rcsb_accession_info") or {}).get("initial_release_date", "")[:10],
            "polymer_entity_count": info.get("polymer_entity_count"),
            "nonpolymer_entity_count": info.get("nonpolymer_entity_count"),
            "ligands": "; ".join(ligands),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit H. pylori Urease & BabA PDB entries (metadata only).")
    parser.add_argument("--out-meta", type=Path, default=Path("data/metadata/pdb_summary.json"))
    parser.add_argument("--out-csv", type=Path, default=Path("data/samples/pdb_representative_entries.csv"))
    args = parser.parse_args()

    client = RCSBPDBClient()
    urease = client.search_entries("urease", rows=50)
    baba = client.search_entries("BabA", rows=50)
    baba_alt = client.search_entries("blood group antigen-binding adhesin", rows=50)

    target_ids = ["6ZJA", "1E9Y", "1E9Z", "6QSU", "8HC1", "9S33", "4ZH0", "4ZH7", "5F7K", "5F7M", "5F7N", "8R4P", "7ZQT"]
    rows = [client.fetch_entry_metadata(pid) for pid in target_ids]
    df = pd.DataFrame(rows)

    summary = {
        "urease_search": urease,
        "baba_search": baba,
        "baba_full_name_search": baba_alt,
        "representative_count": len(rows),
    }
    args.out_meta.parent.mkdir(parents=True, exist_ok=True)
    args.out_meta.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    args.out_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out_csv, index=False)
    print(f"Saved PDB metadata -> {args.out_meta}")
    print(f"Saved representative PDB table ({len(df)} rows) -> {args.out_csv}")


if __name__ == "__main__":
    main()
