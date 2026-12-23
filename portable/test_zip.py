"""Exercise the extracted folder with a Windows runner. No system Python for the app."""
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
from urllib.request import Request, urlopen
import zipfile

def run(root, *args):
    subprocess.run(args, cwd=root, check=True, stdin=subprocess.DEVNULL, timeout=90)


with tempfile.TemporaryDirectory(prefix="Win64 test ") as work:
    with zipfile.ZipFile('portable.zip') as z:
        z.extractall(work)
    root = Path(work) / 'SortingLab'
    manifest = (root/'SHA256SUMS.txt').read_bytes()
    assert hashlib.sha256(manifest).hexdigest() == 'f9a9265a3b7d344f7850dbb126407390dfc39b088bde52450fcb99286ddde181'
    for line in manifest.decode().splitlines():
        sha, name = line.split('  ', 1)
        assert hashlib.sha256((root/name).read_bytes()).hexdigest() == sha, name
    print('Extracted contents verified')
    run(root, 'cmd.exe', '/d', '/c', 'START.bat', '--check')
    run(root, str(root/'runtime/python.exe'), '-B', '-c',
        'import sys,struct,matplotlib,numpy,sortinglab.plots; print(sys.version,numpy.__version__,matplotlib.__version__); assert struct.calcsize("P")==8')
    p = subprocess.Popen(['cmd.exe','/d','/c','START.bat'], cwd=root, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    try:
        for line in p.stdout:
            print(line.decode('utf-8','replace').strip())
            if b'Dashboard: http' in line:
                url = line.split()[-1].decode()
                break
        else:
            raise RuntimeError('No local server')
        def fetch(route, data=None):
            req = Request(url+route, data, headers={'Sec-Fetch-Site':'same-origin','X-SortingLab':'benchmark'})
            with urlopen(req,timeout=240) as reply:
                return reply.read()
        assert fetch('') and fetch('assets/charts.js') and fetch('real-data')
        def single():
            with (root/'results/powerbi/single_benchmark.csv').open(encoding='utf-8-sig') as stream:
                rows = list(csv.DictReader(stream))
            assert len(rows)==6 and all(r['status']=='ok' and r['median_ms'] and r['peak_kb'] for r in rows)
            print(rows[0]['dataset'],len(rows),'valid algorithms')
            return rows[0]
        assert len(json.loads(fetch('api/demo?n=1000&distribution=random&seed=42'))['rows'])==6
        first = single()
        assert 'Experiment' in first['dataset']
        assert fetch('benchmark', b'source=local:superstore&column=Sales&limit=1000')
        second = single()
        assert second['run_id']!=first['run_id'] and 'Superstore' in second['dataset']
        assert fetch('batch-run', b'')
        rows=list(csv.DictReader(io.StringIO(fetch('export-batch').decode('utf-8-sig'))))
        print('Batch rows', len(rows), 'successes',sum(r['status']=='ok' for r in rows))
        assert len(rows)==54 and len({r['dataset'] for r in rows})==3
        assert all(r['status']=='ok' or (r['algorithm']=='insertion' and r['status']=='skipped') for r in rows)
        assert zipfile.ZipFile(io.BytesIO(fetch('export-batch-excel'))).testzip() is None
        import os
        projects = list((Path(os.environ['LOCALAPPDATA'])/'SortingLab').glob('*/*.pbip'))
        print('Power BI projects generated:',len(projects))
        assert len(projects)==2
        tables = [next(proj.parent.rglob('SortingBenchmark.tmdl')).read_text(encoding='utf-8') for proj in projects]
        assert any('single_benchmark.csv' in t and 'Table.DuplicateColumn' in t for t in tables)
        assert any('all_datasets_benchmark.csv' in t for t in tables)
    finally:
        subprocess.run(['taskkill','/T','/F','/PID',str(p.pid)])
        p.wait(timeout=20)
