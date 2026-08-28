#!/usr/bin/env python3
"""Generate compact repository figures as pure SVG vector graphics."""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "figures"
FIGURES.mkdir(exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "svg.fonttype": "none",
    "axes.spines.top": False,
    "axes.spines.right": False,
})
COLORS = {"Hz": "#B3262D", "5AP": "#1F6FBF", "BN-PAH": "#2E7D59"}


def save_svg(fig, name):
    path = FIGURES / name
    fig.savefig(path, format="svg", bbox_inches="tight", metadata={"Date": None})
    plt.close(fig)
    # Matplotlib emits trailing spaces in multiline SVG path data. Normalize the
    # text so repository whitespace checks remain clean without changing geometry.
    text = path.read_text(encoding="utf-8")
    path.write_text("\n".join(line.rstrip() for line in text.splitlines()) + "\n", encoding="utf-8")


def delta_transfer():
    data = pd.read_csv(ROOT / "results" / "model" / "delta_transfer_predictions_n33.csv")
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.8), sharex=True, sharey=True)
    values = np.r_[data["dEST_ref_eV"], data["source_prior_eV"], data["final_pred_eV"]]
    lo, hi = values.min() - 0.03, values.max() + 0.03
    for ax, x, title in [
        (axes[0], "source_prior_eV", "Uncorrected source prior"),
        (axes[1], "final_pred_eV", "Residual-corrected Δ-transfer"),
    ]:
        ax.plot([lo, hi], [lo, hi], "--", color="#777777", linewidth=1)
        for scaffold, group in data.groupby("scaffold"):
            ax.scatter(group[x], group["dEST_ref_eV"], s=30, color=COLORS[scaffold],
                       edgecolor="white", linewidth=0.4, label=scaffold)
        ax.set(xlim=(lo, hi), ylim=(lo, hi), xlabel="Predicted ΔE$_{ST}$ (eV)", title=title)
    axes[0].set_ylabel("RI-ADC(2) reference ΔE$_{ST}$ (eV)")
    axes[1].legend(frameon=False)
    fig.tight_layout()
    save_svg(fig, "delta_transfer_n33.svg")


def acquisition():
    data = pd.read_csv(ROOT / "results" / "acquisition" / "prospective_outcomes_15.csv")
    fig, ax = plt.subplots(figsize=(5.4, 4.2))
    for scaffold, group in data.groupby("scaffold"):
        ax.scatter(group["pred_dest"], group["actual_dest"], s=42,
                   color=COLORS[scaffold], edgecolor="white", linewidth=0.5, label=scaffold)
    ax.axhline(0, color="#555555", linewidth=0.8)
    ax.axvline(0, color="#555555", linewidth=0.8)
    ax.set(xlabel="Acquisition-ensemble mean ΔE$_{ST}$ (eV)",
           ylabel="RI-ADC(2) ΔE$_{ST}$ (eV)",
           title="Prospective acquisition outcomes (15 completed)")
    ax.text(0.02, 0.04, "Negative/dark-negative: 7/15", transform=ax.transAxes)
    ax.legend(frameon=False)
    fig.tight_layout()
    save_svg(fig, "prospective_acquisition_15.svg")


def scscc2():
    data = pd.read_csv(ROOT / "results" / "validation" / "scscc2_crosscheck_13.csv")
    fig, ax = plt.subplots(figsize=(5.4, 4.3))
    lo = min(data["ADC2_dEST_meV"].min(), data["SCSCC2_dEST_meV"].min()) - 25
    hi = 15
    ax.plot([lo, hi], [lo, hi], "--", color="#777777", linewidth=1)
    ax.scatter(data["ADC2_dEST_meV"], data["SCSCC2_dEST_meV"], s=42,
               color="#7A3E9D", edgecolor="white", linewidth=0.5)
    ax.axhline(0, color="#555555", linewidth=0.8)
    ax.axvline(0, color="#555555", linewidth=0.8)
    ax.set(xlabel="RI-ADC(2) ΔE$_{ST}$ (meV)", ylabel="SCS-CC2 ΔE$_{ST}$ (meV)",
           title="Targeted cross-method sign audit")
    ax.text(0.04, 0.07, "Sign Agreement: 13/13\n|Method Shift| Mean = 110 meV",
            transform=ax.transAxes, bbox={"boxstyle": "round,pad=0.35", "fc": "white", "ec": "#999999"})
    fig.tight_layout()
    save_svg(fig, "scscc2_sign_audit_13.svg")


def main():
    delta_transfer()
    acquisition()
    scscc2()
    print("Generated three SVG figures; no raster outputs were created")


if __name__ == "__main__":
    main()
