"""
End-to-end tests for the convergence verification program.
"""

import pytest
import json
from pathlib import Path

from convergence_verification_program import ConvergenceStudy, MeshData, AnalysisStandard
from convergence_verification_program.report import save_report, export_report


class TestEndToEnd:
    """End-to-end integration tests."""

    def test_full_workflow(self, sample_meshes, tmp_path):
        """Test complete workflow from meshes to report."""
        # Create study
        study = ConvergenceStudy(
            meshes=sample_meshes,
            standard=AnalysisStandard.ASME_VV20_2009
        )
        
        # Perform analysis
        results = study.perform_analysis()
        
        # Verify results structure
        assert results is not None
        assert "standard" in results
        assert "parameters" in results
        assert "pressure" in results["parameters"]
        
        # Export to different formats
        txt_report = export_report(results, format_override="txt")
        assert isinstance(txt_report, str)
        assert "Convergence" in txt_report or "GCI" in txt_report
        
        md_report = export_report(results, format_override="md")
        assert isinstance(md_report, str)
        
        # Save report
        report_path = tmp_path / "test_report.md"
        save_report(results, str(report_path), format_override="md")
        assert report_path.exists()
        
        # Verify report content
        content = report_path.read_text(encoding='utf-8')
        assert len(content) > 0

    def test_workflow_with_json_input(self, tmp_path):
        """Test workflow starting from JSON file."""
        # Create JSON input
        json_data = [
            {
                "id": "coarse",
                "resolution": 1000,
                "parameters": {"pressure": 1.0, "velocity": 10.0},
                "dim": 3
            },
            {
                "id": "medium",
                "resolution": 8000,
                "parameters": {"pressure": 1.1, "velocity": 10.5},
                "dim": 3
            },
            {
                "id": "fine",
                "resolution": 64000,
                "parameters": {"pressure": 1.15, "velocity": 10.75},
                "dim": 3
            }
        ]
        json_file = tmp_path / "input.json"
        with open(json_file, 'w') as f:
            json.dump(json_data, f)
        
        # Load meshes
        from convergence_verification_program.cli import load_meshes_from_json
        meshes = load_meshes_from_json(json_file)
        assert len(meshes) == 3
        
        # Run analysis
        study = ConvergenceStudy(
            meshes=meshes,
            standard=AnalysisStandard.ASME_VV20_2009
        )
        results = study.perform_analysis()
        
        # Verify results
        assert results is not None
        assert len(results["parameters"]) == 2  # pressure and velocity

    def test_workflow_nasa_standard(self, sample_meshes):
        """Test workflow with NASA standard."""
        study = ConvergenceStudy(
            meshes=sample_meshes,
            standard=AnalysisStandard.NASA_CFD2030
        )
        results = study.perform_analysis()
        
        assert results["standard"] == "NASA CFD Vision 2030"
        assert "parameters" in results

    def test_workflow_multiple_parameters(self):
        """Test workflow with multiple parameters."""
        from convergence_verification_program.config import set_strict_mode
        from convergence_verification_program import config
        original_strict = config.STRICT_MODE
        
        try:
            # Disable strict mode to avoid issues with safe_division
            set_strict_mode(False)
            
            # Use values that will produce finite results in analysis
            # Avoid values that might cause division issues
            meshes = [
                MeshData(
                    identifier=f"mesh_{i}",
                    node_count=1000 * (2 ** i),
                    parameters={
                        "pressure": 1.0 + i * 0.05,  # Larger increment to avoid near-zero differences
                        "velocity": 10.0 + i * 0.5,
                        "temperature": 300.0 + i * 5.0
                    },
                    dim=3
                )
                for i in range(3)
            ]
            
            study = ConvergenceStudy(
                meshes=meshes,
                standard=AnalysisStandard.ASME_VV20_2009
            )
            results = study.perform_analysis()
            
            # Should have results for all three parameters
            assert "pressure" in results["parameters"]
            assert "velocity" in results["parameters"]
            assert "temperature" in results["parameters"]
        finally:
            set_strict_mode(original_strict)

