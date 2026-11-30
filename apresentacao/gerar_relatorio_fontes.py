"""Gera o relatório de submissão com os programas fontes incorporados ao PDF.

Uso: python3 apresentacao/gerar_relatorio_fontes.py --browser /caminho/chrome
Use --html-only para montar a fonte de impressão sem abrir o navegador.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
ACADEMIC = ROOT / "docs/academico"
STEM = "relatorio-com-fontes"

# Lista explícita: a submissão nunca percorre configurações locais ou credenciais.
# Só o núcleo do processamento de imagens entra no PDF, para manter o relatório
# curto; interface, servidor, GPU remota, avaliação e testes ficam no repositório.
FIXED_SOURCES = (
    ("Núcleo do processamento", (
        "config.py", "core/detector.py", "core/appearance.py", "core/tracker.py", "core/zones.py",
        "core/motion.py", "core/playback.py", "core/capture.py",
    )),
)
PATTERN_SOURCES = ()
REPOSITORY = "https://github.com/Mateus-Gripp/sentinela-do-trabalhador"
# Na versão com fontes, a Introdução aponta para o Apêndice C deste PDF.
INTRO_REPOSITORY = (
    "O código-fonte completo está disponível no repositório do projeto [10], na versão "
    "marcada para esta entrega (<code>entrega-eel7815-final</code>); o Apêndice B relaciona os "
    "arquivos com seus endereços.")
INTRO_APPENDIX = (
    "O Apêndice C transcreve o código do núcleo do processamento de imagens "
    "(<code>config.py</code> e módulos de <code>core/</code>); os demais programas, como "
    "interface web, servidor, GPU remota, avaliação e testes, estão no repositório do "
    "projeto [10], relacionados no Apêndice B.")


@dataclass(frozen=True)
class Source:
    path: str
    group: str
    data: bytes

    @property
    def sha256(self):
        return hashlib.sha256(self.data).hexdigest()

    @property
    def anchor(self):
        return "fonte-" + re.sub(r"[^a-zA-Z0-9_-]", "-", self.path)

    def record(self):
        return {"path": self.path, "group": self.group, "bytes": len(self.data),
                "sha256": self.sha256,
                "lines": len(self.data.decode("utf-8").splitlines()),
                "notebook": self.path.endswith(".ipynb")}


def collect_sources(root=ROOT):
    entries = []
    for group, names in FIXED_SOURCES:
        entries.extend((group, name) for name in names)
    for group, pattern in PATTERN_SOURCES:
        entries.extend((group, p.relative_to(root).as_posix()) for p in sorted(root.glob(pattern)))
    seen = set()
    sources = []
    for group, name in entries:
        if name in seen:
            continue
        seen.add(name)
        path = root / name
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Fonte esperada ausente ou não regular: {name}")
        sources.append(Source(name, group, path.read_bytes()))
    return sources


def code_listing(text):
    lines = text.splitlines()
    if not lines:
        return '<p class="source-empty">Arquivo vazio; inicializador de pacote.</p>'
    rows = (f'<span class="source-line" data-line="{i}">{html.escape(line)}</span>'
            for i, line in enumerate(lines, 1))
    return '<pre class="source-code">' + "".join(rows) + '</pre>'


def source_listing(source):
    text = source.data.decode("utf-8")
    if not source.path.endswith(".ipynb"):
        return code_listing(text)
    notebook = json.loads(text)
    parts = ['<p>Notebook: somente conteúdo das células; saídas de execução e metadados '
             'não são incorporados. O SHA256 identifica o arquivo JSON original.</p>']
    for index, cell in enumerate(notebook["cells"], 1):
        kind = cell.get("cell_type", "raw")
        content = cell.get("source", [])
        if isinstance(content, list):
            content = "".join(content)
        parts.append(f'<h4>Célula {index} · {html.escape(kind)}</h4>')
        parts.append(code_listing(content))
    return "\n".join(parts)


def manifest(sources, report):
    records = [source.record() for source in sources]
    identity = {"report_sha256": hashlib.sha256(report).hexdigest(), "sources": records}
    snapshot = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    packages = {}
    for name in ("ultralytics", "opencv-python", "torch", "numpy", "flask", "pytest", "ruff"):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    revision = None
    modified = None
    try:
        result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                capture_output=True, text=True, timeout=5, check=True)
        revision = result.stdout.strip()
        result = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"],
                                cwd=ROOT, capture_output=True, text=True, timeout=5, check=True)
        modified = bool(result.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        pass
    return {"kind": "academic_report_with_source_listings", "snapshot_sha256": snapshot,
            "generated_at": datetime.now(ZoneInfo("America/Sao_Paulo")).isoformat(),
            "submission_deadline": "2026-12-04T23:57:00-03:00",
            "git_head": revision, "tracked_worktree_modified": modified,
            "report_source": "docs/academico/relatorio.html", **identity,
            "environment_at_export": packages,
            "environment_note": "Ambiente da exportação; não é o ambiente histórico da avaliação.",
            "notebook_policy": "Células de código e texto, sem saídas de execução.",
            "omitted_runtime_inputs": ["Vídeos originais", "Pesos públicos do YOLO",
                                       "JSON de dados históricos (somente manifesto incorporado)"]}


PRINT_STYLES = """
<style>
.source-index { font-size: 9pt; }
.source-index td:first-child { overflow-wrap: anywhere; }
.source-entry { break-before: page; }
.source-entry h3 { font-size: 13pt; margin-top: 0; }
.source-entry h4 { font-size: 10pt; break-after: avoid; }
.source-meta { font-size: 9pt; overflow-wrap: anywhere; text-align: left; }
.source-code { font-family: "LM Mono 12", "Latin Modern Mono", "DejaVu Sans Mono", monospace;
  font-size: 8.5pt; line-height: 1.38; font-variant-ligatures: none;
  white-space: normal; margin: 8px 0 0; border-top: 1px solid #c9c9c9; padding: 6px 0 0;
  text-align: left; hyphens: none; }
