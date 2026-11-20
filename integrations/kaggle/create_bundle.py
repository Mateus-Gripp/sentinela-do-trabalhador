#!/usr/bin/env python3
"""Empacota apenas o código necessário para executar a inferência no Kaggle.

Uso, na raiz do projeto:
    .venv/bin/python integrations/kaggle/create_bundle.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from importlib import metadata
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
NOTEBOOK_NAME = "Sentinela_do_Trabalhador_GPU.ipynb"


def build_bundle(project_root: Path, output_dir: Path, ultralytics_version: str | None = None) -> Path:
    """Cria um ZIP por lista de permissões; nunca percorre dados privados."""
    project_root = project_root.resolve()
    if ultralytics_version is None:
        try:
            ultralytics_version = metadata.version("ultralytics")
        except metadata.PackageNotFoundError as exc:
            raise RuntimeError("Execute com o Python da .venv onde o ultralytics está instalado.") from exc
    # O valor entra apenas em um requisito pip, sem execução por shell.
    from packaging.version import Version
    ultralytics_version = str(Version(ultralytics_version))
    required = [Path("config.py"), Path("LICENSE"), Path("integrations/kaggle/service.py")]
    sources = list(required)
    sources += sorted(path.relative_to(project_root) for path in (project_root / "core").glob("*.py"))
    for optional in ("integrations/__init__.py", "integrations/kaggle/__init__.py"):
        if (project_root / optional).exists():
            sources.append(Path(optional))
    if not any(path.parent == Path("core") for path in sources):
        raise FileNotFoundError("Diretório core sem módulos Python.")
    payload = {}
    for relative in sources:
        source = project_root / relative
        if source.is_symlink() or not source.is_file() or not source.resolve().is_relative_to(project_root):
            raise ValueError(f"Arquivo obrigatório ausente ou caminho inseguro: {relative}")
        payload[relative.as_posix()] = source.read_bytes()
    payload["runtime_requirements.txt"] = (
        f"ultralytics=={ultralytics_version}\nFlask>=3.0.0\nrequests>=2.31.0\n"
    ).encode()
    manifest = {
        "format": 1,
        "ultralytics": ultralytics_version,
        "files": {name: hashlib.sha256(content).hexdigest() for name, content in sorted(payload.items())},
    }
    payload["bundle_manifest.json"] = json.dumps(manifest, indent=2, ensure_ascii=False).encode()
    notebook = project_root / "integrations/kaggle" / NOTEBOOK_NAME
    if notebook.is_symlink() or not notebook.is_file():
        raise ValueError("Notebook de integração ausente ou inseguro.")
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / "sentinela-do-trabalhador-gpu.zip"
    with ZipFile(destination, "w", compression=ZIP_DEFLATED) as archive:
        for name, content in sorted(payload.items()):
            archive.writestr(name, content)
    notebook_target = output_dir / NOTEBOOK_NAME
    if notebook.resolve() != notebook_target.resolve():
        shutil.copyfile(notebook, notebook_target)
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "output/kaggle")
    args = parser.parse_args()
    try:
        result = build_bundle(ROOT, args.output)
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        parser.exit(1, f"Erro: {exc}\n")
    print(f"Pacote: {result}")
    print(f"Notebook: {result.parent / NOTEBOOK_NAME}")
    print("Envie o ZIP como dataset privado no Kaggle e importe o notebook.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
