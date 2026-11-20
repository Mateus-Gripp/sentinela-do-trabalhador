[Projeto](../README.md) / [Documentação](README.md) / Configuração

# Ajuste o projeto ao seu ambiente

Os valores padrão estão em [`config.py`](../config.py). Para personalizar uma
instalação, use **Ajustes** no painel ou um arquivo `settings_local.json` na raiz.
Esse arquivo é ignorado pelo Git.

## Pelo painel

Abra **Ajustes**, acima do vídeo. Os controles estão organizados em processamento,
câmera, desempenho e detecção. Salve os ajustes e observe a indicação sobre reinício.
A troca entre CPU e Kaggle usa **Aplicar processamento**.

## Por arquivo

Crie `settings_local.json` com apenas os valores que deseja sobrescrever:

```json
{
  "CONF_THRESH": 0.50,
  "STREAM_FPS": 12,
  "SHOW_ANALYSIS_ZONES": true,
  "REQUIRE_GLOVES": false
}
```

Preserve os outros ajustes já existentes no arquivo. Reinicie o servidor após
editá-lo manualmente. Use JSON válido, com aspas duplas e sem comentários.

## Parâmetros principais

Os padrões abaixo são os definidos no código; a sua instalação pode sobrescrevê-los.

| Parâmetro | Padrão | Efeito |
|---|---|---|
| `SOURCE` | `0` | Webcam, caminho de arquivo ou URL de câmera IP |
| `CONF_THRESH` | `0.20` | Confiança mínima para aceitar uma pessoa |
| `VEST_THRESH` | `0.09` | Cobertura mínima da cor do colete |
| `HELMET_THRESH` | `0.24` | Limite da análise do capacete |
| `MIN_KEYPOINTS` | `4` | Quantidade mínima de pontos confiáveis da pose |
| `INPUT_SIZE` | `1280` | Resolução de referência para a inferência |
| `INPUT_SIZE_NEAR` | `768` | Resolução usada para cenas próximas e como limite do modo Tempo real |
| `PROCESS_MAX_DIM` | `1280` | Maior lado da imagem antes da análise e transmissão web |
| `STREAM_FPS` | `12` | Alvo de atualização da exibição |
| `JPEG_QUALITY` | `70` | Qualidade da imagem JPEG transmitida pelo painel |
| `STABILIZE_WINDOW` | `6` | Tamanho do histórico de estabilização |
| `REQUIRE_GLOVES` | `false` | Inclui luvas na conformidade geral |

A gravação de demonstração usa `CONF_THRESH=0.50`. Esse é um ajuste para a cena
incluída; avalie o resultado antes de usá-lo em outro ambiente.

## Fonte e porta do servidor

O argumento `--source` tem prioridade sobre `SOURCE`. Para usar a fonte salva em
**Ajustes**, inicie `server.py` sem esse argumento.

Para mudar a porta, use `--port 5001` e abra `http://localhost:5001`. A porta também
pode ser definida por `PORT` no arquivo local ou pela variável `EPI_PORT`.

## Luvas experimentais

Para mudar a cor ou os limites, acrescente os parâmetros necessários ao arquivo
local e reinicie o servidor:

```json
{
  "GLOVE_HSV": [[[90, 80, 50], [135, 255, 255]]],
  "GLOVE_THRESH": 0.35,
  "GLOVE_BARE_SKIN_THRESH": 0.45,
  "GLOVE_KEYPOINT_CONF": 0.50,
  "GLOVE_MIN_RADIUS": 6,
  "REQUIRE_GLOVES": false
}
```

Cada faixa contém um limite inferior e um superior em HSV do OpenCV: H de 0 a 179,
S e V de 0 a 255. É possível informar várias faixas. O padrão procura azul.

As duas mãos precisam ter informação suficiente para confirmar o par. Entenda os
[três estados e as limitações da avaliação](deteccao.md#luvas-experimentais).

## Variáveis de ambiente

O arquivo [`.env.example`](../.env.example) lista exemplos opcionais. O projeto lê
variáveis exportadas no ambiente; arquivos `.env` não são carregados automaticamente.

| Variável | Finalidade |
|---|---|
| `EPI_MODEL_PATH` | Selecionar pesos próprios |
| `EPI_PORT` | Escolher a porta do servidor |
| `EPI_TORCH_THREADS` | Definir o número de threads do PyTorch |
| `EPI_USE_OPENVINO` | Ativar pesos exportados para OpenVINO |
| `EPI_INFERENCE_PROVIDER` | Escolher `local` ou `kaggle` |

O arquivo local é aplicado depois dos valores de ambiente. Consulte os parâmetros
permitidos em `_OVERRIDABLE`, no final de `config.py`.

Para a GPU remota e seus dados de conexão, siga o [guia do Kaggle](../integrations/kaggle/README.md).

[Guia de execução](../COMO_RODAR.md) · [Tempo real e desempenho](desempenho.md)
