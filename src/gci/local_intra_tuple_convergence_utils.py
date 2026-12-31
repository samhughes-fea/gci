# src\gci\local_intra_tuple_convergence_utils.py

import numpy as np
from typing import Union, Tuple

from .numerics import (
    safe_division,
    compute_absolute_difference,
    compute_gci,
)
from .three_mesh import grid_convergence_index


def _relative_difference(a: float, b: float) -> float:
    """|a - b| / |b| at any magnitude: 0 when equal, inf when only ``b`` is zero."""
    if a == b:
        return 0.0
    return abs(a - b) / abs(b) if b != 0.0 else float("inf")


def pair_orders(row: np.ndarray, ratios: np.ndarray, atol: float = 0.0) -> np.ndarray:
    """Observed order for each consecutive pair of a coarse-to-fine sequence of results.

    The order of convergence needs three results (Celik et al. 2008): pair ``i`` (results
    ``i`` and ``i + 1``) takes the order of the triple that ends at it, ``(i - 1, i, i + 1)``,
    or for the first pair the triple ``(0, 1, 2)``. ``ratios[i]`` is the refinement ratio
    h_i / h_{i+1} (> 1) between results ``i`` and ``i + 1``. Fewer than three finite results
    give nan everywhere, and so does a triple that does not converge. A triple whose
    differences are round-off (within ``atol``, or the default tolerance of
    ``grid_convergence_index``) has converged and gives inf.
    """
    v = np.asarray(row, dtype=float)
    m = v.shape[0]
    out = np.full(max(m - 1, 0), np.nan)
    if m < 3:
        return out
    for i in range(m - 1):
        j = i - 1 if i >= 1 else 0
        c, md, f = v[j], v[j + 1], v[j + 2]
        if not (np.isfinite(c) and np.isfinite(md) and np.isfinite(f)):
            continue
        r21, r32 = float(ratios[j + 1]), float(ratios[j])
        if not (r21 > 1.0 and r32 > 1.0):
            continue
        out[i] = grid_convergence_index([1.0, r21, r21 * r32], [f, md, c], atol=atol).order
    return out


def _level_ratios(R: np.ndarray, k: int, count: int) -> np.ndarray:
    """Ratios between consecutive entries of row ``k - 1`` of the Richardson table.

    Entry ``i`` of row ``k - 1`` is an estimate on mesh ``i + k - 1`` (its finest), so the
    pair ``(i, i + 1)`` is refined by ``R[i + k - 1]``.
    """
    return np.asarray([R[i + k - 1] for i in range(count)], dtype=float)


def build_refinement_ratios(node_counts: Union[np.ndarray, list], dim: int) -> np.ndarray:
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
    ratios: np.ndarray = (nc[1:] / nc[:-1]) ** (1.0 / dim)
    return ratios


def build_romberg_table(
    values: Union[np.ndarray, list], R: np.ndarray, atol: float = 0.0
) -> np.ndarray:
    """
    Construct a full Richardson extrapolation (Romberg) table.

    Parameters
    ----------
    values : array-like of float
        Discrete numerical solutions across mesh levels.
    R : np.ndarray
        Refinement ratios (length N-1 for N mesh levels).

    Returns
    -------
    np.ndarray
        Richardson extrapolation table of shape (N, N), where
        E[k, i] is the extrapolated solution at level `k` and index `i`.

    Notes
    -----
    Extrapolation uses:
        E[k, i] = E[k-1, i+1] + (E[k-1, i+1] - E[k-1, i]) / (r^p - 1),
    where `p` is the observed order of the triple ending at the pair (``pair_orders``).
    """
    v = np.asarray(values, dtype=float)
    n = v.shape[0]
    E = np.full((n, n), np.nan, dtype=float)
    E[0, :n] = v

    for k in range(1, n):
        ratios = _level_ratios(R, k, n - k)
        orders = pair_orders(E[k - 1, : n - k + 1], ratios, atol)
        for i in range(n - k):
            Ei = E[k - 1, i]
            Ej = E[k - 1, i + 1]
            r, p = ratios[i], orders[i]
            if np.isinf(p):  # converged
                E[k, i] = Ej
                continue
            denom = r**p - 1 if np.isfinite(p) else 0
            E[k, i] = Ej + (Ej - Ei) / denom if denom != 0 else np.nan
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
        Relative errors: |(E[k,i] - E[k-1,i+1]) / E[k,i]| (Celik et al. 2008, eq. 6).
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
                rel_err[k, i] = _relative_difference(Ekm1_ip1, Ek_i)

    return abs_err, rel_err


