[Projeto](../README.md) / [Documentação](README.md) / API HTTP

# API do servidor web

O `server.py` expõe uma interface HTTP para consumir o vídeo anotado e as
estatísticas de fora do processo.

## Stream de vídeo

```
GET /video_feed
```

MJPEG contínuo, pronto para usar direto numa tag `<img>`:

```html
<img src="http://localhost:5000/video_feed">
```

## Estatísticas

```
GET /stats
```

```json
{
  "ok": 4,
  "no_vest": 0,
  "no_helmet": 1,
  "total": 5,
  "compliance": 80,
  "det_fps": 3.2,
  "stream_fps": 12,
  "non_compliant": 1,
  "unknown": 0,
  "with_gloves": 0,
  "no_gloves": 0,
  "gloves_unknown": 5,
  "require_gloves": false,
  "people": [
    {
      "track_id": 3,
      "has_vest": true,
      "has_helmet": false,
      "has_gloves": null,
      "glove_states": [null, null],
      "glove_scores": [null, null],
      "zones": [],
      "vest_score": 0.62,
      "helmet_score": 0.00,
      "violation_seconds": 4.2
    }
  ]
}
```

Os campos `vest_score` e `helmet_score` trazem a cobertura medida, útil
para calibrar os limites num ambiente novo. Separe os vídeos de ajuste dos de
verificação e compare os erros nos dois grupos, com e sem EPI. As pontuações não
são probabilidades calibradas.

`has_vest` e `has_helmet` aceitam `true`, `false` e `null`: presença pelas regras,
ausência provável e região não avaliável, respectivamente. Uma pontuação zero
não basta para distinguir os dois últimos estados; consulte o campo de estado.
`no_vest` e `no_helmet` contam apenas estados `false`, sem incluir `null`.
`violation_seconds` mede o intervalo entre a primeira e a última observação não
conforme da trilha, por timestamps da fonte: índice/FPS nominal em arquivos de taxa constante e
relógio monotônico de captura em câmeras. Vídeos de taxa variável não têm leitura
de PTS implementada. A primeira leitura vale zero; o
intervalo é reiniciado em conformidade, resultado inconclusivo ou perda da trilha.

## Saúde

```
GET /health
```

```json
{ "status": "ok", "model": "yolov8n-pose.pt", "imgsz": 1280 }
```

## Zonas de risco

```
GET  /api/zones
POST /api/zones
```

Corpo do POST:

```json
{
  "action": "add",
  "zone": {
    "name": "Área de carga",
    "requires": ["vest", "helmet", "gloves"],
    "points": [[0.1, 0.2], [0.6, 0.2], [0.6, 0.9], [0.1, 0.9]]
  }
}
```

Coordenadas são normalizadas entre 0.0 e 1.0, então a zona continua
válida se a resolução da câmera mudar. Ações aceitas: `add`, `update`,
`delete` e `replace_all`.


## Estados e exigência de luvas

`has_gloves` é o estado estabilizado do par: `true` quando ambas foram detectadas,
`false` quando há ausência provável em pelo menos uma mão, e `null` quando não há
informação suficiente. `glove_states` e `glove_scores` são leituras instantâneas,
na ordem esquerda/direita anatômicas. A pontuação é cobertura de cor, não uma
probabilidade de acerto. Uma região visível inconclusiva pode ter pontuação numérica
e estado `null`; uma região indisponível tem ambos `null`.

`non_compliant` conta ausências prováveis entre os EPIs exigidos globalmente ou
pelas zonas ocupadas. `unknown`
conta pessoas sem ausência conhecida, mas cuja conformidade não pôde ser confirmada.
Portanto `ok + non_compliant + unknown = total`. Os contadores de luvas são
independentes da exigência: `with_gloves + no_gloves + gloves_unknown = total`.

Se `REQUIRE_GLOVES` for falso, luvas são opcionais fora de zonas que as exigem.
Numa zona com `requires: ["gloves"]`, a ausência ou pendência de luvas também
determina a conformidade geral. O campo `people[].zones` registra
`missing: ["LUVAS"]` para ausência provável ou `unknown: ["LUVAS"]` para avaliação
pendente; colete e capacete usam os mesmos campos. Uma zona sem ausência nem
pendência não aparece nessa lista. As zonas acrescentam requisitos e não removem
as exigências globais.

## Configuração de luvas

`GET /api/settings` inclui `GLOVE_THRESH`, `GLOVE_HSV` e `REQUIRE_GLOVES`.
`POST /api/settings` aceita as mesmas chaves e persiste em `settings_local.json`.

```json
{
  "REQUIRE_GLOVES": true,
  "GLOVE_THRESH": 0.35,
  "GLOVE_HSV": [[[90, 80, 50], [135, 255, 255]]]
}
```

Valores inválidos para essas chaves retornam HTTP 400. Luvas são um protótipo por
cor, sem validação de precisão em campo. Consulte `COMO_RODAR.md` para limitações.

## Modo de reprodução

`GET /api/playback` retorna `{"mode": "realtime"}` ou `{"mode": "analysis"}`.
Para trocar sem reiniciar, envie `POST /api/playback` com esse mesmo formato.

`realtime` é o padrão: o arquivo acompanha seu relógio, pulando quadros em caso de
atraso. As poses são acompanhadas por fluxo óptico entre análises, sem alterar os
vereditos de EPI. Desenhos sem acompanhamento confiável são ocultados.
`analysis` aguarda a análise de cada quadro, podendo reproduzir mais devagar.
`GET /stats` inclui `playback_mode` e `video_time` (posição do arquivo em segundos).

## Processamento local ou GPU do Kaggle

`GET /api/inference` retorna o provedor ativo (`local` ou `kaggle`), a URL e
`token_configured`, sem retornar a credencial. `connected` indica que um detector
foi preparado; use o teste abaixo para confirmar a conexão remota naquele momento.

`POST /api/inference/test` recebe `{"url": "https://…", "token": "…"}` e verifica
a autenticação e o dispositivo CUDA sem ativar o provedor nem enviar vídeo.
`POST /api/inference` recebe os mesmos campos mais `"provider": "kaggle"` para
ativar e persistir a configuração sem reiniciar. Com `{"provider": "local"}`,
volta ao detector deste computador. Falhas no teste preservam o provedor atual.

`GET /api/kaggle/notebook` baixa o notebook e `GET /api/kaggle/bundle` gera e baixa
o ZIP com o código atual. O serviço remoto usa `GET /health` e `POST /detect`,
ambos com `Authorization: Bearer <token-do-notebook>`. Detecções retornam no
sistema de coordenadas do JPEG enviado. Zonas e tracker são locais.

Veja [o guia do Kaggle](../integrations/kaggle/README.md) para iniciar o serviço.
