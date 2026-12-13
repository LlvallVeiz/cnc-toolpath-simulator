# Design

```
program text
  -> parser.parse_program      blocks of words + syntax diagnostics
  -> interpreter.simulate      modal state machine -> list[Segment]
       |- geometry.arc_points / center_from_radius   arc interpolation
       |- timing.segment_time                        trapezoid profile
       |- material.estimate_removed_mm3              swept-slot estimate
       '- validator.check_envelope                   envelope errors
  -> report.text/json/csv, svg_plot, preview (matplotlib, optional)
  -> cli                       simulate / validate subcommands
```

- **Core is standard-library only.** Matplotlib is imported lazily, only for
  `assets/preview.png` regeneration; numpy is not needed at all.
- **Segments carry analytic length** (r*sweep for arcs, helical rise
  included) plus a polyline for plotting, bounding box and material
  integration. Hand checks in the tests use the analytic values.
- **Diagnostics never abort the run.** A bad block is reported with its line
  number and interpretation continues, so one pass surfaces every problem -
  the behaviour you want from a pre-flight checker.
- **Configuration is explicit** (`MachineConfig`): envelope, rapid feed,
  acceleration, stock top, tool diameters, work offsets, arc tolerance.
