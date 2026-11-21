"""Modelo e verificação de anotações humanas para `evaluation.evaluate video`.

Uso, na raiz do projeto:
  python3 -m evaluation.annotation modelo --video V.mp4 --passo 15 \\
      --saida ref.json --quadros pasta-dos-quadros
  python3 -m evaluation.annotation verificar --anotacoes ref.json --video V.mp4

O modelo não sugere caixas nem estados de EPI: tudo é preenchido por uma pessoa.
Cada quadro começa com "people": null, que o avaliador rejeita, para que um quadro
esquecido nunca seja lido como "quadro sem pessoas".
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from evaluation.evaluate import EQUIPMENT, sha256, validate_annotations

PROTOCOL = {
    "box": "[x1, y1, x2, y2] em pixels do vídeo ORIGINAL (não da imagem reduzida)",
    "people": "todas as pessoas visíveis do quadro; [] somente se não houver nenhuma",
    "vest_helmet": "true = usa; false = não usa; null = não dá para ver",
    "gloves": "opcional; true, false ou null",
    "id": "texto que identifica a mesma pessoa nos quadros, por exemplo pessoa-a",
    "importante": "não copie caixas ou rótulos da saída do Sentinela; anote pelo vídeo",
}


def video_info(path):
    import cv2

    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        raise ValueError("Não foi possível abrir o vídeo.")
    try:
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = float(capture.get(cv2.CAP_PROP_FPS))
        count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    finally:
        capture.release()
    if width <= 0 or height <= 0:
        raise ValueError("O vídeo não informa as dimensões.")
    return {"width": width, "height": height, "fps": fps, "frame_count": count}


def make_template(video, output, frames_dir, step, start=0, count=None):
    """Grava o JSON-modelo e uma imagem PNG por quadro selecionado."""
    import cv2

    if step < 1 or start < 0 or (count is not None and count < 1):
        raise ValueError("passo deve ser >= 1, início >= 0 e quantidade >= 1.")
    if output.exists():
        raise ValueError(f"{output} já existe; o modelo não sobrescreve anotações.")
    info = video_info(video)
    frames_dir.mkdir(parents=True, exist_ok=True)
    capture = cv2.VideoCapture(str(video))
    selected = []
    try:
        index = 0
        while count is None or len(selected) < count:
            ok, image = capture.read()
            if not ok:
                break
            if index >= start and (index - start) % step == 0:
                name = f"quadro_{index:06d}.png"
                if not cv2.imwrite(str(frames_dir / name), image):
                    raise ValueError(f"Não foi possível gravar {frames_dir / name}.")
                selected.append({"frame": index, "image": name, "people": None})
            index += 1
    finally:
        capture.release()
    if not selected:
        raise ValueError("Nenhum quadro selecionado; confira início e passo.")
    document = {
        "schema_version": 1,
        "video_sha256": sha256(video),
        "video": {"file_name": Path(video).name, **info},
        "annotation_meta": {
            "annotator": None, "date": None, "video_source_url": None,
            "video_license": None, "used_for_tuning": None, "notes": None,
        },
        "protocol": PROTOCOL,
        "example_person": {"id": "pessoa-a", "box": [100, 80, 220, 400],
                           "vest": True, "helmet": False, "gloves": None},
        "frames": selected,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return document


def check(annotation_path, video=None):
    """Devolve um resumo; ValueError descreve o primeiro problema encontrado."""
    document = json.loads(Path(annotation_path).read_text(encoding="utf-8"))
    frames = document.get("frames") if isinstance(document, dict) else None
    if isinstance(frames, list):
        pending = [item.get("frame") for item in frames
                   if isinstance(item, dict) and item.get("people") is None]
        if pending:
            preview = ", ".join(str(frame) for frame in pending[:10])
            more = "" if len(pending) <= 10 else f" e mais {len(pending) - 10}"
            raise ValueError(f"{len(pending)} quadro(s) ainda sem anotação: {preview}{more}.")
    annotations = validate_annotations(document)
    if video is not None:
        expected = document.get("video_sha256")
        if expected and expected != sha256(video):
            raise ValueError("O SHA256 do vídeo não corresponde às anotações.")
        info = video_info(video)
        for frame, people in annotations.items():
            if info["frame_count"] > 0 and frame >= info["frame_count"]:
                raise ValueError(f"Quadro {frame} não existe no vídeo.")
            for person in people:
                if person["box"][2] > info["width"] or person["box"][3] > info["height"]:
                    raise ValueError(f"Caixa fora do vídeo no quadro {frame} ({person['id']}).")
    summary = {"frames": len(annotations),
               "people_boxes": sum(len(people) for people in annotations.values()),
               "identities": len({p["id"] for people in annotations.values() for p in people})}
    for equipment in EQUIPMENT:
        values = [p.get(equipment) for people in annotations.values() for p in people]
        summary[equipment] = {"present": values.count(True), "absent": values.count(False),
                              "not_observable": sum(v is None for v in values)}
    warnings = []
    if summary["helmet"]["absent"] == 0:
        warnings.append("Nenhuma pessoa sem capacete: a ausência de capacete continuará sem medida.")
    if summary["vest"]["absent"] == 0:
        warnings.append("Nenhuma pessoa sem colete: a ausência de colete continuará sem medida.")
    meta = document.get("annotation_meta") or {}
    missing = [key for key in ("annotator", "video_source_url", "video_license", "used_for_tuning")
               if meta.get(key) in (None, "")]
    if missing:
        warnings.append("Preencha annotation_meta: " + ", ".join(missing) + ".")
    summary["warnings"] = warnings
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    template = commands.add_parser("modelo", help="Criar JSON-modelo e imagens dos quadros")
    template.add_argument("--video", type=Path, required=True)
    template.add_argument("--saida", type=Path, required=True)
    template.add_argument("--quadros", type=Path, required=True, help="Pasta para os PNG")
    template.add_argument("--passo", type=int, default=15, help="Um quadro a cada N")
    template.add_argument("--inicio", type=int, default=0)
    template.add_argument("--quantidade", type=int)
    verify = commands.add_parser("verificar", help="Conferir um arquivo de anotações")
    verify.add_argument("--anotacoes", type=Path, required=True)
    verify.add_argument("--video", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "modelo":
            if not args.video.is_file():
                raise ValueError(f"Vídeo não encontrado: {args.video}")
            document = make_template(args.video, args.saida, args.quadros, args.passo,
                                     args.inicio, args.quantidade)
            print(f"{len(document['frames'])} quadros em {args.quadros}; anote em {args.saida}.")
        else:
            summary = check(args.anotacoes, args.video)
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Anotação não aprovada: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
