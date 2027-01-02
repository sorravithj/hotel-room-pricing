"""Validate the Git index without displaying credential matches or reading ignored data."""
import csv,hashlib,io,json,re,subprocess,zipfile,zlib
from pathlib import Path
from xml.etree import ElementTree as ET
root=Path(__file__).resolve().parents[1]
names=subprocess.check_output(['git','ls-files','-z'],cwd=root).decode().strip(chr(0)).split(chr(0))
names=set(names)
assert 'README.md' in names
bad=[]
patterns=[rb'gh[pousr]_[A-Za-z0-9]{30,}',rb'github_pat_[a-zA-Z0-9_]{30,}',
          rb'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----',rb'AKIA[0-9A-Z]{16}',
          rb'(?i)(?:api[_-]?key|password|access_token)\s*[:=]\s*["\x27][\w-]{16,}',
          rb'(?i)\bBearer [a-z0-9_.-]{25,}',rb'(?i)[a-z]:[\\/]+users[\\/]+',rb'sk-[A-Za-z0-9_-]{32,}']
def inspect_bytes(name,blob):
    if any(re.search(pattern,blob) for pattern in patterns):
        bad.append(name)
for name in names:
    p=root/name
    assert not name.startswith(('outputs/private/','.venv/','.appenv/')) and p.name not in ('hotel_bookings.csv','secrets.toml','.env')
    assert p.suffix not in ('.parquet','.pem','.key') and p.stat().st_size<50_000_000
    data=subprocess.check_output(['git','show',':'+name],cwd=root) if name.endswith('.docx') else p.read_bytes()
    if name.endswith('.docx'):
        with zipfile.ZipFile(io.BytesIO(data)) as package:
            assert package.testzip() is None
            for item in package.namelist():
                if item.endswith(('.xml','.rels')):
                    inspect_bytes(name,package.read(item))
            doc=ET.fromstring(package.read('word/document.xml'))
            if p.name=='Hotel_Room_Pricing_Full_Project_Documentation.docx':
                assert len(doc.findall('.//{*}tbl'))==22 and len(doc.findall('.//{*}drawing'))==12
                body=' '.join(doc.itertext())
                assert all('STEP '+str(i) in body for i in range(1,9))
                assert all('Table '+str(i)+'.' in body for i in range(1,23))
                assert all('Figure '+str(i)+'.' in body for i in range(1,13))
            links=ET.fromstring(package.read('word/_rels/document.xml.rels'))
            assert all(x.attrib['Target'].startswith('https://') for x in links if x.attrib.get('TargetMode')=='External')
    elif name.endswith('.joblib'):
        inspect_bytes(name,zlib.decompress(data))
    else:
        inspect_bytes(name,data)
    if name.endswith('.md'):
        for url in re.findall(r'\]\(([^)]+)\)',data.decode('utf-8-sig')):
            path=url.split('#')[0]
            if not path or '://' in path:
                continue
            x=(p.parent/path).resolve().relative_to(root).as_posix()
            assert x in names or any(k.startswith(x+'/') for k in names),(name,x)
    if name.endswith('.ipynb'):
        b=json.loads(data)
        assert all(c['execution_count'] and not any(o['output_type']=='error' for o in c['outputs']) for c in b['cells'] if c['cell_type']=='code')
assert not bad,sorted(set(bad))
pages=sorted(n for n in names if n.startswith('pages/') and n.endswith('.py'))
assert len(pages)==8 and 'src/chapters.py' not in names
for page in pages:
    assert all(page in (root/path).read_text(encoding='utf8') for path in ['app.py','documentation/LOCAL_REVIEW.md'])
assert len([n for n in names if n.endswith('.ipynb')])==8
read=lambda path:(root/path).read_text(encoding='utf-8-sig')
lock=json.loads(read('outputs/metrics/phase4/selection.json'))
for path,key in [('models/adr_pipeline.joblib','sha256'),('outputs/metrics/phase4/leaderboard.csv','leaderboard')]:
    blob=subprocess.check_output(['git','show',':'+path],cwd=root)
    assert hashlib.sha256(blob).hexdigest()==lock[key]
test=json.loads(read('outputs/metrics/phase4/test.json'))['overall']
a,b=test[:2]
values=[f"{a['mae']:.2f}",f"{abs(a['bias']):.2f}",f"{(1-a['mae']/b['mae'])*100:.2f}"]
for row in csv.DictReader(io.StringIO(read('outputs/tables/phase3/hac14.csv'))):
    if row['scenario'].endswith('Aug vs Jan'):
        values.append(f"{float(row['estimate']):.2f}")
for v in values:
    assert all(v in doc for doc in [body,read('README.md')]),v
print('PASS',len(names),'files. No flagged patterns. Local Markdown links, document, notebooks, shared results and frozen hashes checked.')
print('Tracked MiB',round(sum((root/n).stat().st_size for n in names)/1048576,2))
