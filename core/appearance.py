"""Classificador aprendido de aparencia para o recorte da cabeca e do tronco.

A regra de cor decide primeiro; esta rede so pode vetar um "presente" quando
tem confianca alta de que o recorte nao contem o EPI (bone, gorro ou touca na
cabeca; camisa ou uniforme comum no tronco). Nunca transforma ausencia em
presenca, para nao esconder uma falha da regra de cor.

Modelos: MobileNetV3-small (pesos ImageNet do torchvision) ajustados com
recortes da base Construction Site Safety (Roboflow, CC BY 4.0) e de videos de
ajuste do Pexels. Ver models/README.md e treino/README.md.
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

import config

CROP = 96
_MEAN = np.array([0.485, 0.456, 0.406], np.float32)
_STD = np.array([0.229, 0.224, 0.225], np.float32)


def square_crop(frame, x1, y1, x2, y2, pad: float):
    """Recorte quadrado centrado na regiao, com borda replicada, em CROP x CROP."""
    side = max(x2 - x1, y2 - y1) * (1 + pad)
    if side < 12:
        return None
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    a, b = int(cx - side / 2), int(cy - side / 2)
    c, d = int(cx + side / 2), int(cy + side / 2)
    s = int(side)
    full = cv2.copyMakeBorder(frame, s, s, s, s, cv2.BORDER_REPLICATE)
    crop = full[b + s:d + s, a + s:c + s]
    if not crop.size:
        return None
    return cv2.resize(crop, (CROP, CROP), interpolation=cv2.INTER_AREA)


class AppearanceClassifier:
    """Duas redes binarias: capacete na cabeca e colete no tronco."""

    def __init__(self, head_path: Path, torso_path: Path, head_side_path: Path | None = None):
        import torch
        from torch import nn
        from torchvision.models import mobilenet_v3_small

        def load(path):
            net = mobilenet_v3_small(weights=None)
            net.classifier[3] = nn.Linear(net.classifier[3].in_features, 2)
            net.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
            return net.eval()

        self._torch = torch
        self.head = load(head_path)
        self.head_side = load(head_side_path) if head_side_path else None
        self.torso = load(torso_path)

    @classmethod
    def load(cls) -> AppearanceClassifier | None:
        """Devolve None quando desligado ou sem pesos (o sistema segue so com cor)."""
        if not config.APPEARANCE_NET:
            return None
        head, torso = Path(config.APPEARANCE_HEAD_WEIGHTS), Path(config.APPEARANCE_TORSO_WEIGHTS)
        if not (head.is_file() and torso.is_file()):
            return None
        side = Path(config.APPEARANCE_HEAD_SIDE_WEIGHTS)
        return cls(head, torso, side if side.is_file() else None)

    def _prob(self, net, crop) -> float | None:
        if crop is None:
            return None
        rgb = cv2.cvtColor(crop, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        x = ((rgb - _MEAN) / _STD).transpose(2, 0, 1)[None]
        with self._torch.no_grad():
            logits = net(self._torch.from_numpy(np.ascontiguousarray(x)))
        return float(logits.softmax(1)[0, 1])

    def helmet_prob(self, frame, head, frontal: bool = True) -> float | None:
        """head = (centro_x, meia_largura, topo, queixo) de head_geometry.

        De frente julga a rede que aprendeu bones; de lado ou de costas, a rede
        treinada sem eles (ou nenhuma, se os pesos nao existirem).
        """
        net = self.head if frontal else self.head_side
        if net is None:
            return None
        cx, half_w, top, chin = head
        return self._prob(net, square_crop(frame, cx - half_w, top, cx + half_w, chin, 0.10))

    def vest_prob(self, frame, roi) -> float | None:
        if roi is None:
            return None
        return self._prob(self.torso, square_crop(frame, *roi, 0.0))
