"""
Basic usage example for convergence verification program.

This example demonstrates the simplest workflow for running a convergence analysis.
"""

from convergence_verification_program import MeshData, ConvergenceStudy
from convergence_verification_program.standards import AnalysisStandard
from convergence_verification_program.report import save_report

# Create mesh data for a simple convergence study
# Typically, you would load this from a simulation output file
meshes = [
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

# Create and run convergence study
study = ConvergenceStudy(
    meshes=meshes,
    standard=AnalysisStandard.ASME_VV20_2009,
    tuple_size=3  # Use triplets (default)
)

# Perform analysis
results = study.perform_analysis()

# Save report
save_report(results, "basic_convergence_report.md", format_override="md")

print("Analysis complete! Report saved to basic_convergence_report.md")
print(f"Analyzed {len(results['parameters'])} parameters")
print(f"Used {results['tuple_size']} meshes per sliding window")

