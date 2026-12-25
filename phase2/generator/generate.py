"""Generate a scalable synthetic dataset from real railway observations."""
import argparse
import secrets
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--orders', type=int, default=600000)
    parser.add_argument('--users', type=int)
    parser.add_argument('--trains', type=int, default=100)
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parents[1] / 'data' / 'processed' / 'synthetic.sql')
    args = parser.parse_args()
    if args.users is None:
        args.users = min(args.orders, 100000)
    if not 1 <= args.orders <= 2000000:
        parser.error('--orders must be between 1 and 2000000')
    if not 1 <= args.users <= args.orders:
        parser.error('--users must be between 1 and --orders')
    if not 1 <= args.trains <= 10000:
        parser.error('--trains must be between 1 and 10000')
    token = secrets.token_hex(8)
    trip_count = (args.orders + 79) // 80
    args.trains = min(args.trains, trip_count)
    sql = f"""BEGIN;
SET LOCAL TIME ZONE 'Asia/Tehran';
CREATE TEMP TABLE bulk_source ON COMMIT DROP AS
SELECT row_number() OVER (ORDER BY mod(offer.id::bigint * 7919, 1000003), offer.id) AS idx,
       segment.company_id, segment.origin, segment.destination,
       segment.arr - segment.dep AS duration, observation.cost_rial,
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
    ON (detail.filename,detail.row_no) = (observation.filename,observation.row_no);
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM bulk_source) THEN
        RAISE EXCEPTION 'No real offers with positive observed prices';
    END IF;
END $$;
CREATE TEMP TABLE bulk_train_plan ON COMMIT DROP AS
SELECT series.n, source.* FROM generate_series(1,{args.trains}) series(n)
JOIN bulk_source source ON source.idx = ((series.n - 1) % (SELECT count(*) FROM bulk_source)) + 1;
INSERT INTO public.city (city_name,province_name)
SELECT 'SYNTH-{token}-' || location.code,'Synthetic / unknown'
FROM rail_real.location location
WHERE location.code IN (SELECT origin FROM bulk_train_plan UNION SELECT destination FROM bulk_train_plan
                        UNION SELECT code FROM (SELECT code FROM rail_real.location ORDER BY priority DESC,code LIMIT 3) hubs);
INSERT INTO public.station (city_id,station_name,station_code)
SELECT city.city_id,location.name,city.city_name FROM rail_real.location location
JOIN public.city city ON city.city_name = 'SYNTH-{token}-' || location.code;
INSERT INTO public.train (company_id,train_number,train_name,train_type,has_catering)
SELECT company_id,'SYNTH-{token}-TRAIN-' || n,'Synthetic train',train_type,false FROM bulk_train_plan;
INSERT INTO public.train_coach (train_id,coach_number,seat_capacity)
SELECT train_id,1,80 FROM public.train WHERE train_number LIKE 'SYNTH-{token}-TRAIN-%';
INSERT INTO public.seat (coach_id,train_id,seat_number,compartment_number)
SELECT coach.coach_id,coach.train_id,series.n,
       CASE WHEN train.train_type = 'FOUR_BERTH' THEN 1 + (series.n - 1) / 4
            WHEN train.train_type = 'SIX_BERTH' THEN 1 + (series.n - 1) / 6
            ELSE NULL END
FROM public.train_coach coach
JOIN public.train train ON train.train_id=coach.train_id
CROSS JOIN generate_series(1,80) series(n)
WHERE train.train_number LIKE 'SYNTH-{token}-TRAIN-%';
CREATE TEMP TABLE bulk_seat ON COMMIT DROP AS
SELECT seat.train_id,seat.seat_number,seat.seat_id FROM public.seat seat
JOIN public.train train USING(train_id) WHERE train.train_number LIKE 'SYNTH-{token}-TRAIN-%';
CREATE UNIQUE INDEX ON bulk_seat(train_id,seat_number);
CREATE TEMP TABLE bulk_trip_plan ON COMMIT DROP AS
SELECT series.n, train.train_id, origin.station_id AS origin_id,
       destination.station_id AS destination_id, plan.duration, plan.cost_rial,
       CURRENT_DATE + INTERVAL '30 days' + ((series.n - 1) / {args.trains}) * (plan.duration + INTERVAL '6 hours')
         + ((series.n - 1) % {args.trains}) * INTERVAL '5 minutes' AS dep
FROM generate_series(1,{trip_count}) series(n)
JOIN bulk_train_plan plan ON plan.n = ((series.n - 1) % {args.trains}) + 1
JOIN public.train train ON train.train_number = 'SYNTH-{token}-TRAIN-' || plan.n
JOIN public.station origin ON origin.station_code = 'SYNTH-{token}-' || plan.origin
JOIN public.station destination ON destination.station_code = 'SYNTH-{token}-' || plan.destination;
INSERT INTO public.trip (train_id,origin_station_id,destination_station_id,departure_datetime,arrival_datetime,base_adult_price,catering_fee,compartment_gender_type)
SELECT train_id,origin_id,destination_id,dep,dep + duration,cost_rial,0,'MIXED' FROM bulk_trip_plan;
CREATE TEMP TABLE bulk_trip ON COMMIT DROP AS
SELECT plan.n,trip.trip_id,trip.train_id,plan.cost_rial
FROM bulk_trip_plan plan JOIN public.trip trip ON trip.train_id=plan.train_id AND trip.departure_datetime=plan.dep;
CREATE UNIQUE INDEX ON bulk_trip(n);
INSERT INTO public.cancellation_policy
    (company_id,min_hours_before,max_hours_before,penalty_percentage,online_refund_allowed)
SELECT company.company_id,rule.lo,rule.hi,rule.rate,true
FROM public.railway_company company
CROSS JOIN (VALUES (0,6,50),(6,24,25),(24,1000000,10)) rule(lo,hi,rate)
WHERE EXISTS (SELECT FROM rail_real.service service WHERE service.company_id=company.company_id)
  AND NOT EXISTS (SELECT FROM public.cancellation_policy existing WHERE existing.company_id=company.company_id);
INSERT INTO public.trip_stop (trip_id,station_id,stop_sequence,arrival_time,departure_time)
SELECT trip_id,hub.station_id,1,dep + duration / 2,dep + duration / 2 + INTERVAL '5 minutes'
FROM bulk_trip_plan plan JOIN bulk_trip USING(n,train_id)
JOIN LATERAL (
    SELECT station_id FROM public.station
    WHERE station_code LIKE 'SYNTH-{token}-%' AND station_id NOT IN (plan.origin_id,plan.destination_id)
    ORDER BY station_code LIMIT 1
) hub ON true
WHERE n % 3 = 1 AND duration > INTERVAL '15 minutes';
INSERT INTO public."User" (mobile_number,email,first_name,last_name)
SELECT 'SYNTH-{token}-USER-' || n,'synth-{token}-' || n || '@example.invalid','Synthetic','User'
FROM generate_series(1,{args.users}) series(n);
INSERT INTO public.passenger (user_id,first_name,last_name,nationality_type,national_code,birth_date,gender)
SELECT user_id,'Synthetic','Passenger','IRANIAN',lpad(((user_id::bigint % 10000000000))::text,10,'0'),
       CASE WHEN user_id % 10 = 0 THEN CURRENT_DATE - (5 * 365 + user_id % 730)
            ELSE DATE '1950-01-01' + (user_id % 15000) END,
       CASE WHEN user_id % 2 = 0 THEN 'MALE' ELSE 'FEMALE' END
FROM public."User" WHERE mobile_number LIKE 'SYNTH-{token}-USER-%';
CREATE TEMP TABLE bulk_user ON COMMIT DROP AS
SELECT series.n,usr.user_id,passenger.passenger_id,
       CASE WHEN passenger.birth_date > CURRENT_DATE - INTERVAL '12 years' THEN 'CHILD' ELSE 'ADULT' END AS kind
FROM generate_series(1,{args.users}) series(n)
JOIN public."User" usr ON usr.mobile_number='SYNTH-{token}-USER-' || series.n
JOIN public.passenger passenger ON passenger.user_id=usr.user_id;
CREATE UNIQUE INDEX ON bulk_user(n);
ANALYZE bulk_trip;
ANALYZE bulk_user;
ANALYZE bulk_seat;
INSERT INTO public.booking_order (user_id,trip_id,order_code,total_amount,order_status)
SELECT usr.user_id,trip.trip_id,'SYNTH-{token}-ORDER-' || series.n,
       CASE WHEN usr.kind='CHILD' THEN round(trip.cost_rial * 0.5) ELSE trip.cost_rial END,
       CASE WHEN series.n % 25 = 0 THEN 'CANCELLED' ELSE 'CONFIRMED' END
FROM generate_series(1,{args.orders}) series(n)
JOIN bulk_user usr ON usr.n=((series.n - 1) % {args.users}) + 1
JOIN bulk_trip trip ON trip.n=((series.n - 1) / 80) + 1;
INSERT INTO public.ticket (order_id,trip_id,train_id,passenger_id,seat_id,ticket_number,ticket_type,has_catering,final_price,ticket_status)
SELECT booking.order_id,trip.trip_id,trip.train_id,usr.passenger_id,seat.seat_id,
       'SYNTH-{token}-TICKET-' || series.n,usr.kind,false,booking.total_amount,
       CASE WHEN booking.order_status='CANCELLED' THEN 'REFUNDED' ELSE 'ISSUED' END
FROM generate_series(1,{args.orders}) series(n)
JOIN public.booking_order booking ON booking.order_code='SYNTH-{token}-ORDER-' || series.n
JOIN bulk_user usr ON usr.n=((series.n - 1) % {args.users}) + 1
JOIN bulk_trip trip ON trip.n=((series.n - 1) / 80) + 1
JOIN bulk_seat seat ON seat.train_id=trip.train_id AND seat.seat_number=((series.n - 1) % 80) + 1;
INSERT INTO public.payment_transaction (order_id,transaction_type,payment_method,amount,tracking_ref)
SELECT order_id,'PAYMENT',CASE WHEN order_id % 4 = 0 THEN 'WALLET' ELSE 'GATEWAY' END,total_amount,order_code
FROM public.booking_order WHERE order_code LIKE 'SYNTH-{token}-ORDER-%';
INSERT INTO public.payment_transaction
    (order_id,ticket_id,transaction_type,payment_method,amount,penalty_amount,tracking_ref,transaction_time)
SELECT booking.order_id,ticket.ticket_id,'REFUND','WALLET',
       ticket.final_price - round(ticket.final_price * policy.penalty_percentage / 100,2),
       round(ticket.final_price * policy.penalty_percentage / 100,2),
       booking.order_code || '-REFUND', trip.departure_datetime - INTERVAL '12 hours'
FROM public.booking_order booking
JOIN public.ticket ticket USING(order_id,trip_id)
JOIN public.trip trip USING(trip_id,train_id)
JOIN public.train train USING(train_id)
JOIN public.cancellation_policy policy ON policy.company_id=train.company_id
    AND policy.min_hours_before <= 12 AND policy.max_hours_before > 12
WHERE booking.order_code LIKE 'SYNTH-{token}-ORDER-%' AND ticket.ticket_status='REFUNDED';
DO $$ BEGIN
    IF (SELECT count(*) FROM public.payment_transaction WHERE tracking_ref LIKE 'SYNTH-{token}-ORDER-%')
       <> {args.orders + args.orders // 25} THEN
        RAISE EXCEPTION 'Unexpected payment or refund count; check policy coverage';
    END IF;
END $$;
COMMIT;
"""
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(sql, encoding='utf-8')
    print(f'Created {args.output}; batch SYNTH-{token}; orders: {args.orders}; users: {args.users}; trains: {args.trains}; trips: {trip_count}')


if __name__ == '__main__':
    main()
