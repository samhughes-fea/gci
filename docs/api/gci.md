# gci

The three-mesh grid convergence index of Celik et al. (2008), the procedure ASME V&V 20
adopts. Use `grid_convergence_index` directly when you have one result on three meshes;
`ConvergenceStudy` applies the same observed order across a longer sequence.

```python
from convergence_verification_program import grid_convergence_index

g = grid_convergence_index(h=[0.01, 0.02, 0.04], values=[1.0001, 1.0004, 1.0016])
g.order          # observed order p (2.0 here)
g.extrapolated   # Richardson-extrapolated value
g.gci            # GCI_fine21 as a fraction (0.0001 = 0.01 %)
g.band           # fine value plus or minus its GCI
g.in_asymptotic_range()
```

::: convergence_verification_program.gci
