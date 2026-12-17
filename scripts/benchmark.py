"""Run controlled engine comparison; see docs/evaluation.md for limits."""
import argparse
import csv
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from datetime import datetime, timezone

import plotly.express as px
from autospark.benchmark import generate_csv, pandas_workload, spark_workload, verify_equal
from autospark.spark import create_session


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rows',type=int,nargs='+',default=[10000,100000,1000000])
    parser.add_argument('--repeats',type=int,default=3)
    parser.add_argument('--output',type=Path,default=Path('reports/benchmark'))
    args=parser.parse_args()
    if args.repeats < 3 or any(n<100 or n>2000000 for n in args.rows):
        parser.error('Use at least 3 repetitions and dataset sizes from 100 to 2,000,000 rows.')
    # Avoid overwriting earlier evaluation evidence.
    output=args.output / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True,exist_ok=False)
    metadata=dict(started_utc=datetime.now(timezone.utc).isoformat(), platform=platform.platform(),
                  architecture=platform.machine(), python=sys.version, logical_cpus=os.cpu_count(),
                  versions={p:importlib.metadata.version(p) for p in ['pandas','pyspark','plotly']},
                  repeats=args.repeats, warmups_per_size=1, spark_master='local[2]', shuffle_partitions=2,
                  schema='record_id:long, category:string, amount:double', memory_measured=False,
                  method='CSV read + row/null/duplicate counts + amount sum/mean + category sums; explicit schema; no Spark cache; lazy actions fully materialized',
                  limits=['OS file cache is not cleared; runs are warmed.', 'One process with a reused Spark JVM; Pandas and Spark run sequentially.', 'Engine order alternates between timed repetitions.', 'Python imports and data generation are excluded; Spark startup is separate.', 'Background applications may affect results; this is a local exploratory run.', 'Memory usage is not measured; Spark memory includes a separate JVM.', 'Not a complete app benchmark: UI, profiling inference, cleaning, recommendations and charts are excluded.'])
    java=Path(os.environ['JAVA_HOME'])/'bin/java'
    metadata['java']=subprocess.run([str(java),'-version'],capture_output=True,text=True,check=True).stderr.strip()
    if sys.platform=='darwin':
        metadata['physical_memory_bytes']=int(subprocess.check_output(['/usr/sbin/sysctl','-n','hw.memsize'],text=True).strip())
        metadata['processor']=subprocess.check_output(['/usr/sbin/sysctl','-n','machdep.cpu.brand_string'],text=True).strip()
    measurements=[]; datasets=[]; summary=[]
    started=perf_counter(); spark=create_session('AutoSpark performance evaluation')
    metadata['spark_session_start_seconds']=perf_counter()-started
    try:
        with TemporaryDirectory(prefix='autospark-benchmark-') as temp:
            for rows in args.rows:
                path=Path(temp)/f'synthetic-{rows}.csv'
                generate_csv(path,rows)
                entry=dict(rows=rows,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                # Warm up each engine at each size and verify correctness before timing.
                started=perf_counter(); expected=pandas_workload(path); entry['pandas_warmup_seconds']=perf_counter()-started
                started=perf_counter(); actual=spark_workload(spark,path); entry['spark_warmup_seconds']=perf_counter()-started
                verify_equal(expected,actual)
                entry['verified_result']=expected
                datasets.append(entry)
                for repetition in range(args.repeats):
                    order=['Pandas','PySpark'] if repetition%2==0 else ['PySpark','Pandas']
                    results={}
                    for position,engine in enumerate(order):
                        started=perf_counter()
                        result=pandas_workload(path) if engine=='Pandas' else spark_workload(spark,path)
                        seconds=perf_counter()-started
                        verify_equal(expected,result)  # Comparison excluded from timed region.
                        results[engine]=result
                        measurements.append(dict(rows=rows,engine=engine,repetition=repetition+1,position=position+1,seconds=seconds,correctness='PASS'))
                    verify_equal(results['Pandas'],results['PySpark'])
                for engine in ['Pandas','PySpark']:
                    times=[r['seconds'] for r in measurements if r['rows']==rows and r['engine']==engine]
                    summary.append(dict(rows=rows,engine=engine,median_seconds=statistics.median(times),min_seconds=min(times),max_seconds=max(times),stdev_seconds=statistics.stdev(times)))
                print(f'PASS: {rows:,} rows; results match across all repetitions.',flush=True)
    finally:
        spark.stop()
    metadata['datasets']=datasets
    metadata['finished_utc']=datetime.now(timezone.utc).isoformat()
    (output/'metadata.json').write_text(json.dumps(metadata,indent=2))
    for name,records in [('timings.csv',measurements),('summary.csv',summary)]:
        with (output/name).open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)
    figure=px.line(summary,x='rows',y='median_seconds',color='engine',markers=True,log_x=True,
                   title='Local CSV workload — median of warmed repetitions',labels={'rows':'Dataset rows','median_seconds':'Seconds (median)'})
    figure.write_html(output/'comparison.html',include_plotlyjs=True)
    lines=['# Pandas versus local PySpark — exploratory evaluation','',f'Spark session startup: {metadata["spark_session_start_seconds"]:.3f} seconds (excluded from processing medians).','',
           '| Rows | CSV MiB | Pandas median (s) | Spark median (s) | Spark / Pandas |','|---:|---:|---:|---:|---:|']
    for data in datasets:
        n=data['rows'];p=next(s['median_seconds'] for s in summary if s['rows']==n and s['engine']=='Pandas');s=next(s['median_seconds'] for s in summary if s['rows']==n and s['engine']=='PySpark')
        lines.append(f'| {n:,} | {data["bytes"]/1024**2:.2f} | {p:.4f} | {s:.4f} | {s/p:.2f} |')
    lines+=['','A ratio above 1 means Spark took longer. All timed results matched the reference counts and aggregates within the documented floating-point tolerance.','',
            'Three-column deterministic synthetic data, 10 groups, periodic missing amounts and duplicate records. Explicit schemas avoid differences in type inference. Spark local[2] uses two worker threads; Pandas uses its standard implementation. These are not equivalent resource configurations or cluster-scale tests.','',
            '## Interpretation limits','',*['- '+s for s in metadata['limits']],'',
            'Raw timings, variation and warm-up times are saved beside this report. Spark startup measures session creation only; first-job initialization is captured in the first warm-up. Re-run on an idle Mac with the same versions for stronger evaluation evidence.']
    (output/'results.md').write_text('\n'.join(lines)+'\n')
    print(f'Results saved to {output.resolve()}')


if __name__=='__main__':main()
