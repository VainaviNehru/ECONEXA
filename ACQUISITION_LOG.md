# ECONEXA Acquisition Log

## Phase 15

### 2026-12-20

#### Successful acquisitions

1. `aishe-2023-24`
   - Official URL: https://cdnbbsr.s3waas.gov.in/s392049debbe566ca5782a3045cf300a3c/uploads/2026/07/202607131602421770.pdf
   - Raw file: `data/raw/aishe_final_report_2023-24.pdf`
   - HTTP status: 200
   - Content type: `application/pdf`
   - Size: 3,924,015 bytes
   - SHA-256: `2f99b6cfd00c1131620be85f41ed3f57a433b81cb0ce0906dbf5ac11874b7fa9`

2. `aishe-2022-23`
   - Official URL: https://cdnbbsr.s3waas.gov.in/s392049debbe566ca5782a3045cf300a3c/uploads/2026/07/20260708401535366.pdf
   - Raw file: `data/raw/aishe_final_report_2022-23.pdf`
   - HTTP status: 200
   - Content type: `application/pdf`
   - Size: 7,504,270 bytes
   - SHA-256: `ce8b442ce7cf55d10d0167235cdff0d4a2a27a75e30a515660704c2eb0c0ac9b`

Both files passed PDF signature checks (`%PDF-`) and were recorded in
`data/metadata/dataset_registry.json`.

#### Subsequent processing

- Selected GER and GPI tables were extracted and profiled; see
  `DATA_QUALITY_REPORT.md` for missing, out-of-range and duplicate findings.
- PostgreSQL contains 3,979 AISHE observations: 2,971 GER and 1,008 GPI,
  split between the two report editions.
- Both imports retain Warning status. The files are not complete normalized
  source datasets, and the extracted indicators are not workforce outcomes.

#### Sources not acquired

- Census exact Excel table resources: direct URLs not verified.
- data.gov.in: HTTP 403.
- MSDE/NCVET skill-demand resources: HTTP 403.

## Workforce Data Integration Update

### PLFS 2025 published annual estimates

- Official source: [MoSPI PLFS Annual Report 2025](https://www.mospi.gov.in/uploads/publications_reports/publications_reports1780040415321_0624fb13-fb47-40bc-b470-7c7e9635c3ef_PLFS_2025_F_REV_29052026.pdf).
- Publication date: 2026-03-27; reference period: January-December 2025.
- Raw PDF: `data/raw/plfs_annual_report_2025.pdf`; size 5,914,743 bytes;
  SHA-256 `134bf2de5e4b1142d3bae4899c90ec5be3bf5ec03a2ff4b3f7b0bba34eee0da7`.
- Processed aggregate file: `data/processed/plfs_2025_annual_estimates.csv`;
  1,296 rows; SHA-256
  `6bc44f2f54704cbaacbfa6627335664923f6b2c8a85ed92a150eee9aae50bf7f`.
- MoSPI report Tables 16.0, 17.0 and 18.0 provide published LFPR, WPR and
  unemployment rates by state/UT, age group, rural/urban area and gender.
- PostgreSQL migration `007_plfs_estimates` and loader completed: 1,296
  inserted, zero rejected, quality `Passed`. A repeat import of the same
  source/version inserted zero additional rows; AISHE observations remain
  unchanged.
- Public supporting metadata was acquired from [official NADA annual catalog
  284](https://microdata.gov.in/NADA/index.php/catalog/284). Unit-level
  household/person data were not downloaded; access requires registration,
  login and completion of the portal's “Get Microdata” process.
- The catalogue/layout documents the survey design, weights and strata/PSU
  fields, but none of those unit-level values are locally available. No
  design-adjusted inference or respondent-level count is claimed.
