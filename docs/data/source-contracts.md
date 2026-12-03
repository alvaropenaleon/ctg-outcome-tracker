# Official data contracts

Reference releases: Productivity Commission's Closing the Gap Annual Data Compilation Report, published on 29 July 2026.

- [Annual data report](https://www.pc.gov.au/closing-the-gap-data/annual-data-report/2026/)
- [National Agreement](https://www.closingthegap.gov.au/national-agreement)
- [Data dashboard](https://www.pc.gov.au/closing-the-gap-data/dashboard/)
- [Data interpretation guidance](https://www.pc.gov.au/closing-the-gap-data/explain/interpret-data/)

<br>

# Target 8 (Employment)

### Source

- Format: CSV
- Source table: `CtG8A.1`
- SHA-256: `34790086f44285d1aa0ac6cd07244bbe11512a4c41e3d3805dfdbf8bb9d15fe0`
- [Versioned dataset](https://assets.pc.gov.au/2026-07/adcr-2026-ctg08-economic-participation-dataset.csv?VersionId=DQUlwYoMS0V2rdKXq_yUGykY9imKN6w8)

The downloaded dataset contains 863 records, 26 columns and 14 distinct source tables.

### Measure

The proportion of Aboriginal and Torres Strait Islander people aged 25–64 years who are employed.
The national policy endpoint is 62% by 2031.

### Reconciliation

| Geography | Year | Numerator | Denominator | Reported percentage |
|---|---|---|---|---|
| Australia | 2016 | 134646 | 264129 | 51.0 |
| Australia | 2021 | 188797 | 338967 | 55.7 |
| Victoria | 2016 | 11300 | 19738 | 57.3 |
| Victoria | 2021 | 17309 | 27928 | 62.0 |

- The reported percentages reconcile with the corresponding numerator and denominator counts to one decimal place.
- The denominator excludes people whose labour force status was not stated, unknown or inadequately described.

### Demographic breakdowns

Table `CtG8A.2` provides employment rates disaggregated by sex for Aboriginal and Torres Strait Islander people aged 25–64 years.

| Year | Males (%) | Females (%) |
|---|---:|---:|
| 2016 | 54.0 | 48.2 |
| 2021 | 57.7 | 53.8 |

- Between 2016 and 2021, the employment rate increased by 3.7 percentage points for males and 5.6 percentage points for females.
- Only demographic combinations explicitly supported by the source tables may be exposed through the API.
- Independent breakdowns must not be combined to infer unpublished joint distributions.

### Insights

- Actual observations, policy trajectories, regression estimates, estimated annual changes and progress assessments must remain distinguishable.
- The national policy endpoint must not be interpreted as a jurisdiction-specific target.
- Numerator and denominator counts must be matched using compatible population, geography and reporting-period dimensions.
- The source contains calendar years, financial years and multi-year reporting intervals. Original period labels must be preserved.
- The `Total` and `Aust` columns must be interpreted according to their source-table definitions rather than treated as interchangeable national aggregates.
- Empty values, `..`, `na` and numeric zero must remain distinct during source ingestion. Their official semantics must be verified before normalisation.

### Outstanding verification

- Official definitions of missing-value markers.
- Progress assessment code mappings.
- Supported demographic combinations and geography vintages.
- Source-specific redistribution and attribution conditions.
- Independent reconciliation against published tables.

<br>

# Target 11 (Youth detention)

### Source

- Format: CSV
- Primary source table: `CtG11A.1`
- SHA-256: `4dc5544a9dc067db5647da5860cad73351dfdbf504be333b441ebbc57e5f33d7`
- [Versioned dataset](https://assets.pc.gov.au/2026-07/adcr-2026-ctg11-youth-justice-dataset.csv?VersionId=LZKOPz0uyHKeUy0kn7LjjSwPt7aIx5sV)

The downloaded dataset contains 990 records,
24 columns and 15 distinct source tables.

### Measure

The rate of Aboriginal and Torres Strait Islander young people aged 10–17 years in detention.
The primary measure is expressed as a rate per 10,000 young people.

### Reconciliation

| Geography | Period | Numerator | Denominator | Reported rate |
|---|---|---:|---:|---:|
| Australia | 2018–19 | 455.4 | 160817 | 28.3 |
| Australia | 2024–25 | 452.8 | 176430 | 25.7 |
| Victoria | 2018–19 | 18.7 | 12242 | 15.3 |
| Victoria | 2024–25 | 11.3 | 13960 | 8.1 |

- The reported rates reconcile to one decimal place when dividing the average daily detention population by the reference population and multiplying by 10,000.
- The denominator uses the population at 31 December of the calendar year in which the financial year begins.

### Progress assessment

- The national baseline rate was 28.3 in 2018–19, with a reported rate of 25.7 in 2024–25.
- The national trajectory reaches 19.8 in 2030–31, while the published regression estimate remains 24.8.

| Geography | Annual change | Assessment code | Confidence |
|---|---:|---:|---|
| Australia | 0 | 0 | Low |
| Victoria | -1.23 | 1 | High |

Assessment codes and confidence categories must remain distinct from measured detention rates.

### Source characteristics

The dataset contains six measurement units:

- `no.`
- `%`
- `rate`
- `days`
- `Level`
- `rate/year`

Reporting periods include calendar years, financial years, quarters and multi-year intervals.
The `Uncertainty` field contains confidence interval metadata. This must remain distinguishable from confidence in the assessment of progress.

### Insights

- Unlike Target 8, a reduction in the primary Target 11 measure represents the desired direction of progress.
- Average daily detention, average nightly detention and detention during a reporting year must not be treated as equivalent measurements.
- The source contains the non-numeric markers `np`, `na` and `..`. These must not be converted to zero.
- Average daily counts may contain fractional values.
- Regression estimates may be negative even when actual observations cannot be negative.
- Validation rules must depend on the measure and observation type.
- Numerator and denominator reporting periods may differ while remaining statistically compatible.
- Categorical values must be supported alongside numeric observations.
- Uncertainty records must remain distinguishable from their corresponding point estimates.

### Outstanding verification

- Independently verify published actuals and assessment code definitions.
- Verify confidence interval representation.
- Verify official missing-value definitions.
- Establish redistribution permissions.

<br>

# Release-wide source inventory

The July 2026 reference release exposes 17 versioned CSV datasets covering socio-economic outcome areas 1–17.

The generated structural inventory contains:

- 252 distinct source tables.
- 490 table, measure and unit combinations.
- 185 target-related entries.
- 305 supporting indicator entries.
- 18 detected target identifiers.

Source-table classifications and target identifiers are initially inferred from publisher naming conventions and require semantic reconciliation.

The absence of a target from the downloadable datasets does not establish that the target is unavailable within the official framework.

### Cross-source constraints

- Age-standardised and non-age-standardised measurements must remain distinguishable.
- Partial jurisdiction aggregates must not be presented as national totals.
- Government responsibility must remain distinguishable from geographical coverage.
- Population dimensions vary between source tables.
- Measurement units and descriptive fields require source-specific interpretation.

### Reproducibility

The structural inventory is generated using
`scripts/build_source_inventory.py`.

Downloaded source datasets remain outside version control. Their versioned URLs and SHA-256 fingerprints are retained in the inventory.

The generated inventory does not establish redistribution permissions or complete semantic mappings.


# Official framework reconciliation

Reference: Productivity Commission, Closing the Gap
Annual Data Compilation Report, July 2026.

Relevant sections:
- Figure 1.1: National progress assessment.
- Figure 1.3: Data availability.
- Attachment 3: Dashboard data collection summary, pp. 138–149.
- Copyright and attribution, p. 2.

### Coverage

- The reference release contains 17 socio-economic outcomes and 19 socio-economic targets.
- Data is available for 18 targets, with progressassessed for 15. 
- The Agreement defines 146 socio-economic supporting indicators, of which 60 are reported in this release.
- 52 reported indicators have time-series data.
- The generated inventory identifies all 18 reported targets and all 60 reported supporting indicators.
- Target 9B has no reported observations.
- The four Priority Reforms do not yet have an agreed measurement approach for reporting progress.
- Supporting indicator 13c is listed in Attachment 3 without a source table or data collection.

### Statistical constraints

- Observation availability and assessment availability are independent.
- Percentage observations must not be universally constrained to a maximum of 100.
- National targets must not be applied as formal jurisdictional targets.
- Completed targets require an explicit assessment state.
- Methodological changes may prevent valid comparisons across reporting periods.
- Publisher table-reference discrepancies must be recorded and investigated rather than silently resolved.

### Licensing

The report is licensed under CC BY 4.0, excluding third-party material and the Commonwealth Coat of Arms.

Report-level licensing does not automatically establish redistribution permissions for underlying third-party datasets.

Attribution for transformed material:

Source: based on Productivity Commission 2026 data, Closing the Gap Annual Data Compilation Report,
July 2026, Canberra.
The application must not imply endorsement by the Productivity Commission.
