"""Bemis-Murcko scaffold splitting and MoleculeACE-style activity cliff detection."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from rdkit import Chem, DataStructs
from rdkit.Chem import AllChem
from rdkit.Chem.Scaffolds import MurckoScaffold


def largest_fragment_smiles(smiles: str) -> str | None:
    """Parse SMILES, retain the largest disconnected fragment (salt stripping), return canonical SMILES."""
    if not isinstance(smiles, str) or not smiles.strip():
        return None
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    frags = Chem.GetMolFrags(mol, asMols=True, sanitizeFrags=True)
    if not frags:
        return None
    main = max(frags, key=lambda m: m.GetNumHeavyAtoms())
    return Chem.MolToSmiles(main, canonical=True)


def bemis_murcko_scaffold(smiles: str, include_chirality: bool = False) -> str:
    """Return canonical Bemis-Murcko scaffold SMILES (empty string for acyclic molecules)."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return ""
    core = MurckoScaffold.GetScaffoldForMol(mol)
    return Chem.MolToSmiles(core, isomericSmiles=include_chirality) if core is not None else ""


def scaffold_split(
    smiles_list: list[str],
    val_size: float = 0.1,
    test_size: float = 0.2,
    seed: int = 42,
    sort_by_size: bool = True,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Deterministic Bemis-Murcko scaffold split (largest scaffolds assigned to train).

    If `sort_by_size=False`, scaffolds are shuffled with `seed` (useful for multi-seed CV).
    """
    n = len(smiles_list)
    if n < 3:
        raise ValueError(f"Need at least 3 molecules for train/val/test split, got {n}")

    groups: dict[str, list[int]] = defaultdict(list)
    for idx, smi in enumerate(smiles_list):
        scaf = bemis_murcko_scaffold(smi)
        groups[scaf].append(idx)

    scaffold_sets = list(groups.values())
    rng = np.random.default_rng(seed)
    if sort_by_size:
        # Shuffle first for deterministic tie-breaking, then sort descending by group size.
        rng.shuffle(scaffold_sets)
        scaffold_sets.sort(key=len, reverse=True)
    else:
        rng.shuffle(scaffold_sets)

    n_test = max(1, int(round(n * test_size)))
    n_val = max(1, int(round(n * val_size)))
    n_train_target = max(1, n - n_val - n_test)

    train_idx: list[int] = []
    val_idx: list[int] = []
    test_idx: list[int] = []

    for g in scaffold_sets:
        if len(train_idx) + len(g) <= n_train_target or not train_idx:
            train_idx.extend(g)
        elif len(val_idx) + len(g) <= n_val or not val_idx:
            val_idx.extend(g)
        else:
            test_idx.extend(g)

    # Guarantee non-empty test set on tiny datasets with huge single scaffolds
    if not test_idx and len(val_idx) >= 2:
        test_idx.append(val_idx.pop())
    elif not test_idx and len(train_idx) >= 3:
        test_idx.append(train_idx.pop())

    return np.array(train_idx, dtype=int), np.array(val_idx, dtype=int), np.array(test_idx, dtype=int)


def random_split(
    n: int,
    val_size: float = 0.1,
    test_size: float = 0.2,
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    perm = rng.permutation(n)
    n_test = max(1, int(round(n * test_size)))
    n_val = max(1, int(round(n * val_size)))
    test_idx = perm[:n_test]
    val_idx = perm[n_test : n_test + n_val]
    train_idx = perm[n_test + n_val :]
    return train_idx, val_idx, test_idx


@dataclass
class ActivityCliffPair:
    idx_a: int
    idx_b: int
    tanimoto: float
    delta_pactivity: float
    same_scaffold: bool


def detect_activity_cliffs(
    smiles_list: list[str],
    y: np.ndarray,
    tanimoto_threshold: float = 0.70,
    delta_pactivity: float = 1.0,
    radius: int = 2,
    nbits: int = 2048,
) -> tuple[np.ndarray, list[ActivityCliffPair]]:
    """Flag molecules participating in MoleculeACE-style activity cliff pairs.

    A pair (i, j) is considered an activity cliff when:
    - Morgan/ECFP Tanimoto similarity >= `tanimoto_threshold`
    - |y[i] - y[j]| >= `delta_pactivity` (e.g., >= 10-fold potency shift on pIC50 scale)
    """
    n = len(smiles_list)
    fps = []
    scaffolds = []
    gen = AllChem.GetMorganGenerator(radius=radius, fpSize=nbits) if hasattr(AllChem, "GetMorganGenerator") else None
    for smi in smiles_list:
        mol = Chem.MolFromSmiles(smi)
        if mol is None:
            fps.append(None)
            scaffolds.append("")
            continue
        if gen is not None:
            fps.append(gen.GetFingerprint(mol))
        else:
            fps.append(AllChem.GetMorganFingerprintAsBitVect(mol, radius, nBits=nbits))
        scaffolds.append(bemis_murcko_scaffold(smi))

    cliff_mask = np.zeros(n, dtype=bool)
    pairs: list[ActivityCliffPair] = []
    for i in range(n):
        if fps[i] is None:
            continue
        valid_j = [j for j in range(i + 1, n) if fps[j] is not None]
        if not valid_j:
            continue
        sims = DataStructs.BulkTanimotoSimilarity(fps[i], [fps[j] for j in valid_j])
        for j, sim in zip(valid_j, sims):
            if sim >= tanimoto_threshold:
                dy = float(abs(y[i] - y[j]))
                if dy >= delta_pactivity:
                    cliff_mask[i] = True
                    cliff_mask[j] = True
                    pairs.append(
                        ActivityCliffPair(
                            idx_a=i,
                            idx_b=j,
                            tanimoto=float(sim),
                            delta_pactivity=dy,
                            same_scaffold=(scaffolds[i] == scaffolds[j] and scaffolds[i] != ""),
                        )
                    )
    return cliff_mask, pairs
