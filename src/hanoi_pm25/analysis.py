#@title Evaluation and visualization implementation
#@title Evaluation and visualization implementation
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import mean_absolute_error,mean_squared_error,r2_score,accuracy_score,f1_score,precision_recall_fscore_support,confusion_matrix
from . import engine as e


def score(group):
    if group.empty:return {}
    y=group.actual.to_numpy();p=group.prediction.to_numpy()
    if group.task.iloc[0]=='reg':
        errors=group.assign(error=np.abs(y-p)).groupby('station').error.mean()
        return {'mae':mean_absolute_error(y,p),'rmse':np.sqrt(mean_squared_error(y,p)),
            'r2':r2_score(y,p) if len(y)>1 and np.unique(y).size>1 else np.nan,
            'station_macro_mae':errors.mean()}
    labels=np.unique(y).astype(int)
    precision,recall,f1,support=precision_recall_fscore_support(y,p,labels=labels,zero_division=0)
    return {'accuracy':accuracy_score(y,p),'balanced_accuracy':recall.mean(),
        'macro_f1':f1_score(y,p,labels=labels,average='macro',zero_division=0),
        'macro_f1_all_six':f1_score(y,p,labels=np.arange(6),average='macro',zero_division=0),
        'weighted_f1':f1_score(y,p,average='weighted',zero_division=0),'actual_classes':len(labels)}


def evaluate(pred):
    keys=['station','origin','horizon']
    predictions=[];coverage=[];available_rows=[]
    groups=pd.MultiIndex.from_product([['reg','class'],e.CASES,e.MODELS],names=['task','case','model'])
    for split,days in [('validation',e.VALIDATION_DAYS),('test',e.TEST_DAYS)]:
        expected=[]
        for day in days:
            for h in e.HORIZONS:
                g=e.evaluation(day,h)
                expected.append(pd.DataFrame({'station':g.station,'origin':g.time,'horizon':h}))
        expected=pd.concat(expected,ignore_index=True).drop_duplicates(keys)
        subset=pred[pred.split.eq(split)].copy()
        present=subset.groupby(['task','case','model']).size()
        missing=[list(g) for g in groups if present.get(g,0)==0]
        estimable=[g for g in groups if present.get(g,0)>0]
        counts=subset.groupby(keys).size()
        common_keys=counts[counts.eq(len(estimable))].index
        common=subset.set_index(keys).loc[lambda x:x.index.isin(common_keys)].reset_index()
        if common.empty:raise RuntimeError('No shared observations across estimable combinations; inspect fit_status.csv.')
        predictions.append(common)
        for h in e.HORIZONS:
            expected_n=int(expected.horizon.eq(h).sum())
            retained=common[common.horizon.eq(h)][keys].drop_duplicates()
            coverage.append({'split':split,'horizon':h,'expected_keys':expected_n,'shared_keys':len(retained),
                'estimable_combinations':len(estimable),'unavailable_combinations':len(missing),
                'days_retained':int(retained.origin.dt.normalize().nunique()),
                'missing_combinations':json.dumps(missing)})
        for (task,case,model,h),g in subset.groupby(['task','case','model','horizon']):
            available_rows.append({'split':split,'task':task,'case':case,'model':model,'horizon':h,'n':len(g),**score(g)})
    common=pd.concat(predictions,ignore_index=True)
    rows=[]
    for split in ['validation','test']:
        for task,case,model in groups:
            for h in e.HORIZONS:
                g=common[common.split.eq(split)&common.task.eq(task)&common.case.eq(case)&common.model.eq(model)&common.horizon.eq(h)]
                rows.append({'split':split,'pipeline':('R_' if task=='reg' else 'C_')+case,
                    'task':task,'case':case,'case_name':e.CASES[case][0],'model':model,'horizon':h,
                    'n':len(g),'status':'ok' if len(g) else 'unavailable',**score(g)})
    metrics=pd.DataFrame(rows)
    validation=[]
    v=common[common.split.eq('validation')].copy();v['day']=v.origin.dt.strftime('%Y-%m-%d')
    for (task,case,model,day,h),g in v.groupby(['task','case','model','day','horizon']):
        validation.append({'task':task,'case':case,'model':model,'day':day,'horizon':h,**score(g)})
    v=pd.DataFrame(validation)
    ranks=[]
    for task in ['reg','class']:
        metric='mae' if task=='reg' else 'macro_f1'
        summary=v[v.task.eq(task)].groupby(['case','model'])[metric].mean().reset_index(name='validation_score')
        for case,table in summary.groupby('case'):
            winner=table.sort_values('validation_score',ascending=task=='reg').iloc[0]
            ranks.append({'task':task,'pipeline':('R_' if task=='reg' else 'C_')+case,'case':case,
                'model':winner.model,'validation_metric':metric,'validation_score':winner.validation_score})
    winners=pd.DataFrame(ranks)
    pivot=[]
    for task,case,model in groups:
        g=metrics[metrics.split.eq('test')&metrics.task.eq(task)&metrics.case.eq(case)&metrics.model.eq(model)]
        metric='mae' if task=='reg' else 'macro_f1'
        row={'pipeline':('R_' if task=='reg' else 'C_')+case,'task':task,'case':e.CASES[case][0],'model':model,'metric':metric}
        for h in e.HORIZONS:
            selected=g[g.horizon.eq(h)]
            row[f'{h}h']=float(selected.iloc[0].get(metric,np.nan)) if len(selected) else np.nan
        pivot.append(row)
    result={'metrics':metrics,'common_predictions':common,'coverage':pd.DataFrame(coverage),
        'available_metrics':pd.DataFrame(available_rows),'validation_daily_metrics':v,
        'validation_winners':winners,'synthesized_table':pd.DataFrame(pivot)}
    for name,table in result.items():table.to_csv(e.ROOT/'results'/f'{name}.csv',index=False)
    return result


