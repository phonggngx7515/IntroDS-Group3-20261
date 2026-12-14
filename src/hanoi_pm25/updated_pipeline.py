"""Updated 60-feature protocol, copied from the final project notebook.

The original engine remains the source of calendar, hourly-grid and NowCast rules.
"""
from pathlib import Path
from collections import OrderedDict
import hashlib, json, time, warnings
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import NearestNeighbors, KNeighborsRegressor
from sklearn.ensemble import RandomForestRegressor
from threadpoolctl import threadpool_limits
import xgboost as xgb
from statsmodels.tsa.statespace.sarimax import SARIMAX
from . import engine as e

VALIDATION_DAYS = [str(d.date()) for d in pd.date_range('2026-11-11','2026-11-24')]
DAYS = VALIDATION_DAYS + e.TEST_DAYS
GRID = [(80,4,.05),(200,4,.05),(400,4,.03),(200,3,.05),(200,6,.05),(400,6,.02)]
MODELS = ('XGBoost','RF','KNN','Ensemble','ARIMA','SARIMA')
CASE = 'W1Y'
FEATURES = []
stations = []
BAD = {}
OUT = None
CHOSEN = None
RAW = None

def engineer(d):
    """Past-only features; everything is known at the issue time."""
    by = d.groupby('station', sort=False)
    p = d.pm25
    new = {}
    for k in (1, 2):
        new[f'diff_{k}h'] = p - by.pm25.shift(k)
    new['accel_1h'] = p - 2 * by.pm25.shift(1) + by.pm25.shift(2)
    for k in (4, 5):
        new[f'lag_{k}h'] = by.pm25.shift(k)
    filled = by.pm25.ffill(limit=3)
    for k in (1, 2, 3, 6):
        new[f'lag_{k}h_filled'] = filled.groupby(d.station, sort=False).shift(k)
    new['obs_24h'] = d.assign(o=p.notna().astype(float)).groupby('station', sort=False).o.rolling(24, min_periods=1).sum().reset_index(level=0, drop=True)
    panel = d.pivot(index='time', columns='station', values='pm25')

    def attach(function):
        long = pd.concat({s: function(panel.drop(columns=s)) for s in panel}, names=['station', 'time'])
        return pd.Series(long.reindex(pd.MultiIndex.from_frame(d[['station', 'time']])).to_numpy(), index=d.index)
    new['neighbor_mean'] = attach(lambda o: o.mean(axis=1))
    new['neighbor_max'] = attach(lambda o: o.max(axis=1))
    new['neighbor_change_1h'] = attach(lambda o: (o - o.shift(1)).mean(axis=1))
    new['own_minus_neighbor'] = p - new['neighbor_mean']
    temp, rh = (d.temperature_2m, d.relative_humidity_2m.clip(1, 100))
    gamma = np.log(rh / 100) + 17.62 * temp / (243.12 + temp)
    new['dewpoint_spread'] = temp - 243.12 * gamma / (17.62 - gamma)
    new['stagnation'] = ((d.wind_speed_10m < 5) & (d.boundary_layer_height < 200)).astype(float)
    new['inv_ventilation'] = 1 / (d.ventilation + 100)
    for column in ['boundary_layer_height', 'surface_pressure', 'wind_speed_10m']:
        new[f'{column}_trend_3h'] = d[column] - by[column].shift(3)
    new['rain_3h'] = by.precipitation.rolling(3, min_periods=1).sum().reset_index(level=0, drop=True)
    spell = (d.precipitation > 0.1).groupby(d.station, sort=False).cumsum()
    new['hours_since_rain'] = d.groupby([d.station, spell], sort=False).cumcount().clip(upper=240).astype(float)
    return pd.DataFrame(new, index=d.index).replace([np.inf, -np.inf], np.nan)

def suspect_keys(cutoff):
    """(station, time) of readings that look faulty, judged only from data before the cutoff."""
    keys = []
    for station, g in e.DATA[e.DATA.time < cutoff].groupby('station'):
        x = g.set_index('time').pm25
        same = x.eq(x.shift()) & x.notna()
        run = same.groupby((~same).cumsum()).transform('sum')
        bad = x.eq(0) | (run >= 5) & x.notna() | (x - x.shift() > 50) & (x - x.shift(-1) > 50)
        keys += [(station, t) for t in x.index[bad]]
    return pd.MultiIndex.from_tuples(keys, names=['station', 'time'])

