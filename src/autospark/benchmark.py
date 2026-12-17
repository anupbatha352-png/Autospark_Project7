"""Comparable CSV ingestion and summary workload for Pandas and local Spark."""
import csv
import math
from pathlib import Path

import pandas as pd
from pyspark.sql import functions as F
from pyspark.sql.types import StructType, StructField, LongType, StringType, DoubleType

SCHEMA = StructType([StructField('record_id', LongType()), StructField('category', StringType()), StructField('amount', DoubleType())])


def generate_csv(path, rows):
    if rows < 2:
        raise ValueError('Use at least two rows.')
    with Path(path).open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(['record_id', 'category', 'amount'])
        previous = None
        for i in range(rows):
            record = previous if i and i % 50 == 0 else [i, f'group_{i % 10}', '' if i % 17 == 0 else (i % 10000) / 100]
            writer.writerow(record)
            previous = record


def pandas_workload(path):
    frame = pd.read_csv(path, dtype={'record_id':'int64', 'category':'string', 'amount':'float64'}, keep_default_na=False, na_values=[''])
    return dict(rows=len(frame), missing=int(frame['amount'].isna().sum()),
                duplicates=int(frame.duplicated().sum()), total=float(frame['amount'].sum()),
                mean=float(frame['amount'].mean()),
                groups={str(k):float(v) for k,v in frame.groupby('category')['amount'].sum().items()})


def spark_workload(spark, path):
    # No Spark cache: every repetition includes CSV reading and all actions.
    frame = spark.read.schema(SCHEMA).option('header', True).option('mode', 'FAILFAST').csv(str(path))
    summary = frame.agg(F.count('*').alias('rows'), F.sum(F.when(F.col('amount').isNull(),1).otherwise(0)).alias('missing'),
                        F.sum('amount').alias('total'), F.avg('amount').alias('mean')).first().asDict()
    summary['duplicates'] = summary['rows'] - frame.dropDuplicates().count()
    summary['groups'] = {r['category']:r['total'] for r in frame.groupBy('category').agg(F.sum('amount').alias('total')).collect()}
    return summary


def verify_equal(left, right):
    for key in ['rows','missing','duplicates']:
        if left[key] != right[key]:
            raise AssertionError(f'{key} differs: {left[key]} versus {right[key]}')
    if left['groups'].keys() != right['groups'].keys():
        raise AssertionError('Category keys differ')
    for key in ['total','mean']:
        if not math.isclose(left[key],right[key],rel_tol=1e-9,abs_tol=1e-7):
            raise AssertionError(f'{key} differs')
    for key in left['groups']:
        if not math.isclose(left['groups'][key],right['groups'][key],rel_tol=1e-9,abs_tol=1e-7):
            raise AssertionError(f'Category {key} differs')
