# Convergence Verification Program

A modular toolkit for analyzing grid convergence and numerical uncertainty in computational simulations.
Designed to be agnostic, extensible, and standards-compliant.

## Features

- ✅ GCI-based convergence analysis
- ✅ Support for ASME V&V20 and NASA CFD2030 standards
- ✅ Richardson extrapolation and order-of-accuracy estimation
- ✅ Convergence type classification (asymptotic, oscillatory, uncertain)
- ✅ Auto-generated reports (text, Markdown, LaTeX)
- ✅ Modular mesh and parameter validation
- ✅ Expected order validation
- ✅ Error bounds and confidence intervals
- ✅ Comprehensive test suite

## Installation

### Prerequisites

- Python 3.8 or higher
- pip

### Basic Installation

```bash
pip install -e .
```

### Development Installation

For development with testing and linting tools:

```bash
pip install -e ".[dev]"
```

### Optional Dependencies

For PDF export:

```bash
pip install -e ".[pdf]"
```

## Quick Start

### Basic Usage

```python
from convergence_verification_program import MeshData, ConvergenceStudy
from convergence_verification_program.standards import AnalysisStandard

# Create mesh data
meshes = [
    MeshData(
        identifier="coarse",
        node_count=1000,
        parameters={"lift": 100.0, "drag": 50.0},
        dim=3
    ),
    MeshData(
        identifier="medium",
        node_count=8000,
        parameters={"lift": 101.0, "drag": 50.5},
        dim=3
    ),
    MeshData(
        identifier="fine",
        node_count=64000,
        parameters={"lift": 101.2, "drag": 50.6},
        dim=3
    ),
]

# Create and run convergence study
study = ConvergenceStudy(
    meshes=meshes,
    standard=AnalysisStandard.ASME_VV20_2009
)

results = study.perform_analysis()

# Generate report
from convergence_verification_program.report import save_report
save_report(results, "convergence_report.txt")
```

### Loading Mesh Data from JSON

```python
import json
from convergence_verification_program.mesh import MeshData

with open("meshes.json", "r") as f:
    mesh_data = json.load(f)

meshes = [MeshData.from_dict(m) for m in mesh_data]
```

### Using Custom Standards

```python
from convergence_verification_program.standards import StandardRegistry

custom_params = {
    "min_refinement": 1.2,
    "max_refinement": 2.5,
    "asymptotic_ratio": 0.3,
    "safety_factor": 1.2,
    "order_tolerance": 0.1,
    "expected_order": 2.0  # Optional: specify expected convergence order
}

StandardRegistry.register_custom_standard("MY_STANDARD", custom_params)
```

## API Overview

### Core Classes

#### `MeshData`
Represents a single mesh with results.

```python
mesh = MeshData(
    identifier="mesh1",
    node_count=1000,
    parameters={"velocity": 10.0},
    dim=3,  # Optional, default 3
    units={"velocity": "m/s"}  # Optional
)
```

#### `ConvergenceStudy`
Main class for performing convergence analysis.

```python
study = ConvergenceStudy(
    meshes=[...],
    standard=AnalysisStandard.ASME_VV20_2009,
    tuple_size=3  # Optional, default 3
)

results = study.perform_analysis()
```

### Key Functions

- `validate_mesh_sequence()` - Validate mesh refinement ratios
- `export_report()` - Generate formatted report string
- `save_report()` - Save report to file

### Report Formats

Reports can be generated in three formats:
- **TXT**: Plain text format
- **MD**: Markdown format  
- **TEX**: LaTeX format

Set the format in `config.py` or modify `REPORT_FORMAT`:

```python
from convergence_verification_program.config import REPORT_FORMAT
REPORT_FORMAT = "md"  # Options: "txt", "md", "tex"
```

## Example Workflow

See `examples/` directory for complete examples:
- `basic_usage.py` - Simple 3-mesh example
- `advanced_usage.py` - Multi-parameter, multi-tuple analysis
- `standards_comparison.py` - Comparing different standards

## Testing

Run the test suite:

```bash
pytest
```

Run with coverage:

```bash
pytest --cov=convergence_verification_program
```

## Documentation

For detailed API documentation, see the docstrings in each module. Key modules:

- `mesh.py` - Mesh data structures
- `study.py` - Convergence study orchestration
- `standards.py` - Standards definitions and validation
- `validation.py` - Mesh validation functions
- `report.py` - Report generation
- `numerics.py` - Numerical utilities

## Contributing

Contributions are welcome! Please ensure:
- All tests pass
- Code is formatted with black
- Linting passes with ruff
- New features include tests

## License

See LICENSE.txt for license information.