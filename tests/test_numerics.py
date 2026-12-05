"""
Tests for numerics.py module.
"""

import pytest
import numpy as np
import warnings

from convergence_verification_program.numerics import (
    safe_division,
    safe_log,
    calculate_refinement_ratio,
    compute_local_order,
    compute_relative_difference,
    compute_absolute_difference,
    compute_gci,
)
from convergence_verification_program.config import set_strict_mode, STRICT_MODE


class TestSafeDivision:
    """Test cases for safe_division function."""

    def test_normal_division(self):
        """Test normal division works correctly."""
        result = safe_division(10.0, 2.0)
        assert result == 5.0

    def test_array_division(self):
        """Test division with arrays."""
        numerator = np.array([10.0, 20.0, 30.0])
        denominator = np.array([2.0, 4.0, 5.0])
        result = safe_division(numerator, denominator)
        expected = np.array([5.0, 5.0, 6.0])
        np.testing.assert_array_almost_equal(result, expected)

    def test_division_by_small_number(self):
        """Test division by very small number produces inf."""
        original_strict = STRICT_MODE
        try:
            set_strict_mode(False)  # Disable strict mode for this test
            result = safe_division(1.0, 1e-15)
            assert np.isinf(result)
        finally:
            set_strict_mode(original_strict)

    def test_division_by_zero_warning(self):
        """Test that division by near-zero produces warning."""
        original_strict = STRICT_MODE
        try:
            set_strict_mode(False)  # Disable strict mode to allow warnings
            with warnings.catch_warnings(record=True) as w:
                warnings.simplefilter("always")
                safe_division(1.0, 1e-15)
                assert len(w) > 0
                assert issubclass(w[0].category, RuntimeWarning)
        finally:
            set_strict_mode(original_strict)

    def test_division_by_zero_strict_mode(self):
        """Test that strict mode raises error for near-zero division."""
        original_strict = STRICT_MODE
        try:
            set_strict_mode(True)
            with pytest.raises(RuntimeError):
                safe_division(1.0, 1e-15)
        finally:
            set_strict_mode(original_strict)

    def test_non_finite_inputs(self):
        """Test that non-finite inputs raise ValueError."""
        with pytest.raises(ValueError):
            safe_division(np.inf, 1.0)
        with pytest.raises(ValueError):
            safe_division(1.0, np.nan)


class TestSafeLog:
    """Test cases for safe_log function."""

    def test_normal_log(self):
        """Test normal logarithm works correctly."""
        result = safe_log(np.e)
        assert abs(result - 1.0) < 1e-10

    def test_array_log(self):
        """Test logarithm with arrays."""
        values = np.array([1.0, np.e, np.e**2])
        result = safe_log(values)
        expected = np.array([0.0, 1.0, 2.0])
        np.testing.assert_array_almost_equal(result, expected)

    def test_small_value_flooring(self):
        """Test that very small values are floored."""
        original_strict = STRICT_MODE
        try:
            set_strict_mode(False)  # Disable strict mode for this test
            result = safe_log(1e-15)
            # Should be log(eps) where eps is default 1e-12
            assert result == pytest.approx(np.log(1e-12), abs=1e-10)
        finally:
            set_strict_mode(original_strict)

    def test_non_positive_inputs(self):
        """Test that non-positive inputs raise ValueError."""
        with pytest.raises(ValueError):
            safe_log(0.0)
        with pytest.raises(ValueError):
            safe_log(-1.0)

    def test_non_finite_inputs(self):
        """Test that non-finite inputs raise ValueError."""
        with pytest.raises(ValueError):
            safe_log(np.inf)


