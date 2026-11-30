#!/usr/bin/env python3
"""Audit repository files against the final manuscript's cohort and result definitions."""

from pathlib import Path
import json
import re

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
NEGATIVE_CLASSES = {"negative_gap", "dark_negative_gap"}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def main():
    metrics = json.loads((ROOT / "results" / "paper_metrics.json").read_text(encoding="utf-8"))
    pre = pd.read_csv(ROOT / "data" / "processed" / "master_molecule_table.csv")
    source = pre[(pre["source_domain"] == "pollice") & pre["adc2_dest_ev"].notna()]
    target = pre[pre["scaffold_family"].isin(["Hz", "5AP", "BN-PAH"])]
    require(len(source) == 446, "historical source labels must be 446")
    require(len(target) == 155, "target library must contain 155 molecules")
    require(target["scaffold_family"].value_counts().to_dict() == {"Hz": 90, "5AP": 55, "BN-PAH": 10},
            "target scaffold counts drifted")
    require(int((target["split_group"] == "target_labeled").sum()) == 19,
            "pre-acquisition target set must be 19")
    require(target["dft_dest_raw_ev"].notna().all() and target["fosc_dft"].notna().all(),
            "all 155 target molecules must have raw low-level gap and oscillator strength")

    model_input = pd.read_csv(ROOT / "data" / "processed" / "model_input_table.csv", nrows=1)
    fp_columns = [c for c in model_input if re.fullmatch(r"fp_pc\d+", c)]
    rdkit_columns = [
        "mw", "logp", "tpsa", "hbd", "hba", "rot_bonds", "aromatic_rings",
        "ring_count", "n_count", "b_count", "o_count", "s_count",
        "heteroatom_ratio", "heavy_atom_count", "num_atoms", "fraction_csp3",
        "num_amide_bonds", "num_bridgehead_atoms", "num_spiro_atoms",
        "num_hetero_cycles", "num_aromatic_hetero_cycles", "num_saturated_rings",
    ]
    require(len(fp_columns) == 32 and all(c in model_input for c in rdkit_columns),
            "model input must contain 22 RDKit descriptors and 32 fingerprint PCs")
    require(not any("calibrat" in c.lower() or c.lower().startswith("stda_") for c in model_input),
            "superseded calibrated-gap or sTDA columns are not allowed")

    selected = pd.read_csv(ROOT / "results" / "acquisition" / "selected_candidates_16.csv")
    prospective = pd.read_csv(ROOT / "results" / "acquisition" / "prospective_outcomes_15.csv")
    require(len(selected) == 16 and len(prospective) == 15, "selection/prospective counts drifted")
    require(set(prospective["mol_id"]).issubset(set(selected["mol_id"])), "prospective set is not a subset of selections")
    require(int((prospective["actual_dest"] < 0).sum()) == 7, "prospective negative-gap count must be 7")
    require(selected["selection_bucket"].value_counts().to_dict() ==
            {"uncertainty": 5, "near_zero": 5, "high_fosc": 4, "outlier": 2},
            "acquisition bucket allocation drifted")

    final = pd.read_csv(ROOT / "results" / "validation" / "final_cohort_35.csv")
    final_negative = final["classification"].isin(NEGATIVE_CLASSES)
    require(len(final) == 35 and int(final_negative.sum()) == 13, "final cohort counts drifted")
    require(set(final.loc[final_negative, "scaffold"]) == {"Hz"}, "all 13 assignments must be Hz")
    require(final["confidence"].isin(["low", "medium"]).all(), "only Low/Medium evidence levels are allowed")

    cross = pd.read_csv(ROOT / "results" / "validation" / "scscc2_crosscheck_13.csv")
    require(len(cross) == 13 and cross["sign_agree"].astype(bool).all(), "SCS-CC2 sign audit must be 13/13")
    require(abs(cross["abs_ddEST_meV"].mean() - 109.84153846153845) < 1e-9, "method-shift mean drifted")
    require(abs(cross["abs_ddEST_meV"].min() - 10.09) < 1e-9, "method-shift minimum drifted")
    require(abs(cross["abs_ddEST_meV"].max() - 193.74) < 1e-9, "method-shift maximum drifted")

    model = pd.read_csv(ROOT / "results" / "model" / "model_metrics_n33_n34.csv")
    require(list(model.groupby("set")["n"].first()) == [33, 34], "ML cohort sizes drifted")
    residual = model[(model["set"].str.startswith("n=33")) & (model["model"] == "Residual Delta-transfer")].iloc[0]
    require(abs(residual["MAE_meV"] - 52.086959787019026) < 1e-9, "residual MAE drifted")

    primary = model[(model["n"] == 34) & (model["model"] == "Residual Delta-transfer")].iloc[0]
    require(abs(primary["MAE_meV"] - 73.59958951634516) < 1e-9, "primary residual MAE drifted")
    require(metrics["retrospective_ml"]["primary_n"] == 34 and metrics["retrospective_ml"]["posthoc_sensitivity_n"] == 33, "primary/sensitivity roles drifted")

    lambdas = pd.read_csv(ROOT / "results" / "kinetics" / "lambda_components.csv")
    require(len(lambdas) == 12 and int((lambdas["lambda_T"] <= 0).sum()) == 9,
            "kinetic completion or non-positive lambda_T count drifted")

    membership = pd.read_csv(ROOT / "results" / "dataset_membership.csv")
    require(len(membership) == 35, "membership table must contain 35 rows")
    require(int(membership["ml_posthoc_sensitivity_n33"].sum()) == 33, "membership n=33 drifted")
    require(int(membership["ml_primary_n34"].sum()) == 34, "membership n=34 drifted")
    require(int(membership["scscc2_targeted_audit_n13"].sum()) == 13, "membership n=13 drifted")
    require(int(membership["legacy_kinetics_completed_n12"].sum()) == 12, "membership n=12 drifted")

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    forbidden = [r"0\.5501", r"TURBOMOLE V8\.0", r"mixed methods", r"95% CI", r"three confidence levels"]
    require(not any(re.search(pattern, readme, re.IGNORECASE) for pattern in forbidden),
            "README contains a superseded manuscript claim")

    raster_extensions = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".webp"}
    raster = [p for p in ROOT.rglob("*") if p.is_file() and p.suffix.lower() in raster_extensions and ".git" not in p.parts]
    require(not raster, f"raster assets are not allowed: {raster}")
    for svg in (ROOT / "figures").glob("*.svg"):
        text = svg.read_text(encoding="utf-8", errors="ignore")
        require(not re.search(r"<image\b|data:image/", text, re.IGNORECASE), f"embedded raster found in {svg.name}")

    require(metrics["scscc2_targeted_audit"]["n"] == 13, "paper_metrics.json drifted")
    print("PASS: submission-aligned counts, metrics, cohort membership, wording, and vector-only assets")


if __name__ == "__main__":
    main()
