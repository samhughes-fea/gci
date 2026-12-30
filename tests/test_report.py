"""
Tests for report.py.
"""

import math
import re

import pytest

from gci import ConvergenceStudy, MeshData, AnalysisStandard
from gci.report import export_report, format_float


def _results():
    meshes = [
        MeshData(identifier=str(n), node_count=n, parameters={"a": v, "b": 2 * v}, dim=2)
        for n, v in [(4500, 5.863), (8000, 5.972), (18000, 6.063)]
    ]
    return ConvergenceStudy(meshes, standard=AnalysisStandard.ASME_VV20_2009).perform_analysis()


def test_latex_report_covers_every_parameter():
    tex = export_report(_results(), format_override="latex")
    assert "a" in tex and "b" in tex
    assert tex.count(r"\end{document}") == 1
    assert tex.rstrip().endswith(r"\end{document}")
    assert r"\end{tabular}\n" not in tex


def test_latex_alias_used_by_cli():
    assert export_report(_results(), format_override="latex") == export_report(
        _results(), format_override="tex"
    )


def _study(values, tuple_size=3):
    meshes = [
        MeshData(identifier=f"mesh_{i}", h=2.0**-i, parameters={"q_max": v})
        for i, v in enumerate(values)
    ]
    study = ConvergenceStudy(meshes, AnalysisStandard.ASME_VV20_2009, tuple_size)
    return study.perform_analysis()


FOUR_MESHES = [1.64, 1.16, 1.04, 1.03]


@pytest.mark.parametrize(
    "value, text",
    [
        (0.0, "0.000000"),
        (1.5, "1.500000"),
        (-1.04e-7, "-1.040000e-07"),
        (float("nan"), "NaN"),
        (float("-inf"), "-Inf"),
    ],
)
def test_format_float_keeps_the_digits_of_small_values(value, text):
    assert format_float(value) == text


@pytest.mark.parametrize("fmt", ["txt", "md", "latex"])
def test_trends_show_the_signed_change_between_windows(fmt):
    results = _study(FOUR_MESHES)
    before, after = results["parameters"]["q_max"]["tuples"]
    report = export_report(results, format_override=fmt)
    for key in ("order_finest_pair", "gci_finest_pair"):
        assert format_float(after[key] - before[key]) in report


def test_the_error_range_leaves_out_nan():
    results = _study([2.0, 2.0, 1.5, 1.1], tuple_size=4)
    (window,) = results["parameters"]["q_max"]["tuples"]
    errors = window["abs_extrapolation_error"][1]
    assert math.isnan(errors[0]) and not math.isnan(errors[-1])
    least = format_float(min(e for e in errors if not math.isnan(e)))
    assert f"abs_min={least}" in export_report(results, format_override="txt")


def test_markdown_blocks_are_separated():
    lines = export_report(_study(FOUR_MESHES), format_override="md").split("\n")
    for above, below in zip(lines, lines[1:]):
        if above and below:
            assert above.startswith("|") == below.startswith("|")
            assert not below.startswith("#")


def test_latex_text_is_escaped_and_rows_end():
    results = _study(FOUR_MESHES + [float("nan")])
    tex = export_report(results, format_override="latex")
    assert "\t" not in tex
    assert r"\texttt{q\_max}" in tex and r"ASME V\&V20" in tex
    assert not re.search(r"(?<!\\)_", tex)
    inside = False
    for line in tex.split("\n"):
        inside = inside or line.startswith(r"\begin{tabular}")
        if inside and "&" in line:
            assert re.search(r"[^\\]\\\\$", line), line
        if "&" in line.replace(r"\&", ""):
            assert inside, line
        inside = inside and r"\end{tabular}" not in line
