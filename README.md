# Model-Guided Discovery of Inverted Singlet–Triplet Molecules

This repository contains the code, processed inputs, and machine-readable results for:

> **Model-Guided Discovery of Inverted Singlet–Triplet Molecules through Source-Informed Learning and Correlated-Wavefunction Evaluation**
> Can Leng and Yubing Si

The repository was rebuilt against the final submission files dated 27 August 2026. It intentionally excludes superseded analyses, draft manuscript files, raster figure duplicates, raw job-control files, and claims that are not present in the submitted paper.

## What the study does

The workflow combines four distinct components that should not be conflated:

1. A **retrospective Δ-transfer analysis** tests whether 446 historical ADC(2)/cc-pVDZ labels can be adapted to RI-ADC(2)/def2-SVP target labels.
2. An **independent pooled acquisition ensemble** uses the 446 historical labels plus 19 pre-acquisition target labels to prioritize expensive calculations in a 155-member library.
3. **RI-ADC(2)/def2-SVP** establishes the primary target-domain electronic-state assignments; SCS-CC2/def2-SVP is a cross-method sign-consistency check for a targeted 13-molecule shortlist.
4. A **Marcus-type analysis** provides mechanistic estimates of direct T1→S1 accessibility for 12 candidates with completed kinetic inputs.

All electronic-structure calculations were performed in the gas phase. Low-level target calculations used TDA-TDDFT/PBE0/def2-SVP for S1 and unrestricted ΔSCF/PBE0/def2-SVP for T1 in ORCA 6.1.0. The raw low-level gaps were used without linear calibration. Correlated calculations used TURBOMOLE V8.0 with def2-SVP one-electron and auxiliary basis sets.

## Submission-aligned result accounting

- Historical source labels: **446** ADC(2)/cc-pVDZ molecules.
- Target library: **155** molecules (90 heptazines, 55 5-aminopyrimidines, 10 BN/BN-PAH derivatives).
- Pre-acquisition target labels: **19** RI-ADC(2)/def2-SVP molecules.
- Acquisition rule: 5 ensemble-dispersion + 5 near-zero + 4 oscillator-strength-weighted + 2 raw descriptor-distance selections.
- Prospective round: **15** RI-ADC(2) calculations completed, yielding **7** negative- or dark-negative-gap candidates.
- One additional selected molecule, Hz_NPh23, completed after the round cutoff.
- Final electronic-structure cohort: **35** molecules; **13** negative- or dark-negative-gap assignments, all within the 27 evaluated heptazines.
- Prospective scaffold contrast: Hz 7/10 versus 5AP 0/5, two-sided Fisher exact `p = 0.025641`.
- Final-cohort contrast: Hz 13/27 versus non-Hz 0/8, two-sided Fisher exact `p = 0.015245`.

These are targeted, model-selected cohorts. The scaffold contrasts are descriptive within the explored chemical space and are not estimates of population prevalence or proof of superiority over random or scaffold-aware selection.

## Retrospective model results

The prespecified post-acquisition ML analysis contains 33 target molecules; Hz_NH23 is excluded under the prespecified near-zero-oscillator-strength rule. A 34-molecule analysis including Hz_NH23 is provided as sensitivity analysis.

| Model, n = 33 | MAE (meV) | RMSE (meV) | Sign accuracy | Spearman ρ |
|---|---:|---:|---:|---:|
| Target-only, 50 trees/depth 2 | 53.5 | 65.9 | 84.8% | +0.75 |
| Target-only, 200 trees/depth 4 | 58.9 | 74.6 | 75.8% | +0.69 |
| Source-only, uncorrected | 145.7 | 177.7 | 33.3% | −0.16 |
| Residual Δ-transfer | 52.1 | 66.9 | 78.8% | +0.75 |

The comparable target-only and residual-correction errors do not establish superiority of Δ-transfer. The diagnostic result is that the uncorrected source prior transfers poorly, whereas target-domain correction restores useful ranking.

## SCS-CC2 and kinetic interpretation

All 13 shortlisted candidates retained a negative ΔEST sign under SCS-CC2/def2-SVP. Their mean absolute ADC(2)–SCS-CC2 shift is **109.84 meV** (range **10.09–193.74 meV**). This is a targeted within-family sign-consistency audit, not an unbiased validation sample or a geometry-controlled estimate of method bias. No binomial confidence interval is reported for this shortlist.

Marcus-type rates are mechanistic estimates, not quantitative rate predictions or a definitive candidate ranking. Nine of the 12 completed cases have non-positive λT components under the mixed protocol, and the repository retains the reported λ- and driving-force-sensitivity tables.

## Repository map

```text
data/processed/
  master_molecule_table.csv                 pre-acquisition catalog and labels
  master_molecule_table_round1_updated.csv  post-round catalog used for ML evaluation
  model_input_table.csv                     precomputed descriptor/model table
results/model/                               n=33/n=34 predictions and metrics
results/acquisition/                         selected 16 and completed prospective 15
results/validation/                          final 35 and SCS-CC2 shortlist of 13
results/kinetics/                            Marcus inputs, rates, and sensitivities
scripts/                                     deterministic reproduction and audit code
figures/                                     SVG-only figures generated from committed data
```

`data/processed/model_input_table.csv` contains the precomputed feature representation. The common ML representation is 54 descriptors: 22 RDKit descriptors and 32 PCA components of radius-2, 2048-bit Morgan fingerprints. The PCA basis was fitted once on the complete feature catalog without response labels, making the reported leave-one-out analysis transductive rather than strictly inductive. Missing values use the sentinel −999; features are not scaled. Acquisition distance is Euclidean distance in the raw 54-descriptor space and is therefore scale-sensitive.

## Reproduction

Create an environment from `requirements.txt`, then run:

```bash
python scripts/reproduce_model_metrics.py
python scripts/audit_frozen_acquisition.py
python scripts/reproduce_statistics.py
python scripts/reproduce_scscc2_summary.py
python scripts/reproduce_kinetics.py
python scripts/generate_vector_figures.py
python scripts/validate_release.py
```

To regenerate the 54-descriptor table from SMILES before running the analyses:

```bash
python scripts/compute_rdkit_features.py
python scripts/build_model_input.py
```

The XGBoost predictions committed with the paper were generated with XGBoost 2.x. Minor floating-point drift can occur across library or platform versions; `validate_release.py` checks the published rounded values and cohort identities.

`selected_candidates_16.csv` is the immutable decision record frozen on 18 April 2026. The original serialized ten-model ensemble and the complete 136-molecule prediction snapshot were not retained, so an exact historical rerank cannot be reconstructed from model objects. `train_acquisition_ensemble.py` implements the submitted algorithm and writes a clearly labelled new retraining run without overwriting the frozen record; `audit_frozen_acquisition.py` verifies the historical record, sequential bucket allocation, and its relationship to the 15 completed prospective calculations. This distinction prevents a later software rerun from being misrepresented as the original prospective decision.

## Data and scope

The processed tables are included to reproduce the reported analyses; commercial quantum-chemistry executables and very large raw output trees are not redistributed. Geometry provenance for the 13-molecule SCS-CC2 audit is recorded in the cross-check table. See `DATA_LICENSE.md` for third-party data attribution and reuse notes.

## License and citation

Code is released under the MIT License. Cite the associated manuscript and the Pollice et al. source dataset when reusing the historical labels. A machine-readable citation record is provided in `CITATION.cff`.
