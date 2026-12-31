"""
Convergence analysis module using a sliding window (tuple) approach.

This module provides unified access to all convergence study routines, including:

**Intra-tuple analysis** (within each sliding window):
    - Romberg extrapolation (Richardson extrapolation table)
    - Grid Convergence Index (GCI) computation
    - Observed order of convergence estimation
    - Convergence classification (asymptotic, monotonic, oscillatory, uncertain)

**Inter-tuple analysis** (between adjacent sliding windows):
    - Comparison of convergence metrics across windows
    - Trend tracking (order stability, GCI evolution)
    - Relative and absolute changes between windows

The sliding window approach:
    - Creates overlapping tuples (windows) of consecutive meshes
    - Analyzes convergence within each window (intra-tuple)
    - Compares metrics between windows (inter-tuple)
    - Provides comprehensive convergence assessment across the entire mesh sequence

This package assumes that all mesh and parameter validation has been handled externally.
"""

from .intra_tuple_analysis import classify_convergence_type, analyze_parameter

__all__ = ["classify_convergence_type", "analyze_parameter"]
