# src\gci\standards.py

from enum import Enum
from dataclasses import dataclass
from typing import Dict, Tuple, List, Union, Optional
from pathlib import Path
import json
import math
import sys
import warnings
from numbers import Real
from pydantic import BaseModel

try:
    import yaml

    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False


RATIO_ROUND_OFF = 1e-9
"""Relative round-off allowed when a refinement ratio is compared with a limit."""


def _warn_nasa_deprecated() -> None:
    """Warn at the line outside this package that asked for the NASA standard."""
    level, frame = 1, sys._getframe()
    package = __name__.split(".")[0]
    while frame.f_back is not None and frame.f_globals["__name__"].split(".")[0] == package:
        level, frame = level + 1, frame.f_back
    warnings.warn(
        "The NASA CFD Vision 2030 standard is deprecated and will be removed: the report of "
        "that name (NASA/CR-2014-218178) sets no safety factor or refinement limits. Its safety "
        "factor of 1.15 gives a GCI 8 % smaller than the 1.25 of Celik et al. (2008). Use "
        "ASME_VV20_2009 or a custom standard.",
        DeprecationWarning,
        stacklevel=level,
    )


class AnalysisStandard(Enum):
    """Supported verification standards.

    ``NASA_CFD2030`` is deprecated: its parameters have no published source.
    """

    ASME_VV20_2009 = "ASME V&V20-2009"
    NASA_CFD2030 = "NASA CFD Vision 2030"
    CUSTOM = "User-defined"


@dataclass(frozen=True)
class StandardParameters:
    """
    Numerical parameters for a specific analysis standard.

    Attributes
    ----------
    min_refinement : float
        Minimum allowed refinement ratio.
    max_refinement : float
        Maximum allowed refinement ratio.
    asymptotic_ratio : float
        Factor to check for asymptotic convergence.
    safety_factor : float
        Safety factor for numerical uncertainty.
    order_tolerance : float
        Acceptable tolerance in order of accuracy.
    expected_order : float, optional
        Expected order of convergence (e.g., 2.0 for second-order scheme).
        If None, no order validation is performed.
    residual_tol : float
        Default residual tolerance.
    """

    min_refinement: float
    max_refinement: float
    asymptotic_ratio: float
    safety_factor: float
    order_tolerance: float
    expected_order: Optional[float] = None
    residual_tol: float = 1e-6

    def __post_init__(self) -> None:
        """Refuse values that no study can use, such as a safety factor of zero."""
        for name, value in self.to_dict().items():
            if isinstance(value, bool) or not isinstance(value, Real) or math.isnan(value):
                raise ValueError(f"{name} must be a number, got {value!r}")
        if not 0.0 < self.min_refinement <= self.max_refinement:
            raise ValueError("refinement limits must satisfy 0 < min_refinement <= max_refinement")
        if not 0.0 < self.safety_factor < math.inf:
            raise ValueError("safety_factor must be positive and finite")
        if not 0.0 <= self.order_tolerance < math.inf:
            raise ValueError("order_tolerance must be zero or more, and finite")
        if self.expected_order is not None and not 0.0 < self.expected_order < math.inf:
            raise ValueError("expected_order must be positive and finite")

    def allows_refinement(self, ratio: float) -> bool:
        """True when ``ratio`` is within the limits, up to the round-off of computing it.

        A ratio such as 0.121 / 0.11 is 1.0999999999999999 in floating point, not 1.1.
        """
        return (
            self.min_refinement * (1.0 - RATIO_ROUND_OFF)
            <= ratio
            <= self.max_refinement * (1.0 + RATIO_ROUND_OFF)
        )

    def to_dict(self) -> Dict[str, float]:
        """
        Convert parameters to dictionary form.

        Returns
        -------
        Dict[str, float]
            Dictionary representation of the parameters.
        """
        result = {
            "min_refinement": self.min_refinement,
            "max_refinement": self.max_refinement,
            "asymptotic_ratio": self.asymptotic_ratio,
            "safety_factor": self.safety_factor,
            "order_tolerance": self.order_tolerance,
            "residual_tol": self.residual_tol,
        }
        if self.expected_order is not None:
            result["expected_order"] = self.expected_order
        return result


