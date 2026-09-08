"""Generate all numerical manuscript inputs directly from executed CSV outputs."""
from pathlib import Path
import json
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
T=ROOT/'outputs'/'tables'
G=ROOT/'paper'/'generated'
G.mkdir(exist_ok=True)

def esc(s):
    return str(s).replace('&',r'\&').replace('%',r'\%').replace('_',r'\_')

def pformat(p):
    return '$<0.001$' if p<.001 else f'{p:.3f}'

def main():
    r=pd.read_csv(T/'main_results.csv')
    a=json.loads((T/'analysis_diagnostics.json').read_text())
    data=json.loads((T/'data_audit.json').read_text())
    macros={'Ndays':f"{a['n_days']:,}",'Nviolence':f"{a['outcomes']['violence']['total']:,}",
            'Npartner':f"{a['outcomes']['partner']['total']:,}",'Nwaves':str(a['n_waves']),
            'Nsingletons':str(a['n_singletons']),'Nhot':str(a['n_hot_days']),
            'Noverlap':str(a['days_with_multiple_event_terms']),'Noutside':str(a['days_outside_all_windows']),
            'ViolenceMean':f"{a['outcomes']['violence']['mean']:.2f}",'PartnerMean':f"{a['outcomes']['partner']['mean']:.2f}",
            'NmissingGeo':str(data['main_geo_missing']),'PctGeo':f"{100*(1-data['main_geo_missing']/data['main_incidents']):.2f}"}
    primary=r.loc[(r.kind=='wave')&(r.summary=='day0_2')]
    for row in primary.itertuples():
        prefix=('Violence' if row.outcome=='violence' else 'Partner')+('Heat' if row.target=='citywide' else 'Park')
        for name,col in [('Est','estimate_scaled'),('Lo','lower_scaled'),('Hi','upper_scaled'),('Count','estimate'),('CountLo','lower'),('CountHi','upper'),('P','p'),('Holm','p_holm_primary')]:
            value=getattr(row,col)
            macros[prefix+name]=f'{value:.3f}' if name in ['P','Holm'] else f'{value:.2f}'
    (G/'macros.tex').write_text('\n'.join('\\newcommand{\\'+k+'}{'+v+'}' for k,v in macros.items())+'\n',encoding='utf-8')
    rows=[r'\begin{tabular}{llrrrr}',r'\toprule',r'Outcome & Contrast & Estimate & 95\% CI & $p$ & Holm $p$ \\',r'\midrule']
    for row in primary.itertuples():
        outcome='Violence' if row.outcome=='violence' else 'Partner assault'
        target=r'Citywide (\%)' if row.target=='citywide' else 'Near $-$ far (pp)'
        rows.append(f'{outcome} & {target} & {row.estimate_scaled:.2f} & [{row.lower_scaled:.2f}, {row.upper_scaled:.2f}] & {pformat(row.p)} & {pformat(row.p_holm_primary)} '+r'\\')
    rows += [r'\bottomrule',r'\end{tabular}']
    (G/'main_table.tex').write_text('\n'.join(rows),encoding='utf-8')
    annual=pd.read_csv(T/'annual_data_quality.csv').merge(pd.read_csv(T/'annual_events.csv'),on='year')
    rows=[r'\begin{tabular}{rrrrrrr}',r'\toprule',r'Year & Violence & Partner & Hot days & Spells & Singletons & Geocoded (\%) \\',r'\midrule']
    for row in annual.itertuples():
        rows.append(f'{row.year} & {row.violence:,} & {row.partner:,} & {row.hot_days} & {row.heatwaves} & {row.singletons} & {row.geocoded_percent:.2f} '+r'\\')
    rows += [r'\bottomrule',r'\end{tabular}']
    (G/'annual_table.tex').write_text('\n'.join(rows),encoding='utf-8')
    rows=[r'\begin{tabular}{lllrr}',r'\toprule',r'Outcome & Event & Window & Count contrast & 95\% CI \\',r'\midrule']
    labels={'day0':'Day 0','day0_2':'Mean, days 0--2','day0_6':'Mean, days 0--6','sum0_6':'Sum, days 0--6'}
    for row in r.loc[r.target=='citywide'].itertuples():
        outcome='Violence' if row.outcome=='violence' else 'Partner assault'
        kind='Heatwave' if row.kind=='wave' else 'Singleton'
        rows.append(f'{outcome} & {kind} & {labels[row.summary]} & {row.estimate:.2f} & [{row.lower:.2f}, {row.upper:.2f}] '+r'\\')
    rows += [r'\bottomrule',r'\end{tabular}']
    (G/'dynamic_table.tex').write_text('\n'.join(rows),encoding='utf-8')
    pre=pd.read_csv(T/'pretrend_tests.csv')
    rows=[r'\begin{tabular}{llrr}',r'\toprule',r'Outcome & Target & Relative leads $p$ & Raw leads $p$ \\',r'\midrule']
    for outcome in ['violence','partner']:
        for target in ['citywide','moderation']:
            sub=pre.loc[(pre.outcome==outcome)&(pre.target==target)&(pre.kind=='wave')].set_index('raw')
            rows.append(f"{'Violence' if outcome=='violence' else 'Partner assault'} & {target.capitalize()} & {sub.loc[False,'p']:.3f} & {sub.loc[True,'p']:.3f} "+r'\\')
    rows += [r'\bottomrule',r'\end{tabular}']
    (G/'leads_table.tex').write_text('\n'.join(rows),encoding='utf-8')
    code=pd.read_csv(T/'crime_codebook.csv')
    # Retain the exact descriptions, including negligent manslaughter (113).
    rows=[r'\begin{longtable}{rp{9.0cm}rr}',r'\toprule',r'Code & Primary-code description & Partner & Serious \\',r'\midrule\endhead']
    for row in code.itertuples():
        rows.append(f"{int(row.crm_cd)} & {esc(row.crm_cd_desc.title())} & {'Yes' if row.partner else ''} & {'Yes' if row.serious else ''} "+r'\\')
    rows += [r'\bottomrule',r'\end{longtable}']
    (G/'codebook_table.tex').write_text('\n'.join(rows),encoding='utf-8')
    sensitivity=pd.read_csv(T/'sensitivity.csv')
    for target in ['citywide','moderation']:
        left=sensitivity.loc[(sensitivity.target==target)&(sensitivity.outcome=='violence')].set_index('specification')
        right=sensitivity.loc[(sensitivity.target==target)&(sensitivity.outcome=='partner')].set_index('specification')
        rows=[r'\begin{longtable}{p{5.4cm}rr}',r'\toprule',r'Specification & Violence [95\% CI] & Partner assault [95\% CI] \\',r'\midrule\endhead']
        for label,x in left.iterrows():
            txt=f'{x.estimate_scaled:.2f} [{x.lower_scaled:.2f}, {x.upper_scaled:.2f}]'
            if label in right.index:
                z=right.loc[label]
                txt2=f'{z.estimate_scaled:.2f} [{z.lower_scaled:.2f}, {z.upper_scaled:.2f}]'
            else:
                txt2='---'
            suffix=' (20 areas)' if label=='Radius 1000 m' else ''
            rows.append(esc(label+suffix)+' & '+txt+' & '+txt2+' '+r'\\')
        rows += [r'\bottomrule',r'\end{longtable}']
        (G/f'sensitivity_{target}.tex').write_text('\n'.join(rows),encoding='utf-8')
    print('Generated manuscript macros and tables from executed results.')

if __name__=='__main__':
    main()
