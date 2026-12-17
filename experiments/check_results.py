"""Check saved paired outcomes without starting Spark or installing either comparator."""
import csv
import hashlib
import json
from collections import defaultdict
from statistics import mean
from cases import ROOT, inputs, literal

out = ROOT/'reports/comparison'
def read(name):
    with (out/name).open() as f:
        return list(csv.DictReader(f))

summary = json.loads((out/'summary.json').read_text())
assert hashlib.sha256((ROOT/'experiments/plan.md').read_bytes()).hexdigest()==summary['plan_sha256']
profiles = read('profiles.csv')
data = dict(inputs())
assert len(profiles)==len(data)==15
for p in profiles:
    source = data[p['case']]
    assert hashlib.sha256(source).hexdigest()==p['sha256']
    assert [int(p['literal_'+k]) for k in ('rows','cols','missing','duplicates')]==literal(source)
choices = read('candidates.csv')
tasks = read('tasks.csv')
assert (len(choices),len(tasks))==(68,119)
pool = {(r['case'],r['family'],r['fields']):r for r in choices}
assert len(pool)==len(choices)
scores = defaultdict(dict)
for t in tasks:
    key = t['case'],t['family']
    c = pool[(*key,t['selected'])]
    assert (c['usable'],c['rows'])==(t['usable'],t['rows'])
    assert float(t['share'])==int(t['usable'])/int(t['rows'])
    assert key not in scores[t['method']]
    scores[t['method']][key] = float(t['share'])
print('Post-hoc sensitivity. Each column is a mean fraction of usable rows.')
print('method,all_tasks,without_coverage_file,equal_weight_per_file')
for method,values in scores.items():
    assert len(values)==17 and values.keys()==scores['ranked'].keys()
    assert mean(values.values())==summary[method+'_results']['mean']
    by_file = defaultdict(list)
    for (name,family),v in values.items():
        by_file[name].append(v)
    assert len(by_file)==7
    reduced = [v for (name,_),v in values.items() if name!='coverage']
    assert len(reduced)==13
    print(method,mean(values.values()),mean(reduced),mean(map(mean,by_file.values())),sep=',')
