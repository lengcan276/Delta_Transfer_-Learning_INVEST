# Feature definitions and PCA catalog

`compute_rdkit_features.py` reads the full `master_molecule_table.csv`. After validity filtering of radius-2, 2048-bit Morgan fingerprints, PCA is fitted once (`n_components=32`, `random_state=42`). The retained catalog has 2,026 structures: 1,719 `pollice`, 155 `this_work`, 150 `omar2023`, and 2 `pang2025`. Source labels come from the retained catalog builder (`build_master_table_retained.py`): auxiliary rows were imported from the historical `data/invest_core/invest_highquality_dataset.csv` fields named `Omar2023_JACS` and `Pang2025_npj`. This historical intermediate is not redistributed in this release; the exact retained structures and source tags are in the committed master table. Pollice attribution and reuse notes are in `DATA_LICENSE.md`. The retained builder is provided for provenance and depends on historical inputs outside this release. The catalog identifiers and source-domain labels are preserved in the committed master table. Additional catalog structures are unlabeled for the supervised task; historical source training uses only the 446 labeled Pollice rows. Pre-acquisition target training uses 19 labels. Holding out labels does not remove structures from this transductive PCA fit.

The script agrees byte-for-byte with the retained project script. All 2,026 identifiers and 54 stored feature values agree with the retained feature table to 1e-12. Historical serialized PCA state and exact historical runtime versions are not recovered by this comparison; regeneration with another RDKit/scikit-learn version may differ.

| Key | Scalar definition |
|---|---|
| `mw` | Molecular weight (MolWt) |
| `logp` | Crippen logP (MolLogP) |
| `tpsa` | Topological polar surface area (TPSA) |
| `hbd` | Hydrogen-bond donor count |
| `hba` | Hydrogen-bond acceptor count |
| `rot_bonds` | Rotatable-bond count |
| `aromatic_rings` | Aromatic-ring count |
| `ring_count` | Total ring count |
| `n_count` | Nitrogen-atom count |
| `b_count` | Boron-atom count |
| `o_count` | Oxygen-atom count |
| `s_count` | Sulfur-atom count |
| `heteroatom_ratio` | Non-H/non-C atom count divided by heavy-atom count |
| `heavy_atom_count` | Heavy-atom count (GetNumHeavyAtoms) |
| `num_atoms` | Atom count returned by GetNumAtoms on the parsed molecule |
| `fraction_csp3` | Fraction of sp3 carbon atoms |
| `num_amide_bonds` | Amide-bond count |
| `num_bridgehead_atoms` | Bridgehead-atom count |
| `num_spiro_atoms` | Spiro-atom count |
| `num_hetero_cycles` | Heterocycle count |
| `num_aromatic_hetero_cycles` | Aromatic heterocycle count |
| `num_saturated_rings` | Saturated-ring count |
