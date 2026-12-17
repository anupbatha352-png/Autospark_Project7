from pathlib import Path
import csv
import io

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / 'experiments' / 'data'

def inputs():
    for path in sorted((ROOT/'reports/evaluation-kit/datasets').glob('0[1-8]-*.csv')):
        yield path.stem, path.read_bytes()
    for name in ('sales', 'outliers', 'coverage', 'paired', 'tokens', 'penguins'):
        directory = ROOT/'data/sample' if name in {'sales','outliers'} else HERE
        yield name, (directory/f'{name}.csv').read_bytes()
    text = io.StringIO()
    csv.writer(text).writerows(['' if x == 'NA' else x for x in row]
                               for row in csv.reader((HERE/'penguins.csv').read_text().splitlines()))
    yield 'penguins-normalised', text.getvalue().encode()

def literal(data):
    rows = list(csv.reader(io.StringIO(data.decode('utf-8-sig'))))
    return [len(rows)-1, len(rows[0]), sum(not x.strip() for r in rows[1:] for x in r),
            len(rows)-1-len(set(map(tuple, rows[1:])))]
