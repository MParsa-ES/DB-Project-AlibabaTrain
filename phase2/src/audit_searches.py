import json
import sys
from pathlib import Path


def main(folder):
    trips, offers = set(), set()
    raw = invalid = complete = 0
    for path in sorted(folder.glob('*.json')):
        try:
            body = json.loads(path.read_text(encoding='utf-8-sig'))
        except (OSError, ValueError):
            print('Unreadable:', path.name)
            continue
        result = body.get('result') if isinstance(body, dict) else None
        if not isinstance(result, dict) or result.get('isCompleted') is not True or not isinstance(result.get('departing'), list):
            print('Skipped (not a complete search):', path.name)
            continue
        complete += 1
        rows = result['departing']
        raw += len(rows)
        for row in rows:
            if not isinstance(row, dict):
                invalid += 1
                continue
            origin = row.get('originCode') or row.get('orginCode')
            trip = (origin, row.get('destinationCode'), row.get('companyName'), row.get('trainNumber'), row.get('departureDateTime'), row.get('arrivalDateTime'))
            offer = trip + (row.get('wagonType'), row.get('wagonClass'), row.get('rationCode'))
            if any(type(v) not in (str, int) or not str(v).strip() for v in offer):
                invalid += 1
                continue
            trips.add(trip)
            offers.add(offer)
    print('Complete searches:', complete)
    print('Raw offers:', raw)
    print('Excluded (invalid key):', invalid)
    print('Candidate unique trips:', len(trips))
    print('Candidate unique offers:', len(offers))
    print('Repeated valid offers:', raw - invalid - len(offers))


if __name__ == '__main__':
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'data' / 'raw')
