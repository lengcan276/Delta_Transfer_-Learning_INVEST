#!/usr/bin/env python3
"""Audit the immutable prospective acquisition decision and outcome records."""

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main():
    selected = pd.read_csv(ROOT / "results" / "acquisition" / "selected_candidates_16.csv")
    completed = pd.read_csv(ROOT / "results" / "acquisition" / "prospective_outcomes_15.csv")

    if len(selected) != 16 or selected["mol_id"].nunique() != 16:
        raise AssertionError("Frozen acquisition record must contain 16 unique molecules")
    if selected["rank"].tolist() != list(range(1, 17)):
        raise AssertionError("Frozen ranks must run from 1 to 16")
    expected_buckets = {"uncertainty": 5, "near_zero": 5, "high_fosc": 4, "outlier": 2}
    if selected["selection_bucket"].value_counts().to_dict() != expected_buckets:
        raise AssertionError("Frozen bucket allocation drifted")
    if set(completed["mol_id"]) != set(selected["mol_id"]) - {"Hz_NPh23"}:
        raise AssertionError("The prospective 15 must be the frozen 16 excluding post-round Hz_NPh23")
    if int((completed["actual_dest"] < 0).sum()) != 7:
        raise AssertionError("The prospective round must contain 7 negative gaps among 15 completions")
    if completed["scaffold"].value_counts().to_dict() != {"Hz": 10, "5AP": 5}:
        raise AssertionError("Prospective scaffold composition drifted")

    print("PASS: frozen 16, sequential 5/5/4/2 buckets, prospective 15, and 7/15 outcomes")


if __name__ == "__main__":
    main()
