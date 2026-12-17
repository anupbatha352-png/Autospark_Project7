# Evaluation methods and evidence

## User feedback

The final report describes three separate activities. The accounts below paraphrase reported feedback. Individual records are kept outside this repository.

| Activity | Observations | Limits |
|---|---|---|
| Earlier usability session (P1) | Ease of use 3/5. The student found the quality counts independently and needed help with cleaning and export. | P1 reported 55 for the replacement value. The calculated mean was 57. |
| Earlier chart review (P2) | The student found 13 of 15 charts useful and preferred a table for the smallest mixed example. | Two cases produced no charts. This measures one person's preferences. |
| Practitioner follow-up (P3) | A retail manager preferred choosing the compensation measure and rated ease of use 3/5. P3 requested clearer scores, help with terminology and distinct labels for original and cleaned data. | P3 needed help distinguishing the sources. The session combined field selection and ranking, so it cannot isolate the effect of ranking. |

The [comparison record](../reports/comparison/README.md) predates P3's follow-up. There are no verified task times or independently checked exports. The [proposed specialist review](../reports/evaluation-kit/revision.md) remains future work. Report sections 6.7–6.9 and 9.5 give the task details and limitations.

## Technical evidence

| Area | Status | Evidence |
|---|---|---|
| Comparative revision | 50 tests passed, 15 profile inputs and 17 competitive chart tasks | [Method, data and limitations](../reports/comparison/README.md) |
| Pandas/local Spark comparison | One exploratory run on 28 October 2026; all 18 measured results matched the reference | [Results](../reports/benchmark/20261028T134906032933Z/results.md), [raw timings](../reports/benchmark/20261028T134906032933Z/timings.csv), [metadata](../reports/benchmark/20261028T134906032933Z/metadata.json) |
| Evaluation fixtures | Eight valid synthetic datasets and one malformed input prepared; numerical facts checked with Spark | [Manifest](../reports/evaluation-kit/manifest.json), [fixture checks](../reports/evaluation-kit/fixture-checks.json) |

## Functional verification

The suite covers CSV validation, Spark profiles, cleaning, outlier flags, chart generation, written insights, benchmark result parity, connection-loss handling and desktop server lifecycle. The dashboard workflow regression exercises navigation, original/cleaned sources and upload/profile/clean/chart/insight interactions. Its upload simulation does not verify a native browser file transfer. Complete native file-picker, download and visual acceptance checks remain unverified.

Reproduction from the project root requires the environment described in the [README](../README.md):

```sh
source scripts/activate.sh
python -m unittest discover -s tests -v
```

## Pandas versus Spark method

```sh
source scripts/activate.sh
python scripts/benchmark.py --rows 10000 100000 1000000 --repeats 3
```

The recorded workload uses deterministic synthetic CSVs with 10,000, 100,000 and 1,000,000 rows, three columns, ten categories, periodic missing numerical values and full duplicate records. Both engines read matching explicit types and treat blank numerical cells as missing. Each run computes row count, missing-amount count, duplicate-row count, amount sum/mean and category sums. Input generation, hashing, imports and report rendering are outside the timed regions; temporary datasets are removed afterwards.

Each dataset has one untimed warm-up per engine and three measured repetitions per engine. Engine order alternates; with three repetitions, one engine starts first twice. The Spark JVM is reused, OS file caches are not cleared, and raw warm-up durations are retained. Session creation is timed separately; first-job initialization is included in the first warm-up.

Spark actions are fully materialized without DataFrame caching and may read the file repeatedly. Pandas keeps its loaded frame in process memory. This compares each implementation's complete task rather than identical internal operations. Spark uses `local[2]` and two shuffle partitions; Pandas uses its standard execution configuration.

Every warm-up and measured result must match the reference: counts exactly, numerical sums/means and category totals within relative tolerance `1e-9` and absolute tolerance `1e-7`. A mismatch stops the run before a successful report is published. Each new benchmark run generates the following outputs. The October record includes the timings, environment and written results. The script regenerates the interactive HTML locally.

| Artifact | Contents |
|---|---|
| `metadata.json` | Environment, workload, schema, input hashes/sizes, startup/warm-up durations and verified results |
| `timings.csv` | Every measured repetition, engine order and correctness status |
| `summary.csv` | Median, minimum, maximum and sample standard deviation by size and engine |
| `results.md` | Result table and interpretation limits |
| `comparison.html` | Generated interactive chart for local use; excluded from version control |

In the saved run, Pandas was faster at all three sizes. Three repetitions on narrow synthetic data provide preliminary local evidence. Background applications were not suspended and memory was not measured. The comparison excludes the dashboard, type inference, the complete application profiling workflow, cleaning, outlier detection, recommendations and chart generation. It does not establish equal-resource performance, a crossover point or cluster scalability. The largest CLI dataset exceeds the dashboard's 20 MiB upload limit; the benchmark does not change that limit.

Further performance evaluation would require separately recorded runs with more repetitions and varied width, cardinality, skew and missingness. All runs, including unfavourable results, should remain available for comparison.

## Scope of conclusions

Functional results, performance findings and participant feedback address different questions. Known limits include local-only Spark, bounded inputs, inferred types, name-based identifier detection, limited semantic understanding and non-representative bounded scatter data. [Outlier profiling](outlier-method.md) is implemented as exploratory IQR flags; it does not establish that flagged values are errors. A working prototype and passing fixtures alone do not establish user benefit or scalability.
