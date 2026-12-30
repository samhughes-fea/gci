# src\gci\mesh.py

from typing import Dict, Any, List, Optional, Sequence
from pydantic import BaseModel, field_validator, model_validator, Field

from .three_mesh import size_from_count
from json import dumps


class MeshData(BaseModel):
    """
    Represents a single mesh used in a convergence study.

    Attributes
    ----------
    identifier : str
        A unique identifier for the mesh.
    node_count : int, optional
        The number of nodes (or elements) in the mesh (must be positive).
        Needed unless ``h`` is given.
    parameters : Dict[str, float]
        A dictionary mapping parameter names to their computed values.
    dim : int, optional
        Dimensionality of the mesh (must be 1, 2, or 3). Defaults to 3.
    units : Dict[str, str], optional
        Units associated with each parameter.
    h : float, optional
        Representative element size. When every mesh of a study gives it, refinement
        ratios are h_coarse / h_fine; otherwise they are (N_fine / N_coarse)^(1/dim).
    """

    identifier: str = Field(..., description="Unique mesh identifier")
    node_count: Optional[int] = Field(
        None, gt=0, description="Positive number of nodes in the mesh"
    )
    parameters: Dict[str, float] = Field(..., description="Parameter results for this mesh")
    dim: int = Field(3, description="Spatial dimension of the mesh (1, 2, or 3)")
    units: Optional[Dict[str, str]] = Field(
        None, description="Optional units for parameter annotations"
    )
    h: Optional[float] = Field(None, gt=0, description="Representative element size")

    @model_validator(mode="after")
    def _needs_a_size(self) -> "MeshData":
        if self.node_count is None and self.h is None:
            raise ValueError("a mesh needs node_count or h")
        return self

    @property
    def size(self) -> float:
        """Representative size: ``h`` if given, else ``node_count ** (-1 / dim)``."""
        if self.h is not None:
            return float(self.h)
        assert self.node_count is not None  # guaranteed by _needs_a_size
        return size_from_count(self.node_count, self.dim or 3)

    @field_validator("node_count")
    @classmethod
    def validate_node_count(cls, value: Optional[int]) -> Optional[int]:
        """
        Ensure node count is strictly positive.

        Parameters
        ----------
        value : int
            The input node count.

        Returns
        -------
        int
            Validated node count.

        Raises
        ------
        ValueError
            If the node count is not greater than 0.
        """
        if value is not None and value <= 0:
            raise ValueError("Node count must be positive")
        return value

    @field_validator("dim")
    @classmethod
    def validate_dim(cls, value: Optional[int]) -> int:
        """
        Validate the spatial dimension value.

        Parameters
        ----------
        value : int
            The input dimension.

        Returns
        -------
        int
            Validated dimension value.

        Raises
        ------
        ValueError
            If dimension is not in {1, 2, 3}.
        """
        if value not in {1, 2, 3}:
            raise ValueError("Mesh dimension must be 1, 2, or 3.")
        return value

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MeshData":
        """
        Construct a MeshData object from a raw dictionary.

        Parameters
        ----------
        data : dict
            Input dictionary with keys 'id', 'parameters', and 'resolution'
            (node count) or 'h' (size). The names ``to_dict`` writes, 'identifier' and
            'node_count', are read too.

        Returns
        -------
        MeshData
            Parsed mesh object.

        Raises
        ------
        KeyError
            If required keys are missing.
        ValueError
            If parameters are not valid.
        """
        aliases = {"identifier": "id", "node_count": "resolution"}
        data = {**{aliases.get(k, k): v for k, v in data.items() if k in aliases}, **data}
        if not all(k in data for k in ("id", "parameters")) or not (
            "resolution" in data or "h" in data
        ):
            raise KeyError(
                "Missing one or more required keys: 'id', 'parameters', and 'resolution' or 'h'"
            )

        if not isinstance(data["parameters"], dict):
            raise ValueError("'parameters' must be a dictionary of floats")

        return cls(
            identifier=data["id"],
            node_count=data.get("resolution"),
            h=data.get("h"),
            parameters=data["parameters"],
            dim=data.get("dim", 3),
            units=data.get("units"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the mesh data to a dictionary.

        Returns
        -------
        dict
            Dictionary representation of the mesh.
        """
        return {
            "identifier": self.identifier,
            "node_count": self.node_count,
            "parameters": self.parameters,
            "dim": self.dim,
            "units": self.units,
            "h": self.h,
        }

    def to_json(self, indent: int = 4) -> str:
        """
        Serialize the mesh data to JSON format.

        Parameters
        ----------
        indent : int
            Indentation level for formatting (default is 4).

        Returns
        -------
        str
            JSON string.
        """
        return dumps(self.to_dict(), indent=indent)


def _use_h(meshes: Sequence[MeshData]) -> bool:
    if all(m.h is not None for m in meshes):
        return True
    if all(m.node_count is not None for m in meshes):
        return False
    raise ValueError("give every mesh h, or every mesh node_count: a study cannot mix them")


def mesh_sizes(meshes: Sequence[MeshData]) -> List[float]:
    """Representative sizes on one basis: ``h`` if every mesh gives it, else the node counts.

    ``MeshData.size`` picks the basis mesh by mesh, so sizes from it need not be comparable.
    """
    if _use_h(meshes):
        return [float(m.h) for m in meshes if m.h is not None]
    return [size_from_count(m.node_count, m.dim) for m in meshes if m.node_count is not None]


def sort_coarse_to_fine(meshes: Sequence[MeshData]) -> List[MeshData]:
    """The meshes from coarsest to finest: by ``h`` if every mesh gives it, else by node count."""
    sizes = mesh_sizes(meshes)
    return [meshes[i] for i in sorted(range(len(meshes)), key=lambda i: -sizes[i])]


def refinement_ratios(meshes: Sequence[MeshData]) -> List[float]:
    """Refinement ratio r = h_coarse / h_fine of each consecutive pair of coarse-to-fine meshes.

    Unless every mesh gives ``h`` this is (N_fine / N_coarse)^(1/dim). Pass the whole
    sequence: a part of it may use the other basis.
    """
    sizes = mesh_sizes(meshes)
    return [coarse / fine for coarse, fine in zip(sizes, sizes[1:])]
