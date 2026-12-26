"""Grid convergence index (GCI) of one result on three meshes.

The procedure is that of Celik et al. (2008), "Procedure for estimation and reporting of
uncertainty due to discretization in CFD applications", J. Fluids Eng. 130(7), 078001,
which ASME V&V 20 adopts. With h1 < h2 < h3 the representative element sizes of the fine,
medium and coarse meshes, r21 = h2/h1 and r32 = h3/h2, and phi_k the result on mesh k::

    e21 = phi2 - phi1,  e32 = phi3 - phi2,  s = sign(e32 / e21)
    p   = | ln|e32 / e21| + q(p) | / ln r21,   q(p) = ln((r21^p - s) / (r32^p - s))
    phi_ext   = (r21^p phi1 - phi2) / (r21^p - 1)
    e_a       = |(phi1 - phi2) / phi1|
    e_ext     = |(phi_ext - phi1) / phi_ext|
    GCI_fine  = Fs e_a / (r21^p - 1),   Fs = 1.25

The observed order p needs three results: one pair of meshes cannot give it. The equation for
p has at most one positive root, which is found by bisection: fixed-point iteration can settle
on a wrong value or fail when r32 is larger than r21. When there is no positive root the
differences do not shrink under refinement: the result is ``diverging``, and its order,
extrapolated value and GCI are nan. (The outer bars in Celik's equation would turn the negative
order of such a sequence into a positive one.) s < 0 means the result oscillates between
meshes; the estimate is then less reliable and the result says so. When e21 and e32 are
both within ``max(atol, rtol |phi|)`` the result has converged (a quantity fixed by
equilibrium, or zero by symmetry) and the GCI is zero; when only one of them is, the order
is undefined and the result holds nan.

``asymptotic_ratio`` is GCI32 / (r21^p GCI21) on absolute differences. It is exactly 1 when
the three values follow phi_0 + C h^p, so with an observed order it is 1 whenever that order
exists: ``in_asymptotic_range`` is then a check that an order was found, not that it is the
right one. Compare ``order`` with the formal order of the scheme as well.

The meshes should refine systematically (the same topology, every size scaled), with r
above about 1.3. For N elements or nodes filling a fixed domain of dimension d, the
representative size is h = N^(-1/d) times a constant that cancels in every ratio.

``gci`` and ``gci_coarse`` are fractions (0.01 is 1 %), not percentages.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

import numpy as np

SAFETY_FACTOR = 1.25
"""Celik et al. (2008) safety factor for three or more meshes with an observed order."""

SAFETY_FACTOR_FIXED_ORDER = 3.0
"""Celik et al. (2008) safety factor when the order is assumed rather than observed."""

MIN_ORDER = 1e-6
"""Orders below this are round-off about zero and count as no convergence."""


@dataclass(frozen=True)
class GCIResult:
    """The GCI of one result over three meshes, fine first."""

    h: Tuple[float, float, float]
    values: Tuple[float, float, float]
    order: float
    extrapolated: float
    relative_error: float  # e_a21, between the fine and medium meshes
    extrapolated_error: float  # e_ext21, of the fine mesh against phi_ext
    gci: float  # GCI_fine21, a relative band on the fine-mesh value
    gci_coarse: float  # GCI_fine32, the same on the medium mesh
    oscillatory: bool
    converged: bool  # e21 and e32 zero to round-off
    diverging: bool = False  # no positive order fits: the result does not converge

    @property
    def fine(self) -> float:
        """The result on the finest mesh."""
        return self.values[0]

    @property
    def band(self) -> Tuple[float, float]:
        """The interval low to high: the fine-mesh value plus or minus its GCI."""
        d = abs(self.fine) * self.gci
        return self.fine - d, self.fine + d

    @property
    def asymptotic_ratio(self) -> float:
        """GCI32 / (r21^p GCI21) on absolute errors.

        Exactly 1 for phi = phi_0 + C h^p; nan when undefined.
        """
        h1, h2, h3 = self.h
        phi1, phi2, phi3 = self.values
        p = self.order
        if not math.isfinite(p):
            return float("nan")
        r21, r32 = h2 / h1, h3 / h2
        denominator = r21**p * abs(phi2 - phi1) / (r21**p - 1.0)
        return (
            abs(phi3 - phi2) / (r32**p - 1.0) / denominator if denominator > 0.0 else float("nan")
        )

    def in_asymptotic_range(self, tol: float = 0.1) -> bool:
        """True when converged, or when ``asymptotic_ratio`` is within ``tol`` of 1.

        Outside that range the observed order and the GCI are not trustworthy: refine further.
        """
        if self.converged:
            return True
        ratio = self.asymptotic_ratio
        return math.isfinite(self.order) and math.isfinite(ratio) and abs(ratio - 1.0) <= tol


def _log_difference_ratio(p: float, a: float, b: float, s: float) -> float:
    """ln|e32 / e21| of a result of order p > 0, with a = ln r21 and b = ln r32.

    This is p ln r21 - q(p), Celik eq. 3 solved for the differences, written so that it does
    not overflow. It rises steadily with p, so at most one p matches a measured ratio.
    """
    if s > 0.0:
        return p * b + math.log(-math.expm1(-p * b)) - math.log(-math.expm1(-p * a))
    return p * b + math.log1p(math.exp(-p * b)) - math.log1p(math.exp(-p * a))


def observed_order(
    r21: float, r32: float, e21: float, e32: float, max_iter: int = 200, tol: float = 1e-10
) -> float:
    """Observed order p from refinement ratios r21, r32 and differences e21, e32 (Celik eqs. 3-5).

    Returns nan when either difference is zero or a ratio is not above 1, and when no
    positive order fits: the differences do not shrink fast enough for the result to converge.
    """
    if not (r21 > 1.0 and r32 > 1.0) or e21 == 0.0 or e32 == 0.0:
        return float("nan")
    s = 1.0 if (e32 > 0.0) == (e21 > 0.0) else -1.0
    target = math.log(abs(e32)) - math.log(abs(e21))
    a, b = math.log(r21), math.log(r32)
    low, high = MIN_ORDER, 1.0
    if _log_difference_ratio(low, a, b, s) >= target:
        return float("nan")
    while _log_difference_ratio(high, a, b, s) < target:
        low, high = high, 2.0 * high
    for _ in range(max_iter):
        if high - low <= tol * max(1.0, low):
            break
        mid = 0.5 * (low + high)
        if _log_difference_ratio(mid, a, b, s) < target:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


def size_from_count(count: float, dim: int) -> float:
    """Representative size h = count^(-1/dim) of a mesh of ``count`` nodes or elements."""
    if count <= 0:
        raise ValueError("the node or element count must be positive")
    if dim < 1:
        raise ValueError("the dimension must be at least 1")
    return float(float(count) ** (-1.0 / dim))


def grid_convergence_index(
    h: Sequence[float],
    values: Sequence[float],
    safety_factor: float = SAFETY_FACTOR,
    order: Optional[float] = None,
    rtol: float = 1e-8,
    atol: float = 0.0,
    max_iter: int = 200,
    tol: float = 1e-10,
) -> GCIResult:
    """GCI of a result ``values`` on three meshes of sizes ``h`` (any order; sorted fine first).

    ``order`` fixes p (the formal order) instead of solving for the observed one; Celik et
    al. then advise ``safety_factor=SAFETY_FACTOR_FIXED_ORDER``. Changes between meshes
    within ``max(atol, rtol * max|phi|)`` count as none.
    """
    hs = np.asarray(h, dtype=float)
    phi = np.asarray(values, dtype=float)
    if hs.shape != (3,) or phi.shape != (3,):
        raise ValueError("the GCI needs exactly three meshes and three values")
    if np.any(hs <= 0.0):
        raise ValueError("mesh sizes must be positive")
    if not np.all(np.isfinite(phi)):
        raise ValueError("values must be finite")
    idx = np.argsort(hs)
    hs, phi = hs[idx], phi[idx]
    if np.any(np.diff(hs) <= 0.0):
        raise ValueError("the three mesh sizes must differ")
    r21, r32 = hs[1] / hs[0], hs[2] / hs[1]
    e21, e32 = phi[1] - phi[0], phi[2] - phi[1]
    h_out = (float(hs[0]), float(hs[1]), float(hs[2]))
    phi_out = (float(phi[0]), float(phi[1]), float(phi[2]))
    nan = float("nan")
    eps = max(float(atol), float(rtol) * float(np.abs(phi).max()))
    if abs(e21) <= eps and abs(e32) <= eps:
        return GCIResult(h_out, phi_out, float("inf"), phi_out[0], 0.0, 0.0, 0.0, 0.0, False, True)
    if abs(e21) <= eps or abs(e32) <= eps:
        e_a = abs(e21 / phi[0]) if phi[0] != 0.0 else nan
        return GCIResult(h_out, phi_out, nan, nan, float(e_a), nan, nan, nan, False, False)
    s = 1.0 if e32 / e21 > 0.0 else -1.0
    p = float(order) if order is not None else observed_order(r21, r32, e21, e32, max_iter, tol)
    if math.isnan(p):
        e_a = abs(e21 / phi[0]) if phi[0] != 0.0 else float("inf")
        return GCIResult(
            h_out, phi_out, nan, nan, float(e_a), nan, nan, nan, s < 0.0, False, diverging=True
        )
    f21, f32 = r21**p - 1.0, r32**p - 1.0
    phi_ext = (r21**p * phi[0] - phi[1]) / f21
    e_a21 = abs(e21 / phi[0]) if phi[0] != 0.0 else float("inf")
    e_a32 = abs(e32 / phi[1]) if phi[1] != 0.0 else float("inf")
    e_ext = abs((phi_ext - phi[0]) / phi_ext) if phi_ext != 0.0 else float("inf")
    return GCIResult(
        h_out,
        phi_out,
        p,
        float(phi_ext),
        float(e_a21),
        float(e_ext),
        float(safety_factor * e_a21 / f21),
        float(safety_factor * e_a32 / f32),
        s < 0.0,
        False,
    )


__all__ = [
    "GCIResult",
    "SAFETY_FACTOR",
    "SAFETY_FACTOR_FIXED_ORDER",
    "grid_convergence_index",
    "observed_order",
    "size_from_count",
]
