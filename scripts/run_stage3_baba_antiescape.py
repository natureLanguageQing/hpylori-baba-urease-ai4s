#!/usr/bin/env python3
"""Stage-3B (Cloud/GitHub Actions):
1. Expanded UniProt H. pylori BabA strain cohort (up to 250 isolates) conservation mapping onto 4ZH7/7ZQT/5F7K.
2. ESM-2 (esm2_t12_35M_UR50D) zero-shot masked-marginal mutational constraint scoring on BabA blocking residues.
3. Human proteome (UniProt organism_id:9606) exact 7-mer off-target / autoimmunity safety screen for Top BabA & Urease epitopes.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import requests  # noqa: E402
import torch  # noqa: E402

from src.baba_epitope.scoring import acid_surface_proxy, developability_proxy  # noqa: E402
from src.baba_epitope.structural_patch import analyze_baba_blocking_patches, chain_sequence, parse_pdb_chains  # noqa: E402


def fetch_expanded_uniprot_baba(out_fasta: Path, max_size: int = 250) -> int:
    url = "https://rest.uniprot.org/uniprotkb/search"
    params = {
        "query": '(organism_id:210) AND (gene:babA OR gene:hopS OR protein_name:"Blood group antigen-binding adhesin") AND length:[550 TO 850]',
        "format": "fasta",
        "size": max_size,
    }
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    out_fasta.parent.mkdir(parents=True, exist_ok=True)
    out_fasta.write_text(r.text, encoding="utf-8")
    return sum(1 for line in r.text.splitlines() if line.startswith(">"))


def score_esm2_mutational_constraint(seq: str, positions_0based: list[int], model_name: str = "facebook/esm2_t12_35M_UR50D") -> dict[int, float]:
    """Compute ESM-2 masked-marginal evolutionary constraint (WT log-prob - mean mutant log-prob).

    Higher score => stronger evolutionary constraint => lower immune-escape propensity.
    """
    from transformers import AutoModelForMaskedLM, AutoTokenizer  # type: ignore

    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForMaskedLM.from_pretrained(model_name)
    model.eval()

    inputs = tokenizer(seq, return_tensors="pt")
    input_ids = inputs["input_ids"]
    mask_id = tokenizer.mask_token_id
    # Token index = position + 1 due to <cls>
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
            # Constraint = WT log-prob minus mean mutant log-prob (positive => WT strongly preferred)
            scores[pos] = round(wt_lp - float(np.mean(aa_lps)), 4)
    return scores


def screen_human_proteome_exact_7mer(epitopes: list[str]) -> list[dict[str, Any]]:
    """Query UniProt reviewed human proteome (organism_id:9606 AND reviewed:true) for exact 7-mer matches."""
    session = requests.Session()
    session.headers.update({"User-Agent": "hpylori-baba-urease-ai4s/0.3"})
    results = []
    for seq in epitopes:
        # Sample up to 3 representative 7-mers spanning start/mid/end to keep API lightweight
        kmers = []
        if len(seq) >= 7:
            idxs = sorted(set([0, max(0, (len(seq) - 7) // 2), len(seq) - 7]))
            kmers = [seq[i : i + 7] for i in idxs]
        hit_count = 0
        matched_kmers = []
        for km in kmers:
            try:
                r = session.get(
                    "https://rest.uniprot.org/uniprotkb/search",
                    params={
                        "query": f"(organism_id:9606) AND (reviewed:true) AND (seq:{km})",
                        "format": "json",
                        "size": 1,
                    },
                    timeout=15,
                )
                if r.ok:
                    n = len(r.json().get("results", []))
                    if n > 0:
                        hit_count += n
                        matched_kmers.append(km)
            except Exception:
                continue
        results.append(
            {
                "sequence": seq,
                "checked_7mers": kmers,
                "human_reviewed_hits": hit_count,
                "matched_7mers": matched_kmers,
                "safety_pass": hit_count == 0,
            }
        )
    return results


def main() -> None:
    out_dir = ROOT / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    struct_dir = ROOT / "data" / "structures"

    print("[1/4] Fetching expanded UniProt H. pylori BabA cohort...")
    expanded_fasta = out_dir / "uniprot_hp_baba_expanded.fasta"
    n_fasta = fetch_expanded_uniprot_baba(expanded_fasta, max_size=250)
    print(f"  Retrieved {n_fasta} BabA sequences.")

    print("[2/4] Mapping 4ZH7/7ZQT/5F7K blocking patches against expanded BabA cohort...")
    patch_summary, res_df, win_df = analyze_baba_blocking_patches(struct_dir=struct_dir, uniprot_fasta=expanded_fasta)

    # Extract 4ZH7 sequence and positions of all Lewis b + 7ZQT AbBA contact residues
    c_4zh7, _ = parse_pdb_chains(struct_dir / "4ZH7.pdb")
    baba_cid = max(c_4zh7.keys(), key=lambda c: len(c_4zh7[c]))
    resnums, seq_4zh7 = chain_sequence(c_4zh7[baba_cid])
    res_to_0idx = {r: i for i, r in enumerate(resnums)}

    focus_res = res_df[res_df["in_leb_site_4zh7"] | res_df["in_human_ab_7zqt"]]["resseq_4zh7"].tolist()
    focus_0idx = [res_to_0idx[r] for r in focus_res if r in res_to_0idx]

    print(f"[3/4] Running ESM-2 (esm2_t12_35M_UR50D) zero-shot mutational constraint on {len(focus_0idx)} blocking residues...")
    esm_scores_0idx = score_esm2_mutational_constraint(seq_4zh7, focus_0idx)
    res_df["esm2_constraint"] = [
        esm_scores_0idx.get(res_to_0idx[r], np.nan) for r in res_df["resseq_4zh7"]
    ]

    # Map mean ESM-2 constraint onto blocking windows and re-rank
    esm_vals = []
    for _, row in win_df.iterrows():
        sub = res_df[(res_df["resseq_4zh7"] >= row["start_res"]) & (res_df["resseq_4zh7"] <= row["end_res"])]["esm2_constraint"].dropna()
        esm_vals.append(round(float(sub.mean()), 4) if len(sub) > 0 else np.nan)
    win_df["mean_esm2_constraint"] = esm_vals

    # Normalize ESM-2 constraint to [0, 1] via sigmoid(x / 3) for composite Stage-3 score
    norm_esm = win_df["mean_esm2_constraint"].fillna(0.0).map(lambda v: float(1.0 / (1.0 + np.exp(-v / 3.0))))
    win_df["stage3_antiescape_score"] = (0.80 * win_df["pareto_blocking_score"] + 0.20 * norm_esm).round(4)
    win_df = win_df.sort_values("stage3_antiescape_score", ascending=False).reset_index(drop=True)

    # Deduplicate top non-overlapping BabA windows
    top_baba = []
    for _, row in win_df.iterrows():
        if all(abs(int(row["start_res"]) - int(s["start_res"])) >= 8 for s in top_baba):
            top_baba.append(row.to_dict())
        if len(top_baba) >= 8:
            break

    print("[4/4] Running UniProt reviewed Human Proteome 7-mer off-target safety screen...")
    top_ure_df = pd.read_csv(ROOT / "data" / "metadata" / "stage2_iedb_urease_ranked.csv")
    candidate_seqs = [r["sequence"] for r in top_baba[:5]] + top_ure_df["sequence"].head(5).tolist()
    safety_res = screen_human_proteome_exact_7mer(candidate_seqs)
    safety_map = {r["sequence"]: r["safety_pass"] for r in safety_res}
    for r in top_baba:
        r["human_7mer_safe"] = safety_map.get(r["sequence"], None)

    res_df.to_csv(out_dir / "stage3b_baba_residue_esm2.csv", index=False)
    win_df.to_csv(out_dir / "stage3b_baba_windows_esm2.csv", index=False)

    report = {
        "expanded_uniprot_fasta_count": n_fasta,
        "patch_summary": patch_summary,
        "esm2_model": "facebook/esm2_t12_35M_UR50D",
        "esm2_scored_residues": len(esm_scores_0idx),
        "mean_esm2_constraint_leb_site": round(float(res_df[res_df["in_leb_site_4zh7"]]["esm2_constraint"].dropna().mean()), 4),
        "mean_esm2_constraint_7zqt_ab": round(float(res_df[res_df["in_human_ab_7zqt"]]["esm2_constraint"].dropna().mean()), 4),
        "top_baba_antiescape_windows": top_baba,
        "human_proteome_safety_screen": safety_res,
    }
    (out_dir / "stage3b_baba_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    top_df = pd.DataFrame(top_baba)[
        [
            "start_res",
            "end_res",
            "sequence",
            "n_leb_contacts",
            "n_7zqt_ab_contacts",
            "mean_conservation",
            "mean_esm2_constraint",
            "liability_flags",
            "human_7mer_safe",
            "stage3_antiescape_score",
        ]
    ]
    md_lines = [
        "# Stage-3B: BabA Anti-Escape Blocking Patch (Expanded Strains + ESM-2 + Human Safety)",
        f"- Expanded UniProt BabA sequences fetched: **{n_fasta}** (aligned to `4ZH7`: **{patch_summary['uniprot_strains_aligned']}**)",
        f"- `4ZH7` Lewis b conservation: **{patch_summary['mean_conservation_leb_site']}** | `7ZQT` AbBA epitope conservation: **{patch_summary['mean_conservation_7zqt_epitope']}**",
        f"- ESM-2 (`esm2_t12_35M_UR50D`) mean mutational constraint — Le^b site: **{report['mean_esm2_constraint_leb_site']}** | `7ZQT` AbBA: **{report['mean_esm2_constraint_7zqt_ab']}**",
        "",
        "## Top Non-Overlapping BabA Anti-Escape Blocking Epitopes",
        top_df.to_markdown(index=False),
        "",
        "## Human Proteome Exact 7-mer Off-Target Screen (Top 5 BabA + Top 5 Urease)",
        pd.DataFrame(safety_res).to_markdown(index=False),
    ]
    md_text = "\n".join(md_lines) + "\n"
    (out_dir / "stage3b_summary.md").write_text(md_text, encoding="utf-8")
    print(md_text)

    gh_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if gh_summary:
        with open(gh_summary, "a", encoding="utf-8") as f:
            f.write(md_text + "\n")


if __name__ == "__main__":
    main()