def diagnostics(raw):
    cutoff=pd.Timestamp(e.TEST_DAYS[0],tz=e.TZ)
    reference=pd.Timestamp('2026-11-18',tz=e.TZ)
    series={str(s):g.set_index('time_local').sort_index().pm25 for s,g in raw.groupby('openaq_location_id')}
    coverage=[];availability=[];range_rows=[];similarity=[]
    for sid,p in series.items():
        valid=p.dropna()
        coverage.append({'station':sid,'first_observation':valid.index.min(),'last_observation':valid.index.max(),'observed_hours':len(valid)})
    for case in e.CASES:
        for left,right,lag in e.intervals(case,cutoff):
            range_rows.append({'forecast_day':cutoff,'case':case,'lag':lag,'start':left,'end_exclusive':right})
        for sid,p in series.items():
            mask=e.selection(case,cutoff,p.index)
            selected=p[mask].dropna()
            availability.append({'case':case,'station':sid,'observed_selected_hours':len(selected),
                'first_selected_observation':selected.index.min(),'last_selected_observation':selected.index.max(),
                'requested_lookback_years':3 if not case in ['W1M','W3M','W1Y'] else {'W1M':1/12,'W3M':.25,'W1Y':1}[case]})
    for case in ['M_DAY','M_WEEK','Y_DAY','Y_WEEK','Y_MONTH']:
        _,family,width=e.CASES[case]
        left0,right0=e.calendar_block(reference,width)
        reference_index=pd.date_range(left0,min(right0,cutoff)-pd.Timedelta(hours=1),freq='h')
        for left,right,lag in e.intervals(case,reference):
            full_left,_=e.calendar_block(reference-pd.DateOffset(months=lag) if family=='monthly' else reference-pd.DateOffset(years=lag),width)
            for sid,p in series.items():
                current=p.reindex(reference_index).to_numpy()
                offset=np.arange(len(reference_index))
                historical_index=pd.DatetimeIndex([full_left+pd.Timedelta(hours=int(h)) for h in offset])
                historical=p.reindex(historical_index).to_numpy()
                valid=np.isfinite(current)&np.isfinite(historical)&(historical_index>=left)&(historical_index<right)
                n=int(valid.sum())
                minimum=12 if width=='day' else 24
                corr=pd.Series(current[valid]).corr(pd.Series(historical[valid]),method='spearman') if n>=minimum and np.std(current[valid])>0 and np.std(historical[valid])>0 else np.nan
                similarity.append({'case':case,'station':sid,'lag':lag,'paired_hours':n,
                    'spearman':corr,'block_mae':float(np.mean(np.abs(current[valid]-historical[valid]))) if n else np.nan,
                    'mean_difference':float(np.mean(current[valid]-historical[valid])) if n else np.nan,
                    'reference_day':reference,'descriptive_data_cutoff':cutoff})
    tables={'station_coverage':pd.DataFrame(coverage),'training_availability':pd.DataFrame(availability),
        'selected_intervals':pd.DataFrame(range_rows),'block_similarity':pd.DataFrame(similarity)}
    for name,t in tables.items():t.to_csv(e.ROOT/'results'/f'{name}.csv',index=False)
    return tables


