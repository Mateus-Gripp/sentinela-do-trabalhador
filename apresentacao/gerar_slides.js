// Gera PPTX, HTML e roteiro a partir das mesmas chamadas de conteúdo.
//
// Uso (da raiz do projeto):
//   NODE_PATH=<pasta>/node_modules node apresentacao/gerar_slides.js
//   PLANO_B=1 NODE_PATH=... node apresentacao/gerar_slides.js   # sem quadros dos vídeos
//
// Requer pptxgenjs 3.12. Fontes e limites estão em evidencias.md.
// Não lê settings_local.json. Os resultados numéricos são históricos.

const path = require("path");
const pptxgen = require("pptxgenjs");
const { recordPresentation } = require("./render_html");

const DIR = __dirname;
const IMG = (f) => path.join(DIR, "img", f);
const PLANO_B = process.env.PLANO_B === "1";
const OUT = path.join(DIR, PLANO_B ? "sentinela-apresentacao-plano-b.pptx"
                                   : "sentinela-apresentacao.pptx");

// Identidade do painel (static/dashboard.css:4-23)
const C = {
  bg: "090F17", surface: "111B27", raised: "172332", border: "283749",
  text: "EDF2F8", muted: "A5B3C5", green: "6EE7B7", yellow: "F5CA7B",
  red: "FF8C9B", blue: "A4C8FF",
};
const FONT = "Calibri"; // métrica idêntica à Carlito usada na verificação em PDF
const W = 13.333, H = 7.5, MX = 0.6;

const pptx = new pptxgen();
pptx.layout = "LAYOUT_WIDE";
pptx.title = "Sentinela do Trabalhador";
pptx.subject = "EEL7815 — Projeto Nível I em Controle e Processamento de Sinais";
const exportReadable = recordPresentation(pptx, { width: W, height: H, font: FONT, colors: C });

let pageNo = 0;
function base(kicker, title, { reserva = false } = {}) {
  const s = pptx.addSlide();
  pageNo += 1;
  s.background = { color: C.bg };
  s.addText(kicker, {
    x: MX, y: 0.3, w: 9, h: 0.35, fontFace: FONT, fontSize: 14, bold: true,
    color: reserva ? C.yellow : C.green, charSpacing: 2, margin: 0,
  });
  s.addText(title, {
    x: MX, y: 0.65, w: W - 2 * MX, h: 1.05, fontFace: FONT, fontSize: 28,
    bold: true, color: C.text, valign: "top", margin: 0, fit: "shrink",
  });
  s.addText(`Sentinela do Trabalhador · EEL7815 · ${pageNo}`, {
    x: W - MX - 5, y: H - 0.42, w: 5, h: 0.3, fontFace: FONT, fontSize: 12,
    color: C.muted, align: "right", margin: 0,
  });
  return s;
}

function card(s, x, y, w, h, border = C.border) {
  s.addShape(pptx.shapes.ROUNDED_RECTANGLE, {
    x, y, w, h, rectRadius: 0.12, fill: { color: C.surface },
    line: { color: border, width: 1.25 },
  });
}

function bullets(items, size = 20, color = C.text) {
  return items.map((t) => (typeof t === "string"
    ? { text: t, options: { bullet: { indent: 18 }, fontSize: size, color, breakLine: true, paraSpaceAfter: 8 } }
    : { text: t.text, options: { bullet: { indent: 18 }, fontSize: size, color, breakLine: true, paraSpaceAfter: 8, ...t.options } }));
}

// Esquema ilustrativo usado no plano B (sem quadros dos vídeos de avaliação)
function ilustrativo(s, x, y, w, h, variante) {
  card(s, x, y, w, h);
  const pessoa = (px, colete) => {
    const cw = w * 0.16, top = y + h * 0.36;
    s.addShape(pptx.shapes.OVAL, { x: px + cw * 0.3, y: top, w: cw * 0.4, h: cw * 0.4, fill: { color: C.muted } });
    s.addShape(pptx.shapes.ROUNDED_RECTANGLE, { x: px + cw * 0.24, y: top - cw * 0.06, w: cw * 0.52, h: cw * 0.2, rectRadius: 0.05, fill: { color: C.green } });
    s.addShape(pptx.shapes.RECTANGLE, { x: px + cw * 0.15, y: top + cw * 0.45, w: cw * 0.7, h: h * 0.3, fill: { color: colete ? C.yellow : C.muted } });
    s.addShape(pptx.shapes.RECTANGLE, { x: px + cw * 0.08, y: top + cw * 0.4, w: cw * 0.84, h: h * 0.34, fill: { type: "none" }, line: { color: colete ? C.green : C.red, width: 1.5, dashType: "dash" } });
    s.addText([
      { text: "CAPACETE OK", options: { color: C.green, breakLine: true } },
      { text: colete ? "COLETE OK" : "SEM COLETE", options: { color: colete ? C.green : C.red } },
    ], { x: px - 0.35, y: top - 0.72, w: cw + 0.7, h: 0.6, fontFace: FONT, fontSize: 13, bold: true, align: "center", valign: "bottom", margin: 0 });
  };
  if (variante === "falha") {
    pessoa(x + w * 0.50, true); pessoa(x + w * 0.74, true);
    s.addShape(pptx.shapes.RECTANGLE, { x: x + w * 0.14, y: y + h * 0.12, w: w * 0.12, h: h * 0.32, fill: { type: "none" }, line: { color: C.red, width: 2 } });
    s.addText([
      { text: "OBJETO (braço de escavadeira):", options: { breakLine: true } },
      { text: "SEM CAPACETE", options: { bold: true } },
    ], { x: x + 0.05, y: y + h * 0.47, w: w * 0.45, h: 0.75, fontFace: FONT, fontSize: 13, color: C.red, align: "center", valign: "top", margin: 0 });
  } else {
    pessoa(x + w * 0.25, false); pessoa(x + w * 0.58, true);
  }
  s.addText("ILUSTRATIVO", { x: x + 0.15, y: y + h - 0.45, w: 2.5, h: 0.32, fontFace: FONT, fontSize: 14, bold: true, color: C.yellow, margin: 0 });
}

