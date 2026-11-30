# Classificadores de aparência

| Arquivo | Recorte | Classes | SHA256 (início) |
|---|---|---|---|
| `epi_cabeca_mnv3s.pt` | cabeça de frente (`head_geometry`, folga de 10%) | 0 = sem capacete, 1 = capacete | `dcc836bc053d7b8a` |
| `epi_cabeca_lado_mnv3s.pt` | cabeça de lado ou de costas | idem | `18e93062f5552558` |
| `epi_tronco_mnv3s.pt` | tronco (`vest_roi`) | 0 = sem colete, 1 = colete | `dc5f5c37aae0b837` |

Arquitetura: MobileNetV3-small do torchvision, iniciada com os pesos ImageNet e
ajustada em recortes de 96 × 96 px (8 épocas, AdamW, CPU). Uso em
`core/appearance.py`: a rede só **veta** um "presente" da regra de cor quando a
probabilidade do EPI fica abaixo de `APPEARANCE_VETO` (0,10, em `config.py`).
Com o rosto de frente (nariz e os dois olhos), julga a rede que aprendeu bonés;
de lado ou de costas, a rede treinada sem eles.

## Dados de treino

- **Construction Site Safety Image Dataset**, Roboflow Universe Projects,
  republicado no Kaggle por snehilsanyal. Licença **CC BY 4.0**
  (<https://creativecommons.org/licenses/by/4.0/>). Classes usadas:
  Hardhat / NO-Hardhat (cabeça) e Safety Vest / NO-Safety Vest (tronco).
  <https://universe.roboflow.com/roboflow-universe-projects/construction-site-safety>
- Só na rede `epi_cabeca_mnv3s.pt`: 590 recortes de chapéus e bonés do **Open
  Images V7** (classe "Hat", conjuntos validation e test; anotações CC BY 4.0,
  imagens CC BY 2.0, <https://storage.googleapis.com/openimages/web/index.html>),
  como "sem capacete". 14 capacetes rotulados como chapéu foram retirados à mão.
- Recortes por pose de 8 vídeos de **ajuste** do Pexels e do Mixkit
  (`evaluation/candidatos-pexels.md`). Os 2 vídeos da avaliação histórica e os
  19 vídeos de teste **não** entraram no treino.

Validação nos recortes separados: 99% (cabeça com bonés), 98% (cabeça de lado) e 97% (tronco). Esse número é
otimista, porque a validação inclui quadros dos mesmos vídeos de ajuste. A
avaliação que importa está em `evaluation/results/melhoria-2026-11-29/`.

Reprodução: `treino/README.md`.

## Onde roda

Só no processamento local (`server.py`, `detect.py`, `render.py`, avaliação). O
pacote da GPU remota (Kaggle) aceita apenas código Python até 10 MB; nesse modo,
as decisões usam só as regras de cor e superfície.
