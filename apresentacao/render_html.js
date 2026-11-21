// Exporta as mesmas chamadas do PptxGenJS para HTML e roteiro, sem dependências extras.
const fs = require('fs');
const path = require('path');

const escape = (value) => String(value ?? '').replace(/[&<>"']/g, (char) => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
}[char]));
const color = (value, fallback = 'transparent') => value ? `#${value}` : fallback;
const px = (inches) => `${(inches || 0) * 96}px`;

function richText(value, defaults = {}) {
  const runs = Array.isArray(value) ? value : [{ text: value, options: {} }];
  return runs.map((run) => {
    const text = typeof run === 'string' ? run : run.text;
    const opts = { ...defaults, ...(run.options || {}) };
    const style = `font-size:${(opts.fontSize || 18) * 4 / 3}px;color:${color(opts.color, 'inherit')};font-weight:${opts.bold ? 700 : 400};font-style:${opts.italic ? 'italic' : 'normal'}`;
    const content = escape(text).replace(/\n/g, '<br>');
    if (opts.bullet) return `<div style="${style};padding-left:20px;text-indent:-18px;margin-bottom:${(opts.paraSpaceAfter || 0) * 4 / 3}px">• ${content}</div>`;
    return `<span style="${style}">${content}</span>${opts.breakLine ? `<br><span style="display:block;height:${(opts.paraSpaceAfter || 0) * 4 / 3}px"></span>` : ''}`;
  }).join('');
}

function position(opts) {
  return `position:absolute;left:${px(opts.x)};top:${px(opts.y)};width:${px(opts.w)};height:${px(opts.h)}`;
}

function renderElement({ kind, args }, htmlDir) {
  const [value, opts = {}] = args;
  if (kind === 'addText') {
    const align = opts.valign === 'bottom' ? 'flex-end' : opts.valign === 'middle' ? 'center' : 'flex-start';
    const margin = typeof opts.margin === 'number' ? opts.margin * 4 / 3 : 0;
    return `<div class="text" style="${position(opts)};padding:${margin}px;text-align:${opts.align || 'left'};justify-content:${align}"><div>${richText(value, opts)}</div></div>`;
  }
  if (kind === 'addImage') {
    const imageOpts = value;
    const src = path.relative(htmlDir, imageOpts.path).split(path.sep).map(encodeURIComponent).join('/');
    return `<img alt="${escape(imageOpts.altText || '')}" src="${escape(src)}" style="${position(imageOpts)}">`;
  }
  if (kind === 'addShape') {
    const line = opts.line || {};
    const fill = opts.fill || {};
    const dashed = line.dashType ? 'dashed' : 'solid';
    if (value === 'line') return `<div style="${position(opts)};height:0;border-top:${line.width || 1}px ${dashed} ${color(line.color)}"></div>`;
    const radius = value === 'ellipse' ? '50%' : value === 'roundRect' ? '12px' : '0';
    return `<div style="${position(opts)};border:${line.width || 0}px ${dashed} ${color(line.color)};border-radius:${radius};background:${fill.type === 'none' ? 'transparent' : color(fill.color)}"></div>`;
  }
  if (kind === 'addTable') {
    const rows = value.map((row) => `<tr>${row.map((cell) => {
      const text = typeof cell === 'string' ? cell : cell.text;
      const c = typeof cell === 'string' ? {} : cell.options || {};
      return `<td style="background:${color(c.fill?.color)};color:${color(c.color, 'inherit')};font-weight:${c.bold ? 700 : 400}">${escape(text).replace(/\n/g, '<br>')}</td>`;
    }).join('')}</tr>`).join('');
    const cols = (opts.colW || []).map((w) => `<col style="width:${px(w)}">`).join('');
    return `<table style="${position({ ...opts, h: undefined })};height:auto;font-size:${(opts.fontSize || 18) * 4 / 3}px"><colgroup>${cols}</colgroup>${rows}</table>`;
  }
  return '';
}

function recordPresentation(pptx, { width, height, font, colors }) {
  const slides = [];
  const addSlide = pptx.addSlide.bind(pptx);
  pptx.addSlide = (...params) => {
    const slide = addSlide(...params);
    const record = { slide, elements: [], notes: '' };
    slides.push(record);
    for (const kind of ['addText', 'addShape', 'addImage', 'addTable']) {
      const original = slide[kind].bind(slide);
      slide[kind] = (...args) => {
        // Copia antes de repassar: o PptxGenJS converte x/y/w de tabelas para EMU
        // no próprio objeto, o que jogava a tabela milhões de pixels fora do slide.
        record.elements.push({ kind, args: structuredClone(args) });
        return original(...args);
      };
    }
    const addNotes = slide.addNotes.bind(slide);
    slide.addNotes = (notes) => {
      record.notes = Array.isArray(notes) ? notes.join('\n') : notes;
      return addNotes(notes);
    };
    return slide;
  };
  return (htmlPath, notesPath) => {
    const pages = slides.map(({ slide, elements }) => `<section class="slide" style="background:${color(slide.background?.color, color(colors.bg))}">${elements.map((element) => renderElement(element, path.dirname(htmlPath))).join('')}</section>`).join('\n');
    const html = `<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Sentinela do Trabalhador — apresentação</title><style>
@page{size:${px(width)} ${px(height)};margin:0}*{box-sizing:border-box}html,body{margin:0;background:#253040;color:${color(colors.text)};font-family:${escape(font)},Carlito,Arial,sans-serif}.slide{position:relative;width:${px(width)};height:${px(height)};overflow:hidden;break-after:page}.slide:last-child{break-after:auto}.text{display:flex;flex-direction:column;line-height:1.08;overflow:hidden}table{table-layout:fixed;border-collapse:collapse}td{border:1px solid ${color(colors.border)};padding:6px;vertical-align:middle}html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
</style></head><body>${pages}</body></html>`;
    fs.writeFileSync(htmlPath, html);
    const notes = '# Roteiro da apresentação\n\nGerado por `gerar_slides.js`; edite o gerador para manter PPTX, HTML e fala coerentes.\n\n' + slides.map(({ notes }, i) => `## Slide ${i + 1}\n\n${notes || 'Slide de reserva.'}\n`).join('\n');
    fs.writeFileSync(notesPath, notes);
  };
}

module.exports = { recordPresentation };
