"""Clean extension interfaces for D-MPNN / EGNN / Uni-Mol / ESM representations.

Stage-1 intentionally avoids downloading multi-GB pretrained weights or requiring
optional heavy frameworks (torch_geometric, chemprop, fair-esm). Implement these
interfaces in Stage-2 when running full GPU/cloud training.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import numpy as np

from .features import build_molecular_graph_dict, featurize_morgan_plus_physchem


class MolecularRepresentationProvider(ABC):
    """Unified molecular encoder interface for QSAR and active-cliff modeling."""

    @abstractmethod
    def encode(self, smiles_list: list[str]) -> np.ndarray:
        """Return array of shape (N, D)."""


class MorganPhyschemProvider(MolecularRepresentationProvider):
    """Implemented Stage-1 baseline encoder (ECFP4 + RDKit descriptors + Urease warheads)."""

    def __init__(self, radius: int = 2, nbits: int = 2048) -> None:
        self.radius = radius
        self.nbits = nbits

    def encode(self, smiles_list: list[str]) -> np.ndarray:
        X_fp, X_phys, _, _ = featurize_morgan_plus_physchem(smiles_list, radius=self.radius, nbits=self.nbits)
        return np.hstack([X_fp, X_phys])


class ChempropDMPNNProvider(MolecularRepresentationProvider):
    """Stage-2 extension slot for Chemprop v2 Directed-MPNN embeddings / GraphCliff-style gating."""

    def __init__(self, checkpoint_path: str | None = None) -> None:
        self.checkpoint_path = checkpoint_path

    def prepare_graphs(self, smiles_list: list[str]) -> list[dict[str, np.ndarray]]:
        return [build_molecular_graph_dict(smi) for smi in smiles_list]

    def encode(self, smiles_list: list[str]) -> np.ndarray:
        raise NotImplementedError(
            "Install `chemprop>=2.0` and provide a trained D-MPNN checkpoint "
            "to enable learned message-passing representations."
        )


@dataclass
class PocketComplexGraph:
    """SE(3)-ready container for 3D ligand + H. pylori Urease bi-nickel pocket (e.g., PDB 6ZJA / 1E9Y)."""

    coords: np.ndarray          # (N_atoms, 3) float32
    node_features: np.ndarray   # (N_atoms, F) float32 (element, Ni2+ flag, protein/ligand indicator)
    edge_index: np.ndarray      # (2, E) int64
    edge_attr: np.ndarray       # (E, E_f) float32 (covalent/metal-coord/cutoff distance flags)
    meta: dict[str, Any]


class EGNNPocketScorer(ABC):
    """E(3)-equivariant GNN interface for ligand-pocket binding affinity & Ni-chelation scoring.

    Recommended Stage-2 backbone:
    - torch_geometric + custom EGNNLayer preserving translation/rotation equivariance
    - Special edge type for Ni2+ (KCX219/His221/His248/His274/Asp362) coordination shell
    - Optional joint conditioning on ESM-2 pocket residue embeddings
    """

    @abstractmethod
    def score(self, complex_graph: PocketComplexGraph) -> float:
        """Predict binding potency (e.g., pIC50 / delta-G proxy in kcal/mol)."""


class StubEGNNPocketScorer(EGNNPocketScorer):
    """No-weight placeholder proving interface contract and coordinate/distance invariance."""

    def score(self, complex_graph: PocketComplexGraph) -> float:
        raise NotImplementedError(
            "Stage-2 slot: load trained EGNN weights and pass ligand-docked 6ZJA/1E9Y pocket graphs."
        )
