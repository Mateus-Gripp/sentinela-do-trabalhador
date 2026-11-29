"""Regras de aparencia que separam EPI de roupa e de cobertura de tecido.

Casos sinteticos com a mesma cor de matiz: so a saturacao, o brilho ou a
textura distinguem o equipamento do objeto comum.
"""

import cv2
import numpy as np

import config
from core.detector import helmet_coverage, vest_coverage


def _hsv_patch(h, s, v, size=(60, 60)):
    hsv = np.zeros((*size, 3), np.uint8)
    hsv[...] = (h, s, v)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


ROI = (0, 0, 60, 60)


def test_vivid_orange_vest_is_covered():
    assert vest_coverage(_hsv_patch(12, 220, 210), ROI) >= config.VEST_THRESH


def test_beige_uniform_with_same_hue_is_not_a_vest():
    # matiz 11, como o uniforme bege/marrom, mas saturacao de tecido comum
    assert vest_coverage(_hsv_patch(11, 95, 150), ROI) < config.VEST_THRESH


def test_dark_rust_coverall_is_not_a_vest():
    # saturado, mas escuro: ferrugem, nao pigmento fluorescente
    assert vest_coverage(_hsv_patch(7, 190, 95), ROI) < config.VEST_THRESH


def test_lime_yellow_vest_hue_is_inside_the_vest_band():
    # matiz 34: colete amarelo-limao que ficava fora da faixa antiga (ate 32)
    assert vest_coverage(_hsv_patch(34, 170, 200), ROI) >= config.VEST_THRESH


def _head(bgr_fill):
    frame = np.zeros((40, 64, 3), np.uint8)
    frame[...] = bgr_fill
    return frame


HEAD = (0, 0, 64, 40)


def test_smooth_saturated_blue_dome_is_a_helmet():
    frame = _head(_hsv_patch(110, 230, 200, (1, 1))[0, 0])
    assert helmet_coverage(frame, HEAD) >= config.HELMET_THRESH


def test_dull_blue_fabric_beanie_is_not_a_helmet():
    # mesma matiz azul, saturacao de malha de gorro
    frame = _head(_hsv_patch(110, 100, 200, (1, 1))[0, 0])
    assert helmet_coverage(frame, HEAD) < config.HELMET_THRESH


def test_knitted_texture_is_not_a_helmet_even_when_saturated():
    base = _hsv_patch(110, 230, 200, (40, 64))
    knit = base.astype(np.int16)
    knit[::2, ::2] -= 70  # trama fina de malha/rede
    frame = np.clip(knit, 0, 255).astype(np.uint8)
    assert helmet_coverage(frame, HEAD) < config.HELMET_THRESH


def test_smooth_white_dome_is_a_helmet_and_textured_white_cap_is_not():
    smooth = _head((235, 235, 235))
    assert helmet_coverage(smooth, HEAD) >= config.HELMET_THRESH
    net = smooth.astype(np.int16)
    net[::2, ::2] -= 40  # rede de touca descartavel
    assert helmet_coverage(np.clip(net, 0, 255).astype(np.uint8), HEAD) < config.HELMET_THRESH
