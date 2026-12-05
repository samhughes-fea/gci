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

### One result on three meshes

```python
from convergence_verification_program import grid_convergence_index

g = grid_convergence_index(h=[0.01, 0.02, 0.04], values=[1.0001, 1.0004, 1.0016])
print(g.order, g.extrapolated, g.gci)   # observed order, extrapolated value, GCI (fraction)
```

`MeshData` takes either `node_count` (with `dim`) or a representative element size `h`.

### Using the CLI

```bash
# Analyze mesh data from JSON file
converge-checker --input meshes.json --standard ASME --output report.md

# Generate plots and PDF report
converge-checker --input meshes.json --standard ASME --format pdf --plots

# Long-format CSV, shell meshes: print the mesh-convergence table
converge-checker --input examples/data/blade-mesh-study.csv --dim 2 --summary
```

A CSV input has one row per mesh and per quantity, with columns `quantity`,
`value`, and `n_elements` (a count) or `h` (an element size). Lines starting
with `#` hold the source and units. `--dim` turns counts into sizes,
h = N^(-1/dim): 2 for shell or plane meshes, 3 for solid meshes. `--summary`
prints, for each quantity, the GCI over its three finest meshes as a Markdown
table (φ1–φ3, r21, r32, p, φ_ext, e_a, e_ext, GCI_fine, asymptotic ratio and
convergence type), ready for a paper's mesh-convergence table. Aim for
refinement ratios above 1.3.

## License

MIT License - see LICENSE.txt for details.
