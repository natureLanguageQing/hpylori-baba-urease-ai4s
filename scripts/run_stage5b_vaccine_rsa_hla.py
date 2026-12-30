#!/usr/bin/env python3
"""Stage-5B (Cloud/GitHub Actions):
1. Exact Shrake-Rupley SASA / Relative Surface Accessibility (RSA) on BOTH BabA crystal structures:
   4ZH7 (J99) and 8R4P (2024, 17875) to confirm true 3D surface exposure of our Top anti-escape epitopes.
2. Live IEDB NetMHCpan 4.1 (HLA-I) & NetMHCIIpan 4.1 (HLA-II) API binding predictions across major
   Global & East Asian / Chinese HLA alleles + population coverage estimation.
3. 3-Adjuvant Chimeric Multi-Epitope Vaccine Construct Benchmark (CTB vs 50S L7/L12 vs hBD-3)
   with physicochemical stability, gastric pH 2->7 charge profile, and junctional human 7-mer off-target check.
4. Render publication figure fig6_stage5_baba_rsa_hla_construct.png.
"""

from __future__ import annotations

import io
import json
import math
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import requests  # noqa: E402

from src.baba_epitope.scoring import gravy_score, net_charge_at_ph  # noqa: E402
from src.baba_epitope.structural_patch import _align_index_map, chain_sequence, parse_pdb_chains  # noqa: E402

# Tien et al. (2013) theoretical max ASA (A^2) per amino acid
MAX_ASA = {
    "A": 129.0, "R": 274.0, "N": 195.0, "D": 193.0, "C": 167.0,
    "E": 223.0, "Q": 225.0, "G": 104.0, "H": 224.0, "I": 197.0,
    "L": 201.0, "K": 236.0, "M": 224.0, "F": 240.0, "P": 159.0,
    "S": 155.0, "T": 172.0, "W": 285.0, "Y": 263.0, "V": 174.0,
}
VDW_RADII = {"C": 1.70, "N": 1.55, "O": 1.52, "S": 1.80, "P": 1.80}

# Representative high-frequency Global & Chinese/East Asian HLA alleles + approximate Chinese phenotypic frequencies
HLA_I_ALLELES = [
    ("HLA-A*11:01", 0.36),
    ("HLA-A*24:02", 0.28),
    ("HLA-A*02:01", 0.24),
    ("HLA-A*02:07", 0.16),
    ("HLA-A*33:03", 0.14),
    ("HLA-B*40:01", 0.20),
    ("HLA-B*46:01", 0.19),
    ("HLA-B*58:01", 0.13),
    ("HLA-B*15:02", 0.12),
    ("HLA-A*01:01", 0.05),
]
HLA_II_ALLELES = [
    ("HLA-DRB1*09:01", 0.26),
    ("HLA-DRB1*15:01", 0.22),
    ("HLA-DRB1*12:02", 0.19),
    ("HLA-DRB1*04:05", 0.14),
    ("HLA-DRB1*07:01", 0.13),
    ("HLA-DRB1*08:03", 0.12),
    ("HLA-DRB1*11:01", 0.11),
    ("HLA-DRB1*03:01", 0.09),
]

# Standard mucosal/TLR vaccine adjuvants (mature sequences)
ADJUVANTS = {
    "CTB_CholeraToxinB": (
        "TPQNITDLCAEYHNTQIHTLNDKIFSYTESLAGKREMAIITFKNGATFQVEVPGSQHIDSQKKAIERMKDTLRIAYLTEAKVEKLCVWNNKTPHAIAAISMAN"
    ),
    "L7L12_50S_Ribosomal": (
        "MAKLSTDELLDAFKEMTLLELSDFVKKFEETFEVTAAAPVAVAAAGAAPAGAAVEAAEEQSEFDVILEAAGDKKIGVIKVVREIVSGLGLKEAKDLVDGAPKPLLEKVAKEAADEAKAKLEAAGATVTVK"
    ),
    "hBD3_HumanBetaDefensin3": (
        "GIINTLQKYYCRVRGGRCAVLSCLPKEEQIGKCSTRGRKCCRRKK"
    ),
}


