"""Regressoes de observabilidade, conformidade por zona e transporte de estados."""

from dataclasses import asdict
from types import SimpleNamespace

import numpy as np
import pytest

import config
import core.detector as detector_module
from core.detector import Detection, SentinelaDetector, helmet_coverage, vest_coverage
from core.remote import _detection
from core.zones import person_zone_violations


@pytest.mark.parametrize("coverage", [vest_coverage, helmet_coverage])
@pytest.mark.parametrize("roi", [None, (5, 5, 5, 10), (0, 0, 2, 2),
                                 (-1, 0, 10, 10), (0, 0, 40, 10)])
def test_unavailable_region_has_no_coverage(coverage, roi):
    frame = np.zeros((30, 30, 3), np.uint8)
    assert coverage(frame, roi) is None


@pytest.mark.parametrize("coverage", [vest_coverage, helmet_coverage])
def test_visible_region_without_target_appearance_is_zero(coverage):
    frame = np.full((30, 30, 3), 80, np.uint8)
    assert coverage(frame, (2, 2, 28, 28)) == 0.0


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


def test_detector_preserves_unavailable_equipment_instead_of_reporting_absence(monkeypatch):
    boxes = Boxes(cls=Array([0]), xyxy=Array([[10, 10, 40, 70]]), conf=Array([.9]))
    result = SimpleNamespace(boxes=boxes, keypoints=None)
    detector = SentinelaDetector.__new__(SentinelaDetector)
    detector.model = lambda *args, **kwargs: [result]
    detector.imgsz = 768
    detector.device = "cpu"
    monkeypatch.setattr(config, "TORCH_THREADS", 0)
    monkeypatch.setattr(detector_module, "vest_roi", lambda *args: (1, 1, 2, 2))
    monkeypatch.setattr(detector_module, "helmet_roi", lambda *args: (1, 1, 2, 2))
    det, = detector.detect(np.zeros((100, 100, 3), np.uint8))
    assert det.has_vest is None and det.has_helmet is None
    assert det.vest_score is None and det.helmet_score is None
    assert det.compliance_status is None


@pytest.mark.parametrize(("near_ratio", "expected_setting"), [
    (.5, "INPUT_SIZE"), (.3, "INPUT_SIZE_NEAR"),
])
def test_automatic_resolution_respects_configured_scene_threshold(
        monkeypatch, near_ratio, expected_setting):
    class Capture:
        def set(self, *args):
            pass

        def read(self):
            return True, np.zeros((100, 100, 3), np.uint8)

    boxes = Boxes(cls=Array([0]), xyxy=Array([[10, 10, 30, 50]]))

    def model(*args, **kwargs):
        return [SimpleNamespace(boxes=boxes)]

    monkeypatch.setattr(config, "NEAR_SCENE_RATIO", near_ratio)
    size, median = detector_module.pick_input_size(model, Capture(), 10, 100)
    assert median == .4
    assert size == getattr(config, expected_setting)


@pytest.mark.parametrize(("vest", "helmet", "expected"), [
    (True, True, True), (None, True, None), (True, None, None),
    (False, None, False), (None, False, False),
])
def test_global_equipment_distinguishes_pending_and_missing(monkeypatch, vest, helmet, expected):
    monkeypatch.setattr(config, "REQUIRE_GLOVES", False)
    det = Detection((10, 10, 30, 40), has_vest=vest, has_helmet=helmet)
    assert det.compliance_status is expected


@pytest.mark.parametrize(("gloves", "expected"), [(True, True), (None, None), (False, False)])
def test_zone_requirement_participates_in_general_compliance(monkeypatch, gloves, expected):
    monkeypatch.setattr(config, "REQUIRE_GLOVES", False)
    det = Detection((10, 10, 30, 40), has_vest=True, has_helmet=True, has_gloves=gloves)
    zone = {"points": [[0, 0], [1, 0], [1, 1], [0, 1]], "requires": ["gloves"]}
    det.zones = person_zone_violations(det, [zone], 100, 100)
    assert det.compliance_status is expected


def test_zone_unknown_equipment_is_pending_not_missing():
    det = Detection((10, 10, 30, 40), has_vest=None, has_helmet=None)
    zone = {"points": [[0, 0], [1, 0], [1, 1], [0, 1]],
            "requires": ["vest", "helmet"]}
    violation, = person_zone_violations(det, [zone], 100, 100)
    assert violation["missing"] == []
    assert violation["unknown"] == ["COLETE", "CAPACETE"]


def test_zone_absence_precedes_unknown_global_equipment(monkeypatch):
    monkeypatch.setattr(config, "REQUIRE_GLOVES", False)
    det = Detection((10, 10, 30, 40), has_vest=None, has_helmet=True,
                    zones=[{"missing": ["LUVAS"], "unknown": []}])
    assert det.compliance_status is False


def test_remote_contract_keeps_null_scores_and_resets_remote_history():
    original = Detection((1, 2, 30, 40), has_vest=None, has_helmet=None,
                         vest_score=None, helmet_score=None,
                         violation_seconds=20.0, track_id=99)
    payload = asdict(original)
    payload["box"] = list(payload["box"])
    actual = _detection(payload)
    assert actual.has_vest is None and actual.has_helmet is None
    assert actual.vest_score is None and actual.helmet_score is None
    assert actual.violation_seconds == 0.0 and actual.track_id == -1


@pytest.mark.parametrize("key", ["has_vest", "has_helmet"])
def test_remote_contract_still_requires_equipment_fields(key):
    payload = {"box": [1, 2, 30, 40], "has_vest": None, "has_helmet": None}
    del payload[key]
    with pytest.raises(ValueError, match="veredito"):
        _detection(payload)


def test_overlay_never_labels_unknown_equipment_as_missing(monkeypatch):
    import core.overlay as overlay

    labels = []
    monkeypatch.setattr(overlay, "draw_label", lambda image, text, *args, **kwargs:
                        labels.append(text))
    monkeypatch.setattr(overlay, "draw_missing_helmet", lambda *args:
                        pytest.fail("unknown head must not be marked as missing helmet"))
    det = Detection((10, 30, 80, 180), has_vest=None, has_helmet=None,
                    helmet_roi=(20, 30, 60, 45))
    overlay.draw_detections(np.zeros((220, 320, 3), np.uint8), [det], 12, 320)
    assert "CAPACETE: NAO AVALIADO" in labels
    assert "COLETE: NAO AVALIADO" in labels
    assert not any(label.startswith("SEM ") for label in labels)
