# Convergence Verification Program

A modular toolkit for analyzing grid convergence and numerical uncertainty in computational simulations.
Designed to be agnostic, extensible, and standards-compliant.

## Features

- ✅ **GCI-based convergence analysis** - Grid Convergence Index (GCI) computation following ASME V&V20 and NASA CFD2030 standards
- ✅ **Standards compliance** - Support for ASME V&V20, NASA CFD2030, and custom standards
- ✅ **Rich reporting** - Auto-generated reports in text, Markdown, LaTeX, and PDF formats
- ✅ **Visualization** - Built-in plotting for GCI evolution, order evolution, and error analysis
- ✅ **Flexible analysis** - Configurable tuple sizes for sliding window analysis
- ✅ **Comprehensive validation** - Mesh sequence and parameter validation with detailed error reporting

## Installation

```bash
pip install -e .
```

### Optional Dependencies

For PDF report generation:
```bash
pip install -e '.[pdf]'
```

For building documentation:
```bash
pip install -e '.[docs]'
```

For development (includes testing and formatting tools):
```bash
pip install -e '.[dev]'
```

## Quick Start

```python
from convergence_verification_program import MeshData, ConvergenceStudy
from convergence_verification_program.standards import AnalysisStandard

# Create mesh data
meshes = [
    MeshData(identifier="coarse", node_count=1000, parameters={"pressure": 1.0}),
    MeshData(identifier="medium", node_count=8000, parameters={"pressure": 1.1}),
    MeshData(identifier="fine", node_count=64000, parameters={"pressure": 1.15}),
]

# Run convergence study using sliding window approach (default tuple_size=3)
study = ConvergenceStudy(meshes, standard=AnalysisStandard.ASME_VV20_2009)
results = study.perform_analysis()

# Export results
from convergence_verification_program.report import save_report
save_report(results, "convergence_report.md")
```

### Using the CLI

```bash
# Analyze mesh data from JSON file
converge-checker --input meshes.json --standard ASME --output report.md

# Generate plots and PDF report
converge-checker --input meshes.json --standard ASME --format pdf --plots

# Long-format CSV (quantity, n_elements, value), shell mesh, summary table
converge-checker --input examples/data/blade-mesh-study.csv --dim 2 --summary
```

A CSV input has one row per mesh and per quantity; lines starting with `#`
hold the source and units. `--dim` turns element counts into refinement
ratios, r = (N_fine / N_coarse)^(1/dim): use 2 for shell or plane meshes and 3
for solid meshes. `--summary` prints, for each quantity, the finest three
meshes as a Markdown table (φ1–φ3, r21, r32, p, φ_ext, e_a, e_ext, GCI_fine,
asymptotic ratio, convergence type), ready for a paper's mesh-convergence
table. Aim for a refinement ratio above 1.3.

## Method

Each window of three meshes (coarse 3, medium 2, fine 1) follows the procedure
of Celik et al. (2008), "Procedure for estimation and reporting of uncertainty
due to discretization in CFD applications", J. Fluids Eng. 130(7), 078001:

- **Apparent order** p from all three solutions (Eq. 3), solved by fixed-point
  iteration. Non-constant refinement ratios and oscillatory convergence are
  handled.
- **Richardson extrapolation** φ_ext = φ1 + (φ1 − φ2) / (r21^p − 1), and its
  relative error e_ext (`extrapolated_value`, `extrapolated_rel_error`).
- **GCI** = Fs · e_a / (r21^p − 1), with e_a = |(φ1 − φ2) / φ1| (`gci_finest_pair`,
  in percent).
- **Asymptotic-range check** GCI_32 / (r21^p · GCI_21), which should be close
  to 1 (`asymptotic_ratio_table`). The standard's `asymptotic_ratio` is the
  allowed deviation from 1 (0.3 for ASME V&V20 accepts 0.7 to 1.3).
- **Classification**: `oscillatory` if the solution changes direction,
  `asymptotic` if the check passes (and p is within `order_tolerance` of
  `expected_order` when one is given), otherwise `uncertain`.

`tests/test_celik.py` reproduces the worked examples in Table 1 of Celik et al.

## License

MIT License - see LICENSE.txt for details.
