#!/usr/bin/env python3
"""Merge the pre-acquisition catalog with the 54 regenerated RDKit features."""

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"


def main():
    master = pd.read_csv(DATA / "master_molecule_table.csv")
    features = pd.read_csv(DATA / "rdkit_features.csv")
    descriptor_columns = [c for c in features.columns if c != "mol_id"]
    if len(descriptor_columns) != 54:
        raise AssertionError(f"Expected 54 descriptors, found {len(descriptor_columns)}")
    if features["mol_id"].duplicated().any() or len(features) != len(master):
        raise AssertionError("Descriptor rows must map one-to-one to the catalog")
    output = master.merge(features, on="mol_id", how="left", validate="one_to_one")
    output.to_csv(DATA / "model_input_table.csv", index=False)
    print(f"Wrote {len(output)} rows with {len(descriptor_columns)} descriptors")


if __name__ == "__main__":
    main()
