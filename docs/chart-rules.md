# Explainable chart recommendations

The proposal's AI-assisted module is implemented as deterministic rules in [`recommendations.py`](../src/autospark/recommendations.py). It uses Spark-inferred types and exact counts of distinct non-missing values. It does not train a model or infer domain meaning.

| Rule | Chart and aggregation | Display bound |
|---|---|---|
| Varying numerical column | Histogram; Spark computes equal-width bin counts | Up to 20 bins, including zero-count bins |
| String/boolean with 2–20 distinct non-missing values | Category frequencies | Up to 20 categories |
| Such a category plus a varying numerical column | Mean per category, with observation counts in hover | Up to 20 categories |
| Inferred date/timestamp plus a varying numerical column | Daily mean, sorted chronologically; observation counts in hover | Earliest 1,000 observed days |
| Two varying numerical columns | Scatter plot of valid pairs | First 1,000 pairs sorted by x then y, explicitly not a representative random sample |

Columns named `id`, ending in `_id`, ` id`, `.id`, or `identifier`, including camel-case ID names, are excluded by the shared [name heuristic](../src/autospark/identifiers.py). Constant and all-missing columns are excluded. Identifiers with other names may still pass the rules. Text with more than 20 categories is excluded. Ambiguous string dates are not automatically coerced for charting. Spark date/time inference requires user review.

## Ranked mode

[Ranking logic](../src/autospark/ranking.py) filters by task and optional field before keeping up to ten candidates. Each score starts at 100 times the lowest usable field fraction. A replacement in any selected field before deduplication costs 10 points. Deduct five times the largest available flagged fraction and, for k categories, 5 × (k − 2) / 18. Unknown outlier status is reported separately with no deduction. Ties use case-insensitive field names then family. Numerical eligibility requires two distinct finite values.

The score is a design preference. Marginal availability can overstate joint coverage. A selected chart shows its usable row count before display caps. Inspect the field meanings and support before drawing conclusions. See the [paired comparison](../reports/comparison/README.md).

## Original mode

Candidate selection follows CSV column order.

- Histograms use the first three eligible numerical columns.
- Category charts use the first two eligible categorical columns; category means pair each with the first eligible numerical column.
- Daily trends pair the first eligible date column with the first two eligible numerical columns.
- Scatter plots use at most two pairs from the first three eligible numerical columns.

This policy limits the number of suggestions and provides no statistical ranking or assessment of domain suitability.

Numerical charts exclude null, NaN and infinite numerical observations; category charts exclude missing category values. Category means also exclude invalid measures. Means are descriptive, not evidence of causation. A category's numerical values may not be meaningful to average; users must review semantics. Labels over 200 characters are shortened. Timestamp-to-date grouping uses UTC in new Spark sessions. Missing days are omitted rather than invented or filled with zero.

Recommendations and charts can use either the original data or the applied cleaning plan. Changing that source or applying a different plan clears earlier charts. Mean/median filling can alter distributions and relationships. Only bounded chart records reach Plotly; the full accepted file is processed by Spark. The local 20 MiB / 200-column input limits still apply.

The [controlled test fixtures](../tests/test_recommendations.py) check expected rule outputs and chart records. The [ranking tests](../tests/test_ranking.py) cover the revised selection method. See [user feedback](evaluation.md#user-feedback) for reported experiences and their limits.
