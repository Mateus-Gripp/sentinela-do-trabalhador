[Projeto](../README.md) / [Documentação](README.md) / Desempenho

# Tempo real e desempenho

O painel mostra duas taxas: quantas imagens são exibidas e quantas análises de IA
são concluídas. Elas medem etapas diferentes do sistema.

## Escolha o modo de reprodução

| Modo | Comportamento | Quando usar |
|---|---|---|
| **Tempo real** | Mantém o ritmo do arquivo e acompanha as marcações entre as análises | Observar a operação no ritmo original |
| **Quadro a quadro** | Aguarda a análise de cada imagem antes de avançar | Inspecionar detalhes e conferir os resultados de cada quadro |

O seletor fica abaixo do vídeo. A troca é imediata. No modo Quadro a quadro, um
computador que analisa menos quadros por segundo que a fonte pode reproduzir o
arquivo mais devagar.

## O que acontece entre análises

Captura, inferência e codificação trabalham separadamente. No modo Tempo real,
o fluxo óptico acompanha os pontos da pose entre as análises concluídas.
Esse acompanhamento estima movimento; os vereditos dos equipamentos vêm da IA.

Se não houver histórico confiável ou o resultado ficar antigo, as marcações são
ocultadas até uma nova detecção. Isso evita reutilizar um desenho sem suporte
na imagem atual.

## Gravação de referência incluída

A [demonstração em tempo real](../demo/corredor_armazem_tempo_real.mp4) registra o
pipeline usando CPU local e o arquivo do corredor do armazém como fonte.

| Medida | Registro da captura |
|---|---|
| Duração da gravação | 12,0004 s |
| Avanço do vídeo de entrada | 11,98 s |
| Mediana de análises de IA | 8 análises/s |
| Mediana da exibição | 12 quadros/s |
| Resolução de inferência | 768 |
| Maior lado da imagem | 1280 pixels |
| Threads do PyTorch | 2 |

Os [dados e amostras da captura](../demo/corredor_armazem_tempo_real.json) acompanham
o vídeo. Esses valores descrevem aquela execução; o desempenho depende do hardware,
da cena, da resolução e da carga no computador.

## Resolução e custo de processamento

| Parâmetro | Como afeta a execução |
|---|---|
| `PROCESS_MAX_DIM` | Limita o maior lado da imagem no painel web, preservando a proporção |
| `INPUT_SIZE` | Define a resolução de referência da inferência |
| `INPUT_SIZE_NEAR` | Limita a entrada do modo Tempo real e atende cenas próximas |
| `STREAM_FPS` | Define o alvo da exibição, sem garantir a mesma taxa de análise |
| `TORCH_THREADS` | Ajusta o paralelismo da inferência na CPU |

O modo Tempo real usa `min(INPUT_SIZE, INPUT_SIZE_NEAR)` para a entrada do modelo.
Uma resolução menor pode reduzir o custo e perder pessoas pequenas ou distantes.
O `render.py` escolhe a resolução com amostras da cena, ou aceita `--imgsz` para
fixá-la na exportação.

Para comparar configurações, use a mesma cena, acompanhe as duas taxas do painel
e confira as pessoas e os EPIs que aparecem nos resultados.

## GPU opcional

A demonstração incluída funciona na CPU. Para outra configuração de hardware,
o projeto oferece análise local e conexão com uma sessão de GPU do Kaggle.

Na GPU remota, a inferência acontece no notebook; captura, acompanhamento e exibição
continuam locais. Latência, compressão e disponibilidade da sessão também afetam
o resultado. Consulte o [guia de integração](../integrations/kaggle/README.md).

Os detalhes e medições de versões anteriores estão no [histórico](../CHANGELOG.md).

[Configuração](configuracao.md) · [Arquitetura](arquitetura.md) ·
[Vídeos de demonstração](../demo/README.md)
