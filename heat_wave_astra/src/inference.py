"""OLS with explicit calendar-aware HAC and full-covariance contrasts."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
from scipy import linalg, stats
from .events import event_design

@dataclass
class Fit:
    beta: np.ndarray
    covariance: np.ndarray
    names: list[str]
    dates: pd.DatetimeIndex
    residuals: np.ndarray
    nobs: int
    nparams: int
    bandwidth: int
    outcome_mean: float
    r_squared: float
    condition_number: float
    scores: np.ndarray | None = None
    bread: np.ndarray | None = None

def calendar_controls(dates,precip,season='month',extra_weather=None):
    d=pd.DataFrame(index=dates)
    d['ym']=dates.strftime('%Y-%m')
    d['dow']=dates.dayofweek.astype(str)
    d['dom']=(dates.day-15.5)/15.5
    if season=='week':
        iso=dates.isocalendar()
        d['ym']=(iso.year.astype(str)+'-'+iso.week.astype(str)).to_numpy()
    elif season=='dom':
        d['dom_category']=dates.day.astype(str)
    elif season!='month':
        raise ValueError(season)
    d['holiday']=dates.isin(USFederalHolidayCalendar().holidays(dates.min(),dates.max())).astype(float)
    # Include actual dates too (federal calendar may move weekend holidays).
    for name,md in [('new_year','01-01'),('july4','07-04'),('halloween','10-31'),('christmas','12-25'),('new_year_eve','12-31')]:
        d[name]=(dates.strftime('%m-%d')==md).astype(float)
    d['precip_mm']=precip
    d['rain']=(np.asarray(precip)>0).astype(float)
    if extra_weather is not None:
        for name,values in extra_weather.items():
            d[name]=values
    cats=['ym','dow']+(['dom_category'] if season=='dom' else [])
    design=pd.get_dummies(d,columns=cats,drop_first=True,dtype=float).astype(float)
    design.insert(0,'intercept',1.)
    return design

def hac_meat(scores,bandwidth=28):
    """Bartlett HAC: rows must represent consecutive CALENDAR dates.

    Excluded dates carry zero scores, so excluding a year does not connect its
    two neighbors as consecutive observations. This also accommodates weather
    missingness without silently compressing the time axis.
    """
    meat=scores.T@scores
    for lag in range(1,min(bandwidth,len(scores)-1)+1):
        cross=scores[lag:].T@scores[:-lag]
        meat+=(1-lag/(bandwidth+1))*(cross+cross.T)
    return meat

def fit_ols(y,events,controls,mask=None,bandwidth=28,retain_scores=False):
    dates=y.index
    assert dates.equals(events.index) and dates.equals(controls.index)
    assert dates.equals(pd.date_range(dates.min(),dates.max(),name=dates.name))
    valid=y.notna() & events.notna().all(axis=1) & controls.notna().all(axis=1)
    if mask is not None:
        valid &= np.asarray(mask,dtype=bool)
    E=events.loc[valid].to_numpy(float)
    C=controls.loc[valid].to_numpy(float)
    Y=y.loc[valid].to_numpy(float)
    # Pivoted QR permits unused holiday/year indicators in restricted samples.
    Q,R,piv=linalg.qr(C,mode='economic',pivoting=True)
    rank=int(np.sum(np.abs(np.diag(R))>np.max(np.abs(np.diag(R)))*1e-10))
    Q=Q[:,:rank]
    Er=E-Q@(Q.T@E)
    Yr=Y-Q@(Q.T@Y)
    if np.linalg.matrix_rank(Er)<Er.shape[1]:
        raise ValueError('Event coefficients are not identified in this sample')
    bread=linalg.inv(Er.T@Er)
    beta=bread@(Er.T@Yr)
    residual=Yr-Er@beta
    scores=np.zeros((len(dates),E.shape[1]))
    scores[valid.to_numpy()]=Er*residual[:,None]
    nparams=rank+E.shape[1]
    correction=len(Y)/(len(Y)-nparams)
    covariance=bread@hac_meat(scores,bandwidth)@bread*correction
    covariance=(covariance+covariance.T)/2
    return Fit(beta,covariance,list(events.columns),dates[valid],residual,len(Y),nparams,bandwidth,float(Y.mean()),
               float(1-residual@residual/np.sum((Y-Y.mean())**2)),float(np.linalg.cond(Er)),
               scores if retain_scores else None,bread if retain_scores else None)

def fit_event(y,weather,threshold=32.2,min_duration=2,lead=7,lag=14,bandwidth=28,
              years=None,station='downtown',season='month',mode='onset',extra_weather=None,retain_scores=False):
    design,known,spells,pulses=event_design(weather[station+'_TMAX'],threshold,min_duration,lead,lag,mode)
    dates=y.index
    control=calendar_controls(dates,weather.reindex(dates)[station+'_PRCP'],season,extra_weather)
    mask=known.reindex(dates).fillna(False)
    if years is not None:
        mask &= dates.year.isin(years)
    fit=fit_ols(y,design.reindex(dates),control,mask,bandwidth,retain_scores)
    return fit

def fit_poisson_event(y,weather,threshold=32.2,min_duration=2,lead=7,lag=14,bandwidth=28):
    """Poisson QMLE; HAC sandwich does not impose equidispersion."""
    import statsmodels.api as sm
    events,known,_,_=event_design(weather.downtown_TMAX,threshold,min_duration,lead,lag)
    dates=y.index
    C=calendar_controls(dates,weather.reindex(dates).downtown_PRCP)
    E=events.reindex(dates)
    valid=y.notna() & known.reindex(dates) & C.notna().all(axis=1) & E.notna().all(axis=1)
    C=C.loc[valid].to_numpy(float)
    _,R,piv=linalg.qr(C,mode='economic',pivoting=True)
    rank=int(np.sum(np.abs(np.diag(R))>np.abs(R[0,0])*1e-10))
    X=np.column_stack([E.loc[valid],C[:,piv[:rank]]])
    Y=y.loc[valid].to_numpy(float)
    result=sm.GLM(Y,X,family=sm.families.Poisson()).fit(maxiter=100,tol=1e-10)
    assert result.converged
    mu=np.asarray(result.fittedvalues)
    bread=linalg.inv(X.T@(mu[:,None]*X))
    scores=np.zeros((len(dates),X.shape[1]))
    scores[valid.to_numpy()]=X*(Y-mu)[:,None]
    covariance=bread@hac_meat(scores,bandwidth)@bread*len(Y)/(len(Y)-X.shape[1])
    n=E.shape[1]
    return Fit(np.asarray(result.params[:n]),covariance[:n,:n],list(E.columns),dates[valid],Y-mu,len(Y),X.shape[1],bandwidth,float(Y.mean()),float('nan'),float(np.linalg.cond(X)))

def contrast(fit,weights):
    w=np.zeros(len(fit.names))
    for name,value in weights.items():
        w[fit.names.index(name)]+=value
    estimate=float(w@fit.beta)
    se=float(np.sqrt(max(0,w@fit.covariance@w)))
    p=float(2*stats.norm.sf(abs(estimate/se))) if se else float('nan')
    return {'estimate':estimate,'se':se,'lower':estimate-1.959963984540054*se,'upper':estimate+1.959963984540054*se,'p':p}

def summary_contrast(fit,kind='wave',days=(0,1,2),baseline=-1,cumulative=False):
    scale=1 if cumulative else 1/len(days)
    weights={f'{kind}_{k:+d}':scale for k in days}
    if baseline is not None:
        weights[f'{kind}_{baseline:+d}']=weights.get(f'{kind}_{baseline:+d}',0)-scale*len(days)
    return contrast(fit,weights)

def event_path(fit,kind='wave',baseline=-1,simulations=40000,seed=731):
    names=[n for n in fit.names if n.startswith(kind+'_')]
    times=[int(n.split('_')[-1]) for n in names]
    A=np.zeros((len(names),len(fit.names)))
    for row,name in enumerate(names):
        A[row,fit.names.index(name)]=1
        if baseline is not None:
            A[row,fit.names.index(f'{kind}_{baseline:+d}')]-=1
    beta=A@fit.beta
    covariance=A@fit.covariance@A.T
    se=np.sqrt(np.maximum(0,np.diag(covariance)))
    active=se>1e-12
    correlation=covariance[np.ix_(active,active)]/np.outer(se[active],se[active])
    values,vectors=np.linalg.eigh((correlation+correlation.T)/2)
    if values.min() < -1e-8:
        raise ValueError('Indefinite HAC covariance')
    # Clip machine-precision negatives only; no substantive PSD repair.
    root=vectors@np.diag(np.sqrt(np.maximum(0,values)))
    draws=np.random.default_rng(seed).standard_normal((simulations,active.sum()))@root.T
    critical=float(np.quantile(np.max(np.abs(draws),axis=1),.95))
    frame=pd.DataFrame({'event_time':times,'estimate':beta,'se':se,
                        'lower':beta-1.96*se,'upper':beta+1.96*se,
                        'sim_lower':beta-critical*se,'sim_upper':beta+critical*se,
                        'sim_critical':critical})
    return frame

def pretrend_test(fit,kind='wave',lead=7,baseline=-1,raw=False):
    times=range(-lead,0 if raw else -1)
    A=np.zeros((len(times),len(fit.names)))
    for j,k in enumerate(times):
        A[j,fit.names.index(f'{kind}_{k:+d}')]=1
        if not raw:
            A[j,fit.names.index(f'{kind}_{baseline:+d}')]-=1
    b=A@fit.beta
    V=A@fit.covariance@A.T
    stat=float(b@np.linalg.solve(V,b))
    return {'statistic':stat,'df':len(times),'p':float(stats.chi2.sf(stat,len(times))),'raw':raw}

def holm(pvalues):
    p=np.asarray(pvalues,float)
    order=np.argsort(p)
    adjusted=np.minimum(1,np.maximum.accumulate(p[order]*np.arange(len(p),0,-1)))
    result=np.empty_like(adjusted)
    result[order]=adjusted
    return result

def block_multiplier_interval(fit,weights,block_length=28,draws=9999,seed=810):
    """Unrestricted Gaussian multiplier sensitivity on calendar-block scores.

    This is a score-based approximate bootstrap, not an exact randomization test.
    Normalization denominators remain fixed, as in the main analysis.
    """
    if fit.scores is None:
        raise ValueError('Fit requires retain_scores=True')
    w=np.zeros(len(fit.names))
    for name,value in weights.items():
        w[fit.names.index(name)]=value
    influence=fit.scores@(fit.bread@w)
    blocks=np.add.reduceat(influence,np.arange(0,len(influence),block_length))
    rng=np.random.default_rng(seed)
    perturb=rng.standard_normal((draws,len(blocks)))@blocks
    estimate=float(w@fit.beta)
    lo,hi=np.quantile(perturb,[.025,.975])
    return {'estimate':estimate,'lower':float(estimate-hi),'upper':float(estimate-lo),'block_length':block_length,'draws':draws}
