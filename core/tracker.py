"""
Rastreamento entre frames e estabilizacao temporal do veredito.

Duas responsabilidades:

1. Manter a mesma identidade para a mesma pessoa ao longo dos frames,
   por sobreposicao de caixa (IoU).

2. Estabilizar o veredito de cada EPI por voto com limiar numa janela
   de frames. Sem isso o rotulo pisca: uma pessoa andando cruza sombra,
   vira de lado e a cobertura de cor oscila em torno do limite. O voto
   troca o resultado apenas quando a mudanca persiste.

A janela tambem alimenta o contador de duracao da nao conformidade, que e
mais util num painel de seguranca do que o estado instantaneo. O contador e
UM por pessoa, nao por EPI: se a ausencia passa do colete para o capacete sem
uma analise conforme no meio, o tempo continua. Por isso a interface o mostra
como duracao da nao conformidade da pessoa, nunca anexado a um EPI.
"""

from __future__ import annotations

import math
import time
from collections import deque

import config


def iou(a, b) -> float:
    """Intersecao sobre uniao de duas caixas (x1, y1, x2, y2)."""
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    inter = (max(0, min(ax2, bx2) - max(ax1, bx1)) *
             max(0, min(ay2, by2) - max(ay1, by1)))
    union = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - inter
    return inter / union if union > 0 else 0.0


class Track:
    """Historico de uma pessoa entre frames."""

    __slots__ = ("id", "box", "vest", "helmet", "gloves", "missing",
                 "violation_frames", "violation_since")

    def __init__(self, track_id: int, box):
        self.id = track_id
        self.box = box
        self.vest = deque(maxlen=config.STABILIZE_WINDOW)
        self.helmet = deque(maxlen=config.STABILIZE_WINDOW)
        self.gloves = deque(maxlen=config.STABILIZE_WINDOW)
        self.missing = 0
        self.violation_frames = 0
        self.violation_since = None

    def vote(self, has_vest: bool | None, has_helmet: bool | None
             ) -> tuple[bool | None, bool | None]:
        """Adiciona a leitura do frame e devolve o veredito estabilizado."""
        return self._vote(self.vest, has_vest), self._vote(self.helmet, has_helmet)

    @staticmethod
    def _vote(history, state: bool | None) -> bool | None:
        # Uma região indisponível não pode herdar um OK ou uma ausência antigos.
        if state is None:
            history.clear()
            return None
        history.append(state)
        return sum(history) > len(history) * config.STABILIZE_RATIO

    def vote_gloves(self, state: bool | None) -> bool | None:
        """Uma leitura desconhecida invalida o historico, sem manter um OK antigo."""
        return self._vote(self.gloves, state)


class Tracker:
    """Associa deteccoes a tracks e estabiliza os vereditos."""

    def __init__(self):
        self._tracks: dict[int, Track] = {}
        self._next_id = 0
        self._last_timestamp = None

    def update(self, detections, fps: float = 24.0, *, timestamp: float | None = None,
               zone_evaluator=None):
        """Anota cada deteccao com track_id, veredito estavel e duracao.

        Modifica as deteccoes no lugar e devolve a mesma lista, para o
        chamador poder seguir usando os objetos que ja tinha. O timestamp usa
        segundos do vídeo para arquivos ou relógio monotônico para câmeras.
        fps permanece aceito por compatibilidade, mas não mede duração.
        zone_evaluator anota as zonas após o voto e antes de contar a violação.
        """
        now = time.monotonic() if timestamp is None else float(timestamp)
        if not math.isfinite(now):
            raise ValueError("O timestamp da análise deve ser finito.")
        if self._last_timestamp is not None and now < self._last_timestamp:
            # Um arquivo reiniciado não continua a duração da execução anterior.
            for track in self._tracks.values():
                track.violation_since = None
                track.violation_frames = 0
        self._last_timestamp = now
        assigned: dict[int, object] = {}
        used: set[int] = set()

        for det in detections:
            best_iou, best_id = 0.0, None
            for track_id, track in self._tracks.items():
                if track_id in used:
                    continue
                score = iou(det.box, track.box)
                if score > best_iou:
                    best_iou, best_id = score, track_id

            if best_id is not None and best_iou > config.TRACK_IOU:
                track = self._tracks[best_id]
                used.add(best_id)
            else:
                track = Track(self._next_id, det.box)
                self._tracks[self._next_id] = track
                used.add(self._next_id)
                self._next_id += 1

            track.box = det.box
            track.missing = 0
            det.has_vest, det.has_helmet = track.vote(det.has_vest, det.has_helmet)
            det.has_gloves = track.vote_gloves(det.has_gloves)
            det.track_id = track.id
            assigned[track.id] = det

        if zone_evaluator is not None:
            zone_evaluator(detections)
        for track_id, det in assigned.items():
            track = self._tracks[track_id]
            if det.compliance_status is False:
                if track.violation_since is None:
                    track.violation_since = now
                track.violation_frames += 1
                det.violation_seconds = max(0.0, now - track.violation_since)
            else:
                track.violation_since = None
                track.violation_frames = 0
                det.violation_seconds = 0.0
            det.violation_frames = track.violation_frames

        # tracks sem correspondencia envelhecem e saem depois de um tempo,
        # o que tolera oclusao curta sem trocar a identidade da pessoa
        for track_id in list(self._tracks):
            if track_id not in assigned:
                self._tracks[track_id].missing += 1
                # Não atribui duração a um intervalo sem observação da pessoa.
                self._tracks[track_id].violation_since = None
                self._tracks[track_id].violation_frames = 0
                if self._tracks[track_id].missing > config.TRACK_MAX_MISSING:
                    del self._tracks[track_id]

        return detections

    def violation_seconds(self, det, fps: float | None = None) -> float:
        """Duração observada por timestamps; fps é aceito por compatibilidade."""
        return det.violation_seconds


def summarize(detections) -> dict[str, int]:
    """Conta o quadro atual para o painel.

    Colete e capacete sao contados em separado porque a violacao parcial
    (com colete, sem capacete) e o caso mais comum na pratica e sumiria
    num unico contador de conformes.
    """
    counts = {"ok": 0, "non_compliant": 0, "unknown": 0,
              "no_vest": 0, "no_helmet": 0, "total": 0,
              "with_gloves": 0, "no_gloves": 0, "gloves_unknown": 0}
    for det in detections:
        counts["total"] += 1
        if det.has_vest is False:
            counts["no_vest"] += 1
        if det.has_helmet is False:
            counts["no_helmet"] += 1
        if det.compliant:
            counts["ok"] += 1
        elif det.compliance_status is False:
            counts["non_compliant"] += 1
        else:
            counts["unknown"] += 1
        if det.has_gloves is True:
            counts["with_gloves"] += 1
        elif det.has_gloves is False:
            counts["no_gloves"] += 1
        else:
            counts["gloves_unknown"] += 1
    return counts
