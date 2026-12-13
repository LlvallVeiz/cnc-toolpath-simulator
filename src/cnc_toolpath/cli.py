"""Command-line interface: simulate / validate a G-code program."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import Envelope, MachineConfig
from .interpreter import simulate_file
from .report import csv_report, json_report, text_report
from .svg_plot import svg_plot


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="cnc-toolpath",
                                description="Simulate a G-code program: toolpath, "
                                            "cycle time, material estimate, errors.")
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("simulate", "validate"):
        sp = sub.add_parser(name)
        sp.add_argument("program", help="path to a .gcode/.nc file")
        sp.add_argument("--rapid-feed", type=float, default=5000.0,
                        help="rapid traverse rate, mm/min (default 5000)")
        sp.add_argument("--acceleration", type=float, default=500.0,
                        help="trapezoid acceleration mm/s^2; use inf for "
                             "constant-feed timing (default 500)")
        sp.add_argument("--tool-diameter", type=float, default=6.0,
                        help="default tool diameter, mm (default 6)")
        sp.add_argument("--stock-top-z", type=float, default=0.0,
                        help="stock top surface Z, mm (default 0)")
        sp.add_argument("--envelope", type=float, nargs=6,
                        metavar=("XMIN", "XMAX", "YMIN", "YMAX", "ZMIN", "ZMAX"),
                        help="work envelope in mm")
        if name == "simulate":
            sp.add_argument("--format", choices=("text", "json", "csv"),
                            default="text")
            sp.add_argument("--svg", metavar="PATH", help="also write an SVG plot")
            sp.add_argument("--out", metavar="PATH", help="write report to a file")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cfg = MachineConfig(
        rapid_feed_mm_min=args.rapid_feed,
        acceleration_mm_s2=args.acceleration,
        default_tool_diameter_mm=args.tool_diameter,
        stock_top_z_mm=args.stock_top_z,
    )
    if args.envelope:
        cfg.envelope = Envelope(*args.envelope)
    if not Path(args.program).is_file():
        print(f"error: no such file: {args.program}", file=sys.stderr)
        return 2
    result = simulate_file(args.program, config=cfg)
    if args.command == "validate":
        for d in result.diagnostics:
            print(d)
        print(f"{len(result.errors)} error(s), {len(result.warnings)} warning(s), "
              f"{len(result.segments)} segment(s)")
        return 1 if result.errors else 0
    report = {"text": text_report, "json": json_report,
              "csv": csv_report}[args.format](result)
    if args.out:
        Path(args.out).write_text(report, encoding="utf-8")
    else:
        print(report, end="")
    if args.svg:
        Path(args.svg).write_text(svg_plot(result), encoding="utf-8")
    return 1 if result.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
