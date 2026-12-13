import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from cnc_toolpath import MachineConfig, simulate
from cnc_toolpath.timing import segment_time


class TestTiming(unittest.TestCase):
    def test_constant_feed_time(self):
        # 600 mm/min = 10 mm/s; 5 mm takes 0.5 s.
        t, v = segment_time(5.0, 600.0, float("inf"))
        self.assertAlmostEqual(t, 0.5, places=12)
        self.assertAlmostEqual(v, 10.0, places=12)

    def test_trapezoid_reaches_feed(self):
        # v=10 mm/s, a=500: accel+decel distance = v^2/a = 0.2 mm.
        # t = 2*10/500 + (100-0.2)/10 = 0.04 + 9.98 = 10.02 s.
        t, v = segment_time(100.0, 600.0, 500.0)
        self.assertAlmostEqual(t, 10.02, places=9)
        self.assertAlmostEqual(v, 10.0, places=12)

    def test_triangular_profile(self):
        # L=0.1 mm, a=500: v_peak = sqrt(50), t = 2*v_peak/500.
        t, v = segment_time(0.1, 600.0, 500.0)
        self.assertAlmostEqual(v, math.sqrt(50.0), places=9)
        self.assertAlmostEqual(t, 2 * math.sqrt(50.0) / 500.0, places=9)

    def test_trapezoid_slower_than_constant_feed(self):
        t_trap, _ = segment_time(50.0, 600.0, 500.0)
        t_const, _ = segment_time(50.0, 600.0, float("inf"))
        self.assertGreater(t_trap, t_const)

    def test_zero_length_and_feed(self):
        self.assertEqual(segment_time(0.0, 600.0, 500.0), (0.0, 0.0))
        self.assertEqual(segment_time(10.0, 0.0, 500.0), (0.0, 0.0))

    def test_rapid_uses_rapid_feed(self):
        cfg = MachineConfig(acceleration_mm_s2=float("inf"), rapid_feed_mm_min=6000.0)
        r = simulate("G21 G90\nG0 X100\n", cfg)  # 100 mm at 100 mm/s = 1 s
        self.assertAlmostEqual(r.segments[0].time_s, 1.0, places=9)


class TestMaterial(unittest.TestCase):
    def test_slot_volume_hand_check(self):
        # 10 mm slot, 6 mm tool, 2 mm below stock top: 10*6*2 = 120 mm^3.
        cfg = MachineConfig(default_tool_diameter_mm=6.0, stock_top_z_mm=0.0)
        r = simulate("G21 G90\nS1000 M3\nG0 X0 Y0 Z-2\nG1 X10 F600\n", cfg)
        self.assertAlmostEqual(r.segments[-1].material_removed_mm3, 120.0, places=9)

    def test_plunge_cylinder(self):
        # Plunge 3 mm with 6 mm tool: pi*3^2*3 = 84.823 mm^3.
        cfg = MachineConfig(default_tool_diameter_mm=6.0, stock_top_z_mm=0.0)
        r = simulate("G21 G90\nS1000 M3\nG0 X0 Y0 Z2\nG1 Z-3 F200\n", cfg)
        self.assertAlmostEqual(r.segments[-1].material_removed_mm3,
                               math.pi * 9 * 3, places=9)

    def test_above_stock_removes_nothing(self):
        r = simulate("G21 G90\nS1000 M3\nG0 X0 Y0 Z5\nG1 X50 F600\n")
        self.assertEqual(r.summary()["material_removed_mm3"], 0.0)

    def test_rapid_removes_nothing(self):
        r = simulate("G21 G90\nS1000 M3\nG0 X50 Y0 Z-2\n")
        self.assertEqual(r.summary()["material_removed_mm3"], 0.0)

    def test_per_tool_diameter(self):
        cfg = MachineConfig(tool_diameters_mm={2: 10.0}, stock_top_z_mm=0.0)
        r = simulate("G21 G90\nT2 M6\nS1000 M3\nG0 X0 Y0 Z-1\nG1 X10 F600\n", cfg)
        self.assertAlmostEqual(r.segments[-1].material_removed_mm3, 100.0, places=9)


if __name__ == "__main__":
    unittest.main()
