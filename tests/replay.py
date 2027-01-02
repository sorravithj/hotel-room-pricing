"""Replay saved notebooks in fresh kernels inside a new isolated workspace.

Rebuild analyses through Step 5, verify the frozen Step 6 run without rescoring,
then regenerate scenario checks and the management register. No source files change.
"""
from pathlib import Path
from datetime import datetime
import argparse,hashlib,json,os,shutil,sys
import nbformat
from nbclient import NotebookClient
import subprocess

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--fresh',action='store_true',help='Independently rebuild in an empty experiment directory')
fresh=parser.parse_args().fresh
source=root/'hotel_bookings.csv'
assert hashlib.sha256(source.read_bytes()).hexdigest()==json.loads((root/'outputs/metrics/audit.json').read_text())['sha256']
work=root/'outputs/private'/('replay-'+datetime.now().strftime('%Y%m%d%H%M%S'))
work.mkdir(parents=True)
print(work.name,flush=True)
for f in ['src','tests','notebooks']+([] if fresh else ['outputs/metrics/phase4','outputs/metrics/phase5']):
    shutil.copytree(root/f,work/f,ignore=shutil.ignore_patterns('__pycache__'))
for f in ['outputs/metrics','outputs/tables','outputs/figures','outputs/private','data/processed','models']:
    (work/f).mkdir(parents=True,exist_ok=True)
for f in ['hotel_bookings.csv']+([] if fresh else ['outputs/private/phase4_predictions.parquet','models/adr_pipeline.joblib']):
    shutil.copy2(root/f,work/f)
os.chdir(work)
def run(script):
    subprocess.run([sys.executable,script],check=True)

run('src/audit.py')
run('src/prepare.py')
run('src/overview.py')
for i,p in enumerate(sorted(Path('notebooks').glob('*.ipynb')),1):
    assert p.name.startswith(f'{i:02}_')
    b=nbformat.read(p,as_version=4)
    for c in b.cells:
        if c.cell_type=='code':
            c.outputs=[]
            c.execution_count=None
    NotebookClient(b,kernel_name='python3',timeout=600,record_timing=False).execute(cwd=str(p.parent.resolve()))
    nbformat.validate(b)
    nbformat.write(b,p)
    print('Executed',p.name,flush=True)
    if i in (3,5,6,8):
        run('tests/check_phase'+str({3:2,5:3,6:4,8:5}[i])+'.py')
assert i==8
run('src/public_summary.py')
print('REPLAY PASSED',flush=True)
