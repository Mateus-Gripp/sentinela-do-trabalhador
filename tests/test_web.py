"""Integração entre o contrato HTTP das zonas e as detecções."""
from core.detector import Detection
from core.zones import person_zone_violations


def test_zone_uses_detection_box():
    det = Detection(box=(10, 10, 30, 40), has_vest=True, has_helmet=False)
    zone = {"points": [[0, 0], [1, 0], [1, 1], [0, 1]],
            "requires": ["vest", "helmet"]}
    violations = person_zone_violations(det, [zone], 100, 100)
    assert violations[0]["missing"] == ["CAPACETE"]
    assert person_zone_violations(det, [{**zone, "active": False}], 100, 100) == []


def test_zones_add_and_delete(monkeypatch):
    import server
    monkeypatch.setattr(server, "_zones", [])
    saved = []
    monkeypatch.setattr(server, "save_zones", lambda zones: saved.append(list(zones)))
    client = server.app.test_client()
    zone = {"name": "Carga", "points": [[0, 0], [1, 0], [1, 1]],
            "requires": ["helmet"]}
    response = client.post("/api/zones", json={"action": "add", "zone": zone})
    assert response.status_code == 200
    assert response.json[0]["name"] == "Carga"
    assert len(response.json[0]["color"]) == 3
    response = client.post("/api/zones", json={"action": "delete", "index": 0})
    assert response.json == []
    assert saved[-1] == []


def test_health_reports_failed_model(monkeypatch):
    import threading

    import server
    ready = threading.Event()
    ready.set()
    monkeypatch.setattr(server, "_model_ready", ready)
    monkeypatch.setattr(server, "_detector", None)
    assert server.app.test_client().get("/health").json["status"] == "erro"


def test_upload_switches_video_and_resets_detections(monkeypatch, tmp_path):
    import cv2
    import numpy as np

    import server

    path = tmp_path / 'sample.avi'
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*'MJPG'), 10, (64, 48))
    assert writer.isOpened()
    writer.write(np.zeros((48, 64, 3), dtype=np.uint8))
    writer.release()
    pipe = server.Pipeline('original.mp4')
    pipe._jpeg = b'old frame'
    monkeypatch.setattr(server, '_pipelines', [pipe])
    with path.open('rb') as video:
        response = server.app.test_client().post('/api/video', data={'video': (video, 'sample.avi')})
    assert response.status_code == 200
    assert response.json['name'] == 'sample.avi'
    assert pipe.source != 'original.mp4'
    assert pipe._generation == 1
    assert pipe.jpeg() is None
    assert pipe.stats()['total'] == 0
    capture = cv2.VideoCapture(pipe.source)
    try:
        assert capture.read()[0]
    finally:
        capture.release()
    from pathlib import Path
    Path(pipe.source).unlink()


def test_invalid_upload_preserves_source(monkeypatch):
    import io

    import server

    pipe = server.Pipeline('original.mp4')
    monkeypatch.setattr(server, '_pipelines', [pipe])
    client = server.app.test_client()
    assert client.post('/api/video').status_code == 400
    for name in ('bad.txt', 'bad.mp4'):
        response = client.post('/api/video', data={'video': (io.BytesIO(b'invalid'), name)})
        assert response.status_code == 400
        assert pipe.source == 'original.mp4'
        assert pipe._generation == 0


def test_encoder_uses_the_analyzed_frame(monkeypatch):
    import numpy as np

    import server

    pipe = server.Pipeline('test.mp4')
    analyzed = np.full((48, 64, 3), 50, dtype=np.uint8)
    pipe._frame = np.full_like(analyzed, 200)  # captura já está em outro instante
    detections = [object()]
    from core.playback import AnalysisResult, VideoFrame, motion_gray
    pipe.playback_mode = 'analysis'
    packet = VideoFrame(analyzed, motion_gray(analyzed), 1, 0.0, 0)
    pipe._result = AnalysisResult(packet, detections, pipe._counts.copy(), 2)
    monkeypatch.setattr(server, '_running', True)
    monkeypatch.setattr(server, 'make_canvas', lambda frame: frame)
    for name in ('draw_zones', 'draw_header', 'draw_live_badge', 'draw_sidebar'):
        monkeypatch.setattr(server, name, lambda *args, **kwargs: None)
    seen = []
    monkeypatch.setattr(server, 'draw_detections', lambda frame, dets, *args: seen.append(dets))

    def encode(ext, frame, options):
        assert np.array_equal(frame, analyzed)
        monkeypatch.setattr(server, '_running', False)
        return True, np.array([1, 2, 3], dtype=np.uint8)

    monkeypatch.setattr(server.cv2, 'imencode', encode)
    pipe._encode_loop()
    assert seen == [detections]
    assert pipe.jpeg() == b'\x01\x02\x03'


def test_source_change_discards_pending_analysis():
    import server

    pipe = server.Pipeline('old.mp4')
    pipe._result = ('old frame', [], {}, 1, 0)
    pipe._frame_consumed.clear()
    pipe.change_source('new.mp4', 'New')
    assert pipe._result is None
    assert pipe._frame_consumed.is_set()
