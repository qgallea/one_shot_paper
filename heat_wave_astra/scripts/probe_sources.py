"""Read public source metadata to finalize the analysis plan (no outcomes fit)."""
import json
import urllib.request
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
URLS = {
    'crime_2010_metadata': 'https://data.lacity.org/api/views/63jg-8b9z.json',
    'crime_2020_metadata': 'https://data.lacity.org/api/views/2nrs-mtv8.json',
    'parks_metadata': 'https://public.gis.lacounty.gov/arcgis/rest/services/PARKS/Park_Needs_Assessment/MapServer/35?f=pjson',
    'parks_sample': 'https://public.gis.lacounty.gov/arcgis/rest/services/PARKS/Park_Needs_Assessment/MapServer/35/query?' + urllib.parse.urlencode({'f':'json','where':'1=1','outFields':'*','returnGeometry':'false','resultRecordCount':3}),
    'crime_2010_sample': 'https://data.lacity.org/resource/63jg-8b9z.json?' + urllib.parse.urlencode({'$limit':2}),
    'crime_2020_sample': 'https://data.lacity.org/resource/2nrs-mtv8.json?' + urllib.parse.urlencode({'$limit':2}),
}
for name, url in URLS.items():
    try:
        payload = urllib.request.urlopen(url, timeout=60).read()
        (RAW / (name + '.json')).write_bytes(payload)
        d = json.loads(payload)
        if 'crime' in name and 'metadata' in name:
            print(name, json.dumps({'name':d.get('name'),'description':d.get('description'),'columns':[(c.get('fieldName'),c.get('name'),c.get('description')) for c in d.get('columns',[])]}))
        else:
            print(name, json.dumps(d)[:14000])
    except Exception as e:
        print(name, type(e).__name__, str(e))
