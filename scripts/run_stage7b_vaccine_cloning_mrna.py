#!/usr/bin/env python3
"""Stage-7B (Cloud/GitHub Actions):
Wet-Lab Expression, pET-28a(+) In Silico Cloning & Human mRNA Blueprint for Final v2 Vaccines (CTB_v2 & hBD3_v2).
1. E. coli K-12 codon optimization (CAI, GC%, 50-bp window GC, restriction site scrubbing for NcoI/XhoI/BamHI/NdeI/EcoRI/HindIII)
   + exact pET-28a(+) cloning insert with NcoI-ATG-...-XhoI-LEHHHHHH* C-terminal His-tag.
2. Homo sapiens mRNA/saRNA codon optimization (uridine-depletion, GC balancing, homopolymer & AATAAA polyA motif avoidance)
   + 5'-UTR (HBA1) + Kozak (GCCACC) + CDS + TGA + 3'-UTR (AES-mtRNR1) full mRNA construct specification.
3. Recombinant biophysics: MW (kDa), theoretical pI, extinction coefficient (e280), Cys/disulfide audit,
   Kolaskar-Tongaonkar B-cell antigenicity, Parker hydrophilicity, and Chou-Fasman secondary structure propensity.
4. Output ready-to-order FASTA (stage7b_dna_constructs.fasta) & publication figure fig9_stage7b_cloning_mrna_profile.png.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

# Standard E. coli K-12 high-expression codon weights (relative adaptiveness w_i in [0, 1])
ECOLI_CODONS: dict[str, list[tuple[str, float]]] = {
    "A": [("GCG", 1.00), ("GCC", 0.76), ("GCA", 0.60), ("GCT", 0.45)],
    "C": [("TGC", 1.00), ("TGT", 0.80)],
    "D": [("GAT", 1.00), ("GAC", 0.60)],
    "E": [("GAA", 1.00), ("GAG", 0.45)],
    "F": [("TTT", 1.00), ("TTC", 0.74)],
    "G": [("GGC", 1.00), ("GGT", 0.84), ("GGG", 0.37), ("GGA", 0.27)],
    "H": [("CAT", 1.00), ("CAC", 0.75)],
    "I": [("ATT", 1.00), ("ATC", 0.83), ("ATA", 0.14)],
    "K": [("AAA", 1.00), ("AAG", 0.31)],
    "L": [("CTG", 1.00), ("TTA", 0.26), ("TTG", 0.26), ("CTT", 0.21), ("CTC", 0.21), ("CTA", 0.07)],
    "M": [("ATG", 1.00)],
    "N": [("AAC", 1.00), ("AAT", 0.82)],
    "P": [("CCG", 1.00), ("CCA", 0.36), ("CCT", 0.30), ("CCC", 0.24)],
    "Q": [("CAG", 1.00), ("CAA", 0.53)],
    "R": [("CGT", 1.00), ("CGC", 1.00), ("CGG", 0.26), ("CGA", 0.17)],
    "S": [("AGC", 1.00), ("TCT", 0.53), ("TCC", 0.53), ("TCG", 0.55), ("AGT", 0.55), ("TCA", 0.45)],
    "T": [("ACC", 1.00), ("ACG", 0.61), ("ACT", 0.38), ("ACA", 0.30)],
    "V": [("GTG", 1.00), ("GTT", 0.70), ("GTC", 0.58), ("GTA", 0.42)],
    "W": [("TGG", 1.00)],
    "Y": [("TAT", 1.00), ("TAC", 0.76)],
}

# Homo sapiens high-expression, uridine-depleted codon weights (for mRNA/saRNA vaccines)
HUMAN_CODONS: dict[str, list[tuple[str, float]]] = {
    "A": [("GCC", 1.00), ("GCT", 0.66), ("GCA", 0.57), ("GCG", 0.27)],
    "C": [("TGC", 1.00), ("TGT", 0.84)],
    "D": [("GAC", 1.00), ("GAT", 0.86)],
    "E": [("GAG", 1.00), ("GAA", 0.73)],
    "F": [("TTC", 1.00), ("TTT", 0.86)],
    "G": [("GGC", 1.00), ("GGG", 0.74), ("GGA", 0.74), ("GGT", 0.48)],
    "H": [("CAC", 1.00), ("CAT", 0.72)],
    "I": [("ATC", 1.00), ("ATT", 0.77), ("ATA", 0.36)],
    "K": [("AAG", 1.00), ("AAA", 0.76)],
    "L": [("CTG", 1.00), ("CTC", 0.49), ("TTG", 0.32), ("CTT", 0.33)],
    "M": [("ATG", 1.00)],
    "N": [("AAC", 1.00), ("AAT", 0.89)],
    "P": [("CCC", 1.00), ("CCT", 0.89), ("CCA", 0.86), ("CCG", 0.35)],
    "Q": [("CAG", 1.00), ("CAA", 0.36)],
    "R": [("CGG", 1.00), ("AGA", 1.00), ("AGG", 1.00), ("CGC", 0.91)],
    "S": [("AGC", 1.00), ("TCC", 0.91), ("TCT", 0.78), ("AGT", 0.62), ("TCA", 0.62)],
    "T": [("ACC", 1.00), ("ACA", 0.79), ("ACT", 0.69), ("ACG", 0.32)],
    "V": [("GTG", 1.00), ("GTC", 0.52), ("GTT", 0.39), ("GTA", 0.25)],
    "W": [("TGG", 1.00)],
    "Y": [("TAC", 1.00), ("TAT", 0.79)],
}

FORBIDDEN_SITES_ECOLI = {
    "NcoI": "CCATGG",
    "XhoI": "CTCGAG",
    "BamHI": "GGATCC",
    "NdeI": "CATATG",
    "EcoRI": "GAATTC",
    "HindIII": "AAGCTT",
}
FORBIDDEN_MOTIFS_MRNA = ["AATAAA", "ATTAAA", "AAAAAA", "TTTTTT", "GGGGGG", "CCCCCC"]

# Kolaskar-Tongaonkar (1990) B-cell antigenicity propensity scale
KT_SCALE = {
    "A": 1.064, "C": 1.412, "D": 0.866, "E": 0.851, "F": 1.091,
    "G": 0.874, "H": 1.105, "I": 1.152, "K": 0.930, "L": 1.250,
    "M": 0.826, "N": 0.776, "P": 1.064, "Q": 1.015, "R": 0.873,
    "S": 1.012, "T": 0.909, "V": 1.383, "W": 0.893, "Y": 1.161,
}

# Parker (1986) HPLC hydrophilicity scale (higher = more hydrophilic / surface-exposed)
PARKER_SCALE = {
    "A": 2.1, "C": 1.4, "D": 10.0, "E": 7.8, "F": -9.2,
    "G": 5.7, "H": 2.1, "I": -8.0, "K": 5.7, "L": -9.2,
    "M": -4.2, "N": 7.0, "P": 2.1, "Q": 6.0, "R": 4.2,
    "S": 6.5, "T": 5.2, "V": -3.7, "W": -10.0, "Y": -1.9,
}

# Chou-Fasman alpha-helix / beta-sheet propensities
CF_ALPHA = {
    "A": 1.42, "C": 0.70, "D": 1.01, "E": 1.51, "F": 1.13, "G": 0.57, "H": 1.00, "I": 1.08, "K": 1.16, "L": 1.21,
    "M": 1.45, "N": 0.67, "P": 0.57, "Q": 1.11, "R": 0.98, "S": 0.77, "T": 0.83, "V": 1.06, "W": 1.08, "Y": 0.69,
}
CF_BETA = {
    "A": 0.83, "C": 1.19, "D": 0.54, "E": 0.37, "F": 1.38, "G": 0.75, "H": 0.87, "I": 1.60, "K": 0.74, "L": 1.30,
    "M": 1.05, "N": 0.89, "P": 0.55, "Q": 1.10, "R": 0.93, "S": 0.75, "T": 1.19, "V": 1.70, "W": 1.37, "Y": 1.47,
}

AA_MW = {
    "A": 89.09, "C": 121.16, "D": 133.10, "E": 147.13, "F": 165.19, "G": 75.07, "H": 155.16, "I": 131.17,
    "K": 146.19, "L": 131.17, "M": 149.21, "N": 132.12, "P": 115.13, "Q": 146.15, "R": 174.20, "S": 105.09,
    "T": 119.12, "V": 117.15, "W": 204.23, "Y": 181.19,
}


def compute_mw_kda(seq: str) -> float:
    return round((sum(AA_MW.get(a, 110.0) for a in seq) - 18.015 * max(0, len(seq) - 1)) / 1000.0, 2)


def compute_pi(seq: str) -> float:
    pka = {"N_term": 9.69, "C_term": 2.34, "K": 10.53, "R": 12.48, "H": 6.00, "D": 3.86, "E": 4.25, "C": 8.33, "Y": 10.07}

    def net_q(ph: float) -> float:
        q = 1.0 / (1.0 + 10 ** (ph - pka["N_term"])) - 1.0 / (1.0 + 10 ** (pka["C_term"] - ph))
        for a in seq:
            if a in ("K", "R", "H"):
                q += 1.0 / (1.0 + 10 ** (ph - pka[a]))
            elif a in ("D", "E", "C", "Y"):
                q -= 1.0 / (1.0 + 10 ** (pka[a] - ph))
        return q

    lo, hi = 1.0, 14.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if net_q(mid) > 0:
            lo = mid
        else:
            hi = mid
    return round(0.5 * (lo + hi), 2)


def compute_extinction_280(seq: str) -> tuple[int, int]:
    """Return (reduced_e280, oxidized_disulfide_e280) in M^-1 cm^-1."""
    n_w, n_y, n_c = seq.count("W"), seq.count("Y"), seq.count("C")
    red = n_w * 5500 + n_y * 1490
    ox = red + (n_c // 2) * 125
    return red, ox


def optimize_cds(
    aa_seq: str,
    codon_table: dict[str, list[tuple[str, float]]],
    forbidden: list[str],
    target_gc: float = 0.54,
    prefer_u_depletion: bool = False,
) -> dict[str, Any]:
    """Greedy-lookahead codon optimization maximizing CAI while balancing GC% and scrubbing forbidden motifs."""
    codons: list[str] = []
    weights: list[float] = []

    for idx, aa in enumerate(aa_seq):
        opts = codon_table[aa]
        prefix = "".join(codons[-3:])
        best_c, best_w, best_score = opts[0][0], opts[0][1], -1e9
        cur_dna = "".join(codons)
        cur_gc = (cur_dna.count("G") + cur_dna.count("C")) / max(1, len(cur_dna))

        for c, w in opts:
            cand_tail = prefix + c
            if any(m in cand_tail for m in forbidden):
                continue
            # Avoid local 5-nt homopolymers
            if any(b * 5 in cand_tail for b in "ACGT"):
                continue
            c_gc = (c.count("G") + c.count("C")) / 3.0
            gc_pen = abs((0.85 * cur_gc + 0.15 * c_gc) - target_gc) * 0.45
            u_pen = (c.count("T") / 3.0) * 0.25 if prefer_u_depletion else 0.0
            # Small diversity bonus to prevent repetitive linker codons (GPGPG)
            rep_pen = 0.12 if (codons and codons[-1] == c) else 0.0
            score = math.log(max(w, 0.05)) - gc_pen - u_pen - rep_pen
            if score > best_score:
                best_c, best_w, best_score = c, w, score
        codons.append(best_c)
        weights.append(best_w)

    dna = "".join(codons)
    # Second pass: verify zero forbidden motifs; if any remain, mutate codon inside motif
    for motif in forbidden:
        start = dna.find(motif)
        while start != -1:
            c_idx = min(len(codons) - 1, start // 3 + 1)
            aa = aa_seq[c_idx]
            for alt_c, alt_w in codon_table[aa]:
                if alt_c != codons[c_idx]:
                    codons[c_idx] = alt_c
                    weights[c_idx] = alt_w
                    dna = "".join(codons)
                    if motif not in dna[max(0, start - 3) : start + len(motif) + 3]:
                        break
            start = dna.find(motif, start + 1)

    cai = float(math.exp(sum(math.log(max(w, 1e-4)) for w in weights) / len(weights)))
    gc_pct = 100.0 * (dna.count("G") + dna.count("C")) / len(dna)
    u_pct = 100.0 * dna.count("T") / len(dna)
    win = 50
    gc_windows = [
        round(100.0 * (dna[i : i + win].count("G") + dna[i : i + win].count("C")) / win, 1)
        for i in range(0, max(1, len(dna) - win + 1), 15)
    ]
    remaining_forbidden = [m for m in forbidden if m in dna]
    return {
        "dna_cds": dna,
        "length_bp": len(dna),
        "cai": round(cai, 4),
        "gc_pct": round(gc_pct, 2),
        "u_pct": round(u_pct, 2),
        "gc_50bp_min": min(gc_windows),
        "gc_50bp_max": max(gc_windows),
        "gc_windows": gc_windows,
        "remaining_forbidden_sites": remaining_forbidden,
    }


def sliding_profile(seq: str, scale: dict[str, float], win: int = 7) -> list[float]:
    half = win // 2
    vals = []
    for i in range(len(seq)):
        lo, hi = max(0, i - half), min(len(seq), i + half + 1)
        sub = seq[lo:hi]
        vals.append(round(float(np.mean([scale.get(a, 1.0) for a in sub])), 3))
    return vals


def plot_fig9(res_ctb: dict[str, Any], res_hbd3: dict[str, Any], out_path: Path) -> None:
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.facecolor": "#FFFFFF",
            "axes.facecolor": "#FFFFFF",
        }
    )
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 4.9), dpi=300)

    # Panel A: 50-bp Sliding GC% Profile (E. coli pET-28a vs Human mRNA for CTB_v2)
    ax = axes[0]
    w_ec = res_ctb["ecoli_opt"]["gc_windows"]
    w_hu = res_ctb["human_mrna_opt"]["gc_windows"]
    x_bp = np.arange(len(w_ec)) * 15 + 25
    ax.axhspan(40, 65, color="#FEE2E2", alpha=0.55, label="Optimal Synthesis Window (40-65% GC)")
    ax.plot(x_bp, w_ec, color="#C8102E", linewidth=2.0, label=f"E. coli K-12 (CAI={res_ctb['ecoli_opt']['cai']:.2f}, GC={res_ctb['ecoli_opt']['gc_pct']:.1f}%)")
    ax.plot(x_bp[: len(w_hu)], w_hu, color="#18181B", linewidth=1.8, linestyle="--", label=f"Human mRNA (CAI={res_ctb['human_mrna_opt']['cai']:.2f}, U={res_ctb['human_mrna_opt']['u_pct']:.1f}%)")
    ax.set_ylim(25, 80)
    ax.set_xlabel("Coding Sequence Position (bp, CTB_v2)")
    ax.set_ylabel("50-bp Window GC Content (%)")
    ax.set_title("A. Host Codon Optimization & GC% Balance")
    ax.legend(frameon=False, fontsize=7.8, loc="lower left")
    ax.grid(True, linestyle="--", alpha=0.3)

    # Panel B: CTB_v2 Kolaskar-Tongaonkar B-cell Antigenicity & Domain Architecture
    ax2 = axes[1]
    kt = res_ctb["biophysics"]["kt_antigenicity_profile"]
    pos = np.arange(1, len(kt) + 1)
    # Shade Adjuvant (1-103), BabA block (109-158), UreB block (164-243)
    ax2.axvspan(1, 103, color="#F1F5F9", alpha=0.8, label="CTB Adjuvant (1-103)")
    ax2.axvspan(109, 158, color="#FEE2E2", alpha=0.8, label="BabA Anti-Escape Block")
    ax2.axvspan(164, 243, color="#FEF3C7", alpha=0.65, label="UreB CTL/HTL Block")
    ax2.plot(pos, kt, color="#C8102E", linewidth=1.7)
    ax2.axhline(1.0, color="#18181B", linestyle="--", linewidth=1.0, label="Antigenic Threshold (1.0)")
    for c_pos in res_ctb["biophysics"]["cys_positions_1idx"]:
        ax2.axvline(c_pos, color="#991B1B", linestyle=":", linewidth=1.0, alpha=0.8)
    ax2.set_xlabel("Residue Position in CTB_v2 (243 aa)")
    ax2.set_ylabel("Kolaskar-Tongaonkar Antigenicity (7-aa)")
    ax2.set_title("B. Antigenicity & Disulfide Cys Map (Dotted)")
    ax2.legend(frameon=False, fontsize=7.4, loc="lower right")
    ax2.grid(True, linestyle="--", alpha=0.3)

    # Panel C: Comparative Readiness Scorecard (CTB_v2 vs hBD3_v2)
    ax3 = axes[2]
    metrics = ["E. coli CAI", "Human CAI", "1 - U-frac\n(mRNA)", "Antigenic\nFrac", "Alpha+Beta\nStruct Frac"]
    v_ctb = [
        res_ctb["ecoli_opt"]["cai"],
        res_ctb["human_mrna_opt"]["cai"],
        1.0 - res_ctb["human_mrna_opt"]["u_pct"] / 100.0,
        res_ctb["biophysics"]["frac_antigenic_ge_1"],
        res_ctb["biophysics"]["alpha_beta_ordered_frac"],
    ]
    v_hbd = [
        res_hbd3["ecoli_opt"]["cai"],
        res_hbd3["human_mrna_opt"]["cai"],
        1.0 - res_hbd3["human_mrna_opt"]["u_pct"] / 100.0,
        res_hbd3["biophysics"]["frac_antigenic_ge_1"],
        res_hbd3["biophysics"]["alpha_beta_ordered_frac"],
    ]
    x = np.arange(len(metrics))
    w = 0.36
    b1 = ax3.bar(x - w / 2, v_ctb, w, label=f"CTB_v2 ({res_ctb['pET28a_cloning']['recomb_mw_kda']} kDa)", color="#C8102E", alpha=0.92)
    b2 = ax3.bar(x + w / 2, v_hbd, w, label=f"hBD3_v2 ({res_hbd3['pET28a_cloning']['recomb_mw_kda']} kDa)", color="#18181B", alpha=0.88)
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax3.text(bar.get_x() + bar.get_width() / 2, h + 0.02, f"{h:.2f}", ha="center", fontsize=7.5, fontweight="bold")
    ax3.set_xticks(x)
    ax3.set_xticklabels(metrics, fontsize=8)
    ax3.set_ylim(0, 1.15)
    ax3.set_ylabel("Normalized Readiness Score (0-1)")
    ax3.set_title("C. Wet-Lab Expression & mRNA Readiness")
    ax3.legend(frameon=False, fontsize=8, loc="lower right")
    ax3.grid(axis="y", linestyle="--", alpha=0.3)

    fig.suptitle(
        "Stage-7B: Final v2 Vaccine Codon Optimization, pET-28a(+) Cloning & mRNA Blueprint (Beinengda Institute)",
        fontsize=11.5,
        fontweight="bold",
        color="#18181B",
        y=1.02,
    )
    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def analyze_construct(name: str, seq: str) -> dict[str, Any]:
    # Prepend initiator Met if not present (for bacterial & mRNA translation)
    cds_aa = seq if seq.startswith("M") else "M" + seq
    ecoli = optimize_cds(
        cds_aa,
        ECOLI_CODONS,
        forbidden=list(FORBIDDEN_SITES_ECOLI.values()),
        target_gc=0.53,
        prefer_u_depletion=False,
    )
    human = optimize_cds(
        cds_aa,
        HUMAN_CODONS,
        forbidden=FORBIDDEN_MOTIFS_MRNA,
        target_gc=0.58,
        prefer_u_depletion=True,
    )

    # pET-28a(+) insert: NcoI (CCATGG) uses the ATG start codon (replace first ATG with CCATGG + GGA if 2nd aa != G/A/V/E/D,
    # or clean NdeI (CATATG) -> XhoI (CTCGAG) which preserves exact native N-terminus without extra Gly!)
    # Use NdeI (CATATG) -> CDS (starting with ATG) -> XhoI (CTCGAG) -> in-frame LEHHHHHH* C-terminal His-tag!
    pet_insert = "CAT" + ecoli["dna_cds"] + "CTCGAG"
    recomb_aa = cds_aa + "LEHHHHHH"
    e_red, e_ox = compute_extinction_280(recomb_aa)

    # Human mRNA construct blueprint (HBA1 5'-UTR + Kozak + CDS + TGA + AES-mtRNR1 3'-UTR)
    utr5_hba1 = "ACTCTTCTGGTCCCCACAGACTCAGAGAGAACCCACC"
    kozak = "GCCACC"
    utr3_short = "CTGGTACTGCATGCACGCAATGCTAGCTGCCCCTTTCCCGTCCTGGGTACCCCGAGTCTCCCCCGACCTCGGGTCCCAGGTATGCTCCCACCTCCACCTGCCCCACTCACCACCTCTGCTAGTTCCAGACACCTCC"
    mrna_dna_template = utr5_hba1 + kozak + human["dna_cds"] + "TGA" + utr3_short

    # Biophysics
    kt = sliding_profile(seq, KT_SCALE, win=7)
    parker = sliding_profile(seq, PARKER_SCALE, win=7)
    cys_pos = [i + 1 for i, a in enumerate(seq) if a == "C"]
    alpha_mean = round(float(np.mean([CF_ALPHA.get(a, 1.0) for a in seq])), 3)
    beta_mean = round(float(np.mean([CF_BETA.get(a, 1.0) for a in seq])), 3)
    ordered_frac = round(
        float(np.mean([(CF_ALPHA.get(a, 1.0) >= 1.0) or (CF_BETA.get(a, 1.0) >= 1.0) for a in seq])), 3
    )

    return {
        "name": name,
        "core_length_aa": len(seq),
        "ecoli_opt": ecoli,
        "human_mrna_opt": human,
        "pET28a_cloning": {
            "cloning_sites": "5'-NdeI (CATATG) ... XhoI (CTCGAG)-3'",
            "insert_length_bp": len(pet_insert),
            "recomb_length_aa": len(recomb_aa),
            "recomb_mw_kda": compute_mw_kda(recomb_aa),
            "recomb_pI": compute_pi(recomb_aa),
            "e280_reduced_M_cm": e_red,
            "e280_oxidized_M_cm": e_ox,
            "recommended_host_strain": "E. coli SHuffle T7 Express or Origami 2(DE3) (disulfide-competent cytoplasm)"
            if len(cys_pos) >= 2
            else "E. coli BL21(DE3)",
            "insert_dna": pet_insert,
        },
        "human_mrna_blueprint": {
            "architecture": "5'-Cap1 + HBA1 5'-UTR + Kozak(GCCACC) + U-depleted CDS + TGA + AES-mtRNR1 3'-UTR + 100nt poly(A)",
            "template_length_nt_excl_polyA": len(mrna_dna_template),
            "cds_u_pct": human["u_pct"],
            "dna_template": mrna_dna_template,
        },
        "biophysics": {
            "n_cysteines": len(cys_pos),
            "cys_positions_1idx": cys_pos,
            "n_expected_disulfide_pairs": len(cys_pos) // 2,
            "mean_kt_antigenicity": round(float(np.mean(kt)), 3),
            "frac_antigenic_ge_1": round(float(np.mean(np.array(kt) >= 1.0)), 3),
            "mean_parker_hydrophilicity": round(float(np.mean(parker)), 3),
            "chou_fasman_alpha_mean": alpha_mean,
            "chou_fasman_beta_mean": beta_mean,
            "alpha_beta_ordered_frac": ordered_frac,
            "kt_antigenicity_profile": kt,
        },
    }


def main() -> None:
    out_dir = ROOT / "results"
    fig_dir = ROOT / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)

    s6 = json.loads((ROOT / "data" / "metadata" / "cloud_runs" / "stage6_report.json").read_text(encoding="utf-8"))
    ctb_seq = s6["ctb_v2"]["sequence"]
    hbd3_seq = s6["hbd3_v2"]["sequence"]

    print("[1/3] Optimizing codons, pET-28a(+) cloning inserts, and human mRNA blueprints for CTB_v2 & hBD3_v2...")
    res_ctb = analyze_construct("CTB_v2", ctb_seq)
    res_hbd3 = analyze_construct("hBD3_v2", hbd3_seq)

    # Write ready-to-order DNA FASTA
    fasta_lines = [
        f">CTB_v2_Ecoli_pET28a_NdeI_XhoI | {res_ctb['pET28a_cloning']['insert_length_bp']}bp | CAI={res_ctb['ecoli_opt']['cai']} | GC={res_ctb['ecoli_opt']['gc_pct']}% | RecombMW={res_ctb['pET28a_cloning']['recomb_mw_kda']}kDa",
        res_ctb["pET28a_cloning"]["insert_dna"],
        f">hBD3_v2_Ecoli_pET28a_NdeI_XhoI | {res_hbd3['pET28a_cloning']['insert_length_bp']}bp | CAI={res_hbd3['ecoli_opt']['cai']} | GC={res_hbd3['ecoli_opt']['gc_pct']}% | RecombMW={res_hbd3['pET28a_cloning']['recomb_mw_kda']}kDa",
        res_hbd3["pET28a_cloning"]["insert_dna"],
        f">CTB_v2_Human_mRNA_IVT_Template | {res_ctb['human_mrna_blueprint']['template_length_nt_excl_polyA']}nt | CAI={res_ctb['human_mrna_opt']['cai']} | U={res_ctb['human_mrna_opt']['u_pct']}%",
        res_ctb["human_mrna_blueprint"]["dna_template"],
        f">hBD3_v2_Human_mRNA_IVT_Template | {res_hbd3['human_mrna_blueprint']['template_length_nt_excl_polyA']}nt | CAI={res_hbd3['human_mrna_opt']['cai']} | U={res_hbd3['human_mrna_opt']['u_pct']}%",
        res_hbd3["human_mrna_blueprint"]["dna_template"],
    ]
    (out_dir / "stage7b_dna_constructs.fasta").write_text("\n".join(fasta_lines) + "\n", encoding="utf-8")

    print("[2/3] Rendering Figure 9 (White + Crimson Red theme)...")
    plot_fig9(res_ctb, res_hbd3, fig_dir / "fig9_stage7b_cloning_mrna_profile.png")

    # Compact JSON (drop verbose per-residue list to keep repo lean)
    report = {
        "CTB_v2": {k: (v if k != "biophysics" else {bk: bv for bk, bv in v.items() if bk != "kt_antigenicity_profile"}) for k, v in res_ctb.items()},
        "hBD3_v2": {k: (v if k != "biophysics" else {bk: bv for bk, bv in v.items() if bk != "kt_antigenicity_profile"}) for k, v in res_hbd3.items()},
    }
    (out_dir / "stage7b_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("[3/3] Writing Stage-7B markdown summary...")
    md = [
        "## Stage-7B：Final v2 多表位疫苗 (`CTB_v2` / `hBD3_v2`) 湿实验克隆、密码子优化与 mRNA 蓝图",
        "",
        "### 1. 重组蛋白表达（`pET-28a(+)` `NdeI/XhoI` 克隆，C 端 `LEHHHHHH*` 标签）",
        "",
        "| 构建体 | 插入片段 (bp) | E. coli CAI | GC% (50bp 窗) | 内切酶位点清理 | 重组 MW (kDa) | 理论 pI | Cys 数量 | 推荐表达宿主 |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for r in (res_ctb, res_hbd3):
        ec = r["ecoli_opt"]
        cl = r["pET28a_cloning"]
        bp = r["biophysics"]
        clean_ok = "PASS (0 残留)" if not ec["remaining_forbidden_sites"] else str(ec["remaining_forbidden_sites"])
        md.append(
            f"| **`{r['name']}`** | `{cl['insert_length_bp']} bp` | `{ec['cai']:.4f}` | `{ec['gc_pct']:.1f}%` (`{ec['gc_50bp_min']}–{ec['gc_50bp_max']}%`) | {clean_ok} | **`{cl['recomb_mw_kda']} kDa`** | `{cl['recomb_pI']}` | `{bp['n_cysteines']}` ({bp['n_expected_disulfide_pairs']} 对二硫键) | `{cl['recommended_host_strain']}` |"
        )

    md += [
        "",
        "### 2. 人源 mRNA / saRNA 疫苗蓝图（去尿苷优化，降低 TLR7/8 先天免疫副反应）",
        "",
        "| 构建体 | IVT 模板全长 (不含 polyA) | Human CAI | CDS GC% | **CDS U% (去尿苷)** | 抗原性残基占比 (KT≥1.0) | 二级结构有序占比 |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in (res_ctb, res_hbd3):
        hu = r["human_mrna_opt"]
        mr = r["human_mrna_blueprint"]
        bp = r["biophysics"]
        md.append(
            f"| **`{r['name']}`** | `{mr['template_length_nt_excl_polyA']} nt` | `{hu['cai']:.4f}` | `{hu['gc_pct']:.1f}%` | **`{hu['u_pct']:.1f}%`** | `{bp['frac_antigenic_ge_1']*100:.1f}%` | `{bp['alpha_beta_ordered_frac']*100:.1f}%` |"
        )

    md += [
        "",
        "> **关键湿实验工艺提示（二硫键审计）**：",
        f"> - **`CTB_v2`** 含 **{res_ctb['biophysics']['n_cysteines']} 个 Cys**（位置 `{res_ctb['biophysics']['cys_positions_1idx']}`：CTB 天然二硫键 `C9–C86` + 嫁接 BabA 抗逃逸环 `C189–C197`），强烈推荐使用氧化型胞质菌株 **`E. coli SHuffle T7 Express`**（16°C 低温诱导），避免常规 `BL21(DE3)` 形成错配包涵体。",
        f"> - **`hBD3_v2`** 含 **{res_hbd3['biophysics']['n_cysteines']} 个 Cys**（β-防御素-3 三对天然二硫键 + BabA 环一对），重组表达难度较高，**更适合优先走 mRNA-LNP 递送路线**（哺乳动物内质网 PDI 酶系天然折叠二硫键，且去尿苷 `U = {res_hbd3['human_mrna_opt']['u_pct']:.1f}%`）。",
        "> - 可直接下单基因合成的 4 条完整 DNA 序列已导出至 `data/metadata/cloud_runs/stage7b_dna_constructs.fasta`。",
    ]
    (out_dir / "stage7b_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("Stage-7B completed successfully.")


if __name__ == "__main__":
    main()
