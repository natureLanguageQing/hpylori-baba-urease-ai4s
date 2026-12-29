#!/usr/bin/env python3
"""Stage-4A (Cloud/GitHub Actions):
1. Prepare 9S33 (2026-09, 1.95 A) H. pylori Urease bi-nickel active-site receptor (Chain B + KCX219 + 2x Ni2+).
2. Re-dock co-crystal ligand FIA from scratch (RDKit ETKDGv3 SMILES -> Vina) and validate RMSD < 2.0 A.
3. Batch-dock:
   - Whole-cell CHEMBL612600 MIC/IC50 overlapping Urease inhibitors (enzyme IC50 -> whole-cell MIC translation)
   - Top-15 high-QED non-hydroxamic acid Urease inhibitors (sulfonamide / benzimidazole / catechol / etc.)
4. Compute docking affinity (kcal/mol), ligand-to-Ni2+ coordination distance (A), and correlation with pIC50 / QED.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from rdkit import Chem  # noqa: E402
from rdkit.Chem import QED, AllChem, rdMolAlign  # noqa: E402
from scipy.optimize import linear_sum_assignment  # noqa: E402
from scipy.stats import pearsonr, spearmanr  # noqa: E402
from vina import Vina  # noqa: E402

from src.data.fetch_chembl import ChEMBLClient  # noqa: E402
from src.urease_qsar.features import UREASE_WARHEAD_SMARTS  # noqa: E402

# Co-crystal FIA SMILES from RCSB 9S33:
# 2-{[4-(4-fluorophenyl)-5-(1H-indol-3-yl)-4H-1,2,4-triazol-3-yl]sulfanyl}-N-hydroxyacetamide
FIA_SMILES = "O=C(NO)CSc1nnc(-c2c[nH]c3ccccc23)n1-c1ccc(F)cc1"


def prepare_9s33_receptor(pdb_path: Path, work_dir: Path) -> dict[str, Any]:
    """Extract Chain B protein + KCX219 + active-site NI ions; convert to PDBQT with explicit Ni->Zn Vina surrogate."""
    rec_pdb = work_dir / "receptor_9s33_B.pdb"
    rec_pdbqt = work_dir / "receptor_9s33_B.pdbqt"
    fia_pdb = work_dir / "native_FIA.pdb"

    fia_lines: list[str] = []
    fia_coords: list[np.ndarray] = []
    ni_lines: list[tuple[np.ndarray, str]] = []
    prot_lines: list[str] = []

    with pdb_path.open("r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            rec = line[:6].strip()
            if rec not in ("ATOM", "HETATM"):
                continue
            resname = line[17:20].strip()
            chain = line[21].strip()
            if chain != "B":
                continue
            x, y, z = float(line[30:38]), float(line[38:46]), float(line[46:54])
            coord = np.array([x, y, z], dtype=np.float64)
            if rec == "HETATM" and resname == "FIA":
                fia_lines.append(line)
                elem = (line[76:78].strip() or line[12:16].strip()[0]).upper()
                if elem != "H":
                    fia_coords.append(coord)
            elif rec == "HETATM" and resname == "NI":
                ni_lines.append((coord, line))
            elif rec == "ATOM":
                prot_lines.append(line)
            elif rec == "HETATM" and resname == "KCX":
                # Keep carbamylated lysine KCX219 as ATOM so obabel preserves it in the rigid receptor
                prot_lines.append("ATOM  " + line[6:])

    if not fia_coords:
        raise RuntimeError("Co-crystal ligand FIA not found in 9S33.pdb Chain B")

    fia_arr = np.vstack(fia_coords)
    box_center = fia_arr.mean(axis=0)

    # Keep only the 2 active-site NI ions within 8 A of FIA
    active_ni = [c for c, _ in ni_lines if float(np.min(np.linalg.norm(fia_arr - c, axis=1))) < 8.0]
    if len(active_ni) != 2:
        raise RuntimeError(f"Expected 2 active-site NI ions near FIA, found {len(active_ni)}")

    rec_pdb.write_text("".join(prot_lines) + "END\n", encoding="utf-8")
    fia_pdb.write_text("".join(fia_lines) + "END\n", encoding="utf-8")

    # Convert protein + KCX219 to PDBQT using OpenBabel
    cmd = ["obabel", str(rec_pdb), "-O", str(rec_pdbqt), "-xr", "-xh", "--partialcharge", "gasteiger"]
    subprocess.run(cmd, check=True, capture_output=True, text=True)

    # Append 2 active-site Ni2+ ions as divalent metal surrogate 'Zn' (AutoDock Vina 1.2 built-in metal type)
    pdbqt_lines = [ln for ln in rec_pdbqt.read_text(encoding="utf-8").splitlines() if not ln.startswith("END")]
    for idx, c in enumerate(active_ni, start=1):
        serial = 90000 + idx
        metal_line = (
            f"HETATM{serial:5d} NI   NI  B{900+idx:4d}    "
            f"{c[0]:8.3f}{c[1]:8.3f}{c[2]:8.3f}  1.00  0.00    +2.000 Zn"
        )
        pdbqt_lines.append(metal_line)
    rec_pdbqt.write_text("\n".join(pdbqt_lines) + "\n", encoding="utf-8")

    return {
        "receptor_pdbqt": rec_pdbqt,
        "native_fia_pdb": fia_pdb,
        "box_center": [round(float(v), 3) for v in box_center],
        "ni_coords": np.vstack(active_ni),
        "metal_surrogate_note": "Active-site 2x Ni2+ retained at crystal coordinates with AutoDock Vina Zn (+2.0) surrogate type",
    }


def smiles_to_pdbqt(smiles: str, out_pdbqt: Path, seed: int = 42) -> bool:
    """Generate fresh 3D conformer via RDKit ETKDGv3 + MMFF94 and write PDBQT via Meeko (fallback: obabel)."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return False
    mol = Chem.AddHs(mol)
    params = AllChem.ETKDGv3()
    params.randomSeed = seed
    if AllChem.EmbedMolecule(mol, params) != 0:
        if AllChem.EmbedMolecule(mol, AllChem.ETKDGv3()) != 0:
            return False
    try:
        AllChem.MMFFOptimizeMolecule(mol, maxIters=300)
    except Exception:
        try:
            AllChem.UFFOptimizeMolecule(mol, maxIters=300)
        except Exception:
            pass

    try:
        from meeko import MoleculePreparation, PDBQTWriterLegacy  # type: ignore

        prep = MoleculePreparation()
        mol_setups = prep.prepare(mol)
        pdbqt_str, is_ok, _ = PDBQTWriterLegacy.write_string(mol_setups[0])
        if is_ok and pdbqt_str.strip():
            out_pdbqt.write_text(pdbqt_str, encoding="utf-8")
            return True
    except Exception:
        pass

    # Fallback to obabel from SDF
    sdf_tmp = out_pdbqt.with_suffix(".sdf")
    w = Chem.SDWriter(str(sdf_tmp))
    w.write(mol)
    w.close()
    res = subprocess.run(["obabel", str(sdf_tmp), "-O", str(out_pdbqt), "--partialcharge", "gasteiger"], capture_output=True)
    return res.returncode == 0 and out_pdbqt.exists() and out_pdbqt.stat().st_size > 100


