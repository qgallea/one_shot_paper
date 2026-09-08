"""Cache public data with exact queries and SHA-256 provenance; safe to rerun.

No credentials or private files are sent. Crime queries request only a minimal
set of already-public fields, without addresses or victim characteristics.
"""
from __future__ import annotations
import concurrent.futures as cf
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import urllib.parse
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
RAW.mkdir(parents=True, exist_ok=True)
MANIFEST = RAW / 'manifest.json'
CODES = [110,113,121,122,210,220,230,231,235,236,250,251,622,623,624,625,626,627]

def fetch(name, url):
    path = RAW / name
    meta = path.with_suffix(path.suffix + '.source.json')
    if path.exists() and meta.exists():
        print('CACHED', name, flush=True)
        return json.loads(meta.read_text(encoding='utf-8'))
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent':'LA-heat-violence-research/1.0'})
            with urllib.request.urlopen(req, timeout=180) as r:
                payload = r.read()
            if not payload:
                raise ValueError('Empty download')
            if name.endswith(('.json','.geojson')):
                parsed = json.loads(payload)
                if isinstance(parsed, dict) and 'error' in parsed:
                    raise ValueError(parsed['error'])
            path.write_bytes(payload)
            record = {'file':str(path.relative_to(ROOT)).replace('\\','/'), 'url':url,
                      'retrieved_utc':datetime.now(timezone.utc).isoformat(),
                      'bytes':len(payload), 'sha256':hashlib.sha256(payload).hexdigest()}
            meta.write_text(json.dumps(record,indent=2),encoding='utf-8')
            print('SAVED',name,len(payload),flush=True)
            return record
        except Exception as e:
            if isinstance(e, urllib.error.HTTPError):
                print('HTTP DETAIL', e.read().decode(errors='replace')[:1500], flush=True)
            print('RETRY',name,attempt+1,str(e),flush=True)
            if attempt==3:
                raise
            time.sleep(2 ** attempt)

def crime_year(year):
    dataset = '63jg-8b9z' if year < 2020 else '2nrs-mtv8'
    base = f'https://data.lacity.org/resource/{dataset}.json?'
    where = (f"date_occ >= '{year}-01-01T00:00:00' AND date_occ < '{year+1}-01-01T00:00:00' "
             + 'AND crm_cd in (' + ','.join("'"+str(c)+"'" for c in CODES) + ')')
    params = {'$select':'dr_no,date_occ,date_rptd,area,area_name,rpt_dist_no,crm_cd,crm_cd_desc,part_1_2,premis_cd,lat,lon',
              '$where':where,'$order':'dr_no','$limit':50000}
    records=[]
    offset=0
    while True:
        params['$offset']=offset
        name=f'crime_{year}_{offset:06d}.json'
        records.append(fetch(name,base+urllib.parse.urlencode(params)))
        n = len(json.loads((RAW / name).read_text(encoding='utf-8')))
        if n < 50000:
            break
        offset += n
    records.append(fetch(f'crime_{year}_count.json',base+urllib.parse.urlencode({'$select':'count(*) as n','$where':where})))
    return records

def parks():
    base='https://public.gis.lacounty.gov/arcgis/rest/services/PARKS/Park_Needs_Assessment/MapServer/35/query?'
    params={'f':'geojson','where':'1=1','outFields':'OBJECTID,UNIT_ID,PARK_NAME,ACCESS_TYP,AGNCY_NAME,TYPE,GIS_ACRES,NEEDS_ANLZ',
            'outSR':4326,'returnGeometry':'true','orderByFields':'OBJECTID','resultRecordCount':500}
    records=[]
    for offset in range(0,10000,500):
        params['resultOffset']=offset
        name=f'parks_2016_{offset:05d}.geojson'
        records.append(fetch(name,base+urllib.parse.urlencode(params)))
        n=len(json.loads((RAW/name).read_text(encoding='utf-8'))['features'])
        if n<500:
            break
    records.append(fetch('parks_count.json',base+urllib.parse.urlencode({'f':'json','where':'1=1','returnCountOnly':'true'})))
    return records

def main():
    jobs=[]
    with cf.ThreadPoolExecutor(max_workers=3) as pool:
        jobs.extend(pool.submit(crime_year,y) for y in range(2015,2024))
        jobs.append(pool.submit(parks))
        jobs.extend(pool.submit(fetch,station+'.dly','https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/'+station+'.dly')
                    for station in ['USW00093134','USW00023174','USW00023152'])
        jobs.append(pool.submit(fetch,'ghcn_readme.txt','https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt'))
        records=[]
        for job in cf.as_completed(jobs):
            x=job.result()
            records.extend(x if isinstance(x,list) else [x])
    MANIFEST.write_text(json.dumps(sorted(records,key=lambda x:x['file']),indent=2),encoding='utf-8')
    print('Manifest complete:',len(records),'files',flush=True)

if __name__=='__main__':
    main()