def build_gci_confidence_bounds(
    E: np.ndarray, GCI: np.ndarray, safety_factor: float = 1.25
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Construct the GCI band on the finer value of each pair, as ``GCIResult.band`` does.

    Parameters
    ----------
    E : np.ndarray
        Richardson table (N x N).
    GCI : np.ndarray
        Grid Convergence Index values in percent (N x N).
    safety_factor : float
        Used only where the finer value is zero, and so the relative GCI infinite: the
        half-width is then taken as Fs |E[k,i] - E[k-1,i+1]|, which it equals elsewhere.

    Returns
    -------
    lower : np.ndarray
        Lower bound: E[k-1,i+1] - |E[k-1,i+1]| GCI[k,i] / 100.
    upper : np.ndarray
        Upper bound: E[k-1,i+1] + |E[k-1,i+1]| GCI[k,i] / 100.
    """
    n = E.shape[0]
    lower = np.full_like(E, np.nan)
    upper = np.full_like(E, np.nan)
    for k in range(1, n):
        for i in range(n - k):
            fine = E[k - 1, i + 1]
            if fine != 0.0:
                half_width = abs(fine) * GCI[k, i] / 100.0
            else:
                half_width = safety_factor * abs(E[k, i])
            lower[k, i] = fine - half_width
            upper[k, i] = fine + half_width
    return lower, upper


def build_order_table(E: np.ndarray, R: np.ndarray, atol: float = 0.0) -> np.ndarray:
    """
    Build observed order-of-accuracy table from Richardson extrapolation data.

    Parameters
    ----------
    E : np.ndarray
        Richardson table.
    R : np.ndarray
        Local refinement ratios.

    Returns
    -------
    P : np.ndarray
        Table of observed orders of convergence.
    """
    n = E.shape[0]
    P = np.full_like(E, np.nan)

    for k in range(1, n):
        P[k, : n - k] = pair_orders(E[k - 1, : n - k + 1], _level_ratios(R, k, n - k), atol)
    return P


def build_gci_and_rel_eps(
    E: np.ndarray, R: np.ndarray, safety_factor: float, atol: float = 0.0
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
        Relative error table.
    """
    n = E.shape[0]
    GCI = np.full_like(E, np.nan)
    Rel = np.full_like(E, np.nan)

    for k in range(1, n):
        ratios = _level_ratios(R, k, n - k)
        orders = pair_orders(E[k - 1, : n - k + 1], ratios, atol)
        for i in range(n - k):
            Ei = E[k - 1, i]
            Ej = E[k - 1, i + 1]
            if not (np.isfinite(Ei) and np.isfinite(Ej)):
                continue
            rel = _relative_difference(Ei, Ej)
            Rel[k, i] = rel
            if np.isinf(orders[i]):  # converged
                GCI[k, i] = 0.0
                continue
            GCI[k, i] = (
                compute_gci(safety_factor, rel, ratios[i], orders[i])
                if np.isfinite(orders[i])
                else np.nan
            )
    return GCI, Rel


def build_gci_ratio_table(GCI: np.ndarray) -> np.ndarray:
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
            if np.isfinite(GCI[k, i]) and np.isfinite(GCI[k, i + 1]):
                GCI_ratio[k, i] = safe_division(GCI[k, i + 1], GCI[k, i])
    return GCI_ratio


def build_level_flags(
    diffs: np.ndarray, gci_vals: np.ndarray, asymptotic_ratio: float, atol: float = 0.0
) -> Tuple[bool, bool, bool]:
    """
    Determine flags indicating convergence quality across levels.

    Parameters
    ----------
    diffs : np.ndarray
        Differences E[k-1,i] - E[k-1,i+1].
    gci_vals : np.ndarray
        GCI values for level k.
    asymptotic_ratio : float
        Tolerance threshold to assert asymptotic behavior.
    atol : float
        Differences up to this size are round-off and have no sign.

    Returns
    -------
    monotonic : bool
        True if all differences share the same sign, and none is round-off.
    sign_flip : bool
        True if there is any sign change between adjacent differences that are not round-off.
    asymptotic : bool
        True if GCI drops by a factor greater than asymptotic_ratio.
    """
    monotonic = bool(np.all(diffs > atol) or np.all(diffs < -atol))
    signs = np.sign(diffs[np.abs(diffs) > atol])
    sign_flip = bool(np.any(signs[:-1] != signs[1:]))
    asymptotic = bool(
        np.all(gci_vals[1:] < asymptotic_ratio * gci_vals[:-1]) if len(gci_vals) > 1 else False
    )
    return monotonic, sign_flip, asymptotic
