"""
Tests for plotting.py.
"""

import matplotlib
import pytest

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402

from gci import AnalysisStandard, ConvergenceStudy, MeshData  # noqa: E402
from gci.plotting import (  # noqa: E402
    plot_all,
    plot_error_evolution,
    plot_gci_evolution,
    plot_order_evolution,
)


@pytest.fixture
def results(sample_meshes):
    study = ConvergenceStudy(sample_meshes, AnalysisStandard.ASME_VV20_2009)
    yield study.perform_analysis()
    plt.close("all")


def test_gci_plot_draws_the_gci(results):
    (window,) = results["parameters"]["velocity"]["tuples"]
    (line,) = plot_gci_evolution(results, "velocity").axes[0].lines
    assert list(line.get_ydata()) == window["GCI_table"][1]


def test_order_plot_draws_the_tolerance_of_the_standard(results):
    (window,) = results["parameters"]["pressure"]["tuples"]
    window["order_validation"] = {"expected": 1.0, "tolerance": 0.02, "within_tolerance": True}
    band = plot_order_evolution(results, "pressure").axes[0].patches[0]
    assert (band.get_y(), band.get_height()) == pytest.approx((0.98, 0.04))


def test_plot_all_leaves_other_figures_open(results, tmp_path):
    mine = plt.figure()
    plot_all(results, "pressure", str(tmp_path))
    assert plt.get_fignums() == [mine.number]


def test_a_parameter_name_need_not_be_a_file_name(tmp_path):
    meshes = [
        MeshData(identifier=str(h), h=h, parameters={"dp/dx": 1.0 + h}) for h in (4.0, 2.0, 1.0)
    ]
    results = ConvergenceStudy(meshes, AnalysisStandard.ASME_VV20_2009).perform_analysis()
    plot_all(results, "dp/dx", str(tmp_path))
    names = {p.name for p in tmp_path.iterdir()}
    assert names == {f"dp_dx_{kind}_evolution.png" for kind in ("gci", "order", "error")}


def test_the_same_mesh_pair_has_the_same_place_in_every_window():
    meshes = [
        MeshData(identifier=str(h), h=h, parameters={"q": 1.0 + h}) for h in (8.0, 4.0, 2.0, 1.0)
    ]
    results = ConvergenceStudy(meshes, AnalysisStandard.ASME_VV20_2009).perform_analysis()
    for plot in (plot_gci_evolution, plot_error_evolution):
        for ax in plot(results, "q").axes:
            assert [list(line.get_xdata()) for line in ax.lines] == [[0, 1], [1, 2]]
    plt.close("all")
