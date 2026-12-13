"""3-D geometry primitives: vectors, segments and bounding boxes."""
from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Vec3:
    """A point or displacement in millimetres (machine coordinates)."""

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    def __add__(self, other: "Vec3") -> "Vec3":
        return Vec3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: "Vec3") -> "Vec3":
        return Vec3(self.x - other.x, self.y - other.y, self.z - other.z)

    def distance_to(self, other: "Vec3") -> float:
        d = self - other
        return math.sqrt(d.x * d.x + d.y * d.y + d.z * d.z)

    def xy_distance_to(self, other: "Vec3") -> float:
        return math.hypot(self.x - other.x, self.y - other.y)

    def as_tuple(self) -> tuple[float, float, float]:
        return (self.x, self.y, self.z)


@dataclass
class Segment:
    """One interpolated motion: rapid, linear cut, or arc cut.

    ``points`` is the polyline used for plotting, bounding boxes and the
    material estimate; ``length_mm`` is the true analytic length (for arcs,
    r*sweep combined with any helical Z rise), not the polyline length.
    """

    kind: str  # "rapid" | "linear" | "arc_cw" | "arc_ccw"
    start: Vec3
    end: Vec3
    points: tuple[Vec3, ...]
    length_mm: float
    feed_mm_min: float
    line_no: int
    tool: int = 1
    spindle_rpm: float = 0.0
    center: Vec3 | None = None
    radius_mm: float | None = None
    time_s: float = 0.0
    peak_velocity_mm_s: float = 0.0
    material_removed_mm3: float = 0.0

    @property
    def is_cutting(self) -> bool:
        return self.kind != "rapid"

    @property
    def xy_length_mm(self) -> float:
        return sum(a.xy_distance_to(b) for a, b in zip(self.points, self.points[1:]))


@dataclass
class BoundingBox:
    """Axis-aligned bounds over a set of points."""

    min: Vec3 = field(default_factory=lambda: Vec3(math.inf, math.inf, math.inf))
    max: Vec3 = field(default_factory=lambda: Vec3(-math.inf, -math.inf, -math.inf))

    def include(self, p: Vec3) -> None:
        self.min = Vec3(min(self.min.x, p.x), min(self.min.y, p.y), min(self.min.z, p.z))
        self.max = Vec3(max(self.max.x, p.x), max(self.max.y, p.y), max(self.max.z, p.z))

    @property
    def size(self) -> Vec3:
        return self.max - self.min

    @property
    def is_empty(self) -> bool:
        return math.isinf(self.min.x)

    def as_dict(self) -> dict:
        if self.is_empty:
            return {}
        return {"min": self.min.as_tuple(), "max": self.max.as_tuple(),
                "size": self.size.as_tuple()}


def arc_points(start: Vec3, end: Vec3, center: Vec3, clockwise: bool,
               max_step_deg: float = 5.0) -> tuple[tuple[Vec3, ...], float, float]:
    """Interpolate a G17 (XY-plane) arc; Z rises linearly (helical arcs).

    Returns (points, sweep_radians, radius_mm). A start equal to the end in
    XY is a full circle, matching RS-274 I/J arc behaviour.
    """
    r_start = math.hypot(start.x - center.x, start.y - center.y)
    a0 = math.atan2(start.y - center.y, start.x - center.x)
    a1 = math.atan2(end.y - center.y, end.x - center.x)
    full = start.xy_distance_to(end) < 1e-9
    if full:
        sweep = 2.0 * math.pi
    elif clockwise:
        sweep = (a0 - a1) % (2.0 * math.pi)
    else:
        sweep = (a1 - a0) % (2.0 * math.pi)
    steps = max(8, math.ceil(math.degrees(sweep) / max_step_deg))
    sign = -1.0 if clockwise else 1.0
    pts = []
    for i in range(steps + 1):
        t = i / steps
        ang = a0 + sign * sweep * t
        # Radius eases from start to end radius so a small radius mismatch
        # (already reported as an error) still lands exactly on the endpoint.
        r_end = math.hypot(end.x - center.x, end.y - center.y)
        r = r_start + (r_end - r_start) * t
        pts.append(Vec3(center.x + r * math.cos(ang), center.y + r * math.sin(ang),
                        start.z + (end.z - start.z) * t))
    pts[0], pts[-1] = start, end
    return tuple(pts), sweep, r_start


def center_from_radius(start: Vec3, end: Vec3, radius: float,
                       clockwise: bool) -> Vec3 | None:
    """Centre for an R-format arc. Positive R = minor arc (<=180 deg),
    negative R = major arc. Returns None if the chord exceeds the diameter."""
    chord = start.xy_distance_to(end)
    r = abs(radius)
    if chord < 1e-9 or chord > 2.0 * r + 1e-9:
        return None
    mx, my = (start.x + end.x) / 2.0, (start.y + end.y) / 2.0
    h = math.sqrt(max(0.0, r * r - (chord / 2.0) ** 2))
    ux, uy = (end.x - start.x) / chord, (end.y - start.y) / chord
    # Two candidate centres, offset perpendicular to the chord. Pick the one
    # whose sweep in the commanded direction matches minor/major selection.
    for s in (1.0, -1.0):
        c = Vec3(mx - s * h * uy, my + s * h * ux, start.z)
        _, sweep, _ = arc_points(start, end, c, clockwise)
        is_minor = sweep <= math.pi + 1e-9
        if is_minor == (radius > 0):
            return c
    return Vec3(mx - h * uy, my + h * ux, start.z)
