"""Reprodução independente da inferência e propagação visual sem poses antigas."""
import cv2
import numpy as np
import pytest

from core.detector import Detection
from core.playback import AnalysisResult, MotionPreview, VideoFrame, motion_gray


def packet(image, sequence, timestamp, generation=0):
    return VideoFrame(image, motion_gray(image), sequence, timestamp, generation)


def test_late_result_replays_movement_through_frame_history():
    rng = np.random.default_rng(10)
    image = rng.integers(0, 255, (160, 200, 3), dtype=np.uint8)
    first = packet(image, 1, 0)
    second = packet(cv2.warpAffine(image, np.float32([[1, 0, 3], [0, 1, 2]]), (200, 160)), 2, .04)
    third = packet(cv2.warpAffine(image, np.float32([[1, 0, 6], [0, 1, 4]]), (200, 160)), 3, .08)
    det = Detection((30, 30, 130, 130), keypoints=[(60, 60, .9), (80, 80, .9), (90, 100, .9)])
    result = AnalysisResult(first, [det], {}, 4)
    preview = MotionPreview()
    moved = preview.update(third, result, [first, second, third])
    assert len(moved) == 1
    assert moved[0].box == pytest.approx((36, 34, 136, 134), abs=1)
    assert det.box == (30, 30, 130, 130)


@pytest.mark.parametrize('sequence,timestamp,generation', [(4, .04, 0), (2, 2, 0), (2, .04, 1)])
def test_missing_history_expired_or_other_video_hides_pose(sequence, timestamp, generation):
    image = np.zeros((80, 80, 3), dtype=np.uint8)
    first = packet(image, 1, 0)
    current = packet(image, sequence, timestamp, generation)
    result = AnalysisResult(first, [Detection((10, 10, 60, 60))], {}, 1)
    assert MotionPreview().update(current, result, [current]) == []


def test_realtime_capture_does_not_wait_for_detector_and_subtracts_decode_time(monkeypatch, tmp_path):
    import server

    source = tmp_path / 'video.mp4'
    source.touch()
    pipe = server.Pipeline(str(source))
    pipe._frame_consumed.clear()  # IA ainda ocupada
    now = [0.0]
    reads = []

    class Capture:
        fps = 25

        def __init__(self, *args, **kwargs):
            pass

        def read(self):
            reads.append(now[0])
            if len(reads) == 2:
                monkeypatch.setattr(server, '_running', False)
                return False, None
            now[0] += .015  # custo de decodificação
            return True, np.zeros((48, 64, 3), dtype=np.uint8)

        def release(self):
            pass

    monkeypatch.setattr(server, 'VideoCapture', Capture)
    monkeypatch.setattr(server, '_running', True)
    monkeypatch.setattr(server.time, 'perf_counter', lambda: now[0])
    monkeypatch.setattr(server.time, 'sleep', lambda duration: now.__setitem__(0, now[0] + duration))
    pipe._capture_loop()
    # Espera só os 25 ms restantes de cada intervalo de 40 ms.
    assert reads == pytest.approx([0.0, .04])


def test_playback_mode_switches_without_restart(monkeypatch):
    import server

    pipe = server.Pipeline('test.mp4')
    monkeypatch.setattr(server, '_pipelines', [pipe])
    client = server.app.test_client()
    assert client.get('/api/playback').json == {'mode': 'realtime'}
    pipe._frame_consumed.clear()
    response = client.post('/api/playback', json={'mode': 'analysis'})
    assert response.status_code == 200
    assert pipe.playback_mode == 'analysis'
    assert pipe._frame_consumed.is_set()
    assert client.post('/api/playback', json={'mode': 'invalid'}).status_code == 400
    assert client.post('/api/playback', json=[]).status_code == 400
    assert pipe.playback_mode == 'analysis'
    assert client.post('/api/playback', json={'mode': 'realtime'}).status_code == 200
