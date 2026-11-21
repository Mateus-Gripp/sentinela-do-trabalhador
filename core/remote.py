"""Cliente de inferência: envia imagens ao serviço privado executado no Kaggle."""
from __future__ import annotations

import base64
import ipaddress
import json
import math
import threading
from contextlib import suppress
from http.client import HTTPConnection, HTTPException, HTTPSConnection, RemoteDisconnected
from urllib.parse import urlsplit

import cv2

import config
from core.detector import Detection

SETTINGS_KEYS = (
    "CONF_THRESH", "MAX_ASPECT", "MIN_KEYPOINTS", "KEYPOINT_MIN_CONF",
    "VEST_THRESH", "HELMET_THRESH", "GLOVE_HSV", "GLOVE_THRESH",
    "GLOVE_BARE_SKIN_THRESH", "GLOVE_KEYPOINT_CONF", "GLOVE_MIN_RADIUS", "REQUIRE_GLOVES",
)
_MAX_RESPONSE = 8 * 1024 * 1024


def normalize_url(url: str) -> str:
    """Aceita HTTPS e HTTP apenas para testes ou serviços na máquina local."""
    message = "Informe uma URL HTTPS válida para o serviço do Kaggle."
    if (not isinstance(url, str) or not url.strip()
            or any(ord(char) < 33 or char == "\\" for char in url.strip())):
        raise ValueError(message)
    url = url.strip().rstrip("/")
    try:
        parsed = urlsplit(url)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        raise ValueError(message) from None
    if (not hostname or parsed.username is not None or parsed.password is not None
            or parsed.query or parsed.fragment or port == 0):
        raise ValueError(message)
    local = hostname.lower() == "localhost"
    if not local:
        with suppress(ValueError):
            local = ipaddress.ip_address(hostname).is_loopback
    if parsed.scheme != "https" and not (parsed.scheme == "http" and local):
        raise ValueError(message)
    return url


def _number(value, *, maximum=2_000_000):
    if (type(value) not in (int, float) or not math.isfinite(value)
            or abs(value) > maximum):
        raise ValueError("número inválido")
    return value


def _score(value):
    _number(value, maximum=1)
    if value < 0:
        raise ValueError("pontuação inválida")
    return float(value)


def _box(value, factor=1.0):
    if not isinstance(value, list) or len(value) != 4:
        raise ValueError("caixa inválida")
    coords = tuple(round(_number(item) * factor) for item in value)
    if coords[2] <= coords[0] or coords[3] <= coords[1]:
        raise ValueError("caixa vazia")
    return coords


def _detection(item, factor=1.0):
    """factor leva as coordenadas da imagem enviada de volta ao quadro original."""
    if not isinstance(item, dict):
        raise ValueError("detecção inválida")
    values = {"box": _box(item.get("box"), factor)}
    for key in ("has_vest", "has_helmet"):
        if key not in item or (item[key] is not None and type(item[key]) is not bool):
            raise ValueError("veredito inválido")
        values[key] = item[key]
    if "confidence" in item:
        values["confidence"] = _score(item["confidence"])
    for key in ("vest_score", "helmet_score"):
        if key in item:
            values[key] = _score(item[key]) if item[key] is not None else None
    for key in ("vest_roi", "helmet_roi"):
        if item.get(key) is not None:
            values[key] = _box(item[key], factor)
    keypoints = item.get("keypoints")
    if keypoints is not None:
        if not isinstance(keypoints, list) or len(keypoints) > 64:
            raise ValueError("pose inválida")
        points = []
        for point in keypoints:
            if not isinstance(point, list) or len(point) != 3:
                raise ValueError("ponto inválido")
            points.append((float(_number(point[0])) * factor, float(_number(point[1])) * factor,
                           _score(point[2])))
        values["keypoints"] = points
    has_gloves = item.get("has_gloves")
    if has_gloves is not None and type(has_gloves) is not bool:
        raise ValueError("veredito de luvas inválido")
    values["has_gloves"] = has_gloves
    for key in ("glove_states", "glove_scores", "glove_rois"):
        if key not in item:
            continue
        pair = item[key]
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("par de luvas inválido")
        if key == "glove_states":
            if any(state is not None and type(state) is not bool for state in pair):
                raise ValueError("estado de luva inválido")
            values[key] = list(pair)
        elif key == "glove_scores":
            values[key] = [_score(score) if score is not None else None for score in pair]
        else:
            values[key] = [_box(box, factor) if box is not None else None for box in pair]
    # Identidades, estabilização e zonas são calculadas no computador do usuário.
    return Detection(**values)


