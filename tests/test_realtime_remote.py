"""Tempo real com GPU remota: envio reduzido, conexão reaproveitada e resultados em ordem."""
import base64
import json
import threading
import time
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2
import numpy as np

from core.detector import Detection
from core.playback import VideoFrame, motion_gray
from core.remote import RemoteDetector
from tests.test_remote import gpu_service  # noqa: F401  (fixture)


def wait_for(condition, timeout=3.0):
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "condição não atingida"
        time.sleep(0.01)


def test_upload_is_reduced_to_model_size_and_coordinates_return(gpu_service):  # noqa: F811
    sent = Detection((10, 20, 30, 40), keypoints=[(5., 6., .9)], vest_roi=(11, 21, 29, 39),
                     glove_rois=[None, (2, 4, 6, 8)])
    gpu_service['response'] = {'detections': [asdict(sent)]}
    frame = np.zeros((200, 640, 3), np.uint8)
    det = RemoteDetector(gpu_service['url'], 'private-test-token').detect(frame, imgsz=320)[0]
    payload = gpu_service['requests'][0]['payload']
    image = cv2.imdecode(np.frombuffer(base64.b64decode(payload['image']), np.uint8), cv2.IMREAD_COLOR)
    assert image.shape[:2] == (100, 320)
    assert det.box == (20, 40, 60, 80)
    assert det.keypoints == [(10., 12., .9)]
    assert det.vest_roi == (22, 42, 58, 78)
    assert det.glove_rois == [None, (4, 8, 12, 16)]


def test_small_frames_are_sent_unchanged(gpu_service):  # noqa: F811
    gpu_service['response'] = {'detections': [asdict(Detection((1, 2, 3, 4)))]}
    det = RemoteDetector(gpu_service['url'], 'private-test-token').detect(
        np.zeros((64, 48, 3), np.uint8), imgsz=320)[0]
    assert det.box == (1, 2, 3, 4)


def test_connection_is_reused_between_requests():
    connections = []

    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def setup(self):
            super().setup()
            connections.append(self.client_address)

        def do_GET(self):
            data = json.dumps({'status': 'ok'}).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    service = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=service.serve_forever, daemon=True).start()
    try:
        remote = RemoteDetector(f'http://127.0.0.1:{service.server_port}', 'private-test-token')
        for _ in range(3):
            remote.health()
        assert len(connections) == 1
        remote.close()
        remote.health()  # a conexão encerrada é substituída de forma transparente
        assert len(connections) == 2
    finally:
        service.shutdown()
        service.server_close()


def test_late_parallel_result_does_not_replace_newer_one(monkeypatch):
    import server

    release_first = threading.Event()

    class SlowFirstService:
        concurrent = True

        def detect(self, frame, imgsz=None):
            if frame[0, 0, 0] == 1:
                release_first.wait(timeout=3)
            return [Detection((0, 0, 10, 20))]

    monkeypatch.setattr(server, '_running', True)
    monkeypatch.setattr(server, '_detector', SlowFirstService())
    monkeypatch.setattr(server, '_zones', [])
    server._model_ready.set()
    pipe = server.Pipeline('test.mp4')

    def packet(value, sequence):
        image = np.full((20, 20, 3), value, np.uint8)
        return VideoFrame(image, motion_gray(image), sequence, time.perf_counter(), 0)

    first, second = packet(1, 1), packet(2, 2)
    pipe._packet = first
    workers = [threading.Thread(target=pipe._detect_loop, args=(n,), daemon=True) for n in (0, 1)]
    try:
        for worker in workers:
            worker.start()
        wait_for(lambda: pipe._claimed is first)
        pipe._packet = second
        wait_for(lambda: pipe._result is not None)
        assert pipe._result.frame is second
        release_first.set()
        time.sleep(0.1)
        assert pipe._result.frame is second  # o quadro 1 chegou depois e foi descartado
        assert pipe._applied == (0, 2)
    finally:
        release_first.set()
        monkeypatch.setattr(server, '_running', False)
        for worker in workers:
            worker.join(timeout=2)


def test_drawn_result_is_refreshed_at_most_every_interval(monkeypatch):
    from core import playback
    from core.playback import AnalysisResult, MotionFrame, MotionPreview

    monkeypatch.setattr(playback, 'propagate_detections', lambda dets, *args: dets)
    image = np.zeros((20, 20, 3), np.uint8)
    gray = motion_gray(image)
    frames = [VideoFrame(image, gray, n, n * 0.1, 0) for n in (1, 2, 3, 4)]
    history = [MotionFrame(gray, image.shape, f.sequence, f.timestamp, 0) for f in frames]
    results = [AnalysisResult(f, [Detection((n, 0, n + 5, 5))], {}, 12) for n, f in enumerate(frames)]
    motion = MotionPreview(min_interval=0.25)
    assert motion.update(frames[0], results[0], history)[0].box[0] == 0
    # 0,1 s depois: mantém o desenho atual, que segue pelo fluxo óptico.
    assert motion.update(frames[1], results[1], history)[0].box[0] == 0
    assert motion.update(frames[2], results[2], history)[0].box[0] == 0
    # 0,3 s depois do resultado desenhado: troca para o mais recente.
    assert motion.update(frames[3], results[3], history)[0].box[0] == 3
