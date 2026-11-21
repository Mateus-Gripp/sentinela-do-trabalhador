[Projeto](../README.md) / [Documentação](README.md) / Detecção de EPI

# Como o sistema avalia os equipamentos

O Sentinela combina estimativa de pose, regras de aparência e acompanhamento
temporal. O YOLOv8-pose detecta pessoas e pontos do corpo; a avaliação de colete,
capacete e luvas é realizada pelas regras do projeto.

## Fluxo de análise

```mermaid
flowchart TD
    A[Webcam, arquivo ou câmera IP] --> B[Captura do quadro]
    B --> C[YOLOv8-pose: pessoas e pontos do corpo]
    C --> D[Regiões de análise dos equipamentos]
    D --> E[Regras de colete, capacete e luvas]
    E --> F[Rastreamento e estabilização]
    F --> G[Painel, marcações e estatísticas]
```

No modo Tempo real, o acompanhamento de movimento atualiza a posição das marcações
entre as análises. Os vereditos de EPI são atualizados quando uma nova análise é
concluída. Consulte [modos e desempenho](desempenho.md).

## Pose: onde procurar cada EPI

Cada pessoa tem uma caixa e pontos do corpo. Ombros e quadris delimitam a região
do tronco; a geometria da cabeça define a região do capacete; cotovelos e punhos
ajudam a estimar as regiões das mãos.

| Região | Equipamento | Informação usada |
|---|---|---|
| Tronco | Colete | Faixas de cor dentro da região estimada pela pose |
| Cabeça | Capacete | Cobertura e uniformidade dentro de uma máscara elíptica |
| Mãos | Luvas experimentais | Cor configurada e indícios de pele exposta |

Os pontos faciais servem como refinamento da estimativa da cabeça quando são
coerentes com a pose. Isso ajuda a lidar com pessoas de perfil ou de costas.

## Colete

A análise mede a cobertura das faixas de cor do colete na região entre os ombros e
a bacia. Um fechamento morfológico preenche pequenos intervalos na máscara de cor,
como os que podem aparecer em material refletivo sob iluminação irregular.

A pontuação é comparada com `VEST_THRESH`. Ela representa cobertura de cor e não
uma probabilidade de que a pessoa esteja usando o equipamento.

Uma região indisponível ou pequena demais produz **não avaliado**, em vez de
ausência. Uma região válida abaixo do limiar indica ausência provável pelas
regras; roupas e objetos de cores semelhantes ainda podem confundir a análise.

## Capacete

A região da cabeça é avaliada com uma máscara elíptica. A análise combina a
aparência da superfície com exclusão de pele e cabelo antes de comparar o resultado
com `HELMET_THRESH`.

A elipse delimita onde medir; ela não verifica o contorno real de um capacete.
A uniformidade é aproximada pelo desvio-padrão do brilho. Uma região indisponível
ou pequena demais fica **não avaliada**.

Os recortes definidos pela pose reduzem a influência de áreas próximas à cabeça,
como paredes e teto. A estimativa pode falhar quando a cabeça está pequena, cortada,
oculta ou quando os pontos do corpo são imprecisos.

## Luvas experimentais

O protótipo procura luvas azuis por padrão. As regiões das mãos são estimadas
pelos cotovelos e punhos; não há um modelo treinado especificamente para luvas.

| Estado do par | Como interpretar |
|---|---|
| **Par detectado** | As duas regiões das mãos apresentaram a cor configurada |
| **Ausência provável** | Pelo menos uma região apresentou indícios de pele exposta |
| **Não avaliado** | As mãos estavam pequenas, ocultas, sem pose confiável ou inconclusivas |

Uma mão detectada e outra oculta não confirmam o par. As leituras por mão são
instantâneas e seguem a ordem esquerda/direita anatômicas. O resultado do par é
estabilizado entre quadros; quando fica não avaliado, esse histórico é limpo.

Objetos, mangas e fundos da cor-alvo podem confundir a análise. A máscara de pele
também tem limitações. Os vídeos de demonstração não constituem uma avaliação de
precisão de luvas.

Veja como [configurar a cor e a exigência de luvas](configuracao.md#luvas-experimentais).

## Rastreamento e estabilização

O detector avalia um quadro por vez. O tracker associa as pessoas entre os quadros
e mantém um histórico para reduzir oscilações nos resultados.

| Componente | Responsabilidade |
|---|---|
| `SentinelaDetector` | Produzir detecções e pontuações para a imagem analisada |
| `Tracker` | Manter IDs temporários, estabilizar estados e acompanhar ocorrências |
| `MotionPreview` | Acompanhar visualmente as marcações entre análises no modo Tempo real |

Os IDs não são identidades pessoais. O sistema não realiza reconhecimento facial.
A votação usa `STABILIZE_RATIO`: com o padrão 0,40, três leituras positivas em
seis bastam para presença; não é uma maioria estrita. Uma leitura não avaliada
limpa o histórico daquele equipamento para não conservar um resultado antigo.

A duração começa em zero na primeira análise não conforme. É calculada pela
diferença entre timestamps: índice/FPS nominal para arquivos (taxa constante) e
relógio monotônico de captura para câmera. Vídeos com taxa variável exigem
timestamps PTS, cuja leitura não está implementada. A ocorrência é encerrada ao ficar conforme ou inconclusiva, perder
a trilha ou reiniciar a linha do tempo. Esse intervalo mede as observações da
trilha, sem determinar o instante exato em que o equipamento foi retirado.

Filtros de proporção e coerência dos pontos do corpo reduzem detecções espúrias.
Os limites usados estão em `MAX_ASPECT`, `MIN_KEYPOINTS` e `KEYPOINT_MIN_CONF`.
Eles não eliminam todos os falsos positivos.

## Conformidade e zonas

Colete e capacete são exigidos globalmente e avaliados independentemente. Luvas
entram na política global quando `REQUIRE_GLOVES` está ativo. Os três equipamentos
podem ficar não avaliados. Ausência provável de qualquer item exigido prevalece
sobre pendências; sem ausência, uma pendência torna a conformidade inconclusiva.

No painel web, o editor de zonas adiciona requisitos a áreas específicas. A janela
local e a exportação não carregam esses polígonos. Os resultados por zona
aparecem nas detecções de cada pessoa e também entram nos contadores e alertas.
Os requisitos da zona somam-se à política global; uma zona não dispensa colete ou
capacete exigidos globalmente. Por exemplo, luvas ausentes numa zona que as exige
tornam a pessoa não conforme mesmo com `REQUIRE_GLOVES` desativado.

## Avaliar em outro ambiente

Para adaptar os limites, separe vídeos para ajuste e para verificação. Compare os
resultados com uma avaliação manual e inclua variações de iluminação, distância,
oclusão e aparência dos equipamentos.

Os exemplos incluídos demonstram o funcionamento. Eles não estabelecem a precisão
do sistema em uma operação real. A ferramenta apoia a observação e exige conferência
dos resultados por quem acompanha a operação.

O [protocolo de avaliação](../evaluation/README.md) preserva a evidência histórica
e orienta avaliações novas com referências explícitas. Os números históricos não
foram recalculados como se viessem da implementação atual.

[Configuração](configuracao.md) · [Arquitetura](arquitetura.md) ·
[Histórico de desenvolvimento](../CHANGELOG.md)
