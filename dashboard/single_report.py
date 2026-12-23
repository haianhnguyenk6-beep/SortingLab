"""Build the single-run report from the same native PBIR template as Benchmark All."""
import csv
from datetime import datetime, timezone
import json
from uuid import uuid4

from sortinglab.real_data_plus import FIELDS

SOURCE = 'single_benchmark.csv'


def publish(rows, folder, experiment=None):
    from dashboard.powerbi_auto import launch
    target = folder / SOURCE
    folder.mkdir(parents=True, exist_ok=True)
    metadata = {}
    if experiment:
        dist, seed = experiment
        metadata = dict(run_id=uuid4().hex, run_utc=datetime.now(timezone.utc).isoformat(),
                        dataset=f'Experiment · {dist} · seed {seed}', column='value')
    temp = target.with_suffix('.tmp')
    with temp.open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.DictWriter(stream, FIELDS, extrasaction='ignore')
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, **metadata})
    temp.replace(target)
    return launch(target)


def layout(root):
    pages = next(root.glob('*.Report/definition/pages'))
    first = pages / json.loads((pages / 'pages.json').read_bytes())['pageOrder'][0]
    page = first / 'page.json'
    spec = json.loads(page.read_bytes())
    spec['displayName'] = 'Benchmark đơn'
    page.write_text(json.dumps(spec), encoding='utf-8')
    visuals = {path: json.loads(path.read_bytes()) for path in first.glob('visuals/*/visual.json')}
    bar = next(v['visual'] for v in visuals.values() if v['visual']['visualType'] == 'clusteredBarChart')
    for path, item in visuals.items():
        visual = item['visual']
        kind = visual['visualType']
        if kind == 'lineChart':
            visual = item['visual'] = json.loads(json.dumps(bar).replace('Avg Runtime (ms)', 'Avg Peak Memory (KiB)'))
        if kind in ('clusteredBarChart', 'lineChart'):
            title = 'Thời gian trung vị (ms)' if kind == 'clusteredBarChart' else 'Bộ nhớ đỉnh (KiB)'
            visual['visualContainerObjects']['title'][0]['properties']['text']['expr']['Literal']['Value'] = "'" + title + "'"
            visual['objects'] = {'labels': [{'properties': {'show': {'expr': {'Literal': {'Value': 'true'}}}}}]}
        path.write_text(json.dumps(item), encoding='utf-8')
