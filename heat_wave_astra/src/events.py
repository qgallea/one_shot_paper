"""Recurrent heat-event coding on a full daily calendar."""
from __future__ import annotations
import numpy as np
import pandas as pd

def find_spells(tmax: pd.Series, threshold=32.2):
    if not isinstance(tmax.index,pd.DatetimeIndex) or not tmax.index.is_unique:
        raise ValueError('Temperature must have a unique DatetimeIndex')
    expected=pd.date_range(tmax.index.min(),tmax.index.max())
    if not tmax.index.equals(expected.rename(tmax.index.name)):
        raise ValueError('Temperature calendar must be consecutive and sorted')
    hot=(tmax>=threshold).to_numpy()
    starts=np.flatnonzero(hot & ~np.r_[False,hot[:-1]])
    ends=np.flatnonzero(hot & ~np.r_[hot[1:],False])
    rows=[]
    for start,end in zip(starts,ends):
        # A missing/censored adjacent observation makes run length ambiguous.
        complete=start>0 and end<len(tmax)-1 and pd.notna(tmax.iloc[start-1]) and pd.notna(tmax.iloc[end+1])
        rows.append({'onset':tmax.index[start],'end':tmax.index[end], 'duration':int(end-start+1),
                     'max_tmax':float(tmax.iloc[start:end+1].max()),'complete':complete})
    return pd.DataFrame(rows,columns=['onset','end','duration','max_tmax','complete'])

def event_design(tmax, threshold=32.2, min_duration=2, lead=7, lag=14, mode='onset'):
    """No row duplication; additive event-time pulses allow overlapping events.

    For min_duration>2, 'short' includes runs shorter than the minimum. In the
    primary min_duration=2 analysis it is exactly the singleton category.
    Missing weather invalidates the full affected lead/lag window, with a margin
    for determining the run category. It is never coded as a cool day.
    """
    spells=find_spells(tmax,threshold)
    pulses=pd.DataFrame(0.,index=tmax.index,columns=['short','wave'])
    for row in spells.itertuples():
        if row.complete:
            pulses.loc[row.onset,'wave' if row.duration>=min_duration else 'short']=1.
    if mode=='daily':
        pulses=pd.DataFrame({'hot':np.where(tmax.notna(),(tmax>=threshold).astype(float),np.nan)},index=tmax.index)
    elif mode!='onset':
        raise ValueError(mode)
    columns={f'{kind}_{k:+d}':pulses[kind].shift(k) for kind in pulses for k in range(-lead,lag+1)}
    design=pd.DataFrame(columns,index=tmax.index)
    # Require known weather over the response window. At its right edge a hot
    # day's category must be observed through the end of its maximal run.
    valid=tmax.notna().copy()
    for shift in range(-lead-min_duration,lag+2):
        valid &= tmax.notna().shift(shift,fill_value=False)
    for row in spells.loc[~spells.complete].itertuples():
        valid.loc[row.onset-pd.Timedelta(days=lead):row.end+pd.Timedelta(days=lag)]=False
    return design,valid,spells,pulses

def support_table(tmax, start='2017-01-01',end='2023-12-31',threshold=32.2,min_duration=2,lead=7,lag=14):
    design,valid,spells,pulses=event_design(tmax,threshold,min_duration,lead,lag)
    index=design.loc[start:end].index
    usable=valid.loc[index]
    rows=[]
    for kind in pulses:
        for k in range(-lead,lag+1):
            rows.append({'kind':kind,'event_time':k,'contributing_onsets':int(design.loc[index,f'{kind}_{k:+d}'][usable].sum())})
    return pd.DataFrame(rows)