def onehot(frame):
    return np.stack([(frame.station == s).to_numpy(float) for s in stations], axis=1)

def augment(train, h, quantile=0.9):
    """Interpolate between each high-pollution row and one of its 5 nearest high-pollution rows."""
    rng = np.random.default_rng(e.SEED)
    rare = train[train[f'reg_{h}'] >= train[f'reg_{h}'].quantile(quantile)]
    if len(rare) < 10:
        return train
    z = rare[FEATURES].fillna(rare[FEATURES].median()).fillna(0)
    z = (z - z.mean()) / (z.std() + 1e-09)
    near = NearestNeighbors(n_neighbors=6).fit(z).kneighbors(z, return_distance=False)[:, 1:]
    partner = near[np.arange(len(rare)), rng.integers(0, 5, len(rare))]
    columns = list(dict.fromkeys(FEATURES + [f'reg_{h}']))
    base = rare[columns].to_numpy(float)
    synthetic = rare.copy()
    synthetic[columns] = base + rng.random(len(rare))[:, None] * (base[partner] - base)
    return pd.concat([train, synthetic], ignore_index=True)

def cleaned(day, h, bad):
    train = e.training(CASE, day, h)
    now_bad = pd.MultiIndex.from_arrays([train.station, train.time]).isin(bad)
    next_bad = pd.MultiIndex.from_arrays([train.station, train.time + pd.Timedelta(hours=h)]).isin(bad)
    return train[~(now_bad | next_bad)]

class Transform:
    """Fitted preprocessing for new rows; picklable, so it can be shipped with the model."""

    def __init__(self, imputer, scaler):
        self.imputer, self.scaler = (imputer, scaler)

    def __call__(self, rows):
        z = self.scaler.transform(self.imputer.transform(rows[FEATURES]))
        return np.hstack([z, onehot(rows)]).astype('float32')

def prepare(train, h, direction, augmented=True):
    """Fit every transformation on training rows only; return the matrix and a function for new rows."""
    if augmented:
        train = augment(train, h)
    imputer = SimpleImputer(strategy='median', add_indicator=True, keep_empty_features=True)
    x = imputer.fit_transform(train[FEATURES])
    scaler = StandardScaler().fit(x)
    y = (train[f'reg_{h}'] - train.pm25).to_numpy(float)
    return (np.hstack([scaler.transform(x), onehot(train)]).astype('float32'), y, Transform(imputer, scaler))


def initialize(data, output):
    global FEATURES, stations, BAD, OUT, RAW
    threadpool_limits(1)
    OUT = Path(output).resolve()
    e.ROOT = OUT
    RAW = e.load_data(data)
    extra = engineer(e.DATA)
    e.DATA = pd.concat([e.DATA.drop(columns=[c for c in extra if c in e.DATA]), extra], axis=1)
    FEATURES = e.NUMERIC + [c for c in extra if c not in e.NUMERIC]
    assert len(FEATURES) == 60
    stations = sorted(e.DATA.station.unique())
    BAD = {day: suspect_keys(pd.Timestamp(day, tz=e.TZ)) for day in DAYS}
    (OUT/'jobs').mkdir(exist_ok=True)


def issue_rows(day):
    return e.DATA[e.DATA.time.isin(e.origins(day)) & e.DATA.station.isin(e.STATIONS)].dropna(subset=['pm25','nowcast'])


def train_xgb(x, y, setting):
    rounds, depth, eta = setting
    return xgb.train({'max_depth':depth,'eta':eta,'subsample':.9,'colsample_bytree':.9,
                      'seed':e.SEED,'tree_method':'hist','objective':'reg:absoluteerror','nthread':1},
                     xgb.DMatrix(x,label=y),num_boost_round=rounds)


