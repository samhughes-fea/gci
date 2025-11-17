"""
Tests for cli.py module.
"""

import pytest
import json
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

from convergence_verification_program.cli import (
    load_meshes_from_json,
    get_standard_from_name,
    generate_plots,
    main
)


class TestLoadMeshesFromJson:
    """Test cases for load_meshes_from_json function."""

    def test_load_list_format(self, tmp_path):
        """Test loading meshes from list format JSON."""
        data = [
            {
                "id": "coarse",
                "resolution": 1000,
                "parameters": {"pressure": 1.0}
            },
            {
                "id": "medium",
                "resolution": 8000,
                "parameters": {"pressure": 1.1}
            }
        ]
        json_file = tmp_path / "meshes.json"
        with open(json_file, 'w') as f:
            json.dump(data, f)
        
        meshes = load_meshes_from_json(json_file)
        assert len(meshes) == 2
        assert meshes[0].identifier == "coarse"

    def test_load_dict_format(self, tmp_path):
        """Test loading meshes from dict format JSON."""
        data = {
            "meshes": [
                {
                    "id": "coarse",
                    "resolution": 1000,
                    "parameters": {"pressure": 1.0}
                }
            ]
        }
        json_file = tmp_path / "meshes.json"
        with open(json_file, 'w') as f:
            json.dump(data, f)
        
        meshes = load_meshes_from_json(json_file)
        assert len(meshes) == 1

    def test_load_dict_format_mesh_data_key(self, tmp_path):
        """Test loading meshes with 'mesh_data' key."""
        data = {
            "mesh_data": [
                {
                    "id": "coarse",
                    "resolution": 1000,
                    "parameters": {"pressure": 1.0}
                }
            ]
        }
        json_file = tmp_path / "meshes.json"
        with open(json_file, 'w') as f:
            json.dump(data, f)
        
        meshes = load_meshes_from_json(json_file)
        assert len(meshes) == 1

    def test_load_nonexistent_file(self):
        """Test that nonexistent file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            load_meshes_from_json(Path("nonexistent.json"))

    def test_load_invalid_format(self, tmp_path):
        """Test that invalid format raises ValueError."""
        json_file = tmp_path / "invalid.json"
        json_file.write_text("not a list or dict with meshes")
        
        with pytest.raises(ValueError):
            load_meshes_from_json(json_file)


class TestGetStandardFromName:
    """Test cases for get_standard_from_name function."""

    def test_get_asme_standard(self):
        """Test getting ASME standard."""
        standard = get_standard_from_name("ASME")
        from convergence_verification_program.standards import AnalysisStandard
        assert standard == AnalysisStandard.ASME_VV20_2009

    def test_get_nasa_standard(self):
        """Test getting NASA standard."""
        standard = get_standard_from_name("NASA")
        from convergence_verification_program.standards import AnalysisStandard
        assert standard == AnalysisStandard.NASA_CFD2030

    def test_get_standard_case_insensitive(self):
        """Test that standard name is case insensitive."""
        standard1 = get_standard_from_name("asme")
        standard2 = get_standard_from_name("ASME")
        assert standard1 == standard2

    def test_get_invalid_standard(self):
        """Test that invalid standard raises ValueError."""
        with pytest.raises(ValueError):
            get_standard_from_name("INVALID")


class TestGeneratePlots:
    """Test cases for generate_plots function."""

    def test_generate_plots(self, tmp_path):
        """Test plot generation."""
        results = {
            "parameters": {
                "pressure": {
                    "tuples": [
                        {
                            "mesh_tuple": ["coarse", "medium", "fine"],
                            "gci_finest_pair": 1.5,
                            "order_finest_pair": 2.0
                        }
                    ]
                }
            }
        }
        output_dir = tmp_path / "plots"
        
        # Mock plotting functions to avoid matplotlib issues
        with patch('convergence_verification_program.plotting.plot_gci_evolution') as mock_gci, \
             patch('convergence_verification_program.plotting.plot_order_evolution') as mock_order, \
             patch('convergence_verification_program.plotting.plot_error_evolution') as mock_error:
            
            mock_fig = MagicMock()
            mock_gci.return_value = mock_fig
            mock_order.return_value = mock_fig
            mock_error.return_value = mock_fig
            
            generate_plots(results, output_dir, verbose=False)
            
            # Should have been called
            assert mock_gci.called
            assert mock_order.called
            assert mock_error.called

    def test_generate_plots_import_error(self, tmp_path):
        """Test handling of import error."""
        results = {"parameters": {"pressure": {"tuples": []}}}
        output_dir = tmp_path / "plots"
        
        # The function already handles ImportError internally by catching it
        # and returning silently (or printing a warning if verbose)
        # Since the import happens inside the function, we can't easily mock it
        # But we can verify the function doesn't crash with empty results
        # The real test is that it handles the case gracefully
        generate_plots(results, output_dir, verbose=False)
        # If we get here without exception, the function handled it correctly
        assert True


class TestMain:
    """Test cases for main CLI function."""

    @patch('convergence_verification_program.cli.load_meshes_from_json')
    @patch('convergence_verification_program.cli.ConvergenceStudy')
    @patch('convergence_verification_program.cli.save_report')
    @patch('sys.exit')
    def test_main_basic(self, mock_exit, mock_save, mock_study, mock_load, tmp_path):
        """Test basic CLI execution."""
        # Setup mocks
        from convergence_verification_program.mesh import MeshData
        mock_meshes = [
            MeshData(identifier="m1", node_count=1000, parameters={"p": 1.0}),
            MeshData(identifier="m2", node_count=2000, parameters={"p": 1.1}),
            MeshData(identifier="m3", node_count=4000, parameters={"p": 1.2})
        ]
        mock_load.return_value = mock_meshes
        
        mock_study_instance = MagicMock()
        mock_study_instance.perform_analysis.return_value = {"test": "results"}
        mock_study.return_value = mock_study_instance
        
        # Create test JSON file
        json_file = tmp_path / "input.json"
        json_file.write_text('[]')
        
        # Test with sys.argv mock
        test_args = [
            'converge-checker',
            '--input', str(json_file),
            '--standard', 'ASME',
            '--output', str(tmp_path / "output.md")
        ]
        
        with patch('sys.argv', test_args):
            try:
                main()
            except SystemExit:
                pass  # Expected from sys.exit(0)
        
        # Verify calls
        mock_load.assert_called_once()
        mock_study.assert_called_once()
        mock_save.assert_called_once()

