import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import io
import json
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

from cnc_toolpath import simulate
from cnc_toolpath.cli import main
from cnc_toolpath.report import csv_report, json_report, text_report
from cnc_toolpath.svg_plot import svg_plot

PROG = "G21 G90\nS1000 M3\nG0 X10 Y10 Z5\nG1 Z-2 F200\nG1 X40 F600\nM5\nM30\n"


class TestReports(unittest.TestCase):
    def setUp(self):
        self.result = simulate(PROG, source_name="demo.gcode")

    def test_text_report(self):
        text = text_report(self.result)
        self.assertIn("demo.gcode", text)
        self.assertIn("Cut distance:", text)
        self.assertIn("0 error(s)", text)

    def test_json_report_round_trip(self):
        data = json.loads(json_report(self.result))
        self.assertEqual(data["segments"], 3)
        self.assertEqual(len(data["segments_detail"]), 3)
        self.assertAlmostEqual(data["cut_distance_mm"],
                               self.result.summary()["cut_distance_mm"], places=9)

    def test_csv_report_rows(self):
        lines = csv_report(self.result).strip().splitlines()
        self.assertEqual(len(lines), 1 + 3)  # header + segments
        self.assertTrue(lines[0].startswith("index,line,kind"))

    def test_svg_plot(self):
        svg = svg_plot(self.result)
        self.assertIn("<svg", svg)
        self.assertIn("stroke-dasharray", svg)  # rapid move dashed
        self.assertIn("demo.gcode", svg)


class TestCli(unittest.TestCase):
    def _run(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(argv)
        return code, buf.getvalue()

    def test_simulate_and_validate(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "demo.gcode"
            p.write_text(PROG)
            code, out = self._run(["simulate", str(p)])
            self.assertEqual(code, 0)
            self.assertIn("Estimated time:", out)
            code, out = self._run(["validate", str(p)])
            self.assertEqual(code, 0)
            self.assertIn("0 error(s)", out)

    def test_validate_reports_errors_exit_1(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.gcode"
            p.write_text("G99\nG1 X10\n")
            code, out = self._run(["validate", str(p)])
            self.assertEqual(code, 1)
            self.assertIn("unknown_g_code", out)

    def test_missing_file_exit_2(self):
        code, _ = self._run(["simulate", "/nonexistent/nope.gcode"])
        self.assertEqual(code, 2)

    def test_json_format_and_svg_out(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "demo.gcode"
            p.write_text(PROG)
            svg = Path(td) / "out.svg"
            code, out = self._run(["simulate", str(p), "--format", "json",
                                   "--svg", str(svg)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["source"], "demo.gcode")
            self.assertIn("<svg", svg.read_text())


if __name__ == "__main__":
    unittest.main()
