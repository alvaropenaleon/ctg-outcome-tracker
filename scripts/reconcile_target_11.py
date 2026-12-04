
import argparse
import csv
import hashlib
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from reconcile_target_08 import require, select_one, verify_value


EXPECTED_SHA256 = (
    "4dc5544a9dc067db5647da5860cad73351"
    "dfdbf504be333b441ebbc57e5f33d7"
)

POPULATION = "Aboriginal and Torres Strait Islander young people"

DETENTION = "Young people in detention on an average day"
REFERENCE_POPULATION = "Young people in the population at 31 December"


def load_dataset(path):
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()

    require(
        checksum == EXPECTED_SHA256,
        f"Unexpected source checksum: {checksum}",
    )

    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        rows = list(reader)

    require(len(rows) == 990, "Unexpected record count")
    require(len(reader.fieldnames) == 24, "Unexpected column count")
    require(
        len({row["Table_Number"] for row in rows}) == 15,
        "Unexpected source table count",
    )

    print("Source checksum and structure: PASS")

    return rows


def verify_actuals(rows):
    actuals = [
        row for row in rows
        if row["Description7"] == "Actual"
        and row["Uncertainty"] == ""
    ]

    expected = [
        ("Aust", "2018-19", "455.4", "160817", "28.3"),
        ("Aust", "2024-25", "452.8", "176430", "25.7"),
        ("Vic", "2018-19", "18.7", "12242", "15.3"),
        ("Vic", "2024-25", "11.3", "13960", "8.1"),
    ]

    for geography, period, numerator, denominator, rate in expected:
        label = f"{geography} {period}"

        numerator_row = select_one(
            actuals,
            Year=period,
            Description1=DETENTION,
            Description6="Number",
            Unit="no.",
        )

        denominator_row = select_one(
            actuals,
            Year=period[:4],
            Description1=REFERENCE_POPULATION,
            Description6="Number",
            Unit="no.",
        )

        rate_row = select_one(
            actuals,
            Year=period,
            Description1=DETENTION,
            Description6="Rate per 10000 young people",
            Unit="rate",
        )

        actual_numerator = verify_value(
            numerator_row, geography, numerator,
            f"{label} numerator",
        )

        actual_denominator = verify_value(
            denominator_row, geography, denominator,
            f"{label} denominator",
        )

        reported = verify_value(
            rate_row, geography, rate,
            f"{label} detention rate",
        )

        require(actual_numerator >= 0, "Negative actual count")
        require(actual_denominator > 0, "Invalid denominator")

        calculated = (
            actual_numerator / actual_denominator * 10000
        ).quantize(
            Decimal("0.1"),
            rounding=ROUND_HALF_UP,
        )

        require(
            calculated == reported,
            f"{label}: calculated {calculated}, published {reported}",
        )

        print(f"{label} arithmetic reconciliation: PASS")


def verify_progress(rows):
    expected = [
        ("2030-31", "Trajectory", "", "rate", "Aust", "19.8"),
        ("2030-31", "Linear regression estimates", "", "rate", "Aust", "24.8"),
        ("2030-31", "Linear regression estimates", "", "rate", "Vic", "-1.2"),
        ("2030-31", "Linear regression estimates", "95%CI", "rate", "Aust", "2.4"),
        ("2030-31", "Linear regression estimates", "95%CI", "rate", "Vic", "7.8"),
        ("2029-30", "Linear regression estimates", "", "rate", "Vic", "0"),
        ("2018-19 to 2024-25", "Estimated annual change", "", "rate/year", "Aust", "0"),
        ("2018-19 to 2024-25", "Estimated annual change", "", "rate/year", "Vic", "-1.23"),
        ("2018-19 to 2024-25", "Assessment of progress", "", "Level", "Aust", "0"),
        ("2018-19 to 2024-25", "Assessment of progress", "", "Level", "Vic", "1"),
    ]

    for period, kind, uncertainty, unit, geography, value in expected:
        row = select_one(
            rows,
            Year=period,
            Description1=DETENTION,
            Description7=kind,
            Uncertainty=uncertainty,
            Unit=unit,
        )

        verify_value(
            row,
            geography,
            value,
            f"{geography} {period} {kind} {uncertainty}".strip(),
        )

        if kind == "Trajectory":
            require(
                row["Vic"] == "..",
                "Unexpected jurisdiction trajectory value",
            )

    confidence = select_one(
        rows,
        Year="2018-19 to 2024-25",
        Description1=DETENTION,
        Description7="Confidence in assessment of progress",
        Uncertainty="",
        Unit="Level",
    )

    require(confidence["Aust"] == "Low", "Unexpected national confidence")
    require(confidence["Vic"] == "High", "Unexpected Victorian confidence")

    print("Categorical assessment confidence: PASS")


def verify_source_markers(rows):
    geography_columns = (
        "NSW", "Vic", "Qld", "WA",
        "SA", "Tas", "ACT", "NT", "Aust",
    )

    values = {
        row[column]
        for row in rows
        for column in geography_columns
    }

    for marker in ("np", "na", "..", "0"):
        require(
            marker in values,
            f"Expected source value missing: {marker!r}",
        )

        print(f"Source value {marker!r} preserved: PASS")


def main():
    parser = argparse.ArgumentParser(
        description="Reconcile the pinned Target 11 dataset."
    )

    parser.add_argument("dataset", type=Path)
    args = parser.parse_args()

    rows = load_dataset(args.dataset)

    headline = [
        row for row in rows
        if row["Table_Number"] == "CtG11A.1"
        and row["Indigenous_Status"] == POPULATION
        and row["Age"] == "10-17 years old"
    ]

    require(bool(headline), "No matching headline records")

    verify_actuals(headline)
    verify_progress(headline)
    verify_source_markers(rows)

    print("\nAll Target 11 reconciliation checks passed.")


if __name__ == "__main__":
    main()
