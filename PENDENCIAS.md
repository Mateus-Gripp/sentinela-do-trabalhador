# Pendências da entrega EEL7815

Checklist do que falta para a submissão e a apresentação. Marque `[x]` ao concluir.
Itens marcados como **obrigatórios** bloqueiam a entrega; os **opcionais** reforçam
o trabalho, e o relatório já declara essas limitações enquanto não forem feitos.

Prazo da atividade: **04/12/2026 às 23:57 (America/Sao_Paulo)**, somente PDF ou
notebook. Arquivo a enviar: `docs/academico/relatorio-com-fontes.pdf` (um único PDF,
sem ZIP, código ou imagens separados).

## Obrigatório antes da submissão

- [ ] **Matrícula.** Preencher o campo `[matrícula]` em `docs/academico/proposta.html`
      e `docs/academico/relatorio.html`.
- [ ] **Fonte e licença dos vídeos.** Preencher `[confirmar a fonte e a licença dos vídeos]`
      na Seção 4 do relatório (autor, URL e licença dos clipes do galpão e da obra).
      Pista não confirmada: o original do galpão se chamava
      `10817415-hd_1920_1080_30fps.mp4`, e a obra é identificada como `8965526`,
      formato típico de bancos de vídeo gratuitos. Abra a página, confira que a cena
      é a mesma e anote a licença antes de atribuir a fonte.
      Sem confirmação: apresentar com `PLANO_B=1` (slides sem quadros dos vídeos) e
      manter a pendência declarada no relatório.
- [ ] **Regenerar os documentos** depois de preencher os campos acima
      (comandos em `apresentacao/README.md`; o PDF com fontes por último).
- [ ] **Revisar o PDF final:** capa, campos destacados em amarelo não devem restar,
      figuras legíveis, Apêndice C com as listagens.
- [ ] **Enviar só o PDF** `relatorio-com-fontes.pdf` na atividade, até 04/12 às 23:57.

## Apresentação (03/12 a 10/12, data a combinar com a turma)

- [ ] Combinar a data com a turma.
- [ ] Ensaiar com `apresentacao/roteiro.md` (6 slides principais, cerca de 5 min,
      e 4 de reserva para perguntas).
- [ ] Decidir entre a versão com capturas reais ou `PLANO_B=1`, conforme a licença
      dos vídeos.
- [ ] Testar o PDF ou PPTX no computador da sala.

## Opcional: dados novos (fortalecem o trabalho)

- [ ] **Nova avaliação de acurácia da versão corrigida.** Vídeos não usados no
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