def parse_pdbqt_first_pose_heavy(pdbqt_text: str) -> tuple[list[str], np.ndarray]:
    """Parse heavy-atom elements and coordinates of MODEL 1 from Vina PDBQT string."""
    ad_to_elem = {
        "A": "C", "C": "C",
        "N": "N", "NA": "N", "NS": "N",
        "O": "O", "OA": "O", "OS": "O",
        "S": "S", "SA": "S",
        "F": "F", "P": "P", "I": "I",
        "CL": "CL", "BR": "BR",
        "H": "H", "HD": "H", "HS": "H",
    }
    elems: list[str] = []
    coords: list[list[float]] = []
    in_model = False
    for line in pdbqt_text.splitlines():
        if line.startswith("MODEL 1"):
            in_model = True
            continue
        if in_model and line.startswith("ENDMDL"):
            break
        if line.startswith(("ATOM", "HETATM")):
            atype = line[77:79].strip().upper()
            aname = line[12:16].strip().upper()
            elem = ad_to_elem.get(atype, atype[0] if atype else aname[0])
            if elem == "H":
                continue
            elems.append(elem)
            coords.append([float(line[30:38]), float(line[38:46]), float(line[46:54])])
    return elems, np.asarray(coords, dtype=np.float64)


def parse_pdb_heavy(pdb_path: Path) -> tuple[list[str], np.ndarray]:
    elems, coords = [], []
    for line in pdb_path.read_text(encoding="utf-8").splitlines():
        if line.startswith(("ATOM", "HETATM")):
            elem = (line[76:78].strip() or line[12:16].strip()[0]).upper()
            if elem == "H":
                continue
            elems.append(elem)
            coords.append([float(line[30:38]), float(line[38:46]), float(line[46:54])])
    return elems, np.asarray(coords, dtype=np.float64)


