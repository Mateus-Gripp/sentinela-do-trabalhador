#!/usr/bin/env bash
# Abre o Claude Code com o trabalho pendente. Não executa correções por conta própria.
set -euo pipefail

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"

prompt="$(cat <<'CLAUDE_TASK'
Conclua as correções de coerência do Sentinela do Trabalhador neste repositório.
Implemente, teste e regenere as entregas; não termine apenas com um plano ou outra auditoria.
O estado atual está salvo no Git. Preserve alterações do usuário que encontrar.

CONTEXTO E FONTES CANÔNICAS
- Trabalho individual: Mateus Gripp Pereira. Matrícula não informada.
- Disciplina EEL7815, professor Joceli Mayer, tema 3 (monitoramento de áreas).
- Atividade: relatório com descrição detalhada, resultados, discussão e programas fontes.
  Aceita somente PDF ou notebook. Prazo: 04/12/2026 às 23:57, America/Sao_Paulo.
- A versão de submissão é docs/academico/relatorio-com-fontes.pdf, com fontes incorporados.
  As figuras estão dentro do PDF; não preparar ZIP ou fontes soltos para enviar à atividade.
- Leia docs/academico/{proposta,relatorio}.html, docs/academico/README.md,
  apresentacao/{gerar_slides.js,evidencias.md,roteiro.md,README.md}, evaluation/README.md
  e os módulos de código citados abaixo antes de editar.
- .claude/agents/arquiteto-apresentacoes.md limita esse agente a apresentacao/;
  .claude/agents/revisor-apresentacoes.md é somente leitura. As correções de core/docs
  cabem ao agente geral. Não delegue toda esta tarefa ao arquiteto de apresentações.

CORREÇÕES NECESSÁRIAS

1. Tempo global da pessoa exibido como se fosse tempo de cada EPI.
   core/tracker.py tem um único violation_since/violation_seconds por pessoa.
   core/overlay.py anexa esse tempo a SEM COLETE e SEM CAPACETE. Se a ausência muda
   de equipamento sem intervalo conforme, o rótulo atribui um tempo incorreto ao novo EPI.
   Mantenha o cronômetro global e o contrato da API. Retire os segundos dos rótulos
   individuais e apresente a duração em rótulo separado, explicitamente da não conformidade
   da pessoa. Ajuste posição e largura para não sobrepor rótulos nem sair do quadro.
   Atualize a proposta para dizer 'duração da não conformidade por pessoa'.
   Acrescente regressão da transição sem colete -> sem capacete, sem conformidade intermediária,
   verificando que o tempo global não é rotulado como duração específica do capacete.
   Reprodução, sem YOLO nem vídeos, usando a janela padrão de seis análises:

   from core.detector import Detection
   from core.tracker import Tracker
   tracker = Tracker()
   for t in range(14):
       det = tracker.update([Detection((10, 10, 100, 200),
           has_vest=t >= 10, has_helmet=t < 6)], timestamp=float(t))[0]

   No fim, o tempo global é 13 s; o capacete tornou-se ausente estável em t=9,
   portanto não se deve mostrar 'SEM CAPACETE 13s'. A duração por timestamps já foi
   corrigida: não volte a dividir análises pelo FPS da exibição.

2. Tornar slides, fala e relatório igualmente rigorosos quanto ao método.
   O slide 3 e suas notas dizem que todas as pessoas foram detectadas em todos os quadros.
   O protocolo histórico atribuía as duas maiores caixas às duas pessoas da esquerda/direita;
   não havia caixas humanas independentes para validar essa associação. Descreva o resultado
   como concordância nos pares atribuídos pelo protocolo. A separação entre vídeos de ajuste
   e avaliação é declarada no registro histórico, mas não possui rastreabilidade completa.
   O título do slide 4 atribui as falhas só ao detector de pessoas. Houve também dois erros
   brutos de colete no galpão a 1280 px, corrigidos pela votação. Distinguir erro de localização,
   classificação bruta e resultado estabilizado; não atribuir tudo a um único componente.
   Atualize gerar_slides.js, de onde saem o PPTX, HTML e roteiro, e evidencias.md.

3. Padronizar a definição de latência da GPU sem inventar uma medição.
   A proposta diz '60 ms na GPU + 250–450 ms de rede'; o relatório e a reserva R3 tratam
   250–450 ms como tempo da requisição completa, incluindo o serviço. A integração Kaggle
   ainda fala 250–400 ms de ida/volta. Distinga inference_ms (detect no serviço) de duração
   total da requisição. Sem registro bruto, preserve os números como medições históricas
   declaradas, explicite a incerteza e não some parcelas que já estejam incluídas no total.
   Confira docs/academico/proposta.html, relatorio.html, apresentacao/gerar_slides.js,
   integrations/kaggle/README.md e integrations/kaggle/service.py.

4. Qualificar configurações padrão, sem convertê-las em limites absolutos.
   Slide 5: trocar 'Sempre 768 px' por '768 px na configuração padrão'.
   server.py usa min(INPUT_SIZE, INPUT_SIZE_NEAR) no modo tempo real.
   REMOTE_PARALLEL tem padrão quatro, mas o servidor admite de uma a oito análises.
   Na proposta, distinguir configuração usada no ensaio de limite do sistema.
   Não modificar tamanhos, faixas de cor, limiares ou concorrência para fazer o código
   coincidir artificialmente com frases antigas.

5. Corrigir a alegação de calibração total em config.py.
   O cabeçalho diz que todos os limites foram calibrados em vídeo real, mas os de luvas
   são iniciais e não calibrados, como o próprio arquivo, proposta e relatório reconhecem.
   Troque a generalização por uma descrição fiel de observações pontuais e parâmetros
   experimentais. Não transformar os testes unitários em prova de acurácia.

