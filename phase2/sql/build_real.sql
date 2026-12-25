\set ON_ERROR_STOP on
\ir schema.sql
\ir ../data/processed/staging_snapshot.sql
\ir ../data/processed/load_real.sql
\ir ../data/processed/observation_details.sql
\ir ../data/processed/matched_stops.sql

\if :{?segment_count}
\else
\set segment_count 1241
\endif
\if :{?offer_count}
\else
\set offer_count 1324
\endif
\if :{?observation_count}
\else
\set observation_count 3132
\endif
BEGIN;
LOCK TABLE rail_real.service, rail_real.segment, rail_real.offer, rail_real.observation
    IN SHARE ROW EXCLUSIVE MODE;

CREATE TEMP TABLE search_volume (
    segments integer CHECK (segments > 0),
    offers integer CHECK (offers BETWEEN segments AND segments::bigint * 2),
    observations integer CHECK (observations >= offers)
) ON COMMIT DROP;
INSERT INTO search_volume VALUES (:'segment_count', :'offer_count', :'observation_count');

CREATE TEMP TABLE augmentation ON COMMIT DROP AS
WITH templates AS (
    SELECT row_number() OVER (ORDER BY segment.id)::integer AS idx,
           segment.origin, segment.destination, segment.company_id, segment.dep,
           segment.arr - segment.dep AS duration,
           offer.wagon_code, offer.class_code, offer.ration_code,
           observation.available, observation.cost_rial, observation.full_price_rial
    FROM rail_real.segment
    CROSS JOIN LATERAL (
        SELECT * FROM rail_real.offer WHERE segment_id = segment.id ORDER BY id LIMIT 1
    ) offer
    CROSS JOIN LATERAL (
        SELECT * FROM rail_real.observation
        WHERE offer_id = offer.id AND filename <> 'search-scenario.csv'
        ORDER BY filename, row_no LIMIT 1
    ) observation
    WHERE EXISTS (SELECT FROM train_stage.trips WHERE id = segment.id)
), unused_locations AS (
    SELECT array_agg(location.code ORDER BY location.priority DESC, location.code) AS codes
    FROM rail_real.location location
    WHERE NOT EXISTS (
        SELECT FROM rail_real.segment
        WHERE EXISTS (SELECT FROM train_stage.trips WHERE id = segment.id)
          AND location.code IN (origin, destination)
    )
), companies AS (
    SELECT array_agg(company_id ORDER BY company_id) AS ids FROM public.railway_company
), limits AS (
    SELECT
        (SELECT COALESCE(max(id), 0) FROM rail_real.segment) AS segment_max,
        (SELECT COALESCE(max(id), 0) FROM rail_real.offer) AS offer_max,
        (SELECT count(*)::integer FROM templates) AS template_count
)
SELECT run.seq, segment_max + run.seq AS segment_id, offer_max + run.seq AS offer_id,
       CASE WHEN run.seq % 4 = 0 THEN COALESCE(stop.code, sample.origin) ELSE sample.origin END AS origin,
       CASE WHEN run.seq % 4 = 1 THEN COALESCE(stop.code, sample.destination) ELSE sample.destination END AS destination,
       company.id AS company_id, (7000 + (run.seq - 1) % 251)::text AS number,
       sample.dep + make_interval(days => 35 + (run.seq - 1) / template_count,
                                  mins => (run.seq - 1) % 60) AS dep,
       sample.duration, sample.wagon_code, sample.class_code, sample.ration_code,
       greatest(0, sample.available + run.seq % 9 - 4) AS available,
       sample.cost_rial * (96 + run.seq % 9) / 100 AS cost_rial,
       sample.full_price_rial * (96 + run.seq % 9) / 100 AS full_price_rial
FROM limits
CROSS JOIN search_volume
CROSS JOIN LATERAL generate_series(1, search_volume.segments) run(seq)
JOIN templates sample ON sample.idx = 1 + (run.seq - 1) % template_count
CROSS JOIN unused_locations
CROSS JOIN companies
LEFT JOIN LATERAL (
    SELECT ids[1 + (run.seq - 1) % cardinality(ids)] AS candidate
) pick ON true
CROSS JOIN LATERAL (
    SELECT codes[1 + ((run.seq - 1) / 4) % cardinality(codes)] AS code
) stop
CROSS JOIN LATERAL (
    SELECT CASE WHEN pick.candidate = sample.company_id
                THEN ids[1 + run.seq % cardinality(ids)] ELSE pick.candidate END AS id
) company
WHERE NOT EXISTS (
    SELECT FROM rail_real.observation
    WHERE filename IN ('search-scenario.csv', 'augmented-search')
);

CREATE TEMP TABLE scenario_offers ON COMMIT DROP AS
SELECT seq, offer_id, segment_id, wagon_code, class_code, ration_code,
       available, cost_rial, full_price_rial
FROM augmentation
UNION ALL
SELECT seq + segments, offer_id + segments, segment_id, alternate.code, class_code, ration_code,
       available, cost_rial, full_price_rial
FROM augmentation CROSS JOIN search_volume
CROSS JOIN LATERAL (
    SELECT code FROM rail_real.wagon_product WHERE code <> augmentation.wagon_code ORDER BY code LIMIT 1
) alternate
WHERE seq <= offers - segments;

INSERT INTO rail_real.service (company_id, number)
SELECT DISTINCT company_id, number FROM augmentation ON CONFLICT DO NOTHING;
INSERT INTO rail_real.segment (id, origin, destination, company_id, number, dep, arr)
SELECT segment_id, origin, destination, company_id, number, dep, dep + duration FROM augmentation;
INSERT INTO rail_real.offer (id, segment_id, wagon_code, class_code, ration_code)
SELECT offer_id, segment_id, wagon_code, class_code, ration_code FROM scenario_offers;
INSERT INTO rail_real.observation
    (filename, row_no, offer_id, proposal_id, available, cost_rial, full_price_rial)
SELECT 'search-scenario.csv', sample.seq, scenario_offers.offer_id, NULL,
       greatest(0, available - (sample.seq - 1) / offers),
       cost_rial, full_price_rial
FROM search_volume
CROSS JOIN LATERAL generate_series(1, observations) sample(seq)
JOIN scenario_offers ON scenario_offers.seq = 1 + (sample.seq - 1) % offers;

DO $$
BEGIN
    IF (SELECT count(*) FROM rail_real.observation WHERE filename = 'search-scenario.csv')
       <> (SELECT observations FROM search_volume) THEN
        RAISE EXCEPTION 'Scenario count differs from requested volume; use a fresh rebuild to change it';
    END IF;
END $$;
COMMIT;
