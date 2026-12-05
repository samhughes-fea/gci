"""
Plotting module for convergence verification program.

This module provides visualization functions for convergence analysis results,
including GCI evolution, order evolution, and error evolution plots.
"""

from typing import Dict, Optional
import matplotlib.pyplot as plt
import matplotlib.figure
import numpy as np
from pathlib import Path
import io
import base64


def plot_gci_evolution(
    results: Dict, parameter: str, output_path: Optional[str] = None, figsize: tuple = (8, 6)
) -> matplotlib.figure.Figure:
    """
    Plot GCI values vs. mesh level/tuple index.

    Parameters
    ----------
    results : Dict
        Results dictionary from ConvergenceStudy.perform_analysis()
    parameter : str
        Parameter name to plot
    output_path : str, optional
        Path to save figure. If None, figure is returned but not saved.
    figsize : tuple, optional
        Figure size (width, height) in inches. Default is (8, 6).

    Returns
    -------
    matplotlib.figure.Figure
        The generated figure.
    """
    if parameter not in results.get("parameters", {}):
        raise ValueError(f"Parameter '{parameter}' not found in results")

    fig, ax = plt.subplots(figsize=figsize)

    param_data = results["parameters"][parameter]
    tuples = param_data.get("tuples", [])

    colors = plt.get_cmap("tab10")(np.linspace(0, 1, len(tuples)))

    for idx, tup in enumerate(tuples):
        if "error" in tup:
            continue

        # Get GCI values at level 1
        if 1 not in tup.get("GCI_table", {}):
            continue

        gci_values = tup["GCI_table"][1]
        if not gci_values:
            continue

        # Create x-axis: mesh pair indices
        x = list(range(len(gci_values)))
        mesh_tuple = tup["mesh_tuple"]

        # Get confidence bounds if available
        if 1 in tup.get("gci_confidence_lower", {}) and 1 in tup.get("gci_confidence_upper", {}):
            lower = tup["gci_confidence_lower"][1]
            upper = tup["gci_confidence_upper"][1]
            if len(lower) == len(gci_values) and len(upper) == len(gci_values):
                ax.errorbar(
                    x,
                    gci_values,
                    yerr=[
                        np.array(gci_values) - np.array(lower),
                        np.array(upper) - np.array(gci_values),
                    ],
                    marker="o",
                    linestyle="-",
                    color=colors[idx],
                    label=f"Tuple {idx+1}: {'->'.join(mesh_tuple)}",
                    capsize=3,
                    capthick=1.5,
                )
            else:
                ax.plot(
                    x,
                    gci_values,
                    marker="o",
                    linestyle="-",
                    color=colors[idx],
                    label=f"Tuple {idx+1}: {'->'.join(mesh_tuple)}",
                )
        else:
            ax.plot(
                x,
                gci_values,
                marker="o",
                linestyle="-",
                color=colors[idx],
                label=f"Tuple {idx+1}: {'->'.join(mesh_tuple)}",
            )

    ax.set_xlabel("Mesh Pair Index", fontsize=12)
    ax.set_ylabel("GCI (%)", fontsize=12)
    ax.set_title(f"GCI Evolution for Parameter: {parameter}", fontsize=14, fontweight="bold")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=9, loc="best")

    plt.tight_layout()

    if output_path:
        fig.savefig(output_path, dpi=300, bbox_inches="tight")

    return fig