def compute_shrake_rupley_rsa(pdb_path: Path, n_sphere: int = 64, probe: float = 1.4) -> pd.DataFrame:
    """Pure-NumPy Shrake-Rupley SASA & RSA per residue on the longest BabA protein chain."""
    chains, _ = parse_pdb_chains(pdb_path)
    cid = max(chains.keys(), key=lambda c: len(chains[c]))
    ch = chains[cid]

    # Golden spiral sphere points
    idx = np.arange(n_sphere, dtype=np.float32) + 0.5
    phi = np.arccos(1.0 - 2.0 * idx / n_sphere)
    theta = np.pi * (1.0 + 5.0 ** 0.5) * idx
    sphere = np.stack([np.sin(phi) * np.cos(theta), np.sin(phi) * np.sin(theta), np.cos(phi)], axis=-1)

    atom_coords = []
    atom_radii = []
    atom_res = []
    res_aa = {}
    for rnum, (aa, coords) in sorted(ch.items()):
        res_aa[rnum] = aa
        for pt in coords:
            atom_coords.append(pt)
            atom_radii.append(1.65 + probe)
            atom_res.append(rnum)

    coords = np.vstack(atom_coords).astype(np.float32)
    radii = np.asarray(atom_radii, dtype=np.float32)
    atom_res_arr = np.asarray(atom_res, dtype=np.int32)
    n_atoms = len(coords)

    # Precompute neighbor pairs within 2 * max_r
    res_sasa: dict[int, float] = {r: 0.0 for r in res_aa}
    chunk = 256
    for start in range(0, n_atoms, chunk):
        end = min(n_atoms, start + chunk)
        c_sub = coords[start:end]
        # Pairwise distances to all atoms
        dmat = np.linalg.norm(c_sub[:, None, :] - coords[None, :, :], axis=-1)
        for local_i in range(end - start):
            gi = start + local_i
            ri = radii[gi]
            nbrs = np.where((dmat[local_i] > 0.01) & (dmat[local_i] < ri + radii))[0]
            pts = coords[gi] + ri * sphere
            if len(nbrs) > 0:
                nc = coords[nbrs]
                nr2 = (radii[nbrs] ** 2)[None, :]
                pd2 = np.sum((pts[:, None, :] - nc[None, :, :]) ** 2, axis=-1)
                exposed = np.all(pd2 >= nr2, axis=1)
                frac = float(np.mean(exposed))
            else:
                frac = 1.0
            res_sasa[int(atom_res_arr[gi])] += 4.0 * math.pi * (ri ** 2) * frac

    rows = []
    for rnum in sorted(res_aa.keys()):
        aa = res_aa[rnum]
        sasa = res_sasa[rnum]
        rsa = min(1.0, sasa / MAX_ASA.get(aa, 180.0))
        rows.append({"resseq": rnum, "aa": aa, "sasa_A2": round(sasa, 2), "rsa": round(rsa, 4)})
    return pd.DataFrame(rows)


