"""Regressões entre relógio da fonte, políticas por zona e estatísticas HTTP."""
import threading
import time
from argparse import Namespace

import numpy as np
import pytest

import config
import server
from core.detector import Detection
from core.playback import VideoFrame, motion_gray


@pytest.mark.parametrize('source_times,expected', [([5.0, 8.0], 3.0), ([None, None], 400.0)])
def test_pipeline_usa_relogio_da_fonte_e_inclui_zonas(monkeypatch, source_times, expected):
    frame = np.zeros((60, 80, 3), dtype=np.uint8)
    pipe = server.Pipeline('test.mp4')
    ready = threading.Event()
    ready.set()
    monkeypatch.setattr(server, '_model_ready', ready)
    monkeypatch.setattr(config, 'REQUIRE_GLOVES', False)
    monkeypatch.setattr(server, '_zones', [{
        'points': [[0, 0], [1, 0], [1, 1], [0, 1]], 'requires': ['gloves'],
    }])

    class Detector:
        def detect(self, image, imgsz=None):
            monkeypatch.setattr(server, '_running', False)
            return [Detection((10, 10, 40, 50), has_vest=True,
                              has_helmet=True, has_gloves=False)]

    monkeypatch.setattr(server, '_detector', Detector())
    for sequence, (capture_time, source_time) in enumerate(
            zip([100.0, 500.0], source_times, strict=True), 1):
        pipe._packet = VideoFrame(frame, motion_gray(frame), sequence, capture_time, 0,
                                  source_time)
        monkeypatch.setattr(server, '_running', True)
        pipe._detect_loop()
    stats = pipe.stats()
    assert stats['non_compliant'] == 1
    assert stats['ok'] == 0
    assert stats['people'][0]['zones'][0]['missing'] == ['LUVAS']
    assert stats['people'][0]['violation_seconds'] == expected


def test_stats_preservam_inconclusivo_sem_contar_ausencia():
    pipe = server.Pipeline('test.mp4')
    det = Detection((0, 0, 10, 20), has_vest=None, has_helmet=True,
                    vest_score=None, violation_seconds=2.5)
    pipe._detections = [det]
    from core.tracker import summarize
    pipe._counts = summarize([det])
    stats = pipe.stats()
    assert stats['unknown'] == 1
    assert stats['no_vest'] == 0
    assert stats['people'][0]['has_vest'] is None
    assert stats['people'][0]['vest_score'] is None
    assert stats['people'][0]['violation_seconds'] == 2.5


def test_remover_zonas_limpa_anotacoes_anteriores(monkeypatch):
    det = Detection((0, 0, 10, 20), has_vest=True, has_helmet=True,
                    zones=[{'missing': ['LUVAS']}])
    monkeypatch.setattr(server, '_zones', [])
    server._apply_zones([det], 100, 100)
    assert det.zones == []
    assert det.compliance_status is True


def test_encerramento_aguarda_workers_e_libera_espera_pelo_modelo(monkeypatch):
    monkeypatch.setattr(server, '_running', True)
    monkeypatch.setattr(server, '_pipelines', [])
    monkeypatch.setattr(server, '_model_ready', threading.Event())
    monkeypatch.setattr(server, '_detector', None)
    monkeypatch.setattr(server, '_load_model', lambda: None)
    monkeypatch.setattr(server, 'load_zones', lambda: [])
    monkeypatch.setattr(server, 'parse_args', lambda: Namespace(
        source=['0'], host='127.0.0.1', port=5091))
    released = []

    def capture_or_encode(self):
        while server._running:
            time.sleep(.001)
        released.append(True)

    monkeypatch.setattr(server.Pipeline, '_capture_loop', capture_or_encode)
    monkeypatch.setattr(server.Pipeline, '_encode_loop', capture_or_encode)
    monkeypatch.setattr(server.app, 'run', lambda **kwargs: None)
    assert server.main() == 0
    assert len(released) == 2
    assert all(not thread.is_alive() for thread in server._pipelines[0]._threads)
