# CNC Toolpath Simulator

![Flange example: XY toolpath, Z profile and per-segment times from a real run](assets/preview.png)

*Preview from a real run of `examples/flange.gcode`: 28 segments, cut distance
420.42 mm, rapid distance 316.08 mm, estimated cycle time 75.75 s, material
removed ≈ 7151 mm³ (estimate). Red dashed = rapid traverse.*

A dependency-free Python interpreter and estimator for a real subset of
RS-274 G-code — the language CNC milling machines run. Feed it a `.gcode`
program and it simulates the modal machine state block by block, interpolates
linear and arc moves into a toolpath, estimates cycle time with a trapezoidal
velocity profile, estimates material removed, checks the work envelope, and
reports errors (unknown codes, cutting with no feed, arc radius mismatch,
out-of-envelope moves) with line numbers. Output as text, JSON, CSV, or an
SVG toolpath plot.

This is the kind of pre-flight check you run before a program ever touches a
machine: how long will it take, how far does the tool travel cutting vs.
rapid, does it stay inside the machine, and is anything in the program not
understood?

Built by [Muhammad Rivaldy Pratama](https://github.com/LlvallVeiz) (LlvallVeiz).

## Skills demonstrated

Python (standard library only for the core), G-code / RS-274 interpretation,
modal state machines, computational geometry (arc interpolation, bounding
boxes), numerical estimation (trapezoidal motion profiles), CLI design,
unit testing with hand-computed cases, technical documentation from primary
sources (NIST RS274/NGC, LinuxCNC).

## Quick start

```bash
PYTHONPATH=src python3 -m cnc_toolpath simulate examples/flange.gcode
PYTHONPATH=src python3 -m cnc_toolpath simulate examples/pocket.gcode --format json
PYTHONPATH=src python3 -m cnc_toolpath simulate examples/engraving.gcode --format csv
PYTHONPATH=src python3 -m cnc_toolpath simulate examples/flange.gcode --svg flange.svg
PYTHONPATH=src python3 -m cnc_toolpath validate examples/flange.gcode
make test        # 50 unit tests
make examples    # regenerate examples/output/*
make preview     # regenerate assets/preview.png (needs matplotlib)
```

Real output (`examples/pocket.gcode`, a 60×40 mm pocket in two depth passes):

```
CNC toolpath report: pocket.gcode
Segments: 12 (10 cutting, 2 rapid)
Cut distance: 409.00 mm   Rapid distance: 24.00 mm   Total: 433.00 mm
Estimated time: 43.49s (cut 42.87s, rapid 0.61s)
Material removed (estimate): 7313.1 mm^3
Bounding box mm: X 0.00..70.00, Y 0.00..50.00, Z -4.00..5.00
Tools used: T1
Diagnostics: 0 error(s), 0 warning(s)
```

The 409.00 mm cut distance checks by hand: plunge 7 mm + perimeter
2·(60+40) = 200 mm + plunge 2 mm + perimeter 200 mm.

Example programs: `pocket.gcode` (rectangular pocket), `flange.gcode`
(r40 outer profile + 6 bolt holes on an r30 bolt circle, full-circle arcs),
`engraving.gcode` (letter L + circular badge). Generated reports live in
`examples/output/`.

## Supported G-code subset

G0 rapid, G1 linear, G2/G3 arcs (I/J centre offsets and R radius, helical Z,
full circles), G17/G18/G19 plane selection (arcs interpolated in G17),
G20/G21 inch/mm units, G90/G91 absolute/incremental, G54–G59 work offsets,
M2/M30 end, M3/M4/M5 spindle, M6 tool change, M8/M9 coolant, F feed,
S spindle speed, T tool, comments `(...)` / `;...`, `%` delimiters.
Full table: [docs/GCODE_SUBSET.md](docs/GCODE_SUBSET.md).

Anything outside the subset is an **error with a line number**, never silently
skipped — vendor dialects (FANUC, Haas, GRBL…) diverge, so guessing would hide
real machining differences. See [docs/RESEARCH.md](docs/RESEARCH.md).

## How it works

```
program text
  -> parser        blocks of words + syntax diagnostics
  -> interpreter   modal state machine -> interpolated segments
       geometry    arc points / R-format centres, bounding box
       timing      trapezoidal velocity profile per segment
       material    swept-slot removal estimate
       validator   work-envelope checks
  -> report        text / JSON / CSV, SVG plot, matplotlib preview
```

Details: [docs/DESIGN.md](docs/DESIGN.md). Research background and sources:
[docs/RESEARCH.md](docs/RESEARCH.md).

### Estimation models — stated plainly

- **Cycle time**: trapezoidal profile per segment, exact-stop junctions
  (conservative vs. look-ahead blending on real controllers).
  `--acceleration inf` switches to the constant-feed model t = L/v.
- **Material removed**: upper-bound swept-slot estimate,
  `xy_length × tool_diameter × depth_below_stock_top` plus a plunge cylinder.
  Overlapping passes double-count; it is a planning figure, not a stock sim.
- **Not modelled**: cutter compensation (G41/G42), canned cycles (G81…),
  tool-length offsets (G43), subprograms (M98), G18/G19 arcs. These report as
  unknown/unsupported instead of being approximated.

## Verified numbers

50 unit tests, all hand-checked, e.g.:

- 3-4-5 triangle: G1 X3 Y4 → 5.000 mm; at F600 constant feed → 0.500 s.
- Quarter arc r=10 → π·10/2 = 15.708 mm (I/J and R formats, CW and CCW);
  full circle r=40 in the flange example → 251.33 mm.
- Trapezoid: 100 mm at 600 mm/min, a=500 mm/s² → 10.02 s
  (0.04 s accel/decel + 99.8 mm at 10 mm/s).
- G20 inch mode: X1 → 25.4 mm, F10 → 254 mm/min.
- Material: 10 mm slot, 6 mm tool, 2 mm deep → 120 mm³; plunge 3 mm →
  π·3²·3 = 84.82 mm³.
- Error cases: unknown G/M/word, feed = 0 while cutting, arc radius mismatch,
  missing arc centre, out-of-envelope move, spindle-off warning.

```bash
make test
# Ran 50 tests ... OK
```

## Project structure

```
src/cnc_toolpath/   parser, interpreter, geometry, timing, material,
                    validator, report, svg_plot, preview, cli, config, state
examples/           pocket / flange / engraving programs + generated output/
tests/              parser, arcs, interpreter, timing/material, report/CLI, examples
docs/               RESEARCH.md, GCODE_SUBSET.md, DESIGN.md
scripts/            run_examples.py, make_preview.py
assets/preview.png  README preview from a real flange run
```

## Configuration

`MachineConfig` (or CLI flags): work envelope, rapid feed, acceleration,
stock-top Z, per-tool diameters, G54–G59 work offsets, arc radius tolerance.
Example: `--envelope -50 300 -50 300 -50 150 --tool-diameter 6 --stock-top-z 0`.

## Limitations & next steps

Look-ahead junction blending for tighter cycle times, G18/G19 arc planes,
canned drilling cycles, cutter compensation, and a voxel stock simulation
would be the natural extensions — each is currently reported as unsupported
rather than approximated.

## License

MIT — see [LICENSE](LICENSE).
