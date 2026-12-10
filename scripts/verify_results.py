from pathlib import Path
import tempfile,json
import numpy as np
import pandas as pd
import nbformat
from hanoi_pm25 import engine as e

root=Path(__file__).resolve().parents[1]
e.ROOT=Path(tempfile.mkdtemp())
path=root/'data/raw/hanoi_station_history_for_experiments.csv'
raw=e.load_data(path)
cutoff=pd.Timestamp('2026-11-25',tz=e.TZ)
before={case:e.training(case,'2026-11-25',3).copy() for case in ['W3Y','M_DAY','Y_MONTH']}
mutated=raw.copy();future=mutated.time_local.ge(cutoff)
for c in ['pm25']+e.WEATHER:
    if c in mutated:mutated.loc[future,c]=999999.
changed=e.ROOT/'future_changed.csv';mutated.to_csv(changed,index=False)
e.load_data(changed)
for case,original in before.items():
    pd.testing.assert_frame_equal(original,e.training(case,'2026-11-25',3))
print('PASS: changing future PM2.5/weather and rebuilding features leaves all selected pre-cutoff training examples unchanged.')
for date in ['2026-12-08','2026-12-10']:
    d=pd.Timestamp(date,tz=e.TZ)
    for case in e.CASES:
        assert all(left<right<=d and left>=d-pd.DateOffset(years=3) for left,right,_ in e.intervals(case,d))
a=e.intervals('M_WEEK',pd.Timestamp('2026-12-10',tz=e.TZ))[0]
b=e.intervals('M_WEEK',pd.Timestamp('2026-12-08',tz=e.TZ))[0]
assert a[:2]==(pd.Timestamp('2026-11-09',tz=e.TZ),pd.Timestamp('2026-11-16',tz=e.TZ))
assert b[:2]==(pd.Timestamp('2026-11-02',tz=e.TZ),pd.Timestamp('2026-11-09',tz=e.TZ))
pred=pd.read_csv(root/'results/predictions.csv')
assert not pred.duplicated(['task','case','model','station','origin','horizon']).any()
assert pred.groupby(['task','station','origin','horizon']).actual.nunique().eq(1).all()
assert pred[pred.task.eq('reg')].prediction.ge(0).all()
assert pred[pred.task.eq('class')].prediction.isin(range(6)).all()
summary=pd.read_csv(root/'results/synthesized_table.csv')
assert len(summary)==90 and summary.pipeline.nunique()==18
assert summary.groupby('pipeline').model.nunique().eq(5).all()
assert set(summary.model)==set(e.MODELS)
assert not summary[['1h','2h','3h']].isna().any().any()
metrics=pd.read_csv(root/'results/metrics.csv')
assert len(metrics[metrics.split.eq('test')])==270
for (split,h),g in metrics.groupby(['split','horizon']):assert g.n.nunique()==1
n=nbformat.read(root/'notebooks/IntroDS_Group3_18_pipelines.ipynb',as_version=4)
nbformat.validate(n)
assert len(n.cells)==19
assert not [o for c in n.cells if c.cell_type=='code' for o in c.outputs if o.output_type=='error']
assert sum('image/png' in o.get('data',{}) for c in n.cells if c.cell_type=='code' for o in c.outputs)==7
assert len(list((root/'results').glob('*.png')))==7
print('PASS: moving calendar anchors, strict historical bounds, consistent targets, 18/90/270 counts, common coverage, seven figures and executed notebook validity.')
