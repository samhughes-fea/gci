"""
Tests for study.py module.
"""

import json
import math
import warnings

import pytest

from gci import grid_convergence_index
from gci.analysis import analyze_parameter
from gci.report import export_report
from gci.study import ConvergenceStudy
from gci.mesh import MeshData
from gci.standards import AnalysisStandard, StandardRegistry
from gci.exceptions import InvalidRefinementSequenceError


class TestConvergenceStudy:
    """Test cases for ConvergenceStudy class."""

    def test_initialization(self, sample_meshes):
        """Test basic initialization."""
        study = ConvergenceStudy(meshes=sample_meshes, standard=AnalysisStandard.ASME_VV20_2009)
        assert len(study.meshes) == 3
        assert study.validator.standard == AnalysisStandard.ASME_VV20_2009
        assert study.tuple_size == 3  # Default

    def test_initialization_custom_tuple_size(self, sample_meshes):
        """Test initialization with custom tuple size."""
        study = ConvergenceStudy(
            meshes=sample_meshes, standard=AnalysisStandard.ASME_VV20_2009, tuple_size=2
        )
        assert study.tuple_size == 2

    def test_initialization_insufficient_meshes(self):
        """Test that insufficient meshes raise ValueError."""
        meshes = [MeshData(identifier="m1", node_count=1000, parameters={"p": 1.0})]
        with pytest.raises(ValueError):
            ConvergenceStudy(meshes=meshes, standard=AnalysisStandard.ASME_VV20_2009, tuple_size=3)

    def test_meshes_sorted(self):
        """Test that meshes are automatically sorted by node count."""
        meshes = [
            MeshData(identifier="fine", node_count=64000, parameters={"p": 1.15}),
            MeshData(identifier="coarse", node_count=1000, parameters={"p": 1.0}),
            MeshData(identifier="medium", node_count=8000, parameters={"p": 1.1}),
        ]
        study = ConvergenceStudy(meshes=meshes, standard=AnalysisStandard.ASME_VV20_2009)
        # Should be sorted
        assert study.meshes[0].identifier == "coarse"
        assert study.meshes[1].identifier == "medium"
        assert study.meshes[2].identifier == "fine"

    def test_perform_analysis_basic(self, sample_meshes):
        """Test basic analysis execution."""
        study = ConvergenceStudy(meshes=sample_meshes, standard=AnalysisStandard.ASME_VV20_2009)
        results = study.perform_analysis()

        assert results is not None
        assert "standard" in results
        assert "tuple_size" in results
        assert "meshes" in results
        assert "parameters" in results
        assert results["standard"] == "ASME V&V20-2009"

    def test_perform_analysis_with_parameters(self, sample_meshes):
        """Test analysis with multiple parameters."""
        study = ConvergenceStudy(meshes=sample_meshes, standard=AnalysisStandard.ASME_VV20_2009)
        results = study.perform_analysis()

        # Should have results for both parameters
        assert "pressure" in results["parameters"]
        assert "velocity" in results["parameters"]

    def test_perform_analysis_invalid_sequence(self):
        """Test that invalid mesh sequence raises error."""
        # Create meshes with refinement ratio that might be out of bounds
        # ASME allows 1.1 to 3.0, so 10000/1000 = 10^(1/3) ≈ 2.15 for 3D, which is valid
        # Let's use a ratio that's definitely too high: 100000/1000 = 46.4^(1/3) ≈ 3.6
        meshes = [
            MeshData(identifier="m1", node_count=1000, parameters={"p": 1.0}, dim=3),
            MeshData(
                identifier="m2", node_count=100000, parameters={"p": 1.1}, dim=3
            ),  # Ratio ~4.6, too high
            MeshData(identifier="m3", node_count=200000, parameters={"p": 1.2}, dim=3),
        ]
        study = ConvergenceStudy(meshes=meshes, standard=AnalysisStandard.ASME_VV20_2009)
        # Should raise error during validation (ASME max is 3.0)
        with pytest.raises(InvalidRefinementSequenceError):
            study.perform_analysis()

    def test_perform_analysis_inconsistent_parameters(self):
        """Test that inconsistent parameters raise error."""
        meshes = [
            MeshData(identifier="m1", node_count=1000, parameters={"p": 1.0}),
            MeshData(
                identifier="m2", node_count=2000, parameters={"p": 1.1, "q": 2.0}
            ),  # Extra param
            MeshData(identifier="m3", node_count=4000, parameters={"p": 1.2}),
        ]
        study = ConvergenceStudy(meshes=meshes, standard=AnalysisStandard.ASME_VV20_2009)
        with pytest.raises(Exception):  # Should raise InvalidMeshParameterError
            study.perform_analysis()

    def test_perform_analysis_results_structure(self, sample_meshes):
        """Test that results have correct structure."""
        study = ConvergenceStudy(meshes=sample_meshes, standard=AnalysisStandard.ASME_VV20_2009)
        results = study.perform_analysis()

        # Check top-level structure
        assert isinstance(results["meshes"], list)
        assert len(results["meshes"]) == 3

        # Check refinement ratios
        assert "refinement_ratios" in results
        assert len(results["refinement_ratios"]) == 2  # 3 meshes = 2 ratios

        # Check parameter structure
        for param_name, param_data in results["parameters"].items():
            assert "tuples" in param_data
            assert isinstance(param_data["tuples"], list)

    @pytest.mark.filterwarnings("ignore:The NASA:DeprecationWarning")
    def test_perform_analysis_nasa_standard(self, sample_meshes):
        """Test analysis with NASA standard."""
        study = ConvergenceStudy(meshes=sample_meshes, standard=AnalysisStandard.NASA_CFD2030)
        results = study.perform_analysis()
        assert results["standard"] == "NASA CFD Vision 2030"


