"""
Tests for mesh.py module.
"""

import pytest
from pydantic import ValidationError

from convergence_verification_program.mesh import MeshData
from convergence_verification_program.exceptions import ConvergenceAnalysisError


class TestMeshData:
    """Test cases for MeshData class."""

    def test_create_mesh_basic(self):
        """Test creating a basic mesh."""
        mesh = MeshData(
            identifier="test_mesh",
            node_count=1000,
            parameters={"pressure": 1.0, "velocity": 10.0}
        )
        assert mesh.identifier == "test_mesh"
        assert mesh.node_count == 1000
        assert mesh.parameters == {"pressure": 1.0, "velocity": 10.0}
        assert mesh.dim == 3  # Default dimension
        assert mesh.units is None

    def test_create_mesh_with_dimension(self):
        """Test creating a mesh with explicit dimension."""
        mesh = MeshData(
            identifier="2d_mesh",
            node_count=100,
            parameters={"pressure": 1.0},
            dim=2
        )
        assert mesh.dim == 2

    def test_create_mesh_with_units(self):
        """Test creating a mesh with units."""
        mesh = MeshData(
            identifier="mesh_with_units",
            node_count=1000,
            parameters={"pressure": 1.0},
            units={"pressure": "Pa"}
        )
        assert mesh.units == {"pressure": "Pa"}

    def test_node_count_validation_positive(self):
        """Test that node count must be positive."""
        with pytest.raises(ValidationError):
            MeshData(
                identifier="invalid",
                node_count=0,
                parameters={"pressure": 1.0}
            )

    def test_node_count_validation_negative(self):
        """Test that negative node count is rejected."""
        with pytest.raises(ValidationError):
            MeshData(
                identifier="invalid",
                node_count=-100,
                parameters={"pressure": 1.0}
            )

    def test_dimension_validation(self):
        """Test that dimension must be 1, 2, or 3."""
        # Valid dimensions
        for dim in [1, 2, 3]:
            mesh = MeshData(
                identifier=f"mesh_{dim}d",
                node_count=1000,
                parameters={"pressure": 1.0},
                dim=dim
            )
            assert mesh.dim == dim

        # Invalid dimension
        with pytest.raises(ValidationError):
            MeshData(
                identifier="invalid",
                node_count=1000,
                parameters={"pressure": 1.0},
                dim=4
            )

    def test_from_dict(self):
        """Test creating mesh from dictionary."""
        data = {
            "id": "test",
            "resolution": 1000,
            "parameters": {"pressure": 1.0, "velocity": 10.0},
            "dim": 2,
            "units": {"pressure": "Pa"}
        }
        mesh = MeshData.from_dict(data)
        assert mesh.identifier == "test"
        assert mesh.node_count == 1000
        assert mesh.parameters == {"pressure": 1.0, "velocity": 10.0}
        assert mesh.dim == 2
        assert mesh.units == {"pressure": "Pa"}

    def test_from_dict_missing_keys(self):
        """Test that missing required keys raise KeyError."""
        data = {
            "id": "test",
            "resolution": 1000
            # Missing "parameters"
        }
        with pytest.raises(KeyError):
            MeshData.from_dict(data)

    def test_from_dict_invalid_parameters(self):
        """Test that invalid parameters raise ValueError."""
        data = {
            "id": "test",
            "resolution": 1000,
            "parameters": "not_a_dict"  # Should be dict
        }
        with pytest.raises(ValueError):
            MeshData.from_dict(data)

    def test_to_dict(self):
        """Test converting mesh to dictionary."""
        mesh = MeshData(
            identifier="test",
            node_count=1000,
            parameters={"pressure": 1.0},
            dim=2,
            units={"pressure": "Pa"}
        )
        result = mesh.to_dict()
        assert result["identifier"] == "test"
        assert result["node_count"] == 1000
        assert result["parameters"] == {"pressure": 1.0}
        assert result["dim"] == 2
        assert result["units"] == {"pressure": "Pa"}

    def test_to_json(self):
        """Test converting mesh to JSON string."""
        mesh = MeshData(
            identifier="test",
            node_count=1000,
            parameters={"pressure": 1.0}
        )
        json_str = mesh.to_json()
        assert isinstance(json_str, str)
        assert "test" in json_str
        assert "1000" in json_str

    def test_to_json_indent(self):
        """Test JSON formatting with custom indent."""
        mesh = MeshData(
            identifier="test",
            node_count=1000,
            parameters={"pressure": 1.0}
        )
        json_str = mesh.to_json(indent=2)
        # Check that it's properly formatted (has newlines)
        assert "\n" in json_str

