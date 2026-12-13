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

## Analytical capability assessment

The optional Issue 3 assessment extends the semantic audit. It uses the same verified PC records, manifest and inventory. For the nine selected ABS workbook items it resolves the sheet by name, joins the item list by measure code, verifies units and selects the period by its column heading. For the four SDMX items it calls the existing Target 8 compatibility reader. The private report includes workbook cell addresses, item-list rows, original numeric text and PC data-record numbers. The registry and the wireframe matrix contain the reviewable decisions. [Registry](analytical-capability-rules-v1.json) · [Pilot results and UX matrix](analytical-capability-matrix.md)

### Decision and evidence contract

| Field or evidence | Interpretation |
|---|---|
| Coverage | Each inventory entry carries its original source metadata. For measured series the audit groups records by the full non-period dimension and qualification tuple within the artifact, table, measure and unit. It retains each period and geography cell separately, including duplicate records, uncertainty, original tokens and partial aggregates. |
| Structural candidates | A geographic comparison candidate requires numeric jurisdictions on the same explicit actual record. A trend candidate requires repeated periods at a single geography with the same complete tuple. Unlabelled, ambiguous or uncertainty rows remain inspectable. These tests confer no statistical or public permissions. |
| Review scope | A rule resolves to enumerated PC record/column pairs, workbook item/period cells, SDMX keys, a bounded historical selection or a specific definition. The material fingerprint covers the resolved source identities and bytes' hashes, evidence list, methodology, mapping version, reviewer, rights and decision. A change to any member revokes the decision for the selection. |
| Source relationship | `reviewed_exact_equivalent`, `reviewed_compatible_comparison`, `contextual_only`, `incompatible` and `unverified`. A positive cross-publisher review requires an explicit statistical sign-off and evidence for every statistical axis. The first class requires agreement on every axis. The second can carry reviewed qualifications. |
| Operations and UI | The registry lists analytical operations independently of eligible UI elements. An authorised standalone contextual point can appear without a cross-source comparison. Inspection of an unverified pair is private. The PC remains the source of official observations, policy endpoints and assessments. |
| Availability and rights | A definition, an unresolved marker and a reviewed suppression state have separate behaviours. Public display and export each require a signed, source-specific rights decision. Public rights can remain unresolved after a statistical decision. |
| Revalidation | Changed releases or unknown source bytes can fail validation before report generation. A changed evidence digest yields `revalidation_required`, clears the operations and UI, and withholds display and export. To review a change, retain the earlier registry and outputs, inspect the changed slices and methodology, and record a new version with the appropriate reviewer. Regenerating a report never updates a registry fingerprint. |

The offline contract binds the local evidence and the recorded interpretation of linked publisher guidance. Live methodology and terms pages may change. Before statistical or rights approval, retain a dated source version or a permitted snapshot, record the approving reviewer and verify the item-level interpretation against it. No publisher revision or retrieval date has been inferred for the historical PC files.

### Reproduction

Run from the repository root. The originals, generated inventory and both analytical JSON reports belong in private storage. A clean checkout can regenerate the required UX CSV into a fresh directory. The commands use the Python standard library.

```sh
ctg_dir="$HOME/datasets/ctg"
work=$(mktemp -d)
python3 scripts/build_ux_capabilities.py "$ctg_dir/2026-07" "$work/ux.csv"
for run in first second; do
  python3 scripts/audit_semantic_feasibility.py \
    "$ctg_dir/2026-07" "$work/$run" --ux "$work/ux.csv" \
    --capability-rules docs/data/analytical-capability-rules-v1.json \
    --abs-directory "$ctg_dir/abs/2026-11/target-08" \
    --historical-directory "$ctg_dir/2025-07"
done
diff -qr "$work/first" "$work/second"
shasum -a 256 "$work/ux.csv" "$work/first"/analytical-*.json
(cd scripts && python3 -m unittest test_analytical_capabilities test_abs_target_08 test_semantic_feasibility test_ux_capabilities)
python3 scripts/reconcile_target_08.py "$ctg_dir/2026-07/target-08.csv"
python3 scripts/reconcile_target_11.py "$ctg_dir/2026-07/target-11.csv"
```

