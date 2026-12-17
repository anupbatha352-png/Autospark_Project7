"""Descriptive 1.5 x IQR flags; never remove values automatically."""
from math import isfinite
from pyspark.sql import functions as F
from pyspark.sql.types import NumericType
from autospark.identifiers import identifier


def outlier_profile(frame, headers, rows):
    results = []
    for name, field in zip(headers, frame.schema):
        if not isinstance(field.dataType, NumericType):
            continue
        result = dict(column=name, finite_count=None, excluded_count=None, q1=None, q3=None,
                      iqr=None, lower_bound=None, upper_bound=None,
                      potential_outliers=None, outlier_percent=None, status='Not assessed')
        if identifier(name):
            result['status'] = 'Skipped: identifier-like column name'
            results.append(result)
            continue
        value = F.col(field.name)
        numeric = value.cast('double')
        finite = numeric.isNotNull() & ~F.isnan(numeric) & (F.abs(numeric) != float('inf'))
        valid = frame.filter(finite)
        summary = valid.agg(F.count('*').alias('n'), F.percentile(value, [0.25, 0.75]).alias('quartiles')).first()
        result.update(finite_count=summary.n, excluded_count=rows - summary.n)
        if summary.n < 4:
            result['status'] = 'Not assessed: fewer than 4 finite values'
        else:
            q1, q3 = summary.quartiles
            iqr = q3 - q1
            lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            if not all(isfinite(v) for v in [q1, q3, iqr, lower, upper]):
                result['status'] = 'Not assessed: numerical range exceeds finite thresholds'
            else:
                count = valid.filter((value < lower) | (value > upper)).count()
                result.update(q1=q1, q3=q3, iqr=iqr, lower_bound=lower, upper_bound=upper,
                              potential_outliers=count, outlier_percent=round(100 * count / summary.n, 2),
                              status='Assessed: zero IQR; review repeated values' if iqr == 0 else 'Assessed')
        results.append(result)
    return results
