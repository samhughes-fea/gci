# src\gci\study\intra_tuple_analysis.py

from typing import List, Dict, Optional
import numpy as np

from ..mesh import MeshData, mesh_sizes
from ..three_mesh import grid_convergence_index
from ..local_intra_tuple_convergence_utils import (
    build_romberg_table,
    build_order_table,
    build_gci_and_rel_eps,
    build_level_flags,
    build_extrapolation_bounds,
    build_gci_confidence_bounds,
)

ROUND_OFF = 1e-8
"""Changes below this fraction of a window's largest result are round-off."""


def _matches_order(order: float, tol: float, expected: float) -> bool:
    """True when ``order`` is within ``tol`` of the formal order ``expected``."""
    return bool(np.isfinite(order) and abs(order - expected) <= tol)


def classify_convergence_type(
    asymptotic: bool,
    sign_flip: bool,
    order: float,
    order_tol: float,
    expected_order: Optional[float] = None,
) -> str:
    """
    Classify convergence based on asymptotic trend, oscillation, and order agreement.

    Parameters
    ----------
    asymptotic : bool
        True if every observed order of the window matches the expected order or, when no
        expected order is given, if every triple of the window has an order.
    sign_flip : bool
        True if sign change observed between solution differences.
    order : float
        Observed convergence order.
    order_tol : float
        Tolerance for deviation from the expected order.
    expected_order : float, optional
        Formal order of the scheme. Without it no result is called asymptotic: three values
        fit phi_0 + C h^p exactly, so nothing in the data can test the model.

    Returns
    -------
    str
        One of 'asymptotic', 'monotonic', 'oscillatory', or 'uncertain'. 'asymptotic' means
        that the observed order agrees with the expected one, which Celik et al. (2008) call
        a good indication of the asymptotic range; it is not a proof. 'monotonic' is monotonic
        convergence as in Stern et al. (2006), with an order that was compared with nothing.
    """
    if asymptotic and not sign_flip:
        if expected_order is None:
            return "monotonic" if np.isfinite(order) else "uncertain"
        if _matches_order(order, order_tol, expected_order):
            return "asymptotic"
    if sign_flip:
        return "oscillatory"
    return "uncertain"


