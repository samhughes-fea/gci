"""Three-mesh GCI (Celik et al. 2008) and the observed order a study reports."""

import math

import pytest

from gci import (
    AnalysisStandard,
    ConvergenceStudy,
    MeshData,
    grid_convergence_index,
    observed_order,
)
from gci.three_mesh import size_from_count


@pytest.mark.parametrize(
    "h, p", [((1.0, 2.0, 4.0), 2.0), ((1.0, 1.5, 2.4), 1.7), ((0.3, 0.45, 0.6), 1.0)]
)
def test_gci_recovers_the_order_and_limit_of_a_power_law(h, p):
    phi0, c = 2.0, 3.0
    values = [phi0 + c * hk**p for hk in h]
    g = grid_convergence_index(h[::-1], values[::-1])  # any order in
    assert g.h == tuple(h) and g.fine == pytest.approx(values[0])
    assert g.order == pytest.approx(p, rel=1e-8)
    assert g.extrapolated == pytest.approx(phi0, rel=1e-8)
    r21 = h[1] / h[0]
    assert g.gci == pytest.approx(
        1.25 * abs((values[1] - values[0]) / values[0]) / (r21**p - 1.0), rel=1e-8
    )
    assert g.asymptotic_ratio == pytest.approx(1.0, rel=1e-6)
    low, high = g.band
    assert low < phi0 + 1.25 * c * h[0] ** p and high > values[0] > phi0
    assert not g.oscillatory and not g.converged and g.in_asymptotic_range()


def test_celik_2008_worked_example():
    """Table 1 of Celik et al. (2008), column phi = dimensionless reattachment length."""
    h = [size_from_count(n, 2) for n in (18000, 8000, 4500)]
    g = grid_convergence_index(h, [6.063, 5.972, 5.863])
    assert g.order == pytest.approx(1.53, abs=0.01)
    assert g.extrapolated == pytest.approx(6.1685, abs=1e-3)
    assert g.relative_error == pytest.approx(0.015, abs=5e-4)
    assert g.extrapolated_error == pytest.approx(0.017, abs=5e-4)
    assert g.gci == pytest.approx(0.022, abs=5e-4)


def test_gci_flags_oscillation_and_convergence():
    g = grid_convergence_index([1.0, 2.0, 4.0], [1.0, 1.1, 0.7])
    assert g.oscillatory and g.order > 0.0 and g.gci > 0.0
    assert not grid_convergence_index(
        [1.0, 1.5, 2.25], [-0.37494, -0.37465, -0.37458]
    ).in_asymptotic_range()
    g = grid_convergence_index([1.0, 2.0, 4.0], [5.0, 5.0 + 1e-12, 5.0 - 1e-12])
    assert g.converged and g.gci == 0.0 and g.extrapolated == 5.0
    g = grid_convergence_index([1.0, 2.0, 4.0], [1e-15, -2e-15, 3e-15], atol=1e-12)
    assert g.converged
    g = grid_convergence_index([1.0, 2.0, 4.0], [1.0, 1.0, 1.5])
    assert math.isnan(g.order) and math.isnan(g.gci)
    with pytest.raises(ValueError):
        grid_convergence_index([1.0, 1.0, 2.0], [1.0, 2.0, 3.0])
    with pytest.raises(ValueError):
        grid_convergence_index([1.0, 2.0], [1.0, 2.0])


def test_gci_with_a_fixed_order():
    g = grid_convergence_index([1.0, 2.0, 4.0], [1.1, 1.4, 2.6], order=2.0, safety_factor=3.0)
    assert g.order == 2.0 and g.gci == pytest.approx(3.0 * (0.3 / 1.1) / 3.0)


def test_observed_order_does_not_depend_on_the_units_of_the_result():
    for scale in (1e-6, 1.0, 1e6):
        e21, e32 = scale * (1 / 1600 - 1 / 6400), scale * (1 / 400 - 1 / 1600)
        assert observed_order(2.0, 2.0, e21, e32) == pytest.approx(2.0)


@pytest.mark.parametrize("scale", [1.0, 1000.0])
@pytest.mark.parametrize("by", ["count", "h"])
def test_study_reports_the_true_order(scale, by):
    meshes = []
    for n in (10, 20, 40, 80):
        size = {"node_count": n} if by == "count" else {"h": 1.0 / n}
        meshes.append(
            MeshData(
                identifier=f"m{n}", dim=1, parameters={"phi": scale * (1 + (1 / n) ** 2)}, **size
            )
        )
    report = ConvergenceStudy(
        meshes[::-1], standard=AnalysisStandard.ASME_VV20_2009
    ).perform_analysis()
    tuples = report["parameters"]["phi"]["tuples"]
    assert [t["order_finest_pair"] for t in tuples] == [2.0, 2.0]
    # GCI in percent on the finest pair (h = 1/40 -> 1/80): 1.25 * e_a / (2^2 - 1)
    e_a = (1 / 1600 - 1 / 6400) / (1 + 1 / 6400)
    assert tuples[-1]["gci_finest_pair"] == pytest.approx(100 * 1.25 * e_a / 3.0, abs=1e-3)


def test_a_study_cannot_mix_sizes_and_counts():
    meshes = [
        MeshData(identifier="a", node_count=10, parameters={"phi": 1.0}),
        MeshData(identifier="b", h=0.05, parameters={"phi": 1.1}),
        MeshData(identifier="c", node_count=40, parameters={"phi": 1.2}),
    ]
    with pytest.raises(ValueError):
        ConvergenceStudy(meshes, standard=AnalysisStandard.ASME_VV20_2009)


