BEGIN;
CREATE SCHEMA rail_synthetic;
CREATE TABLE rail_synthetic.trip_source (
    trip_id integer PRIMARY KEY REFERENCES public.trip(trip_id),
    filename text NOT NULL,
    row_no integer NOT NULL,
    FOREIGN KEY (filename, row_no) REFERENCES rail_real.observation(filename, row_no)
);
CREATE TABLE rail_synthetic.order_source (
    order_id integer PRIMARY KEY REFERENCES public.booking_order(order_id),
    filename text NOT NULL,
    row_no integer NOT NULL,
    FOREIGN KEY (filename, row_no) REFERENCES rail_real.observation(filename, row_no)
);
COMMIT;
