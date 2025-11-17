"""
Command-line interface for convergence verification program.

Provides a CLI for running convergence analysis on mesh data from JSON files
and generating reports in various formats.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from .mesh import MeshData
from .study import ConvergenceStudy
from .standards import AnalysisStandard, StandardRegistry
from .report import save_report, save_report_pdf
from .config import configure_logging, set_strict_mode


def load_meshes_from_json(json_path: Path) -> List[MeshData]:
    """Load mesh data from a JSON file."""
    if not json_path.exists():
        raise FileNotFoundError(f"JSON file not found: {json_path}")
    
    with open(json_path, 'r') as f:
        data = json.load(f)
    
    if isinstance(data, list):
        return [MeshData.from_dict(item) for item in data]
    elif isinstance(data, dict):
        mesh_list = data.get('meshes') or data.get('mesh_data')
        if not isinstance(mesh_list, list):
            raise ValueError("Mesh data must be a list")
        return [MeshData.from_dict(item) for item in mesh_list]
    else:
        raise ValueError("JSON must be a list of meshes or a dict with 'meshes'/'mesh_data' key")


def get_standard_from_name(standard_name: str) -> AnalysisStandard:
    """Convert a standard name string to AnalysisStandard enum."""
    standard_name_upper = standard_name.upper()
    
    if standard_name_upper in ("ASME", "ASME_VV20", "ASME_VV20_2009"):
        return AnalysisStandard.ASME_VV20_2009
    elif standard_name_upper in ("NASA", "NASA_CFD2030", "CFD2030"):
        return AnalysisStandard.NASA_CFD2030
    elif standard_name_upper == "CUSTOM":
        return AnalysisStandard.CUSTOM
    else:
        try:
            return AnalysisStandard[standard_name_upper]
        except KeyError:
            raise ValueError(f"Unknown standard: {standard_name}. Supported: ASME, NASA, CUSTOM")


def generate_plots(results: dict, output_dir: Path, verbose: bool = False) -> None:
    """Generate plot files for all parameters in results."""
    try:
        from .plotting import plot_gci_evolution, plot_order_evolution, plot_error_evolution
    except ImportError:
        if verbose:
            print("Warning: Plotting module not available")
        return
    
    output_dir.mkdir(parents=True, exist_ok=True)
    parameters = results.get('parameters', {})
    
    for param_name in parameters:
        if verbose:
            print(f"Generating plots for parameter: {param_name}")
        
        try:
            for plot_func, suffix in [(plot_gci_evolution, 'gci_evolution'),
                                     (plot_order_evolution, 'order_evolution'),
                                     (plot_error_evolution, 'error_evolution')]:
                fig = plot_func(results, param_name)
                fig.savefig(output_dir / f"{param_name}_{suffix}.png", dpi=300, bbox_inches='tight')
                fig.close()
        except Exception as e:
            if verbose:
                print(f"  Warning: Failed to generate plots for {param_name}: {e}")


def main() -> None:
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        description="Convergence Verification Program - Command Line Interface",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument('--input', '-i', type=str, required=True, help='Path to JSON file containing mesh data')
    parser.add_argument('--standard', '-s', type=str, default='ASME', help='Convergence standard (ASME, NASA, CUSTOM)')
    parser.add_argument('--output', '-o', type=str, default=None, help='Output file path')
    parser.add_argument('--format', '-f', type=str, choices=['txt', 'md', 'pdf', 'latex'], default='md', help='Output format')
    parser.add_argument('--tuple-size', '-t', type=int, default=3, help='Number of meshes per tuple')
    parser.add_argument('--plots', '-p', action='store_true', help='Generate plot files')
    parser.add_argument('--plot-dir', type=str, default='plots', help='Directory for plot output')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose output')
    parser.add_argument('--enable-logging', action='store_true', help='Enable detailed log file output')
    parser.add_argument('--log-file', type=str, default='convergence_analysis.log', help='Path to log file')
    parser.add_argument('--strict-mode', action='store_true', help='Enable strict mode')
    
    args = parser.parse_args()
    
    if args.enable_logging:
        configure_logging(enabled=True, log_file=args.log_file)
    if args.strict_mode:
        set_strict_mode(strict=True)
    
    try:
        json_path = Path(args.input)
        if args.verbose:
            print(f"Loading meshes from: {json_path}")
        
        meshes = load_meshes_from_json(json_path)
        
        standard = get_standard_from_name(args.standard)
        study = ConvergenceStudy(meshes=meshes, standard=standard, tuple_size=args.tuple_size)
        
        if args.verbose:
            print("Running convergence analysis...")
        
        results = study.perform_analysis()
        
        if args.output:
            output_path = Path(args.output)
        else:
            extension = 'pdf' if args.format == 'pdf' else args.format
            output_path = json_path.parent / f"{json_path.stem}_report.{extension}"
        
        if args.format == 'pdf':
            save_report_pdf(results, str(output_path))
        else:
            save_report(results, str(output_path), format_override=args.format)
        
        if args.verbose:
            print(f"Report saved: {output_path}")
        
        if args.plots:
            generate_plots(results, Path(args.plot_dir), verbose=args.verbose)
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
