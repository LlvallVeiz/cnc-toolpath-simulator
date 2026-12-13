"""Text, JSON and CSV reports from a SimulationResult."""
from __future__ import annotations

import csv
import io
import json

from .interpreter import SimulationResult


def format_duration(seconds: float) -> str:
    m, s = divmod(seconds, 60.0)
    return f"{int(m)}m {s:05.2f}s" if m >= 1 else f"{s:.2f}s"


def text_report(result: SimulationResult) -> str:
    s = result.summary()
    box = s["bounding_box_mm"]
    lines = [
        f"CNC toolpath report: {s['source']}",
        f"Segments: {s['segments']} ({s['cutting_segments']} cutting, "
        f"{s['rapid_segments']} rapid)",
        f"Cut distance: {s['cut_distance_mm']:.2f} mm   "
        f"Rapid distance: {s['rapid_distance_mm']:.2f} mm   "
        f"Total: {s['total_distance_mm']:.2f} mm",
        f"Estimated time: {format_duration(s['total_time_s'])} "
        f"(cut {format_duration(s['cut_time_s'])}, "
        f"rapid {format_duration(s['rapid_time_s'])})",
        f"Material removed (estimate): {s['material_removed_mm3']:.1f} mm^3",
    ]
    if box:
        lines.append(
            "Bounding box mm: "
            f"X {box['min'][0]:.2f}..{box['max'][0]:.2f}, "
            f"Y {box['min'][1]:.2f}..{box['max'][1]:.2f}, "
            f"Z {box['min'][2]:.2f}..{box['max'][2]:.2f}")
    lines.append(f"Tools used: {', '.join('T' + str(t) for t in s['tools_used']) or '-'}")
    lines.append(f"Diagnostics: {s['errors']} error(s), {s['warnings']} warning(s)")
    lines.extend(f"  {d}" for d in result.diagnostics)
    return "\n".join(lines) + "\n"


def json_report(result: SimulationResult) -> str:
    s = result.summary()
    s["diagnostics"] = [str(d) for d in result.diagnostics]
    s["segments_detail"] = [_segment_row(i, seg) for i, seg in enumerate(result.segments, 1)]
    return json.dumps(s, indent=2) + "\n"


def _segment_row(i: int, seg) -> dict:
    return {
        "index": i, "line": seg.line_no, "kind": seg.kind, "tool": seg.tool,
        "start_mm": [round(v, 4) for v in seg.start.as_tuple()],
        "end_mm": [round(v, 4) for v in seg.end.as_tuple()],
        "length_mm": round(seg.length_mm, 4),
        "feed_mm_min": seg.feed_mm_min,
        "time_s": round(seg.time_s, 4),
        "material_removed_mm3": round(seg.material_removed_mm3, 3),
    }


def csv_report(result: SimulationResult) -> str:
    buf = io.StringIO()
    fields = ["index", "line", "kind", "tool", "start_x", "start_y", "start_z",
              "end_x", "end_y", "end_z", "length_mm", "feed_mm_min", "time_s",
              "material_removed_mm3"]
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    for i, seg in enumerate(result.segments, 1):
        row = _segment_row(i, seg)
        writer.writerow({
            "index": i, "line": seg.line_no, "kind": seg.kind, "tool": seg.tool,
            "start_x": row["start_mm"][0], "start_y": row["start_mm"][1],
            "start_z": row["start_mm"][2], "end_x": row["end_mm"][0],
            "end_y": row["end_mm"][1], "end_z": row["end_mm"][2],
            "length_mm": row["length_mm"], "feed_mm_min": seg.feed_mm_min,
            "time_s": row["time_s"],
            "material_removed_mm3": row["material_removed_mm3"],
        })
    return buf.getvalue()
