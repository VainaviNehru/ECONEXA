# ECONEXA Phase 17 Pipeline Report

## Phase 17 Live Database Snapshot (Historical)

The following values predate the PLFS integration; see the current verification
addendum below.

| Item | Verified Result |
|---|---:|
| Migration head | `005_education_geography` |
| Dataset ingestions | 2 |
| Import runs | 2 |
| Education observations | 3,979 |
| GPI observations | 1,008 |
| GER observations | 2,971 |

## AISHE GPI Import

- Source: Ministry of Education AISHE 2022-23/2023-24
- Processed file: `aishe_gpi_long.csv`
- Source checksum: `415e5b6201854dbf29523b4ba4b7b141ec6c6a88950a1d932c1d37bb17d4551c`
- Records: 1,110
- Inserted: 1,008
- Rejected: 102
- Missing GPI: 100
- Invalid/outlier GPI: 2

## AISHE GER Import

- Source: Ministry of Education AISHE 2022-23/2023-24
- Processed file: `aishe_ger_long.csv`
- Source checksum: `949cd97e2d039316e9d98ecce0c4a69844efd724227973f79596f228b2c014aa`
- Records: 3,312
- Inserted: 2,971
- Rejected: 341
- Missing GER: 283
- Outlier GER: 49
- Exact parser duplicates: 9

## Idempotency

A second import run found completed checksum-matching import runs and inserted
no additional observations.

## API Verification

- `/api/v1/data/imports`: HTTP 200
- `/api/v1/data/education/coverage`: HTTP 200

## Remaining Issues

- PDF table extraction produced geographic label artifacts for a merged
  Dadra and Nagar Haveli/Daman and Diu entry.
- GER and GPI values above the quality thresholds remain excluded and require
  manual table/page reconciliation.
- Workforce, census and PLFS observations are not yet imported.

## PLFS Workforce Data Integration Update

The preceding Phase 17 database counts are a historical snapshot. A separate
PLFS import pipeline is now available for the public MoSPI PLFS 2025 Annual
Report; it does not load or replace AISHE records.

- Source: official MoSPI PLFS Annual Report 2025; reference period
  January-December 2025; source PDF checksum is recorded in the import run.
- Processed file: `data/processed/plfs_2025_annual_estimates.csv`.
- Published estimate rows: 1,296 (35 state/UT entries plus All India across
  four age groups, three area groupings and three gender categories).
- Indicators: LFPR, WPR and unemployment rate, expressed as percentages.
- Loader: `backend/scripts/load_plfs_annual_estimates.py`, after applying
  Alembic revision `007_plfs_estimates`. The loader preserves source-reported
  nulls, records report pages/checksums/limitations and is safe to rerun for
  the same source hash and processing version.
- The importer does not claim unit-level PLFS microdata acquisition. It does
  not recalculate NSO estimates or create sample counts, standard errors or
  design-adjusted inference.

### Live PostgreSQL verification

- Alembic revision `007_plfs_estimates` is applied; the existing database now
  has 1,296 PLFS observations, one PLFS ingestion and one completed PLFS import
  run. The existing 3,979 AISHE observations remain present.
- The import run reports 1,296 inserted, zero rejected, and validation status
  `Passed`. Re-running the same source/version left the observation, ingestion
  and import-run counts unchanged.
- Live `/statistics/metadata` and `/eda/workforce` responses were verified.
  The state/UT query returned 35 values; the separately filtered All India
  LFPR, WPR and unemployment rate were 44.9%, 43.5% and 3.1% respectively for
  all ages/person/all areas, matching the source report.
- The API serves source-reported estimates only. No raw PLFS microdata,
  design-adjusted inference or unsupported district/sector data is claimed.