const ALT_CAPTURA = "Duas pessoas de costas num corredor de armazém; a da esquerda, de jaleco, recebe o rótulo SEM COLETE; a da direita, CAPACETE OK e COLETE OK.";

// ── Slide 1 · Abertura e problema (fontes em evidencias.md) ─────────────────
{
  const s = base("SENTINELA DO TRABALHADOR · EEL7815",
    "Sentinela do Trabalhador verifica capacete e colete de cada pessoa em vídeo");
  s.addText([
    { text: "O problema", options: { fontSize: 20, bold: true, color: C.green, breakLine: true, paraSpaceAfter: 4 } },
    { text: "A NR-6 exige o uso de EPI, mas em geral a verificação depende de alguém olhando.", options: { fontSize: 22, color: C.text, breakLine: true, paraSpaceAfter: 2 } },
    { text: "Fonte: NR-6 (MTE), referência [1] do relatório do projeto", options: { fontSize: 14, color: C.muted, breakLine: true, paraSpaceAfter: 14 } },
    { text: "O que o sistema faz", options: { fontSize: 20, bold: true, color: C.green, breakLine: true, paraSpaceAfter: 4 } },
    { text: "Localiza cada pessoa e decide colete e capacete.", options: { fontSize: 22, color: C.text, breakLine: true, paraSpaceAfter: 18 } },
    { text: "Fora do escopo avaliado", options: { fontSize: 20, bold: true, color: C.yellow, breakLine: true, paraSpaceAfter: 4 } },
    { text: "Luvas: protótipo, ainda não avaliado.", options: { fontSize: 22, color: C.text, breakLine: true } },
  ], { x: MX, y: 1.95, w: 5.9, h: 4.0, fontFace: FONT, valign: "top", margin: 0 });
  s.addImage({ path: IMG("brand-mark.png"), x: MX, y: 6.05, w: 0.6, h: 0.6, altText: "Marca do Sentinela do Trabalhador: escudo com capacete." });
  s.addText("Mateus Gripp · Prof. Joceli Mayer · tema 3", {
    x: MX + 0.75, y: 6.1, w: 5.4, h: 0.5, fontFace: FONT, fontSize: 16, color: C.muted, margin: 0, valign: "middle",
  });
  if (PLANO_B) ilustrativo(s, 7.0, 1.85, 5.73, 4.9, "acerto");
  else {
    s.addImage({ path: IMG("captura-galpao-recorte.png"), x: 7.2, y: 1.85, w: 5.53, h: 4.89, altText: ALT_CAPTURA });
    s.addText("Captura real do sistema (recorte)", { x: 7.2, y: 6.76, w: 5.53, h: 0.3, fontFace: FONT, fontSize: 14, color: C.muted, margin: 0 });
  }
  s.addNotes(
    "Fala (0:40): A NR-6 obriga o uso de EPI, mas em geral quem confere é uma pessoa olhando de tempos em tempos. " +
    "Quando já existe uma câmera, o Sentinela do Trabalhador analisa o vídeo e diz, para cada pessoa, se ela está com colete e com capacete. " +
    (PLANO_B
      ? "O esquema ao lado é ilustrativo: uma pessoa sem colete e outra com os dois EPI. "
      : "Aqui, a pessoa de jaleco aparece como sem colete. ") +
    "As luvas existem como protótipo, mas não foram avaliadas, então não vou tratá-las como resultado.\n\n" +
    "Fontes: apresentacao/evidencias.md e evaluation/README.md. " +
    (PLANO_B
      ? "Versão plano B: nenhum quadro dos vídeos de avaliação; os números são os mesmos da versão principal."
      : "Captura histórica: não citar o '3s' do rótulo, calculado pelo contador antigo e anexado ao EPI. A revisão atual usa timestamps e mostra a duração da pessoa num rótulo separado. " +
        "Imagem: recorte sem rodapé e painel com taxas de outra execução. Vídeo do Pexels (nº 10817415), licença do site; ver docs/academico/procedencia-videos.md."));
}

