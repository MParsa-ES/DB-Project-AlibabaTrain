"""Build a PostgreSQL import for verified observation details and promotions."""
import json
import unicodedata
from pathlib import Path


DATA = Path(__file__).resolve().parents[1] / 'data' / 'processed'


def quote(value):
    return "'" + str(value).replace("'", "''") + "'"


def main():
    source = DATA / 'observation_details.jsonl'
    records = [json.loads(line) for line in source.read_text(encoding='utf-8').splitlines()]
    if not records:
        raise ValueError('No observation details')
    labels = set()
    associations = set()
    keys = set()
    statements = [
        'BEGIN;',
        'SET LOCAL standard_conforming_strings=on;',
        'CREATE TABLE rail_real.observation_detail (filename text NOT NULL, row_no integer NOT NULL, attributes jsonb NOT NULL, PRIMARY KEY (filename,row_no), FOREIGN KEY (filename,row_no) REFERENCES rail_real.observation(filename,row_no));',
        'CREATE TABLE rail_real.promotion (label text PRIMARY KEY);',
        'CREATE TABLE rail_real.observation_promotion (filename text NOT NULL, row_no integer NOT NULL, label text NOT NULL REFERENCES rail_real.promotion(label), PRIMARY KEY (filename,row_no,label), FOREIGN KEY (filename,row_no) REFERENCES rail_real.observation(filename,row_no));',
    ]
    for record in records:
        filename, row_no, attributes = record['filename'], int(record['row_no']), record['attributes']
        key = (filename, row_no)
        if key in keys or row_no < 1 or not isinstance(attributes, dict):
            raise ValueError('Invalid or duplicate observation')
        keys.add(key)
        values = (quote(filename), str(row_no), quote(json.dumps(attributes, ensure_ascii=False)))
        statements.append('INSERT INTO rail_real.observation_detail VALUES (' + ','.join(values) + '::jsonb);')
        for value in attributes.get('specialOfferTexts') or []:
            if not isinstance(value, str) or not value.strip():
                raise ValueError('Invalid promotion label')
            label = ' '.join(unicodedata.normalize('NFC', value).split())
            labels.add(label)
            associations.add((filename, row_no, label))
    for label in sorted(labels):
        statements.append('INSERT INTO rail_real.promotion VALUES (' + quote(label) + ');')
    for filename, row_no, label in sorted(associations):
        statements.append('INSERT INTO rail_real.observation_promotion VALUES (' + ','.join((quote(filename), str(row_no), quote(label))) + ');')
    statements.append('COMMIT;')
    output = DATA / 'observation_details.sql'
    output.write_text('\n'.join(statements) + '\n', encoding='utf-8')
    print(f'Observations: {len(records)}; labels: {len(labels)}; associations: {len(associations)}')
    print(f'Output: {output}')


if __name__ == '__main__':
    main()
