"""Ferramentas de coleta: modelo de anotação humana e registro bruto da GPU."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2
import numpy as np
import pytest

from evaluation import annotation, remote_timing
from evaluation.evaluate import validate_annotations


@pytest.fixture
def video(tmp_path):
    path = tmp_path / "clip.avi"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 10, (160, 120))
    assert writer.isOpened()
    for index in range(12):
        writer.write(np.full((120, 160, 3), index * 10, np.uint8))
    writer.release()
    return path


def test_template_needs_human_annotation_before_evaluation(video, tmp_path):
    output = tmp_path / "ref.json"
    document = annotation.make_template(video, output, tmp_path / "quadros", step=5)
    assert [item["frame"] for item in document["frames"]] == [0, 5, 10]
    assert all((tmp_path / "quadros" / item["image"]).is_file() for item in document["frames"])
    saved = json.loads(output.read_text())
    assert saved["video_sha256"] == document["video_sha256"]
    # Um quadro não anotado nunca vira "quadro sem pessoas".
    with pytest.raises(ValueError):
        validate_annotations(saved)
    with pytest.raises(ValueError, match="3 quadro"):
        annotation.check(output, video)
    with pytest.raises(ValueError, match="não sobrescreve"):
        annotation.make_template(video, output, tmp_path / "quadros", step=5)


def test_check_accepts_filled_reference_and_warns_about_gaps(video, tmp_path):
    output = tmp_path / "ref.json"
    annotation.make_template(video, output, tmp_path / "q", step=5)
    document = json.loads(output.read_text())
    for item in document["frames"]:
        item["people"] = [{"id": "pessoa-a", "box": [10, 10, 60, 110],
                           "vest": False, "helmet": True}]
    document["frames"][1]["people"] = []
    output.write_text(json.dumps(document))
    summary = annotation.check(output, video)
    assert summary["frames"] == 3 and summary["people_boxes"] == 2
    assert summary["vest"]["absent"] == 2 and summary["helmet"]["absent"] == 0
    assert any("sem capacete" in warning for warning in summary["warnings"])
    assert any("annotation_meta" in warning for warning in summary["warnings"])

    document["frames"][0]["people"][0]["box"] = [10, 10, 200, 110]
    output.write_text(json.dumps(document))
    with pytest.raises(ValueError, match="fora do vídeo"):
        annotation.check(output, video)


def test_check_rejects_other_video(video, tmp_path):
    output = tmp_path / "ref.json"
    annotation.make_template(video, output, tmp_path / "q", step=5)
    document = json.loads(output.read_text())
    for item in document["frames"]:
        item["people"] = []
    output.write_text(json.dumps(document))
    other = tmp_path / "outro.avi"
    other.write_bytes(video.read_bytes() + b"x")
    with pytest.raises(ValueError, match="SHA256"):
        annotation.check(output, other)


@pytest.fixture
def slow_service():
    state = {"tokens": [], "active": 0, "peak": 0, "lock": threading.Lock()}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.reply({"status": "ok", "gpu": "GPU de teste", "device": "cuda:0"})

        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length", "0")))
            state["tokens"].append(self.headers.get("Authorization"))
            with state["lock"]:
                state["active"] += 1
                state["peak"] = max(state["peak"], state["active"])
            time.sleep(0.05)
            with state["lock"]:
                state["active"] -= 1
            self.reply({"detections": [], "inference_ms": 12.5})

        def reply(self, payload):
            data = json.dumps(payload).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    state["url"] = f"http://127.0.0.1:{server.server_port}"
    yield state
    server.shutdown()
    server.server_close()


def test_remote_timing_records_raw_rows_without_secrets(video, slow_service):
    result = remote_timing.run(video, frames=8, step=1, imgsz=128, parallel=3, warmup=2,
                               max_dim=1280, timeout=5.0,
                               url=slow_service["url"], token="segredo-de-teste")
    rows = result["rows"]
    assert len(rows) == 8 and [row["sequence"] for row in rows] == list(range(8))
    assert sum(row["warmup"] for row in rows) == 2
    assert slow_service["peak"] > 1  # houve requisições simultâneas
    for row in rows:
        assert row["error"] is None and row["inference_ms"] == 12.5
        # Os tempos são aninhados, nunca somados.
        assert row["detect_call_ms"] >= row["request_ms"] >= 50
        assert row["jpeg_bytes"] > 0
    summary = result["summary"]
    assert summary["measured_ok"] == 6 and summary["inference_ms"]["median"] == 12.5
    assert summary["analyses_per_second"] > 0
    assert result["service"] == {"gpu": "GPU de teste", "device": "cuda:0"}
    encoded = json.dumps(result)
    assert "segredo-de-teste" not in encoded and slow_service["url"] not in encoded
    assert all(token == "Bearer segredo-de-teste" for token in slow_service["tokens"])


def test_remote_timing_cli_refuses_overwrite_and_missing_credentials(video, tmp_path, monkeypatch):
    import config

    monkeypatch.setattr(config, "KAGGLE_REMOTE_URL", "")
    monkeypatch.setattr(config, "KAGGLE_REMOTE_TOKEN", "")
    existing = tmp_path / "tempos.json"
    existing.write_text("{}")
    assert remote_timing.main(["--video", str(video), "--saida", str(existing)]) == 2
    assert existing.read_text() == "{}"
    assert remote_timing.main(["--video", str(video), "--saida", str(tmp_path / "novo.json")]) == 2
    assert not (tmp_path / "novo.json").exists()


def test_rerun_assigns_two_largest_boxes_left_to_right():
    from core.detector import Detection
    from evaluation.rerun import assign

    detections = [Detection((300, 0, 400, 300)),   # grande, à direita
                  Detection((10, 0, 30, 40)),       # pequena: extra
                  Detection((50, 0, 160, 320))]     # maior, à esquerda
    assert assign(detections) == {2: "esquerda", 0: "direita"}
    assert assign([Detection((0, 0, 10, 10))]) == {}


def test_rerun_comparison_counts_changed_verdicts():
    from evaluation.rerun import compare

    def row(frame, person, vest, score):
        return {"frame": frame, "person": person, "vest_score": score,
                "vest_raw": vest, "vest_stable": vest, "helmet_raw": True, "helmet_stable": True}

    historical = {"videos": {"v": {"sizes": {"768": {"rows": [
        row(0, "esquerda", False, 0.05), row(1, "esquerda", False, 0.08)]}}}}}
    current = {"videos": {"v": {"sizes": {"768": {"rows": [
        row(0, "esquerda", False, 0.06), row(1, "esquerda", True, 0.10),
        row(1, None, True, 0.5)]}}}}}
    result = compare(current, historical)["v/768"]
    assert result["paired_with_historical"] == 2
    assert result["verdicts_changed"]["vest_stable"] == 1
    assert abs(result["vest_score_abs_diff_max"] - 0.02) < 1e-9
