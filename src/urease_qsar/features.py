"""Molecular featurization for H. pylori Urease inhibitors (RDKit + GNN graph builder)."""

from __future__ import annotations

from typing import Any

import numpy as np
from rdkit import Chem, DataStructs
from rdkit.Chem import QED, AllChem, Descriptors, rdMolDescriptors

# Known Urease active-site / bi-nickel chelating or classic scaffold SMARTS
UREASE_WARHEAD_SMARTS: dict[str, str] = {
    "hydroxamic_acid": "[CX3](=O)[NX3H1][OX2H1]",
    "thiourea_like": "[NX3][CX3](=[SX1])[NX3]",
    "urea_like": "[NX3][CX3](=[OX1])[NX3]",
    "thiol": "[SX2H1]",
    "catechol": "c1c(O)c(O)ccc1",
    "benzimidazole": "c1ccc2[nH]cnc2c1",
    "sulfonamide": "[SX4](=O)(=O)[NX3]",
    "phosphoramidate": "[PX4](=O)([NX3])",
    "triazole": "c1nn[nH]c1",
}
_COMPILED_SMARTS = {k: Chem.MolFromSmarts(v) for k, v in UREASE_WARHEAD_SMARTS.items()}

PHYSCHEM_NAMES = [
    "MolWt",
    "MolLogP",
    "TPSA",
    "HBD",
    "HBA",
    "NumRotatableBonds",
    "RingCount",
    "FractionCSP3",
    "FormalCharge",
    "QED",
    "LabuteASA",
] + [f"warhead_{k}" for k in UREASE_WARHEAD_SMARTS]


def _morgan_bitvect(mol: Chem.Mol, radius: int, nbits: int):
    if hasattr(AllChem, "GetMorganGenerator"):
        return AllChem.GetMorganGenerator(radius=radius, fpSize=nbits).GetFingerprint(mol)
    return AllChem.GetMorganFingerprintAsBitVect(mol, radius, nBits=nbits)


def featurize_morgan_plus_physchem(
    smiles_list: list[str],
    radius: int = 2,
    nbits: int = 2048,
) -> tuple[np.ndarray, np.ndarray, list[Any], list[str]]:
    """Return (X_fp, X_physchem, rdkit_fps, feature_names) for valid SMILES."""
    fps = []
    fp_rows = []
    phys_rows = []

    for smi in smiles_list:
        mol = Chem.MolFromSmiles(smi)
        if mol is None:
            raise ValueError(f"Invalid SMILES encountered during featurization: {smi}")
        bv = _morgan_bitvect(mol, radius=radius, nbits=nbits)
        arr = np.zeros((nbits,), dtype=np.float32)
        DataStructs.ConvertToNumpyArray(bv, arr)
        fps.append(bv)
        fp_rows.append(arr)

        vals = [
            Descriptors.MolWt(mol),
            Descriptors.MolLogP(mol),
            rdMolDescriptors.CalcTPSA(mol),
            rdMolDescriptors.CalcNumHBD(mol),
            rdMolDescriptors.CalcNumHBA(mol),
            rdMolDescriptors.CalcNumRotatableBonds(mol),
            rdMolDescriptors.CalcNumRings(mol),
            rdMolDescriptors.CalcFractionCSP3(mol),
            float(Chem.GetFormalCharge(mol)),
            QED.qed(mol),
            rdMolDescriptors.CalcLabuteASA(mol),
        ]
        for k, pat in _COMPILED_SMARTS.items():
            vals.append(1.0 if (pat is not None and mol.HasSubstructMatch(pat)) else 0.0)
        phys_rows.append(vals)

    fp_names = [f"ecfp{radius * 2}_{i}" for i in range(nbits)]
    return (
        np.vstack(fp_rows),
        np.asarray(phys_rows, dtype=np.float32),
        fps,
        fp_names + PHYSCHEM_NAMES,
    )


def build_molecular_graph_dict(smiles: str) -> dict[str, np.ndarray]:
    """Convert SMILES into a lightweight NumPy graph dict ready for PyG / Chemprop / custom GNN."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES: {smiles}")

    atom_feats = []
    for atom in mol.GetAtoms():
        atom_feats.append(
            [
                float(atom.GetAtomicNum()),
                float(atom.GetTotalDegree()),
                float(atom.GetFormalCharge()),
                float(atom.GetTotalNumHs()),
                float(atom.GetIsAromatic()),
                float(atom.IsInRing()),
                float(int(atom.GetHybridization())),
            ]
        )

    edge_src: list[int] = []
    edge_dst: list[int] = []
    edge_feats: list[list[float]] = []
    for bond in mol.GetBonds():
        i, j = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
        bf = [
            float(bond.GetBondTypeAsDouble()),
            float(bond.GetIsConjugated()),
            float(bond.IsInRing()),
            float(int(bond.GetStereo())),
        ]
        edge_src.extend([i, j])
        edge_dst.extend([j, i])
        edge_feats.extend([bf, bf])

    return {
        "x": np.asarray(atom_feats, dtype=np.float32),
        "edge_index": np.asarray([edge_src, edge_dst], dtype=np.int64)
        if edge_src
        else np.zeros((2, 0), dtype=np.int64),
        "edge_attr": np.asarray(edge_feats, dtype=np.float32)
        if edge_feats
        else np.zeros((0, 4), dtype=np.float32),
    }


def max_tanimoto_to_reference(query_fps: list[Any], ref_fps: list[Any]) -> np.ndarray:
    """Applicability-domain proxy: max Tanimoto similarity of each query to training molecules."""
    if not ref_fps:
        return np.zeros(len(query_fps), dtype=np.float32)
    out = np.zeros(len(query_fps), dtype=np.float32)
    for idx, qfp in enumerate(query_fps):
        sims = DataStructs.BulkTanimotoSimilarity(qfp, ref_fps)
        out[idx] = float(max(sims)) if sims else 0.0
    return out
