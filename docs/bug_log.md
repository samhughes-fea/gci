# Bug log

Defects that give a wrong result or stop the program, newest first. Each fixed entry names the
test that now guards it. "0.2.0" is the `v0.2.0` tag, which installs the package under its old
name, and "main" is commit 9ead20a. Every entry was reproduced on both. Version 0.1.0 has no
tag and was not checked.

## Open

| ID | Defect | Versions affected | Status |
| --- | --- | --- | --- |
| B-0023 | `ComplianceReport` calls clean data "non-asymptotic" when its GCI does not fall below a fixed fraction (first order at a ratio of 2), and calls an average order near zero "acceptable" | 0.2.0, main | Open, needs a decision (#13) |
| B-0005 | With no expected order, a study labels any whole observed order "asymptotic", such as 10 for h = 1, 2, 4 and values 1, 1.001, 2.025 | 0.2.0, main | Open, needs a decision (#13) |

## Fixed

| ID | Defect | Versions affected | Status | Verification test | Pull request |
| --- | --- | --- | --- | --- | --- |
| B-0026 | `plot_all` closed every open figure when it saved its own, the caller's included | 0.2.0, main | Fixed | `test_plotting.py::test_plot_all_leaves_other_figures_open` | #14 |
| B-0025 | `MeshData.from_dict` could not read what `to_dict` and `to_json` write | 0.2.0, main | Fixed | `test_mesh.py::test_a_saved_mesh_can_be_read_back` | #14 |
| B-0024 | The range of extrapolation errors in a report depended on where a nan stood in the list, and could be nan although some errors were known | 0.2.0, main | Fixed | `test_report.py::test_the_error_range_leaves_out_nan` | #14 |
| B-0022 | `GCIResult.band` and a study's GCI bounds were nan when the fine-mesh value is zero. The relative GCI is infinite there, but the band is not | 0.2.0, main | Fixed | `test_gci.py::test_a_zero_fine_value_has_a_finite_band`, `test_study.py::test_a_zero_fine_value_has_finite_gci_bounds` | #14 |
| B-0021 | `grid_convergence_index` accepted a mesh size of nan and gave a result with no order; an infinite size raised an unrelated error. On #12 both were labelled "diverging" | 0.2.0, main | Fixed | `test_gci.py::test_mesh_sizes_must_be_finite` | #14 |
| B-0020 | The order plot always drew a tolerance of 0.1, whatever the standard's own | 0.2.0, main | Fixed | `test_plotting.py::test_order_plot_draws_the_tolerance_of_the_standard` | #14 |
| B-0019 | `gci --standard CUSTOM` always failed, because the command had no way to read a custom standard | 0.2.0, main | Fixed | `test_cli.py::test_a_custom_standard_comes_from_a_file` | #14 |
| B-0018 | A study with a tuple size below 2 raised an unrelated `IndexError` or `ValueError` | 0.2.0, main | Fixed | `test_study.py::test_a_window_needs_two_meshes` | #14 |
| B-0017 | The LaTeX report did not compile: special characters were not escaped, `\texttt` was written as a tab, and some table rows had no end | 0.2.0, main | Fixed | `test_report.py::test_latex_text_is_escaped_and_rows_end` | #14 |
| B-0016 | Tables in the Markdown report ran into the text and tables after them, for want of a blank line | 0.2.0, main | Fixed | `test_report.py::test_markdown_blocks_are_separated` | #14 |
| B-0015 | Reports printed values below 5e-7 as 0.000000 | 0.2.0, main | Fixed | `test_report.py::test_format_float_keeps_the_digits_of_small_values` | #14 |
| B-0014 | `gci_finest_pair` was rounded to 0.001 %, so a GCI below 0.0005 % was stored as zero, and changes between windows were taken from the rounded values | 0.2.0, main | Fixed | `test_study.py::test_a_small_gci_is_not_stored_as_zero` | #14 |
| B-0013 | The changes between windows that reports call Δorder and ΔGCI were relative changes without a sign | 0.2.0, main | Fixed | `test_report.py::test_trends_show_the_signed_change_between_windows` | #14 |
| B-0012 | When every mesh has a node count and only some also have `h`, sizes of both kinds were mixed in one ratio, which gave a wrong order and GCI | 0.2.0, main | Fixed | `test_study.py::test_mesh_sizes_share_one_basis` | #14 |
| B-0011 | `configure_logging(True, file)` and `gci --enable-logging` wrote no log file: the modules read the setting once, when they loaded | 0.2.0, main | Fixed | `test_config.py::test_the_log_file_follows_the_last_call`, `test_cli.py::test_enable_logging_writes_the_log` | #14 |
| B-0010 | `plot_gci_evolution` subtracts the bounds on the result from the GCI in percent, so it raises unless the GCI happens to lie between them. `gci --plots` then writes no plots for that result, and says so only with `--verbose` | 0.2.0, main | Fixed | `test_plotting.py::test_gci_plot_draws_the_gci`, `test_cli.py::test_plots_are_written`, `test_a_failed_plot_is_reported_and_the_others_are_written` | #14 |
| B-0009 | A study's GCI bounds are centred on the extrapolated value. The GCI is a band on the fine-mesh value, as `GCIResult.band` has it | 0.2.0, main | Fixed | `test_study.py::test_the_gci_bounds_are_the_band_on_the_fine_value` | #14 |
| B-0008 | When an earlier window has an error, the changes in order and GCI from window to window are attached to the wrong window | 0.2.0, main | Fixed | `test_study.py::test_window_changes_follow_a_window_with_an_error` | #14 |
| B-0007 | `rel_extrapolation_error` divides by the fine-mesh value. Its own description and Celik et al. (2008, eq. 6) divide by the extrapolated value (Celik's Table 1 case gives 1.74 % instead of 1.71 %) | 0.2.0, main | Fixed | `test_study.py::test_the_extrapolated_error_is_relative_to_the_extrapolated_value` | #14 |
| B-0006 | A study's lower and upper GCI bounds are swapped when the result is negative | 0.2.0, main | Fixed | `test_study.py::test_the_gci_bounds_are_the_band_on_the_fine_value` | #14 |
| B-0004 | A study in strict mode turned the caller's own `RuntimeWarning`s into errors | 0.2.0, main | Fixed | `test_study.py::test_a_study_leaves_the_warning_filters_alone` | #12 |
| B-0003 | Clean data was labelled "uncertain" at small refinement ratios or first order, and "oscillatory" in some four-mesh windows | 0.2.0, main | Fixed | `test_study.py::test_clean_data_is_asymptotic` | #12 |
| B-0002 | A study raised on a constant result, a fine-mesh value of zero, or values near 1e-12 and below | 0.2.0, main | Fixed | `test_study.py::test_a_constant_result_has_converged`, `test_a_zero_fine_value_has_an_order_but_no_finite_relative_gci`, `test_the_units_of_a_result_do_not_change_its_gci` | #12 |
| B-0001 | The observed order was wrong, or the solver raised, for some meshes whose coarse refinement ratio exceeds the square of the fine one | 0.2.0, main | Fixed | `test_gci.py::test_order_is_recovered_with_uneven_refinement_ratios` | #12 |
