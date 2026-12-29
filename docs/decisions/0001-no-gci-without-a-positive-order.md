# 0001: No GCI when no positive order fits

- Status: accepted by the maintainer, 2026-12-26 (#12)

## Decision

When no positive order p fits three values under phi(h) = phi_0 + C h^p, or its oscillatory
form, `grid_convergence_index` marks the result `diverging` and reports the order, extrapolated
value and GCI as nan. This is a deliberate exception to rule 15 of `AGENTS.md`, that the method
is that of Celik et al. (2008).

## Why

Celik et al. take an absolute value, "necessary to ensure extrapolation towards h=0", which
gives a positive order even then. The band can be far too small: h = 1, 1.5, 3 with values
1.0, 1.4, 1.5 gives p = 11.8 and a GCI of 0.4 %, although the two finest results differ by
40 % of the fine value.

For equal refinement ratios, Stern, Wilson and Shao (2006) call this divergence, for which
"errors and uncertainties cannot be estimated". Eca and Hoekstra (2006) allow an estimate based
on Richardson extrapolation only for monotonic convergence.

## Limits

- The label covers three values only. Results outside the asymptotic range can look divergent
  and still converge on finer meshes.
- Oscillatory convergence still follows Celik et al. and is flagged, although both other papers
  treat it differently.

Full references are in the notes of `src/gci/three_mesh.py`.