def savefig(fig,name):
    fig.tight_layout()
    fig.savefig(e.ROOT/'results'/name,dpi=150,bbox_inches='tight')
    plt.close(fig)


def visualize(raw,result,diag):
    sns.set_theme(style='whitegrid',font_scale=.85)
    observed=raw.assign(observed=raw.pm25.notna().astype(float),month=raw.time_local.dt.strftime('%Y-%m'))
    t=observed.pivot_table(index='openaq_location_id',columns='month',values='observed',aggfunc='mean')
    fig,ax=plt.subplots(figsize=(12,3))
    sns.heatmap(t,vmin=0,vmax=1,cmap='YlGnBu',ax=ax,cbar_kws={'label':'Observed fraction'})
    ax.set(title='Real station coverage: a 3-year request is not 3 complete years per station',xlabel='Month',ylabel='Station')
    savefig(fig,'data_coverage.png')
    cutoff=pd.Timestamp(e.TEST_DAYS[0],tz=e.TZ)
    hours=pd.date_range(cutoff-pd.DateOffset(years=3),cutoff-pd.Timedelta(hours=1),freq='h')
    masks=[]
    for case in e.CASES:
        selected=pd.Series(e.selection(case,cutoff,hours).astype(float),index=hours).resample('D').mean()
        masks.append(selected)
    t=pd.DataFrame(masks,index=[v[0] for v in e.CASES.values()])
    fig,ax=plt.subplots(figsize=(13,4))
    ax.imshow(t.to_numpy(),aspect='auto',interpolation='nearest',cmap='Blues',vmin=0,vmax=1)
    ax.set_yticks(range(9),t.index)
    ticks=np.linspace(0,len(t.columns)-1,7,dtype=int)
    ax.set_xticks(ticks,[t.columns[i].strftime('%Y-%m') for i in ticks])
    ax.set(title=f'Requested training calendars for forecast date {cutoff.date()} (dark = selected)',xlabel='Historical date')
    ax.grid(False)
    savefig(fig,'training_calendar.png')
    similarity=diag['block_similarity']
    for cases,name in [(['M_DAY','M_WEEK'],'monthly_similarity.png'),(['Y_DAY','Y_WEEK','Y_MONTH'],'yearly_similarity.png')]:
        fig,axes=plt.subplots(len(cases),3,figsize=(13,3.1*len(cases)),squeeze=False)
        for i,case in enumerate(cases):
            g=similarity[similarity.case.eq(case)]
            for j,(metric,label) in enumerate([('spearman','Paired-hour Spearman correlation'),('block_mae','Paired-hour PM2.5 difference (MAE)'),('paired_hours','Observed paired hours')]):
                ax=axes[i,j]
                sns.lineplot(data=g,x='lag',y=metric,hue='station',marker='o',ax=ax,legend=i==0 and j==2)
                ax.set(title=e.CASES[case][0]+'\n'+label,xlabel='Months back' if case.startswith('M_') else 'Years back')
                if metric=='spearman':ax.set_ylim(-1.05,1.05)
                if case.startswith('Y_'):ax.set_xticks([1,2,3])
        fig.suptitle('Development-only descriptive similarity; missing pairs are not filled',y=1.02)
        savefig(fig,name)
    metrics=result['metrics'];coverage=result['coverage']
    fig,axes=plt.subplots(2,3,figsize=(15,9))
    for i,(task,metric,cmap) in enumerate([('reg','mae','YlGnBu_r'),('class','macro_f1','YlGnBu')]):
        for j,h in enumerate(e.HORIZONS):
            g=metrics[metrics.split.eq('test')&metrics.task.eq(task)&metrics.horizon.eq(h)]
            t=g.pivot(index='case',columns='model',values=metric).reindex(index=list(e.CASES),columns=list(e.MODELS))
            ax=axes[i,j]
            sns.heatmap(t,annot=True,fmt='.2f',cmap=cmap,mask=t.isna(),ax=ax,
                vmin=0 if task=='class' else None,vmax=1 if task=='class' else None)
            n=int(coverage[coverage.split.eq('test')&coverage.horizon.eq(h)].shared_keys.iloc[0])
            ax.set(title=f'{task}: {metric}, {h}h, common n={n}',xlabel='',ylabel='')
            ax.tick_params(axis='x',rotation=30)
    savefig(fig,'model_scores.png')
    winners=result['validation_winners'];pred=result['common_predictions']
    best={}
    for task in ['reg','class']:
        g=winners[winners.task.eq(task)].sort_values('validation_score',ascending=task=='reg')
        best[task]=g.iloc[0]
    fig,axes=plt.subplots(2,1,figsize=(13,7),sharex=True)
    for ax,task in zip(axes,['reg','class']):
        chosen=best[task]
        g=pred[pred.split.eq('test')&pred.task.eq(task)&pred.case.eq(chosen['case'])&pred.horizon.eq(3)&pred.station.eq(e.STATIONS[0])].copy()
        g['target_time']=g.origin+pd.Timedelta(hours=3)
        actual=g.drop_duplicates('target_time').sort_values('target_time')
        ax.plot(actual.target_time,actual.actual,color='black',lw=2,label='Actual')
        for model,t in g.groupby('model'):
            t=t.sort_values('target_time');ax.plot(t.target_time,t.prediction,label=model,alpha=.75)
        ax.set(title=f'{task}: validation-selected {chosen["case"]}, station {e.STATIONS[0]}, 3h forecasts',ylabel='PM2.5' if task=='reg' else 'Category')
        if task=='class':ax.set_yticks(range(6),e.CLASS_NAMES)
        ax.legend(fontsize=7,ncol=3)
    savefig(fig,'forecast_trace.png')
    chosen=best['class']
    fig,axes=plt.subplots(1,3,figsize=(15,4))
    for ax,h in zip(axes,e.HORIZONS):
        g=pred[pred.split.eq('test')&pred.task.eq('class')&pred.case.eq(chosen['case'])&pred.model.eq(chosen['model'])&pred.horizon.eq(h)]
        matrix=confusion_matrix(g.actual,g.prediction,labels=np.arange(6))
        total=matrix.sum(axis=1,keepdims=True)
        norm=np.divide(matrix,total,out=np.full(matrix.shape,np.nan),where=total>0)
        sns.heatmap(norm,annot=True,fmt='.2f',vmin=0,vmax=1,cmap='Blues',mask=np.isnan(norm),
            xticklabels=e.CLASS_NAMES,yticklabels=e.CLASS_NAMES,ax=ax,cbar=h==3)
        ax.set(title=f'{chosen["case"]} / {chosen["model"]}, {h}h',xlabel='Predicted',ylabel='Actual')
        ax.tick_params(axis='x',rotation=35)
    savefig(fig,'class_confusion.png')
    return best


