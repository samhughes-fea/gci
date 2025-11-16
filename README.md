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

## Documentation

Build the documentation with MkDocs:

```bash
# Install docs dependencies first
pip install -e '.[docs]'

# Serve locally for development
mkdocs serve

# Build static HTML
mkdocs build

# Deploy to GitHub Pages (if configured)
mkdocs gh-deploy
```

For PDF export support:
```bash
pip install -e '.[pdf]'
```

For documentation development:
```bash
pip install -e '.[docs]'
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

# Run convergence study
study = ConvergenceStudy(meshes, standard=AnalysisStandard.ASME_VV20)
results = study.perform_analysis()

# Export results
from convergence_verification_program.report import save_report
save_report(results, "convergence_report.md")
```

## Documentation

Full documentation is available at [docs/](docs/).

To build documentation locally:

```bash
pip install -e '.[docs]'
mkdocs serve
```

Then visit http://127.0.0.1:8000

## License

MIT License - see LICENSE.txt for details.