class StandardRegistry:
    """
    Central registry for standard configurations.
    Supports default and dynamically added custom standards.
    """

    _PARAMETERS = {
        AnalysisStandard.ASME_VV20_2009: StandardParameters(
            min_refinement=1.1,
            max_refinement=3.0,
            asymptotic_ratio=0.3,
            safety_factor=1.25,
            order_tolerance=0.1,
            expected_order=None,  # User-specified or scheme-dependent
        ),
        AnalysisStandard.NASA_CFD2030: StandardParameters(
            min_refinement=1.3,
            max_refinement=2.0,
            asymptotic_ratio=0.25,
            safety_factor=1.15,
            order_tolerance=0.05,
            expected_order=None,  # User-specified or scheme-dependent
        ),
    }

    @classmethod
    def get_parameters(cls, standard: Union[AnalysisStandard, str]) -> StandardParameters:
        """
        Retrieve parameters for specified standard.

        Parameters
        ----------
        standard : AnalysisStandard or str
            The selected verification standard.

        Returns
        -------
        StandardParameters
            Numerical parameters associated with the standard.

        Raises
        ------
        KeyError
            If the standard is not registered.
        """
        key = standard if isinstance(standard, AnalysisStandard) else AnalysisStandard(standard)
        if key not in cls._PARAMETERS:
            raise KeyError(f"Standard '{key}' not registered.")
        if key is AnalysisStandard.NASA_CFD2030:
            _warn_nasa_deprecated()
        return cls._PARAMETERS[key]

    @classmethod
    def register_custom_standard(cls, name: str, params: Dict[str, float]) -> None:
        """
        Register a custom standard.

        Parameters
        ----------
        name : str
            Name of the custom standard.
        params : Dict[str, float]
            Dictionary with required keys matching StandardParameters.

        Raises
        ------
        ValueError
            If required parameters are missing or invalid.
        """
        try:
            standard_enum = (
                AnalysisStandard(name)
                if name in AnalysisStandard.__members__
                else AnalysisStandard.CUSTOM
            )
        except ValueError:
            standard_enum = AnalysisStandard.CUSTOM

        try:
            cls._PARAMETERS[standard_enum] = StandardParameters(**params)
        except TypeError as e:
            raise ValueError(f"Invalid parameters: {e}") from e

    @classmethod
    def load_standard_from_file(
        cls, filepath: Union[str, Path], name: Optional[str] = None
    ) -> StandardParameters:
        """
        Load standard parameters from a JSON or YAML file.

        Parameters
        ----------
        filepath : str or Path
            Path to the standard definition file.
        name : str, optional
            Name identifier for the custom standard. If None, uses filename.

        Returns
        -------
        StandardParameters
            Loaded standard parameters.

        Raises
        ------
        FileNotFoundError
            If the file does not exist.
        ValueError
            If the file format is unsupported or parameters are invalid.
        """
        filepath = Path(filepath)
        if not filepath.exists():
            raise FileNotFoundError(f"Standard file not found: {filepath}")

        # Determine file format
        suffix = filepath.suffix.lower()

        if suffix == ".json":
            with open(filepath, "r") as f:
                data = json.load(f)
        elif suffix in (".yaml", ".yml"):
            if not YAML_AVAILABLE:
                raise ValueError("YAML support not available. Install pyyaml: pip install pyyaml")
            with open(filepath, "r") as f:
                data = yaml.safe_load(f)
        else:
            raise ValueError(f"Unsupported file format: {suffix}. Supported: .json, .yaml, .yml")

        if not isinstance(data, dict):
            raise ValueError("A standard file must hold a mapping of parameter names to values")

        # Validate required parameters
        required = [
            "min_refinement",
            "max_refinement",
            "asymptotic_ratio",
            "safety_factor",
            "order_tolerance",
        ]
        missing = [p for p in required if p not in data]
        if missing:
            raise ValueError(f"Missing required parameters: {missing}")

        # Create StandardParameters
        try:
            params = StandardParameters(**data)
        except TypeError as e:
            raise ValueError(f"Invalid parameter values: {e}")

        # Register with name if provided
        if name is None:
            name = filepath.stem
        cls.register_custom_standard(name, data)

        return params


