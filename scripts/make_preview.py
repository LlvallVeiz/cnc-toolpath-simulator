#!/usr/bin/env python3
"""Regenerate assets/preview.png from a real run of examples/flange.gcode."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from cnc_toolpath import simulate_file  # noqa: E402
from cnc_toolpath.preview import make_preview  # noqa: E402


def main() -> int:
    result = simulate_file(ROOT / "examples" / "flange.gcode")
    out = ROOT / "assets" / "preview.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    make_preview(result, str(out))
    s = result.summary()
    print(f"wrote {out}: cut {s['cut_distance_mm']:.2f} mm, "
          f"rapid {s['rapid_distance_mm']:.2f} mm, time {s['total_time_s']:.2f} s, "
          f"removed {s['material_removed_mm3']:.1f} mm^3")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
