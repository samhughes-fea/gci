# src\convergence_verification_program\local_intra_tuple_convergence_utils.py

import numpy as np
from typing import Union, Tuple

from .numerics import (
    safe_division,
    safe_log,
    calculate_refinement_ratio,
    compute_apparent_order,
    compute_asymptotic_range_ratio,
    compute_relative_difference,
    compute_absolute_difference,
    compute_gci
)
from .standards import StandardParameters

def build_refinement_ratios(
    node_counts: Union[np.ndarray, list],
    dim: int
) -> np.ndarray:
    """
    Construct a vector of refinement ratios between successive mesh resolutions.

    Parameters
    ----------
    node_counts : array-like of float
        Sequence of node counts for each mesh level (ascending in resolution).
    dim : int
        Spatial dimension of the mesh (1, 2, or 3).

    Returns
    -------
    np.ndarray
        Vector of refinement ratios (fine / coarse)^(1/dim).

    Raises
    ------
    ValueError
        If any node count is non-positive or dimension is invalid.
    """
    nc = np.asarray(node_counts, dtype=float)
    if np.any(nc <= 0):
        raise ValueError("All node counts must be positive.")
    if dim < 1:
        raise ValueError("Dimension must be at least 1.")
    return (nc[1:] / nc[:-1]) ** (1.0 / dim)

def _triplet_for_pair(i: int, m: int) -> int:
    """
    Index of the three-mesh triplet whose apparent order is used for pair i.

    A row of m values has m-1 pairs (i, i+1) and m-2 triplets (j, j+1, j+2).
    Pair i is taken as the finer pair of triplet i-1, so the finest pair uses
    the finest triplet as in Celik et al.; pair 0 uses triplet 0.
    """
    return min(max(i - 1, 0), m - 3)


