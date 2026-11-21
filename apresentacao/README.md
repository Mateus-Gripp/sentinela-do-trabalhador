# Apresentação e exportação dos documentos

`gerar_slides.js` é a fonte do conteúdo dos slides e da fala. Ele produz
`sentinela-apresentacao.pptx`, `sentinela-apresentacao.html` e `roteiro.md`.
`evidencias.md` aponta as fontes e os limites dos números históricos.

O gerador usa Node.js e PptxGenJS 3.12. Instale essa dependência em uma pasta de
ferramentas de sua preferência e indique seu `node_modules` no `NODE_PATH`:

```bash
NODE_PATH=/caminho/ferramentas/node_modules node apresentacao/gerar_slides.js
```

`PLANO_B=1` gera uma versão com ilustrações esquemáticas em lugar das capturas dos
vídeos. Os clipes vêm do Pexels, sob a licença do site; ver `docs/academico/procedencia-videos.md`.
Essa variante não modifica os números da avaliação histórica.

As fontes da proposta e do relatório estão em `docs/academico/`. Para exportar os
três PDFs com Chromium ou Chrome instalado localmente:

```bash
python3 apresentacao/exportar_pdf.py --browser /caminho/chromium
```

A proposta e o relatório seguem a formatação dos trabalhos em LaTeX da disciplina:
capa com o brasão da UFSC, sumário com números de página, Latin Modern 12 pt
(`docs/academico/fonts/`) e margens de 2,5 cm. O sumário é montado em duas
passagens e exige `pypdf`, listado em `requirements-dev.txt`.

O exportador também procura navegadores no PATH e no cache local do Playwright.
Ele usa um perfil temporário separado. Em contêineres sem suporte ao sandbox do
navegador, acrescente `--no-sandbox`. Não baixa ferramentas, fontes, modelos ou
vídeos. As bibliotecas necessárias ao navegador devem estar disponíveis no sistema.

Para usar a conversão nativa do PPTX pelo LibreOffice, acrescente
`--soffice /caminho/soffice`. Sem essa opção, o PDF dos slides vem do HTML gerado
pelas mesmas chamadas de conteúdo; a diagramação pode diferir da do PowerPoint.
Sempre confira o PDF final antes de apresentar.

Os PDFs da proposta e do relatório ficam em `docs/academico/`, e o dos slides em
`apresentacao/`. O exportador atualiza as cópias antigas em `output/` para evitar
entregar documentos com nome, dados ou interface de uma revisão anterior.

Os resultados dos slides foram preservados como históricos. A reexecução do mesmo
protocolo com o código corrigido (`python3 -m evaluation.rerun`) reproduziu esses
números; veja `evaluation/README.md` para avaliações com outros vídeos.

O arquivo enviado na atividade é `docs/academico/relatorio.pdf`, que referencia o
código pelo repositório (tag `entrega-eel7815`). Como reserva, caso o professor
exija o código dentro do PDF, gere a versão com fontes:

```bash
python3 apresentacao/gerar_relatorio_fontes.py --browser /caminho/chromium
```

Esse comando incorpora o relatório e os fontes do núcleo do processamento
(`config.py` e módulos de `core/`) em
`docs/academico/relatorio-com-fontes.pdf`, com índice, linhas numeradas e hashes.
A opção `--html-only` prepara apenas a fonte de impressão; `--no-sandbox` atende
contêineres que exigem essa opção do navegador. Interface, servidor, GPU remota,
avaliação e testes ficam só no repositório, para manter o PDF curto. Configurações locais e credenciais não são incorporadas.
Os vídeos, pesos e dados históricos completos são entradas externas descritas no
documento. O comando também copia somente o PDF final para `output/submissao/`.
Essa versão é só reserva; o envio padrão é o `relatorio.pdf`.
