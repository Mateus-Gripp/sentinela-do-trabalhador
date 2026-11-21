"""Recontagem histórica e avaliação nova com referências manuais por quadro.

Execute da raiz: python -m evaluation.evaluate --help.
O comando historical usa apenas a biblioteca padrão e não executa inferência.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import statistics
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EQUIPMENT = ("vest", "helmet", "gloves")
DEFAULT_CONFIG = ROOT / "config.json"


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fraction(numerator, denominator):
    return numerator / denominator if denominator else None


def matrix():
    # Positivo = EPI ausente, como na apresentação acadêmica.
    return {"TP": 0, "FP": 0, "FN": 0, "TN": 0,
            "abstained": 0, "unlabeled": 0}


def add_prediction(counts, truth, prediction):
    if truth is None:
        counts["unlabeled"] += 1
    elif prediction is None:
        counts["abstained"] += 1
    else:
        key = ("TP" if prediction is False else "FN") if truth is False else (
            "FP" if prediction is False else "TN")
        counts[key] += 1


def metrics(counts):
    tp, fp, fn, tn = (counts[key] for key in ("TP", "FP", "FN", "TN"))
    return {**counts, "precision_absence": fraction(tp, tp + fp),
            "recall_absence_classified": fraction(tp, tp + fn),
            "f1_absence_classified": fraction(2 * tp, 2 * tp + fp + fn),
            "accuracy_classified": fraction(tp + tn, tp + fp + fn + tn)}


def historical_summary(data):
    """Reconta as linhas preservadas; não reapresenta a coleta como experimento novo."""
    configurations = []
    automatic = {key: matrix() for key in ("vest", "helmet")}
    sample_frames = 0
    people = 0
    for video_name, video in data["videos"].items():
        sample_frames += video["frames_analyzed"]
        for size, run in video["sizes"].items():
            truths = {name: item["truth"] for name, item in run["summary"]["people"].items()}
            matrices = {stage: {key: matrix() for key in ("vest", "helmet")}
                        for stage in ("raw", "stable")}
            extra_frames = set()
            false_alert_frames = set()
            pairs = 0
            for row in run["rows"]:
                truth = truths.get(row["person"])
                if truth is None:
                    extra_frames.add(row["frame"])
                    if row["vest_stable"] is False or row["helmet_stable"] is False:
                        false_alert_frames.add(row["frame"])
                    continue
                pairs += 1
                for stage in matrices:
                    for equipment in ("vest", "helmet"):
                        add_prediction(matrices[stage][equipment], truth[equipment],
                                       row[f"{equipment}_{stage}"])
            selected = int(size) == video["auto_imgsz"]
            if selected:
                people += len(truths)
                for equipment in automatic:
                    for key, count in matrices["stable"][equipment].items():
                        automatic[equipment][key] += count
            configurations.append({
                "video": video_name, "imgsz": int(size), "automatic": selected,
                "analyzed_frames": video["frames_analyzed"], "matched_person_frames": pairs,
                "frames_with_extra_detections": len(extra_frames),
                "frames_with_false_alert_on_extras": len(false_alert_frames),
                "conditional_on_assigned_person": {
                    stage: {key: metrics(value) for key, value in counts.items()}
                    for stage, counts in matrices.items()},
            })
    return {
        "kind": "historical_recount", "positive_class": "equipment_absent",
        "sample": {"videos": len(data["videos"]), "people": people,
                   "analyzed_frames": sample_frames},
        "automatic_selection_conditional": {key: metrics(value)
                                            for key, value in automatic.items()},
        "configurations": configurations,
        "limitations": [
            "Registros históricos anteriores às correções; não houve nova inferência.",
            "Duas maiores caixas associadas da esquerda para a direita no protocolo original; "
            "não havia caixas humanas independentes para validar a associação.",
            "Matrizes condicionadas às pessoas atribuídas; extras contabilizados separadamente.",
            "Quatro pessoas em dois clipes (~27 s); quadros correlacionados, não amostras independentes.",
            "Nenhuma referência sem capacete e somente uma pessoa sem colete.",
            "Vídeos do Pexels (nº 10817415 e 8965526), ver docs/academico/procedencia-videos.md; "
            "a separação dos vídeos de ajuste ainda precisa de confirmação documental.",
            "Índices frame históricos enumeram amostras; o relatório declara passo de dois quadros originais.",
        ],
    }


def validate_annotations(document):
    """Caixas nos pixels do vídeo original; todos os indivíduos do quadro devem estar anotados."""
    if (not isinstance(document, dict) or document.get("schema_version") != 1
            or not isinstance(document.get("frames"), list)):
        raise ValueError("Anotações exigem schema_version=1 e uma lista frames.")
    frames = {}
    for item in document["frames"]:
        if not isinstance(item, dict):
            raise ValueError("Cada quadro deve ser um objeto com frame e people.")
        index = item.get("frame")
        if type(index) is not int or index < 0 or index in frames:
            raise ValueError("frame deve ser inteiro não negativo e não pode se repetir.")
        if not isinstance(item.get("people"), list):
            raise ValueError("Cada quadro exige a lista people, inclusive vazia.")
        identities = set()
        for person in item["people"]:
            if not isinstance(person, dict):
                raise ValueError("Cada pessoa deve ser um objeto com id, box e estados de EPI.")
            identity = person.get("id")
            if not isinstance(identity, str) or not identity or identity in identities:
                raise ValueError("id deve ser texto não vazio e único dentro do quadro.")
            identities.add(identity)
            box = person.get("box")
            if (not isinstance(box, list) or len(box) != 4
                    or any(type(x) not in (int, float) or not math.isfinite(x) for x in box)
                    or box[0] < 0 or box[1] < 0 or box[2] <= box[0] or box[3] <= box[1]):
                raise ValueError("box deve ser [x1,y1,x2,y2], finita, positiva e não degenerada.")
            if "vest" not in person or "helmet" not in person:
                raise ValueError("Anote vest e helmet explicitamente com true, false ou null.")
            for equipment in EQUIPMENT:
                if person.get(equipment) is not None and type(person[equipment]) is not bool:
                    raise ValueError(f"{equipment} deve ser true, false ou null.")
        frames[index] = item["people"]
    if not frames:
        raise ValueError("Anote ao menos um quadro.")
    return frames


def box_iou(a, b):
    intersection = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(
        0, min(a[3], b[3]) - max(a[1], b[1]))
    area = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1])
    return fraction(intersection, area - intersection) or 0.0


def match_boxes(truths, predictions, threshold):
    """Associação gulosa por IoU decrescente, um-a-um; não usa rótulo de EPI nem ordem lateral."""
    candidates = sorted((-box_iou(truth["box"], prediction["box"]), ti, pi)
                        for ti, truth in enumerate(truths)
                        for pi, prediction in enumerate(predictions))
    matches = []
    used_truth = set()
    used_prediction = set()
    for negative_iou, ti, pi in candidates:
        if -negative_iou < threshold:
            break
        if ti not in used_truth and pi not in used_prediction:
            matches.append((ti, pi))
            used_truth.add(ti)
            used_prediction.add(pi)
    return (matches, sorted(set(range(len(truths))) - used_truth),
            sorted(set(range(len(predictions))) - used_prediction))


class Accumulator:
    """Separa localização, classificação condicionada e detecção de ausência ponta a ponta."""

    def __init__(self):
        self.detection = {key: 0 for key in ("frames", "matched", "missed", "extras",
                                           "frames_with_extras", "frames_all_truth_found")}
        self.matrices = {key: matrix() for key in EQUIPMENT}
        self.absence = {key: defaultdict(int) for key in EQUIPMENT}

    def add_frame(self, truths, predictions, threshold):
        matches, missed, extras = match_boxes(truths, predictions, threshold)
        self.detection["frames"] += 1
        self.detection["matched"] += len(matches)
        self.detection["missed"] += len(missed)
        self.detection["extras"] += len(extras)
        self.detection["frames_with_extras"] += bool(extras)
        self.detection["frames_all_truth_found"] += not missed
        matched = dict(matches)
        for equipment in EQUIPMENT:
            for ti, truth in enumerate(truths):
                label = truth.get(equipment)
                prediction = predictions[matched[ti]].get(equipment) if ti in matched else None
                if ti in matched:
                    add_prediction(self.matrices[equipment], label, prediction)
                if label is False:
                    self.absence[equipment]["reference_absent"] += 1
                    if prediction is False:
                        self.absence[equipment]["TP"] += 1
                    elif ti not in matched:
                        self.absence[equipment]["absent_person_missed"] += 1
                    elif prediction is None:
                        self.absence[equipment]["absent_equipment_unassessed"] += 1
                elif label is True and prediction is False:
                    self.absence[equipment]["FP_on_people"] += 1
                elif label is None and prediction is False:
                    self.absence[equipment]["unscored_alerts"] += 1
            self.absence[equipment]["FP_on_extras"] += sum(
                predictions[pi].get(equipment) is False for pi in extras)

    def result(self):
        detection = self.detection
        end_to_end = {}
        for equipment, counts in self.absence.items():
            tp = counts["TP"]
            fp = counts["FP_on_people"] + counts["FP_on_extras"]
            fn = counts["reference_absent"] - tp
            end_to_end[equipment] = {
                **counts, "TP": tp, "FP": fp, "FN": fn,
                "precision_absence": fraction(tp, tp + fp),
                "recall_absence": fraction(tp, tp + fn),
                "f1_absence": fraction(2 * tp, 2 * tp + fp + fn)}
        return {
            "detection": {**detection,
                          "precision": fraction(detection["matched"],
                                                detection["matched"] + detection["extras"]),
                          "recall": fraction(detection["matched"],
                                             detection["matched"] + detection["missed"])},
            "conditional_on_matched_person": {key: metrics(value)
                                              for key, value in self.matrices.items()},
            "end_to_end_absence": end_to_end,
        }


def environment_metadata():
    packages = {}
    for name in ("ultralytics", "opencv-python", "numpy", "torch"):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    project = ROOT.parent
    sources = ("core/detector.py", "core/tracker.py", "config.py", "evaluation/evaluate.py")
    return {"python": platform.python_version(), "platform": platform.platform(),
            "packages": packages, "source_sha256": {name: sha256(project / name)
                                                     for name in sources}}


def detection_snapshots(detections, scale_x, scale_y):
    """Reescala as predições para comparar com caixas humanas no vídeo original."""
    return [{"box": [d.box[0] * scale_x, d.box[1] * scale_y,
                     d.box[2] * scale_x, d.box[3] * scale_y],
             "vest": d.has_vest, "helmet": d.has_helmet, "gloves": d.has_gloves}
            for d in detections]


def evaluate_video(video_path, annotation_path, model_path, config_path, imgsz, max_dim,
                   iou_threshold):
    import cv2

    import config
    from core.detector import HELMET_HUES, VEST_HSV, SentinelaDetector
    from core.tracker import Tracker

    # O arquivo versionado é completo para as chaves que afetam este pipeline.
    # Ajustes locais de câmera/rede nunca são serializados no resultado.
    settings = read_json(config_path)
    expected = set(read_json(DEFAULT_CONFIG))
    if not isinstance(settings, dict) or set(settings) != expected:
        raise ValueError("A configuração deve conter exatamente as chaves de evaluation/config.json.")
    if (type(settings["STABILIZE_WINDOW"]) is not int or settings["STABILIZE_WINDOW"] < 1
            or not 0 <= settings["STABILIZE_RATIO"] < 1):
        raise ValueError("Janela temporal deve ser positiva; razão deve estar em [0,1).")
    for key, value in settings.items():
        setattr(config, key, value)
    document = read_json(annotation_path)
    annotations = validate_annotations(document)
    video_hash = sha256(video_path)
    if document.get("video_sha256") and document["video_sha256"] != video_hash:
        raise ValueError("O SHA256 do vídeo não corresponde às anotações.")
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise ValueError("Não foi possível abrir o vídeo.")
    try:
        fps = capture.get(cv2.CAP_PROP_FPS)
        if not math.isfinite(fps) or fps <= 0:
            raise ValueError("O vídeo precisa informar FPS positivo para a linha temporal.")
        detector = SentinelaDetector(model_path=str(model_path), imgsz=imgsz, device="cpu")
        tracker = Tracker()
        accumulators = {stage: Accumulator() for stage in ("raw", "stable")}
        rows = []
        timings = []
        index = 0
        last = max(annotations)
        while index <= last:
            ok, image = capture.read()
            if not ok:
                raise ValueError(f"Vídeo terminou antes do quadro anotado {last}.")
            if index not in annotations:
                index += 1
                continue
            truths = annotations[index]
            height, width = image.shape[:2]
            if any(person["box"][2] > width or person["box"][3] > height for person in truths):
                raise ValueError(f"Caixa fora dos limites do vídeo no quadro {index}.")
            scale = min(1.0, max_dim / max(height, width))
            if scale < 1:
                image = cv2.resize(image, (round(width * scale), round(height * scale)),
                                   interpolation=cv2.INTER_AREA)
            start = time.perf_counter()
            detections = detector.detect(image)
            timings.append((time.perf_counter() - start) * 1000)

            sx, sy = width / image.shape[1], height / image.shape[0]
            raw = detection_snapshots(detections, sx, sy)
            tracker.update(detections, timestamp=index / fps)
            stable = detection_snapshots(detections, sx, sy)
            for stage, predictions in (("raw", raw), ("stable", stable)):
                accumulators[stage].add_frame(truths, predictions, iou_threshold)
            rows.append({"frame": index, "raw": raw, "stable": stable})
            index += 1
        return {
            "kind": "annotated_video_evaluation", "created_utc": datetime.now(timezone.utc).isoformat(),
            "positive_class": "equipment_absent", "matching": "greedy_descending_iou",
            "iou_threshold": iou_threshold, "device": "cpu", "imgsz": imgsz,
            "process_max_dim": max_dim, "video_fps": fps,
            "inputs": {"video": {"file": Path(video_path).name, "sha256": video_hash},
                       "annotations": {"file": Path(annotation_path).name,
                                       "sha256": sha256(annotation_path)},
                       "model": {"file": Path(model_path).name, "sha256": sha256(model_path)},
                       "config": {"file": Path(config_path).name, "sha256": sha256(config_path)}},
            "config": settings, "appearance_rules": {"vest_hsv": VEST_HSV,
                                                      "helmet_hues": HELMET_HUES},
            "environment": environment_metadata(),
            "inference_ms_median": statistics.median(timings),
            "timing_note": "Inclui primeira inferência; mediana deste conjunto, sem benchmark de GPU.",
            "results": {stage: accumulator.result() for stage, accumulator in accumulators.items()},
            "rows": rows,
            "limitations": [
                "Referência deve conter todas as pessoas dos quadros escolhidos; caixas não atribuídas são extras.",
                "Rótulo humano null é desconhecido, não ausência. Predição null é abstenção.",
                "Matriz condicionada exclui pessoas perdidas e abstenções; contagens são publicadas separadamente.",
                "Recall ponta a ponta inclui pessoas perdidas e abstenções como ausências não sinalizadas.",
                "Precisão ponta a ponta inclui alertas em extras; alertas em referência null ficam sem pontuação.",
                "Votação usa apenas quadros anotados; espaçamento da amostra altera seu significado temporal.",
                "Quadros correlacionados não equivalem a pessoas ou cenas independentes.",
                "Não avalia zonas, duração de violações nem latência do painel.",
            ],
        }
    finally:
        capture.release()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    historical = commands.add_parser("historical", help="Recontar registros antigos sem inferência")
    historical.add_argument("--input", type=Path, default=ROOT / "results/historical/avaliacao.json")
    historical.add_argument("--output", type=Path)
    video = commands.add_parser("video", help="Avaliar um vídeo com caixas e EPI anotados manualmente")
    video.add_argument("--video", type=Path, required=True)
    video.add_argument("--annotations", type=Path, required=True)
    video.add_argument("--model", type=Path, required=True, help="Pesos locais existentes; não baixa modelos")
    video.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    video.add_argument("--imgsz", type=int, default=768)
    video.add_argument("--max-dim", type=int, default=1280)
    video.add_argument("--iou", type=float, default=0.5)
    video.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "historical":
            inputs = [args.input]
        else:
            inputs = [args.video, args.annotations, args.model, args.config]
            if not 0 < args.iou <= 1 or args.imgsz <= 0 or args.max_dim <= 0:
                raise ValueError("IoU deve estar em (0,1]; dimensões devem ser positivas.")
        for path in inputs:
            if not path.is_file():
                raise ValueError(f"Arquivo local não encontrado: {path}")
        if args.output and args.output.resolve() in [path.resolve() for path in inputs]:
            raise ValueError("O resultado não pode sobrescrever uma entrada.")
        if args.command == "historical":
            result = historical_summary(read_json(args.input))
            result["input_sha256"] = sha256(args.input)
        else:
            result = evaluate_video(args.video, args.annotations, args.model, args.config,
                                    args.imgsz, args.max_dim, args.iou)
        encoded = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded, encoding="utf-8")
        else:
            print(encoded, end="")
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Avaliação não concluída: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
