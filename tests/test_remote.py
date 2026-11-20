"""Contrato HTTP da análise remota, incluindo imagens e proteção do token."""
import base64
import json
import threading
import time
from contextlib import suppress
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2
import numpy as np
import pytest

from core.detector import Detection
from core.remote import RemoteDetector, normalize_url


@pytest.fixture
def gpu_service():
    state = {"requests": [], "status": 200, "response": {"status": "ok", "gpu": "test GPU"}, "delay": 0}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.respond()

        def do_POST(self):
            self.respond()

        def respond(self):
            body = self.rfile.read(int(self.headers.get('Content-Length', '0')))
            state["requests"].append({"path": self.path, "token": self.headers.get('Authorization'),
                                      "payload": json.loads(body) if body else None})
            time.sleep(state['delay'])
            self.send_response(state['status'])
            self.send_header('Content-Type', state.get('type', 'application/json'))
            if 'redirect' in state:
                self.send_header('Location', state['redirect'])
            self.end_headers()
            response = state['response']
            data = response if isinstance(response, bytes) else json.dumps(response).encode()
            with suppress(BrokenPipeError, ConnectionResetError):
                self.wfile.write(data)

        def log_message(self, *args):
            pass

    service = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=service.serve_forever, daemon=True)
    thread.start()
    state['url'] = f'http://127.0.0.1:{service.server_port}'
    try:
        yield state
    finally:
        service.shutdown()
        service.server_close()
        thread.join(timeout=2)


def test_detect_transports_jpeg_and_reconstructs_detections(gpu_service):
    original = Detection((4, 5, 40, 60), keypoints=[(10., 20., .8)], confidence=.9,
                         has_vest=True, has_helmet=False, has_gloves=None,
                         vest_roi=(6, 20, 30, 40), glove_rois=[(8, 20, 16, 28), None],
                         glove_states=[True, None], glove_scores=[.5, None],
                         track_id=99, violation_frames=123, zones=[{'name': 'remote zone'}])
    gpu_service['response'] = {'detections': [asdict(original)], 'inference_ms': 15.2}
    detector = RemoteDetector(gpu_service['url'] + '/', 'private-test-token')
    frame = np.full((64, 48, 3), (10, 80, 200), dtype=np.uint8)
    detections = detector.detect(frame, imgsz=768)
    assert len(detections) == 1
    det = detections[0]
    assert det.box == original.box
    assert det.keypoints == original.keypoints
    assert det.has_vest and not det.has_helmet and det.has_gloves is None
    assert det.glove_states == [True, None] and det.glove_rois[1] is None
    assert det.track_id == -1 and det.violation_frames == 0 and det.zones == []
    request = gpu_service['requests'][0]
    assert request['path'] == '/detect'
    assert request['token'] == 'Bearer private-test-token'
    assert request['payload']['imgsz'] == 768
    assert request['payload']['settings']['REQUIRE_GLOVES'] is False
    assert 'SOURCE' not in request['payload']['settings']
    assert 'MODEL_PATH' not in request['payload']['settings']
    image = cv2.imdecode(np.frombuffer(base64.b64decode(request['payload']['image']), np.uint8), cv2.IMREAD_COLOR)
    assert image.shape == frame.shape
    assert detector.inference_ms == 15.2


def test_health_uses_bearer_token(gpu_service):
    result = RemoteDetector(gpu_service['url'], 'private-test-token').health()
    assert result['status'] == 'ok'
    assert gpu_service['requests'][0]['token'] == 'Bearer private-test-token'
    assert gpu_service['requests'][0]['path'] == '/health'


@pytest.mark.parametrize('url', [
    'http://example.com', 'file:///tmp/key', 'https://',
    'https://user:secret@example.com', 'https://example.com?token=secret',
    'https://example.com#token', 'https://example.com:0',
    'https://example.com\n.evil.test', 'https://example.com\\evil',
])
def test_invalid_remote_url_is_rejected(url):
    with pytest.raises(ValueError, match='URL HTTPS'):
        normalize_url(url)


@pytest.mark.parametrize('url', ['https://gpu.example.com/', 'http://localhost:8000/', 'http://[::1]:8000/'])
def test_supported_urls_strip_trailing_slash(url):
    assert normalize_url(url) == url.rstrip('/')


def test_redirect_does_not_forward_token(gpu_service):
    gpu_service.update(status=302, redirect=gpu_service['url'] + '/other')
    with pytest.raises(RuntimeError, match='redirecionou'):
        RemoteDetector(gpu_service['url'], 'private-test-token').health()
    assert len(gpu_service['requests']) == 1


@pytest.mark.parametrize('status,match', [(401, 'token'), (403, 'token'), (404, 'não encontrado'), (429, 'ocupada'), (502, 'HTTP 502')])
def test_http_errors_are_clear_without_leaking_tokens(gpu_service, status, match):
    gpu_service.update(status=status, response=b'private-test-token')
    with pytest.raises(RuntimeError, match=match) as exc:
        RemoteDetector(gpu_service['url'], 'private-test-token').health()
    assert 'private-test-token' not in str(exc.value)


def test_timeout_is_reported(gpu_service):
    gpu_service['delay'] = .15
    with pytest.raises(RuntimeError, match='demorou'):
        RemoteDetector(gpu_service['url'], 'private-test-token', timeout=.02).health()


@pytest.mark.parametrize('response,content_type', [
    (b'<!doctype html>', 'text/html'),
    (b'{broken-json', 'application/json'),
    ([], 'application/json'),
])
def test_non_json_and_invalid_responses_are_handled(gpu_service, response, content_type):
    gpu_service.update(response=response, type=content_type)
    with pytest.raises(RuntimeError):
        RemoteDetector(gpu_service['url'], 'private-test-token').health()


@pytest.mark.parametrize('changes', [
    {'box': [1, 2, float('nan'), 4]}, {'box': [4, 4, 2, 2]},
    {'keypoints': [[10, 20, float('inf')]]}, {'has_helmet': 'true'},
    {'glove_states': [True]}, {'glove_scores': [False, None]},
])
def test_invalid_detection_cannot_reach_overlay(gpu_service, changes):
    item = asdict(Detection((1, 2, 30, 40), has_vest=True, has_helmet=True))
    item.update(changes)
    gpu_service['response'] = {'detections': [item], 'inference_ms': 10}
    with pytest.raises(RuntimeError, match='detecções inválidas'):
        RemoteDetector(gpu_service['url'], 'private-test-token').detect(np.zeros((64, 48, 3), np.uint8))
