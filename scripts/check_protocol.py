import tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from hanoi_pm25 import engine as e
ref=pd.Timestamp('2026-12-10',tz=e.TZ)
assert e.calendar_block(ref-pd.DateOffset(months=1),'day')==(pd.Timestamp('2026-11-10',tz=e.TZ),pd.Timestamp('2026-11-11',tz=e.TZ))
assert e.calendar_block(ref-pd.DateOffset(months=1),'week')==(pd.Timestamp('2026-11-09',tz=e.TZ),pd.Timestamp('2026-11-16',tz=e.TZ))
assert e.calendar_block(ref-pd.DateOffset(years=1),'month')==(pd.Timestamp('2025-12-01',tz=e.TZ),pd.Timestamp('2026-01-01',tz=e.TZ))
for case in e.CASES:
    assert all(a<b<=ref and a>=ref-pd.DateOffset(years=3) for a,b,_ in e.intervals(case,ref))
assert e.intervals('M_DAY',ref)[0][0]!=e.intervals('M_DAY',ref-pd.Timedelta(days=2))[0][0]
assert e.calendar_block(pd.Timestamp('2024-02-29',tz=e.TZ)-pd.DateOffset(years=1),'day')[0]==pd.Timestamp('2023-02-28',tz=e.TZ)
for value,label in [(25,0),(50,1),(80,2),(150,3),(250,4),(500,5)]:
    assert e.category(e.nowcast(np.repeat(value,12)))==label
root=Path(tempfile.mkdtemp());e.ROOT=root
e.load_data(Path(__file__).resolve().parents[1]/'data/raw/hanoi_station_history_for_experiments.csv')
for case in e.CASES:
    for h in e.HORIZONS:
        train=e.training(case,'2026-11-25',h)
        cutoff=pd.Timestamp('2026-11-25',tz=e.TZ)
        assert ((train.time+pd.Timedelta(hours=h))<cutoff).all()
        assert e.selection(case,cutoff,pd.DatetimeIndex(train.time)).all()
        assert e.selection(case,cutoff,pd.DatetimeIndex(train.time+pd.Timedelta(hours=h))).all()
        assert not train.empty,(case,h)
original=e.DATA.copy();future=e.DATA.time.ge(pd.Timestamp('2026-11-25',tz=e.TZ))
for case in ('M_DAY','Y_MONTH','W3Y'):
    before=e.training(case,'2026-11-25',3).copy();e.DATA.loc[future,'pm25']=999999
    after=e.training(case,'2026-11-25',3).copy();pd.testing.assert_frame_equal(before,after)
e.DATA=original;e.VALIDATION_DAYS=['2026-11-24'];e.TEST_DAYS=['2026-11-25']
for args in [('M_DAY','ARIMA','4946812'),('Y_DAY','SARIMA','4946812')]:
    n,failed=e.ts_job(*args);print('TS check',args,'predictions',n,'failed',failed,flush=True);assert n>0
print('PASS: calendar periods, moving date anchors, leap handling, strict label cutoffs, causal selections, category thresholds and actual ARIMA/SARIMA execution.')
