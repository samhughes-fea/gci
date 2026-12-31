# src\gci\report.py

from typing import Any, Dict, List, Optional, Tuple, Union
import html
import math
import re
from . import config


def format_float(value: Union[float, int], precision: Optional[int] = None) -> str:
    """
    Format float value, handling NaN and infinity gracefully.

    Parameters
    ----------
    value : float or int
        Value to format.
    precision : int, optional
        Number of decimal places. Default is config.REPORT_FLOAT_PRECISION.

    Returns
    -------
    str
        Formatted string, "NaN" for NaN, "Inf" for infinity, "-Inf" for -infinity. A value
        that ``precision`` decimal places would show with few or no digits is given in
        scientific notation.
    """
    if precision is None:
        precision = config.REPORT_FLOAT_PRECISION
    if isinstance(value, float):
        if math.isnan(value):
            return "NaN"
        if math.isinf(value):
            return "Inf" if value > 0 else "-Inf"
    if 0 < abs(value) < 10.0 ** -(precision // 2 + 1):
        return f"{value:.{precision}e}"
    return f"{value:.{precision}f}"


def _error_range(name: str, errors: List[float]) -> str:
    """The least and greatest of ``errors``, leaving out nan unless there is nothing else."""
    known = [e for e in errors if not math.isnan(e)] or [math.nan]
    return f"{name}_min={format_float(min(known))}, {name}_max={format_float(max(known))}"


def _flag(value: Optional[bool]) -> str:
    """A flag, or "not checked" for None."""
    return "not checked" if value is None else str(value)


def _convergence_text(tup: Dict) -> str:
    """The convergence type, saying so when the order was compared with nothing."""
    kind = str(tup.get("convergence_type", "unknown"))
    if kind == "monotonic":
        return f"{kind} (order not checked: no formal order was given)"
    return kind


def _window_change(tup: Dict) -> Tuple[str, str]:
    """Signed changes in order and in GCI (percentage points) since the previous window."""
    change = tup["inter_tuple"]
    return (
        format_float(change["delta_order_vs_prev_tuple"]),
        format_float(change["delta_gci_vs_prev_tuple"]),
    )


def _separate_blocks(text: str) -> str:
    """Put a blank line between Markdown headings, tables, lists and paragraphs.

    Without one, the line after a table is read as another of its rows.
    """
    lines: List[str] = []
    previous = ""
    for line in text.split("\n"):
        kind = next((mark for mark in ("|", "- ", "#") if line.startswith(mark)), "")
        if line and lines and lines[-1] and (kind != previous or kind == "#"):
            lines.append("")
        lines.append(line)
        previous = kind
    return "\n".join(lines)


_LATEX_ESCAPES = str.maketrans(
    {
        "\\": r"\textbackslash{}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
        **{c: "\\" + c for c in "&%$#_{}"},
    }
)


def _tex(value: object) -> str:
    """``value`` as LaTeX text, with the special characters escaped."""
    return str(value).translate(_LATEX_ESCAPES)


def export_report(results: Dict, format_override: Optional[str] = None) -> str:
    """
    Export convergence study results to specified format.

    Parameters
    ----------
    results : Dict
        Results dictionary from ConvergenceStudy.perform_analysis()
    format_override : str, optional
        Override the global REPORT_FORMAT setting.

    Returns
    -------
    str
        Formatted report string (not applicable for PDF).
    """
    fmt = format_override or config.REPORT_FORMAT
    if fmt == "txt":
        return _export_txt(results)
    elif fmt == "md":
        return _export_markdown(results)
    elif fmt in ("tex", "latex"):
        return _export_latex(results)
    elif fmt == "pdf":
        raise ValueError("PDF format requires save_report_pdf() function (cannot return string)")
    else:
        raise ValueError(f"Unsupported report format: {fmt}")


def save_report(results: Dict, filepath: str, format_override: Optional[str] = None) -> None:
    """
    Save convergence study results to file.

    Parameters
    ----------
    results : Dict
        Results dictionary from ConvergenceStudy.perform_analysis()
    filepath : str
        Path to output file.
    format_override : str, optional
        Override the global REPORT_FORMAT setting.
    """
    fmt = format_override or config.REPORT_FORMAT
    if fmt == "pdf":
        save_report_pdf(results, filepath)
    else:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(export_report(results, format_override=fmt))


# ==============================
# Plain Text Report
# ==============================


def _compute_summary(results: Dict) -> Dict:
    """Compute executive summary statistics."""
    summary: Dict[str, Any] = {
        "total_parameters": len(results.get("parameters", {})),
        "total_tuples": 0,
        "successful_tuples": 0,
        "failed_tuples": 0,
        "convergence_types": {},
        "order_validations": {"pass": 0, "fail": 0},
        "warnings": [],
    }

    for param_name, param_data in results.get("parameters", {}).items():
        tuples = param_data.get("tuples", [])
        summary["total_tuples"] += len(tuples)

        for tup in tuples:
            if "error" in tup:
                summary["failed_tuples"] += 1
                summary["warnings"].append(f"Parameter {param_name}: {tup['error']}")
            else:
                summary["successful_tuples"] += 1
                conv_type = tup.get("convergence_type", "unknown")
                summary["convergence_types"][conv_type] = (
                    summary["convergence_types"].get(conv_type, 0) + 1
                )

                if tup.get("order_validation"):
                    if tup["order_validation"]["within_tolerance"]:
                        summary["order_validations"]["pass"] += 1
                    else:
                        summary["order_validations"]["fail"] += 1
                        summary["warnings"].append(
                            f"Parameter {param_name}: Order validation failed "
                            f"(expected {tup['order_validation']['expected']:.2f}, "
                            f"observed {tup['order_validation']['observed']:.2f})"
                            + (
                                "; the GCI may be too small"
                                if tup["order_validation"]["observed"]
                                > tup["order_validation"]["expected"]
                                else ""
                            )
                        )

    return summary


def _export_txt(results: Dict) -> str:
    p = config.REPORT_FLOAT_PRECISION
    lines = [
        "CONVERGENCE STUDY REPORT",
        f"Standard: {results['standard']}",
        f"Tuple Size: {results.get('tuple_size')}",
        f"Meshes: {', '.join(results['meshes'])}",
    ]

    # Executive Summary
    summary = _compute_summary(results)
    lines.append("\n=== EXECUTIVE SUMMARY ===")
    lines.append(f"Total Parameters: {summary['total_parameters']}")
    lines.append(f"Total Tuples: {summary['total_tuples']}")
    lines.append(f"Successful: {summary['successful_tuples']}")
    lines.append(f"Failed: {summary['failed_tuples']}")
    lines.append(f"Convergence Types: {summary['convergence_types']}")
    if summary["order_validations"]["pass"] + summary["order_validations"]["fail"] > 0:
        lines.append(
            f"Order Validation: PASS={summary['order_validations']['pass']}, "
            f"FAIL={summary['order_validations']['fail']}"
        )
    if summary["warnings"]:
        lines.append(f"\nWARNINGS ({len(summary['warnings'])}):")
        for warning in summary["warnings"]:
            lines.append(f"  - {warning}")
    lines.append("\n" + "=" * 50)
    # Per-mesh refinement ratios
    if "refinement_ratios" in results:
        lines.append("\nGlobal Refinement Ratios:")
        for rr in results["refinement_ratios"]:
            lines.append(f"  {rr['from']} -> {rr['to']}: {format_float(rr['ratio'], p)}")
    for param, data in results["parameters"].items():
        lines.append(f"\nParameter: {param}")
        for idx, tup in enumerate(data["tuples"], 1):
            if "error" in tup:
                lines.append(f"Tuple {idx}: ERROR {tup['error']}")
                continue
            # Raw errors & ratios
            lines.append(f"  Tuple {idx} Mesh-Pair Metrics:")
            for i, r in enumerate(tup["refinement_ratios"]):
                err = tup["errors"][i] if i < len(tup["errors"]) else float("nan")
                rel = (
                    tup["rel_eps_table"][1][i]
                    if 1 in tup["rel_eps_table"] and i < len(tup["rel_eps_table"][1])
                    else float("nan")
                )
                gci = (
                    tup["GCI_table"][1][i]
                    if 1 in tup["GCI_table"] and i < len(tup["GCI_table"][1])
                    else float("nan")
                )
                lines.append(
                    f"    Pair {i+1}: R={format_float(r, p)}, err={format_float(err, p)}, "
                    f"rel={format_float(rel, p)}, GCI={format_float(gci, p)} %"
                )
            # Romberg / order / GCI tables
            lines.append("  Richardson Extrapolation Table:")
            for lvl, row in tup["R_table"].items():
                vals = ", ".join(format_float(v, p) for v in row)
                lines.append(f"    Level {lvl}: {vals}")
            lines.append("  Observed Orders:")
            for lvl, row in tup["p_table"].items():
                vals = ", ".join(format_float(v, p) for v in row)
                lines.append(f"    Level {lvl}: {vals}")
            # Global summaries
            ofp = tup["order_finest_pair"]
            oavg = tup["order_tuple_avg"]
            gfp = tup["gci_finest_pair"]
            glob = tup["global_gci_ratio"]
            glob_str = format_float(glob, p) if glob is not None else "N/A"
            lines.append(
                f"  Global: order_fp={format_float(ofp, p)}, order_avg={format_float(oavg, p)}, "
                f"gci_fp={format_float(gfp, p)} %, ratio={glob_str}"
            )
            # Flags
            for lvl in tup["monotonic_table"]:
                mono = tup["monotonic_table"][lvl]
                sf = tup["signflip_table"][lvl]
                asym = tup["asymptotic_table"][lvl]
                lines.append(
                    f"    Level {lvl} flags: monotonic={mono}, signflip={sf}, asymptotic={_flag(asym)}"
                )
            # Convergence type
            conv_type = _convergence_text(tup)
            lines.append(f"  Convergence Type: {conv_type}")
            # Order validation
            if tup.get("order_validation"):
                ov = tup["order_validation"]
                status = "PASS" if ov["within_tolerance"] else "FAIL"
                lines.append(
                    f"  Order Validation ({status}): expected={ov['expected']:.{p}f}, "
                    f"observed={ov['observed']:.{p}f}, deviation={ov['deviation']:.{p}f}"
                )
            # Error bounds summary
            if 1 in tup.get("abs_extrapolation_error", {}):
                abs_errs = tup["abs_extrapolation_error"][1]
                rel_errs = (
                    tup["rel_extrapolation_error"][1]
                    if 1 in tup.get("rel_extrapolation_error", {})
                    else []
                )
                if abs_errs:
                    lines.append(
                        "  Extrapolation Error Bounds: "
                        f"{_error_range('abs', abs_errs)}"
                    )
                    if rel_errs:
                        lines.append(
                            "    Relative Error Bounds: "
                            f"{_error_range('rel', rel_errs)}"
                        )
        # Inter-tuple
        if len(data["tuples"]) > 1:
            lines.append("\nInter-Tuple Trends:")
            for i, tup in enumerate(data["tuples"], 1):
                if "error" in tup:
                    continue
                if "inter_tuple" in tup:
                    delta_order, delta_gci = _window_change(tup)
                    lines.append(
                        f"  Tuple {i}: Δorder={delta_order}, Δgci={delta_gci} percentage points"
                    )
    return "\n".join(lines)


# ==============================
# Markdown Report
# ==============================


def _export_markdown(results: Dict) -> str:
    p = config.REPORT_FLOAT_PRECISION
    md = [
        "# Convergence Study Report",
        f"**Standard:** {results['standard']}  ",
        f"**Tuple Size:** {results.get('tuple_size')}  ",
        f"**Meshes:** {', '.join(results['meshes'])}",
    ]

    # Executive Summary
    summary = _compute_summary(results)
    md.append("\n## Executive Summary")
    md.append(f"- **Total Parameters:** {summary['total_parameters']}")
    md.append(f"- **Total Tuples:** {summary['total_tuples']}")
    md.append(f"- **Successful:** {summary['successful_tuples']} ✅")
    md.append(f"- **Failed:** {summary['failed_tuples']} ❌")
    md.append(f"- **Convergence Types:** {summary['convergence_types']}")
    if summary["order_validations"]["pass"] + summary["order_validations"]["fail"] > 0:
        md.append(
            f"- **Order Validation:** PASS={summary['order_validations']['pass']} ✅, "
            f"FAIL={summary['order_validations']['fail']} ❌"
        )
    if summary["warnings"]:
        md.append(f"\n### ⚠️ Warnings ({len(summary['warnings'])})")
        for warning in summary["warnings"]:
            md.append(f"- {warning}")
    # Per-mesh refinement ratios
    if "refinement_ratios" in results:
        md.append("\n## Global Refinement Ratios")
        md.append("| From | To | Ratio |")
        md.append("|------|----|-------|")
        for rr in results["refinement_ratios"]:
            names = " | ".join(str(rr[end]).replace("|", r"\|") for end in ("from", "to"))
            md.append(f"| {names} | {format_float(rr['ratio'], p)} |")
    for param, data in results["parameters"].items():
        md.append(f"## Parameter: `{param}`")
        for idx, tup in enumerate(data["tuples"], 1):
            if "error" in tup:
                md.append(f"- **Tuple {idx}: ERROR** {tup['error']}")
                continue
            md.append(f"### Tuple {idx}: Mesh Tuple `{' → '.join(tup['mesh_tuple'])}`")
            # Mesh-Pair Metrics
            md.append("**Mesh-Pair Metrics**")
            md.append("| Pair | R | Error | RelErr | GCI (%) |")
            md.append("|------|---|-------|--------|-----|")
            for i, r in enumerate(tup["refinement_ratios"]):
                err = tup["errors"][i] if i < len(tup["errors"]) else float("nan")
                rel = (
                    tup["rel_eps_table"][1][i]
                    if 1 in tup["rel_eps_table"] and i < len(tup["rel_eps_table"][1])
                    else float("nan")
                )
                gci = (
                    tup["GCI_table"][1][i]
                    if 1 in tup["GCI_table"] and i < len(tup["GCI_table"][1])
                    else float("nan")
                )
                md.append(
                    f"| {i+1} | {format_float(r, p)} | {format_float(err, p)} | "
                    f"{format_float(rel, p)} | {format_float(gci, p)} |"
                )
            # Romberg table
            md.append("**Richardson Extrapolation Table**")
            # Build table with levels as columns
            levels = sorted([lv for lv in tup["R_table"].keys() if tup["R_table"][lv]])
            if levels:
                max_len = max(len(tup["R_table"][lv]) for lv in levels)
                md.append("| Level | " + " | ".join(f"L{lv}" for lv in levels) + " |")
                md.append("|-------|" + "---|" * len(levels))
                for row_idx in range(max_len):
                    row_vals = []
                    for lv in levels:
                        if row_idx < len(tup["R_table"][lv]):
                            row_vals.append(format_float(tup["R_table"][lv][row_idx], p))
                        else:
                            row_vals.append("-")
                    md.append("| " + str(row_idx) + " | " + " | ".join(row_vals) + " |")
            # Global summary
            md.append("**Global Summaries**")
            ofp = tup["order_finest_pair"]
            oavg = tup["order_tuple_avg"]
            gfp = tup["gci_finest_pair"]
            glob = tup["global_gci_ratio"]
            glob_str = format_float(glob, p) if glob is not None else "N/A"
            md.append(f"- Order (finest): {format_float(ofp, p)}  ")
            md.append(f"- Order (avg): {format_float(oavg, p)}  ")
            md.append(f"- GCI (finest): {format_float(gfp, p)} %  ")
            md.append(f"- GCI Ratio: {glob_str}  ")
            # Flags
            md.append("**Flags by Level**")
            for lvl in tup["monotonic_table"]:
                md.append(
                    f"- Level {lvl}: monotonic={tup['monotonic_table'][lvl]}, "
                    f"signflip={tup['signflip_table'][lvl]}, "
                    f"asymptotic={_flag(tup['asymptotic_table'][lvl])}  "
                )
            # Convergence type
            conv_type = _convergence_text(tup)
            md.append(f"**Convergence Type:** {conv_type}  ")
            # Order validation
            if tup.get("order_validation"):
                ov = tup["order_validation"]
                status = "✅ PASS" if ov["within_tolerance"] else "❌ FAIL"
                md.append(
                    f"**Order Validation** ({status}): expected={ov['expected']:.{p}f}, "
                    f"observed={ov['observed']:.{p}f}, deviation={ov['deviation']:.{p}f}  "
                )
            # Error bounds summary
            if 1 in tup.get("abs_extrapolation_error", {}):
                abs_errs = tup["abs_extrapolation_error"][1]
                rel_errs = (
                    tup["rel_extrapolation_error"][1]
                    if 1 in tup.get("rel_extrapolation_error", {})
                    else []
                )
                if abs_errs:
                    md.append(
                        "**Extrapolation Error Bounds:** "
                        f"{_error_range('abs', abs_errs)}  "
                    )
                    if rel_errs:
                        md.append(
                            f"  Relative Error Bounds: {_error_range('rel', rel_errs)}  "
                        )
        # Inter-tuple
        if len(data["tuples"]) > 1:
            md.append("## Inter-Tuple Trends")
            md.append("| Tuple | ΔOrder | ΔGCI (percentage points) |")
            md.append("|-------|--------|------|")
            for i, tup in enumerate(data["tuples"], 1):
                if "error" in tup:
                    continue
                if "inter_tuple" in tup:
                    delta_order, delta_gci = _window_change(tup)
                    md.append(f"| {i} | {delta_order} | {delta_gci} |")
    return _separate_blocks("\n".join(md))


# ==============================
# LaTeX Report
# ==============================


def _export_latex(results: Dict) -> str:
    p = config.REPORT_FLOAT_PRECISION
    latex = [r"\documentclass{article}", r"\usepackage{booktabs}", r"\begin{document}"]
    latex.append(r"\section*{Convergence Study Report}")
    latex.append(f"\\textbf{{Standard:}} {_tex(results['standard'])}\\\\")
    latex.append(f"\\textbf{{Tuple Size:}} {results.get('tuple_size')}\\\\")
    latex.append(f"\\textbf{{Meshes:}} {_tex(', '.join(results['meshes']))}\n")

    # Executive Summary
    summary = _compute_summary(results)
    latex.append(r"\subsection*{Executive Summary}")
    latex.append(r"\begin{itemize}")
    latex.append(f"\\item Total Parameters: {summary['total_parameters']}")
    latex.append(f"\\item Total Tuples: {summary['total_tuples']}")
    latex.append(f"\\item Successful: {summary['successful_tuples']}")
    latex.append(f"\\item Failed: {summary['failed_tuples']}")
    latex.append(f"\\item Convergence Types: {_tex(summary['convergence_types'])}")
    if summary["order_validations"]["pass"] + summary["order_validations"]["fail"] > 0:
        latex.append(
            f"\\item Order Validation: PASS={summary['order_validations']['pass']}, "
            f"FAIL={summary['order_validations']['fail']}"
        )
    latex.append(r"\end{itemize}")
    if summary["warnings"]:
        latex.append(r"\subsubsection*{Warnings}")
        latex.append(r"\begin{itemize}")
        for warning in summary["warnings"]:
            latex.append(f"\\item {_tex(warning)}")
        latex.append(r"\end{itemize}")
    # Per-mesh refinement ratios
    if "refinement_ratios" in results:
        latex.append(r"\subsection*{Global Refinement Ratios}")
        latex.append(r"\begin{tabular}{lcc}")
        latex.append(r"\toprule")
        latex.append(r"From & To & Ratio \\")
        latex.append(r"\midrule")
        for rr in results["refinement_ratios"]:
            latex.append(
                f"{_tex(rr['from'])} & {_tex(rr['to'])} & {format_float(rr['ratio'], p)} \\\\"
            )
        latex.append(r"\bottomrule\end{tabular}")
    for param, data in results["parameters"].items():
        latex.append(rf"\subsection*{{Parameter: \texttt{{{_tex(param)}}}}}")
        for idx, tup in enumerate(data["tuples"], 1):
            if "error" in tup:
                latex.append(f"Tuple {idx}: ERROR {_tex(tup['error'])}\n")
                continue
            # Mesh-Pair
            latex.append(r"\subsubsection*{Mesh-Pair Metrics}")
            latex.append(r"\begin{tabular}{lcccc}")
            latex.append(r"\toprule")
            latex.append(r"Pair & R & Error & RelErr & GCI (\%) \\")
            latex.append(r"\midrule")
            for i, r in enumerate(tup["refinement_ratios"]):
                err = tup["errors"][i] if i < len(tup["errors"]) else float("nan")
                rel = (
                    tup["rel_eps_table"][1][i]
                    if 1 in tup["rel_eps_table"] and i < len(tup["rel_eps_table"][1])
                    else float("nan")
                )
                gci = (
                    tup["GCI_table"][1][i]
                    if 1 in tup["GCI_table"] and i < len(tup["GCI_table"][1])
                    else float("nan")
                )
                latex.append(
                    f"{i+1} & {format_float(r, p)} & {format_float(err, p)} & "
                    f"{format_float(rel, p)} & {format_float(gci, p)}\\\\"
                )
            latex.append(r"\bottomrule\end{tabular}")
            # Romberg
            latex.append(r"\subsubsection*{Richardson Table}")
            levels = sorted([lv for lv in tup["R_table"].keys() if tup["R_table"][lv]])
            if levels:
                max_len = max(len(tup["R_table"][lv]) for lv in levels)
                cols = "l" + "c" * len(levels)
                latex.append(rf"\begin{{tabular}}{{{cols}}}")
                latex.append(r"\toprule")
                head = " & ".join(f"L{lvl}" for lvl in levels)
                latex.append(rf"Row & {head}\\")
                latex.append(r"\midrule")
                for row_idx in range(max_len):
                    row_vals = []
                    for lv in levels:
                        if row_idx < len(tup["R_table"][lv]):
                            row_vals.append(format_float(tup["R_table"][lv][row_idx], p))
                        else:
                            row_vals.append("-")
                    row = " & ".join(row_vals)
                    latex.append(rf"{row_idx} & {row} \\")
                latex.append(r"\bottomrule\end{tabular}")
            # Global
            latex.append(r"\subsubsection*{Global Summaries}")
            ofp = tup["order_finest_pair"]
            oavg = tup["order_tuple_avg"]
            gfp = tup["gci_finest_pair"]
            glob = tup["global_gci_ratio"]
            latex.append(r"\begin{tabular}{lcccc}")
            latex.append(r"\toprule")
            latex.append(r"Tuple & Order (finest) & Order (avg) & GCI (finest) & Ratio\\")
            latex.append(r"\midrule")
            glob_str = format_float(glob, p) if glob is not None else "N/A"
            latex.append(
                rf"{idx} & {format_float(ofp, p)} & {format_float(oavg, p)} & "
                rf"{format_float(gfp, p)}\% & {glob_str} \\"
            )
            latex.append(r"\bottomrule\end{tabular}")
            # Flags
            latex.append(r"\subsubsection*{Flags}")
            latex.append(r"\begin{tabular}{lccc}")
            latex.append(r"\toprule")
            latex.append(r"Level & Mono & SignFlip & Asym\\")
            latex.append(r"\midrule")
            for lvl in tup["monotonic_table"]:
                mono = tup["monotonic_table"][lvl]
                sf = tup["signflip_table"][lvl]
                asym = tup["asymptotic_table"][lvl]
                latex.append(
                    f"{lvl} & {'Y' if mono else 'N'} & {'Y' if sf else 'N'} & "
                    f"{'-' if asym is None else 'Y' if asym else 'N'}\\\\"
                )
            latex.append(r"\bottomrule\end{tabular}")
            # Convergence type
            conv_type = _convergence_text(tup)
            latex.append(r"\subsubsection*{Convergence Classification}")
            latex.append(f"Convergence Type: \\textbf{{{conv_type}}}\\\\")
            # Order validation
            if tup.get("order_validation"):
                ov = tup["order_validation"]
                status = "PASS" if ov["within_tolerance"] else "FAIL"
                latex.append(
                    f"Order Validation ({status}): expected={ov['expected']:.{p}f}, "
                    f"observed={ov['observed']:.{p}f}, deviation={ov['deviation']:.{p}f}\\\\"
                )
            # Error bounds summary
            if 1 in tup.get("abs_extrapolation_error", {}):
                abs_errs = tup["abs_extrapolation_error"][1]
                rel_errs = (
                    tup["rel_extrapolation_error"][1]
                    if 1 in tup.get("rel_extrapolation_error", {})
                    else []
                )
                if abs_errs:
                    latex.append(
                        f"Extrapolation Error Bounds: {_tex(_error_range('abs', abs_errs))}\\\\"
                    )
                    if rel_errs:
                        latex.append(
                            f"Relative Error Bounds: {_tex(_error_range('rel', rel_errs))}\\\\"
                        )
        # Inter-tuple
        if len(data["tuples"]) > 1:
            latex.append(r"\subsection*{Inter-Tuple Trends}")
            latex.append(r"\begin{tabular}{lcc}")
            latex.append(r"\toprule")
            latex.append(r"Tuple & DeltaOrder & DeltaGCI (percentage points)\\")
            latex.append(r"\midrule")
            for i, tup in enumerate(data["tuples"], 1):
                if "error" in tup:
                    continue
                if "inter_tuple" in tup:
                    delta_order, delta_gci = _window_change(tup)
                    latex.append(rf"{i} & {delta_order} & {delta_gci} \\")
            latex.append(r"\bottomrule\end{tabular}")
    latex.append(r"\end{document}")
    return "\n".join(latex)


# ==============================
# PDF Report
# ==============================


def save_report_pdf(results: Dict, output_path: str) -> None:
    """
    Save convergence study results as PDF.

    This function converts the markdown report to HTML and then to PDF using WeasyPrint.
    Falls back to plain text if WeasyPrint is not available.

    Parameters
    ----------
    results : Dict
        Results dictionary from ConvergenceStudy.perform_analysis()
    output_path : str
        Path to output PDF file.

    Raises
    ------
    ImportError
        If WeasyPrint is not installed.
    RuntimeError
        If PDF generation fails.
    """
    try:
        from weasyprint import HTML
    except ImportError:
        raise ImportError(
            "WeasyPrint is required for PDF export. Install with: pip install -e '.[pdf]'"
        )

    # Generate markdown report
    md_content = _export_markdown(results)

    # Convert markdown to HTML
    html_content = _markdown_to_html(md_content)

    # Generate and embed plots for each parameter
    try:
        from .plotting import generate_plot_base64

        plot_html = []
        for param_name in results.get("parameters", {}):
            try:
                # Generate plots and embed as base64 images
                for plot_type, plot_name in [
                    ("gci", "GCI Evolution"),
                    ("order", "Order Evolution"),
                    ("error", "Error Evolution"),
                ]:
                    try:
                        img_base64 = generate_plot_base64(results, param_name, plot_type)
                        plot_html.append('<div style="page-break-inside: avoid; margin: 20px 0;">')
                        plot_html.append(
                            f"<h3>Parameter: {html.escape(param_name)} - {plot_name}</h3>"
                        )
                        plot_html.append(
                            f'<img src="{img_base64}" style="max-width: 100%; height: auto;" />'
                        )
                        plot_html.append("</div>")
                    except Exception:
                        # Skip plot if generation fails
                        continue
            except Exception:
                # Skip parameter if plot generation fails
                continue

        # Insert plots before closing body tag
        if plot_html:
            plot_section = (
                '<div style="page-break-before: always;"><h2>Plots</h2>'
                + "\n".join(plot_html)
                + "</div>"
            )
            html_content = html_content.replace("</body>", plot_section + "\n</body>")
    except ImportError:
        # Plotting not available, skip embedding plots
        pass

    # Create PDF from HTML
    try:
        HTML(string=html_content).write_pdf(output_path)
    except Exception as e:
        raise RuntimeError(f"Failed to generate PDF: {e}")


def _markdown_to_html(md_content: str) -> str:
    """
    Convert markdown content to HTML for PDF generation.

    This function uses the markdown library if available, otherwise falls back
    to a simple converter.

    Parameters
    ----------
    md_content : str
        Markdown content string.

    Returns
    -------
    str
        HTML content string.
    """
    try:
        import markdown

        body = markdown.markdown(md_content, extensions=["tables", "fenced_code", "codehilite"])
    except ImportError:
        # Fallback: simple conversion
        html_lines = []
        lines = html.escape(md_content, quote=False).split("\n")
        in_table = False

        for line in lines:
            # Handle headers
            if line.startswith("# "):
                html_lines.append(f"<h1>{line[2:]}</h1>")
            elif line.startswith("## "):
                html_lines.append(f"<h2>{line[3:]}</h2>")
            elif line.startswith("### "):
                html_lines.append(f"<h3>{line[4:]}</h3>")
            # Handle tables
            elif "|" in line and line.strip().startswith("|"):
                if not in_table:
                    html_lines.append('<table class="table">')
                    in_table = True

                # Parse table row. The rows are not a header group: a page must be able to
                # break between them, or a table longer than a page is lost.
                cells = [
                    cell.strip().replace(r"\|", "|")
                    for cell in re.split(r"(?<!\\)\|", line)
                    if cell.strip()
                ]
                if "---" not in line and cells:  # Skip separator lines
                    html_lines.append("<tr>")
                    for cell in cells:
                        html_lines.append(f"<td>{cell}</td>")
                    html_lines.append("</tr>")
            else:
                if in_table:
                    html_lines.append("</table>")
                    in_table = False

                # Handle bold
                line_html = line.replace("**", "<strong>", 1).replace("**", "</strong>", 1)
                # Handle code
                line_html = line_html.replace("`", "<code>", 1).replace("`", "</code>", 1)

                if line_html.strip():
                    html_lines.append(f"<p>{line_html}</p>")
                else:
                    html_lines.append("<br>")

        if in_table:
            html_lines.append("</table>")

        body = "\n".join(html_lines)

    # Wrap in HTML document
    html_doc = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; line-height: 1.6; }}
        h1 {{ color: #333; border-bottom: 2px solid #333; padding-bottom: 10px; }}
        h2 {{ color: #555; border-bottom: 1px solid #aaa; padding-bottom: 5px; margin-top: 30px; }}
        h3 {{ color: #777; margin-top: 20px; }}
        table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f2f2f2; font-weight: bold; }}
        code {{ background-color: #f4f4f4; padding: 2px 6px; border-radius: 3px;
               font-family: monospace; }}
        strong {{ font-weight: bold; }}
        p {{ margin: 10px 0; }}
    </style>
</head>
<body>
{body}
</body>
</html>"""

    return html_doc
