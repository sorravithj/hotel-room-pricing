"""Launch a temporary loopback replica with only approved application dependencies."""
from pathlib import Path
import tempfile,shutil,socket,subprocess,sys,json,time
from urllib.request import Request,urlopen
root=Path(__file__).resolve().parents[1]


def exercise(url):
    def query(**payload):
        r=json.load(urlopen(Request(url+'/_stcore/agent/interact',data=json.dumps(payload).encode(),
            headers={'Content-Type':'application/json'}),timeout=60))
        assert r['status']=='ready'
        def walk(n):
            yield n
            for c in n.get('children',[]):
                yield from walk(c)
        assert not any(n['type'] in ['error','exception'] for n in walk(r['tree'])),payload
        return r
    s=query()['session_id']
    for name in ['preparation','patterns','evidence','drivers','performance','simulator','recommendations']:
        r=query(session_id=s,page=name)
        if name=='patterns':
            assert 'Aggregate view' in str(r)
            def widgets(n):
                yield n
                for child in n.get('children',[]):
                    yield from widgets(child)
            labels=next(n['props']['options'] for n in widgets(r['tree']) if n.get('key')=='summary_field')
            assert len(labels)==11
            for key in labels:
                query(session_id=s,widget_state={'summary_site':'Resort Hotel','summary_field':key})
        if name=='simulator':
            assert '192.93' in str(r)
        print(name,'passed',flush=True)


with tempfile.TemporaryDirectory() as tmp:
    dest=Path(tmp)
    for pattern in ['app.py','pages/*.py','src/*.py','deployment/*.py','.streamlit/config.toml','assets/horizon.svg',
        'data/data_dictionary.csv','outputs/tables/*.csv','outputs/tables/phase3/*.csv',
        'outputs/metrics/**/*.csv','outputs/metrics/**/*.json','models/adr_pipeline.joblib']:
        for p in root.glob(pattern):
            f=dest/p.relative_to(root)
            f.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(p,f)
    assert not list(dest.rglob('*.parquet'))
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    proc=subprocess.Popen([sys.executable,'-m','streamlit','run','deployment/streamlit_app.py',
        '--server.address=127.0.0.1',f'--server.port={port}','--server.headless=true','--server.enableAgentApi=true'],cwd=tmp)
    try:
        for _ in range(60):
            try:
                if urlopen(url+'/_stcore/health',timeout=2).read()==b'ok':
                    break
            except OSError:
                time.sleep(.5)
        exercise(url)
    finally:
        proc.terminate()
        proc.wait(timeout=20)
print('PASS: isolated app without booking records')
