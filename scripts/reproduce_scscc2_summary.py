#!/usr/bin/env python3
"""Summarize the targeted 13-molecule ADC(2)/SCS-CC2 sign audit."""

from pathlib import Path
import json

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main():
    table = pd.read_csv(ROOT / "results" / "validation" / "scscc2_crosscheck_13.csv")
    summary = {
        "cohort": "targeted ADC(2)-screened shortlist",
        "n": int(len(table)),
        "sign_agreement": int(table["sign_agree"].astype(bool).sum()),
        "mean_absolute_method_shift_meV": float(table["abs_ddEST_meV"].mean()),
        "minimum_absolute_method_shift_meV": float(table["abs_ddEST_meV"].min()),
        "maximum_absolute_method_shift_meV": float(table["abs_ddEST_meV"].max()),
        "interpretation": "Within-family sign consistency only; not an unbiased validation sample or a geometry-controlled method-bias estimate.",
    }
    if summary["n"] != 13 or summary["sign_agreement"] != 13:
        raise AssertionError(summary)
    if abs(summary["mean_absolute_method_shift_meV"] - 109.84153846153845) > 1e-9:
        raise AssertionError(summary)
    path = ROOT / "results" / "validation" / "reproduced_scscc2_summary.json"
    path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