def _windows(h, values, tuple_size=3, expected_order=None):
    meshes = [
        MeshData(identifier=str(i), h=size, parameters={"q": value})
        for i, (size, value) in enumerate(zip(h, values))
    ]
    study = ConvergenceStudy(
        meshes, AnalysisStandard.ASME_VV20_2009, tuple_size, expected_order
    )
    results = study.perform_analysis()
    for fmt in ("txt", "md", "latex"):
        assert export_report(results, format_override=fmt)
    return results["parameters"]["q"]["tuples"]


@pytest.mark.parametrize("r", [1.2, 1.5, 2.0, 2.9])
@pytest.mark.parametrize("p", [1, 2, 4])
@pytest.mark.parametrize("tuple_size", [3, 4])
@pytest.mark.parametrize("limit", [0.0, 1.0, -5.0])
def test_clean_data_is_asymptotic(r, p, tuple_size, limit):
    h = [0.1 * r**k for k in range(5)]
    for window in _windows(h, [limit + 0.5 * x**p for x in h], tuple_size, p):
        assert window["convergence_type"] == "asymptotic"
        assert window["order_finest_pair"] == pytest.approx(p)
        assert window["asymptotic_table"][1] and not window["signflip_table"][1]


def test_study_agrees_with_the_three_mesh_gci_on_uneven_ratios():
    h = [1.0, 1.3, 2.6]
    values = [1.0 + 0.01 * x**2 for x in h]
    (window,) = _windows(h, values)
    assert window["order_finest_pair"] == 2.0
    assert window["gci_finest_pair"] == pytest.approx(
        100 * grid_convergence_index(h, values).gci
    )


@pytest.mark.parametrize("value", [0.0, 1.0, 1e-13])
@pytest.mark.parametrize("tuple_size", [3, 4])
def test_a_constant_result_has_converged(value, tuple_size):
    window = _windows([1.0, 2.0, 4.0, 8.0], [value] * 4, tuple_size)[-1]
    assert window["convergence_type"] == "converged"
    assert window["gci_finest_pair"] == 0.0


def test_a_zero_fine_value_has_an_order_but_no_finite_relative_gci():
    (window,) = _windows([1.0, 2.0, 4.0], [0.0, 0.1, 0.5])
    assert window["order_finest_pair"] == 2.0
    assert window["gci_finest_pair"] == float("inf")


def test_the_units_of_a_result_do_not_change_its_gci():
    h = [1.0, 2.0, 4.0]
    (a,), (b,) = (_windows(h, [s * (1 + 0.1 * x**2) for x in h]) for s in (1.0, 1e-13))
    assert a["gci_finest_pair"] == pytest.approx(b["gci_finest_pair"])


