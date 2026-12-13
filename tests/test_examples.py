import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from pathlib import Path

from cnc_toolpath import simulate_file

ROOT = Path(__file__).resolve().parent.parent


class TestExamples(unittest.TestCase):
    def _check(self, name):
        r = simulate_file(ROOT / "examples" / name)
        self.assertEqual(r.errors, [], f"{name}: {r.diagnostics}")
        self.assertEqual(r.warnings, [], f"{name}: {r.diagnostics}")
        self.assertGreater(len(r.segments), 5)
        return r

    def test_pocket(self):
        r = self._check("pocket.gcode")
        s = r.summary()
        # Two rectangular passes: perimeter 2*(60+40)=200 mm each.
        self.assertGreater(s["cut_distance_mm"], 400.0)
        self.assertEqual(s["tools_used"], [1])

    def test_flange(self):
        r = self._check("flange.gcode")
        arcs = [seg for seg in r.segments if seg.kind.startswith("arc")]
        self.assertEqual(len(arcs), 7)  # outer profile + 6 bolt holes
        outer = max(arcs, key=lambda seg: seg.length_mm)
        self.assertAlmostEqual(outer.length_mm, 2 * math.pi * 40, places=6)
        holes = [seg for seg in arcs if seg is not outer]
        for h in holes:
            self.assertAlmostEqual(h.length_mm, 2 * math.pi * 3, places=6)

    def test_engraving(self):
        r = self._check("engraving.gcode")
        self.assertEqual(r.summary()["tools_used"], [3])
        self.assertAlmostEqual(r.bbox.min.z, -0.5, places=9)


if __name__ == "__main__":
    unittest.main()
