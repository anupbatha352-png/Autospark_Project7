# System design

AutoSpark is a local Streamlit prototype with PySpark processing and Plotly visualisations. The architecture below describes the implemented application. Cluster deployment and authenticated multiuser operation have not been evaluated.

```mermaid
flowchart TD
    A[Streamlit: sample or CSV upload] --> B[Validate encoding, headers, shape and limits]
    B --> C[Normalized temporary CSV with safe internal column names]
    C --> D[Local Spark DataFrame]
    D --> E[Original profile and IQR outlier checks]
    D --> F[Optional explicit cleaning plan]
    F --> G[Cleaned profile and recomputed IQR checks]
    D --> H[Original chart source]
    F --> I[Cleaned chart source]
    H --> J[Type and cardinality recommendation rules]
    I --> J
    J --> R[Original file order or task and field ranking]
    R --> K[Spark aggregate or bounded chart records]
    K --> L[Plotly charts]
    E --> M[Deterministic written insights]
    G --> M
    E --> N[Overview tab]
    G --> O[Cleaning comparison]
    M --> P[Insights tab and text download]
    L --> Q[Charts tab]
```

## Module responsibilities

| Module | Responsibility |
|---|---|
| [`app.py`](../app.py) | Streamlit controls, per-session state, source selection and user-facing errors |
| [`profiling.py`](../src/autospark/profiling.py) | CSV validation, temporary file/DataFrame lifecycle, profiling and bounded preview |
| [`spark.py`](../src/autospark/spark.py) | Shared loopback-only `local[2]` configuration and UTC time zone |
| [`cleaning.py`](../src/autospark/cleaning.py) | Immutable cleaning plan: drop rows missing selected values, fill selected numerical values, then deduplicate |
| [`outliers.py`](../src/autospark/outliers.py) | Finite-value quartiles, thresholds, flags and explicit non-assessment states |
| [`recommendations.py`](../src/autospark/recommendations.py) | Candidate rules, exact cardinality checks and bounded chart payloads |
| [`ranking.py`](../src/autospark/ranking.py) | Task and field filters, candidate scoring, tie-breaking and score explanations |
| [`identifiers.py`](../src/autospark/identifiers.py) | Shared identifier-name heuristic |
| [`insights.py`](../src/autospark/insights.py) | Descriptive statements and plain-text report generation from profile results |
| [`ui.py`](../src/autospark/ui.py) | Outlier summary and per-column detail presentation |
| [`benchmark.py`](../src/autospark/benchmark.py) | Fixed-schema engine comparison workload and result-parity checks |

## State and resource boundaries

Uploaded bytes and computed results are held in the Streamlit session. A content hash invalidates the original and cleaned profiles when the dataset changes. Reanalysis clears the cleaning result. Chart context includes the dataset and cleaning plan; a changed context clears prior recommendations and charts. Charts and insights provide explicit original/cleaned source choices.

The shared Spark session is cached as an application resource. For each dataset operation, a context manager writes a normalized temporary CSV, loads a Spark DataFrame, optionally applies the cleaning plan and caches the resulting frame. It unpersists the frame and removes the temporary file on exit, including after an error. Preview and chart records collected for display are bounded; profiling and aggregate calculations process the complete accepted input. Input validation scans the accepted CSV in Python.

There is no database or permanent upload archive. Session state is not an account system or an authenticated multiuser deployment. The prototype accepts UTF-8 comma-separated files up to 20 MiB and 200 columns. Local file/session handling and single-Mac tests do not establish production privacy guarantees or distributed scalability.

## Design rationale

- Spark remains the processing engine; Pandas is used for independent benchmark/correctness comparison.
- Deterministic rules generate chart suggestions and written insights without an external language-model API.
- The original CSV is not overwritten. Cleaning is an explicit, reproducible ordered plan.
- Safe internal names prevent dots/backticks in user headers from becoming Spark expressions.
- Candidate selection, category cardinality, chart bounds and outlier exclusions have explicit limits; see [chart rules](chart-rules.md) and the [outlier method](outlier-method.md).
- Data types are inferred and semantics require user review; the app does not know whether an average or missing-value fill makes sense in a particular domain.

The [requirements and evidence](requirements.md) and [evaluation method](evaluation.md) distinguish implemented functionality from outstanding evaluation.
