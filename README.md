# AutoSpark

**CSV Data Quality Assessment and Explainable Visualisation Using Apache Spark**

AutoSpark profiles CSV files, previews the effects of cleaning and explains how it selects charts. The original data stays available alongside the cleaned results. The application runs locally using Streamlit, PySpark and Plotly.

[System design](docs/system-design.md) · [Chart rules](docs/chart-rules.md) · [Evaluation](docs/evaluation.md) · [Results](reports/README.md) · [Literature and papers](reports/literature/README.md)

![Sales sample with five rows, one missing cell and one duplicate](reports/figures/sales-profile.png)

## Run locally

Install Python 3.12 and JDK 17 or 21. Set `JAVA_HOME` or make Java available on your path. From the project root in Bash or zsh, run

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python -m pip install --no-deps -e .
source scripts/activate.sh
python -m streamlit run app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Open the address printed by Streamlit, usually [localhost:8501](http://127.0.0.1:8501). Select **Sample dataset** and **Analyse dataset**. The [sales sample](data/sample/sales.csv) has five rows, three columns, one missing amount and one duplicate. Filling the amount with the mean and removing duplicates leaves four rows.

Uploads require a header and UTF-8 comma-separated data, up to 20 MiB and 200 columns. Spark runs locally with two worker threads. See the [optional macOS launcher](docs/desktop-app.md) for desktop setup.

## Compare chart choices

Upload [01-service.csv](reports/evaluation-kit/datasets/01-service.csv). In **Charts**, compare **Original file order** with **Rank by data quality**. In ranked mode choose **Compare group averages** and select `compensation_amount` under **Include a column**. Generate recommendations and open the channel comparison. The chart uses 24 of 30 records. Web has the highest mean compensation at 12.50. The score reflects data quality and coverage. The user decides which measure answers the question.

![Mean compensation by channel for the 24 usable records](reports/figures/compensation.png)

## Verify the results

```sh
source scripts/activate.sh
python -m unittest discover -s tests -v
python experiments/check_results.py
```

The [recorded comparison](reports/comparison/README.md) includes 50 passing tests, 15 profiling inputs and 17 chart tasks. Ranked charts used 95.26% of rows on average against 89.90% for file order. Completeness alone matched the full score. Excluding one synthetic input reduced the difference to 0.09 percentage points.

The [evaluation](docs/evaluation.md) separates automated results, two earlier student activities and one practitioner follow-up. Independent specialist validation remains open.

The [evidence index](reports/README.md) maps the report tables to the underlying data and identifies the original software revisions.

## Project files

| Area | Files |
|---|---|
| Application | [Dashboard](app.py), [processing modules](src/autospark/), [sample files](data/sample/) |
| Design | [Requirements](docs/requirements.md), [architecture](docs/system-design.md), [outlier method](docs/outlier-method.md) |
| Verification | [Tests](tests/), [scripts](scripts/), [comparison code](experiments/), [benchmark](reports/benchmark/20261028T134906032933Z/results.md) |
| Research | [Literature review](reports/literature/literature-review.md), [bibliography](reports/literature/references.md), [five core papers](reports/literature/papers/) |
