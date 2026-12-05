<!-- guidelines:start (shared development standard 0.2.1; edit it there, not here) -->
## Shared rules

These rules hold in every tool repository. The full standard, with the reason
for each rule, is in the [development guidelines](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards). The rules under
"Hard rules" below this block are this repository's own.

1. **Read before changing.** `AGENTS.md`, `SCOPE.md`, then the plan doc, if the
   repository has one (its `AGENTS.md` names it).
2. **Work through pull requests.** `main` is protected. One concern per pull
   request; the title is a Conventional Commit ([commits](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/commits.md)) and
   becomes the squash commit.
3. **Keep the plan doc current.** Update its status in the same pull request as
   the work, so anyone can resume from the repository alone.
4. **No private data.** Never commit confidential inputs; never name a private
   project ([data-and-security](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/data-and-security.md)).
5. **Generic source.** `src/` and `tests/` never name or special-case a downstream
   project.
6. **Deprecate before removing** ([api-stability](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/api-stability.md)).
7. **Golden numbers move only on purpose**, with the `golden-change` label and the
   reason in the changelog ([testing](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/testing.md#golden-numbers)).
8. **Never remove `needs-decision`.** Only the maintainer settles a decision.
   Record a lasting one in `docs/decisions/`.
9. **Releases follow the workflow.** Agents prepare release pull requests; merging
   one is the release ([releasing](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/releasing.md)). Never push or move a tag.
10. **Label everything**: one type, its areas, any flag, using only labels
    that exist; never create one ([labels](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/labels.md)).
11. **Example figures are committed** and embedded in the example README; commit a
    regenerated PNG only when the example's subject changed
    ([documentation](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/documentation.md#figures)).
12. **Re-run only what failed.** After a failing check, re-run that check while
    fixing it; run everything again before asking for review.
13. **Commit as the owner.** Set git's author to the repository owner and add no
    co-author trailer, session link or generated-by line
    ([commits](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/commits.md#authorship)).
<!-- guidelines:end -->

Read this before changing the repository. It applies to people and to coding
agents alike. [SCOPE.md](SCOPE.md) says what belongs here;
[CONTRIBUTING.md](CONTRIBUTING.md) lists the checks.

## Hard rules

These are this repository's own rules, numbered on from the shared ones above.

14. **One GCI for the suite.** Every tool and orchestrator computes its observed
    order, extrapolated value and GCI here
    ([G-0028](https://github.com/samhughes-fea/repository-guidelines/blob/main/decisions/G-0028-one-gci-implementation.md)).
    A change to `three_mesh.py` changes their numbers: say so in the changelog.
15. **Published values only.** The method is Celik et al. (2008); tests that
    check it quote the paper's table and its numbers, never a value worked out
    here.
16. **No sibling imports.** `src/` imports NumPy, SciPy, pydantic, matplotlib and
    the standard library; it sits in layer 1 of the suite. `three_mesh.py` imports
    NumPy alone, so a tool can use it without the reporting stack.
