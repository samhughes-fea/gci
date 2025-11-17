# src\convergence_verification_program\config.py

"""
Global configuration for convergence verification program.

This module centralizes shared runtime settings like strictness,
verbosity, and numerical tolerances. It can be imported anywhere
in the codebase for consistent behavior.
"""

# === Runtime Modes ===
STRICT_MODE: bool = True
"""Promote warnings (e.g., near-zero division/log) to runtime errors."""

VERBOSE_OUTPUT: bool = True
"""Enable console printouts during validation and analysis phases."""

# === Numerical Tolerances ===
EPSILON: float = 1e-12
"""Threshold for treating values as near-zero in division/logarithm."""

# === Logging Configuration ===
ENABLE_LOGGING: bool = False
"""Enable detailed log file output."""

LOG_FILE: str = "convergence_analysis.log"
"""Default log file path."""

# === Convergence Report Float Precision ===
REPORT_FLOAT_PRECISION: int = 6
"""Number of decimal places to use in all report output (TXT, JSON, Markdown, LaTeX)."""

# === Convergence Report Format ===
REPORT_FORMAT: str = "txt"  # Options: "txt", "md", "tex", "pdf"
"""Output format for saved reports."""


def set_strict_mode(strict: bool = True) -> None:
    """
    Set the global strict mode flag.
    
    Parameters
    ----------
    strict : bool
        Whether to enable strict mode (default: True).
    """
    global STRICT_MODE
    STRICT_MODE = strict


def configure_logging(enabled: bool = False, log_file: str = "convergence_analysis.log") -> None:
    """
    Configure logging settings.
    
    Parameters
    ----------
    enabled : bool
        Whether to enable logging (default: False).
    log_file : str
        Path to log file (default: "convergence_analysis.log").
    """
    global ENABLE_LOGGING, LOG_FILE
    ENABLE_LOGGING = enabled
    LOG_FILE = log_file
