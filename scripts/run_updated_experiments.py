"""Run the final notebook protocol and freshly screened ARIMA/SARIMA fits."""
import argparse
import hashlib
import json
import multiprocessing as mp
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
os.environ.setdefault('MPLBACKEND','Agg')
os.environ.setdefault('MPLCONFIGDIR','/tmp/hanoi-updated-mpl')

import pandas as pd
from hanoi_pm25 import updated_pipeline as u


def jobs(function, args, workers, label):
    with ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context('fork')) as pool:
        pending={pool.submit(function,arg):arg for arg in args}
        for i,future in enumerate(as_completed(pending),1):
            print(f'{label} {i}/{len(pending)} {pending[future]} -> {future.result()}',flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=12)
    parser.add_argument('--output',type=Path,default=Path('results/updated'))
    parser.add_argument('--phase',choices=('all','tune','ml','ts'),default='all')
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    data=root/'data/raw/hanoi_station_history_for_experiments.csv'
    args.output.mkdir(parents=True,exist_ok=True)
    manifest={'data_sha256':hashlib.sha256(data.read_bytes()).hexdigest(),
              'implementation_sha256':hashlib.sha256(Path(u.__file__).read_bytes()).hexdigest(),
              'engine_sha256':hashlib.sha256(Path(u.e.__file__).read_bytes()).hexdigest(),
              'validation_days':u.VALIDATION_DAYS,'test_days':u.e.TEST_DAYS,
              'feature_count':60,'models':u.MODELS,'xgb_grid':u.GRID,
              'ts_quality':'precutoff flags masked on hourly grid; intraday observed conditioning',
              'notebook_sha256':hashlib.sha256((root/'IntroDS_final_pipeline.ipynb').read_bytes()).hexdigest()}
    path=args.output/'manifest.json'
    if path.exists() and json.loads(path.read_text())!=json.loads(json.dumps(manifest)):
        raise RuntimeError('Different source or protocol: use a fresh output directory.')
    path.write_text(json.dumps(manifest,indent=2))
    u.initialize(data,args.output)
    if args.phase in ('all','tune'):
        jobs(u.tune_day,u.VALIDATION_DAYS,args.workers,'TUNE')
        grid=pd.concat([pd.read_csv(p) for p in (args.output/'jobs').glob('tune_*.csv')])
        totals=grid.groupby('candidate')[['absolute_error_sum','n']].sum()
        totals['mae']=totals.absolute_error_sum/totals.n
        totals.to_csv(args.output/'xgb_tuning.csv')
        chosen=int(totals.mae.idxmin())
        (args.output/'chosen_xgb.json').write_text(json.dumps({'candidate':chosen,'setting':u.GRID[chosen]}))
        print('SELECTED XGBOOST',u.GRID[chosen],totals.loc[chosen,'mae'],flush=True)
    if args.phase in ('all','ml'):
        u.CHOSEN=json.loads((args.output/'chosen_xgb.json').read_text())['setting']
        jobs(u.ml_day,[(case,day) for case in u.e.CASES for day in u.DAYS],args.workers,'ML')
    if args.phase in ('all','ts'):
        jobs(u.ts_case,[(case,model,station) for case in u.e.CASES for model in ('ARIMA','SARIMA') for station in u.e.STATIONS],args.workers,'TS')


if __name__=='__main__':
    main()
