"""Scientific checks for the refreshed notebook protocol."""
from pathlib import Path
import tempfile
import unittest
import numpy as np
import pandas as pd
from hanoi_pm25 import updated_pipeline as u


class UpdatedProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        root=Path(__file__).resolve().parents[1]
        u.initialize(root/'data/raw/hanoi_station_history_for_experiments.csv',cls.temp.name)

    @classmethod
    def tearDownClass(cls): cls.temp.cleanup()

    def test_notebook_preprocessing_example(self):
        u.CASE='W1Y';day='2026-11-25'
        train=u.cleaned(day,1,u.BAD[day])
        x,y,transform=u.prepare(train,1,'A: full + augment')
        self.assertEqual(len(u.FEATURES),60)
        self.assertEqual(len(train),33611)
        self.assertEqual(x.shape,(36975,95))
        self.assertTrue(np.isfinite(x).all())
        self.assertTrue(np.isfinite(y).all())
        self.assertEqual(transform(train.iloc[:3]).shape,(3,95))

    def test_time_series_flags_preserve_hourly_grid(self):
        day='2026-11-25';station='2161306'
        raw,selected=u.ts_series('W3Y',day,station)
        self.assertTrue(selected.index.to_series().diff().dropna().eq(pd.Timedelta(hours=1)).all())
        self.assertLess(selected.index.max(),pd.Timestamp(day,tz=u.e.TZ))
        flags=u.BAD[day]
        dates=flags[flags.get_level_values('station')==station].get_level_values('time')
        self.assertTrue(selected.reindex(dates.intersection(selected.index)).isna().all())

    def test_features_do_not_use_future_readings(self):
        original=u.e.DATA
        cutoff=pd.Timestamp('2026-11-25',tz=u.e.TZ)
        before=u.engineer(original)
        altered=original.copy()
        altered.loc[altered.time.ge(cutoff),'pm25']=999999.
        after=u.engineer(altered)
        pd.testing.assert_frame_equal(before.loc[original.time.lt(cutoff)],after.loc[original.time.lt(cutoff)])


if __name__=='__main__': unittest.main()
