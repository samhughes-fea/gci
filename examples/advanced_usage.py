"""
Advanced usage example for convergence verification program.

This example demonstrates:
- Custom tuple sizes
- Multiple parameters
- Different standards
- Plot generation
"""

from convergence_verification_program import MeshData, ConvergenceStudy
from convergence_verification_program.standards import AnalysisStandard
from convergence_verification_program.report import save_report, save_report_pdf
from convergence_verification_program.plotting import (
    plot_gci_evolution,
    plot_order_evolution,
    plot_error_evolution
)
import matplotlib.pyplot as plt

# Create a larger mesh sequence (5 meshes)
meshes = [
    MeshData(
        identifier=f"mesh_{i}",
        node_count=int(1000 * (2 ** i)),
        parameters={
            "pressure": 1.0 + i * 0.02,
            "velocity": 10.0 + i * 0.1,
            "temperature": 300.0 + i * 1.0
        },
        dim=3,
        units={
            "pressure": "Pa",
            "velocity": "m/s",
            "temperature": "K"
        }
    )
    for i in range(5)
]

# Run analysis with ASME standard
print("Running analysis with ASME V&V20-2009 standard...")
study_asme = ConvergenceStudy(
    meshes=meshes,
    standard=AnalysisStandard.ASME_VV20_2009,
    tuple_size=3  # Sliding window of 3 meshes
)
results_asme = study_asme.perform_analysis()

# Save reports in different formats
save_report(results_asme, "advanced_report.txt", format_override="txt")
save_report(results_asme, "advanced_report.md", format_override="md")
save_report(results_asme, "advanced_report.tex", format_override="latex")

# Try PDF (requires weasyprint)
try:
    save_report_pdf(results_asme, "advanced_report.pdf")
    print("PDF report generated successfully")
except ImportError:
    print("PDF generation requires: pip install -e '.[pdf]'")

# Generate plots for each parameter
for param_name in results_asme["parameters"]:
    print(f"\nGenerating plots for parameter: {param_name}")
    
    # GCI evolution
    fig1 = plot_gci_evolution(results_asme, param_name)
    fig1.savefig(f"{param_name}_gci_evolution.png", dpi=300, bbox_inches='tight')
    plt.close(fig1)
    
    # Order evolution
    fig2 = plot_order_evolution(results_asme, param_name)
    fig2.savefig(f"{param_name}_order_evolution.png", dpi=300, bbox_inches='tight')
    plt.close(fig2)
    
    # Error evolution
    fig3 = plot_error_evolution(results_asme, param_name)
    fig3.savefig(f"{param_name}_error_evolution.png", dpi=300, bbox_inches='tight')
    plt.close(fig3)

print("\nAdvanced analysis complete!")
print(f"Generated reports and plots for {len(results_asme['parameters'])} parameters")

