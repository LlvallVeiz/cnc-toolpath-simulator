"""Modal machine state carried between blocks."""
from __future__ import annotations

from dataclasses import dataclass

from .geometry import Vec3

INCH_MM = 25.4


@dataclass
class MachineState:
    """Modal state: position, units, distance mode, plane, feed, spindle."""

    position: Vec3 = Vec3()
    motion: int = 1               # G1 is the power-on modal motion (LinuxCNC)
    plane: int = 17               # G17 XY, G18 XZ, G19 YZ
    unit_factor: float = 1.0      # 1.0 mm (G21), 25.4 inch (G20)
    absolute: bool = True         # G90 absolute, G91 incremental
    work_offset_code: int = 54
    work_offset: Vec3 = Vec3()
    feed_mm_min: float = 0.0
    spindle_rpm: float = 0.0
    spindle_on: bool = False
    spindle_direction: str = "off"  # "cw" (M3), "ccw" (M4), "off" (M5)
    coolant_on: bool = False
    tool: int = 1
    ended: bool = False
