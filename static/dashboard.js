const iconSprite = document.body.dataset.iconSprite;
function iconMarkup(name) {
  return `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="${iconSprite}#${name}"></use></svg>`;
}

const stream = document.getElementById('stream');
  let streamRetry;
  function reconnectStream() {
    clearTimeout(streamRetry);
    stream.src = '/video_feed?t=' + Date.now();
  }
  stream.addEventListener('error', () => {
    streamRetry = setTimeout(reconnectStream, 2000);
  });
  window.addEventListener('online', reconnectStream);

  const playbackMode = document.getElementById('playback-mode');
  playbackMode.addEventListener('change', async () => {
    playbackMode.disabled = true;
    try {
      const response = await fetch('/api/playback', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({mode: playbackMode.value}),
      });
      if (!response.ok) throw new Error('Não foi possível mudar o modo de reprodução.');
      videoMessage.textContent = playbackMode.value === 'realtime'
        ? 'Tempo real: movimento acompanhado entre análises da IA.'
        : 'Quadro a quadro: a reprodução aguarda a análise da IA.';
    } catch (error) {
      videoMessage.textContent = error.message;
    } finally {
      playbackMode.disabled = false;
      fetchStats();
    }
  });

  const videoFile = document.getElementById('video-file');
  const videoButton = document.getElementById('btn-video');
  const videoMessage = document.getElementById('video-message');
  videoButton.addEventListener('click', () => videoFile.click());
  videoFile.addEventListener('change', async () => {
    const file = videoFile.files[0];
    if (!file) return;
    if (file.size > 1024 * 1024 * 1024) {
      videoMessage.textContent = 'O vídeo excede o limite de 1 GB.';
      videoFile.value = '';
      return;
    }
    videoButton.disabled = true;
    videoMessage.textContent = 'Enviando e abrindo vídeo…';
    const data = new FormData();
    data.append('video', file);
    try {
      const response = await fetch('/api/video', {method: 'POST', body: data});
      if (!response.headers.get('content-type')?.includes('application/json')) {
        if (response.status === 404) {
          throw new Error('O servidor está desatualizado. Reinicie o servidor e atualize esta página.');
        }
        if (response.status === 413) {
          throw new Error('O vídeo excede o limite permitido pelo servidor.');
        }
        throw new Error(`O servidor não conseguiu receber o vídeo (HTTP ${response.status}). Consulte o terminal.`);
      }
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Falha ao abrir vídeo.');
      videoMessage.textContent = 'Analisando: ' + result.name;
      reconnectStream();
      lastCompliance = null;
      showEmptyEvents();
      fetchStats();
    } catch (error) {
      videoMessage.textContent = error.message || 'Erro ao enviar vídeo.';
    } finally {
      videoButton.disabled = false;
      videoFile.value = '';
    }
  });

  // Tela cheia: ícones e nome acessível acompanham o estado real do navegador.
  const wrap = document.getElementById('video-wrap');
  const fsBanner = document.getElementById('fs-banner');
  const btnFs = document.getElementById('btn-fs');
  function updateFsBanner() {
    const expanded = !!(document.fullscreenElement || document.webkitFullscreenElement);
    fsBanner.classList.toggle('visible', expanded);
    btnFs.innerHTML = iconMarkup(expanded ? 'minimize' : 'maximize');
    btnFs.setAttribute('aria-pressed', String(expanded));
    btnFs.setAttribute('aria-label', expanded ? 'Sair da tela cheia' : 'Ampliar vídeo');
    btnFs.title = expanded ? 'Sair da tela cheia' : 'Ampliar vídeo';
  }
  btnFs.addEventListener('click', async () => {
    try {
      if (!(document.fullscreenElement || document.webkitFullscreenElement)) {
        await (wrap.requestFullscreen || wrap.webkitRequestFullscreen).call(wrap);
      } else {
        await (document.exitFullscreen || document.webkitExitFullscreen).call(document);
      }
      updateFsBanner();
    } catch {
      videoMessage.textContent = 'O navegador não conseguiu abrir a tela cheia.';
    }
  });
  document.addEventListener('fullscreenchange', updateFsBanner);
  document.addEventListener('webkitfullscreenchange', updateFsBanner);

  // relógio
  function tick() {
    const now = new Date();
    document.getElementById('clock').textContent =
      now.toLocaleTimeString('pt-BR', {hour:'2-digit',minute:'2-digit',second:'2-digit'});
  }
  setInterval(tick, 1000); tick();

  // uptime
  const start = Date.now();
  setInterval(() => {
    const s = Math.floor((Date.now() - start) / 1000);
    const h = String(Math.floor(s/3600)).padStart(2,'0');
    const m = String(Math.floor((s%3600)/60)).padStart(2,'0');
    const sec = String(s%60).padStart(2,'0');
    document.getElementById('uptime').textContent = `${h}:${m}:${sec}`;
  }, 1000);

  // stats poll
  const MAX_FPS = 30;
  const logArea = document.getElementById('log-area');
  let lastCompliance = null;

  function showEmptyEvents() {
    const empty = document.createElement('div');
    empty.className = 'log-empty';
    empty.innerHTML = iconMarkup('activity');
    const text = document.createElement('span');
    text.textContent = 'Aguardando eventos do monitoramento.';
    empty.append(text);
    logArea.replaceChildren(empty);
  }
  function setConnectionState(state, text) {
    document.getElementById('connection-status').dataset.state = state;
    const label = document.getElementById('connection-label');
    if (label.textContent !== text) label.textContent = text;
  }
  let statsRequestActive = false;
  async function fetchStats() {
    if (statsRequestActive) return;
    statsRequestActive = true;
    try {
      const r = await fetch('/stats');
      if (!r.ok) throw new Error('Monitoramento indisponível.');
      const d = await r.json();
      if (!Number.isFinite(d.total)) throw new Error('Aguardando dados de monitoramento.');
      document.getElementById('stats-summary').setAttribute('aria-busy', 'false');
      document.getElementById('camera-name').textContent = d.camera || 'Câmera principal';
      if (d.status === 'erro') setConnectionState('error', 'Verificar conexão');
      else if (d.status === 'detectando') {
        setConnectionState(d.non_compliant > 0 ? 'warning' : 'active', d.non_compliant > 0 ? 'Atenção ao EPI' : 'Monitorando');
      } else setConnectionState('idle', 'Preparando');

      if (!playbackMode.disabled && d.playback_mode) playbackMode.value = d.playback_mode;
      document.getElementById('val-ok').textContent    = d.ok;
      document.getElementById('val-bad').textContent   = d.non_compliant;
      document.getElementById('val-total').textContent = d.total;
      document.getElementById('val-unknown').textContent = d.unknown;
      document.getElementById('val-gloves').textContent = d.with_gloves;
      document.getElementById('val-no-gloves').textContent = d.no_gloves;
      document.getElementById('val-gloves-unknown').textContent = d.gloves_unknown;
      document.getElementById('glove-policy').textContent = d.require_gloves
        ? 'Luvas obrigatórias na conformidade geral.'
        : 'Luvas opcionais na conformidade geral; zonas podem exigir.';
      const handLabel = state => state === true ? 'detectada' : state === false ? 'ausência provável' : 'não avaliada';
      document.getElementById('glove-people').textContent = (d.people || []).map(p => {
        const hands = p.glove_states || [null, null];
        const zones = (p.zones || []).map(z => {
          const missing = (z.missing || []).join(', ');
          const unknown = (z.unknown || []).join(', ');
          return `${z.name}: ${missing ? 'ausente: ' + missing : ''}${unknown ? ' · não avaliado: ' + unknown : ''}`;
        }).join('; ');
        return `#${p.track_id} — E: ${handLabel(hands[0])}; D: ${handLabel(hands[1])}${zones ? '\n' + zones : ''}`;
      }).join('\n');

      document.getElementById('inference-badge').textContent =
        d.inference_provider === 'kaggle' ? 'IA: GPU Kaggle' : 'IA: local';

      // Stream FPS
      const fpsEl  = document.getElementById('fps-bar');
      const fpsNum = document.getElementById('fps-num');
      const fpsPct = Math.min(d.stream_fps / MAX_FPS * 100, 100);
      fpsEl.style.width = fpsPct + '%';
      fpsEl.style.background = d.stream_fps >= 15 ? 'var(--green)' : d.stream_fps >= 8 ? 'var(--yellow)' : 'var(--red)';
      fpsNum.textContent = d.stream_fps + ' fps';
      document.getElementById('fps-overlay').textContent = d.stream_fps + ' quadros/s';

      // estado do pipeline
      const statusEl = document.getElementById('system-status');
      const statusText = {
        iniciando: 'Inicializando sistema...',
        capturando: 'Aguardando detecção...',
        loading_model: 'Câmera ativa. Carregando a análise de EPI…',
        detectando: '',
        erro: d.error || 'O pipeline encontrou um erro.'
      };
      if (d.status === 'detectando') {
        statusEl.classList.add('hidden');
        statusEl.classList.remove('error');
      } else {
        const message = statusText[d.status] || 'Preparando sistema…';
        if (statusEl.textContent !== message) statusEl.textContent = message;
        statusEl.classList.remove('hidden');
        statusEl.classList.toggle('error', d.status === 'erro');
      }
      // Detection FPS
      const detEl  = document.getElementById('det-bar');
      const detNum = document.getElementById('det-num');
      const detPct = Math.min((d.det_fps||0) / 15 * 100, 100);
      detEl.style.width = detPct + '%';
      detNum.textContent = (d.det_fps||0) + ' fps';

      // conformidade
      const pct = d.total > 0 ? Math.round(d.ok / d.total * 100) : null;
      const bar = document.getElementById('compliance-bar');
      const lbl = document.getElementById('compliance-pct');
      const progress = document.getElementById('compliance-progress');
      if (pct !== null) {
        bar.style.width = pct + '%';
        bar.style.background = pct >= 80 ? 'var(--green)' : pct >= 50 ? 'var(--yellow)' : 'var(--red)';
        lbl.style.color = pct >= 80 ? 'var(--green)' : pct >= 50 ? 'var(--yellow)' : 'var(--red)';
        lbl.textContent = pct + '%';
        progress.setAttribute('aria-valuenow', pct);
        progress.setAttribute('aria-valuetext', pct + '% das pessoas em conformidade');
      } else {
        bar.style.width = '0%';
        lbl.textContent = '—';
        lbl.style.color = 'var(--muted)';
        progress.removeAttribute('aria-valuenow');
        progress.setAttribute('aria-valuetext', 'Nenhuma pessoa monitorada');
      }

      // alerta
      const alertBar = document.getElementById('alert-bar');
      if (d.non_compliant > 0) {
        const alertMessage = document.getElementById('alert-message');
        const message = d.non_compliant === 1 ? 'Uma pessoa com ausência provável de EPI na cena. Verifique a identificação no vídeo.'
          : `${d.non_compliant} pessoas com ausência provável de EPI na cena. Verifique as identificações no vídeo.`;
        if (alertMessage.textContent !== message) alertMessage.textContent = message;
        alertBar.classList.add('show');
      } else alertBar.classList.remove('show');

      // Mudanças para inconclusivo também são eventos, sem anunciar conformidade.
      const event = monitoringEvent(d, lastCompliance);
      lastCompliance = d.total > 0 ? {
        total: d.total, ok: d.ok, non_compliant: d.non_compliant, unknown: d.unknown,
      } : null;
      if (event) {
        const now = new Date();
        const entry = document.createElement('div');
        entry.className = 'log-entry';
        const dot = document.createElement('span');
        dot.className = `log-dot ${event.state}`;
        const description = document.createElement('span');
        const title = document.createElement('strong');
        title.textContent = event.title;
        const detail = document.createElement('small');
        detail.textContent = event.detail;
        description.append(title, detail);
        const timestamp = document.createElement('time');
        timestamp.dateTime = now.toISOString();
        timestamp.textContent = now.toLocaleTimeString('pt-BR');
        entry.append(dot, description, timestamp);
        logArea.querySelector('.log-empty')?.remove();
        logArea.prepend(entry);
        if (logArea.children.length > 20) logArea.removeChild(logArea.lastChild);
      }

    } catch {
      setConnectionState('error', 'Sem conexão');
      document.getElementById('stats-summary').setAttribute('aria-busy', 'true');
      const status = document.getElementById('system-status');
      const message = 'Aguardando conexão com o servidor. Tentando novamente…';
      if (status.textContent !== message) status.textContent = message;
      status.classList.remove('hidden');
      status.classList.add('error');
    } finally {
      statsRequestActive = false;
    }
  }

  setInterval(fetchStats, 500);
  fetchStats();

  // ── Editor de Zonas ─────────────────────────────────────────────────────
  const zoneModal  = document.getElementById('zone-modal');
  const zoneCanvas = document.getElementById('zone-canvas');
  const zoneMsg    = document.getElementById('zone-msg');
  const zoneList   = document.getElementById('zone-list');
  const zCtx       = zoneCanvas.getContext('2d');
  let   zPts       = [];   // pontos em coords normalizadas 0-1
  let   zImg       = null; // snapshot do frame atual
  let   zAllZones  = [];

  // Carrega snapshot do frame atual para o canvas
  async function zoneLoadFrame() {
    return new Promise(res => {
      const img = new Image();
      img.onload = () => {
        zoneCanvas.width  = img.naturalWidth  || 640;
        zoneCanvas.height = img.naturalHeight || 360;
        zCtx.drawImage(img, 0, 0);
        zImg = img;
        res();
      };
      img.onerror = res;
      img.src = '/snapshot?' + Date.now(); // snapshot único (pode ser MJPEG frame)
      // Fallback: usa dimensões fixas se MJPEG não carrega como <img>
      setTimeout(() => { if (!zImg) { zoneCanvas.width=640; zoneCanvas.height=360; res(); } }, 2000);
    });
  }

  function zRedraw() {
    zCtx.clearRect(0, 0, zoneCanvas.width, zoneCanvas.height);
    if (zImg) zCtx.drawImage(zImg, 0, 0, zoneCanvas.width, zoneCanvas.height);

    // Zonas salvas
    zAllZones.forEach((z, index) => {
      if (!z.points || z.points.length < 3) return;
      const [r,g,b] = z.color || [250,204,21];
      zCtx.strokeStyle = `rgb(${r},${g},${b})`;
      zCtx.fillStyle   = `rgba(${r},${g},${b},0.15)`;
      zCtx.lineWidth   = 2;
      zCtx.beginPath();
      z.points.forEach((p, i) => {
        const px = p[0] * zoneCanvas.width, py = p[1] * zoneCanvas.height;
        i === 0 ? zCtx.moveTo(px, py) : zCtx.lineTo(px, py);
      });
      zCtx.closePath();
      zCtx.fill(); zCtx.stroke();
      const cx = z.points.reduce((s,p)=>s+p[0],0)/z.points.length * zoneCanvas.width;
      const cy = z.points.reduce((s,p)=>s+p[1],0)/z.points.length * zoneCanvas.height;
      zCtx.fillStyle = `rgb(${r},${g},${b})`;
      zCtx.font = 'bold 11px sans-serif';
      zCtx.fillText(z.name || 'Zona', cx - 20, cy);
    });

    // Pontos em construção
    if (zPts.length === 0) return;
    const col = document.getElementById('z-color').value.split(',').map(Number);
    zCtx.strokeStyle = `rgb(${col[0]},${col[1]},${col[2]})`;
    zCtx.fillStyle   = `rgba(${col[0]},${col[1]},${col[2]},0.2)`;
    zCtx.lineWidth   = 2;
    zCtx.setLineDash([5, 4]);
    zCtx.beginPath();
    zPts.forEach((p, i) => {
      const px = p[0] * zoneCanvas.width, py = p[1] * zoneCanvas.height;
      i === 0 ? zCtx.moveTo(px, py) : zCtx.lineTo(px, py);
    });
    if (zPts.length > 2) { zCtx.closePath(); zCtx.fill(); }
    zCtx.stroke();
    zCtx.setLineDash([]);
    zPts.forEach(p => {
      zCtx.beginPath();
      zCtx.arc(p[0]*zoneCanvas.width, p[1]*zoneCanvas.height, 4, 0, Math.PI*2);
      zCtx.fillStyle = `rgb(${col[0]},${col[1]},${col[2]})`;
      zCtx.fill();
    });
  }

  zoneCanvas.addEventListener('click', e => {
    const r = zoneCanvas.getBoundingClientRect();
    const sx = zoneCanvas.width  / r.width;
    const sy = zoneCanvas.height / r.height;
    const nx = ((e.clientX - r.left) * sx) / zoneCanvas.width;
    const ny = ((e.clientY - r.top)  * sy) / zoneCanvas.height;
    zPts.push([nx, ny]);
    zRedraw();
  });
  zoneCanvas.addEventListener('dblclick', async () => {
    if (zPts.length < 3) return;
    zPts.pop(); // remove o ponto duplicado do dblclick
    await zoneSave();
  });

  async function zoneLoadList() {
    try {
      const response = await fetch('/api/zones');
      if (!response.ok) throw new Error('Não foi possível carregar as zonas.');
      zAllZones = await response.json();
      zoneList.replaceChildren();
      if (!zAllZones.length) {
        const empty = document.createElement('p');
        empty.className = 'zone-empty';
        empty.textContent = 'Nenhuma zona definida.';
        zoneList.append(empty);
      }
      zAllZones.forEach((zone, index) => {
        const [r, g, b] = zone.color || [250, 204, 21];
        const item = document.createElement('div');
        item.className = 'zone-item';
        const dot = document.createElement('span');
        dot.className = 'zone-dot';
        dot.style.background = `rgb(${r},${g},${b})`;
        const name = document.createElement('span');
        name.className = 'zone-name';
        const equipment = {vest: 'Colete', helmet: 'Capacete', gloves: 'Luvas'};
        name.textContent = `${zone.name} · ${(zone.requires || []).map(key => equipment[key] || key).join(', ')}`;
        const remove = document.createElement('button');
        remove.className = 'zone-del';
        remove.type = 'button';
        remove.setAttribute('aria-label', `Remover zona ${zone.name}`);
        remove.title = 'Remover zona';
        remove.innerHTML = iconMarkup('trash-2');
        remove.addEventListener('click', async () => {
          try {
            const result = await fetch('/api/zones', {method: 'POST', headers: {'Content-Type': 'application/json'},
              body: JSON.stringify({action: 'delete', index})});
            if (!result.ok) throw new Error('Não foi possível remover a zona.');
            await zoneLoadList();
            zRedraw();
            zoneMsg.textContent = 'Zona removida.';
          } catch (error) { zoneMsg.textContent = error.message; }
        });
        item.append(dot, name, remove);
        zoneList.append(item);
      });
    } catch (error) { zoneMsg.textContent = error.message; }
  }

  async function zoneSave() {
    const name    = document.getElementById('z-name').value.trim() || `Zona ${zAllZones.length+1}`;
    const requires = [];
    if (document.getElementById('z-req-vest').checked)   requires.push('vest');
    if (document.getElementById('z-req-helmet').checked) requires.push('helmet');
    if (document.getElementById('z-req-gloves').checked) requires.push('gloves');
    const color   = document.getElementById('z-color').value.split(',').map(Number);
    try {
      const response = await fetch('/api/zones', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({action:'add', zone: {name, points: zPts, requires, color}}),
      });
      if (!response.ok) throw new Error('Não foi possível salvar a zona.');
      zPts = [];
      zoneMsg.textContent = `✓ Zona "${name}" salva.`;
      await zoneLoadList(); zRedraw();
    } catch(e) { zoneMsg.textContent = 'Erro ao salvar.'; }
  }

  document.getElementById('btn-zone').addEventListener('click', async () => {
    zoneModal.showModal();
    zoneMsg.textContent = '';
    zPts = [];
    await zoneLoadFrame();
    await zoneLoadList();
    zRedraw();
  });
  document.getElementById('zone-close').addEventListener('click', () => zoneModal.close());
  zoneModal.addEventListener('click', e => { if (e.target === zoneModal) zoneModal.close(); });
  document.getElementById('z-save').addEventListener('click', async () => {
    if (zPts.length < 3) { zoneMsg.textContent = 'Adicione pelo menos 3 pontos.'; return; }
    await zoneSave();
  });
  document.getElementById('z-clear').addEventListener('click', () => { zPts = []; zRedraw(); });
  document.getElementById('z-color').addEventListener('change', zRedraw);

  // ── Painel de configurações ──────────────────────────────────────────────
  const cfgModal = document.getElementById('cfg-modal');
  const cfgMsg   = document.getElementById('cfg-msg');

  const inferenceSelect = document.getElementById('c-inference');
  const remoteFields = document.getElementById('remote-fields');
  const inferenceTest = document.getElementById('inference-test');
  const inferenceApply = document.getElementById('inference-apply');
  const inferenceMsg = document.getElementById('inference-msg');
  const kaggleUrl = document.getElementById('c-kaggle-url');
  const kaggleToken = document.getElementById('c-kaggle-token');

  async function inferenceJSON(url, options) {
    const response = await fetch(url, options);
    if (!response.headers.get('content-type')?.includes('application/json')) {
      throw new Error('O servidor precisa ser atualizado. Reinicie o servidor e recarregue a página.');
    }
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Não foi possível configurar o processamento.');
    return data;
  }
  function showInferenceFields() {
    const remote = inferenceSelect.value === 'kaggle';
    remoteFields.hidden = !remote;
    inferenceTest.hidden = !remote;
  }
  inferenceSelect.addEventListener('change', () => {
    showInferenceFields();
    inferenceMsg.textContent = '';
  });
  async function loadInference() {
    try {
      const data = await inferenceJSON('/api/inference');
      inferenceSelect.value = data.provider;
      kaggleUrl.value = data.url || '';
      kaggleToken.value = '';
      kaggleToken.placeholder = data.token_configured ? 'Token salvo; deixe vazio para manter' : 'Exibido ao executar o notebook';
      showInferenceFields();
      inferenceMsg.textContent = data.provider === 'kaggle'
        ? 'Processamento configurado no Kaggle. Use Testar conexão para verificar a sessão.'
        : 'A análise está configurada neste computador.';
    } catch (error) {
      inferenceMsg.textContent = error.message;
    }
  }
  async function configureInference(testOnly) {
    inferenceTest.disabled = inferenceApply.disabled = true;
    inferenceMsg.textContent = testOnly ? 'Testando a conexão com a GPU…' : 'Aplicando processamento…';
    try {
      const data = await inferenceJSON(testOnly ? '/api/inference/test' : '/api/inference', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({provider: inferenceSelect.value, url: kaggleUrl.value.trim(), token: kaggleToken.value.trim()}),
      });
      inferenceMsg.textContent = testOnly
        ? 'Conexão confirmada: ' + (data.gpu || data.device || 'GPU Kaggle')
        : data.provider === 'kaggle' ? 'GPU do Kaggle ativada. A análise já usa o notebook.' : 'Processamento local ativado.';
      if (!testOnly) {
        kaggleToken.value = '';
        kaggleToken.placeholder = data.token_configured ? 'Token salvo; deixe vazio para manter' : 'Exibido ao executar o notebook';
        fetchStats();
      }
    } catch (error) {
      inferenceMsg.textContent = error.message;
    } finally {
      inferenceTest.disabled = inferenceApply.disabled = false;
    }
  }
  inferenceTest.addEventListener('click', () => configureInference(true));
  inferenceApply.addEventListener('click', () => configureInference(false));

  function bindRange(id, valId) {
    const el = document.getElementById(id);
    const lbl = document.getElementById(valId);
    el.addEventListener('input', () => lbl.textContent = el.value);
  }
  bindRange('c-fps',     'c-fps-val');
  bindRange('c-threads', 'c-threads-val');
  bindRange('c-conf',    'c-conf-val');
  bindRange('c-vest',    'c-vest-val');
  bindRange('c-glove',   'c-glove-val');

  async function loadSettings() {
    try {
      const r = await fetch('/api/settings');
      const d = await r.json();
      const s = d;
      document.getElementById('hw-info').textContent = 'Alguns ajustes de câmera e desempenho exigem reiniciar o servidor.';
      document.getElementById('c-cam').value = s.SOURCE;
      document.getElementById('c-res').value = `${s.FRAME_WIDTH}x${s.FRAME_HEIGHT}`;
      const setRange = (id, valId, val) => {
        document.getElementById(id).value = val;
        document.getElementById(valId).textContent = val;
      };
      setRange('c-fps', 'c-fps-val', s.STREAM_FPS);
      setRange('c-threads', 'c-threads-val', s.TORCH_THREADS || 2);
      setRange('c-conf', 'c-conf-val', s.CONF_THRESH);
      setRange('c-vest', 'c-vest-val', s.VEST_THRESH);
      setRange('c-glove', 'c-glove-val', s.GLOVE_THRESH);
      document.getElementById('c-require-gloves').checked = !!s.REQUIRE_GLOVES;
      document.getElementById('c-ov').checked = !!s.USE_OPENVINO;

    } catch(e) {}
  }

  document.getElementById('btn-cfg').addEventListener('click', () => {
    cfgModal.showModal();
    cfgMsg.textContent = '';
    loadSettings();
    loadInference();
  });
  document.getElementById('cfg-close').addEventListener('click', () => cfgModal.close());
  cfgModal.addEventListener('click', e => { if (e.target === cfgModal) cfgModal.close(); });

  document.getElementById('cfg-save').addEventListener('click', async () => {
    const [w, h] = document.getElementById('c-res').value.split('x').map(Number);
    const camVal = document.getElementById('c-cam').value.trim();
    const camSrc = /^\d+$/.test(camVal) ? parseInt(camVal) : camVal;

    const payload = {
      SOURCE:         camSrc,
      FRAME_WIDTH:    w,
      FRAME_HEIGHT:   h,
      STREAM_FPS:     parseInt(document.getElementById('c-fps').value),
      TORCH_THREADS:  parseInt(document.getElementById('c-threads').value),
      CONF_THRESH:    parseFloat(document.getElementById('c-conf').value),
      VEST_THRESH:    parseFloat(document.getElementById('c-vest').value),
      GLOVE_THRESH:   parseFloat(document.getElementById('c-glove').value),
      REQUIRE_GLOVES: document.getElementById('c-require-gloves').checked,
      USE_OPENVINO:   document.getElementById('c-ov').checked,
    };
    try {
      const r = await fetch('/api/settings', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify(payload),
      });
      const d = await r.json();
      cfgMsg.className = d.needs_restart?.length ? 'warn' : '';
      cfgMsg.textContent = 'Salvo. Reinicie o servidor para aplicar todos os ajustes.';
    } catch(e) { cfgMsg.textContent = 'Erro ao salvar.'; }
  });

  document.getElementById('cfg-reset').addEventListener('click', async () => {
    try {
      cfgMsg.textContent = 'Para redefinir, remova settings_local.json e reinicie o servidor.';
      cfgMsg.className = 'warn';
    } catch(e) {}
  });

// Os dialogs nativos oferecem Escape, foco contido e retorno ao botão de origem.
document.querySelectorAll('[data-close-dialog]').forEach(button => {
  button.addEventListener('click', () => document.getElementById(button.dataset.closeDialog).close());
});
document.querySelectorAll('.header-tabs a').forEach(link => {
  link.addEventListener('click', () => {
    document.querySelectorAll('.header-tabs a').forEach(item => item.removeAttribute('aria-current'));
    link.setAttribute('aria-current', 'location');
  });
});
