# Bug log

Defects that give a wrong result or stop the program, newest first. Each fixed entry names the
test that now guards it. "0.2.0" is the `v0.2.0` tag, which installs the package under its old
name, and "main" is commit 9ead20a. Every entry was reproduced on both. Version 0.1.0 has no
tag and was not checked.

## Open

| ID | Defect | Versions affected | Status |
| --- | --- | --- | --- |
| B-0010 | `plot_gci_evolution` subtracts the bounds on the result from the GCI in percent, so it raises unless the GCI happens to lie between them. `gci --plots` then writes no plots for that result, and says so only with `--verbose` | 0.2.0, main | Open |
| B-0009 | A study's GCI bounds are centred on the extrapolated value. The GCI is a band on the fine-mesh value, as `GCIResult.band` has it | 0.2.0, main | Open |
| B-0008 | When an earlier window has an error, the changes in order and GCI from window to window are attached to the wrong window | 0.2.0, main | Open |
| B-0007 | `rel_extrapolation_error` divides by the fine-mesh value. Its own description and Celik et al. (2008, eq. 6) divide by the extrapolated value (Celik's Table 1 case gives 1.74 % instead of 1.71 %) | 0.2.0, main | Open |
| B-0006 | A study's lower and upper GCI bounds are swapped when the result is negative | 0.2.0, main | Open |
| B-0005 | With no expected order, a study labels any whole observed order "asymptotic", such as 10 for h = 1, 2, 4 and values 1, 1.001, 2.025 | 0.2.0, main | Open, needs a decision (#13) |

## Fixed

| ID | Defect | Versions affected | Status | Verification test | Pull request |
| --- | --- | --- | --- | --- | --- |
| B-0004 | A study in strict mode turned the caller's own `RuntimeWarning`s into errors | 0.2.0, main | Fixed | `test_study.py::test_a_study_leaves_the_warning_filters_alone` | #12 |
| B-0003 | Clean data was labelled "uncertain" at small refinement ratios or first order, and "oscillatory" in some four-mesh windows | 0.2.0, main | Fixed | `test_study.py::test_clean_data_is_asymptotic` | #12 |
| B-0002 | A study raised on a constant result, a fine-mesh value of zero, or values near 1e-12 and below | 0.2.0, main | Fixed | `test_study.py::test_a_constant_result_has_converged`, `test_a_zero_fine_value_has_an_order_but_no_finite_relative_gci`, `test_the_units_of_a_result_do_not_change_its_gci` | #12 |
| B-0001 | The observed order was wrong, or the solver raised, for some meshes whose coarse refinement ratio exceeds the square of the fine one | 0.2.0, main | Fixed | `test_gci.py::test_order_is_recovered_with_uneven_refinement_ratios` | #12 |
