"""O pacote remoto leva somente código; a extração rejeita arquivos inesperados."""
import ast
import hashlib
import json
import stat
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, ZipInfo

import pytest

from integrations.kaggle.create_bundle import NOTEBOOK_NAME, build_bundle

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / 'integrations/kaggle' / NOTEBOOK_NAME


def project(tmp_path):
    root = tmp_path / 'project'
    for name, content in {
        'config.py': 'SOURCE = 0\n', 'LICENSE': 'License\n',
        'core/__init__.py': '', 'core/detector.py': 'class SentinelaDetector: pass\n',
        'integrations/kaggle/service.py': 'print("service")\n',
        'integrations/kaggle/' + NOTEBOOK_NAME: NOTEBOOK.read_text(),
        'settings_local.json': '{"REMOTE_TOKEN":"secret"}',
        'zones.json': '{"private":"site"}', '.env': 'TOKEN=secret',
        'private/video.mp4': 'private video', 'yolov8n-pose.pt': 'weights',
        '.venv/credentials.py': 'TOKEN="secret"',
    }.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    return root


def extract_function():
    notebook = json.loads(NOTEBOOK.read_text())
    for cell in notebook['cells']:
        if cell['cell_type'] != 'code':
            continue
        tree = ast.parse(''.join(cell['source']))
        function = next((node for node in tree.body if isinstance(node, ast.FunctionDef)
                         and node.name == 'safe_extract_bundle'), None)
        if function:
            namespace = dict(Path=Path, PurePosixPath=PurePosixPath, ZipFile=ZipFile,
                             stat=stat, json=json, hashlib=hashlib)
            exec(compile(ast.Module(body=[function], type_ignores=[]), '<notebook>', 'exec'), namespace)
            return namespace['safe_extract_bundle']
    raise AssertionError('Função de extração não encontrada.')


def test_bundle_allowlist_and_roundtrip(tmp_path):
    root = project(tmp_path)
    output = tmp_path / 'out'
    result = build_bundle(root, output, '8.4.173')
    with ZipFile(result) as archive:
        names = set(archive.namelist())
        assert names == {'config.py', 'LICENSE', 'core/__init__.py', 'core/detector.py',
                         'integrations/kaggle/service.py', 'runtime_requirements.txt', 'bundle_manifest.json'}
        assert archive.read('config.py') == (root / 'config.py').read_bytes()
        assert 'ultralytics==8.4.173' in archive.read('runtime_requirements.txt').decode()
        assert 'torch' not in archive.read('runtime_requirements.txt').decode()
    assert (output / NOTEBOOK_NAME).read_bytes() == NOTEBOOK.read_bytes()
    destination = tmp_path / 'extracted'
    manifest = extract_function()(result, destination)
    assert manifest['ultralytics'] == '8.4.173'
    assert (destination / 'core/detector.py').read_bytes() == (root / 'core/detector.py').read_bytes()


def test_bundle_rejects_source_symlinks(tmp_path):
    root = project(tmp_path)
    (root / 'core/leak.py').symlink_to(root / '.env')
    with pytest.raises(ValueError, match='inseguro'):
        build_bundle(root, tmp_path / 'out', '8.4.173')


@pytest.mark.parametrize('name', ['../outside.py', '/tmp/outside.py', 'core/../../outside.py',
                                  'core\\outside.py', 'settings_local.json'])
def test_notebook_rejects_unexpected_zip_entries(tmp_path, name):
    bad = tmp_path / 'bad.zip'
    with ZipFile(bad, 'w') as archive:
        archive.writestr(name, 'danger')
    with pytest.raises(ValueError, match='não permitido'):
        extract_function()(bad, tmp_path / 'extract')
    assert not (tmp_path / 'outside.py').exists()


