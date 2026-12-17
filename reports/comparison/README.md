# Comparative evaluation · 15 December 2026

The original reference is commit `3cdc5e3f84ea9159b9fac4c59918648907f60495`. This revision adds a task and field filter, ranking and an explanation of the score and usable rows. The earlier pilot informed the design. The [comparison plan](../../experiments/plan.md) was recorded locally before measuring the ranker. This is an exploratory software comparison in implementation, execution and reporting. No expert or participant rated the revised version.

## Findings

| Method | Mean usable rows | Tasks with tied winners | Revised better / equal / worse |
|---|---:|---:|---:|
| File order | 89.90% | — | 5 / 12 / 0 |
| Alphabetical | 90.19% | — | 6 / 11 / 0 |
| CompassQL effectiveness | 90.19% | 17 | 6 / 11 / 0 |
| Completeness only | 95.26% | 10 | 0 / 17 / 0 |
| Revised | 95.26% | 6 | — |

Each task pairs a file with a chart family. Seven of 13 files had competing options, giving 17 tasks and 68 candidates. Each share counts rows usable in every selected field, before display caps. The earlier scoring function was file order. We checked the original output against the common metadata. Reversing the order of field metadata changed 17 original winners and no revised winners. A fixed alphabetical order also provides stability.

CompassQL 0.21.2 scored the same encodings through its effectiveness function. It tied in all tasks, so the alphabetical rule determined its winners. Averaging across tied winners gave 89.45% for CompassQL and 95.26% for the revision. This isolates a scoring component and cannot compare complete interactive tools. Completeness alone tied the full score in every task on usable rows despite three different field choices. Half or double penalties left the top choices unchanged. The design favours coverage and has no objective relevance labels. All 17 tasks used uncleaned data.

**Post-hoc sensitivity.** Omitting coverage.csv leaves 13 tasks with 93.80% for the revision against 93.71% for file order. Equal file weights across the seven files give 96.17% and 92.91%. The headline gain depends heavily on a synthetic fixture. In the penguin data the revised mean of year by island covers two more rows than bill length by species, but would miss the biological question. The focus filter restores the choice of mean compensation by channel on 01-service. Filling three visits increases the histogram score from 70 to 89.5, including deductions for filling and one flagged value.

**Profiles.** The [input record](profiles.csv) includes SHA-256 digests, independent literal CSV counts, AutoSpark and YData Profiling 4.18.4 outputs. Both tools agreed on dimensions for 15 inputs. AutoSpark matched 60 of 60 literal counts and YData 56. In 03 and 05, YData counts repeated combinations (6, 1), while the reference counts excess rows (18, 11). In tokens, Pandas counts NA, null and the empty field while AutoSpark counts spaces and the empty field. In raw penguins AutoSpark counted zero gaps but the source convention indicates 19. After converting NA to empty, both counted 19. The literal convention favours AutoSpark. Differences in parsing and counting definitions prevent an accuracy ranking.

## Evidence and repetition

- [Full summary](summary.json), [YData counts](ydata.json), [all eligible candidates for competitive tasks](candidates.csv), [per-method choices](tasks.csv), [sensitivity](sensitivity.txt), [test record](tests.txt), [source hashes](sha256.txt).
- [New expert and usability protocol](../evaluation-kit/revision.md). Earlier observations apply only to the earlier application.
- [Scripts and input data](../../experiments/). The two representations of the 344-row Palmer penguins dataset are related. The raw copy comes from [palmerpenguins](https://github.com/allisonhorst/palmerpenguins/blob/main/inst/extdata/penguins.csv), Git blob `25b46d384bf81f8399188500ea54917bb49d8890`, CC0. Horst, Hill and Gorman (2020) describe the [data and original collectors](https://allisonhorst.github.io/palmerpenguins/). Other inputs are project fixtures.

From the project root, after normal setup, check the archived rows without optional packages using `python3 experiments/check_results.py`. A full rerun writes the result files again. Use a working copy to retain the recorded evidence. It needs Python 3.12, Java, Node (tested on 24.22.3) and npm. Both external comparators are isolated from the application.

```sh
source scripts/activate.sh
aux=$(mktemp -d)
python -m venv "$aux/profile"
"$aux/profile/bin/python" -m pip install -r experiments/profiling-lock.txt
YDATA_PROFILING_NO_ANALYTICS=1 "$aux/profile/bin/python" experiments/profile_baseline.py reports/comparison/ydata.json
npm pack --ignore-scripts --pack-destination "$aux" compassql@0.21.2
tar -xzf "$aux/compassql-0.21.2.tgz" -C "$aux"
export COMPASSQL_JS="$aux/package/build/compassql.js"
python experiments/compare.py
python experiments/check_results.py
python -m unittest discover -s tests -v
```

The only change to the planned minimal profile was to enable duplicate detection (`duplicates.head=10`), because the unmodified preset omits that metric. Pandas 2.3.3 uses its default reader. The scoring adapter in [compass.cjs](../../experiments/compass.cjs) specifies each mark, field, channel and aggregation. Only the two AutoSpark methods were rerun with reversed metadata. Blank reverse fields indicate no reversal check.
