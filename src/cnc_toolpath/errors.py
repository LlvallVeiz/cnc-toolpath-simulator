"""Diagnostics produced while interpreting a program."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Diagnostic:
    """One problem or warning tied to a source line."""

    line_no: int
    severity: str  # "error" or "warning"
    code: str
    message: str

    def __str__(self) -> str:
        return f"line {self.line_no}: [{self.severity}] {self.code}: {self.message}"
