# src\convergence_verification_program\study\intra_tuple_analysis.py

from typing import List, Dict, Optional
import numpy as np

from ..mesh import MeshData
from ..numerics import safe_division
from ..local_intra_tuple_convergence_utils import (
    build_refinement_ratios,
    build_romberg_table,
    build_order_table,
    build_gci_and_rel_eps,
    build_level_flags,
    build_gci_ratio_table,
    build_extrapolation_bounds,
    build_gci_confidence_bounds,
    build_asymptotic_ratios,
)

def classify_convergence_type(
    asymptotic: bool,
    sign_flip: bool,
    order: float,
    order_tol: float,
    expected_order: Optional[float] = None
) -> str:
    """
    Classify convergence from the asymptotic-range check, oscillation and order.

    Parameters
    ----------
    asymptotic : bool
        True if the asymptotic-range ratio GCI_32 / (r21^p GCI_21) is close to 1.
    sign_flip : bool
        True if the solution differences change sign (oscillatory convergence).
    order : float
        Observed (apparent) order of convergence.
    order_tol : float
        Allowed deviation of the observed order from `expected_order`.
    expected_order : float, optional
        Formal order of the scheme. If given, the observed order must also be
        within `order_tol` of it for the result to count as asymptotic.

    Returns
    -------
    str
        One of 'asymptotic', 'oscillatory', or 'uncertain'.
    """
    if sign_flip:
        return "oscillatory"
    if not asymptotic or not np.isfinite(order):
        return "uncertain"
    if expected_order is not None and abs(order - expected_order) > order_tol:
        return "uncertain"
    return "asymptotic"