6. Padronizar a precisão numérica da margem do colete.
   Na seção 5.3, o relatório arredonda o jaleco para 0,09, igual ao limiar de 0,09.
   Em galpão/768, os valores preservados são:
     jaleco: máximo 0.088366299260154;
     colete: mínimo 0.10332225913621262;
     limiar: 0.09.
   Use 0,088 e 0,103, com limiar 0,090, em texto, slides e gráficos pertinentes.
   Confira os JSON antes de alterar a redação. Não altere os dados históricos.

EVIDÊNCIAS QUE DEVEM PERMANECER DISTINTAS
- evaluation/results/historical/ contém registros anteriores às correções atuais.
  Preserve seus bytes e hashes em manifest.json. Recontagem não é nova inferência.
- Na seleção automática histórica (galpão768 + obra1280): dois vídeos, quatro pessoas,
  369 quadros, 738 pares atribuídos. Colete: TP211, FP0, FN0, TN527.
  Capacete: TN738; não há pessoa sem capacete, então recall de ausência é indefinido.
- Extras/quadros com alerta falso: galpão768 8/0; galpão1280 2/2;
  obra768 13/13; obra1280 4/2. Essas caixas extras ficam fora da matriz acima.
- Proposta: ensaio CPU com imagens processadas em 1280x484, cerca de 138 ms a 768.
  Relatório: galpão1280x720 e obra720x1280, 192/184 ms a 768.
  São condições diferentes; não iguale os tempos nem misture FPS de exibição e análise.
- Não existe nova avaliação de acurácia da versão corrigida. Não invente rótulos,
  fontes de vídeos, matrícula, amostras, datas de experimentos ou medições de GPU.
- Matrícula e procedência/licença dos vídeos continuam como pendências explícitas.
  Se localizar fonte pública, confira o conteúdo e registre evidência antes de atribuí-la.

VALIDAÇÃO E REGENERAÇÃO OBRIGATÓRIAS
1. Rode .venv/bin/python -m ruff check . e .venv/bin/python -m pytest -q.
   O estado de partida tinha 201 testes Python aprovados e quatro testes JavaScript.
   Rode node --test tests/dashboard.test.cjs. Informe a contagem realmente obtida;
   novos testes podem aumentá-la. Os testes HTTP usam servidores de loopback.
2. Rode python3 -m evaluation.evaluate historical e confira os números acima.
   Verifique os SHA256 dos arquivos históricos com seu manifesto.
3. Atualize as fontes canônicas, depois regenere:
   - NODE_PATH=/caminho/node_modules node apresentacao/gerar_slides.js
     (PptxGenJS 3.12, produz PPTX, HTML e roteiro).
   - .venv/bin/python apresentacao/exportar_pdf.py --browser /caminho/chrome
     --soffice /caminho/soffice, se LibreOffice estiver disponível.
     --no-sandbox pode ser necessário no contêiner. Sem LibreOffice, o exportador
     usa o HTML dos slides; confira a diagramação e informe essa alternativa.
   - POR ÚLTIMO: .venv/bin/python apresentacao/gerar_relatorio_fontes.py
     --browser /caminho/chrome [--no-sandbox].
     O PDF com fontes e seu manifesto devem refletir o código final, inclusive os testes.
4. Confira proposta.pdf, relatorio.pdf, relatorio-com-fontes.pdf, PPTX/HTML/roteiro
   e sentinela-apresentacao.pdf. O exportador atualiza cópias em output/; essa pasta
   é ignorada pelo Git e não deve ser forçada para dentro do commit.
5. Use pdftotext/pdfinfo e renderize páginas e slides para conferir legibilidade,
   rótulos, cortes e sobreposições. Confira cada hash de fonte do manifesto contra
   o arquivo atual e sua presença no texto extraído do PDF com fontes.
6. git -c core.whitespace=cr-at-eol diff --check deve passar. Alguns arquivos já
   utilizam CRLF; não normalize arquivos inteiros sem necessidade.

Ferramentas já localizadas nesta máquina, sem instalação global:
- Chromium no cache $HOME/.cache/ms-playwright/chromium-*/chrome-linux*/chrome.
- Bibliotecas em $HOME/.cache/joias-e2e-libs/root/usr/lib/x86_64-linux-gnu
  (LD_LIBRARY_PATH para o navegador).
- PptxGenJS, LibreOffice extraído e Poppler existiam em /tmp/claude-1000/;
  procure os caminhos atuais. Não presuma que um diretório temporário ainda existe.
- Não leia/incorpore settings_local.json, .env, tokens reais, pesos ou outputs de
  execução do notebook. Não publique, faça push ou envie documentos à atividade.

Ao concluir, entregue uma tabela curta 'pendência -> alteração -> evidência/teste',
os arquivos finais, as contagens dos testes e as pendências que dependem de dados
reais do autor. Se alguma ferramenta impedir uma exportação, identifique exatamente
o bloqueio e preserve a última entrega válida; não declare um PDF antigo atualizado.
CLAUDE_TASK
)"

case "${1:-}" in
  --imprimir)
    printf '%s\n' "$prompt"
    exit 0
    ;;
  -h|--help)
    printf '%s\n' \
      'Uso: ./scripts/claude-finalizar-coerencia.sh [opções do Claude Code]' \
      '     ./scripts/claude-finalizar-coerencia.sh --imprimir' \
      'Sem --imprimir, abre o Claude Code interativo com as correções pendentes.'
    exit 0
    ;;
esac

if ! command -v claude >/dev/null 2>&1; then
  printf '%s\n' 'Claude Code não encontrado. Use --imprimir para copiar as instruções.' >&2
  exit 127
fi

cd -- "$repo_root"
exec claude "$@" "$prompt"