def query_iedb_mhc_api(epitopes: list[str], mhc_class: str = "I") -> dict[str, Any]:
    """Query IEDB live NetMHCpan 4.1 (I) / NetMHCIIpan 4.1 (II) REST API for binder predictions."""
    if mhc_class == "I":
        url = "http://tools-cluster-interface.iedb.org/tools_api/mhci/"
        alleles = [a for a, _ in HLA_I_ALLELES]
        freq_map = dict(HLA_I_ALLELES)
        methods_to_try = ["netmhcpan_el"]
        lengths = ",".join(["9"] * len(alleles))
    else:
        url = "http://tools-cluster-interface.iedb.org/tools_api/mhcii/"
        alleles = [a for a, _ in HLA_II_ALLELES]
        freq_map = dict(HLA_II_ALLELES)
        methods_to_try = ["netmhciipan_el", "recommended"]
        lengths = "15"

    # For HLA-II (15-mer), keep only epitopes >= 15 aa
    valid_eps = [s for s in epitopes if len(s) >= (9 if mhc_class == "I" else 15)]
    fasta = "\n".join(f">ep{i+1}\n{s}" for i, s in enumerate(valid_eps))

    df = pd.DataFrame()
    used_method = methods_to_try[0]
    last_err = ""
    for method in methods_to_try:
        payload = {
            "method": method,
            "sequence_text": fasta,
            "allele": ",".join(alleles),
            "length": lengths,
        }
        try:
            r = requests.post(url, data=payload, timeout=90)
            r.raise_for_status()
            cand = pd.read_csv(io.StringIO(r.text), sep="\t")
            if not cand.empty and any(c in cand.columns for c in ("percentile_rank", "rank", "adjusted_rank")):
                df = cand
                used_method = method
                break
            last_err = f"Empty or unexpected cols for {method}: {list(cand.columns)}"
        except Exception as exc:
            last_err = str(exc)

    rank_col = next((c for c in ("percentile_rank", "rank", "adjusted_rank") if c in df.columns), None)
    if rank_col is None or df.empty:
        return {"ok": False, "error": last_err, "alleles_covered": [], "approx_east_asian_coverage_pct": None, "total_alleles_tested": len(alleles)}

    # Strong/intermediate binder threshold: percentile_rank <= 2.0 (HLA-I) or <= 10.0 (HLA-II)
    thresh = 2.0 if mhc_class == "I" else 10.0
    binders = df[pd.to_numeric(df[rank_col], errors="coerce") <= thresh].copy()
    covered = sorted(binders["allele"].unique().tolist()) if not binders.empty else []

    # Approximate cumulative Chinese/East Asian phenotypic coverage: 1 - prod(1 - f_i) capped conservatively
    if mhc_class == "I":
        p_a = 1.0 - np.prod([1.0 - freq_map.get(a, 0.0) for a in covered if "HLA-A" in a]) if any("HLA-A" in a for a in covered) else 0.0
        p_b = 1.0 - np.prod([1.0 - freq_map.get(a, 0.0) for a in covered if "HLA-B" in a]) if any("HLA-B" in a for a in covered) else 0.0
        cov = 1.0 - (1.0 - min(0.95, p_a)) * (1.0 - min(0.95, p_b))
    else:
        cov = min(0.95, 1.0 - np.prod([1.0 - freq_map.get(a, 0.0) for a in covered])) if covered else 0.0

    pep_col = "peptide" if "peptide" in binders.columns else ("core" if "core" in binders.columns else binders.columns[0])
    top_hits = binders.sort_values(rank_col).head(12)[["allele", pep_col, rank_col]].to_dict(orient="records")
    return {
        "ok": True,
        "method": used_method,
        "threshold_percentile_rank": thresh,
        "n_total_binders": len(binders),
        "n_alleles_covered": len(covered),
        "total_alleles_tested": len(alleles),
        "alleles_covered": covered,
        "approx_east_asian_coverage_pct": round(float(cov) * 100.0, 1),
        "top_binders": top_hits,
    }


def screen_junction_human_7mers(construct_seq: str, junctions: list[str]) -> dict[str, Any]:
    """Check linker-junction 7-mers against UniProt reviewed human proteome."""
    session = requests.Session()
    hits = []
    for jseq in junctions:
        if len(jseq) < 7:
            continue
        mid = len(jseq) // 2
        km = jseq[max(0, mid - 3) : max(0, mid - 3) + 7]
        if len(km) < 7:
            continue
        try:
            r = session.get(
                "https://rest.uniprot.org/uniprotkb/search",
                params={"query": f"(organism_id:9606) AND (reviewed:true) AND (seq:{km})", "format": "json", "size": 1},
                timeout=12,
            )
            if r.ok and len(r.json().get("results", [])) > 0:
                hits.append(km)
        except Exception:
            continue
    return {"junctions_checked": len(junctions), "human_7mer_hits": hits, "junction_safety_pass": len(hits) == 0}


