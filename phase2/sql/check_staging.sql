-- Read-only: run on the database holding train_stage. Expected: zero for issue rows.
WITH checks AS (
 SELECT 'database' AS metric,current_database()::text AS result
 UNION ALL SELECT 'public.trip present', (to_regclass('public.trip') IS NOT NULL)::text
 UNION ALL SELECT 'raw observations',count(*)::text FROM train_stage.observations
 UNION ALL SELECT 'distinct observed offers',count(DISTINCT offer_id)::text FROM train_stage.observations
 UNION ALL SELECT 'repeated observations',(count(*)-count(DISTINCT offer_id))::text FROM train_stage.observations
 UNION ALL SELECT 'distinct wagon type codes',count(DISTINCT type_code)::text FROM train_stage.wagons
 UNION ALL SELECT 'wagon codes with multiple names',count(*)::text FROM (SELECT type_code FROM train_stage.wagons GROUP BY type_code HAVING count(*)>1) w
 UNION ALL SELECT 'offers without matching wagon code',count(*)::text FROM train_stage.offers o WHERE NOT EXISTS (SELECT 1 FROM train_stage.wagons w WHERE w.type_code=o.wagon_type)
 UNION ALL SELECT 'offers without observations', count(*)::text FROM train_stage.offers o WHERE NOT EXISTS (SELECT 1 FROM train_stage.observations s WHERE s.offer_id=o.id)
 UNION ALL SELECT 'trips without offers', count(*)::text FROM train_stage.trips t WHERE NOT EXISTS (SELECT 1 FROM train_stage.offers o WHERE o.trip_id=t.id)
 UNION ALL SELECT 'same origin and destination',count(*)::text FROM train_stage.trips WHERE origin=destination
 UNION ALL SELECT 'negative price or availability',count(*)::text FROM train_stage.observations WHERE available<0 OR cost_rial<0 OR full_price_rial<0
 UNION ALL SELECT 'missing price or availability',count(*)::text FROM train_stage.observations WHERE available IS NULL OR cost_rial IS NULL OR full_price_rial IS NULL
 UNION ALL SELECT 'distinct routes', count(DISTINCT (origin,destination))::text FROM train_stage.trips
 UNION ALL SELECT 'first departure',min(dep)::text FROM train_stage.trips
 UNION ALL SELECT 'last departure',max(dep)::text FROM train_stage.trips
) SELECT * FROM checks ORDER BY metric;
