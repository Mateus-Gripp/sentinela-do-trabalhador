[Projeto](../README.md) / [Documentação](README.md) / Direção visual

# Direção visual do painel

Pesquisa realizada em 20 de novembro de 2026 para melhorar a apresentação dos
widgets e a leitura do Sentinela do Trabalhador.

## As 10 fontes pesquisadas

| Fonte oficial | Referência consultada | Aplicação no projeto |
|---|---|---|
| Material Design 3 | [Cards — documentação oficial dos componentes Material](https://github.com/material-components/material-components-android/blob/master/docs/components/Card.md) | Agrupar conteúdo e ações relacionados em cards com título e área de conteúdo definidos. |
| IBM Carbon | [Spacing](https://www.carbondesignsystem.com/building-blocks/foundations/spacing/overview) | Usar uma escala consistente de espaçamento dentro dos widgets e entre as seções. |
| Microsoft Fluent 2 | [Iconography](https://fluent2.microsoft.design/iconography) | Escolher ícones reconhecíveis para ações e estados, com rótulos que expliquem sua função. |
| Atlassian Design | [Spacing](https://atlassian.design/foundations/spacing/) | Organizar a densidade do painel com intervalos de 8, 12, 16, 24 e 32 pixels. |
| GitHub Primer | [Typography](https://primer.style/product/css-utilities/typography/) | Diferenciar títulos, indicadores e informações secundárias sem perder a hierarquia semântica. |
| Radix Themes | [Color](https://www.radix-ui.com/themes/docs/theme/color) | Separar cores de superfície, controles, textos e estados em variáveis CSS reutilizáveis. |
| shadcn/ui | [Card](https://ui.shadcn.com/docs/components/base/card) | Definir cabeçalhos, conteúdo e ações previsíveis nos widgets. |
| Lucide | [Icon design guide](https://lucide.dev/guide/design/icon-design-guide) | Manter a coerência visual dos ícones em uma grade de 24 pixels, com traço e proporções consistentes. |
| W3C WAI | [WCAG 2.2 — Contrast (Minimum)](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) | Conferir o contraste do texto com o fundo e manter rótulos além das cores dos estados. |
| GOV.UK Design System | [Type scale](https://design-system.service.gov.uk/styles/type-scale/) | Usar uma escala tipográfica e unidades relativas para melhorar a leitura em diferentes telas. |

As referências orientam decisões de design. A implementação usa os templates
Flask/Jinja do projeto, CSS e JavaScript nativos.

## Aparência e organização

- Fundo azul-escuro, superfícies discretas e verde como destaque das ações principais.
- Indicadores no topo: pessoas monitoradas, conformes, pessoas que requerem atenção
  e avaliações inconclusivas.
- Vídeo em uma área própria, com controles de reprodução fora da imagem.
- Cards de conformidade e desempenho ao lado do vídeo em telas grandes.
- Eventos recentes e avaliação experimental de luvas em seções próprias.
- Layout adaptável, com rolagem normal da página em telas menores.
- Marca vetorial própria com escudo, capacete e verificação.

## Leitura e interação

O corpo usa tamanho base de 16 pixels. Rótulos regulares usam 14 pixels e
informações secundárias usam 12 a 13 pixels. Os valores numéricos usam algarismos
de largura fixa para reduzir deslocamentos durante a atualização.

Os controles têm foco visível. Os ícones decorativos ficam ocultos dos leitores de
tela; botões com apenas ícones possuem nomes acessíveis. Os dialogs nativos
permitem navegar pelo teclado, fechar com Escape e retornar ao controle de origem.
As transições respeitam a preferência por movimento reduzido.

Os estados de conexão, alertas e indicadores usam dados das APIs existentes.
Antes de receber os dados, o painel mostra que está aguardando o monitoramento.
Em uma interrupção de conexão, exibe o estado correspondente e tenta novamente.

## Arquivos

- `templates/index.html`: estrutura do painel e dos dialogs.
- `templates/_icons.html`: macro para ícones decorativos.
- `static/dashboard.css`: cores, tipografia, layout e estados visuais.
- `static/dashboard.js`: controles do painel e atualização dos dados.
- `static/brand-mark.svg`: marca e ícone da aba do navegador.
- `static/icons/sprite.svg`: os 19 ícones Lucide usados no painel.
- `static/icons/LICENSE`: avisos de licença do conjunto de ícones.

Os ícones são distribuídos com o projeto e não exigem chamadas externas durante
o uso do aplicativo.

## Verificação realizada

- Na verificação visual de 20/11/2026, os 144 testes Python então existentes passaram.
- Os fluxos de abrir vídeo, alternar reprodução, configurar processamento,
  desenhar/remover zonas e entrar/sair de tela cheia foram verificados no Chromium.
- A recuperação de conexão e o estado sem pessoas foram conferidos no navegador.
- O layout foi conferido em larguras de 320, 360, 390, 768, 1280 e 1440 pixels,
  sem rolagem horizontal.
- A auditoria automatizada com axe não reportou violações nos estados avaliados da
  página principal e do diálogo de configurações. O fluxo verificado terminou sem
  erros de JavaScript.

![Painel de monitoramento](images/painel-monitoramento.png)

[Prévia em tela de celular](images/painel-monitoramento-mobile.png).
