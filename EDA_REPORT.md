# ECONEXA Exploratory Data Analysis Report

## Available data

The database contains 3,979 AISHE education observations: 2,971 GER and 1,008
GPI. They span two separately identified report editions, extracted geography
levels, academic years from 2018-19 through 2023-24, and source categories.
Loaded values have Warning quality status; see
[`DATA_QUALITY_REPORT.md`](DATA_QUALITY_REPORT.md).

The separately processed PLFS 2025 Annual Report file contains 1,296
published LFPR, WPR and unemployment-rate aggregates for 35 state/UTs plus
All India, across four age groups, three area groupings and three gender
categories. This is a one-year aggregate dataset; it is not joined to AISHE.

## Implemented analysis

- AISHE GER/GPI summaries, histograms, category frequencies and IQR outlier
  flags.
- State/UT and country-level indicator views where the selected edition and
  actual geography level support the query.
- Edition-scoped academic-period series and statistical comparisons.
- Matched GER/GPI Pearson and Spearman association and a one-predictor OLS
  association model, explicitly exploratory and non-causal.
- PLFS state/UT descriptive distributions, tied regional ranks, IQR screens,
  and matched gender, area and age-group differences.
- Descriptive Pearson/Spearman correlations among PLFS indicators; no
  p-values or design-based uncertainty are reported.
- Reproducible exploratory K-means clustering of standardized 2025 state/UT
  PLFS rates, with silhouette score and explicit cross-sectional limitations.
- Source, import and data-quality views in the dashboard.

The React views query FastAPI and display loading, error and empty states.
Regional data and import-lineage tables can be exported to CSV; browser print
can save the visible dashboard as PDF.

## Interpretation limits

- GER is a percentage; GPI is a ratio. They are higher-education indicators,
  not employment indicators.
- PLFS unit-level microdata and survey-design values are not loaded. Published
  aggregate comparisons cannot be used for design-adjusted significance tests
  or population uncertainty estimates.
- The PLFS extract has no sector, occupation, district or education-by-
  employment cross-tabulations. It has only one compatible reference year, so
  employment trends and forecasts are unavailable.
- PLFS correlations are across geographic aggregates; LFPR, WPR and
  unemployment rate are definitionally related and do not support causal
  conclusions. Clusters are descriptive, with no stability validation.
- AISHE remains education-only; education-to-employment links and validated
  skill-demand labels are unavailable.
- No district map or district-level analysis is available without validated
  district observations and matching boundaries.
- Source missingness and out-of-range values are not silently imputed. Import
  rejects remain excluded from analysis and are documented.
- Report editions, reference periods, geography levels and categories must
  remain compatible. State/UT comparisons are descriptive and not causal.
- Current reports do not publish verified employment forecasts or skill-gap
  measurements; the dashboard labels those capabilities unavailable.
