"""Estados de luvas, recortes e integracao, sem baixar ou executar pesos YOLO."""
import cv2
import numpy as np
import pytest

import config
from core.detector import (
    ELBOW_L,
    WRIST_L,
    Detection,
    assess_gloves,
    glove_coverage,
    glove_pair_status,
    glove_roi,
)
from core.overlay import draw_detections, draw_sidebar, make_canvas
from core.tracker import Tracker, summarize
from core.zones import person_zone_violations

BOX = (50, 30, 250, 430)


def scene():
    frame = np.full((480, 320, 3), 100, dtype=np.uint8)
    kps = [(0, 0, 0)] * 17
    kps[7], kps[9] = (100, 180, .95), (100, 230, .95)
    kps[8], kps[10] = (200, 180, .95), (200, 230, .95)
    return frame, kps


def fill_hsv(frame, roi, color):
    x1, y1, x2, y2 = roi
    bgr = cv2.cvtColor(np.uint8([[color]]), cv2.COLOR_HSV2BGR)[0, 0]
    frame[y1:y2, x1:x2] = bgr


@pytest.mark.parametrize(('color', 'state'), [
    ((110, 200, 200), True),  # azul configurado
    ((15, 100, 200), False),  # pele visivel no recorte
    ((60, 200, 200), None),   # verde inconclusivo, nao ausencia
    ((0, 0, 20), None),      # sombra/objeto escuro
])
def test_native_hand_patch_states(color, state):
    frame, kps = scene()
    roi = glove_roi(BOX, kps, ELBOW_L, WRIST_L, 320, 480)
    fill_hsv(frame, roi, color)
    actual, score = glove_coverage(frame, roi)
    assert actual is state
    assert 0 <= score <= 1
    if state is True:
        assert score > .90


def test_color_can_be_configured(monkeypatch):
    monkeypatch.setattr(config, 'GLOVE_HSV', [[[45, 80, 50], [85, 255, 255]]])
    frame, kps = scene()
    roi = glove_roi(BOX, kps, ELBOW_L, WRIST_L, 320, 480)
    fill_hsv(frame, roi, (60, 200, 200))
    assert glove_coverage(frame, roi)[0] is True


def test_blue_outside_hand_does_not_count():
    frame, kps = scene()
    fill_hsv(frame, (50, 50, 250, 140), (110, 200, 200))
    state, _, _, _ = assess_gloves(frame, BOX, kps)
    assert state is None


def test_pair_requires_both_visible_gloves():
    frame, kps = scene()
    for elbow, wrist in ((7, 9), (8, 10)):
        roi = glove_roi(BOX, kps, elbow, wrist, 320, 480)
        fill_hsv(frame, roi, (110, 200, 200))
    state, states, scores, rois = assess_gloves(frame, BOX, kps)
    assert state is True and states == [True, True]
    assert all(score > .90 for score in scores)
    assert all(roi is not None for roi in rois)
    kps[10] = (200, 230, .1)
    assert assess_gloves(frame, BOX, kps)[0] is None


@pytest.mark.parametrize(('states', 'expected'), [
    ([True, None], None), ([None, None], None),
    ([True, False], False), ([False, None], False), ([True, True], True),
])
def test_pair_aggregation(states, expected):
    assert glove_pair_status(states) is expected


def test_missing_pose_does_not_invent_hands():
    frame, _ = scene()
    assert assess_gloves(frame, BOX, None) == (None, [None, None], [None, None], [None, None])


def test_small_or_clipped_hand_is_unknown():
    _, kps = scene()
    kps[7], kps[9] = (100, 180, .95), (100, 190, .95)
    assert glove_roi(BOX, kps, 7, 9, 320, 480) is None
    kps[7], kps[9] = (5, 180, .95), (5, 230, .95)
    assert glove_roi((0, 30, 250, 430), kps, 7, 9, 320, 480) is None