// ── Slide 2 · Como funciona (fontes em evidencias.md) ────────────────────────
{
  const s = base("COMO FUNCIONA · PDI", "A pose diz onde olhar; HSV, morfologia e limiar decidem cada EPI");
  const passos = [
    ["Pessoa e pose", "YOLOv8n-pose pré-treinado (COCO), 17 pontos. Não reconhece EPI."],
    ["Região guiada pela pose", "Colete: ombros → quadris. Capacete: calota da cabeça (meia-elipse)."],
    ["Filtragem", "Gaussiano 3×3 e conversão para HSV."],
    ["Segmentação e morfologia", "Colete: laranja, amarelo e vermelho + fechamento 5×5. Capacete: sem pele e cabelo, superfície uniforme."],
    ["Decisão por limiar", "c = |M ∩ R| / |R|: colete se c ≥ 0,09; capacete se c ≥ 0,24. Voto nas últimas 6 análises."],
  ];
  const y0 = 1.85, step = 0.98;
  passos.forEach(([t, d], i) => {
    const y = y0 + i * step;
    s.addShape(pptx.shapes.OVAL, { x: MX, y: y + 0.08, w: 0.5, h: 0.5, fill: { color: C.green } });
    s.addText(String(i + 1), { x: MX, y: y + 0.08, w: 0.5, h: 0.5, fontFace: FONT, fontSize: 18, bold: true, color: C.bg, align: "center", valign: "middle", margin: 0 });
    s.addText([
      { text: t, options: { fontSize: 20, bold: true, color: C.green, breakLine: true } },
      { text: d, options: { fontSize: 17, color: C.text } },
    ], { x: MX + 0.7, y, w: 7.4, h: step - 0.06, fontFace: FONT, valign: "top", margin: 0 });
  });
  if (PLANO_B) ilustrativo(s, 8.95, 1.85, 3.78, 3.26, "acerto");
  else s.addImage({ path: IMG("captura-galpao-regioes.png"), x: 8.95, y: 1.85, w: 3.78, h: 3.26,
    altText: "Recorte da captura com as regiões tracejadas de cabeça e tronco sobre as duas pessoas." });
  s.addText("Regiões tracejadas: onde a cor é medida", { x: 8.95, y: 5.15, w: 3.78, h: 0.3, fontFace: FONT, fontSize: 14, color: C.muted, margin: 0 });
  card(s, 8.95, 5.52, 3.78, 1.4, C.green);
  s.addText([
    { text: "Técnicas da disciplina", options: { bold: true, color: C.green, breakLine: true, fontSize: 16 } },
    { text: "filtragem · cor HSV · segmentação · morfologia · descritor de cobertura · limiarização", options: { color: C.text, fontSize: 16 } },
  ], { x: 9.1, y: 5.58, w: 3.5, h: 1.28, fontFace: FONT, valign: "top", margin: 0 });
  s.addNotes(
    "Fala (1:20): A rede neural só encontra a pessoa e 17 pontos do corpo; ela não sabe o que é um colete. A decisão é nossa, com PDI clássico. " +
    "Pelos ombros e quadris recortamos o tronco; pelos ombros estimamos a cabeça. No tronco, suavizamos, passamos para HSV, segmentamos laranja, amarelo e vermelho " +
    "e fechamos os buracos do refletivo com morfologia. Na cabeça, retiramos pele e cabelo e só aceitamos cor de superfície lisa, medida pelo desvio padrão. " +
    "A decisão é uma limiarização da fração coberta, e um voto nas últimas seis análises evita que o rótulo pisque.\n\n" +
    "Nota: com a janela cheia, 3 leituras em 6 bastam para 'presente'. Na revisão atual, regiões indisponíveis de colete/capacete ficam não avaliadas e limpam o histórico do equipamento. " +
    "Entrada do modelo: o processamento de arquivo escolhe 768 ou 1280 px; na configuração padrão, o painel usa 768 px em tempo real (o menor entre INPUT_SIZE e INPUT_SIZE_NEAR) e 1280 px quadro a quadro. " +
    "Fontes: apresentacao/evidencias.md e evaluation/README.md.");
}

