"""Fluxo óptico deve mover a pose sem alterar resultados já publicados."""

import cv2
import numpy as np

from core.detector import Detection
from core.motion import propagate_detections


def scene():
    rng = np.random.default_rng(10)
    image = np.zeros((120, 160), dtype=np.uint8)
    image[20:100, 30:75] = rng.integers(0, 256, (80, 45), dtype=np.uint8)
    keypoints = [(float(x * 2), float(y * 2), .9)
                 for y in (30, 50, 70, 90) for x in (40, 50, 60)]
    det = Detection(box=(60, 40, 150, 200), keypoints=keypoints,
                    vest_roi=(70, 65, 130, 130), helmet_roi=(70, 40, 100, 60),
                    glove_rois=[(70, 110, 80, 120), None], track_id=4,
                    has_vest=True, has_helmet=True)
    return image, det


def test_translation_moves_keypoints_boxes_and_rois_without_mutation():
    old, det = scene()
    current = cv2.warpAffine(old, np.float32([[1, 0, 6], [0, 1, 4]]), (160, 120))
    original_points = list(det.keypoints)
    result = propagate_detections([det], old, current, .5)
    assert len(result) == 1
    moved = result[0]
    assert moved is not det
    assert np.allclose(moved.box, (72, 48, 162, 208), atol=1)
    assert np.allclose(moved.vest_roi, (82, 73, 142, 138), atol=1)
    assert np.allclose(moved.helmet_roi, (82, 48, 112, 68), atol=1)
    assert np.allclose(moved.glove_rois[0], (82, 118, 92, 128), atol=1)
    assert moved.glove_rois[1] is None
    assert moved.track_id == 4 and moved.has_vest and moved.has_helmet
    tracked = [(point, original) for point, original in zip(moved.keypoints, original_points, strict=True)
               if point[2] > 0]
    assert len(tracked) >= 8
    for point, original in tracked:
        assert np.allclose(point[:2], np.asarray(original[:2]) + (12, 8), atol=1)
    assert det.keypoints == original_points
    assert det.box == (60, 40, 150, 200)
    assert det.glove_rois == [(70, 110, 80, 120), None]


def test_blank_or_unrelated_frames_do_not_leave_old_skeleton():
    old, det = scene()
    assert propagate_detections([det], old, np.zeros_like(old), .5) == []
    rng = np.random.default_rng(44)
    unrelated = rng.integers(0, 256, old.shape, dtype=np.uint8)
    assert propagate_detections([det], old, unrelated, .5) == []
    blank = np.zeros_like(old)
    assert propagate_detections([det], blank, blank, .5) == []


def test_mismatched_frames_or_invalid_scale_are_discarded():
    old, det = scene()
    assert propagate_detections([det], old, old[:100], .5) == []
    assert propagate_detections([det], old, old, 0) == []
    assert propagate_detections([det], None, old, .5) == []


def test_textured_box_can_track_without_keypoints():
    old, det = scene()
    det.keypoints = None
    current = cv2.warpAffine(old, np.float32([[1, 0, 5], [0, 1, 0]]), (160, 120))
    result = propagate_detections([det], old, current, .5)
    assert len(result) == 1
    assert np.allclose(result[0].box, (70, 40, 160, 200), atol=1)
    assert result[0].keypoints is None


def test_lost_keypoint_is_hidden_while_other_points_keep_tracking(monkeypatch):
    old, det = scene()
    det.keypoints.append((0.0, 0.0, .1))
    current = cv2.warpAffine(old, np.float32([[1, 0, 3], [0, 1, 0]]), (160, 120))
    original_lk = cv2.calcOpticalFlowPyrLK

    def lose_first(*args, **kwargs):
        points, status, errors = original_lk(*args, **kwargs)
        status[0] = 0
        return points, status, errors

    monkeypatch.setattr(cv2, 'calcOpticalFlowPyrLK', lose_first)
    result = propagate_detections([det], old, current, .5)
    assert len(result) == 1
    assert result[0].keypoints[0][2] == 0
    assert result[0].keypoints[-1] == (0.0, 0.0, .1)
    assert det.keypoints[0][2] == .9
