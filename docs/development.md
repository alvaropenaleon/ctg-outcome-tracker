# Development guide

## Spring backend

### Requirements

- Java 21
- Maven Wrapper included in `backend/`
- The repository's read-only SQLite catalogue

### Build and test

From the repository root:

```bash
cd backend
./mvnw -B clean verify
cd ..
```

This compiles the backend, runs both HTTP integration tests and builds an executable Spring Boot JAR in `backend/target/`.

### Run locally

From the repository root:

```bash
java -jar backend/target/ctg-outcome-tracker-0.1.0-SNAPSHOT.jar \
  --server.address=127.0.0.1 \
  --server.port=8081 \
  --tracker.database.path="$PWD/database/releases/catalogue.sqlite"
```

Keep the process running while checking the endpoints in another terminal:

```bash
curl -fsS http://127.0.0.1:8081/actuator/health
curl -fsS http://127.0.0.1:8081/api/targets
```

The health endpoint should return `UP`. The catalogue endpoint should return 23 ordered target definitions.

Stop the application with `Ctrl+C`.

### Verification evidence

Verified on 6 December 2026:

- Java 21 clean build passed on macOS.
- Build and integration tests passed in a Linux development container.
- Both HTTP integration tests passed.
- Executable JAR started with externally configured port and database path.
- Health endpoint returned `UP`.
- All 23 catalogue identifiers and representative public fields were verified.
- GitHub Actions passed for PR #20.
- CycloneDX SBOM contained 58 packages; OSV-Scanner reported no known vulnerabilities.

Security scans reflect known vulnerabilities at the time of scanning. Legacy Javalin dependencies have separate Dependabot alerts.
Packaged runtime versions: Spring Boot 4.2.0, Apache Tomcat 11.0.27 and SQLite JDBC 3.53.4.0.

### Continuous integration

The `.github/workflows/backend-ci.yml` workflow verifies the Spring backend using Java 21 on pull requests targeting `spring-migration` or `main`, and pushes to `spring-migration`.

### Troubleshooting

- **Connection refused:** Start the Spring Boot application before using `curl`.
- **Catalogue database unavailable:** Run from the repository root with the explicit database path shown above.
- **Wrong Java version:** Confirm `java -version` and `./mvnw -v` both report Java 21.

### Legacy application

The original Javalin implementation remains available for migration comparison. Its build and dependencies are separate from the Spring backend and are not covered by the Spring CI workflow.

### Planned infrastructure

PostgreSQL, Flyway migrations and official-data ingestion are separate development tasks. Their instructions will be added as those capabilities are implemented.
