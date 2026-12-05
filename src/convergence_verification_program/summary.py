"""One-line-per-quantity GCI summary, for a paper's mesh-convergence table."""

import math
from typing import List, Sequence

from .gci import SAFETY_FACTOR, grid_convergence_index
from .mesh import MeshData

COLUMNS = (
    "Quantity",
    "φ1 (fine)",
    "φ2",
    "φ3 (coarse)",
    "r21",
    "r32",
    "p",
    "φ_ext",
    "e_a",
    "e_ext",
    "GCI_fine",
    "Asymptotic ratio",
    "Convergence",
)


def _num(x: float, fmt: str) -> str:
    return format(x, fmt) if math.isfinite(x) else ""


def _pct(x: float) -> str:
    return f"{100 * x:.2f} %" if math.isfinite(x) else ""


def gci_summary_rows(
    meshes: Sequence[MeshData],
    safety_factor: float = SAFETY_FACTOR,
    asymptotic_tol: float = 0.1,
) -> List[List[str]]:
    """
    GCI of each quantity over its three finest meshes (Celik et al. 2008).

    Returns one row of strings per quantity, in the order of ``COLUMNS``. The
    convergence column is ``converged``, ``oscillatory``, ``asymptotic`` (the
    asymptotic ratio is within ``asymptotic_tol`` of 1) or ``not asymptotic``.
    """
    names: List[str] = []
    for m in meshes:
        names += [k for k in m.parameters if k not in names]
    rows = []
    for name in names:
        have = sorted((m for m in meshes if name in m.parameters), key=lambda m: m.size)
        if len(have) < 3:
            rows.append([name] + [""] * 11 + [f"needs 3 meshes, has {len(have)}"])
            continue
        fine3 = have[:3]
        g = grid_convergence_index(
            [m.size for m in fine3], [m.parameters[name] for m in fine3], safety_factor
        )
        h1, h2, h3 = g.h
        if g.converged:
            label = "converged"
        elif g.oscillatory:
            label = "oscillatory"
        elif g.in_asymptotic_range(asymptotic_tol):
            label = "asymptotic"
        else:
            label = "not asymptotic"
        rows.append(
            [
                name,
                _num(g.values[0], ".6g"),
                _num(g.values[1], ".6g"),
                _num(g.values[2], ".6g"),
                _num(h2 / h1, ".3f"),
                _num(h3 / h2, ".3f"),
                _num(g.order, ".2f"),
                _num(g.extrapolated, ".6g"),
                _pct(g.relative_error),
                _pct(g.extrapolated_error),
                _pct(g.gci),
                _num(g.asymptotic_ratio, ".3f"),
                label,
            ]
        )
    return rows


def gci_summary_markdown(
    meshes: Sequence[MeshData],
    safety_factor: float = SAFETY_FACTOR,
    asymptotic_tol: float = 0.1,
) -> str:
    """The rows of ``gci_summary_rows`` as a Markdown table."""
    out = ["| " + " | ".join(COLUMNS) + " |", "|" + " --- |" * len(COLUMNS)]
    for row in gci_summary_rows(meshes, safety_factor, asymptotic_tol):
        out.append("| " + " | ".join(row) + " |")
    return "\n".join(out)
