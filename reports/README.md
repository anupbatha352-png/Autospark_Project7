# Evidence for the AutoSpark report

This repository packages the application and experiments from [the original project](https://github.com/anupbatha352-png/autospark-analytics/tree/e0d0e53072933da767d8672edafdd02e68690c0d). The commit identifiers in the report refer to that repository. All data needed to check the main comparison are included here.

| Report | Evidence | What to check |
|---|---|---|
| Figures 2, 6, 12 and 13 | [Sales profile](figures/sales-profile.png), [cleaning result](figures/cleaning.png), [ranked selection](figures/ranked-selection.png), [compensation chart](figures/compensation.png) | Filling the missing amount and removing a duplicate leaves four sales records. The compensation chart uses 24 of 30 service records. |
| Tables 7, 8 and 20 | [Tests](../tests/), [50-test record](comparison/tests.txt), [input files](evaluation-kit/README.md) | The revised suite adds six tests to the earlier 44. |
| Tables 9 and 19 | [Benchmark results](benchmark/20261028T134906032933Z/results.md), [18 timings](benchmark/20261028T134906032933Z/timings.csv), [environment](benchmark/20261028T134906032933Z/metadata.json) | Pandas was faster at each tested size for this local workload. |
| Table 11 | [Profile counts](comparison/profiles.csv), [YData output](comparison/ydata.json) | Counting blank cells and interpreting missing-value codes give different results. |
| Tables 12 and 13 | [Candidates](comparison/candidates.csv), [choices](comparison/tasks.csv), [sensitivity](comparison/sensitivity.txt) | Completeness alone matched the full score on coverage. |
| Tables 14–17 | [User feedback](../docs/evaluation.md#user-feedback) | Two earlier student activities and a later practitioner session addressed different questions. |
| Chapter 3 | [Review and papers](literature/README.md) | Sources on profiling, data preparation, Spark and chart selection. |

## Reproduction and scope

Run `python experiments/check_results.py` from the project root to verify the saved comparison against its inputs. The [comparison record](comparison/README.md) explains the protocol, limitations and steps for a full rerun. The [evaluation method](../docs/evaluation.md) gives the timing procedure and scope of the user feedback.

The [original pilot version](https://github.com/anupbatha352-png/autospark-analytics/tree/3cdc5e3f84ea9159b9fac4c59918648907f60495) preceded the [15 December comparison](https://github.com/anupbatha352-png/autospark-analytics/tree/dd18a29eec02eebd4aa8f0c59d56b2ac472d7118). The practitioner follow-up took place after that comparison. Access to the original private history requires separate permission.
