#@title Model and calendar-selection implementation
#@title Model and calendar-selection implementation
from pathlib import Path
from collections import OrderedDict
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib, json, os, time, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.neighbors import KNeighborsRegressor, KNeighborsClassifier
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, accuracy_score, f1_score, balanced_accuracy_score, confusion_matrix
from sklearn.utils.class_weight import compute_sample_weight
from threadpoolctl import threadpool_limits
import xgboost as xgb
from statsmodels.tsa.statespace.sarimax import SARIMAX

TZ = 'Asia/Ho_Chi_Minh'
HORIZONS = (1,2,3)
MODELS = ('XGBoost','RF','KNN','ARIMA','SARIMA')
STATIONS = ('4946812','6123215')
CLASS_NAMES = ['Tốt','Trung bình','Kém','Xấu','Rất xấu','Nguy hại']
SEED = 42
CASES = OrderedDict([
    ('W1M',('Trailing 1 month','window',1)),
    ('W3M',('Trailing 3 months','window',3)),
    ('W1Y',('Trailing 1 year','window',12)),
    ('W3Y',('Trailing 3 years','window',36)),
    ('M_DAY',('Matching day each month','monthly','day')),
    ('M_WEEK',('Matching week each month','monthly','week')),
    ('Y_DAY',('Matching day each year','yearly','day')),
    ('Y_WEEK',('Matching week each year','yearly','week')),
    ('Y_MONTH',('Matching month each year','yearly','month')),
])
VALIDATION_DAYS = ['2026-11-11','2026-11-18','2026-11-24']
TEST_DAYS = [str(d.date()) for d in pd.date_range('2026-11-25','2026-12-08',freq='D')]
ORIGIN_HOURS = (1,7,13,19)
WEATHER = ['temperature_2m','relative_humidity_2m','surface_pressure','precipitation','rain','cloud_cover','wind_speed_10m','wind_direction_10m','wind_gusts_10m','boundary_layer_height']
ROOT = Path('.')
DATA = None
NUMERIC = None
SOURCE_HASH = None


def calendar_block(anchor,kind):
    anchor = pd.Timestamp(anchor).normalize()
    if kind=='day':
        return anchor,anchor+pd.Timedelta(days=1)
    if kind=='week':
        left = anchor-pd.Timedelta(days=anchor.dayofweek)
        return left,left+pd.Timedelta(days=7)
    if kind=='month':
        left = anchor.replace(day=1)
        return left,left+pd.DateOffset(months=1)
    raise ValueError(kind)


def intervals(case,day):
    day = pd.Timestamp(day)
    day = day.tz_localize(TZ) if day.tzinfo is None else day.tz_convert(TZ)
    day = day.normalize()
    _,family,width = CASES[case]
    lower = day-pd.DateOffset(years=3)
    if family=='window':
        return [(day-pd.DateOffset(months=width),day,0)]
    periods = range(1,37) if family=='monthly' else range(1,4)
    result=[]
    for lag in periods:
        anchor = day-pd.DateOffset(months=lag) if family=='monthly' else day-pd.DateOffset(years=lag)
        left,right = calendar_block(anchor,width)
        left,right = max(left,lower),min(right,day)
        if left<right:
            result.append((left,right,lag))
    return result


def selection(case,day,index):
    mask=np.zeros(len(index),dtype=bool)
    for left,right,_ in intervals(case,day):
        mask |= (index>=left)&(index<right)
    return mask


def nowcast(values):
    values=np.asarray(values,dtype=float)[-12:]
    if len(values)==0 or np.isfinite(values[-3:]).sum()<2:
        return np.nan
    valid=np.isfinite(values)
    available=values[valid]
    weight=max(available.min()/available.max(),.5) if available.max()>0 else 1.
    weights=weight**np.arange(len(values))[::-1]
    return float(np.sum(values[valid]*weights[valid])/weights[valid].sum())


def aqi(value):
    if not np.isfinite(value): return np.nan
    return float(round(np.interp(np.clip(value,0,500),[0,25,50,80,150,250,350,500],[0,50,100,150,200,300,400,500])))


def category(value):
    score=aqi(value)
    return float(np.searchsorted([50,100,150,200,300],score,side='left')) if np.isfinite(score) else np.nan


def forecast_categories(history,path):
    return np.array([category(nowcast(np.r_[history,path[:h]])) for h in HORIZONS])


