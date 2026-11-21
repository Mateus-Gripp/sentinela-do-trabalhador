"""Contrato HTTP da GPU remota, com detector injetado para testar sem CUDA."""
import base64

import cv2
import numpy as np
import pytest

import config
from core.detector import Detection
from integrations.kaggle.service import create_app

TOKEN = "test-token-with-at-least-24-characters"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}


class Detector:
    imgsz = 1280
    device = "cuda:0"
    gpu_name = "Test GPU"

    def __init__(self):
        self.calls = []

    def detect(self, frame, imgsz=None):
        self.calls.append((frame.copy(), imgsz, config.CONF_THRESH))
        return [Detection(box=(1, 2, 40, 45), keypoints=[(5.0, 7.0, .9)], has_vest=True)]


def image_payload():
    frame = np.full((48, 64, 3), (20, 40, 60), dtype=np.uint8)
    ok, encoded = cv2.imencode(".jpg", frame)
    assert ok
    return {"image": base64.b64encode(encoded).decode("ascii"), "imgsz": 768}


def test_health_and_detection_require_token():
    client = create_app(Detector(), TOKEN).test_client()
    assert client.get("/health").status_code == 401
    assert client.post("/detect", json=image_payload()).status_code == 401
    assert client.get("/health", headers={"Authorization": "Bearer wrong"}).status_code == 401
    health = client.get("/health", headers=HEADERS)
    assert health.status_code == 200
    assert health.json["device"] == "cuda:0"
    assert health.json["gpu"] == "Test GPU"
    assert TOKEN not in health.get_data(as_text=True)


def test_detection_and_per_request_settings_are_restored():
    detector = Detector()
    client = create_app(detector, TOKEN).test_client()
    before = config.CONF_THRESH
    before_gloves = config.REQUIRE_GLOVES
    payload = image_payload()
    payload["settings"] = {"CONF_THRESH": .42, "REQUIRE_GLOVES": True}
    response = client.post("/detect", json=payload, headers=HEADERS)
    assert response.status_code == 200
    assert response.json["detections"][0]["box"] == [1, 2, 40, 45]
    assert response.json["detections"][0]["keypoints"] == [[5.0, 7.0, .9]]
    assert response.json["inference_ms"] >= 0
    frame, size, confidence = detector.calls[0]
    assert frame.shape == (48, 64, 3)
    assert size == 768 and confidence == .42
    assert before == config.CONF_THRESH
    assert before_gloves is config.REQUIRE_GLOVES


def test_service_serializes_unavailable_equipment_as_null():
    from core.remote import _detection

    class UnavailableDetector(Detector):
        def detect(self, frame, imgsz=None):
            return [Detection((1, 2, 40, 45), has_vest=None, has_helmet=None,
                              vest_score=None, helmet_score=None)]

    client = create_app(UnavailableDetector(), TOKEN).test_client()
    response = client.post("/detect", json=image_payload(), headers=HEADERS)
    assert response.status_code == 200
    payload, = response.json["detections"]
    assert payload["has_vest"] is None and payload["has_helmet"] is None
    assert payload["vest_score"] is None and payload["helmet_score"] is None
    assert _detection(payload).compliance_status is None


def test_settings_restored_when_inference_fails():
    class BrokenDetector(Detector):
        def detect(self, frame, imgsz=None):
            raise RuntimeError("private details should not reach client")

    client = create_app(BrokenDetector(), TOKEN).test_client()
    before = config.CONF_THRESH
    payload = image_payload()
    payload["settings"] = {"CONF_THRESH": .42}
    response = client.post("/detect", json=payload, headers=HEADERS)
    assert response.status_code == 500
    assert "private" not in response.get_data(as_text=True)
    assert before == config.CONF_THRESH


@pytest.mark.parametrize("changes", [
    {"imgsz": 769}, {"imgsz": True}, {"imgsz": 4096}, {"image": "not base64!"},
    {"image": base64.b64encode(b"not a jpeg").decode("ascii")},
    {"settings": {"SOURCE": "/tmp/private"}}, {"settings": {"CONF_THRESH": float("nan")}},
    {"settings": {"GLOVE_HSV": [[[180, 0, 0], [255, 255, 255]]]}},
    {"settings": {"GLOVE_HSV": [[[10, 100, 0], [0, 200, 255]]]}},
    {"settings": {"MIN_KEYPOINTS": 18}}, {"settings": {"REQUIRE_GLOVES": "true"}},
    {"settings": {"CONF_THRESH": True}}, {"settings": []},
])
def test_invalid_payloads_are_rejected_before_inference(changes):
    detector = Detector()
    client = create_app(detector, TOKEN).test_client()
    payload = image_payload() | changes
    response = client.post("/detect", json=payload, headers=HEADERS)
    assert response.status_code == 400
    assert "error" in response.json
    assert detector.calls == []


def test_large_jpeg_header_is_rejected_before_decoding(monkeypatch):
    import integrations.kaggle.service as service

    # SOF0 declara uma resolução fora do limite, sem alocar aquela imagem.
    jpeg = b"\xff\xd8\xff\xc0\x00\x0b\x08\x20\x00\x20\x00\x01\x01\x11\x00"
    monkeypatch.setattr(service.cv2, "imdecode", lambda *args: pytest.fail("must reject header first"))
    client = create_app(Detector(), TOKEN).test_client()
    response = client.post("/detect", json={"image": base64.b64encode(jpeg).decode("ascii")}, headers=HEADERS)
    assert response.status_code == 400


def test_size_limit_and_bad_json_return_json():
    app = create_app(Detector(), TOKEN)
    app.config["MAX_CONTENT_LENGTH"] = 32
    client = app.test_client()
    response = client.post("/detect", data="x" * 64, headers=HEADERS, content_type="application/json")
    assert response.status_code == 413
    assert response.is_json
    assert client.post("/detect", json=[], headers=HEADERS).status_code == 400


def test_short_token_is_rejected():
    with pytest.raises(ValueError):
        create_app(Detector(), "short")


def test_remote_client_round_trip_with_service():
    import threading

    from werkzeug.serving import make_server

    from core.remote import RemoteDetector

    detector = Detector()
    app = create_app(detector, TOKEN)
    http = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=http.serve_forever, daemon=True)
    thread.start()
    try:
        remote = RemoteDetector(f"http://127.0.0.1:{http.server_port}", TOKEN)
        assert remote.health()["gpu"] == "Test GPU"
        image = np.zeros((48, 64, 3), dtype=np.uint8)
        detections = remote.detect(image, imgsz=768)
        assert len(detections) == 1
        assert detections[0].box == (1, 2, 40, 45)
        assert detections[0].keypoints == [(5.0, 7.0, .9)]
        assert detections[0].has_vest is True
        assert remote.inference_ms >= 0
        assert detector.calls[0][1] == 768
    finally:
        http.shutdown()
        thread.join(timeout=2)
        http.server_close()