def plot_order_evolution(
    results: Dict, parameter: str, output_path: Optional[str] = None, figsize: tuple = (8, 6)
) -> matplotlib.figure.Figure:
    """
    Plot observed order vs. tuple index.

    Parameters
    ----------
    results : Dict
        Results dictionary from ConvergenceStudy.perform_analysis()
    parameter : str
        Parameter name to plot
    output_path : str, optional
        Path to save figure. If None, figure is returned but not saved.
    figsize : tuple, optional
        Figure size (width, height) in inches. Default is (8, 6).

    Returns
    -------
    matplotlib.figure.Figure
        The generated figure.
    """
    if parameter not in results.get("parameters", {}):
        raise ValueError(f"Parameter '{parameter}' not found in results")

    fig, ax = plt.subplots(figsize=figsize)

    param_data = results["parameters"][parameter]
    tuples = param_data.get("tuples", [])

    tuple_indices = []
    orders_finest = []
    orders_avg = []
    expected_order = None
    validation_results = []

    for idx, tup in enumerate(tuples):
        if "error" in tup:
            continue

        order_fp = tup.get("order_finest_pair")
        order_avg = tup.get("order_tuple_avg")

        if np.isfinite(order_fp) and np.isfinite(order_avg):
            tuple_indices.append(idx + 1)
            orders_finest.append(order_fp)
            orders_avg.append(order_avg)

            # Get expected order from validation
            if tup.get("order_validation"):
                if expected_order is None:
                    expected_order = tup["order_validation"]["expected"]
                validation_results.append(tup["order_validation"]["within_tolerance"])
            else:
                validation_results.append(None)

    if not tuple_indices:
        ax.text(
            0.5,
            0.5,
            "No valid order data available",
            ha="center",
            va="center",
            transform=ax.transAxes,
        )
        if output_path:
            fig.savefig(output_path, dpi=300, bbox_inches="tight")
        return fig

    # Plot observed orders
    ax.plot(
        tuple_indices,
        orders_finest,
        marker="o",
        linestyle="-",
        label="Order (finest pair)",
        linewidth=2,
        markersize=8,
    )
    ax.plot(
        tuple_indices,
        orders_avg,
        marker="s",
        linestyle="--",
        label="Order (average)",
        linewidth=2,
        markersize=8,
        alpha=0.7,
    )

    # Plot expected order line if available
    if expected_order is not None:
        ax.axhline(
            y=expected_order,
            color="r",
            linestyle=":",
            linewidth=2,
            label=f"Expected Order ({expected_order:.2f})",
            alpha=0.8,
        )

        # Add tolerance band
        # Assuming tolerance of 0.1 for visualization (could be extracted from results)
        tolerance = 0.1
        ax.axhspan(
            expected_order - tolerance,
            expected_order + tolerance,
            alpha=0.2,
            color="green",
            label="Tolerance Band",
        )

        # Mark pass/fail
        for i, (idx, within_tol) in enumerate(zip(tuple_indices, validation_results)):
            if within_tol is not None:
                marker = "✓" if within_tol else "✗"
                color = "green" if within_tol else "red"
                ax.text(
                    idx,
                    orders_finest[i],
                    marker,
                    fontsize=14,
                    ha="center",
                    va="bottom",
                    color=color,
                    weight="bold",
                )

    ax.set_xlabel("Tuple Index", fontsize=12)
    ax.set_ylabel("Observed Order", fontsize=12)
    ax.set_title(f"Order Evolution for Parameter: {parameter}", fontsize=14, fontweight="bold")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=10, loc="best")

    plt.tight_layout()

    if output_path:
        fig.savefig(output_path, dpi=300, bbox_inches="tight")

    return fig


def plot_error_evolution(
    results: Dict, parameter: str, output_path: Optional[str] = None, figsize: tuple = (8, 6)
) -> matplotlib.figure.Figure:
    """
    Plot relative error vs. mesh refinement level.

    Parameters
    ----------
    results : Dict
        Results dictionary from ConvergenceStudy.perform_analysis()
    parameter : str
        Parameter name to plot
    output_path : str, optional
        Path to save figure. If None, figure is returned but not saved.
    figsize : tuple, optional
        Figure size (width, height) in inches. Default is (8, 6).

    Returns
    -------
    matplotlib.figure.Figure
        The generated figure.
    """
    if parameter not in results.get("parameters", {}):
        raise ValueError(f"Parameter '{parameter}' not found in results")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(figsize[0] * 1.5, figsize[1]))

    param_data = results["parameters"][parameter]
    tuples = param_data.get("tuples", [])

    colors = plt.get_cmap("tab10")(np.linspace(0, 1, len(tuples)))

    # Plot relative errors
    for idx, tup in enumerate(tuples):
        if "error" in tup:
            continue

        # Get relative errors at level 1
        if 1 not in tup.get("rel_eps_table", {}):
            continue

        rel_errors = tup["rel_eps_table"][1]
        if not rel_errors:
            continue

        x = list(range(len(rel_errors)))
        mesh_tuple = tup["mesh_tuple"]

        ax1.plot(
            x,
            rel_errors,
            marker="o",
            linestyle="-",
            color=colors[idx],
            label=f"Tuple {idx+1}: {'->'.join(mesh_tuple)}",
        )

        # Plot absolute extrapolation errors if available
        if 1 in tup.get("abs_extrapolation_error", {}):
            abs_errors = tup["abs_extrapolation_error"][1]
            if abs_errors:
                ax2.plot(
                    x,
                    abs_errors,
                    marker="s",
                    linestyle="--",
                    color=colors[idx],
                    label=f"Tuple {idx+1}: {'->'.join(mesh_tuple)}",
                )

    ax1.set_xlabel("Mesh Pair Index", fontsize=11)
    ax1.set_ylabel("Relative Error", fontsize=11)
    ax1.set_title("Relative Error Evolution", fontsize=12, fontweight="bold")
    ax1.grid(True, alpha=0.3)
    ax1.legend(fontsize=8, loc="best")
    ax1.set_yscale("log")

    ax2.set_xlabel("Mesh Pair Index", fontsize=11)
    ax2.set_ylabel("Absolute Extrapolation Error", fontsize=11)
    ax2.set_title("Absolute Error Evolution", fontsize=12, fontweight="bold")
    ax2.grid(True, alpha=0.3)
    ax2.legend(fontsize=8, loc="best")
    ax2.set_yscale("log")

    fig.suptitle(
        f"Error Evolution for Parameter: {parameter}", fontsize=14, fontweight="bold", y=1.02
    )

    plt.tight_layout()

    if output_path:
        fig.savefig(output_path, dpi=300, bbox_inches="tight")

    return fig


