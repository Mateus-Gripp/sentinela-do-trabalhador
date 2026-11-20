"""Troca de processamento na interface e transporte HTTP até o serviço remoto."""
import json
import threading

import numpy as np
import pytest
from werkzeug.serving import make_server

import config
import server
from core.detector import Detection
from core.remote import RemoteDetector
from integrations.kaggle.service import create_app


@pytest.fixture
def inference_state(monkeypatch, tmp_path):
    class Local:
        imgsz = 768

    local = Local()
    monkeypatch.setattr(server, '_local_detector', local)
    monkeypatch.setattr(server, '_detector', local)
    monkeypatch.setattr(server, '_backend_info', {})
    monkeypatch.setattr(server, '_backend_revision', 0)
    monkeypatch.setattr(server, '_model_ready', threading.Event())
    monkeypatch.setattr(server, '_pipelines', [server.Pipeline('selected.mp4')])
    monkeypatch.setattr(config, 'INFERENCE_PROVIDER', 'local')
    monkeypatch.setattr(config, 'KAGGLE_REMOTE_URL', '')
    monkeypatch.setattr(config, 'KAGGLE_REMOTE_TOKEN', '')
    monkeypatch.setattr(config, 'LOCAL_SETTINGS', tmp_path / 'settings_local.json')
    return local


def test_live_gpu_activation_and_return_to_local(inference_state):
    class GPU:
        imgsz = 1280
        device = 'cuda:0'
        gpu_name = 'GPU de teste'

        def detect(self, frame, imgsz=None):
            assert frame.shape == (80, 100, 3)
            assert imgsz == 768
            return [Detection((10, 10, 40, 70), has_vest=True, has_helmet=True)]

    token = 'test-only-notebook-token-12345678'
    http = make_server('127.0.0.1', 0, create_app(GPU(), token), threaded=True)
    thread = threading.Thread(target=http.serve_forever, daemon=True)
    thread.start()
    url = f'http://127.0.0.1:{http.server_port}'
    payload = {'provider': 'kaggle', 'url': url, 'token': token}
    client = server.app.test_client()
    try:
        response = client.post('/api/inference/test', json=payload)
        assert response.status_code == 200
        assert response.json['device'] == 'cuda:0'
        assert server._detector is inference_state  # testar não ativa nem persiste
        assert not config.LOCAL_SETTINGS.exists()

        frame = np.zeros((80, 100, 3), dtype=np.uint8)
        server._pipelines[0]._frame = frame
        response = client.post('/api/inference', json=payload)
        assert response.status_code == 200
        assert response.json['provider'] == 'kaggle'
        assert token not in response.text
        assert isinstance(server._detector, RemoteDetector)
        assert server._pipelines[0]._frame is frame  # vídeo continua carregado
        detections = server._detector.detect(frame, imgsz=768)
        assert detections[0].has_vest and detections[0].has_helmet
        assert detections[0].box == (10, 10, 40, 70)
        assert server._backend_revision == 1

        saved = json.loads(config.LOCAL_SETTINGS.read_text())
        assert saved['KAGGLE_REMOTE_TOKEN'] == token
        assert config.LOCAL_SETTINGS.stat().st_mode & 0o777 == 0o600
        assert token not in client.get('/api/inference').text
        assert token not in client.get('/api/settings').text
        assert token not in client.get('/health').text
        assert client.post('/api/inference/test', json={'url': url, 'token': ''}).status_code == 200

        response = client.post('/api/inference', json={'provider': 'local'})
        assert response.status_code == 200
        assert response.json['provider'] == 'local'
        assert server._detector is inference_state
    finally:
        http.shutdown()
        http.server_close()
        thread.join(timeout=3)


def test_bad_connection_keeps_current_backend_and_settings(inference_state, monkeypatch):
    class Unavailable:
        def __init__(self, *args, **kwargs):
            pass

        def health(self):
            raise RuntimeError('Notebook indisponível.')

    monkeypatch.setattr(server, 'RemoteDetector', Unavailable)
    response = server.app.test_client().post('/api/inference', json={
        'provider': 'kaggle', 'url': 'https://test.invalid', 'token': 'test-notebook-token',
    })
    assert response.status_code == 502
    assert server._detector is inference_state
    assert config.INFERENCE_PROVIDER == 'local'
    assert not config.LOCAL_SETTINGS.exists()


@pytest.mark.parametrize('payload', [[], {}, {'provider': []}, {'provider': 'other'}])
def test_invalid_backend_payload_is_json(inference_state, payload):
    response = server.app.test_client().post('/api/inference', json=payload)
    assert response.status_code == 400
    assert response.json['error']


def test_cpu_notebook_is_not_accepted_as_gpu(inference_state, monkeypatch):
    class CPUService:
        def __init__(self, *args, **kwargs):
            pass

        def health(self):
            return {'status': 'ok', 'device': 'cpu'}

    monkeypatch.setattr(server, 'RemoteDetector', CPUService)
    response = server.app.test_client().post('/api/inference/test', json={
        'url': 'https://test.invalid', 'token': 'test-token',
    })
    assert response.status_code == 400
    assert server._detector is inference_state


def test_persistence_preserves_other_local_settings(inference_state):
    config.LOCAL_SETTINGS.write_text(json.dumps({'CONF_THRESH': .25, 'INPUT_SIZE': 896}))
    response = server.app.test_client().post('/api/inference', json={'provider': 'local'})
    assert response.status_code == 200
    assert json.loads(config.LOCAL_SETTINGS.read_text()) == {
        'CONF_THRESH': .25, 'INPUT_SIZE': 896, 'INFERENCE_PROVIDER': 'local',
    }
