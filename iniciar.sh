#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
python_epi="${EPI_PYTHON:-$PWD/.venv/bin/python}"
if [[ ! -x "$python_epi" ]]; then
  echo 'Crie o ambiente .venv e instale requirements.txt conforme COMO_RODAR.md.' >&2
  exit 1
fi
modo="${1:-demo}"
if [[ $# -gt 0 ]]; then shift; fi
case "$modo" in
  demo) exec "$python_epi" server.py --host 127.0.0.1 --source demo/corredor_armazem.mp4 "$@" ;;
  web) exec "$python_epi" server.py --host 127.0.0.1 "$@" ;;
  webcam) exec "$python_epi" detect.py "$@" ;;
  render) exec "$python_epi" render.py "$@" ;;
  kaggle) exec "$python_epi" integrations/kaggle/create_bundle.py "$@" ;;
  kaggle-publicar) exec "$python_epi" integrations/kaggle/publish.py "$@" ;;
  *) echo 'Uso: ./iniciar.sh [demo|web|webcam|render|kaggle|kaggle-publicar] [opções]' >&2; exit 2 ;;
esac