def analyze_parameter(
    meshes: List[MeshData],
    parameter: str,
    tuple_size: int,
    safety_factor: float,
    asymptotic_ratio: float,
    order_tolerance: float = 0.1,
    expected_order: Optional[float] = None
) -> List[Dict]:
    """
    Analyze convergence behavior of a given parameter using a sliding window (tuple) approach.

    This function performs **intra-tuple analysis** by sliding a window of `tuple_size` meshes
    across the mesh sequence. For each window position, it computes:
    - Richardson extrapolation (Romberg table)
    - Grid Convergence Index (GCI)
    - Observed order of convergence
    - Convergence classification (asymptotic, oscillatory, uncertain)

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
        Allowed deviation from 1 of the asymptotic-range ratio
        GCI_32 / (r21^p GCI_21) (e.g., 0.3 for ASME accepts 0.7 to 1.3).
    order_tolerance : float, optional
        Tolerance for deviation from nearest integer order (default: 0.1).
    expected_order : float, optional
        Expected order of convergence (e.g., 2.0 for second-order scheme).
        If provided, validates observed order against expected.

    Returns
    -------
    List[Dict]
        List of dictionaries containing convergence results per mesh tuple (window).
        Each dictionary includes:
        - mesh_tuple: List of mesh identifiers in this window
        - refinement_ratios: Refinement ratios between consecutive meshes
        - order_finest_pair: Observed order from finest mesh pair
        - gci_finest_pair: GCI from finest mesh pair
        - convergence_type: Classification (asymptotic, oscillatory, uncertain)
        - And other convergence metrics
    """
    n = tuple_size
    results: List[Dict] = []

    for start in range(len(meshes) - n + 1):
        subset = meshes[start:start + n]
        try:
            vals = np.array([m.parameters[parameter] for m in subset], dtype=float)
        except KeyError as e:
            missing_meshes = [m.identifier for m in subset if parameter not in m.parameters]
            results.append({
                "mesh_tuple": [m.identifier for m in subset],
                "error": f"Parameter '{parameter}' not found in mesh(es): {', '.join(missing_meshes)}"
            })
            continue
        if np.any(np.isnan(vals)) or np.any(~np.isfinite(vals)):
            nan_meshes = [m.identifier for i, m in enumerate(subset) if not np.isfinite(vals[i])]
            results.append({
                "mesh_tuple": [m.identifier for m in subset],
                "error": f"NaN or non-finite values detected for parameter '{parameter}' in mesh(es): {', '.join(nan_meshes)}"
            })
            continue

        r = build_refinement_ratios([m.node_count for m in subset], subset[0].dim)
        R = build_romberg_table(vals, r)
        p = build_order_table(R, r)
        GCI, rel_eps = build_gci_and_rel_eps(R, r, safety_factor)
        GCI_ratio = build_gci_ratio_table(GCI)
        abs_err, rel_err = build_extrapolation_bounds(R)
        gci_lower, gci_upper = build_gci_confidence_bounds(R, GCI)

        monotonic_flags, signflip_flags, asymp_flags, asymp_ratios = {}, {}, {}, {}
        overall_asymptotic = False
        overall_signflip = False
        for lvl in range(1, n):
            diffs = R[lvl-1, :n-lvl] - R[lvl-1, 1:n-lvl+1]
            ratios = build_asymptotic_ratios(R[lvl-1, :n-lvl+1], r)
            mono, sf, asym = build_level_flags(diffs, ratios, asymptotic_ratio)
            asymp_ratios[lvl] = ratios.tolist()
            monotonic_flags[lvl] = mono
            signflip_flags[lvl] = sf
            asymp_flags[lvl] = asym
            # Aggregate flags for overall classification
            # Level 1 (the raw solutions) decides the classification
            if lvl == 1:
                overall_asymptotic = asym
                overall_signflip = sf

        lvl = 1
        order_fp = p[lvl, n-lvl-1]
        orders = p[lvl, :n-lvl]
        order_avg = float(np.mean(orders[np.isfinite(orders)])) if np.any(np.isfinite(orders)) else float('nan')
        gci_fp = GCI[lvl, n-lvl-1]
        gci_start = GCI[lvl, 0]
        global_gci = float(safe_division(gci_fp, gci_start)) if gci_start and np.isfinite(gci_start) else None
        
        # Classify convergence type
        convergence_type = classify_convergence_type(
            asymptotic=overall_asymptotic,
            sign_flip=overall_signflip,
            order=order_fp,
            order_tol=order_tolerance,
            expected_order=expected_order
        )

        # Richardson-extrapolated value and its error for the finest pair
        phi_fine = R[0, n-1]
        phi_ext = R[lvl, n-lvl-1]
        e_ext = (
            abs((phi_ext - phi_fine) / phi_ext)
            if np.isfinite(phi_ext) and phi_ext != 0 else float('nan')
        )

        # Convert arrays to lists and create dictionary structure for report
        # R_table, p_table, GCI_table: convert 2D arrays to dicts keyed by level
        R_table_dict = {}
        p_table_dict = {}
        GCI_table_dict = {}
        for level in range(n):
            R_table_dict[level] = R[level, :n-level].tolist() if n-level > 0 else []
            p_table_dict[level] = p[level, :n-level].tolist() if n-level > 0 else []
            GCI_table_dict[level] = GCI[level, :n-level].tolist() if n-level > 0 else []

        # Calculate errors from abs_extrapolation_error at level 1
        errors = abs_err[1, :n-1].tolist() if n > 1 else []

        # Convert error arrays to dictionaries
        abs_err_dict = {}
        rel_err_dict = {}
        gci_lower_dict = {}
        gci_upper_dict = {}
        for level in range(n):
            if level < abs_err.shape[0] and n - level > 0:
                abs_err_dict[level] = abs_err[level, :n-level].tolist() if n - level > 0 else []
                rel_err_dict[level] = rel_err[level, :n-level].tolist() if n - level > 0 else []
            if level < gci_lower.shape[0] and n - level > 0:
                gci_lower_dict[level] = gci_lower[level, :n-level].tolist() if n - level > 0 else []
                gci_upper_dict[level] = gci_upper[level, :n-level].tolist() if n - level > 0 else []

        # Validate against expected order if provided
        order_validation = None
        if expected_order is not None and np.isfinite(order_fp):
            order_deviation = abs(order_fp - expected_order)
            order_validation = {
                "expected": expected_order,
                "observed": float(order_fp),
                "deviation": float(order_deviation),
                "within_tolerance": order_deviation <= order_tolerance
            }

        results.append({
            "mesh_tuple": [m.identifier for m in subset],
            "refinement_ratios": r.tolist(),
            "errors": errors,
            "R_table": R_table_dict,
            "p_table": p_table_dict,
            "GCI_table": GCI_table_dict,
            "rel_eps_table": {lvl: rel_eps[lvl, :n-lvl].tolist() if n-lvl > 0 else [] for lvl in range(n)},
            "abs_extrapolation_error": abs_err_dict,
            "rel_extrapolation_error": rel_err_dict,
            "gci_confidence_lower": gci_lower_dict,
            "gci_confidence_upper": gci_upper_dict,
            "order_finest_pair": float(round(order_fp, 3)) if np.isfinite(order_fp) else float('nan'),
            "order_tuple_avg": float(round(order_avg, 3)) if np.isfinite(order_avg) else float('nan'),
            "gci_finest_pair": float(round(gci_fp, 3)) if np.isfinite(gci_fp) else float('nan'),
            "global_gci_ratio": global_gci,
            "monotonic_table": monotonic_flags,
            "signflip_table": signflip_flags,
            "asymptotic_table": asymp_flags,
            "asymptotic_ratio_table": asymp_ratios,
            "extrapolated_value": float(phi_ext) if np.isfinite(phi_ext) else float('nan'),
            "extrapolated_rel_error": float(e_ext),
            "convergence_type": convergence_type,
            "order_validation": order_validation,
        })

    return results