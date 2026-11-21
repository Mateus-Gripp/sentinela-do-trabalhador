"""Métricas devem revelar pessoas perdidas, abstenções e falsos alertas extras."""

import json

import pytest

from evaluation.evaluate import (
    DEFAULT_CONFIG,
    ROOT,
    Accumulator,
    evaluate_video,
    historical_summary,
    main,
    match_boxes,
    read_json,
    sha256,
    validate_annotations,
)


def person(x, vest=False, helmet=True):
    return {"id": f"p-{x}", "box": [x, 0, x + 10, 20],
            "vest": vest, "helmet": helmet}


def test_historical_evidence_retains_errors_and_undefined_helmet_recall():
    historical = ROOT / "results/historical"
    manifest = read_json(historical / "manifest.json")
    for name, metadata in manifest["files"].items():
        assert sha256(historical / name) == metadata["sha256"]
    result = historical_summary(read_json(historical / "avaliacao.json"))
    vest = result["automatic_selection_conditional"]["vest"]
    assert [vest[key] for key in ("TP", "FP", "FN", "TN")] == [211, 0, 0, 527]
    assert result["automatic_selection_conditional"]["helmet"]["recall_absence_classified"] is None
    assert result["sample"] == {"videos": 2, "people": 4, "analyzed_frames": 369}
    counts = {(row["video"], row["imgsz"]): (
        row["frames_with_extra_detections"], row["frames_with_false_alert_on_extras"])
        for row in result["configurations"]}
    assert counts == {("galpao", 768): (8, 0), ("galpao", 1280): (2, 2),
                      ("obra", 768): (13, 13), ("obra", 1280): (4, 2)}


def test_end_to_end_recall_includes_lost_people_and_abstentions():
    accumulator = Accumulator()
    truths = [person(0), person(100), person(200), person(400), person(500, vest=None)]
    predictions = [person(0, vest=True), person(200, vest=None), person(300),
                   person(400), person(500)]
    accumulator.add_frame(truths, predictions, 0.5)
    result = accumulator.result()
    assert result["detection"]["matched"] == 4
    assert result["detection"]["missed"] == 1
    assert result["detection"]["extras"] == 1
    conditional = result["conditional_on_matched_person"]["vest"]
    assert conditional["TP"] == 1
    assert conditional["FN"] == 1
    assert conditional["abstained"] == 1
    assert conditional["unlabeled"] == 1
    absence = result["end_to_end_absence"]["vest"]
    assert (absence["TP"], absence["FP"], absence["FN"]) == (1, 1, 3)
    assert absence["recall_absence"] == 0.25
    assert absence["precision_absence"] == 0.5
    assert absence["absent_person_missed"] == 1
    assert absence["absent_equipment_unassessed"] == 1
    assert absence["unscored_alerts"] == 1


def test_matching_uses_boxes_instead_of_labels_or_left_right_order():
    truths = [person(0, vest=True), person(100, vest=False)]
    predictions = [person(100, vest=True), person(0, vest=False), person(300)]
    matches, missed, extras = match_boxes(truths, predictions, 0.5)
    assert set(matches) == {(0, 1), (1, 0)}
    assert missed == []
    assert extras == [2]


@pytest.mark.parametrize("document", [
    [],
    {"schema_version": 1, "frames": []},
    {"schema_version": 1, "frames": [{"frame": True, "people": []}]},
    {"schema_version": 1, "frames": [{"frame": 0, "people": [person(0), person(0)]}]},
    {"schema_version": 1, "frames": [{"frame": 0, "people": [person(0, vest="false")]}]},
    {"schema_version": 1, "frames": [{"frame": 0, "people": [person(float("nan"))]}]},
])
def test_rejects_ambiguous_or_invalid_human_references(document):
    with pytest.raises(ValueError):
        validate_annotations(document)


def test_empty_annotated_frame_counts_extra_as_false_alert():
    accumulator = Accumulator()
    accumulator.add_frame([], [person(0)], 0.5)
    result = accumulator.result()
    assert result["detection"]["precision"] == 0
    assert result["detection"]["recall"] is None
    assert result["end_to_end_absence"]["vest"]["FP"] == 1
    assert result["end_to_end_absence"]["vest"]["recall_absence"] is None


def test_evaluation_rescales_boxes_and_records_inputs_without_downloading(monkeypatch, tmp_path):
    import cv2
    import numpy as np

    import config
    import core.detector

    video = tmp_path / "video.avi"
    writer = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"MJPG"), 10, (64, 48))
    assert writer.isOpened()
    for _ in range(2):
        writer.write(np.zeros((48, 64, 3), dtype=np.uint8))
    writer.release()
    annotation = tmp_path / "annotations.json"
    annotation.write_text(json.dumps({"schema_version": 1, "video_sha256": sha256(video),
                                    "frames": [{"frame": i, "people": [
                                        {"id": "p", "box": [8, 8, 24, 40],
                                         "vest": False, "helmet": True}]} for i in range(2)]}))
    model = tmp_path / "local-model.pt"
    model.write_bytes(b"test-only-model-placeholder")
    for key in read_json(DEFAULT_CONFIG):
        monkeypatch.setattr(config, key, getattr(config, key))

    class Detector:
        def __init__(self, **kwargs):
            assert kwargs["model_path"] == str(model)
            assert kwargs["device"] == "cpu"

        def detect(self, frame):
            assert frame.shape[:2] == (24, 32)
            return [core.detector.Detection((4, 4, 12, 20), has_vest=False, has_helmet=True)]

    monkeypatch.setattr(core.detector, "SentinelaDetector", Detector)
    result = evaluate_video(video, annotation, model, DEFAULT_CONFIG, 768, 32, 0.5)
    assert result["results"]["stable"]["detection"]["recall"] == 1
    assert result["results"]["raw"]["end_to_end_absence"]["vest"]["TP"] == 2
    assert result["rows"][0]["stable"][0]["box"] == [8, 8, 24, 40]
    assert result["inputs"]["model"]["sha256"] == sha256(model)
    assert result["config"]["CONF_THRESH"] == 0.2
    assert "KAGGLE_REMOTE_TOKEN" not in result["config"]
    assert "core/detector.py" in result["environment"]["source_sha256"]


def test_cli_never_overwrites_input(tmp_path):
    source = tmp_path / "preserve.json"
    source.write_text("{}")
    assert main(["historical", "--input", str(source), "--output", str(source)]) == 2
    assert source.read_text() == "{}"
