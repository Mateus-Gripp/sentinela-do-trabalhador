#!/usr/bin/env python3
"""Serviço de inferência do notebook Kaggle; a interface e o tracker ficam locais."""
from __future__ import annotations

import argparse
import base64
import binascii
import hmac
import math
import os
import sys
import threading
import time
from dataclasses import asdict
from pathlib import Path

import cv2
import numpy as np
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

# Também permite executar `python integrations/kaggle/service.py` no bundle.
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import config  # noqa: E402

PROBABILITY_KEYS = {
    "CONF_THRESH", "KEYPOINT_MIN_CONF", "VEST_THRESH", "HELMET_THRESH",
    "GLOVE_THRESH", "GLOVE_BARE_SKIN_THRESH", "GLOVE_KEYPOINT_CONF",
}
ALGORITHM_KEYS = PROBABILITY_KEYS | {
    "MAX_ASPECT", "MIN_KEYPOINTS", "GLOVE_HSV", "GLOVE_MIN_RADIUS", "REQUIRE_GLOVES",
}


def validate_settings(settings):
    """Aceita apenas limites do detector; nenhum caminho, modelo ou comando remoto."""
    if not isinstance(settings, dict) or set(settings) - ALGORITHM_KEYS:
        raise ValueError("Configurações de análise inválidas.")
    for key, value in settings.items():
        if key in PROBABILITY_KEYS:
            valid = (type(value) in (int, float) and math.isfinite(value)
                     and 0 < value <= 1)
        elif key == "MAX_ASPECT":
            valid = type(value) in (int, float) and math.isfinite(value) and 1 <= value <= 10
        elif key == "MIN_KEYPOINTS":
            valid = type(value) is int and 1 <= value <= 17
        elif key == "GLOVE_MIN_RADIUS":
            valid = type(value) is int and 1 <= value <= 128
        elif key == "REQUIRE_GLOVES":
            valid = type(value) is bool
        else:
            valid = _valid_hsv(value)
        if not valid:
            raise ValueError(f"Valor inválido para {key}.")
    return settings


def _valid_hsv(ranges):
    if not isinstance(ranges, list) or not 1 <= len(ranges) <= 16:
        return False
    for pair in ranges:
        if (not isinstance(pair, list) or len(pair) != 2
                or any(not isinstance(bound, list) or len(bound) != 3 for bound in pair)):
            return False
        for low, high, maximum in zip(*pair, (179, 255, 255), strict=True):
            if type(low) is not int or type(high) is not int or not 0 <= low <= high <= maximum:
                return False
    return True


def _jpeg_size(data):
    """Lê o tamanho do JPEG antes de alocar sua imagem descomprimida."""
    if not data.startswith(b"\xff\xd8"):
        raise ValueError("A imagem deve estar no formato JPEG.")
    offset = 2
    while offset < len(data):
        if data[offset] != 0xFF:
            break
        while offset < len(data) and data[offset] == 0xFF:
            offset += 1
        if offset >= len(data):
            break
        marker = data[offset]
        offset += 1
        if marker in {0xD8, 0xD9, 0xDA}:
            break
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:
            continue
        if offset + 2 > len(data):
            break
        length = int.from_bytes(data[offset:offset + 2], "big")
        if length < 2 or offset + length > len(data):
            break
        if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                      0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
            if length < 8:
                break
            height = int.from_bytes(data[offset + 3:offset + 5], "big")
            width = int.from_bytes(data[offset + 5:offset + 7], "big")
            return width, height
        offset += length
    raise ValueError("Arquivo JPEG inválido.")


def decode_image(encoded):
    if not isinstance(encoded, str) or not encoded:
        raise ValueError("Envie uma imagem JPEG em base64.")
    try:
        data = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError):
        raise ValueError("Imagem em base64 inválida.") from None
    width, height = _jpeg_size(data)
    if not (1 <= width <= 4096 and 1 <= height <= 4096 and width * height <= 12_000_000):
        raise ValueError("A imagem excede o limite de resolução permitido.")
    image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None or image.shape[:2] != (height, width):
        raise ValueError("Não foi possível decodificar a imagem JPEG.")
    return image