class StandardValidator(BaseModel):
    """
    Performs standards-compliant validation checks.

    Attributes
    ----------
    standard : AnalysisStandard
        Verification standard being used.
    parameters : StandardParameters
        Numerical parameters associated with the standard.
    """

    standard: AnalysisStandard
    parameters: StandardParameters

    @classmethod
    def from_standard(cls, standard: Union[AnalysisStandard, str]) -> "StandardValidator":
        """
        Initialize validator from a standard.

        Parameters
        ----------
        standard : AnalysisStandard or str
            The selected verification standard.

        Returns
        -------
        StandardValidator
            A validator instance with fetched parameters.
        """
        return cls(
            standard=(
                standard if isinstance(standard, AnalysisStandard) else AnalysisStandard(standard)
            ),
            parameters=StandardRegistry.get_parameters(standard),
        )

    def validate_refinement(self, ratio: float) -> Tuple[bool, str]:
        """
        Check refinement ratio compliance.

        Parameters
        ----------
        ratio : float
            The refinement ratio to validate.

        Returns
        -------
        Tuple[bool, str]
            Compliance flag and explanatory message.
        """
        if not self.parameters.allows_refinement(ratio):
            return False, (
                f"Ratio {ratio:.2f} outside allowed range "
                f"[{self.parameters.min_refinement}, {self.parameters.max_refinement}]"
            )
        return True, "Valid refinement ratio"

    def is_asymptotic(self, previous_gci: float, current_gci: float) -> bool:
        """
        Check asymptotic convergence criteria.

        Parameters
        ----------
        previous_gci : float
            GCI value from coarser grid.
        current_gci : float
            GCI value from finer grid.

        Returns
        -------
        bool
            True if convergence is asymptotic.
        """
        return current_gci < self.parameters.asymptotic_ratio * previous_gci


class ComplianceReport:
    """
    Generates standards-compliant documentation.
    """

    def __init__(self, standard: AnalysisStandard, expected_order: Optional[float] = None):
        """
        Initialize the compliance report.

        Parameters
        ----------
        standard : AnalysisStandard
            The selected verification standard.
        expected_order : float, optional
            Formal order of the scheme. Default is the standard's own, which may be none;
            the observed orders are then reported but not judged.
        """
        self.validator = StandardValidator.from_standard(standard)
        self.expected_order = (
            expected_order
            if expected_order is not None
            else self.validator.parameters.expected_order
        )

    def generate_section(self, analysis_data: Dict[str, List[float]]) -> str:
        """
        Produces Markdown-formatted compliance section.

        Parameters
        ----------
        analysis_data : Dict[str, List[float]]
            Dictionary containing 'ratios', 'gci', and 'orders'.

        Returns
        -------
        str
            Markdown text summarizing compliance.
        """
        required_keys = ["ratios", "gci", "orders"]
        for key in required_keys:
            if key not in analysis_data:
                raise KeyError(f"Missing required key in analysis_data: '{key}'")

        return (
            f"## {self.validator.standard.value} Compliance\n"
            f"**Refinement Validation:** {self._format_refinement(analysis_data['ratios'])}\n"
            f"**Asymptotic Convergence:** {self._format_asymptotic(analysis_data['orders'])}\n"
            f"**Order Consistency:** {self._format_order(analysis_data['orders'])}"
        )

    def _format_refinement(self, ratios: List[float]) -> str:
        messages = [self.validator.validate_refinement(ratio)[1] for ratio in ratios]
        return "; ".join(messages)

    def _matches(self, order: float) -> bool:
        """True for an order within tolerance of the formal one, or inf (a converged result)."""
        assert self.expected_order is not None
        tolerance = self.validator.parameters.order_tolerance
        return math.isinf(order) or abs(order - self.expected_order) <= tolerance

    def _format_asymptotic(self, orders: List[float]) -> str:
        if self.expected_order is None:
            return "Not checked: no formal order given"
        if orders and all(self._matches(order) for order in orders):
            return "Convergent"
        return "Non-asymptotic behavior detected"

    def _format_order(self, orders: List[float]) -> str:
        finite = [order for order in orders if math.isfinite(order)]
        average = f"{sum(finite) / len(finite):.2f}" if finite else "none"
        if self.expected_order is None:
            verdict = "Not checked"
        elif any(math.isnan(order) for order in orders) or not orders:
            verdict = "Uncertain"
        else:
            within = not finite or self._matches(sum(finite) / len(finite))
            verdict = "Acceptable" if within else "Uncertain"
        return f"Average order: {average} ({verdict})"
