"""Run after build_staging.py. Creates a one-time PostgreSQL import for a fresh phase 1 database."""
import csv
from pathlib import Path


def build(root):
    with (root/'reference/train_locations.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError('Missing location data')
    def quote(s):
        return "'" + s.replace("'", "''") + "'"
    fields = ('domain_code','train_domain_code','name_fa','code','is_popular','priority')
    values = ',\n'.join('('+','.join(quote(r[k]) for k in fields)+')' for r in rows)
    sql = '''-- Run once after phase 1 schema and staging_snapshot.sql. No drops or updates.
BEGIN;
SET LOCAL standard_conforming_strings=on;
CREATE SCHEMA rail_real;
SET LOCAL search_path=rail_real,pg_catalog;
CREATE TABLE location(code text PRIMARY KEY, source_id text UNIQUE NOT NULL, name text NOT NULL, catalog_code text UNIQUE NOT NULL, popular boolean NOT NULL, priority integer NOT NULL);
INSERT INTO location VALUES\n''' + values + ''';
DO $$ BEGIN
 IF EXISTS(SELECT code,source_id FROM train_stage.locations EXCEPT SELECT code,source_id FROM location) THEN RAISE EXCEPTION 'Location mismatch'; END IF;
END $$;
INSERT INTO public.railway_company(company_name) SELECT company FROM train_stage.companies ON CONFLICT(company_name) DO NOTHING;
CREATE TABLE service(company_id integer REFERENCES public.railway_company, number text, PRIMARY KEY(company_id,number));
INSERT INTO service SELECT c.company_id,t.number FROM train_stage.trains t JOIN public.railway_company c ON c.company_name=t.company;
CREATE TABLE wagon_product(code text PRIMARY KEY, name text NOT NULL);
INSERT INTO wagon_product SELECT type_code,name FROM train_stage.wagons;
CREATE TABLE segment(id integer PRIMARY KEY,origin text NOT NULL REFERENCES location,destination text NOT NULL REFERENCES location,company_id integer NOT NULL,number text NOT NULL,dep timestamp NOT NULL,arr timestamp NOT NULL, FOREIGN KEY(company_id,number) REFERENCES service, UNIQUE(origin,destination,company_id,number,dep,arr), CHECK(origin<>destination AND arr>dep));
INSERT INTO segment SELECT t.id,t.origin,t.destination,c.company_id,t.number,t.dep,t.arr FROM train_stage.trips t JOIN public.railway_company c ON c.company_name=t.company;
CREATE TABLE offer(id integer PRIMARY KEY,segment_id integer NOT NULL REFERENCES segment,wagon_code text NOT NULL REFERENCES wagon_product,class_code text NOT NULL,ration_code text NOT NULL,UNIQUE(segment_id,wagon_code,class_code,ration_code));
INSERT INTO offer SELECT id,trip_id,wagon_type,wagon_class,ration FROM train_stage.offers;
CREATE TABLE observation(filename text,row_no integer,offer_id integer NOT NULL REFERENCES offer,proposal_id text,available integer NOT NULL CHECK(available>=0),cost_rial bigint NOT NULL CHECK(cost_rial>=0),full_price_rial bigint NOT NULL CHECK(full_price_rial>=0),PRIMARY KEY(filename,row_no));
INSERT INTO observation SELECT filename,row_no,offer_id,proposal_id,available,cost_rial,full_price_rial FROM train_stage.observations;
CREATE VIEW route_summary AS SELECT s.origin,s.destination,count(distinct s.id) segments,count(distinct o.id) offers,count(*) observations FROM segment s JOIN offer o ON o.segment_id=s.id JOIN observation b ON b.offer_id=o.id GROUP BY s.origin,s.destination;
COMMIT;
SELECT * FROM rail_real.route_summary ORDER BY offers DESC;
'''
    (root/'processed/load_real.sql').write_text(sql,encoding='utf-8')

if __name__ == '__main__':
    build(Path(__file__).resolve().parents[1]/'data')
