# Research notes

## What G-code is

G-code (RS-274) is the de-facto language for CNC machine tools: a program is
a sequence of blocks (lines), each block a set of *words* (a letter plus a
number). Many words are **modal** - they stay in effect until changed - which
is why an interpreter is fundamentally a state machine, not a line-by-line
translator. Feed rate, units, distance mode, work offset, spindle and
coolant state all persist across blocks.

## Sources this implementation follows

1. **Kramer, Proctor & Messina, "The NIST RS274/NGC Interpreter - Version 3",
   NISTIR 6556 (2000).** The reference description of the RS-274/NGC dialect:
   modal groups, arc formats (centre-offset and radius), plane selection,
   units and distance modes. This project's subset and semantics (I/J as
   centre offsets from the arc start, full circles via I/J, modal G1 at
   power-on) follow it.
   https://www.govinfo.gov/content/pkg/GOVPUB-C13-146817245a95ab84faf7b941e730ea48/pdf/GOVPUB-C13-146817245a95ab84faf7b941e730ea48.pdf
2. **LinuxCNC G-code documentation.** The living descendant of the NIST
   interpreter; used to cross-check modal behaviour, G54-G59 work coordinate
   systems, and arc behaviour in G17/G18/G19.
   https://linuxcnc.org/docs/html/gcode/g-code.html
   https://linuxcnc.org/docs/html/gcode/overview.html
3. **FANUC Series 0i operator manuals (concept reference).** Commercial
   controllers such as FANUC's 0i family implement the same core concepts -
   G90/G91, G20/G21, plane selection G17/G18/G19, workpiece coordinate
   systems G54-G59, R-format arcs - with vendor-specific extensions and
   parameter-dependent behaviour. That divergence is exactly why this
   simulator reports unknown codes as errors instead of guessing: a program
   written for one dialect is not guaranteed to mean the same on another.
   Manual index (third-party archive of the FANUC 0i Mate-MB operator
   manual, B-63864EN): http://cncmanuals.com/fanuc/105/series-0i-mate-mb-operators-manual/page/219
4. **GRBL v1.1 commands wiki** - a widely used open-source controller whose
   supported subset (G0-G3, G17-G21, G54-G59, G90/G91, M3/M5/M8/M9) closely
   matches the subset implemented here.
   https://github.com/gnea/grbl/wiki/Grbl-v1.1-Commands

## Design decisions grounded in the sources

- **I/J are always incremental centre offsets** from the arc start point,
  even in G90 absolute mode (RS-274/NGC and LinuxCNC agree).
- **R-format arcs**: positive R selects the minor arc (<=180 degrees),
  negative R the major arc; R cannot express a full circle.
- **Units (G20/G21) scale coordinates and feed together**; internally
  everything is millimetres and mm/min.
- **Work offsets (G54-G59)** shift absolute coordinates; incremental (G91)
  moves are unaffected.
- **Unknown codes are errors, not no-ops.** Vendor dialects differ, so
  silently skipping a code could hide a real machining difference.

## Estimation models (and their limits)

- **Cycle time**: trapezoidal velocity profile per segment with exact-stop
  junctions. Real controllers use look-ahead blending, so this estimate is
  conservative (longer than a blended run). `acceleration = inf` recovers
  the constant-feed model t = L/v used in hand checks.
- **Material removed**: swept-slot upper bound,
  `xy_length * tool_diameter * depth_below_stock_top`, plus a plunge
  cylinder. Overlapping passes double-count; it is a planning figure, not a
  voxel stock simulation.
- **No cutter compensation (G41/G42), canned cycles (G81...), tool-length
  offsets (G43), or subprograms (M98)** - those are reported as unknown
  codes rather than approximated.
