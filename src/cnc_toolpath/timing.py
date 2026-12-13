"""Cycle-time estimation: trapezoidal velocity profile per segment.

Each segment starts and ends at rest (exact-stop junction model). That is
conservative versus look-ahead controllers, and it is stated plainly in the
README: real machines blend junctions and finish sooner. With
``acceleration = inf`` the model reduces to constant feed, t = L / v.
"""
from __future__ import annotations

import math


def segment_time(length_mm: float, feed_mm_min: float,
                 acceleration_mm_s2: float) -> tuple[float, float]:
    """Return (time_s, peak_velocity_mm_s) for one segment."""
    if length_mm <= 0 or feed_mm_min <= 0:
        return 0.0, 0.0
    v_max = feed_mm_min / 60.0
    if math.isinf(acceleration_mm_s2):
        return length_mm / v_max, v_max
    a = acceleration_mm_s2
    # Distance spent accelerating to v_max and decelerating back to rest.
    d_acc_dec = v_max * v_max / a
    if length_mm >= d_acc_dec:
        t = 2.0 * v_max / a + (length_mm - d_acc_dec) / v_max
        return t, v_max
    # Triangular profile: never reaches commanded feed.
    v_peak = math.sqrt(a * length_mm)
    return 2.0 * v_peak / a, v_peak
