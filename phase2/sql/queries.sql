-- Data profiling: run on a database created with build_real.sql.
SELECT count(*) AS segments, count(DISTINCT (origin, destination)) AS routes,
       min(dep) AS first_departure, max(dep) AS last_departure
FROM rail_real.segment;

SELECT origin, destination, segments, offers, observations
FROM rail_real.route_summary ORDER BY offers DESC, origin, destination;

SELECT c.company_name, count(*) AS segments
FROM rail_real.segment s JOIN public.railway_company c USING (company_id)
GROUP BY c.company_name ORDER BY segments DESC, c.company_name;

SELECT w.code, w.name, count(*) AS offers
FROM rail_real.offer o JOIN rail_real.wagon_product w ON w.code = o.wagon_code
GROUP BY w.code, w.name ORDER BY offers DESC, w.code;

SELECT count(*) AS observations, count(DISTINCT offer_id) AS observed_offers,
       count(*) - count(DISTINCT offer_id) AS repeated_observations,
       min(available) AS min_available, max(available) AS max_available,
       min(cost_rial) AS min_cost_rial, max(cost_rial) AS max_cost_rial,
       count(*) FILTER (WHERE proposal_id IS NULL OR btrim(proposal_id) = '') AS missing_proposal_ids
FROM rail_real.observation;

-- Public-data equivalent of the search feature. Observations remain distinct;
-- their filename and row identify the captured response, not a timestamp.
SELECT s.origin, s.destination, s.dep, s.arr, c.company_name, s.number,
       w.name AS wagon, b.available, b.cost_rial, b.filename, b.row_no
FROM rail_real.segment s
JOIN public.railway_company c USING (company_id)
JOIN rail_real.offer o ON o.segment_id = s.id
JOIN rail_real.wagon_product w ON w.code = o.wagon_code
JOIN rail_real.observation b ON b.offer_id = o.id
ORDER BY s.dep, s.id, o.id, b.filename, b.row_no
LIMIT 50;