@pytest.mark.parametrize(
    "values, label",
    [
        ([1.0, 1.4, 1.5], "diverging"),
        ([1.0, 1.1, 0.7], "oscillatory"),
        ([1.0, 1.1, 1.4], "uncertain"),  # order 1.58
        ([1.0, 1.001, 2.025], "uncertain"),  # order 10
        ([1.0, 1.0, 1.5], "uncertain"),  # no order
    ],
)
def test_data_that_is_not_clean_is_not_asymptotic(values, label):
    assert _windows([1.0, 2.0, 4.0], values, 3, 2.0)[0]["convergence_type"] == label


@pytest.mark.parametrize("p", [1.0, 1.58, 2.0, 10.0])
def test_without_a_formal_order_nothing_is_asymptotic(p):
    h = [1.0, 2.0, 4.0]
    (window,) = _windows(h, [1.0 + 0.001 * x**p for x in h])
    assert window["convergence_type"] == "monotonic"
    assert window["asymptotic_table"] == {1: None, 2: None}
    assert window["order_validation"] is None


def test_an_order_above_the_formal_order_warns_of_a_small_gci():
    meshes = [
        MeshData(identifier=str(h), h=h, parameters={"q": q})
        for h, q in [(4.0, 2.025), (2.0, 1.001), (1.0, 1.0)]
    ]
    study = ConvergenceStudy(meshes, AnalysisStandard.ASME_VV20_2009, expected_order=2.0)
    assert "the GCI may be too small" in export_report(study.perform_analysis())


@pytest.mark.parametrize("order", [0.0, -1.0, float("nan"), float("inf")])
def test_the_formal_order_must_be_positive(sample_meshes, order):
    with pytest.raises(ValueError, match="expected_order"):
        ConvergenceStudy(sample_meshes, AnalysisStandard.ASME_VV20_2009, expected_order=order)


def test_the_expected_order_decides_when_given():
    meshes = [MeshData(identifier=str(h), h=h, parameters={"q": 1.0 + h}) for h in (4.0, 2.0, 1.0)]
    for expected, label in ((None, "monotonic"), (1.0, "asymptotic"), (2.0, "uncertain")):
        (window,) = analyze_parameter(meshes, "q", 3, 1.25, 0.3, expected_order=expected)
        assert window["convergence_type"] == label


def test_a_study_leaves_the_warning_filters_alone(sample_meshes):
    before = list(warnings.filters)
    ConvergenceStudy(sample_meshes, standard=AnalysisStandard.ASME_VV20_2009).perform_analysis()
    assert warnings.filters == before


@pytest.mark.parametrize("scale", [1.0, -1.0])
def test_the_gci_bounds_are_the_band_on_the_fine_value(scale):
    h, values = [1.0, 2.0, 4.0], [scale * v for v in (1.01, 1.04, 1.16)]
    (window,) = _windows(h, values)
    low, high = grid_convergence_index(h, values).band
    assert low < values[0] < high
    assert window["gci_confidence_lower"][1][-1] == pytest.approx(low)
    assert window["gci_confidence_upper"][1][-1] == pytest.approx(high)


def test_a_zero_fine_value_has_finite_gci_bounds():
    h, values = [1.0, 2.0, 4.0], [0.0, 0.1, 0.5]
    (window,) = _windows(h, values)
    half_width = 1.25 * 0.1 / 3.0  # Fs |e21| / (r^p - 1), with p = 2
    band = (window["gci_confidence_lower"][1][-1], window["gci_confidence_upper"][1][-1])
    assert band == pytest.approx((-half_width, half_width))


def test_the_extrapolated_error_is_relative_to_the_extrapolated_value():
    # Results of Celik et al. (2008), Table 1, on rounded mesh counts.
    meshes = [
        MeshData(identifier=str(n), node_count=n, dim=2, parameters={"q": v})
        for n, v in [(4500, 5.863), (8000, 5.972), (18000, 6.063)]
    ]
    study = ConvergenceStudy(meshes, standard=AnalysisStandard.ASME_VV20_2009)
    (window,) = study.perform_analysis()["parameters"]["q"]["tuples"]
    h = [m.size for m in meshes]
    expected = grid_convergence_index(h, [m.parameters["q"] for m in meshes]).extrapolated_error
    assert window["rel_extrapolation_error"][1][-1] == pytest.approx(expected)


