"""Smoke tests for scaffold splitting, activity cliffs, graph builder, and epitope scoring."""

from __future__ import annotations

import unittest
import numpy as np
import pandas as pd

from src.baba_epitope.scoring import MultiEpitopeConstruct, score_epitope_candidates
from src.baba_epitope.structural_patch import _align_index_map, find_interface_residues
from src.urease_qsar.baseline import compute_metrics
from src.urease_qsar.features import build_molecular_graph_dict
from src.urease_qsar.interfaces import ChempropDMPNNProvider, MorganPhyschemProvider, PocketComplexGraph, StubEGNNPocketScorer
from src.urease_qsar.splits import bemis_murcko_scaffold, detect_activity_cliffs, scaffold_split
from src.urease_qsar.stage2_eval import _tune_threshold


class TestPipelineSmoke(unittest.TestCase):
    def test_scaffold_split_no_overlap(self) -> None:
        smiles = [
            "CC(=O)NO",
            "CCC(=O)NO",
            "c1ccc(NC(=S)N)cc1",
            "c1ccc(NC(=S)NC)cc1",
            "c1ccc2[nH]cnc2c1",
            "Cc1ccc2[nH]cnc2c1",
            "c1ccncc1",
            "c1ccc(S(=O)(=O)N)cc1",
            "c1ccc(O)c(O)c1",
            "O=C(O)c1ccccc1",
        ]
        tr, va, te = scaffold_split(smiles, val_size=0.2, test_size=0.2, seed=42)
        self.assertEqual(len(set(tr) & set(te)), 0)
        self.assertEqual(len(tr) + len(va) + len(te), len(smiles))
        # Ensure acyclic vs ring scaffold properly grouped
        self.assertEqual(bemis_murcko_scaffold("CC(=O)NO"), bemis_murcko_scaffold("CCC(=O)NO"))

    def test_activity_cliff_detection_and_metrics(self) -> None:
        smiles = [
            "c1ccc(NC(=S)Nc2ccccc2)cc1",
            "c1ccc(NC(=S)Nc2ccc(Cl)cc2)cc1",
            "CC(=O)NO",
            "O=C(O)CCCCCC(=O)NO",
        ]
        y = np.array([4.0, 6.2, 5.1, 5.2], dtype=np.float32)
        mask, pairs = detect_activity_cliffs(smiles, y, tanimoto_threshold=0.5, delta_pactivity=1.0)
        self.assertTrue(len(pairs) >= 1)
        m = compute_metrics(y, y + 0.1, cliff_mask=mask)
        self.assertAlmostEqual(m["RMSE"], 0.1, places=3)
        self.assertIsNotNone(m["RMSE_cliff"])

    def test_features_and_interfaces(self) -> None:
        prov = MorganPhyschemProvider(nbits=128)
        X = prov.encode(["CC(=O)NO", "c1ccc2[nH]cnc2c1"])
        self.assertEqual(X.shape[0], 2)
        g = build_molecular_graph_dict("CC(=O)NO")
        self.assertEqual(g["x"].shape[0], 5)
        self.assertEqual(g["edge_index"].shape[0], 2)
        with self.assertRaises(NotImplementedError):
            ChempropDMPNNProvider().encode(["CC(=O)NO"])
        pg = PocketComplexGraph(
            coords=np.zeros((2, 3), dtype=np.float32),
            node_features=np.zeros((2, 4), dtype=np.float32),
            edge_index=np.array([[0, 1], [1, 0]], dtype=np.int64),
            edge_attr=np.zeros((2, 2), dtype=np.float32),
            meta={"pdb_id": "6ZJA"},
        )
        with self.assertRaises(NotImplementedError):
            StubEGNNPocketScorer().score(pg)

    def test_epitope_scoring_and_assembly(self) -> None:
        df = pd.DataFrame(
            {
                "linear_sequence": ["IFGFNALVDR", "IFGFNALVDR", "NGDGKLMNPQRS", "KPEVTHQSTKD"],
                "qualitative_measure": ["Positive", "Positive", "Positive", "Positive"],
                "parent_source_antigen_name": ["UreB", "UreB", "BabA", "BabA"],
            }
        )
        ranked = score_epitope_candidates(df)
        self.assertEqual(len(ranked), 3)
        self.assertIn("composite_score", ranked.columns)
        c = MultiEpitopeConstruct(adjuvant="ADJ", epitopes=ranked["sequence"].tolist()[:2])
        self.assertTrue(c.assemble().startswith("ADJEAAAK"))

    def test_stage2_helpers(self) -> None:
        # Threshold tuning sanity check
        y_val = np.array([3.5, 4.0, 5.5, 6.2], dtype=np.float32)
        pred_val = np.array([3.6, 4.1, 5.2, 6.0], dtype=np.float32)
        t = _tune_threshold(y_val, pred_val, active_threshold=5.0)
        self.assertGreater(t, 4.0)
        self.assertLess(t, 5.5)

        # k-mer index mapping & interface contact helper
        ref = "ACDEFGHIKLMNPQRSTVWY"
        qry = "XXACDEFGHIKLMNPQRSTVWY"
        m = _align_index_map(ref, qry, k=6)
        self.assertEqual(m[2], 0)
        self.assertEqual(m[10], 8)
        chain = {10: ("A", [np.array([0.0, 0.0, 0.0], dtype=np.float32)]), 11: ("G", [np.array([10.0, 0.0, 0.0], dtype=np.float32)])}
        partner = np.array([[2.0, 0.0, 0.0]], dtype=np.float32)
        self.assertEqual(find_interface_residues(chain, partner, cutoff_A=4.5), [10])


if __name__ == "__main__":
    unittest.main()
