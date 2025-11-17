"""
Performance tests for the convergence verification program.
"""

import pytest
import time
from convergence_verification_program import ConvergenceStudy, MeshData, AnalysisStandard


class TestPerformance:
    """Performance and scalability tests."""

    def test_large_mesh_sequence(self, large_mesh_sequence):
        """Test performance with a large sequence of meshes."""
        start_time = time.time()
        
        study = ConvergenceStudy(
            meshes=large_mesh_sequence,
            standard=AnalysisStandard.ASME_VV20_2009
        )
        results = study.perform_analysis()
        
        elapsed_time = time.time() - start_time
        
        # Should complete in reasonable time (adjust threshold as needed)
        assert elapsed_time < 30.0, f"Analysis took {elapsed_time:.2f}s, expected < 30s"
        
        # Verify results are correct
        assert results is not None
        assert "parameters" in results

    def test_many_parameters(self):
        """Test performance with many parameters."""
        # Create meshes with many parameters
        num_params = 50
        meshes = [
            MeshData(
                identifier=f"mesh_{i}",
                node_count=1000 * (2 ** i),
                parameters={f"param_{j}": 1.0 + i * 0.01 + j * 0.001 
                           for j in range(num_params)},
                dim=3
            )
            for i in range(3)
        ]
        
        start_time = time.time()
        
        study = ConvergenceStudy(
            meshes=meshes,
            standard=AnalysisStandard.ASME_VV20_2009
        )
        results = study.perform_analysis()
        
        elapsed_time = time.time() - start_time
        
        # Should complete in reasonable time
        assert elapsed_time < 10.0, f"Analysis took {elapsed_time:.2f}s, expected < 10s"
        
        # Verify all parameters were processed
        assert len(results["parameters"]) == num_params

    def test_memory_efficiency(self, large_mesh_sequence):
        """Test that memory usage is reasonable."""
        import sys
        
        # Get initial memory (rough estimate)
        initial_size = sys.getsizeof(large_mesh_sequence)
        
        study = ConvergenceStudy(
            meshes=large_mesh_sequence,
            standard=AnalysisStandard.ASME_VV20_2009
        )
        results = study.perform_analysis()
        
        # Results should not be excessively large
        results_size = sys.getsizeof(str(results))
        
        # Results should be reasonable compared to input
        # (this is a rough check - actual memory usage depends on many factors)
        assert results_size < 10 * 1024 * 1024, "Results seem excessively large"

    @pytest.mark.slow
    def test_very_large_sequence(self):
        """Test with a very large mesh sequence (marked as slow)."""
        # Create 20 meshes
        meshes = [
            MeshData(
                identifier=f"mesh_{i}",
                node_count=1000 * (2 ** i),
                parameters={"pressure": 1.0 + i * 0.01},
                dim=3
            )
            for i in range(20)
        ]
        
        start_time = time.time()
        
        study = ConvergenceStudy(
            meshes=meshes,
            standard=AnalysisStandard.ASME_VV20_2009,
            tuple_size=3
        )
        results = study.perform_analysis()
        
        elapsed_time = time.time() - start_time
        
        # Should complete, though may take longer
        assert elapsed_time < 60.0, f"Analysis took {elapsed_time:.2f}s, expected < 60s"
        assert results is not None

