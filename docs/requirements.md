# Requirements and evidence

This table maps the proposal requirements to the implemented prototype and available evidence. Functional tests and local benchmark results do not establish independent recommendation accuracy, usability or cluster-scale performance.

| Proposal requirement | Status | Evidence |
|---|---|---|
| CSV upload and safe input handling | Implemented for UTF-8, comma-separated files up to 20 MiB / 200 columns | [Validation tests](../tests/test_profiling.py), [dashboard upload-flow check](../tests/test_dashboard.py) |
| PySpark processing | Implemented with local Spark | [Smoke test](../scripts/smoke_test.py), [profiling tests](../tests/test_profiling.py) |
| Column types, missing values and duplicates | Implemented | [Sample, NaN, whitespace, special-header and repeated-row tests](../tests/test_profiling.py) |
| Summary statistics | Implemented for inferred numerical columns | Count, mean, sample standard deviation, minimum and maximum |
| Outlier profiling | Implemented as exploratory flags | [Method](outlier-method.md) and [tests](../tests/test_outliers.py): exact interpolated quartiles, 1.5 × IQR bounds, finite-value counts, exclusions and original/cleaned results |
| Cleaning | Implemented with explicit choices | Drop rows missing selected values, mean/median numerical fills, duplicate removal, before/after comparison and [tests](../tests/test_cleaning.py) |
| Rule-based chart recommendations | Implemented with task and field filters | [Type/cardinality rules](chart-rules.md), explanations, identifier exclusions and [eligibility tests](../tests/test_recommendations.py) and [ranking tests](../tests/test_ranking.py) |
| Plotly visualisations | Implemented for original and cleaned data | Histograms, category counts/means, daily trends and scatter plots with [bounded Spark outputs](chart-rules.md) |
| Written insights | Implemented | Descriptive profile facts, explicit denominators, original/cleaned labels, cleaning comparisons, text download and [edge-case tests](../tests/test_insights.py) |
| Pandas/Spark performance evaluation | Reproducible benchmark implemented; local results are exploratory | [Matched workload and evaluation method](evaluation.md), [parity tests](../tests/test_benchmark.py) and [saved reports](../reports/benchmark/) |
| Usability and independent recommendation accuracy | Three feedback activities, no specialist accuracy assessment | [User feedback and limitations](evaluation.md#user-feedback) |

## Data definitions and limits

Type inference is advisory. Mixed types may produce string columns. Date/timestamp inference depends on Spark parsing. Nulls, empty/whitespace cells and numerical NaN count as missing; textual sentinel values such as N/A are not automatically removed. Duplicate rows use Spark's inferred typed values, so differently formatted representations of the same number may compare equal. Cleaning is optional; the original profile and CSV remain unchanged.

The uploader and session retain data in memory for the active session. Spark caches are released and temporary files removed after successful or failed profiling. Preview is limited to 50 rows. Input validation scans the accepted file in Python; analytics and numerical summaries use Spark. The [system design](system-design.md) describes these resource boundaries. Large-scale performance remains unestablished.
