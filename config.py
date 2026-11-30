"""
Configuracao central do Sentinela do Trabalhador.

Os valores abaixo sao parametros experimentais do prototipo, nao limites
validados. Parte deles foi ajustada a partir de observacoes pontuais em
poucos videos durante o desenvolvimento; os comentarios registram essas
observacoes quando existem, sem registro bruto preservado para todas. Os
limites de luvas sao iniciais e nao foram calibrados em video real. Os
testes automatizados verificam o comportamento do codigo, nao a acuracia
desses valores; a avaliacao historica esta em evaluation/.

Para adaptar a uma maquina ou camera especifica, nao edite este arquivo:
crie um settings_local.json na raiz do projeto com as chaves que quiser
sobrescrever. Ele e ignorado pelo git.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).parent

# ── fonte de video ────────────────────────────────────────────────────────────
# Aceita indice de webcam (0, 1, ...) ou URL RTSP de camera IP.
# Exemplo RTSP: "rtsp://usuario:senha@192.168.0.50:554/stream1"
SOURCE = 0

FRAME_WIDTH = 640
FRAME_HEIGHT = 480
TARGET_FPS = 30
# Limita o maior lado antes da análise e transmissão, preservando a proporção.
PROCESS_MAX_DIM = 1280

# ── modelo ────────────────────────────────────────────────────────────────────
# yolov8n-pose e o menor da familia. Baixa sozinho na primeira execucao.
MODEL_PATH = os.getenv("EPI_MODEL_PATH", "yolov8n-pose.pt")

# Resolucao de entrada do modelo. Nao existe valor bom para todo caso:
#   plano aberto, pessoas a ~150 px  -> 1280 (em 896 pessoas desaparecem)
#   plano fechado, pessoa a ~440 px  ->  768 (acerta mais e roda ~3x mais rapido)
# O YOLO responde por cerca de 99% do custo por frame, entao esse numero e
# o que mais mexe no desempenho. Ver detector.pick_input_size().
INPUT_SIZE = 1280
INPUT_SIZE_NEAR = 768

# Fracao da altura do quadro a partir da qual a cena e considerada plano
# fechado e passa a usar INPUT_SIZE_NEAR.
NEAR_SCENE_RATIO = 0.30

# ── limites de deteccao ───────────────────────────────────────────────────────
# 0.20 mantem pessoas ao fundo. Abaixo de 0.15 comecam a entrar caixas
# achatadas de reflexo no piso, que MAX_ASPECT descarta.
CONF_THRESH = 0.20

# Pessoa e sempre mais alta que larga, mesmo sentada. Reflexo no piso chega
# em proporcoes de 6:1, entao 2.6 separa os dois casos com folga.
MAX_ASPECT = 2.60

# Pose coerente tem 10 ou mais keypoints confiaveis; deteccao fantasma
# costuma trazer 1 ou 2.
MIN_KEYPOINTS = 4
KEYPOINT_MIN_CONF = 0.15

# Cobertura de cor de colete no tronco. Colete refletivo cobre bem mais
# que 9% da faixa; o valor baixo tolera oclusao parcial por carga ou volante.
VEST_THRESH = 0.09

# Colete com cor dominante quente (laranja, vermelho: mediana H < 17 ou > 160):
# a regiao precisa de pigmento vivo. Uniformes bege/marrom ficaram com saturacao
# media 79-106 e um macacao ferrugem com brilho ~97; coletes laranja, 127-228 e
# brilho >= 121. Abaixo disso a cobertura vale 0 (aparencia de roupa comum).
# Medido em 29/11/2026 nos videos de ajuste (evaluation/candidatos-pexels.md).
VEST_WARM_HUE_MAX = 17
VEST_WARM_MIN_SAT = 112
VEST_WARM_MIN_VAL = 110
# Limite superior da faixa amarela. Era 32; o colete amarelo-limao do galpao
# tem matiz mediana 33-34 e so parte dele entrava na mascara.
VEST_YELLOW_HUE_MAX = 38

# Capacete colorido e tinta plastica: saturacao media alta e superficie lisa.
# Bone, gorro e touca de tecido ficaram com saturacao 84-107 e textura
# (media do |Laplaciano| na mascara) de ate ~50-84; capacetes, 204-243 e 10-28.
HELMET_MIN_SAT = 150
HELMET_MAX_TEXTURE = 40.0
# Capacete branco: touca descartavel branca passava pela regra de brilho; o
# plastico branco ficou com textura <= ~9 e a touca em ~17.
HELMET_WHITE_MAX_TEXTURE = 14.0

# Classificador aprendido (core/appearance.py): MobileNetV3-small no recorte da
# cabeca e do tronco. So veta um "presente" da regra de cor quando a
# probabilidade do EPI fica abaixo de APPEARANCE_VETO. Sem os pesos, o sistema
# segue apenas com as regras de cor. Limiar escolhido em 29/11/2026: com 0,10
# nenhum par historico mudou e os videos de teste melhoraram.
APPEARANCE_NET = os.getenv("EPI_APPEARANCE_NET", "1") != "0"
APPEARANCE_HEAD_WEIGHTS = ROOT / "models" / "epi_cabeca_mnv3s.pt"
# Cabeca sem rosto de frente (lado/costas): rede treinada sem os bones do Open
# Images, que confundiam capacete visto por tras com bone.
APPEARANCE_HEAD_SIDE_WEIGHTS = ROOT / "models" / "epi_cabeca_lado_mnv3s.pt"
APPEARANCE_TORSO_WEIGHTS = ROOT / "models" / "epi_tronco_mnv3s.pt"
APPEARANCE_VETO = 0.10
# Rosto de frente = nariz e os dois olhos acima deste valor; decide qual rede da
# cabeca julga. Com um olho so, 11 leituras de costas no galpao iam para a errada.
APPEARANCE_FACE_CONF = 0.5

# Cobertura de capacete na calota da cabeca. Observacao pontual durante o
# desenvolvimento: com capacete a cobertura ficou entre 0.29 e 0.82; cabeca
# descoberta deu 0.00 depois de excluir pele e cabelo. A avaliacao historica
# nao tinha pessoa sem capacete, entao a ausencia nao foi medida ali.
HELMET_THRESH = 0.24

# Prototipo de luvas azuis: limites iniciais, ainda sem calibracao em video real.
# A pose apenas estima a mao; nao identifica o equipamento diretamente.
GLOVE_HSV = [[[90, 80, 50], [135, 255, 255]]]
GLOVE_THRESH = 0.35
GLOVE_BARE_SKIN_THRESH = 0.45
GLOVE_KEYPOINT_CONF = 0.50
GLOVE_MIN_RADIUS = 6  # pixels nativos; ampliar uma mao pequena nao cria detalhe
REQUIRE_GLOVES = False  # zonas podem exigir luvas independentemente deste valor

# ── estabilizacao temporal ────────────────────────────────────────────────────
# Voto por limiar numa janela de análises reduz oscilações. Com razão 0.40,
# três presenças em seis leituras bastam; não é uma maioria estrita.
STABILIZE_WINDOW = 6
STABILIZE_RATIO = 0.40

TRACK_IOU = 0.20
TRACK_MAX_MISSING = 18  # frames de tolerancia antes de esquecer a pessoa

# ── interface ─────────────────────────────────────────────────────────────────
SYSTEM_TITLE = "SENTINELA DO TRABALHADOR"
SIDEBAR_WIDTH = 235

# Caixas tracejadas mostrando onde a IA mede cada EPI. Bom para demonstrar
# o funcionamento; desligue para uma tela de operacao mais limpa.
SHOW_ANALYSIS_ZONES = True

# ── servidor web ──────────────────────────────────────────────────────────────
HOST = "0.0.0.0"
PORT = int(os.getenv("EPI_PORT", "5000"))
STREAM_FPS = 12
JPEG_QUALITY = 70

# ── aceleracao ────────────────────────────────────────────────────────────────
# OpenVINO acelera em iGPU Intel. Requer exportar o modelo antes:
#   yolo export model=yolov8n-pose.pt format=openvino
USE_OPENVINO = os.getenv("EPI_USE_OPENVINO", "0") == "1"
TORCH_THREADS = int(os.getenv("EPI_TORCH_THREADS", "0")) or None


# GPU remota: a URL e o token vêm do notebook, não da API de conta do Kaggle.
INFERENCE_PROVIDER = os.getenv("EPI_INFERENCE_PROVIDER", "local")
KAGGLE_REMOTE_URL = os.getenv("EPI_KAGGLE_REMOTE_URL", "")
KAGGLE_REMOTE_TOKEN = os.getenv("EPI_KAGGLE_REMOTE_TOKEN", "")
REMOTE_TIMEOUT = 10.0
# Análises simultâneas com a GPU remota (padrão 4; o servidor aceita de 1 a 8).
# Registro histórico sem dado bruto: inference_ms ~60 ms no serviço, dentro de
# uma requisição completa declarada de ~250–450 ms; com 4 pedidos em voo, de ~2
# para ~11–12 análises/s. Observação pontual, não garantia de desempenho.
REMOTE_PARALLEL = int(os.getenv("EPI_REMOTE_PARALLEL", "4"))


# ── sobrescrita local ─────────────────────────────────────────────────────────
_OVERRIDABLE = {
    "SOURCE", "FRAME_WIDTH", "FRAME_HEIGHT", "TARGET_FPS", "PROCESS_MAX_DIM",
    "INPUT_SIZE", "INPUT_SIZE_NEAR", "NEAR_SCENE_RATIO",
    "CONF_THRESH", "MAX_ASPECT", "MIN_KEYPOINTS", "KEYPOINT_MIN_CONF",
    "VEST_THRESH", "HELMET_THRESH",
    "GLOVE_HSV", "GLOVE_THRESH", "GLOVE_BARE_SKIN_THRESH",
    "GLOVE_KEYPOINT_CONF", "GLOVE_MIN_RADIUS", "REQUIRE_GLOVES",
    "STABILIZE_WINDOW", "STABILIZE_RATIO", "TRACK_IOU", "TRACK_MAX_MISSING",
    "SYSTEM_TITLE", "SIDEBAR_WIDTH", "SHOW_ANALYSIS_ZONES",
    "HOST", "PORT", "STREAM_FPS", "JPEG_QUALITY",
    "USE_OPENVINO", "TORCH_THREADS", "MODEL_PATH",
    "INFERENCE_PROVIDER", "KAGGLE_REMOTE_URL", "KAGGLE_REMOTE_TOKEN", "REMOTE_TIMEOUT",
    "REMOTE_PARALLEL",
}

LOCAL_SETTINGS = ROOT / "settings_local.json"


def _apply_local_overrides() -> list[str]:
    """Aplica settings_local.json sobre os valores acima.

    Mantem a configuracao especifica da maquina fora do repositorio,
    de modo que atualizar o codigo nunca sobrescreva o ajuste local.
    """
    if not LOCAL_SETTINGS.exists():
        return []
    try:
        data = json.loads(LOCAL_SETTINGS.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []

    applied = []
    for key, value in data.items():
        if key in _OVERRIDABLE:
            globals()[key] = value
            applied.append(key)
    return applied


APPLIED_OVERRIDES = _apply_local_overrides()
