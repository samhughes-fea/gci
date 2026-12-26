# Bug log

Defects that gave a wrong result or stopped the program, newest first. Each entry names the
test that now guards it.

| ID | Defect | Status | Verification test | Pull request |
| --- | --- | --- | --- | --- |
| B-0005 | A study in strict mode turned the caller's own `RuntimeWarning`s into errors | Fixed | `test_study.py::test_a_study_leaves_the_warning_filters_alone` | #12 |
| B-0004 | Clean data was labelled "uncertain" at small refinement ratios or first order, and "oscillatory" in some four-mesh windows | Fixed | `test_study.py::test_clean_data_is_asymptotic` | #12 |
| B-0003 | A study raised on a constant result, a fine-mesh value of zero, or values near 1e-12 and below | Fixed | `test_study.py::test_a_constant_result_has_converged`, `test_a_zero_fine_value_has_an_order_but_no_finite_relative_gci`, `test_the_units_of_a_result_do_not_change_its_gci` | #12 |
| B-0002 | A result that does not converge under refinement got a positive order and a GCI | Fixed | `test_gci.py::test_a_diverging_result_has_no_order_or_gci` | #12 |
| B-0001 | The observed order was wrong, or the solver raised, for some meshes with the coarse refinement ratio larger than the fine one | Fixed | `test_gci.py::test_order_is_recovered_with_uneven_refinement_ratios` | #12 |