def plot_all(
    results: Dict, parameter: str, output_dir: Optional[str] = None
) -> Dict[str, matplotlib.figure.Figure]:
    """
    Generate all three plots for a parameter.

    Parameters
    ----------
    results : Dict
        Results dictionary from ConvergenceStudy.perform_analysis()
    parameter : str
        Parameter name to plot
    output_dir : str, optional
        Directory to save plots. If None, figures are returned but not saved.

    Returns
    -------
    Dict[str, matplotlib.figure.Figure]
        Dictionary mapping plot type to figure object.
    """
    figures = {}

    # Generate all plots
    figures["gci"] = plot_gci_evolution(results, parameter)
    figures["order"] = plot_order_evolution(results, parameter)
    figures["error"] = plot_error_evolution(results, parameter)

    # Save if output directory provided
    if output_dir:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        figures["gci"].savefig(
            output_path / f"{parameter}_gci_evolution.png", dpi=300, bbox_inches="tight"
        )
        figures["order"].savefig(
            output_path / f"{parameter}_order_evolution.png", dpi=300, bbox_inches="tight"
        )
        figures["error"].savefig(
            output_path / f"{parameter}_error_evolution.png", dpi=300, bbox_inches="tight"
        )

        plt.close("all")

    return figures


def figure_to_base64(fig: matplotlib.figure.Figure, format: str = "png", dpi: int = 300) -> str:
    """
    Convert a matplotlib figure to a base64-encoded string.

    Parameters
    ----------
    fig : matplotlib.figure.Figure
        The figure to convert.
    format : str, optional
        Image format (default: 'png').
    dpi : int, optional
        Resolution in dots per inch (default: 300).

    Returns
    -------
    str
        Base64-encoded image string suitable for embedding in HTML.
    """
    buf = io.BytesIO()
    fig.savefig(buf, format=format, dpi=dpi, bbox_inches="tight")
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode("utf-8")
    buf.close()
    return f"data:image/{format};base64,{img_base64}"


def generate_plot_base64(results: Dict, parameter: str, plot_type: str) -> str:
    """
    Generate a plot and return it as a base64-encoded string.

    Parameters
    ----------
    results : Dict
        Results dictionary from ConvergenceStudy.perform_analysis()
    parameter : str
        Parameter name to plot
    plot_type : str
        Type of plot: 'gci', 'order', or 'error'

    Returns
    -------
    str
        Base64-encoded image string.
    """
    if plot_type == "gci":
        fig = plot_gci_evolution(results, parameter, output_path=None)
    elif plot_type == "order":
        fig = plot_order_evolution(results, parameter, output_path=None)
    elif plot_type == "error":
        fig = plot_error_evolution(results, parameter, output_path=None)
    else:
        raise ValueError(f"Unknown plot type: {plot_type}. Must be 'gci', 'order', or 'error'")

    img_base64 = figure_to_base64(fig)
    plt.close(fig)
    return img_base64
