"""Refresh only report sections 5--7, the abstract and final-result artifacts."""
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
from sklearn.metrics import confusion_matrix
import build_report_tables as latex

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/updated'
DOC=ROOT/'docs'


def read(name):
    return pd.read_csv(OUT/f'{name}.csv',dtype={'station':str})


def value(g,column,h):
    return float(g.loc[g.horizon.eq(h),column].iloc[0])


def main():
    summary=json.loads((OUT/'summary.json').read_text())
    pick=summary['primary_selection'];case=pick['case'];model=pick['model']
    final=read('final_metrics').query("split=='test'")
    available=read('final_available_metrics').query("split=='test'")
    reg=final[final.task.eq('reg')];cls=final[final.task.eq('class')]
    ownreg=available[available.task.eq('reg')]
    baseline=read('persistence_metrics').query("split=='test'")
    bp=baseline[baseline.task.eq('reg')]
    allmetrics=read('metrics');cov=read('coverage');support=read('class_support')
    uncertainty=summary['uncertainty'];alerts=read('alert_metrics')
    label=case.replace('_',r'\_')+'/'+model
    fmt=lambda x:f'{x:.3f}'
    latex.OUT=DOC/'tables'
    comparison=[]
    for name,g in allmetrics[allmetrics.case.eq(case)].groupby('model'):
        vr=g.query("split=='validation' and task=='reg'")
        tr=g.query("split=='test' and task=='reg'");tc=g.query("split=='test' and task=='class'")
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
    for r in comparison.itertuples():
        cells=[r.model,fmt(r.validation_mae),*[fmt(getattr(r,f'mae_{h}h')) for h in (1,2,3)],fmt(r.mean_test_mae),
               *[fmt(getattr(r,f'f1_{h}h')) for h in (1,2,3)]]
        if r.model==model: cells=[r'\textbf{'+v+'}' for v in cells]
        rows.append(cells)
    latex.table('updated_final',['Method','Mean','1h','2h','3h','Mean','1h','2h','3h'],rows,
                f'All six forecasting methods under the selected {case} calendar, with persistence as a reference. The validation-selected method is bold. MAE is in '+r'\unit{}; Macro-F1 is unitless. Test sample sizes are 95/96/95 by horizon.',
                'tab:updated-final',align='lrrrrrrrr',tidy=True,break_after=(6,),
                group_header=r' & \multicolumn{1}{c}{\textbf{Val. MAE}} & \multicolumn{4}{c}{\textbf{Test MAE}} & \multicolumn{3}{c}{\textbf{Test Macro-F1}} \\'
                '\n'+r'\cmidrule(lr){2-2}\cmidrule(lr){3-6}\cmidrule(l){7-9}')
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
    latex.table('updated_coverage',['Split','Horizon',r'\shortstack{Eligible\\cases}',r'\shortstack{Common\\cases}',r'\shortstack{Outside\\common set}',r'\shortstack{Dates with\\common cases}'],
                [[r.split.capitalize() if r.horizon==1 else '',f'{r.horizon}h',r.expected,r.shared,r.excluded,r.days] for r in cov.itertuples()],
                'Evaluation-case counts before and after forming a common comparison set. One case is one station, one forecast issue time and one horizon. Each configuration is scored on the same common cases.',
                'tab:updated-coverage',align='llrrrr',tidy=True,break_after=(3,))
    latex.table('updated_available',['Horizon','Cases','MAE','Cases','MAE'],
                [[f'{h}h',int(value(reg,'n',h)),fmt(value(reg,'mae',h)),int(value(ownreg,'n',h)),fmt(value(ownreg,'mae',h))] for h in (1,2,3)],
                'Test scores for the same W3M/Ensemble forecasts on two sets: cases shared by all 54 configurations and every eligible case forecast by the final method. MAE is in '+r'\unit{}.',
                'tab:updated-available',align='lrrrr',tidy=True,
                group_header=r' & \multicolumn{2}{c}{\textbf{Common cases}} & \multicolumn{2}{c}{\textbf{All eligible final-model cases}} \\'
                '\n'+r'\cmidrule(lr){2-3}\cmidrule(l){4-5}')
    latex.table('updated_support',['Horizon','Good','Moderate','Poor','Bad','Very bad','Hazardous'],
                [[f'{int(r.iloc[0])}h',*[int(x) for x in r.iloc[1:]]] for _,r in support.iterrows()],
                'Observed category support on the refreshed common test subset.', 'tab:updated-support',align='lrrrrrr',tidy=True)
    historical_support=[[16,47,24,8,0,0],[13,50,24,9,0,0],[14,47,25,8,1,0]]
    same_support=support.iloc[:,1:].astype(int).values.tolist()==historical_support
    if same_support:
        p=DOC/'tables/updated_support.tex'
        p.write_text(p.read_text().replace(r'\label{tab:updated-support}',r'\label{tab:updated-support}\label{tab:support}'))
    rows=[];calendar_rows=[]
    fitlog=read('fit_status')
    for c in ['W1M','W3M','W1Y','W3Y','M_DAY','M_WEEK','Y_DAY','Y_WEEK','Y_MONTH']:
        g=allmetrics[allmetrics.case.eq(c)&allmetrics.model.eq(model)]
        vr=g.query("split=='validation' and task=='reg'")
        tr=g.query("split=='test' and task=='reg'")
        n=int(fitlog[fitlog.case.eq(c)&fitlog.model.eq('XGBoost')&fitlog.day.eq('2026-11-25')&fitlog.horizon.eq(1)].n_train.iloc[0])
        calendar_rows.append({'case':c,'real_training_rows':n,'validation_mae':vr.mae.mean(),'mean_test_mae':tr.mae.mean(),
                              **{f'mae_{h}h':value(tr,'mae',h) for h in (1,2,3)}})
        cells=[c,f'{n:,}',fmt(vr.mae.mean()),*[fmt(value(tr,'mae',h)) for h in (1,2,3)],fmt(tr.mae.mean())]
        if c==case:cells=[r'\textbf{'+v.replace('_',r'\_')+'}' if '_' not in v else v for v in cells]
        rows.append(cells)
    pd.DataFrame(calendar_rows).to_csv(OUT/'calendar_ablation.csv',index=False)
    latex.table('updated_ablation',['Calendar',r'\shortstack{Training\\rows}','Mean','1h','2h','3h','Mean'],rows,
                f'Calendar ablation holding the {model} method and 60 predictors fixed. The validation-selected calendar is bold. Training counts are pooled, real ML rows before augmentation at the first test cutoff, horizon 1. MAE is in '+r'\unit{}.',
                'tab:updated-ablation',align='lrrrrrr',tidy=True,break_after=(4,6),
                group_header=r' & & \multicolumn{1}{c}{\textbf{Val. MAE}} & \multicolumn{4}{c}{\textbf{Test MAE}} \\'
                '\n'+r'\cmidrule(lr){3-3}\cmidrule(l){4-7}')
    sns.set_theme(style='whitegrid',font_scale=.9)
    pred=read('predictions');pred['origin']=pd.to_datetime(pred.origin,utc=True)
    common=read('common_predictions');common['origin']=pd.to_datetime(common.origin,utc=True)
    chosen=pred[pred.case.eq(case)&pred.model.eq(model)&pred.split.eq('test')]
    all_reg=chosen[chosen.task.eq('reg')].assign(error=lambda x:(x.actual-x.prediction).abs())
    high=all_reg[all_reg.actual.ge(80)];ordinary=all_reg[all_reg.actual.lt(80)]
    shared_keys=pd.MultiIndex.from_frame(common.query("split=='test'")[['station','origin','horizon']].drop_duplicates())
    outside_common=all_reg.loc[~pd.MultiIndex.from_frame(all_reg[['station','origin','horizon']]).isin(shared_keys)]
    fig,axes=plt.subplots(2,1,figsize=(11,6),sharex=True)
    for ax,sid in zip(axes,['4946812','6123215']):
        g=chosen[chosen.station.eq(sid)&chosen.task.eq('reg')&chosen.horizon.eq(3)].sort_values('origin')
        x=g.origin.dt.tz_convert('Asia/Ho_Chi_Minh')+pd.Timedelta(hours=3)
        ax.plot(x,g.actual,color='black',lw=1.4,label='Observed')
        ax.plot(x,g.prediction,color='#00508a',lw=1.2,label='Final forecast')
        shared_times=common[common.split.eq('test')&common.station.eq(sid)&common.horizon.eq(3)].origin.unique()
        excluded=~g.origin.isin(shared_times)
        ax.scatter(x[excluded],g.actual[excluded],s=28,facecolors='none',edgecolors='#c44e52',label='Outside common subset',zorder=4)
        ax.set(title=f'{sid}: {case}/{model}, three-hour forecast',ylabel='PM2.5 (µg/m³)')
    axes[0].legend(ncol=3,fontsize=8);fig.autofmt_xdate();fig.tight_layout()
    image=DOC/'results/updated_forecasts.png';fig.savefig(image,dpi=160);plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(11,3.4))
    for ax,h in zip(axes,[1,2,3]):
        g=common[common.case.eq(case)&common.model.eq(model)&common.split.eq('test')&common.task.eq('class')&common.horizon.eq(h)]
        matrix=confusion_matrix(g.actual,g.prediction,labels=range(6))
        denom=matrix.sum(axis=1,keepdims=True)
        normalized=np.divide(matrix,denom,out=np.full(matrix.shape,np.nan),where=denom>0)
        sns.heatmap(normalized,mask=np.isnan(normalized),annot=True,fmt='.2f',vmin=0,vmax=1,cmap='Blues',
                    ax=ax,cbar=h==3,xticklabels=range(6),yticklabels=range(6))
        ax.set(title=f'{h}h; n={len(g)}',xlabel='Predicted category',ylabel='Actual category')
    fig.tight_layout();fig.savefig(DOC/'results/updated_confusion.png',dpi=160);plt.close(fig)
    # Numerical summaries used by the narrative.
    testreg=allmetrics.query("split=='test' and task=='reg'")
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
    alert=alerts[alerts.method.eq('final')].iloc[0]
    section5=r'''\section{Methodology}\label{sec:methodology}
\subsection{Historical training calendars and experimental rationale}
A training calendar defines the historical hours available for fitting on a
forecast day. Let $d$ be that day's midnight cutoff and $S_c(d)$ the union of
periods selected by calendar $c$. Table~\ref{tab:updated-calendars} defines all
nine alternatives. Their common three-year limit makes the requested history
comparable across experiments. Effective sample size depends on station coverage.
\reporttable{updated_calendars}

In this example, monthly matching means using the 25th of each earlier month;
yearly matching means using 25 November in earlier years. A week is the entire
Monday--Sunday block containing that anchor date and can cross a month boundary.
Thus Y\_WEEK includes 25 November--1 December 2024. The superscript $*$ marks
an oldest block clipped at the three-year lower boundary, 25 November 2023.
For instance, the week 20--26 November 2023 contributes 25--26 November only.
Each listed date contributes its hourly observations, subject to availability
and the training-label rules below.

The calendars examine three complementary hypotheses. First, the four
\textbf{trailing windows} test the trade-off between recent conditions and the
amount of training data: one month emphasizes recency, three months adds more
recent variation, and one or three years includes a wider seasonal history.
Second, \textbf{monthly matching} tests whether the same day of month, or the
week surrounding it, supplies useful repeated calendar context. Comparing day
and week blocks also reveals sensitivity to sparse sampling. Third,
\textbf{yearly matching} tests whether observations around an anniversary date
are informative across years. Expanding from a day to a week or month admits
more observations and variation around the seasonal anchor. Together these
choices separate practical questions about recency, seasonal alignment and
block width within one experimental framework.

Each monthly date offset steps back 1--36 months; each yearly offset steps back
1--3 years. A matching week starts on Monday and ends after Sunday. Date offsets
handle shorter months and leap years, and all blocks are clipped to
$[d-3\text{ years},d)$. Supervised ML training examples satisfy
\begin{equation}
 t\in S_c(d),\qquad t+h\in S_c(d),\qquad t+h<d,
 \quad h\in\{1,2,3\}.
\end{equation}
The current day is excluded from fitting. Historical context used to construct
lag features can precede a selected block. Selection moves with every forecast
day, preserving the operational order in which observations become available.

\subsection{Selected final method: W3M with an equal-weight ensemble}
The final configuration combines the \textbf{trailing-three-month calendar
(W3M)} with an \textbf{XGBoost--Random Forest ensemble}. W3M selects
$S_{\mathrm{W3M}}(d)=[d-3\text{ calendar months},d)$.
For example, the 25 November 2026 fit uses eligible hours from 25 August through
24 November. The preparation in Section 3 supplies 60 numerical predictors,
station encoding, quality screening and high-target augmentation. Imputation
and scaling are fitted separately for each day and horizon on eligible training examples.

For each horizon, XGBoost and Random Forest estimate the change from the current
concentration. Their component concentration forecasts are
\begin{align}
 \widehat p^{X}_{s,t+h}
 &=\max\{0,p_{s,t}+f^{X}_{d,h}(\mathbf z_{s,t})\},\\
 \widehat p^{RF}_{s,t+h}
 &=\max\{0,p_{s,t}+f^{RF}_{d,h}(\mathbf z_{s,t})\}.
\end{align}
The ensemble is the arithmetic mean of these clipped forecasts:
\begin{equation}\label{eq:final-ensemble}
 \widehat p^{E}_{s,t+h}
 =0.5\widehat p^{X}_{s,t+h}+0.5\widehat p^{RF}_{s,t+h}.
\end{equation}
The weights are fixed at 0.5 for every station, day and horizon. Averaging can
offset component errors when the two tree ensembles respond differently to a
case. Its empirical value is assessed through their individual and combined
scores. The resulting three-hour path is appended to recent observed history
to obtain the six-level NowCast-component categories defined in Section 4.
Figure~\ref{fig:final-method} links daily fitting to these two final outputs.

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
\node[box] (prepare) at (5,0) {\textbf{W3M preparation}\\60 causal predictors\\Select and screen rows\\Augment; fit transforms};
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
\caption{The final W3M/Ensemble method. The top row is repeated at each daily cutoff. Solid arrows show observation and forecast flow; dashed arrows transfer fitted transformations and models to inference.}\label{fig:final-method}
\end{figure}

\subsection{Comparison models and chronological evaluation}
The study evaluates six methods under each of the nine calendars, yielding
54 configurations with concentration and category outputs at three horizons.
XGBoost~\citep{xgboost} uses absolute-error loss, histogram trees, row and column
subsampling of 0.9 and seed 42. Validation on W1Y selects @ROUNDS@ boosting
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
reported outputs. Comparison scores use the intersection of valid
station/time forecast cases across all configurations within each split and horizon.
The selected method also receives an all-available assessment to quantify the
effect of excluded observations.
'''
    section6=r'''\section{Results}\label{sec:results}
\subsection{Evaluation measures and coverage}
Concentration accuracy is measured primarily by
$\mathrm{MAE}=n^{-1}\sum_i|p_i-\widehat p_i|$ in \unit{}, with lower values
preferred. RMSE emphasizes large residuals and $R^2$ summarizes explained
variation. Category evaluation uses accuracy and Macro-F1, which averages
classwise F1 over the actual-present categories. Each horizon therefore has its
own category support. Unweighted horizon means summarize the three lead times.

One \textbf{evaluation case} is a forecast for one station, issued at one time,
at one lead time. For example, a forecast issued at Nhan Chinh at 07:00 on
25 November with a two-hour horizon is one case, whose target time is 09:00.
Concentration and category scores describe two outputs for that same case.
Observed outcomes are checked after the target hour for retrospective scoring.
\reporttable{updated_coverage}

In Table~\ref{tab:updated-coverage}, \textbf{split} distinguishes validation
(model selection) from test (performance assessment), and \textbf{horizon}
is the time between issuing the forecast and its target hour. The case-count
columns have the following meanings:
\begin{description}
\item[Eligible cases:] Observed data provide the current concentration and
NowCast, the future concentration, and the future category needed for evaluation.
Predictor gaps are handled by the preprocessing in Section 3.
\item[Common cases:] Eligible cases for which all 54 configurations produce
both forecast outputs. Every compared model uses these same cases in its score.
\item[Outside common set:] Eligible cases minus common cases. At least one
configuration lacks a forecast, often because a historical selection has too
few observations or its time-series fit fails.
\item[Dates with common cases:] The number of calendar dates contributing at
least one common case. Some dates contribute only part of their scheduled cases.
\end{description}

Each split has 14 days, two forecast stations and four issue times per day,
giving $14\times2\times4=112$ scheduled cases per horizon. Missing required
observations reduce the eligible count. For the
one-hour test, 111 cases are eligible, 95 are common, and 16 lie outside the
common set. Those 95 cases span 13 dates. The counts describe forecast events;
each of the 54 configurations is evaluated on that common set.
The refreshed runs contain @FAILURES@ unavailable fit records. The common-case
benchmark controls which outcomes enter model comparisons. The assessment below
also retains the complete set of available forecasts from the final method.

\subsection{Final comparison: all models under W3M}
W3M/Ensemble achieves the lowest mean validation MAE across all 54
configurations, @VAL@~\unit{}. Table~\ref{tab:updated-final} compares
\textbf{every model under the selected W3M calendar}, alongside persistence.
The bold row identifies the final method.

\reporttable{updated_final}

The ensemble improves validation MAE over both components: @VAL@ versus
@VALXGB@ for XGBoost and @VALRF@ for Random Forest. On the shared test,
the ensemble's mean MAE is @TEST@~\unit{}, compared with @XGB@ for XGBoost,
@RF@ for Random Forest and @BASE@ for persistence. The @COMPONENTGAP@~\unit{}
test difference between the ensemble and XGBoost shows their closely matched
performance in this window. ARIMA and SARIMA have mean test MAEs of
@ARIMA@ and @SARIMA@~\unit{}, respectively, and KNN has @KNN@~\unit{}.

For the final method, MAEs are @HMAE@~\unit{} and increase with lead time.
RMSEs are @HRMSE@~\unit{}, indicating a contribution from larger
residuals. Its derived category Macro-F1 is @HF1@; at three hours this is
@F13@ compared with @BF13@ for persistence. These same-horizon comparisons
account for the category set used in each score.

The final method reduces summed absolute error by @SKILL@\% relative to
persistence. A 5,000-replicate daily-block bootstrap gives a 95\% interval of
[@LOW@\%, @HIGH@\%], with smaller daily error on @BETTER@ of @DAYS@ retained
days. Resampling keeps each day's station and horizon observations together.
@CIINTERPRET@

\subsection{Calendar ablation and the choice of W3M}\label{sec:history}
The calendar ablation holds the ensemble and 60-predictor preparation fixed,
then changes the historical selection. Table~\ref{tab:updated-ablation}
reports all nine alternatives. Training counts refer to the first test cutoff,
one-hour horizon, before synthetic augmentation.
\reporttable{updated_ablation}

W3M provides the lowest ensemble validation MAE, @VAL@~\unit{}, followed by
W1Y at @EW1YVAL@ and W3Y at @EW3YVAL@. W1M gives @EW1MVAL@~\unit{}.
At the first cutoff, W3M supplies @W3MROWS@ eligible real training rows,
compared with @W1MROWS@ for W1M and @W3YROWS@ for W3Y. The three-month
window therefore combines more observed recent examples than W1M with a
shorter age range than the annual windows. This balance is consistent with the
EDA's strong short-term persistence and changing pollution regimes.

The monthly- and yearly-matching calendars select observations by date proximity
within earlier periods. Their reduced or interrupted support can omit recent
regimes: the ensemble's validation MAE is @EMDAYVAL@ for M\_DAY and
@EYDAYVAL@ for Y\_DAY. Expanding to matched weeks or months adds support,
as shown by their row counts and scores. M\_WEEK contains more training rows
than W3M yet has higher validation MAE, indicating that historical composition
and recency also matter. Sample count alone gives an incomplete explanation
of performance.

The evidence supports W3M as the final calendar under the validation criterion
and as a competitive choice on the later test. Ensemble test MAE is
@EW1YTEST@ with W1Y, @EW3YTEST@ with W3Y and @TEST@~\unit{} with W3M.
Across all methods and calendars, @TESTLABEL@ achieves the smallest observed
test MAE, @BESTTEST@~\unit{}. These split-specific rankings show that calendar
preference varies with the evaluation period. The explanation for selecting W3M
rests on its measured validation advantage, adequate recent support and useful
test skill against persistence; confirmation across additional seasons would
strengthen that choice.

This ablation estimates sensitivity to historical selection with a fixed final
method; feature-group contributions require further controlled experiments.

\subsection{Severe events and coverage sensitivity}
\reporttable{updated_available}
Table~\ref{tab:updated-available} applies the \textbf{same final model and
stored predictions} to two evaluation sets. The common-case columns use the
intersection defined in Table~\ref{tab:updated-coverage}. The remaining columns
use every eligible case that W3M/Ensemble successfully predicts,
including cases missing from another configuration's results. Here the final
method covers every eligible test case: 111, 112 and 111 by horizon.

For example, at three hours the common set has @C3N@ cases with MAE
@CM3@~\unit{}. The final method also predicts @X3N@ cases outside that set,
whose mean absolute error is @XM3@~\unit{}. Including them yields @A3N@
cases and MAE @AM3@~\unit{}:
\begin{equation}
 \mathrm{MAE}_{\mathrm{all}}
 \simeq\frac{@C3N@\times@CM3@+@X3N@\times@XM3@}{@A3N@}
 \simeq @AM3@~\unit{}.
\end{equation}
The higher error therefore reflects the additional evaluated cases.
Table~\ref{tab:updated-available} shows how coverage changes the reported score
for an unchanged forecasting method.

The final method's all-available MAEs are @OWNMAE@~\unit{}. Its @EXCLUDEDN@
forecasts outside the shared subset include @EXCLUDEDHIGH@ outcomes at or above
80~\unit{}, so the intersection disproportionately removes high-pollution
cases. Across all available forecasts, the @HIGHN@ cases above this threshold
have pooled MAE @HIGHMAE@~\unit{}, versus @LOWMAE@~\unit{} below it.
Figure~\ref{fig:updated-forecast} makes excluded comparison hours visible.

\resultfigure{updated_forecasts.png}{0.98}{Final three-hour concentration forecasts. Hollow markers identify available observations outside the shared comparison subset.}{fig:updated-forecast}

\reporttable{updated_support}
Shared-test category support comprises four, four and five actual categories
by horizon. The Very bad category has zero, zero and one case; Hazardous is
absent. All-available Macro-F1 is @OWNF1@ and uses five categories at every
horizon. Changes in category composition and support help explain the difference
between shared and all-available scores. Blank confusion-matrix rows indicate
absent actual categories (Figure~\ref{fig:updated-confusion}).

\resultfigure{updated_confusion.png}{0.98}{Row-normalized category confusion matrices for W3M/Ensemble. Codes follow Section 4; blank rows indicate zero actual support.}{fig:updated-confusion}

At the instantaneous concentration threshold of 80~\unit{}, shared-test
forecasts produce @HITS@ hits, @MISSES@ misses and @FALSE@ false alarms.
Detection probability is @POD@, false-alarm ratio @FAR@ and critical success
index @CSI@. This concentration-event diagnostic complements the twelve-hour
NowCast category assessment.

\subsection{Scope of interpretation}
The two-station, two-week test limits seasonal and spatial generalization.
Within-day dependence is retained by the bootstrap, while longer temporal
dependence adds uncertainty. ML combines weather, neighboring stations and
concentration history; ARIMA/SARIMA use univariate histories. Their comparison
therefore evaluates complete configured forecasting systems. Calendar changes
also alter sample quantity, age and composition together.

Further uncertainty concerns provider reporting delays, historical weather
vintages and the physical realism of synthetic feature combinations.
Validation is shared between XGBoost tuning and final selection. The test window
was previously examined during project development, making these refreshed
results a retrospective evaluation. Independent confirmation requires a future
period, broader station coverage and adequate severe-event support.
'''
    section7=r'''\section{Conclusion}
The final method combines a trailing-three-month calendar with equal-weight
XGBoost and Random Forest forecasts. Its concentration path supplies the future
NowCast-component categories, providing consistent numerical and categorical
outputs. W3M/Ensemble achieves the lowest validation MAE, @VAL@~\unit{},
and shared-test MAEs of @HMAE@~\unit{} across one to three hours. Its mean
test MAE is @TEST@~\unit{}, with @SKILL@\% lower absolute error than
persistence and a daily-block bootstrap interval of [@LOW@\%, @HIGH@\%].

The calendar experiments show why useful history requires both recency and
sufficient observed support. W3M gives the strongest validation balance in this
study; the test rankings demonstrate variation across evaluation periods.
The main results compare all methods under W3M, and the calendar ablation
isolates historical selection for the final ensemble. Coverage and severity
audits show where the aggregate scores apply and where larger errors remain.
The principal lesson is to select the model and its historical sample together,
then assess prediction quality alongside coverage and category support.
Evaluation over additional seasons and newly observed periods is the next step
toward an operational recommendation.
'''
    replace={'LABEL':label,'ROUNDS':str(summary['xgb']['setting'][0]),'DEPTH':str(summary['xgb']['setting'][1]),'ETA':str(summary['xgb']['setting'][2]),
             'FAILURES':str(summary['failures']),'NSHARED':'/'.join(str(x) for x in cov[cov.split.eq('test')].shared),
             'NVALID':'/'.join(str(x) for x in cov[cov.split.eq('test')].expected),'VAL':fmt(pick['validation_score']),
             'TEST':fmt(reg.mae.mean()),'BASE':fmt(bp.mae.mean()),'HMAE':'/'.join(fmt(value(reg,'mae',h)) for h in (1,2,3)),
             'HRMSE':'/'.join(fmt(value(reg,'rmse',h)) for h in (1,2,3)),'HF1':'/'.join(fmt(value(cls,'macro_f1',h)) for h in (1,2,3)),
             'F13':fmt(value(cls,'macro_f1',3)),'BF13':fmt(value(bc,'macro_f1',3)),
             'HIGHN':str(len(high)),'HIGHMAE':fmt(high.error.mean()),'LOWMAE':fmt(ordinary.error.mean()),
             'EXCLUDEDN':str(len(outside_common)),'EXCLUDEDHIGH':str(int(outside_common.actual.ge(80).sum())),
             'OWNF1':'/'.join(fmt(value(available[available.task.eq('class')],'macro_f1',h)) for h in (1,2,3)),
             'OWNMAE':'/'.join(fmt(value(ownreg,'mae',h)) for h in (1,2,3)),'SKILL':f'{100*uncertainty["skill"]:.1f}',
             'LOW':f'{100*lo:.1f}','HIGH':f'{100*hi:.1f}','BETTER':str(uncertainty['days_better']),'DAYS':str(uncertainty['paired_days']),
             'CIINTERPRET':ci_interpret,'HITS':str(int(alert.hits)),'MISSES':str(int(alert.misses)),'FALSE':str(int(alert.false_alarms)),
             'POD':fmt(alert.pod),'FAR':fmt(alert.far),'CSI':fmt(alert.csi),'FIXLOW':fmt(fixed.min()),'FIXHIGH':fmt(fixed.max()),
             'WINLOW':fmt(windows.min()),'WINHIGH':fmt(windows.max()),'CLABEL':wincls['case'].replace('_',r'\_')+'/'+wincls['model'],
             'CVAL':fmt(wincls['validation_score'])}
    replace.update(BESTTEST=fmt(test_ranking.iloc[0]),TESTLABEL=test_best[0].replace('_',r'\_')+'/'+test_best[1])
    replace.update(CAL=case.replace('_',r'\_'),ENS=fmt(fixed.loc['Ensemble']),XGB=fmt(fixed.loc['XGBoost']),RF=fmt(fixed.loc['RF']))
    replace.update(SPARSESARIMA=fmt(sparse.loc['SARIMA']))
    c3n=int(value(reg,'n',3));a3n=int(value(ownreg,'n',3))
    c3m=value(reg,'mae',3);a3m=value(ownreg,'mae',3)
    replace.update(C3N=str(c3n),A3N=str(a3n),X3N=str(a3n-c3n),CM3=fmt(c3m),AM3=fmt(a3m),
                   XM3=fmt((a3n*a3m-c3n*c3m)/(a3n-c3n)))
    comp=comparison.set_index('model')
    cal=pd.DataFrame(calendar_rows).set_index('case')
    replace.update(VALXGB=fmt(comp.loc['XGBoost','validation_mae']),VALRF=fmt(comp.loc['RF','validation_mae']),
                   ARIMA=fmt(fixed.loc['ARIMA']),SARIMA=fmt(fixed.loc['SARIMA']),KNN=fmt(fixed.loc['KNN']),
                   COMPONENTGAP=fmt(abs(fixed.loc['Ensemble']-fixed.loc['XGBoost'])))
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
    path=DOC/'main.tex';source=path.read_text()
    start=source.index(r'\section{Introduction}');stop=source.index(r'\section{Methodology}')
    original=source[start:stop]
    bib=source[source.index(r'\begin{thebibliography}'):]
    # Keep appendices needed by sections 1--4, remove duplicated historical score tables.
    if r'\section{Complete Regression Results}' in bib:
        bib=bib[:bib.index(r'\section{Complete Regression Results}')]+r'\end{document}'+'\n'
    if not same_support:
        bib=bib.replace(r'\section{Additional Exploratory Figures}',
                        '\\subsection*{Development-stage category support}\nThe earlier shared-test support table is retained solely for the example in Section 3. It is not used to select or score the final model.\n\\reporttable{class_support}\n\n'+r'\section{Additional Exploratory Figures}')
    updated=source[:stop]+fill(section5+section6+section7)+'\n\\clearpage\n'+bib
    abstract=fill(r'''\begin{abstract}
This project compares historical training selection for short-term Hanoi
PM$_{2.5}$ concentration and derived NowCast-category forecasts. Nine calendars
are evaluated with XGBoost, Random Forest, KNN, their equal-weight ensemble and
freshly fitted ARIMA/SARIMA under daily chronological refitting. ML uses the
updated 60-feature, quality-screened and augmented pipeline; time-series fits
retain gaps on their actual hourly grid. Validation on 11--24 November selects
@LABEL@ as the final concentration model. On the fixed rolling test,
25 November--8 December 2026, mean shared-test MAE is @TEST@~\unit{} and
persistence-relative skill is @SKILL@\%, with a daily-block bootstrap interval
of [@LOW@\%, @HIGH@\%]. The same forecast path supplies the category output.
The main results compare all methods under W3M; the calendar ablation holds the final ensemble fixed. All-available
scores, missing-fit logs and category support qualify the headline results:
incomplete history, excluded events, rare severe categories and a two-station,
two-week test limit generalization.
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
