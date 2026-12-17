"""Explicit Spark cleaning choices; each plan starts from original data."""
from dataclasses import dataclass
from math import isfinite
from pyspark.sql import functions as F
from pyspark.sql.types import NumericType, FloatType, DoubleType


class CleaningError(ValueError):
    pass


@dataclass(frozen=True)
class CleaningPlan:
    drop_columns: tuple[str, ...] = ()
    fill_columns: tuple[str, ...] = ()
    fill_strategy: str = 'None'
    remove_duplicates: bool = False


def missing_condition(field):
    value = F.col(field.name)
    result = value.isNull() | (F.trim(value.cast('string')) == '')
    if isinstance(field.dataType, (FloatType, DoubleType)):
        result = result | F.isnan(value)
    return result


def clean_frame(frame, headers, plan, fill_counts=None):
    if plan.fill_strategy not in ('None', 'Mean', 'Median'):
        raise CleaningError('Choose None, Mean or Median for numerical filling.')
    selected = set(plan.drop_columns) | set(plan.fill_columns)
    if not selected.issubset(headers):
        raise CleaningError('A selected column is not in the current dataset.')
    if plan.fill_columns and plan.fill_strategy == 'None':
        raise CleaningError('Choose Mean or Median to fill the selected columns.')
    if plan.fill_strategy != 'None' and not plan.fill_columns:
        raise CleaningError('Select at least one numerical column to fill.')
    # Normalize only explicitly selected columns. Untouched values remain intact.
    schema = list(frame.schema)
    mapping = dict(zip(headers, schema))
    for name in selected:
        field = mapping[name]
        frame = frame.withColumn(field.name, F.when(missing_condition(field), None).otherwise(F.col(field.name)))
    if plan.drop_columns:
        frame = frame.dropna(subset=[mapping[name].name for name in plan.drop_columns])
    fills = {}
    for name in plan.fill_columns:
        field = mapping[name]
        if not isinstance(field.dataType, NumericType):
            raise CleaningError(f'{name}: filling requires an inferred numerical column.')
        # Cast integer columns to double so fractional means/medians are retained.
        key = field.name
        expression = F.avg(key) if plan.fill_strategy == 'Mean' else F.median(key)
        summary = frame.agg(expression.alias('value'),
                            (F.count('*') - F.count(key)).alias('gaps')).first()
        replacement = summary.value
        if fill_counts is not None:
            fill_counts[name] = summary.gaps
        if replacement is None or not isfinite(float(replacement)):
            raise CleaningError(f'{name}: no finite {plan.fill_strategy.lower()} is available after row removal. Leave this column unchanged or choose another option.')
        fills[name] = float(replacement)
        frame = frame.withColumn(key, F.coalesce(F.col(key).cast('double'), F.lit(float(replacement))))
    if plan.remove_duplicates:
        frame = frame.dropDuplicates()
    return frame, fills
