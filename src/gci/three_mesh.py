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

The observed order p needs three results: one pair of meshes cannot give it. These formulas
assume the one-term error model phi_k = phi_0 + C h_k^p, that is, a smooth enough solution,
systematic refinement, meshes in the asymptotic range (where the lowest-order term of the
error dominates; Roy 2005, sec. 2.3.2), and iterative and round-off errors negligible beside
e21 and e32. Three values fix the three unknowns phi_0, C and p, so
they cannot also test the model.

Solving for p. Without its outer bars the equation for p reads

    ln|e32 / e21| = p ln r21 - q(p)

and its right-hand side increases strictly with p > 0, from ln(ln r32 / ln r21) when s > 0 and
from 0 when s < 0. So it has one positive root when |e32 / e21| is above ln r32 / ln r21
(s > 0) or above 1 (s < 0), and none otherwise. The root is found by bisection. Celik et al.
suggest fixed-point iteration, which has the same root but need not reach it: for s > 0 the
root repels the iteration when r32 is far enough above r21^2.

Departure from Celik et al. (2008), recorded in docs/decisions/0001. When there is no positive
root, their outer bars, which they call "necessary to ensure extrapolation towards h = 0", still
give a positive p. Here the result is marked ``diverging`` and its order, extrapolated value and
GCI are nan. For equal ratios this is |e21 / e32| >= 1; Stern et al. (2006, eq. 19) call a ratio
above 1 divergence and state that errors and uncertainties cannot be estimated; Eca and Hoekstra
(2006) likewise do not use Richardson extrapolation there. It classifies these three values
only: a sequence outside its asymptotic range can look divergent and still converge on finer
meshes.

s < 0 means the result oscillates between meshes. The equation for p then follows from an error
(-1)^k C h_k^p, but phi_ext keeps the monotone formula, which does not return phi_0 for such an
error. Celik et al. still apply the formulas, and so does this module; Stern et al. and Eca and
Hoekstra use a bound from the range of the results instead. The estimate is less reliable and
``oscillatory`` says so.

When e21 and e32 are both within ``max(atol, rtol |phi|)`` the result does not change over the
three meshes: it is reported as ``converged`` with a zero GCI (a quantity fixed by equilibrium,
or zero by symmetry). Celik et al. warn that differences very close to zero can also be a sign
of oscillation. When only one of the two is, the order is undefined and the result holds nan. A
fixed order needs only e21, so then the result holds nan only when e21 is the one that vanishes:
the formulas would give a zero GCI to a result that still changes on the coarse mesh.

``asymptotic_ratio`` is GCI32 / (r21^p GCI21) on absolute differences. It is exactly 1 when the
three values follow phi_0 + C h^p, so with an observed order it is 1 for every monotone result
that has one: ``in_asymptotic_range`` is then a check that an order was found, not evidence that
the meshes are in the asymptotic range. For that, compare ``order`` with the formal order of the
scheme: Celik et al. call agreement "a good indication", and disagreement not necessarily a sign
of an unsatisfactory calculation.

The meshes should refine systematically (the same topology, every size scaled), with r
above about 1.3. For N elements or nodes filling a fixed domain of dimension d, the
representative size is h = N^(-1/d) times a constant that cancels in every ratio.

``gci`` and ``gci_coarse`` are fractions (0.01 is 1 %), not percentages. The GCI is an error
band, not an error estimate, and its coverage is an empirical matter, not a theorem. Fs = 1.25
follows Celik et al.; Roy (2005, sec. 3.4.3) gives it for an observed order that matches the
formal order.

References (with Celik et al. above):

- Roy (2005), "Review of code and solution verification procedures for computational
  simulation", J. Comput. Phys. 205, 131-156.
- Stern, Wilson and Shao (2006), "Quantitative V&V of CFD simulations and certification of CFD
  codes", Int. J. Numer. Meth. Fluids 50, 1335-1355.
- Eca and Hoekstra (2006), "Discretization uncertainty estimation based on a least squares
  version of the grid convergence index", 2nd Workshop on CFD Uncertainty Analysis, Lisbon.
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
    diverging: bool = False  # no positive order fits these three values
    safety_factor: float = SAFETY_FACTOR  # Fs of the two GCIs

    @property
    def fine(self) -> float:
        """The result on the finest mesh."""
        return self.values[0]

    @property
    def band(self) -> Tuple[float, float]:
        """The interval low to high: the fine-mesh value plus or minus its GCI."""
        if self.fine == 0.0 and math.isfinite(self.order):
            # The relative GCI is infinite, but the band Fs |e21| / (r21^p - 1) is not:
            # |e21| / (r21^p - 1) is |phi_ext - phi1|, and phi1 is zero.
            d = self.safety_factor * abs(self.extrapolated)
        else:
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

    Returns nan when either difference is zero, when a difference or ratio is not finite or a
    ratio is not above 1, and when no
    positive order fits the three values, where Celik's absolute value would give one (see the
    module notes).
    """
    if not all(math.isfinite(x) for x in (r21, r32, e21, e32)):
        return float("nan")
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
    within ``max(atol, rtol * max|phi|)`` count as none. Both ``order`` and ``safety_factor``
    must be positive and finite: with a negative one the band would be inside out.
    """
    if order is not None and not 0.0 < order < math.inf:
        raise ValueError("the order must be positive and finite")
    if not 0.0 < safety_factor < math.inf:
        raise ValueError("the safety factor must be positive and finite")
    hs = np.asarray(h, dtype=float)
    phi = np.asarray(values, dtype=float)
    if hs.shape != (3,) or phi.shape != (3,):
        raise ValueError("the GCI needs exactly three meshes and three values")
    if not np.all(np.isfinite(hs)) or np.any(hs <= 0.0):
        raise ValueError("mesh sizes must be positive and finite")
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
    if abs(e21) <= eps or (abs(e32) <= eps and order is None):
        e_a = abs(e21 / phi[0]) if phi[0] != 0.0 else nan
        return GCIResult(h_out, phi_out, nan, nan, float(e_a), nan, nan, nan, False, False)
    s = -1.0 if e32 / e21 < 0.0 and abs(e32) > eps else 1.0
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
        safety_factor=float(safety_factor),
    )


__all__ = [
    "GCIResult",
    "SAFETY_FACTOR",
    "SAFETY_FACTOR_FIXED_ORDER",
    "grid_convergence_index",
    "observed_order",
    "size_from_count",
]
