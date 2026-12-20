# ECONEXA Database Schema

## Purpose

The database stores source provenance, raw-ingestion metadata, normalized
geography, quality findings, analytical observations, and model run provenance.
No dashboard statistic is valid unless it can be traced to an ingestion and source.

## Core Tables

| Table | Purpose |
|---|---|
| `data_sources` | Official source identity, publisher, URL, period, coverage, update cadence and status |
| `dataset_ingestions` | Immutable acquisition metadata, checksum, source snapshot, format and quality status |
| `quality_issues` | Missing values, duplicate findings, type issues and documented resolutions |
| `geo_states` | State codes/names and boundary year |
| `geo_districts` | District codes/names, parent state and boundary year |
| `workforce_observations` | Normalized employment, unemployment and participation facts |
| `education_observations` | Higher-education enrolment, qualifications and gender indicators |
| `skill_gap_observations` | Explicit measured or estimated skill-gap indicators |
| `statistical_results` | Reproducible descriptive, correlation, hypothesis-test and regression results |
| `forecast_runs` | Forecast model, target, validation, metrics and limitations |
| `forecast_points` | Forecast period, estimate and optional confidence interval |

## Provenance Rules

- Every analytical fact that originates from a file has an `ingestion_id`.
- Every source is documented by a `data_sources` row.
- Geography codes are retained with the boundary year.
- Different survey periods cannot be silently merged.
- `indicator_type` in `skill_gap_observations` must be `measured` or `estimated`.
- ML tables record validation method and model limitations.

## Initial Migration

Alembic migration `001_initial_schema.py` creates the source, ingestion,
geography, quality, workforce, education, skill-gap, statistical, and forecast
tables with constraints and foreign keys.

## Workforce Observation Semantics

- Migration `007_plfs_estimates` adds `geography_name` so published report
  geography labels, including `All India`, are preserved alongside state
  codes. The migration also updates the PLFS source registry metadata without
  deleting or rewriting existing observations.
- PLFS 2025 rows store source-reported LFPR, WPR and unemployment percentages
  in `workforce_observations`, with period, age group, rural/urban, gender,
  source pages and ingestion provenance. Person/household counts are null:
  the imported rows are published estimates, not unit-level records.
- `dataset_ingestions.limitations` and `data_sources.metadata_json` distinguish
  documented survey-design variable names from missing local microdata values.
  Weight, strata, PSU and variance fields are not columns on the aggregate
  observations and are not synthesized.
- The live database migration head is `007_plfs_estimates`. PLFS and AISHE
  remain separate sources/tables; no database reset or volume recreation was
  used for ingestion.
