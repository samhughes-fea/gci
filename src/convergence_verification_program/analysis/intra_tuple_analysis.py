# src\convergence_verification_program\study\intra_tuple_analysis.py

from typing import List, Dict, Tuple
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
    build_gci_confidence_bounds
)

def classify_convergence_type(
    asymptotic: bool,
    sign_flip: bool,
    order: float,
    order_tol: float
) -> str:
    """
    Classify convergence based on asymptotic trend, oscillation, and order agreement.

    Parameters
    ----------
    asymptotic : bool
        True if GCI ratio indicates asymptotic convergence.
    sign_flip : bool
        True if sign change observed between solution differences.
    order : float
        Observed convergence order.
    order_tol : float
        Tolerance for deviation from nearest integer order.

    Returns
    -------
    str
        One of 'asymptotic', 'oscillatory', or 'uncertain'.
    """
    if asymptotic and not sign_flip and abs(order - round(order)) < order_tol:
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
    order_tolerance: float = 0.1
) -> List[Dict]:
    """
    Analyze convergence behavior of a given parameter across all mesh tuples.

    Parameters
    ----------
    meshes : List[MeshData]
        Mesh data objects sorted by increasing resolution.
    parameter : str
        Parameter to analyze (e.g., velocity, pressure).
    tuple_size : int
        Number of meshes to include per analysis tuple.
    safety_factor : float
        Safety factor used in GCI estimation.
    asymptotic_ratio : float
        Ratio threshold used to detect asymptotic convergence.

    Returns
    -------
    List[Dict]
        List of dictionaries containing convergence results per mesh tuple.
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

        monotonic_flags, signflip_flags, asymp_flags = {}, {}, {}
        overall_asymptotic = False
        overall_signflip = False
        for lvl in range(1, n):
            diffs = R[lvl-1, :n-lvl] - R[lvl-1, 1:n-lvl+1]
            gci_vals = GCI[lvl, :n-lvl]
            mono, sf, asym = build_level_flags(diffs, gci_vals, asymptotic_ratio)
            monotonic_flags[lvl] = mono
            signflip_flags[lvl] = sf
            asymp_flags[lvl] = asym
            # Aggregate flags for overall classification
            if asym:
                overall_asymptotic = True
            if sf:
                overall_signflip = True

        lvl = 1
        order_fp = p[lvl, n-lvl-1]
        order_avg = float(np.nanmean(p[lvl, :n-lvl]))
        gci_fp = GCI[lvl, n-lvl-1]
        gci_start = GCI[lvl, 0]
        global_gci = float(safe_division(gci_fp, gci_start)) if gci_start and np.isfinite(gci_start) else None
        
        # Classify convergence type
        convergence_type = classify_convergence_type(
            asymptotic=overall_asymptotic,
            sign_flip=overall_signflip,
            order=order_fp if np.isfinite(order_fp) else 0.0,
            order_tol=order_tolerance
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
            "convergence_type": convergence_type,
            "order_validation": order_validation,
        })

    return results