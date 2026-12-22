"""Portable demo entry point. Keep spawn workers free from startup side effects."""
import hashlib
import multiprocessing
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
DIGESTS = {
    'superstore': 'ce8db84b6b049b19177ecdc43e46f8da6ce9c3d1784da4bf5dcf597c8b763611',
    'olist': '0bc4d068c4fe38cbb01bd90e8746e3c613fe7b4baef75fab7b0e329701c3e279',
    'creditcard': '76274b691b16a6c49d3f159c883398e03ccd6d1ee12d9d8ee38f4b4b98551a89',
}


def check():
    from dashboard import server
    from sortinglab.real_data_plus import isolated_csv_measurement
    print('[1/3] Checking dashboard files and write access...', flush=True)
    for name in ('dashboard/index.html', 'dashboard/experiment.html',
                 'dashboard/assets/app.css', 'dashboard/assets/app.js',
                 'dashboard/assets/experiment.js', 'results/final/summary.csv',
                 'results/final/figures/time_random_log.svg'):
        if not (ROOT / name).is_file():
            raise FileNotFoundError(name)
    server.OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile(dir=server.OUTPUT.parent) as stream:
        stream.write(b'ok')
    print('[2/3] Checking original CSVs...', flush=True)
    for key, expected in DIGESTS.items():
        path = server.dataset_path(key)
        if not path.is_file():
            print('[WARNING] Missing CSV: ' + str(path), flush=True)
            continue
        with path.open('rb') as f:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()
        if digest != expected or server.dataset_state(key)[0] != 'READY':
            print('[WARNING] Check original CSV: ' + str(path), flush=True)
        else:
            print('[OK] ' + key, flush=True)
    print('[3/3] Testing a benchmark subprocess...', flush=True)
    result = isolated_csv_measurement('timsort', [3, 1, 2, 1], 2, 15)
    if result['status'] != 'ok':
        raise RuntimeError(str(result))
    print('[OK] Benchmark worker ready.', flush=True)
    return server


if __name__ == '__main__':
    multiprocessing.freeze_support()
    try:
        server = check()
        if '--check' not in sys.argv:
            server.main()
    except Exception as exc:
        print('Startup error:', repr(exc), flush=True)
        sys.exit(1)
