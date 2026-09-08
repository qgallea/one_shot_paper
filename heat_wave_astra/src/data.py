"""Construct analysis data from cached public sources; never invent observations."""
from __future__ import annotations
import calendar
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import shape
from shapely.ops import transform
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
PROCESSED = ROOT / 'data' / 'processed'
TABLES = ROOT / 'outputs' / 'tables'
VIOLENCE = {110,113,121,122,210,220,230,231,235,236,250,251,622,623,624,625,626,627}
PARTNER = {236,626}
SERIOUS = {110,113,121,122,210,220,230,231,235,236,250,251}
STATIONS = {'downtown':'USW00093134','lax':'USW00023174','burbank':'USW00023152'}

def read_ghcn(path: Path, start='1981-01-01', end='2024-12-31'):
    """Read fixed-width GHCN .dly; discard any nonblank quality flag.

    Temperature is tenths °C and PRCP is tenths mm. Trace precipitation remains
    the published numeric zero. Missing -9999 and quality failures remain NaN.
    """
    records=[]
    for line in path.read_text(encoding='ascii').splitlines():
        year, month, element = int(line[11:15]), int(line[15:17]), line[17:21]
        if element not in {'TMAX','TMIN','PRCP'} or not int(start[:4]) <= year <= int(end[:4]):
            continue
        for day in range(1,calendar.monthrange(year,month)[1]+1):
            pos=21+(day-1)*8
            value=int(line[pos:pos+5])
            qflag=line[pos+6:pos+7]
            records.append((pd.Timestamp(year,month,day),element,
                            value/10 if value!=-9999 and qflag==' ' else np.nan))
    frame=pd.DataFrame(records,columns=['date','element','value'])
    assert not frame.duplicated(['date','element']).any()
    return frame.pivot(index='date',columns='element',values='value').reindex(pd.date_range(start,end,name='date')).rename_axis(columns=None)

def read_crime():
    yearly=[]
    counts=[]
    for year in range(2015,2024):
        chunks=sorted(RAW.glob(f'crime_{year}_[0-9][0-9][0-9][0-9][0-9][0-9].json'))
        if not chunks:
            raise FileNotFoundError(f'No downloaded crime chunks for {year}; run scripts/download_data.py')
        data=pd.concat([pd.DataFrame(json.loads(p.read_text(encoding='utf-8'))) for p in chunks],ignore_index=True)
        expected=int(json.loads((RAW/f'crime_{year}_count.json').read_text())[0]['n'])
        assert len(data)==expected, (year,len(data),expected)
        counts.append({'year':year,'downloaded_rows':len(data),'source_count':expected,'duplicate_ids':int(data.dr_no.duplicated().sum())})
        yearly.append(data)
    data=pd.concat(yearly,ignore_index=True)
    # Conflicting duplicates must be resolved explicitly, not silently discarded.
    duplicates=data[data.dr_no.duplicated(keep=False)]
    if len(duplicates):
        assert len(duplicates.drop_duplicates())==duplicates.dr_no.nunique(), 'Conflicting duplicate records'
    data=data.drop_duplicates('dr_no').copy()
    data['date']=pd.to_datetime(data.date_occ).dt.normalize()
    data['reported']=pd.to_datetime(data.date_rptd).dt.normalize()
    data['report_delay']=(data.reported-data.date).dt.days
    for col in ['crm_cd','area','rpt_dist_no','premis_cd','lat','lon']:
        data[col]=pd.to_numeric(data[col],errors='coerce')
    assert data.crm_cd.isin(VIOLENCE).all()
    assert data.area.between(1,21).all()
    data['violence']=True
    data['partner']=data.crm_cd.isin(PARTNER)
    data['serious']=data.crm_cd.isin(SERIOUS)
    # This excludes zero/missing locations and obvious points outside LA's envelope.
    # No geocoding or home-address inference is attempted.
    data['valid_geo']=data.lat.between(33.65,34.40) & data.lon.between(-118.70,-118.15)
    counts=pd.DataFrame(counts)
    counts.to_csv(TABLES/'download_audit.csv',index=False)
    codebook=data.groupby(['crm_cd','crm_cd_desc'],observed=True).agg(n=('dr_no','size')).reset_index()
    codebook['primary']=True
    codebook['partner']=codebook.crm_cd.isin(PARTNER)
    codebook['serious']=codebook.crm_cd.isin(SERIOUS)
    codebook.to_csv(TABLES/'crime_codebook.csv',index=False)
    return data