def test_a_mesh_needs_a_size():
    with pytest.raises(ValueError):
        MeshData(identifier="a", parameters={"phi": 1.0})


@pytest.mark.parametrize("p", [0.5, 1.0, 2.0, 4.0, 6.0])
@pytest.mark.parametrize("r21, r32", [(1.3, 2.0), (2.0, 1.3), (1.1, 3.0), (3.0, 1.1), (1.5, 1.5)])
def test_order_is_recovered_with_uneven_refinement_ratios(r21, r32, p):
    h = [1.0, r21, r21 * r32]
    g = grid_convergence_index(h, [1.0 + 0.01 * x**p for x in h])
    assert g.order == pytest.approx(p, rel=1e-6)
    assert g.extrapolated == pytest.approx(1.0, rel=1e-8)
    assert not g.diverging


@pytest.mark.parametrize("r21, r32", [(1.3, 2.0), (2.0, 1.3), (1.1, 3.0)])
def test_oscillatory_order_satisfies_the_celik_equation(r21, r32):
    e21, e32 = 1.0, -4.0
    p = observed_order(r21, r32, e21, e32)
    q = math.log((r21**p + 1.0) / (r32**p + 1.0))
    assert p == pytest.approx((math.log(4.0) + q) / math.log(r21), rel=1e-6)


@pytest.mark.parametrize(
    "h, values",
    [
        ([1.0, 2.0, 4.0], [1.0, 1.4, 1.5]),  # differences grow under refinement
        ([1.0, 1.5, 3.0], [1.0, 1.4, 1.5]),
        ([1.0, 2.0, 4.0], [1.0, 1.1, 1.2]),  # differences do not change: order zero
        ([1.0, 2.0, 4.0], [1.0, 1.4, 1.3]),  # growing oscillation
    ],
)
def test_a_diverging_result_has_no_order_or_gci(h, values):
    g = grid_convergence_index(h, values)
    assert g.diverging and not g.converged and not g.in_asymptotic_range()
    assert math.isnan(g.order) and math.isnan(g.gci) and math.isnan(g.extrapolated)


def test_nasa_worked_example():
    """NPARC Alliance tutorial, "Examining Spatial (Grid) Convergence": pressure recovery."""
    g = grid_convergence_index([1.0, 2.0, 4.0], [0.97050, 0.96854, 0.96178])
    assert g.order == pytest.approx(1.786170, abs=1e-6)
    assert g.extrapolated == pytest.approx(0.97130, abs=1e-5)
    assert 100 * g.gci == pytest.approx(0.103083, abs=1e-5)
    assert 100 * g.gci_coarse == pytest.approx(0.356249, abs=1e-5)


@pytest.mark.parametrize("size", [float("nan"), float("inf")])
def test_mesh_sizes_must_be_finite(size):
    with pytest.raises(ValueError, match="finite"):
        grid_convergence_index([1.0, 2.0, size], [1.0, 1.1, 1.5])


@pytest.mark.parametrize("safety_factor", [1.25, 3.0])
def test_a_zero_fine_value_has_a_finite_band(safety_factor):
    g = grid_convergence_index([1.0, 2.0, 6.0], [0.0, 0.3, 3.5], safety_factor)  # p = 2
    assert g.gci == float("inf")
    assert g.band == pytest.approx((-0.1 * safety_factor, 0.1 * safety_factor))
    shifted = grid_convergence_index([1.0, 2.0, 6.0], [1.0, 1.3, 4.5], safety_factor)
    assert g.band[1] - g.band[0] == pytest.approx(shifted.band[1] - shifted.band[0])


def test_a_zero_fine_value_has_a_finite_band_with_a_fixed_order():
    g = grid_convergence_index([1.0, 2.0, 4.0], [0.0, 0.3, 0.3], safety_factor=3.0, order=2.0)
    assert g.band == pytest.approx((-0.3, 0.3))  # Fs |e21| / (r^p - 1)


@pytest.mark.parametrize("bad", [0.0, -2.0, float("nan"), float("inf")])
def test_a_fixed_order_and_a_safety_factor_must_be_positive_and_finite(bad):
    for name in ("order", "safety_factor"):
        with pytest.raises(ValueError, match="must be positive and finite"):
            grid_convergence_index([1.0, 2.0, 4.0], [1.01, 1.04, 1.16], **{name: bad})


def test_a_fixed_order_needs_only_the_two_finest_values_to_differ():
    h = [1.0, 2.0, 4.0]
    g = grid_convergence_index(h, [1.01, 1.04, 1.04], safety_factor=3.0, order=2.0)
    assert g.extrapolated == pytest.approx(1.0)
    assert g.gci == pytest.approx(3.0 * (0.03 / 1.01) / 3.0)
    assert not g.in_asymptotic_range()
    # No change between the finest two is not evidence of a zero error.
    assert math.isnan(grid_convergence_index(h, [1.04, 1.04, 1.16], order=2.0).gci)


@pytest.mark.parametrize("bad", [float("nan"), float("inf")])
def test_the_observed_order_of_non_finite_data_is_nan(bad):
    assert math.isnan(observed_order(2.0, 2.0, bad, 1.0))
    assert math.isnan(observed_order(2.0, 2.0, 1.0, bad))
    assert math.isnan(observed_order(bad, 2.0, 1.0, 4.0))
