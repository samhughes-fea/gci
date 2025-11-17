# Release Process

This document describes the versioning scheme and release process for the convergence verification program.

## Versioning Scheme

We follow [Semantic Versioning](https://semver.org/) (SemVer):

- **MAJOR.MINOR.PATCH** (e.g., 1.2.3)
- **MAJOR**: Breaking changes that are not backward compatible
- **MINOR**: New features that are backward compatible
- **PATCH**: Bug fixes that are backward compatible

### Current Version

The current version is **0.1.0** (Beta).

## Release Checklist

Before creating a release, ensure:

- [ ] All tests pass (`pytest tests/`)
- [ ] Code coverage is above 80% (`pytest --cov`)
- [ ] Linting passes (`flake8`, `black --check`, `mypy`)
- [ ] Security checks pass (`safety check`, `pip-audit`)
- [ ] Documentation is up to date
- [ ] CHANGELOG.md is updated
- [ ] Version number is updated in:
  - `pyproject.toml`
  - `src/convergence_verification_program/__init__.py`
- [ ] All dependencies are up to date

## Release Steps

### 1. Update Version

Update the version in:
- `pyproject.toml`: `version = "X.Y.Z"`
- `src/convergence_verification_program/__init__.py`: `__version__ = "X.Y.Z"`

### 2. Update CHANGELOG

Add a new section to `CHANGELOG.md` with:
- Version number and release date
- List of changes (Added, Changed, Fixed, Removed)
- Migration notes if breaking changes

### 3. Create Release Branch

```bash
git checkout -b release/vX.Y.Z
git add .
git commit -m "Bump version to X.Y.Z"
git push origin release/vX.Y.Z
```

### 4. Create GitHub Release

1. Go to GitHub repository
2. Click "Releases" → "Draft a new release"
3. Tag version: `vX.Y.Z`
4. Title: `vX.Y.Z - Release Title`
5. Description: Copy from CHANGELOG.md
6. Check "Set as the latest release"
7. Click "Publish release"

### 5. Automated Build and Publish

The GitHub Actions workflow (`.github/workflows/ci.yml`) will automatically:
- Build the package
- Publish to PyPI (if `PYPI_API_TOKEN` secret is configured)

### 6. Verify Release

- Check PyPI: https://pypi.org/project/convergence-verification-program/
- Test installation: `pip install convergence-verification-program==X.Y.Z`
- Verify documentation is updated

## Manual Release (if needed)

If automated release fails:

```bash
# Install build tools
pip install build twine

# Build package
python -m build

# Check package
twine check dist/*

# Upload to PyPI (requires credentials)
twine upload dist/*
```

## Post-Release

1. Merge release branch to main
2. Create a new development branch for next version
3. Update version to next development version (e.g., `X.Y.Z+1.dev0`)
4. Announce release (if applicable)

## Version History

- **0.1.0** (Beta) - Initial release with core functionality

