"""ECDAT core engine: scan -> CBOM -> Mosca risk -> PQC recommendation."""
from .pipeline import run_scan

__all__ = ["run_scan"]
__version__ = "0.1.0"
