"""Produce an offline x64 folder from tracked application files, LFS and pinned wheels."""
from pathlib import Path
import sys, subprocess, zipfile, hashlib, json, io, urllib.request, time

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'portable'
OUT = Path(sys.argv[1]).resolve()
CACHE = Path(sys.argv[2]).resolve()
CACHE.mkdir(exist_ok=True, parents=True)
APP = 'SortingLab'
PYHASH = '4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3'
PYURL = 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip'


def get(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                return r.read()
        except OSError:
            if i == 2:
                raise
            time.sleep(3)


def dependency(name, expected):
    path = CACHE / name
    if not path.exists():
        if name.endswith('.whl'):
            package, ver = name.split('-')[:2]
            meta = json.loads(get(f'https://pypi.org/pypi/{package}/{ver}/json'))
            url = next(m['url'] for m in meta['urls'] if m['filename'] == name and m['digests']['sha256'] == expected)
        else:
            url = PYURL
        path.write_bytes(get(url))
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(name)
    return zipfile.ZipFile(io.BytesIO(data))


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def source(path):
    data = git('show', 'HEAD:'+path)
    if data.startswith(b'version https://git-lfs.github.com/spec/v1'):
        sha = data.split(b'sha256:')[1].splitlines()[0].decode()
        file = ROOT / path
        if file.stat().st_size < 200:
            file = (ROOT / git('rev-parse', '--git-common-dir').decode().strip() /
                    'lfs' / 'objects' / sha[:2] / sha[2:4] / sha)
        data = file.read_bytes()
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError('LFS hash mismatch '+path)
        print(path, len(data), sha)
    return data


hashes = {}
def add(path, data):
    assert path not in hashes and '..' not in path.split('/') and not path.startswith('/')
    hashes[path] = hashlib.sha256(data).hexdigest()
    info = zipfile.ZipInfo(APP + '/' + path, date_time=(2026, 12, 23, 15, 39, 6))
    info.create_system = 0
    info.external_attr = 0x20
    z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)


with zipfile.ZipFile(OUT, 'w') as z:
    files = git('ls-files', 'dashboard', 'sortinglab', 'scripts/build_dashboard.py', 'scripts/__init__.py',
                'results/final', 'data/kaggle', 'data/demo', 'powerbi').decode().splitlines()
    for f in files:
        if not f.endswith('.gitkeep'):
            add(f, source(f))
    for name, target in [('START.bat.src','START.bat'),('demo_start.py.src','demo_start.py'),('guide.txt','HUONG_DAN.txt')]:
        data = (SRC / name).read_text(encoding='utf-8').replace('\n','\r\n')
        add(target, data.encode('utf-8-sig' if target.endswith('.txt') else 'utf-8'))
    with dependency('slpython.zip', PYHASH) as runtime:
        for f in runtime.namelist():
            if f != 'python312._pth':
                add('runtime/'+f, runtime.read(f))
    add('runtime/python312._pth', b'python312.zip\r\n.\r\n..\r\nLib\\site-packages\r\n')
    for name, sha in json.loads((SRC/'wheels.json').read_text()).items():
        with dependency(name, sha) as package:
            for f in package.namelist():
                if not f.endswith('/'):
                    add('runtime/Lib/site-packages/'+f, package.read(f))
    manifest = ''.join(f'{sha}  {name}\n' for name,sha in sorted(hashes.items())).encode()
    add('SHA256SUMS.txt', manifest)
print('Manifest SHA256:', hashes['SHA256SUMS.txt'], 'files:', len(hashes))
print('Archive SHA256:', hashlib.sha256(OUT.read_bytes()).hexdigest(), 'bytes:', OUT.stat().st_size)