// ── Slide 3 · Acerto (fontes em evidencias.md) ─────────────────────────
{
  const s = base("RESULTADO HISTÓRICO · ACERTO",
    "Nos 738 pares pessoa–quadro atribuídos pelo protocolo, os vereditos estáveis coincidiram com a referência");
  const linhas = [
    ["738 de 738", "pares atribuídos pelo protocolo (4 pessoas, 369 quadros)"],
    ["211 de 211", "sem colete, sinalizado"],
    ["527 de 527", "com colete, sem alarme de colete"],
    ["738 de 738", "pares com capacete reconhecido"],
  ];
  linhas.forEach(([n, l], i) => {
    const y = 1.85 + i * 0.6;
    s.addText(n, { x: MX, y, w: 2.3, h: 0.6, fontFace: FONT, fontSize: 28, bold: true, color: C.green, margin: 0, valign: "middle" });
    s.addText(l, { x: MX + 2.4, y, w: 4.9, h: 0.6, fontFace: FONT, fontSize: 18, color: C.text, margin: 0, valign: "middle" });
  });
  s.addText("Avaliação histórica: 2 vídeos (211 + 158 quadros), entrada automática (768 e 1280 px), referência visual. Reexecutada com o código corrigido: resultados idênticos.", {
    x: MX, y: 4.3, w: 7.3, h: 0.55, fontFace: FONT, fontSize: 14, color: C.muted, margin: 0, valign: "top" });
  card(s, MX, 4.88, 7.3, 2.17, C.yellow);
  s.addText([
    { text: "Leia com cuidado", options: { bold: true, color: C.yellow, fontSize: 17, breakLine: true } },
    ...bullets([
      "Par = uma das 2 maiores caixas (esq./dir.), sem validação independente.",
      "Separação ajuste/avaliação declarada, sem rastreabilidade completa.",
      "Ninguém sem capacete; os 211 sem colete são de uma só pessoa.",
      "Detecções extras ficam fora desta conta (próximo slide).",
    ], 16),
  ], { x: MX + 0.15, y: 4.95, w: 7.0, h: 2.05, fontFace: FONT, valign: "top", margin: 0, paraSpaceAfter: 2 });
  if (PLANO_B) ilustrativo(s, 8.3, 1.85, 4.43, 4.4, "acerto");
  else {
    s.addImage({ path: IMG("captura-galpao-recorte.png"), x: 8.3, y: 1.85, w: 4.43, h: 3.92, altText: ALT_CAPTURA });
    s.addText("Captura real do sistema no vídeo do galpão, em execução de demonstração.", {
      x: 8.3, y: 5.83, w: 4.43, h: 0.6, fontFace: FONT, fontSize: 14, color: C.muted, margin: 0, valign: "top" });
  }
  s.addNotes(
    "Fala (1:00): Avaliamos dois vídeos processados como arquivo. O registro histórico declara que eles não foram usados no ajuste, mas não há trilha completa para conferir essa separação. " +
    "São 369 quadros e quatro pessoas. Em cada quadro, o protocolo atribuiu as duas maiores caixas às pessoas da esquerda e da direita; não havia caixas de referência independentes para validar essa associação. " +
    "Nesses 738 pares atribuídos, a pessoa de jaleco foi sinalizada sem colete em 211 de 211 quadros, " +
    "e ninguém de colete gerou alarme de colete. Mas leiam o quadro amarelo: não havia ninguém sem capacete, então só sabemos que o sistema reconhece o capacete presente. " +
    "E todos os casos sem colete vêm de uma única pessoa. É concordância nos pares atribuídos nessas cenas, não uma taxa de acerto geral. E depois das correções eu rodei o mesmo protocolo de novo com o código atual: deu exatamente o mesmo resultado.\n\n" +
    "Nota: matriz completa (positivo = sem colete): TP 211, FP 0, FN 0, TN 527. Capacete: recall de ausência indefinido. " +
    "Como conferir: python3 -m evaluation.evaluate historical reconta os JSON preservados; python3 -m evaluation.rerun reexecuta o protocolo com o código atual (resultado em evaluation/results/current/, pontuações idênticas, diferença máxima 0,0). Novas avaliações exigem referências explícitas; ver evaluation/README.md. " +
    (PLANO_B ? "" : "Não citar o tempo da captura histórica como resultado quantitativo. ") +
    "Fontes: apresentacao/evidencias.md e evaluation/README.md.");
}

