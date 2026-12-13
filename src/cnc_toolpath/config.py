"""Machine configuration: envelope, rapids, acceleration, tools, offsets."""
from __future__ import annotations

from dataclasses import dataclass, field

from .geometry import Vec3


@dataclass(frozen=True)
class Envelope:
    """Work envelope in machine millimetres; moves outside are errors."""

    x_min: float = -50.0
    x_max: float = 300.0
    y_min: float = -50.0
    y_max: float = 300.0
    z_min: float = -50.0
    z_max: float = 150.0

    def contains(self, p: Vec3) -> bool:
        return (self.x_min <= p.x <= self.x_max and self.y_min <= p.y <= self.y_max
                and self.z_min <= p.z <= self.z_max)


@dataclass
class MachineConfig:
    """Everything the estimator needs to know about the machine and stock."""

    envelope: Envelope = field(default_factory=Envelope)
    rapid_feed_mm_min: float = 5000.0
    # Trapezoidal acceleration. Use float("inf") for the constant-feed model.
    acceleration_mm_s2: float = 500.0
    stock_top_z_mm: float = 0.0
    default_tool_diameter_mm: float = 6.0
    tool_diameters_mm: dict[int, float] = field(default_factory=dict)
    work_offsets: dict[int, Vec3] = field(default_factory=lambda: {54: Vec3()})
    arc_radius_tolerance_mm: float = 0.1

    def tool_diameter(self, tool: int) -> float:
        return self.tool_diameters_mm.get(tool, self.default_tool_diameter_mm)
