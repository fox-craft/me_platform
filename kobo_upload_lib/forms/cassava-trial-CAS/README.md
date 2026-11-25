# BioSSA cassava trial (CAS)

One project, 1,820 plot visits on 140 plots (BioSSA Season 02 WB3 Cassava 2024 CAS1).

```
forms/cassava-trial-CAS/
├── v1.0/cas_from_blocks.xlsx   the form built from the SSV v1.0 blocks (ADM, TRL, CLS)
├── v1.2/cas_from_blocks.xlsx   the same form built from the SSV v1.2 blocks (built by library/examples/build_cas_form_v12.py)
├── data/                       the visits, plants, harvest fractions and the plot register (plots.csv); not in git
└── reference/                  how the data was migrated: notes, every flagged value, validation
```

The data are the same for every version: the legacy columns are mapped to the form's `trl/...` paths at submission time and
every record is stamped with the version it is sent under. The scripts pick the form by version
(`--ssv-version`, default 1.2.0) from `library/deploy_cas_pvam.py`; the commands are in `../../README.md`.

**If the server already holds the project of another version**, the two projects carry the same 1,820 visits. Keep one, or
register only one of them in the warehouse, or every visit is counted twice.

The pVAM KII guide (`pvam_from_blocks.xlsx`) has no form in this repository yet: add it as
`v<version>/pvam_from_blocks.xlsx` and `--form PVM` works for that version.
