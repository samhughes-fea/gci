# 0002: Deprecate the NASA CFD Vision 2030 standard

- Status: accepted by the maintainer, 2026-12-31 (#15)

## Decision

`AnalysisStandard.NASA_CFD2030` raises a `DeprecationWarning` when it is used, and is removed in
a later release. Its numbers do not change until then.

## Why

The preset sets a safety factor of 1.15, refinement ratios from 1.3 to 2.0 and an order tolerance
of 0.05. The report of that name (Slotnick et al. 2014, "CFD Vision 2030 Study: A Path to
Revolutionary Computational Aerosciences", NASA/CR-2014-218178) gives none of them, and does not
mention the GCI.

Celik et al. (2008) use a safety factor of 1.25 for three or more meshes with an observed order.
The GCI is proportional to it, so the preset gives a GCI 8 % smaller (1.15 / 1.25 = 0.92).

Correcting the factor was rejected: no value is right under the name of a report that sets none.