def tune_day(day):
    global CASE
    CASE='W1Y'
    target=OUT/'jobs'/f'tune_{day}.csv'
    if target.exists(): return str(target)
    issue=issue_rows(day)
    scores=[]
    for h in e.HORIZONS:
        train=cleaned(day,h,BAD[day])
        x,y,transform=prepare(train,h,'A: full + augment')
        xe=transform(issue)
        actual=issue[f'reg_{h}'].to_numpy()
        for j,setting in enumerate(GRID):
            model=train_xgb(x,y,setting)
            pred=np.maximum(issue.pm25.to_numpy()+model.inplace_predict(xe),0)
            valid=np.isfinite(actual)
            scores.append({'day':day,'horizon':h,'candidate':j,'n':int(valid.sum()),
                           'absolute_error_sum':float(np.abs(pred[valid]-actual[valid]).sum())})
    e.atomic_csv(pd.DataFrame(scores),target)
    return str(target)


def path_records(day, case, model, issue, paths):
    rows=[]
    history={s:g.set_index('time').pm25 for s,g in e.DATA[e.DATA.station.isin(e.STATIONS)].groupby('station')}
    split='validation' if day in VALIDATION_DAYS else 'test'
    for (_,row),path in zip(issue.iterrows(),paths):
        past=history[row.station].reindex(pd.date_range(row.time-pd.Timedelta(hours=11),row.time,freq='h')).to_numpy()
        cats=e.forecast_categories(past,path)
        for j,h in enumerate(e.HORIZONS):
            if not all(np.isfinite(v) for v in (row[f'reg_{h}'],row[f'class_{h}'],path[j],cats[j])): continue
            base={'split':split,'case':case,'model':model,'station':row.station,'origin':row.time,'horizon':h}
            rows.extend([{**base,'task':'reg','actual':row[f'reg_{h}'],'prediction':path[j]},
                         {**base,'task':'class','actual':row[f'class_{h}'],'prediction':cats[j]}])
    return rows


def ml_day(args):
    global CASE
    case,day=args
    CASE=case
    target=OUT/'jobs'/f'ml_{case}_{day}.csv'
    logtarget=OUT/'jobs'/f'ml_status_{case}_{day}.csv'
    if target.exists() and logtarget.exists(): return str(target)
    issue=issue_rows(day)
    paths={m:np.full((len(issue),3),np.nan) for m in MODELS[:4]}
    status=[]
    for j,h in enumerate(e.HORIZONS):
        start=time.monotonic()
        train=cleaned(day,h,BAD[day])
        if len(train)<30:
            status.append({'case':case,'day':day,'model':'ML','horizon':h,'n_train':len(train),'status':'fewer than 30 eligible rows'})
            continue
        x,y,transform=prepare(train,h,'A: full + augment')
        xe=transform(issue)
        for name in MODELS[:3]:
            fit_start=time.monotonic()
            if name=='XGBoost':
                model=train_xgb(x,y,CHOSEN)
                pred=model.inplace_predict(xe)
            elif name=='RF':
                model=RandomForestRegressor(n_estimators=80,max_depth=12,min_samples_leaf=2,
                            max_features='sqrt',n_jobs=1,random_state=e.SEED).fit(x,y)
                pred=model.predict(xe)
            else:
                model=KNeighborsRegressor(n_neighbors=7,weights='distance',n_jobs=1).fit(x,y)
                pred=model.predict(xe)
            paths[name][:,j]=np.maximum(issue.pm25.to_numpy()+pred,0)
            status.append({'case':case,'day':day,'model':name,'horizon':h,'station':'pooled','n_train':len(train),
                           'n_augmented':len(x),'columns':x.shape[1],'status':'ok','seconds':time.monotonic()-fit_start})
        paths['Ensemble'][:,j]=(paths['XGBoost'][:,j]+paths['RF'][:,j])/2
    rows=[]
    for name,path in paths.items(): rows.extend(path_records(day,case,name,issue,path))
    e.atomic_csv(pd.DataFrame(rows),target)
    e.atomic_csv(pd.DataFrame(status),logtarget)
    return str(target)


