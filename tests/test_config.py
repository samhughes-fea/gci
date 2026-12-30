"""
Tests for config.py.
"""

import logging

from gci import AnalysisStandard, ConvergenceStudy, configure_logging


def _analyse(meshes):
    ConvergenceStudy(meshes, AnalysisStandard.ASME_VV20_2009).perform_analysis()


def test_the_log_file_follows_the_last_call(sample_meshes, tmp_path):
    first, second = tmp_path / "first.log", tmp_path / "second.log"
    configure_logging(True, str(first))
    _analyse(sample_meshes)
    written = first.read_text()
    assert "gci.study - DEBUG" in written
    configure_logging(True, str(second))
    _analyse(sample_meshes)
    assert first.read_text() == written and second.read_text().count("Starting") == 1
    configure_logging(False)
    _analyse(sample_meshes)
    assert second.read_text().count("Starting") == 1
    assert not logging.getLogger("gci").handlers
