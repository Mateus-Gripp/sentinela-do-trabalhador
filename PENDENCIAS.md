# Pendências da entrega EEL7815

Checklist do que falta para a submissão e a apresentação. Marque `[x]` ao concluir.
Itens marcados como **obrigatórios** bloqueiam a entrega; os **opcionais** reforçam
o trabalho, e o relatório já declara essas limitações enquanto não forem feitos.

Prazo da atividade: **04/12/2026 às 23:57 (America/Sao_Paulo)**, somente PDF ou
notebook. Arquivo a enviar: `docs/academico/relatorio.pdf` (um único PDF). O código fica no
GitHub, na tag `entrega-eel7815`, referenciada no Apêndice B e na referência [10].

## Obrigatório antes da submissão

- [x] **Matrícula.** 23150245 preenchida na proposta e no relatório.
- [x] **Fonte e licença dos vídeos.** Pexels, vídeos nº 10817415 (galpão) e 8965526
      (obra), licença do site. Evidência em `docs/academico/procedencia-videos.md`.
- [x] **Regenerar os documentos** depois de preencher os campos acima
      (comandos em `apresentacao/README.md`; o PDF com fontes por último).
- [ ] **Deixar o código acessível ao professor:** tornar o repositório público (ou
      convidá-lo como colaborador) e enviar a tag `entrega-eel7815` ao GitHub. Testar o link
      https://github.com/Mateus-Gripp/sentinela-do-trabalhador/tree/entrega-eel7815 numa janela anônima.
- [ ] **Revisar o PDF final:** capa, sumário, figuras legíveis e o link do Apêndice B.
- [ ] **Enviar só o PDF** `relatorio.pdf` na atividade, até 04/12 às 23:57.
      Reserva, se o professor exigir o código no PDF: `relatorio-com-fontes.pdf`.

## Apresentação (03/12 a 10/12, data a combinar com a turma)

- [ ] Combinar a data com a turma.
- [ ] Ensaiar com `apresentacao/roteiro.md` (6 slides principais, cerca de 5 min,
      e 4 de reserva para perguntas).
- [x] Versão com capturas reais liberada: a licença do Pexels permite o uso.
- [ ] Testar o PDF ou PPTX no computador da sala.

## Opcional: dados novos (fortalecem o trabalho)

- [ ] **Avaliação com vídeos novos.** A versão corrigida já foi validada no protocolo
      histórico (ver abaixo); falta ampliar a amostra. Vídeos não usados no
      ajuste, de preferência com pessoas **sem capacete**. Fluxo em
      `evaluation/README.md`:
      `python3 -m evaluation.annotation modelo` → anotar à mão →
      `python3 -m evaluation.annotation verificar` → `python3 -m evaluation.evaluate video`.
- [ ] **Registro bruto da GPU.** Com o notebook do Kaggle em execução:
      `python3 -m evaluation.remote_timing --video ... --saida output/tempos-gpu-AAAA-MM-DD.json`.
      Repetir com `--paralelo 1` e `--paralelo 4`.
- [ ] Incorporar os resultados novos ao relatório e aos slides como avaliação
      **nova**, separada da histórica (os arquivos em
      `evaluation/results/historical/` não devem ser alterados).

## Já resolvido nesta revisão

- [x] Duração da não conformidade exibida por pessoa, não por EPI (com teste de regressão).
- [x] Slides, fala e relatório descrevem concordância nos pares atribuídos pelo protocolo.
- [x] Falhas separadas em localização, classificação bruta e resultado estabilizado.
- [x] `inference_ms` distinguido da duração total da requisição, sem nova medição.
- [x] 768 px e `REMOTE_PARALLEL = 4` descritos como configuração padrão (1 a 8).
- [x] `config.py` sem alegação de calibração total.
- [x] Margem do colete com 0,088 / 0,103 e limiar 0,090.
- [x] Ferramentas de anotação e de registro de tempos da GPU, com testes.
- [x] **Versão corrigida validada** no protocolo histórico (`python3 -m evaluation.rerun`):
      mesmos 738 pares, pontuações idênticas, nenhum veredito alterado, mesmos alertas
      falsos. Resultado em `evaluation/results/current/` e na Seção 5.8 do relatório.
