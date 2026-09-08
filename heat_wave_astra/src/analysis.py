"""Execute the frozen primary analyses and a transparent sensitivity grid."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
from .data import ROOT,PROCESSED,TABLES,moderation_series
from .events import event_design,support_table,find_spells
from .inference import (fit_event,fit_ols,calendar_controls,event_path,summary_contrast,
                        pretrend_test,holm,block_multiplier_interval,fit_poisson_event,contrast)

def load_inputs():
    return (pd.read_parquet(PROCESSED/'incidents.parquet'),
            pd.read_parquet(PROCESSED/'daily.parquet').loc['2017':'2023'],
            pd.read_parquet(PROCESSED/'weather.parquet'))

def run_primary(crime,daily,weather,save=True):
    """This is called and recomputed, rather than merely loaded, in the notebook."""
    fits={}
    paths=[]
    summary=[]
    pretests=[]
    baselines=[]
    series=pd.DataFrame(index=daily.index)
    for outcome in ['violence','partner']:
        mod,base=moderation_series(crime,outcome)
        baselines.append(base)
        series[outcome+'_near']=mod.loc[daily.index,'near']
        series[outcome+'_far']=mod.loc[daily.index,'far']
        series[outcome+'_gap']=mod.loc[daily.index,'gap']
        for target,y in [('citywide',daily[outcome]),('moderation',series[outcome+'_gap'])]:
            fit=fit_event(y,weather,retain_scores=True)
            fits[(outcome,target)]=fit
            for kind in ['wave','short']:
                path=event_path(fit,kind)
                path['outcome']=outcome
                path['target']=target
                path['kind']=kind
                paths.append(path)
                for raw in [False,True]:
                    pretests.append(dict(outcome=outcome,target=target,kind=kind,**pretrend_test(fit,kind,raw=raw)))
                for label,days,cumulative in [('day0',(0,),False),('day0_2',(0,1,2),False),('day0_6',tuple(range(7)),False),('sum0_6',tuple(range(7)),True)]:
                    row=summary_contrast(fit,kind,days,cumulative=cumulative)
                    row.update(outcome=outcome,target=target,kind=kind,summary=label,nobs=fit.nobs,mean=fit.outcome_mean)
                    scale=100/fit.outcome_mean if target=='citywide' else 1
                    for c in ['estimate','lower','upper','se']:
                        row[c+'_scaled']=row[c]*scale
                    summary.append(row)
    summary=pd.DataFrame(summary)
    primary=(summary.kind=='wave') & (summary.summary=='day0_2')
    summary['p_holm_primary']=np.nan
    summary.loc[primary,'p_holm_primary']=holm(summary.loc[primary,'p'])
    paths=pd.concat(paths,ignore_index=True)
    pretests=pd.DataFrame(pretests)
    baselines=pd.concat(baselines,ignore_index=True)
    raw=[]
    for (outcome,target),fit in fits.items():
        for j,name in enumerate(fit.names):
            raw.append({'outcome':outcome,'target':target,'term':name,'estimate':fit.beta[j],'se':np.sqrt(fit.covariance[j,j])})
        if save:
            np.savez(TABLES/f'covariance_{outcome}_{target}.npz',beta=fit.beta,covariance=fit.covariance,names=np.array(fit.names))
    if save:
        summary.to_csv(TABLES/'main_results.csv',index=False)
        paths.to_csv(TABLES/'event_paths.csv',index=False)
        pretests.to_csv(TABLES/'pretrend_tests.csv',index=False)
        baselines.to_csv(TABLES/'moderation_baseline.csv',index=False)
        series.to_parquet(PROCESSED/'moderation_daily.parquet')
        pd.DataFrame(raw).to_csv(TABLES/'raw_event_coefficients.csv',index=False)
        comparisons=[]
        for (outcome,target),fit in fits.items():
            w={'wave_+0':1/3,'wave_+1':1/3,'wave_+2':1/3,'wave_-1':-1,
               'short_+0':-1/3,'short_+1':-1/3,'short_+2':-1/3,'short_-1':1}
            comparisons.append(dict(outcome=outcome,target=target,**contrast(fit,w)))
        pd.DataFrame(comparisons).to_csv(TABLES/'wave_minus_singleton.csv',index=False)
    return fits,paths,summary,pretests,series

def run_diagnostics(crime,daily,weather,fits):
    E,valid,spells,pulses=event_design(weather.downtown_TMAX)
    events=spells.loc[spells.onset.between('2017-01-01','2023-12-31')].copy()
    events['kind']=np.where(events.duration>=2,'wave','short')
    events['year']=events.onset.dt.year
    events.to_csv(TABLES/'event_catalogue.csv',index=False)
    support_table(weather.downtown_TMAX).to_csv(TABLES/'event_support.csv',index=False)
    yearly=events.groupby('year').agg(events=('onset','size'),heatwaves=('duration',lambda x:(x>=2).sum()),singletons=('duration',lambda x:(x==1).sum()),hot_days=('duration','sum'))
    yearly.to_csv(TABLES/'annual_events.csv')
    stations=[]
    for station in ['downtown','lax','burbank']:
        t=weather.loc[daily.index,station+'_TMAX']
        pair=weather.loc[daily.index,['downtown_TMAX',station+'_TMAX']].dropna()
        station_events=find_spells(weather[station+'_TMAX'])
        station_events=station_events.loc[station_events.onset.between('2017-01-01','2023-12-31') & station_events.complete]
        stations.append({'station':station,'known_days':int(t.notna().sum()),'hot_days':int((t>=32.2).sum()),
                         'heatwaves':int((station_events.duration>=2).sum()),
                         'correlation_with_downtown':float(pair.iloc[:,0].corr(pair.iloc[:,1])),
                         'hot_day_agreement':float((pair.iloc[:,0].ge(32.2)==pair.iloc[:,1].ge(32.2)).mean())})
    pd.DataFrame(stations).to_csv(TABLES/'station_comparison.csv',index=False)
    geo=daily.assign(hot=weather.loc[daily.index,'downtown_TMAX']>=32.2).groupby('hot')[['violence','geocoded','missing_geo']].sum()
    geo['missing_percent']=100*geo.missing_geo/geo.violence
    geo.to_csv(TABLES/'geocoding_by_heat.csv')
    model_audit=[]
    for (outcome,target),fit in fits.items():
        model_audit.append({'outcome':outcome,'target':target,'nobs':fit.nobs,'parameters':fit.nparams,'bandwidth':fit.bandwidth,'event_condition_number':fit.condition_number,'r_squared':fit.r_squared})
    pd.DataFrame(model_audit).to_csv(TABLES/'model_audit.csv',index=False)
    audit={'n_days':len(daily),'n_waves':int((events.kind=='wave').sum()),'n_singletons':int((events.kind=='short').sum()),
           'n_hot_days':int((weather.loc[daily.index,'downtown_TMAX']>=32.2).sum()),
           'days_with_multiple_event_terms':int((E.loc[daily.index].sum(axis=1)>1).sum()),
           'days_outside_all_windows':int((E.loc[daily.index].sum(axis=1)==0).sum()),
           'mean_wave_duration':float(events.loc[events.kind=='wave','duration'].mean()),
           'median_wave_duration':float(events.loc[events.kind=='wave','duration'].median()),
           'max_wave_duration':int(events.duration.max()),
           'near_500m_share_main':float(crime.loc[crime.date.dt.year>=2017].park_distance_m.le(500).mean()),
           'outcomes':{o:{'total':int(daily[o].sum()),'mean':float(daily[o].mean()),'sd':float(daily[o].std()),'min':int(daily[o].min()),'max':int(daily[o].max())} for o in ['violence','partner','serious']}}
    (TABLES/'analysis_diagnostics.json').write_text(json.dumps(audit,indent=2))
    return audit,events

def isolated_sensitivity(y,weather,lead=7,lag=14):
    """Fit clean isolated-event windows plus dates outside ALL event windows.

    Windows with any other onset within lead+lag days are excluded in their
    entirety. This is a different, selected event population, not the main model.
    """
    E,known,spells,pulses=event_design(weather.downtown_TMAX,lead=lead,lag=lag)
    complete=spells.loc[spells.complete].copy()
    onsets=complete.onset.to_numpy(dtype='datetime64[D]').astype(int)
    gap_before=np.r_[100000,np.diff(onsets)]
    gap_after=np.r_[np.diff(onsets),100000]
    clean=(gap_before>lead+lag) & (gap_after>lead+lag)
    selected=complete.loc[clean]
    selected_pulses=pulses*0
    for row in selected.itertuples():
        selected_pulses.loc[row.onset,'wave' if row.duration>=2 else 'short']=1
    XE=pd.DataFrame({f'{kind}_{k:+d}':selected_pulses[kind].shift(k) for kind in pulses for k in range(-lead,lag+1)},index=pulses.index)
    allow=(E.sum(axis=1)==0) | (XE.sum(axis=1)>0)
    dates=y.index
    C=calendar_controls(dates,weather.loc[dates,'downtown_PRCP'])
    fit=fit_ols(y,XE.reindex(dates),C,(allow&known).reindex(dates),28)
    n=int(((selected.onset>=dates.min()) & (selected.onset<=dates.max()) & (selected.duration>=2)).sum())
    return fit,n

def run_sensitivity(crime,daily,weather,fits,series):
    rows=[]
    specifications=[('Primary',{}),('Threshold 29.4 C',{'threshold':29.4}),('Threshold 35 C',{'threshold':35.}),
                    ('At least 3 hot days',{'min_duration':3}),('Exclude 2020-2021',{'years':[2017,2018,2019,2022,2023]}),
                    ('HAC 14 days',{'bandwidth':14}),('HAC 56 days',{'bandwidth':56}),
                    ('Window -14 to +21',{'lead':14,'lag':21}),('Year-week controls',{'season':'week'}),
                    ('Day-of-month controls',{'season':'dom'})]
    for outcome in ['violence','partner']:
        for target in ['citywide','moderation']:
            y=daily[outcome] if target=='citywide' else series[outcome+'_gap']
            for label,kwargs in specifications:
                fit=fits[(outcome,target)] if label=='Primary' else fit_event(y,weather,**kwargs)
                r=summary_contrast(fit)
                scale=100/fit.outcome_mean if target=='citywide' else 1
                rows.append({'outcome':outcome,'target':target,'specification':label,'nobs':fit.nobs,
                             **r,**{k+'_scaled':r[k]*scale for k in ['estimate','se','lower','upper']}})
            # Selected, fully separated onsets: explicit changed target population.
            try:
                fit,n=isolated_sensitivity(y,weather)
                r=summary_contrast(fit)
                scale=100/daily[outcome].mean() if target=='citywide' else 1
                rows.append({'outcome':outcome,'target':target,'specification':f'Isolated windows ({n} waves)','nobs':fit.nobs,**r,
                             **{k+'_scaled':r[k]*scale for k in ['estimate','se','lower','upper']}})
            except ValueError as exc:
                rows.append({'outcome':outcome,'target':target,'specification':'Isolated windows','failure':str(exc)})
            print('Sensitivity complete',outcome,target,flush=True)
        for label,options in [('Radius 250 m',{'radius':250}),('Radius 1000 m',{'radius':1000}),
                              ('Local parks only',{'local':True}),('Exclude park interiors',{'outside':True}),
                              ('Equal police-area weights',{'equal_weights':True})]:
            mod,base=moderation_series(crime,outcome,drop_unsupported=True,**options)
            fit=fit_event(mod.loc[daily.index,'gap'],weather)
            r=summary_contrast(fit)
            rows.append({'outcome':outcome,'target':'moderation','specification':label,'nobs':fit.nobs,'areas':base.area.nunique(),**r,
                         **{k+'_scaled':r[k] for k in ['estimate','se','lower','upper']}})
        for label,y in [('Reported within 7 days',daily[outcome+'_prompt'])]:
            fit=fit_event(y,weather)
            r=summary_contrast(fit)
            rows.append({'outcome':outcome,'target':'citywide','specification':label,'nobs':fit.nobs,**r,
                         **{k+'_scaled':r[k]*100/fit.outcome_mean for k in ['estimate','se','lower','upper']}})
        # Poisson effect is a geometric mean rate ratio, not an OLS percent of mean.
        poisson=fit_poisson_event(daily[outcome],weather)
        r=summary_contrast(poisson)
        rows.append({'outcome':outcome,'target':'citywide','specification':'Poisson QMLE (rate ratio)','nobs':poisson.nobs,**r,
                     **{k+'_scaled':100*np.expm1(r[k]) for k in ['estimate','lower','upper']},'se_scaled':np.nan})
        daily_fit=fit_event(daily[outcome],weather,mode='daily')
        path=event_path(daily_fit,kind='hot',baseline=None)
        path['outcome']=outcome
        path.to_csv(TABLES/f'daily_hot_day_path_{outcome}.csv',index=False)
        for summary,days in [('day0',(0,)),('sum0_6',tuple(range(7)))]:
            r=summary_contrast(daily_fit,'hot',days,baseline=None,cumulative=True)
            rows.append({'outcome':outcome,'target':'daily_hot_day','specification':summary,'nobs':daily_fit.nobs,**r,
                         **{k+'_scaled':r[k]*100/daily_fit.outcome_mean for k in ['estimate','se','lower','upper']}})
        if outcome=='violence':
            fit=fit_event(daily.serious,weather)
            r=summary_contrast(fit)
            rows.append({'outcome':outcome,'target':'citywide','specification':'Serious violence only','nobs':fit.nobs,**r,
                         **{k+'_scaled':r[k]*100/fit.outcome_mean for k in ['estimate','se','lower','upper']}})
    sensitivity=pd.DataFrame(rows)
    sensitivity.to_csv(TABLES/'sensitivity.csv',index=False)
    # Leave-one-year-out fits do not stitch across omitted calendar periods.
    loo=[]
    for outcome in ['violence','partner']:
        for target in ['citywide','moderation']:
            y=daily[outcome] if target=='citywide' else series[outcome+'_gap']
            for year in range(2017,2024):
                fit=fit_event(y,weather,years=[yr for yr in range(2017,2024) if yr!=year])
                loo.append(dict(outcome=outcome,target=target,omitted_year=year,**summary_contrast(fit)))
    pd.DataFrame(loo).to_csv(TABLES/'leave_one_year_out.csv',index=False)
    bootstrap=[]
    w={'wave_+0':1/3,'wave_+1':1/3,'wave_+2':1/3,'wave_-1':-1}
    for (outcome,target),fit in fits.items():
        for block in [14,28,56]:
            bootstrap.append(dict(outcome=outcome,target=target,**block_multiplier_interval(fit,w,block_length=block)))
    pd.DataFrame(bootstrap).to_csv(TABLES/'block_multiplier.csv',index=False)
    return sensitivity

def run_all():
    crime,daily,weather=load_inputs()
    fits,paths,summary,pretests,series=run_primary(crime,daily,weather)
    diagnostics,events=run_diagnostics(crime,daily,weather,fits)
    print(summary.loc[(summary.kind=='wave')&(summary.summary=='day0_2')].to_string(index=False),flush=True)
    sensitivity=run_sensitivity(crime,daily,weather,fits,series)
    return fits,paths,summary,pretests,series,diagnostics,events,sensitivity

if __name__=='__main__':
    run_all()