def ts_series(case, day, station):
    """Mask historically flagged readings without compressing calendar gaps."""
    cutoff=pd.Timestamp(day,tz=e.TZ)
    series=e.DATA[e.DATA.station.eq(station)].set_index('time').pm25.sort_index()
    bad=BAD[day]
    flags=bad[bad.get_level_values('station')==station].get_level_values('time')
    selected=series.where(e.selection(case,cutoff,series.index) & (series.index<cutoff))
    return series,selected.mask(selected.index.isin(flags)).loc[:cutoff-pd.Timedelta(hours=1)]


def ts_case(args):
    case,model,station=args
    target=OUT/'jobs'/f'ts_{case}_{model}_{station}.csv'
    logtarget=OUT/'jobs'/f'ts_status_{case}_{model}_{station}.csv'
    if target.exists() and logtarget.exists(): return str(target)
    predictions=[];status=[];fitted_cache=OrderedDict();previous_params=None
    for day in DAYS:
        start=time.monotonic();hit=False;season_support=0
        cutoff=pd.Timestamp(day,tz=e.TZ)
        series,selected=ts_series(case,day,station)
        good=selected.dropna()
        try:
            if len(good)<12: raise ValueError('fewer than 12 selected observed hours')
            hist=selected.loc[good.index[0]:good.index[-1]].asfreq('h')
            season_support=int((hist.notna() & hist.shift(24).notna()).sum())
            mean=float(good.mean());scale=max(float(good.std()),1.)
            signature=e.cache_key('updated-ts',case,model,station,list(good.index.astype(str)),good.to_list())
            if signature in fitted_cache:
                fitted,mean,scale=fitted_cache[signature];hit=True
            else:
                seasonal=(1,0,0,24) if model=='SARIMA' else (0,0,0,0)
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore')
                    mod=SARIMAX((hist-mean)/scale,order=(1,0,1),seasonal_order=seasonal,trend='c',
                                enforce_stationarity=True,enforce_invertibility=True)
                    kwargs={'disp':False,'maxiter':60,'cov_type':'none'}
                    if previous_params is not None and len(previous_params)==len(mod.param_names): kwargs['start_params']=previous_params
                    fitted=mod.fit(**kwargs)
                    if not fitted.mle_retvals.get('converged',False):
                        fitted=mod.fit(start_params=fitted.params,method='powell',maxiter=45,disp=False,cov_type='none')
                    if not fitted.mle_retvals.get('converged',False): raise ValueError('optimizer did not converge')
                previous_params=np.asarray(fitted.params).copy()
                fitted_cache[signature]=(fitted,mean,scale)
                if len(fitted_cache)>1: fitted_cache.popitem(last=False)
            state=fitted;consumed=hist.index[-1]
            issue=issue_rows(day);issue=issue[issue.station.eq(station)]
            paths=[]
            for origin in e.origins(day):
                idx=pd.date_range(consumed+pd.Timedelta(hours=1),origin,freq='h')
                if len(idx):
                    updates=series.reindex(idx).where(idx>=cutoff-pd.Timedelta(hours=48))
                    # Historical quality decisions use pre-cutoff data only. Intraday readings
                    # are conditioned on as observed, without looking ahead to classify spikes.
                    oldflags=BAD[day][BAD[day].get_level_values('station')==station].get_level_values('time')
                    updates=updates.mask(updates.index.isin(oldflags))
                    with warnings.catch_warnings():
                        warnings.simplefilter('ignore');state=state.extend((updates-mean)/scale)
                    consumed=origin
                path=np.maximum(np.asarray(state.forecast(3))*scale+mean,0)
                if not np.isfinite(path).all(): raise ValueError('nonfinite forecast')
                ev=issue[issue.time.eq(origin)]
                if len(ev): predictions.extend(path_records(day,case,model,ev,[path]))
            label='ok'
        except (ValueError, np.linalg.LinAlgError) as error:
            label=str(error)
        status.append({'day':day,'case':case,'model':model,'station':station,'horizon':0,'n_train':len(good),
                       'seasonal_lag_pairs':season_support,'status':label,'cache_hit':hit,'seconds':time.monotonic()-start})
        e.atomic_csv(pd.DataFrame(status),OUT/'jobs'/f'progress_ts_{case}_{model}_{station}.csv')
    e.atomic_csv(pd.DataFrame(predictions),target);e.atomic_csv(pd.DataFrame(status),logtarget)
    return str(target)
