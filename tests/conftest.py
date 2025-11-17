"""
Pytest configuration and fixtures for convergence verification program tests.
"""

import pytest
import numpy as np
from pathlib import Path
from typing import List

from convergence_verification_program.mesh import MeshData
from convergence_verification_program.standards import AnalysisStandard, StandardParameters, StandardValidator
from convergence_verification_program.config import (
    STRICT_MODE, ENABLE_LOGGING, LOG_FILE,
    set_strict_mode, configure_logging
)


@pytest.fixture
def sample_meshes() -> List[MeshData]:
    """Create a sample set of 3 meshes for testing."""
    return [
        MeshData(
            identifier="coarse",
            node_count=1000,
            parameters={"pressure": 1.0, "velocity": 10.0},
            dim=3
        ),
        MeshData(
            identifier="medium",
            node_count=8000,
            parameters={"pressure": 1.1, "velocity": 10.5},
            dim=3
        ),
        MeshData(
            identifier="fine",
            node_count=64000,
            parameters={"pressure": 1.15, "velocity": 10.75},
            dim=3
        ),
    ]


@pytest.fixture
def sample_meshes_2d() -> List[MeshData]:
    """Create a sample set of 2D meshes for testing."""
    return [
        MeshData(
            identifier="coarse_2d",
            node_count=100,
            parameters={"pressure": 1.0},
            dim=2
        ),
        MeshData(
            identifier="medium_2d",
            node_count=400,
            parameters={"pressure": 1.1},
            dim=2
        ),
        MeshData(
            identifier="fine_2d",
            node_count=1600,
            parameters={"pressure": 1.15},
            dim=2
        ),
    ]


@pytest.fixture
def large_mesh_sequence() -> List[MeshData]:
    """Create a larger sequence of meshes for performance testing."""
    meshes = []
    base_count = 1000
    for i in range(10):
        mesh = MeshData(
            identifier=f"mesh_{i}",
            node_count=int(base_count * (2 ** i)),
            parameters={"pressure": 1.0 + i * 0.01, "velocity": 10.0 + i * 0.1},
            dim=3
        )
        meshes.append(mesh)
    return meshes


@pytest.fixture
def invalid_meshes() -> List[MeshData]:
    """Create meshes with invalid properties for error testing."""
    return [
        MeshData(
            identifier="mesh1",
            node_count=1000,
            parameters={"pressure": 1.0},
            dim=3
        ),
        MeshData(
            identifier="mesh2",
            node_count=2000,
            parameters={"pressure": 1.1, "extra_param": 5.0},  # Inconsistent parameters
            dim=3
        ),
    ]


@pytest.fixture
def asme_standard_params() -> StandardParameters:
    """Get ASME V&V20-2009 standard parameters."""
    return StandardRegistry.get_parameters(AnalysisStandard.ASME_VV20_2009)


@pytest.fixture
def nasa_standard_params() -> StandardParameters:
    """Get NASA CFD2030 standard parameters."""
    return StandardRegistry.get_parameters(AnalysisStandard.NASA_CFD2030)


@pytest.fixture
def standard_validator() -> StandardValidator:
    """Create a standard validator for ASME standard."""
    return StandardValidator.from_standard(AnalysisStandard.ASME_VV20_2009)


@pytest.fixture
def sample_mesh_json_path(tmp_path) -> Path:
    """Create a temporary JSON file with sample mesh data."""
    import json
    data = [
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
        },
    ]
    json_path = tmp_path / "test_meshes.json"
    with open(json_path, 'w') as f:
        json.dump(data, f)
    return json_path


@pytest.fixture(autouse=True)
def reset_config():
    """Reset configuration to defaults before each test."""
    original_strict = STRICT_MODE
    original_logging = ENABLE_LOGGING
    yield
    set_strict_mode(original_strict)
    configure_logging(enabled=original_logging, log_file=LOG_FILE)


# Import StandardRegistry for fixtures
from convergence_verification_program.standards import StandardRegistry

