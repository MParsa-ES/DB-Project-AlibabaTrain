BEGIN;
SET LOCAL TIME ZONE 'Asia/Tehran';

CREATE FUNCTION pg_temp.expect_error(label text, expected_sqlstate text, cmd text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    BEGIN
        EXECUTE cmd;
    EXCEPTION WHEN OTHERS THEN
        IF SQLSTATE <> expected_sqlstate THEN
            RAISE EXCEPTION 'Test [%] failed: expected SQLSTATE %, got % (%)', label, expected_sqlstate, SQLSTATE, SQLERRM;
        END IF;
        RAISE NOTICE 'PASS (Rejected as expected): % [SQLSTATE %]', label, SQLSTATE;
        RETURN;
    END;
    RAISE EXCEPTION 'Test [%] failed: invalid command succeeded unexpectedly!', label;
END $$;

CREATE FUNCTION pg_temp.verify(label text, ok boolean) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    IF ok IS DISTINCT FROM true THEN
        RAISE EXCEPTION 'Verification failed: %', label;
    END IF;
    RAISE NOTICE 'PASS (Verified): %', label;
END $$;

INSERT INTO city (city_id, city_name, province_name) VALUES
    (1, 'Tehran', 'Tehran'),
    (2, 'Mashhad', 'Razavi Khorasan'),
    (3, 'Semnan', 'Semnan'),
    (4, 'Shahroud', 'Semnan'),
    (5, 'Isfahan', 'Isfahan');

INSERT INTO station (station_id, city_id, station_name, station_code) VALUES
    (1, 1, 'Tehran Railway Station', 'THR'),
    (2, 2, 'Mashhad Railway Station', 'MHD'),
    (3, 3, 'Semnan Railway Station', 'SEM'),
    (4, 4, 'Shahroud Railway Station', 'SHD'),
    (5, 5, 'Isfahan Railway Station', 'IFN');

INSERT INTO railway_company (company_id, company_name, star_rating, support_phone) VALUES
    (1, 'Raja', 5, '021-1539'),
    (2, 'Fadak', 5, '021-42500');

INSERT INTO train (train_id, company_id, train_number, train_name, train_type, has_catering, amenities) VALUES
    (1, 1, '101', 'Sepehr Four Berth', 'FOUR_BERTH', true, 'Afternoon snack, entertainment system, power outlet'),
    (2, 2, '202', 'Fadak Five Star', 'FOUR_BERTH', true, 'Hot meal, personal screen, onboard network'),
    (3, 1, '303', 'Pardis Saloon', 'SALOON', false, 'Air conditioning, reclining seats');

INSERT INTO train_coach (coach_id, train_id, coach_number, seat_capacity) VALUES
    (1, 1, 1, 8),
    (2, 2, 1, 4),
    (3, 3, 1, 4);

INSERT INTO seat (seat_id, coach_id, train_id, compartment_number, seat_number, berth_position)
SELECT i, 1, 1, 1 + (i - 1) / 4, i, CASE WHEN i % 2 = 0 THEN 'UPPER' ELSE 'LOWER' END
FROM generate_series(1, 8) AS i;

INSERT INTO seat (seat_id, coach_id, train_id, compartment_number, seat_number, berth_position)
SELECT 8 + i, 2, 2, 1, i, CASE WHEN i % 2 = 0 THEN 'UPPER' ELSE 'LOWER' END
FROM generate_series(1, 4) AS i;

INSERT INTO seat (seat_id, coach_id, train_id, compartment_number, seat_number, berth_position)
SELECT 12 + i, 3, 3, NULL, i, NULL
FROM generate_series(1, 4) AS i;

INSERT INTO trip (trip_id, train_id, origin_station_id, destination_station_id, departure_datetime, arrival_datetime, base_adult_price, catering_fee, compartment_gender_type, status) VALUES
    (1, 1, 1, 2, CURRENT_DATE + INTERVAL '1 day 08:00', CURRENT_DATE + INTERVAL '1 day 16:30', 500000.00, 60000.00, 'MIXED', 'OPEN'),
    (2, 2, 1, 2, CURRENT_DATE + INTERVAL '1 day 14:00', CURRENT_DATE + INTERVAL '1 day 22:00', 750000.00, 90000.00, 'MIXED', 'OPEN'),
    (3, 3, 1, 5, CURRENT_DATE + INTERVAL '2 days 07:30', CURRENT_DATE + INTERVAL '2 days 13:00', 320000.00, 0.00, 'MIXED', 'OPEN');

INSERT INTO trip_stop (trip_id, station_id, stop_sequence, arrival_time, departure_time) VALUES
    (1, 3, 1, CURRENT_DATE + INTERVAL '1 day 10:15', CURRENT_DATE + INTERVAL '1 day 10:25'),
    (1, 4, 2, CURRENT_DATE + INTERVAL '1 day 12:10', CURRENT_DATE + INTERVAL '1 day 12:22');

INSERT INTO cancellation_policy (policy_id, company_id, min_hours_before, max_hours_before, penalty_percentage, online_refund_allowed) VALUES
    (1, 1, 0, 1, 100.00, false),
    (2, 1, 1, 24, 30.00, true),
    (3, 1, 24, 8760, 10.00, true),
    (4, 2, 0, 1, 100.00, false),
    (5, 2, 1, 8760, 20.00, true);

INSERT INTO "User" (user_id, mobile_number, email, first_name, last_name, national_code, wallet_balance) VALUES
    (1, '09121111111', 'parsa@example.com', 'Mohammad Parsa', 'Esmaili', '0023456789', 2000000.00),
    (2, '09122222222', 'amin@example.com', 'Mohammad Amin', 'Baghban Vali', '0034567891', 1500000.00);

INSERT INTO passenger (passenger_id, user_id, first_name, last_name, nationality_type, national_code, passport_number, birth_date, gender) VALUES
    (1, 1, 'Mohammad Parsa', 'Esmaili', 'IRANIAN', '0023456789', NULL, '2006-05-10', 'M'),
    (2, 1, 'Sara', 'Esmaili', 'IRANIAN', '0045678912', NULL, '2016-08-15', 'F'),
    (3, 1, 'Arman', 'Mehrabi', 'FOREIGN', NULL, 'P98765432', '1995-03-20', 'M'),
    (4, 2, 'Mohammad Amin', 'Baghban Vali', 'IRANIAN', '0034567891', NULL, '2006-02-12', 'M');

INSERT INTO booking_order (order_id, user_id, trip_id, order_code, is_private_compartment, total_amount, order_status) VALUES
    (1, 1, 1, 'ORD-1001', true, 1810000.00, 'CONFIRMED'),
    (2, 2, 1, 'ORD-1002', false, 560000.00, 'CONFIRMED'),
    (3, 1, 2, 'ORD-1003', false, 840000.00, 'CONFIRMED');

INSERT INTO ticket (ticket_id, order_id, trip_id, train_id, passenger_id, seat_id, ticket_number, ticket_type, has_catering, final_price, ticket_status) VALUES
    (1, 1, 1, 1, 1, 1, 'TKT-101', 'ADULT', true, 560000.00, 'ISSUED'),
    (2, 1, 1, 1, 2, 2, 'TKT-102', 'CHILD', false, 250000.00, 'ISSUED'),
    (3, 1, 1, 1, NULL, 3, 'TKT-103', 'EMPTY_COMPARTMENT_SEAT', false, 500000.00, 'ISSUED'),
    (4, 1, 1, 1, NULL, 4, 'TKT-104', 'EMPTY_COMPARTMENT_SEAT', false, 500000.00, 'ISSUED'),
    (5, 2, 1, 1, 4, 5, 'TKT-105', 'ADULT', true, 560000.00, 'ISSUED'),
    (6, 3, 2, 2, 3, 9, 'TKT-106', 'ADULT', true, 840000.00, 'ISSUED');

INSERT INTO payment_transaction (transaction_id, order_id, ticket_id, transaction_type, payment_method, amount, penalty_amount, card_number_masked, tracking_ref) VALUES
    (1, 1, NULL, 'PAYMENT', 'WALLET', 1810000.00, 0.00, NULL, 'TRK-PAY-001'),
    (2, 2, NULL, 'PAYMENT', 'GATEWAY', 560000.00, 0.00, '6037-99**-****-1234', 'TRK-PAY-002'),
    (3, 3, NULL, 'PAYMENT', 'GATEWAY', 840000.00, 0.00, '6037-99**-****-5678', 'TRK-PAY-003');

SELECT pg_temp.expect_error(
    'Ticket trip does not match the order trip',
    '23503',
    $$INSERT INTO ticket (ticket_id, order_id, trip_id, train_id, passenger_id, seat_id, ticket_number, ticket_type, has_catering, final_price, ticket_status)
      VALUES (99, 1, 2, 2, 1, 10, 'TKT-ERR1', 'ADULT', true, 840000, 'ISSUED')$$
);

SELECT pg_temp.expect_error(
    'Seat belongs to a different train',
    '23503',
    $$INSERT INTO ticket (ticket_id, order_id, trip_id, train_id, passenger_id, seat_id, ticket_number, ticket_type, has_catering, final_price, ticket_status)
      VALUES (99, 2, 1, 1, 4, 9, 'TKT-ERR2', 'ADULT', true, 560000, 'ISSUED')$$
);

SELECT pg_temp.expect_error(
    'Seat is already booked on this trip',
    '23505',
    $$INSERT INTO ticket (ticket_id, order_id, trip_id, train_id, passenger_id, seat_id, ticket_number, ticket_type, has_catering, final_price, ticket_status)
      VALUES (99, 2, 1, 1, 4, 1, 'TKT-ERR3', 'ADULT', true, 560000, 'ISSUED')$$
);

SELECT pg_temp.expect_error(
    'Refund ticket belongs to a different order',
    '23503',
    $$INSERT INTO payment_transaction (transaction_id, order_id, ticket_id, transaction_type, payment_method, amount, penalty_amount, tracking_ref)
      VALUES (99, 2, 1, 'REFUND', 'WALLET', 504000, 56000, 'TRK-ERR4')$$
);

SELECT pg_temp.expect_error(
    'Order payment must not reference a ticket',
    '23514',
    $$INSERT INTO payment_transaction (transaction_id, order_id, ticket_id, transaction_type, payment_method, amount, penalty_amount, tracking_ref)
      VALUES (99, 1, 1, 'PAYMENT', 'WALLET', 560000, 0, 'TRK-ERR5')$$
);

SELECT pg_temp.expect_error(
    'Empty compartment seat must not have a passenger',
    '23514',
    $$INSERT INTO ticket (ticket_id, order_id, trip_id, train_id, passenger_id, seat_id, ticket_number, ticket_type, has_catering, final_price, ticket_status)
      VALUES (99, 1, 1, 1, 1, 6, 'TKT-ERR6', 'EMPTY_COMPARTMENT_SEAT', false, 500000, 'ISSUED')$$
);

SELECT pg_temp.expect_error(
    'Base fare cannot be negative',
    '23514',
    $$UPDATE trip SET base_adult_price = -150000 WHERE trip_id = 1$$
);

SELECT pg_temp.expect_error(
    'Origin and destination must differ',
    '23514',
    $$INSERT INTO trip (trip_id, train_id, origin_station_id, destination_station_id, departure_datetime, arrival_datetime, base_adult_price, catering_fee, compartment_gender_type, status)
      VALUES (99, 1, 1, 1, CURRENT_DATE + INTERVAL '3 days 08:00', CURRENT_DATE + INTERVAL '3 days 14:00', 400000, 50000, 'MIXED', 'OPEN')$$
);

SELECT pg_temp.expect_error(
    'Arrival must be later than departure',
    '23514',
    $$INSERT INTO trip (trip_id, train_id, origin_station_id, destination_station_id, departure_datetime, arrival_datetime, base_adult_price, catering_fee, compartment_gender_type, status)
      VALUES (99, 1, 1, 2, CURRENT_DATE + INTERVAL '3 days 14:00', CURRENT_DATE + INTERVAL '3 days 08:00', 400000, 50000, 'MIXED', 'OPEN')$$
);

SELECT pg_temp.expect_error(
    'Iranian national ID must contain ten digits',
    '23514',
    $$INSERT INTO passenger (passenger_id, user_id, first_name, last_name, nationality_type, national_code, passport_number, birth_date, gender)
      VALUES (99, 1, 'Ali', 'Rezaei', 'IRANIAN', '12345', NULL, '2000-01-01', 'M')$$
);

SELECT pg_temp.expect_error(
    'Duplicate national ID in the same address book',
    '23505',
    $$INSERT INTO passenger (passenger_id, user_id, first_name, last_name, nationality_type, national_code, passport_number, birth_date, gender)
      VALUES (99, 1, 'Mohammad Parsa', 'Esmaili', 'IRANIAN', '0023456789', NULL, '2006-05-10', 'M')$$
);

SELECT pg_temp.expect_error(
    'Wallet balance cannot be negative',
    '23514',
    $$UPDATE "User" SET wallet_balance = -5000 WHERE user_id = 1$$
);

SELECT pg_temp.expect_error(
    'Penalty percentage must be between 0 and 100',
    '23514',
    $$INSERT INTO cancellation_policy (policy_id, company_id, min_hours_before, max_hours_before, penalty_percentage, online_refund_allowed)
      VALUES (99, 1, 100, 200, 120.00, true)$$
);

-- 1. Search trips by route and date and count available seats.
CREATE TEMP VIEW q1_train_search AS
SELECT
    tr.trip_id,
    co.company_name AS railway_company,
    r.train_number,
    r.train_name,
    r.train_type,
    orig_st.station_name AS origin_station,
    dest_st.station_name AS destination_station,
    tr.departure_datetime,
    tr.arrival_datetime,
    tr.base_adult_price,
    COUNT(s.seat_id) AS total_seats,
    COUNT(s.seat_id) FILTER (WHERE tk.ticket_id IS NULL) AS available_seats
FROM trip tr
JOIN station orig_st ON orig_st.station_id = tr.origin_station_id
JOIN city orig_c ON orig_c.city_id = orig_st.city_id
JOIN station dest_st ON dest_st.station_id = tr.destination_station_id
JOIN city dest_c ON dest_c.city_id = dest_st.city_id
JOIN train r ON r.train_id = tr.train_id
JOIN railway_company co ON co.company_id = r.company_id
JOIN seat s ON s.train_id = r.train_id
LEFT JOIN ticket tk ON tk.trip_id = tr.trip_id
                   AND tk.seat_id = s.seat_id
                   AND tk.ticket_status = 'ISSUED'
WHERE orig_c.city_name = 'Tehran'
  AND dest_c.city_name = 'Mashhad'
  AND tr.departure_datetime::date = (CURRENT_DATE + INTERVAL '1 day')::date
  AND tr.status = 'OPEN'
GROUP BY tr.trip_id, co.company_name, r.train_number, r.train_name, r.train_type,
         orig_st.station_name, dest_st.station_name, tr.departure_datetime, tr.arrival_datetime, tr.base_adult_price
HAVING COUNT(s.seat_id) FILTER (WHERE tk.ticket_id IS NULL) >= 1
ORDER BY tr.base_adult_price ASC, tr.departure_datetime ASC;

SELECT * FROM q1_train_search;

SELECT pg_temp.verify('Feature 1: Tehran to Mashhad search results and available seats', (SELECT COUNT(*) = 2 AND MIN(available_seats) = 3 FROM q1_train_search));

-- 2. List intermediate stops, stop durations and cancellation rules.
CREATE TEMP VIEW q2_trip_stops AS
SELECT
    ts.stop_sequence,
    c.city_name,
    st.station_name,
    ts.arrival_time,
    ts.departure_time,
    (ts.departure_time - ts.arrival_time) AS dwell_duration
FROM trip_stop ts
JOIN station st ON st.station_id = ts.station_id
JOIN city c ON c.city_id = st.city_id
WHERE ts.trip_id = 1
ORDER BY ts.stop_sequence ASC;

SELECT * FROM q2_trip_stops;

SELECT
    cp.min_hours_before,
    cp.max_hours_before,
    cp.penalty_percentage,
    cp.online_refund_allowed
FROM trip tr
JOIN train r ON r.train_id = tr.train_id
JOIN cancellation_policy cp ON cp.company_id = r.company_id
WHERE tr.trip_id = 1
ORDER BY cp.min_hours_before ASC;

SELECT pg_temp.verify('Feature 2: intermediate stops and stop duration', (SELECT COUNT(*) = 2 AND MIN(dwell_duration) = INTERVAL '10 minutes' FROM q2_trip_stops));

-- 3. Compare the private compartment receipt with the payment.
CREATE TEMP VIEW q3_order_receipt AS
SELECT
    bo.order_code,
    u.first_name || ' ' || u.last_name AS buyer_name,
    bo.is_private_compartment,
    COUNT(tk.ticket_id) AS total_tickets,
    COUNT(tk.ticket_id) FILTER (WHERE tk.ticket_type = 'EMPTY_COMPARTMENT_SEAT') AS empty_compartment_tickets,
    SUM(tk.final_price) AS tickets_sum,
    pt.amount AS paid_amount,
    pt.payment_method,
    pt.tracking_ref
FROM booking_order bo
JOIN "User" u ON u.user_id = bo.user_id
JOIN ticket tk ON tk.order_id = bo.order_id
JOIN payment_transaction pt ON pt.order_id = bo.order_id AND pt.transaction_type = 'PAYMENT'
WHERE bo.order_code = 'ORD-1001'
GROUP BY bo.order_code, u.first_name, u.last_name, bo.is_private_compartment, pt.amount, pt.payment_method, pt.tracking_ref;

SELECT * FROM q3_order_receipt;
SELECT pg_temp.verify('Feature 3: private compartment receipt matches the payment', (SELECT total_tickets = 4 AND empty_compartment_tickets = 2 AND tickets_sum = paid_amount FROM q3_order_receipt));

-- 4. Refund a ticket, show it in the buyer's trip history and check seat availability.
UPDATE ticket
SET ticket_status = 'REFUNDED'
WHERE ticket_id = 5;

INSERT INTO payment_transaction (transaction_id, order_id, ticket_id, transaction_type, payment_method, amount, penalty_amount, tracking_ref)
SELECT 4, tk.order_id, tk.ticket_id, 'REFUND', 'WALLET',
       tk.final_price - round(tk.final_price * cp.penalty_percentage / 100, 2),
       round(tk.final_price * cp.penalty_percentage / 100, 2), 'TRK-REF-001'
FROM ticket tk JOIN trip tr ON tr.trip_id = tk.trip_id
JOIN train r ON r.train_id = tr.train_id
JOIN cancellation_policy cp ON cp.company_id = r.company_id
WHERE tk.ticket_id = 5 AND cp.online_refund_allowed
  AND tr.departure_datetime - CURRENT_TIMESTAMP >= cp.min_hours_before * INTERVAL '1 hour'
  AND tr.departure_datetime - CURRENT_TIMESTAMP < cp.max_hours_before * INTERVAL '1 hour';

CREATE TEMP VIEW q4_my_trips AS
SELECT
    bo.order_code,
    orig_c.city_name || ' to ' || dest_c.city_name AS route,
    tr.departure_datetime,
    tk.ticket_number,
    COALESCE(p.first_name || ' ' || p.last_name, 'Empty compartment seat') AS passenger_name,
    tk.ticket_status,
    tk.final_price,
    ref_pt.penalty_amount AS refund_penalty,
    ref_pt.amount AS refunded_net_amount
FROM booking_order bo
JOIN trip tr ON tr.trip_id = bo.trip_id
JOIN station orig_st ON orig_st.station_id = tr.origin_station_id
JOIN city orig_c ON orig_c.city_id = orig_st.city_id
JOIN station dest_st ON dest_st.station_id = tr.destination_station_id
JOIN city dest_c ON dest_c.city_id = dest_st.city_id
JOIN ticket tk ON tk.order_id = bo.order_id
LEFT JOIN passenger p ON p.passenger_id = tk.passenger_id
LEFT JOIN payment_transaction ref_pt ON ref_pt.ticket_id = tk.ticket_id AND ref_pt.transaction_type = 'REFUND'
WHERE bo.user_id = 2
ORDER BY tr.departure_datetime ASC, bo.order_code ASC, tk.ticket_number ASC;

SELECT * FROM q4_my_trips;

SELECT pg_temp.verify('Feature 4: refund recorded and seat released',
    (SELECT available_seats = 4 FROM q1_train_search WHERE trip_id = 1)
    AND (SELECT refunded_net_amount + refund_penalty = final_price AND refunded_net_amount > 0 AND refund_penalty > 0 FROM q4_my_trips WHERE ticket_number = 'TKT-105')
);

-- 5. Update a saved passenger and list the user's address book with ticket counts.
UPDATE passenger
SET last_name = 'Mesali Esmaili'
WHERE user_id = 1 AND passenger_id = 2;

CREATE TEMP VIEW q5_passenger_address_book AS
SELECT
    p.passenger_id,
    p.first_name,
    p.last_name,
    p.nationality_type,
    COALESCE(p.national_code, p.passport_number) AS identity_document,
    p.birth_date,
    COUNT(tk.ticket_id) AS total_tickets_booked
FROM passenger p
LEFT JOIN ticket tk ON tk.passenger_id = p.passenger_id
WHERE p.user_id = 1
GROUP BY p.passenger_id, p.first_name, p.last_name, p.nationality_type, p.national_code, p.passport_number, p.birth_date
ORDER BY p.passenger_id ASC;

SELECT * FROM q5_passenger_address_book;
SELECT pg_temp.verify('Feature 5: passenger list and updated surname',
    (SELECT COUNT(*) = 3 FROM q5_passenger_address_book)
    AND (SELECT last_name = 'Mesali Esmaili' FROM q5_passenger_address_book WHERE passenger_id = 2)
);

WITH trip_sales AS (
    SELECT tr.trip_id, r.company_id, tr.base_adult_price,
           COUNT(tk.ticket_id) AS sold, COALESCE(SUM(tk.final_price), 0) AS revenue
    FROM trip tr JOIN train r USING (train_id)
    LEFT JOIN ticket tk ON tk.trip_id = tr.trip_id AND tk.ticket_status = 'ISSUED'
    WHERE tr.status = 'OPEN'
    GROUP BY tr.trip_id, r.company_id
)
SELECT co.company_name, COUNT(ts.trip_id) AS active_trips,
       COALESCE(SUM(ts.sold), 0) AS active_tickets_sold,
       ROUND(AVG(ts.base_adult_price), 2) AS avg_base_ticket_price,
       COALESCE(SUM(ts.revenue), 0) AS net_active_revenue
FROM railway_company co LEFT JOIN trip_sales ts USING (company_id)
GROUP BY co.company_id, co.company_name
ORDER BY net_active_revenue DESC;

ROLLBACK;
