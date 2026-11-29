# Melhoria de 29/11/2026: forma, textura e pigmento

Branch `melhoria-forma-textura`. Objetivo: reduzir dois erros encontrados no teste
exploratório dos 27 vídeos novos (`evaluation/candidatos-pexels.md`):
boné, gorro e touca reconhecidos como capacete, e camisa, uniforme ou macacão
reconhecidos como colete. A regra antiga media só **cor**.

## O que mudou no código

`core/detector.py` e `config.py`:

| Regra | Antes | Agora |
|---|---|---|
| Capacete colorido | Matiz industrial, cobertura ≥ 0,22, desvio do brilho ≤ 62 | Também saturação média ≥ 150 (tinta plástica) e textura ≤ 40 (média do \|Laplaciano\| no interior da máscara) |
| Capacete branco | Claro, pouco saturado, desvio ≤ 46 | Também textura ≤ 14 (rede de touca descartável tem trama) |
| Colete laranja/vermelho | Faixa de matiz | Se a cor dominante do tronco é quente (mediana H < 17 ou > 160), saturação média ≥ 112 e brilho médio ≥ 110; abaixo disso, cobertura 0 |
| Colete amarelo | Matiz até 32 | Matiz até 38 (amarelo-limão, mediana 33–34 no galpão) |

Os limites foram escolhidos com as características medidas nos vídeos de **ajuste**
(os 2 históricos e 8 dos novos); os outros 18 vídeos ficaram só para **teste**.
Testes de regressão sintéticos: `tests/test_appearance_rules.py`.

## Avaliação histórica (mesmo protocolo, mesmos 738 pares)

`reexecucao-protocolo-historico.json`, gerado com o código final:

- Vereditos estáveis: **nenhum mudou**. Colete TP 211 / FP 0 / FN 0 / TN 527; capacete TN 738.
- Caixas extras e alertas falsos: iguais ao registro anterior.
- **Margem do colete no galpão:** jaleco, cobertura máxima 0,088 → 0,059 (768 px) e
  0,095 → 0,049 (1280 px); colete amarelo-limão, mínima 0,103 → 0,682. Os 2 erros brutos
  de colete a 1280 px deixaram de ocorrer.
- Custo: 1 leitura bruta de capacete por resolução no galpão passou a "ausente"
  (acerto bruto 99,5%); o voto temporal manteve o veredito estável.

## 27 vídeos novos (teste exploratório)

`comparacao-27-videos.txt`: fração das análises da trilha principal de cada vídeo
em que o veredito coincide com a referência **visual** (sem anotação manual
quadro a quadro; não é taxa de acerto).

| Conjunto | Capacete | Colete |
|---|---|---|
| Teste (18 vídeos não usados no ajuste) | 74% → 83% | 44% → 88% |
| Ajuste (8 vídeos) | 80% → 98% | 50% → 77% |

Nenhum vídeo piorou. Exemplos: boné preto 47% → 100%; touca azul 28% → 100%;
gorro azul 0% → 100%; uniformes bege/marrom 0% → 86–100%; macacão ferrugem 0% → 100%.

## O que continua errado

- **Tecido vermelho liso** (boné e camisa do entregador, gorro vermelho do armazém):
  cor, saturação e textura iguais às de um EPI vermelho. Descritores de forma na
  região da cabeça (largura, altura, topo da máscara) não separaram esses casos na
  resolução disponível (cabeça com 30–40 px).
- **Pessoa muito pequena** (aeroporto): o colete amarelo-limão ocupa poucos pixels.
- **Fundo dentro do tronco** (marceneiro curvado com furadeira vermelha atrás).
- **Capacete de perfil** (5100046): continua caindo para "ausente" em parte das análises.

Esses casos pedem reconhecimento de forma aprendido (classificador treinado com
classes de EPI) ou imagens de maior resolução.

## Limitações desta avaliação

- Referência visual por vídeo, conferida em 4 quadros anotados; sem caixas nem
  estados anotados por pessoa e quadro.
- Vídeos da mesma produção ficaram nos dois conjuntos (série do armazém
  4293960/4292299/4295734/4293956; fábrica têxtil 31373748/31007051), o que
  reduz a independência do conjunto de teste.
- Os números históricos do relatório e dos slides não foram alterados; esta
  pasta registra uma revisão posterior.
