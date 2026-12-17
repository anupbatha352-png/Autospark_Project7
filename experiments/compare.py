"""Paired comparisons for the fixed plan. Invoke from the repository root."""
import csv
import hashlib
import io
import json
import math
import subprocess
from statistics import mean
from cases import inputs, literal, ROOT
from autospark.cleaning import CleaningPlan
from autospark.profiling import profile_csv
from autospark.ranking import candidates, ranked, EXPLANATIONS, field_key
from autospark.recommendations import field_metadata, recommend, original_recommendations
from autospark.spark import create_session

OUT = ROOT/'reports/comparison'
METHODS = ('original','alphabetical','compass','coverage','half','double','ranked')


def store(name, records):
    with (OUT/name).open('w',newline='') as f:
        w = csv.DictWriter(f, fieldnames=records[0],lineterminator='\n')
        w.writeheader()
        w.writerows(records)


def fields(c):
    names = [s for s in (c['x'], c['y']) if s]
    return '|'.join(sorted(names, key=str.casefold) if c['kind']=='Scatter' else names)


def rows_for(data, meta):
    numbers = {f['name'] for f in meta if f['kind']=='numeric'}
    def clean(k,v):
        if not v.strip():
            return None
        if k not in numbers:
            return v
        return float(v) if math.isfinite(float(v)) else None
    return [{k:clean(k,v) for k,v in r.items()}
            for r in csv.DictReader(io.StringIO(data.decode('utf-8-sig')))]


def compass(rows, choices):
    return json.loads(subprocess.check_output(['node', str(ROOT/'experiments/compass.cjs')],
                      text=True,input=json.dumps(dict(rows=rows,charts=choices))))


def run(spark):
    ref = json.loads((OUT/'ydata.json').read_text())
    tasks, profiles, details, checks = [], [], [], {}
    for name,data in inputs():
        print(name,flush=True)
        p = profile_csv(spark,data)
        a = [p[k] for k in ('rows','column_count','missing_cells','duplicate_rows')]
        row = dict(case=name,sha256=hashlib.sha256(data).hexdigest())
        for label,values in [('literal',literal(data)),('spark',a),('ydata',ref['values'][name])]:
            for metric,v in zip(('rows','cols','missing','duplicates'),values):
                row[label+'_'+metric] = v
        profiles.append(row)
        if name in ('tokens','penguins'):
            continue
        meta = field_metadata(spark,data,p)
        rows = rows_for(data,meta)
        old = original_recommendations(spark,data)
        assert old == recommend(meta)
        if name.startswith('01-'):
            checks['focus'] = [fields(c) for c in ranked(meta,'Category mean','compensation_amount')]
            checks['old_means'] = [fields(c) for c in old if c['kind']=='Category mean']
        if name == 'coverage':
            plan = CleaningPlan(fill_columns=('visits',),fill_strategy='Mean')
            new = profile_csv(spark,data,plan)
            clean = field_metadata(spark,data,new,plan)
            checks['visits'] = [ranked(m,'Histogram','visits')[0]['score'] for m in (meta,clean)]
            checks['filled'] = new['fill_counts']
        for family in EXPLANATIONS:
            pool = sorted(candidates(meta,family),key=field_key)
            if len(pool)<2:
                continue
            ids = list(map(fields,pool))
            n = len(rows)
            counts = [sum(all(r[k] is not None for k in s.split('|')) for r in rows) for s in ids]
            scores = dict(alphabetical=list(range(0,-len(ids),-1)),compass=compass(rows,pool))
            for method,weight in [('coverage',0),('half',0.5),('double',2),('ranked',1)]:
                scores[method] = [v['score'] for v in sorted(candidates(meta,family,penalty_scale=weight),key=field_key)]
            for i,c in enumerate(pool):
                details.append(dict(case=name,family=family,fields=ids[i],usable=counts[i],rows=n,
                                    marginal=c['coverage'],category_cost=c['category_cost'],
                                    flag_cost=c['flag_cost'],fill_cost=c['fill_cost'],
                                    **{k:v[i] for k,v in scores.items()}))
            def first(seq):
                return next(fields(c) for c in seq if c['kind']==family)
            picked = ids.index(first(old))
            scores['original'] = [int(i==picked) for i in range(len(ids))]
            for method in METHODS:
                values = scores[method]
                tied = [i for i,v in enumerate(values) if v==max(values)]
                winner = tied[0]
                reverse = ''
                if method=='original':
                    reverse = first(recommend(meta[::-1]))
                if method=='ranked':
                    assert ids[winner]==fields(ranked(meta,family)[0])
                    reverse = fields(ranked(meta[::-1],family)[0])
                tasks.append(dict(case=name,family=family,choices=len(ids),method=method,
                                  selected=ids[winner],usable=counts[winner],rows=n,share=counts[winner]/n,
                                  ties=len(tied),tie_mean=mean(counts[i]/n for i in tied),reversed=reverse))
    store('profiles.csv',profiles)
    store('candidates.csv',details)
    store('tasks.csv',tasks)
    summary = dict(checks=checks, spark=spark.version, ydata=ref['ydata'], pandas=ref['pandas'],
                   compass='0.21.2',plan_sha256=hashlib.sha256((ROOT/'experiments/plan.md').read_bytes()).hexdigest())
    for engine in ('spark','ydata'):
        summary[engine+'_matches'] = {key:sum(r[engine+'_'+key]==r['literal_'+key] for r in profiles)
                                      for key in ('rows','cols','missing','duplicates')}
    results = [r for r in tasks if r['method']=='ranked']
    for method in METHODS:
        part = [r for r in tasks if r['method']==method]
        delta = [a['usable']-b['usable'] for a,b in zip(results,part)]
        summary[method+'_results'] = dict(tasks=len(part),mean=mean(r['share'] for r in part),
            tie_mean=mean(r['tie_mean'] for r in part),ties=sum(r['ties']>1 for r in part),
            changes=sum(r['selected']!=r['reversed'] for r in part) if part[0]['reversed'] else None,
            different=sum(a['selected']!=b['selected'] for a,b in zip(results,part)),
            ranked_wins=sum(d>0 for d in delta),equal=delta.count(0),ranked_losses=sum(d<0 for d in delta))
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')


if __name__ == '__main__':
    session = create_session()
    try:
        run(session)
    finally:
        session.stop()
