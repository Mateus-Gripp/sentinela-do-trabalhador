"""Quadros e acompanhamento visual entre análises, sem alterar os vereditos da IA."""
from dataclasses import dataclass

import cv2
import numpy as np

from core.motion import propagate_detections


@dataclass(frozen=True)
class VideoFrame:
    image: np.ndarray
    gray: np.ndarray
    sequence: int
    timestamp: float
    generation: int
    source_time: float | None = None  # posição no arquivo; timestamp é da captura

    @property
    def shape(self):
        return self.image.shape


@dataclass(frozen=True)
class MotionFrame:
    gray: np.ndarray
    shape: tuple
    sequence: int
    timestamp: float
    generation: int


@dataclass(frozen=True)
class AnalysisResult:
    frame: VideoFrame
    detections: list
    counts: dict
    fps: float


def motion_gray(image):
    """O fluxo usa uma miniatura para não competir com a inferência na CPU."""
    height, width = image.shape[:2]
    scale = min(1.0, 640 / max(height, width))
    if scale < 1:
        image = cv2.resize(image, (round(width * scale), round(height * scale)),
                           interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


class MotionPreview:
    """Segue pontos entre quadros; descarta desenhos sem histórico confiável."""

    def __init__(self, min_interval=0.0):
        # Cada troca de resultado refaz o fluxo desde o quadro analisado. Com a GPU
        # remota chegam ~12 resultados/s; trocar a todo instante tirava fluidez do vídeo.
        self.min_interval = min_interval
        self._result = None
        self._frame = None
        self._detections = []

    def update(self, current, result, history):
        if (result is None or result.frame.generation != current.generation
                or current.timestamp - result.frame.timestamp > 1.5):
            return []
        if result is not self._result and (
                self._result is None or not self._detections
                or result.frame.generation != self._result.frame.generation
                or result.frame.timestamp - self._result.frame.timestamp >= self.min_interval):
            self._result = result
            self._frame = result.frame
            self._detections = result.detections
        for frame in history:
            if frame.sequence <= self._frame.sequence:
                continue
            if frame.sequence > current.sequence:
                break
            if (frame.generation != self._frame.generation
                    or frame.sequence != self._frame.sequence + 1
                    or frame.shape != self._frame.shape):
                self._detections = []
            elif self._detections:
                scale = self._frame.gray.shape[1] / self._frame.shape[1]
                self._detections = propagate_detections(
                    self._detections, self._frame.gray, frame.gray, scale)
            self._frame = frame
        return self._detections if self._frame.sequence == current.sequence else []
