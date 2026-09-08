"""Focused checks of the failure modes that matter for the empirical estimand."""
import numpy as np
import pandas as pd
import pytest
from src.events import event_design,find_spells
from src.inference import fit_ols,contrast,hac_meat,event_path

def test_spells_do_not_bridge_cool_or_missing_days():
    index=pd.date_range('2000-01-01',periods=12)
    t=pd.Series([20,33,34,20,35,20,33,np.nan,35,36,20,20],index=index)
    spells=find_spells(t)
    assert spells.duration.tolist()==[2,1,1,2]
    assert spells.complete.tolist()==[True,True,False,False]
    assert spells.onset.tolist()==list(index[[1,4,6,8]])

def test_recurrence_and_future_lead_orientation():
    index=pd.date_range('2000-01-01',periods=50)
    t=pd.Series(20.,index=index)
    t.iloc[15:17]=34
    t.iloc[20:22]=34
    X,_,_,_=event_design(t,lead=7,lag=14)
    # Five days after event 1 is onset of event 2: both terms are present.
    assert X.loc[index[20],'wave_+5']==1
    assert X.loc[index[20],'wave_+0']==1
    assert X.loc[index[14],'wave_-1']==1
    assert len(X)==50

def test_missing_weather_never_becomes_an_observed_cool_day():
    index=pd.date_range('2000-01-01',periods=70)
    t=pd.Series(20.,index=index)
    t.iloc[35]=np.nan
    _,valid,_,_=event_design(t,lead=7,lag=14)
    assert not valid.iloc[28:50].any()

def test_normalized_contrast_uses_baseline_covariance():
    from src.inference import Fit
    fit=Fit(np.array([2.,5.]),np.array([[4.,1.],[1.,9.]]),['wave_-1','wave_+0'],pd.date_range('2000',periods=1),np.zeros(1),100,2,0,10.,0.,1.)
    result=contrast(fit,{'wave_+0':1,'wave_-1':-1})
    assert result['estimate']==3
    assert result['se']==pytest.approx(np.sqrt(11))
    path=event_path(fit,simulations=1000)
    assert path.iloc[0]['se']==0
    assert path.iloc[0]['estimate']==0

def test_fwl_hac_matches_full_statsmodels_regression():
    import statsmodels.api as sm
    rng=np.random.default_rng(440)
    dates=pd.date_range('2000-01-01',periods=500)
    e=pd.DataFrame(rng.normal(size=(500,3)),index=dates,columns=['a','b','c'])
    c=pd.DataFrame({'intercept':1.,'trend':np.linspace(-1,1,500)},index=dates)
    errors=np.zeros(500)
    for i in range(1,500):
        errors[i]=.7*errors[i-1]+rng.normal()
    y=pd.Series(e.to_numpy()@np.array([1.,2.,3.])+c.to_numpy()@np.array([4.,5.])+errors,index=dates)
    ours=fit_ols(y,e,c,bandwidth=14)
    ref=sm.OLS(y,pd.concat([e,c],axis=1)).fit(cov_type='HAC',cov_kwds={'maxlags':14,'use_correction':True})
    np.testing.assert_allclose(ours.beta,ref.params.iloc[:3],atol=1e-10)
    np.testing.assert_allclose(ours.covariance,ref.cov_params().iloc[:3,:3],atol=1e-10)

def test_hac_preserves_calendar_gaps():
    scores=np.array([[1.],[0.],[0.],[2.]])
    assert hac_meat(scores,1)[0,0]==pytest.approx(5.)
    assert hac_meat(scores[[0,3]],1)[0,0]>5.