def build_row_orders(
    row: Union[np.ndarray, list],
    R: np.ndarray
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Apparent orders for one row of the Richardson table.

    Parameters
    ----------
    row : array-like of float
        m solutions ordered coarse to fine.
    R : np.ndarray
        Refinement ratios; R[i] is the ratio between entries i and i+1.

    Returns
    -------
    triplet_p : np.ndarray
        Apparent order of each triplet (length m-2; empty if m < 3).
    pair_p : np.ndarray
        Order assigned to each pair (length m-1), NaN if m < 3.
    """
    v = np.asarray(row, dtype=float)
    m = v.shape[0]
    triplet_p = np.array([
        compute_apparent_order(v[j], v[j + 1], v[j + 2], R[j], R[j + 1])
        for j in range(m - 2)
    ], dtype=float)
    if m < 3:
        return triplet_p, np.full(max(m - 1, 0), np.nan)
    pair_p = np.array([triplet_p[_triplet_for_pair(i, m)] for i in range(m - 1)])
    return triplet_p, pair_p


def build_romberg_table(
    values: Union[np.ndarray, list],
    R: np.ndarray
) -> np.ndarray:
    """
    Construct a Richardson extrapolation (Romberg) table.

    Parameters
    ----------
    values : array-like of float
        Discrete numerical solutions across mesh levels, coarse to fine.
    R : np.ndarray
        Refinement ratios (length N-1 for N mesh levels).

    Returns
    -------
    np.ndarray
        Richardson extrapolation table of shape (N, N), where E[k, i] is the
        extrapolated value at level k from entries i and i+1 of level k-1.

    Notes
    -----
    Extrapolation uses (Celik et al. 2008, Eq. 4)

        E[k, i] = E[k-1, i+1] + (E[k-1, i+1] - E[k-1, i]) / (r^p - 1),

    where p is the apparent order from three consecutive entries of level k-1
    (see `build_row_orders`). A level needs at least three entries in the
    level below, so with three meshes only level 1 is filled.
    """
    v = np.asarray(values, dtype=float)
    n = v.shape[0]
    E = np.full((n, n), np.nan, dtype=float)
    E[0, :n] = v

    for k in range(1, n):
        row = E[k - 1, :n - k + 1]
        _, pair_p = build_row_orders(row, R)
        for i in range(n - k):
            p = pair_p[i]
            denom = R[i]**p - 1 if np.isfinite(p) else 0
            E[k, i] = row[i + 1] + (row[i + 1] - row[i]) / denom if denom != 0 else np.nan
    return E


def build_extrapolation_bounds(E: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """
    Compute absolute and relative extrapolation error bounds from Richardson table.

    Parameters
    ----------
    E : np.ndarray
        Richardson extrapolation table (N x N).

    Returns
    -------
    abs_err : np.ndarray
        Absolute errors: |E[k,i] - E[k-1,i+1]|.
    rel_err : np.ndarray
        Relative errors: |(E[k,i] - E[k-1,i+1]) / E[k,i]|.
    """
    n = E.shape[0]
    abs_err = np.full_like(E, np.nan)
    rel_err = np.full_like(E, np.nan)

    for k in range(1, n):
        for i in range(n - k):
            Ek_i = E[k, i]
            Ekm1_ip1 = E[k - 1, i + 1]
            if np.isfinite(Ek_i) and np.isfinite(Ekm1_ip1):
                abs_err[k, i] = compute_absolute_difference(Ek_i, Ekm1_ip1)
                rel_err[k, i] = compute_relative_difference(Ek_i, Ekm1_ip1)

    return abs_err, rel_err

def build_gci_confidence_bounds(
    E: np.ndarray,
    GCI: np.ndarray
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Construct symmetric confidence intervals from GCI values.

    Parameters
    ----------
    E : np.ndarray
        Richardson table (N x N).
    GCI : np.ndarray
        Grid Convergence Index values in percent (N x N).

    Returns
    -------
    lower : np.ndarray
        Lower bound: E * (1 - GCI/100).
    upper : np.ndarray
        Upper bound: E * (1 + GCI/100).
    """
    lower = E * (1 - GCI / 100.0)
    upper = E * (1 + GCI / 100.0)
    return lower, upper

def build_order_table(
    E: np.ndarray,
    R: np.ndarray
) -> np.ndarray:
    """
    Build the apparent-order table from Richardson extrapolation data.

    Parameters
    ----------
    E : np.ndarray
        Richardson table.
    R : np.ndarray
        Local refinement ratios.

    Returns
    -------
    P : np.ndarray
        P[k, i] is the apparent order used to extrapolate pair (i, i+1) of
        level k-1 (Celik et al. 2008, Eq. 3).
    """
    n = E.shape[0]
    P = np.full_like(E, np.nan)

    for k in range(1, n):
        _, pair_p = build_row_orders(E[k - 1, :n - k + 1], R)
        P[k, :n - k] = pair_p
    return P


def build_gci_and_rel_eps(
    E: np.ndarray,
    R: np.ndarray,
    safety_factor: float
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Compute Grid Convergence Index (GCI) and relative error values from Richardson table.

    Parameters
    ----------
    E : np.ndarray
        Richardson table.
    R : np.ndarray
        Refinement ratios.
    safety_factor : float
        GCI safety multiplier (e.g., 1.25 or 3.0).

    Returns
    -------
    GCI : np.ndarray
        GCI table (% values).
    Rel : np.ndarray
        Relative error table, |E[k-1,i] - E[k-1,i+1]| / |E[k-1,i+1]|.

    Notes
    -----
    GCI = Fs * e_a / (r^p - 1) * 100 with e_a relative to the finer entry,
    as in Celik et al. (2008), Eq. 7.
    """
    n = E.shape[0]
    GCI = np.full_like(E, np.nan)
    Rel = np.full_like(E, np.nan)

    for k in range(1, n):
        _, pair_p = build_row_orders(E[k - 1, :n - k + 1], R)
        for i in range(n - k):
            Ei = E[k-1, i]
            Ej = E[k-1, i+1]
            if not (np.isfinite(Ei) and np.isfinite(Ej)):
                continue
            rel = compute_relative_difference(Ei, Ej)
            Rel[k, i] = rel
            GCI[k, i] = compute_gci(safety_factor, rel, R[i], pair_p[i])
    return GCI, Rel

def build_gci_ratio_table(
    GCI: np.ndarray
) -> np.ndarray:
    """
    Compute the GCI ratio between successive entries in each level.

    Parameters
    ----------
    GCI : np.ndarray
        GCI table (N x N).

    Returns
    -------
    GCI_ratio : np.ndarray
        Table of GCI[k, i+1] / GCI[k, i] values.
    """
    n = GCI.shape[0]
    GCI_ratio = np.full_like(GCI, np.nan)
    for k in range(1, n):
        for i in range(n - k - 1):
            if np.isfinite(GCI[k, i]) and np.isfinite(GCI[k, i+1]):
                GCI_ratio[k, i] = safe_division(GCI[k, i+1], GCI[k, i])
    return GCI_ratio

def build_asymptotic_ratios(
    row: Union[np.ndarray, list],
    R: np.ndarray
) -> np.ndarray:
    """
    Asymptotic-range ratio GCI_32 / (r21^p GCI_21) for each triplet of a row.

    Parameters
    ----------
    row : array-like of float
        m solutions ordered coarse to fine.
    R : np.ndarray
        Refinement ratios.

    Returns
    -------
    np.ndarray
        One ratio per triplet (length m-2). Values close to 1 indicate the
        asymptotic range.
    """
    v = np.asarray(row, dtype=float)
    triplet_p, _ = build_row_orders(v, R)
    return np.array([
        compute_asymptotic_range_ratio(v[j], v[j + 1], v[j + 2], R[j], R[j + 1], triplet_p[j])
        for j in range(v.shape[0] - 2)
    ], dtype=float)


def build_level_flags(
    diffs: np.ndarray,
    asymptotic_ratios: np.ndarray,
    asymptotic_tolerance: float
) -> Tuple[bool, bool, bool]:
    """
    Determine flags indicating convergence quality at one level.

    Parameters
    ----------
    diffs : np.ndarray
        Differences E[k-1,i] - E[k-1,i+1].
    asymptotic_ratios : np.ndarray
        GCI_32 / (r21^p GCI_21) for each triplet at this level
        (see `build_asymptotic_ratios`).
    asymptotic_tolerance : float
        Allowed deviation of the ratio from 1 (the standard's
        ``asymptotic_ratio``; 0.3 accepts ratios between 0.7 and 1.3).

    Returns
    -------
    monotonic : bool
        True if all differences share the same sign.
    sign_flip : bool
        True if there is any sign change between adjacent differences.
    asymptotic : bool
        True if every triplet ratio is within the tolerance of 1. False if
        there is no triplet or any ratio cannot be evaluated.
    """
    monotonic = bool(np.all(diffs > 0) or np.all(diffs < 0))
    sign_flip = bool(np.any(np.sign(diffs[:-1]) != np.sign(diffs[1:])))
    ratios = np.asarray(asymptotic_ratios, dtype=float)
    asymptotic = bool(
        ratios.size > 0
        and np.all(np.isfinite(ratios))
        and np.all(np.abs(ratios - 1.0) <= asymptotic_tolerance)
    )
    return monotonic, sign_flip, asymptotic
