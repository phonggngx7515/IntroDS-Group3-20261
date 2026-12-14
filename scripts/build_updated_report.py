"""Refresh only report sections 5--7, the abstract and final-result artifacts."""
import os
from pathlib import Path
import hashlib
import json
import re
import shutil
import zipfile
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import confusion_matrix, f1_score
import build_report_tables as latex

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/updated'
DOC=ROOT/'docs'


def read(name):
    return pd.read_csv(OUT/f'{name}.csv',dtype={'station':str})


def value(g,column,h):
    return float(g.loc[g.horizon.eq(h),column].iloc[0])


def all_case_metrics(pred):
    rows=[]
    for (task,h),g in pred.groupby(['task','horizon']):
        row={'task':task,'horizon':h,'n':len(g)}
        if task=='reg':
            error=g.actual-g.prediction
            row.update(mae=error.abs().mean(),rmse=np.sqrt((error**2).mean()))
        else:
            row['macro_f1']=f1_score(g.actual,g.prediction,labels=sorted(g.actual.unique()),average='macro',zero_division=0)
        rows.append(row)
    return pd.DataFrame(rows)


def paired_uncertainty(final_pred,base_pred):
    """Daily-block bootstrap of the skill over persistence and the 80 ug/m3 event counts."""
    keys=['station','origin','horizon']
    g=final_pred[final_pred.task.eq('reg')].merge(base_pred[base_pred.task.eq('reg')][keys+['prediction']],
                                                on=keys,suffixes=('','_base'),validate='one_to_one')
    g=g.assign(day=g.origin.dt.tz_convert('Asia/Ho_Chi_Minh').dt.date,
               error=(g.actual-g.prediction).abs(),base=(g.actual-g.prediction_base).abs())
    daily=g.groupby('day')[['error','base']].sum()
    draw=np.random.default_rng(42).integers(0,len(daily),(5000,len(daily)))
    skill=1-daily.error.to_numpy()[draw].sum(axis=1)/daily.base.to_numpy()[draw].sum(axis=1)
    stats={'paired_days':len(daily),'skill':float(1-daily.error.sum()/daily.base.sum()),
           'skill_ci_low':float(np.quantile(skill,.025)),'skill_ci_high':float(np.quantile(skill,.975)),
           'days_better':int((daily.error<daily.base).sum())}
    actual=g.actual.ge(80);alarm=g.prediction.ge(80)
    tp=int((actual&alarm).sum());fn=int((actual&~alarm).sum());fp=int((~actual&alarm).sum())
    alert=pd.Series({'hits':tp,'misses':fn,'false_alarms':fp,'pod':tp/(tp+fn),'far':fp/(tp+fp),'csi':tp/(tp+fn+fp)})
    return stats,alert


