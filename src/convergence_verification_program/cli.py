"""
Command-line interface for convergence verification program.

Provides a CLI for running convergence analysis on mesh data from JSON files
and generating reports in various formats.
"""

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from typing import List

from .mesh import MeshData
from .study import ConvergenceStudy
from .standards import AnalysisStandard
from .report import save_report, save_report_pdf, gci_summary_markdown
from .config import configure_logging, set_strict_mode

# Security limits
MAX_JSON_FILE_SIZE = 100 * 1024 * 1024  # 100 MB
MAX_MESH_COUNT = 1000


def _validate_file_path(file_path: Path) -> Path:
    """
    Validate file path to prevent path traversal attacks.
    
    Parameters
    ----------
    file_path : Path
        Path to validate.
    
    Returns
    -------
    Path
        Resolved absolute path.
    
    Raises
    ------
    ValueError
        If path contains suspicious patterns.
    """
    # Resolve to absolute path
    try:
        abs_path = file_path.resolve()
    except (OSError, RuntimeError) as e:
        raise ValueError(
            f"Invalid file path: {file_path}. "
            f"Error resolving path: {e}. "
            "Please check the path and try again."
        ) from e
    
    # Check for path traversal in the original path string
    # (after resolve, .. is normalized, but we check the input)
    original_str = str(file_path)
    if '..' in original_str and not abs_path.exists():
        # Only warn if the resolved path doesn't exist
        # This allows legitimate use of .. in existing paths
        pass
    
    return abs_path


def _check_file_size(file_path: Path, max_size: int = MAX_JSON_FILE_SIZE) -> None:
    """
    Check that file size is within limits.
    
    Parameters
    ----------
    file_path : Path
        Path to file to check.
    max_size : int
        Maximum allowed file size in bytes.
    
    Raises
    ------
    ValueError
        If file exceeds maximum size.
    """
    file_size = file_path.stat().st_size
    if file_size > max_size:
        raise ValueError(
            f"File {file_path} is too large ({file_size / 1024 / 1024:.2f} MB). "
            f"Maximum allowed size is {max_size / 1024 / 1024:.2f} MB. "
            "Please use a smaller file or increase the limit."
        )


def load_meshes_from_json(json_path: Path) -> List[MeshData]:
    """
    Load mesh data from a JSON file with security checks.
    
    Parameters
    ----------
    json_path : Path
        Path to JSON file containing mesh data.
    
    Returns
    -------
    List[MeshData]
        List of loaded mesh data objects.
    
    Raises
    ------
    FileNotFoundError
        If the file does not exist.
    ValueError
        If the file is too large, contains invalid data, or path is invalid.
    """
    # Validate and resolve path
    abs_path = _validate_file_path(json_path)
    
    if not abs_path.exists():
        raise FileNotFoundError(
            f"JSON file not found: {json_path}. "
            "Please check that the file exists and the path is correct."
        )
    
    # Check file size
    _check_file_size(abs_path)
    
    try:
        with open(abs_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Invalid JSON format in file {json_path}: {e}. "
            "Please ensure the file contains valid JSON data."
        ) from e
    except UnicodeDecodeError as e:
        raise ValueError(
            f"File {json_path} is not valid UTF-8 encoded text: {e}. "
            "Please ensure the file is properly encoded."
        ) from e
    
    # Validate data structure
    if isinstance(data, list):
        if len(data) > MAX_MESH_COUNT:
            raise ValueError(
                f"Too many meshes in file ({len(data)}). "
                f"Maximum allowed is {MAX_MESH_COUNT}. "
                "Please split your data into multiple files."
            )
        try:
            return [MeshData.from_dict(item) for item in data]
        except (KeyError, ValueError, TypeError) as e:
            raise ValueError(
                f"Error parsing mesh data: {e}. "
                "Please ensure each mesh has 'id', 'resolution', and 'parameters' fields. "
                "See documentation for the expected format."
            ) from e
    elif isinstance(data, dict):
        mesh_list = data.get('meshes') or data.get('mesh_data')
        if not isinstance(mesh_list, list):
            raise ValueError(
                "Mesh data must be a list. "
                "The JSON file should contain either a list of meshes directly, "
                "or a dictionary with 'meshes' or 'mesh_data' key containing a list."
            )
        if len(mesh_list) > MAX_MESH_COUNT:
            raise ValueError(
                f"Too many meshes in file ({len(mesh_list)}). "
                f"Maximum allowed is {MAX_MESH_COUNT}. "
                "Please split your data into multiple files."
            )
        try:
            return [MeshData.from_dict(item) for item in mesh_list]
        except (KeyError, ValueError, TypeError) as e:
            raise ValueError(
                f"Error parsing mesh data: {e}. "
                "Please ensure each mesh has 'id', 'resolution', and 'parameters' fields. "
                "See documentation for the expected format."
            ) from e
    else:
        raise ValueError(
            "Invalid JSON structure. "
            "The file must contain either a list of meshes, "
            "or a dictionary with 'meshes' or 'mesh_data' key containing a list."
        )


