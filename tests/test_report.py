"""
Tests for report.py.
"""

from convergence_verification_program import ConvergenceStudy, MeshData, AnalysisStandard
from convergence_verification_program.report import export_report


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