def read_parks():
    features=[]
    for file in sorted(RAW.glob('parks_2016_[0-9][0-9][0-9][0-9][0-9].geojson')):
        features.extend(json.loads(file.read_text(encoding='utf-8'))['features'])
    expected=json.loads((RAW/'parks_count.json').read_text())['count']
    assert len(features)==expected, (len(features),expected)
    attributes=pd.DataFrame([f['properties'] for f in features])
    assert not attributes.OBJECTID.duplicated().any()
    geometries=np.array([shape(f['geometry']) for f in features],dtype=object)
    projection=Transformer.from_crs('EPSG:4326','EPSG:26911',always_xy=True)
    projected=np.array([shapely.make_valid(transform(projection.transform,g)) for g in geometries],dtype=object)
    return attributes,projected,geometries

def attach_distances(crime, attributes, projected):
    crime=crime.copy()
    eligible=attributes.ACCESS_TYP.eq('Open Access').to_numpy()
    assert eligible.sum()>0
    local=eligible & attributes.TYPE.eq('Local Park').to_numpy()
    good=crime.valid_geo
    xy=crime.loc[good,['lon','lat']].drop_duplicates().reset_index(drop=True)
    transformer=Transformer.from_crs('EPSG:4326','EPSG:26911',always_xy=True)
    x,y=transformer.transform(xy.lon.to_numpy(),xy.lat.to_numpy())
    points=shapely.points(x,y)
    for name,select in [('park_distance_m',eligible),('local_park_distance_m',local)]:
        tree=shapely.STRtree(projected[select])
        _,dist=tree.query_nearest(points,return_distance=True,all_matches=False)
        xy[name]=dist
    crime=crime.merge(xy,on=['lon','lat'],how='left',validate='many_to_one')
    return crime

def make_daily(crime, weather):
    dates=pd.date_range('2015-01-01','2023-12-31',name='date')
    daily=weather.reindex(dates).copy()
    for outcome in ['violence','partner','serious']:
        subset=crime.loc[crime[outcome]]
        daily[outcome]=subset.groupby('date').size().reindex(dates,fill_value=0)
        prompt=subset.loc[subset.report_delay.between(0,7)]
        daily[outcome+'_prompt']=prompt.groupby('date').size().reindex(dates,fill_value=0)
    daily['geocoded']=crime.loc[crime.valid_geo].groupby('date').size().reindex(dates,fill_value=0)
    daily['missing_geo']=daily.violence-daily.geocoded
    assert (daily.violence>0).all(), 'An empty day requires source-coverage investigation'
    return daily

