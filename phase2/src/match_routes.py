"""Match complete route exports to search segments offline, without relying on proposal IDs."""
import csv
from datetime import datetime
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'

def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def main():
    loc = {r['train_domain_code']: r['domain_code'] for r in rows(DATA/'reference/train_locations.csv')}
    trips = rows(DATA/'processed/searches/trips.csv')
    runs = {}
    for path in sorted((DATA/'details').glob('route_*.csv')):
        # route_NUMBER.csv or route_NUMBER_date.csv
        number = path.stem.split('_')[1]
        stops = sorted(rows(path), key=lambda r:int(r['sequence']))
        if len(stops)<2 or [int(r['sequence']) for r in stops]!=list(range(1,len(stops)+1)):
            raise ValueError(f'Invalid sequence: {path.name}')
        points = tuple((loc[r['station_code']], datetime.fromisoformat(r['scheduled_local'])) for r in stops)
        if any(a[1]>=b[1] for a,b in zip(points,points[1:])):
            raise ValueError(f'Check times: {path.name}')
        matches = [t for t in trips if t['trainNumber']==number and (t['originCode'],datetime.fromisoformat(t['departureDateTime']))==points[0] and (t['destinationCode'],datetime.fromisoformat(t['arrivalDateTime']))==points[-1]]
        if len(matches)!=1:
            print(path.name,'excluded: endpoint matches',len(matches))
            continue
        key = matches[0]['trip_id']
        if runs.setdefault(key,points)!=points:
            raise ValueError(f'Conflicting routes: {key}')
    out = DATA/'processed/matched_stops.csv'
    with out.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['full_trip_id','sequence','location_code','scheduled_local','is_intermediate'])
        for key,points in runs.items():
            for i,(code,time) in enumerate(points,1):
                w.writerow([key,i,code,time,1<i<len(points)])
    print('Matched full trips:',len(runs),'All stops:',sum(map(len,runs.values())),'Intermediate:',sum(len(p)-2 for p in runs.values()))

if __name__=='__main__':
    main()
