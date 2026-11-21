"""Protege o relatório de execução de HTML dos fontes e de saídas privadas do notebook."""
import hashlib
import json

from apresentacao.gerar_relatorio_fontes import (
    Source,
    code_listing,
    collect_sources,
    source_listing,
)


def test_source_listing_escapes_executable_html_and_identifies_original_bytes():
    data = b'<script>alert("example")</script>\r\nline & more\r\n'
    source = Source('templates/example.html', 'Interface', data)
    listing = code_listing(data.decode())
    assert '<script>' not in listing
    assert '&lt;script&gt;' in listing and 'line &amp; more' in listing
    assert source.record()['sha256'] == hashlib.sha256(data).hexdigest()
    assert source.record()['lines'] == 2


def test_notebook_exports_cells_without_execution_outputs_or_metadata():
    notebook = {"cells": [{"cell_type": "code", "source": ["print('ok')\n"],
                           "outputs": [{"text": "sensitive-runtime-output"}],
                           "metadata": {"private": "private-cell-metadata"}}],
                "metadata": {"private": "private-notebook-metadata"}}
    source = Source('integrations/example.ipynb', 'GPU', json.dumps(notebook).encode())
    listing = source_listing(source)
    assert 'print(&#x27;ok&#x27;)' in listing
    assert 'sensitive-runtime-output' not in listing
    assert 'private-cell-metadata' not in listing
    assert 'private-notebook-metadata' not in listing


def test_collection_never_reads_local_settings_or_output_files():
    paths = {source.path for source in collect_sources()}
    # Só o núcleo do processamento entra no PDF de submissão.
    assert {'config.py', 'core/detector.py', 'core/tracker.py'} <= paths
    assert not any(path.startswith(('tests/', 'static/', 'templates/')) for path in paths)
    assert all(not path.startswith(('output/', '.venv/', '.git/', '.aws/')) for path in paths)
    assert not {'settings_local.json', 'zones.json', '.env', 'kaggle.json'} & paths
