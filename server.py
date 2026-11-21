#!/usr/bin/env python3
"""
Interface web: transmite o video anotado e expoe as estatisticas por HTTP.

Uso:

    python server.py
    python server.py --source 0
    python server.py --source rtsp://usuario:senha@192.168.0.50:554/stream1
    python server.py --port 8080

Depois abra http://localhost:5000

No modo tempo real, a captura acompanha o relogio do video e o fluxo optico
acompanha os pontos entre analises. O modo quadro a quadro prioriza a analise
de cada imagem, podendo reproduzir mais devagar na CPU.

Cada camera roda em tres threads: captura, deteccao e codificacao. A
separacao existe porque as tres tem ritmos muito diferentes. A camera
entrega 30 quadros por segundo, a deteccao processa entre 2 e 6, e o
navegador consome cerca de 12. Num unico laco, a etapa mais lenta
ditaria o ritmo de todas e o video ficaria travado.

O modelo e uma instancia unica compartilhada, protegida por lock: a
inferencia nao e reentrante e carregar um modelo por camera gastaria
memoria sem ganho.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import threading
import time
from collections import deque
from contextlib import suppress
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import cv2
from flask import Flask, Response, jsonify, render_template, request, send_file

import config
from core.capture import VideoCapture
from core.detector import SentinelaDetector
from core.overlay import draw_detections, draw_header, draw_live_badge, draw_sidebar, make_canvas
from core.playback import AnalysisResult, MotionFrame, MotionPreview, VideoFrame, motion_gray
from core.remote import RemoteDetector
from core.tracker import Tracker, summarize
from core.zones import draw_zones, load_zones, next_color, save_zones

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024 * 1024  # 1 GiB
_uploads = tempfile.TemporaryDirectory(prefix="sentinela-do-trabalhador-")

_detector: SentinelaDetector | RemoteDetector | None = None
_local_detector: SentinelaDetector | None = None
_backend_change_lock = threading.Lock()
_settings_lock = threading.Lock()
_backend_revision = 0
_backend_info: dict = {}
_detector_lock = threading.Lock()   # serializa a inferencia
_model_ready = threading.Event()
_pipelines: list[Pipeline] = []
_zones: list = []
_running = True
MOTION_REFRESH = 0.25  # s entre trocas do resultado desenhado; contadores não esperam


class Pipeline:
    """Uma camera: captura, detecta e codifica em threads separadas."""

    def __init__(self, source, cam_id: int = 0, name: str | None = None):
        self._frame_consumed = threading.Event()
        self._frame_consumed.set()
        self._result = None
        self._packet = None
        self._claimed = None      # último quadro entregue a uma thread de análise
        self._applied = (-1, -1)  # (geração, sequência) do último resultado aplicado
        self._det_times: list[float] = []
        self._history = deque(maxlen=90)
        self._sequence = 0
        self._video_time = 0.0
        self.playback_mode = "realtime"
        self._generation = 0
        self.source = source
        self.cam_id = cam_id
        self.name = name or f"CAM {cam_id + 1:02d}"

        self._lock = threading.Lock()
        self._tracker = Tracker()
        self._capture: VideoCapture | None = None

        self._frame = None
        self._detections: list = []
        self._jpeg: bytes | None = None
        self._counts = summarize([])
        self._det_fps = 0.0
        self._stream_fps = 0.0
        self._error: str | None = None
        self._status = "iniciando"
        self._threads: list[threading.Thread] = []

    # ── ciclo de vida ─────────────────────────────────────────────────────────
    def start(self):
        for target in (self._capture_loop, self._encode_loop):
            self._threads.append(threading.Thread(target=target, daemon=True))
        # Workers extras só atuam com detector remoto, escondendo a latência da rede.
        for worker in range(max(1, min(8, int(config.REMOTE_PARALLEL)))):
            self._threads.append(threading.Thread(target=self._detect_loop,
                                                  args=(worker,), daemon=True))
        for thread in self._threads:
            thread.start()

    def join(self):
        """Aguarda captura e inferência terminarem antes de encerrar OpenCV/PyTorch."""
        self._frame_consumed.set()
        for thread in self._threads:
            thread.join()

    def change_source(self, source, name):
        """A captura troca a fonte na própria thread, sem liberar câmera em uso."""
        with self._lock:
            self.source = source
            self.name = name
            self._generation += 1
            self._tracker = Tracker()
            self._frame = self._jpeg = None
            self._result = None
            self._packet = None
            self._history.clear()
            self._sequence = 0
            self._video_time = 0.0
            self._frame_consumed.set()
            self._detections = []
            self._counts = summarize([])
            self._det_fps = self._stream_fps = 0.0
            self._error = None
            self._status = "iniciando"

    def stats(self) -> dict:
        with self._lock:
            total = self._counts["total"]
            return {
                "camera": self.name,
                "cam_id": self.cam_id,
                **self._counts,
                "compliance": int(self._counts["ok"] / total * 100) if total else 100,
                "require_gloves": config.REQUIRE_GLOVES,
                "playback_mode": self.playback_mode,
                "inference_provider": config.INFERENCE_PROVIDER,
                "video_time": round(self._video_time, 2),
                "analysis_age": (round(time.perf_counter() - self._result.frame.timestamp, 2)
                                 if self._result else None),
                "det_fps": round(self._det_fps, 1),
                "stream_fps": round(self._stream_fps, 1),
                "status": self._status,
                "error": self._error,
                "people": [
                    {
                        "track_id": d.track_id,
                        "has_vest": d.has_vest,
                        "has_helmet": d.has_helmet,
                        "has_gloves": d.has_gloves,
                        "glove_states": d.glove_states,
                        "glove_scores": [round(score, 3) if score is not None else None
                                         for score in d.glove_scores],
                        "zones": d.zones,
                        "vest_score": (round(d.vest_score, 3)
                                       if d.vest_score is not None else None),
                        "helmet_score": (round(d.helmet_score, 3)
                                         if d.helmet_score is not None else None),
                        "violation_seconds": round(d.violation_seconds, 1),
                    }
                    for d in self._detections
                ],
            }

    def jpeg(self) -> bytes | None:
        with self._lock:
            return self._jpeg

    # ── threads ───────────────────────────────────────────────────────────────
    def _capture_loop(self):
        while _running:
            with self._lock:
                source, generation = self.source, self._generation
            try:
                self._capture = VideoCapture(source,
                                             width=config.FRAME_WIDTH,
                                             height=config.FRAME_HEIGHT,
                                             fps=config.TARGET_FPS)
                is_file = isinstance(source, str) and Path(source).is_file()
                fps = self._capture.fps if is_file else config.TARGET_FPS
                interval = 1.0 / max(fps, 1)
                deadline = time.perf_counter()
                last_capture_mode = None
                source_frame = 0
                with self._lock:
                    if generation != self._generation:
                        continue
                    self._error = None
                    self._status = "capturando"

                while _running and generation == self._generation:
                    with self._lock:
                        mode = self.playback_mode
                    if mode != last_capture_mode:
                        deadline = time.perf_counter()
                        last_capture_mode = mode
                    if is_file and mode == "analysis":
                        if not self._frame_consumed.wait(timeout=0.05):
                            continue
                        deadline = time.perf_counter()
                    elif is_file:
                        # Desconta o tempo de decodificação e pula quadros se atrasar.
                        skipped = max(0, int((time.perf_counter() - deadline) / interval))
                        for _ in range(skipped):
                            if not self._capture.grab():
                                break
                            source_frame += 1
                            deadline += interval
                    ok, frame = self._capture.read()
                    if not ok:
                        # O início do próximo loop não pode herdar poses do fim do vídeo.
                        if is_file:
                            with self._lock:
                                if generation == self._generation:
                                    self._generation += 1
                                    self._packet = self._result = self._frame = None
                                    self._history.clear()
                                    self._sequence = 0
                                    self._tracker = Tracker()
                                    self._detections = []
                                    self._counts = summarize([])
                                    self._frame_consumed.set()
                        break
                    source_frame += 1
                    height, width = frame.shape[:2]
                    scale = min(1.0, config.PROCESS_MAX_DIM / max(height, width))
                    if scale < 1:
                        frame = cv2.resize(frame, (max(1, round(width * scale)),
                                                   max(1, round(height * scale))),
                                           interpolation=cv2.INTER_AREA)
                    gray = motion_gray(frame)
                    with self._lock:
                        if generation == self._generation:
                            self._frame = frame
                            source_time = (source_frame - 1) / fps if is_file else None
                            self._video_time = source_time if source_time is not None else 0.0
                            self._sequence += 1
                            self._packet = VideoFrame(frame, gray, self._sequence,
                                                      time.perf_counter(), generation,
                                                      source_time)
                            self._history.append(MotionFrame(
                                gray, frame.shape, self._sequence,
                                self._packet.timestamp, generation))
                            if is_file and mode == "analysis":
                                self._frame_consumed.clear()
                    deadline += interval
                    time.sleep(max(0.0, deadline - time.perf_counter()))

            except Exception as exc:
                with self._lock:
                    if generation == self._generation:
                        self._error = f"captura: {exc}"
                        self._status = "erro"
            finally:
                if self._capture:
                    self._capture.release()
            # reconecta: camera IP cai e volta, nao faz sentido morrer por isso
            if generation == self._generation:
                time.sleep(2.0)

    def _detect_loop(self, worker: int = 0):
        _model_ready.wait()

        while _running:
            with _detector_lock:
                detector = _detector
                revision = _backend_revision
            concurrent = getattr(detector, "concurrent", False)
            if worker and not concurrent:
                time.sleep(0.1)
                continue
            with self._lock:
                packet = self._packet
                mode = self.playback_mode
                if packet is not None and packet is not self._claimed:
                    self._claimed = packet
                else:
                    packet = None
            if packet is None:
                time.sleep(0.01)
                continue
            frame = packet.image
            generation = packet.generation

            try:
                if detector is None:
                    raise RuntimeError("Processamento indisponível. Verifique a conexão em Configurações.")
                size = min(config.INPUT_SIZE, config.INPUT_SIZE_NEAR) if mode == "realtime" else config.INPUT_SIZE
                if concurrent:
                    detections = detector.detect(frame, imgsz=size)
                else:
                    with _detector_lock:
                        # O modelo local não é compartilhado entre threads.
                        if revision != _backend_revision:
                            continue
                        detections = detector.detect(frame, imgsz=size)
            except Exception as exc:
                with self._lock:
                    if generation == self._generation:
                        self._frame_consumed.set()
                        self._error = f"inferencia: {exc}"
                        self._status = "erro"
                time.sleep(0.5)
                continue

            with self._lock:
                # Respostas paralelas podem chegar fora de ordem; o tracker só avança.
                if (generation != self._generation or revision != _backend_revision
                        or (generation, packet.sequence) <= self._applied):
                    continue
                self._applied = (generation, packet.sequence)
                # o tracker e por camera: identidades nao se misturam
                timestamp = (packet.source_time if packet.source_time is not None
                             else packet.timestamp)
                zoned = self._tracker.update(
                    detections, timestamp=timestamp,
                    zone_evaluator=lambda items, width=frame.shape[1], height=frame.shape[0]:
                    _apply_zones(items, width, height))

                now = time.perf_counter()
                self._det_times = [t for t in self._det_times if now - t < 1.0] + [now]
                self._detections = zoned
                self._counts = summarize(zoned)
                self._det_fps = len(self._det_times)
                self._error = None
                self._status = "detectando"
                # Publica imagem e resultados juntos; o encoder nunca mistura instantes.
                self._result = AnalysisResult(packet, zoned, dict(self._counts), self._det_fps)
                self._frame_consumed.set()

    def _encode_loop(self):
        interval = 1.0 / max(config.STREAM_FPS, 1)
        timestamps: list[float] = []
        last = None
        index = 0
        motion = MotionPreview(MOTION_REFRESH)
        last_mode = None

        while _running:
            started = time.perf_counter()
            with self._lock:
                result = self._result
                packet = self._packet
                mode = self.playback_mode
                history = list(self._history)
                counts = dict(self._counts)
                det_fps = self._det_fps

            if mode != last_mode:
                motion = MotionPreview(MOTION_REFRESH)
                last = None
                last_mode = mode
            if mode == "analysis":
                packet = result.frame if result else None
            if packet is None:
                time.sleep(0.01)
                continue

            if packet is not last:
                last = packet
                frame = packet.image
                generation = packet.generation
                if mode == "analysis":
                    detections, counts, det_fps = result.detections, result.counts, result.fps
                else:
                    detections = motion.update(packet, result, history)
                annotated = frame.copy()
                draw_zones(annotated, _zones)
                canvas = make_canvas(annotated)
                draw_detections(canvas, detections, config.STREAM_FPS,
                                frame.shape[1])
                draw_header(canvas, self.name, time.strftime("%H:%M:%S"))
                draw_live_badge(canvas, blink=(index // 6) % 2 == 0)
                draw_sidebar(canvas, counts, det_fps,
                             pulse=abs((index % 20) / 10.0 - 1.0))

                ok, buffer = cv2.imencode(
                    ".jpg", canvas, [cv2.IMWRITE_JPEG_QUALITY, config.JPEG_QUALITY])
                if ok:
                    now = time.perf_counter()
                    timestamps.append(now)
                    timestamps = [t for t in timestamps if now - t < 1.0]
                    with self._lock:
                        if generation != self._generation:
                            continue
                        self._jpeg = buffer.tobytes()
                        self._stream_fps = len(timestamps)
                index += 1

            elapsed = time.perf_counter() - started
            time.sleep(max(0.0, interval - elapsed))


def _apply_zones(detections, width: int, height: int):
    """Anota cada deteccao com as zonas em que ela viola o exigido."""
    try:
        from core.zones import person_zone_violations
    except ImportError:
        return detections
    for det in detections:
        det.zones = person_zone_violations(det, _zones, width, height)
    return detections


def _save_settings(applied):
    """Preserva os demais ajustes e grava credenciais com acesso só do usuário."""
    with _settings_lock:
        current = {}
        if config.LOCAL_SETTINGS.exists():
            with suppress(ValueError, OSError):
                current = json.loads(config.LOCAL_SETTINGS.read_text(encoding="utf-8"))
        if not isinstance(current, dict):
            current = {}
        current.update(applied)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False,
                                             dir=config.LOCAL_SETTINGS.parent,
                                             prefix=".settings_local.", suffix=".tmp") as handle:
                temporary = Path(handle.name)
                json.dump(current, handle, indent=2, ensure_ascii=False)
            os.replace(temporary, config.LOCAL_SETTINGS)
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)


def _remote_candidate(payload):
    url = payload.get("url", config.KAGGLE_REMOTE_URL)
    token = payload.get("token", "")
    if not isinstance(url, str) or not isinstance(token, str):
        raise ValueError("A URL e o token devem ser textos.")
    url = url.strip().rstrip("/")
    if not token and url == config.KAGGLE_REMOTE_URL.rstrip("/"):
        token = config.KAGGLE_REMOTE_TOKEN
    token = token.strip()
    remote = RemoteDetector(url, token, timeout=config.REMOTE_TIMEOUT)
    info = remote.health()
    if not str(info.get("device", "")).startswith("cuda"):
        raise ValueError("O notebook não está usando CUDA. Ative a GPU T4 no Kaggle e execute novamente.")
    return remote, info, token


def _inference_status():
    return {
        "provider": config.INFERENCE_PROVIDER,
        "url": config.KAGGLE_REMOTE_URL,
        "token_configured": bool(config.KAGGLE_REMOTE_TOKEN),
        "connected": _detector is not None,
        "gpu": _backend_info.get("gpu"),
        "device": _backend_info.get("device"),
    }


def _activate_detector(detector, provider, info):
    global _detector, _backend_info, _backend_revision
    with _detector_lock:
        previous = _detector
        _detector = detector
        _backend_info = info
        _backend_revision += 1
        config.INFERENCE_PROVIDER = provider
        for pipe in _pipelines:
            with pipe._lock:
                pipe._result = None
                pipe._tracker = Tracker()
                pipe._detections = []
                pipe._counts = summarize([])
                pipe._det_fps = 0.0
                pipe._error = None
                pipe._status = "capturando"
                pipe._frame_consumed.set()
    if previous is not detector and isinstance(previous, RemoteDetector):
        previous.close()
    _model_ready.set()


def _load_model():
    """Carrega ou conecta em background, sem bloquear a abertura da interface."""
    global _local_detector
    with _backend_change_lock:
        try:
            if config.INFERENCE_PROVIDER == "kaggle":
                detector, info, _ = _remote_candidate({})
            else:
                print("Carregando modelo (a primeira execução baixa os pesos)...")
                _local_detector = SentinelaDetector()
                detector, info = _local_detector, {"device": "cpu"}
            _activate_detector(detector, config.INFERENCE_PROVIDER, info)
        except Exception as exc:
            print(f"Falha ao preparar a análise: {exc}", file=sys.stderr)
        finally:
            _model_ready.set()


def _pipeline(cam_id: int) -> Pipeline | None:
    return _pipelines[cam_id] if 0 <= cam_id < len(_pipelines) else None


def _mjpeg(pipe: Pipeline):
    boundary = b"--frame\r\nContent-Type: image/jpeg\r\n\r\n"
    while _running:
        data = pipe.jpeg()
        if data:
            yield boundary + data + b"\r\n"
        time.sleep(1.0 / max(config.STREAM_FPS, 1))


# ── rotas ─────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html",
                           title=config.SYSTEM_TITLE,
                           cameras=[p.name for p in _pipelines])


@app.route("/video_feed")
@app.route("/video_feed/<int:cam_id>")
def video_feed(cam_id: int = 0):
    pipe = _pipeline(cam_id)
    if pipe is None:
        return jsonify({"error": "camera inexistente"}), 404
    return Response(_mjpeg(pipe),
                    mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route("/snapshot")
def snapshot():
    pipe = _pipeline(0)
    if pipe is None:
        return jsonify({"error": "camera inexistente"}), 404
    with pipe._lock:
        frame = pipe._frame
    if frame is None:
        return jsonify({"error": "aguardando imagem"}), 503
    ok, buffer = cv2.imencode(".jpg", frame)
    if not ok:
        return jsonify({"error": "falha ao codificar imagem"}), 503
    return Response(buffer.tobytes(), mimetype="image/jpeg")


@app.route("/stats")
@app.route("/stats/<int:cam_id>")
def stats(cam_id: int = 0):
    pipe = _pipeline(cam_id)
    if pipe is None:
        return jsonify({"error": "camera inexistente"}), 404
    return jsonify(pipe.stats())


@app.route("/health")
def health():
    return jsonify({
        "status": ("ok" if _detector else "erro") if _model_ready.is_set() else "carregando",
        "model": config.MODEL_PATH,
        "imgsz": _detector.imgsz if _detector else None,
        "cameras": len(_pipelines),
        "inference_provider": config.INFERENCE_PROVIDER,
    })


@app.get("/api/kaggle/bundle")
def kaggle_bundle():
    from integrations.kaggle.create_bundle import build_bundle
    try:
        with tempfile.TemporaryDirectory(prefix="epi-gpu-bundle-") as directory:
            bundle = build_bundle(config.ROOT, Path(directory))
            contents = BytesIO(bundle.read_bytes())
        return send_file(contents, mimetype="application/zip", as_attachment=True,
                         download_name="sentinela-do-trabalhador-gpu.zip")
    except (OSError, ValueError, RuntimeError):
        return jsonify({"error": "Não foi possível preparar o pacote. Consulte o terminal."}), 500


@app.get("/api/kaggle/notebook")
def kaggle_notebook():
    return send_file(config.ROOT / "integrations/kaggle/Sentinela_do_Trabalhador_GPU.ipynb",
                     mimetype="application/x-ipynb+json", as_attachment=True)


@app.route("/api/inference", methods=["GET", "POST"])
def inference():
    global _local_detector
    if request.method == "GET":
        return jsonify(_inference_status())
    payload = request.get_json(silent=True)
    if (not isinstance(payload, dict) or not isinstance(payload.get("provider"), str)
            or payload["provider"] not in {"local", "kaggle"}):
        return jsonify({"error": "Selecione processamento local ou Kaggle."}), 400
    provider = payload["provider"]
    try:
        with _backend_change_lock:
            if provider == "kaggle":
                detector, info, token = _remote_candidate(payload)
                applied = {"INFERENCE_PROVIDER": "kaggle", "KAGGLE_REMOTE_URL": detector.url,
                           "KAGGLE_REMOTE_TOKEN": token}
            else:
                if _local_detector is None:
                    _local_detector = SentinelaDetector()
                detector, info = _local_detector, {"device": "cpu"}
                applied = {"INFERENCE_PROVIDER": "local"}
            _save_settings(applied)
            if provider == "kaggle":
                config.KAGGLE_REMOTE_URL = detector.url
                config.KAGGLE_REMOTE_TOKEN = token
            _activate_detector(detector, provider, info)
        return jsonify(_inference_status())
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 502
    except OSError:
        return jsonify({"error": "Não foi possível salvar a configuração local."}), 500


@app.route("/api/inference/test", methods=["POST"])
def test_inference():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Informe a URL e o token do notebook."}), 400
    try:
        _, info, _ = _remote_candidate(payload)
        return jsonify({"status": "ok", "device": info.get("device"), "gpu": info.get("gpu")})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 502


@app.route("/api/playback", methods=["GET", "POST"])
def playback():
    pipe = _pipeline(0)
    if pipe is None:
        return jsonify({"error": "Nenhuma câmera disponível."}), 503
    if request.method == "POST":
        payload = request.get_json(silent=True)
        mode = payload.get("mode") if isinstance(payload, dict) else None
        if mode not in {"realtime", "analysis"}:
            return jsonify({"error": "Modo inválido. Use realtime ou analysis."}), 400
        with pipe._lock:
            pipe.playback_mode = mode
            pipe._frame_consumed.set()
    return jsonify({"mode": pipe.playback_mode})


@app.errorhandler(413)
def upload_too_large(error):
    return jsonify({"error": "O vídeo excede o limite de 1 GB."}), 413


@app.route("/api/video", methods=["POST"])
def upload_video():
    pipe = _pipeline(0)
    if pipe is None:
        return jsonify({"error": "Nenhuma câmera disponível."}), 503
    video = request.files.get("video")
    if video is None or not video.filename:
        return jsonify({"error": "Selecione um arquivo de vídeo."}), 400
    suffix = Path(video.filename).suffix.lower()
    if suffix not in {".mp4", ".avi", ".mov", ".mkv", ".webm", ".m4v"}:
        return jsonify({"error": "Formato não aceito. Use MP4, AVI, MOV, MKV, WebM ou M4V."}), 400
    path = Path(_uploads.name) / f"{uuid4().hex}{suffix}"
    try:
        video.save(path)
        capture = cv2.VideoCapture(str(path))
        try:
            ok, frame = capture.read()
            if not ok or frame is None:
                path.unlink(missing_ok=True)
                return jsonify({"error": "Não foi possível ler o vídeo. Verifique o arquivo e o codec."}), 400
        finally:
            capture.release()
        name = video.filename.replace("\\", "/").rsplit("/", 1)[-1]
        pipe.change_source(str(path), name)
    except Exception:
        path.unlink(missing_ok=True)
        app.logger.exception("Falha ao abrir vídeo enviado")
        return jsonify({"error": "Não foi possível abrir o vídeo."}), 500
    return jsonify({"name": name})


@app.route("/api/cameras")
def cameras():
    return jsonify([p.stats() for p in _pipelines])


@app.route("/api/zones", methods=["GET", "POST"])
def zones():
    global _zones
    if request.method == "GET":
        return jsonify(_zones)

    payload = request.get_json(silent=True) or {}
    action = payload.get("action")

    if action == "add":
        zone = payload.get("zone", {})
        zone.setdefault("color", next_color(_zones))
        _zones.append(zone)
    elif action == "update":
        index = payload.get("index", -1)
        if 0 <= index < len(_zones):
            _zones[index].update(payload.get("zone", {}))
    elif action == "delete":
        index = payload.get("index", -1)
        if 0 <= index < len(_zones):
            _zones.pop(index)
    elif action == "replace_all":
        _zones = payload.get("zones", [])
    else:
        return jsonify({"error": "acao invalida"}), 400

    save_zones(_zones)
    return jsonify(_zones)


@app.route("/api/settings", methods=["GET", "POST"])
def settings():
    """Le e grava os limites ajustaveis em settings_local.json."""
    keys = ("CONF_THRESH", "VEST_THRESH", "HELMET_THRESH",
            "GLOVE_THRESH", "GLOVE_HSV", "REQUIRE_GLOVES",
            "STABILIZE_WINDOW", "SHOW_ANALYSIS_ZONES",
            "INPUT_SIZE", "STREAM_FPS", "JPEG_QUALITY",
            "SOURCE", "FRAME_WIDTH", "FRAME_HEIGHT", "TORCH_THREADS", "USE_OPENVINO")

    if request.method == "GET":
        return jsonify({k: getattr(config, k) for k in keys})

    payload = request.get_json(silent=True) or {}
    applied = {}
    if "REQUIRE_GLOVES" in payload and not isinstance(payload["REQUIRE_GLOVES"], bool):
        return jsonify({"error": "REQUIRE_GLOVES deve ser booleano"}), 400
    if "GLOVE_THRESH" in payload:
        value = payload["GLOVE_THRESH"]
        if (isinstance(value, bool) or not isinstance(value, (int, float))
                or not 0 < value <= 1):
            return jsonify({"error": "GLOVE_THRESH deve estar entre 0 (exclusivo) e 1"}), 400
    if "GLOVE_HSV" in payload:
        ranges = payload["GLOVE_HSV"]
        valid = isinstance(ranges, list) and bool(ranges)
        if valid:
            for pair in ranges:
                if (not isinstance(pair, list) or len(pair) != 2
                        or any(not isinstance(bound, list) or len(bound) != 3 for bound in pair)):
                    valid = False
                    break
                for low, high, maximum in zip(*pair, (179, 255, 255), strict=True):
                    if (type(low) is not int or type(high) is not int
                            or not 0 <= low <= high <= maximum):
                        valid = False
        if not valid:
            return jsonify({"error": "GLOVE_HSV deve conter pares de limites HSV inteiros validos"}), 400
    for key, value in payload.items():
        if key in keys:
            setattr(config, key, value)
            applied[key] = value

    if applied:
        _save_settings(applied)

    return jsonify({"applied": applied})


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Servidor web do Sentinela do Trabalhador")
    parser.add_argument("--source", action="append", default=None,
                        help="fonte de video; repita a opcao para varias cameras")
    parser.add_argument("--port", type=int, default=config.PORT)
    parser.add_argument("--host", default=config.HOST)
    return parser.parse_args()


def main() -> int:
    global _zones, _running

    args = parse_args()
    # Captura, fluxo e IA já trabalham em paralelo; pools grandes disputam a CPU.
    cv2.setNumThreads(1)
    if config.TORCH_THREADS is None:
        config.TORCH_THREADS = 2
    sources = args.source or [config.SOURCE]
    _zones = load_zones()

    model_thread = threading.Thread(target=_load_model, daemon=True)
    model_thread.start()

    for cam_id, source in enumerate(sources):
        resolved = int(source) if str(source).isdigit() else source
        pipe = Pipeline(resolved, cam_id)
        pipe.start()
        _pipelines.append(pipe)
        print(f"{pipe.name}: {resolved}")

    url = f"http://localhost:{args.port}"
    print(f"\nServidor em {url}")
    print("O video aparece assim que o modelo terminar de carregar.\n")

    try:
        app.run(host=args.host, port=args.port, threaded=True,
                debug=False, use_reloader=False)
    except KeyboardInterrupt:
        pass
    finally:
        _running = False
        # Destruir o runtime enquanto uma thread está no OpenCV/PyTorch aborta
        # o processo em algumas plataformas, mesmo após um Ctrl+C normal.
        _model_ready.set()
        model_thread.join()
        for pipe in _pipelines:
            pipe.join()
        if isinstance(_detector, RemoteDetector):
            _detector.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
