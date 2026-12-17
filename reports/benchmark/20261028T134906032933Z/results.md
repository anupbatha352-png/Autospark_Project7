# Pandas versus local PySpark — exploratory evaluation

Spark session startup: 1.582 seconds (excluded from processing medians).

| Rows | CSV MiB | Pandas median (s) | Spark median (s) | Spark / Pandas |
|---:|---:|---:|---:|---:|
| 10,000 | 0.19 | 0.0024 | 0.1501 | 63.10 |
| 100,000 | 1.95 | 0.0150 | 0.2308 | 15.40 |
| 1,000,000 | 20.43 | 0.1349 | 0.9251 | 6.86 |

A ratio above 1 means Spark took longer. All timed results matched the reference counts and aggregates within the documented floating-point tolerance.

Three-column deterministic synthetic data, 10 groups, periodic missing amounts and duplicate records. Explicit schemas avoid differences in type inference. Spark local[2] uses two worker threads; Pandas uses its standard implementation. These are not equivalent resource configurations or cluster-scale tests.

## Interpretation limits

- OS file cache is not cleared; runs are warmed.
- One process with a reused Spark JVM; Pandas and Spark run sequentially.
- Engine order alternates between timed repetitions.
- Python imports and data generation are excluded; Spark startup is separate.
- Background applications may affect results; this is a local exploratory run.
- Memory usage is not measured; Spark memory includes a separate JVM.
- Not a complete app benchmark: UI, profiling inference, cleaning, recommendations and charts are excluded.

Raw timings, variation and warm-up times are saved beside this report. Spark startup measures session creation only; first-job initialization is captured in the first warm-up. Re-run on an idle Mac with the same versions for stronger evaluation evidence.
