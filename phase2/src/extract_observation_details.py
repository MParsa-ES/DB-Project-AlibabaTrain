"""Extract observed public attributes without treating snapshots as new offers."""
import csv
import json
from collections import Counter
from pathlib import Path


DATA = Path(__file__).resolve().parents[1] / 'data'
FIELDS = (
    'isCompartment', 'compartmentCapacity', 'hasAirCondition', 'hasMedia',
    'services', 'serviceType', 'hasDiscount', 'isSpecialOffer',
    'isFadakSpecialOffer', 'minPassengerCount', 'maxPassengerCount',
    'minLimitationMessage', 'maxLimitationMessage', 'hasFreeFood',
    'nonRefundable', 'isCharter', 'hasFoodOffer', 'isFamilyCoupe',
    'isTransitCar', 'availableType', 'exclusiveCompartmentMaxPassengerCount',
    'axleCode', 'discountBadge', 'badges', 'foodOfferTexts', 'specialOfferTexts',
)


def main():
    source_path = DATA / 'processed' / 'searches' / 'observations.csv'
    cache = {}
    seen = set()
    output_rows = []
    field_counts = Counter()
    with source_path.open(encoding='utf-8-sig', newline='') as source:
        for row in csv.DictReader(source):
            filename = row['file']
            if Path(filename).name != filename:
                raise ValueError('Invalid raw filename')
            row_no = int(row['row'])
            key = (filename, row_no)
            if row_no < 1 or key in seen:
                raise ValueError('Invalid or repeated observation')
            seen.add(key)
            if filename not in cache:
                path = DATA / 'raw' / filename
                cache[filename] = json.loads(path.read_text(encoding='utf-8-sig'))['result']['departing']
            entry = cache[filename][row_no - 1]
            for exported, original in (('proposalId', 'proposalId'), ('seat', 'seat'),
                                       ('cost_rial', 'cost'), ('full_price_rial', 'fullPrice')):
                if entry.get(original) is None or str(entry[original]) != row[exported]:
                    raise ValueError(f'Observation does not match raw response: {filename}, row {row_no}')
            details = {}
            for field in FIELDS:
                if field in entry:
                    details[field] = entry[field]
                    if entry[field] is not None:
                        field_counts[field] += 1
            output_rows.append({'filename': filename, 'row_no': row_no,
                                'offer_id': row['offer_id'], 'attributes': details})
    output = DATA / 'processed' / 'observation_details.jsonl'
    with output.open('w', encoding='utf-8', newline='\n') as target:
        for record in output_rows:
            target.write(json.dumps(record, ensure_ascii=False, separators=(',', ':')) + '\n')
    print(f'Observations checked: {len(output_rows)}')
    print(f'Observed attributes: {len(field_counts)}')
    for field in FIELDS:
        print(f'{field}: {field_counts[field]} non-null')
    print(f'Output: {output}')


if __name__ == '__main__':
    main()
