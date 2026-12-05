# src\convergence_verification_program\validation.py

from typing import List, Dict, Set
import logging
from .mesh import MeshData, refinement_ratios
from .standards import StandardParameters
from .exceptions import InvalidRefinementSequenceError, InvalidMeshParameterError
from . import config

# Configure logger
logger = logging.getLogger(__name__)
if config.ENABLE_LOGGING:
    handler = logging.FileHandler(config.LOG_FILE)
    handler.setFormatter(logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)


def validate_mesh_sequence(
    meshes: List[MeshData],
    parameters: StandardParameters,
    strict: bool = True,
    verbose: bool = False,
) -> List[Dict]:
    """
    Validate mesh refinement ratios using per-mesh dimension.

    Parameters
    ----------
    meshes : List[MeshData]
        List of mesh objects.
    parameters : StandardParameters
        The refinement bounds specified by the verification standard.
    strict : bool, optional
        Whether to raise an exception if validation fails (default is True).
    verbose : bool, optional
        Whether to print technically descriptive failure messages (default is False).

    Returns
    -------
    List[Dict]
        List of validation results, including ratio and status.

    Raises
    ------
    InvalidRefinementSequenceError
        If strict mode is on and a refinement ratio fails validation.
    """
    # Override local strict flag if STRICT_MODE is globally enabled
    strict = strict or config.STRICT_MODE

    if len(meshes) < 3:
        msg = "Minimum of 3 meshes required for convergence analysis."
        if config.ENABLE_LOGGING:
            logger.error(msg)
        if verbose:
            print(f"[Validation Error] {msg}")
        raise InvalidRefinementSequenceError(msg)

    report = []

    for i in range(len(meshes) - 1):
        m1 = meshes[i]
        m2 = meshes[i + 1]
        dim = m1.dim

        if dim not in {1, 2, 3}:
            msg = f"Mesh '{m1.identifier}' has invalid dimension: {dim}"
            if config.ENABLE_LOGGING:
                logger.error(msg)
            if verbose:
                print(f"[Validation Error] {msg}")
            if strict:
                raise InvalidRefinementSequenceError(msg)

        if (m1.node_count is not None and m1.node_count <= 0) or (
            m2.node_count is not None and m2.node_count <= 0
        ):
            msg = f"Non-positive node count in mesh pair: {m1.identifier}, {m2.identifier}"
            if config.ENABLE_LOGGING:
                logger.error(msg)
            if verbose:
                print(f"[Validation Error] {msg}")
            if strict:
                raise InvalidRefinementSequenceError(msg)
            report.append(
                {
                    "index": i,
                    "meshes": (m1.identifier, m2.identifier),
                    "status": "invalid_node_count",
                    "message": msg,
                }
            )
            continue

        ratio = refinement_ratios([m1, m2])[0]
        valid = parameters.min_refinement <= ratio <= parameters.max_refinement

        message = (
            "OK"
            if valid
            else (
                f"Refinement ratio {ratio:.2f} outside allowed range "
                f"[{parameters.min_refinement}, {parameters.max_refinement}]"
            )
        )

        if verbose:
            outcome = "✔ PASSED" if valid else "✖ FAILED"
            print(
                f"[Check {i}] {m1.identifier} ➝ {m2.identifier} | "
                f"r = {ratio:.3f} | dim = {dim} | {outcome} — {message}"
            )

        result = {
            "index": i,
            "meshes": (m1.identifier, m2.identifier),
            "refinement_ratio": ratio,
            "valid": valid,
            "message": message,
        }

        if not valid:
            if config.ENABLE_LOGGING:
                logger.warning(result["message"])
            if strict:
                raise InvalidRefinementSequenceError(message, details=result)

        report.append(result)

    return report


def validate_parameter_consistency(meshes: List[MeshData], strict: bool = True) -> None:
    """
    Validate that all meshes have the same parameter names.

    Parameters
    ----------
    meshes : List[MeshData]
        List of mesh objects to validate.
    strict : bool, optional
        Whether to raise an exception if validation fails (default is True).

    Raises
    ------
    InvalidMeshParameterError
        If strict mode is on and meshes have inconsistent parameters.
    """
    if not meshes:
        return

    # Get parameter names from first mesh
    reference_params: Set[str] = set(meshes[0].parameters.keys())

    for i, mesh in enumerate(meshes[1:], start=1):
        mesh_params: Set[str] = set(mesh.parameters.keys())

        if mesh_params != reference_params:
            missing = reference_params - mesh_params
            extra = mesh_params - reference_params

            msg = (
                f"Mesh '{mesh.identifier}' has inconsistent parameters compared to reference "
                f"mesh '{meshes[0].identifier}'. "
                f"Missing: {sorted(missing)}. Extra: {sorted(extra)}."
            )

            if config.ENABLE_LOGGING:
                logger.error(msg)
            if strict or config.STRICT_MODE:
                raise InvalidMeshParameterError(
                    msg,
                    details={
                        "reference_mesh": meshes[0].identifier,
                        "inconsistent_mesh": mesh.identifier,
                        "missing_parameters": sorted(missing),
                        "extra_parameters": sorted(extra),
                    },
                )


def validate_dimension_consistency(meshes: List[MeshData], strict: bool = True) -> None:
    """
    Validate that all meshes have the same spatial dimension.

    Parameters
    ----------
    meshes : List[MeshData]
        List of mesh objects to validate.
    strict : bool, optional
        Whether to raise an exception if validation fails (default is True).

    Raises
    ------
    InvalidRefinementSequenceError
        If strict mode is on and meshes have inconsistent dimensions.
    """
    if not meshes:
        return

    reference_dim = meshes[0].dim

    for mesh in meshes[1:]:
        if mesh.dim != reference_dim:
            msg = (
                f"Mesh '{mesh.identifier}' has dimension {mesh.dim}, but reference mesh "
                f"'{meshes[0].identifier}' has dimension {reference_dim}. All meshes must have "
                "the same dimension."
            )

            if config.ENABLE_LOGGING:
                logger.error(msg)
            if strict or config.STRICT_MODE:
                raise InvalidRefinementSequenceError(
                    msg,
                    details={
                        "reference_mesh": meshes[0].identifier,
                        "reference_dimension": reference_dim,
                        "inconsistent_mesh": mesh.identifier,
                        "inconsistent_dimension": mesh.dim,
                    },
                )


def validate_mesh_identifier_uniqueness(meshes: List[MeshData], strict: bool = True) -> None:
    """
    Validate that all mesh identifiers are unique.

    Parameters
    ----------
    meshes : List[MeshData]
        List of mesh objects to validate.
    strict : bool, optional
        Whether to raise an exception if validation fails (default is True).

    Raises
    ------
    InvalidRefinementSequenceError
        If strict mode is on and duplicate identifiers are found.
    """
    identifiers = [mesh.identifier for mesh in meshes]
    duplicates = [id for id in identifiers if identifiers.count(id) > 1]

    if duplicates:
        unique_duplicates = list(set(duplicates))
        msg = f"Duplicate mesh identifiers found: {unique_duplicates}"

        if config.ENABLE_LOGGING:
            logger.error(msg)
        if strict or config.STRICT_MODE:
            raise InvalidRefinementSequenceError(
                msg, details={"duplicate_identifiers": unique_duplicates}
            )