def create_app(detector, token):
    if not isinstance(token, str) or len(token) < 24 or any(char.isspace() for char in token):
        raise ValueError("EPI_REMOTE_TOKEN deve ter pelo menos 24 caracteres, sem espaços.")
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
    inference_lock = threading.Lock()

    @app.before_request
    def authenticate():
        authorization = request.headers.get("Authorization", "")
        expected = f"Bearer {token}"
        if not hmac.compare_digest(authorization.encode("utf-8"), expected.encode("utf-8")):
            return jsonify({"error": "Token de acesso inválido."}), 401
        return None

    @app.errorhandler(HTTPException)
    def http_error(error):
        message = "O pedido excede o limite de 8 MB." if error.code == 413 else "Pedido inválido."
        return jsonify({"error": message}), error.code

    @app.get("/health")
    def health():
        return jsonify({
            "status": "ok",
            "model": Path(config.MODEL_PATH).name,
            "imgsz": detector.imgsz,
            "device": str(getattr(detector, "device", "cuda:0")),
            "gpu": getattr(detector, "gpu_name", None),
        })

    @app.post("/detect")
    def detect():
        payload = request.get_json(silent=True)
        try:
            if not isinstance(payload, dict):
                raise ValueError("Envie um objeto JSON com a imagem.")
            size = payload.get("imgsz", detector.imgsz)
            if type(size) is not int or not 32 <= size <= 1920 or size % 32:
                raise ValueError("imgsz deve ser múltiplo de 32, entre 32 e 1920.")
            overrides = validate_settings(payload.get("settings", {}))
            frame = decode_image(payload.get("image"))
        except ValueError as error:
            return jsonify({"error": str(error)}), 400

        try:
            # O detector consulta config durante a análise; o lock isola cada cliente.
            with inference_lock:
                previous = {key: getattr(config, key) for key in overrides}
                try:
                    for key, value in overrides.items():
                        setattr(config, key, value)
                    # inference_ms mede só detect() no serviço. Não inclui
                    # decodificação, JSON, fila no lock, túnel ou internet; a
                    # duração total da requisição é medida no cliente e já
                    # contém este tempo, que não deve ser somado a ela.
                    started = time.perf_counter()
                    detections = detector.detect(frame, imgsz=size)
                    elapsed = (time.perf_counter() - started) * 1000
                    serialized = [asdict(detection) for detection in detections]
                finally:
                    for key, value in previous.items():
                        setattr(config, key, value)
            return jsonify({"detections": serialized, "inference_ms": round(elapsed, 2)})
        except Exception:
            app.logger.error("Falha durante a inferência remota. Verifique o modelo no notebook.")
            return jsonify({"error": "Falha ao executar a análise na GPU."}), 500

    return app


def main(argv=None):
    parser = argparse.ArgumentParser(description="Serviço de GPU do Sentinela do Trabalhador no Kaggle")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    token = os.getenv("EPI_REMOTE_TOKEN", "")
    if len(token) < 24 or any(char.isspace() for char in token):
        print("Configure EPI_REMOTE_TOKEN com pelo menos 24 caracteres, sem espaços.", file=sys.stderr)
        return 2
    import torch

    if not torch.cuda.is_available():
        print("GPU CUDA indisponível. Ative GPU T4 nas configurações do Kaggle.", file=sys.stderr)
        return 2
    from core.detector import SentinelaDetector

    cv2.setNumThreads(1)
    config.USE_OPENVINO = False
    detector = SentinelaDetector(device="cuda:0")
    detector.gpu_name = torch.cuda.get_device_name(0)
    # Só disponibiliza a saúde depois de carregar o backend CUDA e os pesos.
    detector.detect(np.zeros((640, 640, 3), dtype=np.uint8), imgsz=640)
    app = create_app(detector, token)
    app.run(host="127.0.0.1", port=args.port, debug=False, use_reloader=False, threaded=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
