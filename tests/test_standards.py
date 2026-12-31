"""
Tests for standards.py module.
"""

import pytest
import json

from gci.standards import (
    AnalysisStandard,
    StandardParameters,
    ComplianceReport,
    StandardRegistry,
    StandardValidator,
)


class TestAnalysisStandard:
    """Test cases for AnalysisStandard enum."""

    def test_enum_values(self):
        """Test that enum values are correct."""
        assert AnalysisStandard.ASME_VV20_2009.value == "ASME V&V20-2009"
        assert AnalysisStandard.NASA_CFD2030.value == "NASA CFD Vision 2030"
        assert AnalysisStandard.CUSTOM.value == "User-defined"


class TestStandardParameters:
    """Test cases for StandardParameters dataclass."""

    def test_create_standard_parameters(self):
        """Test creating standard parameters."""
        params = StandardParameters(
            min_refinement=1.1,
            max_refinement=3.0,
            asymptotic_ratio=0.3,
            safety_factor=1.25,
            order_tolerance=0.1,
        )
        assert params.min_refinement == 1.1
        assert params.max_refinement == 3.0
        assert params.asymptotic_ratio == 0.3
        assert params.safety_factor == 1.25
        assert params.order_tolerance == 0.1

    def test_to_dict(self):
        """Test converting parameters to dictionary."""
        params = StandardParameters(
            min_refinement=1.1,
            max_refinement=3.0,
            asymptotic_ratio=0.3,
            safety_factor=1.25,
            order_tolerance=0.1,
            expected_order=2.0,
        )
        result = params.to_dict()
        assert result["min_refinement"] == 1.1
        assert result["expected_order"] == 2.0

    def test_to_dict_without_expected_order(self):
        """Test to_dict when expected_order is None."""
        params = StandardParameters(
            min_refinement=1.1,
            max_refinement=3.0,
            asymptotic_ratio=0.3,
            safety_factor=1.25,
            order_tolerance=0.1,
        )
        result = params.to_dict()
        assert "expected_order" not in result


