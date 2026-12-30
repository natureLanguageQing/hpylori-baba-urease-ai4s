"""Pure-PyTorch SE(3)-Equivariant Graph Neural Network (EGNN) for H. pylori Urease bi-nickel pockets.

Implements `EGNNPocketScorer` from `interfaces.py` without requiring heavy C++ PyG binaries,
making it runnable on both GitHub Actions CPU runners and Stage-5 single-GPU nodes.
"""

from __future__ import annotations

import numpy as np
import torch
import torch.nn as nn

from .interfaces import EGNNPocketScorer, PocketComplexGraph


class EGNNLayer(nn.Module):
    """E(n)-Equivariant Graph Neural Network layer (Satorras et al.) with explicit metal-edge conditioning."""

    def __init__(self, hidden_dim: int, edge_dim: int = 2) -> None:
        super().__init__()
        self.edge_mlp = nn.Sequential(
            nn.Linear(hidden_dim * 2 + 1 + edge_dim, hidden_dim),
            nn.SiLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.SiLU(),
        )
        self.coord_mlp = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.SiLU(),
            nn.Linear(hidden_dim, 1, bias=False),
        )
        self.node_mlp = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.SiLU(),
            nn.Linear(hidden_dim, hidden_dim),
        )

    def forward(
        self,
        h: torch.Tensor,
        x: torch.Tensor,
        edge_index: torch.Tensor,
        edge_attr: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        if edge_index.shape[1] == 0:
            return h, x
        src, dst = edge_index[0], edge_index[1]
        rel = x[src] - x[dst]
        dist_sq = (rel ** 2).sum(dim=-1, keepdim=True)

        m_in = torch.cat([h[src], h[dst], dist_sq, edge_attr], dim=-1)
        m_ij = self.edge_mlp(m_in)

        # Equivariant coordinate update (bounded with tanh for numerical stability)
        trans = rel * torch.tanh(self.coord_mlp(m_ij)) * 0.05
        dx = torch.zeros_like(x)
        dx.index_add_(0, dst, trans)
        x_new = x + dx

        agg = torch.zeros_like(h)
        agg.index_add_(0, dst, m_ij)
        h_new = h + self.node_mlp(torch.cat([h, agg], dim=-1))
        return h_new, x_new


class NiAwareEGNN(nn.Module, EGNNPocketScorer):
    """SE(3)-invariant potency predictor conditioned on ligand + bi-nickel active-site pocket graphs."""

    def __init__(self, node_dim: int = 4, edge_dim: int = 2, hidden_dim: int = 48, n_layers: int = 3) -> None:
        super().__init__()
        self.node_enc = nn.Sequential(nn.Linear(node_dim, hidden_dim), nn.SiLU())
        self.layers = nn.ModuleList([EGNNLayer(hidden_dim, edge_dim=edge_dim) for _ in range(n_layers)])
        self.head = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.SiLU(),
            nn.Dropout(0.15),
            nn.Linear(hidden_dim, 1),
        )

    def forward_graph(self, g: PocketComplexGraph) -> torch.Tensor:
        h = self.node_enc(torch.tensor(g.node_features, dtype=torch.float32))
        x = torch.tensor(g.coords, dtype=torch.float32)
        ei = torch.tensor(g.edge_index, dtype=torch.long)
        ea = torch.tensor(g.edge_attr, dtype=torch.float32)
        for layer in self.layers:
            h, x = layer(h, x, ei, ea)
        # Pool ligand+Ni nodes separately from pocket nodes to focus on catalytic chelation
        lig_ni_mask = torch.tensor((g.node_features[:, 1] > 0.5) | (g.node_features[:, 2] > 0.5), dtype=torch.bool)
        p_lig = h[lig_ni_mask].mean(dim=0) if lig_ni_mask.any() else h.mean(dim=0)
        p_all = h.mean(dim=0)
        return self.head(torch.cat([p_lig, p_all], dim=-1)).squeeze(-1)

    def score(self, complex_graph: PocketComplexGraph) -> float:
        self.eval()
        with torch.no_grad():
            return float(self.forward_graph(complex_graph).item())


def verify_se3_invariance(model: NiAwareEGNN, g: PocketComplexGraph, seed: int = 42) -> dict[str, float | bool]:
    """Numerically verify that random 3D rotation R in SO(3) + translation t leaves predicted score invariant."""
    rng = np.random.default_rng(seed)
    # Random orthogonal rotation matrix with det = +1
    A = rng.normal(size=(3, 3))
    Q, _ = np.linalg.qr(A)
    if np.linalg.det(Q) < 0:
        Q[:, 0] *= -1
    t = rng.uniform(-50.0, 50.0, size=(1, 3))

    g_rot = PocketComplexGraph(
        coords=(g.coords @ Q.T + t).astype(np.float32),
        node_features=g.node_features.copy(),
        edge_index=g.edge_index.copy(),
        edge_attr=g.edge_attr.copy(),
        meta=dict(g.meta),
    )
    s0 = model.score(g)
    s1 = model.score(g_rot)
    diff = abs(s0 - s1)
    return {
        "score_original": round(s0, 6),
        "score_rotated_translated": round(s1, 6),
        "abs_diff": float(f"{diff:.2e}"),
        "se3_invariant_pass": diff < 1e-4,
    }
