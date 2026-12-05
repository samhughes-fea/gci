# src\convergence_verification_program\numerics.py

import numpy as np
import warnings
import logging
from typing import Union
from . import config

# Configure logger
logger = logging.getLogger(__name__)
if config.ENABLE_LOGGING:
    handler = logging.FileHandler(config.LOG_FILE)
    handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)

# Note: STRICT_MODE check is done at runtime, not module load time

def safe_division(
    numerator: Union[float, np.ndarray],
    denominator: Union[float, np.ndarray],
    eps: float = 1e-12
) -> Union[float, np.ndarray]:
    """
    Perform numerically stable division for scalars or arrays, avoiding division by near-zero denominators.

    Parameters
    ----------
    numerator : float or ndarray
        Numerator(s) of the division.
    denominator : float or ndarray
        Denominator(s) of the division.
    eps : float, optional
        Threshold below which denominators are considered near-zero (default: 1e-12).

    Returns
    -------
    float or ndarray
        Quotient(s) with `inf` where denominator is too small.

    Raises
    ------
    ValueError
        If any input is not finite.
    RuntimeWarning or RuntimeError
        Triggered for near-zero denominators depending on STRICT_MODE.
    """
    num = np.asarray(numerator, dtype=float)
    den = np.asarray(denominator, dtype=float)

    if not np.all(np.isfinite(num)) or not np.all(np.isfinite(den)):
        raise ValueError("Inputs to safe_division must be finite.")

    small = np.abs(den) < eps
    if np.any(small):
        msg = f"Division by near-zero detected: denominator abs<{eps}"
        if config.ENABLE_LOGGING:
            logger.warning(msg)
        if config.STRICT_MODE:
            raise RuntimeError(msg)
        warnings.warn(msg, RuntimeWarning)

    result = np.empty_like(num, dtype=float)
    mask = ~small
    result[mask] = num[mask] / den[mask]
    result[small] = np.sign(num[small]) * np.inf

    return result.item() if result.shape == () else result

def safe_log(
    value: Union[float, np.ndarray],
    eps: float = 1e-12
) -> Union[float, np.ndarray]:
    """
    Compute natural logarithm of input(s), flooring values below `eps` to prevent log(0).

    Parameters
    ----------
    value : float or ndarray
        Input value(s) to compute the natural logarithm of.
    eps : float, optional
        Minimum allowable argument for log computation (default: 1e-12).

    Returns
    -------
    float or ndarray
        log(max(value, eps)) for stability.

    Raises
    ------
    ValueError
        If any input is non-positive or non-finite.
    RuntimeWarning or RuntimeError
        If flooring occurs, depending on STRICT_MODE.
    """
    v = np.asarray(value, dtype=float)
    if not np.all(np.isfinite(v)):
        raise ValueError("Inputs to safe_log must be finite.")
    if np.any(v <= 0):
        raise ValueError("Inputs to safe_log must be positive.")

    floor_mask = v < eps
    if np.any(floor_mask):
        msg = f"Values below eps={eps} floored for log stability."
        if config.ENABLE_LOGGING:
            logger.warning(msg)
        if config.STRICT_MODE:
            raise RuntimeError(msg)
        warnings.warn(msg, RuntimeWarning)
    v_clipped = np.where(floor_mask, eps, v)
    result = np.log(v_clipped)
    return result.item() if result.shape == () else result

def calculate_refinement_ratio(
    coarse_nodes: Union[int, float, np.ndarray],
    fine_nodes: Union[int, float, np.ndarray],
    dim: int
) -> Union[float, np.ndarray]:
    """
    Compute the mesh refinement ratio (fine / coarse)^(1/dim).

    Parameters
    ----------
    coarse_nodes : int, float, or ndarray
        Node counts for the coarser mesh level.
    fine_nodes : int, float, or ndarray
        Node counts for the finer mesh level.
    dim : int
        Spatial dimension (1, 2, or 3).

    Returns
    -------
    float or ndarray
        Refinement ratio(s) for each mesh pair.

    Raises
    ------
    ValueError
        If node counts are non-positive or dimension is invalid.
    """
    c = np.asarray(coarse_nodes, dtype=float)
    f = np.asarray(fine_nodes, dtype=float)
    if np.any(c <= 0) or np.any(f <= 0):
        raise ValueError("Node counts must be strictly positive.")
    if dim < 1:
        raise ValueError("Spatial dimension must be at least 1.")

    ratio = (f / c) ** (1.0 / dim)
    return ratio.item() if ratio.shape == () else ratio

