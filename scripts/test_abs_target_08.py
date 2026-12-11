"""Offline compatibility tests. All observation values and artifact identities are synthetic."""

import csv
import hashlib
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from profile_abs_target_08 import DEFAULT_CONTRACT, build_review, main, write_review


# Reported employed count, percentage and applicable population for each joint slice.
FIXTURE_CELLS = {
    ("Aust", "2016"): ("10", "40.0", "25"),
    ("Aust", "2021"): ("18", "45.0", "40"),
    ("Vic", "2016"): ("4", "16.0", "25"),
    ("Vic", "2021"): ("21", "52.5", "40"),
}


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return hashlib.sha256(path.read_bytes()).hexdigest()


class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.contract = self.root / "contract.json"
        self.spec = json.loads(DEFAULT_CONTRACT.read_bytes())
        self.spec["mapping_version"] = "synthetic-v1"
        self.spec["abs"]["dataflow"] = "TEST:FLOW(1.0.0)"
        self.pc = self.root / "pc.csv"
        self.extracts = self.spec["abs"]["extracts"]
        self.inputs = [self.root / name for name in self.extracts]
        self.abs_rows = {}
        self.pc_rows = []
        for name, extract in self.extracts.items():
            rows = []
            for item in extract["items"]:
                for period in extract["periods"]:
                    region = {"AUS": "Aust", "2": "Vic"}[extract["region_code"]]
                    numerator, percent, denominator = FIXTURE_CELLS[region, period]
                    if region == "Vic" and period == "2016":
                        numerator = "10"
                    unit, value = {
                        "ING_LFSP1": ("PSNS", numerator),
                        "ING_LFSP2": ("PCT", percent + "0"),
                        "ING_LFSP3": ("PSNS", denominator),
                        "ING_EMP3": ("PCT", "30.50"),
                    }[item]
                    rows.append({"MEASURE": item, "TIME_PERIOD": period, "UNIT_MEASURE": unit,
                                 "OBS_VALUE": value, "DATAFLOW": self.spec["abs"]["dataflow"],
                                 "REGIONTYPE": extract["region_type"], "ASGS_2021": extract["region_code"],
                                 "FREQUENCY": "A"})
            self.abs_rows[name] = rows
            self.save_abs(name)
        exclusion = "Excludes people for whom labour force status was not stated; unknown; or inadequately described"
        pc_series = [("People who are employed", "no.", ""),
                     ("People who are employed", "%", ""),
                     ("People counted in the Census", "no.", exclusion)]
        for period in ("2016", "2021"):
            for i, (label, unit, qualification) in enumerate(pc_series):
                self.pc_rows.append({**self.spec["pc"]["selector"], "Year": period, "Unit": unit,
                                     "Description1": label, "Description3": qualification,
                                     "Vic": FIXTURE_CELLS["Vic", period][i],
                                     "Aust": FIXTURE_CELLS["Aust", period][i],
                                     "Data_Source": "Synthetic Census fixture"})
        self.save_pc()

    def save_abs(self, name, headers=None):
        self.extracts[name]["sha256"] = write_csv(
            self.root / name, headers or self.spec["abs"]["headers"], self.abs_rows[name])

    def save_pc(self, headers=None):
        digest = write_csv(self.pc, headers or self.spec["pc"]["headers"], self.pc_rows)
        # The existing PC manifest reader checks coverage of all 17 outcome files.
        manifest = []
        for i in range(1, 18):
            name = f"target-{i:02}.csv"
            manifest.append({"outcome": f"{i:02}", "filename": name,
                             "release": "2026-07-29",
                             "sha256": digest if i == 8 else "0" * 64,
                             "source_url": f"https://assets.pc.gov.au/fixture/{name}?VersionId=test"})
        write_csv(self.root / "source-manifest.csv", list(manifest[0]), manifest)

    def save_contract(self):
        self.contract.write_text(json.dumps(self.spec), encoding="utf-8")

    def review(self):
        self.save_contract()
        return build_review(self.contract, self.pc, self.inputs)

    def cli(self, output):
        self.save_contract()
        args = ["--contract", self.contract, "--pc", self.pc, "--output", output]
        for path in self.inputs:
            args.extend(["--abs", path])
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            main(list(map(str, args)))

    def test_comparison_and_context(self):
        report = self.review()
        self.assertEqual(report["summary"], {"paired_cells": 12, "numerical_agreements": 11,
                         "numerical_differences": 1, "not_compared": 0, "contextual_cells": 1,
                         "approved_exact_equivalents": 0})
        different, = [p for p in report["pairs"] if p["result"] == "different"]
        self.assertEqual(different["slice"], {"item": "ING_LFSP1", "region_type": "STE",
                                              "region_code": "2", "period": "2016"})
        self.assertEqual(different["abs_minus_pc"], "6")
        self.assertEqual(different["pc"]["fields"]["Vic"], "4")
        self.assertEqual(different["pc"]["observation_role"], "actual")
        self.assertEqual(different["abs"]["observation_role"], "unlabelled")
        self.assertEqual({p["classification"] for p in report["pairs"]}, {"unverified"})
        context, = report["context"]
        self.assertEqual(context["classification"], "contextual_only")
        self.assertEqual(context["abs"]["fields"]["OBS_VALUE"], "30.50")
        self.assertNotIn("pc", context)
        self.assertIn("ASGS 2016", report["unresolved"]["geographic_vintage"])
        self.assertIsNone(report["application_publication_snapshot"])
        self.assertIsNone(report["abs_source"]["publisher_revision_id"])
        self.assertEqual(report["pc_source"]["publisher_revision_id"], "test")

    def test_duplicate_keys(self):
        rows = self.abs_rows["australia.csv"]
        rows.append(dict(rows[0], OBS_VALUE="777"))
        self.save_abs("australia.csv")
        with self.assertRaisesRegex(ValueError, "Duplicate ABS observation"):
            self.review()
        rows.pop()
        self.save_abs("australia.csv")
        self.pc_rows.append(dict(self.pc_rows[0], Vic="99"))
        self.save_pc()
        with self.assertRaisesRegex(ValueError, "found 2"):
            self.review()

    def test_duplicate_across_extracts(self):
        # Both independent byte streams contain the same series key.
        self.abs_rows["victoria-context.csv"] = [dict(self.abs_rows["victoria.csv"][0])]
        self.extracts["victoria-context.csv"].update(items=["ING_LFSP1"], periods=["2016"])
        self.save_abs("victoria-context.csv")
        with self.assertRaisesRegex(ValueError, "Duplicate ABS observation"):
            self.review()

    def test_unknown_schema_and_malformed_width(self):
        headers = self.spec["abs"]["headers"]
        for altered in (headers + ["NEW_DIMENSION"], headers + ["OBS_VALUE"], headers[:-1]):
            with self.subTest(headers=altered):
                self.save_abs("victoria.csv", altered)
                with self.assertRaisesRegex(ValueError, "schema"):
                    self.review()
        self.save_abs("victoria.csv")
        path = self.root / "victoria.csv"
        with path.open("ab") as stream:
            stream.write(b"short,row\n")
        self.extracts[path.name]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError, "Malformed CSV"):
            self.review()
        self.save_abs("victoria.csv")
        self.save_pc(self.spec["pc"]["headers"] + ["Uncertainty"])
        with self.assertRaisesRegex(ValueError, "schema"):
            self.review()

    def test_unknown_dimensions_units_and_items(self):
        row = self.abs_rows["victoria.csv"][0]
        for field, value in (("DATAFLOW", "TEST:FLOW(2.0.0)"), ("UNIT_MEASURE", "PCT"),
                             ("UNIT_MULT", "3"), ("FREQUENCY", "Q"), ("REGIONTYPE", "LGA"),
                             ("ASGS_2021", "02"), ("TIME_PERIOD", "2020"), ("MEASURE", "UNKNOWN")):
            with self.subTest(field=field):
                original = row.copy()
                row[field] = value
                self.save_abs("victoria.csv")
                with self.assertRaisesRegex(ValueError, "Unexpected"):
                    self.review()
                row.clear()
                row.update(original)

    def test_missing_cells_and_artifacts(self):
        self.abs_rows["australia.csv"].pop()
        self.save_abs("australia.csv")
        with self.assertRaisesRegex(ValueError, "Missing ABS observations"):
            self.review()
        self.inputs.pop(0)
        with self.assertRaisesRegex(ValueError, "Missing ABS artifacts"):
            self.review()

    def test_pc_requires_the_explicit_joint_slice(self):
        # Alternative values in the same row keep the artefact structurally valid.
        header = self.spec["pc"]["headers"]
        header.append("Uncertainty")
        for field, value in (("Description7", ""), ("Description7", "Trajectory"),
                             ("Description7", "Linear regression estimates"),
                             ("Description7", "Assessment of progress"), ("Uncertainty", "95% CI"),
                             ("Sex", "Males"), ("Age", "15-64 years old"), ("Unit", "rate"),
                             ("Description3", "Different denominator")):
            with self.subTest(field=field, value=value):
                row = self.pc_rows[0].copy()
                self.pc_rows[0][field] = value
                self.save_pc()
                with self.assertRaisesRegex(ValueError, "found 0"):
                    self.review()
                self.pc_rows[0] = row
        # A role in a second description field conflicts with the explicit Actual.
        self.pc_rows[0]["Description5"] = "Trajectory"
        header.append("Description5")
        self.save_pc()
        with self.assertRaisesRegex(ValueError, "found 0"):
            self.review()

    def test_partial_total_and_ambiguous_mapping(self):
        self.spec["pc_geography_columns"]["AUS"]["AUS"] = "Total"
        with self.assertRaisesRegex(ValueError, "geography"):
            self.review()
        self.spec["pc_geography_columns"]["AUS"]["AUS"] = "Aust"
        self.spec["measures"]["ING_LFSP3"]["pc_selector"] = self.spec["measures"]["ING_LFSP1"]["pc_selector"]
        with self.assertRaisesRegex(ValueError, "Multiple ABS observations"):
            self.review()

    def test_markers_zero_and_qualification(self):
        row = self.abs_rows["victoria.csv"][0]
        pc = self.pc_rows[0]
        for raw, status, comment, pc_raw, expected in (
                ("0.00", "", "", "0", "equal"), ("0", "S", "", "0", "not_compared"),
                ("10", "", "Review,\nprovisional", "10", "not_compared"),
                ("", "", "", "0", "not_compared"), ("..", "", "", "0", "not_compared"),
                ("np", "", "", "np", "not_compared"), ("10", "", "", "na", "not_compared"),
                ("10", "", "", "", "not_compared"), ("NaN", "", "", "0", "not_compared"),
                ("0.3", "", "", "0.1", "different")):
            with self.subTest(raw=raw, status=status, pc=pc_raw):
                row.update(OBS_VALUE=raw, OBS_STATUS=status, OBS_COMMENT=comment)
                pc["Vic"] = pc_raw
                self.save_abs("victoria.csv")
                self.save_pc()
                sample, = [p for p in self.review()["pairs"] if
                           p["abs"]["artifact"] == "victoria.csv" and p["abs"]["record"] == 1]
                self.assertEqual(sample["pc"]["fields"]["Vic"], pc_raw)
                self.assertEqual(sample["abs"]["fields"]["OBS_VALUE"], raw)
                self.assertEqual(sample["abs"]["fields"]["OBS_STATUS"], status)
                self.assertEqual(sample["abs"]["fields"]["OBS_COMMENT"], comment)
                self.assertEqual(sample["result"], expected)
                if expected == "different":
                    self.assertEqual(sample["abs_minus_pc"], "0.2")
                if expected == "not_compared":
                    self.assertIsNone(sample["abs_minus_pc"])

    def test_no_exact_equivalence_or_context_promotion(self):
        self.spec["measures"]["ING_EMP3"]["pc_selector"] = {"Unit": "%"}
        with self.assertRaisesRegex(ValueError, "Unsupported comparison mapping"):
            self.review()
        del self.spec["measures"]["ING_EMP3"]["pc_selector"]
        self.spec["measures"]["ING_LFSP1"]["classification"] = "exact_equivalent"
        with self.assertRaisesRegex(ValueError, "Unsupported comparison mapping"):
            self.review()

    def test_separately_versioned_contract(self):
        self.spec["abs"]["geography_field"] = "SYNTHETIC_AREA"
        self.spec["abs"]["headers"][3] = "SYNTHETIC_AREA"
        self.spec["abs"]["dataflow"] = "TEST:FLOW(2.0.0)"
        self.spec["abs"]["release"] = "fixture-release-B"
        self.spec["mapping_version"] = "fixture-rules-B"
        for name, rows in self.abs_rows.items():
            for row in rows:
                row["SYNTHETIC_AREA"] = row.pop("ASGS_2021")
                row["DATAFLOW"] = self.spec["abs"]["dataflow"]
            self.save_abs(name)
        report = self.review()
        self.assertEqual(report["abs_source"]["release"], "fixture-release-B")
        self.assertEqual(report["mapping_version"], "fixture-rules-B")
        self.assertEqual(report["summary"]["paired_cells"], 12)
        self.assertEqual(report["summary"]["approved_exact_equivalents"], 0)

    def test_pc_rejects_valid_checksum_from_wrong_release(self):
        manifest = self.root / "source-manifest.csv"
        with manifest.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        source = next(row for row in rows if row["outcome"] == "08")
        self.assertEqual(source["sha256"], hashlib.sha256(self.pc.read_bytes()).hexdigest())
        source["release"] = "2026-07-30"
        write_csv(manifest, list(source), rows)
        with self.assertRaisesRegex(ValueError, "PC release mismatch"):
            self.review()

    def test_changed_hashes_keep_previous_evidence(self):
        dest = self.root / "original.json"
        self.cli(dest)
        original = dest.read_bytes()
        for path in (self.pc, self.inputs[0]):
            with self.subTest(path=path.name):
                before = path.read_bytes()
                path.write_bytes(before + b"\r\n")
                with self.assertRaisesRegex(ValueError, "checksum"):
                    self.review()
                with self.assertRaises(SystemExit):
                    self.cli(dest)
                self.assertEqual(dest.read_bytes(), original)
                path.write_bytes(before)

    def test_determinism_and_separate_revision_evidence(self):
        first, second = self.root / "first.json", self.root / "second.json"
        self.cli(first)
        original = first.read_bytes()
        self.inputs.reverse()
        self.cli(first)
        self.cli(second)
        self.assertEqual(original, second.read_bytes())
        self.abs_rows["victoria.csv"][0]["OBS_VALUE"] = "4"
        self.save_abs("victoria.csv")
        self.spec["mapping_version"] = "synthetic-v2"
        revised = self.review()
        with self.assertRaisesRegex(FileExistsError, "Different evidence"):
            write_review(first, revised)
        self.assertEqual(first.read_bytes(), original)
        write_review(self.root / "revised.json", revised)
        self.assertEqual(revised["summary"]["numerical_agreements"], 12)
        self.assertEqual(revised["approval_status"], "unapproved")


if __name__ == "__main__":
    unittest.main()