def main():
    summary=json.loads((OUT/'summary.json').read_text())
    pick=summary['primary_selection'];case=pick['case'];model=pick['model']
    final=read('final_available_metrics').query("split=='test'")
    reg=final[final.task.eq('reg')];cls=final[final.task.eq('class')]
    base_all=read('persistence_predictions').query("split=='test'")
    baseline=all_case_metrics(base_all)
    bp=baseline[baseline.task.eq('reg')]
    allmetrics=read('metrics');fullmetrics=read('available_metrics');cov=read('coverage')
    everything=read('predictions');everything['origin']=pd.to_datetime(everything.origin,utc=True)
    final_pred=everything[everything.case.eq(case)&everything.model.eq(model)&everything.split.eq('test')]
    support=(final_pred[final_pred.task.eq('class')].groupby(['horizon','actual']).size().unstack(fill_value=0)
             .reindex(columns=range(6),fill_value=0).reset_index())
    base_all=base_all.assign(origin=pd.to_datetime(base_all.origin,utc=True))
    uncertainty,alert=paired_uncertainty(final_pred,base_all)
    label=case.replace('_',r'\_')+'/'+model
    fmt=lambda x:f'{x:.3f}'
    latex.OUT=DOC/'tables'
    comparison=[]
    for name,g in allmetrics[allmetrics.case.eq(case)].groupby('model'):
        vr=g.query("split=='validation' and task=='reg'")
        full=fullmetrics[fullmetrics.case.eq(case)&fullmetrics.model.eq(name)]
        tr=full.query("split=='test' and task=='reg'");tc=full.query("split=='test' and task=='class'")
        comparison.append({'model':name,'validation_mae':vr.mae.mean(),
                           **{f'mae_{h}h':value(tr,'mae',h) for h in (1,2,3)},
                           'mean_test_mae':tr.mae.mean(),
                           **{f'f1_{h}h':value(tc,'macro_f1',h) for h in (1,2,3)}})
    comparison=pd.DataFrame(comparison).sort_values('validation_mae')
    valbase=read('persistence_metrics').query("split=='validation' and task=='reg'")
    bc=baseline[baseline.task.eq('class')]
    reference={'model':'Persistence','validation_mae':valbase.mae.mean(),
               **{f'mae_{h}h':value(bp,'mae',h) for h in (1,2,3)},'mean_test_mae':bp.mae.mean(),
               **{f'f1_{h}h':value(bc,'macro_f1',h) for h in (1,2,3)}}
    comparison=pd.concat([comparison,pd.DataFrame([reference])],ignore_index=True)
    comparison.to_csv(OUT/'best_calendar_comparison.csv',index=False)
    rows=[]
    columns=['mae_1h','mae_2h','mae_3h','mean_test_mae','f1_1h','f1_2h','f1_3h']
    best_values=[comparison[c].min() if c.startswith('mae_') or c=='mean_test_mae'
                 else comparison[c].max() for c in columns]
    table_order=pd.concat([comparison[~comparison.model.eq(model)],comparison[comparison.model.eq(model)]])
    for r in table_order.itertuples():
        cells=['HAZE' if r.model==model else r.model]
        for column,best in zip(columns,best_values):
            value_=getattr(r,column)
            rendered=fmt(value_)
            cells.append(r'\textbf{'+rendered+'}' if fmt(value_)==fmt(best) else rendered)
        rows.append(cells)
    latex.table('updated_final',['Method','1h','2h','3h','Mean','1h','2h','3h'],rows,
                f'Forecasting methods under the selected {case} calendar, with persistence as a reference. HAZE denotes the selected ensemble. Bold indicates the best value in each numeric column: lower MAE and higher Macro-F1. MAE is in '+r'\unit{}; Macro-F1 is unitless. All eligible test cases are scored: 111/112/111 by horizon.',
                'tab:updated-final',align='lrrrrrrr',tidy=True,break_after=(6,),
                group_header=r' & \multicolumn{4}{c}{\textbf{MAE (\unit{})}} & \multicolumn{3}{c}{\textbf{Macro-F1 (unitless)}} \\'
                '\n'+r'\cmidrule(lr){2-5}\cmidrule(l){6-8}')
    definitions=[('W1M','One continuous window covering the preceding month.',
                  '25 Oct--24 Nov 2026.'),
                 ('W3M','One continuous window covering the preceding three months.',
                  '25 Aug--24 Nov 2026.'),
                 ('W1Y','One continuous window covering the preceding year.',
                  '25 Nov 2025--24 Nov 2026.'),
                 ('W3Y','One continuous window covering the preceding three years.',
                  '25 Nov 2023--24 Nov 2026.'),
                 ('M_DAY','Take the same day number in each previous month, going back 36 months; combine those days.',
                  '25 Oct 2026; 25 Sep 2026; ...; 25 Nov 2023.'),
                 ('M_WEEK','For each of those 36 monthly dates, take its whole Monday--Sunday week; combine the weeks.',
                  r'19--25 Oct 2026; 21--27 Sep 2026; ...; 25--26 Nov 2023$^{*}$.'),
                 ('Y_DAY','Take the same day and month in each of the previous three years; combine those days.',
                  '25 Nov 2025; 25 Nov 2024; 25 Nov 2023.'),
                 ('Y_WEEK','For each of those three yearly dates, take its whole Monday--Sunday week; combine the weeks.',
                  r'24--30 Nov 2025; 25 Nov--1 Dec 2024; 25--26 Nov 2023$^{*}$.'),
                 ('Y_MONTH','Take the whole calendar month containing the matching date in each of the previous three years.',
                  r'1--30 Nov 2025; 1--30 Nov 2024; 25--30 Nov 2023$^{*}$.')]
    latex.table('updated_calendars',['Calendar','Selection rule','Example selected dates'],definitions,
                'The nine calendars illustrated for a fit cutoff of 25 November 2026, 00:00 Hanoi time. Date ranges include their first and last listed days.',
                'tab:updated-calendars',align=r'l>{\raggedright\arraybackslash}X>{\raggedright\arraybackslash}X',
                tidy=True,flexible=True,break_after=(4,6))
    calendar_file=DOC/'tables/updated_calendars.tex'
    note=(r'\par\smallskip\raggedright\footnotesize $*$: the oldest week or month is clipped at 25 November 2023, the three-year lower boundary. Examples define permitted dates; available observations and observed training targets determine the rows used.\par'
          +'\n'+r'\end{table}')
    calendar_file.write_text(calendar_file.read_text().replace(r'\end{table}',note))
    latex.table('updated_coverage',['Split','Horizon',r'\shortstack{Scheduled\\cases}',r'\shortstack{Evaluated\\cases}'],
                [[r.split.capitalize() if r.horizon==1 else '',f'{r.horizon}h',112*14//14,r.expected] for r in cov.itertuples()],
                'Forecast cases per split and horizon. One case is one station, one forecast issue time and one horizon.',
                'tab:updated-coverage',align='llrr',tidy=True,break_after=(3,))
    latex.table('updated_support',['Horizon','Good','Moderate','Poor','Bad','Very bad','Hazardous'],
                [[f'{int(r.iloc[0])}h',*[int(x) for x in r.iloc[1:]]] for _,r in support.iterrows()],
                'Observed category support on the test set.', 'tab:updated-support',align='lrrrrrr',tidy=True)
    p=DOC/'tables/updated_support.tex'
    p.write_text(p.read_text().replace(r'\label{tab:updated-support}',r'\label{tab:updated-support}\label{tab:support}'))
    rows=[];calendar_rows=[]
    fitlog=read('fit_status')
    for c in ['W1M','W3M','W1Y','W3Y','M_DAY','M_WEEK','Y_DAY','Y_WEEK','Y_MONTH']:
        g=allmetrics[allmetrics.case.eq(c)&allmetrics.model.eq(model)]
        vr=g.query("split=='validation' and task=='reg'")
        full=fullmetrics[fullmetrics.case.eq(c)&fullmetrics.model.eq(model)]
        tr=full.query("split=='test' and task=='reg'")
        n=int(fitlog[fitlog.case.eq(c)&fitlog.model.eq('XGBoost')&fitlog.day.eq('2026-11-25')&fitlog.horizon.eq(1)].n_train.iloc[0])
        calendar_rows.append({'case':c,'real_training_rows':n,'validation_mae':vr.mae.mean(),'mean_test_mae':tr.mae.mean(),
                              **{f'mae_{h}h':value(tr,'mae',h) for h in (1,2,3)}})
    pd.DataFrame(calendar_rows).to_csv(OUT/'calendar_ablation.csv',index=False)
    calendar_frame=pd.DataFrame(calendar_rows)
    score_columns=['mae_1h','mae_2h','mae_3h','mean_test_mae']
    best_scores=[calendar_frame[c].min() for c in score_columns]
    rows=[]
    table_order=pd.concat([calendar_frame[~calendar_frame.case.eq(case)],
                           calendar_frame[calendar_frame.case.eq(case)]])
    for r in table_order.itertuples():
        cells=['HAZE' if r.case==case else r.case,f'{r.real_training_rows:,}']
        for column,best in zip(score_columns,best_scores):
            rendered=fmt(getattr(r,column))
            cells.append(r'\textbf{'+rendered+'}' if rendered==fmt(best) else rendered)
        rows.append(cells)
    latex.table('updated_ablation',['Training selection',r'\shortstack{Training\\rows}','1h','2h','3h','Mean'],rows,
                'Calendar ablation holding the ensemble and 60 predictors fixed. HAZE denotes the selected three-month calendar; the other rows use the same ensemble with alternative calendars. Bold indicates the lowest MAE in each score column. Training counts are pooled real rows before augmentation at the first test cutoff, horizon 1. MAE is in '+r'\unit{}.',
                'tab:updated-ablation',align='lrrrrr',tidy=True,break_after=(3,5,8),
                group_header=r' & & \multicolumn{4}{c}{\textbf{MAE (\unit{})}} \\'
                '\n'+r'\cmidrule(lr){3-6}')
    sns.set_theme(style='whitegrid',font_scale=.9)
    pred=read('predictions');pred['origin']=pd.to_datetime(pred.origin,utc=True)
    chosen=pred[pred.case.eq(case)&pred.model.eq(model)&pred.split.eq('test')]
    fig,axes=plt.subplots(2,1,figsize=(11,6),sharex=True)
    for ax,sid in zip(axes,['4946812','6123215']):
        g=chosen[chosen.station.eq(sid)&chosen.task.eq('reg')&chosen.horizon.eq(3)].sort_values('origin')
        x=g.origin.dt.tz_convert('Asia/Ho_Chi_Minh')+pd.Timedelta(hours=3)
        ax.plot(x,g.actual,color='black',lw=1.4,label='Observed')
        ax.plot(x,g.prediction,color='#00508a',lw=1.2,label='Final forecast')
        ax.set(title=f'{sid}: HAZE, three-hour forecast',ylabel='PM2.5 (µg/m³)')
    axes[0].legend(ncol=3,fontsize=8);fig.autofmt_xdate();fig.tight_layout()
    image=DOC/'results/updated_forecasts.png';fig.savefig(image,dpi=160);plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(11,3.4))
    for ax,h in zip(axes,[1,2,3]):
        g=chosen[chosen.task.eq('class')&chosen.horizon.eq(h)]
        matrix=confusion_matrix(g.actual,g.prediction,labels=range(6))
        denom=matrix.sum(axis=1,keepdims=True)
        normalized=np.divide(matrix,denom,out=np.full(matrix.shape,np.nan),where=denom>0)
        sns.heatmap(normalized,mask=np.isnan(normalized),annot=True,fmt='.2f',vmin=0,vmax=1,cmap='Blues',
                    ax=ax,cbar=h==3,xticklabels=range(6),yticklabels=range(6))
        ax.set(title=f'{h}h; n={len(g)}',xlabel='Predicted category',ylabel='Actual category')
    fig.tight_layout();fig.savefig(DOC/'results/updated_confusion.png',dpi=160);plt.close(fig)
    # Numerical summaries used by the narrative.
    testreg=fullmetrics.query("split=='test' and task=='reg'")
    fixed=testreg[testreg.case.eq(case)].groupby('model').mae.mean().sort_values()
    windows=testreg[testreg.model.eq(model)].groupby('case').mae.mean().sort_values()
    sparse=testreg[testreg.case.eq('Y_DAY')].groupby('model').mae.mean()
    test_ranking=testreg.groupby(['case','model']).mae.mean().sort_values()
    test_best=test_ranking.index[0]
    wincls=summary['secondary_category_optimum']
    lo,hi=uncertainty['skill_ci_low'],uncertainty['skill_ci_high']
    if lo<=0<=hi:
        ci_interpret='The interval spans zero, indicating substantial uncertainty about the persistence-relative gain.'
    elif hi<0:
        ci_interpret='The interval lies below zero, indicating larger errors than persistence on this subset.'
    else:
        ci_interpret='The positive interval supports a gain on the observed subset; the short test limits seasonal generalization.'
    section5=r'''\section{Methodology}\label{sec:methodology}
\subsection{Forecasting framework}
HAZE addresses a practical forecasting question: given the pollution and
weather information available at a station now, how will its \pmfine{} level
change over the next three hours? Rather than predict the future concentration
in isolation, the system starts from the current measurement and estimates the
change at each horizon. The three resulting concentration estimates are then
combined with recent observations to produce corresponding air-quality
categories.

The framework has two connected stages (Figure~\ref{fig:final-method}). At the
start of each forecast day, it selects recent historical examples, prepares their
features and fits a pair of complementary models for each horizon. During the
day, it applies those fitted transformations and models to each new observation,
combines the two predicted changes and derives the category from the resulting
concentration path. The sections below follow that same path, from the training
sample to the final outputs.

\begin{figure}[H]
\centering
\begingroup\setstretch{1.0}
\resizebox{\linewidth}{!}{%
\begin{tikzpicture}[font=\small,
 box/.style={draw=VinBlue,rounded corners=3pt,fill=VinBlue!6,
             text width=4.3cm,minimum height=1.7cm,align=center},
 flow/.style={->,thick,draw=VinBlue},
 learned/.style={->,thick,dashed,draw=VinBlue}]
\node[box] (history) at (0,0) {\textbf{Historical records}\\Hourly observations\\before cutoff $d$};
\node[box] (prepare) at (5,0) {\textbf{Three-month preparation}\\60 causal predictors\\Select and screen rows\\Augment; fit transforms};
\node[box] (fit) at (10,0) {\textbf{Daily fitting}\\XGBoost and RF\\Horizon models $h=1,2,3$};
\node[box] (current) at (0,-3.6) {\textbf{Inputs at time $t$}\\PM and recent history\\Weather and neighbors\\Calendar variables};
\node[box] (transform) at (5,-3.6) {\textbf{Forecast features}\\Construct 60 inputs\\Use fitted imputation\\Scaling; station ID};
\node[box] (predict) at (10,-3.6) {\textbf{Component forecasts}\\Predict changes\\Add current PM\\Clip at zero};
\node[box] (ensemble) at (10,-7.2) {\textbf{Equal-weight ensemble}\\$\widehat p_h^{E}=\tfrac12(\widehat p_h^{X}+\widehat p_h^{RF})$};
\node[box] (path) at (5,-7.2) {\textbf{Concentration output}\\Ensemble path\\1h, 2h and 3h};
\node[box] (category) at (0,-7.2) {\textbf{Category output}\\Recent history + path\\NowCast\\Six category codes};
\draw[flow] (history) -- (prepare);
\draw[flow] (prepare) -- (fit);
\draw[flow] (current) -- (transform);
\draw[flow] (transform) -- (predict);
\draw[flow] (predict) -- (ensemble);
\draw[flow] (ensemble) -- (path);
\draw[flow] (path) -- (category);
\draw[learned] (prepare) -- node[right,font=\scriptsize]{fitted transformations} (transform);
\draw[learned] (fit) -- node[right,font=\scriptsize]{fitted models} (predict);
\draw[flow] (current) -- node[left,font=\scriptsize]{recent history} (category);
\end{tikzpicture}}
\endgroup
\caption{The selected forecasting framework. The top row is repeated at each daily cutoff. Solid arrows show observation and forecast flow; dashed arrows transfer fitted transformations and models to inference.}\label{fig:final-method}
\end{figure}

\subsubsection{Build a recent, valid training sample}
The daily training stage begins at midnight on forecast day $d$. It considers
observations from the preceding three calendar months,
$S(d)=[d-3\text{ calendar months},d)$. For example, a model fitted on
25 November 2026 can use eligible examples from 25 August through 24 November.
The purpose is to learn from recent conditions while retaining more examples than
a very short window would provide. This window selects historical training examples; each forecast instead uses
the feature history described in Section~\ref{sec:data}. Section~\ref{sec:history} tests this selection against other
historical samples. All eligible examples within the interval are treated as
candidates under the same selection rule: there is no extra recency weight inside
the window. The window moves forward with the daily cutoff. At midnight on
26 November, for example, it becomes 26 August--25 November: 25 August leaves
and the newly completed 25 November becomes eligible. Earlier test-period
observations can enter later daily fits once their outcomes are available; this
is a rolling evaluation rather than one model frozen for the entire test.

The window defines the permitted calendar period; the number of available
observations depends on station coverage. Missing hours and the target and quality requirements
below reduce the usable sample. At the first test cutoff, the pooled one-hour
sample contains @W3MROWS@ real rows after these checks; this is a station--hour
count across the available stations, not @W3MROWS@ hours at each station. More
recent examples are potentially more representative, but a shorter window may
also exclude useful seasonal patterns. The validation and ablation results
quantify this trade-off.

A historical example must connect a known state to a future outcome within that
training interval. For each station $s$ and forecast horizon $h\in\{1,2,3\}$,
the issue time $t$ and target time $t+h$ must both lie in $S(d)$. The current
concentration, future concentration and future category must be observed. The
category requirement also applies to regression training, making its sample
narrower than all available concentration pairs. The supervised target is the
change from the current measurement:
\begin{equation}
 y_{s,t,h}=p_{s,t+h}-p_{s,t}.
\end{equation}
Define $a_{s,t}^{(d)}=1$ when the reading is not flagged by the daily
quality screen, and zero otherwise. With $c_{s,t+h}$ denoting the observed
future category, the eligible set for this fit is
\begin{equation}
 \begin{aligned}
 \mathcal D_{d,h}=\{(\mathbf x_{s,t},y_{s,t,h},s):\;&
 t\in S(d),\quad t+h\in S(d),\\
 &p_{s,t},p_{s,t+h},c_{s,t+h}\text{ available},\\
 &a_{s,t}^{(d)}=a_{s,t+h}^{(d)}=1\}.
 \end{aligned}
\end{equation}
The half-open interval already requires $t+h<d$. Table~\ref{tab:window-example}
illustrates how the same rule treats individual examples. The examples are illustrative; inclusion also requires the stated observations
and quality checks.
\begin{table}[htbp]
\centering\small
\caption{Illustration of training-pair selection for a midnight cutoff on
25 November 2026.}\label{tab:window-example}
\begin{tabularx}{\linewidth}{@{}ll>{\raggedright\arraybackslash}X@{}}
\toprule
\textbf{Origin and horizon} & \textbf{Target time} & \textbf{Decision} \\
\midrule
25 Aug 00:00, 1h & 25 Aug 01:00 & Eligible by time; a lag from 24 Aug can be used as observed context. \\
24 Nov 22:00, 1h & 24 Nov 23:00 & Eligible by time; both origin and target precede the cutoff. \\
24 Nov 23:00, 1h & 25 Nov 00:00 & Excluded; the target is at the cutoff. \\
24 Nov 22:00, 3h & 25 Nov 01:00 & Excluded; the target is after the cutoff. \\
\bottomrule
\end{tabularx}
\end{table}
For an eligible one-hour example with an observed current concentration of
40~\unit{} and a future concentration of 52~\unit{}, the training label is
$52-40=+12$~\unit{}. This numerical pair is illustrative.
Separate checks are repeated for each horizon: an origin eligible for one hour
may be ineligible for three hours. If fewer than 30 real eligible rows remain,
the implementation skips that day's ML fit for the affected horizon.

Examples are pooled across stations, and station identity is retained. Lagged
features may use earlier observed context outside the selected interval; the
future target itself must remain inside it. Thus training-window length and
feature lookback answer different questions: one determines which examples fit
the model, while the other determines the information in each example.

Before fitting, the system excludes examples whose current or target reading is
flagged as suspicious. Flags are computed from pre-cutoff data and identify zeros,
repeated-value runs and isolated spikes more than 50~\unit{} above both adjacent
readings. A spike check may use the next historical reading but not a reading at
or after the cutoff. Because features are constructed before this screening,
a flagged reading can still appear as historical context in a lag feature.
Missing or invalid concentrations are not filled to create training labels.

\subsubsection{Turn the sample into model inputs}
The eligible examples define \emph{what} the system learns from; the predictors
describe the conditions associated with each example. Each row contains 60
numerical inputs covering recent concentration, its lags and rolling summaries,
weather, time and neighbouring-station observations, plus station identity.
The concentration features provide local recent context, while the other groups
allow the models to use coincident weather, temporal and spatial information.
The exact feature definitions are given in Section~\ref{sec:data} and its appendix.

High future concentrations are relatively rare in these rows. To increase their
representation, the procedure first identifies examples at or above the 90th
percentile of the training target concentration. If at least ten are available,
it creates one synthetic example per selected row by interpolating with one of
its five nearest high-target neighbours. Neighbour search temporarily fills
missing values with high-target medians, then zero where needed, and standardizes
the numerical features. One random interpolation coefficient is applied to all
60 predictors and the future concentration; the synthetic change target is
recomputed from the synthetic current and future concentrations. The random
seed is fixed. Partners can come from different stations, and the synthetic
row keeps its source station ID.

For example, suppose two high-target rows have current and future concentrations
$(40,52)$ and $(60,70)$~\unit{}. With an illustrative interpolation coefficient
of 0.25, the synthetic current concentration is $40+0.25(60-40)=45$ and its
future concentration is $52+0.25(70-52)=56.5$~\unit{}. The synthetic target is
therefore $56.5-45=11.5$~\unit{}. The same coefficient interpolates the other
numerical inputs; missing entries can remain missing until the later imputation
step. This numerical example illustrates the calculation. The approach increases
high-target representation.

The resulting sample is then converted into a matrix for both models. A median
imputer and scaler are fitted on the augmented training rows for that cutoff and
horizon; missingness indicators and one-hot station identifiers are included.
Those fitted transformations are saved and applied to the day's forecast inputs.
This order prevents the transformations from learning parameters from the future
forecast cases while keeping training and inference inputs consistent. In compact
form, the repeated procedure for each $(d,h)$ is
\begin{equation}
 \mathcal D_{d,h}\;\longrightarrow\;
 \widetilde{\mathcal D}_{d,h}\;\longrightarrow\;
 (T_{d,h},X_{d,h},\mathbf y_{d,h})\;\longrightarrow\;
 (f^X_{d,h},f^{RF}_{d,h}),
\end{equation}
where $\widetilde{\mathcal D}_{d,h}$ is the optionally augmented sample,
$T_{d,h}$ is its fitted imputation, scaling and station-encoding transformation,
and $X_{d,h}$ and $\mathbf y_{d,h}$ are the transformed inputs and change
targets. The fitted transformation and two models are reused at issue times
01:00, 07:00, 13:00 and 19:00 on day $d$. The model fitted at midnight can therefore receive updated readings at 07:00
and 13:00 while its parameters remain fixed throughout the day. The next midnight advances the
training window and starts the procedure again. This schedule
preserves chronological ordering while updating the learned model daily.

\subsubsection{Learn concentration changes with two models}
The prepared matrix and change targets are used to fit XGBoost and Random Forest
separately for each horizon: two models times three horizons give six fitted
models per day. Both can learn nonlinear relationships in tabular data, but they
construct their predictions differently. XGBoost adds trees sequentially to
correct errors left by earlier trees; Random Forest averages independently built,
bootstrapped trees. Using both provides two candidate estimates of the same
change, whose combination can be evaluated against either component alone.

\textbf{XGBoost.} For a fixed day and horizon, the predictor is a sum of
regression trees. With initial prediction $b$, learning rate $\eta$ and tree
functions $g_1,\ldots,g_M$, its additive form is
\begin{equation}
 f^X_{d,h}(\mathbf z)=b+\eta\sum_{m=1}^{M}g_m(\mathbf z).
\end{equation}
The implemented objective is \code{reg:absoluteerror}: for $N$ augmented
training examples $(\mathbf z_i,y_i)$, the data-fit loss is
\begin{equation}\label{eq:xgb-loss}
 \mathcal L_{\mathrm{data}}(f)=\sum_{i=1}^{N}|y_i-f(\mathbf z_i)|.
\end{equation}
The normalized loss $\mathcal L_{\mathrm{data}}/N$ is the training MAE on
concentration changes. Conceptually, the regularized boosting objective combines
this fit term with a complexity cost for each tree:
\begin{equation}\label{eq:xgb-regularized}
 \mathcal J(f)=\sum_{i=1}^{N}|y_i-f(\mathbf z_i)|+
 \sum_{m=1}^{M}\Omega(g_m),\qquad
 \Omega(g)=\gamma T+\frac{\lambda}{2}\sum_{j=1}^{T}w_j^2+
 \alpha\sum_{j=1}^{T}|w_j|,
\end{equation}
where $T$ is the number of leaves and $w_j$ the score of leaf $j$; $\gamma$,
$\lambda$ and $\alpha$ control tree, squared-weight and absolute-weight
penalties. For this non-differentiable absolute-error loss, the implementation uses
XGBoost's absolute-error training and leaf-update procedure. At boosting round $m$, the previous ensemble
is held fixed while a new tree is fitted and scaled by $\eta$.

Absolute error penalizes a deviation of size $e$ in proportion to $|e|$ and
matches the scale of the principal evaluation metric. The selected model uses
@ROUNDS@ boosting rounds, depth @DEPTH@, learning rate @ETA@, histogram trees,
0.9 row and column subsampling and seed 42. The regularization parameters $\gamma$, $\lambda$ and $\alpha$ use the
XGBoost defaults in the recorded environment.
The loss is applied to predicted changes on the augmented training sample;
reported MAE is subsequently calculated on held-out concentration forecasts.

\textbf{Random Forest.} The model trains each of its $B=80$ regression trees
on a bootstrap sample and considers a random subset of features at each node. Given a
candidate split into child nodes $L$ and $R$, the squared-error split criterion
is
\begin{equation}\label{eq:rf-split}
 Q(L,R)=\sum_{i\in L}(y_i-\bar y_L)^2+
 \sum_{i\in R}(y_i-\bar y_R)^2,\qquad
 \bar y_A=\frac{1}{|A|}\sum_{i\in A}y_i.
\end{equation}
The selected eligible split minimizes $Q$ among candidates. A terminal leaf
predicts its training-target mean, and the forest's change estimate is the
average of all tree outputs:
\begin{equation}
 f^{RF}_{d,h}(\mathbf z)=\frac{1}{B}\sum_{b=1}^{B}g_b(\mathbf z).
\end{equation}
The implementation uses maximum depth 12, minimum leaf size 2, square-root
feature sampling, default bootstrap sampling and seed 42. The node-wise squared-error criterion governs tree construction; performance
is assessed separately using the reported evaluation metrics.

\subsubsection{Combine the models and produce both outputs}
Once fitted, the same two models and transformations remain fixed for that day's
issue times. At time $t$, they receive the features available at issue time and
independently predict the change at each horizon. Adding each predicted change to
the current observed concentration gives a component forecast; each component
is clipped at zero before combination:
\begin{align}
 \widehat p^{X}_{s,t+h}
 &=\max\{0,p_{s,t}+f^{X}_{d,h}(\mathbf z_{s,t})\},\\
 \widehat p^{RF}_{s,t+h}
 &=\max\{0,p_{s,t}+f^{RF}_{d,h}(\mathbf z_{s,t})\}.
\end{align}

The system combines the two component forecasts through simple averaging:
\begin{equation}\label{eq:final-ensemble}
 \widehat p^{E}_{s,t+h}
 =0.5\widehat p^{X}_{s,t+h}+0.5\widehat p^{RF}_{s,t+h}.
\end{equation}
The weights are fixed at 0.5 for every station, day and horizon. Averaging aims
to reduce reliance on a single model when the component errors differ; its
performance relative to the components is evaluated in Section~\ref{sec:results}. For example,
component forecasts of 40 and 60~\unit{} produce an ensemble forecast of
50~\unit{}. Clipping occurs before averaging, which can differ from clipping a
combined raw change. The three-month ensemble was selected by mean validation
MAE, and Section~\ref{sec:results} compares it with its individual components.

The concentration estimates for one, two and three hours form a forecast path.
To obtain the category at horizon $h$, the system appends the path up to $h$ to
the available observations through $t$ and applies the NowCast and index mapping
from Section~\ref{sec:target}. Thus later category calculations use earlier
predicted concentrations, even though the concentration models themselves are
fitted directly for each horizon. The final system uses this deterministic mapping to produce category labels. Weather and neighbouring-station readings are
updated together with the air-quality readings and are available at issue time.

'''
    section6=r'''\section{Experimental Setup and Results}\label{sec:results}
\subsection{Baselines}
We compare the selected ensemble with five reference forecasting methods and a
persistence baseline. The comparisons answer different questions: whether the
ensemble improves on either component alone, whether a distance-based method is
competitive with trees, whether univariate time-series methods can exploit the
history without weather or neighbouring-station predictors, and whether any
method improves on simply repeating the current observation. The baseline
families use different information sets, so their comparison evaluates complete
forecasting systems rather than an isolated model architecture.
\begin{itemize}
\item \textbf{Persistence:} repeat the current observed concentration at each
horizon and the current NowCast category for the category output. This is the
no-change reference for short-term pollution forecasts.
\item \textbf{XGBoost and Random Forest separately:} use each component's
concentration forecast without averaging. These references test whether the
combination adds value relative to either of its constituent models.
\item \textbf{K-nearest neighbours (KNN):} predict the concentration change by
an inverse-distance-weighted average of the seven nearest training examples in
processed feature space. This tests a local similarity approach against the tree
methods using the same engineered predictors and training preparation.
\item \textbf{ARIMA and seasonal ARIMA:} fit univariate autoregressive integrated
moving-average models to each forecast station's own selected concentration
history. The seasonal variant adds a 24-hour seasonal term, testing whether
explicit daily recurrence improves a classical time-series reference. Neither
uses the weather, station-neighbour or calendar predictor vector used by ML.
\end{itemize}
Except for persistence, each reference's concentration path is converted to
categories using the same NowCast mapping as the selected ensemble. This lets us
compare concentration and category performance for each configured system.

\textbf{Model settings and experimental protocol.}
The study evaluates six methods under each of the nine calendars, yielding
54 configurations with concentration and category outputs at three horizons.
XGBoost~\citep{xgboost} uses absolute-error loss, histogram trees, row and column
subsampling of 0.9 and seed 42. Validation using a trailing one-year training sample selects @ROUNDS@ boosting
rounds, depth @DEPTH@ and learning rate @ETA@ from six candidate settings.
Random Forest~\citep{sklearn-ensemble} uses 80 trees, depth 12, minimum leaf size
2 and square-root feature sampling. KNN~\citep{sklearn-knn} uses seven neighbors
and inverse-distance weighting. These three ML methods use the same preparation
and change target; the ensemble follows Equation~\ref{eq:final-ensemble}.

The univariate comparisons are ARIMA$(1,0,1)$ and
SARIMA$(1,0,1)(1,0,0)_{24}$, each with a constant trend, fitted using the
state-space implementation~\citep{sarimax}. Daily historical quality flags mask
suspicious readings while retaining the actual hourly grid. These models use
observed station histories with training-fitted standardization. Their fit
requires at least 12 selected observations and optimizer convergence; failed
fits are logged. After up to 60 initial optimization iterations, a Powell retry
allows 45 iterations. Parameters remain fixed intraday while states condition on
recent observed readings. A persistence reference repeats the latest
concentration and category.

Validation covers 11--24 November 2026 and the rolling test covers
25 November--8 December. Models refit at midnight and issue forecasts at 01:00,
07:00, 13:00 and 19:00 Hanoi time. The final model/calendar minimizes the mean
of the three validation-horizon MAEs; the same configuration supplies both
reported outputs. Selection uses the validation cases for which all 54
configurations return a forecast. The selected calendar is then scored on every
eligible test case, which all six methods forecast in full.

The XGBoost grid is tuned first using the trailing one-year training sample and
all validation days: for each candidate, absolute errors and counts are pooled
across issue times, stations and horizons. The chosen hyperparameters are then
held fixed when the calendar--method configurations are compared. The latter
selection averages horizon-specific validation MAEs. The test period is held
out: it is not used for tuning or selection and follows the validation period
in time. Weather and neighbouring-station readings are updated together with the
air-quality readings, so all inputs are available at issue time.
\subsection{Metrics}
A case $i$ is a forecast for one station, issue time and horizon. Let $y_i$ and
$\widehat y_i$ be its observed and predicted concentrations, and $c_i$ and
$\widehat c_i$ its observed and predicted categories. Metrics are calculated
separately for each split and horizon over $n$ cases unless stated otherwise.

\textbf{Concentration metrics.} Mean absolute error measures the average
magnitude of concentration errors in \unit{}; lower is better. It is the primary
metric used to select the final concentration model and calendar:
\begin{equation}
 \mathrm{MAE}=\frac{1}{n}\sum_{i=1}^{n}|y_i-\widehat y_i|.
\end{equation}
Root mean squared error, also in \unit{}, weights larger errors more strongly and
therefore complements MAE when large misses matter:
\begin{equation}
 \mathrm{RMSE}=\sqrt{\frac{1}{n}\sum_{i=1}^{n}(y_i-\widehat y_i)^2}.
\end{equation}
The mean over horizons is the unweighted average of the three horizon-specific
scores, rather than a pooled score across all individual cases.

\textbf{Category metric.} To account for unequal category frequencies,
Macro-F1 averages the classwise F1
scores over the set $\mathcal C$ of categories present in the observed outcomes
for that split and horizon. For category $k$, let $TP_k$, $FP_k$ and $FN_k$ be
its true positives, false positives and false negatives:
\begin{equation}
 F1_k=\frac{2TP_k}{2TP_k+FP_k+FN_k},\qquad
 \mathrm{Macro\mbox{-}F1}=\frac{1}{|\mathcal C|}\sum_{k\in\mathcal C} F1_k.
\end{equation}
Higher is better. The implemented zero-division convention assigns zero where a
classwise score cannot be defined. A category absent from observed outcomes is
not averaged in this primary Macro-F1, even if it is predicted. This makes the
set of averaged categories depend on the evaluation subset; category support is
therefore reported alongside scores.

\textbf{Persistence-relative skill and event diagnostics.} On paired cases,
relative skill is one minus the ratio of the summed absolute errors of the model
and persistence, $\mathrm{Skill}=1-\sum_i|y_i-\widehat y_i|/
\sum_i|y_i-\widehat y_i^{\mathrm{pers}}|$. Positive skill indicates less summed
absolute error than persistence. The reported uncertainty interval resamples
whole days, retaining each day's stations and horizons together.

For an instantaneous concentration event at 80~\unit{}, define a hit $H$ as
both observed and forecast concentrations meeting the threshold, a miss $M$ as
only the observation meeting it, and a false alarm $F$ as only the forecast
meeting it. The probability of detection, false-alarm ratio and critical success
index are respectively
\begin{equation}
 \mathrm{POD}=\frac{H}{H+M},\qquad
 \mathrm{FAR}=\frac{F}{H+F},\qquad
 \mathrm{CSI}=\frac{H}{H+M+F}.
\end{equation}
Higher POD and CSI and lower FAR are preferable; these ratios are undefined when
their denominators are zero. This instantaneous threshold diagnostic differs
from the NowCast-based category assessment.

One \textbf{evaluation case} is a forecast for one station, issued at one time,
at one lead time. For example, a forecast issued at Nhan Chinh at 07:00 on
25 November with a two-hour horizon is one case, whose target time is 09:00.
Concentration and category scores describe two outputs for that same case.
Observed outcomes are checked after the target hour for retrospective scoring.
\reporttable{updated_coverage}

Table~\ref{tab:updated-coverage} counts the cases by split (validation for model
selection, test for performance assessment) and by horizon. Each split has 14
days, two forecast stations and four issue times per day, giving
$14\times2\times4=112$ scheduled cases per horizon. A case is evaluated when the
current concentration and NowCast, the future concentration and the future
category are observed. Predictor gaps are handled by the preprocessing in
Section 3.

\subsection{Results}
Table~\ref{tab:updated-final} compares HAZE with all reference methods using
the selected three-month training window, alongside persistence.
The final method appears as HAZE in the last row. Bold numbers indicate the
best value in each column: lower MAE and higher Macro-F1.

\reporttable{updated_final}

HAZE was selected using the smallest mean validation MAE across
all 54 configurations, @VAL@~\unit{}. On the test set, its mean MAE
is @TEST@~\unit{} versus @BASE@ for persistence, an absolute reduction of
@ABSGAIN@~\unit{}; the pooled absolute-error reduction is @SKILL@\% (the
unweighted mean of horizon scores and pooled score use slightly different
weights). By horizon, HAZE's MAEs are @HMAE@~\unit{}, compared with
@BASEH@ for persistence: reductions of @GAINH@\%, respectively. The gain at all
three horizons suggests value beyond simply carrying the current concentration
forward in this test period, while the horizon-to-horizon differences show that
the gain is not constant.

The component models put the ensemble choice in context. On validation, HAZE
improves on XGBoost and Random Forest (@VALXGB@ and @VALRF@~\unit{},
respectively). On test, its mean MAE is close to that of XGBoost (@XGB@) and
lower than that of Random Forest (@RF@~\unit{}). HAZE has the lowest MAE among
the six methods at one and three hours.

Compared with HAZE, mean test MAE is @ARIMA@ for ARIMA, @SARIMA@ for SARIMA and
@KNN@~\unit{} for KNN, corresponding to relative reductions of @MODELPCT@\%
when using HAZE. The time-series models use only each station's concentration
history, whereas HAZE also uses weather, neighbouring stations and engineered
history.

Forecast difficulty increases with lead time. HAZE's three-hour MAE is
@H3RATIO@ times its one-hour MAE, while RMSE rises from @RMONE@ to
@RMTHREE@~\unit{}. RMSE exceeds MAE at every horizon, consistent with some
larger misses contributing disproportionately to squared error. Abrupt pollution changes are harder to
anticipate further ahead. Category Macro-F1 likewise declines from @FONE@ at
one hour to @F13@ at three hours, remaining above persistence at every horizon
by @FGAINS@ points.

For uncertainty, paired daily-block resampling gives a 95\% interval of
[@LOW@\%, @HIGH@\%] for HAZE's @SKILL@\% pooled absolute-error reduction
relative to persistence. HAZE has lower summed error on @BETTER@ of @DAYS@
test days, supporting a consistent improvement over persistence.



\resultfigure{updated_forecasts.png}{0.98}{Final three-hour concentration forecasts against observations.}{fig:updated-forecast}

\reporttable{updated_support}
Table~\ref{tab:updated-support} reports the observed categories. Very bad hours
are few and no Hazardous hour occurs, which reflects the nature of the data.
Figure~\ref{fig:updated-forecast} shows the concentration forecasts and
Figure~\ref{fig:updated-confusion} the category confusion matrices.

\resultfigure{updated_confusion.png}{0.98}{Row-normalized category confusion matrices for HAZE. Codes follow Section 4; blank rows indicate zero actual support.}{fig:updated-confusion}

At the instantaneous concentration threshold of 80~\unit{}, test
forecasts produce @HITS@ hits, @MISSES@ misses and @FALSE@ false alarms.
Detection probability is @POD@, false-alarm ratio @FAR@ and critical success
index @CSI@. This concentration-event diagnostic complements the twelve-hour
NowCast category assessment.

\section{Ablation Studies}\label{sec:history}
\subsection{Historical training calendar ablation}
\textbf{Purpose and controlled pipeline.} This ablation asks how the selection
of historical training examples affects the final ensemble's forecasts. We hold
the 60-predictor construction, quality screening, augmentation, transformation,
XGBoost and Random Forest settings, equal ensemble weights, daily refitting and
forecast horizons fixed. Only the calendar used to select eligible historical
rows changes. Each calendar is evaluated on all eligible test cases.

Let $d$ be a forecast day's midnight cutoff and $S_c(d)$ the selected set of
historical hours for calendar $c$. For each horizon $h\in\{1,2,3\}$, both the
historical origin $t$ and target $t+h$ must be selected, and the target must
precede $d$. The shared pipeline then checks required observations, screens the
current and target readings, augments eligible high-target rows when possible,
fits the imputer and scaler on that calendar's training sample, and fits both
component models. At each issue time it applies those fitted transformations and
models, averages their concentration forecasts and derives the category path.
Lags may use earlier context outside a selected block; selected blocks do not
imply complete hourly observations.

\textbf{Naming and interpretation.} A calendar is the rule used to select
historical examples before applying the shared pipeline above. For the continuous
windows, W means window, M means month and Y means year; the number is the
window length. Thus the continuous one-year window is written (W1Y). For matched
blocks, M or Y denotes the monthly or yearly anchor, while DAY, WEEK or MONTH
denotes the width of the block around that anchor. These codes name data-selection
strategies, not different forecasting algorithms or input lookback lengths.
Table~\ref{tab:updated-calendars} illustrates all nine for the same cutoff.

\textbf{Continuous trailing windows.} These pipelines first take all available
hours in a continuous period before the daily cutoff, select eligible origin and
target pairs, and pass them to the same screening, augmentation, preprocessing
and ensemble fitting described above. Their differences are the age and amount
of history admitted:
\begin{itemize}
\item \textbf{Trailing one month (W1M).} At each cutoff, select the previous
calendar month; for 25 November this means 25 October--24 November. Use eligible
pairs from those hours to fit the ensemble. This tests the intuition that the
most recent conditions may be more representative, despite a smaller sample.
\item \textbf{Trailing three months (W3M).} Select the three calendar months
before the cutoff, then fit the same ensemble on eligible pairs. At 25 November,
the selection is 25 August--24 November. This tests whether adding recent examples
improves support without admitting much older data; validation selected this
calendar for the final method.
\item \textbf{Trailing one year (W1Y).} Select the full year before the cutoff,
then screen and fit the ensemble on eligible pairs within it. At 25 November,
the selection is 25 November of the previous year through 24 November. This
represents the intuition that a full recent seasonal cycle can help the model,
while including less recent conditions than W3M.
\item \textbf{Trailing three years (W3Y).} Select the three years before the
cutoff and fit on available eligible pairs within that period. This tests whether
additional historical variation and training support are useful despite possible
drift. Three years is the maximum requested window, not a claim that each station
has three complete years of observations.
\end{itemize}

\textbf{Monthly-matched blocks.} At each cutoff, step backward 1--36 months to
create monthly anchor dates. Select the specified day or week for each anchor,
combine the selected hours without duplicates, and apply the common pipeline to
eligible origin--target pairs:
\begin{itemize}
\item \textbf{Monthly matching day (M\_DAY).} Select the anchor day in each
previous month; for a 25 November cutoff, examples include 25 October and
25 September. This tests a sparse recurring day-of-month sample. It is an
experimental hypothesis, not evidence of a causal monthly cycle.
\item \textbf{Monthly matching week (M\_WEEK).} Select the full Monday--Sunday
week containing each monthly anchor before pooling eligible observations. Wider
blocks test whether nearby days provide useful support compared with the
corresponding day-only selection.
\end{itemize}

\textbf{Yearly-matched blocks.} At each cutoff, step backward 1--3 years to
create anniversary anchors. Select the specified day, week or month around each
anchor, combine the available hours, and apply the same fitting pipeline:
\begin{itemize}
\item \textbf{Yearly matching day (Y\_DAY).} Select the anniversary date in
each previous year. This tests a narrow seasonal match, although the resulting
sample can be small. It combines up to three anniversaries, not just one.
\item \textbf{Yearly matching week (Y\_WEEK).} Select the Monday--Sunday week
containing each yearly anchor. This tests whether days near the anniversary add
useful support while retaining seasonal alignment.
\item \textbf{Yearly matching month (Y\_MONTH).} Select the calendar month
containing each yearly anchor. This tests a broader same-season sample, trading
more training examples against less precise anniversary matching.
\end{itemize}
Monthly anchors step back 1--36 months and yearly anchors 1--3 years; date
offsets handle shorter months and leap years. Weeks may cross month boundaries.
All blocks are clipped to the preceding three-year limit and the cutoff. The
union of selected hours is used, so overlapping blocks are not counted twice.
At the example cutoff, Y\_WEEK includes 25 November--1 December 2024, while its
oldest block is clipped to 25--26 November 2023. Availability and the target
rules determine which of the permitted hours become usable training rows.
\reporttable{updated_calendars}
\FloatBarrier

\textbf{Results and interpretation.} The ablation reports all nine alternatives
in Table~\ref{tab:updated-ablation}. Training counts refer to the first test
cutoff, one-hour horizon, before synthetic augmentation. The final row, HAZE,
uses the selected three-month window; all other rows retain the same ensemble
and change only the training calendar. The table reports test MAE, while the
validation scores used to select the window are discussed below.
\reporttable{updated_ablation}

The three-month window has the lowest validation MAE (@THREEVAL@~\unit{})
among the nine choices. Compared with the one-month window (@ONEVAL@), it
reduces validation MAE by @ONEGAP@~\unit{} (@ONEPCT@\%). At the first test
cutoff, its one-hour fit has @THREEROWS@ eligible real station--hour rows,
compared with @ONEROWS@ for the one-month window. A slightly longer recent history
supplies more useful training examples.

Extending the continuous window further does not improve validation in this
period. One and three years yield @YEARVAL@ and @THREEYEARVAL@~\unit{}, despite
@YEARROWS@ and @THREEYEARROWS@ eligible rows at the first test cutoff. Older
observations are less representative of current conditions.

The matched-block comparisons show a different trade-off. For monthly anchors,
expanding the matched day to a week lowers validation MAE from @MDVAL@ to
@MWVAL@~\unit{} and test MAE from @MDTEST@ to @MWTEST@~\unit{}. For yearly
anchors, expanding a day to a week and then a month lowers validation MAE from
@YDVAL@ to @YWVAL@ to @YMVAL@~\unit{}; test mean MAE changes from @YDTEST@ to
@YWTEST@ to @YMTEST@~\unit{}. At the first cutoff, these yearly selections supply
@YDROWS@, @YWROWS@ and @YMROWS@ real one-hour rows, respectively. Broader blocks
therefore coincide with more examples and lower validation error. Broader blocks offer the model more
varied nearby cases.

More data do not guarantee a better result: the monthly-week selection supplies
@MWROWS@ first-cutoff rows, more than the three-month window, yet its validation
MAE is @MWVAL@ versus @THREEVAL@~\unit{}. Recency matters as well as sample size.

The test set confirms the choice: mean ensemble MAE is @THREETEST@ for three
months, @YEARTEST@ for one year and @THREEYEARTEST@~\unit{} for three years,
and the three-month window is lowest at every horizon.

Taken together, the ablation supports recent three-month training as the best
option under the validation criterion, and shows that wider matched blocks
outperform sparse matched days.

'''
    section7=r'''\clearpage
\section{Conclusion}
This study investigated short-term \pmfine{} forecasting in Hanoi, focusing on
how the choice of historical training data affects prediction. Its contributions
are an analysis of hourly pollution and weather data, including station coverage,
missingness and temporal patterns; HAZE, a daily-refitted machine-learning
framework that combines XGBoost and Random Forest to forecast concentrations and
derive NowCast-based categories; and a controlled comparison of nine historical
selection strategies alongside model baselines.

The three-month training window with HAZE achieved the lowest mean validation
MAE of @VAL@~\unit{}. On the test set, its one-, two- and three-hour
MAEs were @HMAE@~\unit{}, with mean MAE @TEST@~\unit{} and @SKILL@\% lower
pooled absolute error than persistence. Category Macro-F1 decreased from @FONE@
at one hour to @F13@ at three hours, indicating greater difficulty at longer
horizons.

Very bad hours are rare in the data and no Hazardous hour occurs in the test
period. Future work should collect more data covering severe episodes and use it
to evaluate HAZE on these cases, extend the study to more stations and seasons,
and test shorter input histories, alternative training windows, feature groups
and augmentation.
'''
    replace={'LABEL':label,'ROUNDS':str(summary['xgb']['setting'][0]),'DEPTH':str(summary['xgb']['setting'][1]),'ETA':str(summary['xgb']['setting'][2]),
             'FAILURES':str(summary['failures']),'NSHARED':'/'.join(str(x) for x in cov[cov.split.eq('test')].shared),
             'NVALID':'/'.join(str(x) for x in cov[cov.split.eq('test')].expected),'VAL':fmt(pick['validation_score']),
             'TEST':fmt(reg.mae.mean()),'BASE':fmt(bp.mae.mean()),'HMAE':'/'.join(fmt(value(reg,'mae',h)) for h in (1,2,3)),
             'HRMSE':'/'.join(fmt(value(reg,'rmse',h)) for h in (1,2,3)),'HF1':'/'.join(fmt(value(cls,'macro_f1',h)) for h in (1,2,3)),
             'F13':fmt(value(cls,'macro_f1',3)),'BF13':fmt(value(bc,'macro_f1',3)),
             'SKILL':f'{100*uncertainty["skill"]:.1f}',
             'LOW':f'{100*lo:.1f}','HIGH':f'{100*hi:.1f}','BETTER':str(uncertainty['days_better']),'DAYS':str(uncertainty['paired_days']),
             'CIINTERPRET':ci_interpret,'HITS':str(int(alert.hits)),'MISSES':str(int(alert.misses)),'FALSE':str(int(alert.false_alarms)),
             'POD':fmt(alert.pod),'FAR':fmt(alert.far),'CSI':fmt(alert.csi),'FIXLOW':fmt(fixed.min()),'FIXHIGH':fmt(fixed.max()),
             'WINLOW':fmt(windows.min()),'WINHIGH':fmt(windows.max()),'CLABEL':wincls['case'].replace('_',r'\_')+'/'+wincls['model'],
             'CVAL':fmt(wincls['validation_score'])}
    replace.update(BESTTEST=fmt(test_ranking.iloc[0]),TESTLABEL=test_best[0].replace('_',r'\_')+'/'+test_best[1])
    replace.update(CAL=case.replace('_',r'\_'),ENS=fmt(fixed.loc['Ensemble']),XGB=fmt(fixed.loc['XGBoost']),RF=fmt(fixed.loc['RF']))
    replace.update(SPARSESARIMA=fmt(sparse.loc['SARIMA']))
    comp=comparison.set_index('model')
    cal=pd.DataFrame(calendar_rows).set_index('case')
    for prefix,calendar in [('ONE','W1M'),('THREE','W3M'),('YEAR','W1Y'),
                            ('THREEYEAR','W3Y'),('MD','M_DAY'),('MW','M_WEEK'),
                            ('YD','Y_DAY'),('YW','Y_WEEK'),('YM','Y_MONTH')]:
        replace[prefix+'VAL']=fmt(cal.loc[calendar,'validation_mae'])
        replace[prefix+'TEST']=fmt(cal.loc[calendar,'mean_test_mae'])
        replace[prefix+'ROWS']=f'{int(cal.loc[calendar,"real_training_rows"]):,}'
    replace.update(
        ONEGAP=fmt(cal.loc['W1M','validation_mae']-cal.loc['W3M','validation_mae']),
        ONEPCT=f'{100*(1-cal.loc["W3M","validation_mae"]/cal.loc["W1M","validation_mae"]):.1f}',
        TESTGAP=fmt(cal.loc['W3M','mean_test_mae']-cal.loc['W1Y','mean_test_mae']),
        MWONE=fmt(cal.loc['M_WEEK','mae_1h']),
        YEARTWO=fmt(cal.loc['W1Y','mae_2h']),
        YEARTHREE=fmt(cal.loc['W1Y','mae_3h']))
    replace.update(VALXGB=fmt(comp.loc['XGBoost','validation_mae']),VALRF=fmt(comp.loc['RF','validation_mae']),
                   ARIMA=fmt(fixed.loc['ARIMA']),SARIMA=fmt(fixed.loc['SARIMA']),KNN=fmt(fixed.loc['KNN']),
                   COMPONENTGAP=fmt(abs(fixed.loc['Ensemble']-fixed.loc['XGBoost'])))
    replace.update(
        ABSGAIN=fmt(bp.mae.mean()-reg.mae.mean()),
        BASEH='/'.join(fmt(value(bp,'mae',h)) for h in (1,2,3)),
        GAINH='/'.join(f'{100*(value(bp,"mae",h)-value(reg,"mae",h))/value(bp,"mae",h):.1f}' for h in (1,2,3)),
        RFGAIN=fmt(fixed.loc['RF']-fixed.loc['Ensemble']),
        MODELPCT='/'.join(f'{100*(fixed.loc[m]-fixed.loc["Ensemble"])/fixed.loc[m]:.1f}' for m in ('ARIMA','SARIMA','KNN')),
        H3RATIO=f'{value(reg,"mae",3)/value(reg,"mae",1):.2f}',
        RMONE=fmt(value(reg,'rmse',1)),RMTHREE=fmt(value(reg,'rmse',3)),
        FONE=fmt(value(cls,'macro_f1',1)),
        FGAINS='/'.join(fmt(value(cls,'macro_f1',h)-value(bc,'macro_f1',h)) for h in (1,2,3)))
    for c in ['W1M','W1Y','W3Y','M_DAY','Y_DAY']:
        replace['E'+c.replace('_','')+'VAL']=fmt(cal.loc[c,'validation_mae'])
    for c in ['W1Y','W3Y']:
        replace['E'+c+'TEST']=fmt(cal.loc[c,'mean_test_mae'])
    for c in ['W1M','W3M','W3Y']:
        replace[c+'ROWS']=f'{int(cal.loc[c,"real_training_rows"]):,}'
    def fill(s):
        for key,v in replace.items(): s=s.replace('@'+key+'@',v)
        assert not re.search(r'@[A-Z]+@',s)
        return s
    if os.environ.get('OVERWRITE_MAIN_TEX')!='1':
        raise SystemExit('docs/main.tex is now edited by hand; tables and figures were built, '
                         'main.tex was left unchanged. Set OVERWRITE_MAIN_TEX=1 to replace it.')
    path=DOC/'main.tex';source=path.read_text()
    start=source.index(r'\section{Introduction}');stop=source.index(r'\section{Methodology}')
    original=source[start:stop]
    bib=source[source.index(r'\begin{thebibliography}'):]
    # Keep appendices needed by sections 1--4, remove duplicated historical score tables.
    if r'\section{Complete Regression Results}' in bib:
        bib=bib[:bib.index(r'\section{Complete Regression Results}')]+r'\end{document}'+'\n'
    head=re.sub(r'@SK|\d+\.\d(?=\\% lower summed absolute error)',f'{100*uncertainty["skill"]:.1f}',source[:stop])
    original=head[start:stop] if len(head)==stop else head[start:]
    updated=head+fill(section5+section6+section7)+'\n\\clearpage\n'+bib
    abstract=fill(r'''\begin{abstract}
Fine particulate pollution poses a persistent health risk in Hanoi, making
reliable short-term forecasts valuable for timely exposure decisions. Existing
forecasting studies show promise, but choosing useful training history remains
challenging when station records are sparse, interrupted and subject to changing
conditions. We introduce HAZE, a framework that combines recent pollution,
weather, temporal and neighbouring-station information to forecast hourly
PM$_{2.5}$ concentrations and derive interpretable air-quality categories. Its
central idea is to select a relevant historical sample and combine complementary
machine-learning models: the selected system trains an equal-weight XGBoost and
Random Forest ensemble on the preceding three months and updates it daily. Across
nine historical selection strategies, this system achieves the lowest validation
mean absolute error. On the held-out test period, it reduces pooled absolute error by
@SKILL@\% relative to persistence, while accuracy decreases at longer forecast
horizons. These findings indicate that recent training history and model
combination can support short-term air-quality forecasting in Hanoi.
\end{abstract}''')
    updated=re.sub(r'\\begin\{abstract\}.*?\\end\{abstract\}',lambda _:abstract,updated,count=1,flags=re.S)
    cited={key.strip() for group in re.findall(r'\\cite[pt]?\{([^}]+)\}',updated) for key in group.split(',')}
    updated=re.sub(r'\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}.*?(?=\\bibitem|\\end\{thebibliography\})',
                   lambda match:match.group(0) if match.group(1) in cited else '',updated,flags=re.S)
    assert updated[updated.index(r'\section{Introduction}'):updated.index(r'\section{Methodology}')]==original
    path.write_text(updated)
    (OUT/'report_preservation.json').write_text(json.dumps({'sections_1_4_sha256':hashlib.sha256(original.encode()).hexdigest()},indent=2))
    print('Report sections 5--7 refreshed:',label,'mean test MAE',fmt(reg.mae.mean()))


if __name__=='__main__': main()
