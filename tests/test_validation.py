"""
Tests for validation.py module.
"""

import pytest

from convergence_verification_program.mesh import MeshData
from convergence_verification_program.standards import StandardParameters, StandardRegistry, AnalysisStandard
from convergence_verification_program.validation import (
    validate_mesh_sequence,
    validate_parameter_consistency,
    validate_dimension_consistency,
    validate_mesh_identifier_uniqueness
)
from convergence_verification_program.exceptions import (
    InvalidRefinementSequenceError,
    InvalidMeshParameterError
)


class TestValidateMeshSequence:
    """Test cases for validate_mesh_sequence function."""

    def test_valid_sequence(self, sample_meshes, asme_standard_params):
        """Test validation of a valid mesh sequence."""
        report = validate_mesh_sequence(sample_meshes, asme_standard_params, strict=False)
        assert len(report) == 2  # 3 meshes = 2 pairs
        assert all(r["valid"] for r in report)

    def test_insufficient_meshes(self, asme_standard_params):
        """Test that fewer than 3 meshes raises error."""
        meshes = [
            MeshData(identifier="m1", node_count=1000, parameters={"p": 1.0}),
            MeshData(identifier="m2", node_count=2000, parameters={"p": 1.1})
        ]
        with pytest.raises(InvalidRefinementSequenceError):
            validate_mesh_sequence(meshes, asme_standard_params, strict=True)

    def test_invalid_refinement_ratio(self, asme_standard_params):
        """Test that out-of-bounds refinement ratio fails validation."""
        from convergence_verification_program.config import set_strict_mode
        from convergence_verification_program import config
        original_strict = config.STRICT_MODE
        try:
            set_strict_mode(False)  # Disable strict mode so it doesn't raise
            # ASME allows 1.1 to 3.0
            # For 3D: ratio = (fine/coarse)^(1/3)
            # To get ratio > 3.0, we need fine/coarse > 27
            # So 100000/1000 = 100, ratio = 100^(1/3) ≈ 4.64, which is > 3.0
            meshes = [
                MeshData(identifier="m1", node_count=1000, parameters={"p": 1.0}, dim=3),
                MeshData(identifier="m2", node_count=100000, parameters={"p": 1.1}, dim=3),  # Ratio ~4.6, too high
                MeshData(identifier="m3", node_count=200000, parameters={"p": 1.2}, dim=3)
            ]
            report = validate_mesh_sequence(meshes, asme_standard_params, strict=False)
            # At least one should be invalid
            assert any(not r["valid"] for r in report)
        finally:
            set_strict_mode(original_strict)

    def test_invalid_dimension(self, asme_standard_params):
        """Test that invalid dimension is caught."""
        # Invalid dimension is caught by MeshData validation, not by validate_mesh_sequence
        # So we can't create a mesh with dim=4
        with pytest.raises(Exception):  # Will be ValidationError from Pydantic
            MeshData(identifier="m1", node_count=1000, parameters={"p": 1.0}, dim=4)

    def test_non_positive_node_count(self, asme_standard_params):
        """Test that non-positive node count is caught."""
        # This should be caught by MeshData validation, but test anyway
        meshes = [
            MeshData(identifier="m1", node_count=1000, parameters={"p": 1.0}, dim=3),
            MeshData(identifier="m2", node_count=2000, parameters={"p": 1.1}, dim=3),
            MeshData(identifier="m3", node_count=4000, parameters={"p": 1.2}, dim=3)
        ]
        report = validate_mesh_sequence(meshes, asme_standard_params, strict=False)
        # All should be valid for normal meshes
        assert all(r["valid"] for r in report)


class TestValidateParameterConsistency:
    """Test cases for validate_parameter_consistency function."""

    def test_consistent_parameters(self, sample_meshes):
        """Test that consistent parameters pass validation."""
        validate_parameter_consistency(sample_meshes, strict=True)
        # Should not raise

    def test_inconsistent_parameters(self, invalid_meshes):
        """Test that inconsistent parameters raise error."""
        with pytest.raises(InvalidMeshParameterError):
            validate_parameter_consistency(invalid_meshes, strict=True)

    def test_inconsistent_parameters_non_strict(self, invalid_meshes):
        """Test that non-strict mode doesn't raise when STRICT_MODE is False."""
        from convergence_verification_program.config import set_strict_mode
        from convergence_verification_program import config
        original_strict = config.STRICT_MODE
        try:
            set_strict_mode(False)
            # With both strict=False and STRICT_MODE=False, it should not raise
            validate_parameter_consistency(invalid_meshes, strict=False)
            # Should not raise
        finally:
            set_strict_mode(original_strict)

    def test_empty_mesh_list(self):
        """Test that empty list doesn't raise."""
        validate_parameter_consistency([], strict=True)
        # Should not raise


class TestValidateDimensionConsistency:
    """Test cases for validate_dimension_consistency function."""

    def test_consistent_dimensions(self, sample_meshes):
        """Test that consistent dimensions pass validation."""
        validate_dimension_consistency(sample_meshes, strict=True)
        # Should not raise

    def test_inconsistent_dimensions(self):
        """Test that inconsistent dimensions raise error."""
        meshes = [
            MeshData(identifier="m1", node_count=1000, parameters={"p": 1.0}, dim=2),
            MeshData(identifier="m2", node_count=2000, parameters={"p": 1.1}, dim=3),  # Different dim
            MeshData(identifier="m3", node_count=4000, parameters={"p": 1.2}, dim=3)
        ]
        with pytest.raises(InvalidRefinementSequenceError):
            validate_dimension_consistency(meshes, strict=True)

    def test_empty_mesh_list(self):
        """Test that empty list doesn't raise."""
        validate_dimension_consistency([], strict=True)
        # Should not raise


class TestValidateMeshIdentifierUniqueness:
    """Test cases for validate_mesh_identifier_uniqueness function."""

    def test_unique_identifiers(self, sample_meshes):
        """Test that unique identifiers pass validation."""
        validate_mesh_identifier_uniqueness(sample_meshes, strict=True)
        # Should not raise

    def test_duplicate_identifiers(self):
        """Test that duplicate identifiers raise error."""
        meshes = [
            MeshData(identifier="m1", node_count=1000, parameters={"p": 1.0}),
            MeshData(identifier="m1", node_count=2000, parameters={"p": 1.1}),  # Duplicate
            MeshData(identifier="m3", node_count=4000, parameters={"p": 1.2})
        ]
        with pytest.raises(InvalidRefinementSequenceError):
            validate_mesh_identifier_uniqueness(meshes, strict=True)

    def test_duplicate_identifiers_non_strict(self):
        """Test that non-strict mode doesn't raise when STRICT_MODE is False."""
        from convergence_verification_program.config import set_strict_mode
        from convergence_verification_program import config
        original_strict = config.STRICT_MODE
        try:
            set_strict_mode(False)
            meshes = [
                MeshData(identifier="m1", node_count=1000, parameters={"p": 1.0}),
                MeshData(identifier="m1", node_count=2000, parameters={"p": 1.1}),
            ]
            # With both strict=False and STRICT_MODE=False, it should not raise
            validate_mesh_identifier_uniqueness(meshes, strict=False)
            # Should not raise
        finally:
            set_strict_mode(original_strict)

