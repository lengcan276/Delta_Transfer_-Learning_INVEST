#!/usr/bin/env python3
"""Reproduce primary n=34 and post hoc n=33 exclusion-sensitivity results."""

from pathlib import Path
import warnings

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from xgboost import XGBRegressor

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
SEED = 42
FEATURE_EXCLUDE = {
    "mol_id", "smiles", "scaffold_family", "source_domain", "split_group",
    "adc2_s1_ev", "adc2_t1_ev", "adc2_dest_ev", "adc2_fosc",
    "adc2_available", "scscc2_s1_ev", "scscc2_t1_ev",
    "scscc2_dest_ev", "is_invest", "is_near_zero", "is_high_fosc",
    "canonical_smiles",
}


def xgb(n_estimators, max_depth):
    return XGBRegressor(
        n_estimators=n_estimators,
        max_depth=max_depth,
        learning_rate=0.1,
        random_state=SEED,
        n_jobs=1,
        verbosity=0,
    )


def metrics(y, pred):
    negative = y < 0
    predicted_negative = pred < 0
    correct = predicted_negative == negative
    tp = int(np.sum(predicted_negative & negative))
    rho_result = spearmanr(y, pred)
    rho = getattr(rho_result, "statistic", rho_result[0])
    return {
        "MAE_meV": float(np.mean(np.abs(y - pred)) * 1000),
        "RMSE_meV": float(np.sqrt(np.mean((y - pred) ** 2)) * 1000),
        "sign": float(np.mean(correct)),
        "sign_n": int(np.sum(correct)),
        "rho": float(rho),
        "rec": float(tp / np.sum(negative)),
        "n_inv": int(np.sum(negative)),
    }


def loo_target(X, y, n_estimators, max_depth):
    pred = np.empty(len(y))
    for i in range(len(y)):
        keep = np.arange(len(y)) != i
        model = xgb(n_estimators, max_depth)
        model.fit(X[keep], y[keep])
        pred[i] = model.predict(X[i : i + 1])[0]
    return pred


def evaluate(target, source, shared):
    Xs = source[shared].to_numpy(dtype=np.float32)
    ys = source["adc2_dest_ev"].to_numpy(dtype=float)
    Xt = target[shared].to_numpy(dtype=np.float32)
    yt = target["adc2_dest_ev"].to_numpy(dtype=float)

    source_model = xgb(200, 4)
    source_model.fit(Xs, ys)
    prior = source_model.predict(Xt)

    pred_t50 = loo_target(Xt, yt, 50, 2)
    pred_t200 = loo_target(Xt, yt, 200, 4)

    pred_residual = np.empty(len(yt))
    for i in range(len(yt)):
        keep = np.arange(len(yt)) != i
        residual = yt[keep] - prior[keep]
        model = xgb(50, 2)
        model.fit(np.column_stack([Xt[keep], prior[keep]]), residual)
        correction = model.predict(np.column_stack([Xt[i : i + 1], prior[i : i + 1]]))[0]
        pred_residual[i] = prior[i] + correction

    return [
        ("Target-only (50 trees, depth 2)", pred_t50),
        ("Target-only (200 trees, depth 4)", pred_t200),
        ("Source-only, uncorrected", prior),
        ("Residual Delta-transfer", pred_residual),
    ]


def main():
    data = ROOT / "data" / "processed"
    model_input = pd.read_csv(data / "model_input_table.csv")
    pre = pd.read_csv(data / "master_molecule_table.csv")
    updated = pd.read_csv(data / "master_molecule_table_round1_updated.csv")
    prospective = pd.read_csv(ROOT / "results" / "acquisition" / "prospective_outcomes_15.csv")

    feature_cols = [c for c in model_input.columns if c not in FEATURE_EXCLUDE]
    merged = updated.merge(model_input[["mol_id"] + feature_cols], on="mol_id", how="left", suffixes=("", "_feature"))
    merged = merged.drop(columns=[c for c in merged if c.endswith("_feature")])

    source = merged[(merged["source_domain"] == "pollice") & merged["adc2_dest_ev"].notna()].copy()
    pre_ids = set(pre.loc[pre["split_group"] == "target_labeled", "mol_id"])
    prospective_ids = set(prospective["mol_id"])
    n34_ids = pre_ids | prospective_ids

    if len(source) != 446 or len(pre_ids) != 19 or len(prospective_ids) != 15 or len(n34_ids) != 34:
        raise AssertionError("Unexpected source/target cohort membership")

    rows = []
    for label, ids in [
        ("n=33 (excl Hz_NH23)", n34_ids - {"Hz_NH23"}),
        ("n=34 (incl Hz_NH23)", n34_ids),
    ]:
        target = merged[merged["mol_id"].isin(ids)].dropna(subset=["adc2_dest_ev"]).reset_index(drop=True)
        shared = [
            c for c in feature_cols
            if source[c].notna().mean() >= 0.1 and target[c].notna().mean() >= 0.1
        ]
        if len(target) != len(ids) or len(shared) != 54:
            raise AssertionError(f"Expected {len(ids)} target rows and 54 shared descriptors")
        for model_name, pred in evaluate(target, source, shared):
            row = {"set": label, "n": len(target), "nfeat": len(shared), "model": model_name}
            row.update(metrics(target["adc2_dest_ev"].to_numpy(dtype=float), pred))
            rows.append(row)

    reproduced = pd.DataFrame(rows)
    committed = pd.read_csv(ROOT / "results" / "model" / "model_metrics_n33_n34.csv")
    for column in ["MAE_meV", "RMSE_meV", "sign", "rho"]:
        if not np.allclose(reproduced[column], committed[column], atol=0.15, rtol=0):
            delta = np.max(np.abs(reproduced[column] - committed[column]))
            raise AssertionError(f"{column} drift exceeds tolerance: {delta}")

    output = ROOT / "results" / "model" / "reproduced_model_metrics.csv"
    reproduced.to_csv(output, index=False)
    print(reproduced.to_string(index=False))
    print(f"\nValidated against committed metrics; wrote {output.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
