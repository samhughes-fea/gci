"""
Standards comparison example.

This example demonstrates how to compare results using different convergence standards.
"""

from gci import MeshData, ConvergenceStudy
from gci.standards import AnalysisStandard, StandardRegistry
from gci.report import save_report

# Create sample mesh data
meshes = [
    MeshData(
        identifier="coarse",
        node_count=1000,
        parameters={"pressure": 1.0},
        dim=3
    ),
    MeshData(
        identifier="medium",
        node_count=8000,
        parameters={"pressure": 1.1},
        dim=3
    ),
    MeshData(
        identifier="fine",
        node_count=64000,
        parameters={"pressure": 1.15},
        dim=3
    ),
]

# A custom standard with your own limits: here a more cautious safety factor.
StandardRegistry.register_custom_standard(
    "cautious",
    {
        "min_refinement": 1.3,
        "max_refinement": 3.0,
        "asymptotic_ratio": 0.3,
        "safety_factor": 3.0,
        "order_tolerance": 0.1,
    },
)

# Compare the ASME standard with it
standards = [
    (AnalysisStandard.ASME_VV20_2009, "ASME"),
    (AnalysisStandard.CUSTOM, "Custom")
]

results_comparison = {}

for standard, name in standards:
    print(f"\nRunning analysis with {name} standard...")
    study = ConvergenceStudy(meshes=meshes, standard=standard)
    results = study.perform_analysis()
    results_comparison[name] = results
    
    # Save individual reports
    save_report(
        results,
        f"comparison_{name.lower()}_report.md",
        format_override="md"
    )
    
    # Print key metrics
    for param_name, param_data in results["parameters"].items():
        tuples = param_data.get("tuples", [])
        if tuples:
            first_tuple = tuples[0]
            if "error" not in first_tuple:
                print(f"  {param_name}:")
                print(f"    Order: {first_tuple.get('order_finest_pair', 'N/A')}")
                print(f"    GCI: {first_tuple.get('gci_finest_pair', 'N/A')}%")
                print(f"    Convergence: {first_tuple.get('convergence_type', 'N/A')}")

# Print comparison summary
print("\n" + "="*50)
print("Standards Comparison Summary")
print("="*50)

for standard, name in standards:
    results = results_comparison[name]
    print(f"\n{name} Standard:")
    print(f"  Safety Factor: {StandardRegistry.get_parameters(standard).safety_factor}")
    for param_name, param_data in results["parameters"].items():
        tuples = param_data.get("tuples", [])
        if tuples and "error" not in tuples[0]:
            print(f"  {param_name}:")
            print(f"    Order: {tuples[0].get('order_finest_pair', 'N/A')}")
            print(f"    GCI: {tuples[0].get('gci_finest_pair', 'N/A')}%")

print("\nComparison complete! Check individual reports for details.")

