# ECONEXA Data Quality Report

## Scope and live database snapshot

The AISHE counts below are a pre-PLFS snapshot; current PLFS quality and
ingestion results are documented in the later PLFS section.

The source files are the official AISHE 2022-23 and 2023-24 PDF reports. Their
PDF signatures and SHA-256 values match
[`data/metadata/dataset_registry.json`](data/metadata/dataset_registry.json).
Selected tables were extracted and loaded into PostgreSQL with report-edition
and import-run provenance.

| Indicator | Extracted/profiled rows | Missing | Load rows | Rejected at load | Status |
|---|---:|---:|---:|---:|---|
| GER | 3,312 | 283 | 2,971 | 341 | Warning |
| GPI | 1,110 | 100 | 1,008 | 102 | Warning |
| **Total loaded** | — | — | **3,979** | — | **Warning** |

Loaded AISHE rows are source-reported higher-education aggregates, not
individual students or population-weighted observations. PLFS employment
aggregates are stored separately and documented below.

## Quality findings

- Extracted GER has 49 values above 100, requiring source-table/denominator
  review. The load rejected 49 out-of-range GER values.
- Extracted GPI has two values above 10; both were rejected at load.
- Missing values remain missing and are not replaced with zero. Missing rows
  were rejected from the analytical tables and remain represented by source
  QA/import metadata.
- The extracted GER profile flags 18 duplicate rows, while the database import
  report records 9 rejected duplicate keys. Those counts use different
  processing stages and are not reconciled by this report.
- Geography labels include unresolved/ambiguous variants. They are not
  silently merged.
- The registry and import records preserve provenance. The two report editions
  are stored separately so overlapping periods are not pooled by default.
- The dataset-level status remains **Warning**. Results should be interpreted
  with the extraction limitations and cannot be generalized as survey-based
  estimates.

## Not validated or unavailable

- No PLFS unit-level microdata file is present; respondent-level missingness
  and design-field values have not been profiled. Official supporting layout
  files identify design-field names, but do not provide the respondent values.
- No reliable district boundary dataset has been validated.
- AISHE education indicators do not measure employment, labour-force
  participation, unemployment, skill demand or employability.
- Data quality warnings have not been “fixed” by imputing or deleting source
  files; raw reports remain unchanged.

## PLFS 2025 Published Estimates

The public MoSPI PLFS 2025 Annual Report was parsed without changing the raw
PDF. The processed file contains 1,296 aggregate rate rows covering 35 states
and UTs plus the separately reported All India estimates, four age groups,
three rural/urban groupings and three gender categories.

- LFPR, WPR and unemployment-rate values are source-reported percentages; the
  parser validated the 0-100 range and found no duplicate analytical keys or
  missing rates in the published tables selected.
- Chandigarh is not reported in those state/UT tables. No value was imputed
  for it; district, sector, occupation and education cross-tabulations were
  not extracted.
- These are published aggregates, not observations of individual people.
  Official NADA case counts for household/person microdata are catalog
  metadata only; no unit-level files are present locally.
- Survey weights, strata, PSU and variance-field names are documented in
  official catalog/layout materials, but their values are not in the imported
  data. The source-published estimates are not reweighted by ECONEXA.
- Published RSE tables are not imported, so this dataset does not provide
  sample sizes or design-adjusted standard errors. State rates are not
  averaged to produce an All India value.
- A local quality check of the processed CSV confirmed 1,296 unique
  geography/dimension/period keys, one reference year (2025), 1,260 state/UT
  rows and 36 separately published All India rows, with no missing values in
  the three loaded indicator columns.
- Recent aggregate analyses matched 35 state/UTs for the default all-ages,
  all-area LFPR gender comparison. These descriptive differences are
  unweighted across geographies and are not population inference.
