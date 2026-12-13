"""Rough material-removal estimate.

Model: a cutting segment sweeps a slot of width = tool diameter through
whatever depth it sits below the stock top, so
``volume ~= xy_length * tool_diameter * depth_below_stock_top``,
integrated over the segment polyline. A vertical plunge removes a cylinder
of the tool cross-section. Overlapping passes are double-counted, so this is
an upper-bound planning figure, not a stock simulation.
"""
from __future__ import annotations

import math

from .geometry import Segment


def estimate_removed_mm3(segment: Segment, tool_diameter_mm: float,
                         stock_top_z_mm: float) -> float:
    if not segment.is_cutting or tool_diameter_mm <= 0:
        return 0.0
    volume = 0.0
    for a, b in zip(segment.points, segment.points[1:]):
        xy = a.xy_distance_to(b)
        depth = max(0.0, stock_top_z_mm - (a.z + b.z) / 2.0)
        volume += xy * tool_diameter_mm * depth
        if xy < 1e-9 and b.z < a.z:  # plunge
            plunge = min(a.z - b.z, max(0.0, stock_top_z_mm - b.z))
            volume += math.pi * (tool_diameter_mm / 2.0) ** 2 * plunge
    return volume
