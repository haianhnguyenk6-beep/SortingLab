"""Build a local PBIP from the bundled report and target only its own window."""
import hashlib
from dashboard import single_report
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / 'powerbi' / 'SortingLab_PowerBI_Source_Project.zip'
PREFIX = 'SortingLab_Dashboard'
QUERY = '''let
    Raw = Csv.Document(File.Contents("@CSV@"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Numbers = {"n","repeats","median_ms","min_ms","max_ms","peak_kb"},
    Clean = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Numbers),
    Typed = Table.TransformColumnTypes(Clean, {{"n", Int64.Type}, {"repeats", Int64.Type}, {"median_ms", type number}, {"min_ms", type number}, {"max_ms", type number}, {"peak_kb", type number}}, "en-US")
in
    Typed'''


def prepare(csv_path, home):
    csv_path = csv_path.resolve(strict=True)
    # Isolate different installations and keep the path short for Desktop.
    key = hashlib.sha256((str(csv_path) + QUERY).encode() + TEMPLATE.read_bytes()).hexdigest()[:12]
    single = csv_path.name == single_report.SOURCE
    if single:
        key = hashlib.sha256(key.encode() + Path(single_report.__file__).read_bytes()).hexdigest()[:12]
    title = 'SortingLab_' + key
    dest = home / title
    project = dest / (title + '.pbip')
    home.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(dir=home))
    try:
        with zipfile.ZipFile(TEMPLATE) as archive:
            for item in archive.namelist():
                rel = item.removeprefix(PREFIX + '/')
                if not rel.startswith((PREFIX + '.Report/', PREFIX + '.SemanticModel/', PREFIX + '.pbip')):
                    continue
                if item.endswith('/') or '..' in Path(rel).parts or '/.pbi/' in rel:
                    continue
                out = tmp / rel.replace(PREFIX, title, 1)
                out.parent.mkdir(parents=True, exist_ok=True)
                data = archive.read(item)
                if rel.endswith(('.pbip', '.pbir')):
                    data = data.replace(PREFIX.encode(), title.encode())
                elif rel.endswith('/tables/SortingBenchmark.tmdl'):
                    before, sep, _ = data.decode('utf-8').partition('\t\tsource =')
                    if not sep:
                        raise ValueError('Thiếu nguồn SortingBenchmark')
                    path = str(csv_path).replace('#(', '#(#)(').replace('"', '""')
                    query = QUERY
                    if single:
                        query = query.removesuffix('Typed') + 'Table.DuplicateColumn(Typed, "algorithm", "Legend")'
                    lines = query.replace('@CSV@', path).splitlines()
                    data = (before + sep + ''.join('\r\n\t\t\t\t' + line for line in lines) + '\r\n').encode()
                out.write_bytes(data)
        for required in (project.name, title + '.Report/definition.pbir',
                         title + '.SemanticModel/definition/tables/SortingBenchmark.tmdl'):
            if not (tmp / required).is_file():
                raise ValueError('Thiếu ' + required)
        if single:
            single_report.layout(tmp)
        if not dest.exists():
            tmp.rename(dest)
        else:
            # Restore missing/empty source files without replacing local edits or cache.
            for source in tmp.rglob('*'):
                if not source.is_file():
                    continue
                target = dest / source.relative_to(tmp)
                if target.is_file() and target.stat().st_size:
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                source.replace(target)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return project


def launch(csv_path):
    if os.name != 'nt':
        return 'Tự mở Power BI Desktop chỉ hỗ trợ Windows.'
    try:
        project = prepare(csv_path, Path(os.environ['LOCALAPPDATA']) / 'SortingLab')
        shell = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
        script = Path(__file__).with_name('refresh_powerbi.ps1')
        log = project.parent / 'refresh.log'
        with log.open('wb') as stream:
            subprocess.Popen([str(shell), '-NoProfile', '-NonInteractive', '-STA', '-Command',
                              script.read_text(encoding='utf-8-sig')],
                             env=dict(os.environ, SORTINGLAB_PBIP=str(project)),
                             stdout=stream, stderr=subprocess.STDOUT,
                             creationflags=subprocess.CREATE_NO_WINDOW)
        return (f'Đang yêu cầu Power BI Desktop mở hoặc làm mới {project.stem}. '
                f'Nếu chưa thấy dữ liệu mới sau 2 phút, mở {project} và chọn Home → Refresh. '
                f'Nhật ký tại {log}')
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        return f'Đã lưu CSV. Không thể khởi động Power BI tự động ({exc}).'
