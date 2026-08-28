# Authoritative result files

- `model/model_metrics_n33_n34.csv`: four-model n=33 comparison and n=34 Hz_NH23 sensitivity analysis.
- `model/delta_transfer_predictions_n33.csv`: molecule-level source-prior and residual-corrected predictions for the prespecified n=33 set.
- `acquisition/selected_candidates_16.csv`: all selections produced by the acquisition rule.
- `acquisition/prospective_outcomes_15.csv`: calculations completed within the prospective round; this is the source for the 7/15 result.
- `validation/final_cohort_35.csv`: final electronic-structure classifications.
- `validation/scscc2_crosscheck_13.csv`: targeted sign-consistency audit with geometry provenance.
- `kinetics/`: Marcus inputs, original λsum rates, λ-convention sensitivity, driving-force sensitivity, SOC state assignment, and uncertainty propagation.

The 16 selected molecules, 15 completed prospective calculations, 33/34 ML analysis sets, and 35-molecule final electronic-structure cohort are different sets. Scripts in `scripts/` verify their membership and published rounded values.

The historical selection table is a frozen decision record. The original serialized ensemble and full 136-molecule prediction snapshot were not retained. `train_acquisition_ensemble.py` therefore creates a new, separately named retraining output; it never replaces the historical list.
