# Legacy migration baseline (CTG-01)

## Scope and provenance

The inherited Javalin application uses **Census-style demographic measures**, and a bundled CSV is explicitly labelled **2016 Census**. Its CSV importer references `database/lga_indigenous_status_by_age_by_sex_census_2016.csv` and handles Indigenous, non-Indigenous and Indigenous-status-not-stated categories.

`database/ctg.db` separately includes employment, attainment and demographic values. The importer targets `PopulationStatistics`, which is not one of the two tables in the current `ctg.db`; therefore, the importer alone does **not** establish how that analytical database was created.

The exact originating Australian Bureau of Statistics (ABS) tables, intermediate transformations and redistribution permissions for each committed legacy asset have **not yet been independently verified**.

Do not describe the legacy measurements or Gap Score as observations or progress assessments published by the Productivity Commission's July 2026 Closing the Gap Annual Data Compilation Report. The contemporary official-data ingestion effort is a separate data lineage.

## Reproducible baseline

- **Reference repository commit:** `285b983` for the original implementation; compare with the current `spring-migration` branch.
- **Build configuration:** The root `pom.xml` targets Java 16 and includes Javalin 3.13.11, Thymeleaf 3.0.12.RELEASE and SQLite JDBC 3.36.0.1.
- **Build limitation:** The inherited Maven Assembly Plugin lacks an explicit version. Record the build warning rather than modifying the historical implementation for this baseline.
- **Build command:** Run `mvn -B -DskipTests package` from the repository root.
- **Executable artifact:** `target/studio-project-0.1-SNAPSHOT-jar-with-dependencies.jar`.
- **Regression command:** `python3 scripts/test_legacy_baseline.py`.
- **Test data:** The regression suite uses the committed `database/ctg.db` snapshot and does not require live government endpoints.
- **HTTP testing:** The script starts the packaged application on port 7000, verifies its HTTP and SQLite behaviour, and terminates the server.
- **Environment limitation:** Port 7000 must be available. On some macOS systems, AirPlay Receiver uses this port.
- **Security limitation:** Do not deploy the legacy application publicly. Its inherited dependencies have outstanding security alerts, and the application binds to all network interfaces by default.

The historical build is retained for reproducibility. The new Spring Boot application maintains its own build and test configuration.

## Database inventory and disposition

| Object | Rows observed | Decision | Rationale |
| --- | ---: | --- | --- |
| `ctg.db` / `lga` | 563 | Adapt concepts, not data | Geographic identification remains useful, but source provenance and boundary vintage must be verified. |
| `ctg.db` / `outcome` | 3,270 | Retire as official-measure source | Legacy Census-style measurements and the `population15plus` denominator do not match current official indicator definitions. |
| `ctg.db` / `level2view` | 1,090 | Retire SQL/view; preserve as regression evidence | Provides historical outcome values used by Java queries that calculate unweighted averages of subgroup percentages. |
| `ctg.db` / `lgaCompareView` | 530 | Retire Gap Score; adapt interaction | Derived Gap Scores are not official Closing the Gap progress assessments. |
| `ctg_template.db` / `LGAs` | Not yet measured | Historical reference only | Establish source and rights before reusing any content. |
| `ctg_template.db` / `PopulationStatistics` | Not yet measured | Historical reference only | Census age, sex and Indigenous-status data associated with teaching import scripts. |
| `Movies.db` / teaching tables | Not relevant | Retire | Separate instructional dataset unrelated to Closing the Gap. |
| `database/lga_indigenous_status_by_age_by_sex_census_2016.csv` | Not yet measured | Historical reference only | Verify the originating ABS product, licensing conditions and transformations before reuse. |
| `database/create_tables.sql` | n/a | Retain for historical reproducibility | Documents the historical source/template schema. |
| `database/releases/catalogue.sqlite` | 23 definitions | Preserve until migration | Current Spring Boot target catalogue, separate from the legacy analytical database. |

The original SQLite objects are retained as evidence of historical application behaviour. Their existence does not establish that their statistical measures are suitable for the replacement analytical model.

## User journey disposition

