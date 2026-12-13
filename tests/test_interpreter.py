import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from cnc_toolpath import MachineConfig, Vec3, simulate

INF = MachineConfig(acceleration_mm_s2=float("inf"))


class TestInterpreter(unittest.TestCase):
    def test_345_triangle(self):
        r = simulate("G21 G90\nS1000 M3\nG1 X3 Y4 F600\n", INF)
        self.assertEqual(r.errors, [])
        self.assertAlmostEqual(r.segments[0].length_mm, 5.0, places=12)
        self.assertEqual(r.final_state.position, Vec3(3, 4, 0))

    def test_modal_feed_and_motion(self):
        r = simulate("G21 G90\nS1000 M3\nG1 X10 F600\nX20\nY5\n", INF)
        self.assertEqual([s.kind for s in r.segments], ["linear"] * 3)
        self.assertTrue(all(s.feed_mm_min == 600 for s in r.segments))

    def test_inch_units(self):
        # G20: X1 = 25.4 mm; F10 inch/min = 254 mm/min.
        r = simulate("G20 G90\nS1000 M3\nG1 X1 F10\n", INF)
        self.assertAlmostEqual(r.segments[0].length_mm, 25.4, places=9)
        self.assertAlmostEqual(r.segments[0].feed_mm_min, 254.0, places=9)
        # Switching back to mm keeps position, new words are mm.
        r2 = simulate("G20 G90\nS1000 M3\nG1 X1 F10\nG21\nG1 X25.4\n", INF)
        self.assertAlmostEqual(r2.final_state.position.x, 25.4, places=9)
        self.assertEqual(len(r2.segments), 1)  # zero-length move skipped

    def test_incremental_g91(self):
        r = simulate("G21 G91\nS1000 M3\nG1 X10 F600\nX10 Y5\nX-20\n", INF)
        self.assertEqual(r.final_state.position, Vec3(0, 5, 0))
        self.assertAlmostEqual(r.summary()["cut_distance_mm"],
                               10 + math.hypot(10, 5) + 20, places=9)

    def test_work_offset_g54(self):
        cfg = MachineConfig(acceleration_mm_s2=float("inf"),
                            work_offsets={54: Vec3(100, 50, 10)})
        r = simulate("G21 G90 G54\nS1000 M3\nG0 X0 Y0 Z0\n", cfg)
        self.assertEqual(r.final_state.position, Vec3(100, 50, 10))

    def test_spindle_coolant_tool_state(self):
        r = simulate("G21 G90\nT3 M6\nS8000 M3\nM8\nG1 X10 F600\nM9\nM5\n", INF)
        seg = r.segments[0]
        self.assertEqual((seg.tool, seg.spindle_rpm), (3, 8000.0))
        self.assertFalse(r.final_state.coolant_on)
        self.assertFalse(r.final_state.spindle_on)
        self.assertEqual(r.warnings, [])

    def test_spindle_off_warning(self):
        r = simulate("G21 G90\nG1 X10 F600\n", INF)
        self.assertTrue(any(d.code == "spindle_off" for d in r.warnings))

    def test_m30_stops_program(self):
        r = simulate("G21 G90\nS1000 M3\nG1 X10 F600\nM30\nG1 X999\n", INF)
        self.assertEqual(len(r.segments), 1)
        self.assertEqual(r.final_state.position.x, 10.0)

    def test_unknown_codes_are_errors(self):
        r = simulate("G21\nG99\nM99\nQ5\n", INF)
        codes = {d.code for d in r.errors}
        self.assertIn("unknown_g_code", codes)
        self.assertIn("unknown_m_code", codes)
        self.assertIn("unknown_word", codes)

    def test_feed_zero_cutting_error(self):
        r = simulate("G21 G90\nS1000 M3\nG1 X10\n", INF)
        self.assertTrue(any(d.code == "feed_not_set" for d in r.errors))
        self.assertEqual(r.segments[0].time_s, 0.0)

    def test_envelope_error(self):
        r = simulate("G21 G90\nS1000 M3\nG1 X400 F600\n", INF)  # default x_max=300
        self.assertTrue(any(d.code == "envelope" for d in r.errors))

    def test_rapid_vs_cut_distance(self):
        r = simulate("G21 G90\nS1000 M3\nG0 X30 Y40\nG1 X30 Y0 F600\n", INF)
        s = r.summary()
        self.assertAlmostEqual(s["rapid_distance_mm"], 50.0, places=9)
        self.assertAlmostEqual(s["cut_distance_mm"], 40.0, places=9)
        self.assertAlmostEqual(s["total_distance_mm"], 90.0, places=9)

    def test_bounding_box(self):
        r = simulate("G21 G90\nS1000 M3\nG0 X10 Y10 Z5\nG1 X70 Y50 Z-2 F600\n", INF)
        box = r.bbox
        self.assertEqual(box.min, Vec3(0, 0, -2))
        self.assertEqual(box.max, Vec3(70, 50, 5))


if __name__ == "__main__":
    unittest.main()
