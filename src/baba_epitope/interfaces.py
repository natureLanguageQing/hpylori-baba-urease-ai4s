"""Stage-2 extension interfaces for ESM-2/3, DiscoTope-3.0, EGNN, and WALLE/AsEP."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np


@dataclass
class ResidueAnnotation:
    chain_id: str
    res_index: int
    aa: str
    score: float


class PLMEscapePredictor(ABC):
    """Interface for ESM-2 / ESM-3 zero-shot mutation fitness & immune-escape scoring.

    In BabA anti-escape vaccine design:
    - Low evolutionary tolerance (high negative delta-log-likelihood) on surface epitope
      residues indicates lower immune-escape propensity (mutationally constrained patch).
    - Combine with clinical-strain MSA conservation (26695 / J99 / 17875 / East Asian).
    """

    @abstractmethod
    def score_mutational_constraint(self, sequence: str) -> np.ndarray:
        """Return per-residue mutational constraint score of shape (len(sequence),)."""


class StubESM2EscapePredictor(PLMEscapePredictor):
    """Placeholder contract — avoids downloading multi-GB ESM-2/3 weights during Stage-1."""

    def __init__(self, model_name: str = "facebook/esm2_t33_650M_UR50D") -> None:
        self.model_name = model_name

    def score_mutational_constraint(self, sequence: str) -> np.ndarray:
        raise NotImplementedError(
            f"Stage-2 slot: load `{self.model_name}` via transformers/fair-esm on GPU/cloud node."
        )


class StructureEpitopePredictor(ABC):
    """Interface for conformational B-cell epitope prediction (e.g., DiscoTope-3.0 / EGNN).

    Inputs: BabA crystal structure (4ZH7/4ZH0/5F7K/5F7M) or Urease complex (6ZJA/1E9Y)
    plus optional AlphaFold3/ESMFold variant structures for pH-conformation shifts.
    """

    @abstractmethod
    def predict_epitope_probs(self, structure_path: str, chain_id: str) -> list[ResidueAnnotation]:
        """Return per-residue conformational epitope probabilities."""


class AntibodySpecificEpitopePredictor(ABC):
    """Interface for antibody-specific bipartite link prediction (AsEP/WALLE, NeurIPS 2024).

    Directly supports modeling BabA-blocking IgG antibodies (Bugaytsova et al., Sci. Transl. Med. 2026)
    and camelid nanobody Nb-ER19 (PDB: 5F7K) by fusing AntiBERTy (paratope) + ESM-2 (antigen) + GNN/EGNN.
    """

    @abstractmethod
    def predict_contact_matrix(
        self,
        antigen_seq: str,
        antibody_heavy_seq: str,
        antibody_light_seq: str | None = None,
    ) -> np.ndarray:
        """Return residue-residue binding probability matrix of shape (L_ag, L_ab)."""
