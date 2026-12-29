"""Multi-objective epitope screening & scoring pipeline skeleton for H. pylori BabA / UreB.

Prioritizes:
1. Experimental immune evidence (IEDB B/T-cell positive assays)
2. Cross-strain conservation (anti-escape across 26695 / J99 / 17875 / East Asian isolates)
3. Gastric acid stability & surface accessibility proxy (charge shift pH 2 -> pH 7, GRAVY)
4. Biophysical developability & chemical liability flags (deamidation/isomerization/oxidation)
5. Optional AI hooks (ESM-2/3 escape penalty, DiscoTope-3.0, WALLE/AsEP antibody interface)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

# Kyte-Doolittle hydropathy scale
KD_SCALE: dict[str, float] = {
    "A": 1.8, "R": -4.5, "N": -3.5, "D": -3.5, "C": 2.5,
    "Q": -3.5, "E": -3.5, "G": -0.4, "H": -3.2, "I": 4.5,
    "L": 3.8, "K": -3.9, "M": 1.9, "F": 2.8, "P": -1.6,
    "S": -0.8, "T": -0.7, "W": -0.9, "Y": -1.3, "V": 4.2,
}

PKA_POS = {"K": 10.5, "R": 12.5, "H": 6.0}
PKA_NEG = {"D": 3.9, "E": 4.1, "C": 8.3, "Y": 10.1}
LIABILITY_MOTIFS = ("NG", "NS", "DG", "DS", "DP")


def net_charge_at_ph(seq: str, ph: float) -> float:
    """Approximate Henderson-Hasselbalch net charge of a peptide at target pH (e.g., gastric pH 2 vs 7)."""
    q = 1.0 / (1.0 + 10.0 ** (ph - 8.0)) - 1.0 / (1.0 + 10.0 ** (3.1 - ph))
    for aa in seq:
        if aa in PKA_POS:
            q += 1.0 / (1.0 + 10.0 ** (ph - PKA_POS[aa]))
        elif aa in PKA_NEG:
            q -= 1.0 / (1.0 + 10.0 ** (PKA_NEG[aa] - ph))
    return q


def gravy_score(seq: str) -> float:
    vals = [KD_SCALE.get(aa, 0.0) for aa in seq]
    return float(np.mean(vals)) if vals else 0.0


def developability_proxy(seq: str) -> tuple[float, list[str]]:
    """Heuristic [0, 1] biophysical/chemical-liability score (1 = clean)."""
    flags: list[str] = []
    penalty = 0.0
    for motif in LIABILITY_MOTIFS:
        if motif in seq:
            flags.append(f"motif_{motif}")
            penalty += 0.12
    c_count = seq.count("C")
    if c_count % 2 == 1:
        flags.append("unpaired_C")
        penalty += 0.15
    if seq.count("M") > 0:
        flags.append("ox_M")
        penalty += 0.06 * seq.count("M")
    if seq.count("W") > 1:
        flags.append("multi_W")
        penalty += 0.08
    g = gravy_score(seq)
    if g > 1.2:
        flags.append("high_hydrophobicity")
        penalty += 0.25
    return max(0.0, round(1.0 - penalty, 4)), flags


def acid_surface_proxy(seq: str) -> tuple[float, float, float]:
    """Return (score [0,1], gravy, charge_shift_pH2_to_pH7).

    Prefers hydrophilic/surface-exposed peptides (low GRAVY) without extreme acid-induced
    charge collapse (relevant for BabA acid-responsive binding loop pH 5->2 dynamics).
    """
    g = gravy_score(seq)
    q2 = net_charge_at_ph(seq, 2.0)
    q7 = net_charge_at_ph(seq, 7.0)
    dq = abs(q2 - q7) / max(len(seq), 1)
    # Surface preference: GRAVY around [-2.5, 0.0] scores high
    surface = max(0.0, min(1.0, (1.5 - g) / 4.0))
    # Penalize extreme per-residue charge swing across gastric pH transition
    stability = max(0.0, min(1.0, 1.0 - 0.8 * dq))
    return round(0.65 * surface + 0.35 * stability, 4), round(g, 3), round(q2 - q7, 3)


@dataclass
class ScoringWeights:
    experimental_evidence: float = 0.30
    conservation: float = 0.25
    acid_resistance_surface: float = 0.15
    developability_safety: float = 0.15
    anti_escape_plm_hook: float = 0.15


@dataclass
class MultiEpitopeConstruct:
    adjuvant: str
    epitopes: list[str]
    linker_b: str = "KK"
    linker_htl: str = "GPGPG"
    linker_ctl: str = "AAY"
    metadata: dict[str, Any] = field(default_factory=dict)

    def assemble(self, adjuvant_linker: str = "EAAAK") -> str:
        if not self.epitopes:
            return self.adjuvant
        body = self.linker_htl.join(self.epitopes)
        return f"{self.adjuvant}{adjuvant_linker}{body}" if self.adjuvant else body


def score_epitope_candidates(
    df: pd.DataFrame,
    seq_col: str = "linear_sequence",
    min_length: int = 8,
    max_length: int = 35,
    weights: ScoringWeights | None = None,
) -> pd.DataFrame:
    """Rank linear epitope candidates using transparent, pluggable sub-scores."""
    w = weights or ScoringWeights()
    work = df.copy()
    if seq_col not in work.columns:
        raise ValueError(f"Missing sequence column '{seq_col}' in DataFrame")

    work[seq_col] = work[seq_col].astype(str).str.strip().str.upper()
    work = work[work[seq_col].str.fullmatch(r"[ACDEFGHIKLMNPQRSTVWY]+")].copy()
    work["length"] = work[seq_col].str.len()
    work = work[(work["length"] >= min_length) & (work["length"] <= max_length)].copy()
    if work.empty:
        return work

    # Aggregate duplicate sequences so experimental assay evidence counts correctly
    grouped_rows = []
    for seq, grp in work.groupby(seq_col):
        antigen = str(grp["parent_source_antigen_name"].dropna().iloc[0]) if "parent_source_antigen_name" in grp and grp["parent_source_antigen_name"].notna().any() else "unknown"
        n_pos = int(
            grp["qualitative_measure"].astype(str).str.startswith("Positive").sum()
            if "qualitative_measure" in grp
            else len(grp)
        )
        evidence_score = round(min(1.0, math.log1p(n_pos) / math.log1p(5.0)), 4)

        # Conservation: use provided column if present, else neutral Stage-1 placeholder 0.50
        conservation = (
            float(grp["conservation_score"].dropna().mean())
            if "conservation_score" in grp and grp["conservation_score"].notna().any()
            else 0.50
        )
        # Optional Stage-2 AI hook scores (DiscoTope-3.0 / ESM-2 escape / WALLE)
        plm_hook = (
            float(grp["anti_escape_plm_score"].dropna().mean())
            if "anti_escape_plm_score" in grp and grp["anti_escape_plm_score"].notna().any()
            else 0.50
        )

        acid_score, gravy, dq_pH = acid_surface_proxy(seq)
        dev_score, flags = developability_proxy(seq)

        composite = (
            w.experimental_evidence * evidence_score
            + w.conservation * conservation
            + w.acid_resistance_surface * acid_score
            + w.developability_safety * dev_score
            + w.anti_escape_plm_hook * plm_hook
        )
        grouped_rows.append(
            {
                "sequence": seq,
                "length": len(seq),
                "antigen": antigen,
                "n_positive_assays": n_pos,
                "gravy": gravy,
                "charge_shift_pH2_to_pH7": dq_pH,
                "liability_flags": ",".join(flags) if flags else "none",
                "score_evidence": evidence_score,
                "score_conservation": round(conservation, 4),
                "score_acid_surface": acid_score,
                "score_developability": dev_score,
                "score_plm_anti_escape": round(plm_hook, 4),
                "composite_score": round(composite, 4),
            }
        )

    out = pd.DataFrame(grouped_rows).sort_values("composite_score", ascending=False).reset_index(drop=True)
    return out
