#!/usr/bin/env python3
"""Recalculate legacy exploratory Marcus 位sum rates from rounded table inputs."""

from pathlib import Path
import math

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
HBAR_EV_S = 6.582119569e-16
KB_EV_K = 8.617333262e-5
CM1_TO_EV = 1.239841984e-4


def marcus_rate(delta_g_ev, soc_cm1, lambda_ev, temperature=300.0):
    if lambda_ev <= 0:
        return np.nan
    coupling_ev = abs(soc_cm1) * CM1_TO_EV
    prefactor = (2 * math.pi / HBAR_EV_S) * coupling_ev ** 2
    franck_condon = 1 / math.sqrt(4 * math.pi * lambda_ev * KB_EV_K * temperature)
    activation = math.exp(-((delta_g_ev + lambda_ev) ** 2) /
                          (4 * lambda_ev * KB_EV_K * temperature))
    return prefactor * franck_condon * activation


def main():
    path = ROOT / "results" / "kinetics" / "marcus_rates_original_lambda_sum.csv"
    table = pd.read_csv(path, na_values=["NOT_CALCULATED"])
    complete = table.dropna(subset=["Delta_G", "SOC_ST", "lambda_ST"]).copy()
    complete["k_ISC_reproduced"] = [
        marcus_rate(-gap, soc, lam) for gap, soc, lam in
        zip(complete["Delta_G"], complete["SOC_ST"], complete["lambda_ST"])
    ]
    complete["k_RISC_reproduced"] = [
        marcus_rate(gap, soc, lam) for gap, soc, lam in
        zip(complete["Delta_G"], complete["SOC_ST"], complete["lambda_ST"])
    ]
    for committed, reproduced in [("k_ISC", "k_ISC_reproduced"), ("k_RISC", "k_RISC_reproduced")]:
        rel = np.abs(complete[reproduced] - complete[committed]) / np.maximum(np.abs(complete[committed]), 1e-300)
        if rel.max() > 8e-4:
            raise AssertionError(f"{committed} maximum relative drift {rel.max()}")

    lambda_components = pd.read_csv(ROOT / "results" / "kinetics" / "lambda_components.csv")
    non_positive_t = int((lambda_components["lambda_T"] <= 0).sum())
    if len(complete) != 12 or non_positive_t != 9:
        raise AssertionError((len(complete), non_positive_t))

    output = ROOT / "results" / "kinetics" / "reproduced_marcus_rates.csv"
    complete.to_csv(output, index=False)
    print(f"Reproduced {len(complete)} rate pairs; non-positive lambda_T: {non_positive_t}/12")


if __name__ == "__main__":
    main()
