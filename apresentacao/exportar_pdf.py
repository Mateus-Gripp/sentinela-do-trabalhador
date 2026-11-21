"""Exporta os HTML acadêmicos e a apresentação com ferramentas locais."""

from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def browser_path(value: str | None) -> str:
    if value:
        browser = shutil.which(value) or value
        if Path(browser).is_file():
            return browser
        raise ValueError(f"Navegador não encontrado: {value}")
    for name in ("chromium", "chromium-browser", "google-chrome", "chrome"):
        if browser := shutil.which(name):
            return browser
    cached = sorted((Path.home() / ".cache/ms-playwright").glob("chromium-*/chrome-linux*/chrome"))
    if cached:
        return str(cached[-1])
    raise ValueError("Informe --browser com o caminho de Chromium ou Chrome instalado.")


def print_html(browser: str, source: Path, target: Path, no_sandbox: bool, quiet: bool = False) -> None:
    if not source.is_file():
        raise ValueError(f"Fonte não encontrada: {source}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="sentinela-pdf-") as profile:
        command = [browser, "--headless", "--disable-gpu", "--disable-dev-shm-usage",
                   "--disable-background-networking", "--no-first-run",
                   "--no-pdf-header-footer", "--allow-file-access-from-files",
                   f"--user-data-dir={profile}", f"--print-to-pdf={target}"]
        if no_sandbox:
            command.append("--no-sandbox")
        command.append(source.as_uri())
        subprocess.run(command, check=True, capture_output=True, text=True, timeout=60)
    if not target.is_file() or target.stat().st_size == 0:
        raise ValueError(f"PDF não gerado: {target}")
    if not quiet:
        print(target.relative_to(ROOT))


TOC_PLACEHOLDER = '<nav class="sumario"></nav>'
_HEADING = re.compile(r'<(h[23])([^>]*)>(.*?)</\1>', re.S)
_NUMBER = re.compile(r'^((?:\d+\.)*\d+\.?|[A-Z]\.\d+\.)\s+(.*)$', re.S)


def _marker(index: int) -> str:
    return f"QZTOC{index:04d}QZ"


def _plain(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def toc_entries(document: str) -> list[tuple[int, str, str, str]]:
    """Títulos h2/h3 depois do sumário, como (nível, id, número, texto)."""
    start = document.find(TOC_PLACEHOLDER)
    if start < 0:
        return []
    entries = []
    for index, match in enumerate(_HEADING.finditer(document, start)):
        text = " ".join(_plain(match.group(3)).split())
        found = _NUMBER.match(text)
        number, title = (found.group(1).rstrip("."), found.group(2)) if found else ("", text)
        entries.append((2 if match.group(1) == "h2" else 3, f"sec-{index + 1}", number, title))
    return entries


def with_toc(document: str, pages: dict[str, int] | None = None, markers: bool = False) -> str:
    """Preenche o sumário; com markers, cada título leva um código para achar sua página."""
    entries = toc_entries(document)
    if not entries:
        return document
    start = document.find(TOC_PLACEHOLDER)
    counter = iter(range(len(entries)))

    def heading(match):
        index = next(counter)
        tag, attrs, content = match.groups()
        anchor = entries[index][1]
        mark = (f'<span style="font-size:1px;color:#fff">{_marker(index)}</span>'
                if markers else "")
        return f'<{tag}{attrs} id="{anchor}">{content}{mark}</{tag}>'

    body = _HEADING.sub(heading, document[start:])
    rows = ['<div class="titulo">Sumário</div>']
    for level, anchor, number, title in entries:
        page = "" if pages is None else str(pages.get(anchor, ""))
        rows.append(
            f'<div class="item n{level - 1}"><span class="num">{html.escape(number)}</span>'
            f'<a href="#{anchor}">{html.escape(title)}</a><span class="pontos"></span>'
            f'<span class="pg">{page if not markers else "00"}</span></div>')
    toc = '<nav class="sumario">' + "".join(rows) + '</nav>'
    return document[:start] + toc + body[len(TOC_PLACEHOLDER):]


def heading_pages(pdf: Path, entries) -> dict[str, int]:
    """Página física (a mesma do rodapé) de cada título, pelos códigos da primeira passagem."""
    from pypdf import PdfReader

    found = {}
    for number, page in enumerate(PdfReader(str(pdf)).pages, 1):
        text = re.sub(r"\s+", "", page.extract_text() or "")
        for code in re.findall(r"QZTOC(\d{4})QZ", text):
            found.setdefault(entries[int(code)][1], number)
    return found


def print_document(browser: str, source: Path, target: Path, no_sandbox: bool,
                   document: str | None = None) -> str:
    """Imprime com sumário numerado: uma passagem acha as páginas, a outra imprime."""
    document = source.read_text(encoding="utf-8") if document is None else document
    entries = toc_entries(document)
    temporary = source.with_name(f".{source.stem}-impressao.html")
    try:
        if entries:
            try:
                import pypdf  # noqa: F401
            except ImportError:
                print("Aviso: pypdf ausente; sumário sem números de página "
                      "(instale requirements-dev.txt).")
                final = with_toc(document)
            else:
                temporary.write_text(with_toc(document, markers=True), encoding="utf-8")
                draft = target.with_name(f".{target.stem}-rascunho.pdf")
                print_html(browser, temporary, draft, no_sandbox, quiet=True)
                pages = heading_pages(draft, entries)
                draft.unlink(missing_ok=True)
                missing = [title for _, anchor, _, title in entries if anchor not in pages]
                if missing:
                    raise ValueError(f"Títulos não localizados no PDF: {missing[:3]}")
                final = with_toc(document, pages)
        else:
            final = document
        temporary.write_text(final, encoding="utf-8")
        print_html(browser, temporary, target, no_sandbox)
        return final
    finally:
        temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", help="Caminho de Chromium/Chrome local")
    parser.add_argument("--no-sandbox", action="store_true", help="Para contêiner sem sandbox de navegador")
    parser.add_argument("--soffice", help="LibreOffice opcional para converter o PPTX em vez do HTML")
    args = parser.parse_args()
    try:
        browser = browser_path(args.browser)
        academic = ROOT / "docs/academico"
        for name in ("proposta", "relatorio"):
            print_document(browser, academic / f"{name}.html", academic / f"{name}.pdf", args.no_sandbox)
        slides = ROOT / "apresentacao/sentinela-apresentacao"
        if args.soffice:
            with tempfile.TemporaryDirectory(prefix="sentinela-impress-") as temporary:
                directory = Path(temporary)
                profile = (directory / "profile").as_uri()
                subprocess.run([args.soffice, "--headless", f"-env:UserInstallation={profile}",
                                "--convert-to", "pdf", "--outdir", str(directory),
                                str(slides.with_suffix(".pptx"))],
                               check=True, capture_output=True, text=True, timeout=60)
                generated = directory / slides.with_suffix(".pdf").name
                if not generated.is_file():
                    raise ValueError("LibreOffice não gerou o PDF da apresentação.")
                shutil.copy2(generated, slides.with_suffix(".pdf"))
        else:
            print_html(browser, slides.with_suffix(".html"), slides.with_suffix(".pdf"), args.no_sandbox)
        for name, title in (("proposta", "Proposta"), ("relatorio", "Relatorio")):
            destination = ROOT / "output" / name
            destination.mkdir(parents=True, exist_ok=True)
            shutil.copy2(academic / f"{name}.html", destination / f"{name}.html")
            shutil.copy2(academic / f"{name}.pdf", destination / f"{title}_Sentinela do Trabalhador.pdf")
        destination = ROOT / "output/apresentacao"
        destination.mkdir(parents=True, exist_ok=True)
        html = slides.with_suffix(".html").read_text(encoding="utf-8")
        html = html.replace('src="img/', 'src="../../apresentacao/img/')
        (destination / "slides.html").write_text(html, encoding="utf-8")
        shutil.copy2(slides.with_suffix(".pdf"), destination / "Apresentacao_Sentinela do Trabalhador.pdf")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Falha na exportação: {exc}\n")


if __name__ == "__main__":
    main()