def test_window_changes_follow_a_window_with_an_error():
    nan = float("nan")
    values = [1.0 + 0.01 * 2.0 ** (2 * k) for k in range(5)] + [nan, 5.0]
    windows = _windows([2.0**k for k in range(7)], values)
    assert ["error" in w for w in windows] == [True, True, False, False, False]
    assert ["inter_tuple" in w for w in windows] == [False, False, False, True, True]
    for before, after in zip(windows[2:], windows[3:]):
        change = after["gci_finest_pair"] - before["gci_finest_pair"]
        assert after["inter_tuple"]["delta_gci_vs_prev_tuple"] == pytest.approx(change)


def test_a_small_gci_is_not_stored_as_zero():
    (window,) = _windows([1.0, 2.0, 4.0], [1 + 1e-6, 1 + 4e-6, 1 + 16e-6])
    assert window["gci_finest_pair"] == pytest.approx(1.25e-4, rel=1e-4)


def test_mesh_sizes_share_one_basis():
    def results(h):
        meshes = [
            MeshData(identifier=str(n), node_count=n, h=size, parameters={"q": v})
            for n, size, v in [(1000, h, 1.16), (8000, None, 1.04), (64000, None, 1.01)]
        ]
        study = ConvergenceStudy(meshes, standard=AnalysisStandard.ASME_VV20_2009)
        return study.perform_analysis()

    assert str(results(0.14)) == str(results(None))  # they hold nan


@pytest.mark.parametrize("tuple_size", [-1, 0, 1])
def test_a_window_needs_two_meshes(sample_meshes, tuple_size):
    with pytest.raises(ValueError, match="tuple_size"):
        ConvergenceStudy(sample_meshes, AnalysisStandard.ASME_VV20_2009, tuple_size)


@pytest.mark.parametrize(
    "h", [[1.21, 1.1, 1.0], [0.121, 0.11, 0.1], [0.9, 0.3, 0.1], [2.7, 0.9, 0.3]]
)
def test_a_ratio_at_the_limit_of_the_standard_is_allowed(h):
    # The limits are 1.1 and 3.0; 0.121 / 0.11 is 1.0999999999999999 in floating point.
    assert _windows(h, [1.0 + x**2 for x in h])[0]["order_finest_pair"] == 2.0


def test_the_average_order_counts_each_triple_once():
    (window,) = _windows([8.0, 4.0, 2.0, 1.0], [2.0, 1.3, 1.1, 1.05], tuple_size=4)
    # The triples have orders log2(0.7 / 0.2) and log2(0.2 / 0.05).
    assert window["order_tuple_avg"] == round((math.log2(3.5) + 2.0) / 2.0, 3)


def test_results_with_an_expected_order_can_be_written_as_json(monkeypatch):
    monkeypatch.setattr(StandardRegistry, "_PARAMETERS", dict(StandardRegistry._PARAMETERS))
    asme = StandardRegistry.get_parameters(AnalysisStandard.ASME_VV20_2009)
    StandardRegistry.register_custom_standard("mine", {**asme.to_dict(), "expected_order": 2.0})
    meshes = [
        MeshData(identifier=str(h), h=h, parameters={"q": 1.0 + h**2}) for h in (4.0, 2.0, 1.0)
    ]
    json.dumps(ConvergenceStudy(meshes, AnalysisStandard.CUSTOM).perform_analysis())


def test_a_change_from_a_zero_gci_is_not_reported_as_no_change():
    # The first window has converged, with a GCI of zero; the second has no order and no GCI.
    first, second = _windows([8.0, 4.0, 2.0, 1.0], [1.0, 1.0, 1.0, 1.3])
    assert first["gci_finest_pair"] == 0.0 and math.isnan(second["gci_finest_pair"])
    assert math.isnan(second["inter_tuple"]["delta_gci"])
    unchanged = _windows([8.0, 4.0, 2.0, 1.0], [1.0] * 4)[1]
    assert unchanged["inter_tuple"]["delta_gci"] == 0


@pytest.mark.parametrize("scale", [1.0, 3.0, 7.0])
def test_round_off_does_not_decide_the_monotonic_flag(scale):
    # On clean data the level-2 differences are round-off, and round-off has no sign.
    h = [scale * x for x in (0.8, 0.4, 0.2, 0.1)]
    for window in _windows(h, [1.0 + x**2 for x in h]):
        assert window["monotonic_table"] == {1: True, 2: False}
