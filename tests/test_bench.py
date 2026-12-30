"""Run with python -B tests/test_bench.py. Each test uses an isolated script copy."""

import csv
import html
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "bench.py"
CHECKS = "id,item,condition,metric,unit,method,low,high,min_runs,source".split(",")
READINGS = "id,run,condition,value,unit,source".split(",")
FIELDS = "id item condition metric unit rule actual status refs next n note".split()


def check(key="A", method="all", low="", high="10", minimum=1, item="Pump"):
    return [key, item, "idle", "current", "mA", method, low, high, minimum, "Spec 4.2"]


def reading(key="A", value="7", run="R1", condition="idle", unit="mA", source="log.csv"):
    return [key, run, condition, value, unit, source]


class BenchReport(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        code = self.root / "agent scratch"
        code.mkdir()
        self.tool = code / "standalone.py"
        shutil.copyfile(SCRIPT, self.tool)
        self.count = 0

    def invoke(self, out, *args):
        return subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(self.tool), str(out), *map(str, args)],
            cwd=self.root, capture_output=True, encoding="utf-8", errors="replace", timeout=12,
        )

    def inputs(self, checks, readings, headers=CHECKS):
        self.count += 1
        out = self.root / f"run {self.count}"
        a, b = self.root / "checks.csv", self.root / "readings.csv"
        for path, names, data in [(a, headers, checks), (b, READINGS, readings)]:
            with path.open("w", encoding="utf-8", newline="") as stream:
                csv.writer(stream).writerows([names, *data])
        return out, a, b

    def outputs(self, result, out):
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        data = json.loads((out / "report.json").read_text(encoding="utf-8"))
        self.page = (out / "report.html").read_text(encoding="utf-8")
        self.assertIn("<html", self.page.lower())
        self.assertEqual(data["version"], "2.0.0")
        self.assertIn(f'<span>{data["decision"]}</span>', self.page)
        self.assertTrue(data["rows"])
        for row in data["rows"]:
            for name in FIELDS:
                self.assertIsInstance(row[name], str, name)
        return data

    def evaluate(self, checks, readings, decision, expected, title=None):
        out, a, b = self.inputs(checks, readings)
        before = [p.read_bytes() for p in (a, b)]
        extra = [] if title is None else ["--title", title]
        result = self.invoke(out, "--checks", a, "--readings", b, *extra)
        data = self.outputs(result, out)
        self.assertEqual(before, [p.read_bytes() for p in (a, b)])
        self.assertEqual(data["decision"], decision)
        self.assertEqual(len(data["rows"]), len(expected))
        rows = {row["id"]: row for row in data["rows"]}
        self.assertEqual({k: v["status"] for k, v in rows.items()}, expected)
        return rows

    def test_standalone_demo(self):
        out = self.root / "demo report"
        data = self.outputs(self.invoke(out, "--demo"), out)
        self.assertEqual(data["decision"], "FAIL")
        self.assertEqual([r["status"] for r in data["rows"]],
                         ["FAIL", "PASS", "REVIEW", "MISSING", "INFO"])
        replay = self.root / "demo replay"
        result = self.invoke(replay, "--checks", out / "checks.csv",
                             "--readings", out / "readings.csv")
        rerun = self.outputs(result, replay)
        for name in ("rows", "decision", "evidence"):
            self.assertEqual(rerun[name], data[name])

    def test_fictional_fan(self):
        source = ROOT / "examples" / "fictional-fan" / "project" / "evidence"
        out = self.root / "风扇 复核"
        result = self.invoke(out, "--checks", source / "checks.csv",
                             "--readings", source / "readings.csv", "--title", "转速")
        data = self.outputs(result, out)
        self.assertEqual(data["decision"], "FAIL")
        self.assertEqual({r["item"]: (r["actual"], r["status"]) for r in data["rows"]},
                         {"F-01": ("1990 rpm", "PASS"), "F-02": ("1810 rpm", "FAIL")})
        self.assertEqual({r["run"] for r in data["evidence"]},
                         {f"{run}@{t}s" for run in ("R02", "R03") for t in (30, 40, 50)})

    def test_long_series_preserves_decisive_evidence(self):
        # The first three and last two observations alone cannot explain these results.
        for method, value in [("max", 90), ("min", 1), ("p95", 90)]:
            with self.subTest(method=method):
                values = [64] * 20
                values[9] = value
                if method == "p95":
                    values[-1] = 120  # Rank 19 selects 90, not the largest value.
                inputs = [reading(value=v, run=f"R{i}", source=f"raw.csv L{i+30}")
                          for i, v in enumerate(values, 1)]
                rows = self.evaluate([check("A", method, "5", "80", 20)], inputs,
                                     "FAIL", {"A": "FAIL"})
                self.assertEqual(rows["A"]["actual"], f"{value} mA")
                for ref in ("R10", "CSV L11", "raw.csv L40"):
                    self.assertIn(ref, self.page)
                    self.assertIn(ref, rows["A"]["note"])

    def test_review_retains_rejected_and_accepted_rows(self):
        out, a, b = self.inputs([check("A", "max")], [
            reading(value=7, source="input L2"),
            reading(run="R2", value=200, unit="A", source="input L3"),
        ])
        data = self.outputs(self.invoke(out, "--checks", a, "--readings", b), out)
        self.assertEqual(data["decision"], "INCOMPLETE")
        self.assertEqual(data["rows"][0]["actual"], "7 mA")
        self.assertEqual([r["line"] for r in data["evidence"]], [2, 3])
        self.assertFalse(data["evidence"][0]["excluded"])
        self.assertTrue(data["evidence"][1]["excluded"])

    def test_no_overwrite(self):
        out, a, b = self.inputs([check()], [reading()])
        out.mkdir()
        existing = out / "report.html"
        existing.write_bytes(b"prior release")
        for args in [("--checks", a, "--readings", b), ("--demo",)]:
            result = self.invoke(out, *args)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(list(out.iterdir()), [existing])
            self.assertEqual(existing.read_bytes(), b"prior release")

    def test_decimal_mean_and_inclusive_bounds(self):
        checks = [check("A", "mean", "0.15", "0.15", 2), check("B", "all", "-1.2", "3.4", 2)]
        readings = [reading("A", "0.1"), reading("A", "0.2", "R2"),
                    reading("B", "-1.2"), reading("B", "3.4", "R2")]
        rows = self.evaluate(checks, readings, "PASS", {"A": "PASS", "B": "PASS"})
        self.assertIn("0.15", rows["A"]["actual"])
        self.assertIn("R1", rows["A"]["refs"])

    def test_display_rounding_does_not_control_verdict(self):
        self.evaluate([check(high="1")], [reading(value="1.0000000000000001")], "FAIL", {"A": "FAIL"})

    def test_extrema_and_open_bounds(self):
        checks = [check("A", "max", "", "8"), check("B", "min", "4", ""),
                  check("C", "min", "", "4"), check("D", "max", "8", "")]
        readings = [reading(key, value, run) for key in "ABCD" for run, value in [("R1", "3"), ("R2", "9")]]
        self.evaluate(checks, readings, "FAIL", {"A": "FAIL", "B": "FAIL", "C": "PASS", "D": "PASS"})

    def test_p95_nearest_rank_sorted_before_selection(self):
        # With 20 observations the nearest rank is 19. Linear interpolation would exceed 19.
        values = [900, *range(19, 0, -1)]
        checks = [check("A", "p95", "19", "19", 20), check("B", "p95", "", "18.9", 20)]
        readings = [reading(key, v, f"R{i}") for key in "AB" for i, v in enumerate(values)]
        self.evaluate(checks, readings, "FAIL", {"A": "PASS", "B": "FAIL"})

    def test_bad_readings_never_count_as_passes(self):
        for bad in [reading(unit="A"), reading(condition="loaded"), reading(source=""),
                    reading(value="NaN"), reading(value="Inf"), reading(value=""), reading(value="bad")]:
            with self.subTest(reading=bad):
                rows = self.evaluate([check()], [bad], "INCOMPLETE", {"A": "REVIEW"})
                self.assertRegex(rows["A"]["n"], r"^0\s*/")

    def test_duplicate_run_excludes_both_copies(self):
        values = [reading(value="400"), reading(value="9"), reading(value="4", run="R2")]
        rows = self.evaluate([check()], values, "INCOMPLETE", {"A": "REVIEW"})
        self.assertRegex(rows["A"]["n"], r"^1\s*/")

    def test_empty_log(self):
        self.evaluate([check()], [], "INCOMPLETE", {"A": "MISSING"})

    def test_original_and_mapped_line_numbers(self):
        inputs = [reading(value="12", source="boot.csv L31"),
                  reading(run="R2", unit="A", source="boot.csv L42")]
        rows = self.evaluate([check()], inputs, "FAIL", {"A":"FAIL"})
        for ref in ["CSV L2", "boot.csv L31", "CSV L3", "boot.csv L42"]:
            self.assertIn(ref, self.page)
            self.assertIn(ref, rows["A"]["note"])

    def test_extreme_can_already_violate_limit(self):
        checks = [check("A","max",high="10",minimum=3),
                  check("B","min",low="1",high="",minimum=4),
                  check("C","max",low="10",high="",minimum=2)]
        self.evaluate(checks,[reading("A",15),reading("B",0),reading("C",2)],
                      "FAIL",{"A":"FAIL","B":"FAIL","C":"REVIEW"})

    def test_incomplete_mean_and_short_passing_series(self):
        checks = [check("A", "mean", minimum=2), check("B", minimum=2), check("C")]
        self.evaluate(checks, [reading("A", 16), reading("B"), reading("C")],
                      "INCOMPLETE", {"A": "REVIEW", "B": "REVIEW", "C": "PASS"})

    def test_definitive_violation_has_priority_over_gaps(self):
        checks = [check("A", minimum=3), check("B"), check("C"), check("D"), check("E", "info", "", "")]
        readings = [reading("A", 11), reading("A", 2, "R2", unit="A"),
                    reading("B", 0), reading("C", "bad"), reading("E", 200)]
        self.evaluate(checks, readings, "FAIL",
                      {"A": "FAIL", "B": "PASS", "C": "REVIEW", "D": "MISSING", "E": "INFO"})

    def test_information_is_not_acceptance(self):
        info = check("A", "info", "", "")
        self.evaluate([info], [reading()], "MEASUREMENTS ONLY", {"A": "INFO"})
        self.evaluate([info, check("B")], [reading(), reading("B")], "PASS", {"A": "INFO", "B": "PASS"})

    def test_unicode_html_and_csv_quotes(self):
        payload = '<script>alert("x")</script>'
        item = "压力, 温度 & \u03a9 " + payload
        title = "设备 4 " + payload
        rows = self.evaluate([check(item=item)], [reading()], "PASS", {"A": "PASS"}, title)
        self.assertEqual(rows["A"]["item"], item)
        self.assertNotIn("<script>", self.page.lower())
        self.assertIn(title, html.unescape(self.page))
        self.assertIn(item, html.unescape(self.page))

    def test_input_errors_stop_before_output(self):
        cases = [
            ([check()], [reading("unknown")], CHECKS),
            ([check(), check()], [reading()], CHECKS),
            ([check()], [reading()], CHECKS[:-1]),
            ([check(low="11", high="10")], [], CHECKS),
            ([check(high="NaN")], [], CHECKS),
            ([check(minimum=0)], [], CHECKS),
            ([check(method="median")], [], CHECKS),
            ([check(high="")], [], CHECKS),
            ([check(method="info", high="8")], [], CHECKS),
        ]
        for checks, readings, headers in cases:
            with self.subTest(spec=checks, readings=readings, header=headers):
                out, a, b = self.inputs(checks, readings, headers)
                result = self.invoke(out, "--checks", a, "--readings", b)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(out.exists(), "Input errors must not leave partial results")


if __name__ == "__main__":
    unittest.main(verbosity=2)
