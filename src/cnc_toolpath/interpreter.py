"""State-machine interpreter for the supported RS-274 subset.

Supported: G0/G1/G2/G3 (I/J and R arcs, G17 plane), G17/G18/G19 selection
(arcs only in G17), G20/G21 units, G90/G91 distance mode, G54-G59 work
offsets, M2/M3/M4/M5/M6/M8/M9/M30, F feed, S spindle speed, T tool.
Anything else is reported as a diagnostic instead of being silently ignored.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

from .config import MachineConfig
from .errors import Diagnostic
from .geometry import BoundingBox, Segment, Vec3, arc_points, center_from_radius
from .material import estimate_removed_mm3
from .parser import parse_program
from .state import INCH_MM, MachineState
from .timing import segment_time
from .validator import check_envelope

SUPPORTED_G = {0, 1, 2, 3, 17, 18, 19, 20, 21, 54, 55, 56, 57, 58, 59, 90, 91}
SUPPORTED_M = {2, 3, 4, 5, 6, 8, 9, 30}
SUPPORTED_LETTERS = set("GMXYZIJRFSTNO")


@dataclass
class SimulationResult:
    """Segments, diagnostics and headline statistics for one program."""

    segments: list[Segment] = field(default_factory=list)
    diagnostics: list[Diagnostic] = field(default_factory=list)
    final_state: MachineState = field(default_factory=MachineState)
    source_name: str = "<program>"

    @property
    def errors(self) -> list[Diagnostic]:
        return [d for d in self.diagnostics if d.severity == "error"]

    @property
    def warnings(self) -> list[Diagnostic]:
        return [d for d in self.diagnostics if d.severity == "warning"]

    @property
    def bbox(self) -> BoundingBox:
        box = BoundingBox()
        for seg in self.segments:
            for p in seg.points:
                box.include(p)
        return box

    def summary(self) -> dict:
        cut = [s for s in self.segments if s.is_cutting]
        rapid = [s for s in self.segments if not s.is_cutting]
        box = self.bbox
        return {
            "source": self.source_name,
            "segments": len(self.segments),
            "cutting_segments": len(cut),
            "rapid_segments": len(rapid),
            "cut_distance_mm": sum(s.length_mm for s in cut),
            "rapid_distance_mm": sum(s.length_mm for s in rapid),
            "total_distance_mm": sum(s.length_mm for s in self.segments),
            "cut_time_s": sum(s.time_s for s in cut),
            "rapid_time_s": sum(s.time_s for s in rapid),
            "total_time_s": sum(s.time_s for s in self.segments),
            "material_removed_mm3": sum(s.material_removed_mm3 for s in self.segments),
            "bounding_box_mm": box.as_dict(),
            "final_position_mm": self.final_state.position.as_tuple(),
            "tools_used": sorted({s.tool for s in self.segments}),
            "errors": len(self.errors),
            "warnings": len(self.warnings),
        }


def simulate(text: str, config: MachineConfig | None = None,
             source_name: str = "<program>") -> SimulationResult:
    """Interpret G-code text and return segments plus diagnostics."""
    cfg = config or MachineConfig()
    state = MachineState(work_offset=cfg.work_offsets.get(54, Vec3()))
    result = SimulationResult(final_state=state, source_name=source_name)
    blocks, parse_diags = parse_program(text)
    result.diagnostics.extend(parse_diags)

    for block in blocks:
        if state.ended:
            break
        line = block.line_no
        for w in block.words:
            if w.letter not in SUPPORTED_LETTERS:
                result.diagnostics.append(Diagnostic(
                    line, "error", "unknown_word",
                    f"word {w.letter}{w.value:g} is not in the supported subset"))
        g_codes = [int(v) if float(v).is_integer() else v for v in block.codes("G")]
        for g in g_codes:
            if g not in SUPPORTED_G:
                result.diagnostics.append(Diagnostic(
                    line, "error", "unknown_g_code", f"G{g} is not supported"))
        # Modal groups first, so e.g. "G91 G1 X10" and "G20 G1 X1" apply to
        # the coordinates on the same block, as on real controllers.
        for g in g_codes:
            if g in (0, 1, 2, 3):
                state.motion = int(g)
            elif g in (17, 18, 19):
                state.plane = int(g)
            elif g == 20:
                state.unit_factor = INCH_MM
            elif g == 21:
                state.unit_factor = 1.0
            elif g == 90:
                state.absolute = True
            elif g == 91:
                state.absolute = False
            elif isinstance(g, int) and 54 <= g <= 59:
                state.work_offset_code = g
                state.work_offset = cfg.work_offsets.get(g, Vec3())
        f_val = block.value("F")
        if f_val is not None:
            state.feed_mm_min = f_val * state.unit_factor
            if f_val < 0:
                result.diagnostics.append(Diagnostic(
                    line, "error", "negative_feed", f"feed F{f_val:g} is negative"))
        s_val = block.value("S")
        if s_val is not None:
            state.spindle_rpm = s_val
        t_val = block.value("T")
        if t_val is not None:
            state.tool = int(t_val)
        for m in block.codes("M"):
            mi = int(m) if float(m).is_integer() else m
            if mi not in SUPPORTED_M:
                result.diagnostics.append(Diagnostic(
                    line, "error", "unknown_m_code", f"M{mi} is not supported"))
            elif mi == 3:
                state.spindle_on, state.spindle_direction = True, "cw"
            elif mi == 4:
                state.spindle_on, state.spindle_direction = True, "ccw"
            elif mi == 5:
                state.spindle_on, state.spindle_direction = False, "off"
            elif mi == 8:
                state.coolant_on = True
            elif mi == 9:
                state.coolant_on = False
            elif mi in (2, 30):
                state.ended = True
            # M6 tool change: T word already applied; no motion modelled.

        if not any(block.has(axis) for axis in "XYZ"):
            continue
        target = _target(state, block)
        seg = _make_segment(state, block, target, cfg, result.diagnostics)
        if seg is not None:
            result.segments.append(seg)
        state.position = target

    result.diagnostics.extend(check_envelope(result.segments, cfg.envelope))
    result.diagnostics.sort(key=lambda d: d.line_no)
    return result


def _target(state: MachineState, block) -> Vec3:
    pos, off, k = state.position, state.work_offset, state.unit_factor
    coords = {}
    for axis, cur, o in (("X", pos.x, off.x), ("Y", pos.y, off.y), ("Z", pos.z, off.z)):
        v = block.value(axis)
        if v is None:
            coords[axis] = cur
        elif state.absolute:
            coords[axis] = v * k + o
        else:
            coords[axis] = cur + v * k
    return Vec3(coords["X"], coords["Y"], coords["Z"])


def _make_segment(state, block, target, cfg, diagnostics) -> Segment | None:
    start, line = state.position, block.line_no
    motion = state.motion
    kind = {0: "rapid", 1: "linear", 2: "arc_cw", 3: "arc_ccw"}[motion]
    center = radius = None
    if motion in (2, 3):
        if state.plane != 17:
            diagnostics.append(Diagnostic(
                line, "error", "unsupported_plane",
                f"arcs are only interpolated in G17, not G{state.plane}"))
            return None
        center = _arc_center(state, block, start, target, cfg, diagnostics)
        if center is None:
            return None
        points, sweep, radius = arc_points(start, target, center, motion == 2)
        dz = target.z - start.z
        length = math.hypot(radius * sweep, dz)
    else:
        points = (start, target)
        length = start.distance_to(target)
    if length < 1e-12:
        return None
    feed = cfg.rapid_feed_mm_min if motion == 0 else state.feed_mm_min
    if motion != 0 and feed <= 0:
        diagnostics.append(Diagnostic(
            line, "error", "feed_not_set",
            "cutting move with feed rate 0 (set F before cutting)"))
    if motion != 0 and not state.spindle_on:
        diagnostics.append(Diagnostic(
            line, "warning", "spindle_off",
            "cutting move while the spindle is off"))
    seg = Segment(kind=kind, start=start, end=target, points=points,
                  length_mm=length, feed_mm_min=feed, line_no=line,
                  tool=state.tool, spindle_rpm=state.spindle_rpm,
                  center=center, radius_mm=radius)
    seg.time_s, seg.peak_velocity_mm_s = segment_time(
        length, feed, cfg.acceleration_mm_s2)
    seg.material_removed_mm3 = estimate_removed_mm3(
        seg, cfg.tool_diameter(state.tool), cfg.stock_top_z_mm)
    return seg


def _arc_center(state, block, start, target, cfg, diagnostics) -> Vec3 | None:
    line, k = block.line_no, state.unit_factor
    i_val, j_val, r_val = block.value("I"), block.value("J"), block.value("R")
    if r_val is not None:
        center = center_from_radius(start, target, r_val * k, state.motion == 2)
        if center is None:
            diagnostics.append(Diagnostic(
                line, "error", "arc_radius",
                f"R{r_val:g} cannot span the chord to the arc endpoint "
                "(chord longer than diameter, or full circle in R format)"))
        return center
    if i_val is None and j_val is None:
        diagnostics.append(Diagnostic(
            line, "error", "arc_center_missing",
            "arc needs I/J centre offsets or an R radius"))
        return None
    center = Vec3(start.x + (i_val or 0.0) * k, start.y + (j_val or 0.0) * k, start.z)
    r_start = math.hypot(start.x - center.x, start.y - center.y)
    r_end = math.hypot(target.x - center.x, target.y - center.y)
    if r_start < 1e-9:
        diagnostics.append(Diagnostic(
            line, "error", "arc_radius", "arc centre coincides with the start point"))
        return None
    if abs(r_start - r_end) > cfg.arc_radius_tolerance_mm:
        diagnostics.append(Diagnostic(
            line, "error", "arc_radius_mismatch",
            f"arc radius at start {r_start:.3f} mm vs at end {r_end:.3f} mm "
            f"(tolerance {cfg.arc_radius_tolerance_mm:g} mm)"))
    return center


def simulate_file(path: str | Path, config: MachineConfig | None = None) -> SimulationResult:
    """Interpret a G-code file from disk."""
    p = Path(path)
    return simulate(p.read_text(encoding="utf-8", errors="replace"),
                    config=config, source_name=p.name)
