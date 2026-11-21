# Material da disciplina EEL7815

As fontes canônicas são [proposta.html](proposta.html) e
[relatorio.html](relatorio.html), revisadas em 21/11/2026. Abra no navegador para
leitura ou impressão. Os PDFs na mesma pasta são exportações dessas fontes.
`output/` contém cópias geradas e continua ignorado pelo Git.

Para a atividade **Submissão de relatório com programas fontes**, envie
[relatorio.pdf](relatorio.pdf): descrição, resultados e discussão, com os programas
fontes referenciados no Apêndice B e na referência [10] pelo repositório, na tag
`entrega-eel7815` (https://github.com/Mateus-Gripp/sentinela-do-trabalhador/tree/entrega-eel7815). O repositório precisa estar
acessível ao professor (público ou com acesso concedido) e a tag precisa estar no
GitHub. O prazo informado na atividade é **04/12/2026 às 23:57 (America/Sao_Paulo)**.

Reserva: se o professor exigir o código dentro do PDF, use
[relatorio-com-fontes.pdf](relatorio-com-fontes.pdf), que acrescenta o código do
núcleo do processamento como Apêndice C.

O [plano de ensino](../../EEL7815_Disciplina_2026.2%20_Adap.pdf) enquadra o trabalho
no tema 3, de monitoramento de áreas. A conexão técnica está na aquisição,
filtragem, segmentação HSV, morfologia, cobertura, limiarização e interpretação.
O plano atribui 20% aos relatórios e 80% às apresentações; não exige que o projeto
use todos os tópicos do programa nem que treine um modelo próprio.

Os resultados de quatro pessoas em dois clipes são **históricos**, anteriores às
correções de duração, estados não avaliados e conformidade por zona. Foram
preservados, sem atribuir a eles uma nova validação da implementação corrigida.
O [protocolo de avaliação](../../evaluation/README.md) explica a recontagem e a
execução de avaliações novas.

O que ainda falta para a entrega está no checklist [PENDENCIAS.md](../../PENDENCIAS.md).

O trabalho é individual, de **Mateus Gripp Pereira**. Matrícula: 23150245.
A origem dos vídeos (Pexels) está registrada em [procedencia-videos.md](procedencia-videos.md).
Curso e fase não foram informados e não são presumidos. A autoria do projeto e
da integração é individual; os modelos e componentes de terceiros são
identificados no relatório.

A apresentação atual está em [apresentacao/](../../apresentacao/), com seis
slides principais e quatro de reserva. O gerador produz PPTX, HTML e roteiro
a partir do mesmo conteúdo. O arquivo antigo em `output/apresentacao/` é apenas
uma exportação de compatibilidade da apresentação atual.

Para verificar a implementação antes da apresentação:

```bash
.venv/bin/python -m ruff check .
.venv/bin/python -m pytest -q
node --test tests/dashboard.test.cjs
```

Para gerar os PDFs compactos, use o comando documentado em
[apresentacao/README.md](../../apresentacao/README.md). Para atualizar a versão de
submissão depois de corrigir dados acadêmicos ou programas, execute:

```bash
python3 apresentacao/gerar_relatorio_fontes.py --browser /caminho/chromium
```

Se o ambiente de execução exigir, acrescente `--no-sandbox`. A opção
`--html-only` regenera apenas `relatorio-com-fontes.html` para inspeção antes da
impressão. O gerador utiliza ferramentas locais e não preenche dados pessoais. Confira o PDF regenerado antes de submetê-lo.
