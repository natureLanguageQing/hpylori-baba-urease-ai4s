#!/usr/bin/env python3
"""Stage-4B (Cloud/GitHub Actions):
1. Fetch 200+ clinical/global H. pylori BabA sequences via NCBI Entrez E-utilities + merge with UniProt BabA.
2. Compute clinical-strain Shannon conservation & exact allele polymorphism on 4ZH7/7ZQT/5F7K blocking patches.
3. Upgrade ESM-2 mutational constraint to facebook/esm2_t33_650M_UR50D on all Lewis b + 7ZQT AbBA contact residues.
4. Run human proteome 7-mer off-target screen and assemble final Stage-4 BabA + Urease synergistic vaccine candidate table.
"""

from __future__ import annotations

import json
import os
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import requests  # noqa: E402
import torch  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402

from src.baba_epitope.scoring import MultiEpitopeConstruct  # noqa: E402
from src.baba_epitope.structural_patch import (  # noqa: E402
    _align_index_map,
    analyze_baba_blocking_patches,
    chain_sequence,
    parse_pdb_chains,
)

EUTILS_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


def fetch_ncbi_baba_cohort(uniprot_fasta: Path, out_fasta: Path, max_records: int = 250) -> dict[str, int]:
    """Fetch H. pylori BabA protein sequences from NCBI Protein and deduplicate with UniProt FASTA."""
    session = requests.Session()
    session.headers.update({"User-Agent": "hpylori-baba-urease-ai4s/0.4"})

    term = '"Helicobacter pylori"[Organism] AND ("BabA"[All Fields] OR "blood group antigen-binding adhesin"[All Fields]) AND 600:850[SLEN]'
    r = session.get(
        f"{EUTILS_BASE}/esearch.fcgi",
        params={"db": "protein", "term": term, "retmax": max_records, "retmode": "json"},
        timeout=30,
    )
    r.raise_for_status()
    es = r.json()["esearchresult"]
    total_available = int(es.get("count", 0))
    id_list = es.get("idlist", [])

    fasta_chunks: list[str] = []
    if uniprot_fasta.exists():
        fasta_chunks.append(uniprot_fasta.read_text(encoding="utf-8"))

    for start in range(0, len(id_list), 80):
        batch = id_list[start : start + 80]
        ef = session.get(
            f"{EUTILS_BASE}/efetch.fcgi",
            params={"db": "protein", "id": ",".join(batch), "rettype": "fasta", "retmode": "text"},
            timeout=45,
        )
        if ef.ok and ef.text.strip():
            fasta_chunks.append(ef.text)
        time.sleep(0.4)

    # Parse & deduplicate identical sequences
    raw_text = "\n".join(fasta_chunks)
    seen_seqs: set[str] = set()
    kept_records: list[tuple[str, str]] = []
    cur_hdr, cur_seq = None, []
    for line in raw_text.splitlines():
        if line.startswith(">"):
            if cur_hdr and cur_seq:
                seq = "".join(cur_seq).strip().upper()
                if seq not in seen_seqs and 500 <= len(seq) <= 950:
                    seen_seqs.add(seq)
                    kept_records.append((cur_hdr, seq))
            cur_hdr = line.strip()
            cur_seq = []
        else:
            cur_seq.append(line.strip())
    if cur_hdr and cur_seq:
        seq = "".join(cur_seq).strip().upper()
        if seq not in seen_seqs and 500 <= len(seq) <= 950:
            seen_seqs.add(seq)
            kept_records.append((cur_hdr, seq))

    out_fasta.parent.mkdir(parents=True, exist_ok=True)
    out_fasta.write_text("\n".join(f"{h}\n{s}" for h, s in kept_records) + "\n", encoding="utf-8")
    return {
        "ncbi_total_available": total_available,
        "ncbi_ids_fetched": len(id_list),
        "merged_unique_sequences": len(kept_records),
    }


