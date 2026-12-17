# Potential outlier profiling

AutoSpark flags numerical values strictly outside the interval `[Q1 − 1.5 × IQR, Q3 + 1.5 × IQR]`, where IQR = Q3 − Q1. This follows the inner-fence definition described by the [NIST/SEMATECH statistical handbook](https://itl.nist.gov/div898/handbook/prc/section1/prc16.htm), consulted 28 October 2026. This reference supports the fence formula; the prototype's minimum-observation and identifier policies below are local implementation choices.

## Implementation choices

- Spark computes exact interpolated 25th/75th percentiles using `percentile`, rather than sampling the dashboard preview or using approximate quantiles. Floating-point results and quartile interpolation conventions can differ from other software.
- A numerical column needs at least four finite observations. Smaller or empty samples are marked not assessed. Finite and excluded counts remain available; quartiles, thresholds, flagged count and percentage are null.
- Null, NaN and infinite values are excluded. Assessed columns report finite count, excluded count, quartiles, IQR, thresholds, flagged count and percentage. The percentage denominator is that column's finite observations, not all rows or cells.
- Identifier-like numerical column names use the same shared [name heuristic](../src/autospark/identifiers.py) as recommendations and insights. These columns are marked skipped, with counts and thresholds left null. Numeric identifiers with other names may still be assessed and require semantic review.
- With zero IQR, the fences coincide. Values unequal to that quartile can still be flagged. The assessment explicitly calls out zero IQR and repeated values for review.
- Threshold calculations that exceed finite floating-point ranges are marked not assessed.
- Values exactly on a threshold are not flagged. No distinction between mild/extreme outliers is made, and no significance test is performed.
- The rule runs on both original and cleaned profiles. Filling/removing values can change quartiles and flags; cleaned thresholds are recomputed.
- No outlier is automatically removed or replaced. A flag is a reason to investigate, not proof of an error. Skewed distributions, valid rare values, discrete data and small samples require care.

Exact percentile computations add work to local profiling. The 20 MiB / 200-column upload limits still apply. The [engine benchmark](evaluation.md) measures a separate fixed workload and does not measure full profiling or outlier computation. Historical benchmark results remain unchanged.

## Controlled example

[`data/sample/outliers.csv`](../data/sample/outliers.csv) contains amounts 1, 2, 3, 4, 5, 6, 7 and 100. Spark's interpolated Q1 is 2.75 and Q3 is 6.25. IQR is 3.5, thresholds are −2.5 and 11.5, and one of eight finite values is flagged (12.5%). `record_id` is skipped by name. This synthetic dataset provides a reproducible example fixture.

[Tests](../tests/test_outliers.py) cover these known quartiles, strict boundary comparisons, null/NaN/infinity exclusion, constant/zero-IQR distributions, small samples, identifier suppression, text-only input, empty cleaned results and recomputation after filling.
