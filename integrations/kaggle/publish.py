#!/usr/bin/env python3
"""Publica o pacote e o notebook na sua conta Kaggle pela API oficial.

Cria ou atualiza um dataset privado com sentinela-do-trabalhador-gpu.zip e salva o notebook
privado com GPU T4, Internet e o dataset já anexados, sem executá-lo.

Requer a CLI oficial (`kaggle`) e um token de API da conta. Uso, na raiz do projeto:
    .venv/bin/python integrations/kaggle/publish.py
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import re
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from integrations.kaggle.create_bundle import NOTEBOOK_NAME, build_bundle  # noqa: E402

DATASET_SLUG = "sentinela-do-trabalhador-gpu"
DATASET_TITLE = "Sentinela do Trabalhador GPU bundle"
KERNEL_SLUG = "sentinela-do-trabalhador-gpu-service"  # não pode repetir o nome do dataset
KERNEL_TITLE = "Sentinela do Trabalhador GPU Service"  # o Kaggle deriva o slug do título
MACHINE_SHAPE = "NvidiaTeslaT4"  # GPU T4 x2; o serviço usa somente cuda:0
STATE_FILE = ".published.json"
_SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{4,48}[a-z0-9]$")

AUTH_HELP = (
    "Credenciais do Kaggle não encontradas. Gere um token em "
    "https://www.kaggle.com/settings/api (Create New Token) e salve-o em "
    "~/.kaggle/access_token com permissão 600, ou exporte KAGGLE_API_TOKEN."
)


def load_api():
    """Importa e autentica a CLI oficial sem deixar que ela encerre o processo."""
    try:
        # O pacote tenta autenticar ao ser importado e imprime ajuda em inglês.
        with contextlib.redirect_stdout(io.StringIO()):
            from kaggle.api.kaggle_api_extended import KaggleApi
    except ImportError:
        raise RuntimeError(
            "Instale a CLI do Kaggle no ambiente: uv pip install --python .venv/bin/python kaggle"
        ) from None
    api = KaggleApi()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            api.authenticate()
    except (Exception, SystemExit):
        raise RuntimeError(AUTH_HELP) from None
    return api


def _http_status(error):
    return getattr(getattr(error, "response", None), "status_code", None)


def _dataset_exists(api, ref):
    try:
        api.dataset_status(ref)
    except Exception as exc:
        # Para um slug inexistente da própria conta, a API responde 403, não 404.
        if _http_status(exc) in (403, 404):
            return False
        raise
    return True


def _wait_ready(api, ref, timeout, poll=5.0, clock=time.monotonic, sleep=time.sleep):
    deadline = clock() + timeout
    while True:
        try:
            status = str(api.dataset_status(ref)).lower()
        except Exception as exc:
            # Logo após a criação, o dataset ainda não aparece e a API responde 403.
            if _http_status(exc) not in (403, 404):
                raise
            status = "pending"
        if status == "ready":
            return
        if status in {"failed", "deleted"}:
            raise RuntimeError(f"O Kaggle não processou o dataset {ref} (status: {status}).")
        if clock() >= deadline:
            raise RuntimeError(f"O dataset {ref} ainda não ficou pronto; tente de novo em instantes.")
        sleep(poll)


def _reset_dir(path):
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)


def _bundle_digest(bundle):
    """Hash do manifesto: o ZIP muda a cada geração, o conteúdo declarado não."""
    from zipfile import ZipFile

    with ZipFile(bundle) as archive:
        return hashlib.sha256(archive.read("bundle_manifest.json")).hexdigest()


def publish(api, project_root, output_dir, *, username=None, dataset_slug=DATASET_SLUG,
            kernel_slug=KERNEL_SLUG, force=False, ready_timeout=300.0, sleep=time.sleep):
    """Envia dataset e notebook; devolve as URLs geradas."""
    username = username or api.get_config_value("username")
    if not username:
        raise RuntimeError(AUTH_HELP)
    for slug in (dataset_slug, kernel_slug):
        if not _SLUG.match(slug):
            raise ValueError(f"Identificador inválido para o Kaggle: {slug}")
    dataset_ref = f"{username}/{dataset_slug}"
    kernel_ref = f"{username}/{kernel_slug}"

    bundle = build_bundle(project_root, output_dir)
    digest = _bundle_digest(bundle)
    state_path = output_dir / STATE_FILE
    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}

    # O diretório enviado contém somente o ZIP e os metadados; nada além é publicado.
    dataset_dir = output_dir / "dataset"
    _reset_dir(dataset_dir)
    shutil.copyfile(bundle, dataset_dir / bundle.name)
    (dataset_dir / "dataset-metadata.json").write_text(json.dumps({
        "title": DATASET_TITLE,
        "id": dataset_ref,
        "licenses": [{"name": "AGPL-3.0"}],
    }, indent=2), encoding="utf-8")

    exists = _dataset_exists(api, dataset_ref)
    if not exists:
        print(f"Criando dataset privado {dataset_ref}...")
        response = api.dataset_create_new(str(dataset_dir), public=False, quiet=True,
                                          convert_to_csv=False, dir_mode="skip")
    elif force or state.get(dataset_ref) != digest:
        print(f"Enviando nova versão do dataset {dataset_ref}...")
        response = api.dataset_create_version(str(dataset_dir), "Atualização do código de análise",
                                              quiet=True, convert_to_csv=False, dir_mode="skip")
    else:
        print(f"Dataset {dataset_ref} já está com este código; envio ignorado.")
        response = None
    if response is not None:
        if getattr(response, "error", None):
            raise RuntimeError(f"O Kaggle recusou o dataset: {response.error}")
        _wait_ready(api, dataset_ref, ready_timeout, sleep=sleep)
        state[dataset_ref] = digest
        state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")

    kernel_dir = output_dir / "notebook"
    _reset_dir(kernel_dir)
    shutil.copyfile(project_root / "integrations/kaggle" / NOTEBOOK_NAME, kernel_dir / NOTEBOOK_NAME)
    (kernel_dir / "kernel-metadata.json").write_text(json.dumps({
        "id": kernel_ref,
        "title": KERNEL_TITLE,
        "code_file": NOTEBOOK_NAME,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_internet": True,
        "machine_shape": MACHINE_SHAPE,
        "dataset_sources": [dataset_ref],
    }, indent=2), encoding="utf-8")
    print(f"Salvando notebook privado {kernel_ref} (sem executar)...")
    # Executar em lote gastaria cota de GPU e o túnel morreria ao fim da execução.
    result = api.kernels_push(str(kernel_dir), no_run=True)
    if result is None or getattr(result, "error", None):
        raise RuntimeError(f"O Kaggle recusou o notebook: {getattr(result, 'error', 'sem resposta')}")
    if getattr(result, "invalid_dataset_sources", None):
        raise RuntimeError("O notebook foi salvo, mas o Kaggle não anexou o dataset "
                           f"{dataset_ref}. Anexe-o em Add Input no editor.")
    return {
        "dataset": f"https://www.kaggle.com/datasets/{dataset_ref}",
        "notebook": f"https://www.kaggle.com/code/{kernel_ref}/edit",
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=ROOT / "output/kaggle")
    parser.add_argument("--dataset", default=DATASET_SLUG, help="slug do dataset privado")
    parser.add_argument("--force", action="store_true",
                        help="envia nova versão mesmo sem mudança no código")
    args = parser.parse_args(argv)
    try:
        api = load_api()
        urls = publish(api, ROOT, args.output, dataset_slug=args.dataset, force=args.force)
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        parser.exit(1, f"Erro: {exc}\n")
    except Exception as exc:  # erros HTTP da CLI do Kaggle
        status = _http_status(exc)
        detail = f"HTTP {status}" if status else type(exc).__name__
        parser.exit(1, f"Erro ao falar com o Kaggle ({detail}). Confira o token e a conexão.\n")
    print()
    print("Dataset: ", urls["dataset"])
    print("Notebook:", urls["notebook"])
    print("Abra o notebook, confira GPU T4 x2 e Internet em Settings e use Run All.")
    print("Depois copie URL e token para ⚙ Configurações → Processamento na interface local.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