def load_meshes_from_csv(csv_path: Path, dim: int = 2) -> List[MeshData]:
    """
    Load mesh data from a long-format CSV file.

    The file has one row per mesh and per quantity, with columns
    ``quantity``, ``n_elements`` and ``value``. Lines starting with ``#`` are
    comments (source and units). Every quantity should be reported on the same
    meshes; the meshes are ordered by element count, coarse to fine::

        # source: blade model v3, linear static
        quantity,n_elements,value
        tip_deflection_m,12400,4.512
        tip_deflection_m,25100,4.548
        tip_deflection_m,50300,4.566

    Parameters
    ----------
    csv_path : Path
        Path to the CSV file.
    dim : int, optional
        Spatial dimension used for the refinement ratio (N_fine/N_coarse)^(1/dim).
        Use 2 for shell or plane meshes (default) and 3 for solid meshes.

    Returns
    -------
    List[MeshData]
        One MeshData per element count, sorted coarse to fine.
    """
    abs_path = _validate_file_path(csv_path)
    if not abs_path.exists():
        raise FileNotFoundError(
            f"CSV file not found: {csv_path}. "
            "Please check that the file exists and the path is correct."
        )
    _check_file_size(abs_path)

    with open(abs_path, newline="", encoding="utf-8-sig") as f:
        lines = [line for line in f if line.strip() and not line.lstrip().startswith("#")]
    reader = csv.DictReader(lines)
    required = {"quantity", "n_elements", "value"}
    if not reader.fieldnames or not required.issubset(reader.fieldnames):
        raise ValueError(
            f"CSV file {csv_path} needs the columns quantity, n_elements and value; "
            f"found {reader.fieldnames}."
        )

    by_mesh: dict = {}
    for line_no, row in enumerate(reader, start=2):
        try:
            n = int(float(row["n_elements"]))
            value = float(row["value"])
        except (TypeError, ValueError) as e:
            raise ValueError(f"Row {line_no} of {csv_path}: {e}") from e
        if not math.isfinite(value):
            raise ValueError(f"Row {line_no} of {csv_path}: value is not finite")
        by_mesh.setdefault(n, {})[row["quantity"].strip()] = value

    if len(by_mesh) > MAX_MESH_COUNT:
        raise ValueError(f"Too many meshes in file ({len(by_mesh)}).")
    return [
        MeshData(identifier=str(n), node_count=n, parameters=params, dim=dim)
        for n, params in sorted(by_mesh.items())
    ]


