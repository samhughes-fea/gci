# Scope

**Type: tool** ([repository types](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/repo-types.md)),
layer 1 of the suite: it imports no other tool.

`convergence_verification_program` estimates discretisation error from a sequence
of refined meshes: results on three or more meshes in, the observed order of
convergence, the Richardson-extrapolated value and the grid convergence index
(GCI) out.

## In scope

- The three-mesh GCI of Celik et al. (2008), as ASME V&V 20 adopts it: observed
  order, extrapolated value, relative and extrapolated errors, oscillation,
  converged results and the asymptotic-range check.
- Studies over longer sequences: sliding windows of meshes, Richardson tables
  and how the order and GCI change from window to window.
- Mesh sizes from a representative element size or from node counts, and checks
  on the refinement ratios.
- Analysis standards (ASME V&V 20, NASA CFD Vision 2030, custom ones).
- Reports (text, Markdown, LaTeX, PDF), plots and the `converge-checker` command.

## Out of scope

| Topic | Where it belongs |
| --- | --- |
| Building or refining meshes, and running the solver on them | the tool that owns the model |
| A tool's own convergence cases and their V manual pages | that tool, using this package |
| Comparison against exact solutions (error rate against a closed form) | that tool's ordinary tests |
| Iterative and round-off error, input uncertainty | not planned |