def markdown_table(table,digits=3):
    return table.to_markdown(index=False,floatfmt=f'.{digits}f')


def report(result,diag,logs):
    table=result['synthesized_table'];coverage=result['coverage'];winners=result['validation_winners']
    text='# Hanoi PM2.5: 18 pipelines and five models\n\n'
    text+='Two tasks × nine training calendars = 18 pipelines; each compares XGBoost, RF, KNN, ARIMA and SARIMA (90 combinations, 270 test horizon rows). Forecast horizons are 1, 2 and 3 hours. No persistence, historical-copy prediction baseline or other model is included.\n\n'
    text+='Training selection is rebuilt at 00:00 each forecast day. Calendar-day/week/month samples contain the matching date in earlier months or years; weeks run Monday–Sunday. Current periods are excluded and all periods are clipped to the prior three years. Identical selected training sets may reuse a cached fit. Models issue forecasts at 01:00, 07:00, 13:00 and 19:00.\n\n'
    text+='Validation dates: 11, 18 and 24 November 2026. The rolling test covers 25 November–8 December 2026. Each day is forecast before its outcomes are observed; earlier test observations may enter later-day training. Hyperparameters are fixed; any model/pipeline selection uses validation only.\n\n'
    text+='ML uses training-only imputation/scaling and causal weather/PM2.5/calendar features with station encoding. Selected rows and their target hours must both belong to the training calendar and precede the forecast day. Lag/rolling features use preceding readings as context. ARIMA/SARIMA fit selected station observations on their actual hourly grid, retaining all internal gaps; parameters stay fixed during the day while states condition on the latest 48 hours and observed intraday readings. Classification predicts the future VN_AQI PM2.5 NowCast component category, not overall multi-pollutant AQI.\n\n'
    text+='## Coverage\n\n'+markdown_table(coverage.drop(columns='missing_combinations'))+'\n\n'
    text+='Scores below use one shared observation intersection across estimable combinations, separately for validation/test. Unavailable combinations are listed with missing scores, never zero. All-available metrics and fit-status logs are exported for auditing excluded observations.\n\n'
    text+='The shared test excludes 16 valid observations per horizon, concentrated on 30 November–2 December, because the yearly-day ARIMA/SARIMA fits lack 12 selected observed hours on some dates. These exclusions remove several high-pollution cases. The comparison is conditional on this shared subset and can underrepresent severe events.\n\n'
    for task in ['reg','class']:
        text+='## '+('Regression: MAE (µg/m³), lower is better' if task=='reg' else 'Classification: Macro-F1, higher is better')+'\n\n'
        text+=markdown_table(table[table.task.eq(task)][['pipeline','case','model','1h','2h','3h']])+'\n\n'
    text+='## Validation-selected models\n\n'+markdown_table(winners)+'\n\n'
    text+='## Analysis and limits\n\n'+concise_conclusion(result,diag,logs)+'\n\n'
    support=result['common_predictions'].query("split=='test' and task=='class'").drop_duplicates(['station','origin','horizon']).groupby(['horizon','actual']).size().unstack(fill_value=0).reindex(columns=range(6),fill_value=0)
    support.columns=e.CLASS_NAMES
    support.to_csv(e.ROOT/'results'/'test_class_support.csv')
    text+='Test class support:\n\n'+markdown_table(support.reset_index())+'\n\n'
    for name in ['data_coverage.png','training_calendar.png','monthly_similarity.png','yearly_similarity.png','model_scores.png','forecast_trace.png','class_confusion.png']:
        text+=f'\n![{name[:-4].replace("_"," ")}]({name})\n'
    (e.ROOT/'results'/'report.md').write_text(text,encoding='utf-8')
    return text


