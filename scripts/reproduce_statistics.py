#!/usr/bin/env python3
"""Reproduce the two descriptive, two-sided Fisher exact tests in the paper."""

from pathlib import Path
import json

import pandas as pd
from scipy.stats import fisher_exact

ROOT = Path(__file__).resolve().parents[1]
NEGATIVE_CLASSES = {"negative_gap", "dark_negative_gap"}


def main():
    prospective = pd.read_csv(ROOT / "results" / "acquisition" / "prospective_outcomes_15.csv")
    prospective["negative"] = prospective["actual_dest"] < 0
    hz = prospective[prospective["scaffold"] == "Hz"]
    ap = prospective[prospective["scaffold"] == "5AP"]
    table_prospective = [[int(hz["negative"].sum()), int((~hz["negative"]).sum())],
                         [int(ap["negative"].sum()), int((~ap["negative"]).sum())]]
    fisher_prospective = fisher_exact(table_prospective, alternative="two-sided")
    p_prospective = float(getattr(fisher_prospective, "pvalue", fisher_prospective[1]))

    final = pd.read_csv(ROOT / "results" / "validation" / "final_cohort_35.csv")
    final["negative"] = final["classification"].isin(NEGATIVE_CLASSES)
    final_hz = final[final["scaffold"] == "Hz"]
    final_non_hz = final[final["scaffold"] != "Hz"]
    table_final = [[int(final_hz["negative"].sum()), int((~final_hz["negative"]).sum())],
                   [int(final_non_hz["negative"].sum()), int((~final_non_hz["negative"]).sum())]]
    fisher_final = fisher_exact(table_final, alternative="two-sided")
    p_final = float(getattr(fisher_final, "pvalue", fisher_final[1]))

    if table_prospective != [[7, 3], [0, 5]] or abs(p_prospective - 0.02564102564102564) > 1e-12:
        raise AssertionError((table_prospective, p_prospective))
    if table_final != [[13, 14], [0, 8]] or abs(p_final - 0.015245230461483794) > 1e-12:
        raise AssertionError((table_final, p_final))

    output = {
        "prospective_acquisition": {
            "scope": "15 calculations completed within the prespecified round",
            "table_Hz_vs_5AP": table_prospective,
            "two_sided_fisher_p": p_prospective,
        },
        "final_electronic_structure_cohort": {
            "scope": "targeted 35-molecule cohort",
            "table_Hz_vs_non_Hz": table_final,
            "two_sided_fisher_p": p_final,
        },
        "interpretation": "Descriptive comparisons within model-selected cohorts; not population prevalence estimates.",
    }
    path = ROOT / "results" / "acquisition" / "reproduced_fisher_tests.json"
    path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