def analyze_parameter(
    meshes: List[MeshData],
    parameter: str,
    tuple_size: int,
    safety_factor: float,
    asymptotic_ratio: float,
    order_tolerance: float = 0.1,
    expected_order: Optional[float] = None,
) -> List[Dict]:
    """
    Analyze convergence behavior of a given parameter using a sliding window (tuple) approach.

    This function performs **intra-tuple analysis** by sliding a window of `tuple_size` meshes
    across the mesh sequence. For each window position, it computes:
    - Richardson extrapolation (Romberg table)
    - Grid Convergence Index (GCI)
    - Observed order of convergence
    - Convergence classification (asymptotic, monotonic, oscillatory, uncertain)

    The sliding window creates overlapping tuples. For example, with tuple_size=3:
    - Window 1: meshes[0:3] → analysis
    - Window 2: meshes[1:4] → analysis
    - Window 3: meshes[2:5] → analysis
    - etc.

    Parameters
    ----------
    meshes : List[MeshData]
        Mesh data objects sorted by increasing resolution.
    parameter : str
        Parameter to analyze (e.g., velocity, pressure).
    tuple_size : int
        Size of the sliding window (number of meshes per tuple). Typically 3 for
        triplets (coarse, medium, fine).
    safety_factor : float
        Safety factor used in GCI estimation (e.g., 1.25 for ASME V&V20-2009).
    asymptotic_ratio : float
        Kept for existing callers; it no longer affects the result. A fixed limit on how far
        the GCI must fall rejects clean data whose r^-p is above it (first order at r = 2).
    order_tolerance : float, optional
        Tolerance for deviation from the expected order (default: 0.1).
    expected_order : float, optional
        Formal order of the scheme (e.g., 2.0 for a second-order scheme). If provided,
        validates observed order against it; otherwise no window is called asymptotic.

    Returns
    -------
    List[Dict]
        List of dictionaries containing convergence results per mesh tuple (window).
        Each dictionary includes:
        - mesh_tuple: List of mesh identifiers in this window
        - refinement_ratios: Refinement ratios between consecutive meshes
        - order_finest_pair: Observed order from finest mesh pair
        - order_tuple_avg: Mean of the finite observed orders, one per mesh triple
        - gci_finest_pair: GCI from finest mesh pair
        - asymptotic_table: Whether every order of a level matches the expected order; None
          where there is none to compare with (above level 1, or when none is given)
        - convergence_type: Classification (asymptotic, monotonic, oscillatory, uncertain,
          converged when the finest three results agree to round-off, diverging when no
          positive order fits them)
        - And other convergence metrics
    """
    n = tuple_size
    results: List[Dict] = []
    # On the whole sequence, so that every window measures its meshes in the same way.
    sizes = np.asarray(mesh_sizes(meshes), dtype=float)

    for start in range(len(meshes) - n + 1):
        subset = meshes[start : start + n]
        try:
            vals = np.array([m.parameters[parameter] for m in subset], dtype=float)
        except KeyError:
            missing_meshes = [m.identifier for m in subset if parameter not in m.parameters]
            results.append(
                {
                    "mesh_tuple": [m.identifier for m in subset],
                    "error": (
                        f"Parameter '{parameter}' not found in mesh(es): "
                        f"{', '.join(missing_meshes)}"
                    ),
                }
            )
            continue
        if np.any(np.isnan(vals)) or np.any(~np.isfinite(vals)):
            nan_meshes = [m.identifier for i, m in enumerate(subset) if not np.isfinite(vals[i])]
            results.append(
                {
                    "mesh_tuple": [m.identifier for m in subset],
                    "error": (
                        f"NaN or non-finite values detected for parameter '{parameter}' in "
                        f"mesh(es): {', '.join(nan_meshes)}"
                    ),
                }
            )
            continue

        h = sizes[start : start + n]
        r = h[:-1] / h[1:]
        atol = ROUND_OFF * float(np.abs(vals).max())
        R = build_romberg_table(vals, r, atol)
        p = build_order_table(R, r, atol)
        GCI, rel_eps = build_gci_and_rel_eps(R, r, safety_factor, atol)
        abs_err, rel_err = build_extrapolation_bounds(R)
        gci_lower, gci_upper = build_gci_confidence_bounds(R, GCI, safety_factor)

        monotonic_flags, signflip_flags, asymp_flags = {}, {}, {}
        for lvl in range(1, n):
            diffs = R[lvl - 1, : n - lvl] - R[lvl - 1, 1 : n - lvl + 1]
            gci_vals = GCI[lvl, : n - lvl]
            mono, sf, _ = build_level_flags(diffs, gci_vals, asymptotic_ratio, atol)
            # Only the first level shows the scheme's own order; later ones show what is left.
            asym = None
            if lvl == 1 and expected_order is not None:
                asym = not sf and all(
                    np.isinf(q) or _matches_order(q, order_tolerance, expected_order)
                    for q in p[lvl, : n - lvl]
                )
            monotonic_flags[lvl] = mono
            signflip_flags[lvl] = sf
            asymp_flags[lvl] = asym

        lvl = 1
        order_fp = p[lvl, n - lvl - 1]
        # One order per triple: pairs 0 and 1 share the first triple, so pair 0 is left out.
        triple_orders = p[lvl, 1 : n - lvl]
        finite_orders = triple_orders[np.isfinite(triple_orders)]
        order_avg = float(finite_orders.mean()) if finite_orders.size else float(order_fp)
        gci_fp = GCI[lvl, n - lvl - 1]
        gci_start = GCI[lvl, 0]
        global_gci = (
            float(gci_fp / gci_start)
            if gci_start and np.isfinite(gci_start) and np.isfinite(gci_fp)
            else None
        )

        # Classify convergence type
        finest = (
            grid_convergence_index(
                h[-3:].tolist(), vals[-3:].tolist(), safety_factor, atol=atol
            )
            if n >= 3
            else None
        )
        if finest is not None and finest.converged:
            convergence_type = "converged"
        elif finest is not None and finest.diverging:
            convergence_type = "diverging"
        else:
            convergence_type = classify_convergence_type(
                asymptotic=(
                    not np.any(np.isnan(p[1, : n - 1]))
                    if expected_order is None
                    else bool(asymp_flags[1])
                ),
                sign_flip=signflip_flags[1],
                order=order_fp,
                order_tol=order_tolerance,
                expected_order=expected_order,
            )

        # Convert arrays to lists and create dictionary structure for report
        # R_table, p_table, GCI_table: convert 2D arrays to dicts keyed by level
        R_table_dict = {}
        p_table_dict = {}
        GCI_table_dict = {}
        for level in range(n):
            R_table_dict[level] = R[level, : n - level].tolist() if n - level > 0 else []
            p_table_dict[level] = p[level, : n - level].tolist() if n - level > 0 else []
            GCI_table_dict[level] = GCI[level, : n - level].tolist() if n - level > 0 else []

        # Calculate errors from abs_extrapolation_error at level 1
        errors = abs_err[1, : n - 1].tolist() if n > 1 else []

        # Convert error arrays to dictionaries
        abs_err_dict = {}
        rel_err_dict = {}
        gci_lower_dict = {}
        gci_upper_dict = {}
        for level in range(n):
            if level < abs_err.shape[0] and n - level > 0:
                abs_err_dict[level] = abs_err[level, : n - level].tolist() if n - level > 0 else []
                rel_err_dict[level] = rel_err[level, : n - level].tolist() if n - level > 0 else []
            if level < gci_lower.shape[0] and n - level > 0:
                gci_lower_dict[level] = (
                    gci_lower[level, : n - level].tolist() if n - level > 0 else []
                )
                gci_upper_dict[level] = (
                    gci_upper[level, : n - level].tolist() if n - level > 0 else []
                )

        # Validate against expected order if provided
        order_validation = None
        if expected_order is not None and np.isfinite(order_fp):
            order_deviation = abs(order_fp - expected_order)
            order_validation = {
                "expected": expected_order,
                "observed": float(order_fp),
                "deviation": float(order_deviation),
                "tolerance": order_tolerance,
                "within_tolerance": bool(order_deviation <= order_tolerance),
            }

        results.append(
            {
                "mesh_tuple": [m.identifier for m in subset],
                "refinement_ratios": r.tolist(),
                "errors": errors,
                "R_table": R_table_dict,
                "p_table": p_table_dict,
                "GCI_table": GCI_table_dict,
                "rel_eps_table": {
                    lvl: rel_eps[lvl, : n - lvl].tolist() if n - lvl > 0 else [] for lvl in range(n)
                },
                "abs_extrapolation_error": abs_err_dict,
                "rel_extrapolation_error": rel_err_dict,
                "gci_confidence_lower": gci_lower_dict,
                "gci_confidence_upper": gci_upper_dict,
                "order_finest_pair": float(round(order_fp, 3)),
                "order_tuple_avg": float(round(order_avg, 3)),
                "gci_finest_pair": float(gci_fp),
                "global_gci_ratio": global_gci,
                "monotonic_table": monotonic_flags,
                "signflip_table": signflip_flags,
                "asymptotic_table": asymp_flags,
                "convergence_type": convergence_type,
                "order_validation": order_validation,
            }
        )

    return results
