"""CNC toolpath simulator: a small, tested RS-274 G-code subset interpreter."""
from .config import Envelope, MachineConfig
from .geometry import Segment, Vec3
from .interpreter import SimulationResult, simulate, simulate_file

__version__ = "1.0.0"
__all__ = ["Envelope", "MachineConfig", "Segment", "SimulationResult", "Vec3",
           "simulate", "simulate_file", "__version__"]