// ── Slide 4 · Falhas (fontes em evidencias.md) ───────────────────────────────────
{
  const s = base("RESULTADO HISTÓRICO · FALHAS", "Caixas extras do detector viraram alertas falsos; no colete, 2 erros brutos foram corrigidos pelo voto");
  // cartão esquerdo: alerta falso
  card(s, MX, 1.85, 7.0, 5.15, C.red);
  s.addText("Alerta falso “sem capacete”", { x: MX + 0.2, y: 1.95, w: 6.6, h: 0.4, fontFace: FONT, fontSize: 20, bold: true, color: C.red, margin: 0 });
  if (PLANO_B) ilustrativo(s, MX + 0.2, 2.45, 4.6, 2.75, "falha");
  else {
    s.addImage({ path: IMG("falso-positivo-obra-anon.png"), x: MX + 0.2, y: 2.45, w: 2.6, h: 2.35,
      altText: "Canteiro de obra; duas pessoas de colete e capacete, com o rosto pixelado, em caixas verdes; ao fundo, o braço de uma escavadeira marcado em vermelho como falsa pessoa." });
    s.addText("Verde: pessoas (rostos pixelados)", { x: MX + 0.2, y: 4.84, w: 2.6, h: 0.45, fontFace: FONT, fontSize: 14, color: C.green, margin: 0 });
    s.addImage({ path: IMG("falso-positivo-obra-detalhe.png"), x: MX + 2.95, y: 2.45, w: 1.4, h: 1.87,
      altText: "Detalhe ampliado: braço vermelho de uma escavadeira dentro de uma caixa vermelha, tomado como pessoa." });
    s.addText("Detalhe: objeto tomado como pessoa", { x: MX + 2.95, y: 4.36, w: 1.55, h: 0.8, fontFace: FONT, fontSize: 14, color: C.red, margin: 0, valign: "top" });
  }
  s.addText([
    { text: "Localização: ", options: { bold: true, color: C.red } },
    { text: "o detector toma o objeto por pessoa.", options: { color: C.text, breakLine: true } },
    { text: "Classificação: ", options: { bold: true, color: C.yellow } },
    { text: "a regra de cor vê colete e nenhum capacete.", options: { color: C.text, breakLine: true } },
    { text: "Estável: ", options: { bold: true, color: C.yellow } },
    { text: "trilha nova decide na 1ª leitura; o voto não segura.", options: { color: C.text } },
  ], { x: MX + 4.85, y: 2.45, w: 2.0, h: 2.75, fontFace: FONT, fontSize: 14, valign: "top", margin: 0, paraSpaceAfter: 4 });
  // contagens em largura total, corpo a 20 pt (fontes em evidencias.md)
  s.addText([
    { text: "Quadros com alerta falso (processamento de arquivo)", options: { bold: true, color: C.text, breakLine: true, fontSize: 18 } },
    { text: "Obra a 768 px (padrão do tempo real): ", options: { color: C.muted } }, { text: "13 de 158", options: { bold: true, color: C.red, breakLine: true } },
    { text: "Entrada automática: ", options: { color: C.muted } }, { text: "obra 2 de 158 · galpão 0 de 211", options: { bold: true, color: C.text, breakLine: true } },
    { text: "Galpão a 1280 px: ", options: { color: C.muted } }, { text: "2 de 211", options: { bold: true, color: C.text } },
  ], { x: MX + 0.2, y: 5.32, w: 6.6, h: 1.6, fontFace: FONT, fontSize: 20, valign: "top", margin: 0 });

  // cartão direito: margem do colete
  const rx = 7.85, rw = W - MX - rx;
  card(s, rx, 1.85, rw, 5.15, C.yellow);
  s.addText("Margem do colete · galpão, 768 px", { x: rx + 0.2, y: 1.95, w: rw - 0.4, h: 0.4, fontFace: FONT, fontSize: 20, bold: true, color: C.yellow, margin: 0 });
  // régua de cobertura c de 0,00 a 0,15, com corte na barra do colete (máx. 0,49)
  const ax = rx + 0.3, aw = rw - 1.25, ay = 3.65, v2x = (v) => ax + (v / 0.15) * aw;
  s.addShape(pptx.shapes.LINE, { x: ax, y: ay, w: aw, h: 0, line: { color: C.muted, width: 1.5 } });
  ["0,00", "0,05", "0,10", "0,15"].forEach((t, i) => {
    s.addText(t, { x: ax + (i / 3) * aw - 0.35, y: ay + 0.08, w: 0.7, h: 0.28, fontFace: FONT, fontSize: 12, color: C.muted, align: "center", margin: 0 });
  });
  s.addText("cobertura c do tronco (fração com cor de colete)", { x: ax, y: ay + 0.36, w: aw + 0.8, h: 0.3, fontFace: FONT, fontSize: 13, color: C.muted, margin: 0 });
  s.addShape(pptx.shapes.RECTANGLE, { x: ax, y: ay - 0.42, w: v2x(0.088) - ax, h: 0.34, fill: { color: C.red } });
  s.addText("jaleco", { x: ax + 0.05, y: ay - 0.42, w: v2x(0.088) - ax - 0.1, h: 0.34, fontFace: FONT, fontSize: 14, bold: true, color: C.bg, valign: "middle", margin: 0 });
  s.addShape(pptx.shapes.RECTANGLE, { x: v2x(0.103), y: ay - 0.42, w: ax + aw - v2x(0.103), h: 0.34, fill: { color: C.green } });
  s.addText("colete", { x: v2x(0.103) + 0.05, y: ay - 0.42, w: ax + aw - v2x(0.103) - 0.1, h: 0.34, fontFace: FONT, fontSize: 14, bold: true, color: C.bg, valign: "middle", margin: 0 });
  s.addText("… 0,49", { x: ax + aw + 0.02, y: ay - 0.42, w: 0.85, h: 0.34, fontFace: FONT, fontSize: 14, bold: true, color: C.green, valign: "middle", margin: 0 });
  s.addShape(pptx.shapes.LINE, { x: v2x(0.09), y: ay - 0.8, w: 0, h: 0.9, line: { color: C.text, width: 2, dashType: "dash" } });
  s.addText("limiar 0,090", { x: v2x(0.09) - 0.7, y: ay - 1.1, w: 1.4, h: 0.3, fontFace: FONT, fontSize: 14, bold: true, color: C.text, align: "center", margin: 0 });
  s.addText([
    { text: "Jaleco (sem colete): 0,004 a 0,088", options: { color: C.red, bold: true, breakLine: true } },
    { text: "Colete amarelo-limão: 0,103 a 0,49", options: { color: C.green, bold: true } },
  ], { x: rx + 0.2, y: 4.45, w: rw - 0.4, h: 0.65, fontFace: FONT, fontSize: 16, margin: 0, valign: "top" });
  s.addText("A 1280 px, o jaleco passou do limiar em 2 de 211 quadros; o voto corrigiu os dois. Segundo o relatório, a matiz mediana do amarelo-limão (33–34) fica acima do limite 32, e só parte do colete entra na máscara.", {
    x: rx + 0.2, y: 5.2, w: rw - 0.4, h: 1.7, fontFace: FONT, fontSize: 15, color: C.text, margin: 0, valign: "top" });
  s.addNotes(
    "Fala (0:55): Agora o que deu errado, separando três camadas. Primeiro, erro de localização: na obra, o braço de uma escavadeira " + (PLANO_B ? "(no esquema, o objeto à esquerda) " : "") + "foi tomado por pessoa pelo detector. " +
    "Depois, as regras de cor processaram essa caixa falsa: a cor passou como colete, não havia capacete, e veio o alarme falso. "  +
    "No processamento do arquivo a 768 px, a mesma entrada que o painel ao vivo usa na configuração padrão, isso aconteceu em 13 de 158 quadros; com a entrada automática, em 2. O painel ao vivo em si não foi medido. " +
    "O voto não segurou porque o objeto aparece em rajadas curtas: cada rajada abre uma trilha nova, e uma trilha nova decide com a primeira leitura. " +
    "O segundo ponto é de classificação, não de localização: no galpão a 1280 px, a regra de cor errou o colete do jaleco em 2 leituras brutas, e o voto corrigiu as duas, sem erro no resultado estabilizado. " +
    "A causa é a margem estreita do colete: no galpão, a 768 px, o jaleco chegou a 0,088 e o colete amarelo-limão começou em 0,103, com limiar 0,090.\n\n" +
    "Nota: obra a 768 px, extras em 3 trilhas (análises 99; 114–122; 142–151). O voto também criou 1 alerta (análise 151) e removeu 1 (obra 1280). " +
    "A revisão documental corrigiu a divergência do galpão: dois alertas falsos a 1280 px. " +
    (PLANO_B
      ? "Versão plano B: o esquema é ilustrativo; a foto real do braço da escavadeira não é usada nesta variante (fontes em evidencias.md). "
      : "Rostos pixelados na cópia apresentacao/img; o detalhe ampliado vem da mesma cópia; vídeo do Pexels (nº 8965526), licença do site (fontes em evidencias.md). ") +
    "Fontes: apresentacao/evidencias.md e evaluation/README.md.");
}

