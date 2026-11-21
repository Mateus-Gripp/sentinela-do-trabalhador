[Projeto](../README.md) / [Documentação](README.md) / Arquitetura

# Arquitetura

## Fluxo por quadro

```mermaid
flowchart TD
    A[Quadro capturado] --> B[YOLOv8-pose: caixas e pontos do corpo]
    B --> C[Filtros de proporção e coerência da pose]
    C --> D[Regiões de análise dos equipamentos]
    D --> E[Cor, forma e cobertura]
    E --> F[Tracker: associação e estabilização]
    F --> G[Esqueleto, rótulos e painel]
```

As [medições de desempenho](desempenho.md) explicam as taxas de análise e exibição.
Os [critérios de EPI](deteccao.md) detalham o que acontece em cada região.

## Módulos

### `core/detector.py`

Concentra a decisão de EPI. A função `detect()` devolve uma lista de
`Detection`, cada uma com o veredito de colete e capacete, a confiança e
os recortes usados na análise.

`head_geometry()` merece atenção: é a função que localiza a cabeça, e a
ordem de prioridade das fontes não é arbitrária. Ombros primeiro
(confiança 0.9+), keypoints faciais só como refinamento validado. A
escala vertical vem da distância topo-da-caixa até o ombro.

### `core/tracker.py`

Mantém identidade entre quadros e estabiliza o veredito. Separado do
detector de propósito: o detector é sem estado, o tracker é o único lugar
que acumula histórico. Isso mantém o detector testável quadro a quadro.

### `core/overlay.py`

Só desenho, nenhuma decisão. Recebe as detecções já resolvidas.

A função `make_canvas()` amplia a tela para colocar o painel **ao lado**
do vídeo em vez de sobre ele. Sobrepor custava os 235 px da direita da
imagem, e é justamente nessa faixa que costuma cair marca de água ou
relógio de câmera.

### `core/capture.py`

Encapsula a leitura da fonte. Para webcam, uma thread mantém o quadro mais
recente disponível. Arquivos usam leitura direta; o pipeline do servidor controla
o avanço conforme o modo de reprodução. Captura, análise e codificação ficam
separadas no `server.py`.

### `core/zones.py`

Zonas de risco como polígonos em coordenadas normalizadas (0.0 a 1.0),
então funcionam em qualquer resolução de câmera.

## Monitoramento no navegador

| Parte | Responsabilidade |
|---|---|
| `server.Pipeline` | Coordenar captura, análise e codificação do vídeo |
| `core/playback.py` | Associar os resultados aos quadros e acompanhar a apresentação |
| `core/motion.py` | Propagar as marcações entre análises no modo Tempo real |
| `templates/index.html` | Estruturar widgets e dialogs do painel |
| `static/dashboard.css` | Definir a apresentação e o comportamento responsivo |
| `static/dashboard.js` | Atualizar indicadores e acionar as APIs |
| `static/monitoring-state.js` | Determinar eventos de conformidade sem tratar pendência como presença |

As respostas da IA podem chegar em instantes diferentes. O pipeline verifica a
origem e a sequência dos quadros para descartar resultados antigos. A API expõe
os resultados em [endpoints HTTP](api.md).

## Decisões de projeto

### Por que pose, e não um detector treinado de EPI

Um detector treinado especificamente para EPI é uma alternativa a comparar com
o método atual. Ele exige imagens anotadas representativas e uma avaliação
independente; sem essa comparação, não é possível afirmar que terá maior precisão.

A abordagem atual reutiliza a pose e permite inspecionar as máscaras e os limites
de cobertura. Ela ainda depende de calibração de cor, iluminação, geometria,
resolução e visibilidade. O projeto não inclui treinamento próprio nem comprova
desempenho industrial.

### Por que o detector é sem estado

`SentinelaDetector.detect()` não guarda histórico. Todo acúmulo fica no
`Tracker`. Isso permite testar a decisão de um quadro isolado e torna
possível compartilhar um único detector entre várias câmeras.

### Por que a resolução é escolhida em tempo de execução

Na exportação de arquivos, três quadros de amostra orientam a escolha entre as
resoluções configuradas. Nas cenas históricas avaliadas, a resolução menor reduziu
o custo e a maior reduziu algumas detecções extras. Esses resultados dependem da
cena e não garantem uma resolução ideal em outro vídeo. O painel em tempo real
limita a entrada a `min(INPUT_SIZE, INPUT_SIZE_NEAR)`.

## Migrando da v1

Ao atualizar da versão 1 para a versão 2, estas são as principais mudanças:

### Configuração

Os nomes de alguns parâmetros mudaram, e os limites foram recalibrados.
Não copie o `config.py` antigo por cima — em vez disso, coloque apenas os
seus ajustes num `settings_local.json`:

| v1 | v2 |
|---|---|
| `WEBCAM_INDEX` | `SOURCE` (aceita índice, arquivo ou RTSP) |
| `WEBCAM_WIDTH` / `WEBCAM_HEIGHT` | `FRAME_WIDTH` / `FRAME_HEIGHT` |
| `WEBCAM_FPS` | `TARGET_FPS` |
| `INPUT_SIZE` | `INPUT_SIZE` + `INPUT_SIZE_NEAR` |
| `VEST_SIDE_THRESH` | removido (a validação lateral saiu junto com o recorte por percentual) |
| `FRAME_SKIP` | removido (a taxa é limitada por `STREAM_FPS`) |

### Código

Se você importava do projeto:

| v1 | v2 |
|---|---|
| `from core.display import Renderer` | `from core.overlay import draw_detections, draw_sidebar, ...` |
| `Renderer().render(frame, dets, zones)` | `make_canvas()` + as funções de desenho |
| `detector.detect()` já estabilizava | `SentinelaDetector.detect()` + `Tracker.update()` |

O detector agora é sem estado. Se você dependia da estabilização embutida,
passe as detecções pelo `Tracker`:

```python
from core.detector import SentinelaDetector
from core.tracker import Tracker, summarize

detector = SentinelaDetector()
tracker = Tracker()

detections = tracker.update(detector.detect(frame))
counts = summarize(detections)
```

### Licença

A v1 declarava MIT, o que era incompatível com a dependência de
Ultralytics YOLOv8 (AGPL-3.0). Se você distribuiu algo derivado da v1 sob
MIT, vale revisar.
