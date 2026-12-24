"""Offline staging for completed one-way searches. IDs are local to this export."""
import csv
import json
import sys
from contextlib import ExitStack
from pathlib import Path

TRIP = 'originCode destinationCode companyName trainNumber departureDateTime arrivalDateTime'.split()
WAGON = 'wagonType wagonClass rationCode'.split()
SCHEMA = {
    'companies': ['companyName'], 'locations': ['code', 'sourceId', 'name'],
    'trains': ['companyName', 'trainNumber'], 'wagons': ['wagonType', 'wagonName'],
    'trips': ['trip_id', *TRIP], 'offers': ['offer_id', 'trip_id', *WAGON],
    'observations': 'file row offer_id proposalId seat cost_rial full_price_rial'.split(),
    'issues': ['file', 'row', 'reason']
}


def main(data):
    files = sorted((data / 'raw').glob('*.json'))
    if not files:
        sys.exit('No JSON files found in data/raw')
    out = data / 'processed' / 'searches'
    out.mkdir(parents=True, exist_ok=True)
    ids = {name: {} for name in SCHEMA}
    raw = valid = complete = 0
    with ExitStack() as stack:
        writers = {}
        for name, header in SCHEMA.items():
            f = stack.enter_context((out / (name + '.csv')).open('w', encoding='utf-8-sig', newline=''))
            writers[name] = csv.writer(f)
            writers[name].writerow(header)

        def register(name, key, numbered=False):
            index = ids[name]
            if key not in index:
                index[key] = len(index) + 1
                writers[name].writerow((index[key], *key) if numbered else key)
            return index[key]

        for path in files:
            issue = writers['issues'].writerow
            try:
                body = json.loads(path.read_text(encoding='utf-8-sig'))
            except (OSError, ValueError):
                issue([path.name, '', 'unreadable JSON'])
                continue
            result = body.get('result') if isinstance(body, dict) else None
            if not isinstance(result, dict) or result.get('isCompleted') is not True or not isinstance(result.get('departing'), list):
                issue([path.name, '', 'not a complete search'])
                continue
            complete += 1
            for n, row in enumerate(result['departing'], 1):
                raw += 1
                if not isinstance(row, dict):
                    issue([path.name, n, 'not an object'])
                    continue
                row['originCode'] = row.get('originCode') or row.get('orginCode')
                missing = [k for k in TRIP + WAGON if type(row.get(k)) not in (str, int) or not str(row[k]).strip()]
                if missing:
                    issue([path.name, n, 'invalid key: ' + ', '.join(missing)])
                    continue
                row['companyName'] = row['companyName'].strip()
                trip = tuple(row[k] for k in TRIP)
                tid = register('trips', trip, True)
                oid = register('offers', (tid, *(row[k] for k in WAGON)), True)
                register('companies', (row['companyName'],))
                register('trains', (row['companyName'], row['trainNumber']))
                for table, fields in [('locations', ('originCode', 'from', 'originName')), ('locations', ('destinationCode', 'to', 'destinationName')), ('wagons', ('wagonType', 'wagonName'))]:
                    values = tuple(row.get(k) for k in fields)
                    if all(type(v) in (str, int) and str(v).strip() for v in values):
                        register(table, values)
                    else:
                        issue([path.name, n, 'incomplete metadata: ' + table])
                writers['observations'].writerow([path.name, n, oid, row.get('proposalId'), row.get('seat'), row.get('cost'), row.get('fullPrice')])
                valid += 1
    print('Complete searches:', complete, '| Raw offers:', raw, '| Excluded:', raw - valid)
    print('Observations:', valid, '| Repeated keys:', valid - len(ids['offers']))
    for name in ('companies', 'locations', 'trains', 'wagons', 'trips', 'offers'):
        print(name, len(ids[name]))
    print('Output:', out)


if __name__ == '__main__':
    main(Path(__file__).resolve().parents[1] / 'data')
