import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from cnc_toolpath import simulate
from cnc_toolpath.config import MachineConfig
from cnc_toolpath.geometry import Vec3, arc_points, center_from_radius

INF = MachineConfig(acceleration_mm_s2=float("inf"))


class TestArcs(unittest.TestCase):
    def test_quarter_circle_length_pi_r_over_2(self):
        # Start (10,0), centre origin, CCW to (0,10): length = pi*10/2.
        r = simulate("G21 G90\nS1000 M3\nG0 X10 Y0\nG3 X0 Y10 I-10 J0 F600\n", INF)
        self.assertEqual(r.errors, [])
        arc = r.segments[-1]
        self.assertEqual(arc.kind, "arc_ccw")
        self.assertAlmostEqual(arc.length_mm, math.pi * 10 / 2, places=9)
        self.assertAlmostEqual(arc.radius_mm, 10.0, places=9)

    def test_clockwise_arc(self):
        r = simulate("G21 G90\nS1000 M3\nG0 X10 Y0\nG2 X0 Y-10 I-10 J0 F600\n", INF)
        arc = r.segments[-1]
        self.assertEqual(arc.kind, "arc_cw")
        self.assertAlmostEqual(arc.length_mm, math.pi * 10 / 2, places=9)
        self.assertTrue(all(p.y <= 1e-9 for p in arc.points))

    def test_full_circle_ij(self):
        r = simulate("G21 G90\nS1000 M3\nG0 X10 Y0\nG3 X10 Y0 I-10 J0 F600\n", INF)
        self.assertAlmostEqual(r.segments[-1].length_mm, 2 * math.pi * 10, places=9)

    def test_r_format_minor_and_major(self):
        minor = simulate("G21 G90\nS1000 M3\nG0 X10 Y0\nG3 X0 Y10 R10 F600\n", INF)
        self.assertEqual(minor.errors, [])
        self.assertAlmostEqual(minor.segments[-1].length_mm, math.pi * 10 / 2, places=6)
        major = simulate("G21 G90\nS1000 M3\nG0 X10 Y0\nG3 X0 Y10 R-10 F600\n", INF)
        self.assertAlmostEqual(major.segments[-1].length_mm, 3 * math.pi * 10 / 2, places=6)

    def test_helical_arc_length(self):
        # Quarter arc r10 with Z rise 3: sqrt((pi*10/2)^2 + 3^2).
        r = simulate("G21 G90\nS1000 M3\nG0 X10 Y0 Z0\nG3 X0 Y10 Z3 I-10 J0 F600\n", INF)
        expected = math.hypot(math.pi * 10 / 2, 3.0)
        self.assertAlmostEqual(r.segments[-1].length_mm, expected, places=9)
        self.assertAlmostEqual(r.segments[-1].points[-1].z, 3.0, places=9)

    def test_arc_points_endpoints_exact(self):
        pts, sweep, radius = arc_points(Vec3(10, 0, 0), Vec3(0, 10, 0), Vec3(0, 0, 0), False)
        self.assertEqual(pts[0], Vec3(10, 0, 0))
        self.assertEqual(pts[-1], Vec3(0, 10, 0))
        self.assertAlmostEqual(sweep, math.pi / 2, places=12)
        self.assertAlmostEqual(radius, 10.0, places=12)

    def test_center_from_radius_impossible(self):
        self.assertIsNone(center_from_radius(Vec3(0, 0, 0), Vec3(30, 0, 0), 10.0, False))

    def test_radius_mismatch_error(self):
        r = simulate("G21 G90\nS1000 M3\nG0 X10 Y0\nG3 X0 Y12 I-10 J0 F600\n", INF)
        self.assertTrue(any(d.code == "arc_radius_mismatch" for d in r.errors))

    def test_missing_center_error(self):
        r = simulate("G21 G90\nS1000 M3\nG0 X10 Y0\nG3 X0 Y10 F600\n", INF)
        self.assertTrue(any(d.code == "arc_center_missing" for d in r.errors))

    def test_arc_in_g18_is_error(self):
        r = simulate("G21 G90 G18\nS1000 M3\nG0 X10 Y0\nG3 X0 Y10 I-10 J0 F600\n", INF)
        self.assertTrue(any(d.code == "unsupported_plane" for d in r.errors))


if __name__ == "__main__":
    unittest.main()
