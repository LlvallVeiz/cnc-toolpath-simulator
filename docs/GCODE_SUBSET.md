# Supported G-code subset

| Code | Meaning | Notes |
|---|---|---|
| G0 | Rapid traverse | at configured rapid feed |
| G1 | Linear interpolation | modal; also the power-on motion mode |
| G2 / G3 | Circular interpolation CW / CCW | G17 plane; I/J centre offsets or R radius; helical Z allowed |
| G17 / G18 / G19 | Plane selection | arcs interpolated in G17 only; G18/G19 arcs are errors |
| G20 / G21 | Inch / millimetre units | scales coordinates, I/J/R and feed |
| G54-G59 | Work coordinate offsets | configured in `MachineConfig.work_offsets` |
| G90 / G91 | Absolute / incremental distance | I/J always incremental |
| M2 / M30 | Program end | later blocks ignored |
| M3 / M4 / M5 | Spindle CW / CCW / stop | cutting with spindle off = warning |
| M6 | Tool change | applies the T word on the block |
| M8 / M9 | Coolant on / off | tracked in state |
| F | Feed rate | mm/min in G21, inch/min in G20; modal |
| S | Spindle speed | rpm; recorded per segment |
| T | Tool number | selects tool diameter for material estimate |
| X Y Z | Axis words | missing axes keep their modal position |
| I J | Arc centre offsets | from arc start, XY plane |
| R | Arc radius | +R minor arc, -R major arc |
| N, O | Line / program number | accepted, ignored |
| `(...)`, `;...`, `%` | Comments / program delimiters | stripped |

Everything else (canned cycles, cutter compensation, macros, other letters)
produces an `unknown_g_code` / `unknown_m_code` / `unknown_word` diagnostic
with the source line number. Cutting with F0, arc radius mismatch beyond
tolerance, missing arc centre, and moves outside the work envelope are also
errors. See `docs/RESEARCH.md` for why unknown codes are not silently skipped.
