"""Audit refreshed forecasts and select the final method on validation only."""
from pathlib import Path
import json
import sys
import numpy as np
import pandas as pd
from hanoi_pm25 import engine as e
from hanoi_pm25.analysis import score

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/updated'
KEYS=['split','station','origin','horizon']


def load_predictions():
    days=[str(d.date()) for d in pd.date_range('2026-11-11','2026-12-08')]
    required={f'ml_{case}_{day}.csv' for case in e.CASES for day in days}
    required.update(f'ts_{case}_{model}_{station}.csv' for case in e.CASES
                    for model in ('ARIMA','SARIMA') for station in e.STATIONS)
    missing=required-{p.name for p in (OUT/'jobs').glob('*.csv')}
    if missing: raise RuntimeError(f'{len(missing)} incomplete forecast jobs; finish refitting before analysis.')
    parts=[]
    for pattern in ('ml_*.csv','ts_*.csv'):
        for p in sorted((OUT/'jobs').glob(pattern)):
            if 'status_' in p.name: continue
            try: parts.append(pd.read_csv(p,dtype={'station':str}))
            except pd.errors.EmptyDataError: pass
    pred=pd.concat(parts,ignore_index=True)
    pred['origin']=pd.to_datetime(pred.origin,utc=True).dt.tz_convert(e.TZ)
    identity=KEYS+['task','case','model']
    assert not pred.duplicated(identity).any()
    assert pred.groupby(KEYS+['task']).actual.nunique().eq(1).all()
    assert pred[pred.task.eq('reg')].prediction.ge(0).all()
    assert pred[pred.task.eq('class')].prediction.isin(range(6)).all()
    assert pred.groupby(['case','model']).ngroups==54
    return pred


def metrics(pred):
    rows=[]
    for (split,task,case,model,h),g in pred.groupby(['split','task','case','model','horizon']):
        rows.append({'split':split,'task':task,'case':case,'model':model,'horizon':h,'n':len(g),**score(g)})
    return pd.DataFrame(rows)