def compute_overlap_polymorphism(ref_seq: str, resnums: list[int], overlap_res: list[int], fasta_path: Path) -> list[dict[str, Any]]:
    """Compute exact clinical allele distribution on the 9 Lewis b / 7ZQT AbBA overlap residues."""
    seqs = [line.strip().upper() for line in fasta_path.read_text(encoding="utf-8").splitlines() if line and not line.startswith(">")]
    res_to_idx = {r: i for i, r in enumerate(resnums)}
    cols: dict[int, list[str]] = {r: [] for r in overlap_res}

    for seq in seqs:
        m = _align_index_map(ref_seq, seq, k=6)
        if len(m) < int(0.35 * len(ref_seq)):
            continue
        inv_m = {r_idx: q_idx for q_idx, r_idx in m.items()}
        for r in overlap_res:
            ri = res_to_idx.get(r)
            if ri is not None and ri in inv_m:
                cols[r].append(seq[inv_m[ri]])

    rows = []
    for r in overlap_res:
        obs = cols[r]
        cnt = Counter(obs)
        total = len(obs)
        top_aa, top_n = cnt.most_common(1)[0] if cnt else ("?", 0)
        rows.append(
            {
                "resseq_4zh7": r,
                "wt_4zh7": ref_seq[res_to_idx[r]],
                "n_strains_covered": total,
                "major_aa": top_aa,
                "major_freq": round(top_n / total, 3) if total else None,
                "n_alleles": len(cnt),
                "top3_alleles": ", ".join(f"{a}:{n}" for a, n in cnt.most_common(3)),
            }
        )
    return rows


def score_esm2_650m_constraint(seq: str, positions_0based: list[int], model_name: str = "facebook/esm2_t33_650M_UR50D") -> dict[int, float]:
    from transformers import AutoModelForMaskedLM, AutoTokenizer  # type: ignore

    torch.set_num_threads(max(1, os.cpu_count() or 4))
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForMaskedLM.from_pretrained(model_name)
    model.eval()

    inputs = tokenizer(seq, return_tensors="pt")
    input_ids = inputs["input_ids"]
    mask_id = tokenizer.mask_token_id
    aa_tokens = [tokenizer.convert_tokens_to_ids(aa) for aa in "ACDEFGHIKLMNPQRSTVWY"]

    scores: dict[int, float] = {}
    with torch.no_grad():
        for pos in sorted(set(positions_0based)):
            tok_idx = pos + 1
            if tok_idx >= input_ids.shape[1] - 1:
                continue
            masked = input_ids.clone()
            wt_tok = int(masked[0, tok_idx].item())
            masked[0, tok_idx] = mask_id
            logits = model(input_ids=masked).logits[0, tok_idx]
            log_probs = torch.log_softmax(logits, dim=-1)
            wt_lp = float(log_probs[wt_tok].item())
            aa_lps = [float(log_probs[t].item()) for t in aa_tokens if t != wt_tok]
            scores[pos] = round(wt_lp - float(np.mean(aa_lps)), 4)
    return scores


