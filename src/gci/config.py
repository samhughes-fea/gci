# src\gci\config.py

"""
Global configuration for gci.

This module centralizes shared runtime settings like strictness,
verbosity, and numerical tolerances. It can be imported anywhere
in the codebase for consistent behavior.
"""

import logging
from typing import Optional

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

_log_handler: Optional[logging.Handler] = None
"""The handler ``configure_logging`` added to the package logger, if any."""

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
    Start or stop writing the package's log messages to a file.

    Each call replaces the file of the call before it.

    Parameters
    ----------
    enabled : bool
        Whether to enable logging (default: False).
    log_file : str
        Path to log file (default: "convergence_analysis.log").
    """
    global ENABLE_LOGGING, LOG_FILE, _log_handler
    package_logger = logging.getLogger(__package__)
    handler = logging.FileHandler(log_file, encoding="utf-8") if enabled else None
    if _log_handler is not None:
        package_logger.removeHandler(_log_handler)
        _log_handler.close()
        package_logger.setLevel(logging.NOTSET)
    if handler is not None:
        handler.setFormatter(
            logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        )
        package_logger.addHandler(handler)
        package_logger.setLevel(logging.DEBUG)
    _log_handler = handler
    ENABLE_LOGGING = enabled
    LOG_FILE = log_file
