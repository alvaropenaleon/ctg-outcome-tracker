import argparse
import csv
import hashlib
from decimal import Decimal
from pathlib import Path


EXPECTED_SHA256 = (
    "34790086f44285d1aa0ac6cd07244bbe"
    "11512a4c41e3d3805dfdbf8bb9d15fe0"
)

POPULATION = "Aboriginal and Torres Strait Islander people"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_dataset(path):
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()

    require(
        checksum == EXPECTED_SHA256,
        f"Unexpected source checksum: {checksum}",
    )

    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        rows = list(reader)

    require(len(rows) == 863, "Unexpected record count")
    require(
        len(reader.fieldnames) == 26,
        "Unexpected column count",
    )
    require(
        len({r["Table_Number"] for r in rows}) == 14,
        "Unexpected source table count",
    )

    print("Source checksum and structure: PASS")

    return rows


def select_one(rows, **criteria):
    matches = [
        row for row in rows
        if all(
            row.get(field) == value
            for field, value in criteria.items()
        )
    ]

    require(
        len(matches) == 1,
        f"Expected one record, found {len(matches)}: {criteria}",
    )

    return matches[0]


def verify_value(row, geography, expected, label):
    actual = Decimal(row[geography])
    expected = Decimal(str(expected))

    require(
        actual == expected,
        f"{label}: expected {expected}, received {actual}",
    )

    print(f"{label}: {actual} — PASS")

    return actual


def verify_actuals(rows):
    headline = [
        row for row in rows
        if row["Table_Number"] == "CtG8A.1"
        and row["Indigenous_Status"] == POPULATION
        and row["Age"] == "25-64 years old"
        and row["Description7"] == "Actual"
    ]

    expected = [
        ("Aust", "2016", 134646, 264129, "51.0"),
        ("Aust", "2021", 188797, 338967, "55.7"),
        ("Vic", "2016", 11300, 19738, "57.3"),
        ("Vic", "2021", 17309, 27928, "62.0"),
    ]

    for geography, year, numerator, denominator, rate in expected:
        rate_row = select_one(
            headline,
            Year=year,
            Unit="%",
        )

        counts = [
            row for row in headline
            if row["Year"] == year
            and row["Unit"] == "no."
        ]

        employed = [
            row for row in counts
            if row["Description1"] == "People who are employed"
        ]

        census = [
            row for row in counts
            if row["Description1"] == "People counted in the Census"
        ]

        require(
            len(employed) == 1 and len(census) == 1,
            f"Ambiguous count records for {year}",
        )

        label = f"{geography} {year}"

        actual_numerator = verify_value(
            employed[0],
            geography,
            numerator,
            f"{label} numerator",
        )

        actual_denominator = verify_value(
            census[0],
            geography,
            denominator,
            f"{label} denominator",
        )

        reported = verify_value(
            rate_row,
            geography,
            rate,
            f"{label} employment rate",
        )

        calculated = actual_numerator / actual_denominator * 100

        difference = abs(calculated - reported)
        tolerance = Decimal("0.1")

        require(
            difference <= tolerance,
            (
                f"{label}: calculated rate {calculated:.6f} "
                f"differs from published rate {reported} "
                f"by {difference:.6f} percentage points"
            ),
        )

        print(
            f"{label} arithmetic reconciliation: PASS "
            f"(difference: {difference:.6f} percentage points)"
        )


def verify_demographics(rows):
    expected = [
        ("2016", "Males", "54.0"),
        ("2016", "Females", "48.2"),
        ("2021", "Males", "57.7"),
        ("2021", "Females", "53.8"),
    ]

    for year, sex, rate in expected:
        row = select_one(
            rows,
            Table_Number="CtG8A.2",
            Indigenous_Status=POPULATION,
            Age="25-64 years old",
            Year=year,
            Sex=sex,
            Unit="%",
        )

        verify_value(
            row,
            "Aust",
            rate,
            f"Australia {year} {sex}",
        )


def verify_progress(rows):
    expected = [
        ("2026", "Trajectory", "%", "58.3"),
        ("2031", "Trajectory", "%", "62.0"),
        ("2031", "Linear regression estimates", "%", "65.1"),
        ("2016 to 2021", "Estimated annual change", "%/year", "0.94"),
        ("2016 to 2021", "Assessment of progress", "Level", "3"),
    ]

    for year, kind, unit, value in expected:
        row = select_one(
            rows,
            Table_Number="CtG8A.1",
            Indigenous_Status=POPULATION,
            Year=year,
            Description7=kind,
            Unit=unit,
        )

        verify_value(
            row,
            "Aust",
            value,
            f"{year} {kind}",
        )

        if kind == "Trajectory":
            require(
                row["Vic"] == "..",
                "Unexpected jurisdiction trajectory value",
            )


def main():
    parser = argparse.ArgumentParser(
        description="Reconcile the pinned Target 8 dataset."
    )

    parser.add_argument("dataset", type=Path)
    args = parser.parse_args()

    rows = load_dataset(args.dataset)

    verify_actuals(rows)
    verify_demographics(rows)
    verify_progress(rows)

    print("\nAll Target 8 reconciliation checks passed.")


if __name__ == "__main__":
    main()