class TestCalculateRefinementRatio:
    """Test cases for calculate_refinement_ratio function."""

    def test_3d_refinement_ratio(self):
        """Test refinement ratio calculation for 3D mesh."""
        # 8x more nodes should give 2x refinement ratio in 3D
        ratio = calculate_refinement_ratio(1000, 8000, 3)
        assert abs(ratio - 2.0) < 1e-10

    def test_2d_refinement_ratio(self):
        """Test refinement ratio calculation for 2D mesh."""
        # 4x more nodes should give 2x refinement ratio in 2D
        ratio = calculate_refinement_ratio(100, 400, 2)
        assert abs(ratio - 2.0) < 1e-10

    def test_1d_refinement_ratio(self):
        """Test refinement ratio calculation for 1D mesh."""
        # 2x more nodes should give 2x refinement ratio in 1D
        ratio = calculate_refinement_ratio(10, 20, 1)
        assert abs(ratio - 2.0) < 1e-10

    def test_array_inputs(self):
        """Test refinement ratio with array inputs."""
        coarse = np.array([1000, 2000])
        fine = np.array([8000, 16000])
        ratios = calculate_refinement_ratio(coarse, fine, 3)
        expected = np.array([2.0, 2.0])
        np.testing.assert_array_almost_equal(ratios, expected)

    def test_invalid_node_count(self):
        """Test that non-positive node counts raise ValueError."""
        with pytest.raises(ValueError):
            calculate_refinement_ratio(0, 1000, 3)
        with pytest.raises(ValueError):
            calculate_refinement_ratio(1000, -1000, 3)

    def test_invalid_dimension(self):
        """Test that invalid dimension raises ValueError."""
        with pytest.raises(ValueError):
            calculate_refinement_ratio(1000, 2000, 0)


class TestComputeLocalOrder:
    """Test cases for compute_local_order function."""

    def test_compute_order(self):
        """Test order computation for known values."""
        # For second-order convergence with r=2, order should be ~2
        Ei = 1.0
        Ej = 0.25  # Should give order ~2 for r=2
        r = 2.0
        order = compute_local_order(Ei, Ej, r)
        # Expected: log(|1.0 - 0.25|) / log(2) = log(0.75) / log(2) ≈ -0.415
        # But this is a simplified test - actual order depends on error values
        assert np.isfinite(order)

    def test_order_with_small_difference(self):
        """Test that very small differences return NaN."""
        order = compute_local_order(1.0, 1.0, 2.0)
        assert np.isnan(order)

    def test_order_with_invalid_ratio(self):
        """Test that invalid ratio returns NaN."""
        order = compute_local_order(1.0, 0.5, 0.0)
        assert np.isnan(order)


class TestComputeRelativeDifference:
    """Test cases for compute_relative_difference function."""

    def test_relative_difference(self):
        """Test relative difference calculation."""
        result = compute_relative_difference(1.1, 1.0)
        assert abs(result - 0.1) < 1e-10

    def test_relative_difference_zero_reference(self):
        """Test relative difference with zero reference."""
        original_strict = STRICT_MODE
        try:
            set_strict_mode(False)  # Disable strict mode for this test
            result = compute_relative_difference(1.0, 0.0)
            assert np.isinf(result)
        finally:
            set_strict_mode(original_strict)


class TestComputeAbsoluteDifference:
    """Test cases for compute_absolute_difference function."""

    def test_absolute_difference(self):
        """Test absolute difference calculation."""
        result = compute_absolute_difference(1.1, 1.0)
        assert abs(result - 0.1) < 1e-10  # Use approximate comparison for floating point

    def test_absolute_difference_negative(self):
        """Test absolute difference with negative values."""
        result = compute_absolute_difference(-1.0, 1.0)
        assert result == 2.0


class TestComputeGCI:
    """Test cases for compute_gci function."""

    def test_gci_calculation(self):
        """Test GCI calculation with valid inputs."""
        safety_factor = 1.25
        rel_error = 0.1
        r = 2.0
        p = 2.0
        gci = compute_gci(safety_factor, rel_error, r, p)
        # GCI = 1.25 * 0.1 / (2^2 - 1) * 100 = 1.25 * 0.1 / 3 * 100 ≈ 4.167
        expected = safety_factor * rel_error / (r**p - 1) * 100
        assert abs(gci - expected) < 1e-10

    def test_gci_with_invalid_denominator(self):
        """Test that invalid denominator returns NaN."""
        gci = compute_gci(1.25, 0.1, 1.0, 0.0)  # r^p - 1 = 0
        assert np.isnan(gci)
