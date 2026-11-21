"""Reexecuta o protocolo histórico com o código atual, nos mesmos dois vídeos.

Uso, na raiz do projeto:
  python3 -m evaluation.rerun --galpao /caminho/10817415-hd_1920_1080_30fps.mp4 \\
      --obra /caminho/8965526-uhd_2160_3840_25fps.mp4 \\
      --saida evaluation/results/current/reexecucao.json

Protocolo, como descrito na Seção 4 do relatório:
- um a cada dois quadros, maior lado reduzido a 1280 px;
- entradas de 768 e 1280 px, com a seleção automática do render.py registrada;
- as duas maiores caixas de cada quadro são atribuídas às pessoas de referência,
  da esquerda para a direita; as demais caixas são detecções extras;
- referências por pessoa lidas do registro histórico (constantes no clipe).

Não há caixas humanas independentes: o resultado mede concordância nos pares
atribuídos, com as mesmas limitações do histórico. Os vídeos são conferidos por
SHA256 para garantir que são os mesmos do registro.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from evaluation.evaluate import (
    DEFAULT_CONFIG,
    ROOT,
    environment_metadata,
    historical_summary,
    read_json,
    sha256,
)

HISTORICAL = ROOT / "results/historical/avaliacao.json"
# SHA256 dos originais (docs/academico/procedencia-videos.md).
EXPECTED_SHA256 = {
    "galpao": "ee865dadf018c2c38336ed7899a0e0b857b97e40a356f746d9bd5bc11123d5ab",
    "obra": "b9183548a9ec8bfddd2298bea144476aa14c29dc7e67c7ce009a2821d0567ef5",
}
SIZES = (768, 1280)
STEP = 2


def assign(detections):
    """Duas maiores caixas -> esquerda/direita pelo centro; o resto é extra."""
    order = sorted(range(len(detections)), reverse=True,
                   key=lambda i: (detections[i].box[2] - detections[i].box[0])
                   * (detections[i].box[3] - detections[i].box[1]))
    chosen = sorted(order[:2], key=lambda i: detections[i].box[0] + detections[i].box[2])
    names = {}
    if len(chosen) == 2:
        names = {chosen[0]: "esquerda", chosen[1]: "direita"}
    return names


def run_video(name, path, references, model_path):
    import cv2

    import config
    from core.detector import SentinelaDetector, pick_input_size
    from core.tracker import Tracker

    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        raise ValueError(f"Não foi possível abrir {path}.")
    try:
        fps = capture.get(cv2.CAP_PROP_FPS)
        total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        detector = SentinelaDetector(model_path=str(model_path), device="cpu")
        auto_size, person_ratio = pick_input_size(detector.model, capture, total, height)
        frames = []
        index = 0
        while True:
            ok, image = capture.read()
            if not ok:
                break
            if index % STEP == 0:
                scale = min(1.0, config.PROCESS_MAX_DIM / max(image.shape[:2]))
                if scale < 1:
                    image = cv2.resize(image, (round(image.shape[1] * scale),
                                               round(image.shape[0] * scale)),
                                       interpolation=cv2.INTER_AREA)
                frames.append((index, image))
            index += 1
    finally:
        capture.release()

    sizes = {}
    for size in SIZES:
        tracker = Tracker()
        rows, timings, counts = [], [], {}
        frames_with_2 = 0
        for sample, (original, image) in enumerate(frames):
            started = time.perf_counter()
            detections = detector.detect(image, imgsz=size)
            timings.append((time.perf_counter() - started) * 1000)
            raw = [(d.has_vest, d.has_helmet, d.vest_score, d.helmet_score) for d in detections]
            tracker.update(detections, timestamp=original / fps)
            names = assign(detections)
            frames_with_2 += len(names) == 2
            counts[len(detections)] = counts.get(len(detections), 0) + 1
            for i, det in enumerate(detections):
                rows.append({
                    "frame": sample, "original_frame": original, "person": names.get(i),
                    "box": [int(v) for v in det.box], "track": det.track_id,
                    "vest_score": raw[i][2], "helmet_score": raw[i][3],
                    "vest_raw": raw[i][0], "helmet_raw": raw[i][1],
                    "vest_stable": det.has_vest, "helmet_stable": det.has_helmet,
                })
        people = {}
        for person, truth in references.items():
            mine = [row for row in rows if row["person"] == person]

            def accuracy(key, equipment, items=mine, truth=truth):
                judged = [row for row in items if row[key] is not None]
                return (sum(row[key] == truth[equipment] for row in judged) / len(judged)
                        if judged else None)

            people[person] = {
                "n": len(mine), "truth": truth,
                "vest_raw_acc": accuracy("vest_raw", "vest"),
                "vest_stable_acc": accuracy("vest_stable", "vest"),
                "helmet_raw_acc": accuracy("helmet_raw", "helmet"),
                "helmet_stable_acc": accuracy("helmet_stable", "helmet"),
                "vest_abstained_stable": sum(row["vest_stable"] is None for row in mine),
                "helmet_abstained_stable": sum(row["helmet_stable"] is None for row in mine),
                "vest_score_min": min((r["vest_score"] for r in mine if r["vest_score"] is not None), default=None),
                "vest_score_max": max((r["vest_score"] for r in mine if r["vest_score"] is not None), default=None),
                "vest_score_median": statistics.median([r["vest_score"] for r in mine if r["vest_score"] is not None] or [0]),
                "helmet_score_min": min((r["helmet_score"] for r in mine if r["helmet_score"] is not None), default=None),
                "helmet_score_median": statistics.median([r["helmet_score"] for r in mine if r["helmet_score"] is not None] or [0]),
            }
        sizes[str(size)] = {
            "summary": {"ms_median": statistics.median(timings), "frames_with_2": frames_with_2,
                        "detections": sum(k * v for k, v in counts.items()),
                        "unassigned": sum(1 for row in rows if row["person"] is None),
                        "people": people, "count_hist": {str(k): v for k, v in sorted(counts.items())}},
            "rows": rows,
        }
    return {"original": [width, height], "processed": list(frames[0][1].shape[1::-1]),
            "fps": fps, "frames_total": total, "frames_analyzed": len(frames),
            "auto_imgsz": auto_size, "person_height_ratio": person_ratio, "sizes": sizes}


def compare(current, historical):
    """Diferenças por par atribuído entre a reexecução e o histórico."""
    out = {}
    for video, data in current["videos"].items():
        for size, run in data["sizes"].items():
            old = {(r["frame"], r["person"]): r for r in historical["videos"][video]["sizes"][size]["rows"]
                   if r["person"]}
            changed = {"vest_stable": 0, "helmet_stable": 0, "vest_raw": 0, "helmet_raw": 0}
            deltas, paired = [], 0
            for row in run["rows"]:
                if not row["person"] or (row["frame"], row["person"]) not in old:
                    continue
                paired += 1
                previous = old[(row["frame"], row["person"])]
                for key in changed:
                    changed[key] += row[key] != previous[key]
                if row["vest_score"] is not None and previous["vest_score"] is not None:
                    deltas.append(abs(row["vest_score"] - previous["vest_score"]))
            out[f"{video}/{size}"] = {"paired_with_historical": paired, "verdicts_changed": changed,
                                      "vest_score_abs_diff_max": max(deltas) if deltas else None,
                                      "vest_score_abs_diff_median": statistics.median(deltas) if deltas else None}
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--galpao", type=Path, required=True)
    parser.add_argument("--obra", type=Path, required=True)
    parser.add_argument("--model", type=Path, default=ROOT.parent / "yolov8n-pose.pt")
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        import config

        if args.saida.exists():
            raise ValueError(f"{args.saida} já existe; resultados não são sobrescritos.")
        if not args.model.is_file():
            raise ValueError(f"Pesos locais não encontrados: {args.model}")
        videos = {"galpao": args.galpao, "obra": args.obra}
        for name, path in videos.items():
            if not path.is_file():
                raise ValueError(f"Vídeo não encontrado: {path}")
            if sha256(path) != EXPECTED_SHA256[name]:
                raise ValueError(f"{path} não é o vídeo {name} do registro histórico (SHA256).")
        settings = read_json(DEFAULT_CONFIG)
        for key, value in settings.items():
            setattr(config, key, value)
        historical = read_json(HISTORICAL)
        data = {"thresholds": {"VEST_THRESH": config.VEST_THRESH,
                               "HELMET_THRESH": config.HELMET_THRESH},
                "videos": {}}
        for name, path in videos.items():
            references = {person: item["truth"] for person, item in
                          historical["videos"][name]["sizes"]["768"]["summary"]["people"].items()}
            print(f"Processando {name}...", file=sys.stderr)
            data["videos"][name] = run_video(name, path, references, args.model)
        result = {
            "kind": "historical_protocol_rerun_current_code",
            "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "protocol": "um a cada 2 quadros; maior lado 1280; duas maiores caixas -> esquerda/direita; "
                        "referências constantes do registro histórico",
            "inputs": {name: {"file": path.name, "sha256": EXPECTED_SHA256[name]}
                       for name, path in videos.items()} | {
                "model": {"file": args.model.name, "sha256": sha256(args.model)},
                "config": {"file": DEFAULT_CONFIG.name, "sha256": sha256(DEFAULT_CONFIG)},
                "historical_reference": {"file": HISTORICAL.name, "sha256": sha256(HISTORICAL)}},
            "config": settings,
            "environment": environment_metadata(),
            "recount": historical_summary(data),
            "comparison_with_historical": compare(data, historical),
            "data": data,
            "limitations": [
                "Mesmo protocolo histórico: atribuição pelas duas maiores caixas, sem caixas humanas.",
                "Referências constantes por clipe, lidas do registro histórico; nenhuma pessoa sem capacete.",
                "Quatro pessoas em dois clipes; quadros correlacionados.",
                "Mede colete e capacete por quadro; não avalia zonas, duração nem o painel em tempo real.",
                "Tempos em CPU desta máquina e execução; não comparáveis a medições de outra condição.",
            ],
        }
        args.saida.parent.mkdir(parents=True, exist_ok=True)
        args.saida.write_text(json.dumps(result, ensure_ascii=False, indent=1, allow_nan=False) + "\n",
                              encoding="utf-8")
        print(f"Resultado gravado em {args.saida}.", file=sys.stderr)
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print(f"Reexecução não concluída: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