def main():
    pred=load_predictions()
    counts=pred.groupby(KEYS).size()
    common_index=counts[counts.eq(108)].index
    common=pred.set_index(KEYS).loc[lambda t:t.index.isin(common_index)].reset_index()
    assert len(common)>0
    primary=metrics(common);available=metrics(pred)
    assert primary.groupby(['split','horizon']).n.nunique().eq(1).all()
    expected={}
    e.ROOT=OUT
    e.load_data(ROOT/'data/raw/hanoi_station_history_for_experiments.csv')
    validation=[str(d.date()) for d in pd.date_range('2026-11-11','2026-11-24')]
    coverage=[]
    for split,days in [('validation',validation),('test',e.TEST_DAYS)]:
        for h in e.HORIZONS:
            n=sum(len(e.evaluation(day,h)) for day in days)
            retained=common[common.split.eq(split)&common.horizon.eq(h)][KEYS].drop_duplicates()
            coverage.append({'split':split,'horizon':h,'expected':n,'shared':len(retained),'excluded':n-len(retained),
                             'days':retained.origin.dt.normalize().nunique()})
    selected=[]
    for task,metric in [('reg','mae'),('class','macro_f1')]:
        val=primary[primary.split.eq('validation')&primary.task.eq(task)].groupby(['case','model'])[metric].mean()
        pair=val.idxmin() if task=='reg' else val.idxmax()
        selected.append({'task':task,'case':pair[0],'model':pair[1],'metric':metric,'validation_score':float(val.loc[pair])})
    primary_selected=selected[0]
    # A single deployed concentration path provides both final outputs.
    chosen=pred[pred.case.eq(primary_selected['case'])&pred.model.eq(primary_selected['model'])].copy()
    chosen_common=common[common.case.eq(primary_selected['case'])&common.model.eq(primary_selected['model'])].copy()
    baseline=[]
    for split,days in [('validation',validation),('test',e.TEST_DAYS)]:
        for day in days:
            for h in e.HORIZONS:
                for r in e.evaluation(day,h).itertuples():
                    b={'split':split,'station':r.station,'origin':r.time,'horizon':h,'case':'reference','model':'Persistence'}
                    baseline.extend([{**b,'task':'reg','actual':getattr(r,f'reg_{h}'),'prediction':r.pm25},
                                     {**b,'task':'class','actual':getattr(r,f'class_{h}'),'prediction':r.current_class}])
    baseline=pd.DataFrame(baseline)
    base_common=baseline.set_index(KEYS).loc[lambda t:t.index.isin(common_index)].reset_index()
    full_final=metrics(chosen);common_final=metrics(chosen_common)
    logs=pd.concat([pd.read_csv(p) for pattern in ('ml_status_*.csv','ts_status_*.csv') for p in (OUT/'jobs').glob(pattern)],ignore_index=True)
    # Daily-block paired bootstrap: all horizon/station observations in a day stay together.
    reg=chosen_common.query("split=='test' and task=='reg'").assign(error=lambda x:(x.actual-x.prediction).abs())
    base=base_common.query("split=='test' and task=='reg'").assign(error=lambda x:(x.actual-x.prediction).abs())
    def daily(g): return g.assign(day=g.origin.dt.strftime('%Y-%m-%d')).groupby('day').error.agg(['sum','count'])
    model_day=daily(reg);base_day=daily(base).reindex(model_day.index)
    assert model_day['count'].equals(base_day['count'])
    rng=np.random.default_rng(42);draw=rng.integers(0,len(model_day),(5000,len(model_day)))
    skill=1-model_day['sum'].to_numpy()[draw].sum(axis=1)/base_day['sum'].to_numpy()[draw].sum(axis=1)
    uncertainty={'paired_days':len(model_day),'bootstrap_replicates':5000,
                 'skill':float(1-model_day['sum'].sum()/base_day['sum'].sum()),
                 'skill_ci_low':float(np.quantile(skill,.025)),'skill_ci_high':float(np.quantile(skill,.975)),
                 'days_better':int((model_day['sum']<base_day['sum']).sum())}
    alerts=[]
    for label,g in [('final',chosen_common.query("split=='test' and task=='reg'")),('persistence',base)]:
        actual=g.actual.ge(80);alarm=g.prediction.ge(80)
        tp=int((actual&alarm).sum());fn=int((actual&~alarm).sum());fp=int((~actual&alarm).sum())
        alerts.append({'method':label,'threshold':80,'hits':tp,'misses':fn,'false_alarms':fp,
                       'pod':tp/(tp+fn) if tp+fn else np.nan,'far':fp/(tp+fp) if tp+fp else np.nan,
                       'csi':tp/(tp+fn+fp) if tp+fn+fp else np.nan})
    support=chosen_common.query("split=='test' and task=='class'").groupby(['horizon','actual']).size().unstack(fill_value=0).reindex(index=e.HORIZONS,columns=range(6),fill_value=0)
    tables={'predictions':pred,'common_predictions':common,'metrics':primary,'available_metrics':available,
            'coverage':pd.DataFrame(coverage),'selected':pd.DataFrame(selected),'final_metrics':common_final,
            'final_available_metrics':full_final,'persistence_metrics':metrics(base_common),'fit_status':logs,
            'alert_metrics':pd.DataFrame(alerts),'class_support':support.reset_index(),
            'persistence_predictions':baseline}
    for name,t in tables.items(): t.to_csv(OUT/f'{name}.csv',index=False)
    (OUT/'uncertainty.json').write_text(json.dumps(uncertainty,indent=2))
    summary={'primary_selection':primary_selected,'secondary_category_optimum':selected[1],
             'xgb':json.loads((OUT/'chosen_xgb.json').read_text()),'uncertainty':uncertainty,
             'failures':int(logs.status.ne('ok').sum()),'prediction_rows':len(pred),'common_rows':len(common)}
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2))
    import platform, sklearn, statsmodels, xgboost
    (OUT/'environment.json').write_text(json.dumps({'python':platform.python_version(),'numpy':np.__version__,
                'pandas':pd.__version__,'sklearn':sklearn.__version__,'statsmodels':statsmodels.__version__,
                'xgboost':xgboost.__version__},indent=2))
    print(json.dumps(summary,indent=2));print(pd.DataFrame(coverage).to_string(index=False))


if __name__=='__main__': main()
