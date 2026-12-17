"""Explainable schema/cardinality rules and bounded Spark chart results."""
from itertools import combinations
from pyspark.sql import functions as F
from pyspark.sql.types import NumericType, DateType, TimestampType, StringType, BooleanType
from autospark.cleaning import missing_condition
from autospark.profiling import dataset_frame


from autospark.identifiers import identifier
from autospark.ranking import ranked


def recommend(metadata):
    usable = [c for c in metadata if not identifier(c['name']) and c['distinct'] >= 2]
    numeric = [c for c in usable if c['kind'] == 'numeric']
    categorical = [c for c in usable if c['kind'] == 'category' and c['distinct'] <= 20]
    dates = [c for c in usable if c['kind'] == 'date']
    choices = []
    def add(kind, x, y, reason):
        choices.append(dict(kind=kind, x=x['name'], y=y['name'] if y else None, reason=reason))
    for c in numeric[:3]:
        add('Histogram', c, None, 'A varying numerical column can show its distribution using up to 20 equal-width bins.')
    for c in categorical[:2]:
        add('Category counts', c, None, f"This categorical column has {c['distinct']} distinct non-missing values, within the 20-category readability limit.")
        for n in numeric[:1]:
            add('Category mean', c, n, 'A small set of categories and a numerical measure can be compared using the mean per category; counts are included for context.')
    for d in dates[:1]:
        for n in numeric[:2]:
            add('Daily trend', d, n, 'An inferred date/time column and numerical measure support a daily mean trend, sorted by date.')
    for x, y in list(combinations(numeric[:3], 2))[:2]:
        add('Scatter', x, y, 'Two varying numerical columns can reveal associations. A scatter plot does not establish causation.')
    return choices


def finite(column):
    value = F.col(column).cast('double')
    return value.isNotNull() & ~F.isnan(value) & (F.abs(value) != float('inf'))


def field_metadata(spark, content, profile, cleaning_plan=None):
    """Use the matching profile, with finite counts for chartable numeric values."""
    flags = {r['column']: r for r in profile['outliers']}
    with dataset_frame(spark, content, cleaning_plan) as (frame, headers, _):
        exprs = []
        for i, field in enumerate(frame.schema):
            valid = finite(field.name) if isinstance(field.dataType, NumericType) else ~missing_condition(field)
            actual = F.when(valid, F.col(field.name))
            exprs.extend([F.countDistinct(actual).alias(f'd{i}'), F.count(actual).alias(f'n{i}')])
        counts = frame.agg(*exprs).first()
        metadata = []
        for i, (name, field) in enumerate(zip(headers, frame.schema)):
            kind = ('numeric' if isinstance(field.dataType, NumericType) else
                    'date' if isinstance(field.dataType, (DateType, TimestampType)) else
                    'category' if isinstance(field.dataType, (StringType, BooleanType)) else 'other')
            result = flags.get(name, {})
            rate = (result['potential_outliers'] / result['finite_count']
                    if result.get('potential_outliers') is not None else None)
            metadata.append(dict(name=name, kind=kind, distinct=counts[f'd{i}'],
                                 usable=counts[f'n{i}'] / max(1, profile['rows']),
                                 filled=profile['fill_counts'].get(name, 0), flag_rate=rate))
        return metadata


def find_recommendations(spark, content, cleaning_plan=None, *, profile=None,
                         family=None, focus=None, original=False):
    if original:
        return original_recommendations(spark, content, cleaning_plan)
    if profile is None:
        from autospark.profiling import profile_csv
        profile = profile_csv(spark, content, cleaning_plan)
    return ranked(field_metadata(spark, content, profile, cleaning_plan), family, focus)


