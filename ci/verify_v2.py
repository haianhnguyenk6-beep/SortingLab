"""Rebuild the portable file set, verify all bytes, then exercise Windows cmd.exe."""
from pathlib import Path
import csv, hashlib, io, json, os, re, subprocess, sys, time, urllib.request, zipfile
from collections import Counter
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BASE = 'd5301b9ebd7c1484562d21c000b61209050fc357'
PY_SHA = '4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3'
REPO = 'haianhnguyenk6-beep/SortingLab'
manifest = json.loads((ROOT/'ci/v2.json').read_text(encoding='utf8'))

def fetch(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                return r.read()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(3)

def unpack(root):
    runtime = fetch('https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip')
    assert hashlib.sha256(runtime).hexdigest() == PY_SHA
    z = zipfile.ZipFile(io.BytesIO(runtime))
    for name, digest in manifest.items():
        if name.startswith('runtime/') and not name.endswith('._pth'):
            data = z.read(name[8:])
        elif name.startswith('data/kaggle/') and name.endswith('.csv'):
            data = fetch(f'https://media.githubusercontent.com/media/{REPO}/{BASE}/{name}')
        else:
            source = 'ci/v2/' + name if (ROOT/'ci/v2'/name).is_file() else name
            data = subprocess.check_output(['git','cat-file','blob','HEAD:'+source],cwd=ROOT)
        assert hashlib.sha256(data).hexdigest() == digest, name
        dest = root/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
    print('Verified files:',len(manifest),flush=True)

def run(root):
    system = Path(os.environ['SystemRoot'])/'System32'
    cmd = [str(system/'cmd.exe'),'/d','/c','START.bat']
    env = dict(os.environ,PATH=str(system))
    result = subprocess.run(cmd+['--check'],cwd=root,env=env,input=b'\n',capture_output=True,timeout=75)
    print(result.stdout,result.stderr,flush=True)
    assert result.returncode == 0
    for token in (b'superstore',b'olist',b'creditcard',b'Benchmark worker ready'):
        assert b'[OK] '+token in result.stdout
    log = root.parent/'console.log'
    with log.open('wb') as stream:
        p = subprocess.Popen(cmd,cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT)
        try:
            for _ in range(150):
                match = re.search(rb'SortingLab Dashboard: (http://127[.]0[.]0[.]1:[0-9]+/)',log.read_bytes())
                if match:
                    break
                assert p.poll() is None, log.read_bytes()
                time.sleep(.4)
            assert match,log.read_bytes()
            url = match[1].decode()
            def request(path, body=None):
                with urllib.request.urlopen(url+path,data=body,timeout=480) as r:
                    assert r.status==200
                    return r.read()
            assert b'SortingLab' in request('')
            assert request('assets/app.js')
            demo=json.loads(request('api/demo?n=100&distribution=random&seed=42'))['rows']
            assert len(demo)==6 and all(row['status']=='ok' for row in demo),demo
            request('benchmark',b'source=local%3Asuperstore&column=Sales&limit=1000')
            assert len(list(csv.DictReader(io.StringIO(request('export').decode('utf-8-sig')))))==6
            request('batch-run',b'')
            rows=list(csv.DictReader(io.StringIO(request('export-batch').decode('utf-8-sig'))))
            counts=Counter(r['status'] for r in rows)
            print(counts,flush=True)
            assert len(rows)==54 and counts=={'ok':48,'skipped':6},counts
            assert all(r['reason']=='quadratic_cap_4000' for r in rows if r['status']=='skipped')
            for endpoint in ('export-excel','export-batch-excel'):
                with zipfile.ZipFile(io.BytesIO(request(endpoint))) as book:
                    assert book.testzip() is None and 'xl/worksheets/sheet1.xml' in book.namelist()
            summary=os.environ.get('GITHUB_STEP_SUMMARY')
            if summary:
                with open(summary,'a',encoding='utf8') as f:
                    print(f'### SortingLab V2 on Windows x64\nVerified {len(manifest)} files. START.bat --check and normal startup passed with only System32 on PATH. Demo 6/6, batch 48 OK and 6 expected skips. Both XLSX exports passed.',file=f)
        finally:
            if p.poll() is None:
                subprocess.run([str(system/'taskkill.exe'),'/PID',str(p.pid),'/T','/F'],timeout=25)
            print(log.read_bytes()[-2500:])

if __name__=='__main__':
    with TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        root=Path(folder)/'Hải Anh & Demo 01'/'SortingLab'
        unpack(root)
        run(root)
