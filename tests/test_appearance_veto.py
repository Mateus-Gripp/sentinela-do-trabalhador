"""O classificador aprendido so pode vetar um "presente" da regra de cor."""

from types import SimpleNamespace

import numpy as np
import pytest

import config
import core.detector as detector_module
from core.appearance import AppearanceClassifier, square_crop
from core.detector import SentinelaDetector


class Array:
    def __init__(self, value):
        self.value = np.asarray(value)

    def __len__(self):
        return len(self.value)

    def cpu(self):
        return self

    def numpy(self):
        return self.value


class Boxes(SimpleNamespace):
    def __len__(self):
        return len(self.xyxy)


class FakeNet:
    def __init__(self, helmet, vest):
        self.helmet, self.vest = helmet, vest

    def helmet_prob(self, frame, head, frontal=True):
        return self.helmet if frontal else self.side

    side = None

    def vest_prob(self, frame, roi):
        return self.vest


def _detect(monkeypatch, vest_cov, helmet_cov, net, face=True):
    boxes = Boxes(cls=Array([0]), xyxy=Array([[10, 10, 60, 90]]), conf=Array([.9]))
    detector = SentinelaDetector.__new__(SentinelaDetector)
    detector.model = lambda *a, **k: [SimpleNamespace(boxes=boxes, keypoints=None)]
    detector.imgsz, detector.device, detector.appearance = 768, "cpu", net
    monkeypatch.setattr(config, "TORCH_THREADS", 0)
    monkeypatch.setattr(detector_module, "vest_coverage", lambda *a: vest_cov)
    monkeypatch.setattr(detector_module, "helmet_coverage", lambda *a: helmet_cov)
    monkeypatch.setattr(detector_module, "_face_visible", lambda kps: face)
    det, = detector.detect(np.zeros((120, 120, 3), np.uint8))
    return det


@pytest.mark.parametrize("p, expected", [(0.05, False), (0.10, True), (0.9, True), (None, True)])
def test_confident_negative_vetoes_color_positive(monkeypatch, p, expected):
    det = _detect(monkeypatch, 0.5, 0.5, FakeNet(p, p))
    assert det.has_helmet is expected and det.has_vest is expected


def test_head_without_face_uses_the_side_network(monkeypatch):
    net = FakeNet(0.01, 0.01)
    det = _detect(monkeypatch, 0.5, 0.5, net, face=False)
    assert det.has_helmet is True and det.has_vest is False  # sem rede de lado: nao julga
    net.side = 0.01
    det = _detect(monkeypatch, 0.5, 0.5, net, face=False)
    assert det.has_helmet is False


def test_face_visible_requires_nose_and_both_eyes():
    from core.detector import _face_visible
    hidden = [(0.0, 0.0, 0.0)] * 17
    front = [(50, 20, .9), (45, 15, .8), (55, 15, .8)] + hidden[3:]
    one_eye = [(50, 20, .9), (45, 15, .8), (55, 15, .2)] + hidden[3:]
    assert _face_visible(front)
    assert not _face_visible(one_eye)
    assert not _face_visible(None)


def test_network_never_creates_equipment_the_color_rule_rejected(monkeypatch):
    det = _detect(monkeypatch, 0.0, 0.0, FakeNet(0.99, 0.99))
    assert det.has_helmet is False and det.has_vest is False


def test_without_network_color_rule_decides(monkeypatch):
    det = _detect(monkeypatch, 0.5, 0.0, None)
    assert det.has_vest is True and det.has_helmet is False


def test_missing_weights_disable_network(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "APPEARANCE_HEAD_WEIGHTS", tmp_path / "nao_existe.pt")
    assert AppearanceClassifier.load() is None
    monkeypatch.setattr(config, "APPEARANCE_NET", False)
    assert AppearanceClassifier.load() is None


def test_square_crop_has_fixed_size_and_handles_borders():
    frame = np.zeros((50, 50, 3), np.uint8)
    assert square_crop(frame, -10, -10, 30, 30, 0.1).shape == (96, 96, 3)
    assert square_crop(frame, 0, 0, 5, 5, 0.0) is None
