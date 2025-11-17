"""
Tests for study.py module.
"""

import pytest

from convergence_verification_program.study import ConvergenceStudy
from convergence_verification_program.mesh import MeshData
from convergence_verification_program.standards import AnalysisStandard
from convergence_verification_program.exceptions import InvalidRefinementSequenceError


class TestConvergenceStudy:
    """Test cases for ConvergenceStudy class."""

    def test_initialization(self, sample_meshes):
        """Test basic initialization."""
        study = ConvergenceStudy(
            meshes=sample_meshes,
            standard=AnalysisStandard.ASME_VV20_2009
        )
        assert len(study.meshes) == 3
        assert study.validator.standard == AnalysisStandard.ASME_VV20_2009
        assert study.tuple_size == 3  # Default

    def test_initialization_custom_tuple_size(self, sample_meshes):
        """Test initialization with custom tuple size."""
        study = ConvergenceStudy(
            meshes=sample_meshes,
            standard=AnalysisStandard.ASME_VV20_2009,
            tuple_size=2
        )
        assert study.tuple_size == 2

    def test_initialization_insufficient_meshes(self):
        """Test that insufficient meshes raise ValueError."""
        meshes = [
            MeshData(identifier="m1", node_count=1000, parameters={"p": 1.0})
        ]
        with pytest.raises(ValueError):
            ConvergenceStudy(
                meshes=meshes,
                standard=AnalysisStandard.ASME_VV20_2009,
                tuple_size=3
            )

    def test_meshes_sorted(self):
        """Test that meshes are automatically sorted by node count."""
        meshes = [
            MeshData(identifier="fine", node_count=64000, parameters={"p": 1.15}),
            MeshData(identifier="coarse", node_count=1000, parameters={"p": 1.0}),
            MeshData(identifier="medium", node_count=8000, parameters={"p": 1.1})
        ]
        study = ConvergenceStudy(
            meshes=meshes,
            standard=AnalysisStandard.ASME_VV20_2009
        )
        # Should be sorted
        assert study.meshes[0].identifier == "coarse"
        assert study.meshes[1].identifier == "medium"
        assert study.meshes[2].identifier == "fine"

    def test_perform_analysis_basic(self, sample_meshes):
        """Test basic analysis execution."""
        study = ConvergenceStudy(
            meshes=sample_meshes,
            standard=AnalysisStandard.ASME_VV20_2009
        )
        results = study.perform_analysis()
        
        assert results is not None
        assert "standard" in results
        assert "tuple_size" in results
        assert "meshes" in results
        assert "parameters" in results
        assert results["standard"] == "ASME V&V20-2009"

    def test_perform_analysis_with_parameters(self, sample_meshes):
        """Test analysis with multiple parameters."""
        study = ConvergenceStudy(
            meshes=sample_meshes,
            standard=AnalysisStandard.ASME_VV20_2009
        )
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
            MeshData(identifier="m2", node_count=100000, parameters={"p": 1.1}, dim=3),  # Ratio ~4.6, too high
            MeshData(identifier="m3", node_count=200000, parameters={"p": 1.2}, dim=3)
        ]
        study = ConvergenceStudy(
            meshes=meshes,
            standard=AnalysisStandard.ASME_VV20_2009
        )
        # Should raise error during validation (ASME max is 3.0)
        with pytest.raises(InvalidRefinementSequenceError):
            study.perform_analysis()

    def test_perform_analysis_inconsistent_parameters(self):
        """Test that inconsistent parameters raise error."""
        meshes = [
            MeshData(identifier="m1", node_count=1000, parameters={"p": 1.0}),
            MeshData(identifier="m2", node_count=2000, parameters={"p": 1.1, "q": 2.0}),  # Extra param
            MeshData(identifier="m3", node_count=4000, parameters={"p": 1.2})
        ]
        study = ConvergenceStudy(
            meshes=meshes,
            standard=AnalysisStandard.ASME_VV20_2009
        )
        with pytest.raises(Exception):  # Should raise InvalidMeshParameterError
            study.perform_analysis()

    def test_perform_analysis_results_structure(self, sample_meshes):
        """Test that results have correct structure."""
        study = ConvergenceStudy(
            meshes=sample_meshes,
            standard=AnalysisStandard.ASME_VV20_2009
        )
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

    def test_perform_analysis_nasa_standard(self, sample_meshes):
        """Test analysis with NASA standard."""
        study = ConvergenceStudy(
            meshes=sample_meshes,
            standard=AnalysisStandard.NASA_CFD2030
        )
        results = study.perform_analysis()
        assert results["standard"] == "NASA CFD Vision 2030"

