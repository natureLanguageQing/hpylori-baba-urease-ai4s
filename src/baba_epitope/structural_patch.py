"""BabA structural blocking-patch mapper (7ZQT / 5F7K / 4ZH7 / 8R4P) + UniProt cross-strain conservation."""

from __future__ import annotations

import math
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .scoring import acid_surface_proxy, developability_proxy

AA3_TO_1 = {
    "ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C",
    "GLN": "Q", "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I",
    "LEU": "L", "LYS": "K", "MET": "M", "PHE": "F", "PRO": "P",
    "SER": "S", "THR": "T", "TRP": "W", "TYR": "Y", "VAL": "V",
    "MSE": "M",
}
GLYCAN_RESNAMES = {"FUC", "GAL", "GLC", "BGC", "NAG", "NDG", "A2G", "NGA", "SIA", "MAN"}


def parse_pdb_chains(pdb_path: Path) -> tuple[dict[str, dict[int, tuple[str, list[np.ndarray]]]], list[tuple[str, str, int, np.ndarray]]]:
    """Parse protein chains (chain -> {resseq: (aa1, [coords])}) and glycan HETATM heavy atoms."""
    chains: dict[str, dict[int, tuple[str, list[np.ndarray]]]] = {}
    glycan_atoms: list[tuple[str, str, int, np.ndarray]] = []

    with pdb_path.open("r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            rec = line[:6].strip()
            if rec not in ("ATOM", "HETATM"):
                continue
            atom_name = line[12:16].strip()
            resname = line[17:20].strip()
            chain = line[21].strip() or "_"
            try:
                resseq = int(line[22:26].strip())
            except ValueError:
                continue
            x = float(line[30:38])
            y = float(line[38:46])
            z = float(line[46:54])
            elem = (line[76:78].strip() or atom_name[0]).upper()
            if elem == "H":
                continue
            coord = np.array([x, y, z], dtype=np.float32)

            if rec == "ATOM" and resname in AA3_TO_1:
                aa1 = AA3_TO_1[resname]
                chains.setdefault(chain, {})
                if resseq not in chains[chain]:
                    chains[chain][resseq] = (aa1, [])
                chains[chain][resseq][1].append(coord)
            elif resname in GLYCAN_RESNAMES:
                glycan_atoms.append((chain, resname, resseq, coord))
    return chains, glycan_atoms


def chain_sequence(chain_dict: dict[int, tuple[str, list[np.ndarray]]]) -> tuple[list[int], str]:
    resnums = sorted(chain_dict.keys())
    seq = "".join(chain_dict[r][0] for r in resnums)
    return resnums, seq


def find_interface_residues(
    antigen_chain: dict[int, tuple[str, list[np.ndarray]]],
    partner_coords: np.ndarray,
    cutoff_A: float = 4.5,
) -> list[int]:
    """Return sorted antigen residue numbers with any heavy atom within cutoff_A of partner_coords."""
    if len(partner_coords) == 0:
        return []
    hits = []
    for resseq, (_, coords) in sorted(antigen_chain.items()):
        c_arr = np.vstack(coords)
        d = np.linalg.norm(c_arr[:, None, :] - partner_coords[None, :, :], axis=-1)
        if float(np.min(d)) <= cutoff_A:
            hits.append(resseq)
    return hits


def _select_baba_chain(chains: dict[str, dict[int, tuple[str, list[np.ndarray]]]]) -> str:
    """BabA extracellular domain is the longest chain (~400-500 aa) in 4ZH7/5F7K/7ZQT/8R4P."""
    return max(chains.keys(), key=lambda c: len(chains[c]))


def _align_index_map(ref_seq: str, query_seq: str, k: int = 6) -> dict[int, int]:
    """Map query_seq 0-based index -> ref_seq 0-based index via exact k-mer anchoring + local interpolation."""
    ref_kmers: dict[str, list[int]] = {}
    for i in range(len(ref_seq) - k + 1):
        ref_kmers.setdefault(ref_seq[i : i + k], []).append(i)

    anchors: list[tuple[int, int]] = []
    for j in range(len(query_seq) - k + 1):
        sub = query_seq[j : j + k]
        if sub in ref_kmers and len(ref_kmers[sub]) == 1:
            anchors.append((j, ref_kmers[sub][0]))

    # Keep monotonic anchors (longest consistent chain using offset median filter)
    if not anchors:
        return {}
    offsets = [r - q for q, r in anchors]
    med_off = int(np.median(offsets))
    mapping: dict[int, int] = {}
    for q, r in anchors:
        if abs((r - q) - med_off) <= 25:
            for d in range(k):
                if q + d < len(query_seq) and r + d < len(ref_seq):
                    mapping[q + d] = r + d

    # Fill small gaps between consecutive mapped anchors
    mapped_q = sorted(mapping.keys())
    for idx in range(len(mapped_q) - 1):
        q1, q2 = mapped_q[idx], mapped_q[idx + 1]
        r1, r2 = mapping[q1], mapping[q2]
        if 1 < (q2 - q1) <= 12 and (q2 - q1) == (r2 - r1):
            for step in range(1, q2 - q1):
                mapping[q1 + step] = r1 + step
    return mapping


def compute_uniprot_conservation(ref_seq: str, fasta_path: Path, k: int = 6) -> tuple[np.ndarray, int]:
    """Align UniProt BabA strain sequences onto ref_seq via k-mer anchoring and compute 1 - H/log2(20)."""
    seqs: list[str] = []
    cur: list[str] = []
    for line in fasta_path.read_text(encoding="utf-8").splitlines():
        if line.startswith(">"):
            if cur:
                seqs.append("".join(cur).strip().upper())
                cur = []
        else:
            cur.append(line.strip())
    if cur:
        seqs.append("".join(cur).strip().upper())

    # Deduplicate identical sequences
    unique_seqs = list(dict.fromkeys(seqs))
    cols: list[list[str]] = [[] for _ in range(len(ref_seq))]
    n_aligned = 0

    for seq in unique_seqs:
        m = _align_index_map(ref_seq, seq, k=k)
        if len(m) >= int(0.35 * len(ref_seq)):
            n_aligned += 1
            for q_idx, r_idx in m.items():
                cols[r_idx].append(seq[q_idx])

    cons = np.full(len(ref_seq), 0.5, dtype=np.float32)
    log20 = math.log2(20.0)
    for i, col in enumerate(cols):
        if len(col) < 3:
            continue
        counts = Counter(col)
        total = len(col)
        ent = -sum((c / total) * math.log2(c / total) for c in counts.values() if c > 0)
        cons[i] = float(max(0.0, min(1.0, 1.0 - ent / log20)))
    return cons, n_aligned


def analyze_baba_blocking_patches(
    struct_dir: Path,
    uniprot_fasta: Path,
    cutoff_A: float = 4.5,
    window_size: int = 15,
) -> tuple[dict[str, Any], pd.DataFrame, pd.DataFrame]:
    """Map 4ZH7 (Le^b), 5F7K (Nb-ER19), and 7ZQT (human neutralizing Ab) onto 4ZH7 reference frame."""
    c_4zh7, g_4zh7 = parse_pdb_chains(struct_dir / "4ZH7.pdb")
    c_5f7k, _ = parse_pdb_chains(struct_dir / "5F7K.pdb")
    c_7zqt, _ = parse_pdb_chains(struct_dir / "7ZQT.pdb")

    baba_4zh7_id = _select_baba_chain(c_4zh7)
    baba_5f7k_id = _select_baba_chain(c_5f7k)
    baba_7zqt_id = _select_baba_chain(c_7zqt)

    res_4zh7, seq_4zh7 = chain_sequence(c_4zh7[baba_4zh7_id])
    res_5f7k, seq_5f7k = chain_sequence(c_5f7k[baba_5f7k_id])
    res_7zqt, seq_7zqt = chain_sequence(c_7zqt[baba_7zqt_id])

    # 1. 4ZH7 Lewis b glycan contacts
    gly_coords = np.vstack([a[3] for a in g_4zh7]) if g_4zh7 else np.zeros((0, 3), dtype=np.float32)
    leb_res_4zh7 = set(find_interface_residues(c_4zh7[baba_4zh7_id], gly_coords, cutoff_A=cutoff_A))

    # 2. 5F7K Nb-ER19 contacts (all non-BabA protein chains)
    nb_coords = np.vstack(
        [pt for cid, ch in c_5f7k.items() if cid != baba_5f7k_id for _, coords in ch.values() for pt in coords]
    )
    nb_res_5f7k = set(find_interface_residues(c_5f7k[baba_5f7k_id], nb_coords, cutoff_A=cutoff_A))

    # 3. 7ZQT neutralizing human IgG AbBA contacts ONLY (chains C/D/G/H; exclude chaperone NB19 chains B/F!)
    human_ab_chains = [cid for cid in ("C", "D", "G", "H") if cid in c_7zqt]
    if not human_ab_chains:
        human_ab_chains = [cid for cid in c_7zqt if cid != baba_7zqt_id]
    ab_coords = np.vstack(
        [pt for cid in human_ab_chains for _, coords in c_7zqt[cid].values() for pt in coords]
    )
    ab_res_7zqt = set(find_interface_residues(c_7zqt[baba_7zqt_id], ab_coords, cutoff_A=cutoff_A))

    # Map 5F7K and 7ZQT interface residues onto 4ZH7 index frame
    map_5f7k = _align_index_map(seq_4zh7, seq_5f7k, k=6)
    map_7zqt = _align_index_map(seq_4zh7, seq_7zqt, k=6)

    idx_4zh7_to_res = {i: r for i, r in enumerate(res_4zh7)}
    res_to_idx_5f7k = {r: i for i, r in enumerate(res_5f7k)}
    res_to_idx_7zqt = {r: i for i, r in enumerate(res_7zqt)}

    nb_mapped_4zh7 = {idx_4zh7_to_res[map_5f7k[res_to_idx_5f7k[r]]] for r in nb_res_5f7k if res_to_idx_5f7k.get(r) in map_5f7k}
    ab_mapped_4zh7 = {idx_4zh7_to_res[map_7zqt[res_to_idx_7zqt[r]]] for r in ab_res_7zqt if res_to_idx_7zqt.get(r) in map_7zqt}

    # Cross-strain conservation from UniProt BabA FASTA
    cons_arr, n_aligned_strains = compute_uniprot_conservation(seq_4zh7, uniprot_fasta, k=6)

    per_res_rows = []
    for i, rnum in enumerate(res_4zh7):
        in_leb = rnum in leb_res_4zh7
        in_ab = rnum in ab_mapped_4zh7
        in_nb = rnum in nb_mapped_4zh7
        per_res_rows.append(
            {
                "resseq_4zh7": rnum,
                "aa": seq_4zh7[i],
                "in_leb_site_4zh7": in_leb,
                "in_human_ab_7zqt": in_ab,
                "in_nb_er19_5f7k": in_nb,
                "overlap_leb_and_ab": in_leb and in_ab,
                "conservation": round(float(cons_arr[i]), 4),
            }
        )
    res_df = pd.DataFrame(per_res_rows)

    # Sliding-window candidate BabA anti-escape blocking epitopes
    win_rows = []
    for start in range(0, len(res_4zh7) - window_size + 1):
        sub = res_df.iloc[start : start + window_size]
        n_leb = int(sub["in_leb_site_4zh7"].sum())
        n_ab = int(sub["in_human_ab_7zqt"].sum())
        n_nb = int(sub["in_nb_er19_5f7k"].sum())
        # Prioritize true functional blocking (Lewis b + human neutralizing IgG AbBA),
        # treating distal chaperone Nb-ER19 (5F7K) as auxiliary structural reference only.
        if n_leb + n_ab == 0:
            continue
        seq = "".join(sub["aa"].tolist())
        mean_cons = float(sub["conservation"].mean())
        acid_score, gravy, dq = acid_surface_proxy(seq)
        dev_score, flags = developability_proxy(seq)
        blocking_density = min(1.0, (1.8 * n_leb + 2.0 * n_ab) / window_size)
        pareto_score = round(0.45 * blocking_density + 0.30 * mean_cons + 0.125 * acid_score + 0.125 * dev_score, 4)
        win_rows.append(
            {
                "start_res": int(sub["resseq_4zh7"].iloc[0]),
                "end_res": int(sub["resseq_4zh7"].iloc[-1]),
                "sequence": seq,
                "n_leb_contacts": n_leb,
                "n_7zqt_ab_contacts": n_ab,
                "n_5f7k_nb_contacts": n_nb,
                "mean_conservation": round(mean_cons, 4),
                "gravy": gravy,
                "charge_shift_pH2_to_pH7": dq,
                "liability_flags": ",".join(flags) if flags else "none",
                "pareto_blocking_score": pareto_score,
            }
        )
    win_df = pd.DataFrame(win_rows).sort_values("pareto_blocking_score", ascending=False).reset_index(drop=True)

    summary = {
        "reference_frame": f"4ZH7 chain {baba_4zh7_id} ({len(res_4zh7)} aa)",
        "uniprot_strains_aligned": n_aligned_strains,
        "n_4zh7_leb_contact_residues": len(leb_res_4zh7),
        "n_7zqt_human_ab_contact_residues_raw": len(ab_res_7zqt),
        "n_7zqt_mapped_to_4zh7": len(ab_mapped_4zh7),
        "n_5f7k_nb_contact_residues_raw": len(nb_res_5f7k),
        "n_5f7k_mapped_to_4zh7": len(nb_mapped_4zh7),
        "overlap_leb_and_7zqt_ab": sorted(leb_res_4zh7 & ab_mapped_4zh7),
        "overlap_leb_and_5f7k_nb": sorted(leb_res_4zh7 & nb_mapped_4zh7),
        "overlap_7zqt_ab_and_5f7k_nb": sorted(ab_mapped_4zh7 & nb_mapped_4zh7),
        "mean_conservation_whole_baba": round(float(res_df["conservation"].mean()), 4),
        "mean_conservation_leb_site": round(float(res_df[res_df["in_leb_site_4zh7"]]["conservation"].mean()), 4) if leb_res_4zh7 else None,
        "mean_conservation_7zqt_epitope": round(float(res_df[res_df["in_human_ab_7zqt"]]["conservation"].mean()), 4) if ab_mapped_4zh7 else None,
        "n_blocking_candidate_windows": len(win_df),
    }
    return summary, res_df, win_df
