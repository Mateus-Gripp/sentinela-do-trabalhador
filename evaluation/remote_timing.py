"""Registro bruto de tempos da inferência remota (GPU do Kaggle).

Uso, na raiz do projeto, com o notebook do Kaggle em execução:
  EPI_KAGGLE_REMOTE_URL=https://... EPI_KAGGLE_REMOTE_TOKEN=... \\
  python3 -m evaluation.remote_timing --video demo/corredor_armazem.mp4 \\
      --saida output/tempos-gpu.json

URL e token vêm do ambiente ou dos ajustes já salvos pela interface; o token
nunca é aceito pela linha de comando nem gravado no resultado. A URL também não é
gravada, porque o túnel é temporário e identifica a sessão.

Três tempos são registrados por requisição, sem somá-los:
- inference_ms: devolvido pelo serviço; só a chamada detect() na GPU.
- request_ms: medido no cliente em torno da requisição HTTP (serialização,
  upload, túnel, fila e inferência no serviço, download); já contém inference_ms.
- detect_call_ms: chamada completa do cliente, incluindo também a redução da
  imagem e a codificação JPEG; já contém request_ms.

Os quadros são enviados o mais rápido possível com N requisições simultâneas.
O resultado mede a vazão saturada desta execução, não a taxa de exibição do
painel nem um desempenho garantido.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import statistics
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from evaluation.evaluate import sha256


def _percentile(values, fraction):
    ordered = sorted(values)
    if not ordered:
        return None
    position = (len(ordered) - 1) * fraction
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def describe(values):
    if not values:
        return None
    return {"n": len(values), "median": statistics.median(values),
            "p10": _percentile(values, 0.10), "p90": _percentile(values, 0.90),
            "min": min(values), "max": max(values)}


def load_frames(video, frames, step, max_dim):
    import cv2

    capture = cv2.VideoCapture(str(video))
    if not capture.isOpened():
        raise ValueError("Não foi possível abrir o vídeo.")
    selected = []
    try:
        index = 0
        while len(selected) < frames:
            ok, image = capture.read()
            if not ok:
                break
            if index % step == 0:
                height, width = image.shape[:2]
                scale = min(1.0, max_dim / max(height, width))
                if scale < 1:
                    # Mesma redução da captura do sistema (PROCESS_MAX_DIM).
                    image = cv2.resize(image, (round(width * scale), round(height * scale)),
                                       interpolation=cv2.INTER_AREA)
                selected.append((index, image))
            index += 1
    finally:
        capture.release()
    if not selected:
        raise ValueError("Nenhum quadro lido do vídeo.")
    return selected


def timed_detector(url, token, timeout):
    from core.remote import RemoteDetector

    class TimedRemoteDetector(RemoteDetector):
        """Guarda, por thread, a duração da requisição e o inference_ms dela.

        inference_ms do objeto é compartilhado entre threads; com requisições
        simultâneas ele pode pertencer a outra resposta, por isso não é usado.
        """

        def _request(self, path, payload=None):
            started = time.perf_counter()
            try:
                result = super()._request(path, payload)
            finally:
                self._local.request_ms = (time.perf_counter() - started) * 1000
            self._local.reply_inference_ms = (result.get("inference_ms")
                                              if isinstance(result, dict) else None)
            self._local.payload_bytes = (len(payload["image"]) * 3 // 4
                                         if isinstance(payload, dict) and "image" in payload else None)
            return result

    return TimedRemoteDetector(url, token, timeout=timeout)


def measure(detector, frames, imgsz, parallel, warmup):
    rows = []
    lock = threading.Lock()
    origin = time.perf_counter()

    def send(item):
        sequence, (frame_index, image) = item
        local = detector._local
        local.request_ms = local.reply_inference_ms = local.payload_bytes = None
        started = time.perf_counter()
        error = None
        detections = None
        try:
            detections = len(detector.detect(image, imgsz=imgsz))
        except Exception as exc:  # registra a falha sem interromper a série
            error = type(exc).__name__ + ": " + str(exc)
        finished = time.perf_counter()
        row = {
            "sequence": sequence, "frame": frame_index, "warmup": sequence < warmup,
            "worker": threading.current_thread().name,
            "start_s": round(started - origin, 6), "end_s": round(finished - origin, 6),
            "detect_call_ms": round((finished - started) * 1000, 3),
            "request_ms": None if local.request_ms is None else round(local.request_ms, 3),
            "inference_ms": local.reply_inference_ms,
            "jpeg_bytes": local.payload_bytes, "detections": detections, "error": error,
        }
        with lock:
            rows.append(row)

    with ThreadPoolExecutor(max_workers=parallel, thread_name_prefix="req") as pool:
        list(pool.map(send, enumerate(frames)))
    rows.sort(key=lambda row: row["sequence"])
    return rows


def summarize(rows):
    measured = [row for row in rows if not row["warmup"] and row["error"] is None]
    summary = {"requests": len(rows), "warmup": sum(row["warmup"] for row in rows),
               "errors": sum(row["error"] is not None for row in rows),
               "measured_ok": len(measured)}
    for key in ("inference_ms", "request_ms", "detect_call_ms"):
        summary[key] = describe([row[key] for row in measured if row[key] is not None])
    if len(measured) >= 2:
        span = max(row["end_s"] for row in measured) - min(row["start_s"] for row in measured)
        summary["analyses_per_second"] = len(measured) / span if span > 0 else None
        summary["throughput_window_s"] = span
    else:
        summary["analyses_per_second"] = None
    return summary


def run(video, frames, step, imgsz, parallel, warmup, max_dim, timeout, url=None, token=None):
    import config

    url = url or config.KAGGLE_REMOTE_URL
    token = token or config.KAGGLE_REMOTE_TOKEN
    if not url or not token:
        raise ValueError("Defina EPI_KAGGLE_REMOTE_URL e EPI_KAGGLE_REMOTE_TOKEN "
                         "ou conecte o Kaggle pela interface antes de medir.")
    if not 1 <= parallel <= 8:
        raise ValueError("--paralelo deve ficar entre 1 e 8, como no servidor.")
    if frames < 1 or step < 1 or warmup < 0 or warmup >= frames:
        raise ValueError("Use quadros >= 1, passo >= 1 e aquecimento menor que quadros.")
    selected = load_frames(video, frames, step, max_dim)
    detector = timed_detector(url, token, timeout)
    try:
        health = detector.health()
        started_at = dt.datetime.now().astimezone().isoformat(timespec="seconds")
        rows = measure(detector, selected, imgsz, parallel, warmup)
    finally:
        detector.close()
    height, width = selected[0][1].shape[:2]
    return {
        "kind": "remote_gpu_timing_raw",
        "started_at": started_at,
        "definitions": {
            "inference_ms": "detect() no serviço, informado pela resposta",
            "request_ms": "requisição HTTP medida no cliente; contém inference_ms",
            "detect_call_ms": "chamada completa no cliente (redução, JPEG, requisição); contém request_ms",
            "analyses_per_second": "respostas válidas fora do aquecimento / janela entre o primeiro "
                                   "início e o último fim; envio saturado, não taxa de exibição",
        },
        "conditions": {
            "video_file": Path(video).name, "video_sha256": sha256(video),
            "frames_requested": frames, "frames_sent": len(selected), "frame_step": step,
            "processed_size": [width, height], "imgsz": imgsz, "parallel": parallel,
            "warmup_excluded": warmup, "timeout_s": timeout,
            "url_recorded": False, "token_recorded": False,
            "network": None,
        },
        "service": {key: health.get(key) for key in ("gpu", "device") if key in health},
        "client": {"python": platform.python_version(), "platform": platform.platform()},
        "summary": summarize(rows),
        "rows": rows,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--quadros", type=int, default=200)
    parser.add_argument("--passo", type=int, default=2)
    parser.add_argument("--imgsz", type=int, default=768, help="768 = padrão do modo tempo real")
    parser.add_argument("--paralelo", type=int, default=4, help="1 a 8; padrão 4 = REMOTE_PARALLEL")
    parser.add_argument("--aquecimento", type=int, default=5, help="Primeiras requisições fora do resumo")
    parser.add_argument("--max-dim", type=int, default=1280)
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--rede", help="Descrição livre da conexão, por exemplo 'fibra residencial, Wi-Fi'")
    args = parser.parse_args(argv)
    try:
        if not args.video.is_file():
            raise ValueError(f"Vídeo não encontrado: {args.video}")
        if args.saida.exists():
            raise ValueError(f"{args.saida} já existe; registros brutos não são sobrescritos.")
        result = run(args.video, args.quadros, args.passo, args.imgsz, args.paralelo,
                     args.aquecimento, args.max_dim, args.timeout)
        result["conditions"]["network"] = args.rede
        args.saida.parent.mkdir(parents=True, exist_ok=True)
        args.saida.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                              encoding="utf-8")
        summary = result["summary"]
        print(json.dumps({key: summary[key] for key in summary}, ensure_ascii=False, indent=2))
        print(f"Registro bruto gravado em {args.saida}.")
        return 0 if summary["measured_ok"] else 1
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Medição não concluída: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
