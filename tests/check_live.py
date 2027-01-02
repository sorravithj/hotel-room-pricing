"""Exercise an isolated Streamlit QA instance on loopback only."""
import json,time,tempfile
from pathlib import Path
from urllib.request import urlopen, Request
from datetime import date
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.scenarios import scenario,OUT
from src.rate_estimate import load_model
from threadpoolctl import threadpool_limits
limit=threadpool_limits(1)
api='http://127.0.0.1:8765/_stcore/agent/'
spec=json.load(urlopen(api+'openapi.json'))
assert 'page' in spec['components']['schemas']['InteractRequest']['properties']
log=Path(tempfile.gettempdir())/'hotel8765.err'
session={}
offset=0
runs=[]


def flatten(n):
    yield n
    for ch in n.get('children',[]):
        yield from flatten(ch)


def run(**args):
    global offset
    t=time.perf_counter()
    req=Request(api+'interact',data=json.dumps({**session,**args}).encode(),headers={'Content-Type':'application/json'})
    try:
        r=json.load(urlopen(req,timeout=60))
    except Exception as ex:
        if hasattr(ex,'read'):
            print(ex.read()[:500])
        raise
    logs=log.read_text(errors='replace')
    if logs[offset:].strip():
        print(logs[offset:][-1200:])
    offset=len(logs)
    session.update(session_id=r['session_id'])
    nodes=list(flatten(r['tree']))
    errors=[n for n in nodes if n['type'] in ('error','exception')]
    assert r['status']=='ready' and not errors,(r['status'],str(errors)[:600])
    runs.append(time.perf_counter()-t)
    if not args or 'page' in args:
        print(args.get('page','overview'),round(runs[-1],2),[a['key'] for a in r['actions']][:16],flush=True)
    return {n.get('key'):n for n in nodes if 'key' in n},nodes


def metrics(nodes):
    return [n['props']['value'] for n in nodes if n['type']=='metric']


_,nodes=run()
import pandas as pd
tables=Path(__file__).resolve().parents[1]/'outputs/tables'
stats=pd.read_csv(tables/'distribution.csv',index_col=0).adr
count=f"{stats['count']:,.0f}"
assert metrics(nodes) == ['119,390',count,f"{stats['50%']:.2f}",'36.84']
gaps=pd.read_csv(tables/'phase3/hac14.csv').set_index('scenario').estimate
assert all(f'{gaps[k]:.2f}' in str(nodes) for k in ['City Aug vs Jan','Resort Aug vs Jan'])
run(page='preparation')
_,nodes=run(widget_state={'dictionary':'lead time'})
assert any(n.get('data',{}).get('row_count')==1 for n in nodes)
keys,_=run(page='patterns')
for k,node in keys.items():
    if not k.startswith('filter_'):
        continue
    _,nodes=run(widget_state={k:node['props']['options'][1]})
    assert metrics(nodes)[0]!=count
    _,nodes=run(trigger={'key':'reset'})
    assert metrics(nodes)[0]==count
_,nodes=run(widget_state={'filter_arrival_month':'Jan','filter_season':'Summer'})
assert 'No checkouts' in str(nodes)
run(trigger={'key':'reset'})
for opt in keys['breakdown']['props']['options']:
    run(widget_state={'breakdown':opt})
keys,_=run(page='evidence')
for opt in keys['hypothesis']['props']['options']:
    run(widget_state={'hypothesis':opt})
keys,_=run(page='drivers')
for opt in keys['terms']['props']['options']:
    run(widget_state={'terms':opt})
_,nodes=run(page='performance')
assert '3.37%' in str(nodes) and '36.84' in metrics(nodes)
keys,nodes=run(page='simulator')
print(metrics(nodes),keys['dateA'].get('value_schema'),flush=True)
model=load_model()
support=json.loads((OUT/'display.json').read_text())['support']
for k in ['A','B']:
    _,nodes=run(widget_state={'date'+k:'2016-07-01','stay'+k:4,'hotel'+k:'City Hotel','lead'+k:90})
    e=scenario(model,support,'City Hotel',date(2016,7,1),90,4)
    assert f"{e['adr']:.2f}" in metrics(nodes) and f"{e['total']:,.2f}" in str(nodes)
assert '0.00' in metrics(nodes)
_,nodes=run(widget_state={'leadB':709,'stayB':69})
assert 'Long stay' in str(nodes) and 'Outside the observed' in str(nodes)
run(page='recommendations')
print('PASS',len(runs),'requests',round(sum(runs),2),'seconds')
