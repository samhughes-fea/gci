# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed
- Observed order now uses three solutions (Celik et al. 2008, Eq. 3) instead of
  ln|φi − φj| / ln r from a single pair, which gave negative orders and GCIs.
  `compute_local_order` is replaced by `compute_apparent_order`.
- Asymptotic-range check is now GCI_32 / (r21^p GCI_21) ≈ 1; `asymptotic_ratio`
  is the allowed deviation from 1.
- Classification no longer requires a near-integer order; it checks against
  `expected_order` when given.

### Added
- `extrapolated_value`, `extrapolated_rel_error` and `asymptotic_ratio_table`
  in each tuple result.
- Tests against the Celik et al. Table 1 worked examples.
- CLI reads long-format CSV (`quantity,n_elements,value`, `#` comment lines)
  with `--dim`, and `--summary` prints a Markdown GCI table per quantity
  (`report.gci_summary_markdown`).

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

[0.1.0]: https://github.com/samhughes/convergence_verification_program/releases/tag/v0.1.0
