# src\gci\study.py

from typing import List, Dict, Optional
import logging
import math
import warnings

from .mesh import MeshData, sort_coarse_to_fine, refinement_ratios as mesh_refinement_ratios
from .standards import StandardValidator, AnalysisStandard
from .validation import (
    validate_mesh_sequence,
    validate_parameter_consistency,
    validate_dimension_consistency,
    validate_mesh_identifier_uniqueness,
)
from . import config
from .analysis.intra_tuple_analysis import analyze_parameter
from .analysis.inter_tuple_analysis import compute_inter_tuple_metrics

logger = logging.getLogger(__name__)


def _relative(change: Optional[float], difference: float) -> float:
    """A relative change; from zero it is 0 when nothing changed, and undefined otherwise."""
    if change is not None:
        return change
    return 0 if difference == 0 else math.nan


class ConvergenceStudy:
    """
    Orchestrates intra-tuple convergence analysis for a mesh sequence using a
    sliding window approach.

    This class performs tuple-wise Richardson extrapolation, GCI analysis,
    and convergence classification for each scalar parameter in a CFD or
    numerical simulation study. It validates against a predefined standard,
    and reports summary metrics such as observed order, extrapolation error,
    and asymptotic convergence indicators.

    The analysis uses a **sliding window** (tuple) approach:
    - **Intra-tuple analysis**: Within each window of `tuple_size` consecutive meshes,
      computes Richardson extrapolation, GCI, and convergence order. The window
      slides across the mesh sequence, creating overlapping tuples.
    - **Inter-tuple analysis**: Compares metrics between adjacent windows to track
      convergence trends across the entire mesh sequence.

    For example, with 5 meshes [M1, M2, M3, M4, M5] and tuple_size=3:
    - Window 1: [M1, M2, M3] → intra-tuple analysis
    - Window 2: [M2, M3, M4] → intra-tuple analysis
    - Window 3: [M3, M4, M5] → intra-tuple analysis
    - Inter-tuple: Compare Window 1 vs Window 2, Window 2 vs Window 3

    Parameters
    ----------
    meshes : List[MeshData]
        A list of MeshData objects, sorted in ascending mesh resolution.
    standard : AnalysisStandard
        The convergence analysis standard (e.g., ASME, ISO) specifying GCI
        safety factors, asymptotic thresholds, and reporting behavior.
    tuple_size : int, optional
        Size of the sliding window (number of meshes per tuple) for local
        convergence analysis. Default is 3 (triplets).
    expected_order : float, optional
        Formal order of the scheme, such as 2. A window is called "asymptotic" only when
        its observed orders match it. Default is the standard's own, which may be none.

    Attributes
    ----------
    meshes : List[MeshData]
        Sorted list of input meshes.
    validator : StandardValidator
        Validator with standard-specific numerical thresholds and tolerances.
    tuple_size : int
        Size of the sliding window (number of meshes per tuple).
    expected_order : Optional[float]
        Formal order that observed orders are compared with, if any.
    results : Optional[Dict]
        Final structured report produced by the analysis.
    """

    def __init__(
        self,
        meshes: List[MeshData],
        standard: AnalysisStandard,
        tuple_size: int = 3,
        expected_order: Optional[float] = None,
    ):
        if tuple_size < 2:
            raise ValueError(f"tuple_size must be at least 2, got {tuple_size}.")
        if expected_order is not None and not 0 < expected_order < math.inf:
            raise ValueError(f"expected_order must be positive and finite, got {expected_order}.")
        if len(meshes) < tuple_size:
            raise ValueError(f"Require at least {tuple_size} meshes, got {len(meshes)}.")
        self.meshes = sort_coarse_to_fine(meshes)
        self.validator = StandardValidator.from_standard(standard)
        self.tuple_size = tuple_size
        self.expected_order = (
            expected_order
            if expected_order is not None
            else self.validator.parameters.expected_order
        )
        self.results: Optional[Dict] = None
        if config.ENABLE_LOGGING:
            logger.info(
                f"Initialized ConvergenceStudy with {len(self.meshes)} meshes, "
                f"standard={standard.value}, tuple_size={tuple_size}"
            )

    def perform_analysis(self) -> Dict:
        """
        Execute convergence analysis using a sliding window approach across all
        mesh tuples and parameters.

        The analysis process:
        1. **Intra-tuple analysis**: For each sliding window of `tuple_size` meshes,
           computes Richardson extrapolation, GCI, and convergence metrics.
        2. **Inter-tuple analysis**: Compares metrics between adjacent windows to track
           convergence trends across the sequence.

        Returns
        -------
        Dict
            Structured report containing:
            - analysis standard identifier
            - tuple_size (sliding window size) used
            - mesh identifiers in the study
            - refinement_ratios: Per-mesh refinement ratios
            - parameters: Parameter-wise convergence results per tuple (window)
              - Each parameter contains:
                - tuples: List of results, one per sliding window
                  - Intra-tuple metrics (order, GCI, convergence type)
                  - Inter-tuple metrics (changes vs. previous window)

        Raises
        ------
        ValueError
            If mesh sequence fails standard compliance checks.
        RuntimeWarning or RuntimeError
            If config.STRICT_MODE is active and numerical anomalies are detected. The
            caller's own warning filters are not changed.
        """
        with warnings.catch_warnings():
            if config.STRICT_MODE:
                warnings.simplefilter("error", RuntimeWarning)
            return self._perform_analysis()

    def _perform_analysis(self) -> Dict:
        """The body of ``perform_analysis``, run under its warning filters."""
        if config.ENABLE_LOGGING:
            logger.info("Starting convergence analysis")

        # Validate mesh consistency
        validate_mesh_identifier_uniqueness(self.meshes, strict=True)
        validate_dimension_consistency(self.meshes, strict=True)
        validate_parameter_consistency(self.meshes, strict=True)
        if config.ENABLE_LOGGING:
            logger.debug("Mesh consistency validation passed")

        # Validate mesh sequence refinement ratios
        validation_report = validate_mesh_sequence(
            self.meshes, self.validator.parameters, strict=True
        )
        if config.ENABLE_LOGGING:
            logger.debug(
                f"Refinement ratio validation passed: {len(validation_report)} pairs validated"
            )

        # Compute global per-mesh refinement ratios
        refinement_ratios = []
        for i, ratio in enumerate(mesh_refinement_ratios(self.meshes)):
            refinement_ratios.append(
                {
                    "from": self.meshes[i].identifier,
                    "to": self.meshes[i + 1].identifier,
                    "ratio": float(ratio),
                }
            )

        report: Dict = {
            "standard": self.validator.standard.value,
            "tuple_size": self.tuple_size,
            "meshes": [m.identifier for m in self.meshes],
            "refinement_ratios": refinement_ratios,
            "parameters": {},
        }

        for param in self.meshes[0].parameters:
            if config.ENABLE_LOGGING:
                logger.info(f"Analyzing parameter: {param}")
            tuples = analyze_parameter(
                meshes=self.meshes,
                parameter=param,
                tuple_size=self.tuple_size,
                safety_factor=self.validator.parameters.safety_factor,
                asymptotic_ratio=self.validator.parameters.asymptotic_ratio,
                order_tolerance=self.validator.parameters.order_tolerance,
                expected_order=self.expected_order,
            )
            if config.ENABLE_LOGGING:
                valid_tuples = [t for t in tuples if "error" not in t]
                logger.debug(
                    f"Parameter {param}: {len(valid_tuples)}/{len(tuples)} tuples analyzed "
                    "successfully"
                )

            # Compare each window with the one before it; one with an error has no metrics.
            for prev, curr in zip(tuples, tuples[1:]):
                if "error" in prev or "error" in curr:
                    continue
                (change,) = compute_inter_tuple_metrics(
                    [
                        {
                            "mesh_tuple": t["mesh_tuple"],
                            "global_intra_tuple": {
                                "order_finest_pair": t["order_finest_pair"],
                                "gci_finest_pair": t["gci_finest_pair"],
                            },
                        }
                        for t in (prev, curr)
                    ]
                )
                local, relative = change["local_inter_tuple"], change["global_inter_tuple"]
                curr["inter_tuple"] = {
                    # Relative changes, as magnitudes; the signed changes follow.
                    "delta_order": _relative(
                        relative["relative_order_change"], local["delta_order_vs_prev_tuple"]
                    ),
                    "delta_gci": _relative(
                        relative["relative_gci_change"], local["delta_gci_vs_prev_tuple"]
                    ),
                    **local,
                }

            report["parameters"][param] = {"tuples": tuples}

        self.results = report
        if config.ENABLE_LOGGING:
            logger.info("Convergence analysis completed successfully")
        return report
