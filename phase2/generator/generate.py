"""Generate synthetic purchases based on real observed railway offers."""
import argparse
import secrets
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--count', type=int, default=100)
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parents[1] / 'data' / 'processed' / 'synthetic.sql')
    args = parser.parse_args()
    if not 1 <= args.count <= 100000:
        parser.error('--count must be between 1 and 100000')
    token = secrets.token_hex(8)
    sql = f"""BEGIN;
CREATE TEMP TABLE synthetic_source ON COMMIT DROP AS
SELECT row_number() OVER (ORDER BY mod(offer.id::bigint * 7919, 1000003), offer.id) AS source_number,
       offer.id AS offer_id, segment.company_id, segment.origin, segment.destination,
       segment.dep, segment.arr, observation.filename, observation.row_no,
       observation.cost_rial,
       CASE WHEN detail.attributes->>'compartmentCapacity' = '4' THEN 'FOUR_BERTH'
            WHEN detail.attributes->>'compartmentCapacity' = '6' THEN 'SIX_BERTH'
            ELSE 'SALOON' END AS train_type
FROM rail_real.offer offer
JOIN rail_real.segment segment ON segment.id = offer.segment_id
JOIN LATERAL (
    SELECT filename, row_no, cost_rial FROM rail_real.observation
    WHERE offer_id = offer.id AND cost_rial > 0
    ORDER BY filename, row_no LIMIT 1
) observation ON true
LEFT JOIN rail_real.observation_detail detail
    ON (detail.filename, detail.row_no) = (observation.filename, observation.row_no);
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM synthetic_source) THEN
        RAISE EXCEPTION 'No real offers with positive observed prices';
    END IF;
END $$;
CREATE TEMP TABLE synthetic_batch ON COMMIT DROP AS
SELECT series.n, source.* FROM generate_series(1, {args.count}) series(n)
JOIN synthetic_source source
    ON source.source_number = ((series.n - 1) % (SELECT count(*) FROM synthetic_source)) + 1;
INSERT INTO city (city_name, province_name)
SELECT 'SYNTH-{token}-' || location.code, 'Synthetic / unknown'
FROM rail_real.location location
WHERE location.code IN (SELECT origin FROM synthetic_batch UNION SELECT destination FROM synthetic_batch);
INSERT INTO station (city_id, station_name, station_code)
SELECT city.city_id, location.name, city.city_name
FROM rail_real.location location
JOIN city ON city.city_name = 'SYNTH-{token}-' || location.code;
INSERT INTO train (company_id, train_number, train_name, train_type, has_catering)
SELECT company_id, 'SYNTH-{token}-' || n, 'Synthetic train', train_type, false
FROM synthetic_batch;
INSERT INTO train_coach (train_id, coach_number, seat_capacity)
SELECT train_id, 1, 1 FROM train WHERE train_number LIKE 'SYNTH-{token}-%';
INSERT INTO seat (coach_id, train_id, seat_number)
SELECT coach_id, train_id, 1 FROM train_coach WHERE train_id IN
  (SELECT train_id FROM train WHERE train_number LIKE 'SYNTH-{token}-%');
INSERT INTO trip (train_id, origin_station_id, destination_station_id, departure_datetime, arrival_datetime, base_adult_price, catering_fee, compartment_gender_type)
SELECT t.train_id, origin.station_id, destination.station_id,
       source.dep AT TIME ZONE 'Asia/Tehran', source.arr AT TIME ZONE 'Asia/Tehran',
       source.cost_rial, 0, 'MIXED'
FROM synthetic_batch source
JOIN train t ON t.train_number = 'SYNTH-{token}-' || source.n
JOIN station origin ON origin.station_code = 'SYNTH-{token}-' || source.origin
JOIN station destination ON destination.station_code = 'SYNTH-{token}-' || source.destination;
INSERT INTO \"User\" (mobile_number, email, first_name, last_name)
SELECT 'SYNTH-{token}-' || n, 'synth-{token}-' || n || '@example.invalid', 'Synthetic', 'User'
FROM generate_series(1, {args.count}) n;
INSERT INTO passenger (user_id, first_name, last_name, nationality_type, national_code, birth_date, gender)
SELECT user_id, 'Synthetic', 'Passenger', 'IRANIAN', '0000000000', DATE '1990-01-01', 'UNSPECIFIED'
FROM \"User\" WHERE mobile_number LIKE 'SYNTH-{token}-%';
INSERT INTO booking_order (user_id, trip_id, order_code, total_amount, order_status)
SELECT u.user_id, tr.trip_id, u.mobile_number, source.cost_rial, 'CONFIRMED'
FROM synthetic_batch source
JOIN \"User\" u ON u.mobile_number = 'SYNTH-{token}-' || source.n
JOIN train t ON t.train_number = u.mobile_number JOIN trip tr ON tr.train_id = t.train_id;
INSERT INTO ticket (order_id, trip_id, train_id, passenger_id, seat_id, ticket_number, ticket_type, has_catering, final_price)
SELECT bo.order_id, tr.trip_id, tr.train_id, p.passenger_id, s.seat_id, bo.order_code,
       'ADULT', false, bo.total_amount
FROM booking_order bo JOIN trip tr ON tr.trip_id = bo.trip_id
JOIN passenger p ON p.user_id = bo.user_id JOIN seat s ON s.train_id = tr.train_id
WHERE bo.order_code LIKE 'SYNTH-{token}-%';
INSERT INTO payment_transaction (order_id, transaction_type, payment_method, amount, tracking_ref)
SELECT order_id, 'PAYMENT', 'GATEWAY', total_amount, order_code
FROM booking_order WHERE order_code LIKE 'SYNTH-{token}-%';
INSERT INTO rail_synthetic.order_source (order_id, filename, row_no)
SELECT bo.order_id, source.filename, source.row_no FROM synthetic_batch source
JOIN booking_order bo ON bo.order_code = 'SYNTH-{token}-' || source.n;
COMMIT;
"""
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(sql, encoding='utf-8')
    print(f'Created {args.output}; synthetic batch SYNTH-{token}; orders: {args.count}')


if __name__ == '__main__':
    main()