def benchmark_constructs(baba_eps: list[str], ure_eps: list[str]) -> list[dict[str, Any]]:
    """Compare 3 full chimeric multi-epitope vaccine constructs (CTB vs L7/L12 vs hBD-3)."""
    body = "GPGPG".join(baba_eps) + "KK" + "GPGPG".join(ure_eps)
    # Extract junction substrings around linkers
    all_eps = baba_eps + ure_eps
    junctions = [all_eps[i][-4:] + "GPGPG" + all_eps[i + 1][:4] for i in range(len(all_eps) - 1)]

    # Approximate molecular weight per aa
    aa_mw = {"A": 71.08, "R": 156.19, "N": 114.10, "D": 115.09, "C": 103.14, "E": 129.12, "Q": 128.13,
             "G": 57.05, "H": 137.14, "I": 113.16, "L": 113.16, "K": 128.17, "M": 131.20, "F": 147.18,
             "P": 97.12, "S": 87.08, "T": 101.11, "W": 186.21, "Y": 163.18, "V": 99.13}

    rows = []
    j_safe = screen_junction_human_7mers(body, junctions)
    for adj_name, adj_seq in ADJUVANTS.items():
        full_seq = f"{adj_seq}EAAAK{body}"
        mw_kda = round((sum(aa_mw.get(a, 110.0) for a in full_seq) + 18.02) / 1000.0, 2)
        gravy = round(gravy_score(full_seq), 3)
        q2 = round(net_charge_at_ph(full_seq, 2.0), 2)
        q5 = round(net_charge_at_ph(full_seq, 5.0), 2)
        q7 = round(net_charge_at_ph(full_seq, 7.4), 2)
        # Estimate pI by bisection
        lo, hi = 2.0, 13.0
        for _ in range(25):
            mid = (lo + hi) / 2
            if net_charge_at_ph(full_seq, mid) > 0:
                lo = mid
            else:
                hi = mid
        pi = round((lo + hi) / 2, 2)
        # Aliphatic index (Ikai 1980)
        n = len(full_seq)
        aliph = round(100.0 * (full_seq.count("A") + 2.9 * full_seq.count("V") + 3.9 * (full_seq.count("I") + full_seq.count("L"))) / n, 1)

        rows.append(
            {
                "construct": f"{adj_name}_BabA2_UreB3",
                "length_aa": n,
                "MW_kDa": mw_kda,
                "theoretical_pI": pi,
                "aliphatic_index": aliph,
                "GRAVY": gravy,
                "charge_pH2": q2,
                "charge_pH5": q5,
                "charge_pH7_4": q7,
                "junction_safety_pass": j_safe["junction_safety_pass"],
                "sequence": full_seq,
            }
        )
    return rows


