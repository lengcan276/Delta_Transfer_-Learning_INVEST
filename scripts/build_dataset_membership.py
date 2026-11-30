#!/usr/bin/env python3
"""Build a molecule-level map of every analysis cohort used in the paper."""

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main():
    pre = pd.read_csv(ROOT / "data" / "processed" / "master_molecule_table.csv")
    pre_ids = set(pre.loc[pre["split_group"] == "target_labeled", "mol_id"])
    prospective = pd.read_csv(ROOT / "results" / "acquisition" / "prospective_outcomes_15.csv")
    prospective_ids = set(prospective["mol_id"])
    final = pd.read_csv(ROOT / "results" / "validation" / "final_cohort_35.csv")
    final_ids = set(final["mol_id"])
    scs = set(pd.read_csv(ROOT / "results" / "validation" / "scscc2_crosscheck_13.csv")["mol_id"])
    kinetics_raw = pd.read_csv(
        ROOT / "results" / "kinetics" / "marcus_rates_original_lambda_sum.csv",
        na_values=["NOT_CALCULATED"],
    )
    kinetics = set(kinetics_raw.loc[kinetics_raw["SOC_ST"].notna(), "molecule"])

    expected_final = pre_ids | prospective_ids | {"Hz_NPh23"}
    if len(pre_ids) != 19 or len(prospective_ids) != 15 or len(expected_final) != 35:
        raise AssertionError("Unexpected cohort size")
    if final_ids != expected_final:
        raise AssertionError("Final cohort is not pre-19 + prospective-15 + Hz_NPh23")

    rows = []
    classes = final.set_index("mol_id")["classification"].to_dict()
    for mol_id in sorted(final_ids):
        rows.append({
            "mol_id": mol_id,
            "pre_acquisition_19": mol_id in pre_ids,
            "prospective_round_15": mol_id in prospective_ids,
            "post_round_additional": mol_id == "Hz_NPh23",
            "ml_primary_n34": mol_id in (pre_ids | prospective_ids),
            "ml_posthoc_sensitivity_n33": mol_id in ((pre_ids | prospective_ids) - {"Hz_NH23"}),
            "final_electronic_structure_n35": True,
            "scscc2_targeted_audit_n13": mol_id in scs,
            "legacy_kinetics_completed_n12": mol_id in kinetics,
            "final_classification": classes[mol_id],
        })
    output = ROOT / "results" / "dataset_membership.csv"
    pd.DataFrame(rows).to_csv(output, index=False)
    print(f"Wrote {output.relative_to(ROOT)} with {len(rows)} rows")


if __name__ == "__main__":
    main()