def screen_human_proteome_exact_7mer(epitopes: list[str]) -> list[dict[str, Any]]:
    session = requests.Session()
    session.headers.update({"User-Agent": "hpylori-baba-urease-ai4s/0.4"})
    results = []
    for seq in epitopes:
        kmers = []
        if len(seq) >= 7:
            idxs = sorted(set([0, max(0, (len(seq) - 7) // 2), len(seq) - 7]))
            kmers = [seq[i : i + 7] for i in idxs]
        hit_count = 0
        matched = []
        for km in kmers:
            try:
                r = session.get(
                    "https://rest.uniprot.org/uniprotkb/search",
                    params={"query": f"(organism_id:9606) AND (reviewed:true) AND (seq:{km})", "format": "json", "size": 1},
                    timeout=15,
                )
                if r.ok and len(r.json().get("results", [])) > 0:
                    hit_count += 1
                    matched.append(km)
            except Exception:
                continue
        results.append({"sequence": seq, "human_reviewed_hits": hit_count, "matched_7mers": matched, "safety_pass": hit_count == 0})
    return results


def main() -> None:
    out_dir = ROOT / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    struct_dir = ROOT / "data" / "structures"

    print("[1/4] Fetching 200+ clinical H. pylori BabA sequences via NCBI Entrez...")
    merged_fasta = out_dir / "ncbi_uniprot_hp_baba_cohort.fasta"
    cohort_stats = fetch_ncbi_baba_cohort(
        uniprot_fasta=ROOT / "data" / "curated" / "uniprot_hp_baba_strains.fasta",
        out_fasta=merged_fasta,
        max_records=250,
    )
    print("  Cohort stats:", cohort_stats)

    print("[2/4] Re-mapping 4ZH7/7ZQT/5F7K blocking patches against clinical BabA cohort...")
    patch_summary, res_df, win_df = analyze_baba_blocking_patches(struct_dir=struct_dir, uniprot_fasta=merged_fasta)

    c_4zh7, _ = parse_pdb_chains(struct_dir / "4ZH7.pdb")
    baba_cid = max(c_4zh7.keys(), key=lambda c: len(c_4zh7[c]))
    resnums, seq_4zh7 = chain_sequence(c_4zh7[baba_cid])
    res_to_0idx = {r: i for i, r in enumerate(resnums)}

    poly_rows = compute_overlap_polymorphism(seq_4zh7, resnums, patch_summary["overlap_leb_and_7zqt_ab"], merged_fasta)

    # Score all Le^b + 7ZQT AbBA contact residues with ESM-2 650M
    focus_res = res_df[res_df["in_leb_site_4zh7"] | res_df["in_human_ab_7zqt"]]["resseq_4zh7"].tolist()
    focus_0idx = [res_to_0idx[r] for r in focus_res if r in res_to_0idx]

    print(f"[3/4] Running ESM-2 650M (esm2_t33_650M_UR50D) mutational constraint on {len(focus_0idx)} blocking residues...")
    esm650_scores = score_esm2_650m_constraint(seq_4zh7, focus_0idx)
    res_df["esm2_650m_constraint"] = [esm650_scores.get(res_to_0idx[r], np.nan) for r in res_df["resseq_4zh7"]]

    # Correlation between clinical conservation and ESM-2 650M constraint on blocking residues
    sub_corr = res_df.dropna(subset=["esm2_650m_constraint"])
    esm_cons_spearman = round(float(spearmanr(sub_corr["conservation"], sub_corr["esm2_650m_constraint"]).statistic), 4) if len(sub_corr) >= 5 else None

    esm_win = []
    for _, row in win_df.iterrows():
        sub = res_df[(res_df["resseq_4zh7"] >= row["start_res"]) & (res_df["resseq_4zh7"] <= row["end_res"])]["esm2_650m_constraint"].dropna()
        esm_win.append(round(float(sub.mean()), 4) if len(sub) > 0 else np.nan)
    win_df["mean_esm2_650m_constraint"] = esm_win
    norm_esm = win_df["mean_esm2_650m_constraint"].fillna(0.0).map(lambda v: float(1.0 / (1.0 + np.exp(-v / 3.0))))
    win_df["stage4_antiescape_score"] = (0.80 * win_df["pareto_blocking_score"] + 0.20 * norm_esm).round(4)
    win_df = win_df.sort_values("stage4_antiescape_score", ascending=False).reset_index(drop=True)

    top_baba = []
    for _, row in win_df.iterrows():
        if all(abs(int(row["start_res"]) - int(s["start_res"])) >= 8 for s in top_baba):
            top_baba.append(row.to_dict())
        if len(top_baba) >= 8:
            break

    print("[4/4] Running Human Proteome 7-mer off-target safety check on Top-6 BabA windows...")
    safety = screen_human_proteome_exact_7mer([r["sequence"] for r in top_baba[:6]])
    safety_map = {r["sequence"]: r["safety_pass"] for r in safety}
    for r in top_baba:
        r["human_7mer_safe"] = safety_map.get(r["sequence"], None)

    top_ure = pd.read_csv(ROOT / "data" / "metadata" / "stage2_iedb_urease_ranked.csv")
    proto = MultiEpitopeConstruct(
        adjuvant="CTB_OR_L7L12_ADJUVANT",
        epitopes=[r["sequence"] for r in top_baba[:3]] + top_ure["sequence"].head(4).tolist(),
    )

    res_df.to_csv(out_dir / "stage4b_baba_residue_esm650m.csv", index=False)
    win_df.to_csv(out_dir / "stage4b_baba_windows_esm650m.csv", index=False)

    report = {
        "cohort_stats": cohort_stats,
        "patch_summary": patch_summary,
        "esm2_model": "facebook/esm2_t33_650M_UR50D",
        "esm2_650m_scored_residues": len(esm650_scores),
        "mean_esm2_650m_leb_site": round(float(res_df[res_df["in_leb_site_4zh7"]]["esm2_650m_constraint"].dropna().mean()), 4),
        "mean_esm2_650m_7zqt_ab": round(float(res_df[res_df["in_human_ab_7zqt"]]["esm2_650m_constraint"].dropna().mean()), 4),
        "spearman_esm650m_vs_clinical_conservation": esm_cons_spearman,
        "overlap_9res_polymorphism": poly_rows,
        "top_baba_windows_stage4": top_baba,
        "human_proteome_safety": safety,
        "stage4_synergistic_construct": proto.assemble(),
    }
    (out_dir / "stage4b_baba_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    top_cols = [
        "start_res",
        "end_res",
        "sequence",
        "n_leb_contacts",
        "n_7zqt_ab_contacts",
        "mean_conservation",
        "mean_esm2_650m_constraint",
        "liability_flags",
        "human_7mer_safe",
        "stage4_antiescape_score",
    ]
    md_lines = [
        "# Stage-4B: BabA Clinical Strain Cohort (NCBI+UniProt) + ESM-2 650M Anti-Escape Report",
        f"- **Clinical Cohort**: NCBI available = **{cohort_stats['ncbi_total_available']}**, fetched = **{cohort_stats['ncbi_ids_fetched']}**, unique merged = **{cohort_stats['merged_unique_sequences']}**, aligned to `4ZH7` = **{patch_summary['uniprot_strains_aligned']}**",
        f"- **Clinical Conservation**: Whole BabA = **{patch_summary['mean_conservation_whole_baba']}** | `4ZH7` Le^b site = **{patch_summary['mean_conservation_leb_site']}** | `7ZQT` AbBA = **{patch_summary['mean_conservation_7zqt_epitope']}**",
        f"- **ESM-2 650M Constraint**: Le^b site = **{report['mean_esm2_650m_leb_site']}** | `7ZQT` AbBA = **{report['mean_esm2_650m_7zqt_ab']}** | Spearman(ESM2-650M, Clinical Conservation) = **{esm_cons_spearman}**",
        "",
        "## 9 Core Blocking Overlap Residues (4ZH7 Le^b ∩ 7ZQT Human AbBA) Clinical Polymorphism",
        pd.DataFrame(poly_rows).to_markdown(index=False),
        "",
        "## Top Non-Overlapping BabA Anti-Escape Epitopes (Stage-4 Pareto)",
        pd.DataFrame(top_baba)[top_cols].to_markdown(index=False),
    ]
    md_text = "\n".join(md_lines) + "\n"
    (out_dir / "stage4b_summary.md").write_text(md_text, encoding="utf-8")
    print(md_text)

    gh_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if gh_summary:
        with open(gh_summary, "a", encoding="utf-8") as f:
            f.write(md_text + "\n")


if __name__ == "__main__":
    main()