// ── Slide 5 · Desempenho (fontes em evidencias.md) ──────────────────────────────
{
  const s = base("DESEMPENHO HISTÓRICO EM CPU", "Na medição histórica em CPU, uma análise a 768 px levou cerca de 190 ms");
  const dados = [["640 px", 141, 143], ["768 px", 192, 184], ["1280 px", 461, 455]];
  const bx = MX + 1.5, bw = 5.6, maxMs = 500, by = 2.0;
  dados.forEach(([r, g, o], i) => {
    const y = by + i * 1.2, dest = r === "768 px";
    s.addText(r, { x: MX, y, w: 1.4, h: 0.9, fontFace: FONT, fontSize: 20, bold: true, color: dest ? C.green : C.text, valign: "middle", margin: 0 });
    [["galpão", g], ["obra", o]].forEach(([n, v], k) => {
      const yy = y + k * 0.46;
      s.addShape(pptx.shapes.RECTANGLE, { x: bx, y: yy, w: (v / maxMs) * bw, h: 0.38, fill: { color: dest ? C.green : C.blue } });
      s.addText(`${n} ${v} ms`, { x: bx + (v / maxMs) * bw + 0.12, y: yy - 0.02, w: 2.2, h: 0.42, fontFace: FONT, fontSize: 16, color: C.text, valign: "middle", margin: 0 });
    });
  });
  s.addText("Latência mediana por análise · Intel Core i7-10510U, sem GPU dedicada, WSL2 · 43 e 32 quadros. ≈ 5 análises/s se em série. Quase todo o tempo é do YOLO.", {
    x: MX, y: 5.7, w: W - 2 * MX, h: 0.75, fontFace: FONT, fontSize: 15, color: C.muted, margin: 0, valign: "top" });
  card(s, 9.75, 1.95, W - MX - 9.75, 3.55, C.green);
  s.addText([
    { text: "Painel em tempo real", options: { bold: true, color: C.green, breakLine: true, fontSize: 20 } },
    { text: "768 px na configuração padrão. O vídeo segue o relógio; entre análises, o desenho acompanha a pessoa por fluxo óptico (Lucas–Kanade). O veredito só muda numa nova análise.", options: { color: C.text, fontSize: 18 } },
  ], { x: 9.95, y: 2.05, w: W - MX - 10.15, h: 3.35, fontFace: FONT, valign: "top", margin: 0 });
  s.addNotes(
    "Fala (0:35): Tudo roda em CPU de notebook. A 768 px, cada análise leva cerca de 190 ms, umas cinco por segundo se forem em série; a 1280 px, mais que o dobro. " +
    "Quase todo o custo é da rede. Para o vídeo não travar, entre uma análise e outra o desenho segue a pessoa por fluxo óptico de Lucas–Kanade, " +
    "mas o veredito só muda quando chega uma análise nova.\n\n" +
    "Nota: não misturar esta medição com as 8–9 análises/s da demonstração nem com a tabela do CHANGELOG. GPU remota (≈ 11–12/s, sem dados brutos) só se perguntarem (reserva R3). " +
    "Fontes: apresentacao/evidencias.md e evaluation/README.md.");
}