def compute_apparent_order(
    phi_coarse: float,
    phi_medium: float,
    phi_fine: float,
    r_coarse: float,
    r_fine: float,
    eps: float = 1e-12,
    tol: float = 1e-10,
    max_iter: int = 500,
) -> float:
    """
    Apparent order of convergence from three solutions (Celik et al. 2008, Eq. 3).

    Solves

        p = |ln|e32/e21| + q(p)| / ln(r21),
        q(p) = ln((r21^p - s) / (r32^p - s)),  s = sign(e32/e21),

    by fixed-point iteration, where e21 = phi_medium - phi_fine and
    e32 = phi_coarse - phi_medium. Non-constant refinement ratios and
    oscillatory convergence (s = -1) are handled as in the reference.

    Parameters
    ----------
    phi_coarse, phi_medium, phi_fine : float
        Solutions on the coarse, medium and fine meshes (phi_3, phi_2, phi_1).
    r_coarse : float
        Refinement ratio between the coarse and medium meshes (r32 > 1).
    r_fine : float
        Refinement ratio between the medium and fine meshes (r21 > 1).
    eps : float, optional
        Changes smaller than this are treated as zero (default: 1e-12).
    tol, max_iter : optional
        Convergence tolerance and iteration limit of the fixed-point solve.

    Returns
    -------
    float
        Apparent order p, or NaN if it cannot be determined (zero change
        between meshes, ratios not above 1, or the iteration does not converge).

    References
    ----------
    Celik, I. B., Ghia, U., Roache, P. J. and Freitas, C. J. (2008).
    Procedure for estimation and reporting of uncertainty due to discretization
    in CFD applications. J. Fluids Eng. 130(7), 078001.
    """
    values = (phi_coarse, phi_medium, phi_fine, r_coarse, r_fine)
    if not all(np.isfinite(v) for v in values):
        return np.nan
    if r_coarse <= 1.0 or r_fine <= 1.0:
        return np.nan
    e21 = phi_medium - phi_fine
    e32 = phi_coarse - phi_medium
    if abs(e21) < eps or abs(e32) < eps:
        return np.nan
    ratio = e32 / e21
    s = 1.0 if ratio > 0 else -1.0
    log_ratio = np.log(abs(ratio))
    ln_r21 = np.log(r_fine)
    p = abs(log_ratio) / ln_r21
    for _ in range(max_iter):
        num = r_fine**p - s
        den = r_coarse**p - s
        if num <= 0 or den <= 0:
            return np.nan
        p_new = abs(log_ratio + np.log(num / den)) / ln_r21
        if abs(p_new - p) < tol:
            return float(p_new)
        p = p_new
    return np.nan


def compute_asymptotic_range_ratio(
    phi_coarse: float,
    phi_medium: float,
    phi_fine: float,
    r_coarse: float,
    r_fine: float,
    p: float,
) -> float:
    """
    Asymptotic-range check GCI_32 / (r21^p * GCI_21) (Roache 1998).

    The safety factor cancels. A value close to 1 indicates the three
    solutions are in the asymptotic range of convergence.

    Returns
    -------
    float
        The ratio, or NaN if it cannot be evaluated.
    """
    if not np.isfinite(p) or p <= 0:
        return np.nan
    if phi_medium == 0 or phi_fine == 0:
        return np.nan
    e32 = abs((phi_coarse - phi_medium) / phi_medium)
    e21 = abs((phi_medium - phi_fine) / phi_fine)
    gci32 = e32 / (r_coarse**p - 1)
    gci21 = e21 / (r_fine**p - 1)
    if gci21 == 0:
        return np.nan
    return float(gci32 / (r_fine**p * gci21))


def compute_relative_difference(a: float, b: float, eps: float = 1e-12) -> float:
    """
    Compute the relative difference |a - b| / |b| with division safety.

    Parameters
    ----------
    a : float
        First value.
    b : float
        Second value (typically the reference).
    eps : float, optional
        Stability threshold (default: 1e-12).

    Returns
    -------
    float
        Relative difference.
    """
    return safe_division(abs(a - b), abs(b), eps)

def compute_absolute_difference(a: float, b: float) -> float:
    """
    Compute the absolute difference |a - b|.

    Parameters
    ----------
    a : float
        First value.
    b : float
        Second value.

    Returns
    -------
    float
        Absolute difference.
    """
    return abs(a - b)

def compute_gci(safety_factor: float, rel_error: float, r: float, p: float) -> float:
    """
    Compute the Grid Convergence Index (GCI) for a given refinement step.

    Parameters
    ----------
    safety_factor : float
        User-defined safety multiplier (e.g. 1.25 or 3.0).
    rel_error : float
        Relative error between coarse and fine mesh levels.
    r : float
        Refinement ratio between the meshes.
    p : float
        Observed order of convergence.

    Returns
    -------
    float
        GCI as a percentage, or NaN if denominator is invalid.
    """
    if not np.isfinite(p) or not np.isfinite(r):
        return np.nan
    denom = r ** p - 1
    if denom == 0:
        return np.nan
    return safety_factor * rel_error / denom * 100