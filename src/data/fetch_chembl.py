"""Lightweight ChEMBL REST API client for H. pylori Urease & related targets.

Only queries metadata counts and small verified samples by default so bootstrap
runs remain fast and reproducible.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd
import requests

DEFAULT_BASE_URL = "https://www.ebi.ac.uk/chembl/api/data"
DEFAULT_TARGETS = [
    ("CHEMBL3885651", "H. pylori 26695 Urease subunit alpha/beta (PROTEIN COMPLEX — PRIMARY)"),
    ("CHEMBL5325", "H. pylori Urease (SINGLE PROTEIN — secondary/legacy)"),
    ("CHEMBL2364683", "Bacterial urease (PROTEIN COMPLEX)"),
    ("CHEMBL4161", "Jack bean Canavalia ensiformis Urease (cross-species ref ONLY)"),
    ("CHEMBL612600", "H. pylori (ORGANISM whole-cell MIC/IC50)"),
]
DEFAULT_TYPES = ["IC50", "Ki", "Kd", "EC50", "MIC", "Inhibition"]


class ChEMBLClient:
    """Minimal ChEMBL API wrapper with explicit timeouts and clean session reuse."""

    def __init__(self, base_url: str = DEFAULT_BASE_URL, timeout: int = 25) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "hpylori-baba-urease-ai4s/0.1"})

    def _get_json(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url}/{path.lstrip('/')}"
        resp = self.session.get(url, params=params, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()

    def search_targets(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        data = self._get_json("target/search.json", {"q": query, "limit": limit})
        return data.get("targets", [])

    def list_organism_targets(self, organism_icontains: str = "Helicobacter pylori", limit: int = 100) -> dict[str, Any]:
        data = self._get_json(
            "target.json",
            {"organism__icontains": organism_icontains, "limit": limit},
        )
        return {
            "total_count": data["page_meta"]["total_count"],
            "targets": [
                {
                    "target_chembl_id": t.get("target_chembl_id"),
                    "pref_name": t.get("pref_name"),
                    "target_type": t.get("target_type"),
                    "organism": t.get("organism"),
                }
                for t in data.get("targets", [])
            ],
        }

    def count_activities(self, target_chembl_id: str, standard_type: str | None = None) -> int:
        params: dict[str, Any] = {"target_chembl_id": target_chembl_id, "limit": 1}
        if standard_type:
            params["standard_type"] = standard_type
        data = self._get_json("activity.json", params)
        return int(data["page_meta"]["total_count"])

    def fetch_activities(
        self,
        target_chembl_id: str,
        standard_types: tuple[str, ...] = ("IC50", "Ki"),
        limit: int = 50,
        exact_only: bool = True,
        require_pchembl: bool = False,
    ) -> pd.DataFrame:
        """Fetch a bounded batch of bioactivity records and normalize key columns."""
        params: dict[str, Any] = {
            "target_chembl_id": target_chembl_id,
            "standard_type__in": ",".join(standard_types),
            "limit": min(limit, 1000),
        }
        if exact_only:
            params["standard_relation"] = "="
        if require_pchembl:
            params["pchembl_value__isnull"] = "false"

        rows: list[dict[str, Any]] = []
        offset = 0
        while len(rows) < limit:
            page_limit = min(100, limit - len(rows))
            params["limit"] = page_limit
            params["offset"] = offset
            data = self._get_json("activity.json", params)
            acts = data.get("activities", [])
            if not acts:
                break
            for a in acts:
                rows.append(
                    {
                        "activity_id": a.get("activity_id"),
                        "molecule_chembl_id": a.get("molecule_chembl_id"),
                        "canonical_smiles": a.get("canonical_smiles"),
                        "target_chembl_id": a.get("target_chembl_id"),
                        "target_organism": a.get("target_organism"),
                        "assay_chembl_id": a.get("assay_chembl_id"),
                        "assay_type": a.get("assay_type"),
                        "standard_type": a.get("standard_type"),
                        "standard_relation": a.get("standard_relation"),
                        "standard_value": a.get("standard_value"),
                        "standard_units": a.get("standard_units"),
                        "pchembl_value": a.get("pchembl_value"),
                        "document_chembl_id": a.get("document_chembl_id"),
                        "document_year": a.get("document_year"),
                    }
                )
            if not data.get("page_meta", {}).get("next"):
                break
            offset += len(acts)
        return pd.DataFrame(rows)

    def summarize_targets(
        self,
        targets: list[tuple[str, str]] = DEFAULT_TARGETS,
        activity_types: list[str] = DEFAULT_TYPES,
    ) -> dict[str, Any]:
        summary: dict[str, Any] = {"targets": {}}
        for tid, label in targets:
            counts = {"ALL": self.count_activities(tid)}
            for stype in activity_types:
                c = self.count_activities(tid, stype)
                if c > 0:
                    counts[stype] = c
            summary["targets"][tid] = {"label": label, "counts": counts}
        return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit ChEMBL H. pylori targets and fetch small sample CSV.")
    parser.add_argument("--out-meta", type=Path, default=Path("data/metadata/chembl_summary.json"))
    parser.add_argument("--out-sample", type=Path, default=Path("data/samples/chembl_hp_urease_sample.csv"))
    parser.add_argument("--target", type=str, default="CHEMBL3885651")
    parser.add_argument("--limit", type=int, default=120)
    args = parser.parse_args()

    client = ChEMBLClient()
    summary = client.summarize_targets()
    summary["organism_targets"] = client.list_organism_targets()
    args.out_meta.parent.mkdir(parents=True, exist_ok=True)
    args.out_meta.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    df = client.fetch_activities(args.target, standard_types=("IC50", "Ki"), limit=args.limit, exact_only=True)
    args.out_sample.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out_sample, index=False)
    print(f"Saved ChEMBL metadata -> {args.out_meta}")
    print(f"Saved {len(df)} sample rows ({args.target}) -> {args.out_sample}")


if __name__ == "__main__":
    main()