.source-line { display: block; position: relative; padding-left: 3.9em;
  min-height: 1.38em; white-space: pre-wrap; overflow-wrap: anywhere;
  word-break: break-all; tab-size: 4; }
.source-line::before { content: attr(data-line); position: absolute; left: 0;
  width: 3.1em; text-align: right; color: #555; font-size: 7.5pt; }
.source-empty { font-style: italic; }
.snapshot { padding: 8px; border: 1px solid #c9c9c9; background: #f7f7f7; }
.snapshot p { text-align: left; hyphens: none; }
.snapshot code { font-size: 8pt; overflow-wrap: anywhere; }
</style>
"""


def build_document(report, sources, metadata):
    text = report.decode("utf-8")
    text = text.replace('</head>', PRINT_STYLES + '</head>', 1)
    text = text.replace('<title>Relatório Final – Sentinela do Trabalhador</title>',
                        '<title>Relatório com programas fontes – Sentinela do Trabalhador</title>')
    for source in sources:
        text = text.replace(f'href="../../{source.path}"', f'href="#{source.anchor}"')
        # Links do relatório para o GitHub também levam à listagem deste PDF.
        text = re.sub(rf'href="{re.escape(REPOSITORY)}/blob/[^/"]+/{re.escape(source.path)}"',
                      f'href="#{source.anchor}"', text)
    if INTRO_REPOSITORY not in text:
        raise ValueError("Frase da Introdução sobre o repositório não encontrada no relatório.")
    text = text.replace(INTRO_REPOSITORY, INTRO_APPENDIX, 1)
    # Arquivos fora do apêndice não existem no PDF: o link vira texto simples.
    text = re.sub(r'<a href="\.\./\.\./[^"]*">(.*?)</a>', r'\1', text, flags=re.S)
    introduction = (
        '<h2 class="newpage" id="programas-fontes">Apêndice C – Programas fontes do núcleo</h2>'
        '<p>Este apêndice transcreve, como texto selecionável, os programas do núcleo do '
        'processamento: parâmetros (<code>config.py</code>), detecção de pessoas, regiões guiadas '
        'por pose, segmentação HSV e decisão por EPI (<code>core/detector.py</code>), rede de verificação (<code>core/appearance.py</code>), rastreamento, '
        'votação temporal e duração (<code>core/tracker.py</code>), zonas, fluxo óptico, linha do '
        'tempo e captura. A numeração é local a cada arquivo. Os demais programas (interface web, '
        'servidor, desenho dos rótulos, GPU remota, avaliação e testes automatizados) estão no '
        'repositório do projeto, mapeados no Apêndice B. Os pesos do modelo são componentes '
        'externos, descritos no relatório.</p>'
        '<p>Os vídeos de entrada e os JSON com todas as observações históricas não fazem parte das '
        'listagens. O manifesto desses dados está incorporado, e as tabelas e limitações estão no '
        'corpo do relatório. A recontagem histórica e o respectivo teste exigem os registros '
        'distribuídos no repositório. A execução da aplicação também exige os recursos externos '
        'indicados no Apêndice A. O PDF permite examinar o relatório e os fontes sem anexos separados; '
        'não substitui esses dados de entrada para executar os experimentos.</p>'
    )
    head = metadata.get("git_head") or "não disponível"
    snapshot = metadata["snapshot_sha256"]
    revision_note = (
        'Há alterações locais em relação ao commit; os hashes abaixo identificam os arquivos '
        'efetivamente listados, inclusive os ainda não versionados.'
        if metadata.get("tracked_worktree_modified") else
        'Os hashes abaixo identificam os arquivos efetivamente listados, independentemente '
        'de sua situação no Git.'
    )
    introduction += (
        '<div class="snapshot"><p><b>Identificação da cópia de código.</b> '
        f'Gerada em {html.escape(metadata["generated_at"])}. '
        f'{len(sources)} arquivos; referência Git: <code>{html.escape(head)}</code>. '
        f'{revision_note}</p>'
        f'<p>SHA256 do conjunto de fontes e relatório: <code>{snapshot}</code>.</p>'
        '<p>As versões seguintes identificam o ambiente desta exportação, sem atribuí-las '
        'à coleta histórica de acurácia: '
        + html.escape(", ".join(f"{name} {value or 'não instalado'}"
                              for name, value in metadata["environment_at_export"].items()))
        + '.</p></div>'
    )
    index = ['<table class="source-index"><thead><tr><th>Fonte</th><th>Grupo</th>'
             '<th>Linhas</th></tr></thead><tbody>']
    sections = []
    for position, source in enumerate(sources, 1):
        record = source.record()
        label = html.escape(source.path)
        index.append(f'<tr><td><a href="#{source.anchor}">{label}</a></td>'
                     f'<td>{html.escape(source.group)}</td><td>{record["lines"]}</td></tr>')
        sections.append(
            f'<section class="source-entry" id="{source.anchor}">'
            f'<h3>C.{position}. {label}</h3>'
            f'<p class="source-meta">{record["bytes"]} bytes · '
            f'{record["lines"]} linhas no arquivo original · SHA256: {source.sha256}</p>'
            + source_listing(source) + '</section>'
        )
    index.append('</tbody></table>')
    appendix = introduction + "\n".join(index) + "\n".join(sections)
    if '</body>' not in text:
        raise ValueError("O relatório deve conter uma tag de fechamento body.")
    return text.replace('</body>', appendix + '</body>', 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html-only", action="store_true", help="Não abre o navegador")
    parser.add_argument("--browser", help="Caminho de Chromium ou Chrome local")
    parser.add_argument("--no-sandbox", action="store_true", help="Para contêiner sem sandbox do navegador")
    args = parser.parse_args()
    try:
        report = (ACADEMIC / "relatorio.html").read_bytes()
        sources = collect_sources()
        metadata = manifest(sources, report)
        target = ACADEMIC / STEM
        document = build_document(report, sources, metadata)
        target.with_suffix('.html').write_text(document, encoding="utf-8")
        (ACADEMIC / f"{STEM}-manifesto.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + '\n', encoding="utf-8")
        print(f"{len(sources)} fontes incorporados em {target.with_suffix('.html').relative_to(ROOT)}")
        if not args.html_only:
            if __package__:
                from .exportar_pdf import browser_path, print_document
            else:
                from exportar_pdf import browser_path, print_document
            final = print_document(browser_path(args.browser), target.with_suffix('.html'),
                                   target.with_suffix('.pdf'), args.no_sandbox, document)
            # O HTML guardado é o mesmo impresso, já com o sumário numerado.
            target.with_suffix('.html').write_text(final, encoding="utf-8")
            destination = ROOT / "output/submissao"
            destination.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target.with_suffix('.pdf'),
                         destination / "Relatorio_Sentinela_do_Trabalhador_com_fontes.pdf")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Relatório não gerado: {exc}\n")


if __name__ == "__main__":
    main()
