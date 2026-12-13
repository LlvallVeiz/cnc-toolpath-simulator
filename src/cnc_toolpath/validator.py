"""Post-interpolation checks: work envelope violations."""
from __future__ import annotations

from .config import Envelope
from .errors import Diagnostic
from .geometry import Segment


def check_envelope(segments: list[Segment], envelope: Envelope) -> list[Diagnostic]:
    """One error per segment that leaves the envelope (first bad point)."""
    out: list[Diagnostic] = []
    for seg in segments:
        for p in seg.points:
            if not envelope.contains(p):
                out.append(Diagnostic(
                    seg.line_no, "error", "envelope",
                    f"toolpath point ({p.x:.2f}, {p.y:.2f}, {p.z:.2f}) mm is "
                    f"outside the work envelope"))
                break
    return out