def test_unknown_clears_glove_history():
    tracker = Tracker()
    def detection(state):
        return Detection(box=BOX, has_vest=True, has_helmet=True, has_gloves=state)
    for _ in range(config.STABILIZE_WINDOW):
        tracker.update([detection(True)])
    assert tracker.update([detection(False)])[0].has_gloves is True
    assert tracker.update([detection(None)])[0].has_gloves is None
    assert tracker.update([detection(False)])[0].has_gloves is False


def test_required_gloves_distinguish_absence_and_unknown(monkeypatch):
    monkeypatch.setattr(config, 'REQUIRE_GLOVES', True)
    people = [Detection(box=BOX, has_vest=True, has_helmet=True, has_gloves=state)
              for state in (True, False, None)]
    counts = summarize(people)
    assert counts['ok'] == counts['non_compliant'] == counts['unknown'] == 1
    assert counts['with_gloves'] == counts['no_gloves'] == counts['gloves_unknown'] == 1
    assert people[2].compliance_status is None
    result = Tracker().update([people[2]])[0]
    assert result.violation_frames == 0
    result = Tracker().update([people[1]])[0]
    assert result.violation_frames == 1
    monkeypatch.setattr(config, 'REQUIRE_GLOVES', False)
    assert all(person.compliant for person in people)


@pytest.mark.parametrize(('state', 'missing', 'unknown'), [
    (True, [], []), (False, ['LUVAS'], []), (None, [], ['LUVAS']),
])
def test_zones_keep_pending_separate_from_missing(state, missing, unknown):
    det = Detection(box=BOX, has_gloves=state)
    zone = {'points': [[0, 0], [1, 0], [1, 1], [0, 1]], 'requires': ['gloves']}
    zones = person_zone_violations(det, [zone], 320, 480)
    if state is True:
        assert zones == []
    else:
        assert zones[0]['missing'] == missing
        assert zones[0]['unknown'] == unknown


def test_api_serializes_unknown_as_null(monkeypatch):
    import server
    pipe = server.Pipeline(0)
    pipe._detections = [Detection(box=BOX, has_vest=True, has_helmet=True)]
    pipe._counts = summarize(pipe._detections)
    monkeypatch.setattr(server, '_pipelines', [pipe])
    data = server.app.test_client().get('/stats').json
    assert data['gloves_unknown'] == 1 and data['no_gloves'] == 0
    assert data['people'][0]['has_gloves'] is None
    assert data['people'][0]['glove_states'] == [None, None]
    assert data['people'][0]['glove_scores'] == [None, None]


@pytest.mark.parametrize('payload', [
    {'REQUIRE_GLOVES': 'false'}, {'GLOVE_THRESH': 0}, {'GLOVE_THRESH': 'blue'},
    {'GLOVE_HSV': []}, {'GLOVE_HSV': [[[90, 0, 0], [180, 255, 255]]]},
    {'GLOVE_HSV': [[[135, 0, 0], [90, 255, 255]]]},
])
def test_invalid_glove_settings_are_rejected(payload):
    import server
    assert server.app.test_client().post('/api/settings', json=payload).status_code == 400


def test_glove_settings_persist(monkeypatch, tmp_path):
    import server
    monkeypatch.setattr(config, 'LOCAL_SETTINGS', tmp_path / 'settings_local.json')
    monkeypatch.setattr(config, 'REQUIRE_GLOVES', False)
    monkeypatch.setattr(config, 'GLOVE_THRESH', .35)
    client = server.app.test_client()
    response = client.post('/api/settings', json={'REQUIRE_GLOVES': True, 'GLOVE_THRESH': .5})
    assert response.status_code == 200
    assert client.get('/api/settings').json['REQUIRE_GLOVES'] is True
    assert '"GLOVE_THRESH": 0.5' in config.LOCAL_SETTINGS.read_text()


def test_overlay_accepts_all_glove_states():
    frame, _ = scene()
    for state in (True, False, None):
        det = Detection(box=BOX, has_gloves=state)
        canvas = make_canvas(frame)
        draw_detections(canvas, [det], 12, frame.shape[1])
        draw_sidebar(canvas, summarize([det]), 12)
        assert canvas.any()
