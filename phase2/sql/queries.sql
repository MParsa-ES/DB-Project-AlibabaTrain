\set ON_ERROR_STOP on
SET TIME ZONE 'Asia/Tehran';
\echo Q1_segments
SELECT count(*) AS segments, count(DISTINCT (origin, destination)) AS routes,
       min(dep) AS first_departure, max(dep) AS last_departure
FROM rail_real.segment;

\echo Q2_routes
SELECT origin, destination, segments, offers, observations
FROM rail_real.route_summary ORDER BY offers DESC, origin, destination;

\echo Q3_companies
SELECT c.company_name, count(*) AS segments
FROM rail_real.segment s JOIN public.railway_company c USING (company_id)
GROUP BY c.company_name ORDER BY segments DESC, c.company_name;

\echo Q4_wagons
SELECT w.code, w.name, count(*) AS offers
FROM rail_real.offer o JOIN rail_real.wagon_product w ON w.code = o.wagon_code
GROUP BY w.code, w.name ORDER BY offers DESC, w.code;

\echo Q5_observations
SELECT count(*) AS observations, count(DISTINCT offer_id) AS observed_offers,
       count(*) - count(DISTINCT offer_id) AS repeated_observations,
       min(available) AS min_available, max(available) AS max_available,
       min(cost_rial) AS min_cost_rial, max(cost_rial) AS max_cost_rial,
       count(*) FILTER (WHERE proposal_id IS NULL OR btrim(proposal_id) = '') AS missing_proposal_ids
FROM rail_real.observation;

-- Public-data equivalent of the search feature. Observations remain distinct;
-- their filename and row identify the captured response, not a timestamp.
\echo Q6_search
SELECT s.origin, s.destination, s.dep, s.arr, c.company_name, s.number,
       w.name AS wagon, b.available, b.cost_rial, b.filename, b.row_no
FROM rail_real.segment s
JOIN public.railway_company c USING (company_id)
JOIN rail_real.offer o ON o.segment_id = s.id
JOIN rail_real.wagon_product w ON w.code = o.wagon_code
JOIN rail_real.observation b ON b.offer_id = o.id
ORDER BY s.dep, s.id, o.id, b.filename, b.row_no
LIMIT 10;

\echo Q7_details
SELECT count(*) AS details, count(*) FILTER (WHERE attributes->>'hasAirCondition'='true') AS air_conditioned,
       count(*) FILTER (WHERE NOT (attributes ? 'compartmentCapacity')) AS missing_capacity,
       count(*) FILTER (WHERE attributes->>'nonRefundable'='true') AS non_refundable
FROM rail_real.observation_detail;

\echo Q8_promotions
SELECT promo.label,count(link.filename) AS tagged_observations
FROM rail_real.promotion promo LEFT JOIN rail_real.observation_promotion link USING(label)
GROUP BY promo.label ORDER BY tagged_observations DESC,promo.label;

\echo Q9_observed_stops
SELECT segment.id,segment.number,count(*) AS points,
       count(*) FILTER (WHERE stop.is_intermediate) AS intermediate,
       string_agg(location.name,' / ' ORDER BY stop.sequence) AS itinerary
FROM rail_real.segment_stop stop JOIN rail_real.segment segment ON segment.id=stop.segment_id
JOIN rail_real.location location ON location.code=stop.location_code
GROUP BY segment.id ORDER BY segment.id;

\echo S1_trip_information
SELECT trip.trip_id,origin.station_name AS origin,hub.station_name AS intermediate,
       stop.arrival_time,stop.departure_time,destination.station_name AS destination,
       policy.min_hours_before,policy.max_hours_before,policy.penalty_percentage,policy.online_refund_allowed
FROM public.trip_stop stop JOIN public.trip trip USING(trip_id)
JOIN public.station origin ON origin.station_id=trip.origin_station_id
JOIN public.station destination ON destination.station_id=trip.destination_station_id
JOIN public.station hub ON hub.station_id=stop.station_id
JOIN public.train train USING(train_id)
JOIN public.cancellation_policy policy USING(company_id)
WHERE trip.trip_id=(SELECT min(trip_id) FROM public.trip_stop)
ORDER BY stop.stop_sequence,policy.min_hours_before;

\echo S2_my_trips
SELECT booking.order_code,booking.created_at,trip.departure_datetime,company.company_name,
       ticket.ticket_type,ticket.ticket_status,booking.total_amount
FROM public.booking_order booking JOIN public.trip trip USING(trip_id)
JOIN public.train train USING(train_id)
JOIN public.railway_company company USING(company_id)
JOIN public.ticket ticket USING(order_id,trip_id,train_id)
WHERE booking.user_id=(SELECT min(user_id) FROM public.booking_order)
ORDER BY trip.departure_datetime DESC,booking.order_id LIMIT 10;

\echo S3_passenger_book
SELECT passenger.first_name,passenger.last_name,passenger.birth_date,passenger.gender,
       passenger.nationality_type,right(passenger.national_code,4) AS code_suffix
FROM public.passenger passenger
WHERE passenger.user_id=(SELECT min(user_id) FROM public.booking_order)
ORDER BY passenger.passenger_id LIMIT 10;

\echo S4_refunds
SELECT booking.order_code,ticket.ticket_status,paid.amount AS original_payment,
       refund.amount AS returned,refund.penalty_amount,refund.transaction_time
FROM public.payment_transaction refund JOIN public.ticket ticket USING(ticket_id,order_id)
JOIN public.booking_order booking USING(order_id)
JOIN public.payment_transaction paid ON paid.order_id=booking.order_id AND paid.transaction_type='PAYMENT'
WHERE refund.transaction_type='REFUND'
ORDER BY refund.transaction_time DESC,refund.transaction_id LIMIT 5;

\echo S5_company_performance
WITH capacity AS (
    SELECT train_id,sum(seat_capacity) AS seats FROM public.train_coach GROUP BY train_id
), sales AS (
    SELECT trip_id,count(*) FILTER (WHERE ticket_status='ISSUED') AS issued,
           count(*) FILTER (WHERE ticket_status='REFUNDED') AS refunded,
           sum(final_price) FILTER (WHERE ticket_status='ISSUED') AS sales_rial
    FROM public.ticket GROUP BY trip_id
)
SELECT company.company_name,count(*) AS trips,sum(capacity.seats) AS capacity,
       sum(coalesce(sales.issued,0)) AS issued,sum(coalesce(sales.refunded,0)) AS refunded,
       round(100.0*sum(coalesce(sales.issued,0))/nullif(sum(capacity.seats),0),2) AS occupancy_pct,
       sum(coalesce(sales.sales_rial,0)) AS issued_sales_rial
FROM public.trip trip JOIN public.train train USING(train_id)
JOIN public.railway_company company USING(company_id)
JOIN capacity USING(train_id) LEFT JOIN sales USING(trip_id)
WHERE trip.status <> 'CANCELLED'
GROUP BY company.company_id ORDER BY issued_sales_rial DESC,company.company_id;