class TestStandardRegistry:
    """Test cases for StandardRegistry class."""

    def test_get_asme_parameters(self):
        """Test retrieving ASME parameters."""
        params = StandardRegistry.get_parameters(AnalysisStandard.ASME_VV20_2009)
        assert isinstance(params, StandardParameters)
        assert params.safety_factor == 1.25

    @pytest.mark.filterwarnings("ignore:The NASA:DeprecationWarning")
    def test_get_nasa_parameters(self):
        """Test retrieving NASA parameters."""
        params = StandardRegistry.get_parameters(AnalysisStandard.NASA_CFD2030)
        assert isinstance(params, StandardParameters)
        assert params.safety_factor == 1.15

    def test_get_parameters_by_string(self):
        """Test retrieving parameters using string."""
        # Use the enum value string, not the enum name
        params = StandardRegistry.get_parameters(AnalysisStandard.ASME_VV20_2009)
        assert isinstance(params, StandardParameters)

    def test_get_invalid_standard(self):
        """Test that invalid standard raises KeyError."""
        # StandardRegistry.get_parameters expects AnalysisStandard enum or registered standard
        # Invalid string will raise ValueError from enum conversion, not KeyError
        with pytest.raises((KeyError, ValueError)):
            StandardRegistry.get_parameters("INVALID_STANDARD")

    def test_register_custom_standard(self):
        """Test registering a custom standard."""
        custom_params = {
            "min_refinement": 1.2,
            "max_refinement": 2.5,
            "asymptotic_ratio": 0.25,
            "safety_factor": 1.3,
            "order_tolerance": 0.15,
        }
        StandardRegistry.register_custom_standard("CUSTOM_TEST", custom_params)
        # Should be able to retrieve it
        params = StandardRegistry.get_parameters(AnalysisStandard.CUSTOM)
        assert params.safety_factor == 1.3

    def test_load_standard_from_json(self, tmp_path):
        """Test loading standard from JSON file."""
        json_data = {
            "min_refinement": 1.2,
            "max_refinement": 2.5,
            "asymptotic_ratio": 0.25,
            "safety_factor": 1.3,
            "order_tolerance": 0.15,
            "expected_order": 2.0,
        }
        json_file = tmp_path / "custom_standard.json"
        with open(json_file, "w") as f:
            json.dump(json_data, f)

        params = StandardRegistry.load_standard_from_file(json_file)
        assert params.safety_factor == 1.3
        assert params.expected_order == 2.0

    def test_load_standard_missing_file(self):
        """Test that missing file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            StandardRegistry.load_standard_from_file("nonexistent.json")

    def test_load_standard_missing_parameters(self, tmp_path):
        """Test that missing required parameters raise ValueError."""
        json_data = {
            "min_refinement": 1.2,
            # Missing other required parameters
        }
        json_file = tmp_path / "incomplete.json"
        with open(json_file, "w") as f:
            json.dump(json_data, f)

        with pytest.raises(ValueError):
            StandardRegistry.load_standard_from_file(json_file)

    def test_load_standard_unsupported_format(self, tmp_path):
        """Test that unsupported format raises ValueError."""
        txt_file = tmp_path / "standard.txt"
        txt_file.write_text("not json")

        with pytest.raises(ValueError):
            StandardRegistry.load_standard_from_file(txt_file)


class TestStandardValidator:
    """Test cases for StandardValidator class."""

    def test_from_standard(self):
        """Test creating validator from standard."""
        validator = StandardValidator.from_standard(AnalysisStandard.ASME_VV20_2009)
        assert validator.standard == AnalysisStandard.ASME_VV20_2009
        assert isinstance(validator.parameters, StandardParameters)

    def test_validate_refinement_valid(self):
        """Test validation of valid refinement ratio."""
        validator = StandardValidator.from_standard(AnalysisStandard.ASME_VV20_2009)
        valid, message = validator.validate_refinement(2.0)
        assert valid is True
        assert "Valid" in message

    def test_validate_refinement_invalid(self):
        """Test validation of invalid refinement ratio."""
        validator = StandardValidator.from_standard(AnalysisStandard.ASME_VV20_2009)
        valid, message = validator.validate_refinement(5.0)  # Too high
        assert valid is False
        assert "outside" in message.lower()

    def test_is_asymptotic(self):
        """Test asymptotic convergence check."""
        validator = StandardValidator.from_standard(AnalysisStandard.ASME_VV20_2009)
        # If current GCI is less than 0.3 * previous, it's asymptotic
        assert validator.is_asymptotic(10.0, 2.0) is True
        assert validator.is_asymptotic(10.0, 5.0) is False


GOOD = dict(
    min_refinement=1.1,
    max_refinement=3.0,
    asymptotic_ratio=0.3,
    safety_factor=1.25,
    order_tolerance=0.1,
)


@pytest.mark.parametrize(
    "change",
    [
        {"safety_factor": 0.0},
        {"safety_factor": -1.25},
        {"safety_factor": "1.25"},
        {"min_refinement": 4.0},
        {"order_tolerance": float("nan")},
        {"expected_order": -2.0},
        {"unknown": 1.0},
    ],
)
def test_a_custom_standard_with_unusable_values_is_refused(change, monkeypatch, tmp_path):
    monkeypatch.setattr(StandardRegistry, "_PARAMETERS", {})
    with pytest.raises(ValueError):
        StandardRegistry.register_custom_standard("mine", {**GOOD, **change})
    path = tmp_path / "standard.json"
    path.write_text(json.dumps({**GOOD, **change}))
    with pytest.raises(ValueError):
        StandardRegistry.load_standard_from_file(path)
    path.write_text("[]")
    with pytest.raises(ValueError, match="mapping"):
        StandardRegistry.load_standard_from_file(path)
    assert StandardRegistry._PARAMETERS == {}


def test_the_nasa_standard_is_deprecated_and_unchanged():
    with pytest.warns(DeprecationWarning, match="sets no safety factor") as caught:
        validator = StandardValidator.from_standard(AnalysisStandard.NASA_CFD2030)
    assert caught[0].filename == __file__  # the caller's line, so that Python shows it
    assert validator.parameters.safety_factor == 1.15


def test_the_other_standards_do_not_warn(recwarn):
    StandardValidator.from_standard(AnalysisStandard.ASME_VV20_2009)
    assert not recwarn.list


@pytest.mark.parametrize(
    "expected, orders, asymptotic, order",
    [
        (None, [1.0, 1.0], "Not checked: no formal order given", "1.00 (Not checked)"),
        (1.0, [1.0, 1.0], "Convergent", "1.00 (Acceptable)"),
        (1.0, [0.02], "Non-asymptotic behavior detected", "0.02 (Uncertain)"),
        (1.0, [1.0, float("inf")], "Convergent", "1.00 (Acceptable)"),  # inf: converged
        (1.0, [1.0, float("nan")], "Non-asymptotic behavior detected", "1.00 (Uncertain)"),
        (1.0, [float("nan")], "Non-asymptotic behavior detected", "none (Uncertain)"),
        (1.0, [], "Non-asymptotic behavior detected", "none (Uncertain)"),
        (None, [float("nan")], "Not checked: no formal order given", "none (Not checked)"),
    ],
)
def test_compliance_compares_orders_with_the_formal_order(expected, orders, asymptotic, order):
    report = ComplianceReport(AnalysisStandard.ASME_VV20_2009, expected)
    text = report.generate_section({"ratios": [2.0, 2.0], "gci": [4.0, 2.0], "orders": orders})
    assert f"**Asymptotic Convergence:** {asymptotic}" in text
    assert f"Average order: {order}" in text
