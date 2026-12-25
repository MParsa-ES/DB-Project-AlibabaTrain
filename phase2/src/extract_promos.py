"""Export promotion labels and their observation-level provenance offline."""
import csv
import json
import unicodedata
from pathlib import Path


DATA = Path(__file__).resolve().parents[1] / 'data'


def main():
    observations = DATA / 'processed' / 'searches' / 'observations.csv'
    raw_dir = DATA / 'raw'
    labels = set()
    links = set()
    cached = {}
    seen = set()
    with observations.open(encoding='utf-8-sig', newline='') as source:
        for row in csv.DictReader(source):
            filename = row['file']
            if Path(filename).name != filename:
                raise ValueError('Invalid raw filename')
            index = int(row['row']) - 1
            key = (filename, index)
            if index < 0 or key in seen:
                raise ValueError('Invalid or repeated observation')
            seen.add(key)
            if filename not in cached:
                cached[filename] = json.loads((raw_dir / filename).read_text(encoding='utf-8-sig'))['result']['departing']
            entry = cached[filename][index]
            if not row['proposalId'] or str(entry.get('proposalId')) != row['proposalId']:
                raise ValueError('Observation does not match the raw response')
            texts = entry.get('specialOfferTexts') or []
            if not isinstance(texts, list):
                raise ValueError('Unexpected promotion format')
            for value in texts:
                if not isinstance(value, str) or not value.strip():
                    raise ValueError('Invalid promotion label')
                label = ' '.join(unicodedata.normalize('NFC', value).split())
                labels.add(label)
                links.add((filename, index + 1, row['offer_id'], label))
    output = DATA / 'processed' / 'promotions'
    output.mkdir(parents=True, exist_ok=True)
    with (output / 'labels.csv').open('w', encoding='utf-8-sig', newline='') as target:
        writer = csv.writer(target)
        writer.writerow(['label'])
        writer.writerows((label,) for label in sorted(labels))
    with (output / 'observation_promotions.csv').open('w', encoding='utf-8-sig', newline='') as target:
        writer = csv.writer(target)
        writer.writerow(['filename', 'row_no', 'offer_id', 'label'])
        writer.writerows(sorted(links))
    offer_pairs = {(offer, label) for _, _, offer, label in links}
    print(f'Observations checked: {len(seen)}')
    print(f'Distinct labels: {len(labels)}')
    print(f'Observation-label associations: {len(links)}')
    print(f'Distinct offer-label associations: {len(offer_pairs)}')
    print(f'Output: {output}')


if __name__ == '__main__':
    main()
