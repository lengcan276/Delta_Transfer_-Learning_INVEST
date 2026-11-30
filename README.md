# Model-Guided Screening Reveals Distinct Structural Responses of Singlet–Triplet Gaps and Spin–Orbit Coupling in Heptazines

Code and retained data for the manuscript by Can Leng and Yubing Si. This release is aligned with the 29 November 2026 manuscript and SI; repository revision date: 30 November 2026. The original November release is tagged `submission-20261130`. The compact 12-table SI and its complete supplementary records are tagged `submission-20261130-si-compact`; see [Supplementary Data](results/supplementary_data/README.md).

## Study scope and calculation provenance

1. Retrospective Δ-transfer compares 446 historical ADC(2)/cc-pVDZ source labels with RI-ADC(2)/def2-SVP target labels.
2. A separate pooled ten-member acquisition ensemble used the 446 source labels and 19 initial target labels to select calculations from the 155-member target library.
3. RI-ADC(2)/def2-SVP provides the screening assignments; a targeted 13-member SCS-CC2/def2-SVP comparison tests sign consistency.
4. Matched-coordinate multireference energies, structural scans, and reference-space SOC examine distinct structural responses of gaps and coupling. See [mechanism archive](results/mechanism/README.md).

Calculations describe gas-phase molecules. The early low-level scalar records use TDA-PBE0/def2-SVP singlets and unrestricted ΔSCF/PBE0/def2-SVP triplets (ORCA 6.1.0); their common energy reference and geometry pairing are unresolved and they are not uniformly defined vertical or adiabatic gaps. The acquisition regressors use molecular descriptors, not those gap scalars. TURBOMOLE `ricc2` supplied correlated screening results: retained headers identify version 7.5.1 for eight molecules, while versions for the remaining runs are unavailable. ORCA 6.0.1 supplied the multireference benchmarks. Geometry, state window, method and root ordering must be read with each dataset.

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

The **primary analysis contains all 34 post-acquisition target molecules** (19 initial + 15 prospective). The **n = 33 analysis is a post hoc exclusion-sensitivity analysis** omitting Hz_NH23 after an outcome-based outlier assessment; it is not a prespecified oscillator-strength exclusion. The additional late Hz_NPh23 result belongs to the final 35-member electronic-structure cohort, not either ML cohort.

| Model, primary n = 34 | MAE (meV) | RMSE (meV) | Sign accuracy | Spearman ρ |
|---|---:|---:|---:|---:|
| Target-only (50 trees, depth 2) | 70.1 | 105.3 | 79.4% | +0.62 |
| Target-only (200 trees, depth 4) | 71.5 | 106.0 | 73.5% | +0.66 |
| Source-only, uncorrected | 150.5 | 183.0 | 35.3% | -0.15 |
| Residual Delta-transfer | 73.6 | 114.9 | 76.5% | +0.60 |

The matching-capacity target-only model has lower MAE than residual Δ-transfer in the primary analysis. In the n = 33 sensitivity subset their MAEs are 53.5 and 52.1 meV, respectively. Both analyses show poor uncorrected source transfer; neither establishes general superiority of Δ-transfer. Committed numerical results are unchanged.

## Features and reproducibility

The 54-dimensional representation comprises 22 RDKit scalar descriptors and 32 principal components of radius-2, 2048-bit Morgan fingerprints. [Feature definitions and PCA provenance](data/FEATURES.md) list every scalar and the full **2,026-structure** unsupervised fitting catalog, including auxiliary unlabeled structures. The PCA representation is transductive. The supervised pre-acquisition labels remain **446 + 19**. Missing descriptors use −999; models and acquisition distances use unscaled descriptors.

The public feature script is byte-identical to the retained project script, and all 2,026 rows of the 54-feature table agree with the retained feature table to 1e−12. This establishes consistency with the retained table; it does not recover a missing serialized historical PCA object or exact historical package versions.

Install `requirements.txt`, then run:

```bash
python scripts/build_dataset_membership.py
python scripts/reproduce_model_metrics.py
python scripts/audit_frozen_acquisition.py
python scripts/reproduce_statistics.py
python scripts/reproduce_scscc2_summary.py
python scripts/validate_release.py
python scripts/validate_mechanism_archive.py
```

`scripts/compute_rdkit_features.py` and `scripts/build_model_input.py` regenerate features from the catalog. A new fit can vary with library versions. `scripts/generate_vector_figures.py` generates repository overview figures, not all manuscript panels; `delta_transfer_n33.svg` is the exclusion-sensitivity view.

The historical `selected_candidates_16.csv` is the frozen decision record. **The original serialized ten-model ensemble and the complete 136-candidate prediction snapshot were not retained.** Exact historical reranking cannot be independently reconstructed from those missing objects. `train_acquisition_ensemble.py` produces a separately named new training run; it cannot substitute for the historical record. The composite score only ordered the output after sequential membership selection and did not determine the selected membership.

## Repository map and scope

- `data/processed/`: pre/post-acquisition catalogs and retained model input.
- `results/model/`: both ML cohort metrics; n = 33 predictions are sensitivity results.
- `results/acquisition/`: frozen 16 selections and 15 prospective outcomes.
- `results/validation/`: final 35-member cohort and targeted SCS-CC2 comparison.
- `results/mechanism/`: structural-scan and QD-reference SOC archive, source hashes, scripts and overlap definitions.
- `results/kinetics/`: explicitly historical exploratory material, outside the current manuscript's mechanistic evidence; see its README.

The 13 SCS-CC2 comparisons retain negative signs, with mean absolute method shift 109.84 meV (10.09–193.74 meV). Four pairs follow a common-geometry workflow; nine combine separately optimized geometries. These selected comparisons do not estimate unbiased validation accuracy or pure method bias.

The mechanism archive includes retained text outputs, inputs, geometries and extracted results. Large orbital checkpoints and NTO cube grids are not redistributed here; the archive README states those limits. No commercial quantum-chemistry executables are redistributed. See `DATA_LICENSE.md` for source-data attribution. Code is MIT licensed; citation metadata are in `CITATION.cff`.
