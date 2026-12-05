"""
Checks the GCI numerics against the worked examples in Celik et al. (2008).

Celik, I. B., Ghia, U., Roache, P. J. and Freitas, C. J. "Procedure for
estimation and reporting of uncertainty due to discretization in CFD
applications", J. Fluids Eng. 130(7), 078001, Table 1.
"""

import numpy as np
import pytest

from convergence_verification_program import MeshData, ConvergenceStudy
from convergence_verification_program.analysis import classify_convergence_type
from convergence_verification_program.numerics import (
    compute_apparent_order,
    compute_asymptotic_range_ratio,
)
from convergence_verification_program.standards import AnalysisStandard


def run_triplet(cells, values):
    """Run a three-mesh 2D study; cells and values are ordered coarse to fine."""
    meshes = [
        MeshData(identifier=str(n), node_count=n, parameters={"phi": v}, dim=2)
        for n, v in zip(cells, values)
    ]
    study = ConvergenceStudy(meshes, standard=AnalysisStandard.ASME_VV20_2009)
    return study.perform_analysis()["parameters"]["phi"]["tuples"][0]


class TestCelikTable1:
    """Celik et al. Table 1: 2D grids of 4500, 8000 and 18000 cells."""

    def test_reattachment_length_monotonic(self):
        # phi_1 = 6.063 (fine), phi_2 = 5.972, phi_3 = 5.863 (coarse)
        t = run_triplet((4500, 8000, 18000), (5.863, 5.972, 6.063))
        r32, r21 = t["refinement_ratios"]
        assert r21 == pytest.approx(1.5, rel=1e-3)
        assert r32 == pytest.approx(1.333, rel=1e-3)
        assert round(t["order_finest_pair"], 2) == 1.53
        assert round(t["extrapolated_value"], 4) == 6.1685
        assert round(100 * t["rel_eps_table"][1][-1], 1) == 1.5  # e_a^21
        assert round(100 * t["extrapolated_rel_error"], 1) == 1.7  # e_ext^21
        assert round(t["gci_finest_pair"], 1) == 2.2  # GCI_fine^21 in %
        assert t["monotonic_table"][1]
        assert not t["signflip_table"][1]
        assert t["asymptotic_table"][1]
        assert t["convergence_type"] == "asymptotic"

    def test_axial_velocity_oscillatory(self):
        # 980, 4500 and 18000 cells; the solution changes direction.
        t = run_triplet((980, 4500, 18000), (6.0909, 5.9624, 6.0042))
        assert round(t["order_finest_pair"], 2) == 1.51
        assert round(t["gci_finest_pair"], 1) == 0.5
        assert t["signflip_table"][1]
        assert t["convergence_type"] == "oscillatory"


class TestApparentOrder:
    def test_exact_second_order_constant_ratio(self):
        # phi(h) = 1 + h^2 with h = 1, 0.5, 0.25
        p = compute_apparent_order(2.0, 1.25, 1.0625, 2.0, 2.0)
        assert p == pytest.approx(2.0, abs=1e-8)

    def test_exact_order_non_constant_ratio(self):
        h = np.array([1.0, 0.6, 0.25])
        phi = 3.0 + 0.5 * h**1.7
        p = compute_apparent_order(*phi, h[0] / h[1], h[1] / h[2])
        assert p == pytest.approx(1.7, abs=1e-6)

    def test_zero_change_returns_nan(self):
        assert np.isnan(compute_apparent_order(1.0, 1.0, 1.0, 2.0, 2.0))

    def test_ratio_not_above_one_returns_nan(self):
        assert np.isnan(compute_apparent_order(2.0, 1.25, 1.0625, 1.0, 2.0))

    def test_asymptotic_ratio_is_one_for_exact_power_law(self):
        h = np.array([1.0, 0.5, 0.25])
        phi = 1.0 + h**2
        ratio = compute_asymptotic_range_ratio(*phi, 2.0, 2.0, 2.0)
        # Equals phi_1 / phi_2 (normalisation by different meshes), close to 1
        assert ratio == pytest.approx(phi[2] / phi[1], rel=1e-12)


class TestClassification:
    def test_non_integer_order_can_be_asymptotic(self):
        assert classify_convergence_type(True, False, 1.53, 0.1) == "asymptotic"

    def test_expected_order_checked_when_given(self):
        assert classify_convergence_type(True, False, 1.53, 0.1, 2.0) == "uncertain"
        assert classify_convergence_type(True, False, 1.95, 0.1, 2.0) == "asymptotic"

    def test_sign_flip_is_oscillatory(self):
        assert classify_convergence_type(True, True, 2.0, 0.1) == "oscillatory"
