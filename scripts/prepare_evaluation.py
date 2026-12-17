"""Create synthetic review materials; no participant results are fabricated."""
import csv
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path


def prepare(output=Path('reports/evaluation-kit')):
    output.mkdir(parents=True,exist_ok=False)
    datasets=output/'datasets';datasets.mkdir()
    cases=[
        ('01-service', 'Synthetic service requests. IDs identify requests; channel groups the contact method; resolution_days measures time to resolve a request.',
         ['request_id','created_at','channel','resolution_days','compensation_amount'],
         [[f'R{i:03}',str(date(2026,1,1)+timedelta(days=i//3)),['Email','Phone','Web'][i%3],(i%7)+1,'' if i%5==0 else (i%9)*2.5] for i in range(30)]),
        ('02-sensors', 'Synthetic paired temperature and pressure readings. These are measurements, not identifiers.',
         ['temperature','pressure'],[[10+i/2,100+i*1.3+(i%3)] for i in range(40)]),
        ('03-categories', 'Synthetic contact preferences, with no numerical measure. Each row records one response.',
         ['channel','region'],[[['Email','Phone','Web'][i%3],['North','South'][i%2]] for i in range(24)]),
        ('04-identifiers', 'Synthetic unique record identifiers and unique free-text notes. Neither column is a measured quantity.',
         ['customer_id','notes'],[[i,f'Unique synthetic note {i}'] for i in range(30)]),
        ('05-constants', 'Synthetic records whose values do not vary. Repeated records are intentional.',
         ['status','value'],[['Fixed',7] for _ in range(12)]),
        ('06-many-categories', 'Synthetic revenue measures for 25 distinct branches. Assess readability and whether filtering would be needed.',
         ['branch','revenue'],[[f'Branch {i%25:02}',10+(i*3)%89] for i in range(75)]),
        ('07-mixed-values', 'Synthetic amounts containing a textual error and dates written in ambiguous/non-uniform formats. Assess what can safely be inferred.',
         ['date_text','amount'],[['01/02/2026','10'],['02/03/2026','error'],['unknown','20'],['04/05/2026','']]),
        ('08-usability', 'Small synthetic dataset for the usability tasks. Missing values and a duplicate record are deliberate.',
         ['record_id','date','category','amount'],
         [['R1','2026-01-01','Books',10],['R2','2026-01-02','Games',20],['R3','2026-01-03','Books',30],
          ['R4','2026-01-04','Games',''],['R5','2026-01-05','Books',50],['R6','2026-01-06','Games',60],
          ['R7','2026-01-07','Books',70],['R8','2026-01-08','Games',''],['R9','2026-01-09','Books',90],
          ['R10','2026-01-10','Games',100],['R11','2026-01-11','Books',110],['R3','2026-01-03','Books',30]])
    ]
    manifest=[]
    for code,description,header,rows in cases:
        path=datasets/f'{code}.csv'
        with path.open('w',encoding='utf-8',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(header);writer.writerows(rows)
        manifest.append(dict(case=code,file=str(path.relative_to(output)),description=description,rows=len(rows),columns=len(header),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),provenance='Generated synthetic data; no real people or records'))
    malformed=datasets/'09-malformed.csv';malformed.write_text('category,amount\nBooks,10,unexpected\n',encoding='utf-8')
    manifest.append(dict(case='09-malformed',file=str(malformed.relative_to(output)),description='Deliberately malformed synthetic CSV for error recovery only; do not score chart recommendations.',sha256=hashlib.sha256(malformed.read_bytes()).hexdigest(),provenance='Generated synthetic invalid input'))
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2))
    worksheet=['# Recommendation review worksheet','',
               'Reviewer code: ______    Date: ______    App version/commit: ______','',
               'Status: NOT CONDUCTED. Blank fields are not results. These datasets were prepared by the project developer; independent review has not occurred.','',
               'Use cases 01–07. Complete Phase A before opening app recommendations. Ask a second reviewer where feasible and preserve disagreements rather than silently changing expected outcomes.','',
               '## Phase A — before viewing suggestions','',
               'Inspect each CSV and its description. Record acceptable chart types, exact columns, aggregation (count/mean/distribution), reasons and unsuitable comparisons. Define the acceptable set consistently; an empty acceptable set is valid. Record whether the set is intended to be exhaustive. Do not define expected answers by copying the application output.','',
               '| Case | Acceptable chart/columns/aggregation | Why suitable | Unsuitable choices | Exhaustive set? |',
               '|---|---|---|---|---|']
    worksheet += [f'| {m["case"]} | PENDING | PENDING | PENDING | PENDING |' for m in manifest[:7]]
    worksheet += ['', 'Save a dated copy of Phase A before continuing. Record SHA-256 hashes from manifest.json to identify the exact files.', '',
                  '## Phase B — app suggestions', '',
                  'Upload each original CSV; do not apply cleaning for the primary comparison. Profile it, generate recommendations, and record each suggestion. Inspect the explanation and actual chart/limits. Record acceptable, unacceptable or uncertain, with a reason. Count unique chart/column/aggregation combinations; document whether reversed scatter axes are treated as equivalent.', '',
                  '| Case | Suggested chart/columns/aggregation | Verdict | Explanation clear? | Reason / limitation |',
                  '|---|---|---|---|---|', '| PENDING | PENDING | PENDING | PENDING | PENDING |', '',
                  '## Phase C — summary', '',
                  'Reviewed suggestions: PENDING. Accepted: PENDING. Rejected: PENDING. Uncertain: PENDING. Datasets with at least one accepted suggestion: PENDING.', '',
                  'Report accepted/reviewed suggestion precision only after real review; state treatment of uncertain judgments. Report per-case results as well as aggregate counts. Compute recall only if Phase A specified a consistent, exhaustive acceptable set before suggestions were seen. No-suggestion cases have undefined suggestion precision; record them explicitly. Discuss semantic mistakes, missed pairs, rule limits and reviewer disagreements.', '',
                  'Developer-completed labels must be reported as developer review, not independent validation. These are small synthetic cases, not proof of general recommendation accuracy.']
    (output/'recommendation-review.md').write_text('\n'.join(worksheet)+'\n')
    print(f'Evaluation kit created: {output.resolve()}')


if __name__=='__main__':prepare()
