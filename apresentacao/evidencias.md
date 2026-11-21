# Evidências da apresentação

Os números dos slides são registros históricos da versão anterior às correções
de 21/11/2026. As correções atuais têm testes de regressão, mas não uma nova
validação visual. As referências usadas no gerador e no roteiro apontam para
estas fontes; os antigos identificadores E01–E52 foram substituídos por caminhos.

| Afirmação | Fonte e limite |
|---|---|
| Tema 3 e conteúdos da disciplina | Plano de ensino EEL7815, seções V–VIII; não exige treinamento próprio |
| Pose pré-treinada, COCO-17 | `core/detector.py`, classe `SentinelaDetector`; a rede localiza pessoas e pontos, não EPI |
| ROI, filtro, HSV, morfologia e cobertura | `core/detector.py`, `vest_roi`, `helmet_roi`, `vest_coverage`, `helmet_coverage` |
| Limiares 0,09 e 0,24 | `config.py`, `VEST_THRESH` e `HELMET_THRESH`; coberturas, não probabilidades |
| Votação nas últimas seis análises | `core/tracker.py`; limiar de 0,40, três positivas em seis bastam |
| Não avaliado | Revisão atual: regiões indisponíveis de colete/capacete e mãos inconclusivas; o histórico foi obtido antes dessa correção |
| Movimento entre análises | `core/motion.py` e `core/playback.py`; Lucas–Kanade acompanha geometria, sem novo veredito de EPI |
| Duração | Revisão atual: timestamps da fonte; capturas históricas usam contador antigo e não validam segundos |
| Zonas | `core/zones.py`, `Detection.compliance_status` e pipeline do servidor; requisitos adicionais aos globais |
| Eventos | `static/monitoring-state.js` e `static/dashboard.js`; sessão do navegador, sem histórico persistente |
| 738 pares, quatro pessoas, 369 quadros | `evaluation/results/historical/avaliacao.json` e relatório, seções 4–5; automática galpão768 + obra1280 |
| Matriz de colete TP211/FP0/FN0/TN527 | Recontagem histórica; positivo = sem colete; detecções extras fora da matriz |
| Ausência de capacete | Não avaliada nas pessoas de referência; todas usavam capacete |
| Alertas extras | Galpão768:0; galpão1280:2; obra768:13; obra1280:2 quadros, conforme dados históricos |
| Margem do colete | Histórico galpão768: jaleco até0,088; colete desde0,103; limiar0,09 |
| Tempo CPU | `evaluation/results/historical/tempos.json`, relatório Tabela5; i7-10510U, WSL2, amostras43/32, mediana |
| GPU remota | Relatório seção5.6 e integração Kaggle; medição declarada sem registro bruto, não garantia de desempenho |
| Testes de software | `tests/`, CI e comandos do README; não medem acurácia do detector em campo |
| Imagens | `apresentacao/img/`; capturas históricas. Fonte/licença dos clipes ainda requer preenchimento no relatório |

Consulte [evaluation/README.md](../evaluation/README.md) para os comandos exatos de
recontagem e de avaliação com anotações explícitas. Não misture as taxas da captura
de demonstração, da medição CPU e do serviço remoto: usam condições diferentes.
