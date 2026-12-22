# Frozen results

`tables/`: CSV tables behind every number in the paper, e.g. `summary_test-main.csv`,
`stats_contrasts.csv`, `quality_by_type.csv`, `exploratory_type_contrasts.csv`,
`equivalence_sensitivity.csv`, `minimum_detectable_effect.csv`, `treatment_summary.csv`,
`construction_cost.json`.

`audits/`: the delivered-clause provenance audit (summary and occurrence-level CSVs)
and the integrity manifests with SHA-256 checksums.

Remove absolute local paths and user names from all files before committing.
