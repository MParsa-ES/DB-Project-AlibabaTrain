"""Build a local pgAdmin staging snapshot from extract.py output. No dependencies."""
import csv
from pathlib import Path

DDL = {
 'companies':'company text primary key',
 'locations':'code text primary key, source_id text unique not null, name text not null',
 'trains':'company text references companies, number text, primary key(company,number)',
 'wagons':'type_code text, name text, primary key(type_code,name)',
 'trips':'id integer primary key, origin text not null references locations, destination text not null references locations, company text not null, number text not null, dep timestamp not null, arr timestamp not null, check(arr>dep), foreign key(company,number) references trains, unique(origin,destination,company,number,dep,arr)',
 'offers':'id integer primary key, trip_id integer not null references trips, wagon_type text not null, wagon_class text not null, ration text not null, unique(trip_id,wagon_type,wagon_class,ration)',
 'observations':'filename text, row_no integer, offer_id integer not null references offers, proposal_id text, available integer, cost_rial bigint, full_price_rial bigint, primary key(filename,row_no)'}

def quote(s):
    return "'" + s.replace("'", "''") + "'" if s else 'NULL'

def build(folder):
    out = folder.parent / 'staging_snapshot.sql'
    sql = ['BEGIN;', 'SET LOCAL standard_conforming_strings=on;', 'CREATE SCHEMA IF NOT EXISTS train_stage;', 'SET LOCAL search_path=train_stage;']
    for name, columns in DDL.items():
        sql.append(f'CREATE TABLE IF NOT EXISTS {name} ({columns});')
    sql.append('TRUNCATE '+','.join('train_stage.'+n for n in DDL)+';')
    for name in DDL:
        with (folder/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
            rows=csv.reader(f); header=next(rows); count=0
            for row in rows:
                if len(row)!=len(header): raise ValueError(name)
                sql.append(f'INSERT INTO {name} VALUES ('+','.join(map(quote,row))+');')
                count+=1
            if not count: raise ValueError('Empty: '+name)
            print(name,count)
    sql.extend(['COMMIT;', ' UNION ALL '.join(f"SELECT '{n}' AS entity, count(*) AS rows FROM train_stage.{n}" for n in DDL)+';'])
    out.write_text('\n'.join(sql),encoding='utf-8'); print(out)

if __name__=='__main__':
    build(Path(__file__).resolve().parents[1]/'data'/'processed'/'searches')
