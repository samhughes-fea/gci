# Step-by-Step Release Guide for v0.1.0

This guide walks you through releasing version 0.1.0 of the convergence verification program.

## Prerequisites

- ✅ Version already set to 0.1.0 in `pyproject.toml` and `__init__.py`
- ✅ CHANGELOG.md already created
- ✅ All tests passing (100/100)
- ✅ Documentation complete

## Step 1: Final Pre-Release Checks

Run these commands to ensure everything is ready:

```bash
# Run all tests one more time
python -m pytest tests/ -v

# Verify imports work
python -c "from convergence_verification_program import MeshData, ConvergenceStudy; print('OK')"

# Check version consistency
python -c "from convergence_verification_program import __version__; print(f'Version: {__version__}')"
```

Expected output: Version should be `0.1.0`

## Step 2: Commit All Changes

Commit all your work:

```bash
# Add all files (excluding __pycache__ and .coverage)
git add .
git add .github/
git add requirements.txt
git add RELEASE_READINESS.md
git add tests/test_performance.py
git add tests/test_study.py

# Commit with a descriptive message
git commit -m "Prepare for v0.1.0 release

- Add comprehensive test suite (100 tests)
- Add CI/CD pipeline with GitHub Actions
- Enhance security with input validation
- Improve error messages and user experience
- Update development status to Beta
- Add CHANGELOG.md and release documentation
- Create example usage scripts
- Fix bugs in intra-tuple analysis
- Add performance tests
- Complete documentation with sliding window terminology"
```

## Step 3: Create Release Branch (Optional but Recommended)

```bash
# Create and switch to release branch
git checkout -b release/v0.1.0

# Push release branch
git push origin release/v0.1.0
```

## Step 4: Create Git Tag

Tag the release:

```bash
# Create annotated tag
git tag -a v0.1.0 -m "Release v0.1.0 - Initial Beta Release

First beta release of convergence verification program.
Features:
- Sliding window convergence analysis
- ASME V&V20-2009 and NASA CFD2030 standards support
- Comprehensive reporting (TXT, MD, LaTeX, PDF)
- CLI interface
- Full test suite (100 tests)
- CI/CD pipeline"

# Push tag to remote
git push origin v0.1.0
```

## Step 5: Create GitHub Release

1. **Go to your GitHub repository**: https://github.com/samhughes/convergence_verification_program

2. **Click "Releases"** (on the right sidebar, or go to `/releases`)

3. **Click "Draft a new release"**

4. **Fill in the release form**:
   - **Tag**: Select `v0.1.0` (or type it)
   - **Release title**: `v0.1.0 - Initial Beta Release`
   - **Description**: Copy the content from `CHANGELOG.md` section for v0.1.0
   - **Check**: "Set as the latest release"
   - **Check**: "Set as a pre-release" (since it's Beta)

5. **Click "Publish release"**

## Step 6: Build and Publish to PyPI

### Option A: Automated (Recommended)

If you've configured the `PYPI_API_TOKEN` secret in GitHub:

1. The GitHub Actions workflow will automatically build and publish when you create the release
2. Check the Actions tab to see the build progress
3. Wait for the workflow to complete

### Option B: Manual Upload

If automated publishing isn't set up:

```bash
# Install build tools
pip install build twine

# Build the package
python -m build

# Check the package
twine check dist/*

# Upload to PyPI (requires PyPI credentials)
# You'll need to create an API token at https://pypi.org/manage/account/token/
twine upload dist/*
```

**Note**: For first-time PyPI upload, you need to:
1. Create account at https://pypi.org
2. Create API token at https://pypi.org/manage/account/token/
3. Use token as username and `__token__` as password, or set environment variable:
   ```bash
   export TWINE_USERNAME=__token__
   export TWINE_PASSWORD=pypi-YourAPITokenHere
   ```

## Step 7: Verify Release

After publishing:

1. **Check PyPI**: Visit https://pypi.org/project/convergence-verification-program/
   - Should show version 0.1.0
   - Should have download links

2. **Test Installation**:
   ```bash
   # Create a clean virtual environment
   python -m venv test_install
   test_install\Scripts\activate  # On Windows
   # source test_install/bin/activate  # On Linux/Mac
   
   # Install from PyPI
   pip install convergence-verification-program==0.1.0
   
   # Test it works
   python -c "from convergence_verification_program import MeshData; print('Installation successful!')"
   converge-checker --help
   ```

3. **Verify GitHub Release**: Check that the release appears on GitHub with all details

## Step 8: Post-Release Tasks

### Merge Release Branch (if created)

```bash
# Switch back to main
git checkout main

# Merge release branch
git merge release/v0.1.0

# Push to main
git push origin main
```

### Update Development Version (for next release)

After release, update version for development:

```bash
# Update to next dev version (e.g., 0.1.1.dev0 or 0.2.0.dev0)
# Edit pyproject.toml and __init__.py
# Then commit
git add pyproject.toml src/convergence_verification_program/__init__.py
git commit -m "Bump version to 0.1.1.dev0 for development"
git push origin main
```

### Announce Release (Optional)

- Update project README if needed
- Post on relevant forums/communities
- Update project website if you have one

## Troubleshooting

### Build Fails
- Check that `pyproject.toml` is valid
- Ensure all dependencies are listed correctly
- Try building in a clean environment

### PyPI Upload Fails
- Verify API token is correct
- Check package name isn't already taken (it should be fine)
- Ensure you have proper permissions

### GitHub Actions Fails
- Check Actions tab for error details
- Verify `PYPI_API_TOKEN` secret is set correctly
- Check workflow YAML syntax

## Quick Reference Commands

```bash
# Full release workflow (after committing)
git tag -a v0.1.0 -m "Release v0.1.0"
git push origin v0.1.0
git push origin main  # or release branch

# Then create release on GitHub web interface
# Then build and upload (if manual):
python -m build
twine upload dist/*
```

## Next Steps After Release

1. Monitor PyPI for download statistics
2. Watch GitHub Issues for user feedback
3. Plan v0.2.0 features based on user needs
4. Continue development on main branch

---

**Congratulations on your first release! 🎉**