### Verification on 12 December 2026

- Two original-file runs produced byte-identical outputs across Python 3.13.13 and 3.9.6. The five semantic audit files retain their existing format. The regenerated UX inventory matched the maintainer's file, SHA-256 `6107e3b89f18509ff026073604278fb28ba15bd48a62055da52254f926c1497c`.
- `analytical-coverage.json`, SHA-256 `159fac1e6c418dca5510c24b7b7aba5d37e58db8fa2d17f83ac93918d4c892d7`, covers 496 inventory entries, 5,254 distinct joint PC slices and 188,469 wide geography cells. The bounded ABS evidence covers nine Victoria workbook series and four SDMX items. Of 45 item-period cells in the workbook selection, 27 are numeric across the three Census years and 18 are blank. The comparison uses only 2016 and 2021.
- `analytical-review.json`, SHA-256 `47cfd89aff7c834b6d0ff4c660186fe8d66e2d6766b3b0b577bc761dd82954be`, resolves 16 engineering-reviewed selections. Thirty PC–ABS pairs yielded 29 numerical agreements. No cross-publisher pair has a positive statistical approval. Both reports are retained under `~/datasets/ctg/audit/analytical-capabilities-v1/`.
- Historical scope covers the July 2025 and July 2026 PC files for 8, 11 and 16. The review records changes to headers, table IDs, dimension and descriptive labels, units, geography columns and qualifications. The 56 selected national Target 8 actuals match. For Target 11, the 2023–24 rate and count were revised while the related December 2023 denominator was stable. The Target 16 primary series changed definition and reference period. These results apply to the recorded selections. [July 2025 release](https://www.pc.gov.au/closing-the-gap-data/annual-data-report/2025/) · [July 2026 release](https://www.pc.gov.au/closing-the-gap-data/annual-data-report/2026/)
- All 39 offline tests passed on each interpreter, and both current-release reconciliation scripts passed against the originals. The 14 new tests cover observed dimension combinations, disallowed operations, marker treatment, independent rights, named workbook joins, stale review and preservation of previous evidence. Simulated changes include an added column, renamed age dimension, revised same-key value, changed boundary edition and changed definition. A Python 3.12 CI job runs the four offline suites using synthetic fixtures. The original-file checks require the private archive.

The remaining decisions are item-level denominators and exclusions, residence, geographic edition and boundary assets, confidentiality and interval interpretation, and rights to display or export PC, ABS and third-party material. Publisher terms and the source attribution belong with the relevant release. Statistical compatibility alone cannot authorise redistribution. [PC copyright](https://www.pc.gov.au/copyright/) · [ABS copyright and exceptions](https://www.abs.gov.au/website-privacy-copyright-and-disclaimer)

## Publisher review and architecture readiness

The 13 December 2026 engineering review covers every one of the 16 existing selections, including all 30 paired Census cells. Each rule retains its original evidence digest and gains a separately dated publisher review. The newer classification answers a specified statistical question about the identified slices. The reviewer is Codex, acting in an engineering capacity. Designated statistical and rights sign-offs are pending. The earlier review can still be reproduced. [Item and slice decision tables](analytical-capability-matrix.md#publisher-review-of-13-december-2026) · [Versioned rules and source identities](analytical-capability-rules-v1.json)

### Rights by source and use

| Source and permitted scope | Public display and adaptation | Filtered download and redistribution | Attribution and outstanding decision |
|---|---|---|---|
| ABS-produced, publicly released Census aggregates in DBR and the ABS population cube | CC BY 4.0 permits displaying and adapting covered material, including making a chart. | Sharing covered values and derived tables is permitted subject to licence conditions. Attribute in each export, retain relevant notices, link the licence and identify modifications. | Credit Australian Bureau of Statistics, collection, table/item, period, release, URL and access date. Record whether figures were selected, joined or calculated. Exclude logos, Coat of Arms, trade marks, microdata, third-party material, Census artwork and product branding. Confirm content and attribution at the rights gate. [ABS terms](https://www.abs.gov.au/website-privacy-copyright-and-disclaimer) · [ABS citation formats including Data API](https://www.abs.gov.au/how-cite-abs-sources) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| PC-authored compilation, definitions and analytical material | CC BY 4.0 covers PC-produced material, with attribution and no implied endorsement. Verify ownership of Agreement text and supplied material separately. | The same conditions apply to covered downloads and republication. Mixed workbooks can include excluded source content and insignia. Link to the publisher for original files. | For PC material use “Source: Productivity Commission”. For adaptations use “Source: based on Productivity Commission data”. Include the release and underlying source. PC excludes third-party material, its logo and the Commonwealth Coat of Arms. [PC terms](https://www.pc.gov.au/copyright/) |
| PC outcomes 5/7/8/9a and SE11c.1 with unpublished ABS inputs | The underlying material carries a separate supplier interest. An ABS public aggregate with the same value has its own provenance and grant. | Hold display of supplied values, transformation, extract download and redistribution pending the actual supply/product terms or clearance. | PC CtG8A.1 identifies 2021 TableBuilder and unpublished historical Census data. SE11c.1 identifies a customised ABS report. ABS states that where a customised report gives no licence indication, full copyright applies. Retrieve the grant applicable to these releases. [PC Target 8 workbook](https://assets.pc.gov.au/2026-07/ctg-202607-ctg08-economic-participation-data-tables.xlsx?VersionId=SmMizboKUpMersz_qhR4eBJH9thpKN9L) · [ABS exceptions](https://www.abs.gov.au/website-privacy-copyright-and-disclaimer) |
| PC Target 11, unpublished AIHW youth justice counts and published ABS population inputs | AIHW licences eligible material downloadable from its website under CC BY 4.0, subject to exceptions and any specific product notice. Confirm downstream use of the unpublished NMDS extract separately. | Hold redistribution of the mixed official cells pending clearance. Standalone published ABS population inputs have their own conditional basis. | Credit AIHW, PC and ABS according to source and transformation. Obtain the applicable NMDS supply terms and any joint-owner requirements. [AIHW terms and attribution](https://www.aihw.gov.au/copyright) |
| PC Target 16, AIATSIS survey/report inputs | The AIATSIS website notice addresses specified unaltered, personal/non-commercial uses. It does not establish public adaptation rights for the unpublished NILS/NILR input. | AIATSIS requires approval for retransmission of its website material. Establish dataset-specific public display, adaptation and redistribution terms, including applicable community protocols. | Credit PC, AIATSIS, survey edition and any agreed community attribution. Use publisher links pending clearance. [AIATSIS terms](https://aiatsis.gov.au/copyright) |
| Boundary files and basemap assets | The pilot inspected codes and editions. It did not acquire or qualify a boundary layer. | Distribution of geometry, tiles or a map download requires a separate asset-specific review. | Record the selected file, edition, supplier, third-party inputs and licence before enabling maps. A grant for statistics cannot be inherited by a map asset. |

A rights finding records the evidence for each proposed use. A publication decision also needs a designated reviewer, scope, effective version and attribution text. For a mixed export, evaluate every component, including geography assets. Source-specific and third-party exceptions stay attached when records are copied or adapted. This review grants no public operations.

### Requirements for Issue 4

| PostgreSQL/domain requirement | Acceptance evidence for a later implementation |
|---|---|
| Identify publisher, collection, release, update, optional publisher revision, immutable raw artifact and versioned mapping independently. Separate reference period, publication, retrieval/import and application publication snapshot. | A PC CSV and workbook can support one release. An ABS theme workbook, state workbook and SDMX response can have different creation dates, identifiers and fingerprints. Keep an unknown publisher revision null. Replaying the same inputs is idempotent. |
| Give source observations stable, source-scoped identities with immutable versions. Retain original table/item, row, column, value text, decimal precision, period, unit, role and source flags. | Keep both Victorian 2016 employment counts and both 2023–24 detention vintages. A correction creates a version and switches the publication snapshot atomically. Prior approved data remains queryable. |
| Model population, denominator and supported joint dimensions, including Indigenous status, age, sex, residence/enumeration basis, geography scheme/code/edition and aggregate scope. | Resolve state 2 across the selected artifacts while retaining their distinct vintage assertions. An Australian total, partial-jurisdiction total and state sum must have different identities. A 9a person count must retain its dwelling eligibility rule. |
| Store many-to-many derivation and evidence links, typed statistical roles, interval representation, and release/table-specific value dictionaries. | Link the December estimate to two June source cells or aggregates and its averaging and rounding steps. Store 95% CI half-width separately from its point and categorical assessment confidence. Raw zero, blank, not published, not available, not applicable and nil-or-rounded-to-zero remain distinct where source evidence permits. |
| Keep compatibility rules and engineering findings separate from statistical sign-off, rights-by-use, UI operations and publication authorisation. Bind scope and exceptions to artifact hashes, full slice, mapping, method evidence and reviewer. | The Victoria 2016 numerator can remain unresolved alongside comparable rates. A new revision or changed method requires revalidation. Version the dated rights decision, licence exception and credit for each component. |
| Preserve official framework identities, observation authority and policy/assessment roles independently of contextual sources. Retain the existing public 23-definition contract and separate reader/staging privileges. | A definition-only target resolves without a fact. An ABS contextual card cannot supply an official PC assessment. Restrict the public reader to approved snapshots, allowed slices and allowed uses. |

**Readiness.** Issue 4 can proceed with this general model. The unresolved extraction lineage, exact boundary concordance and supplier permissions affect individual relationship and publication records. They do not require a different schema if the model can represent unknowns, multiple evidence sources and independently versioned decisions. The analytical API contract needs explicit publisher/release/snapshot, role, qualification, original unit and marker, review status, provenance, and operation-specific eligibility with a reason. Those needs are established now. Specific comparisons, maps, public fields containing restricted values and exports remain gated. Architecture and wireframe sign-off remain with the maintainer. [Issue 4](https://github.com/alvaropenaleon/ctg-outcome-tracker/issues/4)

**Issue 6 boundary.** Discovery, host/redirect/size/time checks, conditional retrieval, immutable file storage, checksums, retrieval receipts, source-change detection and quarantine belong to acquisition. Issue 4 must be able to reference the resulting artifacts, attempts and revisions. The downloader cannot determine equivalence, approve rights or activate an official replacement series. [Issue 6](https://github.com/alvaropenaleon/ctg-outcome-tracker/issues/6)

### Replaying the publisher review

Use the earlier reproduction command with the additional `--review-directory` argument. The directory contains the five supplemental originals and a private capture manifest. The registry pins their URLs, release labels, available revision IDs, byte digests and worksheet locators. Linked live methodology and terms pages record the basis of this dated interpretation; later changes require review.

```sh
ctg_dir="$HOME/datasets/ctg"
review_dir="$ctg_dir/audit/publisher-review-2026-12-13"
work=$(mktemp -d)
python3 scripts/build_ux_capabilities.py "$ctg_dir/2026-07" "$work/ux.csv"
python3 scripts/audit_semantic_feasibility.py "$ctg_dir/2026-07" "$work/report" \
  --ux "$work/ux.csv" --capability-rules docs/data/analytical-capability-rules-v1.json \
  --abs-directory "$ctg_dir/abs/2026-11/target-08" \
  --historical-directory "$ctg_dir/2025-07" --review-directory "$review_dir"
python3 -m unittest discover -s scripts
```

The generated `analytical-review.json` includes the earlier `rules` decisions and the later `publisher_review.decisions`. Each later decision points to original slices by index, carries its rights findings, and records an explicit exception for any blocked sub-selection. Omitting the supplemental directory replays the original assessment. All publisher originals and private reconciliation reports stay outside Git.


On 13 December 2026 the two original-file runs produced seven byte-identical audit files across Python 3.13.13 and 3.9.6. The final private report is `analytical-review-02.json` in the publisher review directory, SHA-256 `b9cefbb9e1e98871bbf1cb4d731a7e13e62c2c3dfbb8693981ac4e02dfc9dd0e`. It includes the item-specific Other Territories evidence in Table 1 rows 55 and 57. The earlier same-day report predates that check. The original 12 December review remains independently reproducible. All 44 offline tests and the two original-file PC reconciliation scripts passed locally.
