"""Exercise both local dashboard routes on a disposable Windows runner."""
import csv
import os
from pathlib import Path
import sys
import threading
from urllib.request import Request, urlopen

from dashboard import server, powerbi_auto, single_report


if __name__ == '__main__':
    demo = sys.argv[1] == 'experiment'
    with server.ThreadingHTTPServer(('127.0.0.1', 0), server.Handler) as http:
        threading.Thread(target=http.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{http.server_port}'
        route = '/api/demo?n=1000&distribution=random&seed=42' if demo else '/benchmark'
        body = None if demo else b'source=local:superstore&column=Sales&limit=1000'
        req = Request(url + route, data=body, headers={'Sec-Fetch-Site': 'same-origin', 'X-SortingLab': 'benchmark'})
        with urlopen(req, timeout=150) as response:
            response.read()
        http.shutdown()
    source = server.OUTPUT.parent / single_report.SOURCE
    with source.open(encoding='utf-8-sig') as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 6 and all(r['status'] == 'ok' for r in rows)
    assert rows[0]['dataset'].startswith('Experiment' if demo else 'SampleSuperstore')
    project = powerbi_auto.prepare(source, Path(os.environ['LOCALAPPDATA']) / 'SortingLab')
    Path('project.txt').write_text(str(project), encoding='utf-8')
    Path('expected.txt').write_text('6/' + rows[0]['run_id'] + '/6/6')
