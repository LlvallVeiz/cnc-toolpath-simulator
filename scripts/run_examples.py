#!/usr/bin/env python3
"""Regenerate examples/output/* from real runs of the example programs."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from cnc_toolpath import simulate_file  # noqa: E402
from cnc_toolpath.report import csv_report, json_report, text_report  # noqa: E402
from cnc_toolpath.svg_plot import svg_plot  # noqa: E402


def main() -> int:
    out = ROOT / "examples" / "output"
    out.mkdir(parents=True, exist_ok=True)
    pocket = simulate_file(ROOT / "examples" / "pocket.gcode")
    flange = simulate_file(ROOT / "examples" / "flange.gcode")
    engraving = simulate_file(ROOT / "examples" / "engraving.gcode")
    (out / "pocket.txt").write_text(text_report(pocket), encoding="utf-8")
    (out / "flange.json").write_text(json_report(flange), encoding="utf-8")
    (out / "engraving.csv").write_text(csv_report(engraving), encoding="utf-8")
    (out / "flange.svg").write_text(svg_plot(flange), encoding="utf-8")
    for name, res in (("pocket", pocket), ("flange", flange), ("engraving", engraving)):
        s = res.summary()
        print(f"{name}: {s['segments']} segments, cut {s['cut_distance_mm']:.2f} mm, "
              f"rapid {s['rapid_distance_mm']:.2f} mm, time {s['total_time_s']:.2f} s, "
              f"errors {s['errors']}, warnings {s['warnings']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
