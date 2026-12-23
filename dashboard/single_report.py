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


def winner(column):
    return (f'VAR ValidRows = FILTER(SortingBenchmark, SortingBenchmark[status] = "ok" '
            f'&& NOT ISBLANK(SortingBenchmark[{column}])) '
            f'RETURN CONCATENATEX(TOPN(1, ValidRows, SortingBenchmark[{column}], ASC), '
            'SortingBenchmark[algorithm], ", ", SortingBenchmark[algorithm], ASC)')


CARDS = {
    'Total Records': ('Nguồn dữ liệu', 'SELECTEDVALUE(SortingBenchmark[dataset])'),
    'Successful Runs': ('Số phần tử', 'MAX(SortingBenchmark[n])'),
    'Skipped Runs': ('Nhanh nhất', winner('median_ms')),
    'Dataset Count': ('Ít bộ nhớ nhất', winner('peak_kb')),
}


def layout(root):
    table = next(root.glob('*.SemanticModel/definition/tables/SortingBenchmark.tmdl'))
    text = table.read_text(encoding='utf-8')
    measures = ''.join(f"\tmeasure '{name}' = {formula}\n\n" for name, formula in CARDS.values())
    # A separate legend field keeps the algorithm colors stable across both charts.
    text = text.replace('\tcolumn algorithm', (
        '\tcolumn Legend\n\t\tdataType: string\n\t\tsummarizeBy: none\n'
        '\t\tsourceColumn: Legend\n\n\tcolumn algorithm'))
    text = text.replace('\n\t\t\t\tTyped\n',
                        '\n\t\t\t\tTable.DuplicateColumn(Typed, "algorithm", "Legend")\n')
    table.write_text(text.replace('\tmeasure ', measures + '\tmeasure ', 1), encoding='utf-8')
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
        if kind in ('lineChart', 'clusteredBarChart'):
            memory = kind == 'lineChart'
            measure = 'Avg Peak Memory (KiB)' if memory else 'Avg Runtime (ms)'
            visual = item['visual'] = json.loads(json.dumps(bar).replace('Avg Runtime (ms)', measure))
            title = 'Bộ nhớ đỉnh (KiB)' if memory else 'Thời gian trung vị (ms)'
            item['position'].update(x=975 if memory else 35, y=240, width=910, height=790)
            visual['visualType'] = 'barChart'
            state = visual['query']['queryState']
            state['Series'] = json.loads(json.dumps(state['Category']).replace('algorithm', 'Legend'))
            state['Series']['projections'][0].pop('active', None)
            visual['objects'] = {
                'labels': [{'properties': {'show': {'expr': {'Literal': {'Value': 'true'}}}}}],
                'legend': [{'properties': {'show': {'expr': {'Literal': {'Value': 'false'}}}}}]}
        elif kind == 'cardVisual' and item['position']['y'] < 100:
            old = visual['query']['queryState']['Data']['projections'][0]['field']['Measure']['Property']
            title = CARDS[old][0]
            visual = item['visual'] = json.loads(json.dumps(visual).replace(old, title))
            item['position'].update(height=175)
            visual.pop('visualContainerObjects', None)
            path.write_text(json.dumps(item), encoding='utf-8')
            continue
        else:
            path.unlink()
            path.parent.rmdir()
            continue
        visual['visualContainerObjects']['title'][0]['properties']['text']['expr']['Literal']['Value'] = "'" + title + "'"
        path.write_text(json.dumps(item), encoding='utf-8')