| Legacy journey | Decision | Destination |
| --- | --- | --- |
| Index, introduction and resource links | Adapt | Accessible overview and official source links in Next.js. |
| Browse LGA outcome counts | Adapt | Expose geographic breakdowns only where official releases provide them. |
| Browse state outcome counts | Adapt | Release-qualified regional analytical API and visualisations. |
| Filter by Indigenous/non-Indigenous status and sex | Adapt conditionally | Respect each indicator's official disaggregations, definitions and limitations. |
| Legacy 0–100 Gap Score | Retire as statistical metric | Explain the historical formula; use official measures and assessments instead. |
| Compare LGAs by score, population or density | Adapt interaction; retire unsupported values | Permit geographic comparisons only with validated sources, boundaries and units. |
| Compare LGAs by distance | Adapt interaction | Use validated geographic coordinates and boundaries without relying on unsupported scores. |
| Legacy HTML server and templating | Retire | Spring Boot REST API and Next.js presentation. |

The replacement application should preserve useful exploratory interactions without assuming that the historical statistics, formulas or geographic coverage are compatible with official reporting.

## Statistical and presentation risks

- **Employment denominator:** The legacy database uses a population aged **15+** denominator for employment calculations. Official Closing the Gap Target 8 measures employment among people aged **25–64**. Migrating the legacy calculation directly would misrepresent the official indicator.
- **Unweighted averaging:** `JDBCConnection.dataByLga` and `dataByState` use `AVG(outcome*_iPercent)` and `AVG(outcome*_niPercent)` for percentage display, whereas count display uses `SUM(...)`. Averages of subgroup percentages are not generally equivalent to population-weighted aggregates.
- **Gap Score interpretation:** The legacy Gap Score is an application-specific derived measure. It must not be presented as an official Closing the Gap progress indicator or assessment.
- **Historical employment counts:** Adelaide Outcome 8 (All) returns **54 Indigenous / 9,168 non-Indigenous**. South Australia Outcome 8 (Female) returns **4,339 Indigenous / 351,907 non-Indigenous**. These are historical regression values, **not** current official Target 8 results.
- **Rounding:** Selected LGA percentages display one decimal place. Distance comparisons display population density and Indigenous proportion to two decimal places, and Gap Score to one decimal place. These conventions are retained as regression evidence, not mandatory requirements for the modern interface.
- **Dynamic SQL:** Several inherited methods concatenate form inputs directly into SQL query text. The replacement application must validate inputs and use parameterised queries rather than reproduce this implementation.
- **Data provenance:** The origins, transformation history, source definitions and rights associated with the legacy analytical database remain incompletely verified.

### Coordinate interpretation

Some legacy latitude and longitude values are stored using comma-decimal notation.

The JDBC-backed legacy distance comparison interprets these values numerically in a way that differs from correctly normalised coordinates. The regression suite deliberately reproduces this historical behaviour, yielding **20 LGAs** within the selected 100 km threshold around Adelaide.

This behaviour is retained for migration evidence only. Passing the historical distance regression does **not** establish geographic accuracy.

The new platform must validate and normalise geographic coordinates before performing spatial calculations. Geographic distance and boundary-based comparisons should be independently verified against appropriate authoritative sources.

## Verification status

The legacy application was built and tested successfully on **7 December 2026**.

- Maven packaging completed successfully using `mvn -B -DskipTests package`.
- The executable Javalin application started successfully on port 7000.
- All seven GET routes and four representative POST handlers returned HTTP 200.
- SQLite table and view counts matched the recorded baseline.
- Adelaide Outcome 8 employment counts matched **54 Indigenous / 9,168 non-Indigenous**.
- South Australian female Outcome 8 employment counts matched **4,339 Indigenous / 351,907 non-Indigenous**.
- The employment-gap selection returned **497 rows**.
- The historical distance comparison reproduced **20 LGAs** within the selected 100 km threshold.
- One-decimal and two-decimal display-formatting assertions passed.
- The regression suite completed with `PASS legacy HTTP/SQLite regression baseline`.

To reproduce these results from the repository root:

```bash
mvn -B -DskipTests package
python3 scripts/test_legacy_baseline.py
```

The regression script starts and stops the packaged legacy application automatically. Port 7000 must be available before execution.

These tests verify historical behaviour against the committed legacy dataset. They do **not** establish the statistical accuracy, geographic accuracy or official provenance of the underlying measurements.

## Attribution

The original RMIT University Studio Project starter code was written by Dr Timothy Wiley and Prof Santha Sumanasekara. Copyright RMIT University © 2021.

Retain existing contributor acknowledgements and third-party library credits, including those associated with the original user interface, visualisation libraries and teaching materials.

The exact licensing and redistribution rights of the inherited Census-derived extracts and analytical database must be verified before those materials are republished or incorporated into a new public data product.

The contemporary Closing the Gap platform is an independent software project and is not endorsed by the Australian Government or the Productivity Commission.