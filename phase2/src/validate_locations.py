import csv
from pathlib import Path
from collections import Counter

DATA = Path(__file__).resolve().parents[1] / 'data'

def load(path, fields):
    with (DATA / path).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        missing = set(fields) - set(reader.fieldnames or [])
        if missing:
            raise SystemExit(f'{path}: missing columns {missing}')
        return [tuple((row[k] or '').strip() for k in fields) for row in reader]

ref = load('reference/train_locations.csv', ['domain_code','train_domain_code','name_fa','code'])
seen = load('processed/searches/locations.csv', ['code','sourceId','name'])
issues = load('processed/searches/issues.csv', ['reason'])
print('Reference rows:', len(ref), '| Observed locations:', len(seen), '| Extraction issues:', len(issues))
errors = not ref or not seen or bool(issues)
for i, field in enumerate(['domain_code','train_domain_code','name_fa','code']):
    counts = Counter(r[i] for r in ref)
    duplicates = [k for k, n in counts.items() if k and n > 1]
    print(field, '| blanks:', counts[''], '| repeated values:', duplicates)
    if counts[''] or (duplicates and i != 2):
        errors = True
for code, sid, name in seen:
    matches = [r for r in ref if r[:2] == (code, sid)]
    ok = len(matches) == 1 and matches[0][2] == name and all((code,sid,name))
    print(code, sid, 'OK' if ok else 'REVIEW')
    errors |= not ok
raise SystemExit(int(errors))
