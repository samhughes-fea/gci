"""
Tests for plotting.py.
"""

import matplotlib
import pytest

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402

from gci import AnalysisStandard, ConvergenceStudy  # noqa: E402
from gci.plotting import plot_all, plot_gci_evolution, plot_order_evolution  # noqa: E402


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