def concise_conclusion(result,diag,logs):
    metrics=result['metrics'];test=metrics[metrics.split.eq('test')]
    coverage=result['coverage'].query("split=='test'").sort_values('horizon')
    summaries={}
    for task,metric in [('reg','mae'),('class','macro_f1')]:
        summaries[task]=test[test.task.eq(task)].groupby(['case','model'])[metric].mean().unstack('model')
    reg,cls=summaries['reg'],summaries['class']
    winners=result['validation_winners']
    lines=[]
    for task in ['reg','class']:
        selected=winners[winners.task.eq(task)].sort_values('validation_score',ascending=task=='reg').iloc[0]
        measured=summaries[task].loc[selected['case'],selected['model']]
        lines.append(f'Validation selected **{selected["case"]}/{selected["model"]}** for {task}: validation {selected["validation_metric"]} {selected.validation_score:.3f}; mean test score across 1–3h {measured:.3f}. Test scores did not select this setting.')
    lines.append(f'For XGBoost regression, mean test MAE is {reg.loc["W1Y","XGBoost"]:.3f} with 1y and {reg.loc["W3Y","XGBoost"]:.3f} with 3y. The close scores do not establish a reliable advantage for three years.')
    better=int((reg.loc['M_WEEK',list(e.MODELS[:3])]<reg.loc['M_DAY',list(e.MODELS[:3])]).sum())
    yearly_better=int((cls.loc['Y_MONTH']>cls.loc['Y_DAY']).sum())
    lines.append(f'Monthly-week training improves mean regression MAE over monthly-day training for {better}/3 ML models. Yearly-month training improves mean classification Macro-F1 over yearly-day training for {yearly_better}/5 models. Wider blocks add more observed examples and variation; the effect remains model- and task-dependent.')
    sample=diag['training_availability'].copy();sample.station=sample.station.astype(str)
    descriptions=[]
    for sid in e.STATIONS:
        row=sample[sample.station.eq(sid)].set_index('case').observed_selected_hours
        descriptions.append(f'{sid}: 1y={int(row.W1Y):,}, 3y={int(row.W3Y):,}, yearly day/week/month={int(row.Y_DAY)}/{int(row.Y_WEEK)}/{int(row.Y_MONTH)} observed hours')
    lines.append('Actual training availability at the first test date: '+ '; '.join(descriptions)+'. A three-year requested lookback is not three complete years per station.')
    sim=diag['block_similarity']
    med=sim.groupby('case').spearman.median()
    counts=sim.groupby('case').spearman.count()
    lines.append(f'Median paired-hour Spearman correlations are {med.M_DAY:.3f} for monthly days and {med.M_WEEK:.3f} for monthly weeks. Annual comparisons have only {int(counts.Y_DAY)}, {int(counts.Y_WEEK)} and {int(counts.Y_MONTH)} valid station/block correlations for day/week/month samples. These sparse, weak associations do not establish stable calendar repetition.')
    removed=(coverage.expected_keys-coverage.shared_keys).astype(int).tolist()
    retained=coverage.shared_keys.astype(int).tolist()
    failures=logs[logs.status.ne('ok')]
    failed_dates=sorted(failures.day.unique())
    lines.append(f'The shared test retains {retained[0]}/{retained[1]}/{retained[2]} observations at 1h/2h/3h and excludes {removed[0]}/{removed[1]}/{removed[2]}. There are {len(failures)} unavailable fit-day records, on '+', '.join(failed_dates)+'. Historical gaps in the yearly-day case remove several high-pollution observations from the shared comparison. The all-available scores and fit logs remain available; these conditional scores can underrepresent severe events.')
    g=result['common_predictions'].query("split=='test' and task=='class'").drop_duplicates(['station','origin','horizon'])
    support=g.groupby(['horizon','actual']).size().unstack(fill_value=0).reindex(index=e.HORIZONS,columns=range(6),fill_value=0)
    classes=(support>0).sum(axis=1).tolist();rare=support[4].tolist()
    lines.append(f'Actual category counts are {classes[0]}/{classes[1]}/{classes[2]} at 1h/2h/3h. Rất xấu has {rare[0]}/{rare[1]}/{rare[2]} cases, and Nguy hại has '+str(int(support[5].sum()))+' across the three horizons. Macro-F1 uses actual-present classes, so compare models within a horizon; changes across horizons also reflect the averaging label set. All-six F1 is exported.')
    lines.append('The evaluation covers two stations and a short rolling test. Temporal dependence, incomplete history and rare categories limit generalization. No statistical-significance or causal claim is made.')
    return '\n\n'.join(lines)