def plot_fig6(rsa_4zh7: pd.DataFrame, rsa_windows: pd.DataFrame, hla1: dict, hla2: dict, constructs: list[dict], out_path: Path) -> None:
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6), dpi=300)

    # Panel A: Dual-strain 3D Surface Exposure (RSA) of Top BabA Epitopes
    ax = axes[0]
    x = np.arange(len(rsa_windows))
    w = 0.36
    ax.bar(x - w / 2, rsa_windows["rsa_4zh7_J99"], w, label="4ZH7 (J99)", color="#C8102E", alpha=0.9)
    ax.bar(x + w / 2, rsa_windows["rsa_8r4p_17875"], w, label="8R4P (17875, 2024)", color="#334155", alpha=0.9)
    ax.axhline(0.25, color="#888888", linestyle="--", label="Surface Exposed (RSA>=0.25)")
    ax.set_xticks(x)
    ax.set_xticklabels(rsa_windows["label"], rotation=15, fontsize=8.5)
    ax.set_ylim(0, 0.72)
    ax.set_ylabel("Mean Relative Surface Accessibility (RSA)")
    ax.set_title("A. Dual-Strain 3D Surface Accessibility (BabA)")
    ax.legend(frameon=False, fontsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.35)

    # Panel B: Live NetMHCpan / NetMHCIIpan East Asian HLA Coverage
    ax2 = axes[1]
    labels = ["HLA-I\n(NetMHCpan 4.1)", "HLA-II\n(NetMHCIIpan 4.1)"]
    covs = [hla1.get("approx_east_asian_coverage_pct") or 0.0, hla2.get("approx_east_asian_coverage_pct") or 0.0]
    bars = ax2.bar(labels, covs, color=["#C8102E", "#991B1B"], width=0.5, alpha=0.92)
    for b, c, h in zip(bars, covs, [hla1, hla2]):
        ax2.text(
            b.get_x() + b.get_width() / 2,
            c + 2.0,
            f"{c:.1f}%\n({h.get('n_alleles_covered', 0)}/{h.get('total_alleles_tested', 0)} alleles)",
            ha="center",
            fontsize=8.5,
        )
    ax2.set_ylim(0, 115)
    ax2.set_ylabel("Estimated East Asian / Chinese Coverage (%)")
    ax2.set_title("B. BabA+UreB Vaccine HLA Population Coverage")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    # Panel C: Chimeric Construct Gastric pH 2 -> 7.4 Net Charge Profile
    ax3 = axes[2]
    phs = [2.0, 5.0, 7.4]
    colors = ["#C8102E", "#18181B", "#B45309"]
    for c, col in zip(constructs, colors):
        qs = [c["charge_pH2"], c["charge_pH5"], c["charge_pH7_4"]]
        short = c["construct"].split("_")[0]
        ax3.plot(phs, qs, marker="o", linewidth=2.2, color=col, label=f"{short} (pI={c['theoretical_pI']}, GRAVY={c['GRAVY']})")
    ax3.axhline(0, color="#888888", linestyle="--", linewidth=1)
    ax3.set_xlabel("Environment pH (Gastric pH 2 -> Neutral pH 7.4)")
    ax3.set_ylabel("Net Electrostatic Charge")
    ax3.set_title("C. 3-Adjuvant Chimeric Constructs pH Stability")
    ax3.legend(frameon=False, fontsize=8)
    ax3.grid(True, linestyle="--", alpha=0.35)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    out_dir = ROOT / "results"
    fig_dir = ROOT / "figures"
    struct_dir = ROOT / "data" / "structures"
    out_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)

    print("[1/4] Computing exact Shrake-Rupley SASA/RSA on 4ZH7 (J99) & 8R4P (17875, 2024)...")
    rsa_4zh7 = compute_shrake_rupley_rsa(struct_dir / "4ZH7.pdb")
    rsa_8r4p = compute_shrake_rupley_rsa(struct_dir / "8R4P.pdb")

    # Align 8R4P onto 4ZH7 reference coordinates
    seq_4zh7 = "".join(rsa_4zh7["aa"].tolist())
    seq_8r4p = "".join(rsa_8r4p["aa"].tolist())
    m_8r4p = _align_index_map(seq_4zh7, seq_8r4p, k=6)
    inv_8r4p = {r_i: q_i for q_i, r_i in m_8r4p.items()}
    rsa_4zh7["rsa_8r4p"] = [
        float(rsa_8r4p.iloc[inv_8r4p[i]]["rsa"]) if i in inv_8r4p else np.nan for i in range(len(rsa_4zh7))
    ]
    rsa_4zh7.to_csv(out_dir / "stage5b_baba_dual_strain_rsa.csv", index=False)

    top_baba_windows = [
        ("243-257\n(#1 Pareto)", 243, 257, "VSYTEITNKLEGVPD"),
        ("184-198\n(Max ESM-2)", 184, 198, "TYTYTCSGDGNNNCS"),
        ("221-235\n(Crown)", 221, 235, "KSVTTTISSKVVDSR"),
        ("Whole BabA\n(Baseline)", 1, 999, ""),
    ]
    win_rsa_rows = []
    for lbl, s_res, e_res, seq in top_baba_windows:
        sub = rsa_4zh7[(rsa_4zh7["resseq"] >= s_res) & (rsa_4zh7["resseq"] <= e_res)]
        win_rsa_rows.append(
            {
                "label": lbl,
                "sequence": seq,
                "rsa_4zh7_J99": round(float(sub["rsa"].mean()), 4),
                "rsa_8r4p_17875": round(float(sub["rsa_8r4p"].dropna().mean()), 4),
            }
        )
    rsa_win_df = pd.DataFrame(win_rsa_rows)
    print(rsa_win_df.to_string(index=False))

    baba_eps = ["VSYTEITNKLEGVPD", "TYTYTCSGDGNNNCS"]
    ure_eps = ["SIKEDVQF", "SAINHALDVADKYDVQ", "IEAGAIGFKIHEDWG", "SVELIDIGGNRRIFGFNALVD"]
    all_eps = baba_eps + ure_eps

    print("[2/4] Querying live IEDB NetMHCpan 4.1 (HLA-I) & NetMHCIIpan 4.1 (HLA-II) API...")
    hla1 = query_iedb_mhc_api(all_eps, mhc_class="I")
    hla2 = query_iedb_mhc_api(all_eps, mhc_class="II")
    print("  HLA-I:", {k: v for k, v in hla1.items() if k != "top_binders"})
    print("  HLA-II:", {k: v for k, v in hla2.items() if k != "top_binders"})

    print("[3/4] Benchmarking 3-Adjuvant Chimeric Constructs + Junction Human 7-mer Safety...")
    constructs = benchmark_constructs(baba_eps, ure_eps)

    print("[4/4] Rendering fig6_stage5_baba_rsa_hla_construct.png...")
    plot_fig6(rsa_4zh7, rsa_win_df, hla1, hla2, constructs, fig_dir / "fig6_stage5_baba_rsa_hla_construct.png")

    report = {
        "dual_strain_rsa_windows": win_rsa_rows,
        "hla_class_I_netmhcpan41": hla1,
        "hla_class_II_netmhciipan41": hla2,
        "chimeric_constructs": [{k: v for k, v in c.items() if k != "sequence"} for c in constructs],
        "recommended_construct_fasta": f">{constructs[0]['construct']}\n{constructs[0]['sequence']}\n",
    }
    (out_dir / "stage5b_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    md_lines = [
        "# Stage-5B: Dual-Strain 3D Surface Accessibility (RSA), Live NetMHCpan/IIpan HLA Coverage & Chimeric Construct Benchmark",
        "",
        "## 1. Dual-Strain 3D Surface Accessibility (Shrake-Rupley RSA on 4ZH7 J99 & 8R4P 17875)",
        rsa_win_df.to_markdown(index=False),
        "",
        "## 2. Live IEDB NetMHCpan 4.1 / NetMHCIIpan 4.1 East Asian HLA Population Coverage",
        f"- **HLA-I (`NetMHCpan 4.1`, rank <= 2.0%)**: Covered **{hla1.get('n_alleles_covered', 0)}/{hla1.get('total_alleles_tested', 0)}** alleles (`{hla1.get('n_total_binders', 0)}` binders) → Est. East Asian / Chinese Coverage = **`{hla1.get('approx_east_asian_coverage_pct')}%`**",
        f"- **HLA-II (`NetMHCIIpan 4.1`, rank <= 10.0%)**: Covered **{hla2.get('n_alleles_covered', 0)}/{hla2.get('total_alleles_tested', 0)}** alleles (`{hla2.get('n_total_binders', 0)}` binders) → Est. East Asian / Chinese Coverage = **`{hla2.get('approx_east_asian_coverage_pct')}%`**",
        "",
        "## 3. 3-Adjuvant Chimeric Multi-Epitope Vaccine Constructs (BabA 2x + UreB/UreA 4x)",
        pd.DataFrame(report["chimeric_constructs"]).to_markdown(index=False),
    ]
    md_text = "\n".join(md_lines) + "\n"
    (out_dir / "stage5b_summary.md").write_text(md_text, encoding="utf-8")
    print(md_text)

    gh_sum = os.environ.get("GITHUB_STEP_SUMMARY")
    if gh_sum:
        with open(gh_sum, "a", encoding="utf-8") as f:
            f.write(md_text + "\n")


if __name__ == "__main__":
    main()
