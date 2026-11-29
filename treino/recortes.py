"""Gera recortes de cabeca e tronco: base CSS (CC BY 4.0) + videos de ajuste via pose."""

import glob
import os
import random
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rotulos import ROT  # noqa: E402

from core import detector as D  # noqa: E402
from core.appearance import square_crop  # noqa: E402

random.seed(0)
# classe YOLO da base -> (regiao, rotulo binario)
MAP = {0: ("cab", 1), 2: ("cab", 0), 7: ("tro", 1), 4: ("tro", 0)}


def crops_from_dataset():
    for split in ("train", "valid"):
        for lab in glob.glob(f"css/{split}/labels/*.txt"):
            images = glob.glob(lab.replace("/labels/", "/images/").rsplit(".", 1)[0] + ".*")
            img = cv2.imread(images[0]) if images else None
            if img is None:
                continue
            h, w = img.shape[:2]
            with open(lab) as fh:
                lines = fh.read().splitlines()
            for i, line in enumerate(lines):
                parts = line.split()
                if len(parts) != 5 or int(parts[0]) not in MAP:
                    continue
                kind, label = MAP[int(parts[0])]
                x, y, bw, bh = map(float, parts[1:])
                crop = square_crop(img, (x - bw / 2) * w, (y - bh / 2) * h,
                                   (x + bw / 2) * w, (y + bh / 2) * h,
                                   0.15 if kind == "cab" else 0.05)
                if crop is not None:
                    name = os.path.basename(lab)[:-4]
                    cv2.imwrite(f"dados/{split}/{kind}/{label}/css_{name}_{i}.jpg", crop)


def select(rule, labels, detections, frame_h):
    ds = sorted(detections, key=lambda d: -(d.box[2] - d.box[0]) * (d.box[3] - d.box[1]))
    if rule == "maior":
        return list(zip(ds[:1], labels[:1] * len(ds[:1]), strict=True))
    if rule == "lr2":
        pair = sorted(ds[:2], key=lambda d: d.box[0])
        return list(zip(pair, labels, strict=True)) if len(pair) == 2 else []
    tall = [d for d in ds if (d.box[3] - d.box[1]) > 0.2 * frame_h]
    return [(d, labels[0]) for d in tall]


def crops_from_videos():
    det = D.SentinelaDetector(model_path="yolov8n-pose.pt")
    det.imgsz = 768
    for path, group, rule, labels, (t0, t1) in ROT:
        if group != "ajuste" or "videos_" in path:  # historicos e teste fora do treino
            continue
        cap = cv2.VideoCapture(path)
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        tag = os.path.basename(path)[:-4]
        for i in np.linspace(int(n * t0), int(n * t1) - 1, 60).astype(int):
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
            ok, frame = cap.read()
            if not ok:
                continue
            h, w = frame.shape[:2]
            scale = min(1, 1280 / max(h, w))
            if scale < 1:
                frame = cv2.resize(frame, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
            split = "valid" if random.random() < 0.15 else "train"
            for j, (d, (helmet, vest)) in enumerate(select(rule, labels, det.detect(frame), frame.shape[0])):
                if helmet is not None:
                    cx, hw, top, chin = D.head_geometry(d.box, d.keypoints)
                    crop = square_crop(frame, cx - hw, top, cx + hw, chin, 0.10)
                    if crop is not None:
                        cv2.imwrite(f"dados/{split}/cab/{helmet}/vid_{tag}_{i}_{j}.jpg", crop)
                if vest is not None and d.vest_roi:
                    crop = square_crop(frame, *d.vest_roi, 0.0)
                    if crop is not None:
                        cv2.imwrite(f"dados/{split}/tro/{vest}/vid_{tag}_{i}_{j}.jpg", crop)


if __name__ == "__main__":
    for d in ("cab/1", "cab/0", "tro/1", "tro/0"):
        for split in ("train", "valid"):
            os.makedirs(f"dados/{split}/{d}", exist_ok=True)
    crops_from_dataset()
    crops_from_videos()
