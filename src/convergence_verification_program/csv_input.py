"""Read mesh-study results from a long-format CSV file."""

import csv
import math
from pathlib import Path
from typing import Dict, List, Tuple, Union

from .mesh import MeshData

MAX_MESH_COUNT = 1000


def load_meshes_from_csv(path: Union[str, Path], dim: int = 2) -> List[MeshData]:
    """
    Load mesh data from a long-format CSV file.

    The file has one row per mesh and per quantity, with columns ``quantity``,
    ``value`` and either ``n_elements`` (an element or node count) or ``h`` (a
    representative element size). Lines starting with ``#`` are comments, for
    the source and units::

        # source: blade model v3, linear static
        quantity,n_elements,value
        tip_deflection_m,12400,4.512
        tip_deflection_m,25100,4.548
        tip_deflection_m,50300,4.566

    Parameters
    ----------
    path : str or Path
        Path to the CSV file.
    dim : int, optional
        Mesh dimension used to turn counts into sizes, h = N^(-1/dim): 2 for
        shell or plane meshes (default), 3 for solid meshes.

    Returns
    -------
    List[MeshData]
        One MeshData per mesh, coarse to fine.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")
    with open(path, newline="", encoding="utf-8-sig") as f:
        lines = [line for line in f if line.strip() and not line.lstrip().startswith("#")]
    reader = csv.DictReader(lines)
    fields = set(reader.fieldnames or [])
    if not {"quantity", "value"} <= fields or not fields & {"n_elements", "h"}:
        raise ValueError(
            f"{path} needs the columns quantity, value, and n_elements or h; "
            f"found {reader.fieldnames}"
        )
    use_h = "h" in fields

    by_mesh: Dict[Tuple[str, float], Dict[str, float]] = {}
    for line_no, row in enumerate(reader, start=2):
        try:
            size = float(row["h"] if use_h else row["n_elements"])
            value = float(row["value"])
        except (TypeError, ValueError) as e:
            raise ValueError(f"{path}, row {line_no}: {e}") from e
        if not (math.isfinite(size) and size > 0 and math.isfinite(value)):
            raise ValueError(f"{path}, row {line_no}: sizes must be positive and values finite")
        key = ("h", size) if use_h else ("n", size)
        by_mesh.setdefault(key, {})[row["quantity"].strip()] = value
    if len(by_mesh) > MAX_MESH_COUNT:
        raise ValueError(f"too many meshes in {path} ({len(by_mesh)})")

    meshes = []
    for (kind, size), params in by_mesh.items():
        use = kind == "h"
        meshes.append(
            MeshData(
                identifier=f"h={size:g}" if use else str(int(size)),
                node_count=None if use else int(size),
                h=size if use else None,
                parameters=params,
                dim=dim,
                units=None,
            )
        )
    return sorted(meshes, key=lambda m: -m.size)
