"""Publicação no Kaggle: metadados privados, GPU anexada e nenhum envio redundante."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from integrations.kaggle.publish import publish
from tests.test_kaggle_bundle import project


class NotFound(Exception):
    response = SimpleNamespace(status_code=404)


class FakeApi:
    def __init__(self, exists=False, statuses=("ready",)):
        self.exists = exists
        self.statuses = list(statuses)
        self.calls = []
        self.uploaded = {}

    def get_config_value(self, name):
        return "aluno" if name == "username" else None

    def dataset_status(self, ref):
        if not self.exists:
            raise NotFound()
        return self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]

    def _upload(self, kind, folder):
        self.calls.append(kind)
        self.uploaded[kind] = sorted(path.name for path in Path(folder).iterdir())
        self.exists = True
        return SimpleNamespace(error=None)

    def dataset_create_new(self, folder, **kwargs):
        assert kwargs["public"] is False
        return self._upload("create", folder)

    def dataset_create_version(self, folder, notes, **kwargs):
        return self._upload("version", folder)

    def kernels_push(self, folder, no_run=False):
        self.calls.append("push")
        self.kernel_meta = json.loads((Path(folder) / "kernel-metadata.json").read_text())
        self.no_run = no_run
        return SimpleNamespace(error=None, invalid_dataset_sources=[])


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setattr("integrations.kaggle.create_bundle.metadata.version", lambda name: "8.4.173")
    return project(tmp_path)


def test_creates_private_dataset_and_saves_gpu_notebook_without_running(root, tmp_path):
    api = FakeApi()
    urls = publish(api, root, tmp_path / "out", sleep=lambda _: None)
    assert api.calls == ["create", "push"]
    assert api.uploaded["create"] == ["dataset-metadata.json", "sentinela-do-trabalhador-gpu.zip"]
    meta = json.loads((tmp_path / "out/dataset/dataset-metadata.json").read_text())
    assert meta["id"] == "aluno/sentinela-do-trabalhador-gpu"
    assert api.no_run is True
    assert api.kernel_meta["is_private"] is True
    assert api.kernel_meta["enable_gpu"] and api.kernel_meta["enable_internet"]
    assert api.kernel_meta["dataset_sources"] == ["aluno/sentinela-do-trabalhador-gpu"]
    assert urls["notebook"] == "https://www.kaggle.com/code/aluno/sentinela-do-trabalhador-gpu-service/edit"


def test_skips_unchanged_bundle_and_versions_changed_code(root, tmp_path):
    api = FakeApi()
    out = tmp_path / "out"
    publish(api, root, out, sleep=lambda _: None)
    publish(api, root, out, sleep=lambda _: None)
    assert api.calls == ["create", "push", "push"]
    (root / "core/detector.py").write_text("class SentinelaDetector: version = 2\n")
    publish(api, root, out, sleep=lambda _: None)
    assert api.calls[-2:] == ["version", "push"]


def test_waits_until_dataset_ready_and_reports_failure(root, tmp_path):
    api = FakeApi(statuses=("blobs_received", "ready"))
    api.dataset_create_new = lambda folder, **kw: (setattr(api, "exists", True), SimpleNamespace(error=None))[1]
    publish(api, root, tmp_path / "a", sleep=lambda _: None)

    failing = FakeApi(statuses=("failed",))
    with pytest.raises(RuntimeError, match="failed"):
        publish(failing, root, tmp_path / "b", sleep=lambda _: None)
    assert "push" not in failing.calls


def test_rejects_upload_error_and_other_http_errors(root, tmp_path):
    api = FakeApi()
    api.dataset_create_new = lambda folder, **kw: SimpleNamespace(error="slug em uso")
    with pytest.raises(RuntimeError, match="slug em uso"):
        publish(api, root, tmp_path / "out", sleep=lambda _: None)

    class Unauthorized(Exception):
        response = SimpleNamespace(status_code=401)

    denied = FakeApi()
    denied.dataset_status = lambda ref: (_ for _ in ()).throw(Unauthorized())
    with pytest.raises(Unauthorized):
        publish(denied, root, tmp_path / "out2", sleep=lambda _: None)
