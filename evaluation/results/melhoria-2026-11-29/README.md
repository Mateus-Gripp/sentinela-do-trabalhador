# Melhoria de 29/11/2026: superfície e classificador aprendido

Objetivo: reduzir dois erros encontrados no teste exploratório dos 27 vídeos
novos (`evaluation/candidatos-pexels.md`): boné, gorro e touca reconhecidos como
capacete, e camisa, uniforme ou macacão reconhecidos como colete. A regra
original media só **cor**.

## Etapa 1: regras de superfície (`core/detector.py`, `config.py`)

| Regra | Antes | Agora |
|---|---|---|
| Capacete colorido | Matiz industrial, cobertura ≥ 0,22, desvio do brilho ≤ 62 | Também saturação média ≥ 150 (tinta plástica) e textura ≤ 40 (média do \|Laplaciano\| no interior da máscara) |
| Capacete branco | Claro, pouco saturado, desvio ≤ 46 | Também textura ≤ 14 (rede de touca descartável tem trama) |
| Colete laranja/vermelho | Faixa de matiz | Se a cor dominante do tronco é quente (mediana H < 17 ou > 160), saturação média ≥ 112 e brilho médio ≥ 110; abaixo disso, cobertura 0 |
| Colete amarelo | Matiz até 32 | Matiz até 38 (amarelo-limão, mediana 33–34 no galpão) |

## Etapa 2: classificador aprendido (`core/appearance.py`, `models/`)

Duas MobileNetV3-small (pesos ImageNet) ajustadas em recortes de 96 × 96 px da
cabeça (capacete × sem capacete) e do tronco (colete × sem colete). Dados: base
Construction Site Safety (Roboflow, **CC BY 4.0**) e recortes por pose dos 8 vídeos
de ajuste. Os 2 vídeos históricos e os 19 de teste **não** entraram no treino.
A rede só **veta** um "presente" da regra de cor quando a probabilidade do EPI
fica abaixo de 0,10; nunca transforma ausência em presença. Treino e crédito da
base em `models/README.md` e `treino/`.

### Etapa 3: bonés como exemplos negativos

A primeira rede de cabeça não separava o boné vermelho liso: na base de treino,
"sem capacete" é quase sempre cabelo. Foram acrescentados **590 recortes de chapéus
e bonés do Open Images** (classe "Hat"; anotações CC BY 4.0, imagens CC BY 2.0),
depois de retirar à mão 14 que eram capacetes rotulados como chapéu. O vídeo do
entregador continuou fora do treino.

Com essa rede valendo para todos os ângulos, 171 pares históricos passaram a
"sem capacete": de costas, o capacete verde do galpão parece um boné. Por isso a
rede nova só julga com o **rosto de frente** (nariz e os dois olhos com confiança
≥ 0,5); de lado ou de costas julga a rede anterior. Com um olho só, ainda 9 pares
mudavam; com os dois, nenhum.

Duas ideias clássicas foram testadas e **descartadas** por não separarem os casos:
cor das mangas (o braço de pessoas pequenas cai sobre o colete, e há jaquetas de
alta visibilidade com manga) e altura da cabeça acima dos olhos (o boné vermelho
ficou com razão 0,92, acima de vários capacetes, 0,61–0,95).

## Avaliação histórica (mesmo protocolo, mesmos 738 pares)

`reexecucao-protocolo-historico.json`, gerado com o código final (etapas 1 a 3):

- Vereditos estáveis: **nenhum mudou**. Colete TP 211 / FP 0 / FN 0 / TN 527; capacete TN 738.
- Caixas extras e alertas falsos: iguais ao registro anterior.
- **Margem do colete no galpão:** jaleco, cobertura máxima 0,088 → 0,059 (768 px) e
  0,095 → 0,049 (1280 px); colete amarelo-limão, mínima 0,103 → 0,682. Os 2 erros brutos
  de colete a 1280 px deixaram de ocorrer.
- Custo: leituras brutas de capacete visto de costas no galpão passaram a "ausente"
  em 1,4% a 2,4% das análises (a base de treino tem sobretudo pessoas de frente); o
  voto temporal manteve todos os vereditos estáveis.

## 27 vídeos novos (teste exploratório)

`comparacao-27-videos.txt`: fração das análises da trilha principal de cada vídeo
em que o veredito coincide com a referência **visual** (sem anotação quadro a
quadro; não é taxa de acerto).

| Conjunto | Capacete: cor → superfície → rede → com bonés | Colete: cor → superfície → rede |
|---|---|---|
| Teste (19 vídeos fora do ajuste e do treino; 17 com rótulo de capacete, 18 de colete) | 74% → 83% → 87% → **91%** | 44% → 88% → **95%** |
| Ajuste (8 vídeos; a rede foi treinada com eles) | 80% → 98% → 98% → 98% | 50% → 77% → 88% |

Exemplos: **boné vermelho do entregador, capacete 4% → 21% → 21% → 78%**; camisa
vermelha do entregador, colete 0% → 71%; gorro vermelho do armazém 10% → 63%;
gorro azul 0% → 100%; uniformes bege/marrom 0% → 86–100%.

Um vídeo piorou na etapa 3: **5100046**, homem colocando um capacete laranja com as
duas mãos sobre ele, de frente; a rede com bonés vetou o capacete real em parte das
análises (58% → 37%).

## O que continua errado

- **Boné vermelho do entregador** (31136): 78%; ainda passa como capacete em parte das análises, sobretudo de lado.
- **Capacete sendo ajustado com as mãos** (5100046): 37%; mãos e capacete juntos confundem a rede.
- **Pessoa muito pequena** (aeroporto): o colete amarelo-limão ocupa poucos pixels.

## Limitações desta avaliação

- Referência visual por vídeo, conferida em 4 quadros anotados; sem caixas nem
  estados anotados por pessoa e quadro.
- Vídeos da mesma produção ficaram nos dois conjuntos (série do armazém
  4293960/4292299/4295734/4293956; fábrica têxtil 31373748/31007051), o que
  reduz a independência do conjunto de teste.
- O classificador roda no processamento local. No modo GPU remota (Kaggle), o
  pacote enviado aceita só código Python até 10 MB; ali valem apenas as regras de
  cor e superfície.
- Os números históricos do relatório e dos slides não foram alterados; esta
  pasta registra uma revisão posterior.