def original_recommendations(spark, content, cleaning_plan=None):
    with dataset_frame(spark, content, cleaning_plan) as (frame, headers, _):
        counts = frame.agg(*[F.countDistinct(F.when(~missing_condition(field), F.col(field.name))).alias(field.name) for field in frame.schema]).first()
        metadata = []
        for name, field in zip(headers, frame.schema):
            kind = ('numeric' if isinstance(field.dataType, NumericType) else
                    'date' if isinstance(field.dataType, (DateType, TimestampType)) else
                    'category' if isinstance(field.dataType, (StringType, BooleanType)) else 'other')
            metadata.append(dict(name=name, kind=kind, distinct=counts[field.name]))
        return recommend(metadata)


def chart_data(spark, content, choice, cleaning_plan=None):
    # Map user-facing labels to safe internal Spark column names.
    with dataset_frame(spark, content, cleaning_plan) as (frame, headers, _):
        x = f'c{headers.index(choice["x"])}'
        y = f'c{headers.index(choice["y"])}' if choice['y'] else None
        kind = choice['kind']
        if kind == 'Histogram':
            valid = frame.filter(finite(x)).select(F.col(x).cast('double').alias('x'))
            limits = valid.agg(F.min('x').alias('lo'), F.max('x').alias('hi')).first()
            if limits.lo is None:
                return dict(records=[], usable_rows=0, note='No finite numerical values remain.')
            width = (limits.hi - limits.lo) / 20
            if width == 0:
                result = valid.groupBy('x').count().withColumnRenamed('count', 'y')
            else:
                index = F.least(F.lit(19), F.floor((F.col('x') - limits.lo) / width))
                counts = valid.withColumn('bin', index).groupBy('bin').count()
                bins = spark.range(20).select(F.col('id').alias('bin'))
                result = (bins.join(counts, 'bin', 'left').fillna(0, subset=['count'])
                          .select((F.lit(limits.lo) + F.col('bin') * width).alias('x'), F.col('count').alias('y')))
            result = result.orderBy('x')
            note = 'All finite values; up to 20 bins. Horizontal positions mark bin starts. Empty bins have zero count.'
        elif kind in ('Category counts', 'Category mean'):
            field = frame.schema[headers.index(choice['x'])]
            valid = frame.filter(~missing_condition(field))
            if y:
                valid = valid.filter(finite(y))
                result = valid.groupBy(x).agg(F.avg(y).alias('y'), F.count('*').alias('observations'))
            else:
                result = valid.groupBy(x).agg(F.count('*').alias('y'))
            result = result.select(F.substring(F.col(x).cast('string'), 1, 200).alias('x'), *[F.col(c) for c in result.columns if c != x]).orderBy(F.desc('y'), 'x').limit(20)
            note = 'All valid rows aggregated by category. Labels longer than 200 characters are shortened. Mean comparisons are descriptive; no causal conclusion is implied.'
        elif kind == 'Daily trend':
            valid = frame.filter(F.col(x).isNotNull() & finite(y))
            result = (valid.withColumn('day', F.to_date(x)).groupBy('day')
                      .agg(F.avg(y).alias('y'), F.count('*').alias('observations'))
                      .select(F.col('day').alias('x'), 'y', 'observations').orderBy('x').limit(1000))
            note = 'Daily means over all valid rows; earliest 1,000 observed days at most. Missing days are omitted. Timestamp dates use the Spark session timezone.'
        elif kind == 'Scatter':
            valid = frame.filter(finite(x) & finite(y))
            result = (valid.select(F.col(x).alias('x'), F.col(y).alias('y'))
                      .orderBy('x', 'y').limit(1000))
            note = 'At most 1,000 pairs, sorted by the horizontal then vertical value. This bounded view is not a representative random sample; missing and non-finite pairs are excluded.'
        else:
            raise ValueError('Unknown chart type.')
        records = [row.asDict() for row in result.collect()]
        if kind in ('Daily trend', 'Scatter'):
            usable = valid.count()
        else:
            metric = 'observations' if kind == 'Category mean' else 'y'
            usable = sum(row[metric] for row in records)
        return dict(records=records, usable_rows=usable, note=note)
