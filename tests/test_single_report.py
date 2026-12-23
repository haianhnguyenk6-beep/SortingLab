import csv
import json

from dashboard import powerbi_auto, single_report
from sortinglab.real_data_plus import FIELDS


def test_report_switches_sources_and_keeps_batch_separate(tmp_path, monkeypatch):
    launches = []
    monkeypatch.setattr(powerbi_auto, 'launch', launches.append)
    row = dict(algorithm='heap', status='ok', median_ms=0.034, peak_kb=5, n=100)
    single_report.publish([row], tmp_path, ('random', 42))
    source = launches[0]
    with source.open(encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == FIELDS
        result = next(reader)
        assert 'random' in result['dataset'] and '42' in result['dataset']
        assert result['peak_kb'] == '5' and result['median_ms'] == '0.034'
    project = powerbi_auto.prepare(source, tmp_path / 'projects')
    table = next(project.parent.rglob('SortingBenchmark.tmdl')).read_text(encoding='utf-8')
    assert str(source) in table and 'Table.TransformColumnTypes' in table
    assert 'Nhanh nhất' in table and 'Ít bộ nhớ nhất' in table
    assert 'Table.DuplicateColumn' in table
    pages = next(project.parent.rglob('pages.json'))
    first = pages.parent / json.loads(pages.read_bytes())['activePageName']
    charts = [json.loads(p.read_bytes())['visual'] for p in first.rglob('visual.json')]
    bars = [v for v in charts if v['visualType'] == 'barChart']
    assert len(bars) == 2
    assert {v['query']['queryState']['Y']['projections'][0]['field']['Measure']['Property']
            for v in bars} == {'Avg Runtime (ms)', 'Avg Peak Memory (KiB)'}
    single_report.publish([dict(row, dataset='sales.csv')], tmp_path)
    assert launches == [source, source]
    assert 'sales.csv' in source.read_text() and 'random' not in source.read_text()
    assert project == powerbi_auto.prepare(source, tmp_path / 'projects')
    batch = tmp_path / 'all_datasets_benchmark.csv'
    batch.touch()
    assert powerbi_auto.prepare(batch, tmp_path / 'projects') != project
