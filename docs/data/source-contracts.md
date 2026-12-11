# Official data contracts

Reference releases: Productivity Commission's Closing the Gap Annual Data Compilation Report, published on 29 July 2026.

- [Annual data report](https://www.pc.gov.au/closing-the-gap-data/annual-data-report/2026/)
- [National Agreement](https://www.closingthegap.gov.au/national-agreement)
- [Data dashboard](https://www.pc.gov.au/closing-the-gap-data/dashboard/)
- [Data interpretation guidance](https://www.pc.gov.au/closing-the-gap-data/explain/interpret-data/)

<br>

## Target 8 (Employment)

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

- Published percentages are retained as authoritative observations.
- Arithmetic reconciliation against published numerator and denominator counts permits a tolerance of 0.1 percentage points.
- The Victorian 2016 observation demonstrates that published counts may not reproduce the published percentage exactly after rounding.
- Calculated percentages must not overwrite published values.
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

### ABS employment compatibility pilot

The offline review compares three Census items in *ABS Data by region, 2011–25* with explicitly labelled actuals in PC table `CtG8A.1`. The ABS update is dated 10 November 2026. The responses identify dataflow `ABS:ABS_REGIONAL_ASGS2021(1.7.0)`. The PC remains authoritative for the official target, trajectory and assessment. The release-specific contract records the exact query URLs, fingerprints, original ABS labels, PC selectors, units and expected joint slices. [Pilot contract](target-08-compatibility-v1.json) · [ABS release and methodology](https://www.abs.gov.au/methodologies/data-region-methodology/2011-25) · [PC Target 8 specifications](https://www.pc.gov.au/closing-the-gap-data/dashboard/outcome-area/economic-participation/)

| Geography and Census year | Employed persons, PC / ABS (`ING_LFSP1`) | Published percentage, PC / ABS (`ING_LFSP2`) | Applicable population, PC / ABS (`ING_LFSP3`) |
|---|---:|---:|---:|
| Australia 2016 | 134646 / 134646 | 51.0 / 51 | 264129 / 264129 |
| Australia 2021 | 188797 / 188797 | 55.7 / 55.7 | 338967 / 338967 |
| Victoria 2016 | **11300 / 11306** | 57.3 / 57.3 | 19738 / 19738 |
| Victoria 2021 | 17309 / 17309 | 62.0 / 62 | 27928 / 27928 |

On 11 December 2026 the original-file run paired 12 unique cells. Eleven agreed numerically. ABS reported six more employed people in Victoria in 2016. The cause is unresolved. All three proposed relationships have classification `unverified`. Victoria’s fourth ABS item, `ING_EMP3`, was 57.9% in 2021 and is `contextual_only` because its responding population is aged 15–64. Exact-equivalence approvals total zero. [ABS items and geographic coverage](https://www.abs.gov.au/methodologies/data-region-methodology/2011-25/14100DO0010_2011-25.xlsx)

The ABS denominator exclusions, residence rules, treatment of Other Territories and handling of unstated status still require item-level reconciliation. The API identifies ASGS Edition 3 (2021). The `Dataset Info` sheet of the Victoria workbook identifies ASGS 2016. Retain both claims pending review by geography and observation period. [ABS dataflow](https://data.api.abs.gov.au/rest/dataflow/ABS/ABS_REGIONAL_ASGS2021/1.7.0) · [Victoria workbook](https://dbr.abs.gov.au/processedData/xlsx/STE_2.xlsx)

#### Private evidence and reproduction

The private archive at `~/datasets/ctg/abs/2026-11/target-08/` contains three untouched SDMX-CSV responses, the dataflow and structure XML, the item list and the Victoria workbook. Its `manifest.json` records URLs and query parameters, collection and update, filenames, sizes, SHA-256, available dataflow identifiers, attribution and rights status. Acquisition times use the original downloaded files’ UTC modification times as local completion evidence. The ABS publisher revision identifier is unknown. Public redistribution and export remain under review. Credit the Australian Bureau of Statistics and the underlying Census collection, cite the release and identify adaptations. [ABS terms](https://www.abs.gov.au/website-privacy-copyright-and-disclaimer) · [ABS attribution guidance](https://www.abs.gov.au/how-cite-abs-sources)

Run the comparison and checks from the repository root. They use the Python standard library.

```sh
pc_dir="$HOME/datasets/ctg/2026-07"
abs_dir="$HOME/datasets/ctg/abs/2026-11/target-08"
work=$(mktemp -d)
python3 -B scripts/profile_abs_target_08.py --pc "$pc_dir/target-08.csv" \
  --abs "$abs_dir/australia.csv" --abs "$abs_dir/victoria.csv" \
  --abs "$abs_dir/victoria-context.csv" --output "$work/review.json"
python3 -B scripts/test_abs_target_08.py
python3 -B scripts/test_ux_capabilities.py
python3 -B scripts/test_semantic_feasibility.py
python3 -B scripts/reconcile_target_08.py "$pc_dir/target-08.csv"
python3 -B scripts/reconcile_target_11.py "$pc_dir/target-11.csv"
```

The Python 3.9.6 and 3.13.13 original-file runs used opposite input orders. `cmp` verified identical 26,927-byte JSON reports with SHA-256 `81d5fd39c24cedc192abead98ced0d1f3bac0229ebdd744304492314565df994`. A copy is held at `~/datasets/ctg/audit/abs-target-08-v1/review.json`. The 14 synthetic pilot tests passed on both interpreters. The PC reader requires the selected manifest row’s release date to match the contract exactly, including when the artifact checksum is valid. The 8 UX tests, 3 semantic tests and both original PC reconciliations also passed.

Each compared cell retains its source artifact, one-based data record, column, raw value and original dimension fields. The SDMX parser also retains the status, multiplier and comment. A blank, nonnumeric marker or qualified ABS value yields `not_compared`. The comparison uses decimal subtraction (ABS minus PC). The PC role must be explicitly actual and free of conflict or uncertainty. The returned ABS CSV has no observation-role field, so its role stays `unlabelled`. Unknown hashes, structures, flows, units, missing expected cells and ambiguous keys fail before a report is written. An existing identical output can be reused. Different evidence requires a fresh path.

The UX inventory is generated locally. For the 29 July 2026 release it has 496 records and 36 columns. All 490 source-backed entries are pending semantic, boundary and rights review. The same shell can reproduce its digest.

```sh
python3 -B scripts/build_ux_capabilities.py "$pc_dir" "$work/ux.csv"
shasum -a 256 "$work/ux.csv"
# 6107e3b89f18509ff026073604278fb28ba15bd48a62055da52254f926c1497c
```

#### Contracts for the next implementation

`--contract` selects an independent mapping version. Each report identifies the contract digest, publishers, collection releases, known source revisions, raw checksums and observation periods. The application publication snapshot is null. A changed input under the same publisher release needs a separately reviewed fingerprint and a new output path.

The next independently testable patch would use the two original Target 8 releases to exercise mapping selection by publisher, collection, release, structure and revision evidence. Both source adapters could emit a common cell with a publisher-qualified series and slice key, raw and typed value, unit, status, observation role, uncertainty, geography edition and source locator. Comparing the 56 stable national cells across different artifacts would test that identity independently of filenames, row order and release-specific description columns. Target 11’s revisions and Target 16’s method break provide subsequent tests for supersession and comparison restrictions. Database migrations, publication snapshots and production acquisition belong to their existing roadmap issues.

<br>

## Target 11 (Youth detention)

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

## Release-wide source inventory

The July 2026 reference release exposes 17 versioned CSV datasets covering socio-economic outcome areas 1–17.


The enriched inventory contains:

- 252 distinct source tables.
- 490 source-derived table, measure and unit combinations.
- 496 inventory entries in total.
- 186 target-related entries, including unavailable Target 9B.
- 306 supporting indicator entries, including unavailable indicator 13c.
- Four Priority Reform entries awaiting an agreed measurement approach.
- All 19 socio-economic targets and four Priority Reforms.
- 60 reported supporting indicators and one explicitly unavailable indicator.

Collection metadata is enriched using Attachment 3 of the July 2026 Annual Data Compilation Report.

All 17 local source checksums have been verified against the inventory. The Target 8 checksum also matches the independently pinned reference checksum.

Structural validation identified no duplicate inventory entries or malformed source hash values.

Semantic interpretation and redistribution permissions remain subject to verification.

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


## Official framework reconciliation

Reference: Productivity Commission, Closing the Gap
Annual Data Compilation Report, July 2026.

Relevant sections:
- Figure 1.1: National progress assessment.
- Figure 1.3: Data availability.
- Attachment 3: Dashboard data collection summary, pp. 138–149.
- Copyright and attribution, p. 2.

### Coverage

- The reference release contains 17 socio-economic outcomes and 19 socio-economic targets.
- Data is available for 18 targets, with progress assessed for 15.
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

### Licensing and attribution

- The July 2026 Annual Data Compilation Report is licensed under CC BY 4.0, excluding third-party material and the Commonwealth Coat of Arms.
- The application uses publicly released official datasets, subject to applicable source-specific licensing conditions.
- Original datasets are retained outside version control. Synthetic fixtures support reproducible testing.

Attribution:

- Source: based on Productivity Commission 2026 data, Closing the Gap Annual Data Compilation Report, July 2026, Canberra.
- The application must not imply endorsement by the Productivity Commission.


<br>

## Historical release comparison

The July 2025 and July 2026 releases were compared using Outcomes 8, 11 and 16 as representative sources.

### Structural findings

| Outcome | Records (2025/2026) | Tables (2025/2026) |
|---|---:|---:|
| 8 | 760 / 863 | 12 / 14 |
| 11 | 814 / 990 | 13 / 15 |
| 16 | 405 / 488 | 11 / 11 |

The comparison identified:

- Added and removed descriptive columns.
- Additional demographic dimensions.
- Additional geographical aggregation fields.
- New and removed source table identifiers.
- Changes in measurement units and uncertainty representations.
- Encoding differences between publication releases.

The 2025 Outcome 11 and Outcome 16 files failed strict UTF-8 decoding but decoded successfully using Windows-1252. Publisher encoding remains unconfirmed.

### Source fingerprints

July 2025 SHA-256 fingerprints:

- Outcome 8:`3c204e3a43e76f4b703c26ac2ab4a09f1acc3292be8d6199d979d9ea37785c36`
- Outcome 11:`a30635a1a5497cd07702e1509553ccd3f2d0e0eedecfe1de91edbf0c7c56f394`
- Outcome 16:`dd28d12efbc36312942f001472e0d71415677bef97237202a75e6b78f3a23588`

### Implementation constraints

- Preserve original source bytes and fingerprints.
- Maintain release-specific source mappings.
- Separate canonical indicator identities from publisher table identifiers.
- Support extensible dimensions and measurement units.
- Preserve historical publication versions.
- Validate statistical comparability before combining observations across releases.
- Record decoding decisions explicitly.
- Do not interpret removed columns or tables as evidence that historical observations were deleted.


### Observation reconciliation

#### Target 8 (Stable observations)

- All 56 extracted national actual values in CtG8A.1 match across the 2025 and 2026 releases after accounting for descriptive field and label changes.
- The national employment rates remain 51.0% in 2016 and 55.7% in 2021, with matching numerator and denominator counts.
- Observation type moved from Description2 to Description7. Denominator qualifications moved from Description7 to Description3.

#### Target 11 (Historical revisions)

- The national youth detention rate for 2023–24 was revised from 26.1 to 26.4 per 10,000.
- The corresponding average daily detention count changed from 460.4 to 464.7, while the population denominator remained 176288.
- Additional historical rate revisions were identified for 2019–20 through 2022–23.
- The 2026 release introduces the 2024–25 observation of 25.7 per 10,000.
- Observation type moved from Description3 to Description7. Measurement representation moved from Description2 to Description6.
- Publication versions must remain independently recoverable. The cause of each numerical revision has not been independently established.

#### Target 16 (Methodological discontinuity)

- The primary measure changed from languages being spoken to languages being spoken/used.
- The 2025 release reports 123 languages in 2018–19.
- The 2026 release reports 177 languages in 2025–26.
- These observations must not be treated as directly comparable. The 2026 Annual Data Compilation Report identifies methodological changes affecting progress assessment.
- Historical source records must remain accessible, with explicit comparability restrictions.

### Verification scope

- The comparison covers representative national observations from the primary target tables for
Outcomes 8, 11 and 16.
- It does not establish equivalence across every jurisdiction, supporting indicator or demographic breakdown.


## Automated source reconciliation

The representative source contracts are verified against the pinned July 2026 datasets using executable reconciliation scripts.

### Execution

```bash
python3 scripts/reconcile_target_08.py \
  ~/datasets/ctg/2026-07/target-08.csv

python3 scripts/reconcile_target_11.py \
  ~/datasets/ctg/2026-07/target-11.csv
```

### Verification results

Both reconciliation scripts passed against the original downloaded datasets.

Verified characteristics include:

- Source fingerprints and structural integrity.
- National and Victorian observations.
- Numerator and denominator reconciliation.
- Supported demographic breakdowns.
- Calendar and financial-year reporting periods.
- Fractional detention counts.
- Policy trajectories and regression estimates.
- Negative regression estimates and numeric zero.
- Progress assessment codes and categorical confidence.
- Separate uncertainty records.
- Preservation of non-numeric source markers.

The Target 8 arithmetic tolerance of 0.1 percentage points is a project-specific verification decision, not an official publisher tolerance.

These checks establish reproducible source-level evidence. They do not establish redistribution permissions, complete semantic mappings or production ingestion correctness.