def load_data(path):
    global DATA,NUMERIC,SOURCE_HASH
    path=Path(path)
    raw=pd.read_csv(path,float_precision='round_trip',dtype={'openaq_location_id':str})
    raw['time_local']=pd.to_datetime(raw.time_local,utc=True).dt.tz_convert(TZ)
    assert not raw.duplicated(['openaq_location_id','time_local']).any()
    raw['pm25']=pd.to_numeric(raw.pm25,errors='coerce')
    raw['pm25']=raw.pm25.where(np.isfinite(raw.pm25)&raw.pm25.ge(0))
    SOURCE_HASH=hashlib.sha256(path.read_bytes()).hexdigest()
    parts=[]
    numeric=None
    for sid,g in raw.groupby('openaq_location_id'):
        g=g.set_index('time_local').sort_index().asfreq('h')
        p=g.pm25
        features=pd.DataFrame({'pm25':p},index=g.index)
        cols=['pm25']
        for lag in (1,2,3,6,12,24,48):
            c=f'lag_{lag}h';features[c]=p.shift(lag);cols.append(c)
        for width in (6,12,24):
            r=p.shift(1).rolling(width,min_periods=max(2,width//2))
            for stat in ('mean','std'):
                c=f'{stat}_{width}h';features[c]=getattr(r,stat)();cols.append(c)
        features['change_3h']=p-p.shift(3)
        features['change_24h']=p-p.shift(24)
        features['ewm_12h']=p.shift(1).ewm(span=12,adjust=False,min_periods=6).mean()
        cols+=['change_3h','change_24h','ewm_12h']
        for values,period,label in [(g.index.hour,24,'hour'),(g.index.dayofweek,7,'dow'),(g.index.dayofyear,365.25,'year')]:
            for name,fn in [('sin',np.sin),('cos',np.cos)]:
                c=f'{label}_{name}';features[c]=fn(2*np.pi*values/period);cols.append(c)
        for c in WEATHER:
            features[c]=g[c] if c in g else np.nan
            cols.append(c)
        angle=np.deg2rad(features.wind_direction_10m)
        features['wind_east']=-features.wind_speed_10m*np.sin(angle)
        features['wind_north']=-features.wind_speed_10m*np.cos(angle)
        features['ventilation']=features.wind_speed_10m/3.6*features.boundary_layer_height
        features['rain_24h']=features.rain.rolling(24,min_periods=12).sum()
        features['nowcast']=p.rolling(12,min_periods=1).apply(nowcast,raw=True)
        cols+=['wind_east','wind_north','ventilation','rain_24h','nowcast']
        features['current_class']=features.nowcast.map(category)
        for h in HORIZONS:
            features[f'reg_{h}']=p.shift(-h)
            features[f'class_{h}']=features.current_class.shift(-h)
        features['station']=str(sid)
        features.index.name='time'
        parts.append(features.reset_index())
        numeric=cols
    DATA=pd.concat(parts,ignore_index=True).replace([np.inf,-np.inf],np.nan)
    NUMERIC=numeric
    (ROOT/'cache').mkdir(parents=True,exist_ok=True)
    (ROOT/'results').mkdir(parents=True,exist_ok=True)
    return raw


def origins(day):
    day=pd.Timestamp(day,tz=TZ)
    return pd.DatetimeIndex([day+pd.Timedelta(hours=h) for h in ORIGIN_HOURS])


def evaluation(day,h,station=None):
    g=DATA[DATA.time.isin(origins(day)) & DATA.station.isin(STATIONS)]
    if station is not None: g=g[g.station.eq(station)]
    return g.dropna(subset=['pm25','nowcast',f'reg_{h}',f'class_{h}']).copy()


def training(case,day,h):
    cutoff=pd.Timestamp(day,tz=TZ)
    selected=selection(case,cutoff,pd.DatetimeIndex(DATA.time))
    target_selected=selection(case,cutoff,pd.DatetimeIndex(DATA.time+pd.Timedelta(hours=h)))
    valid=selected & target_selected & ((DATA.time+pd.Timedelta(hours=h))<cutoff)
    return DATA.loc[valid].dropna(subset=['pm25',f'reg_{h}',f'class_{h}'])


def cache_key(*items):
    return hashlib.sha256(json.dumps([SOURCE_HASH,'calendar18-v1',*items],sort_keys=True,default=str).encode()).hexdigest()


def atomic_csv(table,path):
    temporary=path.with_suffix(path.suffix+'.tmp')
    table.to_csv(temporary,index=False)
    temporary.replace(path)


def records(frame,pred,case,model,task,h,split):
    return pd.DataFrame({'split':split,'day':frame.time.dt.strftime('%Y-%m-%d'),'station':frame.station,
        'origin':frame.time,'horizon':h,'case':case,'task':task,'model':model,
        'actual':frame[f'{task}_{h}'],'prediction':np.asarray(pred)})


def init_worker(path,root):
    global ROOT
    ROOT=Path(root)
    load_data(path)
    threadpool_limits(1)


def ml_job(case,model):
    predictions=[];status=[];fitted_cache=OrderedDict()
    for day in VALIDATION_DAYS+TEST_DAYS:
        split='validation' if day in VALIDATION_DAYS else 'test'
        for h in HORIZONS:
            train=training(case,day,h)
            ev=evaluation(day,h)
            key=cache_key('ML',case,model,h,train.index.tolist())
            start=time.monotonic()
            try:
                if len(train)<12 or ev.empty:
                    raise ValueError('insufficient selected training examples or evaluation data')
                if key in fitted_cache:
                    prep,reg,clf=fitted_cache[key]
                    hit=True
                else:
                    hit=False
                    prep=ColumnTransformer([
                        ('numeric',make_pipeline(SimpleImputer(strategy='median',add_indicator=True,keep_empty_features=True),StandardScaler()),NUMERIC),
                        ('station',OneHotEncoder(handle_unknown='ignore',sparse_output=False),['station'])])
                    xt=prep.fit_transform(train[NUMERIC+['station']]).astype('float32')
                    yr=train[f'reg_{h}'].to_numpy()
                    yc=train[f'class_{h}'].to_numpy(dtype=int)
                    if model=='XGBoost':
                        common={'max_depth':4,'eta':.05,'subsample':.9,'colsample_bytree':.9,'seed':SEED,'nthread':1,'tree_method':'hist'}
                        reg=xgb.train({**common,'objective':'reg:squarederror'},xgb.DMatrix(xt,label=yr),num_boost_round=80)
                        clf=xgb.train({**common,'objective':'multi:softprob','num_class':6,'base_score':.5},
                            xgb.DMatrix(xt,label=yc,weight=compute_sample_weight('balanced',yc)),num_boost_round=80)
                    elif model=='RF':
                        reg=RandomForestRegressor(n_estimators=80,max_depth=12,min_samples_leaf=2,max_features='sqrt',n_jobs=1,random_state=SEED).fit(xt,yr)
                        clf=RandomForestClassifier(n_estimators=80,max_depth=12,min_samples_leaf=2,max_features='sqrt',class_weight='balanced',n_jobs=1,random_state=SEED).fit(xt,yc)
                    else:
                        k=min(7,len(train))
                        reg=KNeighborsRegressor(n_neighbors=k,weights='distance',n_jobs=1).fit(xt,yr)
                        clf=KNeighborsClassifier(n_neighbors=k,weights='distance',n_jobs=1).fit(xt,yc)
                    fitted_cache[key]=(prep,reg,clf)
                    if len(fitted_cache)>6: fitted_cache.popitem(last=False)
                xe=prep.transform(ev[NUMERIC+['station']]).astype('float32')
                if model=='XGBoost':
                    pr=np.maximum(reg.predict(xgb.DMatrix(xe)),0)
                    pc=clf.predict(xgb.DMatrix(xe)).argmax(axis=1)
                else:
                    pr=np.maximum(reg.predict(xe),0);pc=clf.predict(xe)
                predictions+=[records(ev,pr,case,model,'reg',h,split),records(ev,pc,case,model,'class',h,split)]
                state='ok'
            except Exception as e:
                state=str(e);hit=False
            status.append({'day':day,'case':case,'model':model,'station':'pooled','horizon':h,
                'n_train':len(train),'training_classes':int(train[f'class_{h}'].nunique()),
                'status':state,'cache_hit':hit,'seconds':time.monotonic()-start})
            atomic_csv(pd.DataFrame(status),ROOT/'cache'/f'PROGRESS_ML_{case}_{model}.csv')
    pred=pd.concat(predictions,ignore_index=True) if predictions else pd.DataFrame()
    log=pd.DataFrame(status)
    atomic_csv(pred,ROOT/'cache'/f'ML_{case}_{model}.csv')
    atomic_csv(log,ROOT/'cache'/f'STATUS_ML_{case}_{model}.csv')
    return len(pred),int(log.status.ne('ok').sum())


def ts_job(case,model,station):
    series=DATA[DATA.station.eq(station)].set_index('time').pm25.sort_index()
    predictions=[];status=[];fitted_cache=OrderedDict();previous_params=None
    for day in VALIDATION_DAYS+TEST_DAYS:
        cutoff=pd.Timestamp(day,tz=TZ)
        split='validation' if day in VALIDATION_DAYS else 'test'
        mask=selection(case,cutoff,series.index)
        selected=series.where(mask).loc[:cutoff-pd.Timedelta(hours=1)]
        good=selected.dropna()
        start=time.monotonic();hit=False;season_support=0
        try:
            if len(good)<12: raise ValueError('fewer than 12 selected observed hours')
            hist=selected.loc[good.index[0]:good.index[-1]].asfreq('h')
            assert hist.index.max()<cutoff
            season_support=int((hist.notna() & hist.shift(24).notna()).sum())
            mean=float(good.mean());scale=max(float(good.std()),1.)
            signature=cache_key('TS',case,model,station,list(good.index.astype(str)),good.to_list())
            if signature in fitted_cache:
                fitted,mean,scale=fitted_cache[signature];hit=True
            else:
                seasonal=(1,0,0,24) if model=='SARIMA' else (0,0,0,0)
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore')
                    mod=SARIMAX((hist-mean)/scale,order=(1,0,1),seasonal_order=seasonal,trend='c',
                        enforce_stationarity=True,enforce_invertibility=True)
                    fit_kwargs={'disp':False,'maxiter':60,'cov_type':'none'}
                    if previous_params is not None and len(previous_params)==len(mod.param_names):
                        fit_kwargs['start_params']=previous_params
                    fitted=mod.fit(**fit_kwargs)
                    if not fitted.mle_retvals.get('converged',False):
                        fitted=mod.fit(start_params=fitted.params,method='powell',maxiter=45,disp=False,cov_type='none')
                    if not fitted.mle_retvals.get('converged',False):
                        raise ValueError('optimizer did not converge')
                previous_params=np.asarray(fitted.params).copy()
                fitted_cache[signature]=(fitted,mean,scale)
                if len(fitted_cache)>1: fitted_cache.popitem(last=False)
            consumed=hist.index[-1]
            state=fitted
            for origin in origins(day):
                idx=pd.date_range(consumed+pd.Timedelta(hours=1),origin,freq='h')
                if len(idx):
                    updates=series.reindex(idx)
                    updates=updates.where(idx>=cutoff-pd.Timedelta(hours=48))
                    assert updates.index.max()<=origin
                    with warnings.catch_warnings():
                        warnings.simplefilter('ignore')
                        state=state.extend((updates-mean)/scale)
                    consumed=origin
                path=np.maximum(np.asarray(state.forecast(3))*scale+mean,0)
                if not np.isfinite(path).all(): raise ValueError('non-finite forecast')
                history=series.reindex(pd.date_range(origin-pd.Timedelta(hours=11),origin,freq='h')).to_numpy()
                cats=forecast_categories(history,path)
                for h in HORIZONS:
                    ev=evaluation(day,h,station)
                    ev=ev[ev.time.eq(origin)]
                    if len(ev) and np.isfinite(cats[h-1]):
                        predictions+=[records(ev,[path[h-1]],case,model,'reg',h,split),records(ev,[cats[h-1]],case,model,'class',h,split)]
            state_label='ok'
        except Exception as e:
            state_label=str(e)
        status.append({'day':day,'case':case,'model':model,'station':station,'horizon':0,'n_train':len(good),
            'seasonal_lag_pairs':season_support,'limited_seasonal_support':model=='SARIMA' and season_support<24,
            'status':state_label,'cache_hit':hit,'seconds':time.monotonic()-start})
        atomic_csv(pd.DataFrame(status),ROOT/'cache'/f'PROGRESS_TS_{case}_{model}_{station}.csv')
    pred=pd.concat(predictions,ignore_index=True) if predictions else pd.DataFrame()
    log=pd.DataFrame(status)
    atomic_csv(pred,ROOT/'cache'/f'TS_{case}_{model}_{station}.csv')
    atomic_csv(log,ROOT/'cache'/f'STATUS_TS_{case}_{model}_{station}.csv')
    return len(pred),int(log.status.ne('ok').sum())


def run_experiments(path,root='.',workers=6,resume=True):
    global ROOT
    ROOT=Path(root).resolve()
    path=str(Path(path).resolve())
    load_data(path)
    config={'source_sha256':SOURCE_HASH,'cases':CASES,'models':MODELS,'stations':STATIONS,
        'validation_days':VALIDATION_DAYS,'test_days':TEST_DAYS,'origin_hours':ORIGIN_HOURS,
        'refit':'daily, at 00:00; daily selection moves with forecast date','seed':SEED,
        'forecast_context':'ML causal lags/rolling observations; TS last 48h conditioning without parameter refit; 12h NowCast for categories',
        'counts':{'tasks':2,'selectors':9,'pipelines':18,'models_per_pipeline':5,'model_pipeline_combinations':90},
        'model_parameters':{'XGBoost':{'rounds':80,'max_depth':4,'eta':.05,'subsample':.9,'colsample_bytree':.9},
            'RF':{'trees':80,'max_depth':12,'min_samples_leaf':2,'max_features':'sqrt'},
            'KNN':{'neighbors':7,'weights':'distance','scaling':'training-only standard scaling'},
            'ARIMA':{'order':[1,0,1],'trend':'c'},'SARIMA':{'order':[1,0,1],'seasonal_order':[1,0,0,24],'trend':'c'}},
        'category_names':CLASS_NAMES,'macro_f1':'actual-present classes within the same comparison subset; all-six F1 secondary',
        'sampling':'full historical calendar day, Monday-Sunday week, or calendar month containing matching date; current period excluded; clips to preceding 3 years',
        'version':'calendar18-v1'}
    manifest=ROOT/'cache'/'run_config.json'
    if manifest.exists() and json.loads(manifest.read_text())!=json.loads(json.dumps(config)):
        if any((ROOT/'cache').glob('*.csv')): raise RuntimeError('Cache configuration differs; use a fresh cache directory.')
    manifest.write_text(json.dumps(config,indent=2,ensure_ascii=False))
    jobs=[]
    for case in CASES:
        for model in MODELS[:3]:
            filename=ROOT/'cache'/f'ML_{case}_{model}.csv'
            status_file=ROOT/'cache'/f'STATUS_ML_{case}_{model}.csv'
            if not(resume and filename.exists() and status_file.exists()):jobs.append(('ML',(case,model)))
        for model in MODELS[3:]:
            for station in STATIONS:
                filename=ROOT/'cache'/f'TS_{case}_{model}_{station}.csv'
                status_file=ROOT/'cache'/f'STATUS_TS_{case}_{model}_{station}.csv'
                if not(resume and filename.exists() and status_file.exists()):jobs.append(('TS',(case,model,station)))
    print(f'18 pipelines; 90 model–pipeline combinations; {len(jobs)} compute jobs; daily refitting.',flush=True)
    if jobs:
        with ProcessPoolExecutor(max_workers=workers,initializer=init_worker,initargs=(path,str(ROOT))) as pool:
            futures={pool.submit(ml_job if kind=='ML' else ts_job,*args):(kind,args) for kind,args in jobs}
            for i,future in enumerate(as_completed(futures),1):
                kind,args=futures[future]
                try:
                    n,fail=future.result()
                    print(f'{i}/{len(jobs)} {kind} {args}: {n} predictions; {fail} unavailable fit-days/horizons',flush=True)
                except Exception as e:
                    print('JOB ERROR',kind,args,repr(e),flush=True)
                    raise
    parts=[]
    for p in list((ROOT/'cache').glob('ML_*.csv'))+list((ROOT/'cache').glob('TS_*.csv')):
        try:
            part=pd.read_csv(p,dtype={'station':str})
            if len(part): parts.append(part)
        except pd.errors.EmptyDataError:pass
    pred=pd.concat(parts,ignore_index=True)
    pred['origin']=pd.to_datetime(pred.origin,utc=True).dt.tz_convert(TZ)
    assert not pred.duplicated(['task','case','model','station','origin','horizon']).any()
    logs=pd.concat([pd.read_csv(p) for p in (ROOT/'cache').glob('STATUS_*.csv')],ignore_index=True)
    pred.to_csv(ROOT/'results'/'predictions.csv',index=False)
    logs.to_csv(ROOT/'results'/'fit_status.csv',index=False)
    (ROOT/'results'/'metadata.json').write_text(json.dumps(config,indent=2,ensure_ascii=False))
    return pred,logs