def element_hungarian_rmsd(elems_a: list[str], coords_a: np.ndarray, elems_b: list[str], coords_b: np.ndarray) -> float | None:
    """Symmetry-tolerant minimum heavy-atom RMSD matching atoms by element via Hungarian assignment."""
    if len(elems_a) != len(elems_b) or len(elems_a) == 0:
        return None
    sq_dists = []
    for el in sorted(set(elems_a)):
        ia = [i for i, e in enumerate(elems_a) if e == el]
        ib = [i for i, e in enumerate(elems_b) if e == el]
        if len(ia) != len(ib):
            return None
        ca, cb = coords_a[ia], coords_b[ib]
        cost = np.sum((ca[:, None, :] - cb[None, :, :]) ** 2, axis=-1)
        r_ind, c_ind = linear_sum_assignment(cost)
        sq_dists.extend(cost[r_ind, c_ind].tolist())
    return round(float(np.sqrt(np.mean(sq_dists))), 3)


def dock_ligand(
    vina_obj: Vina,
    smiles: str,
    ni_coords: np.ndarray,
    tmp_dir: Path,
    tag: str,
    exhaustiveness: int = 8,
    n_poses: int = 5,
) -> dict[str, Any]:
    lig_pdbqt = tmp_dir / f"{tag}.pdbqt"
    if not smiles_to_pdbqt(smiles, lig_pdbqt):
        return {"ok": False, "error": "3D/PDBQT prep failed"}
    try:
        vina_obj.set_ligand_from_file(str(lig_pdbqt))
        vina_obj.dock(exhaustiveness=exhaustiveness, n_poses=n_poses)
        energies = vina_obj.energies(n_poses=n_poses)
        best_kcal = float(energies[0][0])
        poses_str = vina_obj.poses(n_poses=n_poses)
        elems, coords = parse_pdbqt_first_pose_heavy(poses_str)
        min_ni_d = float(np.min(np.linalg.norm(coords[:, None, :] - ni_coords[None, :, :], axis=-1))) if len(coords) > 0 else None
        return {
            "ok": True,
            "best_vina_kcal": round(best_kcal, 3),
            "min_ni_dist_A": round(min_ni_d, 3) if min_ni_d is not None else None,
            "poses_pdbqt": poses_str,
            "pose1_elems": elems,
            "pose1_coords": coords,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def fetch_whole_cell_mic_map(hp_df: pd.DataFrame) -> dict[str, dict[str, Any]]:
    client = ChEMBLClient(timeout=30)
    mids = hp_df["molecule_chembl_id"].dropna().unique().tolist()
    mic_map: dict[str, list[dict[str, Any]]] = {}
    for start in range(0, len(mids), 40):
        chunk = mids[start : start + 40]
        try:
            data = client._get_json(
                "activity.json",
                {
                    "target_chembl_id": "CHEMBL612600",
                    "molecule_chembl_id__in": ",".join(chunk),
                    "standard_type__in": "MIC,IC50",
                    "limit": 200,
                },
            )
            for a in data.get("activities", []):
                mid = a.get("molecule_chembl_id")
                val = pd.to_numeric(a.get("standard_value"), errors="coerce")
                if mid and pd.notna(val):
                    mic_map.setdefault(mid, []).append(
                        {
                            "type": a.get("standard_type"),
                            "relation": a.get("standard_relation"),
                            "value": float(val),
                            "units": a.get("standard_units"),
                        }
                    )
        except Exception:
            continue
    out: dict[str, dict[str, Any]] = {}
    for mid, recs in mic_map.items():
        # Pick best (lowest) reported value
        best = min(recs, key=lambda r: r["value"])
        out[mid] = best
    return out


def main() -> None:
    out_dir = ROOT / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    pdb_9s33 = ROOT / "data" / "structures" / "9S33.pdb"
    hp_df = pd.read_csv(ROOT / "data" / "curated" / "chembl_hp_urease_curated_unique.csv")

    with tempfile.TemporaryDirectory() as tmp:
        work_dir = Path(tmp)
        print("[1/4] Preparing 9S33 Chain B bi-nickel receptor...")
        rec = prepare_9s33_receptor(pdb_9s33, work_dir)
        print(f"  Box center: {rec['box_center']}")

        v = Vina(sf_name="vina", cpu=0, seed=42, verbosity=0)
        v.set_receptor(str(rec["receptor_pdbqt"]))
        v.compute_vina_maps(center=rec["box_center"], box_size=[20.0, 20.0, 20.0])

        print("[2/4] Re-docking co-crystal ligand FIA from scratch (RDKit ETKDGv3 -> Vina, exhaustiveness=16)...")
        fia_res = dock_ligand(v, FIA_SMILES, rec["ni_coords"], work_dir, "FIA_redock", exhaustiveness=16, n_poses=9)
        nat_elems, nat_coords = parse_pdb_heavy(rec["native_fia_pdb"])

        # Check best RMSD across top-1 and top-9 poses
        best_pose1_rmsd = None
        best_top9_rmsd = None
        if fia_res.get("ok"):
            best_pose1_rmsd = element_hungarian_rmsd(nat_elems, nat_coords, fia_res["pose1_elems"], fia_res["pose1_coords"])
            # Also check all models in poses_pdbqt
            models = fia_res["poses_pdbqt"].split("ENDMDL")
            rmsds = []
            for m_txt in models:
                if "ATOM" in m_txt or "HETATM" in m_txt:
                    el, co = parse_pdbqt_first_pose_heavy("MODEL 1\n" + m_txt + "\nENDMDL")
                    r = element_hungarian_rmsd(nat_elems, nat_coords, el, co)
                    if r is not None:
                        rmsds.append(r)
            best_top9_rmsd = min(rmsds) if rmsds else best_pose1_rmsd

        redock_summary = {
            "ligand": "FIA (9S33 co-crystal)",
            "ok": fia_res.get("ok", False),
            "top1_vina_kcal": fia_res.get("best_vina_kcal"),
            "top1_min_ni_dist_A": fia_res.get("min_ni_dist_A"),
            "top1_heavy_rmsd_A": best_pose1_rmsd,
            "best_of_9_heavy_rmsd_A": best_top9_rmsd,
            "gate_rmsd_lt_2A_pass": (best_pose1_rmsd is not None and best_pose1_rmsd < 2.0),
            "metal_surrogate_note": rec["metal_surrogate_note"],
        }
        print("  FIA Redock Summary:", redock_summary)

        print("[3/4] Selecting whole-cell MIC overlap molecules + Top-15 high-QED non-hydroxamic inhibitors...")
        mic_map = fetch_whole_cell_mic_map(hp_df)
        ha_pat = Chem.MolFromSmarts(UREASE_WARHEAD_SMARTS["hydroxamic_acid"])
        sulf_pat = Chem.MolFromSmarts(UREASE_WARHEAD_SMARTS["sulfonamide"])
        benz_pat = Chem.MolFromSmarts(UREASE_WARHEAD_SMARTS["benzimidazole"])

        hp_df["qed"] = hp_df["clean_smiles"].map(lambda s: round(float(QED.qed(Chem.MolFromSmiles(s))), 3))
        hp_df["is_hydroxamic"] = hp_df["clean_smiles"].map(lambda s: bool(Chem.MolFromSmiles(s).HasSubstructMatch(ha_pat)))
        hp_df["warhead_tag"] = hp_df["clean_smiles"].map(
            lambda s: "hydroxamic"
            if Chem.MolFromSmiles(s).HasSubstructMatch(ha_pat)
            else (
                "sulfonamide"
                if Chem.MolFromSmiles(s).HasSubstructMatch(sulf_pat)
                else ("benzimidazole" if Chem.MolFromSmiles(s).HasSubstructMatch(benz_pat) else "other_non_HA")
            )
        )
        hp_df["has_mic_overlap"] = hp_df["molecule_chembl_id"].isin(mic_map)

        mic_subset = hp_df[hp_df["has_mic_overlap"]].copy()
        mic_subset["selection_group"] = "whole_cell_MIC_overlap"

        non_ha = hp_df[(~hp_df["is_hydroxamic"]) & (hp_df["pactivity"] >= 5.0)].copy()
        non_ha["qed_potency"] = non_ha["qed"] * non_ha["pactivity"]
        non_ha_top = non_ha.sort_values("qed_potency", ascending=False).head(15).copy()
        non_ha_top["selection_group"] = "non_HA_high_QED"

        batch_df = pd.concat([mic_subset, non_ha_top], ignore_index=True).drop_duplicates(subset=["molecule_chembl_id"])
        print(f"[4/4] Batch docking {len(batch_df)} priority molecules into 9S33 (exhaustiveness=8)...")

        dock_rows = []
        for idx, row in batch_df.iterrows():
            mid = str(row["molecule_chembl_id"])
            res = dock_ligand(v, row["clean_smiles"], rec["ni_coords"], work_dir, f"lig_{idx}_{mid}", exhaustiveness=8, n_poses=5)
            mic_info = mic_map.get(mid)
            dock_rows.append(
                {
                    "molecule_chembl_id": mid,
                    "selection_group": row["selection_group"],
                    "warhead_tag": row["warhead_tag"],
                    "pactivity_enzyme": round(float(row["pactivity"]), 3),
                    "qed": float(row["qed"]),
                    "whole_cell_assay": f"{mic_info['type']} {mic_info['relation']}{mic_info['value']} {mic_info['units']}" if mic_info else "N/A",
                    "vina_kcal": res.get("best_vina_kcal"),
                    "min_ni_dist_A": res.get("min_ni_dist_A"),
                    "dock_ok": res.get("ok", False),
                    "clean_smiles": row["clean_smiles"],
                }
            )

    res_df = pd.DataFrame(dock_rows).sort_values("vina_kcal", ascending=True, na_position="last").reset_index(drop=True)
    res_df.to_csv(out_dir / "stage4a_docking_table.csv", index=False)

    valid = res_df.dropna(subset=["vina_kcal", "pactivity_enzyme"])
    corr_stats = {}
    if len(valid) >= 5:
        # Note: more negative Vina kcal/mol = stronger predicted binding, so negative correlation with pIC50 is favorable
        corr_stats = {
            "n_docked_ok": len(valid),
            "spearman_vina_vs_pIC50": round(float(spearmanr(-valid["vina_kcal"], valid["pactivity_enzyme"]).statistic), 4),
            "pearson_vina_vs_pIC50": round(float(pearsonr(-valid["vina_kcal"], valid["pactivity_enzyme"]).statistic), 4),
            "mean_vina_kcal": round(float(valid["vina_kcal"].mean()), 3),
            "mean_min_ni_dist_A": round(float(valid["min_ni_dist_A"].dropna().mean()), 3),
        }

    report = {
        "redocking_9s33_FIA": redock_summary,
        "batch_docking_stats": corr_stats,
        "top10_docked_candidates": res_df.head(10).to_dict(orient="records"),
    }
    (out_dir / "stage4a_docking_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    disp_cols = ["molecule_chembl_id", "selection_group", "warhead_tag", "pactivity_enzyme", "qed", "whole_cell_assay", "vina_kcal", "min_ni_dist_A"]
    md_lines = [
        "# Stage-4A: 9S33 Bi-Nickel Re-Docking & Priority Candidate Screening Report",
        f"- **Co-crystal `FIA` Re-docking (`9S33` 1.95 Å)**: Vina = **`{redock_summary['top1_vina_kcal']} kcal/mol`**, Top-1 Heavy RMSD = **`{redock_summary['top1_heavy_rmsd_A']} Å`** (Best-of-9 = **`{redock_summary['best_of_9_heavy_rmsd_A']} Å`**), Ni²⁺ dist = **`{redock_summary['top1_min_ni_dist_A']} Å`**, Gate (<2.0 Å): **`{redock_summary['gate_rmsd_lt_2A_pass']}`**",
        f"- **Batch Docking**: {corr_stats.get('n_docked_ok', 0)} priority molecules docked | Spearman(-Vina, pIC50) = **`{corr_stats.get('spearman_vina_vs_pIC50')}`** | Mean Ni²⁺ dist = **`{corr_stats.get('mean_min_ni_dist_A')} Å`**",
        f"- *Note*: {rec['metal_surrogate_note']}",
        "",
        "## Top 15 Docked Candidates (Whole-Cell MIC Overlap + High-QED Non-Hydroxamic)",
        res_df[disp_cols].head(15).to_markdown(index=False),
    ]
    md_text = "\n".join(md_lines) + "\n"
    (out_dir / "stage4a_summary.md").write_text(md_text, encoding="utf-8")
    print(md_text)

    gh_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if gh_summary:
        with open(gh_summary, "a", encoding="utf-8") as f:
            f.write(md_text + "\n")


if __name__ == "__main__":
    main()
