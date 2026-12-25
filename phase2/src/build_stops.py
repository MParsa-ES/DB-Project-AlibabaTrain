"""Generate SQL for stops matched to the current extraction snapshot."""
import csv
from pathlib import Path


DATA = Path(__file__).resolve().parents[1] / 'data'


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as source:
        return list(csv.DictReader(source))


def quote(value):
    return "'" + value.replace("'", "''") + "'"


def main():
    trips = {row['trip_id']: row for row in rows(DATA / 'processed' / 'searches' / 'trips.csv')}
    stops = rows(DATA / 'processed' / 'matched_stops.csv')
    if not stops:
        raise ValueError('No matched stops')
    statements = [
        'BEGIN;',
        'SET LOCAL standard_conforming_strings=on;',
        'CREATE TABLE rail_real.segment_stop (segment_id integer NOT NULL REFERENCES rail_real.segment(id), sequence integer NOT NULL CHECK (sequence > 0), location_code text NOT NULL REFERENCES rail_real.location(code), scheduled_local timestamp NOT NULL, is_intermediate boolean NOT NULL, PRIMARY KEY (segment_id,sequence));',
    ]
    seen = set()
    for stop in stops:
        trip_id = int(stop['full_trip_id'])
        sequence = int(stop['sequence'])
        key = (trip_id, sequence)
        if key in seen or sequence < 1 or stop['is_intermediate'] not in ('True', 'False'):
            raise ValueError('Invalid stop')
        seen.add(key)
        trip = trips[str(trip_id)]
        conditions = [
            f"s.id={trip_id}", f"s.origin={quote(trip['originCode'])}",
            f"s.destination={quote(trip['destinationCode'])}",
            f"s.number={quote(trip['trainNumber'])}",
            f"s.dep={quote(trip['departureDateTime'])}::timestamp",
            f"s.arr={quote(trip['arrivalDateTime'])}::timestamp",
            f"c.company_name={quote(trip['companyName'])}",
        ]
        values = ','.join((str(trip_id), str(sequence), quote(stop['location_code']),
                           quote(stop['scheduled_local']), stop['is_intermediate'].upper()))
        statements.append('INSERT INTO rail_real.segment_stop SELECT ' + values +
                          ' FROM rail_real.segment s JOIN public.railway_company c USING(company_id) WHERE ' +
                          ' AND '.join(conditions) + ';')
    statements.append(f"DO $$ BEGIN IF (SELECT count(*) FROM rail_real.segment_stop) <> {len(stops)} THEN RAISE EXCEPTION 'Stop and segment snapshots do not match'; END IF; END $$;")
    statements.append('COMMIT;')
    output = DATA / 'processed' / 'matched_stops.sql'
    output.write_text('\n'.join(statements) + '\n', encoding='utf-8')
    print(f'Trips: {len({trip for trip, _ in seen})}; stops: {len(stops)}')
    print(f'Output: {output}')


if __name__ == '__main__':
    main()
