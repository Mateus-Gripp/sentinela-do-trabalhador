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


def test_toc_lists_headings_after_placeholder_with_pages_and_anchors():
    from apresentacao.exportar_pdf import TOC_PLACEHOLDER, toc_entries, with_toc

    document = ('<section class="capa"><h2>Fora</h2></section>' + TOC_PLACEHOLDER +
                '<h2>Resumo</h2><h2>1. Introdução</h2><h3>5.8 Reexecução &amp; teste</h3>'
                '<h2 class="newpage">Apêndice A – Como executar</h2><h3>C.1. config.py</h3>')
    entries = toc_entries(document)
    assert [(level, number, title) for level, _, number, title in entries] == [
        (2, "", "Resumo"), (2, "1", "Introdução"), (3, "5.8", "Reexecução & teste"),
        (2, "", "Apêndice A – Como executar"), (3, "C.1", "config.py")]
    final = with_toc(document, {anchor: page for page, (_, anchor, _, _) in enumerate(entries, 3)})
    assert TOC_PLACEHOLDER not in final and "<h2>Fora</h2>" in final
    assert '<h2 class="newpage" id="sec-4">' in final
    assert '<a href="#sec-3">Reexecução &amp; teste</a>' in final
    assert '<span class="pg">5</span>' in final and "QZTOC" not in final
    assert "QZTOC0004QZ" in with_toc(document, markers=True)


def test_document_without_placeholder_is_unchanged():
    from apresentacao.exportar_pdf import with_toc

    assert with_toc("<h2>1. Sem sumário</h2>") == "<h2>1. Sem sumário</h2>"


def test_submission_points_intro_and_github_links_to_appendix():
    import pytest

    from apresentacao.gerar_relatorio_fontes import (
        INTRO_APPENDIX,
        INTRO_REPOSITORY,
        REPOSITORY,
        build_document,
    )

    source = Source('core/detector.py', 'Núcleo', b'x = 1\n')
    metadata = {"git_head": "abc", "snapshot_sha256": "0" * 64, "generated_at": "agora",
                "tracked_worktree_modified": False, "environment_at_export": {}}
    report = (f'<html><head></head><body><p>{INTRO_REPOSITORY}</p>'
              f'<a href="{REPOSITORY}/blob/entrega-eel7815/core/detector.py">d</a>'
              f'<a href="{REPOSITORY}/blob/entrega-eel7815/server.py">s</a></body></html>')
    document = build_document(report.encode(), [source], metadata)
    assert INTRO_APPENDIX in document and INTRO_REPOSITORY not in document
    assert f'href="#{source.anchor}"' in document
    assert f'{REPOSITORY}/blob/entrega-eel7815/server.py' in document
    with pytest.raises(ValueError):
        build_document(b'<html><head></head><body></body></html>', [source], metadata)
