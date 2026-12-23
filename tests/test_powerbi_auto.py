import json
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from dashboard import powerbi_auto as bi
from dashboard import server


class TestPowerBI(unittest.TestCase):
    def test_auto_project_tracks_csv(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        tmp_path = Path(tmp.name)
        home = tmp_path / 'Power BI'
        for folder in ('Dữ liệu A', 'Folder B'):
            csv = tmp_path / folder / 'all_datasets_benchmark.csv'
            csv.parent.mkdir()
            csv.write_text('n\n1\n')
            project = bi.prepare(csv, home)
            report = json.loads(project.read_text())['artifacts'][0]['report']['path']
            pbir = project.parent / report / 'definition.pbir'
            model = json.loads(pbir.read_text())['datasetReference']['byPath']['path']
            table = pbir.parent / model / 'definition/tables/SortingBenchmark.tmdl'
            query = table.read_text(encoding='utf-8')
            assert str(csv.resolve()) in query and '#table(' not in query
            assert len(list(pbir.parent.glob('definition/pages/*/page.json'))) == 2
            csv.write_text('n\n2\n')
            assert bi.prepare(csv, home) == project
        assert len(list(home.glob('*/*.pbip'))) == 2

    def test_repair_incomplete_project_without_overwriting_local_changes(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            csv = root / 'batch.csv'
            csv.write_text('n\n1\n')
            home = root / 'projects'
            project = bi.prepare(csv, home)
            table = next(home.rglob('SortingBenchmark.tmdl'))
            page = next(home.rglob('page.json'))
            report = next(home.rglob('definition.pbir'))
            cache = project.parent / 'local-notes.txt'
            cache.write_text('keep')
            original = {p: p.read_bytes() for p in (table, page, report, project)}
            local = project.read_bytes() + b'\n'
            project.write_bytes(local)
            table.unlink()
            page.write_bytes(b'')
            report.unlink()
            self.assertEqual(project, bi.prepare(csv, home))
            for path in (table, page, report):
                self.assertEqual(path.read_bytes(), original[path])
            self.assertEqual(project.read_bytes(), local)
            self.assertEqual(cache.read_text(), 'keep')
            project.unlink()
            self.assertEqual(bi.prepare(csv, home).read_bytes(), original[project])

    def test_auto_only_after_local_submit(self):
        app = server.ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        self.addCleanup(app.server_close)
        threading.Thread(target=app.serve_forever, daemon=True).start()
        self.addCleanup(app.shutdown)

        conn = HTTPConnection('127.0.0.1', app.server_port, timeout=5)
        self.addCleanup(conn.close)
        conn.request('GET', '/batch')
        page = conn.getresponse().read().decode('utf-8')
        self.assertIn('Chạy benchmark tổng hợp', page)
        self.assertNotIn('name="powerbi"', page)
        self.assertNotIn('Tự mở và làm mới Power BI Desktop', page)

        def post(body, site='same-origin'):
            conn = HTTPConnection('127.0.0.1', app.server_port, timeout=5)
            try:
                conn.request('POST', '/batch-run', body, {'Sec-Fetch-Site': site})
                response = conn.getresponse()
                self.assertEqual(response.status, 200)
                return response.read()
            finally:
                conn.close()

        with patch.object(server, 'run_all_datasets', return_value=([{}], [])), \
                patch.object(bi, 'launch', return_value='Requested') as launch:
            post(b'', 'cross-site')
            launch.assert_not_called()
            self.assertIn(b'Requested', post(b''))
            launch.assert_called_once_with(server.BATCH_OUTPUT)
