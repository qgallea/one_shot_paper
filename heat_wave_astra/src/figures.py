"""Publication figures: vector PDF/SVG plus 220-dpi PNG previews."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch,Polygon
from matplotlib.collections import PatchCollection
from matplotlib.colors import ListedColormap
from .data import ROOT,TABLES,PROCESSED,read_parks
from .events import find_spells,event_design

FIGURES=ROOT/'outputs'/'figures'
RED='#B84A32'
BLUE='#3F6591'
GREEN='#27775F'
INK='#1F2D35'
GRAY='#61717A'

def style():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':11,
                         'axes.labelsize':10,'xtick.labelsize':9,'ytick.labelsize':9,
                         'axes.spines.top':False,'axes.spines.right':False,
                         'axes.edgecolor':'#A4ADB1','axes.labelcolor':INK,'text.color':INK,
                         'xtick.color':GRAY,'ytick.color':GRAY,'axes.titleweight':'bold',
                         'figure.facecolor':'white','axes.facecolor':'white',
                         'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none',
                         'savefig.facecolor':'white'})

def save(fig,name):
    FIGURES.mkdir(parents=True,exist_ok=True)
    for ext in ['pdf','svg','png']:
        fig.savefig(FIGURES/(name+'.'+ext),dpi=220,bbox_inches='tight',pad_inches=.10)
    plt.close(fig)

def clean_axes(ax):
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='#E9EDEF',lw=.7)
    ax.tick_params(length=3)

def plot_path(ax,path,color,ylabel,title,summary=None,pre_p=None):
    x=path.event_time.to_numpy()
    ax.axvspan(-.05,2.05,color='#F5E9DB',zorder=0)
    ax.axhline(0,color='#68777D',lw=.9)
    ax.axvline(-.5,color='#899397',lw=.9,ls=(0,(4,3)))
    ax.fill_between(x,path.sim_lower,path.sim_upper,color=color,alpha=.10,lw=0,zorder=1)
    ax.errorbar(x,path.estimate,yerr=[path.estimate-path.lower,path.upper-path.estimate],fmt='o-',color=color,
                lw=1.35,markersize=3.2,elinewidth=.85,capsize=2,zorder=3)
    reference=path.loc[path.event_time==-1]
    if len(reference):
        ax.scatter([-1],[0],s=35,facecolors='white',edgecolors=color,linewidths=1.3,zorder=4)
    ax.set_xticks([-7,-5,-3,-1,0,2,4,7,10,14])
    ax.set_xlim(-7.7,14.7)
    ax.set_ylabel(ylabel)
    ax.set_title(title,loc='left',pad=34)
    if summary:
        ax.text(0,1.035,summary,transform=ax.transAxes,fontsize=9.1,color=color)
    if pre_p is not None:
        ax.text(.985,.965,f'Lead test p = {pre_p:.3f}',ha='right',va='top',transform=ax.transAxes,fontsize=8,color=GRAY,
                bbox=dict(facecolor='white',edgecolor='none',alpha=.8,pad=2))
    clean_axes(ax)

def main_figure(paths,results,pretests):
    style()
    fig,axs=plt.subplots(2,2,figsize=(11.6,7.65),sharex=True)
    fig.subplots_adjust(left=.08,right=.985,top=.815,bottom=.17,wspace=.21,hspace=.56)
    for row,outcome in enumerate(['violence','partner']):
        for col,target in enumerate(['citywide','moderation']):
            ax=axs[row,col]
            path=paths.loc[(paths.outcome==outcome)&(paths.target==target)&(paths.kind=='wave')].copy()
            result=results.loc[(results.outcome==outcome)&(results.target==target)&(results.kind=='wave')&(results.summary=='day0_2')].iloc[0]
            scale=100/result['mean'] if target=='citywide' else 1
            for key in ['estimate','lower','upper','sim_lower','sim_upper']:
                path[key]*=scale
            symbol='%' if target=='citywide' else ' pp'
            note=f"Days 0–2: {result.estimate_scaled:+.1f}{symbol}  [95% CI {result.lower_scaled:.1f}, {result.upper_scaled:.1f}]"
            pre=pretests.loc[(pretests.outcome==outcome)&(pretests.target==target)&(pretests.kind=='wave')&(~pretests.raw)].iloc[0]['p']
            name='Recorded violence' if outcome=='violence' else 'Intimate-partner assault'
            title=f"{'ABCD'[row*2+col]}   {name}"+(' · near minus farther' if target=='moderation' else ' · citywide')
            ylabel='Change (% of daily mean)' if target=='citywide' else 'Difference (baseline percentage points)'
            plot_path(ax,path,RED if target=='citywide' else GREEN,ylabel,title,note,pre)
            ax.tick_params(labelbottom=True)
            if row==1:
                ax.set_xlabel('Days relative to heatwave onset')
    fig.suptitle('Heatwave timing and violence: a rise, with uncertain park moderation',x=.08,y=.99,ha='left',fontsize=14,fontweight='bold')
    fig.text(.08,.94,'Los Angeles, 2017–2023  |  40 spells of ≥2 days with Tmax ≥32.2°C  |  Reference: day −1',fontsize=10,color=GRAY)
    fig.text(.08,.075,'Points and whiskers: estimate and pointwise 95% CI. Shading: simultaneous 95% band within each path.',fontsize=8.5,color=GRAY)
    fig.text(.08,.045,'Citywide days 0–2: Holm-adjusted p = 0.108 (violence), 0.097 (partner assault). Negative moderation indicates buffering.',fontsize=8.5,color=GRAY)
    save(fig,'figure_2_event_study')

def event_definitions(weather,events):
    style()
    fig=plt.figure(figsize=(11.5,7.2))
    grid=fig.add_gridspec(2,2,height_ratios=[1,1.1],left=.075,right=.98,bottom=.13,top=.88,hspace=.60,wspace=.25)
    ax=fig.add_subplot(grid[0,:])
    for row,year in enumerate(range(2017,2024)):
        ax.hlines(row,1,366,color='#E5E9EB',lw=5,zorder=0)
        subset=events.loc[events.onset.dt.year==year]
        for e in subset.itertuples():
            ax.broken_barh([(e.onset.dayofyear-.5,e.duration)],(row-.30,.60),facecolors=RED if e.duration>=2 else BLUE)
        n=int((subset.duration>=2).sum())
        ax.text(371,row,f'{n} spells',va='center',fontsize=9,color=GRAY)
    ax.set_yticks(range(7),[str(y) for y in range(2017,2024)])
    ax.invert_yaxis()
    starts=pd.date_range('2023-01-01','2023-12-01',freq='MS')
    ax.set_xticks(starts.dayofyear,starts.strftime('%b'))
    ax.set_xlim(0,400)
    ax.set_title('A   Observed hot-day sequences, by year',loc='left',pad=10)
    ax.spines[['left','bottom']].set_visible(False)
    ax.tick_params(length=0)
    ax.legend(handles=[Patch(facecolor=RED,label='Multi-day heatwave'),Patch(facecolor=BLUE,label='Isolated hot day')],frameon=False,ncol=2,loc='lower left',bbox_to_anchor=(.4,1.03),fontsize=9)

    ax=fig.add_subplot(grid[1,0])
    sample=weather.downtown_TMAX.loc['2020-08-10':'2020-09-12']
    days=np.arange(len(sample))
    ax.plot(days,sample,color=INK,lw=1.4,marker='o',ms=3)
    ax.axhline(32.2,color=RED,ls='--',lw=1)
    ax.text(1,32.7,'Threshold: 32.2°C',color=RED,fontsize=8.5)
    for e in events.loc[events.onset.between(sample.index.min(),sample.index.max())].itertuples():
        start=(e.onset-sample.index.min()).days
        ax.axvspan(start-.4,start+e.duration-.6,color=RED if e.duration>=2 else BLUE,alpha=.12)
        ax.annotate('onset',xy=(start,sample.loc[e.onset]),xytext=(start,45.0),fontsize=8,ha='center',arrowprops=dict(arrowstyle='-',color=GRAY,lw=.8))
    positions=[0,7,14,21,28]
    ax.set_xticks(positions,sample.index[positions].strftime('%b %d'))
    ax.set_ylim(22,46)
    ax.set_ylabel('Daily maximum temperature (°C)')
    ax.set_title('B   Real example: August–September 2020',loc='left',pad=12)
    clean_axes(ax)

    ax=fig.add_subplot(grid[1,1])
    times=np.arange(-7,15)
    selected=events.loc[events.duration>=2]
    stack=np.array([weather.downtown_TMAX.reindex(e+pd.to_timedelta(times,unit='D')).to_numpy() for e in selected.onset])
    ax.fill_between(times,np.quantile(stack,.25,axis=0),np.quantile(stack,.75,axis=0),color=RED,alpha=.13,label='Across-event interquartile range')
    ax.plot(times,stack.mean(axis=0),color=RED,lw=2,marker='o',ms=3,label='Across-event mean')
    ax.axhline(32.2,color=GRAY,ls='--',lw=.8)
    ax.axvline(-.5,color=GRAY,ls='--',lw=.8)
    ax.set_xticks([-7,-3,-1,0,2,7,14])
    ax.set_xlabel('Days relative to heatwave onset')
    ax.set_ylabel('Daily maximum temperature (°C)')
    ax.set_title('C   Exposure builds before event day zero',loc='left',pad=12)
    ax.legend(frameon=False,fontsize=8,loc='upper right')
    clean_axes(ax)
    fig.suptitle('What counts as an event?',x=.075,y=.98,ha='left',fontsize=15,fontweight='bold')
    fig.text(.075,.045,'A heatwave is a maximal run of ≥2 hot days; a one-day run is a singleton. A cool day splits events. Missing days are never bridged.',fontsize=9,color=GRAY)
    save(fig,'figure_1_event_design')

def robustness_figure(sensitivity):
    style()
    select=['Primary','Threshold 29.4 C','Threshold 35 C','At least 3 hot days','Exclude 2020-2021','Window -14 to +21','Year-week controls','Reported within 7 days','Poisson QMLE (rate ratio)']
    fig,axs=plt.subplots(1,2,figsize=(11.5,5.8),sharey=True)
    fig.subplots_adjust(left=.255,right=.98,bottom=.17,top=.81,wspace=.15)
    for ax,outcome in zip(axs,['violence','partner']):
        sub=sensitivity.loc[(sensitivity.outcome==outcome)&(sensitivity.target=='citywide')].set_index('specification').loc[select]
        for j,(label,r) in enumerate(sub.iterrows()):
            color=RED if label=='Primary' else BLUE
            ax.errorbar(r.estimate_scaled,j,xerr=[[r.estimate_scaled-r.lower_scaled],[r.upper_scaled-r.estimate_scaled]],fmt='o',color=color,capsize=3,ms=6 if label=='Primary' else 4,lw=1.2)
        ax.axvline(0,color=GRAY,lw=.9)
        ax.axhspan(-.4,.4,color='#FAEFEA',zorder=0)
        ax.set_yticks(range(len(select)),select)
        ax.set_ylim(len(select)-.65,-.65)
        ax.set_xlim(-7,20)
        ax.set_title('Recorded violence' if outcome=='violence' else 'Intimate-partner assault',loc='left',pad=15)
        ax.set_xlabel('Days 0–2 change (% of daily mean)')
        ax.grid(axis='x',color='#E9EDEF',lw=.7)
        ax.spines['left'].set_visible(False)
        ax.tick_params(axis='y',length=0)
    fig.suptitle('Positive point estimates; precision depends on the event definition',x=.07,y=.975,ha='left',fontsize=14,fontweight='bold')
    fig.text(.07,.91,'Citywide event studies, with 95% pointwise confidence intervals. All contrasts use day −1 as the reference.',fontsize=10,color=GRAY)
    fig.text(.07,.055,'Exploratory checks, without multiplicity adjustment. Poisson reports 100 × (geometric mean rate ratio − 1).',fontsize=9,color=GRAY)
    save(fig,'figure_3_robustness')

def park_sensitivity_figure(sensitivity):
    style()
    labels=['Primary','Radius 250 m','Radius 1000 m','Local parks only','Exclude park interiors','Equal police-area weights','Threshold 29.4 C','Threshold 35 C']
    fig,axs=plt.subplots(1,2,figsize=(11.5,5.3),sharey=True)
    fig.subplots_adjust(left=.25,right=.98,bottom=.17,top=.81,wspace=.15)
    for ax,outcome in zip(axs,['violence','partner']):
        sub=sensitivity.loc[(sensitivity.outcome==outcome)&(sensitivity.target=='moderation')].set_index('specification').loc[labels]
        for j,(label,r) in enumerate(sub.iterrows()):
            ax.errorbar(r.estimate_scaled,j,xerr=[[r.estimate_scaled-r.lower_scaled],[r.upper_scaled-r.estimate_scaled]],fmt='o',color=GREEN,capsize=3,ms=5 if label=='Primary' else 4,lw=1.2)
        ax.axvline(0,color=GRAY,lw=.9)
        ax.axhspan(-.4,.4,color='#EAF3EE',zorder=0)
        ax.set_yticks(range(len(labels)),labels)
        ax.set_ylim(len(labels)-.65,-.65)
        ax.set_xlim(-65,30)
        ax.set_title('Recorded violence' if outcome=='violence' else 'Intimate-partner assault',loc='left',pad=15)
        ax.set_xlabel('Near minus farther (percentage points)')
        ax.grid(axis='x',color='#E9EDEF',lw=.7)
        ax.spines['left'].set_visible(False)
        ax.tick_params(axis='y',length=0)
    fig.suptitle('The data do not establish a protective park-proximity effect',x=.07,y=.97,ha='left',fontsize=14,fontweight='bold')
    fig.text(.07,.90,'Days 0–2 relative to day −1. Negative values indicate a smaller proportional change near parks.',fontsize=10,color=GRAY)
    fig.text(.07,.052,'95% pointwise intervals. The 1000 m split has common support in 20 areas; all other spatial splits shown retain 21.',fontsize=9,color=GRAY)
    save(fig,'figure_4_park_sensitivity')

def singleton_figure(paths,results,pretests):
    style()
    fig,axs=plt.subplots(1,2,figsize=(11.5,4.5))
    fig.subplots_adjust(left=.08,right=.98,bottom=.19,top=.76,wspace=.20)
    for ax,outcome in zip(axs,['violence','partner']):
        p=paths.loc[(paths.outcome==outcome)&(paths.target=='citywide')&(paths.kind=='short')].copy()
        r=results.loc[(results.outcome==outcome)&(results.target=='citywide')&(results.kind=='short')&(results.summary=='day0_2')].iloc[0]
        for key in ['estimate','lower','upper','sim_lower','sim_upper']:
            p[key]*=100/r['mean']
        plot_path(ax,p,BLUE,'Change (% of daily mean)','Recorded violence' if outcome=='violence' else 'Intimate-partner assault',
                  f'Days 0–2: {r.estimate_scaled:+.1f}%  [95% CI {r.lower_scaled:.1f}, {r.upper_scaled:.1f}]')
        ax.set_xlabel('Days relative to the isolated hot day')
    fig.suptitle('Isolated hot days: positive estimates with wide intervals',x=.08,y=.985,ha='left',fontsize=14,fontweight='bold')
    fig.text(.08,.045,'35 singleton events. Same joint regression as the heatwave results. Whiskers: pointwise 95% CI; shading: simultaneous 95% band.',fontsize=8.7,color=GRAY)
    save(fig,'figure_A1_singletons')

def spatial_figure(crime):
    """No basemap or invented city boundary: observed location support plus parks."""
    style()
    attributes,_,geometries=read_parks()
    from pyproj import Transformer
    from shapely.ops import transform
    from shapely.geometry import box
    transformer=Transformer.from_crs(4326,26911,always_xy=True)
    # Restricted plotting extent keeps the figure focused on LA, not all county parks.
    bounds=box(-118.70,33.68,-118.12,34.37)
    patches=[]
    for g in geometries[attributes.ACCESS_TYP.eq('Open Access')]:
        clipped=g.intersection(bounds)
        if clipped.is_empty:
            continue
        g2=transform(transformer.transform,clipped)
        parts=list(g2.geoms) if hasattr(g2,'geoms') else [g2]
        for part in parts:
            if part.geom_type=='Polygon':
                patches.append(Polygon(np.asarray(part.exterior.coords)/1000,closed=True))
    c=crime.loc[(crime.date.dt.year>=2017)&crime.valid_geo]
    x,y=transformer.transform(c.lon.to_numpy(),c.lat.to_numpy())
    fig=plt.figure(figsize=(10.8,6.4))
    ax=fig.add_axes([.055,.19,.55,.70])
    ax.add_collection(PatchCollection(patches,facecolor='#BAD2B5',edgecolor='none',alpha=.9,zorder=1))
    h=ax.hexbin(x/1000,y/1000,gridsize=95,mincnt=1,bins='log',cmap='magma_r',linewidths=0,alpha=.83,rasterized=True,zorder=2)
    ax.set_aspect('equal')
    ax.set_xlim(343,401)
    ax.set_ylim(3728,3804)
    ax.set_xticks([]);ax.set_yticks([])
    ax.spines[['left','bottom']].set_visible(False)
    sx,sy=transformer.transform(-118.2911,34.0236)
    ax.scatter(sx/1000,sy/1000,marker='*',s=160,color='#FFFFFF',edgecolors=INK,linewidths=1,zorder=5)
    ax.annotate('Downtown / USC\nweather station',xy=(sx/1000,sy/1000),xytext=(sx/1000-25,sy/1000-9),ha='left',fontsize=8.3,
                arrowprops=dict(arrowstyle='-',lw=.8,color=INK),bbox=dict(fc='white',ec='none',alpha=.85,pad=1),zorder=6)
    ax.plot([347,357],[3736,3736],color=INK,lw=2)
    ax.text(352,3733.5,'10 km',ha='center',fontsize=9)
    cax=fig.add_axes([.13,.125,.43,.015])
    cbar=fig.colorbar(h,cax=cax,orientation='horizontal')
    cbar.set_label('Recorded incidents per hexagon (log scale)',fontsize=8.5)
    side=fig.add_axes([.75,.25,.23,.50])
    bins=[0,250,500,1000,2000,np.inf]
    counts=pd.cut(c.park_distance_m,bins=bins,include_lowest=True).value_counts(sort=False)
    labels=['≤250 m','250–500 m','500–1000 m','1–2 km','>2 km']
    vals=counts.to_numpy()/counts.sum()*100
    side.barh(range(5),vals,color=[GREEN,GREEN,GRAY,GRAY,GRAY],height=.6)
    side.set_yticks(range(5),labels)
    side.invert_yaxis()
    side.set_xlim(0,65)
    side.set_xlabel('Share of geocoded incidents (%)')
    side.set_title('Distance to an\nopen-access park',loc='left',fontsize=11,pad=15)
    for j,v in enumerate(vals):
        side.text(v+1,j,f'{v:.1f}%',va='center',fontsize=9)
    side.spines['left'].set_visible(False)
    side.tick_params(axis='y',length=0)
    side.text(0,-.30,'Main comparison: within 500 m\nversus farther, within police areas.',transform=side.transAxes,fontsize=8.5,color=GRAY)
    fig.suptitle('Park proximity is a location measure, not a measure of cooling',x=.055,y=.985,ha='left',fontsize=14,fontweight='bold')
    fig.text(.055,.035,'Green polygons: 2016 open-access park inventory. Hexagons: 2017–2023 incident locations, not population risk. No city boundary is implied.',fontsize=8.5,color=GRAY)
    save(fig,'figure_A2_geography')

def make_all():
    style()
    paths=pd.read_csv(TABLES/'event_paths.csv')
    results=pd.read_csv(TABLES/'main_results.csv')
    pretests=pd.read_csv(TABLES/'pretrend_tests.csv')
    sensitivity=pd.read_csv(TABLES/'sensitivity.csv')
    weather=pd.read_parquet(PROCESSED/'weather.parquet')
    events=pd.read_csv(TABLES/'event_catalogue.csv',parse_dates=['onset','end'])
    main_figure(paths,results,pretests)
    event_definitions(weather,events)
    robustness_figure(sensitivity)
    park_sensitivity_figure(sensitivity)
    singleton_figure(paths,results,pretests)
    spatial_figure(pd.read_parquet(PROCESSED/'incidents.parquet'))

if __name__=='__main__':
    make_all()
