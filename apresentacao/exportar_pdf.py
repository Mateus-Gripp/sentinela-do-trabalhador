"""Exporta os HTML acadêmicos e a apresentação com ferramentas locais."""

from __future__ import annotations

import argparse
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


def print_html(browser: str, source: Path, target: Path, no_sandbox: bool) -> None:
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
    print(target.relative_to(ROOT))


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
            print_html(browser, academic / f"{name}.html", academic / f"{name}.pdf", args.no_sandbox)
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
