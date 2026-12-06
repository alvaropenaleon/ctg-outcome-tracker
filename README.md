# Closing the Gap Outcome Tracker

## Introduction and goals

Closing the Gap Outcome Tracker is an open-source software engineering project aimed at making Australia's National Agreement on Closing the Gap easier to explore, interpret and understand.

The project is being developed into an independent, interactive data platform that combines official government statistics, historical trends, geographic comparisons and transparent source information.

It is also a substantial modernisation of an earlier Java application, replacing the legacy Javalin architecture with a production-oriented full-stack system built around Spring Boot, PostgreSQL and Next.js.

The current Spring Boot application serves a catalogue of all 23 Agreement targets through a REST API. Official-data discovery, source inventory and representative statistical reconciliation have been established. The complete analytical platform remains under development.

| Goal | How to verify it | Status |
| --- | --- | --- |
| Represent the complete Agreement | `GET /api/targets` returns 23 ordered definitions with stable identifiers and official source links. | Verified |
| Establish authoritative data provenance | Versioned source manifest, SHA-256 verification and inventory across all 17 outcomes. | Verified |
| Reconcile contrasting official statistical measures | Automated reconciliation of employment and youth detention measures against the July 2026 datasets. | Verified |
| Provide reproducible backend engineering | Java 21 builds, integration tests, executable packaging and GitHub Actions CI. | Verified |
| Store official data in versioned releases | PostgreSQL, Flyway migrations, validated ingestion and atomic release publication. | Planned |
| Deliver an interactive public explorer | Maps, trends, comparisons, accessible tables and source-qualified exports. | Planned |
| Publish a reproducible public deployment | Documented deployment, automated verification, recovery procedures and a public demonstration. | Planned |

## Architecture

The project separates data acquisition, validation, publication, analytical access and presentation.

The existing Spring Boot backend implements the first application boundary: a read-only SQLite catalogue containing definitions for all 23 targets. It uses controller, service and repository layers and exposes the definitions through REST.

The target architecture replaces catalogue-only persistence with PostgreSQL and introduces a separately executable Java ingestion worker. Official releases will be discovered, downloaded, verified, validated and staged before an atomic publication operation makes an approved release available to readers.

The public application will use Next.js and TypeScript for interactive data exploration, with Spring Boot providing the analytical API. Public reads and private ingestion operations will have separate database privileges.

```mermaid
flowchart TD
    A["Official government releases"] --> B["Java acquisition worker"]
    B --> C["Source verification and validation"]
    C --> D[("PostgreSQL staged releases")]
    D --> E["Atomic release publication"]
    E --> F[("Active data release")]
    F --> G["Spring Boot analytical REST API"]
    G --> H["Next.js public explorer"]

    I["National Agreement definitions"] --> J[("Current SQLite catalogue")]
    J --> K["Current Spring Boot catalogue API"]
```

The SQLite catalogue is an existing implementation, not the intended production database. The diagram distinguishes the current catalogue from the planned release-aware data platform.

Architectural decisions will be documented alongside implementation where significant trade-offs require an explicit record. GitHub Issues and Projects remain the source of truth for delivery planning.

## Contents

