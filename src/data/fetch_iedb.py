"""Lightweight IEDB Query API (PostgREST) client for H. pylori B/T cell epitopes."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import pandas as pd
import requests

DEFAULT_BASE_URL = "https://query-api.iedb.org"
HP_TAXON_IRI = "NCBITaxon:210"


def _parse_total_from_content_range(header: str | None) -> int | None:
    if not header:
        return None
    m = re.search(r"/(\d+)$", header.strip())
    return int(m.group(1)) if m else None


class IEDBClient:
    """Queries query-api.iedb.org endpoints using PostgREST filters and exact counts."""

    def __init__(self, base_url: str = DEFAULT_BASE_URL, timeout: int = 25) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "hpylori-baba-urease-ai4s/0.1"})

    def count(self, endpoint: str, params: dict[str, Any]) -> int | None:
        q = dict(params)
        q["limit"] = 1
        q["select"] = "structure_id"
        try:
            resp = self.session.get(
                f"{self.base_url}/{endpoint.lstrip('/')}",
                params=q,
                headers={"Prefer": "count=exact"},
                timeout=self.timeout,
            )
            resp.raise_for_status()
            return _parse_total_from_content_range(resp.headers.get("Content-Range"))
        except Exception as exc:
            print(f"  [warn] IEDB count failed for {endpoint} {params}: {exc}")
            return None

    def fetch(self, endpoint: str, params: dict[str, Any], limit: int = 50) -> pd.DataFrame:
        q = dict(params)
        q["limit"] = min(limit, 500)
        resp = self.session.get(
            f"{self.base_url}/{endpoint.lstrip('/')}",
            params=q,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return pd.DataFrame(resp.json())

    def audit_hpylori(self) -> dict[str, Any]:
        """Collect exact epitope/assay record counts using fast indexed NCBITaxon IRIs."""
        exact_210 = {"source_organism_iri": f"eq.{HP_TAXON_IRI}"}
        summary: dict[str, Any] = {
            "taxon_210_exact": {},
            "major_strains_exact": {},
            "human_host_210": {},
            "assay_qualitative_210": {},
            "antigen_keywords_210": {},
            "antigen_total_210": self.count("antigen_search", {"source_organism_iri": f"eq.{HP_TAXON_IRI}"}),
        }
        # Note: antigen_search has parent_source_antigen_id instead of structure_id; fallback gracefully
        if summary["antigen_total_210"] is None:
            r = self.session.get(
                f"{self.base_url}/antigen_search",
                params={"source_organism_iri": f"eq.{HP_TAXON_IRI}", "limit": 1},
                headers={"Prefer": "count=exact"},
                timeout=self.timeout,
            )
            if r.ok:
                summary["antigen_total_210"] = _parse_total_from_content_range(r.headers.get("Content-Range"))

        for ep in ("epitope_search", "bcell_search", "tcell_search", "mhc_search"):
            summary["taxon_210_exact"][ep] = self.count(ep, exact_210)

        for label, iri in [
            ("H. pylori 26695 (NCBITaxon:85962)", "NCBITaxon:85962"),
            ("H. pylori J99 (NCBITaxon:85963)", "NCBITaxon:85963"),
            ("H. pylori P12 (NCBITaxon:570508)", "NCBITaxon:570508"),
        ]:
            summary["major_strains_exact"][label] = {
                "bcell": self.count("bcell_search", {"source_organism_iri": f"eq.{iri}"}),
                "tcell": self.count("tcell_search", {"source_organism_iri": f"eq.{iri}"}),
            }

        for ep in ("bcell_search", "tcell_search", "mhc_search"):
            summary["human_host_210"][ep] = self.count(
                ep, {**exact_210, "host_organism_iri": "eq.NCBITaxon:9606"}
            )

        for ep in ("bcell_search", "tcell_search"):
            summary["assay_qualitative_210"][ep] = {
                "positive": self.count(ep, {**exact_210, "qualitative_measure": "like.Positive*"}),
                "negative": self.count(ep, {**exact_210, "qualitative_measure": "eq.Negative"}),
            }

        for kw in ("urease", "BabA", "adhesin", "CagA", "VacA", "HpaA"):
            summary["antigen_keywords_210"][kw] = {
                "bcell_all": self.count(
                    "bcell_search",
                    {**exact_210, "parent_source_antigen_name": f"ilike.*{kw}*"},
                ),
                "bcell_positive": self.count(
                    "bcell_search",
                    {**exact_210, "parent_source_antigen_name": f"ilike.*{kw}*", "qualitative_measure": "like.Positive*"},
                ),
                "tcell_positive": self.count(
                    "tcell_search",
                    {**exact_210, "parent_source_antigen_name": f"ilike.*{kw}*", "qualitative_measure": "like.Positive*"},
                ),
            }
        return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit IEDB H. pylori epitope counts and fetch small samples.")
    parser.add_argument("--out-meta", type=Path, default=Path("data/metadata/iedb_summary.json"))
    parser.add_argument("--out-bcell", type=Path, default=Path("data/samples/iedb_hp_bcell_sample.csv"))
    parser.add_argument("--out-tcell", type=Path, default=Path("data/samples/iedb_hp_tcell_sample.csv"))
    parser.add_argument("--limit", type=int, default=40)
    args = parser.parse_args()

    client = IEDBClient()
    summary = client.audit_hpylori()
    args.out_meta.parent.mkdir(parents=True, exist_ok=True)
    args.out_meta.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    bcell_df = client.fetch(
        "bcell_search",
        {"source_organism_iri": f"eq.{HP_TAXON_IRI}", "qualitative_measure": "like.Positive*"},
        limit=args.limit,
    )
    tcell_df = client.fetch(
        "tcell_search",
        {"source_organism_iri": f"eq.{HP_TAXON_IRI}", "qualitative_measure": "like.Positive*"},
        limit=args.limit,
    )
    args.out_bcell.parent.mkdir(parents=True, exist_ok=True)
    bcell_df.to_csv(args.out_bcell, index=False)
    tcell_df.to_csv(args.out_tcell, index=False)
    print(f"Saved IEDB metadata -> {args.out_meta}")
    print(f"Saved B-cell ({len(bcell_df)}) and T-cell ({len(tcell_df)}) samples")


if __name__ == "__main__":
    main()
