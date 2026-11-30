# Processed analysis inputs

`master_molecule_table.csv` is the pre-acquisition catalog used to identify the 446 historical source labels, 19 target labels, and 136 remaining target-library candidates.

`master_molecule_table_round1_updated.csv` adds the completed prospective calculations used for the 33/34-molecule retrospective ML analyses. The final 35-molecule electronic-structure cohort is authoritative in `results/validation/final_cohort_35.csv`; the additional post-round Hz_NPh23 result is deliberately outside the 33/34 ML sets.

`model_input_table.csv` stores the fixed descriptor representation used by the submitted analyses. Only the 54 descriptors shared across source and target domains enter the models reported in the paper.

The public model input deliberately omits superseded calibrated-gap, sTDA, and exploratory orbital-feature columns. It retains the raw PBE0/def2-SVP gap and oscillator strength as metadata plus the 54 submitted descriptors.

The catalog also contains unlabeled and auxiliary structures used when fitting the unsupervised fingerprint PCA basis. They are not source-domain training labels and must not be counted as the 446-molecule historical training set.

Primary ML uses n = 34; post hoc exclusion sensitivity uses n = 33. See [FEATURES.md](FEATURES.md) for all 22 scalar definitions and the 2,026-structure unsupervised PCA catalog.
