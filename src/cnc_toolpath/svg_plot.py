"""Dependency-free SVG toolpath plot (XY view)."""
from __future__ import annotations

from .interpreter import SimulationResult

_COLOURS = {"rapid": "#c0392b", "linear": "#1d6fb8",
            "arc_cw": "#20a145", "arc_ccw": "#7d3c98"}


def svg_plot(result: SimulationResult, width: int = 900, height: int = 700) -> str:
    """Render cutting moves solid and rapids dashed-red, Y axis up."""
    box = result.bbox
    if box.is_empty:
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"></svg>\n'
    pad = 50.0
    span_x = max(box.size.x, 1e-6)
    span_y = max(box.size.y, 1e-6)
    scale = min((width - 2 * pad) / span_x, (height - 2 * pad) / span_y)

    def px(p) -> tuple[float, float]:
        return (pad + (p.x - box.min.x) * scale,
                height - pad - (p.y - box.min.y) * scale)

    s = result.summary()
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="#10131b"/>',
        f'<text x="{pad}" y="30" fill="#e8ecf1" font-family="monospace" font-size="16">'
        f'{result.source_name} - cut {s["cut_distance_mm"]:.1f} mm, '
        f'rapid {s["rapid_distance_mm"]:.1f} mm, '
        f'time {s["total_time_s"]:.2f} s</text>',
    ]
    for seg in result.segments:
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (px(p) for p in seg.points))
        dash = ' stroke-dasharray="6 4"' if seg.kind == "rapid" else ""
        parts.append(f'<polyline points="{pts}" fill="none" '
                     f'stroke="{_COLOURS[seg.kind]}" stroke-width="1.6"{dash}/>')
    parts.append(
        f'<text x="{pad}" y="{height - 14}" fill="#9aa7b4" font-family="monospace" '
        f'font-size="12">X {box.min.x:.1f}..{box.max.x:.1f} mm, '
        f'Y {box.min.y:.1f}..{box.max.y:.1f} mm (red dashed = rapid)</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"
