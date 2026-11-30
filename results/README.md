# Submission-aligned result files

- `model/model_metrics_n33_n34.csv`: primary n = 34 analysis and post hoc n = 33 Hz_NH23 exclusion sensitivity; numbers are unchanged.
- `model/delta_transfer_predictions_n33.csv`: molecule-level predictions for the exclusion-sensitivity subset only.
- `acquisition/selected_candidates_16.csv`: frozen historical selection record.
- `acquisition/prospective_outcomes_15.csv`: 15 calculations completed within the prospective round (7 negative/dark-negative).
- `validation/final_cohort_35.csv`: final electronic-structure classifications, including the additional late Hz_NPh23 result.
- `validation/scscc2_crosscheck_13.csv`: targeted sign-consistency comparison with geometry provenance.
- `mechanism/`: current structural-scan, multireference and QD-reference SOC evidence; consult its source manifest and scope statement.
- `kinetics/`: legacy exploratory calculations, outside the current manuscript.

`dataset_membership.csv` explicitly distinguishes 34 primary ML members, 33 post hoc sensitivity members, the 35-member final cohort and legacy kinetic membership.

The original serialized acquisition ensemble and complete 136-candidate prediction snapshot were not retained. A new retraining run cannot reproduce the historical decision from original model objects. The frozen list and completed outcomes remain auditable.

The compact SI contains 12 printed comparison tables. `supplementary_data/` preserves all 30 original tables as CSV plus their original OOXML, concise membership, complete scans and unrounded endpoint decomposition. The former table numbers survive only in archive filenames; the manifest maps printed and archived material.
