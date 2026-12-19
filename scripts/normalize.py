"""Normalize the licensed source snapshots. Usage: python scripts/normalize.py /path/to/source."""
import sys, json, pathlib, collections, hashlib
root=pathlib.Path(__file__).resolve().parents[1]; data=pathlib.Path(sys.argv[1])
station_rows=json.loads((data/'stations.json').read_text()); train_rows=json.loads((data/'trains.json').read_text())
idx={s['code']:i for i,s in enumerate(station_rows)}
stations=[]
for s in station_rows:
    a,b=s['coordinates']['latitude'],s['coordinates']['longitude']
    valid=isinstance(a,(int,float)) and isinstance(b,(int,float)) and 6<=a<=38 and 67<=b<=98
    stations.append([s['code'],s['name'],s.get('state',''),s.get('zone',''),round(a,6) if valid else None,round(b,6) if valid else None])
trains=[]
days=['SUN','MON','TUE','WED','THU','FRI','SAT']
for t in train_rows:
    route=[[idx[s['stationCode']],s['arrivalTime'],s['departureTime'],s['journeyDay']] for s in t['completeOrderedRoute']]
    assert all(s['distance']==0 for s in t['completeOrderedRoute'])
    mask=sum(1<<i for i,x in enumerate(days) if t['runningDays'].get(x))
    trains.append([t['trainNumber'],t['trainName'],t['type'],idx.get(t['source']['code'],route[0][0]),idx.get(t['destination']['code'],route[-1][0]),t['overallDistanceKm'],mask,route])
result={'meta':{'title':'Indian Railway Data — community snapshot','repository':'https://github.com/prasenjit-27/Indian-Railway-Data','license':'MIT','retrieved':'2026-12-19','trainCount':len(trains),'stationCount':len(stations),'routeEntryCount':sum(len(t[7]) for t in trains),'invalidCoordinateCount':sum(s[4] is None for s in stations),'zeroDistanceEntries':sum(len(t[7]) for t in trains),'endpointMismatchCount':sum(t[3]!=t[7][0][0] or t[4]!=t[7][-1][0] for t in trains),'sha256':{k:hashlib.sha256((data/k).read_bytes()).hexdigest() for k in ['trains.json','stations.json']}},'stations':stations,'trains':trains}
(root/'data/national.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')))
print(result['meta'])
