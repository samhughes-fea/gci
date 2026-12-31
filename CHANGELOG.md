# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- The repository is now `samhughes-fea/gci`, and the package, import name and
  command line follow it: `pip install "gci @ git+https://github.com/samhughes-fea/gci@vX.Y.Z"`,
  `import gci` and `gci --input ...` (they were `convergence_verification_program` and
  `converge-checker`). The three-mesh module is `gci.three_mesh`; its names are
  also exported from `gci` itself. No release used the old names, so there is no alias.
- **A deliberate departure from Celik et al. (2008)**: when no positive order fits the three
  values, `GCIResult.diverging` is true and the order, extrapolated value and GCI are nan.
  Celik's absolute value gives such a sequence a positive order and a GCI, and this package
  used to report them. Stern et al. (2006) and Eca and Hoekstra (2006) hold that Richardson
  extrapolation gives no error estimate there (#12).
- **`convergence_type` is "asymptotic" only when a formal order is given** and every observed
  order in the window matches it. Without one, monotone data with an order is "monotonic", and
  the report says that the order was not checked. Any whole order, even 10, used to count as
  "asymptotic". `asymptotic_table` holds None where there is no order to compare with, and
  `ComplianceReport` judges orders by the same rule. It no longer
  raises on an order of nan or infinity, or on no orders. Orders and GCIs do not change (#17).

### Fixed

- `__email__` names the maintainer's current address, and the docs site and
  changelog links point at this repository's owner (`samhughes-fea`).
- **Observed order with uneven refinement ratios**: the fixed-point iteration in
  `three_mesh.py` need not converge when r32 is above r21^2, and then returned its last
  iterate or raised (exact second-order data with ratios 1.3 and 2 gave p = 3.71 and a GCI of
  0.52 % instead of 1.24 %). The order is now found by bisection. Tools that take their GCI
  from here get different numbers for such meshes; orders that were right stay the same to
  the solver tolerance (#12).
- `ConvergenceStudy` no longer raises on a constant result, a fine-mesh value of zero or
  values near 1e-12 and below, and a study in strict mode no longer turns the caller's own
  `RuntimeWarning`s into errors (#12).
- `convergence_type` is "asymptotic" when every observed order in the window matches the
  expected order (see above for when none is given). It used to need the GCI to fall below
  a fixed fraction, which rejected clean data at small ratios or first order, and round-off
  could label a clean four-mesh window "oscillatory". New labels: "converged" and
  "diverging" (#12).
- **Stored study results that change** (#14):
  - `gci_confidence_lower` and `gci_confidence_upper` are the GCI band on the fine-mesh value
    of each pair, as `GCIResult.band` is. They were centred on the extrapolated value, and
    swapped for negative results.
  - `rel_extrapolation_error` is relative to the extrapolated value, as in Celik et al. (2008,
    eq. 6), not to the fine-mesh value.
  - `gci_finest_pair` and the changes in GCI between windows are no longer rounded to 0.001,
    which stored a small GCI as zero.
  - `inter_tuple` belongs to the right window when an earlier one has an error, and only
    adjacent windows are compared.
  - Meshes that all have a node count, of which only some give `h`, are compared by node count
    alone. The two were mixed, which gave a wrong order.
- `GCIResult.band` is finite when the fine-mesh value is zero, and a mesh size of nan or
  infinity raises `ValueError`. No other three-mesh result changes (#14).
- Reports: Δorder and ΔGCI are the signed changes between windows (they were relative changes
  without a sign), small values keep their digits, nan is left out of error ranges, Markdown
  tables are separated and the LaTeX report compiles (#14).
- `gci --plots` writes the GCI plot, a plot that fails is reported, the order plot draws the
  standard's own tolerance, and `plot_all` leaves the caller's figures open (#14).
- `configure_logging` and `gci --enable-logging` write the log file (#14).
- A tuple size below 2 raises a clear `ValueError`, and `MeshData.from_dict` reads what
  `to_dict` writes (#14).
- **Stored study results that change** (#16):
  - `order_tuple_avg` counts each mesh triple once. For a tuple size of 4 or more the first
    was counted twice; a tuple size of 3 is not affected.
  - `monotonic_table` above level 1 is false where the differences are round-off; it used to
    depend on their sign.
  - `delta_gci` is nan, not 0, when the window before had a GCI of zero and this one has none.
  - `within_tolerance` is a plain `bool`, so results with an expected order can be written as
    JSON.
- A study accepts a refinement ratio that is outside a limit of the standard only by round-off,
  such as 0.121 / 0.11 for a limit of 1.1 (#16).
- `grid_convergence_index` with a fixed `order` gives a GCI when only the medium and coarse
  results agree, and refuses an order or safety factor that is not positive and finite. Results
  with an observed order do not change. `observed_order` is nan for non-finite data (#16).
- Custom standards with unusable values raise `ValueError` when they are registered (#16).
- Reports give the GCI its unit, read `config.REPORT_FORMAT` and `REPORT_FLOAT_PRECISION` when
  they are written, and keep bars in mesh names inside their table cell. The PDF report no
  longer loses tables longer than a page, or text in angle brackets (#16).
- Plots are written for parameters such as `dp/dx` (as `dp_dx_...png`), and a pair of meshes has
  the same place in every window (#16).

### Deprecated

- `AnalysisStandard.NASA_CFD2030` and `gci --standard NASA` raise a `DeprecationWarning`. The
  NASA CFD Vision 2030 report sets no safety factor or refinement limits, so these had no
  source. Their results do not change until the standard is removed in a later release. Use the
  ASME standard or a custom one (#15, #16).

### Added

- `ConvergenceStudy(..., expected_order=2)`, `gci --expected-order 2` and
  `ComplianceReport(..., expected_order=2)` give the formal order of the scheme. A report warns
  that the GCI may be too small when an observed order is above it (#17).
- `GCIResult.safety_factor` and `StandardParameters.allows_refinement` (#16).
- `gci --standard-file` reads a custom standard from JSON or YAML; `--standard CUSTOM` could
  not be used without it (#14).
- `order_validation` holds the `tolerance` it was judged by (#14).

## [0.2.0] - 2026-12-05

### Changed

- The repository follows the suite's development standard: the shared `tests.yml`
  (ruff, mypy, the suite on Python 3.11 to 3.13, the wheel alone and the examples),
  `release.yml`, CodeQL, labels, issue and pull request templates, `AGENTS.md`,
  `SCOPE.md`, `CONTRIBUTING.md`, `RELEASING.md` and `CITATION.cff`. The old
  `ci.yml`, its PyPI upload and the hand-run check scripts are gone (#6).
- `LICENSE` holds the MIT licence (the old `LICENSE.txt` was empty); the package
  metadata names it, the author email and project URLs are corrected, the version
  is read from `__version__`, and Python 3.11 is the minimum (#6).

### Fixed

- **Observed order of convergence**: v0.1.0 took the order from one pair of meshes as
  `log|phi_i - phi_j| / log r`, which depends on the units of the result (a clean
  second-order sequence gave p = -9.06, or 0.91 when scaled by 1000) and made every GCI,
  Richardson extrapolation and convergence class wrong. The order now comes from three
  meshes by the fixed-point procedure of Celik et al. (2008), and each pair takes the order
  of the triple that ends at it.
- Higher Richardson-table levels use the refinement ratio of the meshes they belong to.

### Added

- `grid_convergence_index(h, values)` and `GCIResult` (`gci.three_mesh`):
  the three-mesh GCI with extrapolated value, oscillation and converged-result handling,
  the asymptotic-range check and a fixed-order option. Tested against Celik et al. (2008) Table 1.
- `observed_order` and `size_from_count` helpers.
- `MeshData.h`: give a representative element size instead of a node count.

### Removed

- `numerics.compute_local_order` (the wrong pair-wise order).

## [0.1.0] - 2024-11-17

### Added

#### Core Features
- **Sliding Window Convergence Analysis**: Implemented intra-tuple and inter-tuple analysis using a sliding window approach
  - Intra-tuple analysis: Richardson extrapolation, GCI computation, and convergence classification within each window
  - Inter-tuple analysis: Comparison of convergence metrics between adjacent windows
  - Configurable tuple size (default: 3 meshes per window)

- **Standards Compliance**: Support for multiple convergence verification standards
  - ASME V&V20-2009 standard implementation
  - NASA CFD Vision 2030 standard implementation
  - Custom standard support via JSON/YAML configuration files

- **Comprehensive Reporting**: Multiple output formats for convergence analysis results
  - Plain text reports
  - Markdown reports with embedded visualizations
  - LaTeX reports
  - PDF reports (via WeasyPrint)

- **Visualization**: Built-in plotting capabilities
  - GCI evolution plots
  - Order of convergence evolution plots
  - Relative error evolution plots
  - Automatic embedding in reports

- **Command Line Interface**: Full-featured CLI for easy usage
  - JSON input file support
  - Multiple output formats
  - Plot generation
  - Verbose and logging options
  - Strict mode for enhanced error detection

#### Data Models
- **MeshData**: Pydantic-based mesh data model with validation
  - Support for 1D, 2D, and 3D meshes
  - Parameter storage with optional units
  - JSON serialization/deserialization
  - Automatic validation of node counts and dimensions

- **StandardParameters**: Configurable standard parameters
  - Refinement ratio bounds
  - Safety factors
  - Asymptotic convergence thresholds
  - Order tolerance settings

#### Validation & Error Handling
- **Comprehensive Validation**: Multi-level validation system
  - Mesh sequence validation (refinement ratios)
  - Parameter consistency checking
  - Dimension consistency checking
  - Mesh identifier uniqueness validation

- **Custom Exceptions**: Domain-specific exception hierarchy
  - `ConvergenceAnalysisError`: Base exception class
  - `InvalidRefinementSequenceError`: Invalid mesh refinement
  - `InvalidMeshParameterError`: Parameter inconsistencies
  - `AsymptoticConvergenceFailure`: Convergence criteria failures
  - Detailed error messages with debugging metadata

#### Security & Robustness
- **Input Validation**: Security hardening for file operations
  - Path traversal protection
  - File size limits (100 MB default)
  - Mesh count limits (1000 default)
  - UTF-8 encoding validation
  - Comprehensive error messages with troubleshooting tips

#### Configuration
- **Centralized Configuration**: Global configuration system
  - Strict mode for enhanced error detection
  - Logging configuration
  - Numerical tolerance settings
  - Report format and precision controls

### Changed

- **Development Status**: Updated from Alpha (3) to Beta (4) status
- **Documentation**: Enhanced with sliding window terminology and examples
- **Error Messages**: Improved user-facing error messages with actionable guidance

### Fixed

- Fixed missing `expected_order` parameter in `analyze_parameter` function
- Fixed undefined dictionary variables in intra-tuple analysis results
- Added missing `set_strict_mode` and `configure_logging` functions to config module
- Fixed path validation to be more practical while maintaining security

### Documentation

- Comprehensive API documentation via MkDocs
- User guides covering core concepts, mesh data, standards, and visualization
- Example usage scripts
- Installation and quick start guides
- Contributing guidelines

### Testing

- Comprehensive test suite with >80% code coverage target
  - Unit tests for all core modules
  - Integration tests for ConvergenceStudy
  - CLI tests
  - End-to-end workflow tests
  - Performance tests for large datasets
- Test fixtures and utilities for common test scenarios
- CI/CD pipeline with automated testing on multiple platforms and Python versions

### Infrastructure

- **CI/CD Pipeline**: GitHub Actions workflow
  - Multi-platform testing (Ubuntu, Windows, macOS)
  - Python 3.8, 3.9, 3.10, 3.11 support
  - Automated linting (flake8, black, mypy)
  - Test coverage reporting
  - Security scanning (safety, pip-audit)
  - Automated PyPI publishing on releases

- **Package Management**: Modern Python packaging
  - `pyproject.toml` configuration
  - Optional dependencies for PDF, docs, and dev tools
  - Proper entry points for CLI
  - Dependency management

### Known Limitations

- Vector-valued parameters not yet supported (planned for future release)
- GUI interface not implemented (marked as stretch goal)

---

## [Unreleased]

### Planned
- Support for vector-valued or field-based parameters
- Optional GUI interface (Tkinter or Streamlit)
- Additional convergence standards
- Performance optimizations for very large mesh sequences

---

[0.2.0]: https://github.com/samhughes-fea/gci/releases/tag/v0.2.0
