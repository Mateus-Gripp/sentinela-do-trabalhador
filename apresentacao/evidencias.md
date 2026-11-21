# Evidências da apresentação

Os números dos slides são registros históricos da versão anterior às correções
de 21/11/2026. Em 21/11/2026, `evaluation/rerun.py` reexecutou o mesmo protocolo
com o código corrigido e reproduziu os mesmos números
(`evaluation/results/current/reexecucao-protocolo-historico.json`). As referências usadas no gerador e no roteiro apontam para
estas fontes; os antigos identificadores E01–E52 foram substituídos por caminhos.

| Afirmação | Fonte e limite |
|---|---|
| Tema 3 e conteúdos da disciplina | Plano de ensino EEL7815, seções V–VIII; não exige treinamento próprio |
| Pose pré-treinada, COCO-17 | `core/detector.py`, classe `SentinelaDetector`; a rede localiza pessoas e pontos, não EPI |
| ROI, filtro, HSV, morfologia e cobertura | `core/detector.py`, `vest_roi`, `helmet_roi`, `vest_coverage`, `helmet_coverage` |
| Limiares 0,09 e 0,24 | `config.py`, `VEST_THRESH` e `HELMET_THRESH`; coberturas, não probabilidades. Parâmetros experimentais com observações pontuais; luvas sem calibração |
| Votação nas últimas seis análises | `core/tracker.py`; limiar de 0,40, três positivas em seis bastam |
| Não avaliado | Revisão atual: regiões indisponíveis de colete/capacete e mãos inconclusivas; o histórico foi obtido antes dessa correção |
| Movimento entre análises | `core/motion.py` e `core/playback.py`; Lucas–Kanade acompanha geometria, sem novo veredito de EPI |
| Duração | `core/tracker.py` e `core/overlay.py`: um cronômetro por pessoa (timestamps da fonte), exibido em rótulo separado `PESSOA NAO CONFORME`, nunca anexado a um EPI. Regressão em `tests/test_overlay_labels.py`. Capturas históricas usam contador antigo e não validam segundos |
| Zonas | `core/zones.py`, `Detection.compliance_status` e pipeline do servidor; requisitos adicionais aos globais |
| Eventos | `static/monitoring-state.js` e `static/dashboard.js`; sessão do navegador, sem histórico persistente |
| 738 pares, quatro pessoas, 369 quadros | `evaluation/results/historical/avaliacao.json` e relatório, seções 4–5; automática galpão 768 + obra 1280. Pares **atribuídos** pelo protocolo (duas maiores caixas, esquerda/direita), sem caixas humanas independentes para validar a associação. Não dizer que todas as pessoas foram detectadas em todos os quadros |
| Separação ajuste/avaliação | Declarada no registro histórico; sem rastreabilidade completa da calibração |
| Matriz de colete TP211/FP0/FN0/TN527 | Recontagem histórica; positivo = sem colete; detecções extras fora da matriz |
| Reexecução com o código corrigido | `evaluation/results/current/reexecucao-protocolo-historico.json`, relatório seção 5.8: 1.476 pares, pontuações idênticas (diferença máxima 0,0), nenhum veredito alterado, nenhum não avaliado, extras/alertas iguais. Mesmo protocolo e amostra |
| Ausência de capacete | Não avaliada nas pessoas de referência; todas usavam capacete |
| Alertas extras | Quadros com extra/alerta falso: galpão 768 8/0; galpão 1280 2/2; obra 768 13/13; obra 1280 4/2. Fora da matriz acima |
| Componentes das falhas (slide 4) | Localização: caixas extras do detector (coluna, braço de escavadeira). Classificação bruta: 2 erros de colete do jaleco no galpão a 1280 px (`vest_raw` ≠ referência). Resultado estabilizado: o voto corrigiu os 2 brutos, mas não removeu os alertas das caixas extras |
| Margem do colete | `avaliacao.json`, galpão 768: jaleco máximo 0.088366299260154 (0,088); colete mínimo 0.10332225913621262 (0,103); limiar 0.09 (0,090) |
| Tempo CPU | `evaluation/results/historical/tempos.json`, relatório Tabela 5; i7-10510U, WSL2, amostras 43/32, mediana; galpão 1280×720 e obra 720×1280. A proposta usa outra condição (1280×484, 134–149 ms a 768); não igualar |
| GPU remota | Relatório seção 5.6 e `integrations/kaggle/README.md`. `inference_ms` ≈ 60 ms (só `detect()` no serviço) está contido na duração total declarada de 250–450 ms por requisição; não somar. Um texto anterior citava 250–400 ms. Sem registro bruto, não é garantia |
| Entrada e concorrência | 768 px no tempo real é a configuração padrão (`min(INPUT_SIZE, INPUT_SIZE_NEAR)` em `server.py`). `REMOTE_PARALLEL` padrão 4; o servidor aceita 1 a 8 |
| Testes de software | `tests/`, CI e comandos do README; não medem acurácia do detector em campo |
| Imagens | `apresentacao/img/`; capturas históricas. Clipes do Pexels (nº 10817415 e 8965526), licença do site; evidência em `docs/academico/procedencia-videos.md`. Autores não registrados |

Consulte [evaluation/README.md](../evaluation/README.md) para os comandos exatos de
recontagem e de avaliação com anotações explícitas. Não misture as taxas da captura
de demonstração, da medição CPU e do serviço remoto: usam condições diferentes.
