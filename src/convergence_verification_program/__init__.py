"""
Convergence Verification Program

A comprehensive toolkit for verifying numerical convergence in CFD and other
computational simulations. Supports Richardson extrapolation, GCI analysis,
and standards-compliant reporting.
"""

__version__ = "0.2.0"

__author__ = "Sam Hughes"
__email__ = "s1834431@ed.ac.uk"

# Import key classes and functions for top-level access
from .study import ConvergenceStudy  # This imports from study.py, not study/ directory
from .mesh import MeshData
from .standards import AnalysisStandard
from .config import configure_logging, set_strict_mode
from .gci import GCIResult, grid_convergence_index, observed_order

__all__ = [
    "ConvergenceStudy",
    "MeshData",
    "AnalysisStandard",
    "configure_logging",
    "set_strict_mode",
    "GCIResult",
    "grid_convergence_index",
    "observed_order",
]
