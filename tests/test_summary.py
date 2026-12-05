"""Tests for CSV input and the GCI summary table."""

import pytest

from convergence_verification_program.csv_input import load_meshes_from_csv
from convergence_verification_program.summary import gci_summary_markdown, gci_summary_rows


def write(tmp_path, text):
    f = tmp_path / "study.csv"
    f.write_text(text)
    return f


def test_csv_pivots_and_sorts_coarse_to_fine(tmp_path):
    f = write(
        tmp_path,
        "# source: test\nquantity,n_elements,value\n"
        "a,18000,6.063\na,4500,5.863\na,8000,5.972\n"
        "b,4500,1.0\nb,8000,2.0\nb,18000,3.0\n",
    )
    meshes = load_meshes_from_csv(f, dim=2)
    assert [m.node_count for m in meshes] == [4500, 8000, 18000]
    assert meshes[0].parameters == {"a": 5.863, "b": 1.0}
    assert all(m.dim == 2 for m in meshes)


def test_csv_with_h(tmp_path):
    f = write(tmp_path, "quantity,h,value\nq,0.25,1.0625\nq,1.0,2.0\nq,0.5,1.25\n")
    meshes = load_meshes_from_csv(f)
    assert [m.h for m in meshes] == [1.0, 0.5, 0.25]
    row = gci_summary_rows(meshes)[0]
    assert row[6] == "2.00"  # phi = 1 + h^2
    assert row[-1] == "asymptotic"


def test_csv_missing_columns(tmp_path):
    f = write(tmp_path, "quantity,nodes,value\na,1,2\n")
    with pytest.raises(ValueError, match="n_elements or h"):
        load_meshes_from_csv(f)


def test_summary_reproduces_celik_table1(tmp_path):
    # Celik et al. (2008) Table 1: 2D grids of 18000, 8000 and 4500 cells.
    f = write(
        tmp_path,
        "quantity,n_elements,value\n"
        "reattachment,4500,5.863\nreattachment,8000,5.972\nreattachment,18000,6.063\n"
        "axial_velocity,980,6.0909\naxial_velocity,4500,5.9624\naxial_velocity,18000,6.0042\n",
    )
    meshes = load_meshes_from_csv(f, dim=2)
    table = gci_summary_markdown(meshes)
    rows = {r[0]: r for r in gci_summary_rows(meshes)}
    # The two quantities use different meshes; each takes its own finest three.
    reattach = rows["reattachment"]
    assert reattach[4:7] == ["1.500", "1.333", "1.53"]
    assert reattach[7].startswith("6.1685")
    assert reattach[8:11] == ["1.50 %", "1.71 %", "2.17 %"]
    assert reattach[-1] == "asymptotic"
    velocity = rows["axial_velocity"]
    assert velocity[6] == "1.51"
    assert velocity[-1] == "oscillatory"
    assert table.count("\n") == 3


def test_summary_needs_three_meshes(tmp_path):
    f = write(tmp_path, "quantity,n_elements,value\na,100,1\na,200,2\n")
    row = gci_summary_rows(load_meshes_from_csv(f))[0]
    assert row[-1] == "needs 3 meshes, has 2"