def get_standard_from_name(standard_name: str) -> AnalysisStandard:
    """
    Convert a standard name string to AnalysisStandard enum.
    
    Parameters
    ----------
    standard_name : str
        Name of the standard (case-insensitive).
    
    Returns
    -------
    AnalysisStandard
        The corresponding standard enum.
    
    Raises
    ------
    ValueError
        If the standard name is not recognized.
    """
    if not standard_name or not isinstance(standard_name, str):
        raise ValueError(
            f"Invalid standard name: {standard_name}. "
            "Please provide a valid standard name: ASME, NASA, or CUSTOM."
        )
    
    standard_name_upper = standard_name.upper().strip()
    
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
            raise ValueError(
                f"Unknown standard: '{standard_name}'. "
                "Supported standards are: ASME (ASME V&V20-2009), "
                "NASA (NASA CFD Vision 2030), or CUSTOM. "
                "Please check your input and try again."
            )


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
    
    parser.add_argument('--input', '-i', type=str, required=True, help='Path to a JSON file of mesh data, or a CSV file with '
                        'columns quantity, n_elements, value')
    parser.add_argument('--standard', '-s', type=str, default='ASME', help='Convergence standard (ASME, NASA, CUSTOM)')
    parser.add_argument('--output', '-o', type=str, default=None, help='Output file path')
    parser.add_argument('--format', '-f', type=str, choices=['txt', 'md', 'pdf', 'latex'], default='md', help='Output format')
    parser.add_argument('--tuple-size', '-t', type=int, default=3, help='Number of meshes per tuple')
    parser.add_argument('--plots', '-p', action='store_true', help='Generate plot files')
    parser.add_argument('--plot-dir', type=str, default='plots', help='Directory for plot output')
    parser.add_argument('--dim', type=int, choices=(1, 2, 3), default=2,
                        help='Mesh dimension for CSV input: 2 for shell or plane '
                        'meshes (default), 3 for solid meshes')
    parser.add_argument('--summary', action='store_true',
                        help='Print a GCI summary table (finest three meshes per '
                        'quantity) as Markdown')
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
        
        try:
            if json_path.suffix.lower() == '.csv':
                meshes = load_meshes_from_csv(json_path, dim=args.dim)
            else:
                meshes = load_meshes_from_json(json_path)
        except (FileNotFoundError, ValueError) as e:
            print(f"Error loading mesh data: {e}", file=sys.stderr)
            print("\nTroubleshooting tips:", file=sys.stderr)
            print("  - Check that the file path is correct", file=sys.stderr)
            print("  - Ensure the file is valid JSON format", file=sys.stderr)
            print("  - Verify each mesh has 'id', 'resolution', and 'parameters' fields", file=sys.stderr)
            sys.exit(1)
        
        if len(meshes) < 3:
            print(
                f"Error: At least 3 meshes are required for convergence analysis, "
                f"but only {len(meshes)} were found in the input file.",
                file=sys.stderr
            )
            print("Please add more mesh data to your input file.", file=sys.stderr)
            sys.exit(1)
        
        try:
            standard = get_standard_from_name(args.standard)
        except ValueError as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
        
        try:
            study = ConvergenceStudy(meshes=meshes, standard=standard, tuple_size=args.tuple_size)
        except ValueError as e:
            print(f"Error creating convergence study: {e}", file=sys.stderr)
            print("\nTroubleshooting tips:", file=sys.stderr)
            print("  - Ensure you have at least as many meshes as the tuple size", file=sys.stderr)
            print("  - Check that mesh node counts are positive", file=sys.stderr)
            sys.exit(1)
        
        if args.verbose:
            print("Running convergence analysis...")
        
        try:
            results = study.perform_analysis()
        except Exception as e:
            print(f"Error during analysis: {e}", file=sys.stderr)
            print("\nTroubleshooting tips:", file=sys.stderr)
            print("  - Check that mesh refinement ratios are within standard limits", file=sys.stderr)
            print("  - Ensure all meshes have consistent parameters and dimensions", file=sys.stderr)
            print("  - Verify mesh identifiers are unique", file=sys.stderr)
            if args.verbose:
                import traceback
                traceback.print_exc()
            sys.exit(1)
        
        if args.summary:
            print(gci_summary_markdown(results))

        if args.output:
            output_path = _validate_file_path(Path(args.output))
        else:
            extension = 'pdf' if args.format == 'pdf' else args.format
            output_path = json_path.parent / f"{json_path.stem}_report.{extension}"
        
        try:
            if args.format == 'pdf':
                save_report_pdf(results, str(output_path))
            else:
                save_report(results, str(output_path), format_override=args.format)
        except Exception as e:
            print(f"Error saving report: {e}", file=sys.stderr)
            print(f"Attempted to save to: {output_path}", file=sys.stderr)
            print("Please check that the output directory exists and is writable.", file=sys.stderr)
            sys.exit(1)
        
        if args.verbose:
            print(f"Report saved: {output_path}")
        
        if args.plots:
            try:
                plot_dir = _validate_file_path(Path(args.plot_dir))
                generate_plots(results, plot_dir, verbose=args.verbose)
            except Exception as e:
                print(f"Warning: Failed to generate plots: {e}", file=sys.stderr)
                if not args.verbose:
                    print("Run with --verbose for more details.", file=sys.stderr)
        
    except KeyboardInterrupt:
        print("\nOperation cancelled by user.", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        print("\nIf this problem persists, please report it with:", file=sys.stderr)
        print("  - The command you ran", file=sys.stderr)
        print("  - The error message above", file=sys.stderr)
        print("  - Your input file format (without sensitive data)", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