class RemoteDetector:
    """Mesmo contrato de detect() do detector local, com transporte HTTPS autenticado.

    Aceita chamadas simultâneas: cada thread mantém a própria conexão aberta,
    evitando um novo handshake TLS pelo túnel a cada quadro.
    """

    concurrent = True

    def __init__(self, url, token, imgsz=None, timeout=15.0):
        self.url = normalize_url(url)
        if (not isinstance(token, str) or not token.strip() or len(token.strip()) > 4096
                or any(char.isspace() or ord(char) < 33 for char in token.strip())):
            raise ValueError("Informe o token de acesso exibido no notebook do Kaggle.")
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 0 < timeout <= 120:
            raise ValueError("O tempo limite deve estar entre 0 e 120 segundos.")
        self._token = token.strip()
        self.imgsz = imgsz or config.INPUT_SIZE
        self.timeout = float(timeout)
        # Tempo de detect() no serviço; a requisição completa (rede, túnel) é maior e o contém.
        self.inference_ms = None
        parsed = urlsplit(self.url)
        self._secure = parsed.scheme == "https"
        self._host, self._port, self._base_path = parsed.hostname, parsed.port, parsed.path
        self._local = threading.local()
        self._connections = set()
        self._connections_lock = threading.Lock()

    def _connection(self):
        connection = getattr(self._local, "connection", None)
        if connection is None:
            # Sem seguir redirecionamentos: o token pertence somente à URL configurada.
            factory = HTTPSConnection if self._secure else HTTPConnection
            connection = factory(self._host, self._port, timeout=self.timeout)
            self._local.connection = connection
            with self._connections_lock:
                self._connections.add(connection)
        return connection

    def _discard_connection(self):
        connection = getattr(self._local, "connection", None)
        self._local.connection = None
        if connection is not None:
            with self._connections_lock:
                self._connections.discard(connection)
            connection.close()

    def close(self):
        """Encerra as conexões abertas por todas as threads."""
        with self._connections_lock:
            connections, self._connections = self._connections, set()
        for connection in connections:
            with suppress(Exception):
                connection.close()

    def _exchange(self, path, data):
        headers = {
            "Authorization": "Bearer " + self._token,
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "Sentinela do Trabalhador/2",
        }
        for attempt in range(2):
            reused = getattr(self._local, "connection", None) is not None
            connection = self._connection()
            try:
                connection.request("POST" if data is not None else "GET", self._base_path + path,
                                   body=data, headers=headers)
                response = connection.getresponse()
                raw = response.read(_MAX_RESPONSE + 1)
                if len(raw) > _MAX_RESPONSE or response.will_close:
                    self._discard_connection()
                return response.status, response.headers.get_content_type(), raw
            except (RemoteDisconnected, BrokenPipeError, ConnectionResetError):
                # Uma conexão parada pode ter sido fechada pelo túnel; tenta uma vez numa nova.
                self._discard_connection()
                if attempt or not reused:
                    raise
            except BaseException:
                self._discard_connection()
                raise
        raise AssertionError("inalcançável")

    def _request(self, path, payload=None):
        try:
            data = json.dumps(payload, allow_nan=False).encode("utf-8") if payload is not None else None
            status, content_type, raw = self._exchange(path, data)
        except TimeoutError:
            raise RuntimeError("O Kaggle demorou para responder. Confira a conexão e a sessão do notebook.") from None
        except (OSError, HTTPException):
            raise RuntimeError("Não foi possível conectar ao Kaggle. Confira a URL, a internet e a sessão do notebook.") from None
        except (ValueError, UnicodeError):
            raise RuntimeError("Não foi possível enviar a solicitação ao Kaggle.") from None
        if status >= 300:
            if status in (401, 403):
                message = "O token de acesso ao Kaggle foi recusado. Confira o token do notebook."
            elif status < 400:
                message = "A URL do Kaggle redirecionou a conexão. Use o endereço final exibido no notebook."
            elif status == 404:
                message = "Serviço do Kaggle não encontrado. Confira a URL do notebook."
            elif status == 429:
                message = "A GPU do Kaggle está ocupada. Tente novamente em instantes."
            else:
                message = f"O serviço do Kaggle retornou HTTP {status}. Confira a sessão do notebook."
            raise RuntimeError(message)
        if content_type != "application/json":
            raise RuntimeError("O serviço do Kaggle não respondeu em JSON. Confira a URL e o notebook.")
        if len(raw) > _MAX_RESPONSE:
            raise RuntimeError("A resposta do Kaggle excedeu o tamanho permitido.")
        try:
            result = json.loads(raw)
        except (ValueError, UnicodeError):
            raise RuntimeError("Resposta inválida do Kaggle. Confira o endereço do serviço.") from None
        if not isinstance(result, dict):
            raise RuntimeError("Resposta inválida do Kaggle. Confira o endereço do serviço.")
        return result

    def health(self):
        result = self._request("/health")
        if result.get("status") != "ok":
            raise RuntimeError("O serviço do Kaggle ainda não está pronto. Confira o notebook.")
        return result

    def detect(self, frame, imgsz=None):
        size = imgsz or self.imgsz
        if type(size) is not int or not 32 <= size <= 1920 or size % 32:
            raise ValueError("A resolução da análise deve ser um múltiplo de 32 entre 32 e 1920.")
        # O modelo não usa mais pixels que imgsz; enviar menos reduz o tempo de upload.
        height, width = frame.shape[:2]
        scale = min(1.0, size / max(height, width))
        try:
            if scale < 1:
                frame = cv2.resize(frame, (max(1, round(width * scale)), max(1, round(height * scale))),
                                   interpolation=cv2.INTER_AREA)
            ok, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        except cv2.error:
            ok = False
        if not ok:
            raise RuntimeError("Não foi possível preparar a imagem para o Kaggle.")
        payload = {
            "image": base64.b64encode(buffer).decode("ascii"),
            "imgsz": size,
            "settings": {key: getattr(config, key) for key in SETTINGS_KEYS},
        }
        result = self._request("/detect", payload)
        try:
            detections = result.get("detections")
            if not isinstance(detections, list) or len(detections) > 256:
                raise ValueError("lista inválida")
            parsed = [_detection(item, 1 / scale) for item in detections]
            elapsed = result.get("inference_ms")
            if elapsed is not None:
                _number(elapsed)
                if elapsed < 0:
                    raise ValueError("tempo inválido")
        except (ValueError, TypeError, OverflowError):
            raise RuntimeError("O Kaggle retornou detecções inválidas. Atualize o notebook e tente novamente.") from None
        self.inference_ms = elapsed
        return parsed
