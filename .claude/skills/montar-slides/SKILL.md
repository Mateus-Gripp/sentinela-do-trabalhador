---
name: montar-slides
description: Monta uma apresentação técnica do projeto orientada a evidências (ADR-001). Use quando pedirem para montar, refazer ou auditar slides do Sentinela do Trabalhador. Coordena o agente arquiteto-apresentacoes (autor) e o revisor-apresentacoes (auditoria independente) e grava os registros em apresentacao/.
argument-hint: "[guia=auto|<caminho>] [publico=banca] [duracao=10min]"
---

# /montar-slides

Orquestra a produção de uma apresentação do projeto em que cada afirmação
aponta para uma evidência do repositório. A apresentação é consequência dos
fatos encontrados, nunca o ponto de partida.

## Argumentos

`$ARGUMENTS` pode conter, em qualquer ordem:

- `guia=auto` (padrão) ou `guia=<caminho>`: o guia ou roteiro do trabalho.
  Com `auto`, procure `guia*`, `roteiro*`, `rubrica*`, `README*`, `CLAUDE.md`,
  `docs/`, plano de ensino em PDF e anexos na raiz do projeto.
- `publico=<banca|tecnico|geral>` (padrão `banca`).
- `duracao=<N>min`. Sem dado de duração no guia nem no argumento, trabalhe
  com a hipótese de 8 a 12 minutos e 9 a 12 slides, e registre-a como
  hipótese, nunca como exigência do guia.

## Fluxo

Siga a ordem. Não pule etapas e não comece pelos slides.

1. **Entender o guia.** Leia o guia indicado ou encontrado. Grave
   `apresentacao/requisitos-guia.md` com cada exigência e sua origem
   (arquivo e página ou linha): público, tempo, número de slides, conteúdo
   obrigatório, formatação, critérios de avaliação e entregáveis. Se o guia
   não estiver acessível, escreva isso no arquivo e siga com uma estrutura
   provisória. Nunca invente requisitos.

2. **Auditar o projeto e reunir evidências.** Delegue ao agente
   `arquiteto-apresentacoes` a leitura do repositório, com o caminho de
   `requisitos-guia.md`, o público e a duração. Ele produz
   `apresentacao/mapa-sistema.md`, `apresentacao/evidencias.md` e
   `apresentacao/roteiro.md`.

3. **Revisão do roteiro.** Delegue ao agente `revisor-apresentacoes` a
   checagem de `evidencias.md` e `roteiro.md` contra o código e os dados. Se
   houver afirmação sem fonte, número divergente ou capacidade não
   implementada, devolva os pontos ao arquiteto antes de gerar slides.

4. **Gerar os slides.** Com o roteiro aprovado, o arquiteto gera
   `apresentacao/sentinela-apresentacao.pptx` (e o PDF, quando possível) com
   as ferramentas disponíveis no ambiente, sem presumir instalação. Se não
   for possível gerar o arquivo, entregue o roteiro completo e o comando para
   gerar, e diga claramente que o arquivo não existe.

5. **Renderizar e auditar.** O revisor examina o arquivo renderizado
   (imagens dos slides, quando houver como renderizar) e grava
   `apresentacao/revisao.md`: inconsistências corrigidas, pendências,
   problemas visuais (overflow, contraste, sobreposição) e limitações da
   própria revisão. Abrir o PPTX sem olhar os slides não conta como revisão
   visual.

6. **Entregar.** Resuma para o usuário o que foi gerado, o que foi
   verificado, o que ficou pendente e onde estão os arquivos. Não anuncie um
   arquivo que não foi gerado.

Se não for possível rodar os agentes em paralelo, rode as etapas em
sequência, mantendo o revisor independente: ele não edita os slides, só
aponta problemas.

## Regras que valem em todas as etapas

- Toda afirmação de desempenho aponta para uma evidência reproduzível em
  `evidencias.md`. Sem fonte, a afirmação sai do slide ou é rotulada como
  não verificada.
- Score de confiança da inferência não é acurácia. Acurácia, precisão,
  recall e F1 só com ground truth e com a unidade definida (quadro, pessoa ou
  evento) e o denominador explícito.
- Latência e FPS só com hardware, resolução, tamanho da amostra e método de
  medição. Não atribua números de CPU à GPU, nem o contrário.
- Não altere código da aplicação, modelos, datasets ou métricas. Gere apenas
  artefatos em `apresentacao/`, salvo autorização explícita.
- Não inclua credenciais, tokens, endpoints internos (por exemplo, o conteúdo
  de `settings_local.json`) nem dados pessoais. Rostos e placas reais em
  capturas devem ser avaliados antes de entrar no slide.
- Ausência de EPI observada pelo sistema não é prova de infração.
- Não faça commit nem push dos artefatos sem pedido explícito.
