-- Read only. Compare both directions, preserving multiplicities.
WITH src AS (
 SELECT 'company' AS entity,to_jsonb(company) AS val FROM train_stage.companies
 UNION ALL SELECT 'service',jsonb_build_array(company,number) FROM train_stage.trains
 UNION ALL SELECT 'wagon',jsonb_build_array(type_code,name) FROM train_stage.wagons
 UNION ALL SELECT 'segment',jsonb_build_array(id,origin,destination,company,number,dep,arr) FROM train_stage.trips
 UNION ALL SELECT 'offer',jsonb_build_array(id,trip_id,wagon_type,wagon_class,ration) FROM train_stage.offers
 UNION ALL SELECT 'observation',to_jsonb(o) FROM train_stage.observations o
), dst AS (
 SELECT 'company' AS entity,to_jsonb(company_name) AS val FROM public.railway_company c WHERE EXISTS (SELECT FROM rail_real.service s WHERE s.company_id=c.company_id)
 UNION ALL SELECT 'service',jsonb_build_array(company_name,number) FROM rail_real.service JOIN public.railway_company USING(company_id)
 UNION ALL SELECT 'wagon',jsonb_build_array(code,name) FROM rail_real.wagon_product
 UNION ALL SELECT 'segment',jsonb_build_array(id,origin,destination,company_name,number,dep,arr) FROM rail_real.segment JOIN public.railway_company USING(company_id)
 UNION ALL SELECT 'offer',jsonb_build_array(id,segment_id,wagon_code,class_code,ration_code) FROM rail_real.offer
 UNION ALL SELECT 'observation',to_jsonb(o) FROM rail_real.observation o
), diff AS (
 (SELECT * FROM src EXCEPT ALL SELECT * FROM dst)
 UNION ALL (SELECT * FROM dst EXCEPT ALL SELECT * FROM src)
), checks AS (
 SELECT e.entity,(SELECT count(*) FROM src WHERE entity=e.entity) AS expected,(SELECT count(*) FROM dst WHERE entity=e.entity) AS actual,(SELECT count(*) FROM diff WHERE entity=e.entity) AS differences FROM (SELECT entity FROM src UNION SELECT entity FROM dst) e
 UNION ALL SELECT 'reference count',128,count(*),abs(count(*)-128) FROM rail_real.location
 UNION ALL SELECT 'observed location keys',count(*),count(l.code),count(*)-count(l.code) FROM train_stage.locations s LEFT JOIN rail_real.location l USING(code,source_id)
 UNION ALL SELECT 'route count',18,count(*),abs(count(*)-18) FROM rail_real.route_summary
) SELECT *,differences=0 AS passed FROM checks ORDER BY entity;