def test_notebook_rejects_symlink_and_manifest_tampering(tmp_path):
    bad = tmp_path / 'symlink.zip'
    with ZipFile(bad, 'w') as archive:
        info = ZipInfo('core/link.py')
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(info, '/tmp/private')
    with pytest.raises(ValueError, match='não permitido'):
        extract_function()(bad, tmp_path / 'extract')
    root = project(tmp_path)
    valid = build_bundle(root, tmp_path / 'out', '8.4.173')
    tampered = tmp_path / 'tampered.zip'
    with ZipFile(valid) as original, ZipFile(tampered, 'w') as archive:
        for name in original.namelist():
            archive.writestr(name, b'changed' if name == 'config.py' else original.read(name))
    with pytest.raises(ValueError, match='diferente do manifesto'):
        extract_function()(tampered, tmp_path / 'extract')


def test_notebook_cells_are_valid_python_and_have_no_stored_outputs():
    notebook = json.loads(NOTEBOOK.read_text())
    sources = []
    for cell in notebook['cells']:
        if cell['cell_type'] == 'code':
            assert cell['execution_count'] is None and cell['outputs'] == []
            source = ''.join(cell['source'])
            ast.parse(source)
            sources.append(source)
    code = '\n'.join(sources)
    assert 'secrets.token_urlsafe(32)' in code
    assert '--no-deps' in code
    assert 'TORCH_VERSION' in code and 'TORCHVISION_VERSION' in code
    assert 'CLOUDFLARED_SHA256' in code and 'response.raise_for_status()' in code
    assert 'ENCERRAR = False' in code


def unpack_for_kaggle(tmp_path):
    root = project(tmp_path)
    archive_path = build_bundle(root, tmp_path / 'out', '8.4.173')
    dataset = tmp_path / 'dataset'
    with ZipFile(archive_path) as archive:
        archive.extractall(dataset)  # ZIP produzido neste teste, por lista de permissões.
    return dataset


def test_autoextracted_dataset_copies_only_declared_files(tmp_path):
    dataset = unpack_for_kaggle(tmp_path)
    (dataset / 'dataset-metadata.json').write_text('{"title":"private dataset"}')
    (dataset / 'private-video.mp4').write_text('not part of the bundle')
    destination = tmp_path / 'work'
    manifest = extract_function()(dataset, destination)
    assert manifest['ultralytics'] == '8.4.173'
    assert (destination / 'runtime_requirements.txt').read_bytes() == (dataset / 'runtime_requirements.txt').read_bytes()
    assert (destination / 'bundle_manifest.json').read_bytes() == (dataset / 'bundle_manifest.json').read_bytes()
    assert (destination / 'core/detector.py').is_file()
    assert not (destination / 'dataset-metadata.json').exists()
    assert not (destination / 'private-video.mp4').exists()


@pytest.mark.parametrize('name', ['bundle_manifest.json', 'core/detector.py'])
def test_autoextracted_dataset_rejects_missing_required_file(tmp_path, name):
    dataset = unpack_for_kaggle(tmp_path)
    (dataset / name).unlink()
    with pytest.raises(ValueError, match='ausente'):
        extract_function()(dataset, tmp_path / 'work')
    assert not (tmp_path / 'work').exists()


def test_autoextracted_dataset_rejects_tampered_file(tmp_path):
    dataset = unpack_for_kaggle(tmp_path)
    (dataset / 'config.py').write_text('changed')
    with pytest.raises(ValueError, match='diferente do manifesto'):
        extract_function()(dataset, tmp_path / 'work')
    assert not (tmp_path / 'work').exists()


@pytest.mark.parametrize('name', ['bundle_manifest.json', 'config.py'])
def test_autoextracted_dataset_rejects_symlink_file(tmp_path, name):
    dataset = unpack_for_kaggle(tmp_path)
    outside = tmp_path / 'outside'
    outside.write_bytes((dataset / name).read_bytes())
    (dataset / name).unlink()
    (dataset / name).symlink_to(outside)
    with pytest.raises(ValueError, match='link simbólico'):
        extract_function()(dataset, tmp_path / 'work')


def test_autoextracted_dataset_rejects_symlink_parent_directory(tmp_path):
    dataset = unpack_for_kaggle(tmp_path)
    outside = tmp_path / 'outside-core'
    (dataset / 'core').rename(outside)
    (dataset / 'core').symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError, match='link simbólico'):
        extract_function()(dataset, tmp_path / 'work')
