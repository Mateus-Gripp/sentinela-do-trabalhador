# Pendências da entrega EEL7815

Checklist do que falta para a submissão e a apresentação. Marque `[x]` ao concluir.
Itens marcados como **obrigatórios** bloqueiam a entrega; os **opcionais** reforçam
o trabalho, e o relatório já declara essas limitações enquanto não forem feitos.

Atualizado em 30/11/2026. Versão de entrega: etiqueta `entrega-eel7815-final`
(commit `76289dc`, também na `main`); o link do vídeo entrou depois, no resumo.

## Atividade 1: vídeo e resumo (prazo 30/11/2026, 18:00) — concluída

- [x] **Vídeo no YouTube**, não listado, 3 min 43 s, sistema rodando com narração:
      <https://youtu.be/zKW4ayMTGM8>. Roteiro em `apresentacao/roteiro-video.md`.
- [x] **Resumo de uma página em duas colunas** com o link do vídeo e a tabela de
      concordância: `docs/academico/resumo.pdf`.
- [x] Link e resumo enviados no Moodle ("Submissão de link de vídeo do projeto").

## Atividade 2: relatório (prazo 04/12/2026, 23:57) — obrigatório

Somente PDF ou notebook. Arquivo a enviar: `docs/academico/relatorio-com-fontes.pdf`
(um único PDF, com o código do núcleo no Apêndice C, agora incluindo
`core/appearance.py`). O repositório continua privado; o restante do código é só
referenciado no Apêndice B e na referência [10], que aponta para `entrega-eel7815-final`.

- [x] **Matrícula.** 23150245 preenchida na proposta e no relatório.
- [x] **Fonte e licença dos vídeos.** Pexels, vídeos nº 10817415 (galpão) e 8965526
      (obra), licença do site. Evidência em `docs/academico/procedencia-videos.md`.
- [x] **Revisão final no relatório:** seções 3.8 (regras de superfície e rede de
      verificação) e 5.10 (testes com 27 vídeos novos), resumo, discussão,
      conclusão e referências [11]–[13] (MobileNetV3, Construction Site Safety,
      Open Images).
- [x] **Proposta atualizada:** seção 4.3 e tabela de materiais.
- [x] **Documentos regenerados** (proposta, relatório, relatório com fontes, resumo e
      slides; comandos em `apresentacao/README.md`).
- [ ] **Revisar o PDF final** `relatorio-com-fontes.pdf`: capa, sumário, figuras
      legíveis, Tabela 8 (Seção 5.10) e o Apêndice C.
- [ ] **Enviar só o PDF** `relatorio-com-fontes.pdf` na atividade, até 04/12 às 23:57.
- [ ] *(Opcional)* Se quiser que o professor veja o código completo, convidá-lo como
      colaborador no GitHub (o repositório continua privado; links do GitHub dão 404
      para quem não tem acesso).

## Apresentação (03/12 a 10/12, data a combinar com a turma)

- [ ] Combinar a data com a turma.
- [ ] Ensaiar com `apresentacao/roteiro.md` (7 slides principais, cerca de 6 min,
      e 4 de reserva para perguntas). O slide 6 é o dos testes novos.
- [x] Versão com capturas reais liberada: a licença do Pexels permite o uso.
- [x] Slides atualizados com a revisão final (`apresentacao/sentinela-apresentacao.pdf`
      e `.pptx`).
- [ ] Testar o PDF ou PPTX no computador da sala.

## Opcional: dados novos (fortalecem o trabalho)

- [x] **Vídeos novos com pessoas sem capacete.** 27 vídeos do Pexels e do Mixkit
      (`evaluation/candidatos-pexels.md`): 8 de ajuste e 19 de teste. Referência
      visual por vídeo; resultados em `evaluation/results/melhoria-2026-11-29/`.
- [ ] **Anotar os 27 vídeos quadro a quadro**, para transformar a concordância visual
      em taxa de acerto. Fluxo em `evaluation/README.md`:
      `python3 -m evaluation.annotation modelo` → anotar à mão →
      `python3 -m evaluation.annotation verificar` → `python3 -m evaluation.evaluate video`.
- [ ] **Capacete visto de lado e sendo ajustado com as mãos** no treino da rede de
      cabeça (o vídeo 5100046 piorou de 58% para 37% na última etapa).
- [ ] **Rede de verificação na GPU remota.** O pacote do Kaggle aceita só código
      Python até 10 MB; nesse modo valem apenas as regras de cor e superfície.
- [ ] **Registro bruto da GPU.** Com o notebook do Kaggle em execução:
      `python3 -m evaluation.remote_timing --video ... --saida output/tempos-gpu-AAAA-MM-DD.json`.
      Repetir com `--paralelo 1` e `--paralelo 4`.

## Já resolvido

### Revisão final (29–30/11/2026)

- [x] **Regras de superfície** (`core/detector.py`, `config.py`): capacete exige
      saturação média ≥ 150 e textura (|Laplaciano|) ≤ 40; branco, textura ≤ 14;
      colete de cor quente exige pigmento vivo; faixa amarela até H 38.
- [x] **Rede de verificação** (`core/appearance.py`, `models/`, `treino/`):
      MobileNetV3-small em recortes de cabeça e tronco, treinada com Construction Site
      Safety (CC BY 4.0) e 590 bonés do Open Images; só veta (P(EPI) < 0,10). A rede
      com bonés julga só com o rosto de frente; de lado ou de costas, a rede anterior.
- [x] **Resultado nos 19 vídeos de teste:** colete 44% → 95%, capacete 74% → 91%,
      boné vermelho 4% → 78%, camisa vermelha 0% → 71% (concordância visual, não taxa
      de acerto).
- [x] **Protocolo histórico com o código final:** nenhum veredito estável mudou
      (colete TP 211, FP 0, FN 0, TN 527; capacete TN 738); margem do colete no galpão
      de 0,088 × 0,103 para 0,059 × 0,682.
- [x] Mangas e altura da cabeça testadas para o boné e descartadas (não separavam).
- [x] 238 testes Python, 4 de JavaScript e Ruff passando.
- [x] Branch `apresentacao-banca` integrado na `main` (fast-forward) e enviado;
      etiqueta `entrega-eel7815-final` criada.

### Revisão de 21/11/2026

- [x] Duração da não conformidade exibida por pessoa, não por EPI (com teste de regressão).
- [x] Slides, fala e relatório descrevem concordância nos pares atribuídos pelo protocolo.
- [x] Falhas separadas em localização, classificação bruta e resultado estabilizado.
- [x] `inference_ms` distinguido da duração total da requisição, sem nova medição.
- [x] 768 px e `REMOTE_PARALLEL = 4` descritos como configuração padrão (1 a 8).
- [x] `config.py` sem alegação de calibração total.
- [x] Ferramentas de anotação e de registro de tempos da GPU, com testes.
- [x] **Versão corrigida validada** no protocolo histórico (`python3 -m evaluation.rerun`):
      mesmos 738 pares, pontuações idênticas, nenhum veredito alterado, mesmos alertas
      falsos. Resultado em `evaluation/results/current/` e na Seção 5.8 do relatório.