- [The data set](#the-data-set)
- [Constraints](#constraints)
- [Used tools](#used-tools)
- [Pipelines](#pipelines)
- [Demo](#demo)
- [What breaks](#what-breaks)
- [Conclusion](#conclusion)
- [Appendix](#appendix)

## The data set

The National Agreement on Closing the Gap defines 19 socio-economic targets and four Priority Reform targets. Official data is published through Australian government sources, including the Productivity Commission's Closing the Gap reporting programme.

The current reference release is the **Closing the Gap Annual Data Compilation Report, July 2026**, published on 29 July 2026.

The initial official-data work establishes:

- A versioned acquisition manifest for 17 outcome datasets, with source URLs and SHA-256 fingerprints.
- An inventory of 496 source entries, distinguishing target measures, supporting indicators, Priority Reforms and unavailable observations.
- Metadata drawn from the report's Attachment 3, including collection descriptions, reporting frequency and published disaggregation information.
- Automated reconciliation of Target 8 employment statistics and Target 11 youth detention statistics.
- Explicit distinctions between observations, counts, denominators, projections, policy endpoints, assessments and suppression markers.
- Synthetic, reproducible test fixtures that do not require redistributing the full original datasets.

The data model must account for different measurement units, reporting periods, geographic coverage, revisions and source-specific qualifications. Indicators cannot be assumed to support every possible geographic or demographic combination.

Original official datasets are retained outside version control. Dataset attribution, applicable licensing conditions and any limitations on public redistribution must be respected.

[National Agreement targets](https://www.closingthegap.gov.au/national-agreement/targets) · [Priority Reforms](https://www.closingthegap.gov.au/national-agreement/priority-reforms) · [July 2026 annual report](https://www.pc.gov.au/closing-the-gap-data/annual-data-report/2026/) · [Source contracts](docs/data/source-contracts.md) · [Source inventory](docs/data/source-inventory.csv)

## Constraints

- **Statistical integrity.** Observed results, policy targets, trajectories, regression estimates and official progress assessments must remain distinct. Missing or suppressed data must not be presented as zero.
- **Source provenance.** Published values must remain traceable to their release, source table, measurement definition and relevant qualifications. Historical revisions must not be silently overwritten.
- **Geographic validity.** Comparisons and maps must respect the source's geographic resolution, boundary vintage and supported demographic breakdowns.
- **Legacy compatibility.** The original Javalin application provides migration evidence, but its calculations and data definitions must not be mistaken for the official statistical framework.
- **Public accessibility.** The explorer must work across desktop and mobile devices, support keyboard navigation and provide accessible tabular alternatives to graphical visualisations.
- **Operational reliability.** Failed imports must not interrupt public reads. Publication, recovery and rollback must be reproducible and verifiable.
- **Security and licensing.** Public API access must remain separate from private ingestion privileges. Dependencies, data rights, third-party assets and contributor attribution require appropriate verification.
- **Hosting cost.** The deployment should operate without recurring paid services, subject to verified provider limits and resource availability.

The application is an independent project and must not imply government endorsement.

## Used tools

| Area | Current implementation | Planned development |
| --- | --- | --- |
| Backend | Java 21, Spring Boot 4, Spring MVC, Spring JDBC | Analytical REST API, input validation and release-aware repositories |
| Database | Read-only SQLite catalogue | PostgreSQL, Flyway, indexed analytical queries and role separation |
| Frontend | REST catalogue available to API clients | Next.js, TypeScript, responsive interactive explorer |
| Visualisation | Not yet implemented | Interactive trends, geographic exploration, comparisons and accessible tables |
| Data engineering | Official source discovery, pinned manifest, source inventory and reconciliation scripts | Independent Java worker, durable acquisition, validation and atomic publication |
| Testing | Maven Wrapper, HTTP integration tests, source reconciliation and synthetic fixtures | PostgreSQL Testcontainers, failure-path tests, performance benchmarks and browser tests |
| Delivery | GitHub Actions backend CI, Java 21 devcontainer, executable JAR | Containerised deployment, release verification, backup, restoration and rollback |
| Security | Dependency inventory, CycloneDX SBOM and OSV vulnerability assessment | Continued dependency monitoring and production security verification |

The selected technology stack is intentionally focused on a maintainable, independently deployable full-stack application rather than introducing distributed services without a demonstrated need.

## Pipelines

The project contains two separate development paths: the existing application catalogue and the official-data platform.

**Current catalogue pipeline**

Agreement definitions are represented in SQL and stored in a read-only SQLite snapshot. Spring Boot loads the catalogue through its repository layer and exposes the definitions through `/api/targets`.

[Catalogue seed SQL](backend/src/main/resources/db/targets.sql) · [Repository implementation](backend/src/main/java/org/ctgtracker/repository/TargetRepository.java)

**Official-data pipeline**

The planned ingestion pipeline will:

1. Discover official releases and detect newly published or revised source files.
2. Retrieve approved sources and record the release URL, version, checksum and acquisition metadata.
3. Validate content, statistical definitions, dimensions, units, missing-value markers and source qualifications.
4. Stage data and associated provenance without modifying the active public release.
5. Publish a validated release atomically so public queries observe a consistent dataset.
6. Retain sufficient evidence to support reprocessing, diagnostics, recovery and rollback.

The ingestion worker will execute independently of the public web application. Public requests will not depend on live government downloads.

The current source discovery and reconciliation tooling establishes the foundation for this pipeline; the production ingestion worker and release database are not yet implemented.

## Demo

The current demonstration is a locally executable Spring Boot REST API exposing all 23 National Agreement target definitions.

The following endpoints are available when the application is running:

| Endpoint | Description |
| --- | --- |
| `GET /actuator/health` | Application health status |
| `GET /api/targets` | Ordered catalogue of official target definitions |

The backend has been verified with Java 21, clean Maven builds, HTTP integration tests and executable JAR startup. GitHub Actions provides automated verification for the Spring migration.

A public interactive explorer and hosted demonstration are planned. Until deployed, the REST catalogue is the verified application capability.

For local setup, build commands, tests and troubleshooting, see the [development guide](docs/development.md).

## What breaks

The project addresses several failure modes identified during the migration and official-data analysis.

- **Legacy statistical assumptions.** The original application uses measures, denominators and calculations that are not always equivalent to official Closing the Gap indicators. Reproducing them without reconciliation could produce misleading results.
- **Changing official releases.** Source files may be revised, replaced or reorganised. Versioned manifests, checksums and release-aware ingestion are intended to detect these changes.
- **Incompatible measurements.** Different indicators use percentages, rates, counts, financial-year periods and other statistical conventions. Treating them interchangeably can invalidate comparisons.
- **Missing and suppressed values.** Unavailable observations and publication markers must remain distinguishable from legitimate zero values.
- **Partial imports.** Interrupted downloads, schema changes and validation failures must not expose incomplete datasets to readers.
- **Database availability and recovery.** A production system requires tested backup restoration, release rollback and separation between read-only public access and privileged data operations.
- **Deployment limitations.** Free-tier resource limits, service availability and data-storage requirements must be validated before the public deployment can be considered reliable.

The current catalogue requires its SQLite snapshot to be accessible. The full ingestion, rollback and deployment safeguards are planned capabilities rather than completed features.

## Conclusion

Closing the Gap Outcome Tracker combines full-stack software engineering with public-interest data exploration.

The project has established its initial catalogue API, official-data source contracts, reproducible statistical checks and Java 21 build pipeline. These provide a verified foundation for the PostgreSQL migration, analytical API, interactive public interface and reproducible deployment.

The intended outcome is a usable, independently developed platform where official progress measures can be explored without obscuring their definitions, limitations or provenance.

Development progress, acceptance criteria and implementation evidence are tracked through [GitHub Issues](https://github.com/alvaropenaleon/ctg-outcome-tracker/issues) and the associated [project board](https://github.com/users/alvaropenaleon/projects/3).

## Appendix

- [Development guide](docs/development.md) — local setup, builds, tests, CI and troubleshooting.
- [Official data contracts](docs/data/source-contracts.md) — representative statistical mappings, reconciliation and limitations.
- [Official source manifest](docs/data/source-manifest.csv) — versioned source URLs and file fingerprints.
- [Source inventory](docs/data/source-inventory.csv) — indicator coverage, source metadata and availability.
- [Attachment 3 metadata](docs/data/attachment-3-metadata.csv) — published source collection information.
- [GitHub Issues](https://github.com/alvaropenaleon/ctg-outcome-tracker/issues) — implementation requirements, dependencies and acceptance criteria.
- [GitHub Project](https://github.com/users/alvaropenaleon/projects/3) — development status and milestones.

### Sources and credits

The National Agreement target descriptions are adapted from official Commonwealth of Australia material.

[National Agreement targets](https://www.closingthegap.gov.au/national-agreement/targets) · [Priority Reforms](https://www.closingthegap.gov.au/national-agreement/priority-reforms) · [Copyright and licensing terms](https://www.closingthegap.gov.au/copyright)

Source: based on Productivity Commission 2026 data, *Closing the Gap Annual Data Compilation Report, July 2026*, Canberra.

The July 2026 report is licensed under Creative Commons Attribution 4.0, excluding third-party material and the Commonwealth Coat of Arms. Applicable source-specific conditions must also be observed. This project is independent and is not endorsed by the Productivity Commission or the Australian Government.

The original Javalin project is preserved at commit [`285b983`](https://github.com/alvaropenaleon/ctg-outcome-tracker/commit/285b983ffe2ce47d161e4a28873236bfcfd5bda4). The RMIT University Studio Project starter code was written by Dr Timothy Wiley and Prof Santha Sumanasekara. Copyright RMIT University © 2021. The project also retains attribution to Scott Dunsdon and Alvaro Peña León.

The structure of this README draws on Andreas Kretz's *Data Engineering Cookbook*. [README template](https://github.com/andkret/Cookbook/blob/master/Code%20Examples/template-readme.md)