def moderation_series(crime, outcome='violence', radius=500, local=False, outside=False, equal_weights=False,drop_unsupported=False):
    """Fixed-composition, within-police-area near-minus-far relative count gap.

    For each area a and group g, mu_ag is its 2016 mean count/day. For 2017–23,
    D_t = 100 sum_a w_a (Y_a,near,t/mu_a,near - Y_a,far,t/mu_a,far).
    w_a is the area's share of baseline eligible outcome counts, common to both
    proximity groups. This compares changes, not levels or population risks.
    """
    col='local_park_distance_m' if local else 'park_distance_m'
    data=crime.loc[crime[outcome] & crime.valid_geo & crime[col].notna()].copy()
    if outside:
        data=data.loc[data[col]>1.0].copy()  # 1 m tolerance at polygon boundaries
    data['near']=data[col]<=radius
    dates=pd.date_range('2015-01-01','2023-12-31',name='date')
    columns=pd.MultiIndex.from_product([range(1,22),[False,True]],names=['area','near'])
    panel=data.groupby(['date','area','near']).size().unstack(['area','near']).reindex(index=dates,columns=columns).fillna(0)
    baseline=panel.loc['2016':'2016'].mean()
    if (baseline<=0).any():
        if not drop_unsupported:
            raise ValueError('Zero baseline group; cannot normalize a fixed group')
        supported=baseline.groupby('area').min().loc[lambda x:x>0].index
        panel=panel.loc[:,panel.columns.get_level_values('area').isin(supported)]
        baseline=baseline.loc[baseline.index.get_level_values('area').isin(supported)]
    weights=baseline.groupby('area').sum()
    weights=weights/weights.sum() if not equal_weights else weights*0+1/len(weights)
    normalized=panel.div(baseline,axis='columns')
    near=normalized.xs(True,level='near',axis=1).mul(weights,axis=1).sum(axis=1)*100
    far=normalized.xs(False,level='near',axis=1).mul(weights,axis=1).sum(axis=1)*100
    result=pd.DataFrame({'near':near,'far':far,'gap':near-far})
    detail=baseline.rename('baseline_daily_mean').reset_index()
    detail['area_weight']=detail.area.map(weights)
    detail['outcome']=outcome
    detail['radius_m']=radius
    return result, detail

def verify_checksums():
    manifest=json.loads((RAW/'manifest.json').read_text())
    for item in manifest:
        path=ROOT/item['file']
        assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256'], str(path)
    return len(manifest)

def prepare():
    for path in [PROCESSED,TABLES]:
        path.mkdir(parents=True,exist_ok=True)
    nfiles=verify_checksums()
    weather=[]
    for label,station in STATIONS.items():
        frame=read_ghcn(RAW/(station+'.dly')).add_prefix(label+'_')
        weather.append(frame)
    weather=pd.concat(weather,axis=1)
    weather.to_parquet(PROCESSED/'weather.parquet')
    crime=read_crime()
    attributes,projected,_=read_parks()
    crime=attach_distances(crime,attributes,projected)
    keep=['dr_no','date','reported','report_delay','area','area_name','rpt_dist_no','crm_cd','premis_cd','lat','lon',
          'violence','partner','serious','valid_geo','park_distance_m','local_park_distance_m']
    crime=crime[keep].sort_values(['date','dr_no']).reset_index(drop=True)
    crime.to_parquet(PROCESSED/'incidents.parquet',index=False)
    daily=make_daily(crime,weather)
    daily.to_parquet(PROCESSED/'daily.parquet')
    main=crime.loc[crime.date.between('2017-01-01','2023-12-31')]
    audit={'verified_files':nfiles,'downloaded_incidents':len(crime),'main_incidents':len(main),
           'main_partner':int(main.partner.sum()),'main_serious':int(main.serious.sum()),
           'main_geo_missing':int((~main.valid_geo).sum()),
           'negative_report_delays':int((main.report_delay<0).sum()),
           'parks_total':len(attributes),'parks_open_access':int(attributes.ACCESS_TYP.eq('Open Access').sum()),
           'park_types':attributes.TYPE.value_counts(dropna=False).to_dict(),
           'park_access':attributes.ACCESS_TYP.value_counts(dropna=False).to_dict(),
           'weather_missing_main':weather.loc['2017':'2023'].isna().sum().to_dict()}
    (TABLES/'data_audit.json').write_text(json.dumps(audit,indent=2,default=str),encoding='utf-8')
    yearly=main.assign(year=main.date.dt.year).groupby('year').agg(violence=('dr_no','size'),partner=('partner','sum'),geocoded=('valid_geo','sum'),prompt_reporting=('report_delay',lambda x:x.between(0,7).mean()))
    yearly['geocoded_percent']=100*yearly.geocoded/yearly.violence
    yearly.to_csv(TABLES/'annual_data_quality.csv')
    attributes.groupby(['ACCESS_TYP','TYPE'],dropna=False).size().rename('n').to_csv(TABLES/'parks_inventory.csv')
    return crime,daily,weather,audit

if __name__=='__main__':
    *_,audit=prepare()
    print(json.dumps(audit,indent=2))