// ── Slide 6 · Testes novos e revisão final (evaluation/results/melhoria-2026-11-29) ──
{
  const s = base("TESTES NOVOS · REVISÃO FINAL", "Superfície e uma rede que só veta corrigiram a maior parte das confusões da cor");
  tabela(s, [
    ["19 vídeos de teste", "Só cor", "+ superfície", "+ rede que só veta"],
    ["Colete", "44%", "88%", "95%"],
    ["Capacete", "74%", "83%", "91%"],
    ["Boné vermelho (capacete)", "4%", "21%", "78%"],
    ["Camisa vermelha (colete)", "0%", "0%", "71%"],
  ], 1.9, [4.133, 2.6, 2.6, 2.8], 17);
  s.addText([
    ...bullets([
      "Superfície: capacete exige saturação ≥ 150 e textura (|Laplaciano|) ≤ 40; colete quente exige pigmento vivo; amarelo até H 38.",
      "Rede: MobileNetV3 pequena em recortes de cabeça e tronco (Construction Site Safety, CC BY 4.0; 590 bonés do Open Images). Só veta se P(EPI) < 0,10; a da cabeça só julga com o rosto de frente.",
      "Avaliação histórica: nenhum veredito estável mudou (738 de 738). Piorou: capacete sendo ajustado com as mãos (58% → 37%).",
    ], 16),
  ], { x: MX, y: 4.55, w: W - 2 * MX, h: 2.3, fontFace: FONT, valign: "top", margin: 0 });
  s.addNotes(
    "Fala (0:50): A amostra histórica não tinha ninguém sem capacete, então testei 27 vídeos novos, separados antes de qualquer ajuste: 8 para ajuste e 19 só para teste. " +
    "Com a regra só de cor, gorro azul virava capacete e uniforme bege virava colete. Acrescentei medidas de superfície, saturação e textura, e uma rede pequena que só pode vetar o que a cor aprovou, treinada com bases públicas e com quase seiscentos bonés como exemplos negativos. " +
    "Nos vídeos de teste, o colete foi de 44 para 95 por cento e o capacete de 74 para 91, e a avaliação original não mudou. É concordância com referência visual por vídeo, não taxa de acerto.\n\n" +
    "Nota: um vídeo piorou (capacete ajustado com as mãos, 58% → 37%). A rede de cabeça com bonés só julga com nariz e os dois olhos visíveis; de costas ela confundia o capacete do galpão com boné (171 pares mudavam). " +
    "Fontes: evaluation/results/melhoria-2026-11-29/README.md, models/README.md.");
}

// ── Slide 7 · Conclusão (fontes em evidencias.md) ───────────
{
  const s = base("CONCLUSÃO", "Pose, PDI e uma rede que só veta conferem os EPIs em CPU; falta anotar quadro a quadro");
  const colW = (W - 2 * MX - 0.4) / 2;
  card(s, MX, 1.9, colW, 3.0, C.green);
  s.addText([
    { text: "Entregue", options: { bold: true, color: C.green, fontSize: 22, breakLine: true } },
    ...bullets([
      "Colete e capacete por pessoa, com pose + PDI clássico",
      "Superfície e rede de verificação contra boné e roupa comum",
      "Painel web com alerta; 238 testes de software (não acurácia)",
    ], 20),
  ], { x: MX + 0.2, y: 2.0, w: colW - 0.4, h: 2.8, fontFace: FONT, valign: "top", margin: 0 });
  card(s, MX + colW + 0.4, 1.9, colW, 3.0, C.yellow);
  s.addText([
    { text: "Próximos passos (planejado)", options: { bold: true, color: C.yellow, fontSize: 22, breakLine: true } },
    ...bullets([
      "Anotar os 27 vídeos novos quadro a quadro",
      "Mais capacetes de lado e ajustados com as mãos no treino",
      "Exigir idade mínima da trilha antes do alerta",
    ], 20),
  ], { x: MX + colW + 0.6, y: 2.0, w: colW - 0.4, h: 2.8, fontFace: FONT, valign: "top", margin: 0 });
  s.addText("Limites: 4 pessoas no histórico; testes novos sem anotação quadro a quadro.", {
    x: MX, y: 5.2, w: W - 2 * MX, h: 0.5, fontFace: FONT, fontSize: 20, color: C.muted, margin: 0 });
  s.addNotes(
    "Fala (0:30): Em resumo: com pose, PDI clássico e uma rede pequena que só veta, o sistema confere capacete e colete em CPU comum. A avaliação histórica coincidiu com a referência e continuou igual na revisão final; os testes novos mostraram onde a cor falhava e quanto a superfície e a rede corrigiram. " +
    "Os próximos passos são anotar os vídeos novos quadro a quadro, para ter taxas de acerto, ampliar o treino com capacetes de lado e só alertar quando a trilha tiver algumas análises. Obrigado.\n\n" +
    "Fontes: apresentacao/evidencias.md e evaluation/README.md.  Depois deste slide vêm 4 slides de reserva, só para perguntas.");
}

// ── Reserva ────────────────────────────────────────────────────────────────
function tabela(s, rows, y, colW, size = 15) {
  const hdr = rows[0].map((t) => ({ text: t, options: { bold: true, color: C.bg, fill: { color: C.green } } }));
  const body = rows.slice(1).map((r) => r.map((t) => ({ text: t, options: { color: C.text, fill: { color: C.surface } } })));
  s.addTable([hdr, ...body], { x: MX, y, w: W - 2 * MX, colW, fontFace: FONT, fontSize: size,
    border: { type: "solid", color: C.border, pt: 1 }, margin: 0.06, valign: "middle" });
}

