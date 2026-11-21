"""Rotulos do overlay: duracao por pessoa, sem atribuir tempo a um EPI."""

import re

import numpy as np
import pytest

import config
import core.overlay as overlay
from core.detector import Detection
from core.tracker import Tracker


def capture_labels(monkeypatch):
    calls = []
    monkeypatch.setattr(overlay, "draw_label",
                        lambda img, text, x, y, *args, **kwargs: calls.append((text, x, y)))
    return calls


def vest_to_helmet_transition():
    """Reproducao: colete ausente ate t=11, capacete ausente estavel desde t=9."""
    tracker = Tracker()
    history = []
    for t in range(14):
        det = tracker.update([Detection((10, 10, 100, 200),
                                        has_vest=t >= 10, has_helmet=t < 6)],
                             timestamp=float(t))[0]
        history.append((t, det.has_vest, det.has_helmet, det.compliance_status))
    return det, history


def test_transition_keeps_one_global_person_timer(monkeypatch):
    monkeypatch.setattr(config, "STABILIZE_WINDOW", 6)
    monkeypatch.setattr(config, "STABILIZE_RATIO", 0.40)
    monkeypatch.setattr(config, "REQUIRE_GLOVES", False)
    det, history = vest_to_helmet_transition()

    # Nao houve analise conforme entre a ausencia do colete e a do capacete.
    assert all(status is False for _, _, _, status in history)
    helmet_missing_since = next(t for t, _, helmet, _ in history if helmet is False)
    vest_ok_since = next(t for t, vest, _, _ in history if vest is True)
    assert helmet_missing_since == 9
    assert vest_ok_since == 12
    assert det.has_vest is True and det.has_helmet is False
    # Contrato da API preservado: cronometro global da pessoa.
    assert det.violation_seconds == 13.0
    assert det.violation_frames == 14


def test_overlay_does_not_attribute_person_time_to_helmet(monkeypatch):
    monkeypatch.setattr(config, "STABILIZE_WINDOW", 6)
    monkeypatch.setattr(config, "STABILIZE_RATIO", 0.40)
    monkeypatch.setattr(config, "REQUIRE_GLOVES", False)
    det, _ = vest_to_helmet_transition()
    det.helmet_roi = (30, 60, 80, 90)
    calls = capture_labels(monkeypatch)
    overlay.draw_detections(np.zeros((360, 640, 3), np.uint8), [det], 12, 640)
    texts = [text for text, _, _ in calls]

    assert "SEM CAPACETE" in texts
    assert "SEM CAPACETE 13s" not in " ".join(texts)
    # Nenhum rotulo de EPI carrega segundos.
    for text in texts:
        if re.search(r"\d+s\b", text):
            assert text.startswith("PESSOA NAO CONFORME")
    assert "PESSOA NAO CONFORME: 13s" in texts


@pytest.mark.parametrize("seconds, status, expected", [
    (0.4, False, None),
    (5.0, False, "PESSOA NAO CONFORME: 5s"),
    (5.0, None, None),
])
def test_duration_label_only_for_non_compliant_person(seconds, status, expected):
    det = Detection((10, 10, 100, 200), has_vest=status, has_helmet=True,
                    violation_seconds=seconds)
    assert overlay.violation_duration_label(det) == expected


def rects_overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


@pytest.mark.parametrize("box, helmet_roi", [
    ((5, 5, 90, 200), (15, 5, 70, 40)),            # topo esquerdo
    ((540, 40, 636, 300), (560, 40, 620, 80)),      # borda direita
    ((200, 280, 300, 358), (220, 280, 280, 300)),   # rente a base
    ((250, 150, 340, 340), None),                   # sem recorte da cabeca
])
def test_label_stack_fits_frame_without_overlap(monkeypatch, box, helmet_roi):
    monkeypatch.setattr(config, "REQUIRE_GLOVES", False)
    det = Detection(box, has_vest=False, has_helmet=False, has_gloves=False,
                    helmet_roi=helmet_roi, violation_seconds=1234.0)
    calls = capture_labels(monkeypatch)
    height, width = 360, 640
    overlay.draw_detections(np.zeros((height, width + 50, 3), np.uint8), [det], 12, width)

    assert len(calls) == 4
    rects = [overlay.label_rect(text, x, y) for text, x, y in calls]
    for rect in rects:
        assert rect[0] >= 0 and rect[2] <= width
        assert rect[1] >= overlay.LABEL_MIN_TOP - 1 and rect[3] <= height
    for i, first in enumerate(rects):
        for second in rects[i + 1:]:
            assert not rects_overlap(first, second)
