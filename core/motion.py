"""Propaga uma pose entre quadros próximos sem repetir a inferência de EPI.

O fluxo óptico só estima movimento. Leituras de EPI continuam sendo as da
última inferência, e pontos sem correspondência confiável deixam de ser desenhados.
"""

from __future__ import annotations

from dataclasses import replace

import cv2
import numpy as np

import config


def propagate_detections(detections, previous_gray, current_gray, scale):
    """Devolve cópias movidas por LK, descartando correspondências inseguras.

    As imagens devem ser cinza, do mesmo tamanho; ``scale`` converte coordenadas
    do quadro completo para as imagens menores usadas pelo fluxo óptico.
    """
    if (previous_gray is None or current_gray is None
            or previous_gray.ndim != 2 or current_gray.ndim != 2
            or previous_gray.shape != current_gray.shape
            or previous_gray.dtype != np.uint8 or current_gray.dtype != np.uint8
            or not np.isfinite(scale) or scale <= 0):
        return []
    height, width = current_gray.shape
    moved = []
    for det in detections:
        x1, y1, x2, y2 = np.asarray(det.box, dtype=float) * scale
        left, top = max(0, int(x1)), max(0, int(y1))
        right, bottom = min(width, int(np.ceil(x2))), min(height, int(np.ceil(y2)))
        if right - left < 4 or bottom - top < 4:
            continue

        points = []
        keypoint_indices = []
        for index, (x, y, confidence) in enumerate(det.keypoints or []):
            sx, sy = x * scale, y * scale
            if (confidence >= config.KEYPOINT_MIN_CONF and 0 <= sx < width
                    and 0 <= sy < height and (x > 0 or y > 0)):
                points.append((sx, sy))
                keypoint_indices.append(index)
        keypoint_count = len(points)

        # Textura do interior da caixa ajuda mesmo quando só há poucos joints.
        mask = np.zeros_like(previous_gray)
        inset_x, inset_y = max(1, (right - left) // 10), max(1, (bottom - top) // 10)
        mask[top + inset_y:bottom - inset_y, left + inset_x:right - inset_x] = 255
        features = cv2.goodFeaturesToTrack(previous_gray, maxCorners=40,
                                         qualityLevel=0.03, minDistance=4, mask=mask)
        if features is not None:
            points.extend(features.reshape(-1, 2).tolist())
        if len(points) < 3:
            continue
        old = np.asarray(points, dtype=np.float32).reshape(-1, 1, 2)
        options = dict(winSize=(21, 21), maxLevel=3,
                       criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
        new, forward, errors = cv2.calcOpticalFlowPyrLK(previous_gray, current_gray, old, None,
                                                       **options)
        if new is None or forward is None or errors is None:
            continue
        back, backward, _ = cv2.calcOpticalFlowPyrLK(current_gray, previous_gray, new, None,
                                                    **options)
        if back is None or backward is None:
            continue
        old_xy, new_xy = old.reshape(-1, 2), new.reshape(-1, 2)
        valid = ((forward.ravel() != 0) & (backward.ravel() != 0)
                 & np.isfinite(new_xy).all(axis=1)
                 & (np.linalg.norm(back.reshape(-1, 2) - old_xy, axis=1) <= 1.5)
                 & (errors.ravel() <= 25)
                 & (new_xy[:, 0] >= 0) & (new_xy[:, 0] < width)
                 & (new_xy[:, 1] >= 0) & (new_xy[:, 1] < height))
        if valid.sum() < max(3, len(points) * 0.35):
            continue
        flow = new_xy - old_xy
        median = np.median(flow[valid], axis=0)
        tolerance = max(3.0, np.hypot(right - left, bottom - top) * 0.08)
        consistent = valid & (np.linalg.norm(flow - median, axis=1) <= tolerance)
        if consistent.sum() < max(3, len(points) * 0.35):
            continue
        dx, dy = np.median(flow[consistent], axis=0) / scale

        def shift_box(box, dx=dx, dy=dy):
            if box is None:
                return None
            ax, ay, bx, by = box
            return (round(ax + dx), round(ay + dy), round(bx + dx), round(by + dy))

        keypoints = [tuple(point) for point in det.keypoints] if det.keypoints is not None else None
        if keypoints is not None:
            # Não reutiliza um ponto antigo se o fluxo perdeu aquela articulação.
            for index, (x, y, confidence) in enumerate(keypoints):
                if confidence >= config.KEYPOINT_MIN_CONF:
                    keypoints[index] = (x, y, 0.0)
            for point_index in range(keypoint_count):
                index = keypoint_indices[point_index]
                if consistent[point_index]:
                    x, y = new_xy[point_index] / scale
                    keypoints[index] = (float(x), float(y), det.keypoints[index][2])
        moved.append(replace(det, box=shift_box(det.box), keypoints=keypoints,
                             vest_roi=shift_box(det.vest_roi),
                             helmet_roi=shift_box(det.helmet_roi),
                             glove_rois=[shift_box(roi) for roi in det.glove_rois]))
    return moved