{
  const s = base("RESERVA R1 · AVALIAÇÃO COMPLETA", "Matriz do colete e alertas falsos por vídeo e resolução", { reserva: true });
  tabela(s, [
    ["Vídeo · entrada", "Colete (positivo = sem colete), após o voto", "Capacete", "Quadros com extra", "Alerta falso"],
    ["Galpão · 768 px (automática)", "TP 211 · TN 211", "TN 422", "8 de 211", "0"],
    ["Galpão · 1280 px", "TP 211 · TN 211 (bruto: FN 2)", "TN 422", "2 de 211", "2"],
    ["Obra · 768 px (padrão do tempo real)", "TN 316", "TN 316", "13 de 158", "13"],
    ["Obra · 1280 px (automática)", "TN 316", "TN 316", "4 de 158", "2"],
  ], 1.9, [2.9, 3.9, 1.6, 1.9, 1.833]);
  s.addText([
    ...bullets([
      "Entrada automática (galpão 768 + obra 1280): TP 211, FP 0, FN 0, TN 527; precisão 211/211, recall 211/211. Capacete: TN 738, recall de ausência indefinido.",
      "Unidade: par pessoa–quadro; 1 a cada 2 quadros analisado; detecções extras fora da matriz.",
      "Recontagem: python3 -m evaluation.evaluate historical. Reexecução com o código corrigido (python3 -m evaluation.rerun): matriz, extras e alertas idênticos.",
    ], 16),
  ], { x: MX, y: 4.75, w: W - 2 * MX, h: 2.1, fontFace: FONT, valign: "top", margin: 0 });
  s.addNotes("Reserva. Fontes: apresentacao/evidencias.md e evaluation/README.md.  Comando da recontagem em apresentacao/evidencias.md.");
}
{
  const s = base("RESERVA R2 · TEMPOS", "As medições de tempo divergem; o slide usa a única com método documentado", { reserva: true });
  tabela(s, [
    ["Fonte", "Condição", "Resultado", "Uso"],
    ["Relatório, Tabela 5", "i7-10510U, WSL2, mediana, 43 e 32 quadros, limiar padrão 0,20 (presumido)", "768 px: 192 / 184 ms", "slide 5"],
    ["CHANGELOG.md", "“CPU sem placa dedicada”, sem modelo nem amostra", "768 px: ~200 ms", "não usado"],
    ["Gravação tempo real", "limiar 0,50, 2 threads, hardware não registrado", "8 análises/s (mediana); 12 quadros/s exibidos", "não usado"],
  ], 1.9, [2.6, 4.5, 3.4, 1.633]);
  s.addNotes("Reserva. Fontes: apresentacao/evidencias.md e evaluation/README.md.  A captura do sistema mostrava 9 análises/s, provavelmente da mesma execução de demonstração (o JSON registra mediana 8).");
}
{
  const s = base("RESERVA R3 · GPU REMOTA", "Segundo medições sem registro bruto, a GPU T4 remota chegou a ≈ 11–12 análises/s", { reserva: true });
  s.addText(bullets([
    "Notebook do Kaggle com NVIDIA T4; quadro enviado em JPEG por HTTPS.",
    "inference_ms ≈ 60 ms: só a detecção no serviço. Duração total da requisição: 250–450 ms, já incluindo esses 60 ms (não somar).",
    "4 requisições simultâneas (padrão; o servidor aceita 1 a 8): ≈ 12 análises/s (relatório) ou ≈ 11 (comentário no código); galpão, 768 px, tempo real.",
    "Com 4 requisições, a exibição caiu para ≈ 7 quadros/s até o desenho passar a ser trocado a cada 0,25 s (≈ 11 quadros/s).",
    "Observado pela rota /stats com internet residencial; sem dado bruto no repositório nem nova medição.",
  ], 20), { x: MX, y: 1.95, w: W - 2 * MX, h: 4.5, fontFace: FONT, valign: "top", margin: 0 });
  s.addNotes("Reserva. Fontes: apresentacao/evidencias.md e evaluation/README.md.");
}
{
  const s = base("RESERVA R4 · ZONAS, SAÍDAS E PRIVACIDADE", "Zonas, alertas e eventos existem no painel, mas não foram avaliados", { reserva: true });
  s.addText(bullets([
    "Zonas no painel web: requisitos adicionais aos globais, incluídos nos alertas; posição pelo centro da base da caixa.",
    "Alerta: barra com texto quando há pessoa não conforme; eventos só na sessão do navegador (máximo 20, sem log persistente).",
    "Revisão atual: uma duração por pessoa, em rótulo próprio, não por EPI; timestamps da fonte (arquivo: índice/FPS nominal; câmera: relógio monotônico).",
    "IDs temporários; sem reconhecimento facial.",
  ], 20), { x: MX, y: 1.95, w: W - 2 * MX, h: 4.5, fontFace: FONT, valign: "top", margin: 0 });
  s.addNotes("Reserva. Fontes: apresentacao/evidencias.md e evaluation/README.md. Capturas antigas usam o contador anterior e anexavam os segundos ao rótulo do EPI; a revisão atual mostra a duração da pessoa num rótulo separado (PESSOA NAO CONFORME).");
}

exportReadable(OUT.replace(/\.pptx$/, ".html"), path.join(DIR, PLANO_B ? "roteiro-plano-b.md" : "roteiro.md"));
pptx.writeFile({ fileName: OUT }).then((f) => console.log("gravado:", f));
